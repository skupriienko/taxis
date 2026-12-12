"""Taxis: Zero-dependency multi-agent cognitive taxonomy, BWM weighting, and wave packing engine."""

from __future__ import annotations

from .atlas import (
    ALIASES_TO_ID,
    CANONICAL_28_ROLES,
    ROLES_BY_ID,
    export_registry_bundle,
    get_role,
    list_roles,
    search_roles,
)
from .bwm import (
    analyze_roster_zwicky_diversity,
    recommend_bwm_role_for_task,
    solve_role_bwm,
)
from .map_compiler import (
    compile_orchestration_map,
    export_agent_markdown,
)
from .models import (
    BWM_AXES,
    AgentOrchestrationMap,
    CognitivePhase,
    ExperienceTier,
    IntelligencePower,
    OrchestrationStep,
    RiskDoor,
    SubagentRole,
)
from .rust_core import (
    benchmark_backends,
    pack_waves_raw,
    ping_raw,
    score_zwicky_box_raw,
    solve_bwm_raw,
    using_rust_backend,
    verify_non_overlap_raw,
)

__version__ = "1.0.2"

__all__ = [
    "ALIASES_TO_ID",
    "BWM_AXES",
    "CANONICAL_28_ROLES",
    "ROLES_BY_ID",
    "AgentOrchestrationMap",
    "CognitivePhase",
    "ExperienceTier",
    "IntelligencePower",
    "OrchestrationStep",
    "RiskDoor",
    "SubagentRole",
    "__version__",
    "analyze_roster_zwicky_diversity",
    "benchmark_backends",
    "compile_orchestration_map",
    "export_agent_markdown",
    "export_registry_bundle",
    "get_role",
    "list_roles",
    "pack_waves_raw",
    "ping_raw",
    "recommend_bwm_role_for_task",
    "score_zwicky_box_raw",
    "search_roles",
    "solve_bwm_raw",
    "solve_role_bwm",
    "using_rust_backend",
    "verify_non_overlap_raw",
]
