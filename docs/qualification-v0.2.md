# Qualification notes — v0.2 development preview

## Baseline observations

Operator-reported v0.1 tests (2026-11-27): 26 offline tests passed on Fedora with Python 3.15.2; stdio initialization and six tools verified. Brave direct query returned 10/10 exact-host results in 0.82s; a second query through MCP returned 10/10 and identical SQLite evidence retrieval.

SearXNG: Google access denied; Bing returned 0/30 exact-host matches in three scoped queries; DuckDuckGo returned CAPTCHA; Brave returned malformed URLs. No provider bypass or automatic fallback is planned.

## v0.2 test record

Source commit: `1627c698a797d5908b6d0d1fdb429ce12b367798`. Operator-reported terminal output, 2026-11-27 local date (America/New_York). Clean working tree reported. Python 3.15.2, pip 26.1.2, MCP 1.30.0, HTTPX 0.29.0, pytest 9.2.0.

| Check | Observation |
| --- | --- |
| Offline suite | 38 passed in 0.22s |
| pip check | No broken requirements found |
| MCP stdio | Eight tools; application version 0.2.0 |
| Live Brave documentation query | 10 examined, 10 accepted, zero malformed, mismatched, duplicate or over-limit |
| Live query latency | 492 ms |
| Evidence | Retrieval identical; v1 export envelope containing v2 evidence |
| Budget | One reservation; survives restart; further search blocked |
| Read-only | Evidence accessible; execution blocked |
| Logging | No full HTTP query line visible in supplied successful smoke-test output |
| pip-audit 2.10.1, strict | No known vulnerabilities found |

The exact 34 dependency versions from the reported freeze are preserved in [qualified-fedora-py315.txt](../requirements/qualified-fedora-py315.txt). This includes development dependencies, excludes the editable project, and is not a hash-verified lock. Audit findings reflect the reported scan time, not a guarantee of future safety. The author has not independently rerun the operator's tests.

## Remaining release gates

- Address and regression-test the findings in [source-review-v0.2.md](source-review-v0.2.md).
- Independently reproduce the pinned installation; generate a hash-verified artifact lock and check build dependencies separately.
- Verify provider operators on owned fixtures; public-documentation smoke tests are not evidence of full operator accuracy or search recall.
- Qualify Codex and Gemini installed clients and key handling, and verify private storage permissions.
- Establish automated offline tests and dependency audit. No provider keys should be needed in CI.
- Do not merge or release until reviewed. Recon MCP integration is deferred until contracts are verified.

No API keys, private target details or real vulnerability evidence are included here.

## RC1 retest required

Runtime modifications after the documented source commit invalidate its release-level qualification. Run the complete offline suite, pip check, repeat isolated one-request runtime test (application version 0.2.0rc1), verify failure-path logging, and re-audit the actual installed dependency set before release. The earlier version snapshot remains historical evidence, not a hash lock.

## RC1 outcome and RC2 correction

At commit `6b5b7d42c40550a704e73407164cdc100f24d233`, the operator reported 54 offline tests passed in 0.58 s and pip check passed on Fedora Python 3.15.2. Two GitHub Actions runs (46092886695 and 46092886859) reported success. The live RC1 stdio test nevertheless failed after tool discovery and version verification: FastMCP invoked the synchronous search function in an active event loop, and the adapter's asyncio.run raised RuntimeError before its coroutine ran. No successful live search or evidence was recorded in that test; a local reservation may have been made, but provider billing was not independently checked. RC2 offloads the complete synchronous search lifecycle using AnyIO and adds offline subprocess stdio regression tests for successful and failed provider responses. Repeat the full suite and live smoke test with version 0.2.0rc2 before release. The previously reported v0.2.0 live qualification does not qualify RC2.

### RC2 fixture correction

At commit `e59d1a4031245b5d6a0fdb16a27f5849da82cf11`, the operator reported 54 passing tests and two failing stdio cases (expected ok or rate_limited, observed provider_error); pip check passed. The fixture used functools.partial to supply a mock transport, but the adapter explicitly passed transport=None, which overrides the partial's keyword default. This mechanism was reproduced independently using a local HTTPX client without making a network request. The old fixture could therefore attempt real HTTP using a dummy credential; the actual upstream status was not captured. The revised fixture explicitly passes MockTransport to the original async adapter, blocks both synchronous and asynchronous default HTTPX network transports in the child, and asserts exactly one mock invocation. No runtime source, dependency, or version changes are included in this test-only correction. RC2 remains unqualified until the corrected integration suite and live smoke test pass.

## RC2 qualification evidence

At commit `ca06bb67e79eb8825c1c8b533f5d0e90ac0b189d`, operator reported 56 tests passed in 2.27 seconds, including both real stdio mocked-HTTP integration cases. pip check passed and the working tree was clean. GitHub Actions runs [46093685225](https://github.com/tobiasGuta/dorkintel-mcp/actions/runs/46093685225) and [46093680977](https://github.com/tobiasGuta/dorkintel-mcp/actions/runs/46093680977) both completed successfully. The live Brave documentation smoke test returned 10/10 accepted rows in 731 ms, with no malformed, mismatched, duplicate, attribution-rejected, truncated or excess rows. Evidence retrieval and export, private 0600 database and 0700 directory, budget persistence across restart and read-only execution blocking passed. The test omitted the Brave key from its explicit read-only environment; key absence within the child was not independently inspected. Strict pip-audit 2.10.1 reported no known vulnerabilities on the RC2 dependency freeze.

The operator-provided 34 wheel hashes match all 34 frozen names and versions. [RC2 dependency lock](../requirements/rc2-fedora-py315-x86_64.lock) enforces those hashes using pip. The wheel bytes were not independently inspected by the reviewer. A fresh hash-enforced install and regression suite remain pending; setuptools/build dependencies and pip are not covered. This is a platform-specific development/runtime lock, not a fully reproducible source build. Provider operator fidelity, installed client interoperability and stable release remain pending. No live credentials included.

## Clean dependency reproduction and build backend

At commit `e242ed08374caa3ca44a43434a69efd3be9b9d0c`, the operator successfully installed all 34 locked wheels with pip --no-index --require-hashes in a fresh Fedora CPython 3.15 environment. The source regression suite passed 56/56 in 2.23 s and pip check passed. This test used PYTHONPATH to load source rather than an installed project wheel.

The operator separately downloaded setuptools 84.2.1 and reported its SHA-256 and a successful strict pip-audit scan. [Build backend lock](../requirements/rc2-build.lock) records that digest. Neither the backend wheel bytes nor the packaged build have been independently verified yet. Next: install the backend under mandatory hash checking, build with no build isolation and no package index, install the generated wheel into a separate locked environment, test the installed package and entry point. Pip and the base interpreter remain outside the locks; a single build does not establish bit-for-bit reproducibility.

## Packaged RC2 installation

Operator-reported at source commit `d978bfdfcd974a62c72f4ffa118f81b8041ae4c0`, 2026-11-27 local date: setuptools 84.2.1 installed from the local wheelhouse with required hash verification. The project wheel built using --no-index --no-deps --no-build-isolation. A separate fresh runtime environment installed all 34 hash-locked dependencies and the project wheel without index access. Import resolved to the runtime site-packages with PYTHONPATH unset; version 0.2.0rc2; pip check passed; all 56 tests passed in 2.19 seconds outside the repository working directory. The console executable existed and was executable, but its direct invocation was not separately verified in this step.

Artifact: dorkintel_mcp-0.2.0rc2-py3-none-any.whl (12,939 bytes); SHA-256 `6eb372f1bf8caf7ae69dc11a89cb67259bde1341abb3a5af43ca0e11e8f28959`. The artifact is operator-local and not uploaded to GitHub. The reviewer has not independently obtained its bytes. See [artifact digest](../requirements/rc2-package.sha256). This establishes one successful offline packaged build, not bit-for-bit repeatability or a qualified cross-platform package. Pip and the interpreter remain outside the lock. Client interoperability and comprehensive provider operator fidelity remain outstanding; stable release is not authorized by these checks alone.

## Permanent runtime and two-client interoperability

Operator-reported on 2026-11-27 local date: the preserved RC2 wheel checksum passed, the permanent Fedora Python 3.15 runtime installed all 34 hash-locked dependencies offline and imported the packaged version 0.2.0rc2. pip check passed. Two private launchers select execution and read-only profiles; the execution launcher retrieves the Brave credential from GNOME Secret Service, while the read-only launcher unsets provider configuration. No credential values are recorded here.

Codex CLI 0.172.0 discovered eight DorkIntel tools and reported execution mode with only Brave configured. Google Antigravity with Gemini reported read-only mode and all six adapters unconfigured. Initial Codex startup failure cleared after troubleshooting desktop session environment forwarding and a CLI update; the precise causal change was not isolated.

One operator-approved public-documentation smoke query through Codex returned status ok, 10/10 accepted rows, zero rejected, malformed, duplicate, truncated or over-limit rows, and 927 ms latency. The returned plan matched the preview and evidence retrieval matched the original response. Gemini independently retrieved and assessed the same evidence ID, scope digest, quality counters, elapsed time and per-database UTC accounting; daily and monthly usage remained at 1/20 and 1/200 after analysis. This establishes reported two-client interoperability for this example, not provider recall or complete operator qualification. The original full responses and local database bytes were not independently inspected by the reviewer; no evidence IDs, scope hashes, credentials or actual result URLs are published in this report.

The read-only server's execution rejection was exercised in earlier isolated RC2 runtime tests; the actual Antigravity integration did not attempt a prohibited search. Application mode is not an OS sandbox. Scope digest matching confirms binding to the current policy file, not independent proof of authorization; policy expiry or file changes can make earlier evidence inaccessible. Authorization text is intentionally not exposed by the current MCP interface. Keep the original policy and any approved evidence exports in private operator-managed storage if needed. Comprehensive operator qualification and stable release are pending.

## Documentation closeout

This document is a chronological historical record. Earlier pending statements are superseded by later sections and the [current qualification status](status.md). Phase A and its read-only review are recorded in the [Brave benchmark report](brave-operator-qualification.md); fixture deployment integrity was reported successful, but index coverage is unknown and Phase B remains deferred. RC2 remains an operational release candidate, not a stable release.
