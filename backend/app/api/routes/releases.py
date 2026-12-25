import os
import glob
from fastapi import APIRouter, HTTPException, Query
from typing import Any, List, Dict, Optional
from app.schemas.unified_risk import (
    ReleaseAnalysisRequest, ApprovalSubmissionRequest,
    ActionToggleRequest, HumanApprovalDetails
)
from app.adapters.scenario_manager import ScenarioManager
from app.agents.multi_agent_orchestrator import create_multi_agent_orchestrator
from app.services.approval_service import ApprovalService
from app.db.database import SessionLocal
from app.github.cache import GitHubCache
from app.github.releases import get_all_releases
from app.models.repository import Repository
from app.models.release import Release
from app.models.risk_assessment import RiskAssessmentDB

router = APIRouter()

# Initialize orchestrator graph once
multi_agent_orchestrator = create_multi_agent_orchestrator()

# In-memory tracking for action toggles (legacy/fallback mirror)
_ACTION_TOGGLE_STORE: Dict[str, str] = {}

@router.post("/analyze")
async def analyze_release(request: ReleaseAnalysisRequest) -> Any:
    """
    Triggers the 4-Agent Orchestrator (Code, Test, Defect, Operations)
    and Hybrid Risk Engine (Deterministic Rules + XGBoost Model)
    to generate a complete, explainable release risk assessment.
    """
    repo_parts = request.repository.strip().split("/")
    if len(repo_parts) != 2 or not all(part and not any(ch.isspace() for ch in part) for part in repo_parts):
        raise HTTPException(status_code=400, detail="Invalid repository format. Must be owner/name (e.g. facebook/react).")
    if not request.release:
        raise HTTPException(status_code=400, detail="Target release tag must be provided.")
        
    try:
        final_state = await multi_agent_orchestrator.ainvoke({"request": request.model_dump()})
        report = final_state.get("final_report", {})
        
        # Overlay persisted and in-memory toggled action statuses
        persisted_statuses = ApprovalService.get_action_statuses(request.repository, request.release)
        for act in report.get("required_actions", []):
            toggle_key = f"{request.repository}::{request.release}::{act['id']}"
            if act["id"] in persisted_statuses:
                act["status"] = persisted_statuses[act["id"]]
            elif toggle_key in _ACTION_TOGGLE_STORE:
                act["status"] = _ACTION_TOGGLE_STORE[toggle_key]
                
        # Also provide backward-compatible flat fields for any legacy consumer
        report["metrics"] = report.get("code_agent", {}).get("metrics", {})
        report["findings"] = (
            report.get("code_agent", {}).get("findings", []) +
            report.get("test_agent", {}).get("findings", []) +
            report.get("defect_agent", {}).get("findings", []) +
            report.get("operations_agent", {}).get("findings", [])
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis orchestration failed: {str(e)}")

@router.get("/scenarios")
async def get_scenarios() -> List[Dict[str, Any]]:
    """Returns available release scenario presets for demonstration and testing."""
    return ScenarioManager.get_all_scenarios()


def _extract_repo_from_cache_file(filepath: str, first_item: Dict[str, Any]) -> Optional[str]:
    """
    Extract canonical 'owner/name' from a cache filename + payload.
    Prefers the filename prefix (preserving redirects like facebook/react -> react/react).
    """
    basename = os.path.basename(filepath)
    url_repo = None
    url = first_item.get("url") or ""
    if "/repos/" in url:
        parts = url.split("/repos/", 1)[1].split("/")
        if len(parts) >= 2:
            url_repo = f"{parts[0]}/{parts[1]}"

    if "__repos_" in basename:
        prefix = basename.split("__repos_", 1)[0]
        if url_repo:
            _, actual_name = url_repo.split("/", 1)
            suffix = f"_{actual_name}"
            if prefix.endswith(suffix) and len(prefix) > len(suffix):
                owner = prefix[: -len(suffix)]
                return f"{owner}/{actual_name}"
        if "_" in prefix:
            return prefix.replace("_", "/", 1)

    return url_repo


@router.get("/repositories")
async def get_repositories() -> List[Dict[str, Any]]:
    """Returns cached and tracked repositories available for quick selection."""
    repos_map: Dict[str, Dict[str, Any]] = {}

    if os.path.isdir(GitHubCache.CACHE_DIR):
        pattern = os.path.join(GitHubCache.CACHE_DIR, "*_releases_per_page_*.json")
        for filepath in glob.glob(pattern):
            if filepath.endswith("_headers.json"):
                continue
            try:
                import json
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list) and data:
                    repo_name = _extract_repo_from_cache_file(filepath, data[0])
                    if repo_name:
                        valid = [r for r in data if not r.get("draft") and not r.get("prerelease")]
                        owner, name = repo_name.split("/", 1)
                        tag_pattern = os.path.join(
                            GitHubCache.CACHE_DIR,
                            f"{owner}_{name}__repos_{owner}_{name}_releases_tags_*.json",
                        )
                        cached_tags = [
                            p for p in glob.glob(tag_pattern) if not p.endswith("_headers.json")
                        ]
                        existing = repos_map.get(repo_name)
                        if not existing or len(valid) > existing["release_count"]:
                            repos_map[repo_name] = {
                                "repository": repo_name,
                                "source": "cached",
                                "release_count": len(valid),
                                "cached_tags_count": len(cached_tags),
                            }
            except Exception:
                continue

        # Also pick up repos that only have individual cached tag files
        for filepath in glob.glob(os.path.join(GitHubCache.CACHE_DIR, "*_releases_tags_*.json")):
            if filepath.endswith("_headers.json"):
                continue
            try:
                import json
                with open(filepath, "r", encoding="utf-8") as f:
                    tag_data = json.load(f)
                if isinstance(tag_data, dict):
                    repo_name = _extract_repo_from_cache_file(filepath, tag_data)
                    if repo_name and repo_name not in repos_map:
                        repos_map[repo_name] = {
                            "repository": repo_name,
                            "source": "cached",
                            "release_count": 1,
                            "cached_tags_count": 1,
                        }
            except Exception:
                continue

    db = None
    try:
        db = SessionLocal()
        for repo in db.query(Repository).order_by(Repository.id.asc()).all():
            full_name = f"{repo.owner}/{repo.name}"
            if full_name not in repos_map:
                repos_map[full_name] = {
                    "repository": full_name,
                    "source": "database",
                    "release_count": 0,
                    "cached_tags_count": 0,
                }
    except Exception:
        pass
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

    # Keep facebook/react first for default demo convenience, then sort others
    items = list(repos_map.values())
    items.sort(key=lambda r: (0 if r["repository"] == "facebook/react" else 1, r["repository"].lower()))
    return items


@router.get("/versions")
async def get_release_versions(
    repository: str = Query(..., description="Repository in owner/name format"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of release tags to return"),
    refresh: bool = Query(False, description="Bypass local disk cache and fetch fresh tags from GitHub"),
) -> List[Dict[str, Any]]:
    """Returns available non-draft, non-prerelease versions for a repository (GitHub cache/API + DB fallback)."""
    if "/" not in repository:
        raise HTTPException(status_code=400, detail="Invalid repository format. Must be owner/name.")

    owner, name = repository.strip().split("/", 1)
    releases_list: List[Dict[str, Any]] = []
    try:
        releases_list = await get_all_releases(owner, name, limit=100, use_cache=not refresh)
    except Exception:
        releases_list = []

    valid = [
        r for r in releases_list
        if isinstance(r, dict) and r.get("tag_name") and not r.get("draft") and not r.get("prerelease")
    ]
    valid.sort(key=lambda x: x.get("published_at") or x.get("created_at", ""), reverse=True)

    # Exclude only the very oldest entry when multiple releases exist so every option has a baseline
    selectable = valid[:-1] if len(valid) > 1 else valid
    selectable = selectable[:limit]

    versions: List[Dict[str, Any]] = []
    seen_tags = set()
    for r in selectable:
        tag = r["tag_name"]
        seen_tags.add(tag)
        is_cached = GitHubCache.get(owner, name, f"/repos/{owner}/{name}/releases/tags/{tag}") is not None
        versions.append({
            "tag_name": tag,
            "name": r.get("name") or tag,
            "published_at": r.get("published_at") or r.get("created_at"),
            "cached": is_cached,
        })

    # Fallback/merge from local DB releases when GitHub returns nothing (e.g., offline or custom test repos)
    if not versions:
        db = None
        try:
            db = SessionLocal()
            db_repo = db.query(Repository).filter(Repository.owner == owner, Repository.name == name).first()
            if db_repo:
                db_rels = (
                    db.query(Release)
                    .filter(Release.repository_id == db_repo.id)
                    .order_by(Release.id.desc())
                    .limit(limit)
                    .all()
                )
                for dr in db_rels:
                    if dr.tag_name not in seen_tags:
                        seen_tags.add(dr.tag_name)
                        versions.append({
                            "tag_name": dr.tag_name,
                            "name": dr.tag_name,
                            "published_at": dr.published_at.isoformat() if dr.published_at else (
                                dr.created_at.isoformat() if dr.created_at else None
                            ),
                            "cached": False,
                        })
        except Exception:
            pass
        finally:
            if db is not None:
                try:
                    db.close()
                except Exception:
                    pass

    return versions

@router.get("/history")
async def get_release_history(
    repository: Optional[str] = Query(None, description="Optional repository filter in owner/name format"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of historical assessments to return")
) -> List[Dict[str, Any]]:
    """Returns persisted release risk assessments and current human approval statuses."""
    db = None
    try:
        db = SessionLocal()
        query = db.query(RiskAssessmentDB, Release, Repository).join(
            Release, RiskAssessmentDB.release_id == Release.id
        ).join(
            Repository, Release.repository_id == Repository.id
        )

        if repository and "/" in repository:
            owner, name = repository.split("/", 1)
            query = query.filter(Repository.owner == owner, Repository.name == name)

        rows = query.order_by(RiskAssessmentDB.id.desc()).limit(limit).all()
        history: List[Dict[str, Any]] = []
        for assessment, rel, repo in rows:
            repo_full = f"{repo.owner}/{repo.name}"
            approval = ApprovalService.get_approval(repo_full, rel.tag_name)
            history.append({
                "repository": repo_full,
                "release": rel.tag_name,
                "risk_score": assessment.risk_score,
                "risk_level": assessment.risk_level,
                "confidence": assessment.confidence,
                "trend": assessment.trend,
                "approval_status": approval.status.value,
                "deployment_blocked": approval.deployment_blocked,
                "published_at": rel.published_at.isoformat() if rel.published_at else None,
                "created_at": rel.created_at.isoformat() if rel.created_at else None,
            })
        return history
    except Exception:
        return []
    finally:
        if db is not None:
            try:
                db.close()
            except Exception:
                pass

@router.post("/approval")
async def submit_approval(request: ApprovalSubmissionRequest) -> HumanApprovalDetails:
    """
    Submits a mandatory human approval decision (APPROVE, REJECT, CHANGES_REQUESTED).
    ReleaseShield provides release-readiness advisory; human sign-off is mandatory before deployment.
    """
    try:
        return ApprovalService.submit_approval(
            repository=request.repository,
            release=request.release,
            status=request.status,
            approver_name=request.approver_name,
            approver_role=request.approver_role,
            notes=request.notes or ""
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@router.get("/approval")
async def get_approval(
    repository: str = Query(..., description="Repository in owner/name format"),
    release: str = Query(..., description="Target release tag")
) -> HumanApprovalDetails:
    """Retrieves current human sign-off status for a given release."""
    return ApprovalService.get_approval(repository, release)

@router.post("/actions/toggle")
async def toggle_action(request: ActionToggleRequest) -> Dict[str, Any]:
    """Toggles status of an action in the release readiness checklist and persists it."""
    try:
        ApprovalService.toggle_action(
            repository=request.repository,
            release=request.release,
            action_id=request.action_id,
            status=request.status
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    toggle_key = f"{request.repository}::{request.release}::{request.action_id}"
    _ACTION_TOGGLE_STORE[toggle_key] = request.status.value
    return {
        "action_id": request.action_id,
        "status": request.status.value,
        "waiver_reason": request.waiver_reason
    }
