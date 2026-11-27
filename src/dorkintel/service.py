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
from . import providers


class Service:
    def __init__(self, scope_path: Path, db_path: Path, readonly: bool = False):
        self.scope_path, self.db_path = scope_path, db_path
        self.readonly = readonly
        self.lock = Lock()
        self.last = {}
        self.requests = 0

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
        with self.lock:
            if self.requests >= 50:
                raise ValueError("Process request budget exhausted")
            if time.monotonic() - self.last.get(provider, -100) < 2:
                raise ValueError("Provider cooldown: try again later")
            # Validate storage before spending provider credits.
            with self.connect() as db:
                scope.check_expiry()
                self.last[provider] = time.monotonic()
                self.requests += 1
                rows, status = providers.search(plan, max_results)
                observations, seen = [], set()
                for rank, raw in rows:
                    url = project_url(raw, scope, plan["host"])
                    if url is None or url in seen:
                        continue
                    seen.add(url)
                    observations.append({"url_projection": url, "provider_rank": rank,
                                         "verification": "unverified_index_observation"})
                    if len(observations) == max_results:
                        break
                record = {"id": str(uuid.uuid4()), "timestamp": datetime.now(timezone.utc).isoformat(),
                          "schema": "dorkintel.evidence.v1", "plan": plan, "status": status,
                          "target_contacted_by_dorkintel": False, "results": observations,
                          "raw_rows_examined": len(rows), "url_projection": "query_and_fragment_removed"}
                db.execute("INSERT INTO evidence VALUES (?, ?, ?)",
                           (record["id"], record["timestamp"], json.dumps(record)))
                return record

    def history(self, limit=20):
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("limit must be 1–100")
        scope = self.scope()
        if not self.db_path.exists():
            return []
        records = []
        with self.connect(read=True) as db:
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
        with self.connect(read=True) as db:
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
        if any(a["plan"][key] != b["plan"][key] for key in ("host", "preset", "filetype")):
            raise ValueError("Compare matching search intents only")
        left = {x["url_projection"] for x in a["results"]}
        right = {x["url_projection"] for x in b["results"]}
        return {"first": first_id, "second": second_id, "shared": sorted(left & right),
                "first_only": sorted(left - right), "second_only": sorted(right - left),
                "warning": "Index observations are not evidence of asset existence or removal."}
