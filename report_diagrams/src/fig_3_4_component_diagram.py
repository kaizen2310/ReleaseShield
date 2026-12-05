from diagram_style import (
    setup_canvas, draw_container, draw_box,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.4, 6.9)

# 1. Frontend Component
draw_container(ax, 0.30, 5.25, 8.80, 1.38, "<<component>> Frontend SPA (frontend/src/)", role="container", fontsize=10.5)
draw_box(ax, 0.55, 5.42, 3.85, 0.72, "RiskDashboard Component", role="blue",
         subtext="components/RiskDashboard.tsx (UI & state)", fontsize=10.0, sub_fontsize=8.4)
draw_box(ax, 4.75, 5.42, 2.25, 0.72, "API Service Client", role="blue",
         subtext="services/api.ts (Axios)", fontsize=10.0, sub_fontsize=8.4)
draw_box(ax, 7.25, 5.42, 1.60, 0.72, "TS Domain Types", role="blue",
         subtext="types/index.ts", fontsize=9.8, sub_fontsize=8.4)

# 2. Backend API & Adapters
draw_container(ax, 0.30, 3.22, 8.80, 1.68, "<<component>> FastAPI Application & Telemetry Layer (backend/app/)", role="container", fontsize=10.5)
draw_box(ax, 0.55, 3.38, 2.40, 1.05, "API Router Module", role="orange",
         subtext="main.py, config.py\napi/routes/health.py\napi/routes/releases.py", fontsize=9.8, sub_fontsize=8.2)
draw_box(ax, 3.25, 3.38, 2.75, 1.05, "Adapter Subsystem", role="orange",
         subtext="BaseAdapter, ScenarioManager\nGitAdapter, TestAdapter,\nDefectAdapter, OperationsAdapter", fontsize=9.8, sub_fontsize=8.1)
draw_box(ax, 6.30, 3.38, 2.55, 1.05, "GitHub Integration", role="orange",
         subtext="services/github_service.py\ngithub/{client,releases,\ncommits,prs,cache}.py", fontsize=9.8, sub_fontsize=8.1)

# 3. Core Intelligence & Governance
draw_container(ax, 0.30, 1.42, 8.80, 1.45, "<<component>> Orchestration, Agents, ML & Governance", role="container", fontsize=10.5)
draw_box(ax, 0.55, 1.58, 2.25, 0.88, "Orchestrator & Agents", role="purple",
         subtext="multi_agent_orchestrator\nCode, Test, Defect, Ops Agents\n(+ legacy git_agent/)", fontsize=9.3, sub_fontsize=7.9)
draw_box(ax, 3.05, 1.58, 2.35, 0.88, "Hybrid Risk & ML", role="purple",
         subtext="HybridRiskEngine\nXGBoostRiskModel (ml/)\nBaselineService, RiskService", fontsize=9.3, sub_fontsize=7.9)
draw_box(ax, 5.65, 1.58, 1.65, 0.88, "LLM Services", role="red",
         subtext="LLMExplanationService\nCriticService", fontsize=9.3, sub_fontsize=7.9)
draw_box(ax, 7.50, 1.58, 1.35, 0.88, "Governance", role="orange",
         subtext="RecommendationEng.\nApprovalService", fontsize=9.2, sub_fontsize=7.9)

# 4. Data Persistence Tier (taller container so title sits cleanly above boxes)
draw_container(ax, 0.30, 0.16, 8.80, 1.02, "<<component>> Persistence & Cache Layer", role="container", fontsize=10.5)
draw_box(ax, 0.55, 0.28, 2.65, 0.50, "DB Engine (db/database.py)", role="green", fontsize=9.3)
draw_box(ax, 3.45, 0.28, 2.85, 0.50, "ORM Models & PersistenceService", role="green", fontsize=9.3)
draw_box(ax, 6.55, 0.28, 2.30, 0.50, "GitHubCache & Memory Stores", role="green", fontsize=9.3)

# Wiring arrows
draw_arrow(ax, (4.40, 5.78), (4.75, 5.78), fontsize=8.5)
draw_arrow(ax, (7.00, 5.78), (7.25, 5.78), arrowstyle="-", dashed=True)
draw_polyline_arrow(ax, [(5.88, 5.42), (5.88, 5.06), (1.75, 5.06), (1.75, 4.43)],
                    label="HTTP / JSON", label_xy=(3.80, 5.06), fontsize=8.8)

draw_arrow(ax, (1.75, 3.38), (1.75, 2.46), label="ainvoke()", label_offset=(-0.48, 0.06), fontsize=8.5)
draw_polyline_arrow(ax, [(2.35, 2.46), (2.35, 3.04), (4.55, 3.04), (4.55, 3.38)],
                    label="fetch_data()", label_xy=(3.45, 3.04), fontsize=8.5)
draw_arrow(ax, (6.00, 3.90), (6.30, 3.90), fontsize=8.4)

draw_arrow(ax, (2.80, 2.02), (3.05, 2.02), fontsize=8.2)
draw_arrow(ax, (5.40, 2.02), (5.65, 2.02), fontsize=8.2)
draw_arrow(ax, (7.30, 2.02), (7.50, 2.02), fontsize=8.2)

# Governance -> ORM Models via clean gap at y=1.30
draw_polyline_arrow(ax, [(8.15, 1.58), (8.15, 1.30), (4.88, 1.30), (4.88, 0.78)],
                    label="ORM", label_xy=(6.45, 1.30), fontsize=8.4)
draw_arrow(ax, (3.20, 0.53), (3.45, 0.53), fontsize=8.2)

# GitHub Integration -> GitHubCache routed down the right corridor x=9.25 (outside boxes!)
draw_polyline_arrow(ax, [(8.85, 3.90), (9.25, 3.90), (9.25, 0.53), (8.85, 0.53)],
                    label="JSON\ncache", label_xy=(9.25, 2.25), fontsize=8.2)

save_diagram(fig, "fig_3_4_component_diagram")
