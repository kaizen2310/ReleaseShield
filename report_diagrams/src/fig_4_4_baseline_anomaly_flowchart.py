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
draw_parallelogram(ax, 1.75, 6.92, 5.90, 0.50, "Input: current_metrics + historical_metrics (DB limit 10)", role="blue", fontsize=9.6)
draw_arrow(ax, (cx, 6.92), (cx, 6.66))

# Check historical count
draw_diamond(ax, cx, 6.26, 3.20, 0.72, "len(historical) == 0 ?", role="orange", fontsize=9.3)
draw_polyline_arrow(ax, [(3.10, 6.26), (1.75, 6.26), (1.75, 5.84)], label="Yes", label_xy=(2.30, 6.38), fontsize=8.8)
draw_polyline_arrow(ax, [(6.30, 6.26), (7.65, 6.26), (7.65, 5.84)], label="No", label_xy=(7.05, 6.38), fontsize=8.8)

draw_box(ax, 0.45, 5.16, 2.60, 0.68, "Zero-History Baseline", role="orange",
         subtext="mean=0, std=0, z=0\nratio = 1.0 or 999.0", fontsize=9.0, sub_fontsize=7.9)
draw_box(ax, 6.05, 5.16, 3.00, 0.68, "Compute Mean, Median & Ratio", role="green",
         subtext="ratio = current / mean\nstd_dev = stdev if N >= 3 else 0", fontsize=9.0, sub_fontsize=7.9)

draw_polyline_arrow(ax, [(1.75, 5.16), (1.75, 4.92), (cx, 4.92), (cx, 4.80)])
draw_polyline_arrow(ax, [(7.65, 5.16), (7.65, 4.92), (cx, 4.92)])

# RiskService Anomaly Check
draw_diamond(ax, cx, 4.40, 3.10, 0.72, "std_dev > 0\n(N >= 3 releases) ?", role="purple", fontsize=9.2)
draw_polyline_arrow(ax, [(3.15, 4.40), (1.90, 4.40), (1.90, 3.98)], label="Yes (Z-score)", label_xy=(2.35, 4.54), fontsize=8.6)
draw_polyline_arrow(ax, [(6.25, 4.40), (7.50, 4.40), (7.50, 3.98)], label="No (Ratio)", label_xy=(7.05, 4.54), fontsize=8.6)

draw_box(ax, 0.45, 3.04, 2.95, 0.94, "Z-Score Anomaly Rules", role="purple",
         subtext="z >= 3.0 -> HIGH (0.85)\n2.0 <= z < 3.0 -> MEDIUM (0.55)\nz < 1.0 & ratio < 1.2 -> Normal", fontsize=9.0, sub_fontsize=7.9)
draw_box(ax, 6.00, 3.04, 2.95, 0.94, "Ratio Fallback Rules", role="orange",
         subtext="ratio >= 2.0 -> HIGH (0.85)\n1.5 <= ratio < 2.0 -> MED (0.55)\nratio < 1.2 -> Normal", fontsize=9.0, sub_fontsize=7.9)

draw_polyline_arrow(ax, [(1.90, 3.04), (1.90, 2.78), (cx, 2.78), (cx, 2.66)])
draw_polyline_arrow(ax, [(7.50, 3.04), (7.50, 2.78), (cx, 2.78)])

# Weighted aggregation
draw_box(ax, 1.35, 1.94, 6.70, 0.72, "Weighted Category Risk Aggregation (RiskService.calculate_risk_score)", role="purple",
         subtext="0.25*CHURN + 0.20*SCOPE + 0.20*COMMIT + 0.15*PR + 0.10*CONTRIB + 0.10*DEP\nLevel: HIGH (>=0.60) | MEDIUM (>=0.30) | LOW (<0.30)", fontsize=9.1, sub_fontsize=7.9)
draw_arrow(ax, (cx, 1.94), (cx, 1.68))

# Confidence & Trend
draw_box(ax, 1.65, 1.02, 6.10, 0.66, "Compute Data Confidence & Historical Trend", role="green",
         subtext="Confidence: 0.1 (N=0), 0.4 (<3), 0.6 (<5), 0.8 (<10), 0.95 (>=10)\nTrend: INCREASING (diff > +0.1) | DECREASING (diff < -0.1) | STABLE", fontsize=9.0, sub_fontsize=7.9)
draw_arrow(ax, (cx, 1.02), (cx, 0.78))

# Output
draw_parallelogram(ax, 2.15, 0.26, 5.10, 0.52, "Output: RiskAssessment(score, level, confidence, trend, findings)", role="green", fontsize=9.2)
draw_arrow(ax, (cx, 0.26), (cx, 0.15), mutation_scale=8)
draw_circle_node(ax, cx, 0.08, r=0.07, end_node=True)

save_diagram(fig, "fig_4_4_baseline_anomaly_flowchart")
