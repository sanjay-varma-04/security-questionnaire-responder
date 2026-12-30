"""MCP server: exposes this project's tools to any MCP client (Claude Desktop, IDE agents, ...).

Speaks the MCP stdio transport directly: newline-delimited JSON-RPC 2.0 on stdin/stdout,
with the methods a tool server needs (initialize, ping, tools/list, tools/call).

  .venv/bin/python app/ai_agents/mcp_server.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_agents import tools  # noqa: E402

PROTOCOL_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
SERVER_INFO = {"name": "security-questionnaire-responder", "version": "1.0.0"}


def handle(msg: dict) -> dict | None:
    method, params, mid = msg.get("method"), msg.get("params") or {}, msg.get("id")
    if mid is None:
        return None  # notification (e.g. notifications/initialized): no reply

    if method == "initialize":
        version = params.get("protocolVersion")
        result = {"protocolVersion": version if version in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                  "capabilities": {"tools": {"listChanged": False}}, "serverInfo": SERVER_INFO}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tools.mcp_tool_list()}
    elif method == "tools/call":
        name = params.get("name")
        if name not in tools.TOOLS:
            return _error(mid, -32602, f"Unknown tool: {name}")
        try:
            text, is_error = json.dumps(tools.call(name, params.get("arguments") or {})), False
        except Exception as e:  # tool errors are reported to the model, not as protocol errors
            text, is_error = str(e), True
        result = {"content": [{"type": "text", "text": text}], "isError": is_error}
    else:
        return _error(mid, -32601, f"Method not found: {method}")
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _error(mid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError:
            reply = _error(None, -32700, "Parse error")
        if reply:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
