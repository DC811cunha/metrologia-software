---

description: "Task list for SoftMeter — Plataforma de Metrologia de Qualidade de Software"
---

# Tasks: SoftMeter — Plataforma de Metrologia de Qualidade de Software

**Input**: Design documents from `/specs/001-softmeter-plataforma-mvp/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Incluídas em todas as fases — a Constituição do projeto (Princípio II, NON-NEGOTIABLE)
exige testes unitários, de integração e E2E para toda funcionalidade nova, o que substitui o
padrão "tests opcionais" da geração de tasks.

**Organization**: Tasks agrupadas por user story (spec.md) para permitir implementação e teste
independentes de cada uma.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Pode rodar em paralelo (arquivos diferentes, sem dependência de tasks incompletas)
- **[Story]**: User story à qual a task pertence (US1–US7); ausente em Setup/Foundational/Polish
- Caminhos de arquivo exatos incluídos em cada descrição

## Path Conventions

- **Backend**: `src/backend/app/`, `src/backend/tests/{unit,integration}/`
- **Frontend**: `src/frontend/src/`, `src/frontend/tests/`
- **E2E**: `tests/e2e/` (na raiz do repositório, cruza as duas camadas — ver `plan.md`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: inicialização do projeto conforme a stack do ADR-003 / `plan.md`

- [X] T001 Criar esqueleto do projeto backend (pyproject.toml/requirements.txt, `src/backend/app/main.py` com bootstrap FastAPI vazio) per Project Structure do `plan.md`
- [X] T002 [P] Criar esqueleto do projeto frontend Vite+React 18+TypeScript em `src/frontend/` (package.json, vite.config.ts), reaproveitando `src/frontend/src/{components,pages,services}` já existentes
- [X] T003 [P] Configurar lint/format do backend (`ruff`, `mypy`) em `src/backend/pyproject.toml`
- [X] T004 [P] Configurar lint/format do frontend (ESLint + Prettier) em `src/frontend/.eslintrc.cjs` *(migrado em 19/11/2026 para `eslint.config.js` — T108)*
- [X] T005 [P] Escrever `docker-compose.yml` com serviços `postgres` (16), `redis`, `backend`, `celery-worker` e `frontend`
- [X] T006 [P] Criar esqueleto do workflow de CI em `.github/workflows/ci.yml` (jobs de lint, type-check e teste para backend e frontend)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: infraestrutura central que bloqueia todas as user stories — inclui autenticação
(FR-010 exige usuário autenticado em toda rota das demais stories) e o catálogo de métricas
(Princípio V exige a entrada do catálogo antes de qualquer exibição/cálculo de métrica)

**⚠️ CRITICAL**: nenhuma user story pode iniciar antes desta fase estar completa

- [X] T007 Configurar engine/sessão SQLAlchemy e framework de migrations Alembic em `src/backend/app/db/`
- [X] T008 [P] Criar modelo SQLAlchemy de Usuário em `src/backend/app/models/user.py`
- [X] T009 [P] Definir o catálogo fixo das 6 métricas (nome, unidade, fórmula, fonte bibliográfica, limites — ver `data-model.md`) em `src/backend/app/analysis/metrics_catalog.py`
- [X] T010 Implementar utilitários de hashing de senha (bcrypt) em `src/backend/app/core/security.py`
- [X] T011 Implementar emissão/validação de JWT (access + refresh token) em `src/backend/app/core/security.py` (depende de T010)
- [X] T012 Implementar dependency `get_current_user` (FastAPI `Depends`) em `src/backend/app/core/dependencies.py` (depende de T011)
- [X] T013 [P] Configurar app Celery + broker/result backend Redis em `src/backend/app/core/celery_app.py`
- [X] T014 Implementar endpoint `POST /api/v1/auth/register` em `src/backend/app/api/auth.py` (depende de T008, T010, T011)
- [X] T015 Implementar endpoint `POST /api/v1/auth/login` em `src/backend/app/api/auth.py` (depende de T014)
- [X] T016 Implementar endpoints `POST /api/v1/auth/refresh` e `POST /api/v1/auth/logout` em `src/backend/app/api/auth.py` (depende de T015)
- [X] T017 Conectar routers, CORS e exception handlers no bootstrap em `src/backend/app/main.py` (depende de T014–T016)
- [X] T018 [P] Configurar roteamento (React Router) e layout base em `src/frontend/src/App.tsx`
- [X] T019 [P] Implementar cliente de API (Axios com header de auth + refresh interceptor) em `src/frontend/src/services/apiClient.ts` (reaproveitado o `services/api.ts` já existente em vez de duplicar o arquivo)
- [X] T020 [P] Implementar componente `ProtectedRoute` (redireciona para login se não autenticado) em `src/frontend/src/components/ProtectedRoute.tsx`
- [X] T021 [P] Testes unitários dos utilitários de segurança (hash, JWT) em `src/backend/tests/unit/test_security.py`
- [X] T022 Testes de integração dos endpoints de autenticação em `src/backend/tests/integration/test_auth_api.py` (depende de T014–T016)

**Checkpoint**: fundação pronta — implementação das user stories pode começar

---

## Phase 3: User Story 1 - Cadastro de repositório e execução de análise automática (Priority: P1) 🎯 MVP

**Goal**: usuário cadastra um repositório GitHub público (Python/JS/TS) e dispara uma análise que
calcula e persiste as 6 métricas.

**Independent Test**: cadastrar a URL de um repositório público, disparar análise, confirmar que
um registro de Análise com 6 Medições é armazenado.

### Tests for User Story 1 ⚠️

> Escrever estes testes primeiro; devem falhar antes da implementação

- [X] T023 [P] [US1] Teste unitário do `GithubService` (linguagens via API, download/extração de zipball, HTTP mockado) em `src/backend/tests/unit/test_github_service.py`
- [X] T024 [P] [US1] Teste unitário do motor de métricas Radon (Python) + tree-sitter (JS/TS) para Complexidade Ciclomática/LOC/MI em `src/backend/tests/unit/test_metric_engine.py`
- [X] T025 [P] [US1] Teste unitário dos calculadores de Acoplamento e Score de Duplicação em `src/backend/tests/unit/test_coupling_duplication.py`
- [X] T026 [P] [US1] Teste unitário do leitor de artefatos de Cobertura de Testes (coverage.xml/lcov.info/badge, e caso "Não disponível") em `src/backend/tests/unit/test_coverage_reader.py`
- [X] T027 [P] [US1] Teste unitário do classificador de conformidade (valor × limites do catálogo) em `src/backend/tests/unit/test_conformity.py`
- [X] T028 [US1] Teste de integração dos endpoints de Repositórios, incluindo rejeição por linguagem (FR-002), duplicidade (FR-015) e repositório inacessível (FR-014) em `src/backend/tests/integration/test_repositories_api.py`
- [X] T029 [US1] Teste de integração dos endpoints de Análise (caminho síncrono e assíncrono 202, falha) em `src/backend/tests/integration/test_analyses_api.py`
- [X] T030 [US1] Teste E2E: cadastro de repositório + execução de análise pela UI real em `tests/e2e/cadastro_analise.spec.ts`

### Implementation for User Story 1

- [X] T031 [P] [US1] Criar modelo SQLAlchemy de Repositório em `src/backend/app/models/repository.py`
- [X] T032 [P] [US1] Criar modelos SQLAlchemy de Análise e Medição em `src/backend/app/models/analysis.py`
- [X] T033 [US1] Implementar `GithubService` (consulta `languages`, download e extração de zipball — ver `research.md` itens 1–2) em `src/backend/app/services/github_service.py` (depende de T031)
- [X] T034 [US1] Implementar adapter Radon (Python) e adapter tree-sitter (JS/TS) para Complexidade Ciclomática/LOC/MI em `src/backend/app/analysis/metric_engine.py` (depende de T009)
- [X] T035 [US1] Implementar calculador de Acoplamento (Instabilidade de Módulo) em `src/backend/app/analysis/coupling.py` (depende de T009)
- [X] T036 [US1] Implementar calculador de Score de Duplicação (shingling de tokens normalizados) em `src/backend/app/analysis/duplication.py` (depende de T009)
- [X] T037 [US1] Implementar leitor de artefatos de Cobertura de Testes em `src/backend/app/analysis/coverage_reader.py` (depende de T009)
- [X] T038 [US1] Implementar `ConformityService` (compara valor medido aos limites do catálogo e define status) em `src/backend/app/services/conformity_service.py` (depende de T034–T037)
- [X] T039 [US1] Implementar Celery task `run_analysis` (orquestra download, 6 métricas, persistência, e dispara caminho síncrono/assíncrono — ver `research.md` item 7) em `src/backend/app/workers/analysis_tasks.py` (depende de T033, T038) — implementado, porém sem cobertura de teste automatizado (0% no `pytest-cov`; caminho assíncrono não é exercitado pela suíte atual)
- [X] T040 [US1] Implementar endpoints de Repositório (`POST`/`GET`/`GET {id}`/`DELETE`) em `src/backend/app/api/repositories.py` (depende de T033)
- [X] T041 [US1] Implementar endpoints de Análise (`POST` disparo, `GET {id}` status/resultado) em `src/backend/app/api/analyses.py` (depende de T039)
- [X] T042 [P] [US1] Implementar página de cadastro/lista de repositórios em `src/frontend/src/pages/RepositoriesPage.tsx`
- [X] T043 [US1] Implementar serviço de disparo de análise + polling de status em `src/frontend/src/services/analysisService.ts` (depende de T042)

**Checkpoint**: User Story 1 completa e testável de forma independente (via API ou UI)

---

## Phase 4: User Story 2 - Visualização de métricas em dashboard estilo gauge metrológico (Priority: P1) 🎯 MVP

**Goal**: usuário visualiza a análise mais recente como 6 gauges metrológicos (valor, limites,
status de conformidade).

**Independent Test**: com 1 análise concluída, abrir o dashboard e ver os 6 gauges corretos.

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Teste unitário do componente `Gauge` (faixas de cor por status de conformidade) em `src/frontend/tests/Gauge.test.tsx`
- [X] T045 [US2] Teste de integração da `DashboardPage` (renderiza 6 gauges a partir de uma análise mock) em `src/frontend/tests/DashboardPage.test.tsx`
- [X] T046 [US2] Teste E2E: abrir dashboard após análise concluída e verificar os 6 gauges em `tests/e2e/dashboard_gauges.spec.ts`

### Implementation for User Story 2

- [X] T047 [P] [US2] Implementar componente reutilizável `Gauge` (Recharts; zonas verde/amarelo/vermelho conforme Princípio III) em `src/frontend/src/components/Gauge.tsx`
- [X] T048 [US2] Implementar `DashboardPage` consumindo `GET /repositories/{id}/analyses/{analysis_id}` e renderizando os 6 `Gauge` em `src/frontend/src/pages/DashboardPage.tsx` (depende de T047)

**Checkpoint**: User Stories 1 e 2 (MVP completo) funcionais

---

## Phase 5: User Story 3 - Histórico de análises e identificação de tendências (Priority: P2)

**Goal**: usuário consulta o histórico cronológico de análises e a tendência de cada métrica.

**Independent Test**: com 2+ análises do mesmo repositório, a tela de histórico mostra a lista
cronológica e a tendência (melhorando/piorando/estável) de uma métrica escolhida.

### Tests for User Story 3 ⚠️

- [X] T049 [P] [US3] Teste unitário do cálculo de tendência (compara as duas análises mais recentes) em `src/backend/tests/unit/test_trend_service.py`
- [X] T050 [US3] Teste de integração do endpoint de histórico `GET /repositories/{id}/analyses` (incl. `?metrica=`) em `src/backend/tests/integration/test_analyses_history_api.py`
- [X] T051 [US3] Teste E2E: histórico com múltiplas análises exibindo tendência em `tests/e2e/historico_tendencia.spec.ts`

### Implementation for User Story 3

- [X] T052 [P] [US3] Implementar `TrendService` (melhorando/piorando/estável por métrica) em `src/backend/app/services/trend_service.py`
- [X] T053 [US3] Implementar endpoint de histórico `GET /repositories/{id}/analyses` em `src/backend/app/api/analyses.py` (depende de T052)
- [X] T054 [P] [US3] Implementar `HistoryPage` com lista cronológica de análises em `src/frontend/src/pages/HistoryPage.tsx`
- [X] T055 [US3] Implementar componente `TrendChart` (Recharts, série temporal por métrica) em `src/frontend/src/components/TrendChart.tsx` (depende de T054)

**Checkpoint**: User Stories 1–3 funcionais

---

## Phase 6: User Story 4 - Geração de relatório técnico em PDF (Priority: P2)

**Goal**: usuário gera um relatório PDF rastreável (valor, fórmula, fonte, limites por métrica).

**Independent Test**: a partir de uma análise concluída, gerar o PDF e confirmar que todas as 6
métricas exibem definição completa.

### Tests for User Story 4 ⚠️

- [X] T056 [P] [US4] Teste unitário do `ReportBuilderService` (conteúdo inclui fórmula/fonte/limites de cada métrica) em `src/backend/tests/unit/test_report_builder.py`
- [X] T057 [US4] Teste de integração dos endpoints de Relatório (`analise_unica`, `historico_completo`, 422 sem análise concluída) em `src/backend/tests/integration/test_reports_api.py`
- [X] T058 [US4] Teste E2E: gerar e baixar relatório PDF a partir do dashboard em `tests/e2e/relatorio_pdf.spec.ts`

### Implementation for User Story 4

- [X] T059 [P] [US4] Criar modelo SQLAlchemy de Relatório em `src/backend/app/models/report.py`
- [X] T060 [US4] Implementar `ReportBuilderService` (ReportLab, usando o catálogo de métricas — ver `research.md` item 8) em `src/backend/app/services/report_service.py` (depende de T009, T059)
- [X] T061 [US4] Implementar endpoints `POST .../reports` e `GET .../reports/{id}/download` em `src/backend/app/api/reports.py` (depende de T060)
- [X] T062 [US4] Adicionar botão "Gerar relatório" e link de download no dashboard em `src/frontend/src/pages/DashboardPage.tsx` (depende de T048, T061)

**Checkpoint**: User Stories 1–4 funcionais

---

## Phase 7: User Story 5 - Autenticação de usuários (Priority: P3)

**Goal**: visitante cria conta, faz login e só acessa seus próprios dados.

**Nota de dependência**: os primitivos de backend de autenticação (modelo de Usuário, hashing,
JWT, endpoints `/auth/*`) já foram implementados na Phase 2 (Foundational), pois FR-010 exige
autenticação em toda rota usada pelas demais user stories. Esta fase cobre as telas e o
comportamento de redirecionamento exigidos pelos critérios de aceite da US5.

**Independent Test**: um novo visitante se cadastra, faz login, e só vê os repositórios que ele
próprio cadastrou.

### Tests for User Story 5 ⚠️

- [X] T063 [P] [US5] Teste de integração garantindo isolamento de dados entre contas (FR-011, SC-006) em `src/backend/tests/integration/test_data_isolation.py`
- [X] T064 [US5] Teste E2E: cadastro, login e redirecionamento ao acessar rota protegida sem autenticação em `tests/e2e/autenticacao.spec.ts`

### Implementation for User Story 5

- [X] T065 [P] [US5] Implementar `LoginPage` em `src/frontend/src/pages/LoginPage.tsx`
- [X] T066 [P] [US5] Implementar `RegisterPage` em `src/frontend/src/pages/RegisterPage.tsx`
- [X] T067 [US5] Integrar `ProtectedRoute` com redirecionamento para login nas rotas de repositórios/dashboard/histórico/relatório em `src/frontend/src/App.tsx` (depende de T020, T065, T066)

**Checkpoint**: todas as user stories (US1–US5) funcionais

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: qualidade transversal exigida pela constituição (Princípios I e IV)

- [X] T068 [P] Configurar gate de cobertura ≥80% no CI (`pytest-cov` no backend, Jest no frontend) em `.github/workflows/ci.yml`
- [X] T069 [P] Teste de performance validando análise síncrona em até 10s p95 (Princípio IV) em `src/backend/tests/integration/test_analysis_performance.py`
- [X] T070 [P] Endurecimento de segurança: validação de input (formato de URL, tamanho de payload) e rate limiting básico em `src/backend/app/main.py`
- [X] T071 [P] Atualizar `README.md` e `specs/001-softmeter-plataforma-mvp/quickstart.md` com instruções finais da stack FastAPI
- [X] T072 Executar a validação manual completa descrita em `quickstart.md` — validado via a suíte Playwright (T030/T046/T051/T058/T064) rodando contra a aplicação real (backend + frontend); executado localmente com SQLite em vez de `docker compose up` (equivalente para os fins desta validação, já que os modelos não usam tipos específicos do Postgres — ver `tests/e2e/README.md`). *(Nota de 2026-11-05, após revisão por pares no PR #75: SQLite não é 100% equivalente ao PostgreSQL — UUID e timezone — e isso já exigiu um workaround em `auth.py`. As suítes E2E dos PRs #81, #83 e #84 foram executadas contra a stack Docker completa, com PostgreSQL.)*

---

## Phase 9: Pós-MVP — entregas posteriores à v2.0 do RFC *(registradas retroativamente em 2026-11-05; atualizadas em 2026-11-17)*

**Purpose**: rastrear no `tasks.md` o que foi entregue depois do MVP (US1–US5) e o que ficou em aberto.

- [X] T073 [US6] Recuperação de senha via e-mail (ADR-005): modelo `PasswordResetToken` + migration, endpoints `forgot-password`/`reset-password`, `EmailService` (Resend com fallback de log) e telas `ForgotPasswordPage`/`ResetPasswordPage` — PR #78
- [X] T074 [US6] Endurecimento da recuperação após revisão por pares: envio do e-mail em task Celery (elimina side-channel de timing) e `/reset-password` na janela de rate limit — PR #79
- [X] T075 Ler a cobertura de testes do artifact do GitHub Actions do repositório analisado (ADR-004) — commit `13130fa`
- [X] T076 Seguir sem token quando o `GITHUB_TOKEN` é rejeitado pelo GitHub (401), em vez de HTTP 500 — PR #82
- [X] T077 [P] Redesign visual do frontend (identidade azul, acessibilidade) e tema escuro azul-navy com bordas luminosas — PRs #81 e #83
- [X] T078 [US7] Página inicial pública de apresentação, com tutorial em carrossel, e `tests/e2e/home.spec.ts` — PR #84
- [X] T083 Revisão geral da documentação contra o código (RFC-001 v2.1, ADRs, C4, README, CONTRIBUTING, specs) e correção da data da revisão por pares — PRs #85 e #86
- [X] T084 Revisão por pares (Sandro Machiniski, issues #90–#100): sessão e senha longa — revogação por `token_version`, refresh só em cookie, limite de 72 bytes (ADR-006, #95/#96) — PR #101
- [X] T085 Recusar iniciar em produção com configuração insegura e criar o `docker-compose.prod.yml` (ADR-007, #97) — PR #102
- [X] T086 Rate limit compartilhado (memória/Redis), mais rotas cobertas, IP atrás de proxy e limite de corpo contado em bytes (ADR-008, #98) — PR #103
- [X] T087 Limites de tamanho, tempo e memória ao baixar e analisar repositórios de terceiros (ADR-009, #99) — PR #104
- [X] T088 Corretude do acoplamento, da duplicação e do LOC (ADR-010, #92/#93/#94) — PR #105
- [X] T089 Escopo dos arquivos analisados (sem testes/gerados/minificados) e cobertura determinística (ADR-011, #100) — PR #106
- [X] T090 Escopo visível no dashboard e no PDF, cobertura de monorepo e `extends` do tsconfig (ADR-012) — PR #107
- [X] T091 Erros temporários do GitHub (cota e indisponibilidade) não bloqueiam o repositório nem travam a análise (ADR-013, #90/#91) — PR #108
- [X] T092 Logo das telas de autenticação volta à página inicial (PR #109); status da métrica no gráfico do histórico e botão de voltar ao dashboard (PR #110)
- [X] T093 Excluir repositório com relatórios (cascade, incl. PDFs) e seguir redirecionamento do GitHub — PR #111; cadastro acompanha a renomeação do repositório (ADR-014, `github_id`) — PR #112
- [X] T094 [US1] Confirmação em janela secundária ao excluir repositório com análises (FR-020), com `tests/e2e/exclusao_repositorio.spec.ts` — PR #113
- [X] T095 Logout revoga a sessão pelo cookie do refresh token, mesmo com o access token expirado; idempotente (ADR-006, atualização de 17/11/2026) — PR #114
- [X] T096 Contratos de repositórios, análises e relatórios alinhados à API real (PR #115) e correção das análises que falham sem data de término, com o histórico exibindo "Falhou" e o motivo (FR-022, ADR-013) — PR #116
- [X] T097 Revisão geral da documentação (README, `.env.example`, specs, contratos, C4, ADRs, RFC-001) contra o código, em 17/11/2026
- [X] T098 [US4] Laudo PDF reformulado: identidade visual, índice e medidores por métrica, comparação com a análise anterior, o que falta para Conforme, limites com o sentido correto (`≥` em cobertura/manutenibilidade), gráficos de evolução e matriz de análises no histórico, rodapé "Página X de Y" — `report_service.py`, `report_theme.py`, `report_charts.py`
- [X] T101 Revisão geral de 18/11/2026 — grupo 3: volume dos PDFs no compose de produção, imagem `prod` não-root sem extras de teste, `requirements.txt` fixo + `npm ci`, `npm audit fix`, Dependabot, workflow de auditoria e timeout no Redis do limitador (ADR-007)
- [X] T103 Atualização de `react-router-dom` 7, `vite` 7, `@vitejs/plugin-react` 5 e `@typescript-eslint` 8 — `npm audit` do frontend zerado (ADR-007)
- [X] T099 Revisão geral de 18/11/2026 — grupo 1: CORS nos erros 429/413, e-mail sem distinção de caixa, repositório sem funções e leitura de cobertura robusta — PR #120
- [X] T100 Revisão geral de 18/11/2026 — grupo 2: análises presas viram `falhou` (`stale_analyses.py`), polling limitado e cancelável, lista de repositórios mantém dashboard/histórico após uma falha e permite reanalisar repositório inacessível, worker descarta resultado de repositório excluído — PR #121
- [X] T102 Revisão geral de 18/11/2026 — grupo 4: histórico e lista de repositórios sem consulta por item (`selectinload` e função de janela), varredura de arquivos com poda (`os.walk`) e em ordem estável, cadastro com URL normalizada e duplicata sem distinção de caixa, `token_version` atômico, limpeza de tokens de redefinição e resposta do GitHub sem `size` tratada
- [X] T106 Revisão geral de 18/11/2026 — PR C: uma análise em andamento por repositório (409, índice único parcial) e teto de análises síncronas simultâneas (fila quando lotado) — ADR-008
- [X] T105 Revisão geral de 18/11/2026 — PR B: `/forgot-password` só enfileira (resposta independente da conta, sem consulta ao banco), limite de 3 pedidos por conta/hora e limpeza de tokens antigos (ADR-005)
- [X] T104 Revisão geral de 18/11/2026 — PR A: pastas ambíguas (`build`, `dist`, `out`, `target`, `coverage`, `env`) avaliadas por contexto, acoplamento indefinido também com um módulo só e média do Índice de Manutenibilidade ponderada por linhas (ADR-015)
- [X] T107 Triagem do Dependabot (19/11/2026): Vite 8 e `@vitejs/plugin-react` 6 adotados e testados com a E2E completa; `.dockerignore` do frontend; `dependabot.yml` ignora o que está fora dos limites do projeto; CI constrói o frontend (ADR-007)
- [X] T108 Migração do frontend para o ESLint 9 (formato flat, `eslint.config.js`) com `typescript-eslint` 8 e `eslint-plugin-react-hooks` 5; mesmas regras de antes, verificadas com um arquivo de sonda
- [X] T109 `eslint-plugin-react-hooks` 7 (preset `flat.recommended`): `DashboardPage` e `RepositoriesPage` deixam de chamar `setState` direto em efeitos (ADR-007)
- [X] T110 ESLint 10 (`eslint` e `@eslint/js` 10) sem mudança na configuração; as mesmas regras confirmadas com um arquivo de sonda (ADR-007)
- [X] T111 `ruff` 0.17 (conjunto de regras padrão maior): `datetime.UTC`, imports ordenados, `noqa` obsoletos removidos, `SIM102`/`RUF059`/`PLW1510` corrigidos; B008 do `Depends` do FastAPI configurado como esperado e FLY002/RUF012 liberados só nos testes (`pyproject.toml`)
- [X] T112 Roteiro de deploy público na AWS (`docs/deploy/roteiro-deploy-aws.md`): arquitetura em EC2 + Caddy + Route 53, decisões prévias, passos, verificação, backup e evolução
- [X] T113 Executar o deploy público seguindo o roteiro (Caddy no compose de produção, servidor, DNS/HTTPS, verificação) e registrar o resultado em um ADR
- [X] T114 Infra de produção: Caddy (HTTPS automático, frontend estático e `/api` no mesmo domínio) no `docker-compose.prod.yml`, `scripts/deploy.sh`, `packaging` nas dependências de execução (o worker não subia na imagem `prod`) e job de CI que constrói a imagem de produção (ADR-007)
- [X] T115 Entrega contínua sem OIDC (a conta não tem os recursos avançados): `deploy.yml` com usuário IAM de privilégio mínimo (só SSM na instância) e environment `production`; ADR-016 registra o deploy na AWS
- [X] T116 Operação do servidor concluída em 25/11/2026: Budget de US$ 25 com e-mail verificado, Elastic IP associado, Security Group só com 80/443, crédito standard, backup semanal do EBS (Lifecycle Manager) + snapshot manual, restauração testada, alarme de falha de status com aviso por e-mail (SNS), swap de 2 GB e atualizações automáticas conferidos (roteiro, seções 9 e 12)
- [ ] T117 Desligar a infraestrutura da AWS depois da banca: apagar o usuário IAM `softmeter-github-deploy` e a chave, a instância, o disco, o Elastic IP, os snapshots (inclusive o manual) e a política do Lifecycle Manager, o alarme e o tópico SNS; o prazo da conta gratuita termina em 19/05/2027
- [X] T119 Triagem do Dependabot (25/11/2026): `@testing-library/react` 16 adotado; fechados `jest-environment-jsdom` 30, Babel 8 (parcial) e recharts 3, e ignorados no `dependabot.yml`. Migração do recharts 3 (com `pointerEvents: 'none'` nas faixas do TrendChart e a E2E completa) e do Babel 8 (em bloco) ficam para depois da entrega
- [ ] T118 Publicar o registro DMARC no DNS (Registro.br): TXT `_dmarc` com `v=DMARC1; p=none;`, para melhorar a entrega do e-mail de recuperação de senha, que caiu em lixo eletrônico no Outlook em 25/11/2026 (DKIM e SPF/MX do subdomínio `send` já existem); depois, repetir o teste com uma caixa de terceiros
- [X] T120 Observabilidade com Prometheus e Grafana (ADR-017, 29/11/2026): `GET /metrics` na API (HTTP por rota + análises por status, usuários, repositórios, relatórios e fila do Celery), Prometheus e Grafana no `docker-compose.prod.yml` com painel provisionado por arquivos, Grafana em `/grafana/` com login obrigatório e senha gerada no servidor, Prometheus e `/metrics` sem exposição à internet; testes em `tests/unit/test_metrics.py`; monitoramento externo agendado (`monitoramento.yml`) e rotação de logs
- [X] T079 Domínio `softmeter.com.br` registrado e verificado no Resend (DKIM e SPF/MX do subdomínio `send`); o e-mail de recuperação de senha foi entregue a uma caixa de terceiros (Outlook) em 25/11/2026 e a redefinição funcionou, mas caiu em lixo eletrônico: falta o registro DMARC no DNS (roteiro, seção 8)
- [ ] T080 Revisão das métricas solicitada na orientação de 15/09/2026 — escopo a definir com o orientador. *(Nota de 2026-11-17: a revisão por pares do Sandro já corrigiu a corretude e o escopo das métricas — T088 a T090, ADR-010 a ADR-012 — e ajustou o texto de fórmula do catálogo; os limites de especificação continuam os de 25/06/2026.)*
- [ ] T081 Se a suíte E2E passar a rodar no CI, propagar o `GITHUB_TOKEN` a ela para não esbarrar no limite anônimo de 60 req/h (comentário do PR #75)
- [ ] T082 Deploy em ambiente público (marco M10 do RFC-001)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências — pode iniciar imediatamente
- **Foundational (Phase 2)**: depende do Setup — bloqueia todas as user stories (inclui auth e catálogo de métricas)
- **User Stories (Phase 3–7)**: todas dependem da Foundational
  - US1 (P1) e US2 (P1) formam o MVP demonstrável (análise + dashboard)
  - US3 e US4 (P2) dependem de já existirem análises concluídas (produzidas pela US1)
  - US5 (P3) depende apenas da Foundational para o backend; a fase 7 adiciona somente as telas
- **Polish (Phase 8)**: depende de todas as user stories desejadas estarem completas

### User Story Dependencies

- **US1 (P1)**: depende apenas da Foundational
- **US2 (P1)**: depende da Foundational e dos dados produzidos pela US1 (uma análise concluída) para ser demonstrada, mas seu código (componente `Gauge`, `DashboardPage`) pode ser desenvolvido em paralelo com a US1 usando dados mockados
- **US3 (P2)**: depende de US1 (precisa de análises históricas) e do componente de gráfico ser compatível com a UI da US2
- **US4 (P2)**: depende de US1 (precisa de uma análise concluída) e do catálogo de métricas (Foundational)
- **US5 (P3)**: backend já coberto na Foundational; a UI desta fase pode ser construída em paralelo com US1–US4

### Within Each User Story

- Testes (unit + integração) são escritos antes da implementação e devem falhar primeiro
- Modelos antes de serviços; serviços antes de endpoints; endpoints antes da integração de frontend
- Teste E2E da story só passa após toda a cadeia backend+frontend da story estar implementada

### Parallel Opportunities

- Todas as tasks `[P]` de uma mesma fase podem rodar em paralelo entre si
- Todos os testes `[P]` de uma user story podem ser escritos em paralelo antes da implementação
- US2, US3, US4 e US5 podem ser desenvolvidas em paralelo por pessoas diferentes depois que US1 expõe os endpoints de Análise (contrato estável), desde que usem dados mockados onde a dependência ainda não estiver pronta

---

## Parallel Example: User Story 1

```bash
# Testes da User Story 1 em paralelo:
Task: "Teste unitário do GithubService em src/backend/tests/unit/test_github_service.py"
Task: "Teste unitário do motor de métricas em src/backend/tests/unit/test_metric_engine.py"
Task: "Teste unitário de acoplamento/duplicação em src/backend/tests/unit/test_coupling_duplication.py"
Task: "Teste unitário do leitor de cobertura em src/backend/tests/unit/test_coverage_reader.py"
Task: "Teste unitário do classificador de conformidade em src/backend/tests/unit/test_conformity.py"

# Modelos da User Story 1 em paralelo:
Task: "Criar modelo Repositório em src/backend/app/models/repository.py"
Task: "Criar modelos Análise e Medição em src/backend/app/models/analysis.py"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Completar Phase 1: Setup
2. Completar Phase 2: Foundational (CRÍTICO — bloqueia todas as stories)
3. Completar Phase 3: User Story 1 (cadastro + análise)
4. Completar Phase 4: User Story 2 (dashboard de gauges)
5. **PARAR e VALIDAR**: testar US1+US2 de forma independente (cadastrar repo real, ver gauges)
6. Demo/deploy do MVP

> Embora o teste de independência da US1 (definido em `spec.md`) seja satisfeito apenas com a
> API, o valor demonstrável do MVP do TCC exige visualizar o resultado — por isso o MVP sugerido
> aqui é US1+US2 (ambas P1), não apenas US1.

### Incremental Delivery

1. Setup + Foundational → base pronta
2. US1 + US2 → MVP demonstrável (Demo/Deploy)
3. US3 → adiciona histórico/tendências (Demo/Deploy)
4. US4 → adiciona relatório PDF (Demo/Deploy)
5. US5 → adiciona telas de autenticação completas (Demo/Deploy)
6. Polish → qualidade transversal (cobertura, performance, segurança)

---

## Notes

- `[P]` = arquivos diferentes, sem dependências entre si
- `[Story]` mapeia a task à user story correspondente para rastreabilidade
- Verificar que os testes falham antes de implementar
- Fazer commit após cada task ou grupo lógico de tasks
- Parar em qualquer checkpoint para validar a story isoladamente
- O catálogo de métricas (T009) é o gate do Princípio V: nenhuma task de implementação de
  métrica (T034–T037) ou de exibição (T047, T060) pode ser concluída sem T009 já estar pronta
