from diagram_style import (
    setup_canvas, draw_container, draw_box, save_diagram
)

fig, ax = setup_canvas(9.6, 6.2)

tiers = [
    ("Tier 1: Presentation & UI (frontend/package.json)", "blue", 4.92, [
        ("React", "19.2.8"),
        ("TypeScript", "~6.0.2"),
        ("Vite", "8.3.0"),
        ("Tailwind CSS", "4.3.3"),
        ("Axios", "1.20.0"),
        ("Lucide / MD", "1.52 / 10.1"),
    ]),
    ("Tier 2: API & Web Framework (backend/pyproject.toml & uv.lock)", "orange", 3.74, [
        ("Python", "3.11+ (3.12)"),
        ("FastAPI", "0.142.3"),
        ("Uvicorn", "0.54.0"),
        ("Pydantic", "2.13.5"),
        ("Pydantic-Settings", "2.15.0"),
        ("HTTPX", "0.28.1"),
    ]),
    ("Tier 3: Agentic Orchestration, ML & LLM", "purple", 2.56, [
        ("LangGraph", "1.2.14"),
        ("LangChain Core", "1.6.7"),
        ("XGBoost", "3.4.1"),
        ("Scikit-learn", "1.9.1"),
        ("NumPy", "2.4.6+"),
        ("Google GenAI", "2.28.0"),
    ]),
    ("Tier 4: Data Persistence & Schema Migration", "green", 1.38, [
        ("SQLAlchemy", "2.1.9"),
        ("Alembic", "1.13.0"),
        ("PostgreSQL", "15-alpine"),
        ("psycopg2-binary", "2.9.13"),
        ("SQLite3", "Stdlib Fallback"),
    ]),
    ("Tier 5: Tooling, Containerization & Quality Assurance", "external", 0.20, [
        ("uv", "Python Pkg Mgr"),
        ("pnpm", "Node Pkg Mgr"),
        ("Docker Compose", "v3.8"),
        ("pytest", "8.4.2 / 0.23.8"),
        ("oxlint", "1.81.0"),
    ]),
]

for title, role, y0, items in tiers:
    draw_container(ax, 0.30, y0, 9.00, 1.04, title, role="container", fontsize=10.0, title_align="left")
    n = len(items)
    pad = 0.14
    avail = 8.60 - pad * (n - 1)
    bw = avail / n
    bx = 0.50
    for name, ver in items:
        draw_box(ax, bx, y0 + 0.12, bw, 0.56, name, role=role, subtext=ver,
                 fontsize=9.4, sub_fontsize=8.2, rounding=0.08, dashed=(role == "external"))
        bx += bw + pad

save_diagram(fig, "fig_3_12_tech_stack")
