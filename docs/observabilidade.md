# Observabilidade e monitoramento

Como o SoftMeter em produção (https://softmeter.com.br) é observado, o que cada camada detecta, quem é avisado e o que
fica para evoluir. Complementa o [roteiro de deploy](deploy/roteiro-deploy-aws.md) e o [ADR-016](adr/ADR-016-deploy-publico-na-aws.md).

## Visão geral

| Camada | O que observa | Ferramenta | Quem é avisado |
|---|---|---|---|
| Disponibilidade externa | Site responde, `/health` devolve `{"status":"ok"}`, certificado HTTPS com mais de 14 dias | Workflow [`monitoramento.yml`](../.github/workflows/monitoramento.yml) (GitHub Actions, a cada 30 min, de fora da AWS) | E-mail do GitHub quando a execução falha + aba Actions |
| Comportamento da aplicação | Requisições, latência p50/p95/p99 e erros por rota; análises por status, fila do Celery, usuários e repositórios; memória e CPU do processo | **Prometheus + Grafana** no próprio servidor (ADR-017), painel "SoftMeter — Visão geral" em `/grafana/` (login obrigatório) | Painel (consulta sob demanda) |
| Saúde da máquina | Falha de verificação de status da instância EC2 (`StatusCheckFailed`, 2 × 5 min) | Alarme `softmeter-prod-status-check` do **AWS CloudWatch** → tópico SNS `softmeter-alertas` | E-mail do dono |
| Saúde dos serviços | Postgres e Redis com `healthcheck`; todos os serviços com `restart: unless-stopped` | Docker Compose (`docker-compose.prod.yml`) | Reinício automático; falha visível em `docker compose ps` |
| Pós-deploy | `/health` precisa responder para o deploy ser considerado bem-sucedido | `scripts/deploy.sh` (passo final) → falha o job `deploy.yml` | Deploy vermelho no GitHub Actions |
| Custos | Gasto real > 85 % e > 100 %, previsão > 100 % do teto de US$ 25/mês | AWS Budgets (`orcamento-softmeter`) | E-mail do dono |
| Qualidade e segurança do código | Bugs, vulnerabilidades, duplicação, cobertura (backend 96 %, frontend 79 %) | **SonarCloud** em todo PR + `pip-audit` / `npm audit` semanais (`audit.yml`) + Dependabot | Checks do PR e comentários do bot |
| Dados | Snapshot semanal do disco (domingo 03:00 UTC, retenção 2) | AWS Data Lifecycle Manager | — (restauração testada em 25/11/2026) |

## Métricas e painéis (Prometheus + Grafana)

- A API publica `GET /metrics` (`app/core/metrics.py`): métricas HTTP por rota (via `prometheus-fastapi-instrumentator`) e, na hora da coleta, contagens de negócio
  lidas do banco (`softmeter_analyses{status}`, `softmeter_users`, `softmeter_repositories`, `softmeter_reports`) e o tamanho da fila (`softmeter_celery_queue_length`).
  Falha de banco ou Redis nunca derruba a coleta: a métrica só some daquela amostra.
- O **Prometheus** (`deploy/monitoring/prometheus.yml`) coleta a cada 30 s e guarda 7 dias (teto de 1 GB). O **Grafana** carrega o datasource e o painel por arquivos
  (`deploy/monitoring/grafana/`), então nada depende de configuração manual.
- **Acesso:** https://softmeter.com.br/grafana/ — usuário `admin`; a senha é gerada no servidor e fica só no `.env` (ver o roteiro de deploy, seção 9). Sem acesso anônimo nem cadastro livre.
- **Isolamento:** Prometheus e `/metrics` não têm porta no host e não passam pelo Caddy (qualquer caminho fora de `/api/*`, `/health` e `/grafana` cai no frontend); só o Grafana os alcança, pela rede interna.
- **Memória:** cada container tem teto de 256 MiB (uso medido ~100 MiB o Grafana e ~20 MiB o Prometheus).
- Painel: API no ar, req/s, erros 5xx, latência p50/p95/p99, rotas mais usadas e mais lentas, análises por status, fila, usuários/repositórios/relatórios, memória e CPU.

## Logs

- **Aplicação:** `logging` do Python no backend e no worker Celery (`--loglevel=info`); falhas de análise ficam também no banco
  (`analyses.motivo_falha`), visíveis ao usuário no histórico.
- **Proxy/HTTPS:** o Caddy (`web`) registra a emissão e a renovação do certificado e os erros de proxy (sem log de acesso por requisição).
- **Retenção:** todos os containers usam o driver `json-file` com rotação (`max-size: 10m`, `max-file: 3`), para os logs nunca
  encherem o disco de 30 GiB.
- **Como ler em produção (sem SSH):** AWS Systems Manager → Session Manager → instância `softmeter-prod`, e então
  `docker compose -f docker-compose.prod.yml logs --tail=100 backend` (ou `celery-worker`, `web`, `db`, `redis`).

## Endpoints de saúde

- `GET /health` (API; exposto pelo Caddy no mesmo domínio): `{"status":"ok"}` — usado pelo monitoramento externo e pelo passo final do
  `scripts/deploy.sh`.

## Como responder a um alerta

1. **Monitoramento externo vermelho:** abrir a execução em Actions para ver qual passo falhou (site, API ou certificado).
2. **Site fora do ar:** Session Manager na instância → `docker compose -f docker-compose.prod.yml ps` e `logs`; reiniciar com
   `./scripts/deploy.sh` (reconstrói e testa `/health`).
3. **Alarme de status da instância:** console EC2 → reiniciar a instância; o Compose sobe tudo sozinho (`restart: unless-stopped`).
4. **Volta a uma versão anterior:** `git revert` do commit problemático na `main` (o deploy automático republica) ou, na
   instância, `git checkout <commit>` e `./scripts/deploy.sh`.

## Limites conhecidos e evolução

O projeto é individual e roda em uma única instância de baixo custo (ADR-016), então a observabilidade é propositalmente enxuta:

- Não há **alertas** automáticos sobre as métricas (o aviso de queda vem do monitoramento externo e do CloudWatch); o painel é de consulta.
- As métricas de **memória e CPU** são do processo da API, não do servidor; memória e disco da máquina exigem o agente do CloudWatch ou o `node-exporter`.
- O worker Celery não expõe métricas próprias; a fila e o status das análises cobrem o essencial.
- Logs ainda não são estruturados (JSON) nem centralizados.

Próximos passos, em ordem de custo-benefício: regras de alerta no Grafana (e-mail), `node-exporter` para memória/disco do servidor, logs estruturados com coleta no CloudWatch Logs.
