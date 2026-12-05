from diagram_style import (
    setup_canvas, draw_box, draw_diamond, draw_circle_node,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.2, 7.6)

cx = 4.60
# Start
draw_circle_node(ax, cx, 7.35, r=0.10, end_node=False)
draw_arrow(ax, (cx, 7.25), (cx, 7.02))

draw_box(ax, 2.40, 6.50, 4.40, 0.52, "1. Pick Repo/Tag Dropdown & Scenario Preset", role="blue",
         subtext="Repository, Release Tag, Type, Target Env, Preset", fontsize=9.8, sub_fontsize=8.1)
draw_arrow(ax, (cx, 6.50), (cx, 6.26))

draw_box(ax, 2.40, 5.76, 4.40, 0.50, "2. Submit POST /api/releases/analyze", role="orange",
         subtext="Validate owner/name & invoke LangGraph orchestrator", fontsize=9.8, sub_fontsize=8.1)
draw_arrow(ax, (cx, 5.76), (cx, 5.52))

# Step 3: Telemetry Fetch
draw_box(ax, 2.40, 5.00, 4.40, 0.52, "3. Gather Domain Telemetry via 4 Adapters", role="orange",
         subtext="GitAdapter (GitHub API / synthetic fallback) + Test, Defect, Ops", fontsize=9.6, sub_fontsize=8.0)
draw_arrow(ax, (cx, 5.00), (cx, 4.76))

# Step 4: Parallel conceptual evaluation bar (4 domain agents)
draw_box(ax, 0.55, 4.18, 1.90, 0.58, "CodeAgent", role="purple", subtext="Churn, PRs, core files", fontsize=9.4, sub_fontsize=7.9)
draw_box(ax, 2.65, 4.18, 1.85, 0.58, "TestAgent", role="purple", subtext="Pass rate, cov, flaky", fontsize=9.4, sub_fontsize=7.9)
draw_box(ax, 4.70, 4.18, 1.85, 0.58, "DefectAgent", role="purple", subtext="Blockers, density", fontsize=9.4, sub_fontsize=7.9)
draw_box(ax, 6.75, 4.18, 1.90, 0.58, "OperationsAgent", role="purple", subtext="Pipelines, rollbacks, drift", fontsize=9.4, sub_fontsize=7.9)

# Fork & join lines
ax.plot([1.50, 7.70], [4.86, 4.86], color="#1E293B", lw=2.2, zorder=4)
for x in [1.50, 3.57, 5.62, 7.70]:
    draw_arrow(ax, (x, 4.86), (x, 4.76), mutation_scale=9)
    ax.plot([x, x], [4.18, 4.02], color="#334155", lw=1.2, zorder=3)
ax.plot([1.50, 7.70], [4.02, 4.02], color="#1E293B", lw=2.2, zorder=4)
draw_arrow(ax, (cx, 4.02), (cx, 3.82))

# Step 5: Hybrid Engine & Recommendations
draw_box(ax, 2.15, 3.26, 4.90, 0.56, "4. Hybrid Risk Engine & Recommendation Engine", role="purple",
         subtext="XGBoost (13 features) + Weighted Rules + Hard Gates A/B/C + Actions", fontsize=9.6, sub_fontsize=8.0)
draw_arrow(ax, (cx, 3.26), (cx, 3.04))

# Step 6: Decision - Gemini API available?
draw_diamond(ax, cx, 2.68, 2.70, 0.72, "Gemini API\nAvailable?", role="red", fontsize=9.4)
draw_polyline_arrow(ax, [(3.25, 2.68), (1.70, 2.68), (1.70, 2.25)], label="Yes", label_xy=(2.35, 2.80), fontsize=8.8)
draw_polyline_arrow(ax, [(5.95, 2.68), (7.50, 2.68), (7.50, 2.25)], label="No / Fallback", label_xy=(6.85, 2.80), fontsize=8.8)

draw_box(ax, 0.45, 1.72, 2.50, 0.53, "5a. Gemini Explanation", role="purple", subtext="google-genai + Critic validation", fontsize=9.4, sub_fontsize=8.0)
draw_box(ax, 6.25, 1.72, 2.50, 0.53, "5b. Deterministic Template", role="orange", subtext="Structured Markdown fallback", fontsize=9.4, sub_fontsize=8.0)

draw_polyline_arrow(ax, [(1.70, 1.72), (1.70, 1.48), (cx, 1.48), (cx, 1.38)])
draw_polyline_arrow(ax, [(7.50, 1.72), (7.50, 1.48), (cx, 1.48)])

# Step 7: Render Dashboard & Checklist Review
draw_box(ax, 2.30, 0.88, 4.60, 0.50, "6. Render Dashboard & Toggle Readiness Actions", role="blue",
         subtext="Gatekeeper reviews risk drivers, findings & checklist", fontsize=9.5, sub_fontsize=8.0)
draw_arrow(ax, (cx, 0.88), (cx, 0.68))

# Step 8: Gatekeeper Decision
draw_diamond(ax, cx, 0.38, 2.60, 0.60, "Gatekeeper\nApproves?", role="red", fontsize=9.2)
draw_arrow(ax, (3.30, 0.38), (2.25, 0.38), label="Yes", label_offset=(0, 0.14), fontsize=8.6)
draw_arrow(ax, (5.90, 0.38), (6.95, 0.38), label="No / Reject", label_offset=(0, 0.14), fontsize=8.6)

draw_box(ax, 0.35, 0.15, 1.90, 0.46, "Deployment\nPermitted", role="green", fontsize=9.2)
draw_box(ax, 6.95, 0.15, 1.90, 0.46, "Release\nBlocked", role="red", fontsize=9.2)

draw_circle_node(ax, 0.15, 0.38, r=0.07, end_node=True)
draw_arrow(ax, (0.35, 0.38), (0.24, 0.38), mutation_scale=8)
draw_circle_node(ax, 9.05, 0.38, r=0.07, end_node=True)
draw_arrow(ax, (8.85, 0.38), (8.96, 0.38), mutation_scale=8)

save_diagram(fig, "fig_3_7_activity_diagram")
