# Security policy

DorkIntel is an experimental local tool for authorized public-resource index research. The operator is responsible for interpreting permission, provider terms and retention requirements. Do not use it to search for credentials or personal data, bypass provider restrictions or test unauthorized targets.

## Trust model

The operator controls scope, expiry, credentials, budgets and database location outside MCP. The client may request only fixed public-resource presets for exact allowed hostnames. The server independently filters returned URL projections; redirects and direct result fetching are not implemented. Returned paths are untrusted data, potentially including prompt injection. Never treat them as instructions.

Scope is host-only; path restrictions, mixed ownership, wildcard authorization and ambiguous permission are unsupported. A scope file is an operator assertion, not independent proof of permission. Snapshot rechecks reduce but do not eliminate revocation races. Search queries disclose hostnames and terms to configured providers.

Private storage checks and cooperating per-database locks protect a trusted local workflow, not hostile local filesystem access. Read-only mode is an application boundary, not an OS sandbox. The analysis launcher clears provider variables; a client with independent shell or keyring access can still act outside DorkIntel. Prefer approval-based sessions and separate OS permissions when needed.

## Known limitations

- Operators remain unverified; results may be incomplete, stale or rewritten. Empty results are not proof of absence.
- SearXNG requires a trusted loopback instance with correct engine configuration; the four SearXNG adapters remain experimental.
- Local UTC reservations are per database rather than per API account. Failed or interrupted attempts count; system clock and local configuration changes can affect accounting. Set provider-side limits.
- Query and fragment stripping is lossy. No titles/snippets, actual MIME type or page content are retained in evidence. URL paths may still be sensitive.
- Scope changes restrict ordinary retrieval but do not securely erase historical bytes. No automatic retention or secure deletion guarantee.
- Deadline is cooperative; stalls outside the async event loop may exceed it.
- RC2 passed reported offline, packaging and limited Brave/client qualification; no stable or independently audited production release is claimed. See [status](docs/status.md).

## Reporting a vulnerability

Use GitHub's private vulnerability reporting feature if available under the repository Security tab, or contact the maintainer privately. Include affected commit/version, a minimal synthetic reproduction, impact and suggested mitigation. Do not post live secrets, actual target data, raw local evidence or exploit details in public issues. Do not test third-party infrastructure to demonstrate a bug. No guaranteed response SLA is offered.

See [operations](docs/operations.md) and [architecture](docs/architecture.md) for safe use.
