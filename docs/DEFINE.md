# Project Definition (`DEFINE.md`) — Pre-Code Gate 1

| Field | Value |
| :--- | :--- |
| **Document Type** | Project Definition & Requirements Contract |
| **Status** | Active Template |
| **Owner** | Project Lead / Human Practitioner |
| **Scope** | Global Repository Scope |
| **Created** | 2026-09-06T21:05:00+07:00 |
| **Last Updated** | 2026-12-09T16:00:00+07:00 |
| **Reference** | [docs/README.md](README.md), [docs/DESIGN.md](DESIGN.md), [docs/shared/HOW_TO_SETUP_AI_AGENT.md](shared/HOW_TO_SETUP_AI_AGENT.md) |

---

> [!IMPORTANT]
> **Understand Before Coding (No Vibe Coding):** **No implementation code may be written until `docs/DEFINE.md` and [docs/DESIGN.md](DESIGN.md) are completed and approved.** Always build and verify a working **MVP** (Minimum Viable Product) before polishing or optimizing.

---

## 1. Project Name & Summary

- **Project Name:** `[PROJECT_NAME]`
- **Domain / Track:** `[e.g., Reinforcement Learning / Deep Learning / Backend API / Data Pipeline / CLI Tool]`
- **One-Line Summary:** `[Describe what this project does in one clear sentence.]`

---

## 2. Problem Statement & Original Brief

- **Problem Statement:** `[What real problem exists, what gap/pain point is being solved, or what hypothesis is being tested?]`
- **Why It Matters:** `[Why solve this now? Who benefits and what baseline exists today?]`

### Original Brief (Verbatim)

```text
[Paste the original assignment, RFC, client brief, or problem prompt verbatim here.]
```

---

## 3. Target Users & Stakeholders

- **Primary Users:** `[Who runs or interacts with the system (e.g., clinicians, students, developers, automated jobs)?]`
- **Audience / Evaluators:** `[Graders, instructors, engineering team, end-users]`
- **Required Deliverables:** `[Working MVP CLI/app, benchmark report, test suite, README, AI usage logs]`

---

## 4. Input / Output Specification

| Direction | Name | Format / Schema | Source / Destination | Example |
| :--- | :--- | :--- | :--- | :--- |
| **Input** | `[e.g., Raw dataset / User query / Env state]` | `[e.g., CSV, JSON, tensor, CLI args]` | `[e.g., data/raw/, stdin, HTTP request]` | `[e.g., --episode-len 200]` |
| **Output** | `[e.g., Predictions / Action policy / Report]` | `[e.g., JSON, PNG, exit code, API response]` | `[e.g., experiments/<exp>/results/, stdout]` | `[e.g., mean_reward=195.4]` |

---

## 5. Core Features (MVP First)

### MVP Scope (Build & Verify First)
1. `[Feature 1 — minimal end-to-end input → process → verifiable output]`
2. `[Feature 2 — automated smoke/unit tests & basic logging]`

### Post-MVP / Stretch Improvements (Only After MVP Passes)
1. `[Feature A — optimization, ablation, UI polish, or extra baselines]`
2. `[Feature B — extended deployment or visualization]`

---

## 6. Technical Constraints

- **Hardware & Compute:** `[e.g., CPU-only vs. RTX 4060 8GB VRAM, training time cap, RAM ceiling]`
- **Platform & Runtime:** `[OS (Windows/Linux), Python version (>=3.11), key frameworks]`
- **Latency / Memory Budgets:** `[e.g., inference < 20 ms/step, offline reproducible CI]`
- **Data / Privacy / Licensing Constraints:** `[e.g., raw data immutable in data/raw/, no external network calls in CI]`

---

## 7. Evaluation Criteria & Success Metrics

Every success criterion must be measurable and paired with how it is verified (see [agents/rules/RESULTS_REPORTING.md](../agents/rules/RESULTS_REPORTING.md) for 5W1H reporting):

| Metric / Criterion | Target Threshold | Baseline | Verification Method / Command |
| :--- | :--- | :--- | :--- |
| `[Primary metric, e.g., Eval Return / F1 / Pass Rate]` | `[e.g., >= 90%]` | `[e.g., 72%]` | `[e.g., pytest / python -m src.eval...]` |
| `[Efficiency / Latency / Test coverage]` | `[e.g., < 20 ms, all tests green]` | `[e.g., N/A]` | `[e.g., pytest tests/ -q]` |

---

## 8. Explicit Non-Goals (Out of Scope)

- `[Explicitly list features, platforms, datasets, or optimizations that will NOT be built in this scope.]`

---

## 9. Locked Objective

```text
[Write a concise 1–3 sentence objective locking the target users, MVP scope, measurable evaluation criteria, and hard constraints.]
```

---

## 10. Downstream References

- System Design Specification: [docs/DESIGN.md](DESIGN.md)
- Master Documentation Index: [docs/README.md](README.md)
- Agent Workflow & Setup SOP: [docs/shared/HOW_TO_SETUP_AI_AGENT.md](shared/HOW_TO_SETUP_AI_AGENT.md)
