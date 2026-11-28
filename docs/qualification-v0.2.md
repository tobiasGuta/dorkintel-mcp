# Qualification notes — v0.2 development preview

Operator-reported v0.1 tests (2026-11-27): 26 offline tests passed on Fedora with Python 3.15.2; stdio initialization and six tools verified. Brave direct query returned 10/10 exact-host results in 0.82s; a second query through MCP returned 10/10 and identical SQLite evidence retrieval. These are small public-documentation smoke tests, not comprehensive search qualification.

SearXNG: Google access denied; Bing returned 0/30 exact-host matches in three scoped queries; DuckDuckGo returned CAPTCHA; Brave returned malformed URLs. No provider bypass or automatic fallback is planned.

## Acceptance gates
- Run all offline tests, including new persistent ledger and failure classification tests.
- Confirm two profiles over stdio, no API key or query logged, read-only mode cannot search.
- Verify a single controlled public-documentation Brave query in an isolated database, then retrieve/export it and check budget counters.
- Verify operator capability behavior on owned fixtures, dependency audit, compatibility with Codex and Gemini, and storage permissions.
- Do not merge or release until reviewed. Recon MCP integration is deferred until contracts are verified.

No API keys, private target details or real vulnerability evidence are included here.
