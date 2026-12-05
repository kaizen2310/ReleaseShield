# ReleaseShield — Application Screenshots Index

- **Capture Date**: 2026-12-05
- **Git Commit Base**: `c7c9cfa` (working tree with cascading dropdown & persistence updates)
- **Capture Setup**: Headless Chromium via Playwright (`1440×900` viewport, `deviceScaleFactor=2` -> `2880×1800` PNGs; `09_full_dashboard_overview.png` captured full-page), driving the live React/Vite frontend connected to the live FastAPI + LangGraph + XGBoost backend.
- **Consistent Scenario Story**: `facebook/react`, tag `v19.0.0`, release type `HOTFIX`, target environment `production`, preset `High Churn Hotfix / Rush Release` (`high_risk_hotfix`).

---

## Audit of Replaced Old Screenshots (Removed)
The previous 8 OS-window captures (`Screenshot 2026-12-05 144037.png` through `Screenshot 2026-12-05 144412.png`, ~`1265×720` px) covered `Standard Healthy Release` and `High Churn Hotfix / Rush Release` dashboard views plus checklist toggling, but were lower-resolution captures with browser/OS edges and lacked landing, loading-state, Gatekeeper approved, error-validation, full-page, and OpenAPI docs views. All 8 have been replaced by the 11 verified retina screenshots below.

---

## Captured Screenshots

### 01_landing_page.png
- **Suggested Caption**: `Screenshot: Initial ReleaseShield Dashboard Landing Page (actual)`
- **Steps & Input**: Navigated to the dashboard and waited for `networkidle`, `GET /api/releases/repositories`, `GET /api/releases/versions?repository=facebook/react`, and `GET /api/releases/scenarios` to populate the cascading dropdowns and 5 evaluation scenario presets (default values: `facebook/react (98 releases)`, `v19.0.0 (cached • 2024-12-05)`, `MINOR`, `production`, `Standard Healthy Release`).
- **Report Description**: This view shows the initial landing interface of the ReleaseShield dashboard prior to executing a risk evaluation. The top configuration card exposes the cascading `Repository` and `Target Release Tag` dropdowns (each with `Custom repo` / `Custom tag` manual-entry toggles), release type and environment selectors, five scenario preset buttons loaded dynamically from the backend, and a clear indicator confirming that deployment remains manual and human-gated.

### 02_input_form.png
- **Suggested Caption**: `Screenshot: Configured Release Context and Scenario Preset Input Form (actual)`
- **Steps & Input**: Kept `facebook/react (98 releases)` and `v19.0.0 (cached • 2024-12-05)` selected in the cascading dropdowns, chose `HOTFIX (Urgent Emergency)` for Release Type, `Production (High SLA)` for Target Environment, and clicked the `High Churn Hotfix / Rush Release` preset button.
- **Report Description**: This screen shows the configured input parameters for a high-urgency hotfix release targeting production (`facebook/react @ v19.0.0`). Selecting the `High Churn Hotfix / Rush Release` preset highlights the active evaluation profile before submitting the assessment request to the multi-agent backend.

### 03_analysis_in_progress.png
- **Suggested Caption**: `Screenshot: Multi-Agent Risk Assessment Execution In Progress (actual)`
- **Steps & Input**: Clicked `Run Multi-Agent Risk Assessment` with the `facebook/react @ v19.0.0` (`HOTFIX`, `high_risk_hotfix`) payload and captured mid-flight while `POST /api/releases/analyze` executed the 4 agents, XGBoost model, and Gemini narrative call.
- **Report Description**: This screenshot captures the asynchronous processing state immediately after triggering the assessment workflow. The submit button disables and displays an active loading indicator (`Evaluating 4 Agents & XGBoost...`) while the FastAPI backend orchestrates telemetry ingestion, XGBoost scoring, and LLM explanation synthesis.

### 04_dashboard_overview_and_hybrid_engine.png
- **Suggested Caption**: `Screenshot: Overall Critical Risk Score, Mandatory Human Gate Banner, and Hybrid Risk Engine Breakdown (actual)`
- **Steps & Input**: Waited for `POST /api/releases/analyze` to complete and scrolled to the top (`0, 0`) of the rendered `UnifiedRiskReport` for `facebook/react @ v19.0.0` (`HOTFIX`, `high_risk_hotfix`).
- **Report Description**: This screen presents the primary executive summary returned by the Hybrid Risk Engine, flagging `facebook/react @ v19.0.0` as `CRITICAL RISK (0.90)` with `94%` data confidence and `STABLE` trend. The Mandatory Human Gate banner starts in `PENDING APPROVAL` (blocking deployment), while the Hybrid Risk Engine panel contrasts the `70%` XGBoost ML probability against the `85%` deterministic rule score and highlights the triggered `HARD GATE: 1 open BLOCKER defect(s) strictly prevent release.` warning.

### 05_risk_drivers_and_domain_agents.png
- **Suggested Caption**: `Screenshot: XGBoost Key Risk Drivers Attribution and Four Domain Agent Cards (actual)`
- **Steps & Input**: Scrolled the completed `facebook/react @ v19.0.0` assessment dashboard to align the `Key Risk Drivers (XGBoost Feature Importance Attribution)` and `The Four Domain Agents` sections in view.
- **Report Description**: This detail view displays the six top-ranked feature attributions computed by `XGBoostRiskModel`, led by `Flaky Tests (82.7% Impact)`, `Test Pass Rate (6% Impact)`, and `CI/CD Pipeline Success (3.7% Impact)`. Directly beneath, the four domain agent cards report per-domain scores and telemetry (`Code Agent: 0.80` with `16,216` churn lines and `300` files changed, `Test Agent: 0.85`, `Defect Agent: 0.95` with `1` P0 blocker, and `Operations Agent: 0.75` with `1` staging rollback).

### 06_required_actions_checklist.png
- **Suggested Caption**: `Screenshot: Interactive Release Readiness & Required Actions Checklist (3 of 7 Completed) (actual)`
- **Steps & Input**: Scrolled to `Release Readiness & Required Actions Checklist` and clicked `Mark Complete` on items 1 (`Resolve 1 Blocker Defect(s)`), 2 (`Restore Test Coverage Baseline`), and 5 (`Validate CI/CD Pipeline Stability`), triggering `POST /api/releases/actions/toggle`.
- **Report Description**: This view illustrates the concrete operational readiness checklist generated by `RecommendationEngine`, categorized by priority (`BLOCKER`, `HIGH`, `MEDIUM`) and assigned owner roles (`QA Lead / Tech Lead`, `Software Engineers`, `SDET / QA Automation`, `DevOps Lead / SRE`, `Release Engineer`, `Principal Architect`, `Release Manager`). Three items have been toggled via the API to `✓ Completed` (updating the counter to `3 of 7 Completed`), while the mandatory human gatekeeper sign-off remains pending.

### 07_recommendations_and_llm_report.png
- **Suggested Caption**: `Screenshot: Actionable Recommendations and Gemini Explainable Risk Assessment Report (actual)`
- **Steps & Input**: Scrolled to the lower dashboard grid displaying `Actionable Recommendations` alongside the `Explainable Risk Assessment Report` generated for `facebook/react @ v19.0.0`.
- **Report Description**: This panel pairs six deterministic, domain-specific remediation steps (such as resolving blocker ticket `RS-204` and performing secondary architectural review on 19 core/security files) with the structured narrative synthesized for `facebook/react @ v19.0.0` (rendered via deterministic evidence-grounded synthesis when live LLM generation is unavailable or falls back). The report strictly grounds its executive summary (`CRITICAL Risk (0.90)`, `Flaky Tests: 82.7% impact`, `4 Domain Agents`) in observed multi-agent evidence without inventing external metrics.

### 08_gatekeeper_approved.png
- **Suggested Caption**: `Screenshot: Mandatory Human Gatekeeper Sign-Off Approved State (actual)`
- **Steps & Input**: Scrolled to the top Gatekeeper Sign-Off form, entered `R. Kulkarni` as Approver Full Name, selected `Release Manager`, entered `"Blocker RS-204 verified in staging; approved for controlled canary rollout."`, and clicked `Approve Release` (`POST /api/releases/approval`).
- **Report Description**: This screenshot demonstrates the human-in-the-loop governance workflow after an authorized Release Manager submits formal sign-off. The Mandatory Human Gate banner transitions from amber `PENDING APPROVAL` to emerald `APPROVED` (`Deployment Permitted: Signed off by R. Kulkarni (Release Manager)`), recording the audit justification note while retaining full visibility of the underlying `0.90` critical risk advisory.

### 09_full_dashboard_overview.png
- **Suggested Caption**: `Screenshot: Full-Page ReleaseShield Assessment Dashboard After Approval (actual)`
- **Steps & Input**: Captured the entire scrollable document (`full_page=True`) immediately after Gatekeeper approval for `facebook/react @ v19.0.0` (`HOTFIX`, `high_risk_hotfix`).
- **Report Description**: This full-page capture presents the complete end-to-end layout of a finished ReleaseShield assessment from input configuration through human approval, hybrid risk breakdown, XGBoost driver attribution, four domain agents, interactive checklist (`3 of 7 Completed`), recommendations, and the explainable Markdown report. It demonstrates the cohesive single-page information hierarchy rendered by `RiskDashboard.tsx`.

### 10_error_validation_edge_case.png
- **Suggested Caption**: `Screenshot: Input Validation Error Handling for Malformed Repository Format (actual)`
- **Steps & Input**: Clicked `Custom repo` to switch into manual entry mode, entered `"invalid-repo-format"` (missing `owner/name` slash), and clicked `Run Multi-Agent Risk Assessment`, triggering a `400 Bad Request` response from `POST /api/releases/analyze`.
- **Report Description**: This edge-case view confirms graceful frontend and backend validation error handling while also illustrating the `Custom repo` / `Choose preset` manual entry controls (`Fetch` button and custom tag input). FastAPI rejects the malformed identifier with HTTP `400`, and the dashboard surfaces a clear `Assessment Error` banner (`Invalid repository format. Must be owner/name (e.g. facebook/react).`) without crashing or corrupting existing state.

### 11_api_docs_swagger.png
- **Suggested Caption**: `Screenshot: FastAPI Interactive OpenAPI (Swagger) Documentation (actual)`
- **Steps & Input**: Navigated to `/docs` while the FastAPI backend was running and waited for Swagger UI (`OAS 3.1`) to render all routes and schemas.
- **Report Description**: This screenshot shows the auto-generated OpenAPI 3.1 specification exposed by the ReleaseShield FastAPI backend (`version 0.1.0`). It documents all nine implemented REST endpoints—`GET /api/health`, `POST /api/releases/analyze`, `GET /api/releases/scenarios`, `GET /api/releases/repositories`, `GET /api/releases/versions`, `GET /api/releases/history`, `POST /api/releases/approval`, `GET /api/releases/approval`, and `POST /api/releases/actions/toggle`—along with their Pydantic request/response schemas.
