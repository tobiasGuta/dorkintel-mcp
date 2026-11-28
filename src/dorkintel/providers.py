"""Bounded provider adapters; never fetch URLs returned by search."""
import asyncio
from dataclasses import dataclass
import json
import os
import httpx


class ProviderFailure(ValueError):
    def __init__(self, status):
        super().__init__(status)
        self.status = status


def failure_status(exc):
    if isinstance(exc, ProviderFailure):
        return exc.status
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return {401: 'access_denied', 403: 'access_denied', 429: 'rate_limited'}.get(code, 'provider_error')
    if isinstance(exc, httpx.TimeoutException):
        return 'timeout'
    if isinstance(exc, httpx.HTTPError):
        return 'provider_unavailable'
    return 'malformed_response'


MAX_BYTES = 2_000_000
REQUEST_DEADLINE = 30.0


@dataclass
class SearchBatch:
    rows: list
    status: str
    upstream_rows: int
    attribution_rejected: int = 0
    truncated: int = 0

ENGINE = {
    "searxng_google": "google", "searxng_bing": "bing",
    "searxng_duckduckgo": "duckduckgo", "searxng_brave": "brave",
}


def configured(provider: str) -> bool:
    if provider == "brave":
        return bool(os.getenv("BRAVE_SEARCH_API_KEY"))
    if provider == "google":
        return bool(os.getenv("SERPER_API_KEY"))
    return provider in ENGINE and bool(os.getenv("DORKINTEL_SEARXNG_PORT"))


async def _search(plan: dict, count: int, transport=None) -> SearchBatch:
    provider, query = plan["provider"], plan["query"]
    if not configured(provider):
        raise ValueError("Provider not configured")
    if provider == "brave":
        method, url = "GET", "https://api.search.brave.com/res/v1/web/search"
        kwargs = {"params": {"q": query, "count": count, "safesearch": "strict",
                             "spellcheck": 0},
                  "headers": {"X-Subscription-Token": os.environ["BRAVE_SEARCH_API_KEY"]}}
    elif provider == "google":
        method, url = "POST", "https://google.serper.dev/search"
        kwargs = {"json": {"q": query, "num": count},
                  "headers": {"X-API-KEY": os.environ["SERPER_API_KEY"]}}
    else:
        port = int(os.environ["DORKINTEL_SEARXNG_PORT"])
        if not 1 <= port <= 65535:
            raise ValueError("Invalid local SearXNG port")
        method, url = "GET", f"http://127.0.0.1:{port}/search"
        kwargs = {"params": {"q": query, "format": "json", "engines": ENGINE[provider],
                             "categories": "general", "safesearch": 2}}
    # Disable proxy environment inheritance and redirects to avoid key leakage.
    async with asyncio.timeout(REQUEST_DEADLINE):
        async with httpx.AsyncClient(timeout=15, follow_redirects=False, trust_env=False,
                                     transport=transport) as client:
            async with client.stream(method, url, **kwargs) as response:
                response.raise_for_status()
                buffer = bytearray()
                async for chunk in response.aiter_bytes(chunk_size=65536):
                    if len(buffer) + len(chunk) > MAX_BYTES:
                        raise ProviderFailure("malformed_response")
                    buffer.extend(chunk)
    try:
        data = json.loads(buffer)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ProviderFailure("malformed_response") from exc
    if not isinstance(data, dict):
        raise ValueError("Malformed provider response")
    status = "ok"
    if provider == "brave":
        web = data.get("web")
        if web is None and data.get("type") == "search":
            web = {}
        rows = web.get("results", []) if isinstance(web, dict) else None
        key = "url"
    elif provider == "google":
        rows, key = data.get("organic", []), "link"
        if "organic" not in data and "searchParameters" not in data:
            raise ValueError("Unexpected Serper response")
    else:
        rows, key = data.get("results"), "url"
        failures = data.get("unresponsive_engines", [])
        if not isinstance(failures, list) or any(not isinstance(x, (list, tuple)) or len(x) < 2 for x in failures):
            raise ProviderFailure("malformed_response")
        for failure in failures:
            if isinstance(failure, (list, tuple)) and len(failure) >= 2 and failure[0] == ENGINE[provider]:
                reason = str(failure[1]).lower()
                if "captcha" in reason:
                    raise ProviderFailure("captcha_required")
                if "denied" in reason or "forbidden" in reason:
                    raise ProviderFailure("access_denied")
                if "too many requests" in reason or "rate limit" in reason:
                    raise ProviderFailure("rate_limited")
                if "timeout" in reason:
                    raise ProviderFailure("timeout")
                raise ProviderFailure("provider_unavailable")
        if failures:
            status = "partial"
    if not isinstance(rows, list):
        raise ValueError("Malformed results")
    observations = []
    attribution_rejected = 0
    truncated = max(0, len(rows)-100)
    if truncated:
        status = "partial"
    for rank, row in enumerate(rows[:100], 1):
        if not isinstance(row, dict):
            status = 'partial'
            observations.append((rank, None))
            continue
        if provider in ENGINE:
            engines = row.get("engines", [])
            if not isinstance(engines, list) or ENGINE[provider] not in engines:
                status = "partial"
                attribution_rejected += 1
                continue
        observations.append((rank, row.get(key)))
    return SearchBatch(observations, status, len(rows), attribution_rejected, truncated)


def search(plan: dict, count: int, transport=None) -> SearchBatch:
    """Synchronous entry point for MCP worker threads; no automatic retry."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Synchronous provider adapter requires a worker thread")
    try:
        return asyncio.run(_search(plan, count, transport))
    except TimeoutError as exc:
        raise ProviderFailure("timeout") from exc

