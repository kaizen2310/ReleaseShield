from diagram_style import (
    setup_canvas, draw_container, draw_actor, draw_usecase,
    draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(9.4, 6.4)

# System Boundary
draw_container(ax, 2.25, 0.28, 4.90, 5.82, "ReleaseShield System", role="container", fontsize=11.5)

# Primary Actors (Left)
draw_actor(ax, 1.00, 4.55, "Developer /\nRelease Engineer", fontsize=10.0)
draw_actor(ax, 1.00, 1.80, "Release Manager /\nQA Lead\n(Gatekeeper)", fontsize=10.0)

# External System Actors (Right)
draw_actor(ax, 8.35, 4.55, "<<system>>\nGitHub REST API", fontsize=9.8)
draw_actor(ax, 8.35, 2.20, "<<system>>\nGoogle Gemini API", fontsize=9.8)

# Use Cases inside boundary (vertically well-spaced)
ucs = [
    ("uc1", 4.70, 5.28, 2.75, 0.58, "Pick Repo / Tag Dropdown &\nSelect Scenario Preset", "blue"),
    ("uc2", 4.70, 4.30, 2.80, 0.62, "Run Multi-Agent\nRisk Assessment", "orange"),
    ("uc3", 4.70, 3.30, 2.75, 0.60, "Inspect Risk Drivers,\nAgents & Explanation", "purple"),
    ("uc4", 4.70, 2.35, 2.70, 0.58, "Toggle Required Action\nChecklist Status", "orange"),
    ("uc5", 4.70, 1.42, 2.80, 0.60, "Submit Gatekeeper\nApprove / Reject Decision", "red"),
    ("uc6", 4.70, 0.64, 2.70, 0.50, "Collect & Evaluate\nHistorical Releases (CLI)", "green"),
]

coords = {}
for uid, cx, cy, w, h, txt, role in ucs:
    draw_usecase(ax, cx, cy, w, h, txt, role=role, fontsize=9.5)
    coords[uid] = (cx, cy, w, h)

# Developer associations (routed cleanly without crossing actor text)
for uid in ["uc1", "uc2", "uc3", "uc4"]:
    cx, cy, w, h = coords[uid]
    draw_arrow(ax, (1.28, 4.55), (cx - w / 2, cy), arrowstyle="-", lw=1.15)
# Developer -> CLI use case via left-outside channel avoiding Gatekeeper actor
ax.plot([0.65, 0.28, 0.28, 3.35], [4.35, 4.35, 0.64, 0.64], color="#334155", lw=1.15, zorder=3)

# Gatekeeper associations
draw_arrow(ax, (1.28, 2.00), (coords["uc3"][0] - coords["uc3"][2] / 2, coords["uc3"][1] - 0.08), arrowstyle="-", lw=1.15)
draw_arrow(ax, (1.28, 1.75), (coords["uc5"][0] - coords["uc5"][2] / 2, coords["uc5"][1]), arrowstyle="-", lw=1.15)

# External Systems (straight clean connections that do not cross actor labels)
draw_arrow(ax, (6.10, 4.35), (8.05, 4.60), arrowstyle="-", lw=1.15)
draw_arrow(ax, (6.10, 4.20), (8.05, 2.35), arrowstyle="-", lw=1.15)
# GitHub API -> Historical CLI routed along right margin x=9.15
ax.plot([8.65, 9.15, 9.15, 6.05], [4.55, 4.55, 0.64, 0.64], color="#334155", lw=1.1, zorder=3)

# <<include>> / <<extend>>
draw_arrow(ax, (4.70, 4.99), (4.70, 4.61), dashed=True, label="<<extend>>", label_offset=(0.55, 0.0), fontsize=8.3)
draw_arrow(ax, (4.70, 3.99), (4.70, 3.60), dashed=True, label="<<include>>", label_offset=(0.55, 0.0), fontsize=8.3)

save_diagram(fig, "fig_3_3_use_case")
