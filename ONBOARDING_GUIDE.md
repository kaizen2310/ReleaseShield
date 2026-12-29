# ReleaseShield — New Developer Onboarding & End-to-End Architecture Guide

> **Purpose of this Document:** This guide is written directly from the ReleaseShield codebase as a single source of truth for new engineers joining the project. It explains **what** ReleaseShield is, **how** every subsystem works underneath, and **how data flows end to end** across the React frontend, FastAPI backend, LangGraph workflows, Hybrid Risk Engine (Deterministic Agents + XGBoost), Google Gemini + Critic pipeline, and SQLite/PostgreSQL persistence layer.

---

## Table of Contents

1. [Project Mission & Core Governance Principle](#1-project-mission--core-governance-principle)
2. [Repository Map & File Ownership](#2-repository-map--file-ownership)
3. [System Architecture & Startup Lifecycle](#3-system-architecture--startup-lifecycle)
4. [End-to-End Request Flow (`POST /api/releases/analyze`)](#4-end-to-end-request-flow-post-apireleasesanalyze)
   - [Step 1: Frontend Trigger & API Contract](#step-1-frontend-trigger--api-contract)
   - [Step 2: Node 1 — Telemetry Ingestion (`gather_adapter_data_node`)](#step-2-node-1--telemetry-ingestion-gather_adapter_data_node)
   - [Step 3: Node 2 — Deterministic Domain Agents (`run_domain_agents_node`)](#step-3-node-2--deterministic-domain-agents-run_domain_agents_node)
   - [Step 4: Node 3 — Hybrid Risk Engine & XGBoost (`run_hybrid_risk_engine_node`)](#step-4-node-3--hybrid-risk-engine--xgboost-run_hybrid_risk_engine_node)
   - [Step 5: Node 4 — Actionable Recommendations (`generate_recommendations_node`)](#step-5-node-4--actionable-recommendations-generate_recommendations_node)
   - [Step 6: Node 5 — Grounded LLM Narrative & Critic (`generate_explanation_node`)](#step-6-node-5--grounded-llm-narrative--critic-generate_explanation_node)
   - [Step 7: Node 6 — Persistence & Report Assembly (`finalize_unified_report_node`)](#step-7-node-6--persistence--report-assembly-finalize_unified_report_node)
   - [Step 8: Post-Graph Route Overlay (`releases.py`)](#step-8-post-graph-route-overlay-releasespy)
5. [Interactive Governance Flows: Checklist & Human Gatekeeper](#5-interactive-governance-flows-checklist--human-gatekeeper)
6. [The Second Pipeline: Historical CLI Git-Agent (`git_agent/`)](#6-the-second-pipeline-historical-cli-git-agent-git_agent)
7. [Database Schema, ORM Models & Fallback Mechanics](#7-database-schema-orm-models--fallback-mechanics)
8. [Complete REST API Reference](#8-complete-rest-api-reference)
9. [Frontend Architecture (`RiskDashboard.tsx`)](#9-frontend-architecture-riskdashboardtsx)
10. [Local Development, Configuration & Testing](#10-local-development-configuration--testing)
11. [Developer Cheat Sheet: Where to Change What](#11-developer-cheat-sheet-where-to-change-what)

---

## 1. Project Mission & Core Governance Principle

**ReleaseShield** is an agentic, explainable software release readiness and risk-assessment platform. When an engineering team prepares to ship a software release (e.g., `facebook/react @ v19.0.0`), ReleaseShield evaluates telemetry across four engineering domains:

1. **Code / Git** — code churn, changed files, PR merge velocity, and sensitive file touches.
2. **Test** — automated test pass rate, coverage percentage & delta, flaky tests, and untested critical modules.
3. **Defect** — open P0 blockers, P1 criticals, defect density per KLOC, bug escape rate, and regressions.
4. **Operations** — CI/CD pipeline success rate, staging deploy health, 7-day staging rollbacks, infrastructure drift, P95 latency delta, and error budget burn.

> **Strict Governance Rule (Human-in-the-Loop):** ReleaseShield is **strictly advisory**. Automated production deployment is disabled by design (`deployment_blocked = True` in `HumanApprovalDetails`). Deployment only becomes unblocked (`deployment_blocked = False`) when an authorized human gatekeeper (Release Manager, QA Lead, VP of Engineering, DevOps/SRE Lead, or Tech Lead) explicitly submits an `APPROVED` decision via `POST /api/releases/approval`.

---

## 2. Repository Map & File Ownership

All active source code lives under `ReleaseShield/`:

```text
ReleaseShield/
├── .env / .env.example                 # Runtime secrets & DB/API settings (loaded by app/config.py)
├── docker-compose.yml                  # Containerized FastAPI backend (:8000) + PostgreSQL 15 (:5432)
├── run_backend.bat                     # Windows launcher for FastAPI + Uvicorn (:8000)
├── run_frontend.bat                    # Windows launcher for Vite + React (:5173)
├── run_tests.bat                       # Windows pytest runner (`run_tests.bat fast` skips live LLM tests)
├── README.md                           # High-level project documentation
├── SETUP.md                            # Quick setup instructions
├── ONBOARDING_GUIDE.md                 # This deep-dive onboarding & architecture guide
│
├── backend/
│   ├── pyproject.toml                  # Dependencies (FastAPI, LangGraph, XGBoost, SQLAlchemy, google-genai)
│   ├── Dockerfile                      # Python 3.11-slim + uv container build
│   ├── alembic.ini & alembic/          # Alembic migration config (initial revision 07e38a47e7ca)
│   ├── app/
│   │   ├── main.py                     # FastAPI instantiation, CORS (*), lifespan init_db(), router mounting
│   │   ├── config.py                   # Pydantic BaseSettings (.env reader)
│   │   ├── releaseshield.db             # Local SQLite fallback database
│   │   ├── db/database.py              # Engine setup (5s PG timeout -> SQLite fallback), SessionLocal, init_db()
│   │   ├── models/                     # 5 SQLAlchemy ORM tables
│   │   ├── schemas/                    # Pydantic request/response contracts (unified_risk, metrics, risk, release)
│   │   ├── api/routes/                 # health.py (/api/health) and releases.py (/api/releases/*)
│   │   ├── adapters/                   # BaseAdapter, GitAdapter, TestAdapter, DefectAdapter, OperationsAdapter, ScenarioManager
│   │   ├── github/                     # Async GitHub REST v3 client, disk cache, releases, commits, prs
│   │   ├── agents/
│   │   │   ├── multi_agent_orchestrator.py  # Primary 6-node LangGraph workflow for POST /api/releases/analyze
│   │   │   ├── code_agent.py                # Deterministic Code / Git domain scorer
│   │   │   ├── test_agent.py                # Deterministic Test / QA domain scorer
│   │   │   ├── defect_agent.py              # Deterministic Defect domain scorer
│   │   │   ├── operations_agent.py          # Deterministic Operations / CI-CD domain scorer
│   │   │   └── git_agent/                   # Secondary 11-node CLI workflow for historical baseline collection
│   │   ├── ml/risk_model.py            # XGBoostRiskModel singleton (13 features, 1000-sample trainer, RiskDrivers)
│   │   ├── llm/                        # LLMExplanationService & CriticService (Google GenAI SDK)
│   │   ├── services/                   # HybridRiskEngine, RecommendationEngine, ApprovalService, PersistenceService,
│   │   │                               # GitHubService, MetricsService, BaselineService, RiskService
│   │   └── utils/dates.py              # ISO-8601 GitHub date parser
│   ├── scripts/
│   │   ├── collect_historical_releases.py   # Runs git_agent workflow to seed historical baselines
│   │   ├── evaluate_risk_accuracy.py        # Benchmarks predicted HIGH/CRITICAL vs 14-day post-release hotfixes
│   │   └── migrate_dependency_changes.py    # One-off ALTER TABLE helper for git_metrics.dependency_changes
│   └── tests/                          # Automated pytest suite (isolated temp SQLite DB via conftest.py)
│
├── frontend/
│   ├── package.json                    # React 19.2.8, TypeScript ~6.0.2, Vite 8.3.0, Tailwind 4.3.3, Axios
│   └── src/
│       ├── App.tsx                     # Root shell rendering <RiskDashboard />
│       ├── types/index.ts              # TypeScript mirrors of backend Pydantic schemas
│       ├── services/api.ts             # Axios HTTP client pointing to VITE_API_BASE_URL or localhost:8000/api
│       └── components/RiskDashboard.tsx # Single-page dashboard (config form, gate banner, hybrid card, drivers, agents, checklist, report)
│
├── data/raw/github/                    # Cached GitHub API JSON payloads & *_headers.json (facebook/react, expressjs/express)
├── scripts/collect_historical_releases.py   # Standalone root historical ingestion script (bypasses git_agent LLM/risk nodes)
├── report_diagrams/                    # 16 architecture & methodology diagrams (PNG + SVG + Python generators)
└── project_screenshot/                 # 11 UI & Swagger captures + screenshots_index.md
```

---

## 3. System Architecture & Startup Lifecycle

### 3.1 Four-Tier Architecture

ReleaseShield separates concerns into four layers:

1. **Presentation Tier (`frontend/`, port `5173`)**: A React 19 + Tailwind CSS SPA (`RiskDashboard.tsx`) that communicates exclusively via JSON over HTTP (`services/api.ts`) with FastAPI.
2. **API & Adapter Ingestion Tier (`backend/app/api/` & `adapters/`, port `8000`)**: FastAPI validates incoming payloads via Pydantic (`ReleaseAnalysisRequest`), resolves GitHub telemetry via `GitAdapter` (live or cached), and loads simulated/custom Test, Defect, and Operations telemetry via domain adapters.
3. **Orchestration & Hybrid Intelligence Tier (`agents/`, `services/`, `ml/`, `llm/`)**:
   - **LangGraph `StateGraph`** (`multi_agent_orchestrator.py`) sequences 6 async nodes over a typed `MultiAgentState` dictionary.
   - **Four Deterministic Domain Agents** evaluate rule thresholds and emit `RiskFinding` evidence.
   - **`HybridRiskEngine` + `XGBoostRiskModel`** blend deterministic rules (50%) and ML regression (50%), apply sequential hard safety gates, and attribute top 6 risk drivers.
   - **`RecommendationEngine`** converts findings into role-assigned `RequiredAction` tasks.
   - **`LLMExplanationService` + `CriticService`** generate and fact-check a Markdown narrative via Google Gemini, falling back to deterministic Markdown if Gemini is unconfigured or offline.
4. **Persistence & Cache Tier (`db/`, `models/`, `github/cache.py`)**:
   - SQLAlchemy connects to PostgreSQL/Supabase if reachable within 5 seconds, or silently falls back to `backend/app/releaseshield.db` (SQLite).
   - `GitHubCache` stores/reads raw GitHub REST API responses in `data/raw/github/*.json`.

### 3.2 What Happens at Backend Boot (`uvicorn app.main:app`)

When the FastAPI process starts:
1. **`app/config.py`** instantiates `settings = Settings()`, reading `ReleaseShield/.env` via `pydantic-settings` (`GITHUB_TOKEN`, `LLM_API_KEY`, `LLM_MODEL` defaulting to `"gemini-1.5-pro"`, `DATABASE_URL` or `POSTGRES_*` vars).
2. **`app/db/database.py`** runs at module import time:
   - If `"postgresql"` is in `settings.SQLALCHEMY_DATABASE_URI`, `_try_pg_connect_with_timeout(uri, timeout_seconds=5)` spawns a daemon thread with `connect_timeout=3` to test connectivity. Why a daemon thread? So a hung DNS lookup (e.g., an offline Supabase host) never freezes backend startup.
   - If PostgreSQL fails or times out after 5s, it logs a warning and binds SQLAlchemy to `sqlite:///backend/app/releaseshield.db` with `check_same_thread=False`.
3. **`app/api/routes/releases.py`** compiles the LangGraph workflow once at module import: `multi_agent_orchestrator = create_multi_agent_orchestrator()`.
4. **`app/main.py` lifespan hook** calls `init_db()`, which imports `app.models` and executes `Base.metadata.create_all(bind=engine)` to ensure all 5 tables exist.
5. **Lazy ML Training**: `XGBoostRiskModel` uses `__new__` singleton initialization. The first time `HybridRiskEngine.evaluate()` instantiates `XGBoostRiskModel()`, it generates 1,000 synthetic release samples (`np.random.seed(42)`) and fits an `xgb.XGBRegressor`. Subsequent requests reuse the in-memory singleton.

### 3.3 What Happens at Frontend Boot (`RiskDashboard.tsx`)

On mount (`useEffect` with `[]`), `RiskDashboard` fires three parallel requests:
- `GET /api/releases/scenarios` -> populates the 5 preset buttons.
- `GET /api/releases/repositories` -> populates the Repository dropdown (defaulting to `facebook/react`).
- `GET /api/releases/versions?repository=facebook/react` -> populates the Target Release Tag dropdown (auto-selecting the first `cached` tag, e.g., `v19.0.0`, or `list[0]`). An incremental `versionsReqIdRef` counter discards stale responses if the user switches repositories rapidly.

---

## 4. End-to-End Request Flow (`POST /api/releases/analyze`)

This is the core runtime execution path of ReleaseShield.

### Step 1: Frontend Trigger & API Contract

When the user clicks **Run Multi-Agent Risk Assessment**, `RiskDashboard.handleAnalyze()` validates that `repository` and `release` are non-empty and sends a `ReleaseAnalysisRequest` JSON body to `POST /api/releases/analyze`:

```json
{
  "repository": "facebook/react",
  "release": "v19.0.0",
  "release_type": "MINOR",
  "target_environment": "production",
  "scenario": "standard_healthy"
}
```
*(API callers can also pass `historical_window` (default `10`), `custom_test_metrics`, `custom_defect_metrics`, and `custom_operations_metrics`.)*

In `backend/app/api/routes/releases.py`:
- Rejects with **HTTP 400** if `"/"` is missing from `repository` or `release` is empty.
- Invokes `await multi_agent_orchestrator.ainvoke({"request": request.model_dump()})`.

---

### Step 2: Node 1 — Telemetry Ingestion (`gather_adapter_data_node`)

`gather_adapter_data_node` builds a `context` dict and sequentially calls `fetch_data(repo, release, context)` on the four adapters (`backend/app/adapters/`):

1. **`GitAdapter` (`git_adapter.py`)**:
   - Splits `repository` on the first `"/"` into `(owner, name)`.
   - Calls `GitHubService.get_release_data(owner, name, release)`:
     - Fetches target release (`GET /repos/{owner}/{name}/releases/tags/{tag}`).
     - Fetches up to 100 releases (`GET /repos/{owner}/{name}/releases?per_page=100`), sorts descending by `published_at`/`created_at`, and locates the immediately preceding non-draft, non-prerelease tag.
     - Fetches the commit/file comparison (`GET /repos/{owner}/{name}/compare/{previous_tag}...{tag}`).
   - **Disk Cache (`app/github/cache.py` & `client.py`)**: Before any live HTTP call, `GitHubClient.get(..., use_cache=True)` checks `data/raw/github/{owner}_{name}_{sanitized_endpoint}.json` (plus `*_headers.json` for `Link` pagination). Cache hits bypass the network completely. Cache misses hit `https://api.github.com` via async `httpx` (using `Bearer GITHUB_TOKEN` if configured) and write the JSON response to disk.
   - **PR Enrichment (`app/github/prs.py`)**: If both release dates exist, searches merged PRs via `/search/issues` (`is:pr is:merged merged:{prev}..{target}`, up to 5 pages) and fetches individual PR details (`/pulls/{number}`) for up to **50 PRs** to stay within GitHub rate limits.
   - **Feature Calculation (`MetricsService.calculate_metrics`)**: Computes 18 fields in `GitMetrics` (`release_interval_days` clamped `>= 1`, `commit_count`, `merge_commit_count` where `len(parents) > 1`, `unique_contributors`, `commits_per_day`, `commits_per_contributor`, `files_changed`, `lines_added`, `lines_deleted`, `code_churn = additions + deletions`, `avg_changes_per_file`, `dependency_changes` matching 12 manifest/lockfile names like `package.json`/`requirements.txt`/`go.mod`/`Cargo.toml`, `pr_count`, `merged_pr_count`, `avg_pr_merge_time_hours`, `max_pr_merge_time_hours`, `large_pr_count` for PRs with `>= 1000` changed lines).
   - **Sensitive Path Count (`count_high_risk_files` in `git_agent/tools.py`)**: Counts comparison files whose lowercase path contains any of: `"auth"`, `"security"`, `"config"`, `"docker"`, `"migration"`, `"payment"`, `"core"`.
   - **Offline / Missing-Baseline Fallback**: If `GitHubService` raises any exception (offline, rate-limited, unknown tag, or oldest release with no previous tag), `GitAdapter` silently falls back to `_generate_synthetic_git()`, emitting scenario-aligned metrics with `"is_synthetic": True`.

2. **`TestAdapter`, `DefectAdapter`, `OperationsAdapter`**:
   - Each adapter checks `context` first for `custom_test_metrics`, `custom_defect_metrics`, or `custom_operations_metrics`. If provided, those values pass straight through.
   - Otherwise, each adapter returns deterministic synthetic telemetry keyed by `scenario` (`ScenarioManager.PRESETS`):
     - `standard_healthy` (default fallback for unrecognized scenario IDs)
     - `high_risk_hotfix`
     - `test_regression`
     - `blocker_defects`
     - `ops_instability`

---

### Step 3: Node 2 — Deterministic Domain Agents (`run_domain_agents_node`)

Each agent validates its input dict with its Pydantic model (`CodeMetrics`, `TestMetrics`, `DefectMetrics`, `OperationsMetrics`), starts from a clean baseline score, evaluates deterministic threshold checks, and computes its final domain score as **`max()` across triggered rules** (findings do not sum additively; the worst violation sets the domain's risk score):

#### A. `CodeAgent` (`backend/app/agents/code_agent.py`)
- **Base Score:** `0.10` | **Confidence:** `0.90`
- **Rules:**
  - `code_churn > 5000` -> `MEDIUM` (`0.55`), or `> 8000` -> `HIGH` (`0.80`) (`CODE_CHURN`)
  - `files_changed > 80` -> `MEDIUM` (`0.50`), or `> 120` -> `HIGH` (`0.70`) (`CHANGE_SCOPE`)
  - `pr_count > 0 and avg_pr_merge_time_hours < 4.0` -> `HIGH` (`0.65`) (`RUSHED_PR_REVIEW`)
  - `high_risk_files_touched >= 5` -> `MEDIUM` (`0.50`), or `>= 10` -> `HIGH` (`0.75`) (`CRITICAL_COMPONENTS`)
- **Level Mapping:** `>= 0.75` `HIGH`, `>= 0.40` `MEDIUM`, else `LOW`.

#### B. `TestAgent` (`backend/app/agents/test_agent.py`)
- **Base Score:** `0.05` | **Confidence:** `0.95`
- **Rules:**
  - `pass_rate_pct < 100.0` -> `MEDIUM` (`0.45`); `< 95.0` -> `HIGH` (`0.75`); `< 90.0` -> `CRITICAL` (`0.90`) (`TEST_FAILURES`)
  - `coverage_delta_pct < -3.0` -> `MEDIUM` (`0.55`); `< -7.0` -> `HIGH` (`0.80`) (`COVERAGE_DROP`)
  - `flaky_tests_count > 0` -> `MEDIUM` (`0.40`); `>= 8` -> `HIGH` (`0.65`) (`FLAKY_TESTS`)
  - non-empty `untested_critical_modules` -> `HIGH` (`0.85`) (`UNTESTED_CRITICAL_PATH`)
- **Level Mapping:** `>= 0.80` `CRITICAL`, `>= 0.60` `HIGH`, `>= 0.35` `MEDIUM`, else `LOW`.

#### C. `DefectAgent` (`backend/app/agents/defect_agent.py`)
- **Base Score:** `0.05` | **Confidence:** `0.95`
- **Rules:**
  - `open_blockers > 0` -> `CRITICAL` (`0.95`, marked `HARD RELEASE GATE`) (`BLOCKER_DEFECTS`)
  - `open_critical > 0` -> `MEDIUM` (`0.50`); `>= 3` -> `HIGH` (`0.75`) (`CRITICAL_DEFECTS`)
  - `defect_density_per_kloc > 1.5` -> `MEDIUM` (`0.45`); `> 2.5` -> `HIGH` (`0.70`) (`DEFECT_DENSITY`)
  - `regression_defects > 0` -> `MEDIUM` (`0.45`); `>= 2` -> `HIGH` (`0.75`) (`REGRESSION_DEFECTS`)
- **Level Mapping:** `>= 0.85` `CRITICAL`, `>= 0.60` `HIGH`, `>= 0.30` `MEDIUM`, else `LOW`.

#### D. `OperationsAgent` (`backend/app/agents/operations_agent.py`)
- **Base Score:** `0.05` | **Confidence:** `0.92`
- **Rules:**
  - `staging_rollbacks_7d > 0` -> `HIGH` (`0.75`); `>= 2` -> `CRITICAL` (`0.90`) (`STAGING_ROLLBACKS`)
  - `pipeline_success_rate_pct < 95.0` -> `MEDIUM` (`0.50`); `< 80.0` -> `HIGH` (`0.80`) (`PIPELINE_INSTABILITY`)
  - `infra_config_drift == True` -> `HIGH` (`0.70`) (`INFRA_DRIFT`)
  - `error_budget_burn_pct > 20.0 or p95_latency_delta_ms > 100.0` -> `HIGH` (`0.75`) (`PERFORMANCE_DEGRADATION`)
- **Level Mapping:** `>= 0.85` `CRITICAL`, `>= 0.60` `HIGH`, `>= 0.30` `MEDIUM`, else `LOW`.

*(Implementation detail: In findings where `score=score` is passed after `score = max(score, ...)`, the finding's `score` reflects the running max up to that check.)*

---

### Step 4: Node 3 — Hybrid Risk Engine & XGBoost (`run_hybrid_risk_engine_node`)

First, `_get_previous_risk_scores(repository, current_release, limit=3)` queries `RiskAssessmentDB` joined with `Release` and `Repository`, filtering `Release.tag_name != current_release` so re-analyzing the same tag does not compare a release against itself.

Then `HybridRiskEngine.evaluate()` (`backend/app/services/hybrid_risk_engine.py`) executes 6 steps:

1. **Weighted Deterministic Rule Score (`det_score`)**:
   $$\text{det\_score} = \text{clamp}\big(0.25 \cdot S_{\text{code}} + 0.25 \cdot S_{\text{test}} + 0.30 \cdot S_{\text{defect}} + 0.20 \cdot S_{\text{ops}},\ 0.05,\ 1.0\big)$$
   Rounded to 2 decimal places.

2. **13-Feature Vector Extraction**:
   Maps agent metrics into `features` (`code_churn`, `files_changed`, `avg_pr_merge_time_hours`, `high_risk_files`, `test_pass_rate_pct`, `coverage_delta_pct`, `flaky_tests_count`, `open_blockers`, `open_critical`, `defect_density`, `pipeline_success_rate_pct`, `staging_rollbacks`, `infra_config_drift` as `1.0`/`0.0`).

3. **XGBoost Prediction & Attribution (`XGBoostRiskModel.predict()` in `backend/app/ml/risk_model.py`)**:
   - **Training:** `XGBRegressor(n_estimators=50, max_depth=3, learning_rate=0.08, subsample=0.85, colsample_bytree=0.85, objective="reg:squarederror", random_state=42)` trained once at singleton init on 1,000 synthetic rows distributed across `healthy` (40%, target `0.05–0.25`), `moderate` (30%, `0.35–0.55`), `high_risk` (18%, `0.65–0.82`), and `critical` (12%, `0.85–0.98`).
   - **Resilience Fallback:** If `xgboost` or `numpy` cannot be imported or `.predict()` fails, it falls back to `_compute_statistical_score()` using `DEFAULT_FEATURE_IMPORTANCES`.
   - **Blocker Safety Floor:** Whenever `open_blockers > 0`, `pred_score = max(pred_score, min(0.08 + open_blockers * 0.15, 0.95))`, guaranteeing P0 bugs register risk even if other features look healthy.
   - **Top 6 Risk Drivers:** For each of the 13 features, computes a normalized deviation `dev` relative to `BASELINES` (e.g., `(100 - val)/10` for pass/pipeline rate, `-val/3` for coverage drop, `(12 - val)/4` for fast PRs under 12h, `val * 5` for blockers, `val * 4` for rollbacks, `(val - base)/max(base, 1)` otherwise). Multiplies `importance * dev`, normalizes to `contribution_pct`, drops non-anomalous minor contributors (`pct < 3.0 and val <= base`), assigns `HIGH` (`>= 20%`), `MEDIUM` (`>= 8%`), or `LOW`, sorts descending, and returns the top 6 `RiskDriver` objects.

4. **50/50 Blend**:
   $$\text{blended} = 0.50 \cdot \text{xgb\_score} + 0.50 \cdot \text{det\_score}$$

5. **Sequential Hard Gates (`if / elif`)**:
   - **Gate A:** `open_blockers > 0` -> `blended = max(blended, 0.90)`
   - **Gate B:** `else if pass_rate_pct < 92.0` -> `blended = max(blended, 0.80)`
   - **Gate C:** `else if staging_rollbacks_7d >= 2` -> `blended = max(blended, 0.85)`
   *(Note: `if/elif` order means Gate A takes precedence in `hard_gate_reason` if multiple gates would apply.)*

6. **Final Clamp, Severity, Confidence & Trend**:
   - `final_score = round(min(max(blended, 0.02), 0.99), 2)`
   - Severity: `>= 0.80` `CRITICAL`, `>= 0.60` `HIGH`, `>= 0.30` `MEDIUM`, else `LOW`.
   - Trend vs `previous_scores[0]`: `> +0.08` -> `INCREASING`, `< -0.08` -> `DECREASING`, otherwise `STABLE` (including when no prior scores exist).
   - Node sets `confidence = 0.94` (fixed for the 4-domain multi-agent pipeline).

---

### Step 5: Node 4 — Actionable Recommendations (`generate_recommendations_node`)

`RecommendationEngine.generate()` (`backend/app/services/recommendation_engine.py`) avoids vague advice and inspects raw agent metrics to produce paired human-readable strings (`recommendations`) and structured checklist items (`required_actions`):

| Trigger Condition | Action ID Prefix | Priority | Owner Role |
| :--- | :--- | :--- | :--- |
| `open_blockers > 0` | `ACT-DEF-XX` | `BLOCKER` | `QA Lead / Tech Lead` |
| `open_critical >= 3` | `ACT-DEF-XX` | `HIGH` | `Engineering Manager` |
| `pass_rate_pct < 95.0` | `ACT-TST-XX` | `BLOCKER` (`<90%`) / `HIGH` | `QA Lead` |
| `coverage_delta_pct < -3.0` | `ACT-TST-XX` | `HIGH` | `Software Engineers` |
| `flaky_tests_count > 0` | `ACT-TST-XX` | `MEDIUM` | `SDET / QA Automation` |
| `staging_rollbacks_7d > 0` | `ACT-OPS-XX` | `HIGH` | `DevOps Lead / SRE` |
| `infra_config_drift == True` | `ACT-OPS-XX` | `HIGH` | `Platform Engineer` |
| `pipeline_success_rate_pct < 90.0` | `ACT-OPS-XX` | `MEDIUM` | `Release Engineer` |
| `high_risk_files_touched >= 5` or `code_churn > 6000` | `ACT-COD-XX` | `HIGH` | `Principal Architect` |
| `avg_pr_merge_time_hours < 4.0` and `pr_count > 0` | `ACT-COD-XX` | `MEDIUM` | `Release Manager` |
| **Always appended** | `ACT-GOV-XX` | `BLOCKER` (`HIGH`/`CRITICAL`) / `HIGH` | `Release Manager` |

If no domain recommendations fired, it inserts a nominal canary recommendation.

---

### Step 6: Node 5 — Grounded LLM Narrative & Critic (`generate_explanation_node`)

1. Bundles `repository`, `release`, `risk_score`, `risk_level`, `trend`, `confidence`, `hybrid_engine`, `risk_drivers`, combined `findings`, and `recommendations` into `evidence`.
2. Calls `LLMExplanationService.generate_explanation(evidence)` (`backend/app/llm/explanation_service.py`):
   - Uses `google-genai` (`genai.Client(api_key=settings.LLM_API_KEY)`) targeting `settings.LLM_MODEL` at `temperature=0.2` with `EXPLANATION_SYSTEM_PROMPT` (strictly forbidding invented metrics, score changes, or unsupported assumptions).
3. If an explanation is produced without `"Failed"` or `"Key not configured"`, calls `CriticService.validate_explanation(...)` (`backend/app/llm/critic_service.py`):
   - Uses Gemini Structured Outputs (`response_mime_type="application/json"`, `response_schema=CriticValidation`, `temperature=0.0`) with `CRITIC_SYSTEM_PROMPT`.
   - Rejects (`valid=False`) if the draft hallucinates numbers/PRs, contradicts `risk_score`, or invents unsupported fixes.
   - If rejected with `feedback`, `generate_explanation_node` retries `LLMExplanationService.generate_explanation()` **once** with `evidence["critic_feedback"]` injected into the prompt.
4. **Deterministic Fallback**: If `LLM_API_KEY` is missing, Gemini throws an exception, or the response contains `"Failed"` / `"Key not configured"`, the node synthesizes a clean, evidence-grounded Markdown summary directly from `risk_drivers[:4]`, agent summaries, `recommendations[:4]`, and the governance notice.

---

### Step 7: Node 6 — Persistence & Report Assembly (`finalize_unified_report_node`)

1. **`_persist_unified_assessment()`** opens a `SessionLocal()` DB session and calls `PersistenceService`:
   - `get_or_create_repository(db, owner, name)`
   - `get_or_create_release(db, repository_id, tag_name, previous_tag, published_at)`
   - `persist_metrics(...)` **only when** `not git_data.get("is_synthetic", True)` and `"release_interval_days" in raw_git_metrics` (so synthetic fallback runs never pollute real historical Git metrics!).
   - `persist_risk_assessment(...)` upserting `risk_score`, `risk_level`, `confidence`, `trend`, `findings_json`, and `llm_explanation`.
   - Any DB exception is caught and logged as a warning so the API still returns the assessment cleanly.
2. Reads current gatekeeper status via `ApprovalService.get_approval(repo, release)`.
3. Constructs and returns `UnifiedRiskReport.model_dump()` into `state["final_report"]`.

---

### Step 8: Post-Graph Route Overlay (`releases.py`)

Before returning HTTP 200 JSON from `POST /api/releases/analyze`, `releases.py`:
1. Loads persisted checklist statuses via `ApprovalService.get_action_statuses(repository, release)` and `_ACTION_TOGGLE_STORE`, updating each `required_actions[i]["status"]` so previously checked items stay checked across re-runs.
2. Attaches backward-compatible flat fields `report["metrics"]` (from `code_agent.metrics`) and `report["findings"]` (concatenation of all 4 agents' findings).

---

## 5. Interactive Governance Flows: Checklist & Human Gatekeeper

### 5.1 Toggling Checklist Actions (`POST /api/releases/actions/toggle`)
- Clicking **Mark Complete** (or unchecking) in `RiskDashboard.tsx` sends `ActionToggleRequest` (`repository`, `release`, `action_id`, `status`, optional `waiver_reason`).
- `releases.py` records the status in `_ACTION_TOGGLE_STORE` and calls `ApprovalService.toggle_action(...)`.
- `ApprovalService.toggle_action`:
  - Updates `_IN_MEMORY_ACTION_TOGGLES` keyed by `f"{repo.lower()}::{release.lower()}"`.
  - Queries the latest `ApprovalRecord` in `release_approvals` (case-insensitive `func.lower` match ordered by `id.desc()`).
  - If a row exists, merges `{**(rec.actions_completed or {}), action_id: status.value}` into the JSON column; otherwise inserts a new `PENDING_APPROVAL` row holding `actions_completed`.

### 5.2 Submitting Gatekeeper Sign-Off (`POST /api/releases/approval`)
- Clicking **Approve Release** or **Reject Release** sends `ApprovalSubmissionRequest` (`repository`, `release`, `status`, `approver_name`, `approver_role`, `notes`).
- `ApprovalService.submit_approval`:
  - Updates `_IN_MEMORY_APPROVALS`.
  - Reads any existing `actions_completed` from the latest DB record and `_IN_MEMORY_ACTION_TOGGLES` so checklist progress is preserved.
  - Appends a new `ApprovalRecord` row to `release_approvals` (providing an immutable audit trail per decision; `get_approval()` always reads the latest row by `id.desc()`).
  - Returns `HumanApprovalDetails` with `deployment_blocked = (status != ApprovalStatus.APPROVED)`.

---

## 6. The Second Pipeline: Historical CLI Git-Agent (`git_agent/`)

Alongside the web multi-agent pipeline, ReleaseShield contains an 11-node historical Git-only LangGraph pipeline in `backend/app/agents/git_agent/` (`workflow.py`, `nodes.py`, `state.py`):

```text
validate_input -> fetch_release -> collect_git_data -> calculate_features ->
load_historical_baseline -> analyze_anomalies -> calculate_risk ->
generate_recommendations -> generate_llm_explanation -> evidence_critic
   |-- (critic_feedback && retries < 2) --> generate_llm_explanation
   |-- (approved || retries >= 2) --------> finalize_report -> END
(Any node setting state["error"] short-circuits via should_continue -> finalize_report)
```

### How Historical Anomaly Scoring Differs from the Web Pipeline
- **`BaselineService` (`baseline_service.py`)**: Loads up to `historical_window` (default 10) previous `GitMetricsDB` rows for the repo and computes `mean`, `median`, `minimum`, `maximum`, `ratio = current / mean`, and sample `standard_deviation` (requiring `MIN_OBSERVATIONS = 3` before computing `std_dev` and `z_score`) across 8 numerical features (`code_churn`, `files_changed`, `commits_per_day`, `commits_per_contributor`, `avg_changes_per_file`, `avg_pr_merge_time_hours`, `unique_contributors`, `dependency_changes`).
- **`RiskService` (`risk_service.py`)**:
  - When `std_dev > 0`: uses Z-score (`>= 3.0` -> `HIGH` `0.85`, `>= 2.0` -> `MEDIUM` `0.55`).
  - When `std_dev == 0`: falls back to ratio (`>= 2.0` or `historical_mean == 0 and current > 0` -> `HIGH` `0.85`, `>= 1.5` -> `MEDIUM` `0.55`).
  - Aggregates 6 weighted categories (`CODE_CHURN` 0.25, `CHANGE_SCOPE` 0.20, `COMMIT_ACTIVITY` 0.20, `PR_ACTIVITY` 0.15, `CONTRIBUTOR_ACTIVITY` 0.10, `DEPENDENCY_CHANGES` 0.10).
  - Scales `confidence` by historical sample count (`0` -> `0.1`, `<3` -> `0.4`, `<5` -> `0.6`, `<10` -> `0.8`, `10+` -> `0.95`).
  - Determines `trend` using a `±0.10` delta against `previous_scores[0]` (returning `UNKNOWN` if none exist).

### CLI Scripts
1. **`backend/scripts/collect_historical_releases.py`**: Iterates through the latest `N` non-draft/non-prerelease GitHub tags and runs the full 11-node `git_agent` workflow for each `(current, previous)` pair.
2. **`scripts/collect_historical_releases.py`** (repo root): A lightweight standalone collector that fetches GitHub releases and stores `Repository`, `Release`, and `GitMetricsDB` directly without running `RiskService` or Gemini.
3. **`backend/scripts/evaluate_risk_accuracy.py`**: Checks persisted `RiskAssessmentDB` rows for a repo and compares whether `HIGH`/`CRITICAL` predictions match actual follow-up releases published within **14 days** (`hotfixes`).

---

## 7. Database Schema, ORM Models & Fallback Mechanics

All 5 ORM models are registered in `backend/app/models/__init__.py` and created automatically by `init_db()`:

| Table | ORM Class | Key Columns & Constraints |
| :--- | :--- | :--- |
| `repositories` | `Repository` | `id` (PK), `owner`, `name`, `created_at`. Unique constraint `_owner_name_uc(owner, name)`. |
| `releases` | `Release` | `id` (PK), `repository_id` (FK -> `repositories.id`), `tag_name`, `previous_tag`, `published_at`, `created_at`. Unique constraint `_repo_tag_uc(repository_id, tag_name)`. |
| `git_metrics` | `GitMetricsDB` | `id` (PK), `release_id` (FK -> `releases.id`, `ON DELETE CASCADE`, `unique=True`), plus 17 integer/float Git & PR columns. |
| `risk_assessments` | `RiskAssessmentDB` | `id` (PK), `release_id` (FK -> `releases.id`, `ON DELETE CASCADE`, `unique=True`), `risk_score`, `risk_level`, `confidence`, `trend`, `findings_json` (`JSON`), `llm_explanation`. |
| `release_approvals` | `ApprovalRecord` | `id` (PK), `repository` (indexed), `release` (indexed), `status` (default `PENDING_APPROVAL`), `approver_name`, `approver_role`, `notes`, `actions_completed` (`JSON`), `created_at`, `updated_at`. |

**Important Architectural Note on Alembic vs `init_db()`:** While `backend/alembic/` contains an initial migration (`07e38a47e7ca_initial_schema.py` adding the two unique constraints), runtime startup relies on `Base.metadata.create_all(bind=engine)` inside `app.main.lifespan`. Notice also that `ApprovalService` maintains process-local fallback dicts (`_IN_MEMORY_APPROVALS`, `_IN_MEMORY_ACTION_TOGGLES`) so sign-offs and checklist toggles continue working even if DB writes fail.

---

## 8. Complete REST API Reference

Base URL: `http://localhost:8000` (Swagger UI at `/docs`).

| Method | Path | Handler (`routes/`) | Key Behavior & Edge Cases |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | `health.py` | Returns `{"status": "ok", "message": "ReleaseShield Git Agent API is running"}`. |
| `POST` | `/api/releases/analyze` | `releases.py` | Validates `owner/name` + tag; runs 6-node `multi_agent_orchestrator`; overlays persisted action statuses + backward-compatible `metrics`/`findings`. |
| `GET` | `/api/releases/scenarios` | `releases.py` | Returns all 5 presets from `ScenarioManager.PRESETS`. |
| `GET` | `/api/releases/repositories` | `releases.py` | Scans `data/raw/github/*_releases_per_page_*.json` and `*_releases_tags_*.json` (handling GitHub repo redirects in `_extract_repo_from_cache_file`), merges DB `Repository` rows, and pins `facebook/react` first. |
| `GET` | `/api/releases/versions` | `releases.py` | Queries `get_all_releases(limit=100, use_cache=not refresh)`, filters out drafts/prereleases, sorts newest-first, **excludes the very oldest release** (`valid[:-1]`) when `len(valid) > 1` so every selectable tag has a baseline, marks `cached: true/false`, and falls back to DB `Release` rows if offline. |
| `GET` | `/api/releases/history` | `releases.py` | Joins `RiskAssessmentDB -> Release -> Repository` (optional `?repository=owner/name`, `?limit=20`), enriches each item with `ApprovalService.get_approval()`. |
| `POST` | `/api/releases/approval` | `releases.py` | Persists a new `ApprovalRecord` via `ApprovalService.submit_approval()` and returns `HumanApprovalDetails`. |
| `GET` | `/api/releases/approval` | `releases.py` | Queries `?repository=...&release=...` via `ApprovalService.get_approval()`. |
| `POST` | `/api/releases/actions/toggle` | `releases.py` | Updates `_ACTION_TOGGLE_STORE` and persists into `release_approvals.actions_completed` via `ApprovalService.toggle_action()`. |

---

## 9. Frontend Architecture (`RiskDashboard.tsx`)

The frontend (`frontend/src/`) is intentionally streamlined:
- **`types/index.ts`**: Exact TypeScript definitions for `UnifiedRiskReport`, `AgentResult`, `RiskDriver`, `RequiredAction`, `HumanApprovalDetails`, `HybridEngineBreakdown`, `ReleaseAnalysisRequest`, and dropdown/preset options.
- **`services/api.ts`**: 7 Axios wrapper functions (`analyzeRelease`, `getScenarios`, `getRepositories`, `getReleaseVersions`, `submitApproval`, `getApproval`, `toggleAction`) using `import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'`.
- **`components/RiskDashboard.tsx`**: Single cohesive dashboard component containing:
  1. **Configuration Card**: Cascading `Repository` & `Target Release Tag` dropdowns (each toggleable to manual `Custom repo` / `Custom tag` input with a `Fetch` button), `Release Type`, `Target Environment`, and dynamic `ScenarioPreset` pills.
  2. **Mandatory Human Gate Banner**: Color-coded (`amber` pending, `red` rejected, `emerald` approved) with an embedded Gatekeeper Sign-Off form (`Approver Full Name`, `Role` selector, optional justification notes, `Approve Release` / `Reject Release` buttons).
  3. **Executive Summary Row**: Risk shield + blended score (`0.00–1.00`), Release Context (`trend` + `confidence`), and dark-indigo **Hybrid Risk Engine** card showing XGBoost vs Deterministic progress bars and any triggered `hard_gate_reason`.
  4. **Key Risk Drivers Grid**: Up to 6 XGBoost feature-attribution cards with impact badges and percentage progress bars.
  5. **Four Domain Agent Cards**: Side-by-side cards for Code, Test, Defect, and Operations telemetry & summaries.
  6. **Readiness Checklist**: Interactive action cards with `COMPLETED / total` counter and `Mark Complete` / `✓ Completed` toggle buttons.
  7. **Recommendations & Markdown Report**: Numbered remediation list paired with `<ReactMarkdown>{report.explanation}</ReactMarkdown>`.

---

## 10. Local Development, Configuration & Testing

### Environment Variables (`ReleaseShield/.env`)
Loaded by `backend/app/config.py`:
- `DATABASE_URL` (optional): PostgreSQL / Supabase URI. Falls back to `POSTGRES_*` fields, and if unreachable for >5 seconds, falls back to `backend/app/releaseshield.db`.
- `GITHUB_TOKEN` (optional): Increases GitHub REST API rate limits for uncached repositories.
- `LLM_API_KEY` (optional): Google Gemini API key. If omitted, deterministic Markdown explanations are used automatically.
- `LLM_MODEL` (optional): Defaults to `"gemini-1.5-pro"` in `config.py` (`.env` / `SETUP.md` sets `gemini-3.8-flash`).

### Running Locally
- **One-click Windows launchers** (from `ReleaseShield/`):
  - `run_backend.bat` -> sets `PYTHONPATH` to `.venv\Lib\site-packages;.` and runs `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` on `:8000`.
  - `run_frontend.bat` -> runs `pnpm run dev` inside `frontend/` on `:5173`.
  - *(Windows App Control note from `README.md`: If Windows blocks unsigned `.pyd` binaries under `sqlalchemy`, rename `sqlalchemy\**\*.pyd` in `.venv` to `*.pyd.disabled` so SQLAlchemy uses pure-Python fallbacks.)*
- **Docker Compose**: `docker compose up --build` starts `backend` (`:8000`) and `db` (`postgres:15-alpine` on `:5432`); run the frontend separately with `pnpm run dev`.

### Testing Strategy (`backend/tests/`)
- **`conftest.py` Isolation**: An autouse session fixture redirects `engine` and `SessionLocal` across `db`, `approval_service`, `releases` route, `multi_agent_orchestrator`, and `git_agent.nodes` to a temporary SQLite DB (`tmp_path_factory`), guaranteeing tests never mutate `backend/app/releaseshield.db`.
- **Fast vs Full Test Runs**:
  - `.\run_tests.bat fast` runs unit, adapter, ML, DB persistence, critic-mock, and API tests while skipping live LLM integration files (`test_integration_extended.py`, `test_orchestrator_nodes.py`).
  - `.\run_tests.bat` runs the entire suite including live Gemini orchestrator tests.
- **Frontend Verification**: `cd frontend`, then `pnpm run build` (`tsc -b && vite build`) and `pnpm run lint` (`oxlint`).

---

## 11. Developer Cheat Sheet: Where to Change What

| Goal | Primary File(s) to Edit |
| :--- | :--- |
| Add/modify a deterministic threshold in Code/Test/Defect/Ops | `backend/app/agents/{code,test,defect,operations}_agent.py` |
| Change domain weights (`25/25/30/20`), 50/50 blend, or Hard Gates | `backend/app/services/hybrid_risk_engine.py` |
| Add/tune ML features, baselines, or synthetic training profiles | `backend/app/ml/risk_model.py` + `HybridRiskEngine.evaluate()` |
| Connect real Jira, Jenkins/GitHub Actions, or Datadog telemetry | Replace/extend `TestAdapter`, `DefectAdapter`, `OperationsAdapter` in `backend/app/adapters/` |
| Modify actionable checklist rules or owner roles | `backend/app/services/recommendation_engine.py` |
| Change Gemini system prompts or Critic hallucination rules | `backend/app/agents/git_agent/prompts.py` + `backend/app/llm/` |
| Add a new Scenario Preset for demos/testing | `backend/app/adapters/scenario_manager.py` + corresponding branches in adapters |
| Add a REST endpoint or modify request/response fields | `backend/app/schemas/unified_risk.py`, `backend/app/api/routes/releases.py`, `frontend/src/types/index.ts` |
| Modify dashboard UI, cards, or approval workflow | `frontend/src/components/RiskDashboard.tsx` & `frontend/src/services/api.ts` |
| Add a database column or table | `backend/app/models/*.py`, `backend/app/services/persistence_service.py`, and add Alembic migration in `backend/alembic/` |
