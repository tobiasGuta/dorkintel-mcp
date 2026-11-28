# DorkIntel MCP

**v0.2.0rc2 release candidate — experimental, not production-qualified.** Local-first, passive search-index evidence for authorized security research. Designed for Codex and Gemini with separate execution and analysis profiles.

## Features

- Exact-host, operator-managed scope snapshot with exclusions, expiry and SHA-256 provenance.
- Public documentation, developer guides, API documentation, release notes, security policy, public advisories and help-center query templates.
- Brave Search, Google via Serper, and local SearXNG with explicit Google, Bing, DuckDuckGo and Brave engine selection.
- Scope-checked URL projections, duplicate removal, provider attribution and SQLite evidence.
- Read-only by default; no target crawling, arbitrary raw dorks, credential collection, secret scanning or exploitation.
- Network requests go only to configured search providers; SearXNG may contact upstream engines. Search queries disclose target names to providers.

## Fedora / Linux setup

```sh
git clone https://github.com/tobiasGuta/dorkintel-mcp.git
cd dorkintel-mcp
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q
install -d -m 700 ~/.config/dorkintel
install -m 600 examples/scope.example.json ~/.config/dorkintel/scope.json
```

Edit the scope file with exact authorized DNS hostnames, explicit exclusions, an authorization reference and a real expiration timestamp. The example is deliberately expired. Wildcard scopes and path-level authorization are not supported: do not add a host if only some of its paths are authorized. No agent tool can modify the scope. A scope record is an operator assertion, not independent proof of permission.

Configure provider keys in your local environment, never in Git:

- BRAVE_SEARCH_API_KEY: Brave Search API.
- SERPER_API_KEY: Serper Google results.
- DORKINTEL_SEARXNG_PORT: local SearXNG port on 127.0.0.1, JSON format enabled.

No provider is required to preview queries. Live queries can cost money; defaults are 20 attempts per UTC day and 200 per UTC month, a two-second per-provider cooldown, and 20 returned results per call. Reservations persist across processes sharing one database. Configure DORKINTEL_DAILY_LIMIT and DORKINTEL_MONTHLY_LIMIT outside MCP. This is not an account-wide quota and does not include prior v0.1 searches or external clients. Failed and interrupted attempts consume reservations. Configure hard spending limits at the provider.

## Client configuration

Use the absolute path to the virtual environment executable. For an execution client, explicitly set DORKINTEL_READONLY=0; keep the default (1) for the analysis client. Set DORKINTEL_SCOPE and DORKINTEL_DB to matching absolute local paths if the defaults are unsuitable. Keys can be inherited from the launching environment.

Codex TOML example (add to your existing configuration):

```toml
[mcp_servers.dorkintel]
command = "/absolute/path/dorkintel-mcp/.venv/bin/dorkintel"
[mcp_servers.dorkintel.env]
DORKINTEL_READONLY = "0"
```

Gemini settings JSON example (merge into existing settings):

```json
{
  "mcpServers": {
    "dorkintel": {
      "command": "/absolute/path/dorkintel-mcp/.venv/bin/dorkintel",
      "env": {"DORKINTEL_READONLY": "1"}
    }
  }
}
```

Client configuration and inherited environment behavior should be checked against installed client versions. Read-only is an MCP feature boundary, not an OS sandbox; use separate OS permissions if agents can otherwise execute shell commands.

## MCP tools

| Tool | Function |
| --- | --- |
| list_providers | Provider configuration, presets and mode |
| preview_query | Compile scope-bound query without network |
| search_scoped | Execute one public-resource index query |
| list_search_history | View current-snapshot records |
| get_search_evidence | Read one record |
| compare_results | Compare successful matching intent URL projections |
| get_usage | Local request budget and provider health |
| export_evidence | Versioned scope-checked evidence envelope |

Example tool arguments: host=example.com, preset=documentation, provider=brave, filetype=pdf, max_results=10. This example only works after a valid, authorized scope is configured.

## Evidence and limits

Search observations are **not vulnerabilities, verified URLs or proof of asset existence**. URLs are projected by removing query and fragment components; this is lossy by design. No result page is fetched. Titles/snippets are intentionally omitted to reduce sensitive content and prompt-injection exposure; URL paths remain untrusted. Provider operator behavior is not guaranteed. SearXNG results with missing or mismatched engine attribution are dropped. Result comparisons are index comparisons, not change detection on actual sites.

SQLite defaults to ~/.local/share/dorkintel/evidence.sqlite and requires private file permissions. Scope digest must match for history access; scope changes invalidate access to earlier records through MCP. Keep the database private and follow program data retention requirements. This release assumes one trusted local operator, not multi-user or hostile local filesystem isolation.

## Development status

The operator reported 26 passing v0.1 tests and a successful live Brave public-documentation MCP smoke test. SearXNG engines remain experimental after access denial, scope mismatch, CAPTCHA and malformed URLs. The operator reported 38 passing v0.2 offline tests, a successful live Brave MCP smoke test, persistent budget enforcement, read-only verification, and no known dependency vulnerabilities in a strict pip-audit scan. See [qualification notes](docs/qualification-v0.2.md) and [preliminary source review](docs/source-review-v0.2.md). Comprehensive operator fidelity, Codex/Gemini interoperability, hash-verified dependency locking and source review remediation remain outstanding. Recon MCP / H1-Scope-Watcher integration is intentionally deferred until their versioned contracts are verified. No official provider partnership is implied.

References: [Brave API](https://api-dashboard.search.brave.com/app/documentation/web-search), [Serper](https://serper.dev/), [SearXNG API](https://docs.searxng.org/dev/search_api.html), [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

See SECURITY.md for the threat model.

## v0.2 evidence quality

The v2 schema adds counts, timing, and explicit status values. Upstream counts, attribution rejections and adapter truncation are distinguished from examined rows. Empty partial responses are not genuine empty results. Empty, partial, rejected or failed searches are not proof of absence. Circuit breakers pause failed providers (24h for CAPTCHA/access denial, 1h for rate limits, shorter intervals for other errors). No retries or fallback are automatic. HTTP transport logs are suppressed in the server; provider queries and local evidence remain sensitive. Old v1 records are readable under their original scope digest but cannot participate in comparisons; no historical usage is inferred. Use a private database shared by your two clients, and avoid parallel independent databases if enforcing a single budget.

## Tested dependency snapshot

For reproducing the operator-reported Fedora Python 3.15.2 environment, use a fresh virtual environment and the exact-version development dependency snapshot:

```sh
python3 -m venv .venv-repro
source .venv-repro/bin/activate
python -m pip install -r requirements/qualified-fedora-py315.txt
python -m pip install --no-deps -e '.[dev]'
python -m pip check
python -m pytest -q
```

This snapshot is version-pinned, not hash-locked; build isolation may still resolve build dependencies separately. It is not verified for other Python versions/platforms. Re-audit before deployment.

RC1 uses a cooperative 30-second async network deadline and a nonblocking, per-database Linux file lock across live search execution. A process that stalls outside the async event loop may exceed the deadline, but a second cooperating writer cannot dispatch while the file lock is held. The lock is not an OS sandbox. Use a private, operator-owned database directory (0700) and file (0600). Existing sidecars must also be private. Scope rechecks reduce but cannot eliminate local revocation races or retract submitted queries. Do not delete the lock file while clients run. Release-candidate tests must be rerun before trusting it.

RC2 corrects the FastMCP event-loop boundary: search execution runs in a worker thread using AnyIO, preserving the synchronous ledger/file-lock lifecycle. The new stdio integration test exercises the actual server and mocked HTTP adapter without using live credentials. RC2 passed the operator-reported 56 offline tests, live Brave smoke test and both CI workflows. See qualification notes for limits.

## RC2 hash-enforced dependency installation

For Fedora x86_64 and CPython 3.15, install the [RC2 lock](requirements/rc2-fedora-py315-x86_64.lock) into a fresh environment using the operator's downloaded wheelhouse:

```sh
python3 -m venv .venv-repro
.venv-repro/bin/python -m pip install --no-index --find-links /tmp/dorkintel-rc2-wheelhouse --require-hashes -r requirements/rc2-fedora-py315-x86_64.lock
PYTHONPATH="$PWD/src" .venv-repro/bin/python -m pytest -q
.venv-repro/bin/python -m pip check
```

This verifies third-party runtime/development wheels and tests the checked-out source directly. It does not install the project entry point or lock build tooling. Build backend and pip are outside this lock; verify them separately before a reproducible packaged deployment. Fresh installation verification remains pending. No wheel binaries are committed.

### Offline packaged build (qualification procedure)

With the runtime wheelhouse and a separately downloaded setuptools wheel available locally, use the [build backend lock](requirements/rc2-build.lock) in a separate build environment. Install both locks using pip --no-index --require-hashes, then use pip wheel --no-build-isolation --no-deps --no-index to build the project wheel. Install that wheel using --no-deps --no-index in a separate environment populated from the runtime lock. Run tests outside the source tree and check the installed console script. The operator successfully completed this procedure on Fedora CPython 3.15.2, with 56 passing tests against the installed wheel; see [qualification notes](docs/qualification-v0.2.md) and [artifact digest](requirements/rc2-package.sha256). pip and the interpreter are not locked, and the project wheel is a locally generated artifact rather than a third-party locked wheel.

### Client interoperability status

The operator reported a successful RC2 permanent deployment and a two-client smoke test using Codex CLI 0.172.0 for one Brave public-documentation search and Gemini via Google Antigravity for read-only retrieval and assessment of the same local evidence. Both reported matching evidence metadata and unchanged accounting during analysis. See [qualification notes](docs/qualification-v0.2.md). This does not qualify every operator or establish OS-level isolation. Stable release remains pending.
