# DorkIntel MCP

**v0.2.0rc2 — operational release candidate, not a stable or production-qualified release.**

DorkIntel is a local stdio Model Context Protocol (MCP) server for passive public-resource search-index research on explicitly authorized DNS hostnames. It separates search execution from evidence analysis, records bounded observations in SQLite and never fetches result pages.

## Features

- Exact-host scope with explicit exclusions, expiry and SHA-256 snapshot binding.
- Seven fixed public-resource presets; no arbitrary raw queries.
- Brave Search, Google via Serper and four experimental local SearXNG adapters.
- URL projection, independent local host validation, deduplication and quality counters.
- Persistent per-database UTC budgets, provider cooldowns and failure blocks.
- Read-only default and separate Codex execution / Gemini analysis profiles.
- Versioned evidence retrieval, comparison and export.

## Start here

| Guide | Purpose |
| --- | --- |
| [Documentation index](docs/README.md) | Navigation and release status |
| [Installation and deployment](docs/installation.md) | Source development, hash-verified RC2 deployment and client configuration |
| [Usage and tool reference](docs/tool-reference.md) | Eight tools, provider IDs, presets and example workflow |
| [Architecture and evidence](docs/architecture.md) | Data flow, evidence contract and accounting |
| [Operations and troubleshooting](docs/operations.md) | Scope, credentials, recovery and safe maintenance |
| [Qualification status](docs/status.md) | Completed tests, fixture deployment and remaining limitations |
| [Security policy](SECURITY.md) | Trust boundary, limitations and vulnerability reporting |

## Quick start (Linux, development only)

This branch is the RC2 source; the default main branch is the earlier prototype until a release is explicitly approved.

```sh
git clone --branch develop/v0.2.0 https://github.com/tobiasGuta/dorkintel-mcp.git
cd dorkintel-mcp
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
install -d -m 700 "$HOME/.config/dorkintel" "$HOME/.local/share/dorkintel"
```

Copy [the expired example scope](examples/scope.example.json) only if no scope exists. Set the exact hosts, real authorization reference and expiration manually. Use the [installation guide](docs/installation.md) for the pinned Fedora runtime; editable development installs are not equivalent to that deployment.

The default server mode is read-only. Configure a provider and explicitly enable execution only when an approved search is needed. A preview consumes no provider request. Read-only mode is not an OS sandbox.

## Current qualification

The operator reported 56 passing offline RC2 tests, successful CI, strict dependency audits, hash-enforced offline installation, live Brave public-documentation searches and successful cross-client evidence sharing. Phase A showed exact-host adherence in its limited sample and one identical repeated ranking. Phrase and PDF operator accuracy remain inconclusive. The owner-managed fixture sites passed a separate deployment integrity audit; search-index coverage is not established and Phase B has not run.

See [current status](docs/status.md), [historical RC2 qualification](docs/qualification-v0.2.md), [source review](docs/source-review-v0.2.md) and [operator benchmark](docs/brave-operator-qualification.md).

Search results are unverified third-party index observations, not vulnerabilities or verified assets. Search queries disclose hostnames to providers. Do not use DorkIntel for credential discovery, personal data collection, unauthorized targets or direct target testing.

## Upstream references

[Brave API](https://api-dashboard.search.brave.com/documentation), [Serper](https://serper.dev/), [SearXNG Search API](https://docs.searxng.org/dev/search_api.html), [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).
