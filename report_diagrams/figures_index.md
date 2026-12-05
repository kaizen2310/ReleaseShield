# ReleaseShield — Report Figures Index

> All figures below are derived directly from the `ReleaseShield/` codebase.  
> **Skipped Diagram — State Chart**: No formal finite state machine with guarded state transitions exists in the codebase. `ApprovalStatus` (`PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `CHANGES_REQUESTED`) and `ActionStatus` (`PENDING`, `COMPLETED`, `WAIVED`) in `backend/app/schemas/unified_risk.py` are directly assignable status enums rather than transition-guarded state machines, and LangGraph's `StateGraph` is an execution pipeline (covered in Figure 3.2).

---

## Chapter 3: Analysis & Design

### Figure 3.1: System Architecture Diagram
- **File (PNG)**: `png/fig_3_1_system_architecture.png`
- **File (SVG)**: `svg/fig_3_1_system_architecture.svg`
- **Source Script**: `src/fig_3_1_system_architecture.py`
- **Codebase Files Used**: `frontend/src/components/RiskDashboard.tsx`, `frontend/src/services/api.ts`, `backend/app/main.py`, `backend/app/api/routes/releases.py`, `backend/app/adapters/*.py`, `backend/app/agents/multi_agent_orchestrator.py`, `backend/app/services/hybrid_risk_engine.py`, `backend/app/ml/risk_model.py`, `backend/app/llm/*.py`, `backend/app/db/database.py`, `backend/app/github/cache.py`
- **Report Explanation**:  
  Figure 3.1 illustrates the four-tier layered architecture of ReleaseShield separating presentation, API/adapter ingestion, multi-agent orchestration with hybrid intelligence, and persistence/external integrations. The React 19 + TypeScript dashboard (`RiskDashboard.tsx`) communicates over HTTP/JSON via Axios (`api.ts`) with the FastAPI backend (`main.py` and `releases.py`). Incoming release assessment requests invoke a 6-node LangGraph orchestrator (`multi_agent_orchestrator.py`), which gathers telemetry from four domain adapters, executes deterministic domain agents, blends rule-based and XGBoost risk scores, and synthesizes an executive narrative through Google Gemini validated by `CriticService` (with a deterministic Markdown fallback). Assessment records, approval state, action checklist toggles, and historical git metrics are stored in PostgreSQL/Supabase with automatic local SQLite fallback (`releaseshield.db` initialized via `init_db()`), while GitHub REST API responses are cached locally under `data/raw/github/`. Live integrations for external CI, Jira, and APM tools are shown as dashed `(planned)` connectors, as those domains currently use scenario presets or request-level metric overrides.

### Figure 3.2: Multi-Agent and Git-Agent LangGraph Workflow Diagrams
- **File (PNG)**: `png/fig_3_2_agent_workflow.png`
- **File (SVG)**: `svg/fig_3_2_agent_workflow.svg`
- **Source Script**: `src/fig_3_2_agent_workflow.py`
- **Codebase Files Used**: `backend/app/agents/multi_agent_orchestrator.py`, `backend/app/agents/git_agent/workflow.py`, `backend/app/agents/git_agent/nodes.py`, `backend/app/agents/git_agent/state.py`
- **Report Explanation**:  
  Figure 3.2 contrasts the two LangGraph `StateGraph` pipelines implemented in the backend. On the left, the active `multi_agent_orchestrator.py` pipeline runs sequentially through six nodes—`gather_adapter_data`, `run_domain_agents`, `run_hybrid_risk_engine` (with prior-score trend lookup), `generate_recommendations`, `generate_explanation` (calling Gemini + `CriticService` verification/retry), and `finalize_unified_report` (persisting the assessment and attaching `ApprovalStatus`)—passing a shared `MultiAgentState` dictionary to assemble the unified release risk report. On the right, the historical CLI-only `git_agent/workflow.py` pipeline implements an eleven-node graph over `GitAgentState` for collecting and benchmarking past GitHub releases. Unlike the primary pipeline, `git_agent` includes `should_continue` conditional error short-circuiting directly to `finalize_report` and an explicit graph-level `evidence_critic` conditional edge looping back to `generate_llm_explanation` up to two times.

### Figure 3.3: Use Case Diagram
- **File (PNG)**: `png/fig_3_3_use_case.png`
- **File (SVG)**: `svg/fig_3_3_use_case.svg`
- **Source Script**: `src/fig_3_3_use_case.py`
- **Codebase Files Used**: `frontend/src/components/RiskDashboard.tsx`, `backend/app/api/routes/releases.py`, `backend/scripts/collect_historical_releases.py`, `backend/scripts/evaluate_risk_accuracy.py`
- **Report Explanation**:  
  Figure 3.3 captures the functional interactions between human roles, external services, and the ReleaseShield system boundary. A Developer or Release Engineer picks a target repository and release tag via cascading dropdowns (or switches to custom input), selects release type, environment, and an evaluation preset, triggers a multi-agent risk assessment, inspects the resulting risk drivers and agent findings, toggles readiness action items, and can run CLI scripts for historical baseline collection and accuracy evaluation. A Release Manager or QA Lead acts as the mandatory Human Gatekeeper, reviewing the advisory report and submitting formal approval or rejection decisions to unblock or hold deployment. External system actors—the GitHub REST API and Google Gemini API—supply commit/PR metadata and natural-language risk explanations during execution.

### Figure 3.4: Component Diagram
- **File (PNG)**: `png/fig_3_4_component_diagram.png`
- **File (SVG)**: `svg/fig_3_4_component_diagram.svg`
- **Source Script**: `src/fig_3_4_component_diagram.py`
- **Codebase Files Used**: `frontend/src/*`, `backend/app/api/routes/*`, `backend/app/adapters/*`, `backend/app/github/*`, `backend/app/agents/*`, `backend/app/services/*`, `backend/app/ml/risk_model.py`, `backend/app/llm/*`, `backend/app/db/database.py`
- **Report Explanation**:  
  Figure 3.4 depicts the modular software components across the frontend and backend packages and their runtime dependencies. In the frontend SPA, `RiskDashboard.tsx` delegates REST communication to `services/api.ts` backed by shared TypeScript contracts in `types/index.ts`. On the backend, the FastAPI router module dispatches requests to the LangGraph orchestration component, which retrieves domain telemetry from the Adapter Subsystem (backed by `GitHubService` and `github/*` clients) and feeds results into the Hybrid Risk & ML component (`HybridRiskEngine`, `XGBoostRiskModel`, `BaselineService`, `RiskService`). Finally, LLM Services (`LLMExplanationService`, `CriticService`) and Governance Services (`RecommendationEngine`, `ApprovalService`) prepare the actionable output and persist approval state or JSON caches through the Persistence & Cache Layer.

### Figure 3.5: Domain Data-Model / Class Diagram
- **File (PNG)**: `png/fig_3_5_class_diagram.png`
- **File (SVG)**: `svg/fig_3_5_class_diagram.svg`
- **Source Script**: `src/fig_3_5_class_diagram.py`
- **Codebase Files Used**: `backend/app/schemas/unified_risk.py`, `frontend/src/types/index.ts`
- **Report Explanation**:  
  Figure 3.5 presents the Pydantic domain models defined in `backend/app/schemas/unified_risk.py` (and mirrored in `frontend/src/types/index.ts`) that structure every API request and risk assessment response. A `ReleaseAnalysisRequest` produces a central `UnifiedRiskReport` object containing overall score, severity, confidence, trend, and summary fields. `UnifiedRiskReport` composes one `HybridEngineBreakdown`, up to six ranked `RiskDriver` attributions, four `AgentResult` summaries (for Code, Test, Defect, and Operations, each holding zero or more `RiskFinding` records), a list of `RequiredAction` checklist items, and one `HumanApprovalDetails` gatekeeper record. Standardized enumerations (`Severity`, `RiskTrend`, `ReleaseType`, `ApprovalStatus`, `ActionPriority`, `ActionStatus`) enforce strict type safety between the Python backend and TypeScript frontend.

### Figure 3.6: Sequence Diagram (Release Analysis & Human Sign-Off Flow)
- **File (PNG)**: `png/fig_3_6_sequence_diagram.png`
- **File (SVG)**: `svg/fig_3_6_sequence_diagram.svg`
- **Source Script**: `src/fig_3_6_sequence_diagram.py`
- **Codebase Files Used**: `frontend/src/components/RiskDashboard.tsx`, `frontend/src/services/api.ts`, `backend/app/api/routes/releases.py`, `backend/app/agents/multi_agent_orchestrator.py`, `backend/app/services/approval_service.py`
- **Report Explanation**:  
  Figure 3.6 traces the end-to-end chronological message exchange across all nine runtime participants during a release evaluation and approval cycle. On load, `RiskDashboard` also fetches scenario presets, available repositories (`GET /repositories`), and release versions (`GET /versions`). In Phase 1, the user submits a `POST /api/releases/analyze` request, prompting FastAPI to invoke the LangGraph orchestrator, which gathers telemetry from the four adapters, executes the four domain agents, computes blended, hard-gated, and trend-aware scores via `HybridRiskEngine` and `XGBoostRiskModel`, generates a critic-validated Gemini (or fallback) explanation, persists `RiskAssessmentDB`, and attaches `ApprovalService` state before returning `UnifiedRiskReport` JSON. In Phase 2, checklist toggles call `POST /api/releases/actions/toggle` (persisted to `actions_completed`), and the Gatekeeper's `Approve` or `Reject` submission calls `POST /api/releases/approval` to persist an `ApprovalRecord` and update `deployment_blocked`.

### Figure 3.7: Activity Diagram (End-to-End Release Assessment Run)
- **File (PNG)**: `png/fig_3_7_activity_diagram.png`
- **File (SVG)**: `svg/fig_3_7_activity_diagram.svg`
- **Source Script**: `src/fig_3_7_activity_diagram.py`
- **Codebase Files Used**: `frontend/src/components/RiskDashboard.tsx`, `backend/app/agents/multi_agent_orchestrator.py`, `backend/app/services/approval_service.py`
- **Report Explanation**:  
  Figure 3.7 models the control flow of a complete release-readiness evaluation run from initial input configuration (`Repository` and `Release Tag` dropdowns, release type, environment, and preset) to final deployment gating. After submitting the evaluation request, the backend fetches domain telemetry and runs `CodeAgent`, `TestAgent`, `DefectAgent`, and `OperationsAgent` evaluations before blending deterministic and XGBoost scores in the Hybrid Risk Engine and generating the readiness checklist. A decision branch selects between the Google Gemini narrative generator (paired with `CriticService` validation and single-retry check) and the deterministic Markdown fallback template when the LLM key or network is unavailable. Once the dashboard renders the report and the team reviews action items, the mandatory Gatekeeper decision node enforces that deployment is permitted only upon explicit `APPROVED` sign-off and remains blocked otherwise.

### Figure 3.8: Data Flow Diagram — Level 0 (Context Diagram)
- **File (PNG)**: `png/fig_3_8_dfd_level_0.png`
- **File (SVG)**: `svg/fig_3_8_dfd_level_0.svg`
- **Source Script**: `src/fig_3_8_dfd_level_0.py`
- **Codebase Files Used**: `backend/app/api/routes/releases.py`, `backend/app/github/client.py`, `backend/app/llm/explanation_service.py`, `frontend/src/components/RiskDashboard.tsx`
- **Report Explanation**:  
  Figure 3.8 provides the Level-0 context view of ReleaseShield as a single system process (`Process 0`) interacting with four external entities. The Developer/Release Engineer supplies release configuration parameters, scenario presets, and checklist action toggles, receiving the unified risk report, driver attributions, and readiness checklist in return. The Release Manager/QA Lead receives the advisory report and current gate status and submits formal approval or rejection decisions with audit notes. Externally, ReleaseShield queries the GitHub REST API for release tags, commits, file diffs, and pull requests, and sends structured risk evidence to the Google Gemini API to obtain a grounded Markdown explanation.

### Figure 3.9: Data Flow Diagram — Level 1
- **File (PNG)**: `png/fig_3_9_dfd_level_1.png`
- **File (SVG)**: `svg/fig_3_9_dfd_level_1.svg`
- **Source Script**: `src/fig_3_9_dfd_level_1.py`
- **Codebase Files Used**: `backend/app/adapters/*.py`, `backend/app/agents/multi_agent_orchestrator.py`, `backend/app/services/hybrid_risk_engine.py`, `backend/app/services/recommendation_engine.py`, `backend/app/services/approval_service.py`, `backend/app/github/cache.py`
- **Report Explanation**:  
  Figure 3.9 decomposes `Process 0` into five internal processes and three data stores matching the backend runtime pipeline. `1.0 Telemetry Ingestion & Adapter Routing` combines live GitHub API queries (cached in `D1: GitHub JSON Cache`) with synthetic presets, passing normalized domain metrics to `2.0 Domain Agent Evaluation`. The resulting four `AgentResult` payloads flow into `3.0 Hybrid Risk Scoring & Driver Attribution`, which outputs the blended score, hard-gate flags, and top risk drivers to `4.0 Recommendation & Explanation Synthesis` (interfacing with Google Gemini + `CriticService`). Finally, `5.0 Gatekeeper Approval & Action Checklist` persists assessments, sign-off decisions, and `actions_completed` checklist toggles in `D2: PostgreSQL / SQLite`, with `D3: In-Memory Stores` serving as offline fallback.

### Figure 3.10: Entity-Relationship (ER) Diagram
- **File (PNG)**: `png/fig_3_10_er_diagram.png`
- **File (SVG)**: `svg/fig_3_10_er_diagram.svg`
- **Source Script**: `src/fig_3_10_er_diagram.py`
- **Codebase Files Used**: `backend/app/models/repository.py`, `backend/app/models/release.py`, `backend/app/models/git_metrics.py`, `backend/app/models/risk_assessment.py`, `backend/app/models/approval.py`, `backend/alembic/env.py`, `backend/app/db/database.py`
- **Report Explanation**:  
  Figure 3.10 details the relational database schema defined by ReleaseShield's SQLAlchemy ORM models. Each `repositories` record (uniquely keyed by `owner` and `name`) has a one-to-many relationship with `releases` (uniquely keyed by `repository_id` and `tag_name`). Each release links one-to-one (with `ON DELETE CASCADE`) to `git_metrics`, which stores 17 commit, churn, dependency, and pull-request features, and one-to-one to `risk_assessments`, which stores historical risk scores, levels, JSON findings, and LLM explanations. The `release_approvals` table operates as an independent audit log keyed logically by `repository` and `release` strings, with `ApprovalService` automatically falling back to `_IN_MEMORY_APPROVALS` and SQLite (`releaseshield.db`) if PostgreSQL is unreachable.

### Figure 3.11: Deployment Diagram
- **File (PNG)**: `png/fig_3_11_deployment_diagram.png`
- **File (SVG)**: `svg/fig_3_11_deployment_diagram.svg`
- **Source Script**: `src/fig_3_11_deployment_diagram.py`
- **Codebase Files Used**: `docker-compose.yml`, `backend/Dockerfile`, `run_backend.bat`, `run_frontend.bat`, `backend/app/db/database.py`
- **Report Explanation**:  
  Figure 3.11 reflects the exact deployment topology configured in the repository. On the client workstation, the user's browser accesses the React SPA served locally by the Vite dev server on port `5173` (`pnpm run dev` / `run_frontend.bat`, as the frontend is not containerized in `docker-compose.yml`). In `docker-compose.yml`, the `backend` container (`python:3.11-slim` with `uv`) runs Uvicorn + FastAPI on port `8000` with `./backend` bind-mounted into `/app`, connecting over TCP `5432` to the `db` container (`postgres:15-alpine` backed by the `postgres_data` volume). If PostgreSQL or an optional remote Supabase `DATABASE_URL` times out after 5 seconds, the backend falls back seamlessly to local `releaseshield.db` SQLite storage while reading/writing `data/raw/github/` JSON caches and calling GitHub and Google Gemini over HTTPS.

### Figure 3.12: Technology Stack Diagram
- **File (PNG)**: `png/fig_3_12_tech_stack.png`
- **File (SVG)**: `svg/fig_3_12_tech_stack.svg`
- **Source Script**: `src/fig_3_12_tech_stack.py`
- **Codebase Files Used**: `frontend/package.json`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/.python-version`, `docker-compose.yml`
- **Report Explanation**:  
  Figure 3.12 organizes the exact software technologies and verified dependency versions across five horizontal architectural tiers. The Presentation tier uses React `19.2.8`, TypeScript `~6.0.2`, Vite `8.3.0`, Tailwind CSS `4.3.3`, Axios `1.20.0`, Lucide React `1.52.0`, and `react-markdown` `10.1.0`. The API tier runs Python `3.11+` (`3.12` locally), FastAPI `0.142.3`, Uvicorn `0.54.0`, Pydantic `2.13.5`, and HTTPX `0.28.1`, feeding the Intelligence tier powered by LangGraph `1.2.14`, LangChain Core `1.6.7`, XGBoost `3.4.1`, Scikit-learn `1.9.1`, NumPy `2.4.6+`, and Google GenAI `2.28.0`. Persistence and DevOps tooling rely on SQLAlchemy `2.1.9`, Alembic `1.13.0`, PostgreSQL `15-alpine`, `psycopg2-binary` `2.9.13`, SQLite3, `uv`, `pnpm`, Docker Compose `v3.8`, `pytest` `8.4.2` (`pytest-asyncio` `0.23.8`), and `oxlint` `1.81.0`.

---

## Chapter 4: Methodologies

### Figure 4.1: Hybrid Risk Engine & Hard-Gate Decision Flowchart
- **File (PNG)**: `png/fig_4_1_hybrid_risk_flowchart.png`
- **File (SVG)**: `svg/fig_4_1_hybrid_risk_flowchart.svg`
- **Source Script**: `src/fig_4_1_hybrid_risk_flowchart.py`
- **Codebase Files Used**: `backend/app/services/hybrid_risk_engine.py`
- **Report Explanation**:  
  Figure 4.1 details the exact decision algorithm implemented in `HybridRiskEngine.evaluate()`. First, a weighted deterministic score is calculated across the four domain agents (`0.25` Code, `0.25` Test, `0.30` Defect, `0.20` Operations), while thirteen domain features are passed to `XGBoostRiskModel.predict()` to produce an ML probability and top risk drivers. Both scores are blended equally (`0.50 * xgb + 0.50 * det`), after which three sequential hard-gate checks (`if/elif`) enforce mandatory safety floors: Gate A (`open_blockers > 0` forces `>= 0.90`), Gate B (`pass_rate_pct < 92%` forces `>= 0.80`), and Gate C (`staging_rollbacks_7d >= 2` forces `>= 0.85`). Finally, the score is clamped to `[0.02, 0.99]`, mapped to `CRITICAL`, `HIGH`, `MEDIUM`, or `LOW` severity, and compared against previous scores to determine risk trend.

### Figure 4.2: XGBoost Prediction & Risk Driver Attribution Flowchart
- **File (PNG)**: `png/fig_4_2_xgboost_attribution_flowchart.png`
- **File (SVG)**: `svg/fig_4_2_xgboost_attribution_flowchart.svg`
- **Source Script**: `src/fig_4_2_xgboost_attribution_flowchart.py`
- **Codebase Files Used**: `backend/app/ml/risk_model.py`
- **Report Explanation**:  
  Figure 4.2 illustrates the ML inference and explainable feature-attribution logic inside `XGBoostRiskModel.predict()`. Given the 13-element feature vector, the model runs inference via its fitted `XGBRegressor` (trained on 1,000 synthetic release profiles across four risk tiers) or falls back to `_compute_statistical_score()` with `DEFAULT_FEATURE_IMPORTANCES` if XGBoost is unavailable, followed by a P0 blocker safety floor (`0.08 + 0.15 * blockers`). To explain why a release is risky, the algorithm computes domain-specific baseline deviations across all 13 `FEATURE_METADATA` entries, weights each deviation by its model feature importance, and normalizes the result into percentage contributions. Features contributing less than `3.0%` at or below baseline are filtered out, and the remaining drivers are classified as `HIGH`, `MEDIUM`, or `LOW` impact and sorted descending to return the top six `RiskDriver` items.

### Figure 4.3: Domain Agents Deterministic Scoring Flowchart
- **File (PNG)**: `png/fig_4_3_domain_agents_flowchart.png`
- **File (SVG)**: `svg/fig_4_3_domain_agents_flowchart.svg`
- **Source Script**: `src/fig_4_3_domain_agents_flowchart.py`
- **Codebase Files Used**: `backend/app/agents/code_agent.py`, `backend/app/agents/test_agent.py`, `backend/app/agents/defect_agent.py`, `backend/app/agents/operations_agent.py`
- **Report Explanation**:  
  Figure 4.3 summarizes the deterministic rule checks executed by the four domain agents when `run_domain_agents_node` evaluates telemetry. `CodeAgent` starts at `0.10` and raises risk via `max()` thresholds on high code churn (`> 5000`), broad file scope (`> 80`), rushed PR merges (`< 4.0h`), and core/security file touches (`>= 5`). `TestAgent`, `DefectAgent`, and `OperationsAgent` each start at `0.05` and apply domain-specific checks for test pass rate (`< 100%`), coverage drops (`< -3.0%`), flaky or untested critical modules, P0 blockers (`0.95` hard gate), defect density (`> 1.5/KLOC`), staging rollbacks, CI pipeline failures (`< 95%`), infrastructure drift, and latency/error-budget degradation. Each agent emits an `AgentResult` containing its rounded score, severity level, summary, and structured `RiskFinding` evidence.

### Figure 4.4: Historical Baseline Z-Score & Ratio Anomaly Flowchart
- **File (PNG)**: `png/fig_4_4_baseline_anomaly_flowchart.png`
- **File (SVG)**: `svg/fig_4_4_baseline_anomaly_flowchart.svg`
- **Source Script**: `src/fig_4_4_baseline_anomaly_flowchart.py`
- **Codebase Files Used**: `backend/app/services/baseline_service.py`, `backend/app/services/risk_service.py`
- **Report Explanation**:  
  Figure 4.4 documents the statistical anomaly detection algorithm used by the historical Git-Agent workflow (`BaselineService` and `RiskService`). For each of eight numerical Git features, `BaselineService` queries up to 10 prior releases from the database and computes the historical mean, median, min/max, current-to-mean ratio, and sample standard deviation (requiring `N >= 3` observations for Z-score calculation). `RiskService._calculate_feature_risk()` evaluates each feature using Z-score thresholds (`z >= 3.0` for `HIGH`, `z >= 2.0` for `MEDIUM`) when `std_dev > 0`, or ratio thresholds (`ratio >= 2.0` for `HIGH`, `ratio >= 1.5` for `MEDIUM`) when historical variance is unavailable. Finally, category scores are aggregated using fixed weights, and confidence (`0.1` to `0.95` based on historical sample count) and trend are computed.
