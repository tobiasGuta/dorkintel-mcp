"""Bounded search execution and SQLite evidence history."""
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
import json
import os
import sqlite3
import time
import stat
import fcntl
from contextlib import contextmanager

from .core import Scope, compile_query, project_url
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

    @staticmethod
    def _check_private(st, directory=False):
        kind = stat.S_ISDIR if directory else stat.S_ISREG
        if not kind(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("Storage must be private, owned by operator, and regular")

    def _check_storage(self, create=False):
        if create:
            self.db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._check_private(self.db_path.parent.lstat(), directory=True)
        # Existing SQLite sidecars must also be private regular files.
        for suffix in ("", "-journal", "-wal", "-shm"):
            path = Path(str(self.db_path)+suffix)
            try:
                self._check_private(path.lstat())
            except FileNotFoundError:
                if not suffix and not create:
                    raise

    @contextmanager
    def _request_lock(self):
        # Separate flock from SQLite's own record locking; local Linux only.
        self._check_storage(create=True)
        path = Path(str(self.db_path)+".lock")
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            self._check_private(os.fstat(fd))
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError("Another search is in progress") from exc
            yield
        finally:
            os.close(fd)

    def connect(self, read=False):
        self._check_storage(create=not read)
        if read:
            return sqlite3.connect(self.db_path.absolute().as_uri() + "?mode=ro", uri=True)
        fd = os.open(self.db_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            self._check_private(os.fstat(fd))
        finally:
            os.close(fd)
        db = sqlite3.connect(self.db_path)
        try:
            db.execute("CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, ts TEXT NOT NULL, body TEXT NOT NULL)")
            ledger.initialize(db)
            return db
        except BaseException:
            db.close()
            raise

    def _scope_current(self, scope):
        try:
            return self.scope().digest == scope.digest
        except (ValueError, OSError):
            return False

    def execute(self, host, preset, provider, filetype="", max_results=10):
        if self.readonly:
            raise ValueError("Read-only profile cannot execute searches")
        if type(max_results) is not int or not 1 <= max_results <= 20:
            raise ValueError("max_results must be 1–20")
        scope = self.scope()
        plan = compile_query(scope, host, preset, provider, filetype)
        if not providers.configured(provider):
            raise ValueError("Provider not configured")
        with self.lock, self._request_lock(), closing(self.connect()) as db:
            scope.check_expiry()
            ident = ledger.reserve(db, provider)
            started = time.monotonic()
            rows, status = [], "provider_unavailable"
            upstream_rows = attribution_rejected = truncated = 0
            try:
                # Recheck the operator-controlled snapshot immediately before dispatch.
                if not self._scope_current(scope):
                    raise providers.ProviderFailure("scope_changed")
                batch = providers.search(plan, max_results)
                rows, status = batch.rows, batch.status
                upstream_rows, attribution_rejected, truncated = (
                    batch.upstream_rows, batch.attribution_rejected, batch.truncated)
            except (httpx.HTTPError, ValueError, OSError) as exc:
                status = providers.failure_status(exc)
            elapsed = round((time.monotonic()-started)*1000)
            observations, seen = [], set()
            counts = {"examined": len(rows), "malformed_or_unsafe": 0,
                      "scope_mismatch": 0, "duplicates": 0, "accepted": 0,
                      "beyond_limit": 0, "upstream_rows": upstream_rows,
                      "attribution_rejected": attribution_rejected, "truncated": truncated}
            # No stale-scope results are exposed or recorded.
            if not self._scope_current(scope):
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
                    else:
                        status = "empty_partial"
                elif counts["scope_mismatch"] or counts["malformed_or_unsafe"]:
                    status = "partial"
            if not self._scope_current(scope):
                status, observations = "scope_changed", []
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
            if status == "scope_changed" or not self._scope_current(scope):
                return {"status": "scope_changed", "id": ident, "results": []}
            return record

    def usage(self):
        if not self.db_path.exists():
            daily, monthly = ledger.limits()
            return {"daily_limit": daily, "monthly_limit": monthly, "daily_used": 0,
                    "monthly_used": 0, "accounting": "per_database_utc", "providers": []}
        with closing(self.connect(read=True)) as db:
            with db:
                db.execute("BEGIN")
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
        return records if self._scope_current(scope) else []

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
        return record if self._scope_current(scope) else None

    def compare(self, first_id, second_id):
        a, b = self.get(first_id), self.get(second_id)
        if a is None or b is None:
            raise ValueError("Evidence not available under current scope")
        if any(r.get("schema") != "dorkintel.evidence.v2" or not r.get("results") for r in (a,b)):
            raise ValueError("Compare only nonempty v2 observations")
        if a["status"] != "ok" or b["status"] != "ok":
            raise ValueError("Compare only successful non-partial observations")
        if any(a["plan"][key] != b["plan"][key] for key in ("host", "preset", "filetype")):
            raise ValueError("Compare matching search intents only")
        if a["plan"]["scope_digest"] != b["plan"]["scope_digest"] or self.scope().digest != a["plan"]["scope_digest"]:
            raise ValueError("Scope changed during comparison")
        left = {x["url_projection"] for x in a["results"]}
        right = {x["url_projection"] for x in b["results"]}
        return {"first": first_id, "second": second_id, "shared": sorted(left & right),
                "first_only": sorted(left - right), "second_only": sorted(right - left),
                "warning": "Index observations are not evidence of asset existence or removal."}
