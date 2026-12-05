# ReleaseShield Frontend

React 19 + TypeScript + Vite + Tailwind CSS dashboard for the **ReleaseShield** Multi-Agent Software Release Risk Advisor.

## Structure
- `src/App.tsx` — Root application shell rendering `RiskDashboard`.
- `src/components/RiskDashboard.tsx` — Release configuration form (cascading Repository & Release Tag dropdowns + custom fallback, scenario presets), Hybrid Risk Engine breakdown, XGBoost risk drivers, 4 domain agent cards, interactive actions checklist, recommendations, Gemini explanation report, and mandatory human gatekeeper sign-off.
- `src/services/api.ts` — Axios API client targeting `VITE_API_BASE_URL` (defaults to `http://localhost:8000/api`).
- `src/types/index.ts` — TypeScript contracts matching the backend Pydantic schemas.

## Running Locally
Use the launcher from the repository root (`ReleaseShield\`):
```powershell
..\run_frontend.bat
```
Or directly from `frontend/`:
```powershell
pnpm install
pnpm run dev
```

Build check:
```powershell
pnpm run build
```
