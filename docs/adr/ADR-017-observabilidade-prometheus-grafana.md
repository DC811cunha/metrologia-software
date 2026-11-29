# ADR-017: Observabilidade com Prometheus e Grafana (no mesmo servidor, sem exposição de portas)

**Data:** 29/11/2026
**Status:** Aceito
**Autor:** Diego Cunha
**Origem:** o Playbook do Portfólio pede "monitoramento ou observabilidade da aplicação" (ferramentas ✅ Preferir: Prometheus, Grafana, Datadog…); até aqui só havia o alarme do CloudWatch (saúde da máquina) e o monitoramento externo agendado (site no ar)

---

## Contexto

O monitoramento existente responde "o site está no ar e a máquina está saudável?", mas não "como a aplicação está se comportando?":
latência por rota, erros por minuto, tamanho da fila de análises, quantas análises falham. O servidor é uma `t3.small` de 2 GiB
(ADR-016), com orçamento de ~US$ 25 por mês, e o código roda como um processo de API mais um worker Celery.

## Decisão

- **Métricas na API** (`app/core/metrics.py`): `prometheus-fastapi-instrumentator` publica `GET /metrics` com requisições, latência e
  erros **por rota** (pelo modelo da rota, nunca pela URL com ids, para não multiplicar séries). Um coletor próprio acrescenta, **na hora
  da coleta**, contagens de negócio lidas do banco (análises por status, usuários, repositórios, relatórios) e o **tamanho da fila**
  do Celery lido do Redis. Ficam no banco/Redis, e não em contadores da memória da API, porque a análise assíncrona roda no worker, outro processo.
- **Nunca derrubar a coleta:** se o banco ou o Redis falharem, a métrica correspondente some daquela coleta (o painel mostra a lacuna).
- **Prometheus** (`prom/prometheus`, versão fixa) no `docker-compose.prod.yml`, coletando a API a cada 30 s, com retenção de 7 dias e teto de 1 GB.
- **Grafana** (`grafana/grafana`, versão fixa) com o datasource e o painel **provisionados por arquivos** versionados em `deploy/monitoring/`
  (nada é configurado à mão: recriar o servidor recria os painéis). Painel "SoftMeter — Visão geral": API no ar, req/s, erros 5xx, latência
  p50/p95/p99, rotas mais usadas e mais lentas, análises por status, fila, usuários, repositórios e consumo de memória/CPU.
- **Segurança:**
  - Prometheus e `/metrics` **não são publicados**: nenhum dos dois tem porta no host, e o Caddy só encaminha `/api/*`, `/health` e `/grafana*`
    (qualquer outro caminho, inclusive `/metrics`, cai no frontend estático). Só o Grafana alcança o Prometheus, pela rede interna do Compose.
  - O Grafana fica em `https://softmeter.com.br/grafana/` **atrás do login do próprio Grafana**: acesso anônimo desligado, cadastro livre desligado,
    cookie `Secure`, Gravatar, telemetria e *snapshots* externos desligados, proteção contra força bruta de login do Grafana. A senha do usuário `admin`
    é **gerada no servidor** (`scripts/deploy.sh` ou `bootstrap-server.sh`, `openssl rand`), fica só no `.env` (permissão 600) e **nunca é escrita no log do deploy**
    (o log aparece no GitHub Actions, que é público).
  - Todo o tráfego passa pelo HTTPS do Caddy.
- **Custo de memória controlado:** `mem_limit` de 256 MiB em cada um dos dois containers (medido localmente: Grafana ~100 MiB, Prometheus ~20 MiB),
  em um servidor que já tem swap de 2 GiB (roteiro de deploy, seção 9). Logs com rotação (10 MB × 3).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Grafana só por túnel do Session Manager (porta do host em `127.0.0.1`) | Mais fechado, mas exige AWS CLI, plugin e credenciais na máquina de quem consulta: inviável para mostrar o painel à banca. A exposição por HTTPS com login forte foi preferida; para o modo túnel basta remover o bloco `@grafana` do Caddyfile e publicar `127.0.0.1:3000`. |
| Amazon Managed Grafana/Prometheus | Cobrança por usuário/amostra, fora do teto de custo e exige recursos da conta que o dono optou por não habilitar |
| Datadog / New Relic | Planos gratuitos limitados e agente pesado para 2 GiB; dependência externa |
| Só CloudWatch (agente) | Dá memória e disco da máquina, não latência por rota nem métricas de negócio |
| Métricas do worker Celery (Flower/exporter) | Mais um container; o tamanho da fila e o status das análises já cobrem o essencial |

## Consequências

- Dois containers a mais (~120 MiB em uso), um painel versionado e o novo endpoint `/metrics`, coberto por testes unitários (`tests/unit/test_metrics.py`).
- Há uma superfície nova exposta à internet: a tela de login do Grafana. Mitigada por senha forte gerada, sem cadastro, sem acesso anônimo, imagem de versão fixa
  (atualizável pelo Dependabot de Docker) e HTTPS. Se for um risco inaceitável em outro contexto, usar o modo túnel descrito acima.
- Não há alertas do Prometheus/Alertmanager: o aviso de queda continua sendo do monitoramento externo (`monitoramento.yml`) e do CloudWatch. Evolução possível:
  regras de alerta no Grafana e métricas de host (node-exporter) para memória e disco do servidor.
- Depois da banca, o desligamento da AWS (T117) já inclui estes containers e volumes (`prometheus_data_prod`, `grafana_data_prod`).
