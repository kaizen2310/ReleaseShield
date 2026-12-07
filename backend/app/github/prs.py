import asyncio
from typing import Any, Dict, List
from app.github.client import github_client

_MAX_PR_DETAILS = 50
_PR_CONCURRENCY = 15


async def get_prs_between_dates(owner: str, repo: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """
    Use GitHub Search API to find merged PRs between two dates, then fetch full PR
    details concurrently using bounded Keep-Alive requests.
    """
    query = f"repo:{owner}/{repo} is:pr is:merged merged:{start_date}..{end_date}"
    endpoint = "/search/issues"

    results: List[Dict[str, Any]] = []
    current_page = 1
    max_pages = 5

    while current_page <= max_pages and len(results) < _MAX_PR_DETAILS:
        try:
            response = await github_client.get(
                endpoint,
                {"q": query, "per_page": 100, "page": current_page},
            )
            data = response.json()

            items = data.get("items", [])
            if not items:
                break

            results.extend(items)

            if len(results) >= _MAX_PR_DETAILS or "next" not in response.headers.get("Link", ""):
                break

            current_page += 1
        except Exception:
            break

    candidates = results[:_MAX_PR_DETAILS]
    if not candidates:
        return []

    semaphore = asyncio.Semaphore(_PR_CONCURRENCY)

    async def _fetch_pr_detail(item: Dict[str, Any]) -> Dict[str, Any]:
        async with semaphore:
            try:
                pr_response = await github_client.get(
                    f"/repos/{owner}/{repo}/pulls/{item['number']}",
                    save_headers=False,
                )
                return pr_response.json()
            except Exception:
                # Fall back to Search issue summary (provides created_at/closed_at) on transient failure
                pr_meta = item.get("pull_request") or {}
                return {
                    "number": item.get("number"),
                    "created_at": item.get("created_at"),
                    "merged_at": pr_meta.get("merged_at") or item.get("closed_at"),
                    "additions": 0,
                    "deletions": 0,
                }

    pr_details = await asyncio.gather(*(_fetch_pr_detail(item) for item in candidates))
    return [pr for pr in pr_details if pr]
