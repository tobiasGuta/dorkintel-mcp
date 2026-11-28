"""Durable per-database request accounting; reservations precede network I/O."""
from datetime import datetime, timezone
import os
import time
import uuid

BLOCK_SECONDS = {
    "access_denied": 86400, "captcha_required": 86400,
    "rate_limited": 3600, "timeout": 60, "provider_unavailable": 60,
    "provider_error": 60, "malformed_response": 300,
    "scope_mismatch": 300, "malformed_results": 300,
}


def limits():
    daily = int(os.getenv("DORKINTEL_DAILY_LIMIT", "20"))
    monthly = int(os.getenv("DORKINTEL_MONTHLY_LIMIT", "200"))
    if not (1 <= daily <= 1000 and 1 <= monthly <= 10000 and daily <= monthly):
        raise ValueError("Invalid request budget configuration")
    return daily, monthly


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS attempts (
        id TEXT PRIMARY KEY, provider TEXT NOT NULL, started REAL NOT NULL,
        day TEXT NOT NULL, month TEXT NOT NULL, status TEXT NOT NULL,
        blocked_until REAL NOT NULL DEFAULT 0, elapsed_ms INTEGER
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS attempts_day ON attempts(day)")
    db.execute("CREATE INDEX IF NOT EXISTS attempts_month ON attempts(month)")
    db.execute("CREATE INDEX IF NOT EXISTS attempts_provider ON attempts(provider, started)")
    db.commit()


def reserve(db, provider):
    daily, monthly = limits()
    # Serialize reservations across MCP processes sharing this database.
    db.execute("BEGIN IMMEDIATE")
    try:
        now = time.time()
        date = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
        if db.execute("SELECT COUNT(*) FROM attempts WHERE day=?", (date,)).fetchone()[0] >= daily:
            raise ValueError("Daily request budget exhausted")
        if db.execute("SELECT COUNT(*) FROM attempts WHERE month=?", (date[:7],)).fetchone()[0] >= monthly:
            raise ValueError("Monthly request budget exhausted")
        if db.execute("SELECT 1 FROM attempts WHERE provider=? AND blocked_until>? LIMIT 1",
                      (provider, now)).fetchone():
            raise ValueError("Provider circuit open")
        if db.execute("SELECT 1 FROM attempts WHERE provider=? AND started>? LIMIT 1",
                      (provider, now-2)).fetchone():
            raise ValueError("Provider cooldown: try again later")
        # A crashed or interrupted request still consumes a reservation.
        ident = str(uuid.uuid4())
        db.execute("INSERT INTO attempts VALUES (?, ?, ?, ?, ?, 'reserved', ?, NULL)",
                   (ident, provider, now, date, date[:7], now+120))
        db.commit()
        return ident
    except BaseException:
        db.rollback()
        raise


def finish(db, ident, status, elapsed_ms):
    db.execute("UPDATE attempts SET status=?, blocked_until=?, elapsed_ms=? WHERE id=?",
               (status, time.time()+BLOCK_SECONDS.get(status, 0), elapsed_ms, ident))


def snapshot(db):
    daily, monthly = limits()
    now = time.time()
    date = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
    # v0.1 databases have no ledger; do not create one in read-only mode.
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone()
    result = {"daily_limit": daily, "monthly_limit": monthly, "daily_used": 0,
              "monthly_used": 0, "accounting": "per_database_utc", "providers": []}
    if not exists:
        return result
    result["daily_used"] = db.execute("SELECT COUNT(*) FROM attempts WHERE day=?", (date,)).fetchone()[0]
    result["monthly_used"] = db.execute("SELECT COUNT(*) FROM attempts WHERE month=?", (date[:7],)).fetchone()[0]
    for provider, count, blocked in db.execute(
        "SELECT provider, COUNT(*), MAX(blocked_until) FROM attempts GROUP BY provider"):
        status, latency = db.execute(
            "SELECT status, elapsed_ms FROM attempts WHERE provider=? ORDER BY started DESC LIMIT 1",
            (provider,)).fetchone()
        result["providers"].append({"provider": provider, "attempts": count,
            "last_status": status, "last_elapsed_ms": latency,
            "circuit_open": blocked > now, "blocked_until_epoch": blocked if blocked > now else None})
    return result
