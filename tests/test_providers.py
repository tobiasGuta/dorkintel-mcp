import httpx
import pytest
from dorkintel.providers import search


def test_brave_adapter(monkeypatch):
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "fixture-key")
    def reply(request):
        assert request.url.host == "api.search.brave.com"
        assert request.headers["X-Subscription-Token"] == "fixture-key"
        assert request.url.params["q"] == "site:example.com"
        return httpx.Response(200, json={"web": {"results": [{"url": "https://example.com/docs"}]}})
    batch = search({"provider": "brave", "query": "site:example.com"}, 10,
                          transport=httpx.MockTransport(reply))
    assert batch.rows == [(1, "https://example.com/docs")]
    assert batch.status == "ok"


def test_google_adapter(monkeypatch):
    monkeypatch.setenv("SERPER_API_KEY", "fixture")
    def reply(request):
        assert request.method == "POST"
        assert request.url.host == "google.serper.dev"
        return httpx.Response(200, json={"organic": [{"link": "https://example.com/"}]})
    assert search({"provider": "google", "query": "site:example.com"}, 10,
                  transport=httpx.MockTransport(reply)).rows == [(1, "https://example.com/")]


def test_searxng_attribution(monkeypatch):
    monkeypatch.setenv("DORKINTEL_SEARXNG_PORT", "8888")
    def reply(request):
        assert request.url.host == "127.0.0.1"
        assert request.url.params["engines"] == "bing"
        return httpx.Response(200, json={"results": [
            {"url": "https://example.com/a", "engines": ["google"]},
            {"url": "https://example.com/b", "engines": ["bing"]}]})
    batch = search({"provider": "searxng_bing", "query": "site:example.com"}, 10,
                          transport=httpx.MockTransport(reply))
    assert batch.rows == [(2, "https://example.com/b")]
    assert batch.status == "partial"
    assert batch.upstream_rows == 2
    assert batch.attribution_rejected == 1


def test_redirect_not_followed(monkeypatch):
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "fixture")
    calls = []
    def reply(request):
        calls.append(request.url.host)
        return httpx.Response(302, headers={"Location": "https://example.com"})
    with pytest.raises(httpx.HTTPStatusError):
        search({"provider": "brave", "query": "site:example.com"}, 10,
               transport=httpx.MockTransport(reply))
    assert calls == ["api.search.brave.com"]
