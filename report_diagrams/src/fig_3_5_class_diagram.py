from diagram_style import (
    setup_canvas, draw_uml_class, draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(10.2, 8.2)

# Top Left: ReleaseAnalysisRequest
draw_uml_class(
    ax, 0.30, 5.70, 2.70,
    "ReleaseAnalysisRequest",
    [
        "+ repository: str",
        "+ release: str",
        "+ historical_window: int = 10",
        "+ release_type: ReleaseType",
        "+ target_environment: str",
        "+ scenario: str",
        "+ custom_test_metrics: dict?",
        "+ custom_defect_metrics: dict?",
        "+ custom_operations_metrics: dict?",
    ],
    role="blue", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Top Center: UnifiedRiskReport (central composite)
draw_uml_class(
    ax, 3.55, 4.42, 3.20,
    "UnifiedRiskReport",
    [
        "+ repository: str",
        "+ release: str",
        "+ release_type: ReleaseType",
        "+ target_environment: str",
        "+ scenario: str",
        "+ risk_score: float",
        "+ risk_level: Severity",
        "+ confidence: float",
        "+ trend: RiskTrend",
        "+ summary: str",
        "+ hybrid_engine: HybridEngineBreakdown",
        "+ risk_drivers: List[RiskDriver]",
        "+ code_agent / test_agent: AgentResult",
        "+ defect_agent / operations_agent: AgentResult",
        "+ recommendations: List[str]",
        "+ required_actions: List[RequiredAction]",
        "+ explanation: str",
        "+ approval: HumanApprovalDetails",
    ],
    role="orange", line_h=0.168, body_fs=8.3, fontsize=10.0
)

# Top Right: HumanApprovalDetails
draw_uml_class(
    ax, 7.25, 6.00, 2.65,
    "HumanApprovalDetails",
    [
        "+ status: ApprovalStatus",
        "+ approver_name: str?",
        "+ approver_role: str?",
        "+ notes: str?",
        "+ timestamp: str?",
        "+ deployment_blocked: bool",
    ],
    role="red", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Middle Right: RequiredAction
draw_uml_class(
    ax, 7.25, 3.70, 2.65,
    "RequiredAction",
    [
        "+ id: str",
        "+ title: str",
        "+ description: str",
        "+ priority: ActionPriority",
        "+ category: str",
        "+ owner_role: str",
        "+ status: ActionStatus",
        "+ waiver_reason: str?",
    ],
    role="orange", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Middle Left: HybridEngineBreakdown
draw_uml_class(
    ax, 0.30, 2.95, 2.70,
    "HybridEngineBreakdown",
    [
        "+ xgboost_risk_score: float",
        "+ deterministic_rule_score: float",
        "+ blended_risk_score: float",
        "+ hard_gate_triggered: bool",
        "+ hard_gate_reason: str?",
        "+ model_version: str",
    ],
    role="purple", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Bottom Left: RiskDriver
draw_uml_class(
    ax, 0.30, 0.30, 2.70,
    "RiskDriver",
    [
        "+ feature_name: str",
        "+ display_name: str",
        "+ importance_score: float",
        "+ current_value: Any",
        "+ baseline_value: Any",
        "+ contribution_pct: float",
        "+ impact_level: str",
        "+ description: str",
    ],
    role="purple", line_h=0.175, body_fs=8.4, fontsize=9.8
)

# Middle-Bottom Center: AgentResult
draw_uml_class(
    ax, 3.65, 2.15, 2.85,
    "AgentResult",
    [
        "+ agent_name: str",
        "+ risk_score: float",
        "+ risk_level: Severity",
        "+ confidence: float",
        "+ summary: str",
        "+ metrics: Dict[str, Any]",
        "+ findings: List[RiskFinding]",
    ],
    role="purple", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Middle-Bottom Right: RiskFinding
draw_uml_class(
    ax, 7.25, 1.90, 2.65,
    "RiskFinding",
    [
        "+ category: str",
        "+ severity: Severity",
        "+ score: float",
        "+ message: str",
        "+ evidence: Dict[str, Any]",
    ],
    role="red", line_h=0.18, body_fs=8.5, fontsize=9.8
)

# Enums Legend Box at bottom right
draw_uml_class(
    ax, 3.65, 0.30, 6.25,
    "Core Enumerations (schemas/unified_risk.py)",
    [
        "Severity: LOW | MEDIUM | HIGH | CRITICAL",
        "RiskTrend: INCREASING | DECREASING | STABLE | UNKNOWN",
        "ReleaseType: MAJOR | MINOR | PATCH | HOTFIX",
        "ApprovalStatus: PENDING_APPROVAL | APPROVED | REJECTED | CHANGES_REQUESTED",
        "ActionPriority: BLOCKER | HIGH | MEDIUM | LOW   |   ActionStatus: PENDING | COMPLETED | WAIVED",
    ],
    role="green", line_h=0.18, body_fs=8.1, fontsize=9.4, stereotype="<<enumeration>>"
)

# Relationships
draw_arrow(ax, (3.00, 6.65), (3.55, 6.65), dashed=True, label="produces", label_offset=(0, 0.16), fontsize=8.4)
draw_arrow(ax, (6.75, 6.75), (7.25, 6.75), label="1", label_offset=(0, 0.15), fontsize=8.5)
draw_polyline_arrow(ax, [(6.75, 5.20), (7.00, 5.20), (7.00, 4.60), (7.25, 4.60)],
                    label="0..*", label_xy=(7.00, 4.92), fontsize=8.5)

draw_polyline_arrow(ax, [(3.55, 5.05), (3.28, 5.05), (3.28, 3.70), (3.00, 3.70)],
                    label="1", label_xy=(3.28, 4.35), fontsize=8.5)
draw_polyline_arrow(ax, [(3.55, 4.70), (3.28, 4.70), (3.28, 1.20), (3.00, 1.20)],
                    label="0..6", label_xy=(3.28, 2.30), fontsize=8.5)

draw_arrow(ax, (5.10, 4.42), (5.10, 3.87), label="4 (agents)", label_offset=(0.48, 0.0), fontsize=8.5)
draw_polyline_arrow(ax, [(6.50, 2.85), (6.88, 2.85), (6.88, 2.55), (7.25, 2.55)],
                    label="0..*", label_xy=(6.88, 2.70), fontsize=8.5)

save_diagram(fig, "fig_3_5_class_diagram")
