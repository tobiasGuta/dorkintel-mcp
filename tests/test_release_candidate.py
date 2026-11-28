"""Offline release-candidate regression tests."""
import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import multiprocessing as mp
import os
import sqlite3
import time

import httpx
import pytest
from dorkintel import ledger, providers
from dorkintel.core import Scope
from dorkintel.service import Service


@pytest.fixture
def service(tmp_path, monkeypatch):
    path = tmp_path / "scope.json"
    path.write_text(json.dumps({"allowed_hosts": ["example.com"],
        "authorization_reference": "test fixture",
        "expires_at": (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()}))
    monkeypatch.setattr(providers, "configured", lambda _: True)
    monkeypatch.setenv("DORKINTEL_DAILY_LIMIT", "1")
    monkeypatch.setenv("DORKINTEL_MONTHLY_LIMIT", "3")
    return Service(path, tmp_path / "private" / "evidence.sqlite")


@pytest.mark.parametrize("value", [None, 123, [], "invalid"])
def test_bad_expiry(service, value):
    data = json.loads(service.scope_path.read_text())
    data["expires_at"] = value
    service.scope_path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        Scope.load(service.scope_path)


def test_scope_size(service):
    service.scope_path.write_bytes(b" " * 65537)
    with pytest.raises(ValueError, match="large"):
        Scope.load(service.scope_path)


def test_revocation_during_projection(service, monkeypatch):
    import dorkintel.service as module
    original = module.project_url
    def project(raw, scope, host):
        result = original(raw, scope, host)
        service.scope_path.write_text("{}")
        return result
    monkeypatch.setattr(module, "project_url", project)
    monkeypatch.setattr(providers, "search", lambda *_:
        providers.SearchBatch([(1, "https://example.com/doc")], "ok", 1))
    result = service.execute("example.com", "documentation", "brave")
    assert result["status"] == "scope_changed"
    assert result["results"] == []
    with closing(service.connect(read=True)) as db:
        assert db.execute("SELECT count(*) FROM evidence").fetchone()[0] == 0


def test_storage_permissions(service):
    with closing(service.connect()):
        pass
    service.db_path.chmod(0o644)
    for read in (True, False):
        with pytest.raises(ValueError, match="private"):
            service.connect(read=read)


def test_sidecar_permissions(service):
    with closing(service.connect()):
        pass
    sidecar = service.db_path.with_name(service.db_path.name+"-wal")
    sidecar.write_text("not a real wal")
    sidecar.chmod(0o644)
    with pytest.raises(ValueError, match="private"):
        service.connect(read=True)


def test_symlink_rejected(service):
    with closing(service.connect()):
        pass
    real = service.db_path.with_name("real.sqlite")
    service.db_path.rename(real)
    service.db_path.symlink_to(real)
    with pytest.raises(ValueError, match="private"):
        service.connect(read=True)


def test_deadline(monkeypatch):
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "fixture")
    monkeypatch.setattr(providers, "REQUEST_DEADLINE", 0.02)
    async def slow(request):
        await asyncio.sleep(1)
        return httpx.Response(200, json={"web": {"results": []}})
    with pytest.raises(providers.ProviderFailure) as exc:
        providers.search({"provider": "brave", "query": "site:example.com"}, 10,
                         transport=httpx.MockTransport(slow))
    assert exc.value.status == "timeout"


def test_truncated_and_attribution(monkeypatch):
    monkeypatch.setenv("DORKINTEL_SEARXNG_PORT", "8888")
    rows = [{"url": "https://example.com/doc", "engines": ["google"]}] * 101
    reply = lambda req: httpx.Response(200, json={"results": rows})
    batch = providers.search({"provider": "searxng_bing", "query": "site:example.com"}, 10,
                             transport=httpx.MockTransport(reply))
    assert batch.status == "partial"
    assert batch.upstream_rows == 101
    assert batch.attribution_rejected == 100
    assert batch.truncated == 1


def test_empty_partial(service, monkeypatch):
    monkeypatch.setattr(providers, "search", lambda *_: providers.SearchBatch([], "partial", 10, 10))
    result = service.execute("example.com", "documentation", "brave")
    assert result["status"] == "empty_partial"
    assert result["quality"]["attribution_rejected"] == 10


def test_legacy_compare(service):
    with closing(service.connect()) as db:
        record = {"id": "legacy", "schema": "dorkintel.evidence.v1", "status": "ok",
                  "plan": service.preview("example.com", "documentation", "brave"),
                  "results": [{"url_projection": "https://example.com/doc"}]}
        with db:
            db.execute("INSERT INTO evidence VALUES (?, ?, ?)", ("legacy", "2026-01-01", json.dumps(record)))
    assert service.get("legacy") == record
    with pytest.raises(ValueError, match="v2"):
        service.compare("legacy", "legacy")


def _reserve(path, gate, queue, provider):
    db = sqlite3.connect(path, timeout=5)
    try:
        gate.wait(10)
        try:
            ledger.reserve(db, provider)
            queue.put("reserved")
        except ValueError as exc:
            queue.put(str(exc))
    finally:
        db.close()


def test_concurrent_reservations(service):
    with closing(service.connect()):
        pass
    ctx = mp.get_context("spawn")
    gate, queue = ctx.Event(), ctx.Queue()
    children = [ctx.Process(target=_reserve, args=(service.db_path, gate, queue, p))
                for p in ("brave", "google")]
    try:
        for child in children:
            child.start()
        gate.set()
        results = [queue.get(timeout=15) for _ in children]
        assert sorted(results) == ["Daily request budget exhausted", "reserved"]
        assert service.usage()["daily_used"] == 1
    finally:
        for child in children:
            child.join(timeout=5)
            if child.is_alive():
                child.terminate()
                child.join()
        queue.close()


def test_shared_request_lock(service):
    other = Service(service.scope_path, service.db_path)
    with service._request_lock():
        with pytest.raises(ValueError, match="in progress"):
            with other._request_lock():
                pass


def test_utc_rollover(service, monkeypatch):
    now = datetime(2026, 11, 30, 23, 59, tzinfo=timezone.utc).timestamp()
    monkeypatch.setattr(ledger.time, "time", lambda: now)
    with closing(service.connect()) as db:
        ledger.reserve(db, "brave")
        with pytest.raises(ValueError, match="Daily"):
            ledger.reserve(db, "google")
        now += 120
        ledger.reserve(db, "google")
        result = ledger.snapshot(db)
        assert result["daily_used"] == 1
        assert result["monthly_used"] == 1
