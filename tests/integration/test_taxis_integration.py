"""Integration tests for all 9 CLI subcommands and all 8 MCP tools over stdio."""

from __future__ import annotations

import io
import json
from pathlib import Path

from taxis.cli import main as cli_main
from taxis.mcp_server import (
    MAX_STDIN_LINE_BYTES,
    MCP_TOOLS,
    SERVER_NAME,
    SERVER_VERSION,
    serve_mcp_stdio,
)


def test_cli_all_subcommands_end_to_end(tmp_path: Path, capsys) -> None:
    # 1. roles
    assert cli_main(["roles", "--phase", "verification", "--json"]) == 0
    roles_out = json.loads(capsys.readouterr().out)
    assert roles_out["count"] == 7

    assert cli_main(["roles", "--phase", "discovery", "--markdown"]) == 0
    assert "| `scout-researcher` |" in capsys.readouterr().out

    # 2. inspect
    assert cli_main(["inspect", "research", "--json"]) == 0
    insp_out = json.loads(capsys.readouterr().out)
    assert insp_out["role"]["id"] == "scout-researcher"
    assert "bwm" in insp_out

    assert cli_main(["inspect", "scout-researcher", "--markdown"]) == 0
    assert "# Scout Researcher" in capsys.readouterr().out

    # 3. bwm (role, task, and raw matrix)
    assert cli_main(["bwm", "--role", "apex-champion", "--json"]) == 0
    bwm_role = json.loads(capsys.readouterr().out)
    assert bwm_role["best_axis"] == "deep_reasoning"

    assert (
        cli_main(["bwm", "--task", "Audit CWE security flaws", "--phase", "verification", "--json"])
        == 0
    )
    bwm_task = json.loads(capsys.readouterr().out)
    assert bwm_task["role_id"] == "security-sentinel"

    assert (
        cli_main(
            [
                "bwm",
                "--criteria",
                "a,b,c",
                "--best",
                "a",
                "--worst",
                "c",
                "--best-to-others",
                '{"a":1,"b":3,"c":7}',
                "--others-to-worst",
                '{"a":7,"b":3,"c":1}',
                "--json",
            ]
        )
        == 0
    )
    bwm_raw = json.loads(capsys.readouterr().out)
    assert bwm_raw["weights"]["a"] > bwm_raw["weights"]["c"]

    # 4. zwicky
    assert cli_main(["zwicky", "--json"]) == 0
    zw_out = json.loads(capsys.readouterr().out)
    assert zw_out["role_count"] == 28
    assert zw_out["non_overlap_verified"] is True

    # 5. verify-overlap (valid and invalid)
    valid_file = tmp_path / "valid.json"
    valid_file.write_text(
        json.dumps(
            [
                {
                    "agent_id": "scout-researcher",
                    "wave": 0,
                    "cognitive_phase": "discovery",
                    "write_paths": [],
                    "read_paths": ["src/a.py"],
                    "target_id": "mod",
                },
                {
                    "agent_id": "junior-patcher",
                    "wave": 1,
                    "cognitive_phase": "execution",
                    "write_paths": ["src/a.py"],
                    "read_paths": [],
                    "target_id": "mod",
                },
            ]
        ),
        encoding="utf-8",
    )
    assert cli_main(["verify-overlap", "--assignments", str(valid_file), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["valid"] is True

    invalid_json = json.dumps(
        [
            {
                "agent_id": "a1",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/x.py"],
                "read_paths": [],
                "target_id": "t1",
            },
            {
                "agent_id": "a2",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/x.py"],
                "read_paths": [],
                "target_id": "t2",
            },
        ]
    )
    assert cli_main(["verify-overlap", "--assignments", invalid_json, "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["valid"] is False

    # 6. compile-map
    assert (
        cli_main(
            [
                "compile-map",
                "--goal",
                "Build and verify parser",
                "--subtasks",
                '[{"step_id":"s1","task":"Map parser","phase":"discovery","target_id":"parser"},{"step_id":"s2","task":"Patch parser","phase":"execution","target_id":"parser","owned_paths":["src/p.py"]},{"step_id":"s3","task":"Verify parser","phase":"verification","target_id":"parser"}]',
                "--json",
            ]
        )
        == 0
    )
    map_out = json.loads(capsys.readouterr().out)
    assert map_out["non_overlap_verified"] is True
    assert len(map_out["waves"]) >= 3

    # 7. export-agents
    out_dir = tmp_path / "agents_md"
    assert (
        cli_main(
            [
                "export-agents",
                "--roles",
                "scout-researcher,code-skeptic",
                "--host",
                "antigravity",
                "--output-dir",
                str(out_dir),
                "--json",
            ]
        )
        == 0
    )
    exp_out = json.loads(capsys.readouterr().out)
    assert exp_out["count"] == 2
    assert (out_dir / "scout-researcher.md").is_file()
    assert (out_dir / "code-skeptic.md").is_file()

    # 8. benchmark
    assert cli_main(["benchmark", "--iterations", "5", "--json"]) == 0
    bench_out = json.loads(capsys.readouterr().out)
    assert bench_out["ok"] is True
    assert bench_out["iterations"] == 5


def test_mcp_stdio_all_8_tools_initialize_and_line_guard() -> None:
    assert len(MCP_TOOLS) == 8
    requests = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2026-07-28"},
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "taxis_list_roles", "arguments": {"phase": "planning"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "taxis_inspect_role",
                "arguments": {"role_id": "code-skeptic", "markdown": True},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "taxis_solve_bwm",
                "arguments": {"role_id": "bwi-inventor"},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "taxis_zwicky_diversity",
                "arguments": {},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {
                "name": "taxis_verify_overlap",
                "arguments": {
                    "assignments": [
                        {
                            "agent_id": "a1",
                            "wave": 0,
                            "cognitive_phase": "execution",
                            "write_paths": ["src/x.py"],
                            "read_paths": [],
                            "target_id": "m",
                        },
                        {
                            "agent_id": "a2",
                            "wave": 0,
                            "cognitive_phase": "execution",
                            "write_paths": ["src/y.py"],
                            "read_paths": [],
                            "target_id": "n",
                        },
                    ]
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {
                "name": "taxis_compile_map",
                "arguments": {
                    "goal": "Implement and review feature",
                    "subtasks": ["Search files", "Patch module", "Verify patch"],
                    "markdown": True,
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 9,
            "method": "tools/call",
            "params": {
                "name": "taxis_export_agents",
                "arguments": {"role_id": "release-governor", "host": "generic"},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {"name": "taxis_benchmark", "arguments": {"iterations": 5}},
        },
    ]

    oversized = "z" * (MAX_STDIN_LINE_BYTES + 10)
    raw_input = "\n".join(json.dumps(r) for r in requests) + "\n" + oversized + "\n"
    stdout = io.StringIO()
    assert serve_mcp_stdio(stdin=io.StringIO(raw_input), stdout=stdout) == 0

    responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    by_id = {r.get("id"): r for r in responses if r.get("id") is not None}

    init_res = by_id[1]["result"]
    assert init_res["protocolVersion"] == "2026-07-28"
    assert init_res["serverInfo"] == {"name": SERVER_NAME, "version": SERVER_VERSION}

    tool_names = {t["name"] for t in by_id[2]["result"]["tools"]}
    assert tool_names == {
        "taxis_list_roles",
        "taxis_inspect_role",
        "taxis_solve_bwm",
        "taxis_zwicky_diversity",
        "taxis_verify_overlap",
        "taxis_compile_map",
        "taxis_export_agents",
        "taxis_benchmark",
    }

    for req_id in range(3, 11):
        res = by_id[req_id]["result"]
        assert res["isError"] is False
        payload = json.loads(res["content"][0]["text"])
        assert payload["ok"] is True

    assert json.loads(by_id[3]["result"]["content"][0]["text"])["count"] == 3
    assert "markdown" in json.loads(by_id[4]["result"]["content"][0]["text"])
    assert json.loads(by_id[5]["result"]["content"][0]["text"])["best_axis"] == "divergent_novelty"
    assert json.loads(by_id[6]["result"]["content"][0]["text"])["role_count"] == 28
    assert json.loads(by_id[7]["result"]["content"][0]["text"])["valid"] is True
    assert json.loads(by_id[8]["result"]["content"][0]["text"])["non_overlap_verified"] is True
    assert json.loads(by_id[9]["result"]["content"][0]["text"])["count"] == 1
    assert json.loads(by_id[10]["result"]["content"][0]["text"])["iterations"] == 5

    # Verify 4 MiB line guard error emitted
    assert any(r.get("id") is None and r.get("error", {}).get("code") == -32600 for r in responses)
