# Arquitetura — ddd-microservices (loja_01)

## Visão geral

Monorepo com **dois bounded contexts** do domínio `loja_01`: `orders` (pedidos) e `payments` (pagamentos). Eles compartilham apenas `shared_kernel` (tipos genéricos: Money, IDs, erros, evento base, porta de EventBus). Não há import de domínio entre contextos.

## Diagrama de contextos

```text
                           [Cliente HTTP]
                          /              \
                         v                v
              +----------------+   +-------------------+
              |  Orders API    |   |  Payments API     |
              |  (FastAPI)     |   |  (FastAPI)        |
              +-------+--------+   +---------+---------+
                      |                      |
              +-------v--------+   +---------v---------+
              | Orders         |   | Payments          |
              | Application    |   | Application       |
              | - PlaceOrder   |   | - CreateCharge    |
              | - ConfirmOrder |   | - CapturePayment  |
              | - ACL (in)     |   | - ACL (in)        |
              +-------+--------+   +---------+---------+
                      |                      |
              +-------v--------+   +---------v---------+
              | Orders Domain  |   | Payments Domain   |
              | Order/Line     |   | Payment           |
              | OrderStatus    |   | PaymentStatus     |
              +-------+--------+   +---------+---------+
                      \                      /
                       \                    /
                        v                  v
                    +--------------------------+
                    |      EventBus (porta)    |
                    |  in-memory / Kafka       |
                    +--------------------------+
                                 ^
                                 |
                    +--------------------------+
                    |      shared_kernel       |
                    | Money | IDs | Errors     |
                    | DomainEvent | EventBus   |
                    +--------------------------+

Regra de dependência:
  interfaces -> application -> domain
  infrastructure -> application (implementa portas)
  domain -> (nada externo; só shared_kernel)
  orders <X> payments  (PROIBIDO importar domínio entre contextos)
```

## Fluxo de integração (evento)

```text
PlaceOrderUseCase
  -> salva Order (PENDING_PAYMENT)
  -> publica DomainEvent "orders.order_placed" {order_id, customer_id, total_cents, currency}

        |  (EventBus)
        v

payments ACL (translate_order_placed)
  -> valida contrato, extrai SOMENTE campos mínimos
  -> cria CreateChargeCommand (sem PII extra)

CreateAndCaptureChargeUseCase
  -> cria Payment (PENDING) idempotente por order_id
  -> captura Payment
  -> publica "payments.payment_captured" {payment_id, order_id, status=captured, ...}

        |  (EventBus)
        v

orders ACL (translate_payment_captured)
  -> valida contrato e status == "captured"
  -> cria ConfirmOrderCommand (order_id, payment_id)

ConfirmOrderUseCase
  -> Order.confirm(payment_id) (idempotente)
  -> publica "orders.order_confirmed"
```

## Context Map

| Relação | Tipo | Direção | Descrição |
|---|---|---|---|
| Orders -> Payments | **Customer/Supplier via eventos** | Upstream: Orders publica `OrderPlaced`; Downstream: Payments consome | Payments precisa saber que um pedido foi criado para cobrar. Contrato mínimo: `order_id, customer_id, total_cents, currency`. |
| Payments -> Orders | **Customer/Supplier via eventos** | Upstream: Payments publica `PaymentCaptured`; Downstream: Orders consome | Orders precisa da confirmação de captura para mudar o estado. Contrato mínimo: `order_id, payment_id, status`. |
| Orders <-> Payments | **Anti-Corruption Layer (ACL)** | Em ambos os lados | Cada contexto traduz o payload externo para seu próprio comando/modelo. Nenhum contexto importa tipos do outro. |
| Ambos -> Shared Kernel | **Shared Kernel** | Dependência pequena e estável | Apenas `Money`, IDs, erros, `DomainEvent` e porta `EventBus`. Sem regra de negócio de contexto. |

## Linguagem ubíqua (glossário)

| Termo | Contexto | Significado |
|---|---|---|
| Pedido (Order) | Orders | Intenção de compra do cliente, com itens e total calculado. |
| Item do pedido (OrderLine) | Orders | SKU + quantidade + preço unitário. |
| Confirmar pedido | Orders | Transição para `CONFIRMED` após captura de pagamento válida. |
| Cobrança (Charge/Payment) | Payments | Registro de intenção de cobrança de um pedido. |
| Captura | Payments | Confirmação de que o valor foi capturado com sucesso. |
| Evento de domínio | Shared | Fato imutável ocorrido no contexto, com `event_id`, `occurred_at`, `payload`. |
| ACL | Integração | Tradutor que protege o modelo interno de formatos externos. |
| CustomerId | Shared | Identificador opaco do cliente (pseudônimo, sem PII). |

## Por que dois serviços e não um?

1. **Taxa de mudança diferente**: regras de pedido (catálogo, itens, cancelamento) mudam por motivos diferentes de regras de pagamento (captura, falha, reconciliação).
2. **Escala independente**: pagamentos podem exigir isolamento de capacidade e controles mais rígidos sem escalar o catálogo/pedidos junto.
3. **Limite de falha**: falha no processamento de captura não deve corromper o estado do pedido além do que o contrato de evento permite; retry/DLQ fica no boundary.
4. **Segurança e PCI/LGPD**: o contexto de pagamentos concentra controles sensíveis; separar reduz blast radius e facilita minimizar dados (orders não recebe dados de cartão; payments não recebe endereço/PII do pedido além do mínimo).
5. **Evolução autônoma**: cada contexto pode trocar persistência/adaptador (ex.: Kafka) sem reescrever o domínio do outro, desde que mantenha o contrato de evento.

Trade-off assumido: consistência eventual entre pedido e pagamento (aceitável para o fluxo). Em um monólito único a consistência seria local, mas o acoplamento e o risco de mudança cruzada seriam maiores.

## EventBus: in-memory e Kafka

- **In-memory** (`shared_kernel/in_memory_bus.py`): usado em testes/execução local. Dispatch síncrono, sem persistência.
- **Produção (documentado)**: adaptador Kafka implementando a porta `EventBus`.
  - Tópicos: `loja01.orders.events`, `loja01.payments.events` (nomes de exemplo).
  - Chave de partição: `aggregate_id` (ordem por agregado).
  - Schema: JSON com versionamento (`schema_version`); evolução compatível.
  - Consumer idempotente, commit após sucesso, DLQ para falhas.
  - Segurança: SASL/SCRAM ou mTLS, ACL de tópico por serviço, criptografia em trânsito.

## Estrutura

```text
src/ddd_microservices/
  shared_kernel/          # Money, IDs, errors, DomainEvent, EventBus port, in-memory bus
  orders/
    domain/               # Order, OrderLine, regras
    application/          # PlaceOrder, ConfirmOrder, ACL de entrada, portas
    infrastructure/       # InMemoryOrderRepository
    interfaces/           # FastAPI app, schemas, handlers de evento
  payments/
    domain/               # Payment, regras
    application/          # CreateCharge, Capture, ACL de entrada, portas
    infrastructure/       # InMemoryPaymentRepository
    interfaces/           # FastAPI app, schemas, handlers de evento
  bootstrap.py            # wiring local (demonstração)
```
