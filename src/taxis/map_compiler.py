from __future__ import annotations

import inspect
from collections.abc import Sequence
from pathlib import PurePosixPath
from typing import Any

from .atlas import CANONICAL_28_ROLES, get_role
from .bwm import recommend_bwm_role_for_task, solve_role_bwm
from .models import (
    BWM_AXES,
    AgentOrchestrationMap,
    CognitivePhase,
    OrchestrationStep,
    SubagentRole,
)

_PHASE_ORDER: dict[CognitivePhase, int] = {
    CognitivePhase.DISCOVERY: 0,
    CognitivePhase.DIVERGENCE: 1,
    CognitivePhase.PLANNING: 2,
    CognitivePhase.REASONING: 2,
    CognitivePhase.EXECUTION: 3,
    CognitivePhase.VERIFICATION: 4,
}


def _get_rust_fn(name: str) -> Any | None:
    try:
        from . import rust_core
    except ImportError:
        return None
    return getattr(rust_core, name, None)


def _infer_phase_from_text(task_text: str, write_needed: bool | None) -> CognitivePhase:
    text = task_text.lower()
    if any(
        kw in text
        for kw in (
            "verify",
            "audit",
            "review",
            "skeptic",
            "security",
            "cwe",
            "redteam",
            "exploit",
            "visual",
            "accessibility",
            "eval",
            "judge",
            "release",
            "semver",
            "rollback",
            "critic",
        )
    ):
        return CognitivePhase.VERIFICATION
    if any(kw in text for kw in ("invent", "triz", "ifr", "brainstorm", "ideate", "diverge")):
        return CognitivePhase.DIVERGENCE
    if any(
        kw in text
        for kw in ("plan", "orchestrate", "schedule", "wave", "spec", "triad", "tool mesh", "mcp")
    ):
        return CognitivePhase.PLANNING
    if any(
        kw in text
        for kw in (
            "architect",
            "invariant",
            "arbitrate",
            "trade-off",
            "strategy",
            "venture",
            "wealth",
            "portfolio",
            "harness",
            "career",
        )
    ):
        return CognitivePhase.REASONING
    if any(
        kw in text
        for kw in (
            "discover",
            "scout",
            "recon",
            "search",
            "map",
            "memory",
            "preflight",
            "quartermaster",
            "clarify",
            "interrogate",
        )
    ):
        return CognitivePhase.DISCOVERY
    if write_needed is False:
        return CognitivePhase.DISCOVERY
    return CognitivePhase.EXECUTION


def _coerce_phase(raw_phase: Any, task_text: str, write_needed: bool | None) -> CognitivePhase:
    if raw_phase is None:
        return _infer_phase_from_text(task_text, write_needed)
    if isinstance(raw_phase, CognitivePhase):
        return raw_phase
    return CognitivePhase(str(raw_phase).strip().lower())


def _paths_overlap(paths_a: tuple[str, ...], paths_b: tuple[str, ...]) -> bool:
    if not paths_a or not paths_b:
        return False
    norm_a = [PurePosixPath(p.strip().rstrip("/") or ".") for p in paths_a]
    norm_b = [PurePosixPath(p.strip().rstrip("/") or ".") for p in paths_b]
    for pa in norm_a:
        for pb in norm_b:
            if pa == pb or pa in pb.parents or pb in pa.parents:
                return True
    return False


def _try_rust_pack_waves(nodes: list[dict[str, Any]]) -> list[list[str]] | None:
    fn = _get_rust_fn("pack_waves_raw")
    if fn is None:
        return None
    try:
        sig = inspect.signature(fn)
        if len(sig.parameters) == 1:
            raw = fn(nodes)
        else:
            raw = fn(nodes, enforce_non_overlap=True)
    except (TypeError, ValueError, RuntimeError):
        return None

    if isinstance(raw, dict) and "waves" in raw:
        waves_raw = raw["waves"]
        if isinstance(waves_raw, list):
            return [[str(sid) for sid in wave] for wave in waves_raw]
    if isinstance(raw, list) and all(isinstance(w, (list, tuple)) for w in raw):
        return [[str(sid) for sid in wave] for wave in raw]
    return None


def _try_rust_verify_non_overlap(step_dicts: list[dict[str, Any]]) -> dict[str, Any] | None:
    fn = _get_rust_fn("verify_non_overlap_raw")
    if fn is None:
        return None
    try:
        raw = fn(step_dicts)
        if isinstance(raw, dict):
            return raw
    except (TypeError, ValueError, RuntimeError):
        return None
    return None


def _pick_verifier_excluding(
    task_text: str,
    domain: str | None,
    excluded_role_ids: set[str],
) -> tuple[SubagentRole, float, str]:
    rec = recommend_bwm_role_for_task(
        task_text,
        phase=CognitivePhase.VERIFICATION,
        domain=domain,
        write_needed=False,
    )
    for cand in rec["candidates"]:
        role = get_role(cand["role_id"])
        if (
            role.cognitive_phase == CognitivePhase.VERIFICATION
            and not role.write_access
            and role.id not in excluded_role_ids
        ):
            return role, float(cand["score"]), ", ".join(cand["reasons"])

    # Fallback scan across all verification roles
    for role in CANONICAL_28_ROLES:
        if (
            role.cognitive_phase == CognitivePhase.VERIFICATION
            and not role.write_access
            and role.id not in excluded_role_ids
        ):
            return role, 0.5, "verification_isolation_fallback"
    fallback = get_role("code-skeptic")
    return fallback, 0.5, "default_skeptic_fallback"


def compile_orchestration_map(
    goal: str,
    subtasks: Sequence[dict[str, Any] | str],
    *,
    enforce_non_overlap: bool = True,
) -> AgentOrchestrationMap:
    """Compile subtasks into a wave-packed, non-overlapping AgentOrchestrationMap."""
    normalized: list[dict[str, Any]] = []
    for idx, raw in enumerate(subtasks):
        if isinstance(raw, str):
            item: dict[str, Any] = {"task": raw}
        else:
            item = dict(raw)

        step_id = str(item.get("step_id") or item.get("id") or f"step-{idx + 1}")
        task_text = str(
            item.get("task") or item.get("description") or item.get("title") or step_id
        ).strip()
        raw_write = item.get("write_needed", item.get("write_access"))
        write_hint = bool(raw_write) if raw_write is not None else None
        phase = _coerce_phase(
            item.get("phase") or item.get("cognitive_phase"),
            task_text,
            write_hint,
        )
        write_needed = (
            bool(raw_write)
            if raw_write is not None
            else (phase == CognitivePhase.EXECUTION)
        )
        domain = item.get("domain")
        target_id = str(item.get("target_id") or item.get("target") or step_id)
        raw_paths = item.get("owned_paths") or item.get("paths") or ()
        owned_paths = tuple(str(p) for p in raw_paths)
        raw_deps = item.get("depends_on") or ()
        depends_on = tuple(str(d) for d in raw_deps)
        preferred_role = item.get("role_id") or item.get("preferred_role")

        normalized.append(
            {
                "step_id": step_id,
                "task": task_text,
                "phase": phase,
                "domain": str(domain) if domain is not None else None,
                "target_id": target_id,
                "owned_paths": owned_paths,
                "write_needed": write_needed,
                "depends_on": depends_on,
                "preferred_role": str(preferred_role) if preferred_role else None,
            }
        )

    # First assign non-verification roles so authors_by_target is known
    assigned: dict[str, dict[str, Any]] = {}
    authors_by_target: dict[str, set[str]] = {}
    author_steps_by_target: dict[str, list[str]] = {}

    for item in normalized:
        if item["phase"] == CognitivePhase.VERIFICATION:
            continue
        if item["preferred_role"]:
            role = get_role(item["preferred_role"])
            score = 1.0
            rationale = "explicit_role_override"
        else:
            rec = recommend_bwm_role_for_task(
                item["task"],
                phase=item["phase"],
                domain=item["domain"],
                write_needed=item["write_needed"],
            )
            role = get_role(rec["role_id"])
            score = float(rec["score"])
            rationale = ", ".join(rec["reasons"])

        assigned[item["step_id"]] = {
            **item,
            "role": role,
            "bwm_score": score,
            "rationale": rationale,
        }
        if role.write_access or item["phase"] == CognitivePhase.EXECUTION:
            authors_by_target.setdefault(item["target_id"], set()).add(role.id)
            author_steps_by_target.setdefault(item["target_id"], []).append(item["step_id"])

    # Assign verification roles while enforcing author != verifier on same target_id
    for item in normalized:
        if item["phase"] != CognitivePhase.VERIFICATION:
            continue
        excluded = authors_by_target.get(item["target_id"], set())
        if item["preferred_role"]:
            candidate_role = get_role(item["preferred_role"])
            if enforce_non_overlap and (
                candidate_role.id in excluded or candidate_role.write_access
            ):
                role, score, rationale = _pick_verifier_excluding(
                    item["task"], item["domain"], excluded
                )
                rationale = f"reassigned_for_author_verifier_separation ({rationale})"
            else:
                role = candidate_role
                score = 1.0
                rationale = "explicit_role_override"
        else:
            role, score, rationale = _pick_verifier_excluding(
                item["task"], item["domain"], excluded
            )

        deps = list(item["depends_on"])
        if enforce_non_overlap:
            for author_sid in author_steps_by_target.get(item["target_id"], []):
                if author_sid not in deps:
                    deps.append(author_sid)

        assigned[item["step_id"]] = {
            **item,
            "depends_on": tuple(deps),
            "role": role,
            "bwm_score": score,
            "rationale": rationale,
        }

    # Pack into waves respecting dependencies, cognitive phases, and Bernstein disjointness
    rust_nodes = [
        {
            "step_id": item["step_id"],
            "phase": item["phase"].value,
            "phase_order": _PHASE_ORDER[item["phase"]],
            "target_id": item["target_id"],
            "write_access": assigned[item["step_id"]]["role"].write_access,
            "owned_paths": list(item["owned_paths"]),
            "depends_on": list(assigned[item["step_id"]]["depends_on"]),
        }
        for item in normalized
    ]
    rust_waves = _try_rust_pack_waves(rust_nodes)

    wave_of: dict[str, int] = {}
    if rust_waves is not None:
        for w_idx, w_steps in enumerate(rust_waves):
            for sid in w_steps:
                if sid in assigned:
                    wave_of[sid] = w_idx

    # Deterministic pure-Python wave packing (also repairs missing/conflicting rust wave entries)
    if len(wave_of) != len(normalized):
        wave_of.clear()
        remaining = [item["step_id"] for item in normalized]
        wave_idx = 0
        while remaining:
            placed_in_wave: list[str] = []
            wave_write_paths: list[tuple[str, tuple[str, ...]]] = []

            for sid in list(remaining):
                entry = assigned[sid]
                deps = entry["depends_on"]
                if any(dep not in wave_of and dep in assigned for dep in deps):
                    continue

                if enforce_non_overlap:
                    # Enforce phase progression when earlier-phase dependencies exist on same target
                    blocked_by_phase = False
                    for other_sid in remaining:
                        if other_sid == sid:
                            continue
                        other = assigned[other_sid]
                        if (
                            other["target_id"] == entry["target_id"]
                            and _PHASE_ORDER[other["phase"]] < _PHASE_ORDER[entry["phase"]]
                        ):
                            blocked_by_phase = True
                            break
                    if blocked_by_phase:
                        continue

                    if entry["role"].write_access:
                        has_conflict = False
                        for w_target, w_paths in wave_write_paths:
                            if entry["owned_paths"] and w_paths:
                                if _paths_overlap(entry["owned_paths"], w_paths):
                                    has_conflict = True
                                    break
                            elif w_target == entry["target_id"]:
                                has_conflict = True
                                break
                        if has_conflict:
                            continue

                placed_in_wave.append(sid)
                if entry["role"].write_access:
                    wave_write_paths.append((entry["target_id"], entry["owned_paths"]))

            if not placed_in_wave:
                # Cycle fallback: place next remaining step to guarantee termination
                placed_in_wave.append(remaining[0])

            for sid in placed_in_wave:
                wave_of[sid] = wave_idx
                remaining.remove(sid)
            wave_idx += 1

    steps: list[OrchestrationStep] = []
    for item in normalized:
        sid = item["step_id"]
        entry = assigned[sid]
        assigned_role: SubagentRole = entry["role"]
        steps.append(
            OrchestrationStep(
                step_id=sid,
                wave=wave_of[sid],
                role_id=assigned_role.id,
                role_name=assigned_role.name,
                cognitive_phase=assigned_role.cognitive_phase,
                intelligence_power=assigned_role.intelligence_power,
                experience_tier=assigned_role.experience_tier,
                risk_door=assigned_role.risk_door,
                write_access=assigned_role.write_access,
                task=entry["task"],
                target_id=entry["target_id"],
                owned_paths=entry["owned_paths"],
                depends_on=entry["depends_on"],
                rationale=entry["rationale"],
                bwm_score=entry["bwm_score"],
            )
        )

    steps.sort(key=lambda s: (s.wave, _PHASE_ORDER[s.cognitive_phase], s.step_id))

    max_wave = max((s.wave for s in steps), default=-1)
    waves_list: list[tuple[str, ...]] = []
    for w in range(max_wave + 1):
        w_ids = tuple(s.step_id for s in steps if s.wave == w)
        if w_ids:
            waves_list.append(w_ids)

    violations: list[str] = []
    # Check author != verifier on same target_id
    step_by_target_authors: dict[str, set[str]] = {}
    for s in steps:
        if s.write_access or s.cognitive_phase == CognitivePhase.EXECUTION:
            step_by_target_authors.setdefault(s.target_id, set()).add(s.role_id)
    for s in steps:
        if (
            s.cognitive_phase == CognitivePhase.VERIFICATION
            and s.role_id in step_by_target_authors.get(s.target_id, set())
        ):
            violations.append(
                f"Author/verifier collision on target {s.target_id!r}: role {s.role_id!r}"
            )

    # Check intra-wave Bernstein write-set disjointness
    for w_ids in waves_list:
        writers = [s for s in steps if s.step_id in w_ids and s.write_access]
        for i in range(len(writers)):
            for j in range(i + 1, len(writers)):
                sa, sb = writers[i], writers[j]
                if sa.owned_paths and sb.owned_paths:
                    if _paths_overlap(sa.owned_paths, sb.owned_paths):
                        violations.append(
                            f"Path overlap in wave {sa.wave}: {sa.step_id} and {sb.step_id}"
                        )
                elif sa.target_id == sb.target_id:
                    violations.append(
                        f"Same-target concurrent write in wave {sa.wave}: "
                        f"{sa.step_id} and {sb.step_id} on {sa.target_id!r}"
                    )

    rust_verify = _try_rust_verify_non_overlap([s.to_dict() for s in steps])
    if isinstance(rust_verify, dict) and rust_verify.get("violations"):
        for v in rust_verify["violations"]:
            v_str = str(v)
            if v_str not in violations:
                violations.append(v_str)

    return AgentOrchestrationMap(
        goal=goal,
        steps=tuple(steps),
        waves=tuple(waves_list),
        non_overlap_verified=len(violations) == 0,
        violations=tuple(violations),
        metadata={
            "enforce_non_overlap": enforce_non_overlap,
            "pack_engine": "rust_core" if rust_waves is not None else "python_fallback",
            "verify_engine": "rust_core" if rust_verify is not None else "python_fallback",
        },
    )


def export_agent_markdown(role: SubagentRole, host: str = "antigravity") -> str:
    """Export an Antigravity or platform agent markdown specification with all 9 sections."""
    host_norm = host.strip().lower()
    bwm_result = solve_role_bwm(role)
    weights = bwm_result["weights"]

    tools_yaml = ", ".join(role.tools)
    domains_yaml = ", ".join(role.domains)
    aliases_yaml = ", ".join(role.legacy_aliases)
    description_clean = role.goal.replace('"', '\\"')

    lines: list[str] = [
        "---",
        f"name: {role.id}",
        f'description: "{description_clean}"',
        f"host: {host_norm}",
        f"model: {role.intelligence_power.value}",
        f"cognitive_phase: {role.cognitive_phase.value}",
        f"domain: {role.domain}",
        f"domains: [{domains_yaml}]",
        f"experience_tier: {role.experience_tier.value}",
        f"risk_door: {role.risk_door.value}",
        f"write_access: {str(role.write_access).lower()}",
        f"tools: [{tools_yaml}]",
        f"legacy_aliases: [{aliases_yaml}]",
        "inheritCustomizations: false",
        "---",
        "",
        f"# {role.name} (`{role.id}`)",
        "",
        "## 1. Identity & Cognitive Phase",
        f"- **Canonical ID:** `{role.id}`",
        f"- **Cognitive Phase:** `{role.cognitive_phase.value}`",
        f"- **Intelligence Power:** `{role.intelligence_power.value}`",
        f"- **Experience Tier:** `{role.experience_tier.value}`",
        f"- **Risk Door:** `{role.risk_door.value}`",
        f"- **Write Access:** `{str(role.write_access).lower()}`",
        "",
        "## 2. Domain & Tasks",
        f"- **Primary Domain:** `{role.domain}`",
        f"- **Covered Domains:** {', '.join(f'`{d}`' for d in role.domains)}",
        *[f"- {task}" for task in role.tasks],
        "",
        "## 3. Goal",
        role.goal,
        "",
        "## 4. Subject & Object",
        f"- **Subject:** {role.subject}",
        f"- **Object:** {role.object}",
        "",
        "## 5. Scope Boundaries",
        *[f"- {item}" for item in role.scope_boundaries],
        "",
        "## 6. Anti-Scope",
        *[f"- {item}" for item in role.anti_scope],
        "",
        "## 7. Core Capabilities",
        *[f"- {cap}" for cap in role.core_capabilities],
        "",
        "## 8. BWM Cognitive Profile",
        (
            f"- **Best Axis:** `{bwm_result['best_axis']}` | "
            f"**Worst Axis:** `{bwm_result['worst_axis']}` | "
            f"**Consistency Ratio:** `{bwm_result['consistency_ratio']}`"
        ),
        "",
        "| BWM Axis | Preference (1-9) | Normalized Weight |",
        "| :--- | ---: | ---: |",
        *[
            f"| `{axis}` | {float(role.bwm_preferences[axis]):.1f} | {float(weights[axis]):.4f} |"
            for axis in BWM_AXES
        ],
        "",
        "## 9. Strengths, Weaknesses & Tooling",
        "### Strengths",
        *[f"- {s}" for s in role.strengths],
        "",
        "### Weaknesses",
        *[f"- {w}" for w in role.weaknesses],
        "",
        "### Tooling & Legacy Aliases",
        f"- **Allowed Tools:** {', '.join(f'`{t}`' for t in role.tools) if role.tools else 'none'}",
        (
            f"- **Legacy Aliases:** {', '.join(f'`{a}`' for a in role.legacy_aliases)}"
            if role.legacy_aliases
            else "- **Legacy Aliases:** none"
        ),
        "",
    ]
    return "\n".join(lines)
