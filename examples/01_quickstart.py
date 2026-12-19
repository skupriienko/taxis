#!/usr/bin/env python3
"""Quickstart example for taxis: role lookup, BWM solving, and Bernstein-disjoint wave packing."""

from __future__ import annotations

import taxis


def main() -> None:
    role = taxis.get_role("scout-researcher")
    bwm = taxis.solve_role_bwm(role)
    print("Role:", role.id, "phase:", role.cognitive_phase.value, "best_axis:", bwm["best_axis"])

    rec = taxis.recommend_bwm_role_for_task(
        "Audit SQL injection vectors and Gate 0 boundaries",
        phase="verification",
        domain="security",
    )
    assert rec["role_id"] == "security-sentinel"
    print("Recommended role:", rec["role_id"], "score:", rec["score"])

    omap = taxis.compile_orchestration_map(
        goal="Refactor parser and verify security invariants",
        subtasks=[
            {
                "step_id": "s1",
                "task": "Map parser call sites",
                "phase": "discovery",
                "target_id": "parser",
            },
            {
                "step_id": "s2",
                "task": "Patch parser module",
                "phase": "execution",
                "target_id": "parser",
                "owned_paths": ["src/parser.py"],
                "depends_on": ["s1"],
            },
            {
                "step_id": "s3",
                "task": "Patch cli module",
                "phase": "execution",
                "target_id": "cli",
                "owned_paths": ["src/cli.py"],
                "depends_on": ["s1"],
            },
            {
                "step_id": "s4",
                "task": "Audit parser patch",
                "phase": "verification",
                "target_id": "parser",
            },
        ],
    )
    assert omap.non_overlap_verified
    print("Non-overlap verified:", omap.non_overlap_verified, "waves:", len(omap.waves))


if __name__ == "__main__":
    main()
