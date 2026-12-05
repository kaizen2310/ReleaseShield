"""
Unit and integration tests verifying academic completion features:
- Database schema auto-initialization
- Persistent action checklist toggles & approval preservation
- Live orchestrator persistence & dynamic risk trend calculation
- CriticService feedback loop in explanation generation
- /api/releases/history endpoint
"""
import pytest
from unittest.mock import patch
from httpx import AsyncClient, ASGITransport

import app.db.database as db_mod
from app.main import app
from app.models.approval import ApprovalRecord
from app.models.risk_assessment import RiskAssessmentDB
from app.schemas.unified_risk import ActionStatus, ApprovalStatus
from app.services.approval_service import (
    ApprovalService,
    _IN_MEMORY_APPROVALS,
    _IN_MEMORY_ACTION_TOGGLES,
)
from app.agents.git_agent.prompts import build_explanation_prompt
from app.agents.git_agent.tools import count_high_risk_files, build_git_recommendations
from app.agents.multi_agent_orchestrator import (
    generate_explanation_node,
    finalize_unified_report_node,
    run_hybrid_risk_engine_node,
    run_domain_agents_node,
    generate_recommendations_node,
)


def _sample_state(repo="acme/widget", release="v1.0.0", churn=900, blockers=0):
    return {
        "request": {
            "repository": repo,
            "release": release,
            "release_type": "MINOR",
            "target_environment": "production",
            "scenario": "standard_healthy",
        },
        "git_data": {
            "is_synthetic": True,
            "metrics": {
                "commit_count": 12,
                "files_changed": 15,
                "lines_added": churn // 2,
                "lines_deleted": churn // 2,
                "code_churn": churn,
                "unique_contributors": 4,
                "pr_count": 5,
                "avg_pr_merge_time_hours": 18.0,
                "high_risk_files_touched": 1,
            },
        },
        "test_data": {
            "total_tests": 500, "passed_tests": 500, "failed_tests": 0, "skipped_tests": 0,
            "pass_rate_pct": 100.0, "coverage_pct": 85.0, "coverage_delta_pct": 0.5,
            "flaky_tests_count": 0, "duration_seconds": 120.0, "untested_critical_modules": [],
        },
        "defect_data": {
            "open_blockers": blockers, "open_critical": 0, "open_major": 0,
            "defect_density_per_kloc": 0.2, "bug_escape_rate_pct": 0.0,
            "regression_defects": 0, "mttr_hours": 4.0, "blocker_tickets": [],
        },
        "ops_data": {
            "pipeline_success_rate_pct": 99.0, "recent_failed_pipelines": 0,
            "staging_deploy_status": "HEALTHY", "staging_rollbacks_7d": 0,
            "infra_config_drift": False, "p95_latency_delta_ms": 0.0,
            "error_budget_burn_pct": 1.0,
        },
    }


class TestDatabaseAndPersistence:

    def test_init_db_creates_all_tables(self):
        from sqlalchemy import inspect
        inspector = inspect(db_mod.engine)
        tables = set(inspector.get_table_names())
        expected = {"repositories", "releases", "git_metrics", "risk_assessments", "release_approvals"}
        assert expected.issubset(tables)

    def test_action_toggle_persists_in_db_across_memory_clear(self):
        repo, rel = "persist/repo", "v1.2.3"
        ApprovalService.toggle_action(repo, rel, "ACT-GOV-01", ActionStatus.COMPLETED)
        _IN_MEMORY_ACTION_TOGGLES.clear()

        statuses = ApprovalService.get_action_statuses(repo, rel)
        assert statuses.get("ACT-GOV-01") == "COMPLETED"

    def test_submit_approval_preserves_action_toggles(self):
        repo, rel = "persist/repo-2", "v2.0.0"
        ApprovalService.toggle_action(repo, rel, "ACT-TST-01", ActionStatus.WAIVED)
        ApprovalService.submit_approval(
            repo, rel, ApprovalStatus.APPROVED, "Shree", "Release Manager", "Verified"
        )
        _IN_MEMORY_APPROVALS.clear()
        _IN_MEMORY_ACTION_TOGGLES.clear()

        approval = ApprovalService.get_approval(repo, rel)
        statuses = ApprovalService.get_action_statuses(repo, rel)
        assert approval.status == ApprovalStatus.APPROVED
        assert approval.deployment_blocked is False
        assert statuses.get("ACT-TST-01") == "WAIVED"


class TestGitAgentToolsAndPrompts:

    def test_count_high_risk_files(self):
        files = [
            {"filename": "src/auth/login.py"},
            {"filename": "docker/Dockerfile"},
            {"filename": "README.md"},
        ]
        assert count_high_risk_files(files) == 2

    def test_build_git_recommendations_non_empty(self):
        recs = build_git_recommendations([])
        assert len(recs) == 1
        assert "Standard release procedures" in recs[0]

    def test_build_explanation_prompt_includes_critic_feedback(self):
        prompt = build_explanation_prompt({
            "repository": "owner/repo",
            "release": "v1.0.0",
            "risk_score": 0.42,
            "risk_level": "MEDIUM",
            "trend": "STABLE",
            "confidence": 0.94,
            "findings": [],
            "recommendations": [],
            "critic_feedback": "Remove unverified PR reference #999",
        })
        assert "Remove unverified PR reference #999" in prompt


class TestOrchestratorCriticAndHistory:

    @pytest.mark.asyncio
    async def test_generate_explanation_retries_once_on_critic_rejection(self):
        state = _sample_state()
        state.update(await run_domain_agents_node(state))
        state.update(await run_hybrid_risk_engine_node(state))
        state.update(await generate_recommendations_node(state))

        with patch(
            "app.agents.multi_agent_orchestrator.LLMExplanationService.generate_explanation",
            side_effect=["Draft with bad metric", "Corrected grounded explanation"]
        ) as mock_llm, patch(
            "app.agents.multi_agent_orchestrator.CriticService.validate_explanation",
            return_value={"valid": False, "feedback": "Fix metric"}
        ) as mock_critic:
            out = await generate_explanation_node(state)
            assert mock_llm.call_count == 2
            assert mock_critic.call_count == 1
            assert out["explanation"] == "Corrected grounded explanation"

    @pytest.mark.asyncio
    async def test_persist_and_dynamic_trend_across_releases(self):
        # First release: healthy (low risk)
        s1 = _sample_state(repo="trend/demo", release="v1.0.0", churn=500, blockers=0)
        s1.update(await run_domain_agents_node(s1))
        s1.update(await run_hybrid_risk_engine_node(s1))
        s1.update(await generate_recommendations_node(s1))
        s1["explanation"] = "Low risk summary"
        await finalize_unified_report_node(s1)

        # Second release: open blocker (critical risk -> trend should be INCREASING)
        s2 = _sample_state(repo="trend/demo", release="v1.1.0", churn=9000, blockers=2)
        s2.update(await run_domain_agents_node(s2))
        s2.update(await run_hybrid_risk_engine_node(s2))
        assert s2["trend"] == "INCREASING"

    @pytest.mark.asyncio
    async def test_history_endpoint_returns_persisted_assessments(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/releases/history", params={"repository": "trend/demo"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert data[0]["repository"] == "trend/demo"
        assert data[0]["release"] == "v1.0.0"

    @pytest.mark.asyncio
    async def test_repositories_endpoint_returns_cached_repos(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/releases/repositories")
        assert resp.status_code == 200
        repos = [r["repository"] for r in resp.json()]
        assert "facebook/react" in repos
        assert "expressjs/express" in repos

    @pytest.mark.asyncio
    async def test_versions_endpoint_returns_cached_versions(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/releases/versions", params={"repository": "facebook/react"})
        assert resp.status_code == 200
        versions = resp.json()
        assert len(versions) > 0
        tags = [v["tag_name"] for v in versions]
        assert "v19.0.0" in tags

    @pytest.mark.asyncio
    async def test_versions_endpoint_rejects_invalid_repo(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/releases/versions", params={"repository": "invalid"})
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_versions_endpoint_falls_back_to_db_releases(self):
        with patch("app.api.routes.releases.get_all_releases", side_effect=Exception("offline")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                resp = await client.get("/api/releases/versions", params={"repository": "trend/demo"})
        assert resp.status_code == 200
        tags = [v["tag_name"] for v in resp.json()]
        assert "v1.0.0" in tags

    @pytest.mark.asyncio
    async def test_git_adapter_handles_multi_slash_repo_gracefully(self):
        from app.adapters.git_adapter import GitAdapter
        adapter = GitAdapter()
        with patch("app.adapters.git_adapter.GitHubService.get_release_data", side_effect=Exception("offline")):
            data = await adapter.fetch_data("org/sub/repo", "v1.0.0", {"scenario": "standard_healthy"})
        assert data["is_synthetic"] is True
        assert "code_churn" in data["metrics"]
