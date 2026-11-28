from datetime import datetime, timedelta, timezone
from contextlib import closing
import json
import httpx
import pytest
from dorkintel import providers
from dorkintel.service import Service
from dorkintel import ledger


@pytest.fixture
def service(tmp_path, monkeypatch):
    scope = tmp_path / "scope.json"
    scope.write_text(json.dumps({"allowed_hosts": ["example.com"], "authorization_reference": "fixture",
        "expires_at": (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()}))
    monkeypatch.setattr(providers, "configured", lambda _: True)
    monkeypatch.setenv("DORKINTEL_DAILY_LIMIT", "2")
    monkeypatch.setenv("DORKINTEL_MONTHLY_LIMIT", "3")
    return Service(scope, tmp_path / "evidence.sqlite")


@pytest.mark.parametrize("rows, expected", [
    ([], "empty_unverified"),
    ([(1, "https://outside.example/doc")], "scope_mismatch"),
    ([(1, "http:///go/v1/broken")], "malformed_results"),
    ([(1, "https://example.com/doc")], "ok"),
    ([(1, "https://example.com/doc"), (2, "http:///go/v1/broken")], "partial"),
])
def test_quality(service, monkeypatch, rows, expected):
    monkeypatch.setattr(providers, "search", lambda *_: providers.SearchBatch(rows, "ok", len(rows)))
    result = service.execute("example.com", "documentation", "brave")
    assert result["status"] == expected
    assert result["schema"] == "dorkintel.evidence.v2"
    assert result["quality"]["examined"] == len(rows)
    assert service.get(result["id"]) == result
    assert service.usage()["daily_used"] == 1


def test_budget_across_instances(service, monkeypatch):
    monkeypatch.setenv("DORKINTEL_DAILY_LIMIT", "1")
    monkeypatch.setattr(providers, "search", lambda *_: providers.SearchBatch([], "ok", 0))
    service.execute("example.com", "documentation", "brave")
    other = Service(service.scope_path, service.db_path)
    with pytest.raises(ValueError, match="Daily"):
        other.execute("example.com", "documentation", "google")
    assert other.usage()["daily_used"] == 1


@pytest.mark.parametrize("reason,status", [("CAPTCHA", "captcha_required"),
    ("access denied", "access_denied"), ("too many requests", "rate_limited")])
def test_upstream_failure(monkeypatch, reason, status):
    monkeypatch.setenv("DORKINTEL_SEARXNG_PORT", "8888")
    reply = lambda req: httpx.Response(200, json={"results": [],
        "unresponsive_engines": [["duckduckgo", reason]]})
    with pytest.raises(providers.ProviderFailure) as exc:
        providers.search({"provider": "searxng_duckduckgo", "query": "site:example.com"}, 10,
                         transport=httpx.MockTransport(reply))
    assert exc.value.status == status


def test_failed_attempt_and_circuit(service, monkeypatch):
    def fail(*_):
        raise providers.ProviderFailure("rate_limited")
    monkeypatch.setattr(providers, "search", fail)
    result = service.execute("example.com", "documentation", "brave")
    assert result["status"] == "rate_limited"
    assert service.get(result["id"]) == result
    other = Service(service.scope_path, service.db_path)
    with pytest.raises(ValueError, match="circuit"):
        other.execute("example.com", "documentation", "brave")
    assert other.usage()["daily_used"] == 1
    assert other.usage()["providers"][0]["circuit_open"]


def test_reservation_survives_interruption(service):
    with closing(service.connect()) as db:
        ledger.reserve(db, "brave")
    assert service.usage()["daily_used"] == 1
    assert service.usage()["providers"][0]["last_status"] == "reserved"


def test_scope_change_discards_results(service, monkeypatch):
    def changed(*_):
        service.scope_path.write_text(service.scope_path.read_text()+"\n")
        return providers.SearchBatch([(1, "https://example.com/doc")], "ok", 1)
    monkeypatch.setattr(providers, "search", changed)
    result = service.execute("example.com", "documentation", "brave")
    assert result["status"] == "scope_changed"
    assert result["results"] == []
    assert service.get(result["id"]) is None
