import asyncio
import httpx
from typing import Any, Dict, List, Optional
from app.config import settings


class _MockResponse:
    def __init__(self, data: Any, cached_headers: Dict[str, Any]):
        self.data = data
        self.headers = cached_headers

    def json(self) -> Any:
        return self.data


class GitHubClient:
    def __init__(self):
        self.base_url = "https://api.github.com"
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if settings.GITHUB_TOKEN:
            self.headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
        # Loop-scoped pooled AsyncClient map so Keep-Alive sockets are reused within a loop
        # without leaking closed clients across pytest event loops.
        self._clients: Dict[int, httpx.AsyncClient] = {}

    def _get_client(self) -> httpx.AsyncClient:
        loop_id = id(asyncio.get_running_loop())
        client = self._clients.get(loop_id)
        if client is None or client.is_closed:
            headers = dict(self.headers)
            if settings.GITHUB_TOKEN and "Authorization" not in headers:
                headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
            client = httpx.AsyncClient(
                headers=headers,
                base_url=self.base_url,
                follow_redirects=True,
                timeout=httpx.Timeout(15.0, connect=5.0),
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            )
            self._clients[loop_id] = client
            if len(self._clients) > 8:
                stale_ids = [k for k, c in self._clients.items() if k != loop_id and c.is_closed]
                for k in stale_ids:
                    self._clients.pop(k, None)
        return client

    async def _request(self, method: str, endpoint: str, params: Optional[Dict[str, Any]] = None) -> httpx.Response:
        client = self._get_client()
        response = await client.request(method, endpoint, params=params)
        response.raise_for_status()
        return response

    async def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        use_cache: bool = True,
        save_headers: bool = True,
    ) -> httpx.Response:
        from app.github.cache import GitHubCache

        parts = endpoint.strip("/").split("/")
        owner, repo = ("unknown", "unknown")
        if len(parts) >= 3 and parts[0] == "repos":
            owner, repo = parts[1], parts[2]

        cache_key = endpoint
        if params:
            cache_key += "?" + "&".join([f"{k}={v}" for k, v in params.items()])

        if use_cache:
            cached_data = GitHubCache.get(owner, repo, cache_key)
            if cached_data is not None:
                cached_headers_dict = (
                    GitHubCache.get(owner, repo, cache_key + "_headers") or {}
                    if save_headers
                    else {}
                )
                return _MockResponse(cached_data, cached_headers_dict)

        response = await self._request("GET", endpoint, params)
        data = response.json()

        if use_cache:
            GitHubCache.set(owner, repo, cache_key, data)
            if save_headers:
                GitHubCache.set(owner, repo, cache_key + "_headers", dict(response.headers))

        return response

    async def get_paginated(self, endpoint: str, params: Optional[Dict[str, Any]] = None, max_pages: int = 5) -> List[Dict[str, Any]]:
        results = []
        current_page = 1

        if not params:
            params = {}

        params["per_page"] = 100

        while current_page <= max_pages:
            params["page"] = current_page
            try:
                response = await self.get(endpoint, params)
                data = response.json()

                if not data:
                    break

                results.extend(data)

                if "next" not in response.headers.get("Link", ""):
                    break

                current_page += 1
            except httpx.HTTPError:
                break

        return results


github_client = GitHubClient()
