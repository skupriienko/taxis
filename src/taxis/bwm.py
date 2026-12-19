from __future__ import annotations

import inspect
import math
from collections.abc import Iterable, Sequence
from functools import lru_cache
from typing import Any

from .atlas import CANONICAL_28_ROLES, get_role
from .models import BWM_AXES, CognitivePhase, SubagentRole

# Rezaei (2015) Consistency Index table keyed by a_BW in 1..9
_BWM_CONSISTENCY_INDEX: dict[int, float] = {
    1: 0.00,
    2: 0.44,
    3: 1.00,
    4: 1.63,
    5: 2.30,
    6: 3.00,
    7: 3.73,
    8: 4.47,
    9: 5.23,
}

_AXIS_KEYWORDS: dict[str, tuple[str, ...]] = {
    "breadth_recon": (
        "search",
        "map",
        "discover",
        "recon",
        "inventory",
        "explore",
        "scan",
        "read",
        "trace",
        "memory",
        "context",
        "question",
        "clarify",
        "stage",
        "preflight",
        "fixture",
    ),
    "divergent_novelty": (
        "invent",
        "triz",
        "ifr",
        "brainstorm",
        "ideate",
        "novel",
        "creative",
        "contradiction",
        "diverge",
        "alternative",
        "zwicky",
        "concept",
    ),
    "structural_planning": (
        "plan",
        "orchestrate",
        "schedule",
        "wave",
        "dag",
        "spec",
        "triad",
        "decompose",
        "roadmap",
        "schema",
        "catalog",
        "mcp",
        "tool",
        "workflow",
    ),
    "deep_reasoning": (
        "architect",
        "invariant",
        "arbitrate",
        "synthesis",
        "trade-off",
        "strategy",
        "economics",
        "portfolio",
        "tax",
        "wealth",
        "career",
        "harness",
        "telemetry",
        "reason",
    ),
    "surgical_execution": (
        "implement",
        "patch",
        "edit",
        "fix",
        "refactor",
        "write",
        "test",
        "tdd",
        "pytest",
        "optimize",
        "benchmark",
        "profile",
        "prose",
        "rhetoric",
        "speech",
        "encyclopedia",
        "transduce",
        "ste100",
    ),
    "adversarial_skepticism": (
        "verify",
        "audit",
        "review",
        "skeptic",
        "security",
        "cwe",
        "exploit",
        "redteam",
        "fuzz",
        "visual",
        "ui",
        "accessibility",
        "eval",
        "judge",
        "release",
        "semver",
        "rollback",
        "critic",
    ),
}

_PHASE_AXIS_PRIORS: dict[CognitivePhase, str] = {
    CognitivePhase.DISCOVERY: "breadth_recon",
    CognitivePhase.DIVERGENCE: "divergent_novelty",
    CognitivePhase.PLANNING: "structural_planning",
    CognitivePhase.REASONING: "deep_reasoning",
    CognitivePhase.EXECUTION: "surgical_execution",
    CognitivePhase.VERIFICATION: "adversarial_skepticism",
}


def _get_rust_fn(name: str) -> Any | None:
    try:
        from . import rust_core
    except ImportError:
        return None
    return getattr(rust_core, name, None)


def _to_pairwise_vectors(
    preferences: dict[str, float],
) -> tuple[str, str, list[float], list[float]]:
    scores = [float(preferences[axis]) for axis in BWM_AXES]
    best_idx = max(range(len(BWM_AXES)), key=lambda i: (scores[i], -i))
    worst_idx = min(range(len(BWM_AXES)), key=lambda i: (scores[i], i))
    v_max = scores[best_idx]
    v_min = scores[worst_idx]

    if math.isclose(v_max, v_min, abs_tol=1e-9):
        a_b = [1.0] * len(BWM_AXES)
        a_w = [1.0] * len(BWM_AXES)
    else:
        span = v_max - v_min
        a_b = [1.0 + 8.0 * (v_max - s) / span for s in scores]
        a_w = [1.0 + 8.0 * (s - v_min) / span for s in scores]
        a_b[best_idx] = 1.0
        a_w[worst_idx] = 1.0
    return BWM_AXES[best_idx], BWM_AXES[worst_idx], a_b, a_w


def _solve_bwm_linear_py(
    best_idx: int,
    worst_idx: int,
    a_b: Sequence[float],
    a_w: Sequence[float],
) -> tuple[list[float], float]:
    """Exact pure-Python solver for Rezaei's linear Best-Worst Method minimax LP."""
    n = len(a_b)
    if best_idx == worst_idx:
        return [1.0 / n] * n, 0.0

    other_indices = [j for j in range(n) if j not in (best_idx, worst_idx)]
    a_bw = max(1.0, float(a_b[worst_idx]))

    def _bounds_for_wb(w_w: float, xi: float) -> tuple[float, float]:
        lb = max(0.0, a_bw * w_w - xi)
        ub = min(1.0, a_bw * w_w + xi)
        for j in other_indices:
            prod = a_b[j] * a_w[j]
            margin = xi * (1.0 + a_b[j])
            lb = max(lb, prod * w_w - margin)
            ub = min(ub, prod * w_w + margin)
        return lb, ub

    def _sum_range(w_b: float, w_w: float, xi: float) -> tuple[float, float]:
        s_min = w_b + w_w
        s_max = w_b + w_w
        for j in other_indices:
            lo = max(0.0, (w_b - xi) / a_b[j], a_w[j] * w_w - xi)
            hi = min(1.0, (w_b + xi) / a_b[j], a_w[j] * w_w + xi)
            s_min += lo
            s_max += hi
        return s_min, s_max

    def _find_ww_interval(xi: float) -> tuple[float, float] | None:
        lo, hi = 0.0, 1.0 / a_bw + xi
        for _ in range(32):
            m1 = lo + (hi - lo) / 3.0
            m2 = hi - (hi - lo) / 3.0
            lb1, ub1 = _bounds_for_wb(m1, xi)
            lb2, ub2 = _bounds_for_wb(m2, xi)
            if (ub1 - lb1) < (ub2 - lb2):
                lo = m1
            else:
                hi = m2
        peak_w = 0.5 * (lo + hi)
        p_lb, p_ub = _bounds_for_wb(peak_w, xi)
        if p_ub - p_lb < -1e-11:
            return None

        # Bisect left boundary
        l_lo, l_hi = 0.0, peak_w
        for _ in range(30):
            mid = 0.5 * (l_lo + l_hi)
            lb, ub = _bounds_for_wb(mid, xi)
            if ub - lb >= -1e-11:
                l_hi = mid
            else:
                l_lo = mid
        ww_lo = l_hi

        # Bisect right boundary
        r_lo, r_hi = peak_w, 1.0 / a_bw + xi
        for _ in range(30):
            mid = 0.5 * (r_lo + r_hi)
            lb, ub = _bounds_for_wb(mid, xi)
            if ub - lb >= -1e-11:
                r_lo = mid
            else:
                r_hi = mid
        ww_hi = r_lo
        return ww_lo, ww_hi

    def _feasible_at(xi: float) -> tuple[bool, float]:
        interval = _find_ww_interval(xi)
        if interval is None:
            return False, 0.0
        ww_lo, ww_hi = interval

        lb0, _ = _bounds_for_wb(ww_lo, xi)
        s_min0, _ = _sum_range(lb0, ww_lo, xi)
        if s_min0 > 1.0 + 1e-10:
            return False, ww_lo

        # Find largest w_w in [ww_lo, ww_hi] such that s_min(lb_B(w_w), w_w) <= 1
        lo, hi = ww_lo, ww_hi
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            lb_m, _ = _bounds_for_wb(mid, xi)
            s_min_m, _ = _sum_range(lb_m, mid, xi)
            if s_min_m <= 1.0 + 1e-10:
                lo = mid
            else:
                hi = mid
        w1 = lo
        _, ub1 = _bounds_for_wb(w1, xi)
        _, s_max1 = _sum_range(ub1, w1, xi)
        return s_max1 >= 1.0 - 1e-10, w1

    xi_lo, xi_hi = 0.0, 1.0
    for _ in range(34):
        mid = 0.5 * (xi_lo + xi_hi)
        ok, _ = _feasible_at(mid)
        if ok:
            xi_hi = mid
        else:
            xi_lo = mid

    xi_star = xi_hi
    _, w_w = _feasible_at(xi_star)
    lb_b, ub_b = _bounds_for_wb(w_w, xi_star)

    # Bisect w_B in [lb_b, ub_b] so that sum_range straddles 1.0
    b_lo, b_hi = lb_b, ub_b
    for _ in range(32):
        mid = 0.5 * (b_lo + b_hi)
        s_min_m, s_max_m = _sum_range(mid, w_w, xi_star)
        if s_max_m < 1.0:
            b_lo = mid
        elif s_min_m > 1.0:
            b_hi = mid
        else:
            b_lo = b_hi = mid
            break
    w_b = 0.5 * (b_lo + b_hi)

    lows: dict[int, float] = {}
    highs: dict[int, float] = {}
    for j in other_indices:
        lows[j] = max(0.0, (w_b - xi_star) / a_b[j], a_w[j] * w_w - xi_star)
        highs[j] = min(1.0, (w_b + xi_star) / a_b[j], a_w[j] * w_w + xi_star)

    weights = [0.0] * n
    weights[best_idx] = w_b
    weights[worst_idx] = w_w
    base_sum = w_b + w_w + sum(lows.values())
    slack_cap = sum(max(0.0, highs[j] - lows[j]) for j in other_indices)
    alpha = 0.0 if slack_cap <= 1e-12 else max(0.0, min(1.0, (1.0 - base_sum) / slack_cap))
    for j in other_indices:
        weights[j] = lows[j] + alpha * max(0.0, highs[j] - lows[j])

    total = sum(weights)
    if total > 0.0:
        weights = [w / total for w in weights]
    return weights, max(0.0, xi_star)


def _try_rust_bwm(
    best_idx: int,
    worst_idx: int,
    a_b: list[float],
    a_w: list[float],
    preferences: dict[str, float],
) -> tuple[list[float], float] | None:
    fn = _get_rust_fn("solve_bwm_raw")
    if fn is None:
        return None
    try:
        sig = inspect.signature(fn)
        params = list(sig.parameters.keys())
        if len(params) == 1:
            raw = fn(preferences)
        elif len(params) == 2:
            raw = fn(a_b, a_w)
        elif len(params) == 4:
            raw = fn(best_idx, worst_idx, a_b, a_w)
        else:
            raw = fn(best_to_others=a_b, others_to_worst=a_w)
    except (TypeError, ValueError, RuntimeError):
        return None

    if isinstance(raw, dict):
        if "weights" in raw:
            w_raw = raw["weights"]
            if isinstance(w_raw, dict):
                weights = [float(w_raw[axis]) for axis in BWM_AXES]
            else:
                weights = [float(x) for x in w_raw]
            xi = float(raw.get("xi", 0.0))
            if len(weights) == len(BWM_AXES) and sum(weights) > 0:
                return weights, xi
    elif isinstance(raw, (list, tuple)) and len(raw) == 2 and isinstance(raw[0], (list, tuple)):
        weights = [float(x) for x in raw[0]]
        xi = float(raw[1])
        if len(weights) == len(BWM_AXES) and sum(weights) > 0:
            return weights, xi
    elif isinstance(raw, (list, tuple)) and len(raw) == len(BWM_AXES):
        weights = [float(x) for x in raw]
        if sum(weights) > 0:
            return weights, 0.0
    return None


@lru_cache(maxsize=128)
def _solve_bwm_cached(
    prefs_key: tuple[float, ...],
) -> tuple[tuple[float, ...], float, str, str, float, str]:
    preferences = {axis: prefs_key[i] for i, axis in enumerate(BWM_AXES)}
    best_axis, worst_axis, a_b, a_w = _to_pairwise_vectors(preferences)
    best_idx = BWM_AXES.index(best_axis)
    worst_idx = BWM_AXES.index(worst_axis)

    rust_out = _try_rust_bwm(best_idx, worst_idx, a_b, a_w, preferences)
    if rust_out is not None:
        weights_list, xi = rust_out
        engine = "rust_core"
    else:
        weights_list, xi = _solve_bwm_linear_py(best_idx, worst_idx, a_b, a_w)
        engine = "python_fallback"

    total = sum(weights_list) or 1.0
    weights_norm = tuple(w / total for w in weights_list)
    return weights_norm, xi, best_axis, worst_axis, a_b[worst_idx], engine


def solve_role_bwm(role_or_id: SubagentRole | str) -> dict[str, Any]:
    """Compute Rezaei Best-Worst Method weights and consistency ratio for a role."""
    role = get_role(role_or_id) if isinstance(role_or_id, str) else role_or_id
    prefs_key = tuple(float(role.bwm_preferences[axis]) for axis in BWM_AXES)
    weights_norm, xi, best_axis, worst_axis, a_bw, engine = _solve_bwm_cached(prefs_key)

    a_bw_round = max(1, min(9, round(a_bw)))
    ci = _BWM_CONSISTENCY_INDEX[a_bw_round]
    cr = 0.0 if ci <= 0.0 else xi / ci

    return {
        "role_id": role.id,
        "role_name": role.name,
        "best_axis": best_axis,
        "worst_axis": worst_axis,
        "a_bw": round(a_bw, 4),
        "weights": {axis: round(weights_norm[i], 6) for i, axis in enumerate(BWM_AXES)},
        "xi": round(xi, 6),
        "consistency_ratio": round(cr, 6),
        "consistent": cr <= 0.25,
        "engine": engine,
    }


def _try_rust_zwicky(roles: Sequence[SubagentRole]) -> dict[str, Any] | None:
    fn = _get_rust_fn("score_zwicky_box_raw")
    if fn is None:
        return None
    payload = [
        {
            "id": r.id,
            "phase": r.cognitive_phase.value,
            "power": r.intelligence_power.value,
            "tier": r.experience_tier.value,
            "risk_door": r.risk_door.value,
            "write_access": r.write_access,
            "domain": r.domain,
            "bwm_preferences": [float(r.bwm_preferences[a]) for a in BWM_AXES],
        }
        for r in roles
    ]
    try:
        raw = fn(payload)
        if isinstance(raw, dict):
            return raw
    except (TypeError, ValueError, RuntimeError):
        return None
    return None


def _try_rust_non_overlap(roles: Sequence[SubagentRole]) -> dict[str, Any] | None:
    fn = _get_rust_fn("verify_non_overlap_raw")
    if fn is None:
        return None
    payload = [
        {
            "id": r.id,
            "phase": r.cognitive_phase.value,
            "domain": r.domain,
            "write_access": r.write_access,
            "bwm_preferences": [float(r.bwm_preferences[a]) for a in BWM_AXES],
        }
        for r in roles
    ]
    try:
        raw = fn(payload)
        if isinstance(raw, dict):
            return raw
    except (TypeError, ValueError, RuntimeError):
        return None
    return None


def analyze_roster_zwicky_diversity(
    roles: Iterable[SubagentRole] | None = None,
) -> dict[str, Any]:
    """Analyze Zwicky morphological coverage and pairwise BWM niche separation."""
    role_list = list(roles) if roles is not None else list(CANONICAL_28_ROLES)
    n = len(role_list)
    if n == 0:
        return {
            "role_count": 0,
            "unique_bwm_profiles": 0,
            "unique_zwicky_tuples": 0,
            "min_pairwise_distance": 0.0,
            "mean_pairwise_distance": 0.0,
            "non_overlap_verified": False,
            "engine": "python_fallback",
        }

    solved = [solve_role_bwm(role) for role in role_list]
    weight_vectors = [[s["weights"][axis] for axis in BWM_AXES] for s in solved]
    pref_tuples = {
        tuple(float(role.bwm_preferences[axis]) for axis in BWM_AXES) for role in role_list
    }
    zwicky_tuples = {
        (
            role.cognitive_phase.value,
            role.domain,
            role.intelligence_power.value,
            role.experience_tier.value,
            role.risk_door.value,
            role.write_access,
            solved[idx]["best_axis"],
        )
        for idx, role in enumerate(role_list)
    }

    min_dist = float("inf")
    closest_pair: tuple[str, str] | None = None
    dist_sum = 0.0
    pair_count = 0

    for i in range(n):
        for j in range(i + 1, n):
            d_bwm = math.sqrt(
                sum(
                    (weight_vectors[i][k] - weight_vectors[j][k]) ** 2 for k in range(len(BWM_AXES))
                )
            )
            # Combine BWM weight distance with Zwicky categorical divergence
            cat_diff = 0.0
            if role_list[i].cognitive_phase != role_list[j].cognitive_phase:
                cat_diff += 0.35
            if role_list[i].domain != role_list[j].domain:
                cat_diff += 0.25
            if role_list[i].write_access != role_list[j].write_access:
                cat_diff += 0.15
            if role_list[i].experience_tier != role_list[j].experience_tier:
                cat_diff += 0.10
            if role_list[i].intelligence_power != role_list[j].intelligence_power:
                cat_diff += 0.10
            total_dist = d_bwm + cat_diff
            dist_sum += total_dist
            pair_count += 1
            if total_dist < min_dist:
                min_dist = total_dist
                closest_pair = (role_list[i].id, role_list[j].id)

    if pair_count == 0:
        min_dist = 0.0
        mean_dist = 0.0
    else:
        mean_dist = dist_sum / pair_count

    phase_dist: dict[str, int] = {}
    axis_dist: dict[str, int] = {}
    for idx, role in enumerate(role_list):
        p = role.cognitive_phase.value
        phase_dist[p] = phase_dist.get(p, 0) + 1
        a = solved[idx]["best_axis"]
        axis_dist[a] = axis_dist.get(a, 0) + 1

    rust_zwicky = _try_rust_zwicky(role_list)
    rust_non_overlap = _try_rust_non_overlap(role_list)
    engine = (
        "rust_core"
        if (rust_zwicky is not None or rust_non_overlap is not None)
        else "python_fallback"
    )

    non_overlap_ok = (
        len(pref_tuples) == n and len(zwicky_tuples) == n and (pair_count == 0 or min_dist > 0.01)
    )

    return {
        "role_count": n,
        "unique_bwm_profiles": len(pref_tuples),
        "unique_zwicky_tuples": len(zwicky_tuples),
        "min_pairwise_distance": round(min_dist, 6),
        "mean_pairwise_distance": round(mean_dist, 6),
        "closest_pair": list(closest_pair) if closest_pair else [],
        "non_overlap_verified": non_overlap_ok,
        "zwicky_coverage": {
            "phases_covered": len(phase_dist),
            "dominant_axes_covered": len(axis_dist),
            "phase_distribution": phase_dist,
            "dominant_axis_distribution": axis_dist,
            "rust_zwicky": rust_zwicky,
        },
        "rust_non_overlap": rust_non_overlap,
        "engine": engine,
    }


def _infer_task_bwm_weights(
    task_description: str,
    phase: CognitivePhase | str | None,
    write_needed: bool,
) -> dict[str, float]:
    text = task_description.lower()
    raw_scores: dict[str, float] = {axis: 1.0 for axis in BWM_AXES}

    for axis, keywords in _AXIS_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in text)
        if hits > 0:
            raw_scores[axis] = min(9.0, 3.0 + 2.0 * hits)

    coerced_phase = (
        phase
        if isinstance(phase, CognitivePhase)
        else (CognitivePhase(str(phase).strip().lower()) if phase is not None else None)
    )
    if coerced_phase is not None:
        prior_axis = _PHASE_AXIS_PRIORS[coerced_phase]
        raw_scores[prior_axis] = 9.0
    if write_needed:
        raw_scores["surgical_execution"] = max(raw_scores["surgical_execution"], 8.0)

    # Ensure distinct best/worst spread when keywords are sparse
    if max(raw_scores.values()) <= 1.0:
        raw_scores["breadth_recon"] = 6.0
        raw_scores["deep_reasoning"] = 5.0

    best_axis, worst_axis, a_b, a_w = _to_pairwise_vectors(raw_scores)
    weights_list, _ = _solve_bwm_linear_py(
        BWM_AXES.index(best_axis),
        BWM_AXES.index(worst_axis),
        a_b,
        a_w,
    )
    return {axis: weights_list[i] for i, axis in enumerate(BWM_AXES)}


def recommend_bwm_role_for_task(
    task_description: str,
    phase: CognitivePhase | str | None = None,
    domain: str | None = None,
    write_needed: bool = False,
) -> dict[str, Any]:
    """Recommend the best-matching canonical subagent role using BWM criteria and metadata."""
    target_phase: CognitivePhase | None = None
    if phase is not None:
        target_phase = (
            phase
            if isinstance(phase, CognitivePhase)
            else CognitivePhase(str(phase).strip().lower())
        )
    target_domain = domain.strip().lower() if domain else None

    task_weights = _infer_task_bwm_weights(task_description, target_phase, write_needed)
    tokens = [
        tok
        for tok in task_description.lower().replace("-", " ").replace("_", " ").split()
        if len(tok) >= 3
    ]

    ranked: list[dict[str, Any]] = []
    for role in CANONICAL_28_ROLES:
        role_bwm = solve_role_bwm(role)
        role_w = role_bwm["weights"]

        # Normalized cosine alignment between task BWM weights and role BWM weights
        dot = sum(task_weights[a] * role_w[a] for a in BWM_AXES)
        norm_t = math.sqrt(sum(task_weights[a] ** 2 for a in BWM_AXES)) or 1.0
        norm_r = math.sqrt(sum(role_w[a] ** 2 for a in BWM_AXES)) or 1.0
        bwm_align = dot / (norm_t * norm_r)

        phase_bonus = 0.0
        if target_phase is not None:
            phase_bonus = 0.35 if role.cognitive_phase == target_phase else -0.15

        domain_pool = {role.domain.lower(), *(d.lower() for d in role.domains)}
        domain_bonus = 0.0
        if target_domain is not None:
            domain_bonus = 0.30 if target_domain in domain_pool else -0.05

        haystack = " ".join(
            (
                role.id,
                role.name,
                role.domain,
                " ".join(role.domains),
                role.goal,
                role.subject,
                role.object,
                " ".join(role.tasks),
                " ".join(role.core_capabilities),
            )
        ).lower()
        lex_hits = sum(1 for tok in tokens if tok in haystack)
        lex_bonus = min(0.35, 0.06 * lex_hits)

        write_adj = 0.0
        if write_needed:
            write_adj = 0.15 if role.write_access else -0.50
        elif target_phase in (CognitivePhase.DISCOVERY, CognitivePhase.VERIFICATION):
            write_adj = 0.05 if not role.write_access else -0.10

        total_score = bwm_align + phase_bonus + domain_bonus + lex_bonus + write_adj

        reasons: list[str] = [f"bwm_align={bwm_align:.3f}"]
        if target_phase is not None and role.cognitive_phase == target_phase:
            reasons.append(f"phase={target_phase.value}")
        if target_domain is not None and target_domain in domain_pool:
            reasons.append(f"domain={target_domain}")
        if lex_hits > 0:
            reasons.append(f"lexical_hits={lex_hits}")
        if write_needed and role.write_access:
            reasons.append("write_access=true")

        ranked.append(
            {
                "role_id": role.id,
                "role_name": role.name,
                "cognitive_phase": role.cognitive_phase.value,
                "domain": role.domain,
                "intelligence_power": role.intelligence_power.value,
                "experience_tier": role.experience_tier.value,
                "risk_door": role.risk_door.value,
                "write_access": role.write_access,
                "score": round(total_score, 6),
                "bwm_alignment": round(bwm_align, 6),
                "role_bwm_weights": role_w,
                "reasons": reasons,
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["role_id"]))
    top = ranked[0]
    return {
        "role_id": top["role_id"],
        "role_name": top["role_name"],
        "cognitive_phase": top["cognitive_phase"],
        "domain": top["domain"],
        "intelligence_power": top["intelligence_power"],
        "experience_tier": top["experience_tier"],
        "risk_door": top["risk_door"],
        "write_access": top["write_access"],
        "score": top["score"],
        "task_bwm_weights": {a: round(task_weights[a], 6) for a in BWM_AXES},
        "role_bwm_weights": top["role_bwm_weights"],
        "reasons": top["reasons"],
        "candidates": ranked[:5],
    }
