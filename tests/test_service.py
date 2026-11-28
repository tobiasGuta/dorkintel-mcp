from datetime import datetime, timedelta, timezone
import json
import pytest
from dorkintel.service import Service
from dorkintel import providers


def test_evidence_and_readonly(tmp_path, monkeypatch):
    scope = tmp_path / "scope.json"
    scope.write_text(json.dumps({"allowed_hosts": ["example.com"],
        "authorization_reference": "offline test",
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}))
    db = tmp_path / "private" / "evidence.sqlite"
    monkeypatch.setattr(providers, "configured", lambda _: True)
    monkeypatch.setattr(providers, "search", lambda *_: providers.SearchBatch([
        (1, "https://example.com/doc?a=1"),
        (2, "https://example.com/doc?a=2"),
        (3, "https://evil.example/doc"),
    ], "ok", 3))
    writer = Service(scope, db)
    result = writer.execute("example.com", "documentation", "brave")
    assert result["results"] == [{"url_projection": "https://example.com/doc",
        "provider_rank": 1, "verification": "unverified_index_observation"}]
    assert not result["target_contacted_by_dorkintel"]
    reader = Service(scope, db, readonly=True)
    assert reader.get(result["id"]) == result
    assert reader.history() == [result]
    assert result["status"] == "partial"
    assert result["quality"]["scope_mismatch"] == 1
    with pytest.raises(ValueError, match="successful"):
        reader.compare(result["id"], result["id"])
    with pytest.raises(ValueError, match="Read-only"):
        reader.execute("example.com", "documentation", "brave")
    with pytest.raises(ValueError, match="cooldown"):
        writer.execute("example.com", "documentation", "brave")
    scope.write_text(scope.read_text() + "\n")
    assert reader.get(result["id"]) is None
