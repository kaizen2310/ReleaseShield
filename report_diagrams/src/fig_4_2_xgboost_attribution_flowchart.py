from diagram_style import (
    setup_canvas, draw_box, draw_diamond, draw_parallelogram, draw_circle_node,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.4, 8.0)

cx = 4.70
# Start
draw_circle_node(ax, cx, 7.75, r=0.10, end_node=False)
draw_arrow(ax, (cx, 7.65), (cx, 7.42))

# Input
draw_parallelogram(ax, 2.00, 6.92, 5.40, 0.50, "Input: feature_dict (13 Telemetry Features)", role="blue", fontsize=9.8)
draw_arrow(ax, (cx, 6.92), (cx, 6.66))

# Decision: XGBoost available?
draw_diamond(ax, cx, 6.26, 3.60, 0.76, "HAS_XGBOOST and\n_model is not None ?", role="purple", fontsize=9.2)
draw_polyline_arrow(ax, [(2.90, 6.26), (1.95, 6.26), (1.95, 5.84)], label="Yes", label_xy=(2.35, 6.38), fontsize=8.8)
draw_polyline_arrow(ax, [(6.50, 6.26), (7.45, 6.26), (7.45, 5.84)], label="No / Fallback", label_xy=(7.05, 6.38), fontsize=8.8)

draw_box(ax, 0.45, 5.14, 3.00, 0.70, "XGBRegressor Inference", role="purple",
         subtext="Clamp pred [0.02, 0.99]\nLoad fitted feature_importances_", fontsize=9.2, sub_fontsize=8.0)
draw_box(ax, 5.95, 5.14, 3.00, 0.70, "Statistical Fallback Score", role="orange",
         subtext="_compute_statistical_score()\nUse DEFAULT_FEATURE_IMPORTANCES", fontsize=9.2, sub_fontsize=8.0)

draw_polyline_arrow(ax, [(1.95, 5.14), (1.95, 4.92), (cx, 4.92), (cx, 4.80)])
draw_polyline_arrow(ax, [(7.45, 5.14), (7.45, 4.92), (cx, 4.92)])

# Decision: open_blockers > 0?
draw_diamond(ax, cx, 4.40, 3.00, 0.72, "open_blockers > 0 ?", role="red", fontsize=9.4)
draw_arrow(ax, (6.20, 4.40), (6.95, 4.40), label="Yes", label_offset=(0, 0.14), fontsize=8.8)
draw_box(ax, 6.95, 4.10, 2.20, 0.60, "Apply Safety Floor\npred = max(pred, min(\n0.08 + 0.15*blk, 0.95))", role="red", fontsize=8.4)
draw_polyline_arrow(ax, [(8.05, 4.10), (8.05, 3.84), (cx, 3.84)])
draw_arrow(ax, (cx, 4.04), (cx, 3.66), label="No", label_offset=(-0.25, 0.04), fontsize=8.8)

# Feature Attribution Loop
draw_box(ax, 1.55, 2.94, 6.30, 0.72, "Compute Feature Deviations (Loop over 13 FEATURE_METADATA)", role="purple",
         subtext="dev = domain deviation vs BASELINES (pass_rate, cov_delta, PR merge, blockers, churn, rollbacks)\nraw_contribution = importance * dev", fontsize=9.3, sub_fontsize=8.0)
draw_arrow(ax, (cx, 2.94), (cx, 2.66))

# Normalize & Filter
draw_box(ax, 1.55, 1.94, 6.30, 0.72, "Normalize Contribution % & Filter Noise", role="orange",
         subtext="pct = round((contribution / total_contrib) * 100, 1)\nSkip if pct < 3.0 and val <= base;  Impact: HIGH (>=20%), MEDIUM (>=8%), LOW", fontsize=9.3, sub_fontsize=8.0)
draw_arrow(ax, (cx, 1.94), (cx, 1.66))

# Sort & Slice
draw_box(ax, 2.05, 1.06, 5.30, 0.60, "Sort Drivers Descending by contribution_pct -> Top 6", role="purple",
         subtext="Build RiskDriver objects with human-readable descriptions", fontsize=9.3, sub_fontsize=8.0)
draw_arrow(ax, (cx, 1.06), (cx, 0.80))

# Output
draw_parallelogram(ax, 2.25, 0.28, 4.90, 0.52, "Output: (round(pred_score, 2), drivers[:6])", role="green", fontsize=9.5)
draw_arrow(ax, (cx, 0.28), (cx, 0.16), mutation_scale=8)
draw_circle_node(ax, cx, 0.09, r=0.07, end_node=True)

save_diagram(fig, "fig_4_2_xgboost_attribution_flowchart")
