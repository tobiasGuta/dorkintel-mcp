# Architecture and evidence

## Data flow

```text
Codex (execution)                 Gemini / Antigravity (read-only)
       | stdio                               | stdio
       v                                     v
  DorkIntel server                      DorkIntel server
       |                                     |
       +-- scope and fixed compiler ---------+
       |                                     |
       +-- per-db lock + reservation          |
       |       |                             |
       |       v                             |
       |  configured provider                |
       |       |                             |
       |  normalize / scope-check / dedupe   |
       v                                     v
       Private SQLite evidence + attempts ledger
```

The servers share local policy and database paths. No central service is required. The execution adapter runs through an AnyIO worker thread so its synchronous lock/SQLite lifecycle does not conflict with the async HTTP adapter. No result page is fetched.

## Scope and transport

The operator-managed scope contains allowed_hosts, excluded_hosts, authorization_reference and expires_at. Exact host matching and exclusions are applied to compilation and result projection. A SHA-256 digest of the raw policy bytes binds plans and evidence to that snapshot; even whitespace changes alter it. A scope assertion is not proof of permission. Scope is rechecked around dispatch, storage and return; this does not make revocation atomic or retract a query already sent.

Only provider endpoints are contacted: Brave HTTPS, Serper HTTPS or an explicitly configured loopback SearXNG port. The latter may query upstream engines. HTTP redirects and environment proxy inheritance are disabled. The adapter uses a cooperative 30-second async deadline, 15-second HTTPX timeout settings, 2 MB decoded response cap and 100-row processing cap. A stall outside the event loop can exceed the deadline. No automatic retries or provider fallback.

URL projection accepts HTTP(S), exact host, default port, ASCII and no userinfo. Query and fragment are removed; duplicates are collapsed by projected URL. Paths remain untrusted. Titles, snippets and raw response bodies are not stored in evidence.

## Evidence contract

dorkintel.evidence.v2 fields:

| Field | Meaning |
| --- | --- |
| id, timestamp | Reservation UUID and UTC record creation timestamp |
| schema | dorkintel.evidence.v2 |
| plan | host, provider, preset, query, scope_digest, operator_fidelity, filetype |
| status | Outcome classification |
| target_contacted_by_dorkintel | false; DorkIntel does not fetch target pages |
| results | Array of url_projection, provider_rank, verification |
| raw_rows_examined | Number of adapter observations passed to ingestion |
| quality | Counters described below |
| elapsed_ms | Rounded elapsed time around provider dispatch/response, not full client latency |
| url_projection | query_and_fragment_removed |

Each result carries verification=unverified_index_observation. Provider rank is the position in the upstream list before filtering, not a newly assigned rank. Export wraps the record in dorkintel.export.v1. Neither format establishes source authenticity, asset availability, vulnerability or completeness.

| Counter | Interpretation |
| --- | --- |
| upstream_rows | Rows reported by parsed provider list before adapter filtering |
| attribution_rejected | SearXNG rows missing requested engine attribution |
| truncated | Upstream rows beyond adapter cap |
| examined | Rows handed to local projection |
| malformed_or_unsafe | Invalid or unsafe projections not classified as host mismatch |
| scope_mismatch | Rejected projections classified as other host |
| duplicates | Repeated projections |
| accepted | Retained results |
| beyond_limit | Additional unique valid projections after requested result limit |

For normally processed successful/partial records, examined equals accepted plus malformed_or_unsafe, scope_mismatch, duplicates and beyond_limit. Upstream counts can be unknown in failure paths (represented as zero); do not treat failure counters as proof no rows existed. Revocation can suppress evidence entirely. Counters describe returned samples, not global search precision or recall.

## Status interpretation

| Status | Interpretation |
| --- | --- |
| ok | Nonempty accepted sample without detected partial ingestion |
| partial | Accepted observations with adapter/ingestion problems or truncation |
| empty_unverified | No accepted results in otherwise OK batch |
| empty_partial | No accepted results in partial batch |
| scope_mismatch / malformed_results | No accepted observations with mismatched or malformed rows |
| access_denied / captcha_required / rate_limited | Provider restriction; stop, do not bypass |
| timeout / provider_unavailable / provider_error / malformed_response | Provider or response failure |
| scope_changed | Snapshot became invalid/changed; observations withheld |
| error | Local policy or execution rejection, sanitized reason |

Some exceptional paths return a status object instead of an evidence record. Failures and interrupted reservations may count without a retrievable record; scope_changed records are not intentionally inserted. A scope change after insertion may leave inaccessible historical bytes. Empty/partial results are never proof of absence. The reported Phase A PDF result remains inconclusive.

## Persistence and accounting

The database contains evidence JSON and an attempts ledger. A private operator-owned directory, regular private files and SQLite sidecars are checked; a Linux nonblocking per-database flock guards cooperating writers. Reservations use BEGIN IMMEDIATE and precede provider calls. Daily and monthly usage count attempts by UTC calendar date/month across providers sharing that database, not across all API clients/accounts. Provider attempts in get_usage are lifetime counts in the database. Failed and interrupted attempts count. Read-only access does not initialize a missing ledger; old v1 records remain readable under the original scope but cannot be compared.

The default budgets are 20/day and 200/month; valid settings are 1–1000/day and 1–10000/month with daily <= monthly. The per-provider start-time cooldown is two seconds. Failure blocks: 24h access denial/CAPTCHA, 1h rate limit, 5 min malformed response/scope mismatch/malformed results, 1 min timeout/unavailable/provider error. An interrupted reservation initially blocks its provider for 120 seconds. Do not remove lock or ledger files to evade limits. The OS account and parent filesystem are trusted; no hostile-local-user containment is claimed.
