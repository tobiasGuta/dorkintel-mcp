# Preliminary source review — v0.2

Reviewed source commit `1627c698a797d5908b6d0d1fdb429ce12b367798`: core.py, providers.py, service.py, ledger.py and server.py. Manual review only; not an independent penetration test. Findings are open and are not demonstrated exploits.

## High-priority release blockers

1. **Scope lifecycle and invalid config.** Scope.load assumes expires_at is a string and reads the entire file before checking size. Missing or mistyped expiry can raise unexpected exceptions. A malformed configuration during the pre-dispatch recheck can leave a reserved ledger entry. Normalize configuration errors, bound reads, revalidate scope immediately before persistence/return, and test changes during result processing. A local file recheck cannot provide atomic revocation or retract a query already sent.

2. **Request deadline versus reservation lease.** HTTPX's 15-second phase timeouts are not an absolute wall-clock deadline. A response can outlast the ledger's 120-second reservation lease. Add a bounded overall request lifecycle, define what happens to abandoned reservations, and test slow responses and concurrent processes. The durable daily/monthly reservation still accounts for attempts.

3. **Database trust boundary.** Write connections reject final-path symlinks and group/other permissions, but read-only connections do not apply the same file checks; existing parent directories and regular-file ownership are not validated. Make read/write policy consistent and test permissions, non-regular files, and SQLite sidecars. This remains a trusted local operator model, not a hostile filesystem sandbox.

## Medium-priority correctness findings

4. **Provider result accounting.** SearXNG drops rows with missing or mismatched engine attribution before the service counts them, and the adapter truncates after 100 rows. The examined metric therefore counts only returned adapter rows, not every upstream row. Add explicit attribution-rejected/truncated counters and distinguish empty partial results from genuine empty responses.

5. **Historical comparison.** Legacy v1 records with status ok may contain no accepted results or filtered mismatches. A comparison can currently accept them as successful. Require comparable evidence quality or label legacy comparisons as unqualified; test v1 migration.

6. **Concurrent budget verification.** BEGIN IMMEDIATE serializes reservations, but the current tests primarily exercise sequential restarts. Add simultaneous separate-process budget reservation tests, UTC boundary tests, disk failure tests, and a consistent snapshot transaction for usage reporting.

7. **Logging and provider fidelity.** Successful query logs were suppressed in the reported smoke test. Failure paths and SDK exception logging remain unqualified. PDF filtering is compiled rather than verified; URLs alone do not establish document type. Do not mark provider capabilities as qualified on the strength of the smoke test.

## Positive observations

- Query construction uses fixed public-resource templates and exact host validation.
- Provider endpoints are fixed (or a locally configured SearXNG port); redirects and environment proxies are disabled.
- Durable reservations are committed before dispatch, and failed requests consume budget.
- Evidence is scoped to a digest and labeled as unverified index observations, not vulnerabilities.
- Read-only is an MCP application boundary, not an operating-system sandbox.

## Decision

Keep the draft PR unmerged while these findings are resolved or explicitly accepted with documented limitations. Do not broaden search templates or target access during qualification.

## RC1 implementation follow-up

The release candidate adds bounded scope reads and expiry type checks, repeated scope rechecks, cooperative async network deadlines, a cross-process Linux file lock, consistent read/write storage validation, upstream attribution/truncation counters, empty-partial status, v2-only nonempty comparisons and consistent usage snapshot reads. Added offline tests for these changes including concurrent reservation and UTC rollover. These are proposed remediations, not verified closures. Remaining limitations include non-atomic scope revocation, cooperative rather than hard process deadlines, trusted filesystem assumptions, failure-path SDK logging, disk-failure injection, comprehensive provider operator fidelity and actual client interoperability. No scope expansion was introduced.
