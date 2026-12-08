# ddd-microservices (loja_01)

[![CI](https://github.com/MarianaDuartePenha/ddd-microservices/actions/workflows/ci.yml/badge.svg)](https://github.com/MarianaDuartePenha/ddd-microservices/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Monorepo demonstrando **DDD + microsserviços** com dois bounded contexts da `loja_01` (`orders` e `payments`) integrados por eventos de domínio e protegidos por Anti-Corruption Layer (ACL).

## O problema

Em um e-commerce, pedidos e pagamentos evoluem em ritmos diferentes e carregam riscos diferentes (fraude, consistência, dados sensíveis). Colocar tudo em um único modelo costuma gerar acoplamento: uma mudança em pagamento quebra pedido, e dados de um contexto vazam para outro.

## A solução

Dois bounded contexts independentes (`orders` e `payments`) com camadas `domain/application/infrastructure/interfaces`, compartilhando apenas um `shared_kernel` mínimo (Money, IDs, erros, evento base). A integração é assíncrona por eventos (`OrderPlaced` → cria/captura cobrança; `PaymentCaptured` → confirma pedido) e cada borda externa passa por uma **ACL** que traduz o contrato e ignora campos extras (reduzindo risco de vazamento/cruzamento).

## Diagrama (ASCII)

```text
[Orders API] --PlaceOrder--> [Orders Domain] --OrderPlaced--> [EventBus]
                                                                  |
                                                                  v
                                                      [Payments ACL -> CreateAndCapture]
                                                                  |
                                                                  v
[Orders API] <--confirmed-- [Orders Domain] <--PaymentCaptured-- [EventBus]

Dependência: interfaces -> application -> domain
             infrastructure implementa portas de application
             domain não importa nada externo (só shared_kernel)
             orders NÃO importa payments (e vice-versa)
```

Detalhes: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (context map, glossário, trade-offs).

## Como rodar

### Sem Docker (local)

```bash
uv venv
uv pip install -e ".[dev]"

# API de pedidos
uv run uvicorn ddd_microservices.orders.interfaces.api:app --port 8001

# API de pagamentos (outro terminal)
uv run uvicorn ddd_microservices.payments.interfaces.api:app --port 8002
```

### Com Docker

```bash
docker compose up --build
# orders:   http://localhost:8001/health
# payments: http://localhost:8002/health
```

> Observação: no compose os serviços sobem isolados com bus in-memory. A integração por eventos em produção é feita com Kafka (ver `docs/ARCHITECTURE.md`).

## Endpoints / comandos

| Serviço | Método | Rota | Descrição |
|---|---|---|---|
| orders | GET | `/health` | Health check |
| orders | POST | `/orders` | Cria pedido e publica `OrderPlaced` |
| orders | GET | `/orders/{order_id}` | Consulta pedido |
| payments | GET | `/health` | Health check |
| payments | POST | `/charges` | Cria cobrança |
| payments | POST | `/charges/{payment_id}/capture` | Captura cobrança e publica `PaymentCaptured` |
| payments | GET | `/charges/{payment_id}` | Consulta cobrança |

Exemplo (orders):

```bash
curl -X POST http://localhost:8001/orders \
  -H "Content-Type: application/json" \
  -d '{"order_id":"ord_1","customer_id":"cus_1","lines":[{"sku":"SKU-1","quantity":2,"unit_price_cents":1000,"currency":"BRL"}]}'
```

## Testes e cobertura

```bash
uv run pytest --cov=ddd_microservices --cov-report=term-missing --cov-fail-under=85
uv run ruff check .
uv run mypy src
```

Resultado real (local):

- **65 testes passando** (`uv run pytest -q`)
- **Cobertura: 96%** (`pytest --cov=ddd_microservices --cov-report=term-missing --cov-fail-under=85`, total 600 stmts, 19 miss, 96.05%)

## Decisões técnicas

1. **Dois bounded contexts reais, sem import cruzado**: isolamento verificado por teste AST (`tests/integration/test_context_isolation.py`).
2. **Integração por evento + ACL**: cada contexto traduz payload externo para comando próprio; campos extras/PII são ignorados (whitelist).
3. **EventBus como porta**: implementação in-memory para testes; produção documentada com Kafka (partição por agregado, idempotência, DLQ).
4. **Domínio puro**: entidades sem framework/IO; validações de estado (idempotência de confirmação/captura, conflito).
5. **Shared kernel mínimo**: apenas tipos genéricos (Money/IDs/erros/evento) para evitar acoplamento de regra de negócio.
6. **FastAPI por contexto**: dois apps independentes (`orders.interfaces.api:app`, `payments.interfaces.api:app`), prontos para deploy separado.

## Segurança

Resumo: validação Pydantic (`extra="forbid"`), ACL com whitelist, sem segredos no código, logs/eventos sem PII, Docker non-root, CI com ruff/mypy/pytest/bandit/pip-audit. O cenário de incidente tratado é **vazamento entre clientes por falha de ACL**.

- [`SECURITY.md`](SECURITY.md)
- [`docs/INCIDENT_RESPONSE.md`](docs/INCIDENT_RESPONSE.md)

## English summary

- Monorepo with two DDD bounded contexts (`orders`, `payments`) for the fictional `loja_01` domain, sharing only a small shared kernel.
- Contexts integrate through domain events (`OrderPlaced` -> charge capture -> `PaymentCaptured` -> order confirmation) via an EventBus port (in-memory adapter; Kafka documented for production).
- Anti-Corruption Layers translate external payloads with field whitelisting to prevent cross-context/customer data leakage.
- Two independent FastAPI apps, strict Pydantic validation, no secrets/PII in code.
- Local proof: 65 tests passing, 96.05% coverage (`pytest --cov`), plus ruff/mypy and security checks in CI.
