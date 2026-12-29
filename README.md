# ReleaseShield — Multi-Agent Software Release Risk Advisor

**ReleaseShield** is an explainable, human-in-the-loop software release readiness and risk assessment platform. It evaluates software releases across four engineering telemetry domains—**Code/Git**, **Test**, **Defect**, and **Operations**—by orchestrating domain agents with **LangGraph**, blending deterministic safety rules with an **XGBoost** regression model inside a **Hybrid Risk Engine**, synthesizing grounded **Google Gemini** executive narratives validated by an **Evidence Critic**, and enforcing **Mandatory Human Gatekeeper Sign-Off** prior to deployment.

> **Core Governance Principle:** ReleaseShield is strictly an *advisory decision-support system*. Automated production deployment is intentionally disabled—deployment remains blocked until an authorized human gatekeeper (Release Manager, QA Lead, Engineering Manager, etc.) submits an explicit `APPROVED` decision.

---

## Table of Contents

1. [Key Capabilities](#1-key-capabilities)
2. [Dashboard Preview](#2-dashboard-preview)
3. [Technical Architecture & Diagrams](#3-technical-architecture--diagrams)
   - [System Architecture](#31-system-architecture)
   - [End-to-End Sequence Flow](#32-end-to-end-sequence-flow)
   - [LangGraph Agent Workflows](#33-langgraph-agent-workflows)
   - [Hybrid Risk Engine & Hard-Gate Flowchart](#34-hybrid-risk-engine--hard-gate-flowchart)
   - [Database Schema (ER Diagram)](#35-database-schema-er-diagram)
4. [How It Works Under the Hood](#4-how-it-works-under-the-hood)
   - [Telemetry Adapters & Scenario Presets](#41-telemetry-adapters--scenario-presets)
   - [The Four Deterministic Domain Agents](#42-the-four-deterministic-domain-agents)
   - [XGBoost Model & Feature Importance Attribution](#43-xgboost-model--feature-importance-attribution)
   - [Recommendation Engine & Human Gatekeeper](#44-recommendation-engine--human-gatekeeper)
   - [Grounded LLM Narrative & Evidence Critic](#45-grounded-llm-narrative--evidence-critic)
   - [Historical Baseline Anomaly Detection](#46-historical-baseline-anomaly-detection)
5. [REST API Reference](#5-rest-api-reference)
6. [Technology Stack & Repository Structure](#6-technology-stack--repository-structure)
7. [End-to-End Setup & Running Locally](#7-end-to-end-setup--running-locally)
   - [Prerequisites & Environment Configuration](#71-prerequisites--environment-configuration)
   - [Option A: One-Click Windows Launchers](#72-option-a-one-click-windows-launchers)
   - [Option B: Manual Terminal Execution](#73-option-b-manual-terminal-execution)
   - [Option C: Docker Compose (Backend + PostgreSQL)](#74-option-c-docker-compose-backend--postgresql)
   - [End-to-End Demo Walkthrough](#75-end-to-end-demo-walkthrough)
   - [Historical Collection & Evaluation CLI Tools](#76-historical-collection--evaluation-cli-tools)
8. [Testing & Verification](#8-testing--verification)
9. [Diagrams & Screenshots Index](#9-diagrams--screenshots-index)

---

## 1. Key Capabilities

| Capability | Implementation Details |
| :--- | :--- |
| **Multi-Domain Telemetry** | Combines live/cached GitHub release diffs & PR metrics with Test, Defect, and CI/CD Operations telemetry (via presets or custom JSON overrides). |
| **4 Domain Agents** | `CodeAgent`, `TestAgent`, `DefectAgent`, and `OperationsAgent` enforce deterministic engineering thresholds and emit structured `RiskFinding` evidence. |
| **Hybrid Risk Engine** | Blends deterministic agent scores (weighted 25% Code / 25% Test / 30% Defect / 20% Ops) 50/50 with an **XGBoost** regressor (`XGBRegressor`), guarded by three sequential **Hard Gates**. |
| **Explainable Risk Drivers** | Computes normalized deviation × feature-importance percentages to rank the top 6 quantitative risk drivers for every release. |
| **Actionable Checklist** | Generates concrete, role-assigned remediation tasks (`BLOCKER`, `HIGH`, `MEDIUM`) with persistent completion/waiver tracking. |
| **Critic-Validated LLM Reports** | Uses Google Gemini (`google-genai`) to generate Markdown executive summaries validated against hard evidence by `CriticService`, with automatic deterministic Markdown fallback when offline or unconfigured. |
| **Mandatory Human Gate** | Enforces `PENDING_APPROVAL` / `APPROVED` / `REJECTED` / `CHANGES_REQUESTED` sign-off with persistent audit history and `deployment_blocked` status. |
| **Dynamic Demo Pickers** | Cascading **Repository** and **Target Release Tag** dropdowns discover cached GitHub datasets (`facebook/react`, `expressjs/express`) or fetch release tags live for any public repo. |
| **Resilient Persistence** | Connects to PostgreSQL/Supabase with a 5-second daemon-thread DNS timeout guard and seamlessly falls back to local SQLite (`backend/app/releaseshield.db`). |

---

## 2. Dashboard Preview

| Hybrid Engine & Mandatory Gate | Risk Drivers & Domain Agents |
| :---: | :---: |
| ![Overview & Hybrid Engine](project_screenshot/04_dashboard_overview_and_hybrid_engine.png) | ![Risk Drivers & Agents](project_screenshot/05_risk_drivers_and_domain_agents.png) |
| **Checklist & Gatekeeper Approval** | **Recommendations & Gemini Report** |
| ![Required Actions Checklist](project_screenshot/06_required_actions_checklist.png) | ![Recommendations & Report](project_screenshot/07_recommendations_and_llm_report.png) |

> See all 11 high-resolution UI & OpenAPI captures in [`project_screenshot/screenshots_index.md`](project_screenshot/screenshots_index.md).

---

## 3. Technical Architecture & Diagrams

### 3.1 System Architecture

ReleaseShield follows a four-tier layered architecture decoupling the React dashboard, FastAPI REST API & adapters, LangGraph + Hybrid ML/LLM intelligence layer, and PostgreSQL/SQLite persistence + GitHub disk caching.

```mermaid
flowchart TB
    subgraph Presentation["Tier 1: Presentation Layer (React 19 + TypeScript + Vite :5173)"]
        UI["RiskDashboard.tsx (Form, Drivers, Agents, Checklist, Approval Gate)"]
        ApiClient["services/api.ts (Axios Client)"]
        UI --> ApiClient
    end

    subgraph API["Tier 2: API & Adapter Ingestion Layer (FastAPI :8000)"]
        Routes["releases.py & health.py (/analyze, /repositories, /versions, /history, /approval, /actions/toggle)"]
        Adapters["GitAdapter | TestAdapter | DefectAdapter | OperationsAdapter | ScenarioManager"]
        Routes --> Adapters
    end

    subgraph Intelligence["Tier 3: LangGraph Orchestration & Hybrid Intelligence"]
        Orchestrator["multi_agent_orchestrator.py (6-Node StateGraph)"]
        Agents["CodeAgent | TestAgent | DefectAgent | OperationsAgent"]
        Hybrid["HybridRiskEngine (50% Rules + 50% XGBoost + Hard Gates A/B/C)"]
        XGB["XGBoostRiskModel (13 Features + Top 6 Drivers)"]
        Recs["RecommendationEngine"]
        LLM["LLMExplanationService + CriticService (with Deterministic Fallback)"]
        Orchestrator --> Agents --> Hybrid
        Hybrid --> XGB
        Hybrid --> Recs --> LLM
    end

    subgraph Storage["Tier 4: Persistence, Caches & External APIs"]
        DB["PostgreSQL / Supabase (5s timeout) -> SQLite fallback (releaseshield.db)"]
        Cache["GitHubCache (data/raw/github/*.json)"]
        GH["GitHub REST API v3"]
        Gemini["Google Gemini API"]
    end

    ApiClient <-->|"HTTP / JSON"| Routes
    Routes <--> Orchestrator
    Adapters --> Cache
    Adapters -->|"httpx async"| GH
    LLM -->|"google-genai"| Gemini
    Orchestrator --> DB
    Routes --> DB
```

![System Architecture Diagram](report_diagrams/png/fig_3_1_system_architecture.png)

---

### 3.2 End-to-End Sequence Flow

```mermaid
sequenceDiagram
    actor Dev as Release Engineer
    actor Gate as Gatekeeper (Release Mgr / QA Lead)
    participant UI as RiskDashboard.tsx
    participant API as FastAPI (/api/releases)
    participant Graph as LangGraph Orchestrator
    participant ML as HybridRiskEngine + XGBoost
    participant LLM as Gemini + CriticService
    participant GH as GitHub API / Disk Cache
    participant DB as SQLite / PostgreSQL

    Dev->>UI: Open Dashboard
    UI->>API: GET /scenarios & GET /repositories
    API-->>UI: 5 Scenario Presets + Repo List
    UI->>API: GET /versions?repository=facebook/react
    API->>GH: Read cache or fetch /releases
    API-->>UI: Available Release Tags

    Dev->>UI: Select Repo, Tag, Type, Env, Scenario & Submit
    UI->>API: POST /api/releases/analyze
    API->>Graph: ainvoke(MultiAgentState)
    Graph->>GH: GitAdapter.fetch_data() (Compare commits & PRs)
    Note right of Graph: TestAdapter, DefectAdapter, OpsAdapter load scenario or custom overrides
    Graph->>Graph: Run CodeAgent, TestAgent, DefectAgent, OperationsAgent
    Graph->>DB: Load up to 3 prior RiskAssessmentDB scores
    Graph->>ML: HybridRiskEngine.evaluate() -> XGBoost + Rules + Hard Gates
    Graph->>Graph: RecommendationEngine.generate() -> Concrete Actions
    Graph->>LLM: LLMExplanationService.generate_explanation()
    LLM->>LLM: CriticService.validate_explanation() (retry once if rejected)
    Note right of LLM: Falls back to Markdown template if Gemini unavailable
    Graph->>DB: Persist Repository, Release, GitMetricsDB, RiskAssessmentDB
    Graph->>DB: Read ApprovalService.get_approval()
    Graph-->>API: UnifiedRiskReport
    API->>DB: Overlay ApprovalService.get_action_statuses()
    API-->>UI: JSON UnifiedRiskReport

    Dev->>UI: Toggle Readiness Action Item
    UI->>API: POST /api/releases/actions/toggle
    API->>DB: ApprovalService.toggle_action() (actions_completed JSON)

    Gate->>UI: Enter Name, Role, Notes & Click Approve/Reject
    UI->>API: POST /api/releases/approval
    API->>DB: ApprovalService.submit_approval() -> ApprovalRecord
    API-->>UI: HumanApprovalDetails (deployment_blocked = false only if APPROVED)
```

---

### 3.3 LangGraph Agent Workflows

The backend maintains **two LangGraph `StateGraph` pipelines**:

1. **Primary Web Orchestrator (`create_multi_agent_orchestrator()` in [`multi_agent_orchestrator.py`](backend/app/agents/multi_agent_orchestrator.py))**: Runs on `POST /api/releases/analyze`.
2. **Historical Collection Workflow (`create_git_agent_workflow()` in [`git_agent/workflow.py`](backend/app/agents/git_agent/workflow.py))**: Used by the CLI collector (`backend/scripts/collect_historical_releases.py`) to ingest past GitHub releases and benchmark historical baselines.

```mermaid
flowchart LR
    subgraph Primary["Active Multi-Agent Pipeline (POST /api/releases/analyze)"]
        direction TB
        P1["1. gather_adapter_data_node"] --> P2["2. run_domain_agents_node"]
        P2 --> P3["3. run_hybrid_risk_engine_node"]
        P3 --> P4["4. generate_recommendations_node"]
        P4 --> P5["5. generate_explanation_node (Gemini + Critic Retry / Fallback)"]
        P5 --> P6["6. finalize_unified_report_node (Persist Assessment + Read Approval)"]
    end

    subgraph Historical["CLI Historical Git-Agent Pipeline (collect_historical_releases.py)"]
        direction TB
        H1["validate_input"] --> H2["fetch_release"] --> H3["collect_git_data"]
        H3 --> H4["calculate_features"] --> H5["load_historical_baseline"]
        H5 --> H6["analyze_anomalies (Z-score / Ratio)"] --> H7["calculate_risk"]
        H7 --> H8["generate_recommendations"] --> H9["generate_llm_explanation"]
        H9 --> H10["evidence_critic"]
        H10 -->|"rejected & retries < 2"| H9
        H10 -->|"approved or max retries"| H11["finalize_report (DB Persist)"]
        H1 & H2 & H4 & H6 & H7 -.->|"on state error"| H11
    end
```

![LangGraph Agent Workflows](report_diagrams/png/fig_3_2_agent_workflow.png)

---

### 3.4 Hybrid Risk Engine & Hard-Gate Flowchart

Implemented in [`HybridRiskEngine.evaluate()`](backend/app/services/hybrid_risk_engine.py):

```mermaid
flowchart TD
    In["4 AgentResult Payloads (Code, Test, Defect, Operations)"] --> Det["Deterministic Weighted Score\n0.25*Code + 0.25*Test + 0.30*Defect + 0.20*Ops\nClamped to 0.05..1.00"]
    In --> Feat["Extract 13 Numerical Features"]
    Feat --> XGB["XGBoostRiskModel.predict()\n(XGBRegressor + Blocker Floor >= 0.08 + 0.15*blockers)\n+ Top 6 RiskDrivers"]

    Det --> Blend["Blend: 0.50 * XGBoost + 0.50 * Deterministic"]
    XGB --> Blend

    Blend --> GA{"Hard Gate A:\nopen_blockers > 0?"}
    GA -- Yes --> GAF["blended = max(blended, 0.90)\nReason: Open BLOCKER defects"]
    GA -- No --> GB{"Hard Gate B:\ntest pass_rate < 92%?"}
    GB -- Yes --> GBF["blended = max(blended, 0.80)\nReason: Pass rate below 92%"]
    GB -- No --> GC{"Hard Gate C:\nstaging_rollbacks >= 2?"}
    GC -- Yes --> GCF["blended = max(blended, 0.85)\nReason: 2+ staging rollbacks"]
    GC -- No --> Clamp

    GAF & GBF & GCF --> Clamp["Clamp final_score to 0.02..0.99 & Round(2)"]
    Clamp --> Sev{"Map Severity Level"}
    Sev -->|">= 0.80"| C["CRITICAL"]
    Sev -->|">= 0.60"| H["HIGH"]
    Sev -->|">= 0.30"| M["MEDIUM"]
    Sev -->|"< 0.30"| L["LOW"]

    C & H & M & L --> Trend["Compare vs. Last Persisted Scores\n(> +0.08 INCREASING, < -0.08 DECREASING, else STABLE)"]
```

![Hybrid Risk Engine Flowchart](report_diagrams/png/fig_4_1_hybrid_risk_flowchart.png)

---

### 3.5 Database Schema (ER Diagram)

Defined in [`backend/app/models/`](backend/app/models/__init__.py) and auto-initialized on FastAPI startup via `init_db()` in [`database.py`](backend/app/db/database.py):

```mermaid
erDiagram
    repositories {
        int id PK
        string owner
        string name
        datetime created_at
    }
    releases {
        int id PK
        int repository_id FK
        string tag_name
        string previous_tag
        datetime published_at
        datetime created_at
    }
    git_metrics {
        int id PK
        int release_id FK "unique, CASCADE"
        int release_interval_days
        int commit_count
        int merge_commit_count
        int unique_contributors
        float commits_per_day
        float commits_per_contributor
        int files_changed
        int lines_added
        int lines_deleted
        int code_churn
        float avg_changes_per_file
        int dependency_changes
        int pr_count
        int merged_pr_count
        float avg_pr_merge_time_hours
        float max_pr_merge_time_hours
        int large_pr_count
    }
    risk_assessments {
        int id PK
        int release_id FK "unique, CASCADE"
        float risk_score
        string risk_level
        float confidence
        string trend
        json findings_json
        string llm_explanation
    }
    release_approvals {
        int id PK
        string repository
        string release
        string status
        string approver_name
        string approver_role
        text notes
        json actions_completed
        datetime created_at
        datetime updated_at
    }

    repositories ||--o{ releases : "has many"
    releases ||--o| git_metrics : "1:1 metrics"
    releases ||--o| risk_assessments : "1:1 assessment"
```

![Database ER Diagram](report_diagrams/png/fig_3_10_er_diagram.png)

---

## 4. How It Works Under the Hood

### 4.1 Telemetry Adapters & Scenario Presets

All telemetry ingestion implements `BaseAdapter.fetch_data()` ([`base.py`](backend/app/adapters/base.py)):

- **`GitAdapter` ([`git_adapter.py`](backend/app/adapters/git_adapter.py))**: Queries `GitHubService.get_release_data()` and `get_prs_between_dates()` (reading from `GitHubCache` first, otherwise GitHub REST API v3 via async `httpx`), computes 18 PR/commit/churn metrics in [`MetricsService`](backend/app/services/metrics_service.py), and counts sensitive path touches (`auth`, `security`, `config`, `docker`, `migration`, `payment`, `core`) via [`count_high_risk_files()`](backend/app/agents/git_agent/tools.py). If offline or the release lacks a prior published tag, it seamlessly falls back to `_generate_synthetic_git()`.
- **`TestAdapter`, `DefectAdapter`, `OperationsAdapter`**: Respect request-level `custom_test_metrics`, `custom_defect_metrics`, and `custom_operations_metrics` overrides first, otherwise returning synthetic telemetry aligned with the selected scenario in [`ScenarioManager`](backend/app/adapters/scenario_manager.py):

| Preset ID | Name | Key Simulated Conditions | Expected Risk |
| :--- | :--- | :--- | :--- |
| `standard_healthy` | **Standard Healthy Release** | Low churn, 100% pass rate, `+1.2%` coverage, 0 blockers, `99.2%` pipeline pass rate | `LOW` |
| `high_risk_hotfix` | **High Churn Hotfix / Rush Release** | `10,100` churn (synthetic), `2.4h` avg PR merge, 14 high-risk files, 1 P0 blocker (`RS-204`), 1 rollback | `HIGH` / `CRITICAL` |
| `test_regression` | **Test & Coverage Regression** | `91.2%` pass rate (85 failing tests), `-8.6%` coverage drop, 12 flaky tests, 3 untested critical modules | `HIGH` |
| `blocker_defects` | **Critical Blocker Defects (Hard Gate)** | 2 P0 blockers (`RS-102`, `RS-109`), 4 P1 criticals, `2.85` defects/KLOC, 3 regressions | `CRITICAL` |
| `ops_instability` | **Operational & CI/CD Instability** | `68.5%` pipeline pass rate, 2 staging rollbacks (7d), infra config drift, `+145ms` P95 latency | `CRITICAL` |

---

### 4.2 The Four Deterministic Domain Agents

Each agent evaluates validated Pydantic metrics and emits an `AgentResult` (`risk_score`, `risk_level`, `confidence`, `summary`, `metrics`, `findings`). The final domain score is the maximum (`max()`) across triggered findings from its clean baseline:

| Agent | Weight | Base Score | Trigger Rules & Thresholds |
| :--- | :---: | :---: | :--- |
| **`CodeAgent`** ([`code_agent.py`](backend/app/agents/code_agent.py)) | 25% | `0.10` | `code_churn > 5000` (`0.55`) / `> 8000` (`0.80`); `files_changed > 80` (`0.50`) / `> 120` (`0.70`); `pr_count > 0` & `avg_pr_merge_time_hours < 4.0` (`0.65`); `high_risk_files_touched >= 5` (`0.50`) / `>= 10` (`0.75`). |
| **`TestAgent`** ([`test_agent.py`](backend/app/agents/test_agent.py)) | 25% | `0.05` | `pass_rate_pct < 100%` (`0.45`) / `< 95%` (`0.75`) / `< 90%` (`0.90`); `coverage_delta_pct < -3.0%` (`0.55`) / `< -7.0%` (`0.80`); `flaky_tests_count > 0` (`0.40`) / `>= 8` (`0.65`); non-empty `untested_critical_modules` (`0.85`). |
| **`DefectAgent`** ([`defect_agent.py`](backend/app/agents/defect_agent.py)) | 30% | `0.05` | `open_blockers > 0` (`0.95` Hard Release Gate); `open_critical > 0` (`0.50`) / `>= 3` (`0.75`); `defect_density_per_kloc > 1.5` (`0.45`) / `> 2.5` (`0.70`); `regression_defects > 0` (`0.45`) / `>= 2` (`0.75`). |
| **`OperationsAgent`** ([`operations_agent.py`](backend/app/agents/operations_agent.py)) | 20% | `0.05` | `staging_rollbacks_7d > 0` (`0.75`) / `>= 2` (`0.90`); `pipeline_success_rate_pct < 95%` (`0.50`) / `< 80%` (`0.80`); `infra_config_drift == True` (`0.70`); `error_budget_burn_pct > 20%` or `p95_latency_delta_ms > 100ms` (`0.75`). |

---

### 4.3 XGBoost Model & Feature Importance Attribution

Implemented as a singleton in [`XGBoostRiskModel`](backend/app/ml/risk_model.py):

- **Model & Hyperparameters**: `xgb.XGBRegressor` with `n_estimators=50`, `max_depth=3`, `learning_rate=0.08`, `subsample=0.85`, `colsample_bytree=0.85`, `objective="reg:squarederror"`, `random_state=42`.
- **Synthetic Training Dataset**: Generated on startup via `_generate_synthetic_training_data(n_samples=1000)` (`np.random.seed(42)`) across 4 risk profiles: `healthy` (40%, target `0.05–0.25`), `moderate` (30%, `0.35–0.55`), `high_risk` (18%, `0.65–0.82`), and `critical` (12%, `0.85–0.98`).
- **13 Input Features (`FEATURE_METADATA`) & Baselines**:
  - *Code*: `code_churn` (baseline `1500.0`), `files_changed` (`25.0`), `avg_pr_merge_time_hours` (`24.0`), `high_risk_files` (`1.0`)
  - *Test*: `test_pass_rate_pct` (`100.0`), `coverage_delta_pct` (`0.0`), `flaky_tests_count` (`0.0`)
  - *Defect*: `open_blockers` (`0.0`), `open_critical` (`0.0`), `defect_density` (`0.5`)
  - *Operations*: `pipeline_success_rate_pct` (`100.0`), `staging_rollbacks` (`0.0`), `infra_config_drift` (`0.0`)
- **Resilience & Blocker Safety Floor**: Falls back to `_compute_statistical_score()` with `DEFAULT_FEATURE_IMPORTANCES` if `xgboost` or `numpy` is unavailable, and always enforces `blocker_floor = min(0.08 + open_blockers * 0.15, 0.95)` whenever `open_blockers > 0`.
- **Risk Driver Attribution**: Multiplies each feature's fitted `feature_importances_` by its normalized baseline deviation, converts contributions to percentages (`contribution_pct`), filters minor non-anomalous signals (`pct < 3.0 and val <= base`), classifies `HIGH` (`>=20%`) / `MEDIUM` (`>=8%`) / `LOW`, and returns the top 6 drivers.

![XGBoost Attribution Flowchart](report_diagrams/png/fig_4_2_xgboost_attribution_flowchart.png)

---

### 4.4 Recommendation Engine & Human Gatekeeper

- **[`RecommendationEngine.generate()`](backend/app/services/recommendation_engine.py)**: Translates concrete findings (ticket IDs, failing test counts, coverage deltas, staging rollbacks, infra drift, fast PRs) into plain-text `recommendations` and structured `RequiredAction` checklist items (`ACT-DEF-*`, `ACT-TST-*`, `ACT-OPS-*`, `ACT-COD-*`, and an unconditional `ACT-GOV-* Mandatory Human Gatekeeper Sign-Off`).
- **[`ApprovalService`](backend/app/services/approval_service.py)**: Stores gatekeeper approvals (`PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `CHANGES_REQUESTED`) and checklist item statuses (`PENDING`, `COMPLETED`, `WAIVED`) in the `release_approvals` table (with `_IN_MEMORY_APPROVALS` and `_IN_MEMORY_ACTION_TOGGLES` fallbacks). `deployment_blocked` evaluates to `False` only when `status == APPROVED`.

---

### 4.5 Grounded LLM Narrative & Evidence Critic

- **[`LLMExplanationService`](backend/app/llm/explanation_service.py)**: Uses `google-genai` (`client.models.generate_content`, `temperature=0.2`, model `settings.LLM_MODEL`) and [`build_explanation_prompt()`](backend/app/agents/git_agent/prompts.py) to summarize only the supplied findings, scores, and recommendations in Markdown.
- **[`CriticService`](backend/app/llm/critic_service.py)**: Uses Gemini Structured Outputs (`response_schema=CriticValidation`, `temperature=0.0`) to reject explanations that invent numbers/PRs, contradict the deterministic risk score, or hallucinate fixes. Inside `generate_explanation_node()`, a rejected draft triggers one regeneration passing `critic_feedback`. If `LLM_API_KEY` is missing or the API call fails, the orchestrator renders a structured deterministic Markdown narrative automatically.

---

### 4.6 Historical Baseline Anomaly Detection

Used by the CLI historical workflow (`create_git_agent_workflow()`):

- **[`BaselineService`](backend/app/services/baseline_service.py)** loads up to `historical_window` (default 10) previous `GitMetricsDB` records for a repo and computes mean, median, min, max, ratio, and sample standard deviation (when `N >= 3`) across 8 features.
- **[`RiskService`](backend/app/services/risk_service.py)** scores anomalies via Z-score (`>= 3.0 HIGH`, `>= 2.0 MEDIUM`) or ratio fallback (`>= 2.0 HIGH`, `>= 1.5 MEDIUM`), weights six categories, and scales confidence (`0.1` to `0.95`) by sample size.

---

## 5. REST API Reference

Base URL: `http://localhost:8000` (Interactive OpenAPI Docs: `http://localhost:8000/docs`)

| Method | Endpoint | Purpose | Request / Query Params | Response Model |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check | — | `{"status": "ok", "message": ...}` |
| `POST` | `/api/releases/analyze` | Run 4-agent LangGraph + Hybrid Risk Engine analysis | `ReleaseAnalysisRequest` JSON | `UnifiedRiskReport` JSON |
| `GET` | `/api/releases/scenarios` | List the 5 synthetic evaluation presets | — | `List[ScenarioPreset]` |
| `GET` | `/api/releases/repositories` | List cached & DB-tracked repositories | — | `List[RepositoryOption]` |
| `GET` | `/api/releases/versions` | List non-draft/non-prerelease tags for a repo | `?repository=owner/name&limit=100` | `List[ReleaseVersionOption]` |
| `GET` | `/api/releases/history` | List persisted assessments & approval states | `?repository=owner/name&limit=20` | `List[dict]` |
| `POST` | `/api/releases/approval` | Submit human gatekeeper decision | `ApprovalSubmissionRequest` JSON | `HumanApprovalDetails` |
| `GET` | `/api/releases/approval` | Fetch current approval status | `?repository=owner/name&release=tag` | `HumanApprovalDetails` |
| `POST` | `/api/releases/actions/toggle` | Persist action checklist completion/waiver | `ActionToggleRequest` JSON | `{action_id, status, waiver_reason}` |

<details>
<summary>Example <code>POST /api/releases/analyze</code> payload with custom telemetry overrides</summary>

```json
{
  "repository": "facebook/react",
  "release": "v19.0.0",
  "release_type": "MINOR",
  "target_environment": "production",
  "scenario": "standard_healthy",
  "custom_test_metrics": {
    "total_tests": 1200,
    "passed_tests": 1110,
    "failed_tests": 90,
    "pass_rate_pct": 92.5,
    "coverage_pct": 81.2,
    "coverage_delta_pct": -3.8,
    "flaky_tests_count": 3,
    "untested_critical_modules": ["auth_middleware.ts"]
  },
  "custom_defect_metrics": {
    "open_blockers": 1,
    "open_critical": 2,
    "defect_density_per_kloc": 1.65,
    "blocker_tickets": ["JIRA-412 (Token validation failure)"]
  }
}
```

</details>

---

## 6. Technology Stack & Repository Structure

### Tech Stack
- **Backend**: Python 3.11+ (3.12 locally), FastAPI (`>=0.142.3`), Uvicorn, LangGraph (`>=1.2.14`), LangChain Core, XGBoost (`>=2.0.0`, v3.4), Scikit-learn, NumPy, SQLAlchemy (`>=2.0.35`), Alembic (`1.13.0`), Pydantic Settings, HTTPX, Google GenAI SDK (`>=2.28.0`), `uv`.
- **Frontend**: React `19.2.8`, TypeScript `~6.0.2`, Vite `8.3.0`, Tailwind CSS `4.3.3`, Axios `1.20.0`, Lucide React, `react-markdown`, `pnpm`.
- **Storage & Infra**: PostgreSQL `15-alpine` / Supabase, SQLite3 fallback, GitHub JSON file cache, Docker & Docker Compose v3.8.
- **Testing & Linting**: `pytest`, `pytest-asyncio` (`0.23.8`), `oxlint`.

### Repository Layout

```text
ReleaseShield/
├── .env.example                 # Environment variable template
├── docker-compose.yml           # Containerized backend + PostgreSQL 15 stack
├── run_backend.bat              # Canonical Windows launcher: FastAPI (:8000)
├── run_frontend.bat             # Canonical Windows launcher: Vite/React (:5173)
├── run_tests.bat                # Canonical Windows test runner (`run_tests.bat fast`)
├── README.md                    # Complete project documentation (this file)
├── SETUP.md                     # Step-by-step quick setup walkthrough
│
├── backend/
│   ├── Dockerfile               # Python 3.11-slim + uv container build
│   ├── pyproject.toml           # Python dependencies & pytest asyncio configuration
│   ├── alembic.ini              # Alembic migration config
│   ├── alembic/                 # Database migration scripts
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, and lifespan init_db()
│   │   ├── config.py            # Pydantic BaseSettings (.env loader)
│   │   ├── releaseshield.db      # Local SQLite fallback database (5 tables)
│   │   ├── adapters/            # GitAdapter, TestAdapter, DefectAdapter, OperationsAdapter, ScenarioManager
│   │   ├── agents/              # CodeAgent, TestAgent, DefectAgent, OperationsAgent, multi_agent_orchestrator, git_agent/
│   │   ├── api/routes/          # health.py, releases.py
│   │   ├── db/                  # database.py (5s PG timeout + SQLite fallback + init_db)
│   │   ├── github/              # client.py, cache.py, releases.py, commits.py, prs.py, pull_requests.py
│   │   ├── llm/                 # explanation_service.py, critic_service.py
│   │   ├── ml/                  # risk_model.py (XGBoostRiskModel)
│   │   ├── models/              # ORM tables: Repository, Release, GitMetricsDB, RiskAssessmentDB, ApprovalRecord
│   │   ├── schemas/             # Pydantic models (unified_risk.py, metrics.py, risk.py, release.py)
│   │   ├── services/            # HybridRiskEngine, RecommendationEngine, ApprovalService, PersistenceService, BaselineService, MetricsService, RiskService, GitHubService
│   │   └── utils/               # dates.py
│   ├── scripts/                 # collect_historical_releases.py, evaluate_risk_accuracy.py, migrate_dependency_changes.py
│   └── tests/                   # 232 automated unit, adapter, orchestrator, and integration tests
│
├── frontend/
│   ├── package.json             # React 19, Vite 8, Tailwind 4, Axios, TypeScript
│   └── src/
│       ├── App.tsx              # Application shell
│       ├── components/          # RiskDashboard.tsx
│       ├── services/            # api.ts
│       └── types/               # index.ts
│
├── data/raw/github/             # Cached GitHub API JSON payloads (123 files for facebook/react & expressjs/express)
├── scripts/                     # Root standalone historical collection script
├── report_diagrams/             # 16 architecture & methodology diagrams (PNG + SVG + Python sources)
└── project_screenshot/          # 11 full-resolution UI & OpenAPI screenshots + index
```

---

## 7. End-to-End Setup & Running Locally

### 7.1 Prerequisites & Environment Configuration

Ensure the following are installed:
- **Python 3.11+** (recommended: Python 3.12 via `uv`)
- **Node.js 18+** & **`pnpm`**
- **`uv`** (Python package manager)

Create `ReleaseShield/.env` from `.env.example` (if not already present):

| Variable | Required? | Default / Behavior |
| :--- | :---: | :--- |
| `DATABASE_URL` | Optional | Full PostgreSQL / Supabase URI. Overrides `POSTGRES_*`. If unreachable for >5s, backend automatically falls back to `backend/app/releaseshield.db`. |
| `POSTGRES_SERVER`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` | Optional | Used to build PostgreSQL URI when `DATABASE_URL` is unset (`localhost:5432/releaseshield`). |
| `GITHUB_TOKEN` | Optional | GitHub PAT for higher rate limits on live commit/PR fetching; falls back to cached/synthetic Git data if unavailable. |
| `LLM_API_KEY` | Optional | Google Gemini API key. If omitted or unavailable, falls back seamlessly to deterministic Markdown explanation synthesis. |
| `LLM_MODEL` | Optional | Defaults to `gemini-1.5-pro` in `config.py` (set `gemini-3.8-flash` or another Gemini model in `.env`). |

---

### 7.2 Option A: One-Click Windows Launchers

From `ReleaseShield/`:
1. Double-click **[`run_backend.bat`](run_backend.bat)** → starts FastAPI + XGBoost at **`http://localhost:8000`** (auto-creates SQLite/PostgreSQL tables on startup).
2. Double-click **[`run_frontend.bat`](run_frontend.bat)** → starts Vite + React at **`http://localhost:5173`**.
3. Open **`http://localhost:5173`** in your browser.

---

### 7.3 Option B: Manual Terminal Execution

#### First-Time Dependency Install
```powershell
# Backend
cd ReleaseShield\backend
uv sync
uv pip install xgboost scikit-learn numpy --python .\.venv\Scripts\python.exe

# Frontend
cd ..\frontend
pnpm install
```

#### Start Servers (Two Terminals)
```powershell
# Terminal 1: Backend (:8000)
cd ReleaseShield\backend
$env:PYTHONPATH = "$PWD\.venv\Lib\site-packages;$PWD"
& "C:\Users\shree\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend (:5173)
cd ReleaseShield\frontend
pnpm run dev
```

*(Note on Windows Application Control: If Windows blocks unsigned `.pyd` extensions inside `sqlalchemy`, rename `sqlalchemy\**\*.pyd` inside `.venv\Lib\site-packages\sqlalchemy` to `*.pyd.disabled` so SQLAlchemy uses its pure-Python modules.)*

---

### 7.4 Option C: Docker Compose (Backend + PostgreSQL)

To run the backend and PostgreSQL `15-alpine` in containers:
```bash
cd ReleaseShield
docker compose up --build
```
Then start the frontend locally in another terminal (`cd frontend && pnpm run dev`) and visit `http://localhost:5173`.

---

### 7.5 End-to-End Demo Walkthrough

1. Open **`http://localhost:5173`**.
2. Choose a **Repository** from the dropdown (e.g., `facebook/react` or `expressjs/express`), or click **Custom repo** to type any `owner/name` repo and click **Fetch**.
3. Choose a **Target Release Tag** (pre-cached tags such as `v19.0.0` are marked `cached` for instant evaluation), **Release Type**, **Target Environment**, and one of the **5 Scenario Presets**.
4. Click **Run Multi-Agent Risk Assessment**.
5. Review:
   - **Mandatory Human Gate Banner** (initially `PENDING APPROVAL`, deployment blocked)
   - **Blended Risk Score & Hybrid Engine Breakdown** (XGBoost vs. Deterministic Score + Hard Gate trigger alerts)
   - **Key Risk Drivers** (XGBoost feature contribution bars)
   - **Four Domain Agent Cards** (Code, Test, Defect, Operations)
   - **Required Actions Checklist** (click **Mark Complete** to persist progress via `/actions/toggle`)
   - **Actionable Recommendations & Explainable Report** (Gemini + Critic narrative)
6. Enter an **Approver Full Name**, select a **Role**, add review notes, and click **Approve Release** or **Reject Release**. Refresh or query `GET /api/releases/history` in **`http://localhost:8000/docs`** to verify persistence.

---

### 7.6 Historical Collection & Evaluation CLI Tools

Run offline historical ingestion and 14-day hotfix accuracy evaluation from `ReleaseShield/backend`:
```powershell
$env:PYTHONPATH = "$PWD\.venv\Lib\site-packages;$PWD"
& "C:\Users\shree\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe" -m scripts.collect_historical_releases --repository facebook/react --releases 10
& "C:\Users\shree\AppData\Roaming\uv\python\cpython-3.12-windows-x86_64-none\python.exe" -m scripts.evaluate_risk_accuracy --repository facebook/react
```

---

## 8. Testing & Verification

The repository contains **232 automated tests** across 15 test modules in `backend/tests/`:

| Command | Scope | Speed | Result |
| :--- | :--- | :---: | :--- |
| `.\run_tests.bat fast` | 200 fast unit, adapter, DB persistence, critic-mock, & API tests (skips live Gemini orchestrator runs) | `< 1s` | **200 passed** |
| `.\run_tests.bat` | Full 232-test suite (includes live Gemini integration tests in `test_orchestrator_nodes.py` & `test_integration_extended.py`) | ~2–3 min | Runs end-to-end against live pipeline |

All pytest runs are isolated to a temporary SQLite database via [`tests/conftest.py`](backend/tests/conftest.py) so running tests never modifies your local `backend/app/releaseshield.db`.

Frontend type-checking, build, and linting:
```powershell
cd ReleaseShield\frontend
pnpm run build   # tsc -b && vite build
pnpm run lint    # oxlint
```

---

## 9. Diagrams & Screenshots Index

All source scripts and rendered diagrams are organized in [`report_diagrams/`](report_diagrams/figures_index.md):

| Figure | Diagram | PNG Path |
| :--- | :--- | :--- |
| Fig 3.1 | System Architecture Diagram | [`report_diagrams/png/fig_3_1_system_architecture.png`](report_diagrams/png/fig_3_1_system_architecture.png) |
| Fig 3.2 | Multi-Agent & Git-Agent LangGraph Workflows | [`report_diagrams/png/fig_3_2_agent_workflow.png`](report_diagrams/png/fig_3_2_agent_workflow.png) |
| Fig 3.3 | Use Case Diagram | [`report_diagrams/png/fig_3_3_use_case.png`](report_diagrams/png/fig_3_3_use_case.png) |
| Fig 3.4 | Component Diagram | [`report_diagrams/png/fig_3_4_component_diagram.png`](report_diagrams/png/fig_3_4_component_diagram.png) |
| Fig 3.5 | Domain Data-Model / Class Diagram | [`report_diagrams/png/fig_3_5_class_diagram.png`](report_diagrams/png/fig_3_5_class_diagram.png) |
| Fig 3.6 | Sequence Diagram (Analysis & Sign-Off) | [`report_diagrams/png/fig_3_6_sequence_diagram.png`](report_diagrams/png/fig_3_6_sequence_diagram.png) |
| Fig 3.7 | Activity Diagram (End-to-End Run) | [`report_diagrams/png/fig_3_7_activity_diagram.png`](report_diagrams/png/fig_3_7_activity_diagram.png) |
| Fig 3.8 | Data Flow Diagram — Level 0 (Context) | [`report_diagrams/png/fig_3_8_dfd_level_0.png`](report_diagrams/png/fig_3_8_dfd_level_0.png) |
| Fig 3.9 | Data Flow Diagram — Level 1 | [`report_diagrams/png/fig_3_9_dfd_level_1.png`](report_diagrams/png/fig_3_9_dfd_level_1.png) |
| Fig 3.10 | Entity-Relationship (ER) Diagram | [`report_diagrams/png/fig_3_10_er_diagram.png`](report_diagrams/png/fig_3_10_er_diagram.png) |
| Fig 3.11 | Deployment Diagram | [`report_diagrams/png/fig_3_11_deployment_diagram.png`](report_diagrams/png/fig_3_11_deployment_diagram.png) |
| Fig 3.12 | Technology Stack Diagram | [`report_diagrams/png/fig_3_12_tech_stack.png`](report_diagrams/png/fig_3_12_tech_stack.png) |
| Fig 4.1 | Hybrid Risk Engine & Hard-Gate Flowchart | [`report_diagrams/png/fig_4_1_hybrid_risk_flowchart.png`](report_diagrams/png/fig_4_1_hybrid_risk_flowchart.png) |
| Fig 4.2 | XGBoost Prediction & Attribution Flowchart | [`report_diagrams/png/fig_4_2_xgboost_attribution_flowchart.png`](report_diagrams/png/fig_4_2_xgboost_attribution_flowchart.png) |
| Fig 4.3 | Domain Agents Deterministic Scoring Flowchart | [`report_diagrams/png/fig_4_3_domain_agents_flowchart.png`](report_diagrams/png/fig_4_3_domain_agents_flowchart.png) |
| Fig 4.4 | Historical Baseline Z-Score & Ratio Flowchart | [`report_diagrams/png/fig_4_4_baseline_anomaly_flowchart.png`](report_diagrams/png/fig_4_4_baseline_anomaly_flowchart.png) |


A Fuijtsu industry sponcered project 