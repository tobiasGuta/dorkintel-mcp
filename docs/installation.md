# Installation and deployment

## Prerequisites

Linux with Python 3.11 or later (the implementation uses Linux flock), Git, and a local stdio MCP client. The reported packaged deployment used Fedora x86_64, CPython 3.15.2, Codex CLI 0.172.0 and Google Antigravity with Gemini. The exact wheel lock is specific to this Fedora/Python platform. GNOME Secret Service and secret-tool are used in the example credential launcher. The source install resolves dependencies afresh.

## Development checkout

```sh
git clone --branch develop/v0.2.0 https://github.com/tobiasGuta/dorkintel-mcp.git
cd dorkintel-mcp
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
```

Do not use editable source as a substitute for the qualified packaged runtime.

## Hash-verified RC2 build and deployment

The [runtime lock](../requirements/rc2-fedora-py315-x86_64.lock) contains 34 exact-version, hash-pinned wheels (including development dependencies); the [build lock](../requirements/rc2-build.lock) pins setuptools. The [package digest](../requirements/rc2-package.sha256) records the operator-produced wheel, not a downloadable release asset. The interpreter and pip remain outside these locks.

For an offline reproduction, acquire the exact locked wheels from a trusted package source on the matching platform first. The following assumes a populated private local wheelhouse including the backend wheel and uses separate, newly created environments. Build from the recorded source commit to reproduce the qualification procedure, not from an arbitrary changed working tree.

```sh
git checkout --detach d978bfdfcd974a62c72f4ffa118f81b8041ae4c0
WHEELHOUSE=/absolute/path/to/wheelhouse
python3.15 -m venv .venv-build-rc2
.venv-build-rc2/bin/python -m pip install --no-index --find-links "$WHEELHOUSE" --require-hashes --only-binary=:all: -r requirements/rc2-fedora-py315-x86_64.lock -r requirements/rc2-build.lock
.venv-build-rc2/bin/python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir ./dist-rc2 .
```

Keep the wheel and checksum in a private artifact directory. A newly built wheel need not be byte-identical to the historical artifact; do not label it as the same artifact if its digest differs. The historical checksum is in the later documentation commit, so obtain it from the RC2 documentation branch when verifying the preserved original wheel. Return to the documentation branch if desired. Do not overwrite an existing runtime.

Example installation of the preserved wheel (use actual absolute wheelhouse path):

```sh
umask 077
ROOT="$HOME/.local/share/dorkintel"
ARTIFACT="$ROOT/artifacts/rc2"
RUNTIME="$ROOT/runtime/rc2"
install -d -m 700 "$ROOT" "$ROOT/runtime" "$HOME/.config/dorkintel"
(cd "$ARTIFACT" && sha256sum -c rc2-package.sha256)
test ! -e "$RUNTIME" && python3.15 -m venv "$RUNTIME"
```

Proceed only after checksum verification succeeds and a fresh runtime exists. If a runtime already exists, stop rather than overwriting it.

```sh
"$RUNTIME/bin/python" -m pip install --no-index --find-links "$WHEELHOUSE" --require-hashes --only-binary=:all: -r requirements/rc2-fedora-py315-x86_64.lock
"$RUNTIME/bin/python" -m pip install --no-index --no-deps "$ARTIFACT/dorkintel_mcp-0.2.0rc2-py3-none-any.whl"
"$RUNTIME/bin/python" -m pip check
"$RUNTIME/bin/python" -I -c 'import dorkintel; print(dorkintel.__version__, dorkintel.__file__)'
```

The artifact directory must contain the preserved wheel and a copy of the trusted digest file. The earlier qualification ran the tests outside the checkout against the installed package; repeat offline tests after any rebuild. Do not silently replace locks or package bytes.

## Scope and shared storage

```sh
umask 077
install -d -m 700 "$HOME/.config/dorkintel" "$HOME/.local/share/dorkintel" "$HOME/.local/bin"
if [ ! -e "$HOME/.config/dorkintel/scope.json" ]; then
  install -m 600 examples/scope.example.json "$HOME/.config/dorkintel/scope.json"
fi
```

Edit the expired example manually; never extend authorization automatically. Both clients must point at the same policy file and database and use the same budgets. See [operations](operations.md).

## Credential setup

Use the provider's official API account and spending controls. Store the Brave token in the local keyring rather than client config, Git, shell history or prompts. If the token is already available in a trusted local shell variable, store it without displaying it:

```sh
printf '%s' "$BRAVE_SEARCH_API_KEY" | secret-tool store --label="DorkIntel Brave Search API" application dorkintel provider brave
unset BRAVE_SEARCH_API_KEY
```

Check that the keyring is unlocked and the lookup succeeds without printing the credential. Do not enable shell tracing.

## Separate launchers

Create a private executable named ~/.local/bin/dorkintel-execute:

```bash
#!/bin/bash
set -euo pipefail
umask 077
unset BRAVE_SEARCH_API_KEY SERPER_API_KEY DORKINTEL_SEARXNG_PORT
export DORKINTEL_READONLY=0
export DORKINTEL_SCOPE="$HOME/.config/dorkintel/scope.json"
export DORKINTEL_DB="$HOME/.local/share/dorkintel/evidence.sqlite"
export DORKINTEL_DAILY_LIMIT=20 DORKINTEL_MONTHLY_LIMIT=200
BRAVE_SEARCH_API_KEY="$(/usr/bin/secret-tool lookup application dorkintel provider brave)"
if [[ -z "$BRAVE_SEARCH_API_KEY" ]]; then
  echo "DorkIntel: Brave credential unavailable" >&2
  exit 1
fi
export BRAVE_SEARCH_API_KEY
exec "$HOME/.local/share/dorkintel/runtime/rc2/bin/python" -I -m dorkintel.server
```

Create ~/.local/bin/dorkintel-readonly:

```bash
#!/bin/bash
set -euo pipefail
umask 077
unset BRAVE_SEARCH_API_KEY SERPER_API_KEY DORKINTEL_SEARXNG_PORT
export DORKINTEL_READONLY=1
export DORKINTEL_SCOPE="$HOME/.config/dorkintel/scope.json"
export DORKINTEL_DB="$HOME/.local/share/dorkintel/evidence.sqlite"
export DORKINTEL_DAILY_LIMIT=20 DORKINTEL_MONTHLY_LIMIT=200
exec "$HOME/.local/share/dorkintel/runtime/rc2/bin/python" -I -m dorkintel.server
```

```sh
chmod 700 "$HOME/.local/bin/dorkintel-execute" "$HOME/.local/bin/dorkintel-readonly"
bash -n "$HOME/.local/bin/dorkintel-execute"
bash -n "$HOME/.local/bin/dorkintel-readonly"
```

These launchers intentionally configure only Brave. Read-only mode prevents search execution through DorkIntel but does not isolate a client with shell or filesystem access.

## Codex

Register the execution launcher once:

```sh
codex mcp add dorkintel -- "$HOME/.local/bin/dorkintel-execute"
codex mcp get dorkintel
```

Merge the following into the existing DorkIntel section of the Codex config (typically ~/.codex/config.toml, or under CODEX_HOME); replace the placeholder with your absolute home directory. Back up the config first; avoid duplicate sections.

```toml
[mcp_servers.dorkintel]
command = "/home/YOUR_USER/.local/bin/dorkintel-execute"
enabled = true
startup_timeout_sec = 30
tool_timeout_sec = 60
env_vars = ["DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR"]
```

Restart the local client and use /mcp in the CLI. Eight tools should be discovered. The desktop connection was initially unavailable; the successful CLI configuration used D-Bus forwarding and a newer Codex version. Which change fixed startup was not isolated. Desktop behavior is not separately qualified.

## Gemini via Google Antigravity

Merge this entry into the existing MCP settings rather than replacing other servers:

```json
{
  "mcpServers": {
    "dorkintel": {
      "command": "/home/YOUR_USER/.local/bin/dorkintel-readonly",
      "args": [],
      "disabledTools": ["search_scoped"]
    }
  }
}
```

The server-side read-only setting remains the enforcement boundary even if the client does not honor disabledTools. Restart/reload the client. No standalone Gemini CLI is required for this tested arrangement.

## Connection acceptance

Invoke only list_providers in each client. Expect application_version 0.2.0rc2; Codex read_only false with Brave configured, Antigravity read_only true with all providers unconfigured. No live request is needed for this check. Confirm that both clients have matching private paths. See [tool reference](tool-reference.md) for a bounded approved workflow and [operations](operations.md) for startup failures.
