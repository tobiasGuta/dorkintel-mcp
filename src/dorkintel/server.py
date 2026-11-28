"""Local stdio MCP. Configuration is controlled outside the AI tool interface."""
import os
import logging
from . import __version__
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .core import PRESETS, PROVIDERS
from .providers import configured
from .service import Service
import httpx
import sqlite3
import anyio

mcp = FastMCP("DorkIntel")
# Suppress transport logs containing confidential query URLs.
for name in ("httpx", "httpcore"):
    logging.getLogger(name).setLevel(logging.CRITICAL + 1)
    logging.getLogger(name).disabled = True
home = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "dorkintel"
service = Service(
    Path(os.environ.get("DORKINTEL_SCOPE", str(Path.home() / ".config/dorkintel/scope.json"))),
    Path(os.environ.get("DORKINTEL_DB", str(home / "evidence.sqlite"))),
    readonly=os.environ.get("DORKINTEL_READONLY", "1") != "0",
)


@mcp.tool()
def list_providers() -> dict:
    """List search adapters, fixed public-resource presets and process mode."""
    return {"application_version": __version__, "providers": [{"id": p, "configured": configured(p),
             "qualification": "experimental" if p.startswith("searxng_") else "candidate",
             "operators": {"site": "compiled_unverified", "quoted_phrase": "compiled_unverified",
                           "filetype_pdf": "compiled_unverified" if p in ("brave", "google", "searxng_google") else "unsupported"}} for p in PROVIDERS],
            "presets": list(PRESETS), "read_only": service.readonly,
            "operator_fidelity": "not live qualified"}


@mcp.tool()
def preview_query(host: str, preset: str, provider: str, filetype: str = "") -> dict:
    """Compile an authorized public-resource search without sending network traffic."""
    return service.preview(host, preset, provider, filetype)


@mcp.tool()
async def search_scoped(host: str, preset: str, provider: str, filetype: str = "",
                  max_results: int = 10) -> dict:
    """Search an explicitly authorized host for public resources. No direct target contact."""
    try:
        # FastMCP may invoke synchronous tools on its active event loop.
        # Keep SQLite, flock and the adapter's asyncio.run in a worker thread.
        # AnyIO's default non-abandoning cancellation preserves the lifecycle.
        return await anyio.to_thread.run_sync(
            service.execute, host, preset, provider, filetype, max_results)
    except httpx.HTTPStatusError as exc:
        # Do not expose provider response bodies, headers, or request URLs.
        return {"status": "provider_error", "http_status": exc.response.status_code}
    except (httpx.HTTPError, ValueError, OSError, sqlite3.Error) as exc:
        # Fixed local policy messages only, no query or provider response content.
        known = {"Daily request budget exhausted", "Monthly request budget exhausted",
                 "Provider circuit open", "Provider cooldown: try again later",
                 "Read-only profile cannot execute searches", "Provider not configured",
                 "Another search is in progress"}
        return {"status": "error", "error_type": type(exc).__name__,
                "reason": str(exc) if str(exc) in known else "request_rejected"}


@mcp.tool()
def list_search_history(limit: int = 20) -> list[dict]:
    """Read local observations matching the currently valid scope snapshot."""
    return service.history(limit)


@mcp.tool()
def get_search_evidence(evidence_id: str) -> dict | None:
    """Read a single evidence record by ID under the current scope."""
    return service.get(evidence_id)


@mcp.tool()
def compare_results(first_id: str, second_id: str) -> dict:
    """Compare URL projections across equivalent search intents."""
    return service.compare(first_id, second_id)


@mcp.tool()
def get_usage() -> dict:
    """Local aggregate request accounting and last observed provider health; no network."""
    return service.usage()


@mcp.tool()
def export_evidence(evidence_id: str) -> dict:
    """Return a versioned evidence envelope, limited to the active scope."""
    record = service.get(evidence_id)
    if record is None:
        return {"status": "not_available"}
    return {"schema": "dorkintel.export.v1", "evidence": record}


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
