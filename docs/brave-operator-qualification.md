# Brave operator qualification protocol — RC2

Status: planned; no benchmark results claimed here.

## Phase A: public documentation smoke benchmark

Use the existing operator-approved, unexpired docs.python.org scope, permanent RC2 execution profile and shared ledger. No direct target requests, credential access, arbitrary query strings, automated retries, or provider fallback. Preview before each dispatch. At most three additional attempts, and only if local daily/monthly budget and provider health permit. Stop on a scope, budget, cooldown, circuit or provider failure; record missing cases as not run. Empty and partial responses are not evidence of absence.

| ID | Host | Preset | Filetype | Limit |
| --- | --- | --- | --- | --- |
| A1 | docs.python.org | documentation | empty | 10 |
| A2 | docs.python.org | api_documentation | empty | 10 |
| A3 | docs.python.org | documentation | pdf | 10 |

Compare A1 against the previous successful equivalent documentation observation, only if the current scope digest is unchanged and both records satisfy compare_results policy. Collect status, elapsed time, upstream/examined/accepted and rejection counts, projected exact host, PDF-like path counts (A3), and request usage before/after. Report URL-set overlap and Jaccard similarity for equivalent successful observations only. Use the read-only client to retrieve the new records and review the aggregate accounting. Do not publish evidence identifiers, scope digests, individual results or credentials.

A1/A2 provide sample-level host and transport evidence; A3 provides only a URL-path proxy for PDF filtering. Exact phrase accuracy and actual MIME type are not observable from RC2 URL projections. Empty samples are inconclusive; repeated search overlap is descriptive, not a stability guarantee.

## Phase B: controlled, owner-managed indexed fixtures

Use an explicitly authorized, operator-owned public test hostname, with a known indexed corpus of benign documentation resources. Publish positive and negative controls: exact phrase, reordered or separated words, unrelated text, actual PDF and ordinary HTML (including deliberately misleading file extensions). Keep a private manifest of canonical URLs, expected phrases, known document types, content hashes and publication/revision times. Confirm indexing separately before treating a missing expected fixture as a possible retrieval miss. Freeze corpus and benchmark plan before live tests; repeat at independently chosen times within approved limits. Do not probe returned third-party URLs. Compare against the owner's fixture manifest; index coverage outside this corpus remains unknown.

## Phase C: provider telemetry and release decision

Brave documents operators as experimental. Its GET web-search reference documents operators=true and operators_fallback=false defaults, query.search_operators.applied, query.search_operators.sites and web.results.search_operators_fallback. RC2 does not retain this metadata; provider-reported matching is not independently verified ground truth. Consider a separately versioned adapter enhancement to explicitly request strict matching and record minimized, typed telemetry with an explicit unknown state for absent fields. Test missing, false, malformed and contradictory metadata offline first. Do not change qualified RC2 runtime or promote operator status on the basis of provider self-report alone.

Report upstream exact-host rate separately from accepted-row precision when raw denominators are available; unknown rows and adapter truncation must remain visible. For owner fixtures report exact phrase and document-type precision among known returned fixtures, unknown count, and observed indexed-fixture retrieval fraction (not global recall). Require positive and negative controls, nonempty interpretable samples, no unexplained mismatches, and repeat observations before any scoped qualification label. Publish sample sizes, dates, API configuration, limitations, and failure cases. No universal guarantees; no claims about vulnerability or target availability.

References:
- https://api-dashboard.search.brave.com/documentation/resources/search-operators
- https://api-dashboard.search.brave.com/api-reference/web/search/get
