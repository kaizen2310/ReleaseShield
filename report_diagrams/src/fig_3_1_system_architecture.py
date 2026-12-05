from diagram_style import (
    setup_canvas, draw_container, draw_box, draw_cylinder,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(10.0, 7.6)

# Actors / Users at top
draw_box(ax, 1.05, 6.82, 3.20, 0.54, "Developer / Release Engineer", role="blue",
         subtext="Configures release, runs assessment, toggles actions", fontsize=10.3, sub_fontsize=8.4)
draw_box(ax, 5.65, 6.82, 3.20, 0.54, "Release Manager / QA Lead", role="red",
         subtext="Mandatory Human Gatekeeper sign-off", fontsize=10.3, sub_fontsize=8.4)

# 1. Presentation Tier (short centered title occupies ~3.45..6.35; wires enter at x=2.20 and x=6.75)
draw_container(ax, 0.30, 5.20, 9.20, 1.20, "Presentation Tier — React 19 SPA (:5173)", role="container", fontsize=10.6)
draw_box(ax, 0.55, 5.34, 6.45, 0.62, "RiskDashboard UI (RiskDashboard.tsx)", role="blue",
         subtext="Repo/Tag Dropdowns, Presets, Hybrid Breakdown, 4 Agents, Checklist, Gate", fontsize=10.0, sub_fontsize=8.2)
draw_box(ax, 7.20, 5.34, 2.05, 0.62, "Axios API Client", role="blue",
         subtext="api.ts + types/index.ts", fontsize=9.8, sub_fontsize=8.2)

# 2. Application & API Tier (centered title occupies ~3.55..6.25)
draw_container(ax, 0.30, 3.55, 9.20, 1.28, "Application & API Tier — FastAPI (:8000)", role="container", fontsize=10.6)
draw_box(ax, 0.55, 3.70, 2.40, 0.72, "FastAPI REST Router", role="orange",
         subtext="/analyze, /repositories,\n/versions, /history, /approval", fontsize=9.7, sub_fontsize=8.0)
draw_box(ax, 3.55, 3.70, 2.75, 0.72, "Telemetry Adapters", role="orange",
         subtext="Git, Test, Defect, Ops Adapters\n+ ScenarioManager presets", fontsize=9.7, sub_fontsize=8.1)
draw_box(ax, 6.75, 3.70, 2.50, 0.72, "Governance & Actions", role="orange",
         subtext="RecommendationEngine,\nApprovalService, Persist DB", fontsize=9.6, sub_fontsize=8.1)

# 3. Orchestration & Intelligence Tier (centered title occupies ~3.70..6.10; vertical channels at x=3.20 & x=6.50)
draw_container(ax, 0.30, 1.68, 9.20, 1.48, "Orchestration & Intelligence Tier", role="container", fontsize=10.6)
draw_box(ax, 0.55, 1.84, 2.40, 0.92, "LangGraph Orchestrator", role="purple",
         subtext="multi_agent_orchestrator.py\n(6-node StateGraph)\n+ 4 Domain Agents", fontsize=9.4, sub_fontsize=8.0)
draw_box(ax, 3.55, 1.84, 2.70, 0.92, "Hybrid Risk Engine + ML", role="purple",
         subtext="50% XGBoost (13 features)\n+ 50% Rules + Hard Gates A/B/C", fontsize=9.4, sub_fontsize=8.0)
draw_box(ax, 6.75, 1.84, 2.50, 0.92, "LLM Explanation & Critic", role="red",
         subtext="LLMExplanationService (Gemini)\nCriticService (retry + fallback)\nGrounded Markdown output", fontsize=9.3, sub_fontsize=7.9)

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

# Top arrows routed completely clear of centered container title (~3.45..6.35)
draw_polyline_arrow(ax, [(2.25, 6.82), (2.25, 5.96)], label="UI Actions", label_xy=(2.25, 6.60), fontsize=8.7)
draw_polyline_arrow(ax, [(7.25, 6.82), (7.25, 6.60), (6.72, 6.60), (6.72, 5.96)],
                    label="Approve / Reject", label_xy=(7.70, 6.60), fontsize=8.7)
draw_arrow(ax, (7.00, 5.65), (7.20, 5.65), fontsize=8.3)

# Frontend -> FastAPI (corridor y=5.02; drops at x=1.60 clear left of Tier 2 title)
draw_polyline_arrow(ax, [(8.22, 5.34), (8.22, 5.02), (1.60, 5.02), (1.60, 4.42)],
                    label="HTTP / JSON (REST)", label_xy=(4.80, 5.02), fontsize=9.0)

# FastAPI -> Adapters & Orchestrator
draw_arrow(ax, (2.95, 4.06), (3.55, 4.06), fontsize=8.4)
draw_polyline_arrow(ax, [(1.60, 3.70), (1.60, 2.76)],
                    label="ainvoke()", label_xy=(1.08, 3.34), fontsize=8.6)

# Orchestrator <-> Adapters (leaves at x=2.65 clear left of Tier 3 title, enters Adapter bottom at x=4.45)
draw_polyline_arrow(ax, [(2.65, 2.76), (2.65, 3.38), (4.45, 3.38), (4.45, 3.70)],
                    label="fetch_data()", label_xy=(3.55, 3.38), fontsize=8.5)

# Orchestrator -> Hybrid -> LLM
draw_arrow(ax, (2.95, 2.30), (3.55, 2.30), fontsize=8.4)
draw_arrow(ax, (6.25, 2.30), (6.75, 2.30), fontsize=8.4)

# LLM / Orchestrator -> Governance
draw_polyline_arrow(ax, [(7.60, 2.76), (7.60, 3.70)],
                    label="Actions / Sign-off", label_xy=(8.18, 3.38), fontsize=8.3)

# Governance -> DB via outer right lane x=9.72 -> corridor y=1.54 -> DB top
draw_polyline_arrow(ax, [(8.75, 3.70), (8.75, 3.44), (9.72, 3.44), (9.72, 1.54), (1.32, 1.54), (1.32, 1.21)],
                    label="SQLAlchemy ORM", label_xy=(2.10, 1.54), fontsize=8.3)

# Telemetry Adapters -> Cache (gap 1: x=3.20, clear left of Tier 3 title ~3.70)
draw_polyline_arrow(ax, [(3.95, 3.70), (3.95, 3.28), (3.20, 3.28), (3.20, 1.14)],
                    label="JSON cache", label_xy=(3.20, 1.32), fontsize=8.1)

# Telemetry Adapters -> GitHub REST API (gap 2: x=6.50, clear right of Tier 3 title ~6.10 -> corridor y=1.40)
draw_polyline_arrow(ax, [(5.30, 3.70), (5.30, 3.28), (6.50, 3.28), (6.50, 1.40), (5.22, 1.40), (5.22, 1.14)],
                    label="HTTPS (httpx)", label_xy=(5.22, 1.40), fontsize=8.1)

# Telemetry Adapters -> Planned live CI (inner right lane x=9.38 -> corridor y=1.28)
draw_polyline_arrow(ax, [(5.95, 3.70), (5.95, 3.22), (9.38, 3.22), (9.38, 1.28), (8.72, 1.28), (8.72, 1.14)],
                    label="planned", label_xy=(8.72, 1.28), dashed=True, fontsize=8.1)

# LLM -> Google Gemini API (corridor y=1.34)
draw_polyline_arrow(ax, [(8.00, 1.84), (8.00, 1.34), (7.00, 1.34), (7.00, 1.14)],
                    label="HTTPS (genai)", label_xy=(7.00, 1.34), fontsize=8.1)

save_diagram(fig, "fig_3_1_system_architecture")
