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
from app.github.cache import GitHubCache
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
    async def test_repositories_endpoint_returns_cached_repos(self, tmp_path, monkeypatch):
        monkeypatch.setattr(GitHubCache, "CACHE_DIR", str(tmp_path))
        GitHubCache.set(
            "facebook",
            "react",
            "/repos/facebook/react/releases?per_page=100",
            [{"tag_name": "v19.0.0", "published_at": "2024-12-05T00:00:00Z", "url": "https://api.github.com/repos/facebook/react/releases/1"}],
        )
        GitHubCache.set(
            "expressjs",
            "express",
            "/repos/expressjs/express/releases?per_page=100",
            [{"tag_name": "v5.0.0", "published_at": "2024-10-15T00:00:00Z", "url": "https://api.github.com/repos/expressjs/express/releases/1"}],
        )
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/releases/repositories")
        assert resp.status_code == 200
        repos = [r["repository"] for r in resp.json()]
        assert "facebook/react" in repos
        assert "expressjs/express" in repos

    @pytest.mark.asyncio
    async def test_versions_endpoint_returns_cached_versions(self, tmp_path, monkeypatch):
        monkeypatch.setattr(GitHubCache, "CACHE_DIR", str(tmp_path))
        GitHubCache.set(
            "facebook",
            "react",
            "/repos/facebook/react/releases?per_page=100",
            [
                {"tag_name": "v19.0.0", "published_at": "2024-12-05T00:00:00Z", "draft": False, "prerelease": False},
                {"tag_name": "v18.3.1", "published_at": "2024-04-25T00:00:00Z", "draft": False, "prerelease": False},
            ],
        )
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


class TestGitHubPerformanceOptimizations:

    def test_github_cache_sanitizes_search_query_filenames(self, tmp_path, monkeypatch):
        from app.github.cache import GitHubCache
        monkeypatch.setattr(GitHubCache, "CACHE_DIR", str(tmp_path))
        key = "/search/issues?q=repo:expressjs/express is:pr is:merged merged:2025-01-01T00:00:00Z..2025-02-01T00:00:00Z&per_page=100&page=1"
        payload = {"total_count": 2, "items": [{"number": 101}, {"number": 102}]}
        GitHubCache.set("unknown", "unknown", key, payload)
        loaded = GitHubCache.get("unknown", "unknown", key)
        assert loaded == payload

    def test_find_target_and_previous_release_skips_prereleases(self):
        from app.github.releases import find_target_and_previous_release
        rels = [
            {"tag_name": "v2.0.0-rc.1", "prerelease": True, "draft": False, "published_at": "2026-03-01T00:00:00Z"},
            {"tag_name": "v2.0.0", "prerelease": False, "draft": False, "published_at": "2026-02-15T00:00:00Z"},
            {"tag_name": "v1.9.0-beta", "prerelease": True, "draft": False, "published_at": "2026-02-01T00:00:00Z"},
            {"tag_name": "v1.8.0", "prerelease": False, "draft": False, "published_at": "2026-01-10T00:00:00Z"},
        ]
        target, prev = find_target_and_previous_release(rels, "v2.0.0")
        assert target is not None and target["tag_name"] == "v2.0.0"
        assert prev is not None and prev["tag_name"] == "v1.8.0"

    @pytest.mark.asyncio
    async def test_github_service_skips_tag_lookup_when_present_in_all_releases(self, tmp_path, monkeypatch):
        from unittest.mock import AsyncMock
        from app.github.cache import GitHubCache
        from app.services.github_service import GitHubService

        monkeypatch.setattr(GitHubCache, "CACHE_DIR", str(tmp_path))
        releases_payload = [
            {"tag_name": "v2.0.0", "draft": False, "prerelease": False, "published_at": "2026-02-15T00:00:00Z"},
            {"tag_name": "v1.0.0", "draft": False, "prerelease": False, "published_at": "2026-01-01T00:00:00Z"},
        ]

        with patch("app.services.github_service.releases.get_all_releases", new_callable=AsyncMock, return_value=releases_payload), \
             patch("app.services.github_service.releases.get_release_by_tag", new_callable=AsyncMock) as mock_by_tag, \
             patch("app.services.github_service.commits.compare_commits", new_callable=AsyncMock, return_value={"commits": [], "files": []}), \
             patch("app.services.github_service.prs.get_prs_between_dates", new_callable=AsyncMock, return_value=[{"number": 1}]):
            data = await GitHubService.get_release_data("acme", "demo", "v2.0.0")

        mock_by_tag.assert_not_awaited()
        assert data["target_release"]["tag_name"] == "v2.0.0"
        assert data["previous_release"]["tag_name"] == "v1.0.0"
        assert data["pull_requests"] == [{"number": 1}]

    @pytest.mark.asyncio
    async def test_get_prs_between_dates_caps_search_pages_and_falls_back(self):
        from unittest.mock import AsyncMock, MagicMock
        from app.github import prs

        search_items = [
            {"number": i, "created_at": "2026-01-02T00:00:00Z", "closed_at": "2026-01-03T00:00:00Z"}
            for i in range(1, 61)
        ]

        async def fake_get(endpoint, params=None, use_cache=True, save_headers=True):
            if endpoint == "/search/issues":
                resp = MagicMock()
                resp.json.return_value = {"items": search_items}
                resp.headers = {"Link": '<https://api.github.com/next>; rel="next"'}
                return resp
            if endpoint.endswith("/pulls/1"):
                raise RuntimeError("transient error")
            resp = MagicMock()
            num = int(endpoint.rsplit("/", 1)[-1])
            resp.json.return_value = {"number": num, "created_at": "2026-01-02T00:00:00Z", "merged_at": "2026-01-03T00:00:00Z", "additions": 10, "deletions": 2}
            return resp

        with patch.object(prs.github_client, "get", side_effect=fake_get) as mock_get:
            details = await prs.get_prs_between_dates("acme", "demo", "2026-01-01T00:00:00Z", "2026-02-01T00:00:00Z")

        # Should fetch only 1 search page (already >= 50 items) + 50 PR details = 51 calls
        search_calls = [c for c in mock_get.call_args_list if c.args[0] == "/search/issues"]
        assert len(search_calls) == 1
        assert len(details) == 50
        assert details[0]["number"] == 1
        assert details[0]["merged_at"] == "2026-01-03T00:00:00Z"
