# Plano de Evolução — Sales-Profitability-Intelligence

> Documento vivo, revisado semanalmente. Última revisão: 2026-12-28.
> Regra central: nenhuma mudança entra sem estar ligada a um objetivo desta página e sem manter ou melhorar as métricas da seção 2.

## 1. Identidade do projeto

- **Propósito:** case de Dados e BI que mostra quanto da receita sobrevive a descontos, devoluções, CMV, frete e taxas (margem de contribuição) por produto, cliente e canal, com trilha completa do número: gerador sintético → contratos Pandera → PostgreSQL raw/staging/analytics → reconciliação Python × SQL × DAX → Power BI (PBIP/TMDL) e vitrine Next.js que lê só snapshots agregados conferidos por SHA-256.
- **Tipo:** pipeline de dados + warehouse + modelo Power BI + web app estático de vitrine.
- **Stack:**
  - Python ≥ 3.12 (CI em 3.12 e 3.13): pandas 3.0.6, Pandera 0.34.1, SQLAlchemy 2.1.9, psycopg 3.3.9, python-dotenv 1.2.4, jsonschema 4.26.0; pytest 9.1.1, pytest-cov 7.1.0, Ruff 0.16.10, mypy 2.4.1 + pandas-stubs 3.0.5 (`requirements.lock.txt`);
  - PostgreSQL 17 (`postgres:17-alpine` com digest) e pgAdmin 9 opcional (Docker Compose);
  - Power BI PBIP com páginas PBIR e modelo TMDL em `powerbi/project/`;
  - `web/`: Next.js 16.5.3, React 19.3.1, Recharts 3, Tailwind CSS 4.3.5, TypeScript 5.9.3, ESLint 9.39.5 + `eslint-config-next` 16.5.3, Playwright 1.66.0, Prettier 3.10.3; Node 22 no CI e na Vercel (`nodeVersion` 22.x, conferido em 2026-11-30).
- **Gerenciador de pacotes:** pip com `requirements.lock.txt` (pins exatos; `requirements.txt` com faixas) e npm (`web/package-lock.json`, ranges com `^` no `package.json`).
- **Deploy:** Vercel, projeto `inteligence-bi`, Root Directory `web`; produção em https://vendas.matheusdev.tech (smoke de 2026-12-25, B5; o endereço `inteligence-bi-tau.vercel.app` segue no README e em `docs/web-release.md`). Visibilidade **pública** segundo a API do GitHub em 2026-12-07, 2026-12-14, 2026-12-21 e 2026-12-28 (as revisões anteriores registravam privado; ver seção 9). CI do GitHub só sob demanda (`workflow_dispatch`) desde 2026-11-06, por decisão FinOps do dono.
- **Estrutura:**
  - `src/` — `ingestion`, `validation` (Pandera, qualidade, reconciliação), `transformation` (dimensões, vendas, métricas financeiras), `database` (conexão, loader, lease de sessão), `analytics` (insights, simulador, publicação recuperável, export web), `pipeline.py`;
  - `sql/` — DDL e views analíticas; `scripts/` — gerador de dados, DDL, Power BI, export web, checagens;
  - `tests/` — 14 arquivos (unitários e 5 de integração PostgreSQL marcados `integration`); `web/tests/` com 3 specs Playwright;
  - `powerbi/` — projeto PBIP e documentação DAX/Power Query; `docs/` — arquitetura, ADRs 001–006, dicionário; relatórios e planos antigos em `docs/history/`;
  - `web/` — `app/` (`/` e `/methodology`, esta com os arquivos do snapshot ativo e seus SHA-256), `components/`, `lib/` (validação do manifesto e formatação), `public/data/snapshots/` (dois snapshots), `tests/` (`showcase`, `parity`, `snapshot-files`);
- **Comandos:** install `pip install -r requirements.lock.txt` · `cd web && npm ci` · dev `npm run dev` · lint `ruff check . && ruff format --check .` · `npm run lint` · typecheck `npm run typecheck` · `mypy` (config em `pyproject.toml`) · test `pytest -m 'not integration'` / `RUN_DB_TESTS=1 pytest --cov=src` (PostgreSQL isolado) / `npx playwright test` · build `npm run build`; pipeline `python -m src.pipeline`.

## 2. Estado atual (baseline)

| Verificação | Comando | Resultado | Data |
| --- | --- | --- | --- |
| Instalação | `python3.13 -m venv .venv && pip install -r requirements.lock.txt` · `npm ci` (npm 11.21.3) | PASS · PASS; `pip check` limpo | 2026-12-28 |
| Lint | `ruff check .` · `ruff format --check .` · `npm run lint` · `npm run format:check` | PASS · PASS (86 arquivos) · PASS · PASS | 2026-12-28 |
| Typecheck | `npm run typecheck` · `mypy` | PASS · PASS (0 erros em 24 arquivos de `src/`) | 2026-12-28 |
| Testes | `pytest -m 'not integration' -q -W error::DeprecationWarning` · `RUN_DB_TESTS=1 pytest` | 141 passando / 0 falhando (3.13; +47 vindos dos PRs #6–#10 do Power BI) · 146 passando com integração em PostgreSQL 16 local descartável (papel dono do cluster, autenticação `trust`) | 2026-12-28 |
| Cobertura | `pytest --cov=src` | 85% só com unitários (738 statements, 109 sem cobertura) · 94% com integração (47 sem cobertura) | 2026-12-28 |
| Checagens de dados | `generate_source_ddl.py --check` · `verify_powerbi.py` | PASS · PASS (`desktop_dax_validation: false`; TMDL e DAX no Desktop ficam a cargo do job Windows e do dono) | 2026-12-28 |
| Testes e2e | `npm run test:e2e` | PASS, 8/8 (desktop + mobile), Google Chrome do sistema via `PLAYWRIGHT_CHANNEL=chrome` e build `next build --webpack` com fontes simuladas | 2026-12-28 |
| Build | `npm run build` | PASS só com `next build --webpack` + `NEXT_FONT_GOOGLE_MOCKED_RESPONSES` (Google Fonts bloqueado no ambiente); build real a cargo do CI/Vercel | 2026-12-28 |
| Acessibilidade | axe-core 4.14.1 (WCAG 2.2 AA + best practices) em `/` e `/methodology`, 320/768/1280 px | 0 violações nas 6 combinações (não remedido neste ciclo) | 2026-11-23 |
| Lighthouse mobile (local) | Lighthouse 13.6.0 em `next start` local, build com fontes simuladas | `/`: Perf 73 · A11y 100 · BP 96 · SEO 60; `/methodology`: 79 · 100 · 96 · 60 (não remedido neste ciclo) | 2026-11-23 |
| Vulnerabilidades (audit) | `pip-audit -r requirements.lock.txt` · `npm audit` | Python 0 · web 0 (árvore completa e `--omit=dev`) | 2026-12-28 |
| CI no GitHub | API do GitHub (Actions e status) | workflow só sob demanda; run manual verde em `b905a25` (2026-12-26); status do `509fd01` = Vercel `success`; nenhum PR aberto | 2026-12-28 |
| Desempenho do pipeline | `python scripts/measure_baseline.py` (40.000 pedidos, 2.000 clientes, 200 produtos, seed 42) | mediana de 3 rodadas (mín–máx): total 91,6 s (71,2–136,6) · carga no banco 55,5 s (40,5–84,1) · lock retido 71,3 s (53,9–99,1) · construção da fato 15,7 s (12,9–28,6) · pico de memória 806 MiB; reconciliação aprovada nas 3 | 2026-12-25 |

Observações:
- 2026-12-28: suíte verde sem mudança de código; os PRs #6–#10 do dono (Power BI: colunas monetárias em decimal fixo, desconto explícito no simulador, filtros sincronizados, rótulos e ordem de teclado, layout mobile) trouxeram 47 testes unitários novos, com cobertura mantida em 85% / 94%. Nenhum item elegível: os abertos de O1 (B7, B9, B20) e O3 (purga do histórico) dependem de decisão do dono, B19 (O4) exige medição em produção ou no CI, e B16/B27/B31 pertencem a O5, monitorado. `@playwright/test` 1.66.1 também fica fora por O5 estar monitorado. Nenhuma feature: nenhuma aprovada; F4 repetiria em CSV a verificação já entregue pela F6 e F2/F3 dependem da decisão de design pendente.
- 2026-12-25: primeira medição do pipeline, em contêineres descartáveis (Python 3.13.16 e PostgreSQL 17, digest do CI) no Docker Desktop de uma máquina Windows com 16 CPUs lógicas. A carga (`load_snapshot`) ocupa 57–62% do total e a fato, 17–21%. Tamanhos: fontes 9,07 MB, exports 14,47 MB, snapshot web 63,2 kB em 5 arquivos. A variação entre rodadas é alta e atinge também a geração de dados, que não usa o banco (3,2–7,0 s); usar como ordem de grandeza, não como limiar de regressão. Tempo de build e bytes transferidos pela web não foram medidos.
- 2026-12-21: release de segurança do Next.js publicado em 2026-12-15 (16.5.2; 5 high e 3 medium) e aplicado no lock pela 16.5.3 (backport de 2026-12-17), fechando B26. A vitrine é estática, sem Server Actions, Route Handlers nem imagens enviadas por terceiros, o que reduz a exposição prática. O `npm audit` abriu com 1 moderate em `semver` (GHSA-rfgr-cjwv-66j6, só dev), corrigido no lock. `@playwright/test` 1.66.1 (17/12) fica para o próximo ciclo. Integração rodada em PostgreSQL 16 local descartável (99/99). Os 5 rascunhos de B2 continuam no índice de um repositório público, sem decisão do dono.
- 2026-12-14: Next.js 16.5.1 (patch de 2026-12-07) e demais patches dentro dos ranges aplicados só no lock (B28). O release de segurança do Next.js anunciado para 2026-12-15 ainda não saiu nesta revisão (B26 segue aberto). Com `npm` 10 o `npm update` removia os campos `libc` do lock gerado pelo npm 11; a atualização foi refeita com npm 11.21.3, diff só de versões. Integração voltou a rodar fora do CI (99/99). B19 não executado: a meta exige medição em produção ou no CI, `*.vercel.app` está bloqueado no ambiente e o CI é sob demanda. B5 (smoke de produção) não verificável daqui pelo mesmo bloqueio.
- 2026-12-07: a API do GitHub informa o repositório como **público**; as seções 1, 5 e 9 tratavam como privado. Os 5 rascunhos de B2 e o link de `/methodology` para o código passam a ter outra leitura (ver seção 9). Varredura simples por padrões de credencial nos rascunhos versionados: nada encontrado. Critical novo do `cross-spawn` (GHSA-ghv9-86vm-4v8m) e low do `minimatch` (GHSA-3924-r96c-gp9w), ambos só dev, fechados só no lock (`cross-spawn` 7.1.2, `minimatch` 11.0.10). Next 16.5.0 no lock para receber o release de segurança anunciado para 15/12 (só na linha 16.5.x).
- 2026-11-30: como nos demais repositórios Next do portfólio, o `typescript-estree` 8.74 já usa `minimatch` ^11.0.1; `npm audit fix` (sem `--force`, só lockfile) zerou os 7 moderate sem ESLint 10. As cópias `minimatch` 3.x dos plugins do ESLint não estão na faixa afetada. Patches do lock: `recharts` 3.11.3, `prettier` 3.10.1 (nenhum arquivo reformatado), `@types/node` 22.20.7, `@types/react` 19.3.3. Build e e2e locais com `next build --webpack` e fontes simuladas (Google Fonts bloqueado); build real a cargo do CI/Vercel.
- 2026-11-23: primeira medição de O4 (B10). SEO 60 vem só de `is-crawlable` (`robots: noindex`, decisão pendente do dono). BP 96 pela ausência de favicon (404 em `/favicon.ico`, parte de B9). Perf de `/` limitado por TBT (1,2–1,7 s) e ~97 KiB de JS não usado (Recharts); medição local, não em produção (`*.vercel.app` bloqueado no ambiente). `/methodology` ainda tem o link "Consultar código e instruções" para o repositório privado, contra o guardrail da seção 5 — fica junto de B9.
- 2026-11-16: `mypy` com a configuração padrão (sem `check_untyped_defs`) passa com `pandas-stubs` 3.0.5; com `check_untyped_defs` há 306 erros, quase todos de sobrecargas do `pandas-stubs` numa única linha de `sales.py`, e 3 em `validation/quality.py` (dicionário tipado como `object`). Endurecer fica como B16. As actions passaram para v7 por SHA; o job `web` segue em Node 22 porque a versão de Node do projeto na Vercel não foi verificada daqui.
- 2026-11-09: os moderate da web caíram de 16 para 8 sem mudança no projeto (base de advisories). B7 (fonte local) ficou fora deste ciclo porque depende da decisão de design da seção 9 (Source × IBM Plex Sans).
- 2026-10-26: critical do `next` e high do `zod` corrigidos no lockfile (`e24b88e`). Histórico: o job `web` roda `npm audit --omit=dev` sem `--audit-level`, então o critical do `next` 16.4.0 deixa o próximo run vermelho. O range `^16.0.0` permite 16.4.3 só com atualização do lockfile.
- 2026-12-25: os 5 arquivos de rascunho (briefings, conversa e prompt) saíram do índice e foram ignorados, com cópia local preservada (B2). Continuam acessíveis no histórico público; a busca por credenciais neles não encontrou nada.
- Já resolvido desde a auditoria de 2026-10-11: trabalho local de 08/10 commitado (publicação recuperável, ponte financeira, headers de segurança, ADR-006), `.cto-toolkit/` fora do índice e no `.gitignore`.
- Pendentes da mesma auditoria e confirmados no código: `robots: { index: false, follow: false }` (`web/app/layout.tsx:24`), footer fora do padrão A.9, tema claro e fontes Source fora do padrão dark-only/IBM Plex Sans (`docs/web-design.md`).

## 3. Histórico e trajetória

- **Fase 1 — MVP V1 (2026-10-05, 11 commits):** estrutura, dataset determinístico (seed 42), warehouse PostgreSQL com views analíticas, pipeline validado e testes financeiros, scripts Windows endurecidos, CI com integração PostgreSQL isolada e checagem de credenciais.
- **Fase 2 — V2 (2026-10-06, 9 commits):** contrato financeiro com custos variáveis, migração do warehouse, vitrine Next.js conciliada, projeto Power BI validado no Desktop com cenários DAX exatos, digests de imagens fixados, publicação na Vercel com smoke remoto e CI V2 verde.
- **Fase 3 — revisão de arquitetura (2026-10-16, 7 commits):** publicação recuperável com lease de sessão no warehouse (ADR-006), redesign da ponte financeira com headers de segurança, revisão de 2026-10-08 registrada, canvas de modelo de negócio e runbook do Power BI, Playwright em porta dedicada, `.cto-toolkit` fora do índice.
- **Churn (últimos 50 commits):** `README.md` (7), `.gitignore` (6), `web/playwright.config.ts`, `src/pipeline.py` e `ci.yml` (4 cada). O README é reescrito a cada fase e acumula números de versões diferentes.
- **Padrões:** Conventional Commits com escopo; documentação extensa (21 arquivos em `docs/`, vários relatórios de entrega sobrepostos). Débitos: cobertura unitária baixa nos módulos de saída (insights, simulador, export), teste web com valor fixo ("22,8%"), arquivos de rascunho na raiz.

## 4. Objetivos definidos (critério de parada)

| # | Eixo | Objetivo | Métrica | Baseline | Meta | Prioridade | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| O1 | Funcionamento | Os 5 jobs do CI verdes e produção com headers completos | jobs verdes; `/` e `/methodology` 200 com CSP, `nosniff`, `Referrer-Policy`, `Permissions-Policy` | job `web` previsto vermelho (critical); produção não verificada | 5/5 por 4 semanas; headers presentes | P0 | ativo (com o CI sob demanda, a meta de 4 semanas precisa ser redefinida, ver seção 9) |
| O2 | Cobertura de testes | Cobrir os módulos de saída sem depender do banco | cobertura unitária de `src/` · menor módulo de `analytics/` | 67% · 0% (`simulator.py`) | ≥ 85% · ≥ 70% | P2 | monitorado (meta atingida em 2026-11-09: 85% · 67% em `publication.py`, que só tem caminho de integração restante; ver B6) |
| O3 | Segurança/Higiene | Nenhum rascunho ou conversa versionado; 0 critical/high | arquivos de rascunho no índice · `npm audit` critical+high | 5 · 2 | 0 · 0 | P0 | ativo (audit 0 em 2026-12-21, com o `semver` corrigido em `5a849e5`; 0 rascunhos no índice desde 2026-12-25, B2; resta decidir a purga do histórico) |
| O4 | Performance | Lighthouse mobile da vitrine registrado | Perf / A11y / BP / SEO em `/` | não medido | ≥ 90 / ≥ 95 / ≥ 95 / ≥ 90 | P2 | ativo (medido em 2026-11-23: A11y 100 e BP 96 atingidos; Perf 73–76 e SEO 60 abaixo da meta, ver B19 e seção 9) |
| O5 | Qualidade/Manutenibilidade | Uma versão dos números e da documentação | conjuntos de KPIs diferentes no README · relatórios de entrega ativos | 2 (V1 e V2) · 5 relatórios sobrepostos | 1 (V2) · 1 + histórico arquivado | P1 | monitorado (meta atingida em 2026-11-02) |
| O6 | Dados | Paridade comprovada entre UI e snapshot | `parity.spec.ts` (8 degraus da ponte + 5 KPIs) · valores fixos em teste | ausente · 1 ("22,8%") | verde, em centavos · 0 | P1 | monitorado (`parity.spec.ts` verde e nenhum percentual fixo nos testes desde 2026-10-26) |

## 5. Guardrails

- Mudança só com objetivo associado (O#) ou item de backlog (B#); refatoração sem ganho mensurável é proibida.
- Nenhuma métrica da seção 2 pode piorar; se piorar, a mudança é revertida.
- Upgrade de versão major, mudança de arquitetura, remoção de funcionalidade e alteração de deploy exigem aprovação do dono (entram em "Decisões pendentes").
- No máximo uma feature nova por semana, de risco baixo, atrás de testes.
- Snapshots em `web/public/data/` só mudam pelo pipeline (`scripts/export_web.py` / `python -m src.analytics.publication`), nunca à mão; o build falha se o SHA-256 divergir.
- `powerbi/project/**` só muda por `scripts/generate_powerbi.py` com `scripts/verify_powerbi.py` verde.
- Digests de imagem em `docker-compose.yml` e `ci.yml` não mudam sem revisão; a credencial `ephemeral_ci_only` não é reutilizada fora do CI.
- Valores monetários seguem como decimal/centavos (sem coerção para float); toda mudança de regra financeira passa pela reconciliação Python × SQL × DAX.
- Links de código na UI ou no README só com decisão do dono (o repositório aparece como público desde pelo menos 2026-12-07, ver seção 9); arquivos de rascunho saem do índice só com aprovação.

## 6. Backlog priorizado

- P0 = quebra funcionamento/segurança · P1 = risco alto · P2 = qualidade · P3 = melhoria

- [x] **B1 (P0, O1/O3)** (2026-10-26, `e24b88e`; só lockfile, ranges do `package.json` intactos) Atualizar `next` e `eslint-config-next` para 16.4.3 no lockfile (e `zod` transitivo) — `npm audit` sem critical/high; job `web` verde com lint, typecheck, build e Playwright.
- [x] **B2 (P0, O3)** (2026-12-25, aprovado pelo dono; histórico não reescrito, purga segue como decisão na seção 9) Retirar do índice os 5 arquivos de rascunho com `git rm --cached` (cópia local preservada) e ignorá-los — `git ls-files` sem eles.
- [x] **B3 (P1, O6)** (2026-10-26, `a5b2ab4`; o "22,8%" fixo do `showcase.spec.ts` agora vem do snapshot; a conferência em centavos é feita sobre o snapshot, porque a UI arredonda para reais) Criar `web/tests/parity.spec.ts` lendo o `executive-summary.json` do snapshot ativo — 8 degraus da ponte, 5 KPIs e canais batem em centavos; nenhum percentual fixo nos testes; trocar snapshot não exige editar teste.
- [x] **B4 (P1, O5)** (2026-11-02, `430a663`; o README aponta para a seção 2 deste plano em vez de repetir contagens; seis documentos em `docs/history/`) Reescrever o README com um único conjunto de números (V2) e uma contagem de testes medida, arquivando os relatórios V1/V2 em `docs/history/` — README cita o run de CI e não contradiz o código.
- [x] **B5 (P1, O1)** (2026-12-25, em `vendas.matheusdev.tech`, commit `9632482`) Smoke de produção registrado — `/` e `/methodology` 200, rota inexistente 404, headers completos, sem `X-Powered-By`; anotado na seção 10.
- [x] **B6 (P2, O2)** (2026-11-02, `7ca0867`: os três módulos ≥ 94%; 2026-11-09, `da25b34`: `lease.py` 22% → 100%, `loader.py` 27% → 73%, total 80% → 85%) Testes unitários de `simulator.py`, `insights.py` e `web_export.py` com fixtures pequenas — cada um ≥ 70%; total unitário ≥ 85%.
- [ ] **B7 (P2, O1)** Fontes via `next/font/local` (Source ou IBM Plex conforme decisão de design) — `npm run build` passa sem acesso a `fonts.googleapis.com`.
- [x] **B8 (P2, O5)** (2026-11-02, `589e40c`; `PLAYWRIGHT_CHANNEL` opcional; `public/data/` em `.prettierignore`) Scripts `test:e2e` e `format:check` no `web/package.json` (Prettier já instalado) e `channel` configurável no Playwright — CI chama os scripts; `prettier --check` com 0.
- [ ] **B9 (P2, O1)** Alinhar o shell ao padrão: footer A.9 sem link para o repositório privado, favicon PI, `metadataBase` e OG — favicon 200; footer visível em `/` e `/methodology`.
- [x] **B10 (P2, O4)** (2026-11-23, sem commit de código; medição local com Lighthouse 13.6.0 e axe-core 4.14.1, ver seção 2) Lighthouse mobile e axe da vitrine registrados — axe 0 serious/critical em 320/768/1280 px; números na seção 10.
- [x] **B11 (P2, O5)** (2026-11-16, `b4d8a87`; `[tool.mypy]` em `pyproject.toml`, passo `mypy` no job `unit`, `mypy` e `pandas-stubs` no lock com wheels conferidos para Linux e Windows, 3.12 e 3.13) mypy no código Python (`src/`) com config versionada — 0 erros no job `unit`.
- [x] **B13 (P1, O1)** (2026-11-09, `0925e9c`; 16.4.5 só no lockfile, ranges intactos) Atualizar `next` e `eslint-config-next` para o patch do release de segurança de 2026-11-03 (7 achados médios) — `npm audit --omit=dev` com 0; suíte web verde.
- [x] **B14 (P2, O5)** (2026-11-09, `c4b2809`; também Tailwind 4.3.5 e `react-dom` 19.3.1) Atualizar patches do lockfile (`@playwright/test` 1.64.1, `prettier` 3.9.10, `react` 19.3.1) — `npm outdated` só com majors.
- [x] **B15 (P2, O1)** (2026-11-16, `f261162`; só lockfile) Atualizar `next`/`eslint-config-next` 16.4.6 e `@playwright/test` 1.65.1 — suíte web e e2e verdes.
- [ ] **B16 (P3, O5)** Ativar `check_untyped_defs` no mypy — corrigir o tipo do dicionário em `validation/quality.py` e a operação de datas em `transformation/sales.py` sem `# type: ignore`; 0 erros.
- [x] **B17 (P3, O1)** (2026-11-30, verificado sem código: a Vercel usa `nodeVersion` 22.x, igual ao job `web`; subir os dois para 24 é mudança de deploy, seção 9) Node 24 no job `web`, alinhado à configuração da Vercel — versão de Node da Vercel conferida e igual à do CI.
- [x] **B18 (P2, O1)** (2026-11-23, `677fed8`; só `requirements.lock.txt`; também `typeguard`, `iniconfig`, `typing-inspection`) Atualizar patches do lock Python (`psycopg` 3.3.9, SQLAlchemy 2.1.9, numpy 2.5.5, `tzdata` 2026.6) — unitários e integração verdes, wheels para Linux/Windows 3.12/3.13.
- [ ] **B19 (P2, O4)** Reduzir o JS de `/` (TBT 1,2–1,7 s e ~97 KiB não usados, Recharts) — Perf mobile ≥ 90 medido em produção ou no CI; sem perda de funcionalidade nos gráficos.
- [ ] **B20 (P3, O1)** Registrar no CI o Lighthouse/axe da vitrine (passo opcional do job `web`) — números reproduzíveis fora do ambiente local; depende da política FinOps do CI sob demanda.
- [x] **B21 (P2, O3)** (2026-11-30, `82945fa`; só lockfile) Atualizar `typescript-eslint` para 8.74.0 (`minimatch` 11.0.9) — `npm audit` da árvore completa com 0; lint verde.
- [x] **B22 (P2, O1)** (2026-11-30, `5c41585`; só lockfile) Patches dentro dos ranges (`recharts` 3.11.3, `prettier` 3.10.1, `@types/node` 22.20.7, `@types/react` 19.3.3) — `npm outdated` só com majors; lint, format, typecheck, build e e2e 8/8 verdes.
- [x] **B23 (P0, O3)** (2026-12-07, `1ae7034`; só lockfile, npm 11) Atualizar `cross-spawn` para 7.1.2 e `minimatch` para 11.0.10 — `npm audit` da árvore completa com 0; lint e typecheck verdes.
- [x] **B24 (P1, O1)** (2026-12-07, `2e9730b`; só lockfile, ranges `^16.0.0` intactos) Atualizar `next` e `eslint-config-next` para 16.5.0, linha que vai receber o release de segurança anunciado para 2026-12-15 — build (`--webpack`) e e2e 8/8 verdes.
- [x] **B25 (P2, O1)** (2026-12-07, `221cbc0`; só lockfile) Patches dentro dos ranges (`@playwright/test` 1.65.2, `prettier` 3.10.2) — `npm outdated` só com majors; format, lint e e2e verdes.
- [x] **B26 (P1, O1)** (2026-12-21, `16afcc3`; 16.5.3, que inclui a 16.5.2; só lockfile; e2e 8/8) Aplicar o patch de segurança do Next.js previsto para 2026-12-15 (linha 16.5.x) — `npm audit --omit=dev` 0; build e e2e verdes.
- [ ] **B27 (P3, O5)** Patches do lock Python dentro das faixas (SQLAlchemy 2.1.10, `coverage` 7.18, `pydantic` 2.14, `pytest` 9.2, `ruff` 0.17) — unitários, integração e mypy verdes; wheels para Linux/Windows 3.12/3.13. Adiado: `pip-audit` 0 e O5 monitorado.
- [x] **B28 (P2, O1)** (2026-12-14, `26343ca`; só lockfile, npm 11) Patches dentro dos ranges (`next`/`eslint-config-next` 16.5.1, `@playwright/test` 1.66.0, `prettier` 3.10.3, `@types/node` 22.20.8) — `npm outdated` só com majors; lint, format, typecheck, build e e2e 8/8 verdes.
- [x] **B29 (P1, O3)** (2026-12-21, `5a849e5`; só lockfile) Atualizar `semver` (7.8.6 e 6.3.2) por GHSA-rfgr-cjwv-66j6 (moderate, só dev) — `npm audit` da árvore completa com 0.
- [x] **B30 (P3, O1)** (2026-12-21, `cddfed5`; só lockfile) `@types/react` 19.3.4 — typecheck e build verdes.
- [ ] **B31 (P3, O5)** Avaliar `COPY` do PostgreSQL em `append_frame` (`src/database/loader.py`), hoje `to_sql` em lotes de 5.000 — carga e lock menores que os da seção 2 na mesma máquina, com tipos, atomicidade e reconciliação preservados.
- [x] **B12 (P3, O5)** (2026-11-16, `c261bc5`; checkout v7.0.1, setup-python v7.1.0, setup-node v7.1.0; Node 24 no job `web` ficou de fora, ver seção 2) Atualizar actions para as majors atuais, fixar por SHA e Node 24 no job `web` — workflow sem `@v4`/`@v5` soltos; CI verde.

## 7. Radar técnico

| Data | Item | Fonte | Veredito (adotar / avaliar / descartar) | Motivo |
| --- | --- | --- | --- | --- |
| 2026-12-28 | Nenhum release de segurança do Next.js após 2026-12-15 | https://nextjs.org/blog/december-2026-security-release | monitorar | Projeto já em 16.5.3 (O1/O3). |
| 2026-12-28 | Playwright 1.66.1 (patch de 2026-12-17) | https://playwright.dev/docs/release-notes | monitorar | Sem advisory; O5 monitorado, então não gera mudança sozinho. |
| 2026-12-21 | Release de segurança do Next.js de 2026-12-15 (16.5.2: 5 high, 3 medium) | https://nextjs.org/blog/december-2026-security-release | adotado (`16afcc3`) | Aplicado via 16.5.3 dentro do range; fecha B26 (O1). |
| 2026-12-21 | GHSA-rfgr-cjwv-66j6 (`semver`, ReDoS em ranges, moderate) | https://github.com/advisories/GHSA-rfgr-cjwv-66j6 | adotado (`5a849e5`) | Transitivo de dev; correção sem major (O3). |
| 2026-12-21 | Pandera 0.37.1 / `psycopg` 3.3.10 / `mypy` 2.5.0 | https://pypi.org/project/pandera | avaliar (B27 e seção 9) | `pip-audit` 0; Pandera depende da decisão sobre pandas 3.1. |
| 2026-12-14 | Next.js 16.5.1 (patch de 2026-12-07); release de segurança ainda anunciado para 2026-12-15 | https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026 | adotado (`26343ca`), patch de segurança em B26 | Patch dentro do range; deixa o lock na versão mais recente da linha 16.5 antes do release (O1). |
| 2026-12-14 | Playwright 1.66.0 / Prettier 3.10.3 | https://playwright.dev/docs/release-notes | adotado (`26343ca`) | Minor/patch dentro dos ranges; e2e 8/8 e `prettier --check` sem arquivos reformatados. |
| 2026-12-14 | pandas 3.1 (Pandas4Warning para `inplace`, `df.select()`, `pd.col()`) | https://pandas.pydata.org/docs/whatsnew/v3.1.0.html | avaliar (seção 9) | Sem mudança de veredito; minor com faixa nova em `requirements.txt` e reconciliação Python × SQL × DAX. |
| 2026-12-07 | GHSA-ghv9-86vm-4v8m (`cross-spawn` < 7.1.2, critical, Windows) e GHSA-3924-r96c-gp9w (`minimatch`, low) | https://github.com/advisories/GHSA-ghv9-86vm-4v8m | adotado (`1ae7034`) | Só dev (cadeia do ESLint); correção sem major, só lockfile (O3). |
| 2026-12-07 | Next.js 16.5.0 estável; release de segurança anunciado para 2026-12-15 só na linha 16.5.x | https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026 | adotado (`2e9730b`), patch em B26 | Deixa o projeto pronto para o patch sem salto de linha no dia (O1). |
| 2026-12-07 | pandas 3.1.2 / `pandas-stubs` 3.1.2 / Pandera 0.36.0 | https://pandas.pydata.org/docs/whatsnew/v3.1.0.html | avaliar (seção 9) | Sem mudança desde 2026-11-23; exige faixa nova em `requirements.txt` e reconciliação Python × SQL × DAX. |
| 2026-11-30 | `@typescript-eslint/typescript-estree` 8.74 com `minimatch` ^11.0.1 | https://github.com/advisories/GHSA-g3hv-75wg-m249 | adotado (`82945fa`) | Fecha os 7 moderate sem ESLint 10 (O3). |
| 2026-11-30 | Recharts 3.11.3 / Prettier 3.10.1 | https://www.npmjs.com/package/recharts | adotado (`5c41585`) | Patches/minor no range; e2e e paridade verdes. |
| 2026-11-30 | Next.js 16.5.0-rc.0; nenhum release de segurança após 2026-11-03 | https://nextjs.org/blog/november-2026-security-release | aguardar | Lock em 16.4.6; avaliar a 16.5 quando estável. |
| 2026-11-23 | `psycopg` 3.3.9 e SQLAlchemy 2.1.9 (patches) | https://www.psycopg.org/articles/tag/release · https://docs.sqlalchemy.org/en/21/changelog/changelog_21.html | adotado (`677fed8`) | Correções dentro das faixas; integração verde em PostgreSQL local (B18). |
| 2026-11-23 | pandas 3.1.0 (22/10/2026), `pandas-stubs` 3.1 e Pandera 0.36 | https://pandas.pydata.org/docs/whatsnew/v3.1.0.html · https://pypi.org/project/pandera | avaliar | Minor do pandas exige subir `pandas-stubs` (`<3.1` no `requirements.txt`) e Pandera juntos; passar pela reconciliação Python × SQL × DAX antes. |
| 2026-11-23 | Release de segurança do Next.js de novembro/2026 (linha 16.4 corrigida em 16.4.5) | https://nextjs.org/blog/november-2026-security-release | mantido | O lock já está em 16.4.6; `npm audit --omit=dev` 0. |
| 2026-11-23 | Lighthouse 13.6.0 e axe-core 4.14.1 (ferramentas fora do projeto) | https://github.com/GoogleChrome/lighthouse/releases | adotado para medição (B10) | Instalados só no ambiente de verificação; nenhum pacote novo no `package.json`. |
| 2026-11-23 | GHSA-g3hv-75wg-m249 (`minimatch`, via `typescript-eslint`) | https://github.com/advisories/GHSA-g3hv-75wg-m249 | avaliar (major) | 8 → 7 moderate; só dev; correção depende de ESLint 10 (seção 9). |
| 2026-11-16 | mypy 2.4.1 + pandas-stubs 3.0.5 | https://mypy.readthedocs.io/en/stable/config_file.html | adotado (`b4d8a87`) | Typecheck do Python (B11) sem mudar código; stubs da mesma linha do pandas 3.0. |
| 2026-11-16 | `actions/checkout` v7.0.1, `setup-python` v7.1.0, `setup-node` v7.1.0 por SHA | https://github.com/actions/setup-python/releases | adotado (`c261bc5`) | Referência imutável; mesmos SHAs dos demais repositórios. |
| 2026-11-16 | Next.js 16.4.6 / Playwright 1.65.1 | https://playwright.dev/docs/release-notes | adotado (`f261162`) | Patches dentro dos ranges. |
| 2026-11-16 | ESLint 10.15.0 com `minimatch` 11 | https://www.npmjs.com/package/eslint/v/10.15.0 | avaliar (major) | Fecharia os 8 moderate de dev; exige ESLint 10 e `eslint-config-next` compatível. |
| 2026-11-09 | Release de segurança do Next.js de 2026-11-03: linha 16.4.x corrigida em 16.4.5 | https://www.netlify.com/changelog/2026-11-03-nextjs-security-vulnerabilities/ | adotado (`0925e9c`) | Fecha os 7 achados; `npm audit --omit=dev` segue 0. |
| 2026-11-09 | Playwright 1.65.0 | https://playwright.dev/docs/release-notes | adotado (`c4b2809`) | Minor dentro do range; e2e 6/6. |
| 2026-11-02 | Release de segurança do Next.js anunciado para 2026-11-03 (7 achados médios) | https://nextjs.org/blog/upcoming-nextjs-security-release-november-2026 | adotar (B13) | Ainda não publicado nesta revisão; o job `web` falha em `npm audit --omit=dev` sem `--audit-level`, então pode ficar vermelho até o patch. |
| 2026-11-02 | GHSA-g3hv-75wg-m249 (`minimatch` < 11.0.1, só dev) | https://github.com/advisories/GHSA-g3hv-75wg-m249 | avaliar | Sem correção compatível com ESLint 9/10; não afeta `--omit=dev`. |
| 2026-10-26 | Atualização de segurança do Next.js de 14/10/2026 | https://nextjs.org/blog/nextjs-security-update-october-14-2026 | adotado (`e24b88e`) | 16.4.3 resolve o critical do runtime sem mudar o range `^16.0.0`. |
| 2026-10-23 | Next.js 16.4.3 (RCE no Image Optimization e em `use cache`, DoS em Server Actions) | https://github.com/advisories/GHSA-2464-fhr4-w9xw | adotar | Critical no runtime; quebra o job `web`. |
| 2026-10-23 | `next/font/local` para self-host explícito | https://nextjs.org/docs/app/api-reference/components/font | adotar | Build reprodutível sem rede; mesmo resultado em produção. |
| 2026-10-23 | Power BI Projects (PBIP/PBIR/TMDL) | https://learn.microsoft.com/power-bi/developer/projects/projects-overview | avaliar | Acompanhar mudanças do formato PBIR que afetem `generate_powerbi.py` e `verify_tmdl.ps1`. |
| 2026-10-23 | ESLint 9 fora de suporte | https://eslint.org/version-support | adotar (com aprovação) | Migrar para 10 junto com o config do Next. |
| 2026-10-23 | Playwright 1.64.1 | https://playwright.dev/docs/release-notes | adotar | Patch; o lock está em 1.63.0. |
| 2026-10-23 | Node 24 LTS no CI e na Vercel | https://nodejs.org/en/about/previous-releases | avaliar | CI usa Node 22; alinhar com os demais repositórios do portfólio. |

## 8. Ideias de features

| # | Feature | Valor para o usuário/portfólio | Risco | Status (proposta / aprovada / implementada / descartada) |
| --- | --- | --- | --- | --- |
| F1 | Simulador de desconto na web (reuso das regras do CLI sobre o snapshot) | Mostra a decisão comercial na vitrine; demonstra paridade entre Python e TypeScript | médio (exige fixtures de paridade) | proposta |
| F2 | Filtros coordenados (canal × categoria × período) na ponte financeira | Exploração do "onde a margem se perde"; demonstra estado de filtro na URL | baixo | proposta |
| F3 | Página de linhagem do número (CSV → raw → staging → analytics → snapshot) com hashes | Trilha auditável visível para quem avalia Dados/BI | baixo | proposta |
| F4 | Download do snapshot agregado em CSV com hash | Reuso e verificação externa | baixo | proposta |
| F6 | Arquivos do snapshot ativo com SHA-256 na página de metodologia (download dos 5 JSONs) | Verificação externa do número sem acesso ao código; variante em JSON de F4 | baixo | implementada (2026-11-23, `69cdacd`; e2e confere o hash baixado) |
| F5 | Painel de insights (as 10 regras) com evidência e limiar | Expõe a camada de regras hoje só em CLI | médio (cobertura de `insights.py` em 8%) | proposta |

## 9. Decisões pendentes do dono

- **Visibilidade (novo, 2026-12-07):** a API do GitHub mostra o repositório como público, mas o plano o tratava como privado. Foi intencional? Se sim: decidir sobre purga de histórico (B2 concluído em 2026-12-25); o link de `/methodology` para o código deixa de violar o guardrail. Se não: voltar a privado.
- Produto canônico: este repositório ou `Intelig-ncia-de-vendas-e-rentabilidade`?
- Design: adotar o padrão dark-only, IBM Plex Sans e `ms-tokens.css`, ou manter a exceção de `docs/web-design.md` (tema claro, Source Serif/Sans)?
- Purgar do histórico público os 5 rascunhos retirados do índice em 2026-12-25? Exige reescrever o histórico e force-push; nenhuma credencial foi encontrada neles.
- Com o CI só sob demanda, redefinir a meta de O1 ("5/5 jobs por 4 semanas"), por exemplo um run manual verde antes de cada publicação?
- Indexar a vitrine (`robots` hoje `noindex`)?
- Alias legível na Vercel (ex.: `sales-profitability-intelligence.vercel.app`) mantendo o domínio atual?
- Migrar para ESLint 10 (major)? Os moderate de `minimatch` foram fechados sem ele em 2026-11-30; o motivo restante é o fim de vida da linha 9.
- Subir Node para 24 no job `web` e na Vercel (hoje ambos em 22.x)?
- Atualizar pandas para 3.1 com `pandas-stubs` 3.1 e Pandera 0.36 (minor com mudança de faixa em `requirements.txt`)?
- Remover agora o link "Consultar código e instruções" de `/methodology` (aponta para o repositório privado) ou esperar a decisão de B9?
- Manter o snapshot `14454a47e6ebbaab` (não referenciado pelo manifesto) por causa da política de recuperação do ADR-006?

## 10. Registro semanal

| Data | Auditoria | Mudanças (commits) | Métricas | Próximo foco |
| --- | --- | --- | --- | --- |
| 2026-10-23 | Documento inicial e baseline | — | ver seção 2 | B1, B2 (O1/O3) |
| 2026-10-26 | Run de 2026-10-24 vermelho (critical do `next`); e2e local passou a rodar | `e24b88e` fix(web) next 16.4.3 + zod, `a5b2ab4` test(web) paridade com o snapshot; docs | npm audit 1 critical + 1 high → 0; e2e não verificado → 6/6; percentuais fixos em teste 1 → 0; testes Python 71 → 71 | B2 (aprovação), B4, B6, B8. Nenhuma feature neste ciclo |
| 2026-11-02 | 16 moderate novos (`minimatch`, só dev); job `web` sujeito ao release do Next de 2026-11-03 | `7ca0867` test (+10 testes de saída), `589e40c` chore(web) scripts + Prettier, `430a663` docs (README V2 e arquivo); docs | testes Python 71 → 81; cobertura unitária 67% → 80%; `prettier` 13 → 0 arquivos; KPIs no README 2 conjuntos → 1; audit 0 → 0 high + 16 moderate; e2e 6/6 | B13, B14, restante de B6, B9; B2 aguarda o dono. Nenhuma feature neste ciclo |
| 2026-11-09 | CI virou sob demanda (`c13747e`), sem run nos pushes; release do Next (16.4.5) publicado; moderates 16 → 8 por mudança externa | `0925e9c` fix(web) next 16.4.5 (B13), `c4b2809` chore(web) patches (B14), `da25b34` test (lease e loader, B6); docs | testes Python 81 → 94; cobertura unitária 80% → 85%; `npm outdated` 10 → 3 (só majors); audit 0 high + 16 → 8 moderate; e2e 6/6 | B5 (produção), B7 e B9 (aguardam decisão de design), B11; B2 aguarda o dono. Nenhuma feature neste ciclo |
| 2026-11-16 | Suíte verde; CI sob demanda, sem run; update de segurança do Dependabot para `minimatch` falhou (exige ESLint 10) | `b4d8a87` build (mypy, B11), `f261162` chore(web) (B15), `c261bc5` ci (actions por SHA, B12); docs | testes 94 mantidos; cobertura 85% mantida; mypy ausente → 0 erros; e2e 6/6; audit 0 high + 8 moderate mantido; `npm outdated` só com majors e `prettier` 3.10 | B16, B17, B5 (produção); B7/B9 aguardam design; B2 aguarda o dono. Nenhuma feature neste ciclo (F2–F4 seguem propostas) |
| 2026-11-23 | Suíte verde; integração rodada pela primeira vez fora do CI (PostgreSQL 16 local); CI sob demanda, sem run; moderates 8 → 7 sem mudança no projeto | `677fed8` chore(deps) patches Python (B18), `69cdacd` feat(web) arquivos do snapshot com SHA-256 (F6); B10 medido; docs | testes Python 94 mantidos (99 com integração); cobertura 85% mantida (94% com integração); e2e 6 → 8; axe 0 violações; Lighthouse mobile medido pela primeira vez (Perf 73–79, A11y 100, BP 96, SEO 60); audit 0 high + 7 moderate | B19 (Perf), B16, B17, B5 (produção); B7/B9 aguardam design; B2 aguarda o dono |
| 2026-12-07 | Suíte verde (unitários, e2e); repositório aparece como público (plano dizia privado); critical novo de dev (`cross-spawn`) e release de segurança do Next anunciado para 15/12; integração não rodada (sem PostgreSQL local) | `1ae7034` fix(web) (audit 0, B23), `2e9730b` chore(web) next 16.5.0 (B24), `221cbc0` chore(web) patches (B25); docs | testes Python 94 mantidos; cobertura 85% mantida; e2e 8/8; audit web 1 critical + 1 low → 0; `npm outdated` sem major 3 → 0 | B26 (patch do Next de 15/12), B2 (decisão de visibilidade), B19, B16, B5. Nenhuma feature neste ciclo (nenhuma aprovada; o limite foi usado em segurança e dependências) |
| 2026-11-30 | Suíte verde (unitários, integração em PostgreSQL 16 local, e2e); CI sob demanda, sem run; produção `READY` na Vercel; `typescript-eslint` 8.74 permitiu zerar o audit sem major | `82945fa` fix(web) (audit 0, B21), `5c41585` chore(web) (patches, B22); B17 verificado sem código; docs | testes Python 94 (99 com integração) mantidos; cobertura 85% / 94% mantida; e2e 8/8; audit web 7 moderate → 0; `npm outdated` sem major 4 → 0 | B19 (Perf), B16, B5 (produção); B7/B9 aguardam design; B2 aguarda o dono. Nenhuma feature neste ciclo (o limite foi usado em segurança e dependências; F2–F4 seguem propostas) |
| 2026-12-14 | Suíte verde (unitários, integração em PostgreSQL 16 local, e2e 8/8); audit 0 mantido; CI sob demanda, sem run; release de segurança do Next de 15/12 ainda não publicado | `26343ca` chore(web) next 16.5.1 e patches (B28); docs | testes Python 94 (99 com integração) mantidos; cobertura 85% / 94% mantida; e2e 8/8; audit 0 → 0; `npm outdated` sem major 5 → 0 | B26 (patch do Next de 15/12), B2 (decisão de visibilidade), B19 (exige medição em produção/CI), B5. Nenhuma feature neste ciclo (nenhuma aprovada; as propostas dependem de decisões de design pendentes) |
| 2026-12-21 | Suíte verde (unitários, integração em PostgreSQL 16 local, e2e 8/8); release de segurança do Next publicado; 1 moderate novo (`semver`, só dev); CI sob demanda, sem run; repositório segue público | `5a849e5` fix(web) (semver, B29), `16afcc3` fix(web) next 16.5.3 (B26), `cddfed5` chore(web) (tipos, B30); docs | testes Python 94 (99 com integração) mantidos; cobertura 85% / 94% mantida; e2e 8/8; audit web 1 moderate → 0; `npm outdated` sem major 4 → 1 | B2 (decisão de visibilidade), B19 (exige medição em produção/CI), B5, B27. Nenhuma feature neste ciclo (nenhuma aprovada; o limite foi usado em segurança) |
| 2026-12-25 | Repositório público com rascunhos versionados; alerta high de runtime em `es-toolkit` 1.52.0 (via Recharts) | `d08e610` build(deps) es-toolkit 1.54.0, `9632482` chore (rascunhos fora do índice, B2); smoke de produção (B5) e primeira medição do pipeline; docs | produção: `/` e `/methodology` 200, rota inexistente 404, CSP, `nosniff`, `Referrer-Policy` e `Permissions-Policy` presentes, sem `X-Powered-By`; `npm audit` 0 e e2e 8/8 (Edge, Node 24) antes do merge; pipeline com mediana de 91,6 s | B31, B19, B27; validação do Power BI Desktop não confirmada. Nenhuma feature neste ciclo |
| 2026-12-28 | Suíte verde (unitários, integração em PostgreSQL 16 local, e2e 8/8, `verify_powerbi.py`); run manual verde em `b905a25`; Vercel `success`; nenhum PR aberto; repositório segue público | nenhuma mudança de código (nenhum item elegível sem decisão do dono ou medição em produção); docs | testes Python 94 → 141 (146 com integração), vindos dos PRs do Power BI; cobertura 85% / 94% mantida; e2e 8/8; audits 0; `npm outdated` sem major 1 → 1 | decisões da seção 9 (visibilidade/purga, design para B7/B9), B19 (medição em produção/CI). Nenhuma feature neste ciclo |
