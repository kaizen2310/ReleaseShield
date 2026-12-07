from typing import Dict, Any, List, Optional, Tuple
from app.github.client import github_client
from httpx import HTTPStatusError


async def get_repository(owner: str, repo: str) -> Dict[str, Any]:
    response = await github_client.get(f"/repos/{owner}/{repo}")
    return response.json()


async def get_release_by_tag(owner: str, repo: str, tag: str) -> Dict[str, Any]:
    try:
        response = await github_client.get(f"/repos/{owner}/{repo}/releases/tags/{tag}")
        return response.json()
    except HTTPStatusError as e:
        if e.response.status_code == 404:
            raise ValueError(f"Release or tag '{tag}' not found in {owner}/{repo}")
        raise


async def get_all_releases(owner: str, repo: str, limit: int = 30, use_cache: bool = True) -> list[Dict[str, Any]]:
    response = await github_client.get(
        f"/repos/{owner}/{repo}/releases",
        params={"per_page": min(limit, 100)},
        use_cache=use_cache,
    )
    return response.json()


def find_target_and_previous_release(
    releases_list: List[Dict[str, Any]], current_tag: str
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """
    Locate both the target release and the immediately preceding non-draft, non-prerelease
    from a single sorted releases list to avoid redundant network requests.
    """
    sorted_releases = sorted(
        releases_list,
        key=lambda x: x.get("published_at") or x.get("created_at", ""),
        reverse=True,
    )
    target: Optional[Dict[str, Any]] = None
    for r in sorted_releases:
        if target is None:
            if r.get("tag_name") == current_tag:
                target = r
            continue
        if not r.get("draft") and not r.get("prerelease"):
            return target, r
    return target, None


async def get_previous_release(owner: str, repo: str, current_tag: str) -> Optional[Dict[str, Any]]:
    releases_list = await get_all_releases(owner, repo, limit=100)
    _, prev = find_target_and_previous_release(releases_list, current_tag)
    return prev
