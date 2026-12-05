from diagram_style import (
    setup_canvas, draw_box, draw_arrow, save_diagram
)
import matplotlib.patches as patches

fig, ax = setup_canvas(9.4, 5.6)

# Central Process 0
c = patches.Circle((4.70, 2.80), 1.05, facecolor="#EDE9FE", edgecolor="#4C1D95", linewidth=1.6, zorder=3)
ax.add_patch(c)
ax.text(4.70, 2.80, "0\n\nReleaseShield\nMulti-Agent\nRisk Advisor", ha="center", va="center",
        fontsize=11.0, fontweight="bold", color="#0F172A", linespacing=1.18, zorder=4)

# External Entities (Left & Right)
draw_box(ax, 0.30, 3.75, 2.20, 0.85, "Developer /\nRelease Engineer", role="blue", fontsize=10.2, rounding=0.04)
draw_box(ax, 0.30, 0.95, 2.20, 0.85, "Release Manager /\nQA Lead (Gatekeeper)", role="red", fontsize=10.0, rounding=0.04)
draw_box(ax, 6.90, 3.75, 2.20, 0.85, "GitHub REST API", role="external", fontsize=10.2, rounding=0.04)
draw_box(ax, 6.90, 0.95, 2.20, 0.85, "Google Gemini API", role="external", fontsize=10.2, rounding=0.04)

# Flows: Developer <-> System (non-crossing parallel arrows)
draw_arrow(ax, (2.50, 4.25), (3.85, 3.45), label="Release Config, Preset,\nAction Toggle", label_offset=(-0.05, 0.36), fontsize=8.8)
draw_arrow(ax, (3.68, 3.05), (2.50, 3.85), label="Risk Report, Drivers,\nAction Checklist", label_offset=(0.05, -0.38), fontsize=8.8)

# Flows: Gatekeeper <-> System (non-crossing parallel arrows)
draw_arrow(ax, (3.72, 2.40), (2.50, 1.62), label="Advisory Report &\nGate Status", label_offset=(-0.15, 0.36), fontsize=8.8)
draw_arrow(ax, (2.50, 1.20), (3.92, 2.02), label="Approve / Reject Decision\n& Audit Notes", label_offset=(0.22, -0.38), fontsize=8.8)

# Flows: System <-> GitHub API (non-crossing)
draw_arrow(ax, (5.55, 3.45), (6.90, 4.25), label="Repo, Tag & PR Query", label_offset=(-0.15, 0.32), fontsize=8.8)
draw_arrow(ax, (6.90, 3.85), (5.72, 3.05), label="Releases, Commits,\nFiles & PRs JSON", label_offset=(0.15, -0.36), fontsize=8.8)

# Flows: System <-> Gemini API (non-crossing)
draw_arrow(ax, (5.68, 2.40), (6.90, 1.62), label="Structured Risk Evidence", label_offset=(0.22, 0.30), fontsize=8.8)
draw_arrow(ax, (6.90, 1.20), (5.48, 2.02), label="Markdown Explanation\n(or Critic JSON)", label_offset=(-0.18, -0.38), fontsize=8.8)

save_diagram(fig, "fig_3_8_dfd_level_0")
