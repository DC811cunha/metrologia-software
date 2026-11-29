# Observabilidade e monitoramento

Como o SoftMeter em produção (https://softmeter.com.br) é observado, o que cada camada detecta, quem é avisado e o que
fica para evoluir. Complementa o [roteiro de deploy](deploy/roteiro-deploy-aws.md) e o [ADR-016](adr/ADR-016-deploy-publico-na-aws.md).

## Visão geral

| Camada | O que observa | Ferramenta | Quem é avisado |
|---|---|---|---|
| Disponibilidade externa | Site responde, `/health` devolve `{"status":"ok"}`, certificado HTTPS com mais de 14 dias | Workflow [`monitoramento.yml`](../.github/workflows/monitoramento.yml) (GitHub Actions, a cada 30 min, de fora da AWS) | E-mail do GitHub quando a execução falha + aba Actions |
| Saúde da máquina | Falha de verificação de status da instância EC2 (`StatusCheckFailed`, 2 × 5 min) | Alarme `softmeter-prod-status-check` do **AWS CloudWatch** → tópico SNS `softmeter-alertas` | E-mail do dono |
| Saúde dos serviços | Postgres e Redis com `healthcheck`; todos os serviços com `restart: unless-stopped` | Docker Compose (`docker-compose.prod.yml`) | Reinício automático; falha visível em `docker compose ps` |
| Pós-deploy | `/health` precisa responder para o deploy ser considerado bem-sucedido | `scripts/deploy.sh` (passo final) → falha o job `deploy.yml` | Deploy vermelho no GitHub Actions |
| Custos | Gasto real > 85 % e > 100 %, previsão > 100 % do teto de US$ 25/mês | AWS Budgets (`orcamento-softmeter`) | E-mail do dono |
| Qualidade e segurança do código | Bugs, vulnerabilidades, duplicação, cobertura (backend 96 %, frontend 79 %) | **SonarCloud** em todo PR + `pip-audit` / `npm audit` semanais (`audit.yml`) + Dependabot | Checks do PR e comentários do bot |
| Dados | Snapshot semanal do disco (domingo 03:00 UTC, retenção 2) | AWS Data Lifecycle Manager | — (restauração testada em 25/11/2026) |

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
não há métricas de aplicação (latência por rota, filas, erros por minuto) nem painéis. Próximos passos, em ordem de custo-benefício:

1. Exportar métricas da API (`prometheus-fastapi-instrumentator`) e do Celery, e visualizar em Grafana (ferramentas ✅ Preferir do Playbook).
2. Agente do CloudWatch para memória e disco (a instância não publica essas métricas por padrão) com alarmes de uso > 80 %.
3. Logs estruturados em JSON e coleta para o CloudWatch Logs.
