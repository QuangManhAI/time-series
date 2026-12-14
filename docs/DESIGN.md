# System Design & Architecture (`DESIGN.md`) — Pre-Code Gate 2

| Field | Value |
| :--- | :--- |
| **Document Type** | System Design, Architecture & Milestone Roadmap |
| **Status** | Active Template |
| **Owner** | Project Lead / AI Agent |
| **Scope** | Global Repository Scope |
| **Created** | 2026-09-06T21:05:00+07:00 |
| **Last Updated** | 2026-12-09T16:00:00+07:00 |
| **Reference** | [docs/DEFINE.md](DEFINE.md), [docs/README.md](README.md), [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](../agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md) |

---

> [!IMPORTANT]
> Complete [docs/DEFINE.md](DEFINE.md) and this document **before writing implementation code**. Keep the first milestone strictly scoped to a verifiable **MVP**.

---

## 1. System Architecture

Replace or refine this overview diagram to match your project (software service, ML/DL pipeline, RL loop, or CLI tool):

```mermaid
flowchart LR
    IN["Input / Data / Environment"] --> PREP["Ingestion / Preprocessing"]
    PREP --> CORE["Core Logic / Model / Agent"]
    CORE --> EVAL["Evaluation / Verification"]
    EVAL --> OUT["Outputs / Artifacts / Reports"]
```

- **Execution Model:** `[Describe how the system runs — CLI scripts, training/eval loop, service/API, event pipeline, etc.]`
- **State & Persistence:** `[Describe checkpoints, logs, configs, databases, or output files.]`

---

## 2. Modules & Responsibilities

| Module / Package | Path | Responsibility | Owner |
| :--- | :--- | :--- | :--- |
| Data / Input Layer | `src/data/` | Loading, validation, transforms, splits | `[Owner]` |
| Core / Model Layer | `src/models/` | Domain logic, architectures, policies | `[Owner]` |
| Execution / Training | `src/training/` | Script entry points, checkpoints, loops | `[Owner]` |
| Evaluation | `src/eval/` | Metrics, benchmarks, verification scripts | `[Owner]` |
| Experiments / Runners | `src/experiments/` | Ablations, sweeps, end-to-end runners | `[Owner]` |
| Shared Utilities | `src/utils/` | Logging, config loading, shared helpers | `[Owner]` |

*(Adapt module names if your project is non-ML — e.g. `src/core/`, `src/api/`, `src/cli/`.)*

---

## 3. Folder Structure

- **Chosen Archetype:** `[Single-Track / Monolithic | Multi-Track / Feature-Modular]` — see [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](../agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md).
- **Project-Specific Deviations:** `[Note any added/removed folders; keep /agents immutable and per-experiment artifacts isolated under experiments/<experiment>/ (mirroring experiments/example/).]`

---

## 4. Data Flow

1. **Input Ingestion:** `[Where raw input/data enters, validation rules, read-only guarantees.]`
2. **Transformation / State Update:** `[How inputs become internal representations, features, or states.]`
3. **Core Processing / Inference / Training:** `[How core modules compute actions, predictions, or outputs.]`
4. **Persistence & Reporting:** `[Where artifacts, logs, checkpoints, and results/ are written automatically.]`

---

## 5. Interfaces / APIs

Define exact module contracts, CLI commands, and schemas before implementing them:

| Interface / Entry Point | Signature / Command | Input Contract | Output Contract |
| :--- | :--- | :--- | :--- |
| `[e.g., MVP Runner CLI]` | `python -m src.<module> --config configs/config.yaml` | `[YAML path, seed, mode]` | `[Exit code 0, metrics JSON in experiments/<exp>/results/]` |
| `[e.g., Core Function]` | `run_step(state: dict, config: dict) -> dict` | `[Validated state dict]` | `[Result dict + status]` |

---

## 6. Milestones & Phase Roadmap (MVP First)

Each phase specification lives in `docs/phases/` ([PHASE_DOC_TEMPLATE.md](../agents/templates/PHASE_DOC_TEMPLATE.md)), with live status tracked in `docs/progress/` ([PROGRESS_STATUS_TEMPLATE.md](../agents/templates/PROGRESS_STATUS_TEMPLATE.md)).

| Milestone / Phase | Spec Doc | Progress Tracker | Target Deliverable | MVP? | Status |
| :--- | :--- | :--- | :--- | :---: | :--- |
| Phase 1: `[Foundation / Data / IO]` | [01_PHASE.md](phases/01_PHASE.md) | [01_STATUS.md](progress/01_STATUS.md) | `[Working input pipeline + smoke test]` | Yes | Not Started |
| Phase 2: `[MVP Core Loop]` | [02_PHASE.md](phases/02_PHASE.md) | [02_STATUS.md](progress/02_STATUS.md) | `[End-to-end minimal working MVP]` | Yes | Not Started |
| Phase 3: `[Evaluation & Baselines]` | [03_PHASE.md](phases/03_PHASE.md) | [03_STATUS.md](progress/03_STATUS.md) | `[Measured baseline + automated tests]` | No | Not Started |
| Phase 4: `[Polish & Extensions]` | [04_PHASE.md](phases/04_PHASE.md) | [04_STATUS.md](progress/04_STATUS.md) | `[Ablations, optimization, final report]` | No | Not Started |

---

## 7. Technical Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation / Fallback Plan |
| :--- | :---: | :---: | :--- |
| `[e.g., Data/schema mismatch or leakage]` | Medium | High | `[Enforce schema validation + deterministic split tests early]` |
| `[e.g., Hardware VRAM / runtime bottleneck]` | Medium | Medium | `[Verify MVP on tiny subset/CPU smoke run before full scale]` |
| `[e.g., External dependency / API instability]` | Low | High | `[Pin dependencies in requirements/ and keep local mock tests]` |
