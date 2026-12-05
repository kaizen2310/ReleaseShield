# ReleaseShield — Code-Verified Project Map

> Generated strictly from source inspection of `ReleaseShield/`. Every component, flow, schema, and gap below cites actual repository files.

---

## 1. Project Overview

**ReleaseShield** is a Multi-Agent Software Release Risk Advisor (`backend/app/main.py`, `README.md`). It evaluates software release readiness across four telemetry domains (**Code/Git**, **Test**, **Defect**, **Operations**) using a **LangGraph** orchestrator, combines deterministic domain safety rules with an **XGBoost** regression model (`XGBoostRiskModel`) in a **Hybrid Risk Engine**, generates actionable readiness checklists and Markdown narratives (via **Google Gemini** with deterministic fallback), and enforces **Mandatory Human Gatekeeper Sign-Off** before deployment.

---

## 2. Components & Modules (with File Citations)

### 2.1 Frontend Presentation Layer (`frontend/`)
- **Entry & Shell**: `frontend/src/main.tsx`, `frontend/src/App.tsx` — mounts `RiskDashboard` inside a full-page Tailwind layout (`react-router-dom` is declared in `frontend/package.json` but unused; single-page dashboard).
- **Dashboard UI**: `frontend/src/components/RiskDashboard.tsx` —
  - Release Context & Configuration form with cascading **Repository** dropdown (`GET /api/releases/repositories`) and **Target Release Tag** dropdown (`GET /api/releases/versions`) plus **Custom repo / Custom tag** fallback inputs, `ReleaseType`: `MAJOR`/`MINOR`/`PATCH`/`HOTFIX`, target environment `production`/`staging`.
  - Scenario Preset selector (populated via `GET /api/releases/scenarios`).
  - Mandatory Human Gatekeeper Banner & Sign-Off form (`Approve Release` / `Reject Release` via `POST /api/releases/approval`).
  - Overall Blended Risk Score card, Hybrid Engine Breakdown bar chart (XGBoost vs. Deterministic Score + Hard Gate alert), Key Risk Drivers grid, Four Domain Agent cards, Toggleable Required Actions Checklist (`POST /api/releases/actions/toggle`), Actionable Recommendations list, and Markdown Explainable Report (`react-markdown`).
- **API Client & Types**: `frontend/src/services/api.ts` (Axios calls to `VITE_API_BASE_URL` defaulting to `http://localhost:8000/api`: `analyzeRelease`, `getScenarios`, `getRepositories`, `getReleaseVersions`, `submitApproval`, `getApproval`, `toggleAction`), `frontend/src/types/index.ts` (TypeScript interfaces mirroring `backend/app/schemas/unified_risk.py`).

### 2.2 API & Configuration Layer (`backend/app/`)
- **FastAPI App**: `backend/app/main.py` — initializes `FastAPI(title="ReleaseShield", version="0.1.0", lifespan=lifespan)` calling `init_db()` on startup, configures permissive CORS (`allow_origins=["*"]`), and mounts routers under `/api` (`health.router`) and `/api/releases` (`releases.router`).
- **Settings**: `backend/app/config.py` — Pydantic `BaseSettings` loading `.env` (`POSTGRES_*`, `DATABASE_URL`, `GITHUB_TOKEN`, `LLM_API_KEY`, `LLM_MODEL` defaulting to `"gemini-1.5-pro"`).
- **Health Route**: `backend/app/api/routes/health.py` — `GET /api/health`.
- **Releases Router**: `backend/app/api/routes/releases.py` —
  - `POST /api/releases/analyze` — validates `owner/name` and `release`, invokes `multi_agent_orchestrator.ainvoke(...)`, overlays persisted action statuses via `ApprovalService.get_action_statuses()` (plus `_ACTION_TOGGLE_STORE`), and returns `UnifiedRiskReport` JSON (plus backward-compatible `metrics` and `findings` fields).
  - `GET /api/releases/scenarios` — returns `ScenarioManager.PRESETS`.
  - `GET /api/releases/repositories` — lists cached repositories from `data/raw/github/` (`facebook/react`, `expressjs/express`, etc.) plus DB-tracked repositories.
  - `GET /api/releases/versions` — returns non-draft/non-prerelease release tags for a repository from `GitHubCache` / GitHub API (with local DB fallback and optional `refresh=true`).
  - `GET /api/releases/history` — returns recent persisted `RiskAssessmentDB` rows and current approval statuses.
  - `POST /api/releases/approval` — records human gatekeeper sign-off via `ApprovalService.submit_approval(...)`.
  - `GET /api/releases/approval` — fetches current `HumanApprovalDetails` via `ApprovalService.get_approval(...)`.
  - `POST /api/releases/actions/toggle` — persists checklist item status (`PENDING`, `COMPLETED`, `WAIVED`) to `ApprovalRecord.actions_completed` via `ApprovalService.toggle_action(...)` with `_ACTION_TOGGLE_STORE` mirror.

### 2.3 Telemetry Adapters (`backend/app/adapters/`)
- **Base Interface**: `backend/app/adapters/base.py` — `BaseAdapter` ABC defining `async def fetch_data(repository, release, context)`.
- **Scenario Manager**: `backend/app/adapters/scenario_manager.py` — defines 5 evaluation presets (`standard_healthy`, `high_risk_hotfix`, `test_regression`, `blocker_defects`, `ops_instability`).
- **Git Adapter**: `backend/app/adapters/git_adapter.py` — `GitAdapter` attempts live GitHub data retrieval via `GitHubService.get_release_data()` and `get_prs_between_dates()`, calculates `GitMetrics` via `MetricsService`, counts `high_risk_files_touched` (`auth`, `security`, `config`, `docker`, `migration`, `payment`, `core`), and falls back to `_generate_synthetic_git()` if GitHub is unreachable or release tag lookup fails.
- **Test Adapter**: `backend/app/adapters/test_adapter.py` — `TestAdapter` returns `custom_test_metrics` if passed in request context, otherwise returns scenario-specific synthetic `TestMetrics`.
- **Defect Adapter**: `backend/app/adapters/defect_adapter.py` — `DefectAdapter` returns `custom_defect_metrics` or scenario-specific synthetic `DefectMetrics`.
- **Operations Adapter**: `backend/app/adapters/ops_adapter.py` — `OperationsAdapter` returns `custom_operations_metrics` or scenario-specific synthetic `OperationsMetrics`.

### 2.4 Orchestration & Domain Agents (`backend/app/agents/`)
- **Primary Multi-Agent Orchestrator**: `backend/app/agents/multi_agent_orchestrator.py` — compiles a 6-node `LangGraph` `StateGraph(MultiAgentState)`:
  1. `gather_adapter_data_node` (calls the 4 adapters)
  2. `run_domain_agents_node` (invokes `CodeAgent`, `TestAgent`, `DefectAgent`, `OperationsAgent`)
  3. `run_hybrid_risk_engine_node` (fetches up to 3 prior `RiskAssessmentDB` scores via `_get_previous_risk_scores()` and invokes `HybridRiskEngine.evaluate`)
  4. `generate_recommendations_node` (invokes `RecommendationEngine.generate`)
  5. `generate_explanation_node` (invokes `LLMExplanationService.generate_explanation`, validates via `CriticService.validate_explanation()` with 1 retry on rejection, and falls back to deterministic Markdown if unavailable)
  6. `finalize_unified_report_node` (persists `Repository`, `Release`, non-synthetic `GitMetricsDB`, and `RiskAssessmentDB` via `_persist_unified_assessment()`, then fetches `ApprovalService.get_approval` and builds `UnifiedRiskReport`)
- **4 Deterministic Domain Agents**:
  - `CodeAgent` (`backend/app/agents/code_agent.py`): evaluates `code_churn`, `files_changed`, `avg_pr_merge_time_hours`, `high_risk_files_touched`.
  - `TestAgent` (`backend/app/agents/test_agent.py`): evaluates `pass_rate_pct`, `coverage_delta_pct`, `flaky_tests_count`, `untested_critical_modules`.
  - `DefectAgent` (`backend/app/agents/defect_agent.py`): evaluates `open_blockers` (P0 gate), `open_critical`, `defect_density_per_kloc`, `regression_defects`.
  - `OperationsAgent` (`backend/app/agents/operations_agent.py`): evaluates `staging_rollbacks_7d`, `pipeline_success_rate_pct`, `infra_config_drift`, `error_budget_burn_pct` / `p95_latency_delta_ms`.
- **Legacy / Historical Git-Only Agent**: `backend/app/agents/git_agent/` (`workflow.py`, `nodes.py`, `state.py`, `prompts.py`, `tools.py`) — compiles an 11-node conditional `StateGraph(GitAgentState)` with error short-circuiting and an LLM-Critic validation loop (`evidence_critic` <-> `generate_llm_explanation`, up to 2 retries). Used by `backend/scripts/collect_historical_releases.py` (not exposed via FastAPI routes). `prompts.py` supplies shared Gemini prompt builders and `tools.py` supplies `count_high_risk_files` and `build_git_recommendations`.

### 2.5 Intelligence, Scoring, Recommendation & Governance Services (`backend/app/ml/`, `backend/app/services/`, `backend/app/llm/`)
- **XGBoost Risk Model**: `backend/app/ml/risk_model.py` — `XGBoostRiskModel` (singleton). Trains `xgb.XGBRegressor(n_estimators=50, max_depth=3, learning_rate=0.08)` on 1,000 synthetic release samples (`healthy` 40%, `moderate` 30%, `high_risk` 18%, `critical` 12%) across 13 features (`FEATURE_METADATA`). Falls back to `_compute_statistical_score()` if `xgboost`/`numpy` are absent. Enforces a `blocker_floor` when `open_blockers > 0`, and computes ranked `RiskDriver` attribution percentages (`drivers[:6]`).
- **Hybrid Risk Engine**: `backend/app/services/hybrid_risk_engine.py` — `HybridRiskEngine.evaluate()`:
  1. Computes deterministic weighted score (`CODE=0.25`, `TEST=0.25`, `DEFECT=0.30`, `OPERATIONS=0.20`).
  2. Extracts 13 features and invokes `XGBoostRiskModel().predict(features)`.
  3. Blends scores: `0.50 * xgb_score + 0.50 * det_score`.
  4. Applies sequential Hard Gates (`if/elif`): Gate A (`open_blockers > 0` -> `max(blended, 0.90)`), Gate B (`pass_rate_pct < 92.0` -> `max(blended, 0.80)`), Gate C (`staging_rollbacks_7d >= 2` -> `max(blended, 0.85)`).
  5. Clamps to `[0.02, 0.99]`, maps to `Severity` (`>=0.80 CRITICAL`, `>=0.60 HIGH`, `>=0.30 MEDIUM`, else `LOW`), and computes `RiskTrend`.
- **Recommendation Engine**: `backend/app/services/recommendation_engine.py` — converts domain metrics into concrete remediation text (`recommendations`) and structured `RequiredAction` checklist items (`ACT-DEF-*`, `ACT-TST-*`, `ACT-OPS-*`, `ACT-COD-*`, plus mandatory `ACT-GOV-*`).
- **Approval Service**: `backend/app/services/approval_service.py` — manages `ApprovalStatus` (`PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `CHANGES_REQUESTED`) and `actions_completed` checklist toggles in `release_approvals` DB table with `_IN_MEMORY_APPROVALS` and `_IN_MEMORY_ACTION_TOGGLES` fallbacks; enforces `deployment_blocked = (status != APPROVED)`.
- **LLM Explanation & Critic**:
  - `backend/app/llm/explanation_service.py` — calls Google Gemini (`google-genai` `client.models.generate_content`) at `temperature=0.2` using structured evidence and shared `git_agent/prompts.py`.
  - `backend/app/llm/critic_service.py` — validates LLM explanations against deterministic evidence via Gemini JSON schema (`CriticValidation`); wired into both `multi_agent_orchestrator.py` and `git_agent/nodes.py`.
- **GitHub & Historical Analysis Services**:
  - `backend/app/github/` (`client.py`, `cache.py`, `releases.py`, `commits.py`, `prs.py`, `pull_requests.py`) — async `httpx` GitHub REST API client with local JSON disk cache (`data/raw/github/`). (`get_pull_requests_for_commits` in `pull_requests.py` is a `pass` stub).
  - `backend/app/services/github_service.py`, `metrics_service.py`, `baseline_service.py`, `risk_service.py`, `persistence_service.py` — GitHub release comparison, 17-feature `GitMetrics` computation, Z-score/ratio historical baseline anomaly analysis, and ORM persistence.

### 2.6 Data Storage & Scripts (`backend/app/db/`, `backend/app/models/`, `backend/alembic/`, `backend/scripts/`)
- **Database Engine**: `backend/app/db/database.py` — attempts PostgreSQL connection (with 5s daemon-thread timeout to guard DNS hangs), automatically falling back to local SQLite (`backend/app/releaseshield.db`).
- **ORM Models (`backend/app/models/`)**: `Repository`, `Release`, `GitMetricsDB`, `RiskAssessmentDB`, `ApprovalRecord`.
- **Alembic**: `backend/alembic/env.py`, `backend/alembic/versions/07e38a47e7ca_initial_schema.py`.
- **CLI Scripts**: `scripts/collect_historical_releases.py` (root), `backend/scripts/collect_historical_releases.py`, `backend/scripts/evaluate_risk_accuracy.py`, `backend/scripts/migrate_dependency_changes.py`.

---

## 3. Main Runtime Flows End-to-End

### Flow A: Primary Multi-Agent Release Risk Assessment (`POST /api/releases/analyze`)
1. User configures `repository`, `release`, `release_type`, `target_environment`, and `scenario` in `RiskDashboard.tsx` and clicks **Run Multi-Agent Risk Assessment**.
2. Frontend `analyzeRelease()` (`frontend/src/services/api.ts`) sends `POST http://localhost:8000/api/releases/analyze` with `ReleaseAnalysisRequest` JSON.
3. `releases.py` validates input and invokes `multi_agent_orchestrator.ainvoke({"request": ...})`:
   - `gather_adapter_data`: `GitAdapter` queries `GitHubService` (cached in `data/raw/github/` or live GitHub API) and falls back to synthetic metrics on error; `TestAdapter`, `DefectAdapter`, and `OperationsAdapter` return custom overrides or scenario preset telemetry.
   - `run_domain_agents`: `CodeAgent`, `TestAgent`, `DefectAgent`, and `OperationsAgent` compute domain scores, severities, and `RiskFinding` items.
   - `run_hybrid_risk_engine`: `HybridRiskEngine` computes weighted deterministic score, runs `XGBoostRiskModel.predict()` for ML probability + top 6 `RiskDriver` items, blends 50/50, and enforces Hard Gates A/B/C.
   - `generate_recommendations`: `RecommendationEngine` produces concrete recommendations and `RequiredAction` checklist items (always appending `Mandatory Human Gatekeeper Sign-Off`).
   - `generate_explanation`: `LLMExplanationService` calls Gemini API (`google-genai`), falling back to a deterministic structured Markdown template if unavailable.
   - `finalize_unified_report`: `ApprovalService.get_approval()` retrieves sign-off status from DB/memory and returns `UnifiedRiskReport`.
4. `releases.py` overlays any checklist statuses from `_ACTION_TOGGLE_STORE` and returns JSON to React, which renders all dashboard sections.

### Flow B: Checklist Action Toggle & Mandatory Human Gatekeeper Sign-Off
1. Reviewer toggles checklist item -> `POST /api/releases/actions/toggle` -> updates `_ACTION_TOGGLE_STORE` in `releases.py`.
2. Reviewer enters `approver_name`, `approver_role`, `notes` and clicks **Approve Release** or **Reject Release** -> `POST /api/releases/approval` -> `ApprovalService.submit_approval()` stores record in `_IN_MEMORY_APPROVALS` and attempts insert into `release_approvals` table (DB), returning `HumanApprovalDetails` (`deployment_blocked = False` only if `APPROVED`).

### Flow C: Offline Historical Data Collection & Evaluation (CLI Scripts)
1. `backend/scripts/collect_historical_releases.py` fetches past releases via GitHub API and runs the 11-node `git_agent` LangGraph workflow (`validate_input` -> ... -> `evidence_critic` <-> `generate_llm_explanation` -> `finalize_report`), persisting `Repository`, `Release`, `GitMetricsDB`, and `RiskAssessmentDB` to PostgreSQL/SQLite.
2. `backend/scripts/evaluate_risk_accuracy.py` compares stored `RiskAssessmentDB` predictions against subsequent hotfix releases within 14 days.

---

## 4. External Services, APIs, LLMs & Databases
- **GitHub REST API (`https://api.github.com`)**: Accessed asynchronously via `httpx` (`app/github/client.py`) using optional `GITHUB_TOKEN`, with JSON disk caching under `data/raw/github/`.
- **Google Gemini API**: Accessed via `google-genai` SDK (`app/llm/explanation_service.py`, `app/llm/critic_service.py`) using `LLM_API_KEY` and `LLM_MODEL` (`gemini-1.5-pro` default in `config.py`; `gemini-3.8-flash` noted in `SETUP.md`).
- **PostgreSQL / Supabase (Primary DB) & SQLite (Fallback DB)**: Managed via SQLAlchemy (`app/db/database.py`); `docker-compose.yml` defines `postgres:15-alpine`. Automatically falls back to `backend/app/releaseshield.db`.
- **External CI / Issue Trackers / APM (Planned Only)**: JUnit/pytest/Jest/SonarQube, Jira/Bugzilla/GitHub Issues, GitHub Actions/GitLab CI/ArgoCD/Datadog/Prometheus are referenced in adapter docstrings (`test_adapter.py`, `defect_adapter.py`, `ops_adapter.py`) as planned integrations, currently backed by synthetic presets or request overrides.

---

## 5. Data Models & Relationships

### SQLAlchemy ORM Models (`backend/app/models/`)
- `Repository` (`repositories`): `id` (PK), `owner`, `name`, `created_at`. Unique `(owner, name)`.
- `Release` (`releases`): `id` (PK), `repository_id` (FK -> `repositories.id`), `tag_name`, `previous_tag`, `published_at`, `created_at`. Unique `(repository_id, tag_name)`. **1:N** from `Repository`.
- `GitMetricsDB` (`git_metrics`): `id` (PK), `release_id` (FK -> `releases.id`, `ON DELETE CASCADE`, unique), 17 git/PR/churn metric columns. **1:1** with `Release`.
- `RiskAssessmentDB` (`risk_assessments`): `id` (PK), `release_id` (FK -> `releases.id`, `ON DELETE CASCADE`, unique), `risk_score`, `risk_level`, `confidence`, `trend`, `findings_json`, `llm_explanation`. **1:1** with `Release`.
- `ApprovalRecord` (`release_approvals`): `id` (PK), `repository` (string), `release` (string), `status`, `approver_name`, `approver_role`, `notes`, `actions_completed` (JSON), `created_at`, `updated_at`. (Standalone table keyed logically by `repository` + `release`, no FK to `releases`).

### Key Pydantic Domain Schemas (`backend/app/schemas/unified_risk.py`)
- `ReleaseAnalysisRequest` -> produces `UnifiedRiskReport`, which composes `HybridEngineBreakdown`, `List[RiskDriver]`, 4 `AgentResult` objects (`code_agent`, `test_agent`, `defect_agent`, `operations_agent`, each containing `List[RiskFinding]`), `List[RequiredAction]`, and `HumanApprovalDetails`.

---

## 6. Implemented vs. Planned / Partial in Codebase

| Feature / Component | Status in Codebase | Evidence / Notes |
| :--- | :--- | :--- |
| **React RiskDashboard UI** | **Implemented** | `frontend/src/components/RiskDashboard.tsx` (766 lines) |
| **FastAPI REST API (`/health`, `/analyze`, `/scenarios`, `/repositories`, `/versions`, `/history`, `/approval`, `/actions/toggle`)** | **Implemented** | `backend/app/api/routes/releases.py`, `health.py` |
| **4-Agent LangGraph Orchestrator** | **Implemented** | `backend/app/agents/multi_agent_orchestrator.py` (linear 6-node graph) |
| **4 Deterministic Domain Agents** | **Implemented** | `code_agent.py`, `test_agent.py`, `defect_agent.py`, `operations_agent.py` |
| **Hybrid Risk Engine + XGBoost Model** | **Implemented** | `hybrid_risk_engine.py`, `ml/risk_model.py` (trained on 1,000 synthetic samples at init) |
| **Recommendation Engine & Action Checklist** | **Implemented** | `recommendation_engine.py` |
| **Mandatory Human Gatekeeper Approval** | **Implemented** | `approval_service.py` (DB + in-memory fallback) |
| **GitHub API Integration + Disk Cache** | **Implemented** | `app/github/*`, `git_adapter.py` (falls back to synthetic on failure) |
| **Gemini LLM Explanation + Deterministic Fallback** | **Implemented** | `explanation_service.py`, `multi_agent_orchestrator.py` |
| **PostgreSQL + Automatic SQLite Fallback** | **Implemented** | `app/db/database.py` (`init_db()` on FastAPI lifespan startup) |
| **Docker Compose (`backend` + `postgres:15-alpine`)** | **Implemented** | `docker-compose.yml`, `backend/Dockerfile` |
| **Legacy `git_agent` Workflow + Critic Loop** | **Implemented (CLI-only)** | `app/agents/git_agent/workflow.py` (used by `collect_historical_releases.py`, not exposed as an HTTP route) |
| **CriticService in Multi-Agent Flow** | **Implemented** | `critic_service.py` wired into `generate_explanation_node()` in `multi_agent_orchestrator.py` (1 retry on rejection) |
| **Live CI / Jira / APM Connectors** | **Planned Only (Synthetic/Mock)** | Mentioned in `TestAdapter`, `DefectAdapter`, `OperationsAdapter` docstrings; no live HTTP clients exist |
| **DB Persistence for Action Toggles** | **Implemented** | `ApprovalService.toggle_action()` persists into `ApprovalRecord.actions_completed` with `_IN_MEMORY_ACTION_TOGGLES` fallback |
| **DB Persistence of `UnifiedRiskReport` & Dynamic Trend** | **Implemented** | `multi_agent_orchestrator.py` persists via `_persist_unified_assessment()` and queries prior `RiskAssessmentDB` scores |
| **Frontend Container / CI/CD Pipeline** | **Not Configured** | No frontend Dockerfile in `docker-compose.yml`; no `.github/workflows/` directory |
| **Multi-page Routing (`react-router-dom`)** | **Unused Dependency** | Listed in `frontend/package.json` but `App.tsx` renders only `RiskDashboard` |
| **`pull_requests.py:get_pull_requests_for_commits`** | **Placeholder / Stub** | Unimplemented `pass` body (`git_agent/prompts.py` & `tools.py` are now implemented) |
