# Resposta a Incidentes — ddd-microservices (loja_01)

## 1. Classificação

| Severidade | Critério | Exemplo neste repo | Meta de resposta |
|---|---|---|---|
| S1 | Vazamento confirmado de dados pessoais/sensíveis ou fraude financeira ativa | ACL propaga PII/campos de outro cliente entre contextos; cobrança no cliente errado | Contenção em 15 min |
| S2 | Risco alto com exposição potencial, sem confirmação de exfiltração | Evento com payload excessivo em tópico acessível indevidamente | Contenção em 30 min |
| S3 | Falha de integridade/Disponibilidade sem vazamento | Loop de confirmação, duplicidade de cobrança | Contenção em 2 h |
| S4 | Anomalia detectada, baixo impacto | Evento rejeitado por contrato, alerta falso | Próximo dia útil |

## 2. Detecção (sinais e alertas)

Sinais que disparam investigação:
- Alerta de validação da ACL: `event_type` inesperado, campo obrigatório ausente, status inválido (contador sobe).
- Pagamento criado com `customer_id` que não corresponde ao pedido original (checagem de consistência no consumer).
- Consumidor Kafka em DLQ acima do limiar (ex.: > 5 msgs/5min).
- Reclamação de cliente: "vejo pedido/cobrança que não é meu".
- Auditoria de payload: campos de PII (e-mail/CPF/endereço) presentes em evento (não deveriam existir).

Exemplo de consulta/log (fictício, estruturado):

```json
{"ts":"2026-12-07T14:02:11Z","level":"WARN","service":"payments","event":"acl.extra_field_dropped","event_type":"orders.order_placed","order_id":"ord_100","fields_dropped":["customer_email","cpf"],"request_id":"req-7f2a"}
```

Consulta de consistência (produção, Postgres exemplo):

```sql
-- Pagamentos cujo customer_id diverge do pedido (sinal de vazamento/cruzamento)
SELECT p.payment_id, p.order_id, p.customer_id AS payment_customer, o.customer_id AS order_customer
FROM payments p
JOIN orders o ON o.id = p.order_id
WHERE p.customer_id <> o.customer_id;
```

## 3. Contenção (em até 15 minutos para S1)

1. **Pausar consumo** do tópico afetado para evitar propagação:
   ```bash
   # Kafka (exemplo)
   kafka-consumer-groups --bootstrap-server $KAFKA --group payments-consumer --topic loja01.orders.events --reset-offsets --to-latest --execute --dry-run
   # Ação real: pausar o deployment consumidor
   kubectl -n loja01 scale deploy/payments-consumer --replicas=0
   ```
2. **Revogar credencial** comprometida (se o vazamento veio de acesso indevido ao tópico):
   ```bash
   # Exemplo AWS IAM (credencial fictícia)
   aws iam update-access-key --user-name loja01-payments-consumer --access-key-id AKIAEXAMPLE --status Inactive
   ```
3. **Bloquear publicação** suspeita (ACL do broker / remover permissão de producer).
4. **Isolar registros afetados**: marcar pagamentos/pedidos suspeitos para revisão manual (flag `under_review=true`).
5. **Preservar evidências** antes de qualquer restart (ver seção 5).
6. **Abrir canal de incidente** com responsável técnico, segurança e jurídico.

## 4. Erradicação e recuperação

1. Corrigir a ACL para aceitar apenas whitelist de campos (ver `payments/application/acl.py`).
2. Adicionar/atualizar teste de regressão (`tests/integration/test_acl_tenant_leak_regression.py`).
3. Rotacionar segredos potencialmente expostos (SASL/mTLS, chaves de API):
   ```bash
   # Exemplo: rotacionar secret no K8s (valor vindo de cofre; nunca em texto plano no git)
   kubectl -n loja01 create secret generic payments-bus --from-literal=password='<REDACTED>' --dry-run=client -o yaml | kubectl apply -f -
   kubectl -n loja01 rollout restart deploy/payments-consumer
   ```
4. Invalidar sessões/tokens do serviço se aplicável.
5. Reprocessar eventos seguros do offset de checkpoint (após correção implantada).
6. Validar: consulta de consistência retorna 0 linhas; testes passam; consumidores sem DLQ.

Critérios para voltar ao ar:
- Correção implantada + teste de regressão verde no CI.
- Consulta de divergência customer_id = 0.
- DLQ drenada/revisada.
- Aprovação do responsável de segurança.

## 5. Evidências e forense

Preservar (ordem de volatilidade):
1. Logs do consumidor/producer (janela do incidente) — exportar para storage imutável.
2. Mensagens da DLQ e offsets do consumer group.
3. Snapshot do banco (tabelas `orders`, `payments`) com hash.
4. Versão do artefato/deploy (`image digest`, commit SHA).
5. Configuração de ACL do broker no momento do incidente.

Como preservar:
```bash
# Hash de evidência
sha256sum evidencia-dlq.json > evidencia-dlq.json.sha256
# Snapshot de logs (exemplo)
kubectl -n loja01 logs deploy/payments-consumer --since=2h > /evidencias/payments-consumer.log
sha256sum /evidencias/payments-consumer.log > /evidencias/payments-consumer.log.sha256
```

Cadeia de custódia: registrar quem coletou, quando (UTC), onde armazenou, hash SHA-256, e quem teve acesso. Não alterar o original.

O que NÃO fazer:
- Não deletar tópicos/mensagens antes de coletar evidência.
- Não "consertar" dados em produção sem backup/snapshot antes.
- Não reiniciar pods antes de coletar logs.
- Não expor evidência com PII em canal aberto.

## 6. Notificação (LGPD)

- **Marco legal**: LGPD art. 48 — comunicar ANPD e titular quando o incidente puder acarretar risco ou dano relevante.
- **Quem decide**: DPO/Encarregado + Jurídico + Segurança, com registro da decisão.
- **Prazo**: sem prazo numérico fixo na lei, mas ANPD espera comunicação em prazo razoável (referência: 2 dias úteis após confirmação, quando aplicável). Titulares: sem demora indevida quando houver risco/dano relevante.
- **Conteúdo mínimo**: natureza dos dados, titulares afetados, medidas técnicas/administrativas de proteção, riscos, motivos da demora (se houver), medidas adotadas, contato do encarregado.

## 7. Comunicação

### Template para titular (e-mail)

Assunto: Aviso de segurança sobre sua conta na loja_01

Olá, <nome>.

Identificamos um incidente de segurança em <data/hora UTC> que pode ter envolvido os seguintes dados: <listar categorias>. Não houve envolvimento de dados de cartão de pagamento.

O que aconteceu: <descrição objetiva>.
O que fizemos: <contenção/correção>.
O que você pode fazer: <orientação prática>.
Contato do encarregado (DPO): privacidade@loja01.example (fictício).

Atenciosamente,
Equipe loja_01

### Nota interna

"Incidente S1 confirmado em <data>. Escopo: <sistemas>. Contenção aplicada em <tempo>. Sem especulação sobre causa raiz antes do RCA."

## 8. Pós-incidente

- RCA sem culpa em até 5 dias úteis.
- Ações com dono, prazo e critério de aceite.
- Métricas: MTTD, MTTR, tempo de contenção, recorrência.
- Atualizar este documento e testes.

## 9. Exemplo completo narrado (vazamento por falha de ACL)

**Cenário (fictício, loja_01)**: a ACL de payments aceitava o payload do evento `orders.order_placed` e copiava campos extras para o comando interno. Uma mudança anterior adicionou `customer_email` e `billing_customer_id` ao payload de orders (para outro uso). O consumidor de payments passou a persistir o `customer_id` vindo do campo errado (`billing_customer_id`) quando presente, misturando clientes.

### Linha do tempo

- **T+0 (2026-12-07 14:00:00 UTC)**: deploy da versão que incluiu campos extras no evento `OrderPlaced`.
- **T+08 min (14:08)**: alerta de consistência dispara (job agendado): query de divergência `p.customer_id <> o.customer_id` retorna 3 linhas.
- **T+10 min (14:10)**: plantonista confirma S2/S1 potencial (dados de cliente cruzados). Abre incidente INC-2026-012.
- **T+12 min (14:12)**: contenção — `kubectl -n loja01 scale deploy/payments-consumer --replicas=0` (pausa consumidor). Producer de orders mantido, mas eventos acumulam com segurança no tópico.
- **T+15 min (14:15)**: evidências preservadas — logs do consumer, DLQ, snapshot das tabelas `orders`/`payments`, digest da imagem. Hash SHA-256 registrado.
- **T+25 min (14:25)**: causa raiz identificada: ACL não usava whitelist; usava fallback `billing_customer_id or customer_id`.
- **T+40 min (14:40)**: correção: ACL passa a extrair somente `order_id`, `customer_id`, `total_cents`, `currency` e ignora o resto. Teste de regressão adicionado.
- **T+55 min (14:55)**: CI verde (pytest + cobertura + ruff + mypy). Revisão de segurança aprova.
- **T+70 min (15:10)**: deploy da correção; consumidor religado. Reprocessamento controlado a partir do offset seguro.
- **T+90 min (15:30)**: consulta de divergência retorna 0 para novos registros; 3 registros antigos marcados `under_review` e corrigidos via script auditado.
- **T+24 h**: DPO/Jurídico avaliam: houve cruzamento interno de identificador de cliente (pseudônimo), sem exposição externa confirmada e sem PII adicional armazenada. Decisão registrada: notificação interna completa; monitoramento reforçado; sem notificação à ANPD por ausência de risco relevante aos titulares (decisão documentada). Se houvesse e-mail/CPF exposto externamente, notificação seria acionada.
- **T+5 dias úteis**: RCA publicado.

### O que mudou no código

- `src/ddd_microservices/payments/application/acl.py`: whitelist explícita de campos; nenhum campo extra é copiado.
- `tests/integration/test_acl_tenant_leak_regression.py`: garante que campos extras/PII são ignorados e que clientes não se misturam no fluxo ponta a ponta.
- Alerta de consistência (consulta de divergência) adicionado ao runbook.

### Registro (resumo)

| Campo | Valor |
|---|---|
| Incidente | INC-2026-012 |
| Severidade | S1 (potencial) / S2 (confirmado interno) |
| Detectado por | Job de consistência |
| Contenção | 12 min |
| Causa | ACL sem whitelist aceitou campo externo e cruzou `customer_id` |
| Correção | Whitelist na ACL + teste de regressão + alerta |
| Notificação ANPD | Não (risco não relevante; decisão documentada) |
