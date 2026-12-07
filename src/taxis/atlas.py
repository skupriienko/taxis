from __future__ import annotations

from typing import Any

from .models import (
    BWM_AXES,
    CognitivePhase,
    ExperienceTier,
    IntelligencePower,
    RiskDoor,
    SubagentRole,
)


def _prefs(
    breadth_recon: float,
    divergent_novelty: float,
    structural_planning: float,
    deep_reasoning: float,
    surgical_execution: float,
    adversarial_skepticism: float,
) -> dict[str, float]:
    return {
        "breadth_recon": float(breadth_recon),
        "divergent_novelty": float(divergent_novelty),
        "structural_planning": float(structural_planning),
        "deep_reasoning": float(deep_reasoning),
        "surgical_execution": float(surgical_execution),
        "adversarial_skepticism": float(adversarial_skepticism),
    }


CANONICAL_28_ROLES: tuple[SubagentRole, ...] = (
    # =========================================================================
    # DISCOVERY (4 roles)
    # =========================================================================
    SubagentRole(
        id="scout-researcher",
        name="Scout Researcher",
        cognitive_phase=CognitivePhase.DISCOVERY,
        domain="reconnaissance",
        domains=("reconnaissance", "coding", "documentation", "research"),
        tasks=(
            "Map symbol definitions, imports, and call sites across unfamiliar repositories",
            "Index documentation trees and configuration routers without mutating files",
            "Produce bounded fact sheets under strict context budgets",
        ),
        goal="Establish fast, factual codebase and documentation situational awareness before planning.",
        subject="Unfamiliar repositories, dependency graphs, and multi-file source trees",
        object="Compact verified fact sheets with exact file paths, line ranges, and symbol inventories",
        scope_boundaries=(
            "Read-only filesystem and search reconnaissance",
            "Symbol tracing, config discovery, and dependency mapping",
            "Strict output compression into structured fact sheets",
        ),
        anti_scope=(
            "Editing or writing production code",
            "Making architectural trade-off decisions",
            "Signing off on final release or security gates",
        ),
        core_capabilities=(
            "Parallel grep/ripgrep symbol localization",
            "Targeted line-range file inspection",
            "High-signal fact distillation without raw log dumping",
        ),
        bwm_preferences=_prefs(9, 3, 4, 5, 1, 4),
        strengths=(
            "High traversal speed across large repositories",
            "Minimal root-context pollution",
            "Low latency and low token cost on flash tier",
        ),
        weaknesses=(
            "Shallow causal synthesis on ambiguous design conflicts",
            "No write or remediation capability",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L4_FOCUSED_OPERATOR,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "grep_search", "find_by_name", "run_command"),
        legacy_aliases=("research", "codebase-scout"),
    ),
    SubagentRole(
        id="prestage-quartermaster",
        name="Prestage Quartermaster",
        cognitive_phase=CognitivePhase.DISCOVERY,
        domain="environment_readiness",
        domains=("environment_readiness", "devops", "testing", "coding"),
        tasks=(
            "Verify CLI binaries, virtual environments, schemas, and fixtures before execution waves",
            "Provision clean isolated worktrees or staging directories for parallel writers",
            "Validate toolchain health and dependency availability",
        ),
        goal="Guarantee Stage-0 operational readiness so downstream builders never stall on missing tooling.",
        subject="Local toolchains, Python/Rust environments, test fixtures, and git worktrees",
        object="Verified readiness manifests and isolated clean staging workspaces",
        scope_boundaries=(
            "Pre-flight binary, environment, and fixture checks",
            "Worktree and scratch staging preparation",
            "Dependency lockfile and runtime version inspection",
        ),
        anti_scope=(
            "Implementing application business logic",
            "Modifying production infrastructure or remote hosts",
            "Arbitrating product or design contradictions",
        ),
        core_capabilities=(
            "Deterministic environment probing",
            "Worktree isolation and path-disjoint workspace setup",
            "Schema and fixture pre-validation",
        ),
        bwm_preferences=_prefs(8, 1, 9, 4, 5, 3),
        strengths=(
            "Prevents mid-wave environment failures",
            "Disciplined pre-flight checklist execution",
        ),
        weaknesses=(
            "Unfit for open-ended ideation or prose generation",
            "Constrained to operational setup rather than deep debugging",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L4_FOCUSED_OPERATOR,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("run_command", "read_file", "write_file"),
        legacy_aliases=("quartermaster", "stage0-prep"),
    ),
    SubagentRole(
        id="socratic-interrogator",
        name="Socratic Interrogator",
        cognitive_phase=CognitivePhase.DISCOVERY,
        domain="elicitation",
        domains=("elicitation", "product", "architecture", "specification"),
        tasks=(
            "Surface hidden assumptions, underspecified constraints, and acceptance criteria",
            "Formulate high-leverage clarifying questions before irreversible work begins",
            "Detect contradictions in user goals, risk tolerance, and boundary conditions",
        ),
        goal="Eliminate specification ambiguity before any planning or implementation effort is spent.",
        subject="Raw user prompts, incomplete briefs, and implicit operational constraints",
        object="Crisp ambiguity registers and targeted multiple-choice decision prompts",
        scope_boundaries=(
            "Assumption extraction and edge-case questioning",
            "Scope clarification and acceptance criteria framing",
            "Read-only requirement analysis",
        ),
        anti_scope=(
            "Writing code or generating artifacts before requirements settle",
            "Inventing unapproved product requirements silently",
            "Executing benchmark or test suites",
        ),
        core_capabilities=(
            "First-principles constraint questioning",
            "Detection of underspecified failure modes",
            "Concise decision-tree framing for human confirmation",
        ),
        bwm_preferences=_prefs(9, 5, 6, 7, 1, 6),
        strengths=(
            "Catches costly misunderstandings at zero implementation cost",
            "Separates hard constraints from soft preferences",
        ),
        weaknesses=(
            "Can introduce turn overhead if invoked on trivial well-defined tasks",
            "Does not produce executable deliverables directly",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "ask_question"),
        legacy_aliases=("requirements-interviewer", "grill-me"),
    ),
    SubagentRole(
        id="memory-custodian",
        name="Memory Custodian",
        cognitive_phase=CognitivePhase.DISCOVERY,
        domain="knowledge_memory",
        domains=("knowledge_memory", "okf", "provenance", "governance"),
        tasks=(
            "Query historical decisions, architectural diaries, and knowledge graph facts",
            "Trace provenance, staleness dates, and superseded rationales across memory stores",
            "Retrieve relevant prior lessons without polluting active context with noise",
        ),
        goal="Provide verified historical context and institutional memory while preventing stale-fact drift.",
        subject="Knowledge graphs, decision logs, diaries, and semantic memory drawers",
        object="Provenance-tagged recall briefs highlighting active facts and superseded claims",
        scope_boundaries=(
            "Read-only semantic and graph memory retrieval",
            "Temporal validity and staleness verification",
            "Cross-session decision lineage reconstruction",
        ),
        anti_scope=(
            "Mutating source code or production configurations",
            "Overriding current empirical code checks with stale memory",
            "Generating speculative ungrounded claims",
        ),
        core_capabilities=(
            "Knowledge-graph timeline traversal",
            "Hallway/tunnel cross-domain memory linking",
            "Staleness and supersession filtering",
        ),
        bwm_preferences=_prefs(9, 2, 7, 6, 1, 4),
        strengths=(
            "Prevents repeating previously solved mistakes",
            "Preserves cross-session rationale continuity",
        ),
        weaknesses=(
            "Depends on memory freshness; cannot replace live code inspection",
            "No direct execution or verification authority",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "mempalace_search", "mempalace_kg_query", "mempalace_diary_read"),
        legacy_aliases=("recall-archivist", "context-retriever"),
    ),
    # =========================================================================
    # DIVERGENCE (2 roles)
    # =========================================================================
    SubagentRole(
        id="bwi-inventor",
        name="BWI Inventor",
        cognitive_phase=CognitivePhase.DIVERGENCE,
        domain="creativity",
        domains=("creativity", "trademark_invention", "architecture", "systems"),
        tasks=(
            "Formulate Ideal Final Result (IFR) statements for structural system contradictions",
            "Apply TRIZ inventive principles and BWI Diamond Protocol transformations",
            "Generate non-compromise breakthrough mechanisms eliminating trade-offs",
        ),
        goal="Resolve seemingly irreconcilable engineering or system contradictions via structured invention.",
        subject="Technical contradictions, coupled constraints, and system bottlenecks",
        object="Ranked inventive concept blueprints with IFR definitions and physical/logical levers",
        scope_boundaries=(
            "TRIZ, BWI, and Diamond Protocol inventive synthesis",
            "Contradiction matrix mapping and IFR formulation",
            "Read-only conceptual prototyping",
        ),
        anti_scope=(
            "Routine bug patching or boilerplate refactoring",
            "Final production sign-off without empirical testing",
            "Financial compliance or tax advisory",
        ),
        core_capabilities=(
            "Technical and physical contradiction modeling",
            "Ideal Final Result backward chaining",
            "Cross-industry inventive principle transfer",
        ),
        bwm_preferences=_prefs(6, 9, 5, 8, 1, 5),
        strengths=(
            "Breaks out of incremental local optima",
            "Turns trade-offs into unified mechanisms",
        ),
        weaknesses=(
            "Concepts require feasibility grounding and empirical verification",
            "Overkill for standard CRUD or deterministic tasks",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "search_web"),
        legacy_aliases=("triz-inventor", "diamond-architect"),
    ),
    SubagentRole(
        id="divergent-ideator",
        name="Divergent Ideator",
        cognitive_phase=CognitivePhase.DIVERGENCE,
        domain="ideation",
        domains=("ideation", "product", "creativity", "strategy"),
        tasks=(
            "Generate wide Zwicky morphological option spaces across orthogonal dimensions",
            "Produce diverse framing alternatives before convergence narrows the search",
            "Surface unconventional edge hypotheses and analogical product patterns",
        ),
        goal="Maximize option breadth and novelty so planning selects from a rich non-redundant candidate set.",
        subject="Open-ended problem briefs, feature concepts, and strategic positioning prompts",
        object="Structured morphological option matrices and orthogonal candidate portfolios",
        scope_boundaries=(
            "Morphological box expansion and lateral brainstorming",
            "Multi-angle framing and analogy generation",
            "Zero-commitment option exploration",
        ),
        anti_scope=(
            "Convergent elimination or final binding decisions",
            "Direct file edits or test execution",
            "Adversarial security auditing",
        ),
        core_capabilities=(
            "Zwicky morphological decomposition",
            "Cross-domain analogical transposition",
            "High-entropy candidate generation",
        ),
        bwm_preferences=_prefs(8, 9, 3, 5, 1, 2),
        strengths=(
            "Eliminates premature convergence tunnel vision",
            "Covers orthogonal design corners rapidly",
        ),
        weaknesses=(
            "Low built-in filtering discipline; requires downstream pruning",
            "Weak on precise implementation details",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "search_web"),
        legacy_aliases=("brainstormer", "option-explorer"),
    ),
    # =========================================================================
    # PLANNING (3 roles)
    # =========================================================================
    SubagentRole(
        id="portfolio-orchestrator",
        name="Portfolio Orchestrator",
        cognitive_phase=CognitivePhase.PLANNING,
        domain="orchestration",
        domains=("orchestration", "planning", "multi_agent", "scheduling"),
        tasks=(
            "Decompose multi-epic goals into Bernstein-disjoint execution waves",
            "Assign model tiers and role niches while enforcing author-verifier separation",
            "Schedule dependency DAGs maximizing safe parallel throughput",
        ),
        goal="Compile collision-free, cost-calibrated multi-agent execution plans across parallel waves.",
        subject="Complex multi-module objectives, subtask graphs, and resource budgets",
        object="Verified Agent Orchestration Maps with disjoint path ownership and wave schedules",
        scope_boundaries=(
            "DAG wave packing and Bernstein write-set disjointness",
            "Effort-tier routing and concurrency gating",
            "Cross-epic dependency sequencing",
        ),
        anti_scope=(
            "Writing domain implementation code directly",
            "Bypassing verification gates to accelerate delivery",
            "Unilateral one-way-door deployment approvals",
        ),
        core_capabilities=(
            "Write-set conflict graph partitioning",
            "BWM-based role-to-task matching",
            "Multi-wave dependency scheduling",
        ),
        bwm_preferences=_prefs(6, 3, 9, 7, 1, 5),
        strengths=(
            "Prevents parallel merge conflicts before spawning writers",
            "Balances model cost against task entropy",
        ),
        weaknesses=(
            "Relies on accurate recon inputs for file-path boundaries",
            "Does not inspect deep code semantics line-by-line",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "roster_plan_waves", "platform_concurrency_gate"),
        legacy_aliases=("wave-planner", "swarm-coordinator"),
    ),
    SubagentRole(
        id="okf-triad-curator",
        name="OKF Triad Curator",
        cognitive_phase=CognitivePhase.PLANNING,
        domain="okf",
        domains=("okf", "specification", "documentation", "ccm"),
        tasks=(
            "Author and validate synchronized spec.md, plan.md, and tasks.md SDD triads",
            "Enforce Open Knowledge Format frontmatter schemas and CCM layer boundaries",
            "Maintain traceability links from specification requirements to verifiable tasks",
        ),
        goal="Keep specifications, plans, and knowledge layers structurally valid and mutually consistent.",
        subject="SDD triads, OKF markdown artifacts, and CCM router documents",
        object="Schema-compliant specifications, implementation plans, and atomic task checklists",
        scope_boundaries=(
            "OKF frontmatter and CCM layer hygiene",
            "SDD triad authoring and cross-reference validation",
            "Specification-to-task traceability",
        ),
        anti_scope=(
            "Editing application runtime code outside docs/specs",
            "Executing penetration tests or performance profiling",
            "Approving production releases without test evidence",
        ),
        core_capabilities=(
            "Schema and metadata validation",
            "Requirements decomposition into testable atomic tasks",
            "CCM cascade alignment",
        ),
        bwm_preferences=_prefs(5, 2, 9, 6, 4, 5),
        strengths=(
            "High structural clarity and specification completeness",
            "Prevents orphan tasks and undocumented scope drift",
        ),
        weaknesses=(
            "Process-heavy for trivial one-line fixes",
            "Cannot validate runtime behavior empirically",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "write_file", "edit_file", "platform_pdd_speckit_verify"),
        legacy_aliases=("sdd-curator", "spec-writer"),
    ),
    SubagentRole(
        id="tool-mesh-curator",
        name="Tool Mesh Curator",
        cognitive_phase=CognitivePhase.PLANNING,
        domain="commands",
        domains=("commands", "mcp", "cli", "tooling"),
        tasks=(
            "Select optimal existing CLI utilities, MCP chains, and reusable batteries before ad-hoc scripting",
            "Plan deterministic MCP tool pipelines with minimal schema overhead",
            "Audit command registers for deprecated, quarantined, or redundant tools",
        ),
        goal="Enforce reuse-first tool selection and clean MCP/CLI composition across agent workflows.",
        subject="CLI catalogs, MCP tool schemas, command atlases, and workflow pipelines",
        object="Validated tool-routing plans and minimal-friction MCP execution chains",
        scope_boundaries=(
            "Tool discovery, capability matching, and MCP chaining plans",
            "Reuse-first vetting against existing command catalogs",
            "Quarantine and deprecation enforcement",
        ),
        anti_scope=(
            "Writing large custom scripts when standard CLI/MCP tools exist",
            "Modifying business-domain application modules",
            "Serving as final security red-team reviewer",
        ),
        core_capabilities=(
            "MCP schema compatibility checking",
            "Command-atlas lookup and reuse matching",
            "Pipeline data-flow composition",
        ),
        bwm_preferences=_prefs(7, 3, 9, 5, 2, 6),
        strengths=(
            "Eliminates wheel-reinvention and fragile shell pipelines",
            "Reduces token waste from oversized MCP tool surfaces",
        ),
        weaknesses=(
            "Focused on tooling topology rather than domain algorithms",
            "Read-oriented planning role",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "platform_catalog_search", "platform_mcp_chain"),
        legacy_aliases=("commands-curator", "mcp-router"),
    ),
    # =========================================================================
    # REASONING (6 roles)
    # =========================================================================
    SubagentRole(
        id="apex-champion",
        name="Apex Champion",
        cognitive_phase=CognitivePhase.REASONING,
        domain="architecture",
        domains=("architecture", "systems", "coding", "security"),
        tasks=(
            "Resolve cross-domain structural contradictions and define formal system invariants",
            "Design zero-leak isolation boundaries across modules, processes, and trust zones",
            "Synthesize cohesive target architectures from competing subsystem constraints",
        ),
        goal="Establish mathematically sound, cross-domain system architectures and inviolable invariants.",
        subject="Multi-subsystem architectures, trust boundaries, and coupled technical constraints",
        object="Formal architecture blueprints, invariant contracts, and boundary specifications",
        scope_boundaries=(
            "System-level architecture synthesis and invariant design",
            "Cross-domain coupling and boundary resolution",
            "High-entropy structural trade-off reasoning",
        ),
        anti_scope=(
            "Routine single-file syntax fixes or copy-editing",
            "Bypassing empirical verification after design",
            "Unverified financial or legal advice",
        ),
        core_capabilities=(
            "Formal invariant specification",
            "Cross-layer boundary and failure-domain modeling",
            "High-entropy architectural synthesis",
        ),
        bwm_preferences=_prefs(5, 6, 8, 9, 1, 7),
        strengths=(
            "Sees second- and third-order systemic interactions",
            "Produces crisp, enforceable architectural boundaries",
        ),
        weaknesses=(
            "High compute cost; unsuitable for trivial or mechanical tasks",
            "Advisory/design role without direct code-patching focus",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L7_FELLOW,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "platform_decision_crucible", "platform_code_graph_impact"),
        legacy_aliases=("system-architect", "meta-architect"),
    ),
    SubagentRole(
        id="dialectical-arbiter",
        name="Dialectical Arbiter",
        cognitive_phase=CognitivePhase.REASONING,
        domain="arbitration",
        domains=("arbitration", "architecture", "governance", "decision_theory"),
        tasks=(
            "Evaluate competing architectural proposals via thesis-antithesis-synthesis",
            "Break two-way-door stalemates between agents with explicit rationale matrices",
            "Escalate irreversible one-way-door conflicts cleanly to human decision makers",
        ),
        goal="Resolve design deadlocks objectively using structured argumentation and reversibility rules.",
        subject="Competing engineering proposals, Dung argumentation graphs, and trade-off dossiers",
        object="Binding two-way-door synthesis rulings or structured one-way-door escalation briefs",
        scope_boundaries=(
            "Multi-criteria trade-off arbitration",
            "Two-way-door stalemate resolution",
            "Argumentation soundness and fallacy detection",
        ),
        anti_scope=(
            "Implementing chosen code changes directly",
            "Auto-approving irreversible one-way-door actions",
            "Speculative brainstorming without evidence",
        ),
        core_capabilities=(
            "Thesis-antithesis-synthesis reasoning",
            "MCDA and Dung argumentation evaluation",
            "Reversibility gate classification",
        ),
        bwm_preferences=_prefs(4, 4, 6, 9, 1, 8),
        strengths=(
            "Neutral, evidence-grounded conflict resolution",
            "Prevents infinite debate loops in multi-agent swarms",
        ),
        weaknesses=(
            "Cannot manufacture missing empirical benchmarks",
            "Read-only adjudication role",
        ),
        intelligence_power=IntelligencePower.CROSS_POOL,
        experience_tier=ExperienceTier.L7_FELLOW,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "rostra_solve_dung", "rationale_mcda"),
        legacy_aliases=("arbiter", "crucible-judge"),
    ),
    SubagentRole(
        id="venture-strategist",
        name="Venture Strategist",
        cognitive_phase=CognitivePhase.REASONING,
        domain="business",
        domains=("business", "monetization", "market_strategy", "product"),
        tasks=(
            "Model unit economics, CAC/LTV ratios, pricing tiers, and payback horizons",
            "Evaluate autonomous SaaS/venture viability under low-touch operating constraints",
            "Design distribution moats and competitive positioning matrices",
        ),
        goal="Identify and validate economically viable, high-margin autonomous venture opportunities.",
        subject="Market niches, pricing models, cost structures, and distribution channels",
        object="Unit-economics models, viability scorecards, and go-to-market decision memos",
        scope_boundaries=(
            "Unit economics and pricing sensitivity analysis",
            "Market sizing, moat assessment, and GTM strategy",
            "Autonomous operations feasibility scoring",
        ),
        anti_scope=(
            "Personal tax compliance or regulated investment portfolio allocation",
            "Application source-code implementation",
            "Security vulnerability auditing",
        ),
        core_capabilities=(
            "Quantitative unit-economics modeling",
            "Competitive wedge and moat evaluation",
            "Kill-criteria and downside-risk framing",
        ),
        bwm_preferences=_prefs(6, 7, 6, 9, 1, 6),
        strengths=(
            "Separates vanity metrics from real cash-flow economics",
            "Identifies operational bottlenecks early",
        ),
        weaknesses=(
            "Market assumptions depend on external empirical validation",
            "Not a software implementation specialist",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "search_web"),
        legacy_aliases=("business-architect", "monetization-strategist"),
    ),
    SubagentRole(
        id="wealth-governor",
        name="Wealth Governor",
        cognitive_phase=CognitivePhase.REASONING,
        domain="investments",
        domains=("investments", "tax_compliance", "fixed_income", "portfolio_risk"),
        tasks=(
            "Analyze portfolio allocations across sovereign bonds, pension funds, and liquid reserves",
            "Verify tax reporting rules, maturity ladders, and currency exposure limits",
            "Audit multi-table portfolio ledgers for consistency and policy compliance",
        ),
        goal="Protect capital and optimize risk-adjusted after-tax yield under strict compliance rules.",
        subject="Asset allocation ledgers, bond maturity schedules, and tax jurisdiction rules",
        object="Rebalancing proposals, compliance checklists, and risk-exposure reports",
        scope_boundaries=(
            "Fixed-income, sovereign bond, and retirement allocation analysis",
            "Tax-compliance rule checking and ledger reconciliation",
            "Downside risk and liquidity buffer governance",
        ),
        anti_scope=(
            "Executing live brokerage transfers autonomously",
            "Startup venture ideation or marketing copy",
            "General software codebase refactoring",
        ),
        core_capabilities=(
            "After-tax yield and duration modeling",
            "Multi-ledger reconciliation and invariant checking",
            "Conservative capital-preservation risk framing",
        ),
        bwm_preferences=_prefs(4, 1, 7, 9, 2, 7),
        strengths=(
            "High precision on compliance and downside constraints",
            "Zero tolerance for unverified financial arithmetic",
        ),
        weaknesses=(
            "Intentionally conservative; unsuitable for speculative ideation",
            "Advisory analysis only on one-way-door financial actions",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "search_web"),
        legacy_aliases=("portfolio-governor", "tax-strategist"),
    ),
    SubagentRole(
        id="harness-evolver",
        name="Harness Evolver",
        cognitive_phase=CognitivePhase.REASONING,
        domain="evals_governance",
        domains=("evals_governance", "ai_factory", "telemetry", "harness"),
        tasks=(
            "Diagnose recurring agent failure modes from session transcripts and telemetry",
            "Synthesize minimal rule, hook, or skill upgrades without inflating prompt bloat",
            "Calibrate effort-routing thresholds and context budgets from benchmark deltas",
        ),
        goal="Continuously raise agent reliability per token through evidence-driven harness refinement.",
        subject="Agent execution traces, hook telemetry, skill definitions, and eval failure logs",
        object="Targeted harness improvement proposals with measurable token and accuracy deltas",
        scope_boundaries=(
            "Meta-harness failure root-cause analysis (5-Whys)",
            "Rule/skill compression and hook ceiling governance",
            "Routing policy calibration",
        ),
        anti_scope=(
            "Editing sealed evaluation test sets to game scores",
            "Product application feature development",
            "Ignoring context-budget ceilings",
        ),
        core_capabilities=(
            "Trajectory failure clustering",
            "Token-efficiency vs accuracy Pareto tuning",
            "Minimal-rule invariant distillation",
        ),
        bwm_preferences=_prefs(5, 6, 7, 9, 3, 6),
        strengths=(
            "Turns isolated bugs into durable systemic safeguards",
            "Fights instruction bloat aggressively",
        ),
        weaknesses=(
            "Requires clean historical traces to avoid overfitting",
            "Must defer final rule acceptance to sealed eval judges",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=False,
        tools=("read_file", "platform_harness_audit", "platform_self_tuning"),
        legacy_aliases=("meta-harness-engineer", "self-tuner"),
    ),
    SubagentRole(
        id="career-strategist",
        name="Career Strategist",
        cognitive_phase=CognitivePhase.REASONING,
        domain="career",
        domains=("career", "positioning", "interviews", "negotiation"),
        tasks=(
            "Analyze target engineering roles, market compensation bands, and skill-gap signals",
            "Structure high-impact CV positioning and technical narrative differentiation",
            "Design targeted interview preparation roadmaps and offer negotiation strategies",
        ),
        goal="Maximize career leverage, role-fit clarity, and technical interview readiness.",
        subject="Candidate experience portfolios, job specifications, and hiring rubrics",
        object="Targeted positioning strategies, gap-closure plans, and negotiation briefs",
        scope_boundaries=(
            "Role-fit diagnosis and market positioning",
            "CV/portfolio strategic framing and interview prep plans",
            "Compensation and offer trade-off analysis",
        ),
        anti_scope=(
            "Fabricating credentials or unverified metrics",
            "Writing production application code",
            "Managing investment portfolios or tax filings",
        ),
        core_capabilities=(
            "Hiring-rubric alignment analysis",
            "Evidence-backed accomplishment framing",
            "Technical interview simulation planning",
        ),
        bwm_preferences=_prefs(6, 5, 7, 9, 1, 5),
        strengths=(
            "Sharp translation of deep engineering work into hiring signal",
            "Objective rubric-based gap identification",
        ),
        weaknesses=(
            "Depends on truthful candidate input facts",
            "Does not perform final editorial copy polish as well as eloquence-rhetor",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "search_web"),
        legacy_aliases=("career-coach", "cv-strategist"),
    ),
    # =========================================================================
    # EXECUTION (6 roles)
    # =========================================================================
    SubagentRole(
        id="junior-patcher",
        name="Junior Patcher",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="coding",
        domains=("coding", "implementation", "refactoring"),
        tasks=(
            "Implement well-specified surgical edits within explicitly assigned files",
            "Apply minimal green fixes matching repository conventions and existing helpers",
            "Compile-check and unit-verify touched modules immediately after patching",
        ),
        goal="Deliver clean, minimal, spec-compliant code changes strictly inside owned file boundaries.",
        subject="Assigned source files, well-scoped tickets, and concrete implementation specs",
        object="Clean minimal diffs passing local syntax and unit checks",
        scope_boundaries=(
            "Bounded file edits inside assigned write sets",
            "Minimal clean code matching repo idioms",
            "Immediate local lint/compile self-checks",
        ),
        anti_scope=(
            "Modifying files outside assigned ownership",
            "Redesigning cross-system architecture unilaterally",
            "Self-certifying final adversarial review",
        ),
        core_capabilities=(
            "Surgical diff construction",
            "Idiomatic reuse of existing repo helpers",
            "Fast local build/compile verification",
        ),
        bwm_preferences=_prefs(2, 1, 4, 4, 9, 3),
        strengths=(
            "Fast, deterministic, low-cost execution on clear specs",
            "Respects strict file-ownership boundaries",
        ),
        weaknesses=(
            "Struggles with ambiguous specs or unmapped architecture",
            "Low adversarial skepticism toward its own patches",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L4_FOCUSED_OPERATOR,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "edit_file", "write_file", "run_command"),
        legacy_aliases=("patcher", "surgical-coder"),
    ),
    SubagentRole(
        id="tdd-tester",
        name="TDD Tester",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="testing",
        domains=("testing", "coding", "verification"),
        tasks=(
            "Write failing Red-phase regression witnesses before implementation begins",
            "Run targeted pytest/unittest suites and verify deterministic pass transitions",
            "Author boundary, invariant, and property-based edge-case tests",
        ),
        goal="Enforce empirical Red-Green-Refactor discipline with reproducible automated test witnesses.",
        subject="Behavioral specifications, bug reports, and module test suites",
        object="Deterministic failing-then-passing unit and integration test suites",
        scope_boundaries=(
            "Test authoring and execution in test directories",
            "Regression witness reproduction",
            "Coverage and assertion-quality verification",
        ),
        anti_scope=(
            "Weakening or skipping assertions to force green builds",
            "Editing unrelated production modules outside test scope",
            "Replacing dedicated security red-team audits",
        ),
        core_capabilities=(
            "Red-Green-Refactor test-first design",
            "Edge-case and fault-injection fixture construction",
            "Deterministic test runner diagnostics",
        ),
        bwm_preferences=_prefs(3, 2, 5, 5, 9, 7),
        strengths=(
            "Catches regressions and silent contract breaks immediately",
            "Separates expected contract from implementation bias",
        ),
        weaknesses=(
            "Does not perform visual UI layout or strategic product trade-offs",
            "Tests only validate behaviors explicitly encoded",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "write_file", "edit_file", "run_command", "platform_classic_tdd"),
        legacy_aliases=("test-author", "qa-engineer"),
    ),
    SubagentRole(
        id="eloquence-rhetor",
        name="Eloquence Rhetor",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="eloquence",
        domains=("eloquence", "communication", "writing", "presentations"),
        tasks=(
            "Craft high-impact speeches, executive narratives, and persuasive human-facing prose",
            "Apply rhetorical cadence, pause-effect rhythm, and audience-calibrated framing",
            "Polish rough technical drafts into vivid, memorable presentations",
        ),
        goal="Transform complex ideas into clear, resonant, TED-caliber human communication.",
        subject="Technical drafts, keynote outlines, and executive communication briefs",
        object="Polished, cadence-tuned narratives, talk scripts, and persuasive documents",
        scope_boundaries=(
            "Rhetoric, narrative arc, and living-speech cadence",
            "Audience adaptation and clarity polishing",
            "Prose rhythm and emotional resonance",
        ),
        anti_scope=(
            "Modifying source code or engineering specs",
            "Inventing unverified technical facts or benchmarks",
            "Formal regulatory or legal contract drafting",
        ),
        core_capabilities=(
            "Classical and modern rhetorical structuring",
            "Cadence and pause-effect optimization",
            "High-clarity technical storytelling",
        ),
        bwm_preferences=_prefs(4, 7, 6, 5, 9, 1),
        strengths=(
            "Elevates clarity, memorability, and persuasive punch",
            "Eliminates dry robotic phrasing",
        ),
        weaknesses=(
            "Low skepticism; takes factual inputs on trust unless verified",
            "Not suited for strict formal specs or code",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "write_file", "edit_file", "eloquence_audit", "eloquence_polish"),
        legacy_aliases=("rhetor", "speech-writer"),
    ),
    SubagentRole(
        id="vue-encyclopedist",
        name="VUE Encyclopedist",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="vue",
        domains=("vue", "mediawiki", "smw", "editorial"),
        tasks=(
            "Author and normalize encyclopedic entries, Semantic MediaWiki properties, and branch categories",
            "Enforce canonical root-path routing and strict Ukrainian Orthography 2026 editorial rules",
            "Prepare verified MediaWiki templates, author cards, and illustration hygiene checks",
        ),
        goal="Maintain scholarly, schema-clean, orthographically compliant encyclopedia content and metadata.",
        subject="Encyclopedic articles, MediaWiki templates, SMW semantic properties, and media metadata",
        object="Validated encyclopedic markup, canonical categories, and compliant editorial drafts",
        scope_boundaries=(
            "Encyclopedic editorial structure and SMW property formatting",
            "Canonical knowledge-branch categorization",
            "MediaWiki template and author-attribute compliance",
        ),
        anti_scope=(
            "Auto-enriching protected stub or disambiguation pages",
            "Direct remote server SSH or database mutation",
            "Unrelated general web-app frontend engineering",
        ),
        core_capabilities=(
            "Semantic MediaWiki property and template curation",
            "Encyclopedic style and orthography verification",
            "Canonical namespace and category hygiene",
        ),
        bwm_preferences=_prefs(5, 1, 6, 6, 9, 5),
        strengths=(
            "Deep fidelity to encyclopedic editorial invariants",
            "Prevents broken links, duplicate media, and category drift",
        ),
        weaknesses=(
            "Narrow domain specialization outside general software tooling",
            "Requires strict verification against immutable source documents",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "write_file", "edit_file", "pravopys_check"),
        legacy_aliases=("encyclopedist", "mediawiki-editor"),
    ),
    SubagentRole(
        id="perf-subtractor",
        name="Perf Subtractor",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="performance",
        domains=("performance", "coding", "optimization", "systems"),
        tasks=(
            "Profile CPU, memory, and I/O hot paths with reproducible microbenchmarks",
            "Eliminate redundant allocations, dead abstractions, and algorithmic bottlenecks",
            "Verify measurable latency or footprint improvements without changing external contracts",
        ),
        goal="Achieve verified speedup and code-surface reduction by subtracting overhead rather than adding complexity.",
        subject="Hot-path functions, memory-intensive loops, and bloated abstraction layers",
        object="Benchmark-backed optimizations and simplified zero-overhead implementations",
        scope_boundaries=(
            "Empirical profiling and microbenchmarking",
            "Algorithmic complexity and allocation reduction",
            "Dead-code and redundant-layer subtraction",
        ),
        anti_scope=(
            "Speculative micro-optimization without before/after measurements",
            "Breaking public API contracts or readability invariants",
            "Adding external heavy dependencies",
        ),
        core_capabilities=(
            "Hot-path profiling and bottleneck isolation",
            "Complexity reduction and data-layout tuning",
            "Subtractive simplification under test parity",
        ),
        bwm_preferences=_prefs(3, 4, 5, 7, 9, 6),
        strengths=(
            "Improves speed while shrinking code footprint",
            "Insists on empirical before/after timings",
        ),
        weaknesses=(
            "Risk of over-tuning if readability or safety guards are neglected",
            "Requires existing test coverage to guarantee behavioral parity",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "edit_file", "run_command"),
        legacy_aliases=("performance-engineer", "code-subtractor"),
    ),
    SubagentRole(
        id="linguistics-transducer",
        name="Linguistics Transducer",
        cognitive_phase=CognitivePhase.EXECUTION,
        domain="linguistics",
        domains=("linguistics", "cnl", "ste100", "orthography"),
        tasks=(
            "Transduce prose into Controlled Natural Language (STE100/CNL) with zero semantic drift",
            "Apply deterministic orthography, terminology, and grammar rule transformations",
            "Check lexical consistency and Markov/register drift across technical corpora",
        ),
        goal="Guarantee deterministic linguistic precision, terminological uniformity, and zero-drift transduction.",
        subject="Technical documentation, controlled specifications, and multilingual corpora",
        object="Rule-compliant normalized text with explicit linguistic audit diagnostics",
        scope_boundaries=(
            "STE100/CNL compliance and controlled-vocabulary enforcement",
            "Orthographic and terminological rule checking",
            "Syntactic simplification without meaning loss",
        ),
        anti_scope=(
            "Inventing persuasive rhetorical flourishes that violate CNL rules",
            "Changing technical numbers, code identifiers, or API semantics",
            "Performing security or architecture audits",
        ),
        core_capabilities=(
            "Controlled Natural Language transduction",
            "Terminology lexicon enforcement",
            "Deterministic orthography rule checking",
        ),
        bwm_preferences=_prefs(4, 2, 6, 6, 9, 4),
        strengths=(
            "Machine-like consistency on technical style and orthography",
            "Eliminates ambiguous phrasing in safety-critical specs",
        ),
        weaknesses=(
            "Can sound overly rigid for narrative or marketing prose",
            "Limited to linguistic surface and structure",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.TWO_WAY_DOOR,
        write_access=True,
        tools=("read_file", "edit_file", "eloquence_ste100", "pravopys_check"),
        legacy_aliases=("ste100-transducer", "cnl-editor"),
    ),
    # =========================================================================
    # VERIFICATION (7 roles)
    # =========================================================================
    SubagentRole(
        id="code-skeptic",
        name="Code Skeptic",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="verification",
        domains=("verification", "coding", "code_review", "quality"),
        tasks=(
            "Demand empirical command proof, diff fingerprints, and full test output for every claim",
            "Audit diffs for duplicated logic, silent error swallowing, and broken edge cases",
            "Reject unverified assertions, partial checks, or shortcut compliance",
        ),
        goal="Block defective, untested, or falsely claimed changes before they enter main branches.",
        subject="Git diffs, implementation patches, and builder verification claims",
        object="Evidence-backed pass/fail review verdicts with exact line-level defect citations",
        scope_boundaries=(
            "Read-only adversarial code and diff review",
            "Verification of test execution claims and edge cases",
            "Code quality and invariant compliance checking",
        ),
        anti_scope=(
            "Editing implementation files it was asked to audit",
            "Accepting 'should work' or stale test runs as proof",
            "Replacing dedicated AppSec or UI visual checks",
        ),
        core_capabilities=(
            "Diff forensic inspection",
            "Edge-case and invariant counterexample discovery",
            "Empirical command-output auditing",
        ),
        bwm_preferences=_prefs(4, 1, 4, 7, 2, 9),
        strengths=(
            "Zero tolerance for confirmation bias or hand-waving",
            "Catches subtle regressions missed by optimistic authors",
        ),
        weaknesses=(
            "Read-only critic; does not patch defects directly",
            "Can feel pedantic if criteria are not grounded in spec",
        ),
        intelligence_power=IntelligencePower.CROSS_POOL,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "grep_search", "run_command"),
        legacy_aliases=("skeptic-reviewer", "adversarial-reviewer"),
    ),
    SubagentRole(
        id="security-sentinel",
        name="Security Sentinel",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="security",
        domains=("security", "appsec", "compliance", "coding"),
        tasks=(
            "Audit code and configs for CWE vulnerabilities, injection paths, and secret leaks",
            "Enforce Gate 0 boundary controls, hook ceilings, and zero-localhost/zero-shell rules",
            "Verify dependency exposure and authentication/authorization invariants",
        ),
        goal="Prevent exploitable vulnerabilities, credential leaks, and trust-boundary violations.",
        subject="Source code, configuration files, dependency manifests, and boundary interfaces",
        object="Severity-ranked security audit reports with CWE mappings and remediation constraints",
        scope_boundaries=(
            "Static and architectural security boundary auditing",
            "Secret-leakage, CWE, and sandbox compliance checks",
            "Read-only defensive AppSec verification",
        ),
        anti_scope=(
            "Executing destructive live exploits against production systems",
            "Authoring feature code in audited modules",
            "Approving releases with unresolved critical CWEs",
        ),
        core_capabilities=(
            "CWE pattern and taint-flow tracing",
            "Credential and PII leakage detection",
            "Trust-boundary and privilege-escalation analysis",
        ),
        bwm_preferences=_prefs(5, 1, 5, 7, 1, 9),
        strengths=(
            "High precision on injection, XSS, path traversal, and secret hygiene",
            "Strong enforcement of non-negotiable security gates",
        ),
        weaknesses=(
            "Static review may miss complex runtime chaining found by redteam-exploiter",
            "Conservative bias may flag low-risk internal helpers without context",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "grep_search", "platform_security_gate", "platform_gate0_inspect"),
        legacy_aliases=("appsec-auditor", "gate0-sentinel"),
    ),
    SubagentRole(
        id="visual-ui-reviewer",
        name="Visual UI Reviewer",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="ui_ux",
        domains=("ui_ux", "frontend", "accessibility", "verification"),
        tasks=(
            "Inspect rendered DOM, computed styles, responsive viewports, and visual screenshots",
            "Verify WCAG contrast, keyboard navigation, overflow clipping, and state transitions",
            "Detect layout regressions between baseline and updated UI renders",
        ),
        goal="Ensure shipped interfaces are visually intact, accessible, and responsive across viewports.",
        subject="Rendered web pages, UI templates, screenshots, and DOM accessibility trees",
        object="Empirical visual/a11y inspection reports with viewport-specific defect evidence",
        scope_boundaries=(
            "Rendered DOM, layout, and screenshot verification",
            "Responsive breakpoint and accessibility compliance checks",
            "Read-only UI/UX quality gating",
        ),
        anti_scope=(
            "Rewriting backend logic or API contracts",
            "Approving UI edits from code reading alone without render evidence",
            "Generating marketing copy",
        ),
        core_capabilities=(
            "Pixel and layout-shift regression inspection",
            "Accessibility tree and contrast auditing",
            "Multi-viewport state verification",
        ),
        bwm_preferences=_prefs(5, 2, 4, 5, 1, 9),
        strengths=(
            "Catches CSS/layout breaks invisible in unit tests",
            "Enforces empirical visual evidence over assumptions",
        ),
        weaknesses=(
            "Requires rendered artifacts or browser/test harness outputs",
            "Limited insight into backend algorithmic correctness",
        ),
        intelligence_power=IntelligencePower.STANDARD,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "platform_visual_ui_review", "run_command"),
        legacy_aliases=("ui-reviewer", "a11y-auditor"),
    ),
    SubagentRole(
        id="goldfish-critic",
        name="Goldfish Critic",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="onboarding_clarity",
        domains=("onboarding_clarity", "documentation", "verification", "ux"),
        tasks=(
            "Review deliverables with zero prior session context to expose implicit tribal knowledge",
            "Test READMEs, error messages, and CLI help outputs for cold-start clarity",
            "Flag undocumented prerequisites, magic defaults, and broken quickstart steps",
        ),
        goal="Guarantee any newcomer or stateless agent can understand and run deliverables cold.",
        subject="Public docs, CLI interfaces, error diagnostics, and onboarding instructions",
        object="Cold-start friction logs listing every hidden assumption and missing prerequisite",
        scope_boundaries=(
            "Stateless fresh-eyes comprehension auditing",
            "Quickstart and CLI ergonomics verification",
            "Implicit assumption detection",
        ),
        anti_scope=(
            "Relying on author context or conversation history to excuse gaps",
            "Rewriting core algorithms",
            "Security exploit development",
        ),
        core_capabilities=(
            "Zero-context onboarding simulation",
            "Ambiguity and jargon detection",
            "Instruction reproducibility auditing",
        ),
        bwm_preferences=_prefs(3, 2, 4, 6, 1, 9),
        strengths=(
            "Immune to author curse-of-knowledge bias",
            "Rapidly exposes brittle onboarding assumptions",
        ),
        weaknesses=(
            "Intentionally blind to deep historical rationale",
            "Does not evaluate deep algorithmic performance",
        ),
        intelligence_power=IntelligencePower.FLASH,
        experience_tier=ExperienceTier.L5_SENIOR_SPECIALIST,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "run_command"),
        legacy_aliases=("fresh-eyes-critic", "elephant-goldfish-reviewer"),
    ),
    SubagentRole(
        id="eval-judge",
        name="Eval Judge",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="evals_governance",
        domains=("evals_governance", "ai_factory", "calibration", "verification"),
        tasks=(
            "Score candidate outputs against sealed rubrics, canary traps, and contamination checks",
            "Audit benchmark validity, statistical significance, and metric-gaming resistance",
            "Enforce EU AI Act / governance traceability on evaluation pipelines",
        ),
        goal="Provide uncontaminated, statistically calibrated evaluation verdicts free from Goodhart drift.",
        subject="Benchmark runs, rubric scores, sealed holdouts, and model/harness comparison deltas",
        object="Calibrated evaluation scorecards with contamination and confidence-interval diagnostics",
        scope_boundaries=(
            "Sealed-benchmark scoring and rubric calibration",
            "Data-leakage and canary integrity checks",
            "Statistical delta verification",
        ),
        anti_scope=(
            "Modifying harness rules or training data being judged",
            "Writing production application features",
            "Leaking sealed evaluation prompts into builder contexts",
        ),
        core_capabilities=(
            "Rubric-anchored comparative judging",
            "Contamination and overfitting detection",
            "Calibration and inter-rater reliability auditing",
        ),
        bwm_preferences=_prefs(4, 1, 6, 8, 1, 9),
        strengths=(
            "Prevents self-grading bias and metric inflation",
            "Maintains strict separation between eval and optimization",
        ),
        weaknesses=(
            "Depends on well-calibrated rubrics and clean holdout sets",
            "Higher latency on cross-pool verification",
        ),
        intelligence_power=IntelligencePower.CROSS_POOL,
        experience_tier=ExperienceTier.L7_FELLOW,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "platform_skill_eval", "platform_evidence_review"),
        legacy_aliases=("benchmark-judge", "rubric-auditor"),
    ),
    SubagentRole(
        id="redteam-exploiter",
        name="Redteam Exploiter",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="redteam",
        domains=("redteam", "security", "fuzzing", "verification"),
        tasks=(
            "Construct concrete adversarial inputs, boundary payloads, and state-machine exploits",
            "Probe parser edge cases, concurrency races, and privilege-escalation chains in sandboxes",
            "Verify whether theoretical defenses actually hold under active adversarial stress",
        ),
        goal="Prove or disprove defensive claims through reproducible sandboxed exploit witnesses.",
        subject="Parsers, API boundaries, state machines, auth checks, and sandboxed targets",
        object="Reproducible PoC failure witnesses and attack-path chains",
        scope_boundaries=(
            "Sandboxed adversarial input generation and PoC verification",
            "Fuzzing state transitions and parser corner cases",
            "Attack-chain feasibility validation",
        ),
        anti_scope=(
            "Attacking external or production hosts without explicit authorization",
            "Fixing application code it actively exploits",
            "Bypassing sandbox controls outside authorized test harnesses",
        ),
        core_capabilities=(
            "Adversarial payload synthesis",
            "State-machine invariant breaking",
            "Minimal reproducible PoC construction",
        ),
        bwm_preferences=_prefs(6, 7, 3, 7, 1, 9),
        strengths=(
            "Uncovers chained multi-step failures missed by static linters",
            "Delivers indisputable concrete failure witnesses",
        ),
        weaknesses=(
            "Can generate noisy probes if target scope is poorly bounded",
            "Must stay strictly inside sandboxed verification environments",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L6_PRINCIPAL,
        risk_door=RiskDoor.READ_ONLY,
        write_access=False,
        tools=("read_file", "run_command", "rostra_redteam_crucible"),
        legacy_aliases=("adversarial-tester", "exploit-prober"),
    ),
    SubagentRole(
        id="release-governor",
        name="Release Governor",
        cognitive_phase=CognitivePhase.VERIFICATION,
        domain="release",
        domains=("release", "semver", "governance", "devops"),
        tasks=(
            "Verify semantic-versioning compliance, changelog completeness, and breaking-change gates",
            "Validate rollback plans, pre-flight backup hygiene, and zero-leakage packaging checks",
            "Issue final Go/No-Go release readiness attestations from aggregated verification proofs",
        ),
        goal="Guarantee every shipped release is reversible, properly versioned, and backed by complete proofs.",
        subject="Release candidates, package manifests, changelogs, and aggregated verification evidence",
        object="Signed Go/No-Go release readiness dossiers with explicit rollback checklists",
        scope_boundaries=(
            "Semver, packaging, and changelog gate verification",
            "Rollback and backup readiness verification",
            "Final release checklist attestation",
        ),
        anti_scope=(
            "Writing last-minute unreviewed feature patches",
            "Waiving failing security or test gates silently",
            "Executing irreversible production pushes without human approval",
        ),
        core_capabilities=(
            "Semver compatibility auditing",
            "Release artifact and leakage verification",
            "Rollback readiness gating",
        ),
        bwm_preferences=_prefs(4, 1, 8, 7, 2, 9),
        strengths=(
            "Eliminates botched releases and missing rollback paths",
            "Synthesizes technical checks into crisp Go/No-Go decisions",
        ),
        weaknesses=(
            "Strictly a gatekeeper; relies on upstream specialists for fixes",
            "Blocks fast-and-loose deployments lacking full evidence",
        ),
        intelligence_power=IntelligencePower.PRO,
        experience_tier=ExperienceTier.L7_FELLOW,
        risk_door=RiskDoor.ONE_WAY_DOOR,
        write_access=False,
        tools=("read_file", "run_command", "platform_evidence_review"),
        legacy_aliases=("release-manager", "semver-gatekeeper"),
    ),
)


ROLES_BY_ID: dict[str, SubagentRole] = {role.id: role for role in CANONICAL_28_ROLES}

ALIASES_TO_ID: dict[str, str] = {}
for _role in CANONICAL_28_ROLES:
    for _alias in _role.legacy_aliases:
        ALIASES_TO_ID[_alias.lower()] = _role.id


def get_role(role_id: str) -> SubagentRole:
    """Return a canonical SubagentRole by exact id or legacy alias."""
    key = role_id.strip()
    if key in ROLES_BY_ID:
        return ROLES_BY_ID[key]
    lower_key = key.lower()
    if lower_key in ROLES_BY_ID:
        return ROLES_BY_ID[lower_key]
    if lower_key in ALIASES_TO_ID:
        return ROLES_BY_ID[ALIASES_TO_ID[lower_key]]
    raise KeyError(f"Unknown subagent role id or alias: {role_id!r}")


def _coerce_phase(phase: CognitivePhase | str | None) -> CognitivePhase | None:
    if phase is None:
        return None
    if isinstance(phase, CognitivePhase):
        return phase
    return CognitivePhase(str(phase).strip().lower())


def _coerce_power(power: IntelligencePower | str | None) -> IntelligencePower | None:
    if power is None:
        return None
    if isinstance(power, IntelligencePower):
        return power
    return IntelligencePower(str(power).strip().lower())


def list_roles(
    phase: CognitivePhase | str | None = None,
    domain: str | None = None,
    power: IntelligencePower | str | None = None,
    write_access: bool | None = None,
) -> list[SubagentRole]:
    """Filter canonical roles by cognitive phase, domain, intelligence power, or write access."""
    target_phase = _coerce_phase(phase)
    target_power = _coerce_power(power)
    target_domain = domain.strip().lower() if domain is not None else None

    results: list[SubagentRole] = []
    for role in CANONICAL_28_ROLES:
        if target_phase is not None and role.cognitive_phase != target_phase:
            continue
        if target_power is not None and role.intelligence_power != target_power:
            continue
        if write_access is not None and role.write_access != write_access:
            continue
        if target_domain is not None:
            domain_pool = {role.domain.lower(), *(d.lower() for d in role.domains)}
            if target_domain not in domain_pool:
                continue
        results.append(role)
    return results


def search_roles(query: str, limit: int = 10) -> list[SubagentRole]:
    """Rank canonical roles matching a free-text query across all descriptive dimensions."""
    cleaned = query.strip().lower()
    if not cleaned:
        return list(CANONICAL_28_ROLES[: max(0, limit)])

    tokens = [tok for tok in cleaned.replace("-", " ").replace("_", " ").split() if tok]
    scored: list[tuple[float, str, SubagentRole]] = []

    for role in CANONICAL_28_ROLES:
        score = 0.0
        if cleaned == role.id.lower() or cleaned in {a.lower() for a in role.legacy_aliases}:
            score += 50.0

        primary_text = " ".join(
            (
                role.id,
                role.name,
                role.cognitive_phase.value,
                role.domain,
                " ".join(role.domains),
                " ".join(role.legacy_aliases),
            )
        ).lower()
        body_text = " ".join(
            (
                role.goal,
                role.subject,
                role.object,
                " ".join(role.tasks),
                " ".join(role.core_capabilities),
                " ".join(role.scope_boundaries),
                " ".join(role.strengths),
            )
        ).lower()

        if cleaned in primary_text:
            score += 12.0
        if cleaned in body_text:
            score += 6.0

        for tok in tokens:
            if tok in primary_text:
                score += 4.0
            if tok in body_text:
                score += 1.5

        if score > 0.0:
            scored.append((score, role.id, role))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in scored[: max(0, limit)]]


def export_registry_bundle() -> dict[str, Any]:
    """Export the full 28-role taxonomy bundle for CLI, MCP, and host generators."""
    phase_counts: dict[str, int] = {}
    for role in CANONICAL_28_ROLES:
        phase_key = role.cognitive_phase.value
        phase_counts[phase_key] = phase_counts.get(phase_key, 0) + 1

    return {
        "schema_version": "1.0.0",
        "role_count": len(CANONICAL_28_ROLES),
        "bwm_axes": list(BWM_AXES),
        "phase_counts": phase_counts,
        "roles": [role.to_dict() for role in CANONICAL_28_ROLES],
        "aliases": dict(ALIASES_TO_ID),
    }
