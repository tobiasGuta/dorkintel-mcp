# Current qualification status

**Closeout as of 2026-11-27 America/New_York (2026-11-28 UTC).** RC2 is an operational experimental release candidate. Development is intentionally concluded at this checkpoint; remaining research is deferred rather than marked passed. No stable version/tag is authorized by this report.

## Verified or operator-reported completed checks

| Area | Recorded outcome |
| --- | --- |
| Regression suite | 56/56 offline tests passed, including stdio with mocked transport |
| CI | Historical runs 46093685225 and 46093680977 passed |
| Dependency audit | Strict pip-audit 2.10.1 reported no known vulnerabilities at the audit time |
| Dependency reproduction | 34 hash-locked wheels installed offline on Fedora x86_64 CPython 3.15.2 |
| Packaged runtime | Separately pinned build backend; installed wheel tests passed 56/56; pip check passed |
| Artifact | Preserved wheel digest verified by operator; see [digest](../requirements/rc2-package.sha256) |
| Live Brave | Multiple public documentation smoke tests completed |
| Local policy | Earlier isolated tests exercised read-only rejection, permissions, budget persistence and evidence export |
| Codex CLI | 0.172.0 discovered eight tools; execution mode and Brave configuration reported |
| Antigravity / Gemini | Read-only mode, no configured providers; retrieved same evidence and accounting without another search |
| Phase A | Four observations including baseline; 30 accepted rows / 20 distinct URLs; repeated set and ranks identical; phrase and PDF fidelity inconclusive |
| Fixture infrastructure | Two independent Pages deployments; operator-reported 10/10 deployment checks passed |

These claims summarize supplied terminal and client reports; the documentation author did not independently inspect the local database, keyring, artifact bytes or all raw provider responses. The historical CI links are in [qualification-v0.2.md](qualification-v0.2.md). No runtime changes were made for documentation closeout.

## Fixture deployment

The owner-managed fixture project is separate from this MCP repository. The operator reported local fixture commit aac47f07ee8445e6768114feb1fc903b8a3e2e43 and a clean working tree at the audit.

- Primary: six benign fixtures in the public output directory.
- Control: one independent-host negative fixture in the control output directory.
- Both homepages and all seven canonical fixture paths returned HTTP 200 and matched local hashes; fixture MIME types and genuine PDF signature matched.
- Cross-host fixture paths and the tested repository-only paths returned 404. One control PDF-path 404 carried a PDF header with an HTML body; status and content must be evaluated together.
- robots.txt allowed crawling and tested assets had no reported noindex directives.

The private manifest remains outside deployment output directories. The 404 checks establish only tested-path isolation. Cloudflare production commit metadata was not independently checked. A manual Brave hostname query did not show the newly deployed site among the visible results; full index coverage is unknown. Do not treat that as proof of absence.

Phase B was not executed. No operator was promoted to comprehensively qualified. The fixture site URLs, private manifest, raw evidence IDs, scope digests and individual search results are deliberately omitted from this closeout record to avoid publishing the benchmark answer key or operator-local details.

## Outstanding / deferred

- Brave exact phrase and genuine PDF accuracy, broader hostname controls and index coverage.
- Other providers' live qualification, cross-platform packaged reproduction and independently audited provider operator telemetry.
- Bit-for-bit rebuild reproducibility, interpreter/pip locking, OS-level client isolation and independent source/security audit.
- Recon MCP or other integration contracts, historical evidence enhancements and any stable release.

No timetable or additional API work is committed. [Operator benchmark](brave-operator-qualification.md) preserves the optional research protocol; [roadmap](roadmap.md) distinguishes completed milestones from deferred items.
