import hashlib
import json
import os
import re
from typing import Any, Dict, Optional

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\s]+')


class GitHubCache:
    CACHE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../data/raw/github"))

    @staticmethod
    def _get_filename(owner: str, repo: str, endpoint: str) -> str:
        # Preserve legacy naming for clean /repos/... endpoints so existing cached files stay valid
        safe_endpoint = endpoint.replace("/", "_").replace("?", "_").replace("=", "_")
        if _INVALID_FILENAME_CHARS.search(safe_endpoint):
            sanitized = _INVALID_FILENAME_CHARS.sub("_", safe_endpoint)
            if len(sanitized) > 100:
                digest = hashlib.sha256(endpoint.encode("utf-8")).hexdigest()[:16]
                sanitized = f"{sanitized[:72]}_{digest}"
            safe_endpoint = sanitized
        elif len(safe_endpoint) > 140:
            digest = hashlib.sha256(endpoint.encode("utf-8")).hexdigest()[:16]
            safe_endpoint = f"{safe_endpoint[:110]}_{digest}"

        safe_owner = _INVALID_FILENAME_CHARS.sub("_", owner)
        safe_repo = _INVALID_FILENAME_CHARS.sub("_", repo)
        return os.path.join(GitHubCache.CACHE_DIR, f"{safe_owner}_{safe_repo}_{safe_endpoint}.json")

    @staticmethod
    def get(owner: str, repo: str, endpoint: str) -> Optional[Dict[str, Any]]:
        filename = GitHubCache._get_filename(owner, repo, endpoint)
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return None

    @staticmethod
    def set(owner: str, repo: str, endpoint: str, data: Any):
        os.makedirs(GitHubCache.CACHE_DIR, exist_ok=True)
        filename = GitHubCache._get_filename(owner, repo, endpoint)
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: failed to write cache for {endpoint}: {e}")
