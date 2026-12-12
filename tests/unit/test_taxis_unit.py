"""Unit tests for taxis taxonomy, BWM solver, map compiler, Rust parity, and zero-Cyrillic hygiene."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import taxis
from taxis import (
    BWM_AXES,
    CANONICAL_28_ROLES,
    ROLES_BY_ID,
    CognitivePhase,
    ExperienceTier,
    IntelligencePower,
    RiskDoor,
    SubagentRole,
    analyze_roster_zwicky_diversity,
    compile_orchestration_map,
    export_agent_markdown,
    export_registry_bundle,
    get_role,
    list_roles,
    pack_waves_raw,
    ping_raw,
    recommend_bwm_role_for_task,
    score_zwicky_box_raw,
    search_roles,
    solve_bwm_raw,
    solve_role_bwm,
    using_rust_backend,
    verify_non_overlap_raw,
)

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")


def test_version_and_public_exports() -> None:
    assert taxis.__version__ == "1.0.2"
    assert len(CANONICAL_28_ROLES) == 28
    assert len(ROLES_BY_ID) == 28
    bundle = export_registry_bundle()
    assert bundle["role_count"] == 28
    assert len(bundle["roles"]) == 28
    assert bundle["bwm_axes"] == list(BWM_AXES)


def test_all_28_roles_have_non_empty_9_dimensions_and_unique_profiles() -> None:
    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    for role in CANONICAL_28_ROLES:
        assert isinstance(role, SubagentRole)
        assert role.id and role.id not in seen_ids
        assert role.name and role.name not in seen_names
        seen_ids.add(role.id)
        seen_names.add(role.name)

        # 9 dimensions non-empty
        assert len(role.tasks) >= 1 and all(t.strip() for t in role.tasks)
        assert role.goal.strip()
        assert role.subject.strip()
        assert role.object.strip()
        assert len(role.scope_boundaries) >= 1 and all(s.strip() for s in role.scope_boundaries)
        assert len(role.anti_scope) >= 1 and all(a.strip() for a in role.anti_scope)
        assert len(role.core_capabilities) >= 1 and all(c.strip() for c in role.core_capabilities)
        assert set(role.bwm_preferences.keys()) == set(BWM_AXES)
        for axis, score in role.bwm_preferences.items():
            assert 1.0 <= score <= 9.0, f"{role.id}.{axis}={score}"
        assert len(role.strengths) >= 1
        assert len(role.weaknesses) >= 1
        assert len(role.tools) >= 1
        assert role.domain.strip()
        assert len(role.domains) >= 1

        md = role.to_markdown()
        assert f"# {role.name}" in md
        assert "## 1. Tasks" in md
        assert "## 9. Tooling & Aliases" in md

    diversity = analyze_roster_zwicky_diversity()
    assert diversity["role_count"] == 28
    assert diversity["unique_bwm_profiles"] == 28
    assert diversity["unique_zwicky_tuples"] == 28
    assert diversity["non_overlap_verified"] is True
    assert diversity["min_pairwise_distance"] > 0.01
    assert diversity["zwicky_coverage"]["phases_covered"] == 6
    assert diversity["zwicky_coverage"]["dominant_axes_covered"] == 6


def test_role_lookup_filters_and_search() -> None:
    assert get_role("scout-researcher").id == "scout-researcher"
    assert get_role("research").id == "scout-researcher"
    assert get_role("SCOUT-RESEARCHER").id == "scout-researcher"
    with pytest.raises(KeyError):
        get_role("nonexistent-role-xyz")

    verifiers = list_roles(phase=CognitivePhase.VERIFICATION)
    assert len(verifiers) == 7
    assert all(r.cognitive_phase == CognitivePhase.VERIFICATION for r in verifiers)

    writers = list_roles(write_access=True)
    assert len(writers) >= 6
    assert all(r.write_access for r in writers)

    flash_roles = list_roles(power=IntelligencePower.FLASH)
    assert len(flash_roles) >= 5

    hits = search_roles("security cwe gate0", limit=3)
    assert hits and hits[0].id == "security-sentinel"


def test_role_validation_rejects_bad_bwm() -> None:
    with pytest.raises(ValueError, match="missing BWM axes"):
        SubagentRole(
            id="bad-role",
            name="Bad Role",
            cognitive_phase=CognitivePhase.DISCOVERY,
            domain="coding",
            domains=("coding",),
            tasks=("task",),
            goal="goal",
            subject="subject",
            object="object",
            scope_boundaries=("scope",),
            anti_scope=("anti",),
            core_capabilities=("cap",),
            bwm_preferences={"breadth_recon": 5.0},
            strengths=("s",),
            weaknesses=("w",),
            intelligence_power=IntelligencePower.FLASH,
            experience_tier=ExperienceTier.L4_FOCUSED_OPERATOR,
            risk_door=RiskDoor.READ_ONLY,
            write_access=False,
            tools=("read_file",),
        )


def test_solve_role_bwm_and_task_recommendation() -> None:
    for role in CANONICAL_28_ROLES:
        res = solve_role_bwm(role)
        weights = res["weights"]
        assert set(weights.keys()) == set(BWM_AXES)
        assert abs(sum(weights.values()) - 1.0) < 1e-4
        assert weights[res["best_axis"]] >= weights[res["worst_axis"]]

    sec_rec = recommend_bwm_role_for_task(
        "Audit SQL injection and CWE vulnerabilities",
        phase="verification",
        domain="security",
    )
    assert sec_rec["role_id"] == "security-sentinel"

    patch_rec = recommend_bwm_role_for_task(
        "Implement bounded surgical diff fix in assigned file",
        phase="execution",
        domain="coding",
        write_needed=True,
    )
    assert patch_rec["role_id"] == "junior-patcher"


def test_verify_non_overlap_catches_all_collision_types() -> None:
    # 1. WAW collision
    waw = verify_non_overlap_raw(
        [
            {
                "agent_id": "a1",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/app.py"],
                "read_paths": [],
                "target_id": "t1",
            },
            {
                "agent_id": "a2",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/app.py"],
                "read_paths": [],
                "target_id": "t2",
            },
        ]
    )
    assert waw["valid"] is False
    assert any(v["type"] == "bernstein_waw" for v in waw["violations"])

    # 2. RAW/WAR collision
    raw_war = verify_non_overlap_raw(
        [
            {
                "agent_id": "a1",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/cfg.py"],
                "read_paths": [],
                "target_id": "t1",
            },
            {
                "agent_id": "a2",
                "wave": 0,
                "cognitive_phase": "discovery",
                "write_paths": [],
                "read_paths": ["src/cfg.py"],
                "target_id": "t2",
            },
        ]
    )
    assert raw_war["valid"] is False
    assert any(v["type"] == "bernstein_raw_war" for v in raw_war["violations"])

    # 3. Phase collision (execution + verification on same target in same wave)
    phase_col = verify_non_overlap_raw(
        [
            {
                "agent_id": "junior-patcher",
                "wave": 1,
                "cognitive_phase": "execution",
                "write_paths": ["src/a.py"],
                "read_paths": [],
                "target_id": "mod",
            },
            {
                "agent_id": "code-skeptic",
                "wave": 1,
                "cognitive_phase": "verification",
                "write_paths": [],
                "read_paths": ["src/b.py"],
                "target_id": "mod",
            },
        ]
    )
    assert phase_col["valid"] is False
    assert any(v["type"] == "phase_collision" for v in phase_col["violations"])

    # 4. Author == Verifier across waves
    auth_ver = verify_non_overlap_raw(
        [
            {
                "agent_id": "junior-patcher",
                "wave": 0,
                "cognitive_phase": "execution",
                "write_paths": ["src/a.py"],
                "read_paths": [],
                "target_id": "mod",
            },
            {
                "agent_id": "junior-patcher",
                "wave": 1,
                "cognitive_phase": "verification",
                "write_paths": [],
                "read_paths": ["src/a.py"],
                "target_id": "mod",
            },
        ]
    )
    assert auth_ver["valid"] is False
    assert any(v["type"] == "author_verifier_conflict" for v in auth_ver["violations"])


def test_compile_orchestration_map_disjoint_waves_and_author_verifier_isolation() -> None:
    omap = compile_orchestration_map(
        goal="Update two modules and verify independently",
        subtasks=[
            {
                "step_id": "disc-1",
                "task": "Map symbols across module A",
                "phase": "discovery",
                "target_id": "mod-a",
            },
            {
                "step_id": "exec-a1",
                "task": "Patch module A file 1",
                "phase": "execution",
                "target_id": "mod-a",
                "owned_paths": ["src/a/one.py"],
                "depends_on": ["disc-1"],
            },
            {
                "step_id": "exec-a2",
                "task": "Patch module A file 2",
                "phase": "execution",
                "target_id": "mod-a",
                "owned_paths": ["src/a/one.py"],
                "depends_on": ["disc-1"],
            },
            {
                "step_id": "ver-a",
                "task": "Verify module A patches",
                "phase": "verification",
                "target_id": "mod-a",
                "preferred_role": "junior-patcher",
            },
        ],
    )
    assert omap.non_overlap_verified is True
    assert len(omap.waves) >= 3
    by_id = {s.step_id: s for s in omap.steps}
    assert by_id["exec-a1"].wave != by_id["exec-a2"].wave
    assert by_id["ver-a"].role_id != by_id["exec-a1"].role_id
    assert by_id["ver-a"].cognitive_phase == CognitivePhase.VERIFICATION
    assert by_id["ver-a"].wave > max(by_id["exec-a1"].wave, by_id["exec-a2"].wave)

    md = omap.to_markdown()
    assert "# Agent Orchestration Map" in md
    assert "PASSED" in md


def test_export_agent_markdown_has_frontmatter_and_9_sections() -> None:
    role = get_role("dialectical-arbiter")
    md = export_agent_markdown(role, host="platform")
    assert "name: dialectical-arbiter" in md
    assert "host: platform" in md
    assert "inheritCustomizations: false" in md
    assert "## 1. Identity & Cognitive Phase" in md
    assert "## 9. Strengths, Weaknesses & Tooling" in md


def test_rust_vs_python_fallback_parity() -> None:
    ping_py = ping_raw(backend="python")
    assert ping_py["pong"] is True

    criteria = list(BWM_AXES)
    b2o = {
        "breadth_recon": 4.0,
        "divergent_novelty": 5.0,
        "structural_planning": 2.0,
        "deep_reasoning": 1.0,
        "surgical_execution": 3.0,
        "adversarial_skepticism": 8.0,
    }
    o2w = {
        "breadth_recon": 2.0,
        "divergent_novelty": 2.0,
        "structural_planning": 4.0,
        "deep_reasoning": 8.0,
        "surgical_execution": 3.0,
        "adversarial_skepticism": 1.0,
    }
    py_bwm = solve_bwm_raw(
        criteria, "deep_reasoning", "adversarial_skepticism", b2o, o2w, backend="python"
    )

    assignments = [
        {
            "agent_id": "a1",
            "wave": 0,
            "cognitive_phase": "execution",
            "subject": "s1",
            "object": "o1",
            "write_paths": ["src/a.py"],
            "read_paths": ["README.md"],
            "target_id": "mod-a",
            "bwm_weights": py_bwm["weights"],
        },
        {
            "agent_id": "a2",
            "wave": 0,
            "cognitive_phase": "execution",
            "subject": "s2",
            "object": "o2",
            "write_paths": ["src/a.py"],
            "read_paths": [],
            "target_id": "mod-b",
            "bwm_weights": {"breadth_recon": 0.7, "deep_reasoning": 0.3},
        },
    ]
    py_ov = verify_non_overlap_raw(assignments, backend="python")

    profiles = [
        {
            "id": r.id,
            "cognitive_phase": r.cognitive_phase.value,
            "bwm_best": solve_role_bwm(r)["best_axis"],
            "risk_door": r.risk_door.value,
            "domain": r.domain,
        }
        for r in CANONICAL_28_ROLES
    ]
    py_zw = score_zwicky_box_raw(profiles, backend="python")

    tasks = [
        {
            "task_id": "t0",
            "agent_id": "scout-researcher",
            "cognitive_phase": "discovery",
            "write_paths": ["scratch/map.json"],
            "read_paths": ["src/main.py"],
            "target_id": "core",
            "depends_on": [],
            "model_tier": "flash",
        },
        {
            "task_id": "t1",
            "agent_id": "junior-patcher",
            "cognitive_phase": "execution",
            "write_paths": ["src/main.py"],
            "read_paths": ["scratch/map.json"],
            "target_id": "core",
            "depends_on": ["t0"],
            "model_tier": "standard",
        },
    ]
    py_pack = pack_waves_raw(tasks, backend="python")

    if using_rust_backend():
        assert ping_raw(backend="rust") == ping_py
        rs_bwm = solve_bwm_raw(
            criteria, "deep_reasoning", "adversarial_skepticism", b2o, o2w, backend="rust"
        )
        assert rs_bwm["consistent"] == py_bwm["consistent"]
        assert abs(rs_bwm["xi"] - py_bwm["xi"]) < 1e-4
        for ax in criteria:
            assert abs(rs_bwm["weights"][ax] - py_bwm["weights"][ax]) < 1e-4

        rs_ov = verify_non_overlap_raw(assignments, backend="rust")
        assert rs_ov["valid"] == py_ov["valid"]
        assert len(rs_ov["violations"]) == len(py_ov["violations"])
        assert abs(rs_ov["diversity_score"] - py_ov["diversity_score"]) < 1e-4

        rs_zw = score_zwicky_box_raw(profiles, backend="rust")
        assert rs_zw["occupied_cells"] == py_zw["occupied_cells"]
        assert rs_zw["phase_counts"] == py_zw["phase_counts"]
        assert rs_zw["best_axis_counts"] == py_zw["best_axis_counts"]

        rs_pack = pack_waves_raw(tasks, backend="rust")
        assert rs_pack["waves"] == py_pack["waves"]
        assert rs_pack["cycle_detected"] == py_pack["cycle_detected"]


def test_zero_cyrillic_in_repository() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    scan_targets = [
        repo_root / "README.md",
        repo_root / "pyproject.toml",
        *(repo_root / "src").rglob("*.py"),
        *(repo_root / "rust" / "src").rglob("*.rs"),
        *(repo_root / "tests").rglob("*.py"),
    ]
    offenders: list[str] = []
    for path in scan_targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if CYRILLIC_RE.search(text):
            offenders.append(str(path))
    assert offenders == [], f"Found Cyrillic characters in: {offenders}"
