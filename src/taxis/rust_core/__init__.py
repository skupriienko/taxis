"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    """Return True if the compiled Pure Safe Rust worker binary is active."""
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'taxis-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend '{backend}'. Expected 'auto', 'rust', or 'python'.")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    """Ping the active backend via Rust worker or Python fallback."""
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def solve_bwm_raw(
    criteria: Sequence[str],
    best: str,
    worst: str,
    best_to_others: Mapping[str, float],
    others_to_worst: Mapping[str, float],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Solve Rezaei's linear/minimax Best-Worst Method via Rust or Python fallback."""
    norm_criteria, norm_b2o, norm_o2w = fallback.normalize_bwm_payload(
        criteria, best, worst, best_to_others, others_to_worst
    )
    payload = {
        "criteria": norm_criteria,
        "best": best,
        "worst": worst,
        "best_to_others": norm_b2o,
        "others_to_worst": norm_o2w,
    }
    res = _dispatch("solve_bwm", payload, backend)
    return (
        res
        if res is not None
        else fallback.solve_bwm(norm_criteria, best, worst, norm_b2o, norm_o2w)
    )


def verify_non_overlap_raw(
    assignments: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Verify Bernstein non-overlap, phase separation, and BWM capability diversity."""
    norm_assignments = fallback.normalize_assignments_payload(assignments)
    res = _dispatch("verify_non_overlap", {"assignments": norm_assignments}, backend)
    return res if res is not None else fallback.verify_non_overlap(norm_assignments)


def score_zwicky_box_raw(
    profiles: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Score morphological Zwicky box coverage across 6 cognitive phases and 6 BWM axes."""
    norm_profiles = fallback.normalize_profiles_payload(profiles)
    res = _dispatch("score_zwicky_box", {"profiles": norm_profiles}, backend)
    return res if res is not None else fallback.score_zwicky_box(norm_profiles)


def pack_waves_raw(
    tasks: Sequence[Mapping[str, Any]],
    *,
    backend: str = "auto",
) -> dict[str, Any]:
    """Deterministically pack tasks into Bernstein-disjoint topological waves 0..K."""
    norm_tasks = fallback.normalize_tasks_payload(tasks)
    res = _dispatch("pack_waves", {"tasks": norm_tasks}, backend)
    return res if res is not None else fallback.pack_waves(norm_tasks)


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    """Benchmark pure-Python fallback vs Pure Safe Rust worker latency."""
    iters = max(1, min(int(iterations), 5000))
    sample_criteria = [
        "breadth_recon",
        "divergent_novelty",
        "structural_planning",
        "deep_reasoning",
        "surgical_execution",
        "adversarial_skepticism",
    ]
    sample_b2o = {
        "breadth_recon": 4.0,
        "divergent_novelty": 5.0,
        "structural_planning": 2.0,
        "deep_reasoning": 1.0,
        "surgical_execution": 3.0,
        "adversarial_skepticism": 8.0,
    }
    sample_o2w = {
        "breadth_recon": 2.0,
        "divergent_novelty": 2.0,
        "structural_planning": 4.0,
        "deep_reasoning": 8.0,
        "surgical_execution": 3.0,
        "adversarial_skepticism": 1.0,
    }
    sample_assignments = [
        {
            "agent_id": "planner-1",
            "wave": 0,
            "cognitive_phase": "planning",
            "subject": "arch",
            "object": "spec",
            "write_paths": ["docs/spec.md"],
            "read_paths": ["README.md"],
            "target_id": "module-a",
            "bwm_weights": {
                "structural_planning": 0.5,
                "deep_reasoning": 0.3,
                "breadth_recon": 0.2,
            },
        },
        {
            "agent_id": "scout-1",
            "wave": 0,
            "cognitive_phase": "discovery",
            "subject": "repo",
            "object": "symbols",
            "write_paths": ["scratch/map.json"],
            "read_paths": ["src/app.py"],
            "target_id": "module-b",
            "bwm_weights": {
                "breadth_recon": 0.6,
                "deep_reasoning": 0.2,
                "adversarial_skepticism": 0.2,
            },
        },
    ]
    sample_profiles = [
        {
            "id": "scout",
            "cognitive_phase": "discovery",
            "bwm_best": "breadth_recon",
            "risk_door": "READ_ONLY",
            "domain": "coding",
        },
        {
            "id": "patcher",
            "cognitive_phase": "execution",
            "bwm_best": "surgical_execution",
            "risk_door": "TWO_WAY_DOOR",
            "domain": "coding",
        },
    ]
    sample_tasks = [
        {
            "task_id": "t0",
            "agent_id": "scout",
            "cognitive_phase": "discovery",
            "write_paths": ["scratch/scout.json"],
            "read_paths": ["src/main.py"],
            "target_id": "core",
            "depends_on": [],
            "model_tier": "flash",
        },
        {
            "task_id": "t1",
            "agent_id": "patcher",
            "cognitive_phase": "execution",
            "write_paths": ["src/main.py"],
            "read_paths": ["scratch/scout.json"],
            "target_id": "core",
            "depends_on": ["t0"],
            "model_tier": "standard",
        },
    ]

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.solve_bwm(
            sample_criteria, "deep_reasoning", "adversarial_skepticism", sample_b2o, sample_o2w
        )
        fallback.verify_non_overlap(sample_assignments)
        fallback.score_zwicky_box(sample_profiles)
        fallback.pack_waves(sample_tasks)
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        rust_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(rust_iters):
            solve_bwm_raw(
                sample_criteria,
                "deep_reasoning",
                "adversarial_skepticism",
                sample_b2o,
                sample_o2w,
                backend="rust",
            )
            verify_non_overlap_raw(sample_assignments, backend="rust")
            score_zwicky_box_raw(sample_profiles, backend="rust")
            pack_waves_raw(sample_tasks, backend="rust")
        rust_us = ((time.perf_counter() - t1) / rust_iters) * 1_000_000.0

    speedup = round(py_us / rust_us, 2) if (rust_us is not None and rust_us > 0) else None
    return {
        "ok": True,
        "iterations": iters,
        "rust_available": rust_avail,
        "rust_forbid_unsafe": True,
        "backend_active": "rust" if rust_avail else "python",
        "python_us_per_call": round(py_us, 2),
        "rust_us_per_call": round(rust_us, 2) if rust_us is not None else None,
        "speedup": speedup,
    }


__all__ = [
    "benchmark_backends",
    "pack_waves_raw",
    "ping_raw",
    "score_zwicky_box_raw",
    "solve_bwm_raw",
    "using_rust_backend",
    "verify_non_overlap_raw",
]
