"""
Shared visual style and primitives for ReleaseShield B.Tech Major Project Report diagrams.
Enforces uniform typography, pastel color semantics, clean borders, zero shadows/gradients,
and crisp 300 DPI PNG (>= 2000 px wide) + editable SVG output.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path
from PIL import Image

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["axes.unicode_minus"] = False

COLORS = {
    "blue":      {"fill": "#E8F1FA", "edge": "#1E3A5F", "header": "#D0E2F5", "text": "#0F172A"},
    "orange":    {"fill": "#FEF3C7", "edge": "#78350F", "header": "#FDE68A", "text": "#0F172A"},
    "green":     {"fill": "#DCFCE7", "edge": "#14532D", "header": "#BBF7D0", "text": "#0F172A"},
    "purple":    {"fill": "#EDE9FE", "edge": "#4C1D95", "header": "#DDD6FE", "text": "#0F172A"},
    "red":       {"fill": "#FFE4E6", "edge": "#881337", "header": "#FECDD3", "text": "#0F172A"},
    "external":  {"fill": "#F8FAFC", "edge": "#475569", "header": "#E2E8F0", "text": "#1E293B"},
    "container": {"fill": "#F8FAFC", "edge": "#334155", "header": "#F1F5F9", "text": "#0F172A"},
    "neutral":   {"fill": "#FFFFFF", "edge": "#1E293B", "header": "#F1F5F9", "text": "#0F172A"},
}

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PNG_DIR = os.path.join(BASE_DIR, "png")
SVG_DIR = os.path.join(BASE_DIR, "svg")


def setup_canvas(width_in: float = 8.4, height_in: float = 5.6):
    """Create a white canvas in inch coordinates [0, width_in] x [0, height_in]."""
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor="#FFFFFF")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width_in)
    ax.set_ylim(0, height_in)
    ax.axis("off")
    ax.set_facecolor("#FFFFFF")
    return fig, ax


def draw_container(ax, x, y, w, h, title="", role="container", fontsize=11.5, title_align="center", lw=1.2, ls="--"):
    """Draw a dashed rounded container rectangle with a top label."""
    c = COLORS[role]
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0,rounding_size=0.14",
        facecolor=c["fill"], edgecolor=c["edge"],
        linewidth=lw, linestyle=ls, zorder=1
    )
    ax.add_patch(box)
    if title:
        tx = x + w / 2 if title_align == "center" else x + 0.18
        ha = "center" if title_align == "center" else "left"
        ax.text(
            tx, y + h - 0.16, title,
            ha=ha, va="top", fontsize=fontsize, fontweight="bold",
            color=c["text"], zorder=2
        )


def draw_box(
    ax, x, y, w, h, text, role="blue", subtext="",
    fontsize=11.0, sub_fontsize=9.8, dashed=False,
    lw=1.3, rounding=0.10, bold_main=True, align="center", zorder=3
):
    """Draw a rounded rectangle node with optional subtext."""
    c = COLORS[role]
    ls = "--" if (dashed or role == "external") else "-"
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={rounding}",
        facecolor=c["fill"], edgecolor=c["edge"],
        linewidth=lw, linestyle=ls, zorder=zorder
    )
    ax.add_patch(box)

    cx = x + w / 2 if align == "center" else x + 0.12
    ha = "center" if align == "center" else "left"
    if subtext:
        main_lines = text.count("\n") + 1
        sub_lines = subtext.count("\n") + 1
        total = main_lines + sub_lines
        offset = 0.06 + 0.04 * (sub_lines - main_lines)
        ax.text(
            cx, y + h * 0.56 + offset * 0.35, text,
            ha=ha, va="center", fontsize=fontsize,
            fontweight="bold" if bold_main else "normal",
            color=c["text"], linespacing=1.18, zorder=zorder + 1
        )
        ax.text(
            cx, y + h * 0.30 - offset * 0.25, subtext,
            ha=ha, va="center", fontsize=sub_fontsize,
            color="#334155", linespacing=1.15, zorder=zorder + 1
        )
    else:
        ax.text(
            cx, y + h / 2, text,
            ha=ha, va="center", fontsize=fontsize,
            fontweight="bold" if bold_main else "normal",
            color=c["text"], linespacing=1.20, zorder=zorder + 1
        )
    return (x, y, w, h)


def draw_cylinder(ax, x, y, w, h, text, role="green", fontsize=10.8, lw=1.3, dashed=False, zorder=3):
    """Draw a database cylinder shape."""
    c = COLORS[role]
    ls = "--" if (dashed or role == "external") else "-"
    ry = min(0.14, h * 0.18)
    # Body rectangle + bottom arc + top ellipse
    verts = [
        (x, y + ry),
        (x, y + h - ry),
        (x + w, y + h - ry),
        (x + w, y + ry),
    ]
    # Bottom arc
    bottom_arc = patches.Arc(
        (x + w / 2, y + ry), w, ry * 2, angle=0, theta1=180, theta2=360,
        edgecolor=c["edge"], linewidth=lw, linestyle=ls, zorder=zorder + 1
    )
    body = patches.Rectangle(
        (x, y + ry), w, h - 2 * ry,
        facecolor=c["fill"], edgecolor="none", zorder=zorder
    )
    bottom_fill = patches.Ellipse(
        (x + w / 2, y + ry), w, ry * 2,
        facecolor=c["fill"], edgecolor="none", zorder=zorder
    )
    ax.add_patch(bottom_fill)
    ax.add_patch(body)
    ax.add_patch(bottom_arc)
    ax.plot([x, x], [y + ry, y + h - ry], color=c["edge"], lw=lw, ls=ls, zorder=zorder + 1)
    ax.plot([x + w, x + w], [y + ry, y + h - ry], color=c["edge"], lw=lw, ls=ls, zorder=zorder + 1)

    top_ellipse = patches.Ellipse(
        (x + w / 2, y + h - ry), w, ry * 2,
        facecolor=c["header"], edgecolor=c["edge"],
        linewidth=lw, linestyle=ls, zorder=zorder + 1
    )
    ax.add_patch(top_ellipse)

    ax.text(
        x + w / 2, y + (h - ry) * 0.5, text,
        ha="center", va="center", fontsize=fontsize, fontweight="bold",
        color=c["text"], linespacing=1.18, zorder=zorder + 2
    )


def draw_diamond(ax, cx, cy, w, h, text, role="orange", fontsize=10.5, lw=1.3, zorder=3):
    """Draw a flowchart/activity decision diamond centered at (cx, cy)."""
    c = COLORS[role]
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    poly = patches.Polygon(pts, closed=True, facecolor=c["fill"], edgecolor=c["edge"], linewidth=lw, zorder=zorder)
    ax.add_patch(poly)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], linespacing=1.15, zorder=zorder + 1)


def draw_parallelogram(ax, x, y, w, h, text, role="blue", fontsize=10.5, skew=0.18, lw=1.3, zorder=3):
    """Draw an I/O parallelogram for flowcharts."""
    c = COLORS[role]
    pts = [(x + skew, y + h), (x + w, y + h), (x + w - skew, y), (x, y)]
    poly = patches.Polygon(pts, closed=True, facecolor=c["fill"], edgecolor=c["edge"], linewidth=lw, zorder=zorder)
    ax.add_patch(poly)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], linespacing=1.15, zorder=zorder + 1)


def draw_circle_node(ax, cx, cy, r=0.11, end_node=False, color="#1E293B", zorder=4):
    """Draw a start (solid dark circle) or end (bullseye) node."""
    if end_node:
        outer = patches.Circle((cx, cy), r * 1.25, facecolor="#FFFFFF", edgecolor=color, linewidth=1.4, zorder=zorder)
        inner = patches.Circle((cx, cy), r * 0.78, facecolor=color, edgecolor=color, linewidth=1.0, zorder=zorder + 1)
        ax.add_patch(outer)
        ax.add_patch(inner)
    else:
        c = patches.Circle((cx, cy), r, facecolor=color, edgecolor=color, linewidth=1.0, zorder=zorder)
        ax.add_patch(c)


def draw_actor(ax, cx, cy, label, fontsize=10.5, color="#1E293B", zorder=3):
    """Draw a standard UML stick-figure actor centered horizontally at cx, top of head near cy+0.38."""
    head = patches.Circle((cx, cy + 0.25), 0.10, facecolor="#FFFFFF", edgecolor=color, linewidth=1.4, zorder=zorder)
    ax.add_patch(head)
    # Body
    ax.plot([cx, cx], [cy + 0.15, cy - 0.12], color=color, lw=1.4, zorder=zorder)
    # Arms
    ax.plot([cx - 0.16, cx + 0.16], [cy + 0.06, cy + 0.06], color=color, lw=1.4, zorder=zorder)
    # Legs
    ax.plot([cx, cx - 0.13], [cy - 0.12, cy - 0.34], color=color, lw=1.4, zorder=zorder)
    ax.plot([cx, cx + 0.13], [cy - 0.12, cy - 0.34], color=color, lw=1.4, zorder=zorder)
    ax.text(cx, cy - 0.44, label, ha="center", va="top", fontsize=fontsize, fontweight="bold", color=color, linespacing=1.15, zorder=zorder)


def draw_usecase(ax, cx, cy, w, h, text, role="blue", dashed=False, fontsize=10.5, lw=1.2, zorder=3):
    """Draw a standard UML use-case ellipse."""
    c = COLORS[role]
    ls = "--" if dashed else "-"
    el = patches.Ellipse((cx, cy), w, h, facecolor=c["fill"], edgecolor=c["edge"], linewidth=lw, linestyle=ls, zorder=zorder)
    ax.add_patch(el)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], linespacing=1.15, zorder=zorder + 1)


def draw_uml_class(ax, x, y, w, title, attrs, methods=None, role="blue", header_h=0.34, line_h=0.19, fontsize=10.5, body_fs=9.3, stereotype="", zorder=3):
    """Draw a 2- or 3-compartment UML class/entity box with bottom-left at (x, y) and computed or explicit height."""
    c = COLORS[role]
    methods = methods or []
    attr_h = max(0.24, len(attrs) * line_h + 0.12)
    meth_h = (len(methods) * line_h + 0.12) if methods else 0.0
    if stereotype:
        header_h = max(header_h, 0.44)
    total_h = header_h + attr_h + meth_h

    # Full box background
    rect = patches.Rectangle((x, y), w, total_h, facecolor="#FFFFFF", edgecolor=c["edge"], linewidth=1.3, zorder=zorder)
    ax.add_patch(rect)
    # Header fill
    hdr = patches.Rectangle((x, y + total_h - header_h), w, header_h, facecolor=c["header"], edgecolor=c["edge"], linewidth=1.3, zorder=zorder + 1)
    ax.add_patch(hdr)

    if stereotype:
        ax.text(x + w / 2, y + total_h - 0.06, stereotype, ha="center", va="top", fontsize=body_fs - 0.6, color="#334155", zorder=zorder + 2)
        ax.text(x + w / 2, y + total_h - header_h + 0.06, title, ha="center", va="bottom", fontsize=fontsize, fontweight="bold", color=c["text"], zorder=zorder + 2)
    else:
        ax.text(x + w / 2, y + total_h - header_h / 2, title, ha="center", va="center", fontsize=fontsize, fontweight="bold", color=c["text"], zorder=zorder + 2)

    # Attributes
    cur_y = y + total_h - header_h - 0.08
    for a in attrs:
        ax.text(x + 0.08, cur_y, a, ha="left", va="top", fontsize=body_fs, color="#1E293B", zorder=zorder + 2)
        cur_y -= line_h

    # Divider + Methods if present
    if methods:
        div_y = y + meth_h
        ax.plot([x, x + w], [div_y, div_y], color=c["edge"], lw=1.0, zorder=zorder + 1)
        cur_y = div_y - 0.07
        for m in methods:
            ax.text(x + 0.08, cur_y, m, ha="left", va="top", fontsize=body_fs, color="#1E293B", zorder=zorder + 2)
            cur_y -= line_h

    return total_h


def draw_arrow(
    ax, p1, p2, label="", label_pos=0.5, label_offset=(0, 0),
    rad=0.0, dashed=False, color="#334155", lw=1.3, fontsize=9.8,
    arrowstyle="-|>", mutation_scale=13, zorder=4
):
    """Draw a crisp arrow from p1 to p2 with optional white-pill label."""
    ls = "--" if dashed else "-"
    conn = f"arc3,rad={rad}" if rad != 0 else "arc3,rad=0"
    arr = patches.FancyArrowPatch(
        p1, p2,
        connectionstyle=conn,
        arrowstyle=arrowstyle,
        mutation_scale=mutation_scale,
        linewidth=lw,
        linestyle=ls,
        color=color,
        zorder=zorder
    )
    ax.add_patch(arr)
    if label:
        mx = p1[0] + (p2[0] - p1[0]) * label_pos + label_offset[0]
        my = p1[1] + (p2[1] - p1[1]) * label_pos + label_offset[1]
        ax.text(
            mx, my, label,
            ha="center", va="center", fontsize=fontsize, color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="none", alpha=0.92),
            zorder=zorder + 2
        )


def draw_polyline_arrow(ax, pts, label="", label_xy=None, dashed=False, color="#334155", lw=1.3, fontsize=9.8, zorder=4):
    """Draw a multi-segment orthogonal/polyline path ending with an arrowhead."""
    ls = "--" if dashed else "-"
    if len(pts) >= 2:
        xs = [p[0] for p in pts[:-1]]
        ys = [p[1] for p in pts[:-1]]
        if len(pts) > 2:
            ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=zorder, solid_capstyle="round")
        draw_arrow(ax, pts[-2], pts[-1], label="", dashed=dashed, color=color, lw=lw, zorder=zorder)
    if label and label_xy:
        ax.text(
            label_xy[0], label_xy[1], label,
            ha="center", va="center", fontsize=fontsize, color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#FFFFFF", edgecolor="none", alpha=0.92),
            zorder=zorder + 2
        )


def save_diagram(fig, stem: str):
    """Save 300 DPI PNG (>= 2000 px wide) and vector SVG, then close figure."""
    os.makedirs(PNG_DIR, exist_ok=True)
    os.makedirs(SVG_DIR, exist_ok=True)
    png_path = os.path.join(PNG_DIR, f"{stem}.png")
    svg_path = os.path.join(SVG_DIR, f"{stem}.svg")
    fig.savefig(png_path, dpi=300, facecolor="#FFFFFF")
    fig.savefig(svg_path, format="svg", facecolor="#FFFFFF")
    plt.close(fig)
    with Image.open(png_path) as im:
        w, h = im.size
    print(f"Saved {stem}: PNG {w}x{h} px, SVG -> {svg_path}")
    assert w >= 2000, f"{stem} width {w} < 2000 px!"
