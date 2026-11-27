# Roadmap and acceptance gates

## 0.1 — core prototype
- Explicit scope snapshot, exact hostname matching, public-resource presets.
- Search adapters, bounded results, local evidence, read-only analysis.
- Offline fixtures and reproducible local test command.

## 0.2 — qualification
- Run tests under Python 3.11 and newer supported versions; lock dependencies.
- Add stdio protocol handshake and tool enumeration tests.
- Benchmark provider operator fidelity on owned test domains using known public documents.
- Check rate limits, response schemas, attribution and partial-failure behavior.
- Add durable per-provider budgets and audit records for failed attempts.

## 0.3 — interoperability
- Review the actual Recon MCP and H1-Scope-Watcher schemas.
- Define versioned, loss-aware evidence export and scope import with expiry/exclusion semantics.
- Add integration contract tests; no silent scope expansion.

## Release gate
No production-ready claim until live provider tests, dependency audit, client interoperability, storage threat-model review and scope regression tests are complete.
