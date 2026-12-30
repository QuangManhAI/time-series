# CREATE_FOLDER_STRUCTURE_TEMPLATE.md — Repository Directory Layout & Organizational Principles

- **Motivation/Background**: Deep learning projects vary widely in scale — from focused single-track investigations to large multi-lab coursework or multi-track research suites. Forcing every project into one rigid global folder layout causes either confusion for small projects or massive scattering and namespace collisions for modular projects.
- **Purpose**: Establish clear architectural principles, boundaries, and decision rules governing what must be global/shared versus what should be colocated within self-contained features, labs, or research units, while ensuring constitutional governance (`/agents`) remains permanently discoverable at the repository root.
- **Overview Pipeline**: Derived from lessons learned during the 3-lab coursework consolidation and codified as an immutable governance rule.
- **Detailed Plan**: §1 Constitutional Core & Governance Discoverability; §2 Dual-Paradigm Archetypes (Single-Track vs Multi-Track); §3 Global vs. Colocated Classification Matrix; §4 Agent Decision Rules for Artifact Placement; §5 Runtime Output Namespacing & Sentinel Rules; §6 Audit & Enforcement Protocol.
- **References**: `agents/rules/CODEBASE_AUDIT.md`, `agents/rules/LOGGING_CHECKPOINT_RULES.md`, `docs/README.md`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2026-09-06T21:15:00+07:00

---

## Table of Contents

- [1. Constitutional Core &amp; Governance Discoverability](#1-constitutional-core--governance-discoverability)
- [2. Dual-Paradigm Archetypes](#2-dual-paradigm-archetypes)
  - [Archetype A: Single-Track / Monolithic Layout](#archetype-a-single-track--monolithic-layout-small--focused-projects)
  - [Archetype B: Multi-Track / Feature-Modular Layout](#archetype-b-multi-track--feature-modular-layout-multi-lab--multi-feature)
- [3. Global vs. Colocated Classification Matrix](#3-global-vs-colocated-classification-matrix)
- [4. Agent Decision Rules for Artifact Placement](#4-agent-decision-rules-for-artifact-placement)
- [5. Runtime Output Namespacing &amp; Sentinel Rules](#5-runtime-output-namespacing--sentinel-rules)
- [6. Audit &amp; Enforcement Protocol](#6-audit--enforcement-protocol)

---

## 1. Constitutional Core & Governance Discoverability

Regardless of project scale or track topology, the root **`/agents`** directory is the immutable constitutional anchor of the entire repository:

1. **Always at Repository Root:** AI agents land at the workspace root. `/agents` MUST reside at the top level so that any agent, tool, or human engineer immediately discovers the binding rules and templates upon arrival.
2. **Never Duplicated Across Features:** Never create nested `feature_a/agents/` or `lab1/agents/`. Governance is unified and repository-wide.
3. **Strict Content Isolation:** `/agents` contains ONLY immutable rules (`agents/rules/`), document templates (`agents/templates/`), and the agent entry point (`agents/README.md`). All evolving project notes, plans, and reports live outside `/agents`.

---

## 2. Dual-Paradigm Archetypes

The template officially supports two organizational paradigms based on project complexity:

### Archetype A: Single-Track / Monolithic Layout (Small / Focused Projects)

Best for: Single research papers, standalone model exploration, or a cohesive single-task pipeline.

```text
project_root/
├── agents/                                # Universal governance (immutable rules & templates)
│   ├── rules/
│   └── templates/
├── docs/                                  # Global project documentation
│   ├── README.md                          # Master index
│   ├── DEFINE.md                          # Pre-code Gate 1: problem, users, I/O, constraints, eval criteria
│   ├── DESIGN.md                          # Pre-code Gate 2: architecture, modules, data flow, APIs, risks
│   ├── shared/                            # Universal SOPs & handoffs
│   ├── phases/                            # Phase specifications (01_DATA_PREP.md, etc.)
│   ├── progress/                          # Live session trackers (*_STATUS.md)
│   ├── exp/                               # Unified experiments: <exp>/{README.md, plots/, results/}
│   ├── bugs/                              # Bug diagnoses & regression tests
│   └── references/                        # Reusable guides (Git, Optuna, etc.)
├── src/                                   # Maintainable Python package (flat layers)
│   ├── data/
│   ├── models/
│   ├── training/
│   ├── eval/
│   ├── experiments/
│   └── utils/
├── configs/                               # Centralized YAML configurations
├── data/                                  # bronze/ (raw), silver/ (cleaned), gold/ (model-ready)
├── notebooks/                             # Exploratory demos & analysis only (NO training)
├── requirements/                          # Multi-tier dependency specs (base.txt, dev.txt)
├── requirements.txt                       # Proxy referencing requirements/dev.txt
├── pyproject.toml                         # Packaging and tool configs
└── tests/                                 # Centralized unit and smoke test suite
```

---

### Archetype B: Multi-Track / Feature-Modular Layout (Multi-Lab / Multi-Feature)

Best for: Multi-lab coursework (e.g. LAB1, LAB2, LAB3), research suites evaluating multiple independent domains (e.g. CV vs NLP vs RL), or systems with self-contained feature tracks.

In this archetype, work is naturally partitioned into self-contained units (e.g., `features/<name>/`, `tracks/<name>/`, `labs/<name>/`, or namespaced packages `src/<name>/`). Related code, tests, and documentation are **colocated within that unit** to prevent scattering across unrelated global directories:

```text
project_root/
├── agents/                                # GLOBAL: Single constitutional anchor (rules & templates)
├── docs/                                  # GLOBAL: Cross-cutting project overview & shared SOPs
│   ├── README.md                          # Master index linking all tracks
│   ├── DEFINE.md                          # Overarching project definition, problem & constraints
│   ├── DESIGN.md                          # Central system design & milestone roadmap indexing all tracks
│   └── shared/                            # Universal SOPs (HOW_TO_SETUP, HANDOFF, ML_PIPELINE)
│
├── requirements/                          # GLOBAL: Shared dependency tiers
│   ├── base.txt                           # Universal core (numpy, torch, etc.)
│   ├── track1.txt                         # Track 1 specific packages (e.g. torchvision)
│   ├── track2.txt                         # Track 2 specific packages (e.g. transformers, peft)
│   └── dev.txt                            # Unified test/lint suite
│
├── tracks/ (or features/ or labs/ or src/)
│   ├── track_alpha/                       # Self-contained research or feature unit
│   │   ├── code/ (or src/)                # Track-specific models, datasets, & training scripts
│   │   ├── tests/                         # Track-specific test battery
│   │   ├── configs/                       # Track-specific hyperparameters & configs
│   │   ├── docs/                          # Track-specific specs (phases, exp, bugs)
│   │   │   ├── phases/
│   │   │   ├── exp/                       # Unified: <exp>/{README.md, plots/, results/} (runs/ gitignored)
│   │   │   └── bugs/
│   │
│   └── track_beta/                        # Independent second feature or lab track
│       ├── code/
│       ├── tests/
│       ├── configs/
│       └── docs/                          # includes docs/exp/<exp>/{README.md, plots/, results/}
│
├── pyproject.toml                         # Unified packaging discoverable across all tracks
└── tests/                                 # Global cross-cutting integration & smoke tests
```

> [!TIP]
> Both paradigms preserve the same core contract: **Constitutional `/agents` at root, script-driven training, full-state checkpoints, and verifiable tests.**

---

## 3. Global vs. Colocated Classification Matrix

| Artifact Type                              | Scope               | Canonical Placement                                                                             | Architectural Rationale                                                                                                       |
| :----------------------------------------- | :------------------ | :---------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------- |
| **Agent Constitution (`/agents`)** | **Global**    | Root`agents/` (`rules/`, `templates/`, `README.md`)                                     | Universal rules apply across all tracks. Agents land at root and require deterministic discovery. Never duplicate`/agents`. |
| **Strategic Goals & Roadmap**        | **Global**    | `docs/DEFINE.md`, `docs/DESIGN.md`, `docs/README.md`                                      | Single pane of glass indexing problem definition, architecture, active tracks, and milestones. |
| **Shared Engineering SOPs**          | **Global**    | `docs/shared/` (`HOW_TO_SETUP_AI_AGENT.md`, `HANDOFF_TEMPLATE.md`, etc.)                  | Cross-cutting operational protocols used identically by all tracks.                                                           |
| **Dependency & Build Config**        | **Global**    | `pyproject.toml`, `requirements/` (`base.txt`, `dev.txt`), `.github/workflows/ci.yml` | Unified packaging discovery, central linting, and CI pipeline execution.                                                      |
| **Cross-Track Integration Tests**    | **Global**    | Root`tests/` (`test_smoke.py`, cross-system workflows)                                      | Validates that all tracks co-exist cleanly without package or dependency collisions.                                          |
| **System Benchmark Reports**         | **Global**    | `docs/exp/<exp_name>/` (`README.md`, `plots/`, `results/`)                                   | Comparative analyses that benchmark multiple tracks against each other.                                                       |
| **Feature / Lab Source Code**        | **Colocated** | `<unit>/code/` or `src/<unit>/`                                                             | Keeps implementation isolated within its logical domain.                                                                      |
| **Feature / Lab Unit Tests**         | **Colocated** | `<unit>/tests/` or `tests/<unit>/`                                                          | Keeps tests adjacent to code; enables targeted test execution without running unrelated tracks.                               |
| **Feature / Lab Experiments**        | **Colocated** | `<unit>/docs/exp/<exp_name>/` (`README.md`, `plots/`, `results/`)                           | Self-contained report, figures, and lightweight results per unit without cluttering global folders.                           |
| **Feature / Lab Bug Post-Mortems**   | **Colocated** | `<unit>/docs/bugs/` or `docs/bugs/<unit>/`                                                  | Isolates defect history to the affected module or track.                                                                      |
| **Feature / Lab Configurations**     | **Colocated** | `<unit>/configs/` or `configs/<unit>/`                                                      | Hyperparameters and data paths remain packaged with the code that consumes them.                                              |
| **Runtime Artifacts (Runs/Weights)** | **Isolated**  | `docs/exp/<exp>/runs/` or `<unit>/docs/exp/<exp>/runs/` (or external `/data/...`)           | Strictly gitignored (`*.pt`, `*.pth`, `*.safetensors`, `*.npz`, `runs/`, `checkpoints/`, `tb_logs/`, `*.db`, `*.sqlite`).      |

---

## 4. Agent Decision Rules for Artifact Placement

When an AI agent or human engineer needs to create a new file or directory, follow this 3-step decision flow:

```mermaid
flowchart TD
    Q1{"Is it a binding rule or document template?"}
    Q1 -- Yes --> A1["Place in /agents/rules/ or /agents/templates/ (Root)"]
    Q1 -- No --> Q2{"Does it affect the entire repository / multiple tracks?"}
    Q2 -- Yes --> A2["Place in Global Root (docs/, requirements/, tests/)"]
    Q2 -- No --> Q3{"Which specific feature, lab, or research track owns it?"}
    Q3 --> A3["Colocate within that unit's folder (code, tests, docs, configs)"]
    A3 --> A4["Register / Cross-reference in docs/DESIGN.md"]
```

### The 3 Placement Principles:

1. **The Scope Test:**

   - Ask: *"If this feature or lab were deleted or extracted into its own repository tomorrow, would this artifact become irrelevant?"*
   - If **YES** -> It is **Unit-Scoped** and must be **colocated** within that feature/track.
   - If **NO** (e.g., repository roadmap, agent setup guide, base requirements) -> It is **Global**.
2. **The Colocation Principle ("Keep Together What Changes Together"):**

   - Do NOT scatter a feature's artifacts across 5 unrelated global folders if the project is organized into tracks.
   - If creating an experiment for `lab2_cifar10`, place its self-contained folder in `labs/lab2/docs/exp/<exp_name>/`, its test in `labs/lab2/tests/`, and its config in `labs/lab2/configs/`.
3. **The Global Discoverability Rule:**

   - Any colocated track, phase, or milestone MUST be indexed in the system design roadmap (`docs/DESIGN.md`) and referenced in the master documentation index (`docs/README.md`).
   - Colocated never means hidden: root documentation always links to modular documentation.

---

## 5. Runtime Output Namespacing & Sentinel Rules

1. **Clean Root Protection:**
   - Generated model weights, training checkpoints, logs, and metrics must NEVER be saved to the repository root or flat inside `src/`.
   - All runtime execution outputs MUST resolve to `docs/exp/<exp>/runs/<ts>_<run_name>/` (or unit-local `<unit>/docs/exp/<exp>/runs/` or external data storage).
2. **Version Control Protection (`.gitignore`):**
   - All runtime runs (`**/docs/exp/**/runs/`), checkpoints (`**/docs/exp/**/checkpoints/`, `*.pt`, `*.pth`, `*.safetensors`), caches (`*.npz`), `tb_logs/`, `*.db`, `*.sqlite`, and processed data must be ignored in `.gitignore`.
   - Track only `README.md`, `plots/`, and lightweight `results/` (JSON/CSV summaries).

---

## 6. Audit & Enforcement Protocol

- Before beginning non-trivial work, agents must execute the procedure in [agents/rules/CODEBASE_AUDIT.md](CODEBASE_AUDIT.md) to ensure the current tree aligns with the declared project archetype.
- Any unauthorized scattering of unit-specific files into global folders, or any intrusion of mutable project files into `/agents`, represents an actionable finding with resolution tracked in the audit report.
