"""First-call check: starts the MCP server over stdio the way Claude Code does and calls `voice_status`.

Why it exists: in 0.1.1 the first tool call of an installed copy never returned on Windows (no sound, no log line).
The server imported its engine - and with it numpy's native libraries - only at that first call, while another
thread already sat in a blocking read on the stdin pipe; on Windows that load does not come back. A handshake alone
(`initialize`, `tools/list`) did not show it, which is why the install checks of 0.1.1 passed. This check makes the
call. It plays no sound, opens no microphone and contacts nothing.

Run with the install's own Python (the one in `.venv`):
    python tests/check_mcp_first_call.py [seconds]      exit 0 = the call returned, 1 = it hung or failed
Needs the `mcp` package, which the installer puts in `.venv`.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

from mcp import ClientSession as McpStdioSession  # stdio pipes to a local child process, no network
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parent.parent / "app" / "server.py"
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with stdio_client(params) as (reader, writer):
        async with McpStdioSession(reader, writer) as session:
            t0 = time.time()
            try:
                await asyncio.wait_for(session.initialize(), LIMIT)
            except asyncio.TimeoutError:
                print("FAIL: no handshake within %.0f s" % LIMIT)
                return 1
            print("handshake in %.1f s" % (time.time() - t0))
            t0 = time.time()
            try:
                result = await asyncio.wait_for(session.call_tool("voice_status", {}), LIMIT)
            except asyncio.TimeoutError:
                print("FAIL: the first tool call did not return within %.0f s (the 0.1.1 hang)" % LIMIT)
                return 1
            text = " ".join(getattr(part, "text", "") for part in result.content)
            print("first tool call returned in %.1f s: %s" % (time.time() - t0, text[:120]))
            return 0


if __name__ == "__main__":
    try:
        code = asyncio.run(main())
    except Exception as exc:  # noqa: BLE001
        print("FAIL: %s: %s" % (type(exc).__name__, exc))
        code = 1
    print("FIRST CALL CHECK: %s" % ("PASS" if code == 0 else "FAIL"))
    sys.exit(code)
