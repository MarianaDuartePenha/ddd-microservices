# Segurança — ddd-microservices (loja_01)

## 1. Versões suportadas

| Versão | Suportada |
|---|---:|
| 0.1.x | Sim |

## 2. Como reportar vulnerabilidade

- **Canal**: abra um aviso privado de segurança no repositório (Security Advisory) ou envie e-mail para `security@loja01.example` (endereço fictício de portfólio).
- **Prazo de primeira resposta**: até 2 dias úteis.
- **Janela de correção alvo**: 7 dias para crítica/alta, 30 dias para média, 90 dias para baixa.
- **Disclosure responsável**: não publique detalhes antes da correção ou de prazo combinado. Não acesse dados de terceiros além do mínimo para prova de conceito.

## 3. Modelo de ameaças (STRIDE)

| Ameaça | Exemplo em loja_01 | Controle | Onde no código |
|---|---|---|---|
| Spoofing | Chamada forjada entre serviços/publicação de evento falso | Contrato de evento validado na ACL; em produção auth mTLS/JWT service-to-service e assinatura de mensagem | `src/ddd_microservices/orders/application/acl.py`, `src/ddd_microservices/payments/application/acl.py`, `docs/ARCHITECTURE.md` |
| Tampering | Payload de evento adulterado (campos extras, valores inválidos) | Validação estrita (`extra="forbid"` na borda HTTP; ACL aceita apenas campos esperados e tipos); idempotência por `order_id` | `src/ddd_microservices/orders/interfaces/schemas.py`, `src/ddd_microservices/payments/interfaces/schemas.py`, `src/ddd_microservices/payments/application/use_cases.py` |
| Repudiation | Ação sem rastro | Eventos de domínio com `event_id`, `occurred_at`, `aggregate_id`; logs estruturados recomendados na borda | `src/ddd_microservices/shared_kernel/events.py`, `docs/INCIDENT_RESPONSE.md` |
| Information Disclosure | Vazamento entre clientes/tenants por ACL que propaga campos extras (PII) | ACL whitelisting: extrai somente campos mínimos; ignora PII/campos externos; sem PII em logs; testes de regressão | `src/ddd_microservices/payments/application/acl.py`, `tests/integration/test_acl_tenant_leak_regression.py` |
| Denial of Service | Payload gigante / excesso de itens | Limites de tamanho (`max_length`, `le`) nos schemas; lista de itens limitada a 100 | `src/ddd_microservices/orders/interfaces/schemas.py` |
| Elevation of Privilege | Pedido confirmado por pagamento de outro contexto/cliente sem validação | ACL valida tipo/status do evento; domínio valida transição de estado; conflito em confirmação duplicada divergente | `src/ddd_microservices/orders/application/acl.py`, `src/ddd_microservices/orders/domain/entities.py` |

## 4. Controles implementados

- [x] Validação de entrada com Pydantic (`extra="forbid"`, limites, regex) — `src/ddd_microservices/orders/interfaces/schemas.py`, `src/ddd_microservices/payments/interfaces/schemas.py`.
- [x] ACL traduzindo modelos externos (whitelist de campos) — `src/ddd_microservices/orders/application/acl.py`, `src/ddd_microservices/payments/application/acl.py`.
- [x] Sem SQL/f-string de query (repositórios in-memory; em produção usar SQLAlchemy com bind params).
- [x] Erros de domínio tratados na borda HTTP sem stack trace — `src/ddd_microservices/orders/interfaces/api.py`, `src/ddd_microservices/payments/interfaces/api.py`.
- [x] Idempotência: cobrança por `order_id` e confirmação idempotente por mesmo `payment_id` — `src/ddd_microservices/payments/application/use_cases.py`, `src/ddd_microservices/orders/domain/entities.py`.
- [x] Segredos via env; `.env` ignorado; `.env.example` com valores falsos — `.env.example`, `.gitignore`.
- [x] CI com `ruff`, `mypy`, `pytest --cov-fail-under=85`, `bandit`, `pip-audit` — `.github/workflows/ci.yml`.
- [x] Docker multi-stage, usuário não-root, imagem slim, sem `latest` — `Dockerfile`.
- [x] Teste de regressão do vazamento por ACL — `tests/integration/test_acl_tenant_leak_regression.py`.
- [x] Teste de isolamento de contexto (AST) — `tests/integration/test_context_isolation.py`.

## 5. Dados tratados e classificação

| Dado | Classificação | Observação |
|---|---|---|
| `order_id`, `payment_id`, `sku` | Interno | Identificadores opacos, sem PII |
| `customer_id` | Pessoal (pseudônimo) | Identificador interno; não é nome/CPF/e-mail |
| Valor/moeda | Interno | Dado financeiro do pedido |
| E-mail/CPF/endereço | Pessoal/sensível | **Não coletado nem armazenado** neste serviço; ACL rejeita/ignora |

Retenção: em produção, definir política por contexto (pedidos/pagamentos) com expurgo/anonimização conforme LGPD.

## 6. Limites conhecidos

- Autenticação/autorização de API não implementada (demonstração de DDD). Em produção: OAuth2/JWT com `aud/iss/exp` e RBAC por escopo.
- Bus in-memory não tem persistência, retry, DLQ nem assinatura. Em produção: Kafka com ACL de tópico, SASL/SCRAM ou mTLS, schema registry e DLQ.
- Repositório in-memory (sem banco). Em produção: Postgres por contexto, credencial least-privilege, criptografia em repouso.
- Sem rate limiting/WAF na aplicação (documentado; em produção usar gateway).
- Não há dados reais; ambiente de portfólio.

## 7. Como rodar a verificação de segurança localmente

```bash
uv venv
uv pip install -e ".[dev]" pip-audit bandit
uv run ruff check .
uv run mypy src
uv run pytest --cov=ddd_microservices --cov-report=term-missing --cov-fail-under=85
uv run bandit -q -r src
uv run pip-audit
```
