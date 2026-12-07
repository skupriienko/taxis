"""Hypothesis property-based tests for BWM invariants, Bernstein verification, and wave packing."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from taxis import (
    BWM_AXES,
    CognitivePhase,
    compile_orchestration_map,
    pack_waves_raw,
    solve_bwm_raw,
    using_rust_backend,
    verify_non_overlap_raw,
)

_SCORE_ST = st.integers(min_value=1, max_value=9).map(float)


@settings(max_examples=40, deadline=None)
@given(
    scores=st.lists(_SCORE_ST, min_size=6, max_size=6),
    best_idx=st.integers(min_value=0, max_value=5),
    worst_idx=st.integers(min_value=0, max_value=5),
)
def test_bwm_weights_simplex_and_bounds(
    scores: list[float], best_idx: int, worst_idx: int
) -> None:
    if best_idx == worst_idx:
        worst_idx = (best_idx + 1) % 6
    criteria = list(BWM_AXES)
    best = criteria[best_idx]
    worst = criteria[worst_idx]
    b2o = {criteria[i]: (1.0 if i == best_idx else scores[i]) for i in range(6)}
    o2w = {criteria[i]: (1.0 if i == worst_idx else scores[i]) for i in range(6)}
    o2w[best] = b2o[worst]

    res = solve_bwm_raw(criteria, best, worst, b2o, o2w, backend="python")
    weights = res["weights"]
    assert set(weights.keys()) == set(criteria)
    assert all(0.0 <= w <= 1.0 for w in weights.values())
    assert abs(sum(weights.values()) - 1.0) < 1e-4
    assert res["xi"] >= 0.0

    if using_rust_backend():
        rs = solve_bwm_raw(criteria, best, worst, b2o, o2w, backend="rust")
        assert abs(sum(rs["weights"].values()) - 1.0) < 1e-4
        assert abs(rs["xi"] - res["xi"]) < 1e-3


@settings(max_examples=30, deadline=None)
@given(
    shared_path=st.sampled_from(["src/a.py", "src/b.py", "docs/readme.md"]),
    same_wave=st.booleans(),
)
def test_bernstein_waw_symmetry_property(shared_path: str, same_wave: bool) -> None:
    wave_b = 0 if same_wave else 1
    assignments = [
        {
            "agent_id": "agent-alpha",
            "wave": 0,
            "cognitive_phase": "execution",
            "subject": "alpha",
            "object": "file",
            "write_paths": [shared_path],
            "read_paths": [],
            "target_id": "t-alpha",
            "bwm_weights": {"surgical_execution": 0.8, "deep_reasoning": 0.2},
        },
        {
            "agent_id": "agent-beta",
            "wave": wave_b,
            "cognitive_phase": "execution",
            "subject": "beta",
            "object": "other",
            "write_paths": [shared_path],
            "read_paths": [],
            "target_id": "t-beta",
            "bwm_weights": {"breadth_recon": 0.7, "deep_reasoning": 0.3},
        },
    ]
    res = verify_non_overlap_raw(assignments, backend="python")
    rev = verify_non_overlap_raw(list(reversed(assignments)), backend="python")
    assert res["valid"] is (not same_wave)
    assert rev["valid"] == res["valid"]
    assert len(res["violations"]) == len(rev["violations"])


@settings(max_examples=25, deadline=None)
@given(
    n_writers=st.integers(min_value=2, max_value=6),
    share_same_path=st.booleans(),
)
def test_compile_map_and_pack_waves_disjointness_property(
    n_writers: int, share_same_path: bool
) -> None:
    subtasks = []
    for i in range(n_writers):
        path = "src/shared.py" if share_same_path else f"src/mod_{i}.py"
        subtasks.append(
            {
                "step_id": f"exec-{i}",
                "task": f"Implement patch {i}",
                "phase": CognitivePhase.EXECUTION.value,
                "target_id": f"target-{i}",
                "owned_paths": [path],
            }
        )
    omap = compile_orchestration_map("Property test map", subtasks)
    assert omap.non_overlap_verified is True
    if share_same_path:
        assert len({s.wave for s in omap.steps}) == n_writers
    else:
        assert len({s.wave for s in omap.steps}) == 1

    raw_tasks = [
        {
            "task_id": f"t-{i}",
            "agent_id": f"agent-{i}",
            "cognitive_phase": "execution",
            "write_paths": ["src/shared.py" if share_same_path else f"src/mod_{i}.py"],
            "read_paths": [],
            "target_id": f"target-{i}",
            "depends_on": [],
            "model_tier": "flash",
        }
        for i in range(n_writers)
    ]
    packed = pack_waves_raw(raw_tasks, backend="python")
    assert packed["cycle_detected"] is False
    if share_same_path:
        assert len(packed["waves"]) == n_writers
    else:
        assert len(packed["waves"]) == 1
