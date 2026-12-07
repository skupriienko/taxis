from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

BWM_AXES: tuple[str, ...] = (
    "breadth_recon",
    "divergent_novelty",
    "structural_planning",
    "deep_reasoning",
    "surgical_execution",
    "adversarial_skepticism",
)


class CognitivePhase(str, Enum):
    """Cognitive phase in the six-phase problem-solving lifecycle."""

    DISCOVERY = "discovery"
    DIVERGENCE = "divergence"
    PLANNING = "planning"
    REASONING = "reasoning"
    EXECUTION = "execution"
    VERIFICATION = "verification"


class IntelligencePower(str, Enum):
    """Compute and reasoning capability tier for model routing."""

    FLASH_LITE = "flash_lite"
    FLASH = "flash"
    STANDARD = "standard"
    PRO = "pro"
    CROSS_POOL = "cross_pool"


class ExperienceTier(str, Enum):
    """Seniority and judgment scope of the subagent role."""

    L4_FOCUSED_OPERATOR = "L4_FOCUSED_OPERATOR"
    L5_SENIOR_SPECIALIST = "L5_SENIOR_SPECIALIST"
    L6_PRINCIPAL = "L6_PRINCIPAL"
    L7_FELLOW = "L7_FELLOW"


class RiskDoor(str, Enum):
    """Action reversibility and blast-radius classification."""

    READ_ONLY = "READ_ONLY"
    TWO_WAY_DOOR = "TWO_WAY_DOOR"
    ONE_WAY_DOOR = "ONE_WAY_DOOR"


@dataclass(frozen=True, slots=True)
class SubagentRole:
    """Canonical subagent taxonomy role with 9 cognitive dimensions and routing metadata."""

    id: str
    name: str
    cognitive_phase: CognitivePhase
    domain: str
    domains: tuple[str, ...]
    tasks: tuple[str, ...]
    goal: str
    subject: str
    object: str
    scope_boundaries: tuple[str, ...]
    anti_scope: tuple[str, ...]
    core_capabilities: tuple[str, ...]
    bwm_preferences: dict[str, float]
    strengths: tuple[str, ...]
    weaknesses: tuple[str, ...]
    intelligence_power: IntelligencePower
    experience_tier: ExperienceTier
    risk_door: RiskDoor
    write_access: bool
    tools: tuple[str, ...]
    legacy_aliases: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.id or not self.name:
            raise ValueError("SubagentRole requires non-empty id and name")
        missing = [axis for axis in BWM_AXES if axis not in self.bwm_preferences]
        if missing:
            raise ValueError(f"Role {self.id!r} missing BWM axes: {missing}")
        for axis, score in self.bwm_preferences.items():
            if axis not in BWM_AXES:
                raise ValueError(f"Role {self.id!r} has unknown BWM axis: {axis!r}")
            if not (1.0 <= float(score) <= 9.0):
                raise ValueError(
                    f"Role {self.id!r} BWM score for {axis!r} must be in [1, 9], got {score}"
                )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the role to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "cognitive_phase": self.cognitive_phase.value,
            "domain": self.domain,
            "domains": list(self.domains),
            "tasks": list(self.tasks),
            "goal": self.goal,
            "subject": self.subject,
            "object": self.object,
            "scope_boundaries": list(self.scope_boundaries),
            "anti_scope": list(self.anti_scope),
            "core_capabilities": list(self.core_capabilities),
            "bwm_preferences": {k: float(self.bwm_preferences[k]) for k in BWM_AXES},
            "strengths": list(self.strengths),
            "weaknesses": list(self.weaknesses),
            "intelligence_power": self.intelligence_power.value,
            "experience_tier": self.experience_tier.value,
            "risk_door": self.risk_door.value,
            "write_access": self.write_access,
            "tools": list(self.tools),
            "legacy_aliases": list(self.legacy_aliases),
        }

    def to_markdown(self) -> str:
        """Render the role definition as structured Markdown covering all 9 dimensions."""
        lines: list[str] = [
            f"# {self.name} (`{self.id}`)",
            "",
            f"- **Cognitive Phase:** `{self.cognitive_phase.value}`",
            f"- **Primary Domain:** `{self.domain}`",
            f"- **All Domains:** {', '.join(f'`{d}`' for d in self.domains)}",
            f"- **Intelligence Power:** `{self.intelligence_power.value}`",
            f"- **Experience Tier:** `{self.experience_tier.value}`",
            f"- **Risk Door:** `{self.risk_door.value}`",
            f"- **Write Access:** `{str(self.write_access).lower()}`",
            "",
            "## 1. Tasks",
            *[f"- {t}" for t in self.tasks],
            "",
            "## 2. Goal",
            self.goal,
            "",
            "## 3. Subject & Object",
            f"- **Subject:** {self.subject}",
            f"- **Object:** {self.object}",
            "",
            "## 4. Scope Boundaries",
            *[f"- {s}" for s in self.scope_boundaries],
            "",
            "## 5. Anti-Scope",
            *[f"- {a}" for a in self.anti_scope],
            "",
            "## 6. Core Capabilities",
            *[f"- {c}" for c in self.core_capabilities],
            "",
            "## 7. BWM Cognitive Preferences (1-9)",
            "| Axis | Score |",
            "| :--- | ---: |",
            *[f"| `{axis}` | {float(self.bwm_preferences[axis]):.1f} |" for axis in BWM_AXES],
            "",
            "## 8. Strengths & Weaknesses",
            "### Strengths",
            *[f"- {s}" for s in self.strengths],
            "",
            "### Weaknesses",
            *[f"- {w}" for w in self.weaknesses],
            "",
            "## 9. Tooling & Aliases",
            f"- **Tools:** {', '.join(f'`{t}`' for t in self.tools) if self.tools else 'none'}",
            (
                f"- **Legacy Aliases:** {', '.join(f'`{a}`' for a in self.legacy_aliases)}"
                if self.legacy_aliases
                else "- **Legacy Aliases:** none"
            ),
        ]
        return "\n".join(lines)


@dataclass(slots=True)
class OrchestrationStep:
    """A single bounded execution step within an Agent Orchestration Map."""

    step_id: str
    wave: int
    role_id: str
    role_name: str
    cognitive_phase: CognitivePhase
    intelligence_power: IntelligencePower
    experience_tier: ExperienceTier
    risk_door: RiskDoor
    write_access: bool
    task: str
    target_id: str
    owned_paths: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    rationale: str = ""
    bwm_score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize the step to a JSON-compatible dictionary."""
        return {
            "step_id": self.step_id,
            "wave": self.wave,
            "role_id": self.role_id,
            "role_name": self.role_name,
            "cognitive_phase": self.cognitive_phase.value,
            "intelligence_power": self.intelligence_power.value,
            "experience_tier": self.experience_tier.value,
            "risk_door": self.risk_door.value,
            "write_access": self.write_access,
            "task": self.task,
            "target_id": self.target_id,
            "owned_paths": list(self.owned_paths),
            "depends_on": list(self.depends_on),
            "rationale": self.rationale,
            "bwm_score": round(float(self.bwm_score), 4),
        }

    def to_markdown(self) -> str:
        """Render the step as a Markdown bullet summary."""
        paths = ", ".join(f"`{p}`" for p in self.owned_paths) if self.owned_paths else "-"
        deps = ", ".join(f"`{d}`" for d in self.depends_on) if self.depends_on else "-"
        return (
            f"- **Wave {self.wave} / `{self.step_id}`** -> `{self.role_id}` "
            f"(`{self.cognitive_phase.value}`, `{self.intelligence_power.value}`, "
            f"`{self.experience_tier.value}`, write={self.write_access}): "
            f"{self.task} [target=`{self.target_id}`, paths={paths}, deps={deps}, "
            f"score={self.bwm_score:.3f}]"
        )


@dataclass(slots=True)
class AgentOrchestrationMap:
    """Compiled wave-scheduled Agent Orchestration Map with non-overlap verification."""

    goal: str
    steps: tuple[OrchestrationStep, ...]
    waves: tuple[tuple[str, ...], ...] = ()
    non_overlap_verified: bool = True
    violations: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the orchestration map to a JSON-compatible dictionary."""
        return {
            "goal": self.goal,
            "steps": [step.to_dict() for step in self.steps],
            "waves": [list(wave) for wave in self.waves],
            "non_overlap_verified": self.non_overlap_verified,
            "violations": list(self.violations),
            "metadata": dict(self.metadata),
        }

    def to_markdown(self) -> str:
        """Render the Agent Orchestration Map as a Markdown table and verification summary."""
        status = "PASSED" if self.non_overlap_verified else "VIOLATIONS_FOUND"
        lines: list[str] = [
            "# Agent Orchestration Map",
            "",
            f"- **Goal:** {self.goal}",
            f"- **Steps:** {len(self.steps)}",
            f"- **Waves:** {len(self.waves)}",
            f"- **Non-Overlap Verification:** `{status}`",
            "",
            "| Wave | Step | Role | Phase | Power | Tier | Write | Target | Owned Paths | BWM Score |",
            "| ---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | ---: |",
        ]
        for step in self.steps:
            paths = ", ".join(f"`{p}`" for p in step.owned_paths) if step.owned_paths else "-"
            write_flag = "yes" if step.write_access else "no"
            lines.append(
                f"| {step.wave} | `{step.step_id}` | `{step.role_id}` | "
                f"`{step.cognitive_phase.value}` | `{step.intelligence_power.value}` | "
                f"`{step.experience_tier.value}` | {write_flag} | `{step.target_id}` | "
                f"{paths} | {step.bwm_score:.3f} |"
            )
        if self.violations:
            lines.extend(["", "## Violations", *[f"- {v}" for v in self.violations]])
        return "\n".join(lines)
