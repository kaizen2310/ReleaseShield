from diagram_style import (
    setup_canvas, draw_box, draw_arrow, draw_polyline_arrow, save_diagram
)
import matplotlib.patches as patches

fig, ax = setup_canvas(10.2, 7.0)

def draw_datastore(ax, x, y, w, h, code, title, role="green", fontsize=9.2):
    """Draw a standard open-right DFD data store bar."""
    from diagram_style import COLORS
    c = COLORS[role]
    rect = patches.Rectangle((x, y), w, h, facecolor=c["fill"], edgecolor="none", zorder=2)
    ax.add_patch(rect)
    ax.plot([x, x + w], [y + h, y + h], color=c["edge"], lw=1.4, zorder=3)
    ax.plot([x, x + w], [y, y], color=c["edge"], lw=1.4, zorder=3)
    ax.plot([x, x], [y, y + h], color=c["edge"], lw=1.4, zorder=3)
    ax.plot([x + 0.45, x + 0.45], [y, y + h], color=c["edge"], lw=1.2, zorder=3)
    ax.text(x + 0.225, y + h / 2, code, ha="center", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], zorder=4)
    ax.text(x + 0.55, y + h / 2, title, ha="left", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], linespacing=1.15, zorder=4)

# External Entities (Left & Right)
draw_box(ax, 0.25, 5.65, 2.05, 0.72, "Developer /\nRelease Engineer", role="blue", fontsize=9.8, rounding=0.04)
draw_box(ax, 0.25, 0.45, 2.05, 0.75, "Release Manager /\nQA Lead (Gatekeeper)", role="red", fontsize=9.5, rounding=0.04)
draw_box(ax, 7.90, 5.65, 2.05, 0.72, "GitHub REST API", role="external", fontsize=9.8, rounding=0.04)
draw_box(ax, 7.90, 2.95, 2.05, 0.72, "Google Gemini API", role="external", fontsize=9.8, rounding=0.04)

# Processes (rounded DFD process boxes)
draw_box(ax, 3.60, 5.55, 2.85, 0.85, "1.0 Telemetry Ingestion\n& Adapter Routing", role="orange",
         subtext="Git, Test, Defect, Ops + /versions", fontsize=9.8, sub_fontsize=8.0, rounding=0.18)

draw_box(ax, 3.60, 4.18, 2.85, 0.82, "2.0 Domain Agent\nEvaluation", role="purple",
         subtext="Code, Test, Defect, Operations Agents", fontsize=9.8, sub_fontsize=8.0, rounding=0.18)

draw_box(ax, 3.60, 2.82, 2.85, 0.85, "3.0 Hybrid Risk Scoring\n& Driver Attribution", role="purple",
         subtext="XGBoost + Det. Rules + Hard Gates", fontsize=9.8, sub_fontsize=8.0, rounding=0.18)

draw_box(ax, 3.60, 1.50, 2.85, 0.82, "4.0 Recommendation &\nExplanation Synthesis", role="purple",
         subtext="Recommendations + Gemini + Critic", fontsize=9.8, sub_fontsize=8.0, rounding=0.18)

draw_box(ax, 3.60, 0.22, 2.85, 0.82, "5.0 Gatekeeper Approval\n& Action Checklist", role="red",
         subtext="ApprovalService (approvals + actions)", fontsize=9.8, sub_fontsize=8.0, rounding=0.18)

# Data Stores
draw_datastore(ax, 7.35, 4.35, 2.60, 0.62, "D1", "GitHub JSON Cache\n(data/raw/github/)", role="green", fontsize=8.8)
draw_datastore(ax, 7.35, 0.30, 2.60, 0.68, "D2", "PostgreSQL / SQLite\n(assessments, approvals)", role="green", fontsize=8.6)
draw_datastore(ax, 0.25, 2.25, 2.35, 0.68, "D3", "In-Memory Stores\n(Approvals & Toggles)", role="green", fontsize=8.6)

# Data Flows
draw_arrow(ax, (2.30, 6.02), (3.60, 6.02), label="Repo, Tag, Scenario", label_offset=(0, 0.16), fontsize=8.4)
draw_arrow(ax, (6.45, 6.14), (7.90, 6.14), label="REST Query", label_offset=(0, 0.16), fontsize=8.3)
draw_arrow(ax, (7.90, 5.82), (6.45, 5.82), label="Commits/PRs JSON", label_offset=(0, -0.22), fontsize=8.3)

# 1.0 <-> D1
draw_polyline_arrow(ax, [(6.45, 5.62), (7.05, 5.62), (7.05, 4.66), (7.35, 4.66)],
                    label="Read/Write\nCache", label_xy=(6.95, 5.10), fontsize=8.0)

# Process chain 1 -> 2 -> 3 -> 4 -> 5
draw_arrow(ax, (5.02, 5.55), (5.02, 5.00), label="Normalized Domain Metrics", label_offset=(0.95, 0.0), fontsize=8.2)
draw_arrow(ax, (5.02, 4.18), (5.02, 3.67), label="4x AgentResult + Findings", label_offset=(0.95, 0.0), fontsize=8.2)
draw_arrow(ax, (5.02, 2.82), (5.02, 2.32), label="Score, Breakdown, Drivers", label_offset=(0.95, 0.0), fontsize=8.2)
draw_arrow(ax, (5.02, 1.50), (5.02, 1.04), label="Checklist + Report", label_offset=(0.78, 0.0), fontsize=8.2)

# 4.0 <-> Gemini
draw_polyline_arrow(ax, [(6.45, 2.02), (7.20, 2.02), (7.20, 3.45), (7.90, 3.45)],
                    label="Evidence", label_xy=(7.15, 2.75), fontsize=8.1)
draw_polyline_arrow(ax, [(7.90, 3.12), (7.45, 3.12), (7.45, 1.78), (6.45, 1.78)],
                    label="Narrative", label_xy=(7.45, 2.40), fontsize=8.1)

# 5.0 <-> D2
draw_arrow(ax, (6.45, 0.64), (7.35, 0.64), label="ORM R/W", label_offset=(0, 0.16), fontsize=8.2)

# 5.0 <-> D3 routed cleanly ABOVE Gatekeeper <-> 5.0 arrows (no label intersections)
draw_polyline_arrow(ax, [(3.90, 1.04), (3.90, 1.32), (1.42, 1.32), (1.42, 2.25)],
                    label="Fallback State", label_xy=(2.20, 1.48), fontsize=8.1)

# 5.0 <-> Gatekeeper (well spaced vertically, labels above/below shafts)
draw_arrow(ax, (2.30, 0.94), (3.60, 0.94), label="Sign-off Decision", label_offset=(0, 0.16), fontsize=8.2)
draw_arrow(ax, (3.60, 0.62), (2.30, 0.62), label="Report & Gate Status", label_offset=(0, -0.20), fontsize=8.2)

# Developer <-> 4.0 (Toggle & View Report) via left margin
draw_polyline_arrow(ax, [(1.25, 5.65), (1.25, 3.45), (3.30, 3.45), (3.30, 1.90), (3.60, 1.90)],
                    label="Report View / Toggle", label_xy=(2.20, 3.60), fontsize=8.1)

save_diagram(fig, "fig_3_9_dfd_level_1")
