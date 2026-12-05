"""Prompt templates for the ReleaseShield Git Agent and Evidence Critic."""
import json
from typing import Dict, Any, List

EXPLANATION_SYSTEM_PROMPT = """You are a software release risk analyst.
Explain only the structured evidence provided to you.
Do not invent metrics or facts.
Do not modify the supplied numerical risk score.
Do not introduce external assumptions.
Clearly distinguish observed evidence from recommendations.
Format your response nicely in markdown."""

CRITIC_SYSTEM_PROMPT = """You are an Evidence Critic for a software risk analysis system.
Your job is to read an LLM-generated explanation and compare it against the HARD EVIDENCE.
You must FAIL the validation (valid=False) if the explanation:
1. Hallucinates a number, metric, or PR that is not in the evidence.
2. Contradicts the deterministic risk score.
3. Suggests code changes or bug fixes when the evidence does not support it.

If it passes, set valid=True and feedback=""."""


def build_explanation_prompt(evidence: Dict[str, Any]) -> str:
    """Formats deterministic findings and metrics into a grounded prompt."""
    critic_section = ""
    if evidence.get("critic_feedback"):
        critic_section = (
            f"\nPrevious Critic Feedback (address these issues strictly):\n"
            f"{evidence['critic_feedback']}\n"
        )

    return f"""
Please explain the following risk assessment evidence for release {evidence.get('release')} of {evidence.get('repository')}.

Risk Score: {evidence.get('risk_score')}
Risk Level: {evidence.get('risk_level')}
Trend: {evidence.get('trend')}
Data Confidence: {evidence.get('confidence')}

Findings:
{json.dumps(evidence.get('findings', []), indent=2)}

Recommendations:
{json.dumps(evidence.get('recommendations', []), indent=2)}
{critic_section}"""


def build_critic_prompt(explanation: str, findings: List[Dict[str, Any]], risk_score: float) -> str:
    """Formats hard evidence alongside a generated explanation for validation."""
    return f"""
HARD EVIDENCE:
Risk Score: {risk_score}
Findings:
{json.dumps(findings, indent=2)}

GENERATED EXPLANATION TO CRITIQUE:
{explanation}
"""
