# ReleaseShield Backend

FastAPI + LangGraph + XGBoost backend for the ReleaseShield Multi-Agent Software Release Risk Advisor.

## Architecture Overview
- `app/main.py` — FastAPI application setup, CORS middleware, and automatic SQLAlchemy schema initialization (`init_db()` on lifespan startup).
- `app/api/routes/` — REST endpoints:
  - `GET /api/health` — service health check
  - `POST /api/releases/analyze` — runs the 4-agent LangGraph orchestrator + Hybrid Risk Engine
  - `GET /api/releases/scenarios` — lists evaluation scenario presets
  - `GET /api/releases/history` — lists persisted risk assessments and human approval states
  - `POST /api/releases/approval` & `GET /api/releases/approval` — mandatory human gatekeeper sign-off
  - `POST /api/releases/actions/toggle` — persists checklist item completion/waiver state
- `app/adapters/` — telemetry ingestion (`GitAdapter` with live/cached GitHub REST fallback, `TestAdapter`, `DefectAdapter`, `OperationsAdapter`, `ScenarioManager`).
- `app/agents/` — domain evaluators (`CodeAgent`, `TestAgent`, `DefectAgent`, `OperationsAgent`), `multi_agent_orchestrator.py`, and `git_agent/` historical collection workflow.
- `app/ml/risk_model.py` — `XGBoostRiskModel` regressor (`n_estimators=50`, 13 release features) with feature attribution drivers and statistical fallback.
- `app/services/` — `HybridRiskEngine`, `RecommendationEngine`, `ApprovalService`, `PersistenceService`, `BaselineService`, `MetricsService`, `RiskService`, `GitHubService`.
- `app/llm/` — `LLMExplanationService` and `CriticService` (Gemini API with deterministic Markdown fallback).
- `app/db/database.py` & `app/models/` — PostgreSQL/Supabase connection with 5s timeout and automatic local SQLite fallback (`app/releaseshield.db`).

## Running Locally
Use the canonical launchers from the repository root (`ReleaseShield\`):
```powershell
..\run_backend.bat
```
Or run the fast test suite from the repository root:
```powershell
..\run_tests.bat fast
```
