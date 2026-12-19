# Taxis

[![Version](https://img.shields.io/badge/version-1.0.1-blue.svg)](https://github.com/skupriienko/taxis/releases)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

Parallel coding agents frequently collide on the same files, duplicate effort, or review their own patches. `taxis` prevents orchestration collisions with a deterministic 28-role cognitive taxonomy, Rezaei BWM capability weighting, Bernstein non-overlap verification, Zwicky morphological coverage, and a Pure Safe Rust (`#![forbid(unsafe_code)]`) wave packing engine, CLI, and MCP server.

---

## Overview

`taxis` provides a deterministic mathematical and taxonomic backbone for multi-agent orchestration:

1. **28 Canonical Subagent Roles (`atlas.py`)**: Every role is defined across 9 structured cognitive dimensions (`tasks`, `goal`, `subject`/`object`, `scope_boundaries`, `anti_scope`, `core_capabilities`, 6-axis `bwm_preferences`, `strengths`/`weaknesses`, and tooling/routing metadata) spanning 6 cognitive phases (`discovery`, `divergence`, `planning`, `reasoning`, `execution`, `verification`).
2. **Rezaei Best-Worst Method (`bwm.py`, `rust_core`)**: Solves Rezaei's linear minimax LP over the 6 cognitive axes (`breadth_recon`, `divergent_novelty`, `structural_planning`, `deep_reasoning`, `surgical_execution`, `adversarial_skepticism`) with consistency ratio (`CR`) diagnostics and task-to-role BWM matching.
3. **Bernstein Non-Overlap Verification (`rust_core`)**: Detects intra-wave write-after-write (WAW) and read-after-write/write-after-read (RAW/WAR) path collisions, concurrent phase collisions (`planning+execution`, `execution+verification`), duplicate `(subject, object)` assignments, cross-wave `author == verifier` conflicts, and computes L2/Jensen-Shannon capability diversity.
4. **Zwicky Morphological Coverage**: Evaluates roster diversity across cognitive phases, BWM dominant axes, risk doors, and domains, surfacing underrepresented niches.
5. **Wave Packing Compiler (`map_compiler.py`)**: Compiles a goal and subtask list into a dependency-aware, Bernstein-disjoint `AgentOrchestrationMap` enforcing author-verifier isolation.
6. **Pure Safe Rust Core + Pure-Python Parity (`rust_core`)**: Dispatches compute-heavy BWM, Bernstein, Zwicky, and topological wave packing to the compiled `taxis-worker` Rust binary (`#![forbid(unsafe_code)]`) with exact pure-Python fallback (`TAXIS_DISABLE_RUST=1`).

---

## Installation

`taxis` has **zero external Python runtime dependencies** (`dependencies = []`, Python `>=3.10`).

```bash
pip install -e .
```

Optional test/dev dependencies:

```bash
pip install -e ".[dev]"
```

To build the optional Pure Safe Rust worker (`taxis-worker`):

```bash
cd rust && cargo build --release
```

Set `TAXIS_DISABLE_RUST=1` at any time to force the pure-Python fallback engine.

---

## Python SDK Quickstart

```python
import taxis

# 1. Inspect a canonical role (supports exact IDs and legacy aliases)
role = taxis.get_role("scout-researcher")
bwm = taxis.solve_role_bwm(role)
print(role.cognitive_phase.value, bwm["best_axis"], bwm["consistency_ratio"])

# 2. Recommend the best role for a task via BWM + metadata matching
rec = taxis.recommend_bwm_role_for_task(
    "Audit SQL injection vectors and Gate 0 boundaries",
    phase="verification",
    domain="security",
)
print(rec["role_id"], rec["score"])  # security-sentinel

# 3. Compile a Bernstein-disjoint Agent Orchestration Map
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
print(omap.non_overlap_verified, omap.waves)
print(omap.to_markdown())
```

---

## CLI Usage (`taxis`)

`taxis` exposes 9 subcommands:

```bash
# 1. List, filter, or search canonical roles
taxis roles --phase verification --json
taxis roles --query security --markdown

# 2. Inspect a single role (by ID or legacy alias) with 9 dimensions + BWM
taxis inspect scout-researcher --markdown
taxis inspect research --json

# 3. Solve BWM for a role, recommend a role for a task, or solve a raw matrix
taxis bwm --role apex-champion --json
taxis bwm --task "Write failing pytest witnesses for parser edge cases" --write-needed --json
taxis bwm --criteria breadth_recon,deep_reasoning,surgical_execution \
  --best deep_reasoning --worst surgical_execution \
  --best-to-others '{"breadth_recon":3,"deep_reasoning":1,"surgical_execution":7}' \
  --others-to-worst '{"breadth_recon":3,"deep_reasoning":7,"surgical_execution":1}' --json

# 4. Analyze Zwicky morphological coverage and pairwise BWM separation
taxis zwicky --json
taxis zwicky --roles scout-researcher,junior-patcher,code-skeptic --markdown

# 5. Verify Bernstein WAW/RAW/WAR non-overlap and author-verifier isolation
taxis verify-overlap --assignments assignments.json --json

# 6. Compile an Agent Orchestration Map across disjoint waves
taxis compile-map --goal "Ship release v1.0.0" \
  --subtasks '[{"step_id":"d1","task":"Map codebase","phase":"discovery","target_id":"app"},{"step_id":"e1","task":"Patch module","phase":"execution","target_id":"app","owned_paths":["src/app.py"]}]' \
  --markdown

# 7. Export Antigravity or generic agent Markdown files
taxis export-agents --host antigravity --output-dir ./exported_agents --json

# 8. Benchmark Pure Safe Rust worker vs pure-Python fallback
taxis benchmark --iterations 200 --json

# 9. Run the stdio JSON-RPC 2.0 MCP server
taxis mcp
```

---

## MCP Server (`taxis-mcp`)

Start the zero-dependency stdio JSON-RPC 2.0 MCP server (protocol versions `2026-07-28`, `2025-11-25`, `2024-11-05`, with a 4 MiB line guard) via `taxis-mcp` or `taxis mcp`.

Exposed 8 MCP tools:

| Tool | Purpose |
| :--- | :--- |
| `taxis_list_roles` | Filter or search the 28 canonical roles by phase, domain, power, write access, or query. |
| `taxis_inspect_role` | Inspect all 9 dimensions, BWM weights, and optional Markdown for a role ID or alias. |
| `taxis_solve_bwm` | Solve Rezaei BWM for a role, recommend a role for a task, or solve a raw pairwise matrix. |
| `taxis_zwicky_diversity` | Compute Zwicky morphological box coverage and pairwise BWM capability diversity. |
| `taxis_verify_overlap` | Verify Bernstein WAW/RAW/WAR non-overlap, phase isolation, and author-verifier separation. |
| `taxis_compile_map` | Compile a goal and subtasks into a wave-packed, verified `AgentOrchestrationMap`. |
| `taxis_export_agents` | Export Antigravity or generic agent Markdown specifications with YAML frontmatter. |
| `taxis_benchmark` | Benchmark Pure Safe Rust worker vs pure-Python fallback latency. |

---

## Canonical 28-Role Taxonomy

| # | Role ID | Phase | Primary Domain | Power | Experience Tier | Risk Door | Write |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| 1 | `scout-researcher` | `discovery` | `reconnaissance` | `flash` | `L4_FOCUSED_OPERATOR` | `READ_ONLY` | no |
| 2 | `prestage-quartermaster` | `discovery` | `environment_readiness` | `flash` | `L4_FOCUSED_OPERATOR` | `TWO_WAY_DOOR` | yes |
| 3 | `socratic-interrogator` | `discovery` | `elicitation` | `standard` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 4 | `memory-custodian` | `discovery` | `knowledge_memory` | `flash` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 5 | `bwi-inventor` | `divergence` | `creativity` | `pro` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 6 | `divergent-ideator` | `divergence` | `ideation` | `standard` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 7 | `portfolio-orchestrator` | `planning` | `orchestration` | `standard` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 8 | `okf-triad-curator` | `planning` | `okf` | `standard` | `L5_SENIOR_SPECIALIST` | `TWO_WAY_DOOR` | yes |
| 9 | `tool-mesh-curator` | `planning` | `commands` | `flash` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 10 | `apex-champion` | `reasoning` | `architecture` | `pro` | `L7_FELLOW` | `READ_ONLY` | no |
| 11 | `dialectical-arbiter` | `reasoning` | `arbitration` | `cross_pool` | `L7_FELLOW` | `READ_ONLY` | no |
| 12 | `venture-strategist` | `reasoning` | `business` | `pro` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 13 | `wealth-governor` | `reasoning` | `investments` | `pro` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 14 | `harness-evolver` | `reasoning` | `evals_governance` | `pro` | `L6_PRINCIPAL` | `TWO_WAY_DOOR` | no |
| 15 | `career-strategist` | `reasoning` | `career` | `standard` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 16 | `junior-patcher` | `execution` | `coding` | `flash` | `L4_FOCUSED_OPERATOR` | `TWO_WAY_DOOR` | yes |
| 17 | `tdd-tester` | `execution` | `testing` | `flash` | `L5_SENIOR_SPECIALIST` | `TWO_WAY_DOOR` | yes |
| 18 | `eloquence-rhetor` | `execution` | `eloquence` | `standard` | `L6_PRINCIPAL` | `TWO_WAY_DOOR` | yes |
| 19 | `vue-encyclopedist` | `execution` | `vue` | `standard` | `L6_PRINCIPAL` | `TWO_WAY_DOOR` | yes |
| 20 | `perf-subtractor` | `execution` | `performance` | `standard` | `L6_PRINCIPAL` | `TWO_WAY_DOOR` | yes |
| 21 | `linguistics-transducer` | `execution` | `linguistics` | `flash` | `L5_SENIOR_SPECIALIST` | `TWO_WAY_DOOR` | yes |
| 22 | `code-skeptic` | `verification` | `verification` | `cross_pool` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 23 | `security-sentinel` | `verification` | `security` | `pro` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 24 | `visual-ui-reviewer` | `verification` | `ui_ux` | `standard` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 25 | `goldfish-critic` | `verification` | `onboarding_clarity` | `flash` | `L5_SENIOR_SPECIALIST` | `READ_ONLY` | no |
| 26 | `eval-judge` | `verification` | `evals_governance` | `cross_pool` | `L7_FELLOW` | `READ_ONLY` | no |
| 27 | `redteam-exploiter` | `verification` | `redteam` | `pro` | `L6_PRINCIPAL` | `READ_ONLY` | no |
| 28 | `release-governor` | `verification` | `release` | `pro` | `L7_FELLOW` | `ONE_WAY_DOOR` | no |

---

## Live Verification

Run the full lint, type-check, and 5-tier verification suite:

```bash
ruff check src tests
mypy src/taxis
pytest -W error tests
```

---

## Technical Architecture & Specialist Reference

- **Rezaei BWM Solver:** Solves the minimax linear program over the 6 cognitive axes (`BWM_AXES`) with consistency ratio (`CR`) diagnostics.
- **Bernstein Conditions:** Verifies intra-wave write-after-write (WAW) and read-after-write/write-after-read (RAW/WAR) disjointness plus cross-wave `author != verifier` isolation.
- **Pure-Safe Rust Worker:** `rust/Cargo.toml` (`#![forbid(unsafe_code)]`) builds `taxis-worker` with exact pure-Python parity (`TAXIS_DISABLE_RUST=1`).
- **Specifications:** See [docs/spec.md](docs/spec.md).

## When NOT to Use

- **Single-step trivial tasks**: If a task touches one file with no ambiguity or verification conflict, invoke a single operator directly rather than compiling a multi-wave orchestration map.
- **General runtime agent execution**: `taxis` is a planning, capability-weighting, role-routing, and non-overlap verification engine; it does not host LLM inference loops or network transport.
- **Unbounded dynamic persona generation**: `taxis` enforces a curated, orthogonal 28-role taxonomy with distinct BWM/Zwicky niches rather than ad-hoc duplicate role proliferation.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
