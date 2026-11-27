"""Bounded provider adapters; never fetch URLs returned by search."""
import json
import os
import httpx

MAX_BYTES = 2_000_000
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


def search(plan: dict, count: int, transport=None) -> tuple[list, str]:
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
    with httpx.Client(timeout=15, follow_redirects=False, trust_env=False,
                      transport=transport) as client:
        with client.stream(method, url, **kwargs) as response:
            response.raise_for_status()
            buffer = bytearray()
            for chunk in response.iter_bytes(chunk_size=65536):
                if len(buffer) + len(chunk) > MAX_BYTES:
                    raise ValueError("Provider response too large")
                buffer.extend(chunk)
    data = json.loads(buffer)
    if not isinstance(data, dict):
        raise ValueError("Malformed provider response")
    status = "ok"
    if provider == "brave":
        web = data.get("web", {})
        rows = web.get("results", []) if isinstance(web, dict) else None
        key = "url"
    elif provider == "google":
        rows, key = data.get("organic", []), "link"
        if "organic" not in data and "searchParameters" not in data:
            raise ValueError("Unexpected Serper response")
    else:
        rows, key = data.get("results"), "url"
        if data.get("unresponsive_engines"):
            status = "partial"
    if not isinstance(rows, list):
        raise ValueError("Malformed results")
    observations = []
    for rank, row in enumerate(rows[:100], 1):
        if not isinstance(row, dict):
            continue
        if provider in ENGINE:
            engines = row.get("engines", [])
            if not isinstance(engines, list) or ENGINE[provider] not in engines:
                status = "partial"
                continue
        observations.append((rank, row.get(key)))
    return observations, status
