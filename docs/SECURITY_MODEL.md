# Modelo de Segurança — ddd-microservices

## 1. Bounded contexts e dados

| Contexto | Dados | Classificação | Observação |
|---|---|---|---|
| Orders | `order_id`, itens, total, status | Interno | nenhum dado de cartão |
| Payments | `payment_id`, valor, status, método | Financeiro | PAN/CVV nunca armazenados |
| Shared kernel | `Money`, IDs, eventos base | Interno | mínimo e estável |

A separação de contextos é também uma fronteira de dados: `orders` não lê tabelas de
`payments` e vice-versa. A integração passa por eventos e por uma **Anti-Corruption
Layer** que traduz o contrato e descarta campos desconhecidos.

## 2. Fronteira de confiança

```
Cliente ──► Orders API ──► Orders domain ──OrderPlaced──► bus ──► Payments ACL
                                                                      │
Cliente ◄── Orders API ◄── Orders domain ◄─PaymentCaptured── bus ◄────┘
```

- Cada serviço valida o próprio payload; o evento é tratado como **não confiável** na
  borda de entrada.
- A ACL mapeia apenas os campos esperados; extras são ignorados (evita mass assignment
  e acoplamento a contrato alheio).
- Nenhum dado sensível de pagamento cruza para `orders`.

## 3. Controles por arquivo

| Controle | Arquivo |
|---|---|
| Tradução de contrato entre contextos | `*/application/acl.py` |
| Validação de payload HTTP | `*/interfaces/schemas.py` |
| Fronteira de dependência (sem import cruzado) | `docs/ARCHITECTURE.md` + testes |
| Erros sem detalhe interno | `shared_kernel/errors.py` |
| Event bus em memória (didático) | `shared_kernel/in_memory_bus.py` |

## 4. Riscos residuais

- **Bus em memória**: no compose os serviços sobem isolados; a integração real por Kafka
  está descrita, não implantada. Em produção: tópicos com ACL, TLS e schema registry.
- **Entrega ao menos uma vez**: consumidores precisam ser idempotentes (o repositório de
  pedidos deduplica por `event_id`; ver `docs/INCIDENT_RESPONSE.md`).
- **Sem autenticação entre serviços** no laboratório; produção usaria mTLS/OAuth2.

## 5. Não objetivo

- Não processa dados de cartão (PCI DSS).
- Não é uma malha de serviços pronta para produção: é o recorte de DDD + fronteiras.
