from diagram_style import (
    setup_canvas, draw_container, draw_box, draw_cylinder,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.8, 7.6)

# Actors / Users at top
draw_box(ax, 1.15, 6.82, 3.15, 0.54, "Developer / Release Engineer", role="blue",
         subtext="Configures release, runs assessment, toggles actions", fontsize=10.3, sub_fontsize=8.4)
draw_box(ax, 5.50, 6.82, 3.15, 0.54, "Release Manager / QA Lead", role="red",
         subtext="Mandatory Human Gatekeeper sign-off", fontsize=10.3, sub_fontsize=8.4)

# 1. Presentation Tier
draw_container(ax, 0.30, 5.20, 9.20, 1.18, "Presentation Tier — React 19 + TypeScript + Vite (:5173)", role="container", fontsize=10.8)
draw_box(ax, 0.55, 5.34, 5.30, 0.62, "RiskDashboard UI (RiskDashboard.tsx)", role="blue",
         subtext="Release Form, Presets, Hybrid Breakdown, 4 Agent Cards, Checklist, Gatekeeper", fontsize=10.0, sub_fontsize=8.3)
draw_box(ax, 6.20, 5.34, 3.05, 0.62, "Axios API Client (api.ts)", role="blue",
         subtext="Typed REST calls (types/index.ts)", fontsize=10.0, sub_fontsize=8.3)

# 2. Application & API Tier
draw_container(ax, 0.30, 3.55, 9.20, 1.28, "Application & API Tier — FastAPI (:8000)", role="container", fontsize=10.8)
draw_box(ax, 0.55, 3.70, 2.55, 0.72, "FastAPI REST Router", role="orange",
         subtext="/analyze, /scenarios,\n/approval, /actions/toggle", fontsize=9.8, sub_fontsize=8.2)
draw_box(ax, 3.60, 3.70, 2.75, 0.72, "Telemetry Adapters", role="orange",
         subtext="Git, Test, Defect, Ops Adapters\n+ ScenarioManager presets", fontsize=9.8, sub_fontsize=8.2)
draw_box(ax, 6.75, 3.70, 2.50, 0.72, "Governance & Actions", role="orange",
         subtext="RecommendationEngine,\nApprovalService, Toggle Store", fontsize=9.6, sub_fontsize=8.2)

# 3. Orchestration & Intelligence Tier
draw_container(ax, 0.30, 1.68, 9.20, 1.48, "Orchestration & Intelligence Tier — LangGraph + ML + LLM", role="container", fontsize=10.8)
draw_box(ax, 0.55, 1.84, 2.55, 0.92, "LangGraph Orchestrator", role="purple",
         subtext="multi_agent_orchestrator.py\n(6-node StateGraph)\n+ 4 Domain Agents", fontsize=9.5, sub_fontsize=8.1)
draw_box(ax, 3.60, 1.84, 2.75, 0.92, "Hybrid Risk Engine + ML", role="purple",
         subtext="50% XGBoost (13 features)\n+ 50% Rules + Hard Gates A/B/C", fontsize=9.5, sub_fontsize=8.1)
draw_box(ax, 6.75, 1.84, 2.50, 0.92, "LLM Explanation & Critic", role="red",
         subtext="LLMExplanationService (Gemini)\nDeterministic Fallback\nCriticService (git_agent only)", fontsize=9.4, sub_fontsize=8.0)

# 4. Data & External Services Tier
draw_cylinder(ax, 0.30, 0.16, 2.05, 1.05, "PostgreSQL / Supabase\n(SQLite fallback:\nreleaseshield.db)", role="green", fontsize=8.8)
draw_box(ax, 2.55, 0.22, 1.65, 0.92, "Cache & Memory", role="green",
         subtext="data/raw/github/*.json\nIn-memory fallback", fontsize=9.2, sub_fontsize=8.0)
draw_box(ax, 4.40, 0.22, 1.65, 0.92, "GitHub REST API", role="external",
         subtext="api.github.com\nReleases, Commits, PRs", fontsize=9.2, sub_fontsize=8.0)
draw_box(ax, 6.22, 0.22, 1.55, 0.92, "Google Gemini API", role="external",
         subtext="google-genai SDK\nNarrative generation", fontsize=9.2, sub_fontsize=8.0)
draw_box(ax, 7.95, 0.22, 1.55, 0.92, "Live CI / Jira / APM\n(planned)", role="external",
         subtext="JUnit, Jira, Datadog\n(synthetic today)", fontsize=9.0, sub_fontsize=7.9, dashed=True)

# Top arrows routed cleanly into top of boxes via gap at y=6.58
draw_polyline_arrow(ax, [(2.72, 6.82), (2.72, 5.96)], label="UI Actions", label_xy=(2.72, 6.60), fontsize=8.8)
draw_polyline_arrow(ax, [(7.07, 6.82), (7.07, 6.58), (4.60, 6.58), (4.60, 5.96)],
                    label="Approve / Reject", label_xy=(6.00, 6.58), fontsize=8.8)
draw_arrow(ax, (5.85, 5.65), (6.20, 5.65), fontsize=8.5)

# Frontend -> FastAPI (corridor y=5.02)
draw_polyline_arrow(ax, [(7.72, 5.34), (7.72, 5.02), (1.82, 5.02), (1.82, 4.42)],
                    label="HTTP / JSON (REST)", label_xy=(4.80, 5.02), fontsize=9.0)

# FastAPI <-> Adapters & Governance
draw_arrow(ax, (3.10, 4.06), (3.60, 4.06), fontsize=8.4)
draw_polyline_arrow(ax, [(1.82, 3.70), (1.82, 2.76)],
                    label="ainvoke()", label_xy=(1.32, 3.32), fontsize=8.6)

# Orchestrator <-> Adapters (corridor y=3.34)
draw_polyline_arrow(ax, [(2.55, 2.76), (2.55, 3.34), (4.50, 3.34), (4.50, 3.70)],
                    label="fetch_data()", label_xy=(3.55, 3.34), fontsize=8.5)

# Orchestrator -> Hybrid -> LLM
draw_arrow(ax, (3.10, 2.30), (3.60, 2.30), fontsize=8.4)
draw_arrow(ax, (6.35, 2.30), (6.75, 2.30), fontsize=8.4)

# Governance -> ApprovalService / Actions (corridor y=3.34 right)
draw_polyline_arrow(ax, [(7.55, 2.76), (7.55, 3.70)],
                    label="Actions / Sign-off", label_xy=(8.15, 3.34), fontsize=8.4)

# Governance -> DB via left-most corridor (y=3.34 -> x=0.42 -> y=1.36)
draw_polyline_arrow(ax, [(8.75, 3.70), (8.75, 3.36), (9.38, 3.36), (9.38, 1.44), (1.32, 1.44), (1.32, 1.21)],
                    label="SQLAlchemy ORM", label_xy=(2.20, 1.44), fontsize=8.4)

# Telemetry Adapters -> Cache & GitHub & Planned via vertical channel x=3.35 and x=6.55 (between boxes!)
draw_polyline_arrow(ax, [(4.15, 3.70), (4.15, 3.34), (3.35, 3.34), (3.35, 1.14)],
                    label="JSON cache", label_xy=(3.35, 1.44), fontsize=8.3)
draw_polyline_arrow(ax, [(5.22, 3.70), (5.22, 3.34), (6.55, 3.34), (6.55, 1.44), (5.22, 1.44), (5.22, 1.14)],
                    label="HTTPS (httpx)", label_xy=(5.22, 1.44), fontsize=8.3)
draw_polyline_arrow(ax, [(5.85, 3.70), (5.85, 3.24), (9.42, 3.24), (9.42, 1.32), (8.72, 1.32), (8.72, 1.14)],
                    label="planned", label_xy=(8.72, 1.44), dashed=True, fontsize=8.2)

# LLM -> Google Gemini API
draw_polyline_arrow(ax, [(8.00, 1.84), (8.00, 1.44), (7.00, 1.44), (7.00, 1.14)],
                    label="HTTPS (genai)", label_xy=(7.00, 1.44), fontsize=8.3)

save_diagram(fig, "fig_3_1_system_architecture")
