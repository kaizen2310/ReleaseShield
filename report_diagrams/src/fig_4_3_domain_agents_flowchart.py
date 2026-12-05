from diagram_style import (
    setup_canvas, draw_container, draw_box, draw_circle_node,
    draw_arrow, save_diagram
)

fig, ax = setup_canvas(10.2, 6.8)

# Top Start -> Dispatch
draw_circle_node(ax, 5.10, 6.55, r=0.09, end_node=False)
draw_arrow(ax, (5.10, 6.46), (5.10, 6.26))
draw_box(ax, 2.80, 5.76, 4.60, 0.50, "run_domain_agents_node(git, test, defect, ops)", role="orange", fontsize=9.8)

# Fork bar
ax.plot([1.35, 8.85], [5.58, 5.58], color="#1E293B", lw=2.0, zorder=4)
draw_arrow(ax, (5.10, 5.76), (5.10, 5.58), mutation_scale=8)

cols = [
    ("CodeAgent (code_agent.py)", 0.25, "blue", [
        ("Base score = 0.10", "orange"),
        ("code_churn > 5000\n-> score >= 0.55 / 0.80", "purple"),
        ("files_changed > 80\n-> score >= 0.50 / 0.70", "purple"),
        ("avg_pr_merge < 4.0h\n-> score >= 0.65", "purple"),
        ("high_risk_files >= 5\n-> score >= 0.50 / 0.75", "purple"),
        ("HIGH >=0.75 | MED >=0.40", "green"),
    ]),
    ("TestAgent (test_agent.py)", 2.75, "blue", [
        ("Base score = 0.05", "orange"),
        ("pass_rate < 100%\n-> >= 0.45 / 0.75 / 0.90", "red"),
        ("cov_delta < -3.0%\n-> score >= 0.55 / 0.80", "purple"),
        ("flaky_tests > 0\n-> score >= 0.40 / 0.65", "purple"),
        ("untested_critical != []\n-> score >= 0.85", "red"),
        ("CRIT >=0.80 | HIGH >=0.60", "green"),
    ]),
    ("DefectAgent (defect_agent.py)", 5.25, "blue", [
        ("Base score = 0.05", "orange"),
        ("open_blockers > 0 (P0)\n-> HARD GATE 0.95", "red"),
        ("open_critical > 0\n-> score >= 0.50 / 0.75", "purple"),
        ("density > 1.5 / KLOC\n-> score >= 0.45 / 0.70", "purple"),
        ("regressions > 0\n-> score >= 0.45 / 0.75", "purple"),
        ("CRIT >=0.85 | HIGH >=0.60", "green"),
    ]),
    ("OperationsAgent (ops)", 7.75, "blue", [
        ("Base score = 0.05", "orange"),
        ("rollbacks_7d > 0\n-> score >= 0.75 / 0.90", "red"),
        ("pipeline_rate < 95%\n-> score >= 0.50 / 0.80", "purple"),
        ("infra_config_drift\n-> score >= 0.70", "purple"),
        ("err_burn>20% | lat>100ms\n-> score >= 0.75", "purple"),
        ("CRIT >=0.85 | HIGH >=0.60", "green"),
    ]),
]

for title, x0, _, steps in cols:
    cx = x0 + 1.10
    draw_container(ax, x0, 1.05, 2.20, 4.32, title, role="container", fontsize=9.0)
    draw_arrow(ax, (cx, 5.58), (cx, 5.37), mutation_scale=8)
    y = 4.66
    for idx, (txt, role) in enumerate(steps):
        h = 0.34 if idx in (0, 5) else 0.50
        if idx == 0:
            y = 4.68
        elif idx == 5:
            y = 1.18
        else:
            y = 4.68 - idx * 0.66
        draw_box(ax, x0 + 0.12, y, 1.96, h, txt, role=role, fontsize=8.3, rounding=0.07)
        if idx > 0:
            prev_y = 4.68 if idx == 1 else (4.68 - (idx - 1) * 0.66)
            draw_arrow(ax, (cx, prev_y), (cx, y + h), mutation_scale=8)
    ax.plot([cx, cx], [1.05, 0.82], color="#334155", lw=1.2, zorder=3)

# Join bar -> Output
ax.plot([1.35, 8.85], [0.82, 0.82], color="#1E293B", lw=2.0, zorder=4)
draw_arrow(ax, (5.10, 0.82), (5.10, 0.62))
draw_box(ax, 2.75, 0.16, 4.70, 0.46, "Emit 4x AgentResult (risk_score, risk_level, findings)", role="green", fontsize=9.4)
draw_circle_node(ax, 7.75, 0.39, r=0.07, end_node=True)
draw_arrow(ax, (7.45, 0.39), (7.66, 0.39), mutation_scale=8)

save_diagram(fig, "fig_4_3_domain_agents_flowchart")
