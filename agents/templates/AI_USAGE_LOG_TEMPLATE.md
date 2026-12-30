# AI Usage Log — `<CONTRIBUTOR_NAME>`

- **Motivation/Background**: Transparent documentation of AI collaboration ensures academic/engineering integrity, traceability of design decisions, and clear accountability for every contributor.
- **Purpose**: Record the AI tools, prompt goals, AI-generated components, human modifications, and validation methods for a single contributor.
- **Overview Pipeline**: Copy this file into `docs/AI-Human-logs/<CONTRIBUTOR_NAME>.md` and update it at each milestone or before submission.
- **Detailed Plan**: §1 Contributor Summary; §2 AI Usage & Contribution Matrix; §3 Detailed Component Notes.
- **References**: `docs/AI-Human-logs/README.md`, `agents/rules/AGENT_AI.md`, `agents/rules/MD_CONVENTION.md`.
- **Created**: YYYY-MM-DDTHH:MM:SS±HH:MM
- **Last Updated**: 2026-12-17T19:45:00+07:00

---

## 1. Contributor Summary

- **Contributor / Student Name:** `<Full Name / Git Handle>`
- **Assigned Scope / Modules:** `<e.g., docs/DEFINE.md, src/data/, tests/>`
- **Tools Used:** `<e.g., Antigravity CLI, Claude / Gemini / GPT, GitHub Copilot, VS Code>`
- **Main Purpose of AI Usage:** `<e.g., boilerplate scaffolding, debugging tracebacks, writing unit tests, doc review>`
- **Student Contribution:** `<What you designed, decided, implemented, debugged, and owned yourself>`

---

## 2. AI Usage & Contribution Record

Fill out one row (or duplicate the structured block below) for each significant task/component:

| # | Tools Used | Main Purpose | Student Contribution | Important AI-Generated Component | Prompt Purpose | Prompt Excerpt / Key Instructions | Student Modification | Validation Method |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `<Tool / Model>` | `<Task goal>` | `<Design, logic, decisions>` | [`<file path>`](...) | `<Context + scope + criteria asked>` | `<Key constraints / prompt excerpt>` | `<What you fixed/rewrote/refactored>` | `<pytest / script output / manual check>` |

---

## 3. Detailed Component Notes (Optional for Major Modules)

### Component 1: `<Component / File Name>`
- **Tools Used:** `<Tool + Model>`
- **Main Purpose:** `<Why AI was invoked here>`
- **Student Contribution:** `<Specs written in DEFINE/DESIGN, architectural choices, edge cases identified>`
- **Important AI-Generated Components:** [`src/...`](...)
- **Prompt Purpose:** `<What the prompt specified (Context + Small Scope + Eval Criteria)>`
- **Prompt Excerpt / Key Instructions:** `<Exact key instruction or constraints provided>`
- **Student Modifications:** `<Bugs fixed, unnecessary abstractions removed, edge cases added>`
- **Validation Methods:** `<Exact test commands run and verified results>`
