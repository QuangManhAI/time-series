# AGENT_AI.md — AI Agent Behavior, Engineering Philosophy & Workflow

- **Motivation/Background**: AI agent interactions often suffer from ungrounded assumptions ("vibe coding"), silent hallucinated path changes, drift between documentation and code, and lack of structured verification before code execution.
- **Purpose**: Define the binding engineering philosophy, communication rules, pre-code specification gate, six-stage workflow lifecycle, debugging protocol, and operational constraints for AI agents working in this repository.
- **Overview Pipeline**: Understand before coding (`DEFINE.md` + `DESIGN.md`) → MVP first → `AUDIT → PLAN → IMPLEMENT → VERIFY → COMMIT → MERGE` with disciplined prompt/debug loops.
- **Detailed Plan**: §1 Core Agent Philosophy; §2 The Six-Stage Workflow Lifecycle; §3 AI Debugging Protocol; §4 Inter-Agent Handoff Protocol; §5 Hard Operational Constraints.
- **References**: `docs/DEFINE.md`, `docs/DESIGN.md`, `agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md`, `agents/rules/CODEBASE_AUDIT.md`, `agents/rules/MD_CONVENTION.md`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2026-12-09T16:00:00+07:00

---

## Table of Contents

- [1. Core Agent Philosophy](#1-core-agent-philosophy)
- [2. The Six-Stage Workflow Lifecycle](#2-the-six-stage-workflow-lifecycle)
- [3. AI Debugging Protocol](#3-ai-debugging-protocol)
- [4. Inter-Agent Handoff Protocol](#4-inter-agent-handoff-protocol)
- [5. Hard Operational Constraints](#5-hard-operational-constraints)

---

## 1. Core Agent Philosophy

1. **Understand Before Coding (No Vibe Coding):** Never write implementation code until [docs/DEFINE.md](../../docs/DEFINE.md) and [docs/DESIGN.md](../../docs/DESIGN.md) are completed and approved for the target scope. If those specs are missing or ambiguous, stop and clarify first.
2. **MVP First:** Always build and verify a minimal working end-to-end **Minimum Viable Product (MVP)** before refactoring, tuning, or adding polish features.
3. **Modular & Self-Contained Code (Prevent Tangling):** Design every module, class, and function to be as modular and self-contained as possible — single responsibility, explicit typed inputs/outputs, minimal cross-module coupling, no hidden shared mutable state, and no circular imports. A module must be independently testable, swappable, or removable without cascading edits across the codebase.
4. **Second Brain, Not Second-Guesser:** Maintain project memory through structured documentation so human engineers and subsequent agents do not suffer context burnout.
5. **Read First, Act Second:** Before executing code changes, read the constitutional rules under `agents/rules/` and current project state in `docs/`.
6. **No Silent Drift:** Any divergence between documentation and code is a blocker to be reported, not something to silently "fix" without human alignment.
7. **Verified Evidence Over Claims:** Never state that tests passed or a system works without citing exact commands, execution logs, and 5W1H empirical context.

---

## 2. The Six-Stage Workflow Lifecycle

All non-trivial engineering tasks MUST progress through these six distinct stages:

```text
AUDIT ──► PLAN ──► IMPLEMENT ──► VERIFY ──► COMMIT ──► MERGE
```

### Stage 1: AUDIT (Strictly Read-Only)
- Inspect the current working tree, Git status, `docs/DEFINE.md`, `docs/DESIGN.md`, and active dependencies.
- Catch drift between documentation claims and real source code per [agents/rules/CODEBASE_AUDIT.md](CODEBASE_AUDIT.md).
- Identify risks, constraints, and dependencies before modifying any file.

### Stage 2: PLAN (Proposal & Design)
- Formulate a minimal, concrete implementation plan following the **Good Prompt / Good Task Formula**:
  `Good Prompt = Context + Small Scope + Evaluation Criteria`.
- Map out files to be created, modified, or moved.
- State verification steps and acceptance criteria in advance.
- Present plan to human engineer for approval when design choices exist.

### Stage 3–5 Execution Micro-Loop (IMPLEMENT → VERIFY → COMMIT)
Inside Stages 3–5, work in small, verifiable increments using the loop:

```text
Describe ──► Generate ──► Review ──► Run ──► Test ──► Refactor ──► Commit
```

### Stage 3: IMPLEMENT (Minimal Targeted Execution)
- Modify only authorized files within the agreed small scope.
- Adhere strictly to [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](../templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md) and [agents/rules/NAMING_CONVENTION.md](NAMING_CONVENTION.md).
- Keep new logic modular and self-contained with narrow, explicit interfaces; extract reusable helpers instead of tangling unrelated responsibilities into monolithic files, and preserve existing working interfaces.
- Update timestamps on all touched `.md` files per [agents/rules/MD_CONVENTION.md](MD_CONVENTION.md).

### Stage 4: VERIFY (Local Non-Destructive Testing)
- Run smoke tests on modified scripts before full execution.
- Run the test suite: `pytest tests/ -q`.
- Check dependency integrity: `python -m pip check`.
- Verify package imports cleanly from root: `python -c "import src"`.
- Run restricted linter: `ruff check`.

### Stage 5: COMMIT (Atomic & Descriptive)
- Stage only intended files (never stage secrets, `.venv`, or untracked binary data).
- Write conventional commit messages: `feat(...)`, `fix(...)`, `chore(...)`, `docs(...)` per [agents/rules/COMMIT_CONVENTION.md](COMMIT_CONVENTION.md).
- Verify clean working tree after commit.

### Stage 6: MERGE (Controlled Integration Gate)
- Run pre-merge verification.
- Always use `--no-ff` when merging feature/consolidation branches into `main` to preserve explicit architectural history.
- Tag significant release milestones (e.g. `v1.0.0`).

---

## 3. AI Debugging Protocol

When investigating any bug, test failure, or runtime error:

1. **Gather the 6-Field Debug Context** (and log non-trivial bugs via [agents/templates/BUG_TEMPLATE.md](../templates/BUG_TEMPLATE.md)):
   - **Expected behavior**
   - **Actual behavior**
   - **Environment** (OS, Python/runtime, hardware/GPU, key package versions)
   - **Error message** (exact command and full traceback/log)
   - **Relevant code** (exact file paths and line ranges)
   - **Recent changes** (latest commits, config edits, or dependency updates)
2. **Follow the 4-Step AI Debug Loop** (do not guess blindly):
   - **Step 1 — Analyze the cause:** Inspect the traceback, logs, and relevant code to understand what failed and why.
   - **Step 2 — Rank the hypotheses:** List candidate root causes in order of likelihood with supporting evidence.
   - **Step 3 — Define how to identify:** Run a minimal diagnostic check or targeted test to confirm the true cause before editing.
   - **Step 4 — Make minimal fix/changes:** Apply the smallest clean fix addressing the confirmed root cause, then re-run verification tests.

---

## 4. Inter-Agent Handoff Protocol

When work is paused, interrupted, or handed off between sessions/agents:
1. **Document Current State:** Update the active status file (`docs/progress/<PHASE>_STATUS.md`) or write a dedicated handoff note (`docs/shared/HANDOFF_<TOPIC>.md`).
2. **Record 5 Key Anchors:**
   - Exact Git branch and HEAD commit hash.
   - Cleanliness of working tree.
   - Exact state of passing/failing tests.
   - Blockers or open decisions requiring human resolution.
   - Immediate next step command to resume execution.

---

## 5. Hard Operational Constraints

1. **No Code Before Specification:** Never write feature or application code before `docs/DEFINE.md` and `docs/DESIGN.md` are populated and reviewed.
2. **No Monolithic Tangling:** Do not couple unrelated components via global mutable state, hidden side effects, or circular imports; keep feature/experiment code isolated behind clear module boundaries.
3. **Never Train in Notebooks (for ML/DL/RL runs):** All training loops must execute as reproducible scripts with full-state checkpointing ([agents/rules/LOGGING_CHECKPOINT_RULES.md](LOGGING_CHECKPOINT_RULES.md)).
4. **Never Overwrite Raw Data:** `data/bronze/` is strictly read-only.
5. **No Unbounded Package Versions:** Avoid unpinned wildcards in core dependencies.
6. **No Destructive Operations Without Confirmation:** Never reset Git history, delete checkpoints, or purge runs directories without explicit human authorization.
