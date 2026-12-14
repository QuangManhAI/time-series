# How to Set Up & Collaborate with an AI Agent (SOP)

- **Motivation/Background**: AI coding agents deliver reliable engineering leverage only when initialized with clear upfront specifications (avoiding "vibe coding"), small scoped prompts, MVP-first execution, immutable rules, and structured debugging.
- **Purpose**: Provide a step-by-step Standard Operating Procedure (SOP) for setting up, prompting, debugging, and logging AI-assisted work in any project built from `Project_template`.
- **Overview Pipeline**: Rules Setup → Define (`docs/DEFINE.md`) → Design (`docs/DESIGN.md`) → MVP First → Iterative Prompt & Debug Loop → Audit & AI Usage Logging.
- **Detailed Plan**: §1 Setup & Spec Gate (Steps 1–7); §2 AI Execution & Prompting Workflow (Steps 8–10); §3 Debugging & AI Usage Accountability.
- **References**: `docs/DEFINE.md`, `docs/DESIGN.md`, `agents/rules/AGENT_AI.md`, `agents/templates/BUG_TEMPLATE.md`, `agents/templates/AI_USAGE_LOG_TEMPLATE.md`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2026-12-09T16:00:00+07:00

---

## Step 1: Initialize Default Rules for the AI Agent

Ensure `agents/rules/` contains the immutable constitutional rules:
- `AGENT_AI.md` (pre-code spec gate, MVP-first, 6-stage lifecycle, AI debug protocol)
- `CODEBASE_AUDIT.md` (pre-task audit gate)
- `MD_CONVENTION.md` (Markdown timestamps & links)
- `LOGGING_CHECKPOINT_RULES.md` (script-only runs & full-state checkpoints)
- `PYTORCH_FRAMEWORK_RULES.md` (if using PyTorch: device/seed/VRAM standards)
- `RESULTS_REPORTING.md` (5W1H empirical reporting)

---

## Step 2: Define the Project in `docs/DEFINE.md` (Gate 1)

Fill out **Project Name**, **Problem Statement**, **Target Users**, **Input/Output**, **Core Features (MVP vs. post-MVP)**, **Technical Constraints**, and **Evaluation Criteria**.

---

## Step 3: Clarifying Interview via AI Agent

Conduct a short (3–5 question) clarifying interview before generating design or code:
1. **Problem & Users:** What problem is being solved and who is the target user?
2. **Inputs / Outputs & MVP Scope:** What minimal end-to-end input → output proves the MVP works?
3. **Evaluation Criteria:** Exact quantifiable metrics or test pass criteria.
4. **Constraints & Non-Goals:** Compute/hardware limits and what is explicitly out of scope.

Lock the agreed answers into `docs/DEFINE.md`.

---

## Step 4: Write the System Design in `docs/DESIGN.md` (Gate 2)

Document **System Architecture**, **Modules**, **Folder Structure**, **Data Flow**, **Interfaces / APIs**, **Milestones** (MVP first), and **Technical Risks** in `docs/DESIGN.md` (and detailed milestones in `docs/PROJECT_ROADMAP.md` if needed).

> **Rule:** **No implementation code before `docs/DEFINE.md` and `docs/DESIGN.md` are completed and approved.**

---

## Step 5: Draft Pipeline Phase Specifications

Create phase technical contracts under `docs/phases/<PHASE>.md` using `agents/templates/PHASE_DOC_TEMPLATE.md`, starting with the MVP milestone.

---

## Step 6: Verify and Maintain Folder Structure

Ensure planned module paths align with [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](../../agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md) and keep per-experiment outputs under `experiments/<experiment>/`.

---

## Step 7: Maintain the Root `README.md`

Keep `README.md` updated with: Project Overview, Problem Statement, Main Features, System Architecture, Folder Structure, Installation / Run / Test commands, and — once the MVP runs — **Example Input/Output**, **Results**, **Limitations**, and **Future Improvements**.

---

## Step 8: Execute Work via the AI Work Loop (MVP First)

Build a working **MVP** end-to-end before polishing. Run every task through the macro lifecycle (`AUDIT → PLAN → IMPLEMENT → VERIFY → COMMIT → MERGE`) and the micro iteration loop:

```text
Describe ──► Generate ──► Review ──► Run ──► Test ──► Refactor ──► Commit
```

### Good Prompt Formula
Every prompt to the AI agent should follow:

```text
Good Prompt = Context + Small Scope + Evaluation Criteria
```

- **Context:** Relevant spec (`DEFINE.md` / `DESIGN.md`), exact file paths, constraints.
- **Small Scope:** One module, function, bug, or test file per turn (never "build the whole app").
- **Evaluation Criteria:** Exact test command, schema, or metric proving the change works.

---

## Step 9: Debug Using Structured Context & AI Usage Logs

### Debug Prompt (6 Required Intake Fields)
When reporting a failure to an AI agent (or filing `docs/bugs/BUG_<NN>_<NAME>.md` via `agents/templates/BUG_TEMPLATE.md`), always provide:
1. **Expected behavior**
2. **Actual behavior**
3. **Environment** (OS, Python/runtime, hardware/GPU)
4. **Error message** (exact command + traceback)
5. **Relevant code** (paths + line numbers)
6. **Recent changes**

Instruct the AI to follow: **`Analyze the cause → Rank hypotheses → Method to identify/verify → Make minimal fix/changes`**.

### Per-Contributor AI Usage Log
Each team member must maintain `docs/AI-Human-logs/<Name>.md` from `agents/templates/AI_USAGE_LOG_TEMPLATE.md`, recording:
- Tools used, main purpose, student contribution, important AI-generated components, prompt purpose, student modifications, and validation methods.

---

## Step 10: Update Progress & Audit BEFORE Marking a Phase Complete

1. Log progress, blockers, and next actions in `docs/progress/<PHASE>_STATUS.md` with ISO 8601 timestamps.
2. Execute `agents/templates/CODEBASE_AUDIT_TEMPLATE.md` before marking any phase `[STATUS: COMPLETED]`.
