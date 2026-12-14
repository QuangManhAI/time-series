# <TITLE> — Bug Report Template

- **Motivation/Background**: Runtime failures, environment incompatibilities, and logic bugs must be documented with complete intake context, ranked root-cause analysis, minimal fixes, and verification evidence.
- **Purpose**: Provide a structured template aligning human debug prompts and the 4-step AI Debugging Protocol (`Analyze cause → Rank hypotheses → Identify → Minimal fix`).
- **Overview Pipeline**: Copy this skeleton into `docs/bugs/BUG_<NN>_<SHORT_NAME>.md` when diagnosing any non-trivial issue.
- **Detailed Plan**: §1 Debug Intake Context; §2 Root Cause Analysis (4-Step Protocol); §3 Solution & Minimal Changes; §4 Verification Evidence; §5 Related Links.
- **References**: `agents/rules/AGENT_AI.md`, `agents/rules/MD_CONVENTION.md`.
- **Created**: YYYY-MM-DDTHH:MM:SS±HH:MM
- **Last Updated**: 2026-12-09T16:00:00+07:00

---

## Metadata

- **Bug ID**: `BUG-<NN>`
- **Title**: `<Short bug title, e.g. "DataLoader BrokenPipeError on Windows">`
- **Status**: `[Open | In Progress | Resolved | Won't Fix]`
- **Severity**: `[Low | Medium | High | Critical]`
- **Category**: `[Environment | Data | Architecture | Training | Evaluation | API | CI/CD]`
- **Target Component**: [`src/...`](...)

---

## 1. Debug Intake (6-Field Debug Prompt Context)

- **Expected Behavior:** `<What should happen when running the command or test?>`
- **Actual Behavior:** `<What actually happened instead?>`
- **Environment:** `<OS, Python/runtime version, GPU/CPU, relevant library versions>`
- **Relevant Code:** [`src/...#L1-L20`](...)
- **Recent Changes:** `<Recent commit hash, config edits, dependency updates, or data changes>`

### Error Message / Traceback

```text
<paste exact command and full error message / traceback here>
```

---

## 2. Root Cause Analysis (4-Step AI Debug Protocol)

1. **Analyze the Cause:** `<Summary of failing code path, state, or invariant violation citing exact files/lines.>`
2. **Ranked Hypotheses:**
   - **Hypothesis 1 (Highest Likelihood):** `<Cause + why evidence points here>`
   - **Hypothesis 2:** `<Alternative cause + why less likely>`
   - **Hypothesis 3:** `<Edge/environment cause>`
3. **Method to Identify / Verify:** `<Minimal diagnostic command, log check, or failing unit test that distinguishes the hypotheses.>`
   - **Diagnostic Result:** `<Observed output confirming Hypothesis N>`
4. **Minimal Fix Plan:** `<Smallest targeted change needed to resolve the confirmed root cause without side effects.>`

---

## 3. Solution & Minimal Changes

- Modified [`src/...`](...) to handle `<confirmed root cause>`.
- Added/updated regression test in [`tests/...`](...).

---

## 4. Verification Evidence

```bash
pytest tests/test_<module>.py -v
```

**Output:**
```text
<paste passing test log here>
```

---

## 5. Related Links

- Bug Directory Index: [`docs/bugs/README.md`](README.md)
- Related Modules: [`src/...`](...)
