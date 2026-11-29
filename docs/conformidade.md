# Conformidade: LGPD, acessibilidade, licenças e segurança

Como o SoftMeter trata as normas indicadas nas [Normas e Regulamentações do Portfólio](https://github.com/CatolicaSC-Portfolio/The-Portfolio-Playbook/blob/main/documentation/normas.md).
Cada item aponta onde a medida está no código ou nos documentos, e os limites conhecidos estão declarados no fim.

## 1. LGPD — Lei nº 13.709/2018

### Dados pessoais tratados

| Dado | Finalidade | Onde fica | Observação |
|---|---|---|---|
| E-mail | Identificar a conta e enviar o link de recuperação de senha | Tabela `users` (`models/user.py`) | Normalizado em minúsculas (migration `8d2e41b7c3a0`) |
| Senha | Autenticação | `users.password_hash` | **Nunca** guardada em texto: hash bcrypt (`core/security.py`) |
| URLs de repositórios públicos do GitHub, resultados de análise e relatórios PDF | Funcionalidade principal (medir métricas de qualidade) | `repositories`, `analyses`, `measurements`, `reports` e arquivos PDF no volume `generated_reports` | Pertencem ao usuário que os criou; ninguém mais os acessa (`_get_owned_repository`, teste `test_data_isolation.py`) |
| Token de recuperação de senha | Redefinir a senha | `password_reset_tokens.token_hash` | Só o **hash** é guardado; expira em 60 minutos e é de uso único |
| Cookie de sessão (refresh token) | Manter o login | Navegador do usuário | `HttpOnly`, `Secure`, `SameSite=Lax`; é o único cookie, estritamente necessário (não há rastreamento nem anúncios) |

Não são coletados dados sensíveis (art. 5º, II), dados de menores, localização, nem se usam ferramentas de análise de comportamento de terceiros.

### Princípios aplicados (art. 6º)

- **Finalidade e necessidade:** só e-mail e senha são pedidos; nada além do necessário para autenticar e recuperar a conta.
- **Segurança (art. 46):** HTTPS obrigatório com HSTS (Caddy), bcrypt, JWT de curta duração (15 min) com revogação por `token_version` (ADR-006),
  rate limit em login, cadastro e recuperação de senha (ADR-008), resposta idêntica para e-mail existente ou não (evita enumeração de contas),
  configuração de produção que **recusa subir** com segredos padrão (ADR-007), banco e Redis sem portas expostas à internet,
  backups semanais do disco.
- **Livre acesso e eliminação (arts. 9º e 18):** o usuário vê todos os seus dados no próprio painel e pode **excluir cada repositório**, o que remove em cascata
  análises, medições e relatórios, inclusive os **arquivos PDF** do disco (`api/repositories.py`, `delete_repository`).
- **Não discriminação e transparência:** os cálculos das métricas são determinísticos e documentados (fórmula e fonte de cada uma no catálogo
  `analysis/metrics_catalog.py` e no relatório); não há decisão automatizada sobre pessoas.

### Operadores e transferência internacional (art. 33)

- **Amazon Web Services (região us-east-2, EUA):** hospedagem do servidor e do banco.
- **Resend:** envio do e-mail de recuperação de senha (domínio próprio verificado, SPF e DKIM).
- **GitHub:** o sistema consulta a API pública do GitHub com um token do próprio servidor; nenhum dado do usuário é enviado ao GitHub além do nome do repositório consultado.

### Limites conhecidos (versão acadêmica)

- Não há ainda um botão de **excluir a conta** (apenas dos repositórios); o pedido de exclusão total é atendido pelo contato do responsável.
- Não há tela com Política de Privacidade e Termos de Uso; este documento é a descrição pública do tratamento. Em um produto comercial, seriam publicados na interface, com registro de consentimento.
- **Responsável pelo tratamento / contato:** Diego Cunha — dc811cunha@gmail.com.

## 2. Acessibilidade — WCAG 2.1

Medidas já aplicadas na interface (React + Tailwind):

- Documento em português (`<html lang="pt-BR">`).
- Navegação semântica e nomeada (`<nav aria-label="Principal">`, links com `aria-label`; `components/AppLayout.tsx`, `AuthLayout.tsx`).
- Componentes com estado anunciado (alertas, carrossel com `aria-label`, botões e campos rotulados; `components/ui/`).
- Foco visível e navegação por teclado nos controles (`focus-visible`), e diálogo de confirmação de exclusão (`ConfirmDialog`).
- Mensagens de erro e carregamento mostradas ao usuário em todas as telas (esqueletos de carregamento, alertas).
- Responsividade (layout adaptável a celular e desktop) e contraste definido no tema do Tailwind.

Limites: não foi feita auditoria formal (leitor de tela e verificação automatizada de contraste em todas as telas); fica como evolução.

## 3. Licenças de terceiros e do projeto

- **Licença do projeto:** MIT (`LICENSE` na raiz).
- **Dependências:** apenas bibliotecas de código aberto com licenças permissivas ou de uso livre (FastAPI/Starlette, SQLAlchemy, Pydantic, Celery, Radon, tree-sitter, ReportLab para o PDF,
  React, Vite, Tailwind, Recharts, Axios…). Versões fixadas em `src/backend/requirements.txt` e `src/frontend/package-lock.json`.
- **Atualização e auditoria:** Dependabot e `pip-audit`/`npm audit` semanais (`.github/workflows/audit.yml`) apontam versões com vulnerabilidades conhecidas.
- **Código e texto próprios:** o projeto é de autoria do aluno; assistentes de IA foram usados como ferramenta de apoio, com revisão e domínio do resultado (regra do Playbook).

## 4. Desenvolvimento seguro — OWASP Top 10

| Risco | Como é tratado |
|---|---|
| A01 Quebra de controle de acesso | Posse validada em toda rota de dados (`_get_owned_repository`); 404 para recurso alheio |
| A02 Falhas criptográficas | bcrypt, JWT HS256 com segredos obrigatórios e longos em produção, HTTPS + HSTS, cookie `Secure` |
| A03 Injeção | ORM com parâmetros; validação Pydantic nas entradas; React escapa saídas (sem `dangerouslySetInnerHTML`) |
| A04 Design inseguro | ADRs de segurança (005–009); limites de custo da análise (tamanho, tempo, arquivos) contra abuso |
| A05 Configuração incorreta | Validador de configuração de produção; só 80/443 abertas; imagem de produção sem root; cabeçalhos `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` |
| A06 Componentes vulneráveis | Dependabot, `pip-audit`, `npm audit`, SonarCloud |
| A07 Falhas de autenticação | Rate limit, revogação de sessão, expiração do token de recuperação, tempo de resposta equalizado no login |
| A08 Integridade de software | CI obrigatório antes do merge, branch `main` protegida, deploy somente pelo pipeline com credencial de privilégio mínimo (ADR-016) |
| A09 Falhas de log e monitoramento | Ver [observabilidade.md](observabilidade.md) |
| A10 SSRF | A aplicação só consulta o GitHub; a URL é validada (`parse_repo_url`) e o host é fixo |
