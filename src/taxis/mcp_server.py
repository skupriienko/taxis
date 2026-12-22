"""Zero-dependency 8-tool Stdio JSON-RPC 2.0 MCP server for taxis."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import IO, Any

from .atlas import (
    CANONICAL_28_ROLES,
    export_registry_bundle,
    get_role,
    list_roles,
    search_roles,
)
from .bwm import (
    analyze_roster_zwicky_diversity,
    recommend_bwm_role_for_task,
    solve_role_bwm,
)
from .map_compiler import compile_orchestration_map, export_agent_markdown
from .models import BWM_AXES, CognitivePhase, IntelligencePower, SubagentRole
from .rust_core import (
    benchmark_backends,
    score_zwicky_box_raw,
    solve_bwm_raw,
    verify_non_overlap_raw,
)

SUPPORTED_PROTOCOL_VERSIONS = ("2026-07-28", "2025-11-25", "2024-11-05")
MAX_STDIN_LINE_BYTES = 4_194_304
SERVER_NAME = "taxis-mcp"
SERVER_VERSION = "1.0.4"

MCP_TOOLS: tuple[dict[str, Any], ...] = (
    {
        "name": "taxis_list_roles",
        "description": (
            "List, filter, or search the 28 canonical subagent taxonomy roles across "
            "6 cognitive phases, domains, intelligence powers, and write-access flags."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phase": {
                    "type": "string",
                    "enum": [p.value for p in CognitivePhase],
                },
                "domain": {"type": "string"},
                "power": {
                    "type": "string",
                    "enum": [p.value for p in IntelligencePower],
                },
                "write_access": {"type": "boolean"},
                "query": {"type": "string"},
                "summary": {"type": "boolean", "default": False},
                "limit": {"type": "integer", "default": 50},
            },
        },
    },
    {
        "name": "taxis_inspect_role",
        "description": (
            "Inspect one canonical subagent role by ID or legacy alias, including all "
            "9 cognitive dimensions, BWM weights, and optional Markdown rendering."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "role_id": {"type": "string"},
                "include_bwm": {"type": "boolean", "default": True},
                "markdown": {"type": "boolean", "default": False},
            },
            "required": ["role_id"],
        },
    },
    {
        "name": "taxis_solve_bwm",
        "description": (
            "Solve Rezaei's Best-Worst Method for a canonical role, recommend the best "
            "role for a task description, or solve a raw BWM pairwise preference matrix."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "role_id": {"type": "string"},
                "task": {"type": "string"},
                "phase": {"type": "string"},
                "domain": {"type": "string"},
                "write_needed": {"type": "boolean", "default": False},
                "criteria": {"type": "array", "items": {"type": "string"}},
                "best": {"type": "string"},
                "worst": {"type": "string"},
                "best_to_others": {"type": "object"},
                "others_to_worst": {"type": "object"},
                "backend": {
                    "type": "string",
                    "enum": ["auto", "rust", "python"],
                    "default": "auto",
                },
            },
        },
    },
    {
        "name": "taxis_zwicky_diversity",
        "description": (
            "Compute Zwicky morphological box coverage and pairwise BWM capability "
            "diversity for the canonical 28-role roster, a role subset, or custom profiles."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "role_ids": {"type": "array", "items": {"type": "string"}},
                "profiles": {"type": "array", "items": {"type": "object"}},
                "backend": {
                    "type": "string",
                    "enum": ["auto", "rust", "python"],
                    "default": "auto",
                },
            },
        },
    },
    {
        "name": "taxis_verify_overlap",
        "description": (
            "Verify Bernstein WAW/RAW/WAR write-set disjointness, cognitive phase "
            "separation, author-verifier isolation, and BWM diversity across assignments."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "assignments": {"type": "array", "items": {"type": "object"}},
                "backend": {
                    "type": "string",
                    "enum": ["auto", "rust", "python"],
                    "default": "auto",
                },
            },
            "required": ["assignments"],
        },
    },
    {
        "name": "taxis_compile_map",
        "description": (
            "Compile a goal and list of subtasks into a wave-scheduled, Bernstein-disjoint "
            "Agent Orchestration Map with BWM role matching and author-verifier separation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal": {"type": "string"},
                "subtasks": {"type": "array"},
                "enforce_non_overlap": {"type": "boolean", "default": True},
                "markdown": {"type": "boolean", "default": False},
            },
            "required": ["goal", "subtasks"],
        },
    },
    {
        "name": "taxis_export_agents",
        "description": (
            "Export Antigravity or generic agent Markdown definitions with YAML frontmatter "
            "and 9 structured cognitive sections for canonical roles."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "role_id": {"type": "string"},
                "role_ids": {"type": "array", "items": {"type": "string"}},
                "host": {"type": "string", "default": "antigravity"},
                "output_dir": {"type": "string"},
            },
        },
    },
    {
        "name": "taxis_benchmark",
        "description": "Benchmark Pure Safe Rust worker vs pure-Python fallback latency.",
        "inputSchema": {
            "type": "object",
            "properties": {"iterations": {"type": "integer", "default": 200}},
        },
    },
)


def _roles_to_zwicky_profiles(roles: list[SubagentRole]) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    for role in roles:
        bwm = solve_role_bwm(role)
        profiles.append(
            {
                "id": role.id,
                "cognitive_phase": role.cognitive_phase.value,
                "bwm_best": bwm["best_axis"],
                "risk_door": role.risk_door.value,
                "domain": role.domain,
            }
        )
    return profiles


def query_roles_catalog(
    *,
    phase: str | None = None,
    domain: str | None = None,
    power: str | None = None,
    write_access: bool | None = None,
    query: str | None = None,
    summary: bool = False,
    limit: int = 50,
) -> dict[str, Any]:
    """Filter or search the 28-role canonical taxonomy for CLI and MCP callers."""
    if summary and not any(v is not None for v in (phase, domain, power, write_access, query)):
        return {"ok": True, **export_registry_bundle()}

    capped_limit = max(1, int(limit))
    if query:
        candidates = search_roles(query, limit=max(capped_limit, len(CANONICAL_28_ROLES)))
        filtered = list_roles(
            phase=phase,
            domain=domain,
            power=power,
            write_access=write_access,
        )
        allowed_ids = {r.id for r in filtered}
        matched = [r for r in candidates if r.id in allowed_ids]
    else:
        matched = list_roles(
            phase=phase,
            domain=domain,
            power=power,
            write_access=write_access,
        )

    capped = matched[:capped_limit]
    return {
        "ok": True,
        "count": len(matched),
        "returned": len(capped),
        "bwm_axes": list(BWM_AXES),
        "roles": [r.to_dict() for r in capped],
    }


def _export_agents_payload(
    *,
    role_id: str | None = None,
    role_ids: list[str] | None = None,
    host: str = "antigravity",
    output_dir: str | None = None,
) -> dict[str, Any]:
    if role_id:
        roles = [get_role(role_id)]
    elif role_ids:
        roles = [get_role(str(rid)) for rid in role_ids]
    else:
        roles = list(CANONICAL_28_ROLES)

    rendered = [(role.id, export_agent_markdown(role, host=host)) for role in roles]
    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        written_files: list[str] = []
        for rid, content in rendered:
            safe_name = Path(rid).name
            if not safe_name or safe_name != rid or ".." in safe_name:
                raise ValueError(f"Unsafe role identifier for filename: {rid!r}")
            target_file = out_path / f"{safe_name}.md"
            target_file.write_text(content, encoding="utf-8")
            written_files.append(str(target_file))
        return {
            "ok": True,
            "host": host,
            "count": len(written_files),
            "output_dir": str(out_path),
            "files": written_files,
        }

    return {
        "ok": True,
        "host": host,
        "count": len(rendered),
        "agents": [
            {"role_id": rid, "filename": f"{rid}.md", "markdown": content}
            for rid, content in rendered
        ],
    }


def handle_tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Dispatch one MCP tool invocation and return a JSON-serializable dict."""
    if name == "taxis_list_roles":
        raw_write = args.get("write_access")
        write_flag = bool(raw_write) if raw_write is not None else None
        return query_roles_catalog(
            phase=args.get("phase"),
            domain=args.get("domain"),
            power=args.get("power"),
            write_access=write_flag,
            query=args.get("query"),
            summary=bool(args.get("summary", False)),
            limit=int(args.get("limit", 50)),
        )

    if name == "taxis_inspect_role":
        role = get_role(str(args["role_id"]))
        res: dict[str, Any] = {"ok": True, "role": role.to_dict()}
        if bool(args.get("include_bwm", True)):
            res["bwm"] = solve_role_bwm(role)
        if bool(args.get("markdown", False)):
            res["markdown"] = role.to_markdown()
        return res

    if name == "taxis_solve_bwm":
        backend = str(args.get("backend", "auto"))
        if "criteria" in args and args["criteria"] is not None:
            res = solve_bwm_raw(
                args["criteria"],
                str(args["best"]),
                str(args["worst"]),
                dict(args["best_to_others"]),
                dict(args["others_to_worst"]),
                backend=backend,
            )
            return {"ok": True, **res}
        if args.get("role_id"):
            return {"ok": True, **solve_role_bwm(str(args["role_id"]))}
        if args.get("task"):
            return {
                "ok": True,
                **recommend_bwm_role_for_task(
                    str(args["task"]),
                    phase=args.get("phase"),
                    domain=args.get("domain"),
                    write_needed=bool(args.get("write_needed", False)),
                ),
            }
        raise ValueError(
            "Provide 'role_id', 'task', or raw BWM arguments "
            "('criteria', 'best', 'worst', 'best_to_others', 'others_to_worst')"
        )

    if name == "taxis_zwicky_diversity":
        backend = str(args.get("backend", "auto"))
        if args.get("profiles") is not None:
            box = score_zwicky_box_raw(args["profiles"], backend=backend)
            return {"ok": True, **box}
        raw_ids = args.get("role_ids")
        roles = (
            [get_role(str(rid)) for rid in raw_ids]
            if raw_ids is not None
            else list(CANONICAL_28_ROLES)
        )
        diversity = analyze_roster_zwicky_diversity(roles)
        box = score_zwicky_box_raw(_roles_to_zwicky_profiles(roles), backend=backend)
        return {"ok": True, **diversity, "zwicky_box": box}

    if name == "taxis_verify_overlap":
        backend = str(args.get("backend", "auto"))
        res = verify_non_overlap_raw(args["assignments"], backend=backend)
        return {"ok": True, **res}

    if name == "taxis_compile_map":
        omap = compile_orchestration_map(
            str(args["goal"]),
            args["subtasks"],
            enforce_non_overlap=bool(args.get("enforce_non_overlap", True)),
        )
        res = {"ok": True, **omap.to_dict()}
        if bool(args.get("markdown", False)):
            res["markdown"] = omap.to_markdown()
        return res

    if name == "taxis_export_agents":
        return _export_agents_payload(
            role_id=args.get("role_id"),
            role_ids=args.get("role_ids"),
            host=str(args.get("host", "antigravity")),
            output_dir=args.get("output_dir"),
        )

    if name == "taxis_benchmark":
        return benchmark_backends(iterations=int(args.get("iterations", 200)))

    raise KeyError(f"Unknown tool: {name}")


def handle_jsonrpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request object (returns None for notifications)."""
    req_id = req.get("id")
    method = str(req.get("method", ""))
    params = req.get("params") or {}

    if method.startswith("notifications/") or req_id is None:
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        client_ver = str(params.get("protocolVersion", SUPPORTED_PROTOCOL_VERSIONS[0]))
        chosen = (
            client_ver
            if client_ver in SUPPORTED_PROTOCOL_VERSIONS
            else SUPPORTED_PROTOCOL_VERSIONS[0]
        )
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": chosen,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": list(MCP_TOOLS)}}
    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = dict(params.get("arguments") or {})
        try:
            res = handle_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_mcp_stdio(stdin: IO[str] | None = None, stdout: IO[str] | None = None) -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP server with 4 MiB stdin line guard."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    read_limit = MAX_STDIN_LINE_BYTES + 2

    while True:
        raw_line = in_stream.readline(read_limit)
        if not raw_line:
            break
        oversized = len(raw_line) == read_limit and not raw_line.endswith("\n")
        if oversized:
            while True:
                tail = in_stream.readline(read_limit)
                if not tail or tail.endswith("\n"):
                    break
        elif len(raw_line.rstrip("\r\n").encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            oversized = True

        if oversized:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32600,
                    "message": f"Request line exceeds maximum length of {MAX_STDIN_LINE_BYTES} bytes",
                },
            }
            out_stream.write(json.dumps(err) + "\n")
            out_stream.flush()
            continue

        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
            out_stream.write(json.dumps(err) + "\n")
            out_stream.flush()
            continue

        if isinstance(req, dict):
            resp = handle_jsonrpc_request(req)
            if resp is not None:
                out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
                out_stream.flush()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``taxis-mcp`` stdio server."""
    parser = argparse.ArgumentParser(
        prog="taxis-mcp",
        description="Zero-dependency 8-tool Stdio JSON-RPC 2.0 MCP server for taxis.",
    )
    parser.add_argument("--version", action="version", version=f"{SERVER_NAME} {SERVER_VERSION}")
    parser.parse_args(argv)
    return serve_mcp_stdio()


if __name__ == "__main__":
    sys.exit(main())
