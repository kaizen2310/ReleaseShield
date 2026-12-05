"""Deterministic domain helper utilities used by the Git Agent workflow."""
from typing import List, Dict, Any

HIGH_RISK_PATH_KEYWORDS = (
    "auth", "security", "config", "docker", "migration", "payment", "core"
)


def count_high_risk_files(files: List[Dict[str, Any]]) -> int:
    """Counts modified files touching sensitive or infrastructure paths."""
    count = 0
    for f in files:
        filename = (f.get("filename") or "").lower()
        if any(keyword in filename for keyword in HIGH_RISK_PATH_KEYWORDS):
            count += 1
    return count


def build_git_recommendations(findings: List[Any]) -> List[str]:
    """Maps Git anomaly findings to concrete engineering recommendations."""
    recommendations: List[str] = []
    for f in findings:
        category = getattr(f, "category", None) or (f.get("category") if isinstance(f, dict) else None)
        if category == "CODE_CHURN":
            recommendations.append("Review high-churn files for potential bugs or technical debt.")
        elif category == "CHANGE_SCOPE":
            recommendations.append("Perform extended regression testing due to the large surface area of changes.")
        elif category == "COMMIT_ACTIVITY":
            recommendations.append("Ensure rapid commits are well-reviewed; check for potential 'rush-to-release' behavior.")

    if not recommendations:
        recommendations.append("No significant anomalies detected. Standard release procedures apply.")
    return recommendations
