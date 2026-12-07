"""Mutation-sensitivity tests verifying contracts reject subtle logic perturbations."""

from __future__ import annotations

import copy

from taxis.rust_core import fallback


def test_mutation_bwm_best_worst_swap_changes_weights() -> None:
    criteria = ["a", "b", "c", "d"]
    b2o = {"a": 1.0, "b": 3.0, "c": 5.0, "d": 9.0}
    o2w = {"a": 9.0, "b": 4.0, "c": 2.0, "d": 1.0}

    baseline = fallback.solve_bwm(criteria, "a", "d", b2o, o2w)
    mutated = fallback.solve_bwm(criteria, "d", "a", o2w, b2o)
    assert baseline["weights"]["a"] > baseline["weights"]["d"]
    assert mutated["weights"]["d"] > mutated["weights"]["a"]
    assert baseline["weights"] != mutated["weights"]


def test_mutation_overlap_wave_perturbation_flips_validity() -> None:
    base = [
        {
            "agent_id": "writer-1",
            "wave": 0,
            "cognitive_phase": "execution",
            "subject": "s1",
            "object": "o1",
            "write_paths": ["src/core.py"],
            "read_paths": [],
            "target_id": "core",
            "bwm_weights": {"surgical_execution": 0.9, "deep_reasoning": 0.1},
        },
        {
            "agent_id": "reader-1",
            "wave": 1,
            "cognitive_phase": "discovery",
            "subject": "s2",
            "object": "o2",
            "write_paths": [],
            "read_paths": ["src/core.py"],
            "target_id": "docs",
            "bwm_weights": {"breadth_recon": 0.9, "deep_reasoning": 0.1},
        },
    ]
    assert fallback.verify_non_overlap(base)["valid"] is True

    # Mutant 1: move reader into wave 0 (RAW/WAR collision)
    m_raw = copy.deepcopy(base)
    m_raw[1]["wave"] = 0
    assert fallback.verify_non_overlap(m_raw)["valid"] is False

    # Mutant 2: make reader a verifier with same agent_id and target_id across waves
    m_av = copy.deepcopy(base)
    m_av[1]["agent_id"] = "writer-1"
    m_av[1]["cognitive_phase"] = "verification"
    m_av[1]["target_id"] = "core"
    m_av[1]["read_paths"] = ["src/other.py"]
    res_av = fallback.verify_non_overlap(m_av)
    assert res_av["valid"] is False
    assert any(v["type"] == "author_verifier_conflict" for v in res_av["violations"])

    # Mutant 3: subject+object collision in same wave
    m_so = copy.deepcopy(base)
    m_so[1]["wave"] = 0
    m_so[1]["read_paths"] = []
    m_so[1]["subject"] = "s1"
    m_so[1]["object"] = "o1"
    res_so = fallback.verify_non_overlap(m_so)
    assert res_so["valid"] is False
    assert any(v["type"] == "subject_object_collision" for v in res_so["violations"])


def test_mutation_pack_waves_cycle_detection() -> None:
    acyclic = [
        {
            "task_id": "t1",
            "agent_id": "a1",
            "cognitive_phase": "discovery",
            "write_paths": ["p1"],
            "read_paths": [],
            "target_id": "t",
            "depends_on": [],
            "model_tier": "flash",
        },
        {
            "task_id": "t2",
            "agent_id": "a2",
            "cognitive_phase": "execution",
            "write_paths": ["p2"],
            "read_paths": ["p1"],
            "target_id": "t",
            "depends_on": ["t1"],
            "model_tier": "standard",
        },
    ]
    assert fallback.pack_waves(acyclic)["cycle_detected"] is False

    cyclic = copy.deepcopy(acyclic)
    cyclic[0]["depends_on"] = ["t2"]
    assert fallback.pack_waves(cyclic)["cycle_detected"] is True


def test_mutation_zwicky_coverage_sensitivity() -> None:
    one = [
        {
            "id": "r1",
            "cognitive_phase": "discovery",
            "bwm_best": "breadth_recon",
            "risk_door": "READ_ONLY",
            "domain": "coding",
        }
    ]
    two = one + [
        {
            "id": "r2",
            "cognitive_phase": "verification",
            "bwm_best": "adversarial_skepticism",
            "risk_door": "READ_ONLY",
            "domain": "security",
        }
    ]
    s1 = fallback.score_zwicky_box(one)
    s2 = fallback.score_zwicky_box(two)
    assert s2["occupied_cells"] > s1["occupied_cells"]
    assert len(s2["underrepresented_axes"]) <= len(s1["underrepresented_axes"])
