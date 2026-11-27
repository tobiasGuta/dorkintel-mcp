"""Local stdio MCP. Configuration is controlled outside the AI tool interface."""
import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .core import PRESETS, PROVIDERS
from .providers import configured
from .service import Service
import httpx

mcp = FastMCP("DorkIntel")
home = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "dorkintel"
service = Service(
    Path(os.environ.get("DORKINTEL_SCOPE", str(Path.home() / ".config/dorkintel/scope.json"))),
    Path(os.environ.get("DORKINTEL_DB", str(home / "evidence.sqlite"))),
    readonly=os.environ.get("DORKINTEL_READONLY", "1") != "0",
)


@mcp.tool()
def list_providers() -> dict:
    """List search adapters, fixed public-resource presets and process mode."""
    return {"providers": [{"id": p, "configured": configured(p)} for p in PROVIDERS],
            "presets": list(PRESETS), "read_only": service.readonly,
            "operator_fidelity": "not live qualified"}


@mcp.tool()
def preview_query(host: str, preset: str, provider: str, filetype: str = "") -> dict:
    """Compile an authorized public-resource search without sending network traffic."""
    return service.preview(host, preset, provider, filetype)


@mcp.tool()
def search_scoped(host: str, preset: str, provider: str, filetype: str = "",
                  max_results: int = 10) -> dict:
    """Search an explicitly authorized host for public resources. No direct target contact."""
    try:
        return service.execute(host, preset, provider, filetype, max_results)
    except httpx.HTTPStatusError as exc:
        # Do not expose provider response bodies, headers, or request URLs.
        return {"status": "provider_error", "http_status": exc.response.status_code}
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return {"status": "error", "error_type": type(exc).__name__}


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


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
