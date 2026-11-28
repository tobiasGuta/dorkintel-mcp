"""Bounded search execution and SQLite evidence history."""
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
import json
import os
import sqlite3
import time
import uuid

from .core import Scope, PROVIDERS, compile_query, project_url
from . import providers, ledger
from contextlib import closing
import httpx
from urllib.parse import urlsplit


class Service:
    def __init__(self, scope_path: Path, db_path: Path, readonly: bool = False):
        self.scope_path, self.db_path = scope_path, db_path
        self.readonly = readonly
        self.lock = Lock()

    def scope(self):
        return Scope.load(self.scope_path)

    def preview(self, host, preset, provider, filetype=""):
        return compile_query(self.scope(), host, preset, provider, filetype)

    def connect(self, read=False):
        if read:
            return sqlite3.connect(self.db_path.resolve().as_uri() + "?mode=ro", uri=True)
        self.db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Private directory and file, including on first creation.
        fd = os.open(self.db_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        if self.db_path.stat().st_mode & 0o077:
            raise ValueError("Database permissions must be 0600")
        db = sqlite3.connect(self.db_path)
        db.execute("CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, ts TEXT NOT NULL, body TEXT NOT NULL)")
        ledger.initialize(db)
        return db

    def execute(self, host, preset, provider, filetype="", max_results=10):
        if self.readonly:
            raise ValueError("Read-only profile cannot execute searches")
        if type(max_results) is not int or not 1 <= max_results <= 20:
            raise ValueError("max_results must be 1–20")
        scope = self.scope()
        plan = compile_query(scope, host, preset, provider, filetype)
        if not providers.configured(provider):
            raise ValueError("Provider not configured")
        with self.lock, closing(self.connect()) as db:
            scope.check_expiry()
            ident = ledger.reserve(db, provider)
            started = time.monotonic()
            rows, status = [], "provider_unavailable"
            try:
                # Recheck the operator-controlled snapshot immediately before dispatch.
                if self.scope().digest != scope.digest:
                    raise providers.ProviderFailure("scope_changed")
                rows, status = providers.search(plan, max_results)
            except (httpx.HTTPError, ValueError, OSError) as exc:
                status = providers.failure_status(exc)
            elapsed = round((time.monotonic()-started)*1000)
            observations, seen = [], set()
            counts = {"examined": len(rows), "malformed_or_unsafe": 0,
                      "scope_mismatch": 0, "duplicates": 0, "accepted": 0,
                      "beyond_limit": 0}
            # No stale-scope results are exposed or recorded.
            try:
                if self.scope().digest != scope.digest:
                    status = "scope_changed"
            except (ValueError, OSError, KeyError, TypeError):
                status = "scope_changed"
            if status in ("ok", "partial"):
                for rank, raw in rows:
                    projected = project_url(raw, scope, plan["host"])
                    if projected is None:
                        try:
                            h = urlsplit(raw).hostname if isinstance(raw, str) else None
                        except ValueError:
                            h = None
                        bucket = ("scope_mismatch" if h and h != plan["host"] else
                                  "malformed_or_unsafe")
                        counts[bucket] += 1
                    elif projected in seen:
                        counts["duplicates"] += 1
                    else:
                        seen.add(projected)
                        if len(observations) >= max_results:
                            counts["beyond_limit"] += 1
                        else:
                            observations.append({"url_projection": projected, "provider_rank": rank,
                                                 "verification": "unverified_index_observation"})
                counts["accepted"] = len(observations)
                if not observations:
                    if counts["scope_mismatch"]:
                        status = "scope_mismatch"
                    elif counts["malformed_or_unsafe"]:
                        status = "malformed_results"
                    elif status == "ok":
                        status = "empty_unverified"
                elif counts["scope_mismatch"] or counts["malformed_or_unsafe"]:
                    status = "partial"
            record = {"id": ident, "timestamp": datetime.now(timezone.utc).isoformat(),
                      "schema": "dorkintel.evidence.v2", "plan": plan, "status": status,
                      "target_contacted_by_dorkintel": False, "results": observations,
                      "raw_rows_examined": len(rows), "quality": counts,
                      "elapsed_ms": elapsed, "url_projection": "query_and_fragment_removed"}
            with db:
                ledger.finish(db, ident, status, elapsed)
                # Store failures too, except revoked/expired scope observations.
                if status != "scope_changed":
                    db.execute("INSERT INTO evidence VALUES (?, ?, ?)",
                               (ident, record["timestamp"], json.dumps(record)))
            if status == "scope_changed":
                return {"status": status, "id": ident, "results": []}
            return record

    def usage(self):
        if not self.db_path.exists():
            daily, monthly = ledger.limits()
            return {"daily_limit": daily, "monthly_limit": monthly, "daily_used": 0,
                    "monthly_used": 0, "accounting": "per_database_utc", "providers": []}
        with closing(self.connect(read=True)) as db:
            return ledger.snapshot(db)

    def history(self, limit=20):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be 1–100")
        scope = self.scope()
        if not self.db_path.exists():
            return []
        records = []
        with closing(self.connect(read=True)) as db:
            for (body,) in db.execute("SELECT body FROM evidence ORDER BY ts DESC LIMIT 1000"):
                r = json.loads(body)
                if r["plan"]["scope_digest"] == scope.digest and scope.permits(r["plan"]["host"]):
                    records.append(r)
                if len(records) == limit:
                    break
        return records

    def get(self, evidence_id):
        scope = self.scope()
        if not self.db_path.exists():
            return None
        with closing(self.connect(read=True)) as db:
            row = db.execute("SELECT body FROM evidence WHERE id = ?", (evidence_id,)).fetchone()
        if row is None:
            return None
        record = json.loads(row[0])
        if record["plan"]["scope_digest"] != scope.digest or not scope.permits(record["plan"]["host"]):
            return None
        return record

    def compare(self, first_id, second_id):
        a, b = self.get(first_id), self.get(second_id)
        if a is None or b is None:
            raise ValueError("Evidence not available under current scope")
        if a["status"] != "ok" or b["status"] != "ok":
            raise ValueError("Compare only successful non-partial observations")
        if any(a["plan"][key] != b["plan"][key] for key in ("host", "preset", "filetype")):
            raise ValueError("Compare matching search intents only")
        left = {x["url_projection"] for x in a["results"]}
        right = {x["url_projection"] for x in b["results"]}
        return {"first": first_id, "second": second_id, "shared": sorted(left & right),
                "first_only": sorted(left - right), "second_only": sorted(right - left),
                "warning": "Index observations are not evidence of asset existence or removal."}
