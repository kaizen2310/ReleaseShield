import asyncio
from typing import Any, Dict, List
from app.github import commits, prs, releases
from app.github.cache import GitHubCache


class GitHubService:
    @staticmethod
    async def get_release_data(
        owner: str,
        repo: str,
        tag: str,
        use_cache: bool = True,
    ) -> Dict[str, Any]:
        # Single cached/API fetch of releases resolves both target_release and previous_release
        all_releases = await releases.get_all_releases(owner, repo, limit=100, use_cache=use_cache)
        target_release, previous_release = releases.find_target_and_previous_release(all_releases, tag)

        if target_release is None:
            target_release = await releases.get_release_by_tag(owner, repo, tag)
        elif GitHubCache.get(owner, repo, f"/repos/{owner}/{repo}/releases/tags/{tag}") is None:
            GitHubCache.set(owner, repo, f"/repos/{owner}/{repo}/releases/tags/{tag}", target_release)

        if not previous_release:
            raise ValueError("Could not determine a previous release to establish a baseline.")

        previous_tag = previous_release["tag_name"]
        target_date = target_release.get("published_at") or target_release.get("created_at")
        previous_date = previous_release.get("published_at") or previous_release.get("created_at")

        async def _safe_get_prs() -> List[Dict[str, Any]]:
            if not (target_date and previous_date):
                return []
            try:
                return await prs.get_prs_between_dates(owner, repo, previous_date, target_date)
            except Exception:
                return []

        comparison, pull_requests = await asyncio.gather(
            commits.compare_commits(owner, repo, previous_tag, tag),
            _safe_get_prs(),
        )

        return {
            "repository": f"{owner}/{repo}",
            "target_release": target_release,
            "previous_release": previous_release,
            "comparison": comparison,
            "pull_requests": pull_requests,
        }
