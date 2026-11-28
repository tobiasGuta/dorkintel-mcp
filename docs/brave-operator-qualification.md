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

## Phase A operator-reported results

2026-11-27 America/New_York (2026-11-28 UTC). Qualified RC2 permanent runtime, Brave only, three sequential public-documentation searches previewed before dispatch. All three shared the existing scope digest; target contact indicator false throughout. Operator fidelity remained unverified.

| Case | Status | Latency | Upstream | Examined | Accepted |
| --- | --- | ---: | ---: | ---: | ---: |
| A1 | ok | 368 ms | 10 | 10 | 10 |
| A2 | ok | 793 ms | 10 | 10 | 10 |
| A3 | empty_unverified | 683 ms | 0 | 0 | 0 |

All reported malformed, scope mismatch, duplicate, beyond-limit, attribution rejection and truncation counters were zero. A1 comparison with the prior equivalent successful observation returned 10 shared and zero unique URL projections on either side (Jaccard similarity 1.0); the reported ranking order also matched. A1 and A2 provide 20/20 observed exact-host rows, not a population estimate of operator fidelity. A3 has no accepted rows and cannot establish PDF precision or recall; zero PDF-like paths is not proof of absence. Phrase accuracy is not measured by RC2's URL-only observations. Daily and monthly per-database UTC accounting rose from 1/20 to 4/20 and 1/200 to 4/200 respectively. Brave recorded four attempts total, last status empty_unverified, circuit closed. No actual result URLs, identifiers, scope hashes or credentials are published. These are operator-reported results, not independently inspected raw records. Independent read-only review and controlled fixture qualification remain pending. No operator status promotion or runtime change is warranted.

## Independent read-only Phase A review

The operator supplied a Gemini/Antigravity inspection report for all four records. It corroborated scope digest equality, deterministic compilation, v2 counter invariants, exact-host adherence among returned observations, baseline/A1 identical ranking order, Jaccard 1.0 and unchanged accounting (four attempts). Across baseline, A1 and A2 there were 30 accepted observations and 20 distinct projected URLs; A2 was disjoint from the baseline/A1 set. Four A2 projections used French locale paths, which is a signal for further examination, not proof of loose phrase matching. No content or MIME ground truth was inspected. A3 remained inconclusive. No additional search was reported during review. These findings are based on supplied client reports, not independent access to the local database or provider responses. No operator is promoted. Phase A is complete for its limited descriptive purpose.

For the next phase, use a separately authorized owner-managed benign fixture corpus with a frozen manifest, genuine positive and negative controls and independently established index coverage. Do not expand runtime query capabilities or capture arbitrary raw provider content just to qualify these operators. A future adapter may retain minimized typed operator-application/fallback telemetry; that remains a design proposal, not a prerequisite for preserving RC2 as a working candidate. Scope revocation and credential boundaries remain unchanged.

## Fixture deployment and research closeout

The operator reported both separate Cloudflare Pages deployments and a 10/10 production integrity audit on 2026-11-27 local date. All seven fixture hashes and successful-response MIME types matched the manifest, canonical paths returned 200, tested cross-host and private repository paths returned 404, and crawl permissions were open. The control PDF-path 404 returned an HTML error body despite a PDF MIME header. Production commit metadata and index coverage remain unverified. The visible results of a manual Brave hostname search did not include the newly published primary site; that alone cannot prove absence. Phase B has not run and is deferred. See [current status](status.md). No operator promotion, additional API searches or runtime changes are part of this closeout.
