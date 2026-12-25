import asyncio
import json
import logging
import dateutil.parser
from typing import TypedDict, Dict, Any, List, Optional
from langgraph.graph import StateGraph, END

from app.schemas.unified_risk import (
    ReleaseAnalysisRequest, UnifiedRiskReport, AgentResult,
    Severity, RiskTrend, HybridEngineBreakdown, RiskDriver,
    RequiredAction, HumanApprovalDetails, ReleaseType
)
from app.schemas.metrics import GitMetrics
from app.adapters.git_adapter import GitAdapter
from app.adapters.test_adapter import TestAdapter
from app.adapters.defect_adapter import DefectAdapter
from app.adapters.ops_adapter import OperationsAdapter
from app.agents.code_agent import CodeAgent
from app.agents.test_agent import TestAgent
from app.agents.defect_agent import DefectAgent
from app.agents.operations_agent import OperationsAgent
from app.services.hybrid_risk_engine import HybridRiskEngine
from app.services.recommendation_engine import RecommendationEngine
from app.services.approval_service import ApprovalService
from app.services.persistence_service import PersistenceService
from app.llm.explanation_service import LLMExplanationService
from app.llm.critic_service import CriticService
from app.config import settings
from app.db.database import SessionLocal
from app.models.repository import Repository
from app.models.release import Release
from app.models.risk_assessment import RiskAssessmentDB

logger = logging.getLogger(__name__)

class MultiAgentState(TypedDict, total=False):
    request: Dict[str, Any]
    
    # Raw Adapter telemetry
    git_data: Dict[str, Any]
    test_data: Dict[str, Any]
    defect_data: Dict[str, Any]
    ops_data: Dict[str, Any]
    
    # Agent Results
    code_result: Dict[str, Any]
    test_result: Dict[str, Any]
    defect_result: Dict[str, Any]
    ops_result: Dict[str, Any]
    
    # Hybrid Engine Results
    risk_score: float
    risk_level: str
    hybrid_engine: Dict[str, Any]
    risk_drivers: List[Dict[str, Any]]
    trend: str
    confidence: float
    
    # Actions & Narrative
    recommendations: List[str]
    required_actions: List[Dict[str, Any]]
    explanation: str
    approval: Dict[str, Any]
    
    final_report: Dict[str, Any]
    error: str

# -------------------------------------------------------------
# Node Implementations
# -------------------------------------------------------------

async def gather_adapter_data_node(state: MultiAgentState) -> MultiAgentState:
    req = state["request"]
    repo = req.get("repository", "")
    release = req.get("release", "")
    
    context = {
        "scenario": req.get("scenario", "standard_healthy"),
        "release_type": req.get("release_type", "MINOR"),
        "custom_test_metrics": req.get("custom_test_metrics"),
        "custom_defect_metrics": req.get("custom_defect_metrics"),
        "custom_operations_metrics": req.get("custom_operations_metrics"),
        "refresh": req.get("refresh", False)
    }
    
    git_adapter = GitAdapter()
    test_adapter = TestAdapter()
    defect_adapter = DefectAdapter()
    ops_adapter = OperationsAdapter()

    git_data, test_data, defect_data, ops_data = await asyncio.gather(
        git_adapter.fetch_data(repo, release, context),
        test_adapter.fetch_data(repo, release, context),
        defect_adapter.fetch_data(repo, release, context),
        ops_adapter.fetch_data(repo, release, context),
    )

    return {
        "git_data": git_data,
        "test_data": test_data,
        "defect_data": defect_data,
        "ops_data": ops_data
    }

async def run_domain_agents_node(state: MultiAgentState) -> MultiAgentState:
    git_metrics = state["git_data"].get("metrics", {})
    test_metrics = state["test_data"]
    defect_metrics = state["defect_data"]
    ops_metrics = state["ops_data"]
    
    code_res = CodeAgent.evaluate(git_metrics)
    test_res = TestAgent.evaluate(test_metrics)
    defect_res = DefectAgent.evaluate(defect_metrics)
    ops_res = OperationsAgent.evaluate(ops_metrics)
    
    return {
        "code_result": code_res.model_dump(),
        "test_result": test_res.model_dump(),
        "defect_result": defect_res.model_dump(),
        "ops_result": ops_res.model_dump()
    }

def _get_previous_risk_scores(repository: str, current_release: str = "", limit: int = 3) -> List[float]:
    """Fetch recent persisted risk scores for trend analysis (excluding the current tag if re-run)."""
    if "/" not in repository:
        return []
    owner, name = repository.split("/", 1)
    db = None
    try:
        db = SessionLocal()
        repo = db.query(Repository).filter(Repository.owner == owner, Repository.name == name).first()
        if not repo:
            return []
        query = db.query(RiskAssessmentDB).join(
            Release, RiskAssessmentDB.release_id == Release.id
        ).filter(Release.repository_id == repo.id)
        if current_release:
            query = query.filter(Release.tag_name != current_release)
        past = query.order_by(RiskAssessmentDB.id.desc()).limit(limit).all()
        return [a.risk_score for a in past]
    except Exception:
        return []
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

async def run_hybrid_risk_engine_node(state: MultiAgentState) -> MultiAgentState:
    code_res = AgentResult(**state["code_result"])
    test_res = AgentResult(**state["test_result"])
    defect_res = AgentResult(**state["defect_result"])
    ops_res = AgentResult(**state["ops_result"])

    req = state.get("request", {})
    previous_scores = _get_previous_risk_scores(
        req.get("repository", ""),
        current_release=req.get("release", "")
    )
    
    score, level, breakdown, drivers, trend = HybridRiskEngine.evaluate(
        code_result=code_res,
        test_result=test_res,
        defect_result=defect_res,
        ops_result=ops_res,
        previous_scores=previous_scores
    )
    
    git_data = state.get("git_data") or {}
    confidence = 0.72 if git_data.get("is_synthetic", True) else 0.94

    return {
        "risk_score": score,
        "risk_level": level.value,
        "hybrid_engine": breakdown.model_dump(),
        "risk_drivers": [d.model_dump() for d in drivers],
        "trend": trend.value,
        "confidence": confidence
    }

async def generate_recommendations_node(state: MultiAgentState) -> MultiAgentState:
    code_res = AgentResult(**state["code_result"])
    test_res = AgentResult(**state["test_result"])
    defect_res = AgentResult(**state["defect_result"])
    ops_res = AgentResult(**state["ops_result"])
    risk_level = state["risk_level"]
    
    recommendations, actions = RecommendationEngine.generate(
        code_result=code_res,
        test_result=test_res,
        defect_result=defect_res,
        ops_result=ops_res,
        risk_level=risk_level
    )
    
    return {
        "recommendations": recommendations,
        "required_actions": [a.model_dump() for a in actions]
    }

async def generate_explanation_node(state: MultiAgentState) -> MultiAgentState:
    req = state["request"]
    evidence = {
        "repository": req.get("repository"),
        "release": req.get("release"),
        "risk_score": state["risk_score"],
        "risk_level": state["risk_level"],
        "trend": state["trend"],
        "confidence": state["confidence"],
        "hybrid_engine": state["hybrid_engine"],
        "risk_drivers": state["risk_drivers"],
        "findings": (
            state["code_result"]["findings"] +
            state["test_result"]["findings"] +
            state["defect_result"]["findings"] +
            state["ops_result"]["findings"]
        ),
        "recommendations": state["recommendations"]
    }
    
    explanation = ""
    try:
        explanation = await asyncio.to_thread(LLMExplanationService.generate_explanation, evidence)
        if (
            settings.LLM_ENABLE_CRITIC
            and explanation
            and "Failed" not in explanation
            and "Key not configured" not in explanation
        ):
            validation = await asyncio.to_thread(
                CriticService.validate_explanation,
                explanation=explanation,
                findings=evidence["findings"],
                risk_score=state["risk_score"],
            )
            if not validation.get("valid", True) and validation.get("feedback"):
                evidence["critic_feedback"] = validation["feedback"]
                retry_explanation = await asyncio.to_thread(
                    LLMExplanationService.generate_explanation, evidence
                )
                if retry_explanation and "Failed" not in retry_explanation:
                    explanation = retry_explanation
    except Exception as e:
        logger.warning(f"Gemini LLM unavailable ({e}). Using deterministic structured synthesis.")
        explanation = ""
        
    if not explanation or "Failed" in explanation or "Key not configured" in explanation:
        # Structured deterministic fallback narrative
        level = state["risk_level"]
        score = state["risk_score"]
        drivers_text = "\n".join([f"- **{d['display_name']}**: {d['description']} ({d['contribution_pct']}% impact)" for d in state["risk_drivers"][:4]])
        recs_text = "\n".join([f"- {r}" for r in state["recommendations"][:4]])
        
        explanation = f"""### Executive Risk Summary: {level} Risk ({score:.2f})

Release **{req.get('release')}** for **{req.get('repository')}** has been evaluated across Code, Test, Defect, and Operations telemetry by ReleaseShield's Hybrid Risk Engine.

#### Primary Risk Drivers:
{drivers_text}

#### Agent Findings Breakdown:
- **Code Agent**: {state['code_result']['summary']}
- **Test Agent**: {state['test_result']['summary']}
- **Defect Agent**: {state['defect_result']['summary']}
- **Operations Agent**: {state['ops_result']['summary']}

#### Key Actionable Recommendations:
{recs_text}

> **Governance Notice**: ReleaseShield provides release readiness advisory only and cannot execute automated deployments. Human approval sign-off is mandatory before deployment."""

    return {"explanation": explanation}

def _persist_unified_assessment(state: MultiAgentState, repo: str, release: str) -> None:
    """Persist repository, release, git metrics (when full), and risk assessment to DB."""
    if "/" not in repo or not release:
        return
    owner, name = repo.split("/", 1)
    db = None
    try:
        db = SessionLocal()
        db_repo = PersistenceService.get_or_create_repository(db, owner, name)

        raw_release = (state.get("git_data") or {}).get("raw_release") or {}
        previous_tag = (raw_release.get("previous_release") or {}).get("tag_name")
        pub_str = (raw_release.get("target_release") or {}).get("published_at")
        published_at = dateutil.parser.parse(pub_str) if pub_str else None

        db_release = PersistenceService.get_or_create_release(
            db=db,
            repository_id=db_repo.id,
            tag_name=release,
            previous_tag=previous_tag,
            published_at=published_at,
        )

        git_data = state.get("git_data") or {}
        raw_git_metrics = git_data.get("metrics") or {}
        if not git_data.get("is_synthetic", True) and "release_interval_days" in raw_git_metrics:
            PersistenceService.persist_metrics(db, db_release.id, GitMetrics(**raw_git_metrics))

        combined_findings = (
            state["code_result"].get("findings", []) +
            state["test_result"].get("findings", []) +
            state["defect_result"].get("findings", []) +
            state["ops_result"].get("findings", [])
        )
        PersistenceService.persist_risk_assessment(
            db=db,
            release_id=db_release.id,
            risk_score=state["risk_score"],
            risk_level=state["risk_level"],
            confidence=state["confidence"],
            trend=state["trend"],
            findings=combined_findings,
            llm_explanation=state.get("explanation"),
        )
    except Exception as e:
        logger.warning(f"Could not persist release risk assessment ({e}). Continuing cleanly.")
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

async def finalize_unified_report_node(state: MultiAgentState) -> MultiAgentState:
    req = state["request"]
    repo = req.get("repository", "")
    release = req.get("release", "")
    
    _persist_unified_assessment(state, repo, release)
    approval = ApprovalService.get_approval(repo, release)
    
    summary = f"Release {release} evaluated as {state['risk_level']} risk with score {state['risk_score']:.2f} across all 4 domain agents."
    
    report = UnifiedRiskReport(
        repository=repo,
        release=release,
        release_type=ReleaseType(req.get("release_type", "MINOR")),
        target_environment=req.get("target_environment", "production"),
        scenario=req.get("scenario", "standard_healthy"),
        risk_score=state["risk_score"],
        risk_level=Severity(state["risk_level"]),
        confidence=state["confidence"],
        trend=RiskTrend(state["trend"]),
        summary=summary,
        hybrid_engine=HybridEngineBreakdown(**state["hybrid_engine"]),
        risk_drivers=[RiskDriver(**d) for d in state["risk_drivers"]],
        code_agent=AgentResult(**state["code_result"]),
        test_agent=AgentResult(**state["test_result"]),
        defect_agent=AgentResult(**state["defect_result"]),
        operations_agent=AgentResult(**state["ops_result"]),
        recommendations=state["recommendations"],
        required_actions=[RequiredAction(**a) for a in state["required_actions"]],
        explanation=state["explanation"],
        approval=approval
    )
    
    return {"final_report": report.model_dump()}

# -------------------------------------------------------------
# Graph Builder
# -------------------------------------------------------------

def create_multi_agent_orchestrator():
    workflow = StateGraph(MultiAgentState)
    
    workflow.add_node("gather_adapter_data", gather_adapter_data_node)
    workflow.add_node("run_domain_agents", run_domain_agents_node)
    workflow.add_node("run_hybrid_risk_engine", run_hybrid_risk_engine_node)
    workflow.add_node("generate_recommendations", generate_recommendations_node)
    workflow.add_node("generate_explanation", generate_explanation_node)
    workflow.add_node("finalize_unified_report", finalize_unified_report_node)
    
    workflow.set_entry_point("gather_adapter_data")
    workflow.add_edge("gather_adapter_data", "run_domain_agents")
    workflow.add_edge("run_domain_agents", "run_hybrid_risk_engine")
    workflow.add_edge("run_hybrid_risk_engine", "generate_recommendations")
    workflow.add_edge("generate_recommendations", "generate_explanation")
    workflow.add_edge("generate_explanation", "finalize_unified_report")
    workflow.add_edge("finalize_unified_report", END)
    
    return workflow.compile()
