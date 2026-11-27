from datetime import datetime, timedelta, timezone
import json
import pytest
from dorkintel.core import Scope, compile_query, project_url, host_name


@pytest.fixture
def scope(tmp_path):
    p = tmp_path / "scope.json"
    p.write_text(json.dumps({
        "allowed_hosts": ["example.com", "docs.example.com", "blocked.example.com"],
        "excluded_hosts": ["blocked.example.com"],
        "authorization_reference": "offline fixture",
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    }))
    return Scope.load(p)


@pytest.mark.parametrize("host", ["example.com.evil.org", "evil-example.com",
    "blocked.example.com", "other.example.com", "*.example.com", "example.com:443",
    "example.com OR site:evil.org", "https://example.com", "127.0.0.1"])
def test_scope_rejects(scope, host):
    with pytest.raises(ValueError):
        compile_query(scope, host, "documentation", "brave")


def test_compiler(scope):
    plan = compile_query(scope, "EXAMPLE.COM", "documentation", "brave", "pdf")
    assert plan["query"] == 'site:example.com "documentation" filetype:pdf'
    with pytest.raises(ValueError):
        compile_query(scope, "example.com", "documentation", "searxng_bing", "pdf")
    with pytest.raises(ValueError):
        compile_query(scope, "example.com", 'documentation OR site:evil.org', "brave")


@pytest.mark.parametrize("url", ["https://example.com.evil.org/doc",
    "https://example.com@evil.org/doc", "https://evil.org@example.com/doc",
    "https://example.com:8443/doc", "https://other.example.com/doc",
    "https://example.com\\@evil.org/doc", "javascript:alert(1)",
    "https://example.com./doc", "https://example.com/%0a"])
def test_url_rejection(scope, url):
    if url.endswith("/%0a"):
        # Encoded path data is opaque and never fetched or decoded.
        assert project_url(url, scope, "example.com") == url
    else:
        assert project_url(url, scope, "example.com") is None


def test_projection(scope):
    assert project_url("https://EXAMPLE.COM:443/doc?id=private#x", scope, "example.com") == "https://example.com/doc"


def test_expiry(tmp_path):
    p = tmp_path / "scope.json"
    p.write_text(json.dumps({"allowed_hosts": ["example.com"],
        "authorization_reference": "fixture", "expires_at": "2000-01-01T00:00:00Z"}))
    with pytest.raises(ValueError, match="expired"):
        Scope.load(p)
