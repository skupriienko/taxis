# taxis Technical Specification

## 1. Scope & Guarantees
`taxis` (`taxis` CLI, `taxis-mcp` stdio server, `taxis-worker` Pure Safe Rust core) provides a deterministic 28-role cognitive taxonomy, Rezaei Best-Worst Method (BWM) capability weighting, Bernstein non-overlap verification, Zwicky morphological coverage, and topological wave packing.

## 2. Core Components & Interfaces
- **28 Canonical Roles (`atlas.py`):** 9-dimensional role definitions across 6 cognitive phases (`discovery`, `divergence`, `planning`, `reasoning`, `execution`, `verification`).
- **Rezaei BWM (`bwm.py`, `solve_bwm_raw`):** Linear minimax LP over 6 cognitive axes (`breadth_recon`, `divergent_novelty`, `structural_planning`, `deep_reasoning`, `surgical_execution`, `adversarial_skepticism`) with consistency ratio (`CR`).
- **Bernstein Non-Overlap (`verify_non_overlap_raw`):** Detects intra-wave WAW and RAW/WAR path collisions, concurrent phase collisions, duplicate `(subject, object)` pairs, and cross-wave `author == verifier` conflicts.
- **Wave Packer (`compile_orchestration_map`, `pack_waves_raw`):** Compiles dependency-aware, Bernstein-disjoint `AgentOrchestrationMap` waves.
- **Rust Worker (`rust/Cargo.toml`):** `#![forbid(unsafe_code)]` `taxis-worker` with exact pure-Python fallback (`TAXIS_DISABLE_RUST=1`).

## 3. Non-Goals
- Does not host LLM inference loops, network transport, or unbounded dynamic persona generation.
