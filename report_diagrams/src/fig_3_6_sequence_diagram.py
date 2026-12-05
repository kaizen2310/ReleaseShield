from diagram_style import (
    setup_canvas, draw_box, draw_arrow, draw_container, save_diagram
)

fig, ax = setup_canvas(10.8, 7.2)

# Lifelines (9 actors/components across x)
lifelines = [
    ("User /\nGatekeeper", 0.70, "blue"),
    ("RiskDashboard\n(React)", 1.90, "blue"),
    ("FastAPI\n(/releases)", 3.10, "orange"),
    ("LangGraph\nOrchestrator", 4.30, "purple"),
    ("4 Adapters\n(+GitHub)", 5.50, "orange"),
    ("4 Domain\nAgents", 6.70, "purple"),
    ("HybridEngine\n+ XGBoost", 7.90, "purple"),
    ("Gemini LLM\n(or fallback)", 9.05, "red"),
    ("DB / Memory\nStore", 10.10, "green"),
]

top_y = 6.48
bot_y = 0.20
for name, x, role in lifelines:
    draw_box(ax, x - 0.50, top_y, 1.00, 0.52, name, role=role, fontsize=8.6, rounding=0.07)
    ax.plot([x, x], [top_y, bot_y], color="#64748B", lw=1.0, ls="--", zorder=1)

def seq_msg(x1, x2, y, label, dashed=False, color="#1E293B", fs=8.3, xoff=0.0):
    draw_arrow(ax, (x1, y), (x2, y), label=label, label_offset=(xoff, 0.12),
               dashed=dashed, color=color, lw=1.15, fontsize=fs, mutation_scale=11)

# Phase 1: Analysis
draw_container(ax, 0.14, 2.25, 10.52, 4.02, "Phase 1: Multi-Agent Release Risk Assessment (POST /api/releases/analyze)", role="container", fontsize=9.6, title_align="left")

seq_msg(0.70, 1.90, 5.68, "1. Set repo, tag, preset & click Run", xoff=0.45)
seq_msg(1.90, 3.10, 5.34, "2. POST /api/releases/analyze (JSON)")
seq_msg(3.10, 4.30, 5.00, "3. ainvoke(request)")
seq_msg(4.30, 5.50, 4.66, "4. gather_adapter_data -> fetch_data()")
seq_msg(5.50, 4.30, 4.34, "5. git, test, defect, ops telemetry", dashed=True)
seq_msg(4.30, 6.70, 4.00, "6. run_domain_agents (Code, Test, Defect, Ops)")
seq_msg(6.70, 4.30, 3.68, "7. 4x AgentResult + findings", dashed=True)
seq_msg(4.30, 7.90, 3.34, "8. HybridRiskEngine.evaluate() + XGBoost")
seq_msg(7.90, 4.30, 3.02, "9. score, level, Hard Gate, RiskDrivers", dashed=True)
seq_msg(4.30, 9.05, 2.70, "10. generate_explanation (Gemini / fallback)")
seq_msg(4.30, 10.10, 2.40, "11. get_approval() -> status & deployment_blocked")

seq_msg(3.10, 1.90, 1.96, "12. UnifiedRiskReport JSON (+ action toggles)", dashed=True)
seq_msg(1.90, 0.70, 1.64, "13. Render Risk Score, Drivers & Checklist", dashed=True, xoff=0.50)

# Phase 2: Action Toggle & Human Gatekeeper
draw_container(ax, 0.14, 0.30, 10.52, 1.18, "Phase 2: Checklist Toggle & Mandatory Human Gatekeeper Sign-Off", role="container", fontsize=9.6, title_align="left")

seq_msg(0.70, 3.10, 0.98, "14. Toggle action -> POST /actions/toggle (in-memory store)")
seq_msg(0.70, 3.10, 0.66, "15. Submit Approve / Reject -> POST /approval")
seq_msg(3.10, 10.10, 0.42, "16. Persist ApprovalRecord (DB + memory fallback) -> deployment_blocked", color="#881337")

save_diagram(fig, "fig_3_6_sequence_diagram")
