from diagram_style import (
    setup_canvas, draw_container, draw_box, draw_cylinder,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.8, 6.8)

# Left: Developer Workstation (Frontend + Local Dev Scripts)
draw_container(ax, 0.30, 3.65, 3.65, 2.85, "<<device>> Client & Local Frontend\n(run_frontend.bat / Vite Dev Server)", role="container", fontsize=10.0)
draw_box(ax, 0.55, 5.10, 3.15, 0.72, "Web Browser", role="blue",
         subtext="http://localhost:5173\nReact 19 SPA (RiskDashboard)", fontsize=9.6, sub_fontsize=8.2)
draw_box(ax, 0.55, 3.90, 3.15, 0.78, "Vite Dev Server (Node.js 18+)", role="blue",
         subtext="pnpm run dev (port 5173)\nNot containerized in docker-compose", fontsize=9.4, sub_fontsize=8.1)

# Center-Right: Docker Compose Host (docker-compose.yml)
draw_container(ax, 4.35, 2.40, 5.05, 4.10, "<<executionEnvironment>> Docker Compose (docker-compose.yml)", role="container", fontsize=10.2)

draw_container(ax, 4.58, 4.20, 4.60, 1.75, "<<container>> service: backend (python:3.11-slim)", role="container", fontsize=9.5)
draw_box(ax, 4.78, 4.38, 4.20, 1.02, "Uvicorn + FastAPI (:8000)", role="orange",
         subtext="uv run uvicorn app.main:app --port 8000\nLangGraph + XGBoost 3.4 + HybridRiskEngine\nVolume: ./backend:/app (env_file: .env)", fontsize=9.3, sub_fontsize=8.0)

draw_container(ax, 4.58, 2.60, 4.60, 1.30, "<<container>> service: db (postgres:15-alpine)", role="container", fontsize=9.5)
draw_cylinder(ax, 5.25, 2.72, 3.25, 0.74, "PostgreSQL 15 (:5432)\nVolume: postgres_data", role="green", fontsize=9.0)

# Bottom Left: Local Disk Storage & Fallback (host/container ./backend)
draw_container(ax, 0.30, 0.25, 3.65, 2.85, "<<storage>> Local Persistence & Cache\n(./backend volume / local host)", role="container", fontsize=10.0)
draw_cylinder(ax, 0.55, 1.55, 3.15, 0.88, "SQLite Fallback DB\n(backend/app/releaseshield.db)", role="green", fontsize=9.2)
draw_box(ax, 0.55, 0.48, 3.15, 0.78, "GitHub JSON Cache", role="green",
         subtext="data/raw/github/*.json\nOffline demo & rate-limit cache", fontsize=9.2, sub_fontsize=8.1)

# Bottom Right: External Cloud Services (cleanly separated below Docker Compose)
draw_container(ax, 4.35, 0.25, 5.05, 1.60, "<<cloud>> External Services (HTTPS)", role="container", fontsize=10.0)
draw_box(ax, 4.55, 0.42, 1.45, 0.92, "Supabase PG\n(Optional)", role="external",
         subtext="DATABASE_URL\noverride", fontsize=8.8, sub_fontsize=7.7)
draw_box(ax, 6.15, 0.42, 1.45, 0.92, "GitHub API", role="external",
         subtext="api.github.com\nGITHUB_TOKEN", fontsize=8.8, sub_fontsize=7.7)
draw_box(ax, 7.75, 0.42, 1.45, 0.92, "Google Gemini", role="external",
         subtext="LLM_API_KEY\nLLM_MODEL", fontsize=8.8, sub_fontsize=7.7)

# Connections
draw_arrow(ax, (2.12, 5.10), (2.12, 4.68), label="HMR / Static", label_offset=(0.55, 0.0), fontsize=8.2)
draw_polyline_arrow(ax, [(3.70, 5.46), (4.15, 5.46), (4.15, 4.90), (4.78, 4.90)],
                    label="HTTP :8000", label_xy=(4.15, 5.64), fontsize=8.4)
draw_arrow(ax, (6.88, 4.38), (6.88, 3.46), label="TCP :5432\n(SQLAlchemy)", label_offset=(0.68, 0.02), fontsize=8.2)

# Fallback to SQLite & Cache
draw_polyline_arrow(ax, [(4.78, 4.56), (4.18, 4.56), (4.18, 2.00), (3.70, 2.00)],
                    label="5s timeout\nfallback", label_xy=(4.18, 3.20), dashed=True, fontsize=8.1)
draw_polyline_arrow(ax, [(4.78, 4.44), (4.06, 4.44), (4.06, 0.88), (3.70, 0.88)],
                    label="R/W", label_xy=(4.06, 1.38), fontsize=8.1)

# External HTTPS connections routed along right channels into top of External Services (y=2.22..1.98)
draw_polyline_arrow(ax, [(8.98, 4.82), (9.50, 4.82), (9.50, 2.22), (5.28, 2.22), (5.28, 1.34)],
                    label="TLS (optional)", label_xy=(5.28, 2.22), dashed=True, fontsize=8.0)
draw_polyline_arrow(ax, [(8.98, 4.66), (9.58, 4.66), (9.58, 2.08), (6.88, 2.08), (6.88, 1.34)],
                    label="HTTPS", label_xy=(6.88, 2.08), fontsize=8.0)
draw_polyline_arrow(ax, [(8.98, 4.50), (9.66, 4.50), (9.66, 1.96), (8.48, 1.96), (8.48, 1.34)],
                    label="HTTPS", label_xy=(8.48, 1.96), fontsize=8.0)

save_diagram(fig, "fig_3_11_deployment_diagram")
