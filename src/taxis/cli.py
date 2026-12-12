"""Command-line interface for taxis."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .atlas import CANONICAL_28_ROLES, get_role
from .bwm import (
    analyze_roster_zwicky_diversity,
    recommend_bwm_role_for_task,
    solve_role_bwm,
)
from .map_compiler import compile_orchestration_map
from .mcp_server import (
    _export_agents_payload,
    _roles_to_zwicky_profiles,
    query_roles_catalog,
    serve_mcp_stdio,
)
from .rust_core import (
    benchmark_backends,
    score_zwicky_box_raw,
    solve_bwm_raw,
    verify_non_overlap_raw,
)


def _load_json_or_file(raw: str) -> Any:
    stripped = raw.strip()
    if stripped.startswith(("[", "{")):
        return json.loads(stripped)
    candidate = Path(stripped)
    if candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))
    return [part.strip() for part in stripped.split(",") if part.strip()]


def _load_json_mapping(raw: str) -> dict[str, float]:
    parsed = _load_json_or_file(raw)
    if not isinstance(parsed, dict):
        raise TypeError(f"Expected JSON object mapping, got {type(parsed).__name__}")
    return {str(k): float(v) for k, v in parsed.items()}


def _emit(payload: dict[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    for key, val in payload.items():
        if isinstance(val, (dict, list)):
            print(f"{key}: {json.dumps(val, ensure_ascii=False)}")
        else:
            print(f"{key}: {val}")


def _render_roles_markdown(res: dict[str, Any]) -> str:
    roles = res.get("roles", [])
    lines = [
        "# Taxis Canonical Role Taxonomy",
        "",
        f"- **Matched Roles:** {len(roles)}",
        "",
        "| ID | Name | Phase | Domain | Power | Tier | Write |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: |",
    ]
    for r in roles:
        write_flag = "yes" if r["write_access"] else "no"
        lines.append(
            f"| `{r['id']}` | {r['name']} | `{r['cognitive_phase']}` | "
            f"`{r['domain']}` | `{r['intelligence_power']}` | `{r['experience_tier']}` | {write_flag} |"
        )
    return "\n".join(lines)


def _render_zwicky_markdown(res: dict[str, Any]) -> str:
    lines = [
        "# Taxis Zwicky Morphological Coverage",
        "",
        f"- **Roles Analyzed:** {res.get('role_count', res.get('total_profiles', 0))}",
    ]
    if "non_overlap_verified" in res:
        lines.append(f"- **Non-Overlap Verified:** `{res['non_overlap_verified']}`")
        lines.append(f"- **Min Pairwise Distance:** `{res.get('min_pairwise_distance')}`")
        lines.append(f"- **Mean Pairwise Distance:** `{res.get('mean_pairwise_distance')}`")
    box = res.get("zwicky_box", res)
    if "occupied_cells" in box:
        lines.append(f"- **Occupied Cells:** `{box['occupied_cells']}`")
        lines.append(f"- **Coverage Ratio:** `{box['coverage_ratio']}`")
    phase_counts = box.get("phase_counts", {})
    if phase_counts:
        lines.extend(["", "| Cognitive Phase | Count |", "| :--- | ---: |"])
        for phase, count in phase_counts.items():
            lines.append(f"| `{phase}` | {count} |")
    return "\n".join(lines)


def _render_overlap_markdown(res: dict[str, Any]) -> str:
    status = "VALID" if res.get("valid") else "VIOLATIONS_FOUND"
    lines = [
        "# Bernstein Non-Overlap Verification",
        "",
        f"- **Status:** `{status}`",
        f"- **Diversity Score:** `{res.get('diversity_score')}`",
        f"- **Pairwise Min Distance:** `{res.get('pairwise_min_distance')}`",
    ]
    violations = res.get("violations", [])
    if violations:
        lines.extend(["", "## Violations"])
        for v in violations:
            lines.append(f"- `{v.get('type')}`: {v.get('detail')}")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taxis",
        description="Taxis multi-agent cognitive taxonomy, Rezaei BWM, and wave packing CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_roles = sub.add_parser("roles", help="List, filter, or search the 28 canonical roles")
    p_roles.add_argument("--phase", default=None)
    p_roles.add_argument("--domain", default=None)
    p_roles.add_argument("--power", default=None)
    p_roles.add_argument("--write-access", choices=["true", "false"], default=None)
    p_roles.add_argument("--query", default=None)
    p_roles.add_argument("--limit", type=int, default=50)
    p_roles.add_argument("--summary", action="store_true")
    p_roles.add_argument("--markdown", action="store_true")
    p_roles.add_argument("--json", action="store_true")

    p_insp = sub.add_parser("inspect", help="Inspect a canonical role by ID or legacy alias")
    p_insp.add_argument("role_id")
    p_insp.add_argument("--no-bwm", action="store_true")
    p_insp.add_argument("--markdown", action="store_true")
    p_insp.add_argument("--json", action="store_true")

    p_bwm = sub.add_parser(
        "bwm",
        help="Solve Rezaei BWM for a role, recommend a role for a task, or solve raw BWM",
    )
    p_bwm.add_argument("target", nargs="?", default=None, help="Role ID/alias or task description")
    p_bwm.add_argument("--role", default=None)
    p_bwm.add_argument("--task", default=None)
    p_bwm.add_argument("--phase", default=None)
    p_bwm.add_argument("--domain", default=None)
    p_bwm.add_argument("--write-needed", action="store_true")
    p_bwm.add_argument("--criteria", default=None, help="JSON list or CSV of criteria")
    p_bwm.add_argument("--best", default=None)
    p_bwm.add_argument("--worst", default=None)
    p_bwm.add_argument("--best-to-others", default=None, help="JSON object or file path")
    p_bwm.add_argument("--others-to-worst", default=None, help="JSON object or file path")
    p_bwm.add_argument("--backend", choices=["auto", "rust", "python"], default="auto")
    p_bwm.add_argument("--json", action="store_true")

    p_zw = sub.add_parser("zwicky", help="Analyze Zwicky morphological diversity")
    p_zw.add_argument("--roles", default=None, help="Optional CSV or JSON list of role IDs")
    p_zw.add_argument("--profiles", default=None, help="Optional JSON list or file of profiles")
    p_zw.add_argument("--backend", choices=["auto", "rust", "python"], default="auto")
    p_zw.add_argument("--markdown", action="store_true")
    p_zw.add_argument("--json", action="store_true")

    p_ov = sub.add_parser(
        "verify-overlap",
        help="Verify Bernstein non-overlap, phase isolation, and BWM diversity",
    )
    p_ov.add_argument("--assignments", required=True, help="JSON list or file path of assignments")
    p_ov.add_argument("--backend", choices=["auto", "rust", "python"], default="auto")
    p_ov.add_argument("--markdown", action="store_true")
    p_ov.add_argument("--json", action="store_true")

    p_map = sub.add_parser(
        "compile-map",
        help="Compile a goal and subtasks into a wave-packed Agent Orchestration Map",
    )
    p_map.add_argument("--goal", required=True)
    p_map.add_argument("--subtasks", required=True, help="JSON list, file path, or CSV")
    p_map.add_argument("--no-enforce", action="store_true")
    p_map.add_argument("--markdown", action="store_true")
    p_map.add_argument("--json", action="store_true")

    p_exp = sub.add_parser(
        "export-agents",
        help="Export Antigravity or platform agent Markdown files for canonical roles",
    )
    p_exp.add_argument("--roles", default=None, help="Optional CSV or JSON list of role IDs")
    p_exp.add_argument("--host", default="antigravity")
    p_exp.add_argument("--output-dir", "-o", default=None)
    p_exp.add_argument("--markdown", action="store_true")
    p_exp.add_argument("--json", action="store_true")

    p_bench = sub.add_parser("benchmark", help="Benchmark Rust worker vs Python fallback latency")
    p_bench.add_argument("--iterations", type=int, default=200)
    p_bench.add_argument("--json", action="store_true")

    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ``taxis``."""
    args = _build_parser().parse_args(argv)
    cmd = args.command

    if cmd == "mcp":
        return serve_mcp_stdio()

    if cmd == "roles":
        write_flag: bool | None = None
        if args.write_access == "true":
            write_flag = True
        elif args.write_access == "false":
            write_flag = False
        res = query_roles_catalog(
            phase=args.phase,
            domain=args.domain,
            power=args.power,
            write_access=write_flag,
            query=args.query,
            summary=bool(args.summary),
            limit=args.limit,
        )
        if args.markdown and not args.json:
            print(_render_roles_markdown(res))
        else:
            _emit(res, as_json=args.json)
        return 0

    if cmd == "inspect":
        role = get_role(args.role_id)
        if args.markdown and not args.json:
            print(role.to_markdown())
            return 0
        inspect_payload: dict[str, Any] = {"ok": True, "role": role.to_dict()}
        if not args.no_bwm:
            inspect_payload["bwm"] = solve_role_bwm(role)
        _emit(inspect_payload, as_json=args.json)
        return 0

    if cmd == "bwm":
        if args.criteria:
            if not (args.best and args.worst and args.best_to_others and args.others_to_worst):
                raise ValueError(
                    "Raw BWM requires --criteria, --best, --worst, --best-to-others, and --others-to-worst"
                )
            criteria = [str(c) for c in _load_json_or_file(args.criteria)]
            res = solve_bwm_raw(
                criteria,
                args.best,
                args.worst,
                _load_json_mapping(args.best_to_others),
                _load_json_mapping(args.others_to_worst),
                backend=args.backend,
            )
            _emit({"ok": True, **res}, as_json=args.json)
            return 0
        if args.role:
            _emit({"ok": True, **solve_role_bwm(args.role)}, as_json=args.json)
            return 0
        if args.task:
            res = recommend_bwm_role_for_task(
                args.task,
                phase=args.phase,
                domain=args.domain,
                write_needed=bool(args.write_needed),
            )
            _emit({"ok": True, **res}, as_json=args.json)
            return 0
        if args.target:
            try:
                role = get_role(args.target)
                _emit({"ok": True, **solve_role_bwm(role)}, as_json=args.json)
            except KeyError:
                res = recommend_bwm_role_for_task(
                    args.target,
                    phase=args.phase,
                    domain=args.domain,
                    write_needed=bool(args.write_needed),
                )
                _emit({"ok": True, **res}, as_json=args.json)
            return 0
        raise ValueError("Provide a role/task positional argument, --role, --task, or --criteria")

    if cmd == "zwicky":
        if args.profiles:
            profiles = _load_json_or_file(args.profiles)
            res = {"ok": True, **score_zwicky_box_raw(profiles, backend=args.backend)}
        else:
            if args.roles:
                role_ids = [str(x) for x in _load_json_or_file(args.roles)]
                roles = [get_role(rid) for rid in role_ids]
            else:
                roles = list(CANONICAL_28_ROLES)
            diversity = analyze_roster_zwicky_diversity(roles)
            box = score_zwicky_box_raw(_roles_to_zwicky_profiles(roles), backend=args.backend)
            res = {"ok": True, **diversity, "zwicky_box": box}
        if args.markdown and not args.json:
            print(_render_zwicky_markdown(res))
        else:
            _emit(res, as_json=args.json)
        return 0

    if cmd == "verify-overlap":
        assignments = _load_json_or_file(args.assignments)
        res = {"ok": True, **verify_non_overlap_raw(assignments, backend=args.backend)}
        if args.markdown and not args.json:
            print(_render_overlap_markdown(res))
        else:
            _emit(res, as_json=args.json)
        return 0 if res.get("valid", False) else 1

    if cmd == "compile-map":
        subtasks = _load_json_or_file(args.subtasks)
        omap = compile_orchestration_map(
            args.goal,
            subtasks,
            enforce_non_overlap=not args.no_enforce,
        )
        if args.markdown and not args.json:
            print(omap.to_markdown())
        else:
            _emit({"ok": True, **omap.to_dict()}, as_json=args.json)
        return 0

    if cmd == "export-agents":
        export_role_ids = [str(x) for x in _load_json_or_file(args.roles)] if args.roles else None
        res = _export_agents_payload(
            role_ids=export_role_ids,
            host=args.host,
            output_dir=args.output_dir,
        )
        if args.markdown and not args.json and "agents" in res:
            print("\n---\n".join(a["markdown"] for a in res["agents"]))
        else:
            _emit(res, as_json=args.json)
        return 0

    if cmd == "benchmark":
        res = benchmark_backends(iterations=args.iterations)
        _emit(res, as_json=args.json)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
