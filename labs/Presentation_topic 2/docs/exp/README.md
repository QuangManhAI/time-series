# Presentation_topic 2 — Unified Experiment Hub (`docs/exp/`)

- **Motivation/Background**: Colocates every experiment report, plot, and lightweight result inside a single self-contained folder under `labs/Presentation_topic 2/docs/exp/<exp_name>/`.
- **Purpose**: Provide a single index of all experiments in `Presentation_topic 2`.
- **Overview Pipeline**: Script (`labs/Presentation_topic 2/src/`) → local run state (`runs/`, `checkpoints/`, gitignored) → committed summary (`README.md`, `plots/`, `results/`).
- **Detailed Plan**: Copy `example/` or [agents/templates/EXPERIMENT_TEMPLATE.md](../../../../agents/templates/EXPERIMENT_TEMPLATE.md) for each new experiment.
- **References**: [Lab README](../../README.md), [agents/templates/EXPERIMENT_TEMPLATE.md](../../../../agents/templates/EXPERIMENT_TEMPLATE.md).
- **Created**: 2026-12-30T10:00:00+07:00
- **Last Updated**: 2026-12-30T10:00:00+07:00

---

## Experiment Index

| Experiment | Summary | Status |
| :--- | :--- | :--- |
| [sales_daily/](sales_daily/) | Lab experiment outputs (plots & lightweight results) | Active |
| [example/](example/README.md) | Reference folder skeleton for unified experiment tracking | Template |
