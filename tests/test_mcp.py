import json
import subprocess
import sys
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent / "app" / "ai_agents" / "mcp_server.py"


def talk(messages: list[dict], tmp_path) -> list[dict]:
    """Start the MCP server over stdio, send messages, return its replies."""
    proc = subprocess.run([sys.executable, str(SERVER)], input="".join(json.dumps(m) + "\n" for m in messages),
                          capture_output=True, text=True, timeout=60, env={"AGENT_DATA_DIR": str(tmp_path)})
    return [json.loads(line) for line in proc.stdout.splitlines()]


def test_mcp_handshake_list_and_call(tmp_path):
    init, tools, search, ticket, unknown = talk([
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "search_policies", "arguments": {"query": "encryption at rest"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "create_ticket", "arguments": {"question": "SOC 2?", "team": "compliance", "reason": "x"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "nope"},
    ], tmp_path)

    assert init["result"]["protocolVersion"] == "2025-06-18"
    assert "tools" in init["result"]["capabilities"]
    assert {t["name"] for t in tools["result"]["tools"]} >= {"search_policies", "search_memory", "create_ticket"}
    hits = json.loads(search["result"]["content"][0]["text"])
    assert hits[0]["source"] == "encryption_policy.md > Encryption at Rest"
    assert json.loads(ticket["result"]["content"][0]["text"])["id"] == "T-1"
    assert unknown["error"]["code"] == -32601


def test_tool_errors_are_reported_not_crashed(tmp_path):
    [reply] = talk([{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                     "params": {"name": "search_policies", "arguments": {}}}], tmp_path)
    assert reply["result"]["isError"] is True
