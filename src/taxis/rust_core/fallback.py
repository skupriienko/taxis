"""Pure-Python fallback implementations with exact Rust worker schema parity."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

COGNITIVE_PHASES: tuple[str, ...] = (
    "discovery",
    "divergence",
    "planning",
    "reasoning",
    "execution",
    "verification",
)

BWM_AXES: tuple[str, ...] = (
    "breadth_recon",
    "divergent_novelty",
    "structural_planning",
    "deep_reasoning",
    "surgical_execution",
    "adversarial_skepticism",
)

RISK_DOORS: tuple[str, ...] = (
    "READ_ONLY",
    "TWO_WAY_DOOR",
    "ONE_WAY_DOOR",
)

_PHASE_CANONICAL_AXIS: dict[str, tuple[str, str]] = {
    "discovery": ("breadth_recon", "READ_ONLY"),
    "divergence": ("divergent_novelty", "READ_ONLY"),
    "planning": ("structural_planning", "TWO_WAY_DOOR"),
    "reasoning": ("deep_reasoning", "READ_ONLY"),
    "execution": ("surgical_execution", "TWO_WAY_DOOR"),
    "verification": ("adversarial_skepticism", "READ_ONLY"),
}

_AXIS_CANONICAL_PHASE: dict[str, tuple[str, str]] = {
    axis: (phase, door) for phase, (axis, door) in _PHASE_CANONICAL_AXIS.items()
}

_REZAEI_CI_TABLE: tuple[tuple[float, float], ...] = (
    (1.0, 0.0),
    (2.0, 0.44),
    (3.0, 1.0),
    (4.0, 1.63),
    (5.0, 2.30),
    (6.0, 3.00),
    (7.0, 3.73),
    (8.0, 4.47),
    (9.0, 5.23),
)


def _round_half_away(value: float, decimals: int) -> float:
    scale = 10.0**decimals
    scaled = abs(value) * scale
    rounded = math.floor(scaled + 0.5) / scale
    if rounded == 0.0:
        return 0.0
    return -rounded if value < 0.0 else rounded


def _round6(value: float) -> float:
    return _round_half_away(value, 6)


def _round8(value: float) -> float:
    return _round_half_away(value, 8)


def _norm_path(path: str) -> str:
    p = path.strip()
    while p.startswith("./"):
        p = p[2:]
    while "//" in p:
        p = p.replace("//", "/")
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p


def _norm_str_list(raw: Any) -> list[str]:
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        return []
    seen: set[str] = set()
    out: list[str] = []
    for item in raw:
        s = _norm_path(str(item))
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _norm_dep_list(raw: Any) -> list[str]:
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        return []
    seen: set[str] = set()
    out: list[str] = []
    for item in raw:
        s = str(item).strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def ping() -> dict[str, Any]:
    """Return health/version status matching the Rust worker ``ping`` op."""
    return {"pong": True, "status": "ok", "version": "1.0.1"}


def normalize_bwm_payload(
    criteria: Sequence[str],
    best: str,
    worst: str,
    best_to_others: Mapping[str, float],
    others_to_worst: Mapping[str, float],
) -> tuple[list[str], dict[str, float], dict[str, float]]:
    """Validate and normalize BWM inputs for Rust or Python execution."""
    dedup: list[str] = []
    seen: set[str] = set()
    for c in criteria:
        cs = str(c).strip()
        if cs and cs not in seen:
            seen.add(cs)
            dedup.append(cs)
    if not dedup:
        raise ValueError("criteria must be a non-empty sequence")
    if best not in seen:
        raise ValueError(f"best criterion {best!r} is not in criteria")
    if worst not in seen:
        raise ValueError(f"worst criterion {worst!r} is not in criteria")
    if len(dedup) > 1 and best == worst:
        raise ValueError("best and worst criteria must be distinct when len(criteria) > 1")

    norm_b2o: dict[str, float] = {}
    norm_o2w: dict[str, float] = {}
    for c in dedup:
        if c == best:
            raw_b = best_to_others.get(c, 1.0)
        elif c == worst and c not in best_to_others and best in others_to_worst:
            raw_b = others_to_worst[best]
        elif c in best_to_others:
            raw_b = best_to_others[c]
        else:
            raise ValueError(f"Missing best_to_others entry for criterion {c!r}")
        val_b = float(raw_b)
        if not math.isfinite(val_b) or val_b < 1.0 or val_b > 9.0:
            raise ValueError(f"best_to_others[{c!r}] must be in [1, 9], got {val_b}")
        norm_b2o[c] = val_b

        if c == worst:
            raw_w = others_to_worst.get(c, 1.0)
        elif c == best and c not in others_to_worst and worst in best_to_others:
            raw_w = best_to_others[worst]
        elif c in others_to_worst:
            raw_w = others_to_worst[c]
        else:
            raise ValueError(f"Missing others_to_worst entry for criterion {c!r}")
        val_w = float(raw_w)
        if not math.isfinite(val_w) or val_w < 1.0 or val_w > 9.0:
            raise ValueError(f"others_to_worst[{c!r}] must be in [1, 9], got {val_w}")
        norm_o2w[c] = val_w

    return dedup, norm_b2o, norm_o2w


def _interpolate_rezaei_ci(a_bw: float) -> float:
    x = max(1.0, min(9.0, a_bw))
    for i in range(len(_REZAEI_CI_TABLE) - 1):
        x0, y0 = _REZAEI_CI_TABLE[i]
        x1, y1 = _REZAEI_CI_TABLE[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return _REZAEI_CI_TABLE[-1][1]


def solve_bwm(
    criteria: Sequence[str],
    best: str,
    worst: str,
    best_to_others: Mapping[str, float],
    others_to_worst: Mapping[str, float],
) -> dict[str, Any]:
    """Solve Rezaei's linear/minimax Best-Worst Method via 60-step bisection."""
    crit, b2o, o2w = normalize_bwm_payload(
        criteria, best, worst, best_to_others, others_to_worst
    )
    n = len(crit)
    if n == 1:
        return {
            "weights": {crit[0]: 1.0},
            "xi": 0.0,
            "consistency_ratio": 0.0,
            "consistent": True,
        }

    idx_b = crit.index(best)
    idx_w = crit.index(worst)
    a_b = [b2o[c] for c in crit]
    a_w = [o2w[c] for c in crit]
    a_bw = a_b[idx_w]
    a_bw_rev = a_w[idx_b]
    others = [i for i in range(n) if i != idx_b and i != idx_w]
    eps = 1e-6

    def check_feasible(xi: float) -> list[float] | None:
        lower_lines: list[tuple[float, float]] = [
            (0.0, eps),
            (1.0 / a_bw, -xi / a_bw),
            (1.0 / a_bw_rev, -xi / a_bw_rev),
        ]
        upper_lines: list[tuple[float, float]] = [
            (0.0, 1.0),
            (1.0 / a_bw, xi / a_bw),
            (1.0 / a_bw_rev, xi / a_bw_rev),
        ]
        wb_lo = eps
        wb_hi = 1.0
        for j in others:
            wb_lo = max(wb_lo, eps * a_b[j] - xi)
            lower_lines.append((0.0, (eps - xi) / a_w[j]))
            inv_prod = 1.0 / (a_b[j] * a_w[j])
            margin = (xi + a_b[j] * xi) * inv_prod
            lower_lines.append((inv_prod, -margin))
            upper_lines.append((inv_prod, margin))

        for alpha, beta in lower_lines:
            for gamma, delta in upper_lines:
                coef = alpha - gamma
                rhs = delta - beta
                if abs(coef) <= 1e-15:
                    if rhs < -1e-12:
                        return None
                elif coef > 0.0:
                    wb_hi = min(wb_hi, rhs / coef)
                else:
                    wb_lo = max(wb_lo, rhs / coef)

        if wb_lo > wb_hi + 1e-12:
            return None
        wb_hi = max(wb_hi, wb_lo)

        def ww_bounds(wb: float) -> tuple[float, float]:
            lo = max(alpha * wb + beta for alpha, beta in lower_lines)
            hi = min(gamma * wb + delta for gamma, delta in upper_lines)
            hi = max(hi, lo)
            return lo, hi

        def weight_sums(wb: float, ww: float) -> tuple[float, float]:
            s_lo = wb + ww
            s_hi = wb + ww
            for j in others:
                lj = max((wb - xi) / a_b[j], a_w[j] * ww - xi, eps)
                uj = min((wb + xi) / a_b[j], a_w[j] * ww + xi, 1.0)
                uj = max(uj, lj)
                s_lo += lj
                s_hi += uj
            return s_lo, s_hi

        _, ww_hi_max = ww_bounds(wb_hi)
        ww_lo_min, _ = ww_bounds(wb_lo)
        _, s_max = weight_sums(wb_hi, ww_hi_max)
        s_min, _ = weight_sums(wb_lo, ww_lo_min)
        if s_min > 1.0 + 1e-12 or s_max < 1.0 - 1e-12:
            return None

        # Find feasible w_B interval where S_U(wb, ww_hi) >= 1 and S_L(wb, ww_lo) <= 1
        l_lo, l_hi = wb_lo, wb_hi
        for _ in range(50):
            mid = 0.5 * (l_lo + l_hi)
            _, ww_h = ww_bounds(mid)
            _, su = weight_sums(mid, ww_h)
            if su >= 1.0 - 1e-12:
                l_hi = mid
            else:
                l_lo = mid
        wb_left = l_hi

        r_lo, r_hi = wb_lo, wb_hi
        for _ in range(50):
            mid = 0.5 * (r_lo + r_hi)
            ww_l, _ = ww_bounds(mid)
            sl, _ = weight_sums(mid, ww_l)
            if sl <= 1.0 + 1e-12:
                r_lo = mid
            else:
                r_hi = mid
        wb_right = r_lo
        wb_star = 0.5 * (wb_left + wb_right)

        ww_lo, ww_hi = ww_bounds(wb_star)
        wl_lo, wl_hi = ww_lo, ww_hi
        for _ in range(50):
            mid = 0.5 * (wl_lo + wl_hi)
            _, su = weight_sums(wb_star, mid)
            if su >= 1.0 - 1e-12:
                wl_hi = mid
            else:
                wl_lo = mid
        ww_left = wl_hi

        wr_lo, wr_hi = ww_lo, ww_hi
        for _ in range(50):
            mid = 0.5 * (wr_lo + wr_hi)
            sl, _ = weight_sums(wb_star, mid)
            if sl <= 1.0 + 1e-12:
                wr_lo = mid
            else:
                wr_hi = mid
        ww_right = wr_lo

        ww_star = 0.5 * (ww_left + ww_right)
        s_lo, s_hi = weight_sums(wb_star, ww_star)
        span = s_hi - s_lo
        t = 0.5 if span <= 1e-15 else max(0.0, min(1.0, (1.0 - s_lo) / span))

        weights = [0.0] * n
        weights[idx_b] = wb_star
        weights[idx_w] = ww_star
        for j in others:
            lj = max((wb_star - xi) / a_b[j], a_w[j] * ww_star - xi, eps)
            uj = min((wb_star + xi) / a_b[j], a_w[j] * ww_star + xi, 1.0)
            uj = max(uj, lj)
            weights[j] = lj + t * (uj - lj)

        total = sum(weights)
        if total > 0.0:
            weights = [w / total for w in weights]
        return weights

    solved = check_feasible(0.0)
    if solved is None:
        lo = 0.0
        hi = 1.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if check_feasible(mid) is not None:
                hi = mid
            else:
                lo = mid
        solved = check_feasible(hi)
        if solved is None:
            solved = check_feasible(min(1.0, hi + 1e-11))
        if solved is None:
            solved = [1.0 / n] * n

    xi_actual = max(
        abs(solved[idx_b] - a_bw * solved[idx_w]),
        abs(solved[idx_b] - a_bw_rev * solved[idx_w]),
    )
    for j in others:
        xi_actual = max(
            xi_actual,
            abs(solved[idx_b] - a_b[j] * solved[j]),
            abs(solved[j] - a_w[j] * solved[idx_w]),
        )

    ci = _interpolate_rezaei_ci(a_bw)
    if ci <= 1e-12:
        cr = 0.0 if xi_actual <= 1e-9 else xi_actual
    else:
        cr = xi_actual / ci
    consistent = (cr <= 0.1) or (xi_actual <= 0.05)

    rounded = [_round8(w) for w in solved]
    residual = _round8(1.0 - sum(rounded))
    if residual != 0.0:
        rounded[idx_b] = _round8(rounded[idx_b] + residual)

    weights_dict = {crit[i]: rounded[i] for i in range(n)}
    return {
        "weights": weights_dict,
        "xi": _round6(xi_actual),
        "consistency_ratio": _round6(cr),
        "consistent": bool(consistent),
    }


def normalize_assignments_payload(
    assignments: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize assignment records for verify_non_overlap."""
    out: list[dict[str, Any]] = []
    for item in assignments:
        raw_weights = item.get("bwm_weights")
        bwm_weights: dict[str, float] = {}
        if isinstance(raw_weights, Mapping):
            for k, v in sorted(raw_weights.items()):
                ks = str(k).strip()
                if ks:
                    bwm_weights[ks] = float(v)
        out.append(
            {
                "agent_id": str(item.get("agent_id", "")).strip(),
                "wave": int(item.get("wave", 0)),
                "cognitive_phase": str(item.get("cognitive_phase", "")).strip().lower(),
                "subject": str(item.get("subject", "")).strip(),
                "object": str(item.get("object", "")).strip(),
                "write_paths": _norm_str_list(item.get("write_paths", ())),
                "read_paths": _norm_str_list(item.get("read_paths", ())),
                "target_id": str(item.get("target_id", "")).strip(),
                "bwm_weights": bwm_weights,
            }
        )
    return out


def _pair_capability_distance(p: list[float], q: list[float]) -> float:
    l2_sq = sum((pi - qi) ** 2 for pi, qi in zip(p, q))
    l2_norm = math.sqrt(l2_sq) / math.sqrt(2.0)

    jsd = 0.0
    for pi, qi in zip(p, q):
        mi = 0.5 * (pi + qi)
        if mi > 0.0:
            if pi > 0.0:
                jsd += 0.5 * pi * math.log2(pi / mi)
            if qi > 0.0:
                jsd += 0.5 * qi * math.log2(qi / mi)
    js_dist = math.sqrt(max(0.0, min(1.0, jsd)))
    return 0.5 * (l2_norm + js_dist)


def verify_non_overlap(assignments: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Verify Bernstein non-overlap, phase separation, and BWM capability diversity."""
    norm = normalize_assignments_payload(assignments)
    violations: list[dict[str, Any]] = []
    n = len(norm)

    for i in range(n):
        ai = norm[i]
        wi = set(ai["write_paths"])
        ri = set(ai["read_paths"])
        for j in range(i + 1, n):
            aj = norm[j]
            if ai["wave"] != aj["wave"]:
                continue
            wave = ai["wave"]
            wj = set(aj["write_paths"])
            rj = set(aj["read_paths"])

            waw = sorted(wi & wj)
            if waw:
                violations.append(
                    {
                        "type": "bernstein_waw",
                        "wave": wave,
                        "agents": [ai["agent_id"], aj["agent_id"]],
                        "paths": waw,
                        "detail": f"Write-after-write conflict on {', '.join(waw)} in wave {wave}",
                    }
                )

            raw_war = sorted((wi & rj) | (wj & ri))
            if raw_war:
                violations.append(
                    {
                        "type": "bernstein_raw_war",
                        "wave": wave,
                        "agents": [ai["agent_id"], aj["agent_id"]],
                        "paths": raw_war,
                        "detail": f"Read/write conflict on {', '.join(raw_war)} in wave {wave}",
                    }
                )

            if ai["target_id"] and ai["target_id"] == aj["target_id"]:
                pair_phases = {ai["cognitive_phase"], aj["cognitive_phase"]}
                if pair_phases == {"planning", "execution"} or pair_phases == {
                    "execution",
                    "verification",
                }:
                    phases_sorted = sorted(pair_phases)
                    violations.append(
                        {
                            "type": "phase_collision",
                            "wave": wave,
                            "target_id": ai["target_id"],
                            "agents": [ai["agent_id"], aj["agent_id"]],
                            "phases": phases_sorted,
                            "detail": (
                                f"Concurrent {phases_sorted[0]}+{phases_sorted[1]} "
                                f"on target {ai['target_id']!r} in wave {wave}"
                            ),
                        }
                    )

            subj_i = ai["subject"].lower()
            obj_i = ai["object"].lower()
            subj_j = aj["subject"].lower()
            obj_j = aj["object"].lower()
            if subj_i and obj_i and subj_i == subj_j and obj_i == obj_j:
                violations.append(
                    {
                        "type": "subject_object_collision",
                        "wave": wave,
                        "subject": ai["subject"],
                        "object": ai["object"],
                        "agents": [ai["agent_id"], aj["agent_id"]],
                        "detail": (
                            f"Duplicate (subject={ai['subject']!r}, object={ai['object']!r}) "
                            f"in wave {wave}"
                        ),
                    }
                )

    # Cross-wave author/verifier separation per (agent_id, target_id)
    role_waves: dict[tuple[str, str], dict[str, set[int]]] = {}
    for item in norm:
        aid = item["agent_id"]
        tid = item["target_id"]
        phase = item["cognitive_phase"]
        if not aid or not tid:
            continue
        bucket = role_waves.setdefault((aid, tid), {"author": set(), "verifier": set()})
        if phase in {"execution", "author"}:
            bucket["author"].add(item["wave"])
        elif phase in {"verification", "verifier"}:
            bucket["verifier"].add(item["wave"])

    for (aid, tid), waves_map in sorted(role_waves.items()):
        if waves_map["author"] and waves_map["verifier"]:
            all_waves = sorted(waves_map["author"] | waves_map["verifier"])
            violations.append(
                {
                    "type": "author_verifier_conflict",
                    "target_id": tid,
                    "agent_id": aid,
                    "waves": all_waves,
                    "detail": (
                        f"Agent {aid!r} acts as both author/execution and "
                        f"verifier/verification on target {tid!r}"
                    ),
                }
            )

    # Pairwise L2 / Jensen-Shannon capability diversity across bwm_weights
    weighted = [item["bwm_weights"] for item in norm if item["bwm_weights"]]
    if len(weighted) < 2:
        diversity_score = 0.0
        pairwise_min_distance = 0.0
    else:
        keys = sorted({k for w in weighted for k in w})
        m = len(keys)
        probs: list[list[float]] = []
        for w in weighted:
            vec = [max(0.0, float(w.get(k, 0.0))) for k in keys]
            total = sum(vec)
            if total > 0.0:
                probs.append([v / total for v in vec])
            else:
                probs.append([1.0 / m] * m)
        dists: list[float] = []
        for i in range(len(probs)):
            for j in range(i + 1, len(probs)):
                dists.append(_pair_capability_distance(probs[i], probs[j]))
        diversity_score = _round6(sum(dists) / len(dists))
        pairwise_min_distance = _round6(min(dists))

    return {
        "valid": len(violations) == 0,
        "violations": violations,
        "diversity_score": diversity_score,
        "pairwise_min_distance": pairwise_min_distance,
    }


def normalize_profiles_payload(profiles: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Normalize morphological profile records for score_zwicky_box."""
    out: list[dict[str, str]] = []
    for item in profiles:
        out.append(
            {
                "id": str(item.get("id", "")).strip(),
                "cognitive_phase": str(item.get("cognitive_phase", "")).strip().lower(),
                "bwm_best": str(item.get("bwm_best", "")).strip().lower(),
                "risk_door": str(item.get("risk_door", "")).strip().upper(),
                "domain": str(item.get("domain", "")).strip().lower(),
            }
        )
    return out


def score_zwicky_box(profiles: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Evaluate morphological Zwicky box coverage across 6 cognitive phases and 6 BWM axes."""
    norm = normalize_profiles_payload(profiles)
    total_profiles = len(norm)

    phase_counts: dict[str, int] = {phase: 0 for phase in COGNITIVE_PHASES}
    best_axis_counts: dict[str, int] = {axis: 0 for axis in BWM_AXES}
    occupied_tuples: set[tuple[str, str, str, str]] = set()
    distinct_domains: set[str] = set()
    distinct_doors: set[str] = set(RISK_DOORS)

    for p in norm:
        phase = p["cognitive_phase"]
        axis = p["bwm_best"]
        door = p["risk_door"]
        domain = p["domain"]
        occupied_tuples.add((phase, axis, door, domain))
        if phase:
            phase_counts[phase] = phase_counts.get(phase, 0) + 1
        if axis:
            best_axis_counts[axis] = best_axis_counts.get(axis, 0) + 1
        if domain:
            distinct_domains.add(domain)
        if door:
            distinct_doors.add(door)

    occupied_cells = len(occupied_tuples)
    if total_profiles == 0:
        coverage_ratio = 0.0
    else:
        num_phases = max(len(COGNITIVE_PHASES), len(phase_counts))
        num_axes = max(len(BWM_AXES), len(best_axis_counts))
        num_doors = max(len(RISK_DOORS), len(distinct_doors))
        num_domains = max(1, len(distinct_domains))
        total_possible = num_phases * num_axes * num_doors * num_domains
        coverage_ratio = _round6(occupied_cells / float(total_possible))

    mean_axis = total_profiles / float(len(BWM_AXES))
    underrepresented_axes = [
        axis
        for axis in BWM_AXES
        if best_axis_counts[axis] == 0 or best_axis_counts[axis] < 0.5 * mean_axis
    ]

    domains_for_rec = sorted(distinct_domains) if distinct_domains else ["general"]
    recommended_niches: list[dict[str, str]] = []
    seen_rec: set[tuple[str, str, str]] = set()

    # 1. Missing canonical (phase, axis) pairs across observed domains
    for domain in domains_for_rec:
        for phase in COGNITIVE_PHASES:
            axis, default_door = _PHASE_CANONICAL_AXIS[phase]
            has_pair = any(
                t[0] == phase and t[1] == axis and t[3] == domain for t in occupied_tuples
            )
            if not has_pair and (phase, axis, domain) not in seen_rec:
                seen_rec.add((phase, axis, domain))
                recommended_niches.append(
                    {
                        "cognitive_phase": phase,
                        "bwm_best": axis,
                        "risk_door": default_door,
                        "domain": domain,
                        "reason": f"uncovered canonical ({phase}, {axis}) niche in domain {domain}",
                    }
                )
                if len(recommended_niches) >= 12:
                    break
        if len(recommended_niches) >= 12:
            break

    # 2. Any underrepresented axes not already covered in recommendations
    if len(recommended_niches) < 12:
        for axis in underrepresented_axes:
            phase, default_door = _AXIS_CANONICAL_PHASE[axis]
            domain = domains_for_rec[0]
            if (phase, axis, domain) not in seen_rec:
                seen_rec.add((phase, axis, domain))
                recommended_niches.append(
                    {
                        "cognitive_phase": phase,
                        "bwm_best": axis,
                        "risk_door": default_door,
                        "domain": domain,
                        "reason": f"underrepresented BWM axis {axis}",
                    }
                )
                if len(recommended_niches) >= 12:
                    break

    return {
        "occupied_cells": occupied_cells,
        "total_profiles": total_profiles,
        "coverage_ratio": coverage_ratio,
        "phase_counts": phase_counts,
        "best_axis_counts": best_axis_counts,
        "underrepresented_axes": underrepresented_axes,
        "recommended_niches": recommended_niches,
    }


def normalize_tasks_payload(tasks: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Normalize task records for pack_waves."""
    out: list[dict[str, Any]] = []
    for item in tasks:
        out.append(
            {
                "task_id": str(item.get("task_id", "")).strip(),
                "agent_id": str(item.get("agent_id", "")).strip(),
                "cognitive_phase": str(item.get("cognitive_phase", "")).strip().lower(),
                "write_paths": _norm_str_list(item.get("write_paths", ())),
                "read_paths": _norm_str_list(item.get("read_paths", ())),
                "target_id": str(item.get("target_id", "")).strip(),
                "depends_on": _norm_dep_list(item.get("depends_on", ())),
                "model_tier": str(item.get("model_tier", "")).strip(),
            }
        )
    return out


def _tasks_conflict(u: dict[str, Any], v: dict[str, Any]) -> bool:
    wu = set(u["write_paths"])
    wv = set(v["write_paths"])
    if wu & wv:
        return True
    ru = set(u["read_paths"])
    rv = set(v["read_paths"])
    if (wu & rv) or (wv & ru):
        return True
    if u["target_id"] and u["target_id"] == v["target_id"]:
        pair = {u["cognitive_phase"], v["cognitive_phase"]}
        if pair == {"planning", "execution"} or pair == {"execution", "verification"}:
            return True
    return False


def pack_waves(tasks: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Deterministically pack tasks into Bernstein-disjoint topological waves 0..K."""
    norm = normalize_tasks_payload(tasks)
    task_map: dict[str, dict[str, Any]] = {}
    tier_counts: dict[str, int] = {}

    for t in norm:
        tid = t["task_id"]
        if not tid:
            raise ValueError("Every task must have a non-empty task_id")
        if tid in task_map:
            raise ValueError(f"Duplicate task_id {tid!r}")
        task_map[tid] = t
        tier = t["model_tier"] or "unspecified"
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    in_degree: dict[str, int] = {tid: 0 for tid in task_map}
    dependents: dict[str, list[str]] = {tid: [] for tid in task_map}

    for tid, t in task_map.items():
        for dep in t["depends_on"]:
            if dep == tid:
                in_degree[tid] += 1
            elif dep in task_map:
                in_degree[tid] += 1
                dependents[dep].append(tid)

    ready = [tid for tid, deg in in_degree.items() if deg == 0]
    waves: list[list[str]] = []
    task_wave: dict[str, int] = {}
    wave_idx = 0

    while ready:
        ready.sort()
        placed: list[str] = []
        deferred: list[str] = []
        for tid in ready:
            cand = task_map[tid]
            if any(_tasks_conflict(cand, task_map[pid]) for pid in placed):
                deferred.append(tid)
            else:
                placed.append(tid)
                task_wave[tid] = wave_idx

        waves.append(placed)
        next_ready = list(deferred)
        for pid in placed:
            for dep_tid in dependents[pid]:
                in_degree[dep_tid] -= 1
                if in_degree[dep_tid] == 0:
                    next_ready.append(dep_tid)
        ready = next_ready
        wave_idx += 1

    cycle_detected = len(task_wave) < len(task_map)
    max_parallelism = max((len(w) for w in waves), default=0)

    return {
        "waves": waves,
        "task_wave": task_wave,
        "max_parallelism": max_parallelism,
        "tier_counts": tier_counts,
        "cycle_detected": cycle_detected,
    }
