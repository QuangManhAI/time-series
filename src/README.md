# src — Shared Repository Utilities (Multi-Track Core)

- **Motivation/Background**: In the Archetype B Multi-Track layout, each lab (`labs/lab*/`) owns its own self-contained source code, configs, tests, docs, notebooks, and experiments. Root `src/` exists solely for cross-lab shared utilities with zero lab-specific coupling.
- **Purpose**: Document the role of root `src/` (`src/utils/`) and enforce strict separation from lab-specific implementations.
- **Overview Pipeline**: Shared helpers (`src/utils/`) → imported cleanly by `labs/lab*/src/` without cross-lab dependencies.
- **Detailed Plan**: §1 Shared Packages; §2 Engineering Rules.
- **References**: `agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md`, `agents/rules/LOGGING_CHECKPOINT_RULES.md`, `docs/DESIGN.md`, `data/README.md`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2026-12-14T21:55:00+07:00

---

## 1. Shared Packages

| Package | Responsibility | Notes |
|---|---|---|
| [src/utils](utils/README.md) | Deterministic seeding, run logger, forecast metrics (`MAE`, `RMSE`, `MAPE`, `SMAPE`, `MASE`), Medallion path helpers | Zero lab-specific logic |

---

## 2. Rules

- **No Lab Logic in Root `src/`:** All lab-specific preprocessing, EDA, ML, and DL forecasting scripts live in `labs/lab*/src/`.
- **Training happens only in scripts** — notebooks under `labs/lab*/notebooks/` only load artifacts and analyze.
- Every script must pass a smoke test before a real run ([agents/templates/SMOKE_TEST_CHECKLIST.md](../agents/templates/SMOKE_TEST_CHECKLIST.md)).
- Checkpoint/logging format follows [agents/rules/LOGGING_CHECKPOINT_RULES.md](../agents/rules/LOGGING_CHECKPOINT_RULES.md).
