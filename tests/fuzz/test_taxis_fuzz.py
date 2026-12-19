"""Deterministic fuzz tests for MCP stdio framing, JSON-RPC handlers, search, and compilers."""

from __future__ import annotations

import io
import json
import random

from taxis import compile_orchestration_map, search_roles, verify_non_overlap_raw
from taxis.mcp_server import MAX_STDIN_LINE_BYTES, handle_jsonrpc_request, serve_mcp_stdio


def test_fuzz_mcp_stdio_malformed_and_oversized_lines() -> None:
    rng = random.Random(20261207)
    lines: list[str] = []
    for i in range(40):
        choice = i % 5
        if choice == 0:
            lines.append("{broken-json-" + str(rng.randint(1, 9999)))
        elif choice == 1:
            lines.append("   \n")
        elif choice == 2:
            lines.append(json.dumps([1, 2, 3]))
        elif choice == 3:
            lines.append(json.dumps({"jsonrpc": "2.0", "id": i, "method": f"unknown/{i}"}))
        else:
            lines.append(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": i,
                        "method": "tools/call",
                        "params": {
                            "name": "taxis_inspect_role",
                            "arguments": {"role_id": "invalid"},
                        },
                    }
                )
            )
    oversized_payload = "x" * (MAX_STDIN_LINE_BYTES + 128)
    lines.append(oversized_payload)
    lines.append(json.dumps({"jsonrpc": "2.0", "id": 999, "method": "ping"}))

    stdin = io.StringIO("\n".join(lines) + "\n")
    stdout = io.StringIO()
    rc = serve_mcp_stdio(stdin=stdin, stdout=stdout)
    assert rc == 0

    responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    assert any(r.get("error", {}).get("code") == -32700 for r in responses)
    assert any(r.get("error", {}).get("code") == -32600 for r in responses)
    assert any(r.get("error", {}).get("code") == -32601 for r in responses)
    assert any(r.get("id") == 999 and r.get("result") == {} for r in responses)


def test_fuzz_search_compile_and_overlap_resilience() -> None:
    rng = random.Random(42)
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789-_ /:"
    for idx in range(50):
        token = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 24)))
        hits = search_roles(token, limit=5)
        assert len(hits) <= 5

        omap = compile_orchestration_map(
            goal=f"Fuzz goal {idx}: {token}",
            subtasks=[f"Task {token}", {"task": f"Verify {token}", "phase": "verification"}],
        )
        assert len(omap.steps) == 2

        ov = verify_non_overlap_raw(
            [
                {
                    "agent_id": token or "a0",
                    "wave": idx % 3,
                    "cognitive_phase": "discovery",
                    "write_paths": [],
                    "read_paths": [f"./{token.strip() or 'f'}.py"],
                    "target_id": "t0",
                }
            ],
            backend="python",
        )
        assert "valid" in ov


def test_fuzz_jsonrpc_notifications_return_none() -> None:
    assert handle_jsonrpc_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert handle_jsonrpc_request({"jsonrpc": "2.0", "method": "ping"}) is None
