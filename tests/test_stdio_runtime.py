"""Exercise real FastMCP stdio dispatch with network-free provider fixtures."""
import asyncio
from datetime import datetime, timedelta, timezone
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import pytest


# Only substitute the HTTP transport in the child. The real adapter, service,
# ledger, MCP registration and stdio request/response path remain in use.
CHILD = """
import os
import httpx
import sys
from dorkintel import providers

def reply(request):
    assert request.url.host == "api.search.brave.com"
    assert request.headers["X-Subscription-Token"] == "fixture-not-a-real-key"
    assert request.url.params["q"] == 'site:example.com "documentation"'
    print("FIXTURE_HTTP_CALL", file=sys.stderr, flush=True)
    if os.environ["FIXTURE_STATUS"] == "429":
        return httpx.Response(429, json={"error": "private-fixture-body"})
    return httpx.Response(200, json={"web": {"results": [
        {"url": "https://example.com/docs"}]}})

# Fail closed even if transport injection accidentally stops working.
def deny_sync(self, request):
    raise AssertionError("Unexpected real HTTPX network transport")

async def deny_async(self, request):
    raise AssertionError("Unexpected real HTTPX network transport")

httpx.HTTPTransport.handle_request = deny_sync
httpx.AsyncHTTPTransport.handle_async_request = deny_async

real_search = providers._search

async def fixture_search(plan, count, transport=None):
    assert transport is None
    return await real_search(plan, count, transport=httpx.MockTransport(reply))

providers._search = fixture_search
from dorkintel.server import main
main()
"""


@pytest.mark.parametrize("status", ["200", "429"])
def test_search_over_stdio(tmp_path, status):
    tmp_path.chmod(0o700)
    scope = tmp_path / "scope.json"
    scope.write_text(json.dumps({
        "allowed_hosts": ["example.com"],
        "excluded_hosts": [],
        "authorization_reference": "offline fixture",
        "expires_at": (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
    }))
    scope.chmod(0o600)
    env = {
        **os.environ,
        "BRAVE_SEARCH_API_KEY": "fixture-not-a-real-key",
        "SERPER_API_KEY": "",
        "DORKINTEL_SEARXNG_PORT": "",
        "DORKINTEL_SCOPE": str(scope),
        "DORKINTEL_DB": str(tmp_path / "evidence.sqlite"),
        "DORKINTEL_READONLY": "0",
        "DORKINTEL_DAILY_LIMIT": "1",
        "DORKINTEL_MONTHLY_LIMIT": "1",
        "FIXTURE_STATUS": status,
    }
    params = StdioServerParameters(command=sys.executable, args=["-c", CHILD], env=env)
    logfile = tmp_path / "stderr.log"

    async def exercise(errlog):
        async with asyncio.timeout(30):
            async with stdio_client(params, errlog=errlog) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    async def call(name, arguments=None):
                        result = await session.call_tool(name, arguments or {})
                        assert not result.isError, result
                        return json.loads(result.content[0].text)
                    assert len((await session.list_tools()).tools) == 8
                    assert (await call("list_providers"))["application_version"] == "0.2.0rc2"
                    args = {"host": "example.com", "preset": "documentation",
                            "provider": "brave", "max_results": 10}
                    result = await call("search_scoped", args)
                    assert result["status"] == ("ok" if status == "200" else "rate_limited"), result
                    assert len(result["results"]) == (1 if status == "200" else 0)
                    assert not result["target_contacted_by_dorkintel"]
                    stored = await call("get_search_evidence", {"evidence_id": result["id"]})
                    assert stored == result
                    exported = await call("export_evidence", {"evidence_id": result["id"]})
                    assert exported["evidence"] == result
                    usage = await call("get_usage")
                    assert usage["daily_used"] == 1 and usage["monthly_used"] == 1
                    if status == "429":
                        assert usage["providers"][0]["circuit_open"]
                    blocked = await call("search_scoped", args)
                    assert blocked["reason"] == "Daily request budget exhausted"

    with logfile.open("w") as errlog:
        asyncio.run(exercise(errlog))
    logs = logfile.read_text()
    assert logs.count("FIXTURE_HTTP_CALL") == 1, "Mock transport must execute exactly once"
    assert "Unexpected real HTTPX network transport" not in logs
    for forbidden in ("fixture-not-a-real-key", "private-fixture-body",
                      "site:example.com", "HTTP Request:", "was never awaited"):
        assert forbidden not in logs
