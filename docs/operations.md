# Operations and troubleshooting

## Environment reference

| Variable | Default or behavior |
| --- | --- |
| DORKINTEL_READONLY | 1; only exactly 0 enables execution |
| DORKINTEL_SCOPE | ~/.config/dorkintel/scope.json |
| DORKINTEL_DB | $XDG_DATA_HOME/dorkintel/evidence.sqlite, or ~/.local/share/dorkintel/evidence.sqlite if XDG_DATA_HOME is unset |
| DORKINTEL_DAILY_LIMIT | 20 |
| DORKINTEL_MONTHLY_LIMIT | 200 |
| BRAVE_SEARCH_API_KEY | Unset; official Brave API token |
| SERPER_API_KEY | Unset; Serper token |
| DORKINTEL_SEARXNG_PORT | Unset; trusted local JSON search port |

The supplied launchers use explicit identical paths, clearing unrelated provider environment variables. Never place tokens in repository files or MCP prompts. Provider-side spending controls are separate from the local ledger.

## Scope lifecycle

Use [scope.example.json](../examples/scope.example.json) as a format reference only. It is intentionally expired. An operator must establish permission outside DorkIntel and supply exact fully authorized DNS names, exclusions, a truthful reference and timezone-aware expiry. An allowed host also listed as excluded is denied. Subdomains are not automatically included. Path-only authorization, mixed ownership and wildcard programs are unsupported.

Keep scope and evidence private. Change or expire the policy when authorization ends. Do not broaden the policy merely to restore historic access. History is bound to the raw file digest, so changing formatting, reference or expiry prevents ordinary retrieval of prior snapshots. Preserve approved exports and their original policy privately before expiry if retention rules allow. Revocation does not erase historical database bytes or undo dispatched queries. DorkIntel has no scope-edit, delete-evidence or budget-reset tool.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Codex shows failed / 0 tools | Confirm codex mcp get dorkintel, executable path, launcher syntax and unlocked Secret Service; inspect startup warnings; forward D-Bus/session environment as in installation |
| Antigravity shows missing tools | Confirm settings entry, absolute path, executable mode and reload client |
| Provider configured false | Expected for analysis profile; for execution verify keyring lookup privately, never print token |
| request_rejected | Inspect scope expiry, allowed host, provider ID, arguments and file permissions locally |
| Another search is in progress | Let the existing cooperating request finish; never remove the lock file |
| Provider cooldown / circuit open | Stop, inspect usage and provider policy; do not bypass or retry automatically |
| Budget exhausted | Stop until next applicable UTC period or operator-approved policy change; do not use new databases to evade budget |
| No history or null evidence | Verify both clients share paths and the active scope digest is unchanged and valid |
| Empty or partial | Record accurately; investigate provider limitations with controlled fixtures, not broadening searches |
| Invalid private storage | Check operator ownership and permission bits for database directory, file, journal/WAL/SHM and lock; reject symlinks, avoid recursive chmod |

A launcher exit with stdin closed is only a process-startup smoke check, not a protocol handshake. The definitive client check is discovery plus actual list_providers output. See [installation](installation.md).

## Maintenance and data handling

Use approval-based clients, restrict shell/filesystem access as needed, and keep credentials out of the read-only process. The two profiles are application controls, not separate security principals. Stop clients before local backup or maintenance; use a SQLite-consistent backup procedure and preserve private modes. Do not copy evidence into public issue reports, cloud logs or Git. If deleting data is required by a program, stop clients and follow that program's retention/disposal policy; the project has no automated retention or secure deletion guarantee.

Preserve the qualified runtime, wheel digest and locks; avoid in-place upgrades. Test a new environment separately, rerun offline tests and a current dependency audit, then explicitly choose the new deployment. The historical pip-audit result is time-bound, not a promise of zero vulnerabilities.

## Fixture qualification

The two Cloudflare Pages deployments are separate from the operator's personal website. Freeze the corpus at its audited commit while evaluating it. Do not assume crawl permissions or HTTP 200 imply inclusion in a search index. Do not consume additional live API requests until the benchmark has sufficient known indexed controls. The fixture deployment audit used direct owner-approved HTTPS requests outside DorkIntel; ordinary DorkIntel search workflows remain passive. See [qualification status](status.md).
