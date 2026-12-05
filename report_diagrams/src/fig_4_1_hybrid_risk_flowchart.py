from diagram_style import (
    setup_canvas, draw_box, draw_diamond, draw_parallelogram, draw_circle_node,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.4, 8.2)

cx = 4.20
# Start
draw_circle_node(ax, cx, 7.95, r=0.10, end_node=False)
draw_arrow(ax, (cx, 7.85), (cx, 7.64))

# Input
draw_parallelogram(ax, 1.65, 7.12, 5.10, 0.52, "Input: 4 AgentResults + previous_scores", role="blue", fontsize=9.8)
draw_arrow(ax, (cx, 7.12), (cx, 6.88))

# Step 1: Deterministic score
draw_box(ax, 1.30, 6.26, 5.80, 0.62, "1. Compute Weighted Deterministic Score (det_score)", role="orange",
         subtext="0.25*Code + 0.25*Test + 0.30*Defect + 0.20*Ops  (clamped [0.05, 1.00])", fontsize=9.6, sub_fontsize=8.2)
draw_arrow(ax, (cx, 6.26), (cx, 6.02))

# Step 2: Feature extraction + XGBoost
draw_box(ax, 1.30, 5.40, 5.80, 0.62, "2. Extract 13 Features & Invoke XGBoostRiskModel", role="purple",
         subtext="model.predict(features) -> (xgb_score, risk_drivers[:6])", fontsize=9.6, sub_fontsize=8.2)
draw_arrow(ax, (cx, 5.40), (cx, 5.16))

# Step 3: Blend
draw_box(ax, 1.85, 4.62, 4.70, 0.54, "3. Blend Scores: blended = 0.50 * xgb + 0.50 * det", role="purple", fontsize=9.6)
draw_arrow(ax, (cx, 4.62), (cx, 4.38))

# Hard Gate A
draw_diamond(ax, cx, 4.00, 3.10, 0.72, "Gate A:\nopen_blockers > 0 ?", role="red", fontsize=9.2)
draw_arrow(ax, (5.75, 4.00), (6.65, 4.00), label="Yes", label_offset=(0, 0.14), fontsize=8.8)
draw_box(ax, 6.65, 3.70, 2.45, 0.60, "hard_gate = True\nblended = max(blended, 0.90)", role="red", fontsize=8.8)

draw_arrow(ax, (cx, 3.64), (cx, 3.38), label="No", label_offset=(-0.25, 0), fontsize=8.8)

# Hard Gate B
draw_diamond(ax, cx, 3.00, 3.10, 0.72, "Gate B:\npass_rate_pct < 92% ?", role="red", fontsize=9.2)
draw_arrow(ax, (5.75, 3.00), (6.65, 3.00), label="Yes", label_offset=(0, 0.14), fontsize=8.8)
draw_box(ax, 6.65, 2.70, 2.45, 0.60, "hard_gate = True\nblended = max(blended, 0.80)", role="red", fontsize=8.8)

draw_arrow(ax, (cx, 2.64), (cx, 2.38), label="No", label_offset=(-0.25, 0), fontsize=8.8)

# Hard Gate C
draw_diamond(ax, cx, 2.00, 3.10, 0.72, "Gate C:\nstaging_rollbacks >= 2 ?", role="red", fontsize=9.2)
draw_arrow(ax, (5.75, 2.00), (6.65, 2.00), label="Yes", label_offset=(0, 0.14), fontsize=8.8)
draw_box(ax, 6.65, 1.70, 2.45, 0.60, "hard_gate = True\nblended = max(blended, 0.85)", role="red", fontsize=8.8)

# Join line from Gate A/B/C boxes to Step 4
ax.plot([9.10, 9.25, 9.25], [4.00, 4.00, 1.28], color="#334155", lw=1.2, zorder=3)
ax.plot([9.10, 9.25], [3.00, 3.00], color="#334155", lw=1.2, zorder=3)
ax.plot([9.10, 9.25], [2.00, 2.00], color="#334155", lw=1.2, zorder=3)
draw_arrow(ax, (9.25, 1.28), (6.80, 1.28))

draw_arrow(ax, (cx, 1.64), (cx, 1.52), label="No", label_offset=(-0.25, 0.02), fontsize=8.8)

# Step 4: Clamp & Severity + Trend
draw_box(ax, 1.60, 0.96, 5.20, 0.56, "4. Clamp final_score = round(clamp(blended, 0.02, 0.99), 2)", role="orange",
         subtext="Severity: >=0.80 CRITICAL | >=0.60 HIGH | >=0.30 MEDIUM | else LOW  + Trend", fontsize=9.2, sub_fontsize=8.0)
draw_arrow(ax, (cx, 0.96), (cx, 0.74))

# Output
draw_parallelogram(ax, 1.75, 0.24, 4.90, 0.50, "Output: (final_score, level, breakdown, drivers, trend)", role="green", fontsize=9.3)
draw_arrow(ax, (cx, 0.24), (cx, 0.14), mutation_scale=8)
draw_circle_node(ax, cx, 0.08, r=0.07, end_node=True)

save_diagram(fig, "fig_4_1_hybrid_risk_flowchart")
