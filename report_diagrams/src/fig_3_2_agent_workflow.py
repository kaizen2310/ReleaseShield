from diagram_style import (
    setup_canvas, draw_container, draw_box, draw_circle_node,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.6, 7.2)

# Left Panel: Primary Multi-Agent Workflow (multi_agent_orchestrator.py)
draw_container(ax, 0.25, 0.25, 4.30, 6.70, "Primary Multi-Agent Orchestrator\n(multi_agent_orchestrator.py — MultiAgentState)", role="container", fontsize=10.3)

draw_circle_node(ax, 2.40, 6.18, r=0.10, end_node=False)
nodes_left = [
    ("gather_adapter_data", "Git, Test, Defect, Ops Adapters", "orange", 5.25),
    ("run_domain_agents", "Code, Test, Defect, Ops Agents", "purple", 4.35),
    ("run_hybrid_risk_engine", "XGBoost + Rules + Hard Gates + Trend", "purple", 3.45),
    ("generate_recommendations", "RecommendationEngine + Checklist", "orange", 2.55),
    ("generate_explanation", "Gemini + Critic Check (or Fallback)", "purple", 1.65),
    ("finalize_unified_report", "Persist DB + Attach Approval", "green", 0.75),
]
draw_arrow(ax, (2.40, 6.08), (2.40, 5.83))
for i, (title, sub, role, y) in enumerate(nodes_left):
    draw_box(ax, 0.65, y, 3.50, 0.58, title, role=role, subtext=sub, fontsize=9.8, sub_fontsize=8.2)
    if i < len(nodes_left) - 1:
        draw_arrow(ax, (2.40, y), (2.40, nodes_left[i + 1][3] + 0.58))

draw_arrow(ax, (2.40, 0.75), (2.40, 0.50), label="END", label_offset=(0.30, -0.02), fontsize=8.5)
draw_circle_node(ax, 2.40, 0.38, r=0.09, end_node=True)


# Right Panel: Historical Git-Agent Workflow (git_agent/workflow.py)
draw_container(ax, 4.80, 0.25, 4.55, 6.70, "Historical Git-Agent Workflow (CLI-only)\n(git_agent/workflow.py — GitAgentState)", role="container", fontsize=10.3)

draw_circle_node(ax, 6.85, 6.18, r=0.10, end_node=False)
git_nodes = [
    ("validate_input", "orange", 5.62),
    ("fetch_release", "orange", 5.10),
    ("collect_git_data", "orange", 4.58),
    ("calculate_features", "orange", 4.06),
    ("load_historical_baseline", "green", 3.54),
    ("analyze_anomalies", "purple", 3.02),
    ("calculate_risk", "purple", 2.50),
    ("generate_recommendations", "orange", 1.98),
    ("generate_llm_explanation", "purple", 1.42),
    ("evidence_critic", "red", 0.86),
    ("finalize_report", "green", 0.34),
]

draw_arrow(ax, (6.85, 6.08), (6.85, 5.96))
for i, (name, role, y) in enumerate(git_nodes):
    h = 0.34
    draw_box(ax, 5.45, y, 2.80, h, name, role=role, fontsize=9.1, rounding=0.07)
    if i < len(git_nodes) - 1:
        draw_arrow(ax, (6.85, y), (6.85, git_nodes[i + 1][2] + h), mutation_scale=10)

# Error bypass spine (should_continue -> finalize_report)
for name, role, y in git_nodes[:-2]:
    ymid = y + 0.17
    ax.plot([8.25, 8.80], [ymid, ymid], color="#881337", lw=0.9, ls="--", zorder=3)
ax.plot([8.80, 8.80], [5.79, 0.51], color="#881337", lw=1.0, ls="--", zorder=3)
draw_arrow(ax, (8.80, 0.51), (8.25, 0.51), dashed=True, color="#881337", lw=1.1,
           label="error", label_offset=(0.28, 0.25), fontsize=8.3)
ax.text(9.02, 3.40, "should_continue:\nif error ->\nfinalize_report", ha="center", va="center",
        fontsize=8.0, color="#881337", rotation=90)

# Critic retry loop: evidence_critic -> generate_llm_explanation (retries < 2)
draw_polyline_arrow(ax, [(5.45, 1.03), (5.16, 1.03), (5.16, 1.59), (5.45, 1.59)],
                    label="retries < 2", label_xy=(5.16, 1.31), color="#881337", lw=1.1, fontsize=7.9)

# End circle comfortably inside the right panel border (x=4.80)
draw_arrow(ax, (5.45, 0.51), (5.16, 0.51), mutation_scale=9)
draw_circle_node(ax, 5.04, 0.51, r=0.07, end_node=True)

save_diagram(fig, "fig_3_2_agent_workflow")
