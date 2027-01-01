# LOGGING_CHECKPOINT_RULES.md — Logging, Checkpointing & Resumability Rules

- **Motivation/Background**: Training must survive interruptions and every run must be reproducible. Training inside notebooks with only best-state `.pt` saves loses optimizer/scheduler/RNG state and history; notebooks also cannot be relied on to persist outputs.
- **Purpose**: Define the authoritative, **project-generic** rules for log files, checkpoints, directory layout, naming, the load/resume procedure, and automatic output persistence. They apply to every feature project in this repository. Project-specific examples live in the optional [Appendix A](#appendix-a-optional--project-specific-example).
- **Overview Pipeline**: Codified during the refactor that moved all training out of notebooks into script entry points and upgraded `src/training/train_model.py` with full-state checkpointing and `src/utils/run_logger.py` (zero-dependency logging).
- **Detailed Plan**: §1 policy (scripts vs notebooks, automatic persistence); §2 directory structure; §3 checkpoint file format; §4 naming rules; §5 resume procedure; §6 metrics storage & compression; §7 log levels & real-time monitoring; §8 acceptance checklist; Appendix A (optional) project-specific example.
- **References**: `torch.save`/`torch.load (weights_only=True)`, `src/utils/run_logger.py`, `src/training/train_model.py`, `numpy`, `gzip` (stdlib), `src/utils/checkpoint_utils.py`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2027-01-01T08:40:00+07:00

---

## Table of Contents

- [1. Script-Only Runs &amp; Automatic Persistence](#1-script-only-runs--automatic-persistence)
- [2. Directory Structure](#2-directory-structure)
- [3. Checkpoint File Format](#3-checkpoint-file-format)
- [4. Naming Rules](#4-naming-rules)
- [5. Resume Procedure](#5-resume-procedure)
- [6. Metrics Storage &amp; Compression](#6-metrics-storage--compression)
- [7. Log Levels &amp; Real-Time Monitoring](#7-log-levels--real-time-monitoring)
- [8. Acceptance Checklist](#8-acceptance-checklist)
- [Appendix A (optional) — Project-Specific Example](#appendix-a-optional--project-specific-example)

---

## 1. Script-Only Runs & Automatic Persistence

- **Notebooks never train** and never re-persist run state. Notebooks are limited
  to testing, demos, unit tests, visualization and analysis; they load artifacts
  produced by scripts.
- **Every feature project exposes script entry points** (CLI modules under
  `src/`) for all training and for any long-running experiment pipeline.
- A notebook cell may *invoke* a documented script command, but must never
  contain a training loop.
- **Every required output is persisted automatically by the feature run.**
  The run must write — without any manual/notebook re-saving step — its
  checkpoints, logs, config, per-epoch history, and any derived result it
  declares in its config (`outputs` list). Nothing is "saved later" from a
  notebook.
- If results from multiple runs must be consolidated (e.g. a combined history),
  the **script** performs the consolidation and writes the aggregate artifact.

## 2. Directory Structure

Keep lightweight run logs, configs, and per-epoch history **git-tracked in-repo** inside `docs/exp/<track>/<experiment>/logs/`, and store heavy checkpoints, TensorBoard event files, and debug media **off-repo** on `<data_mount>/<project>/`:

```text
# In-repo (git-tracked lightweight experiment record)
docs/exp/<track>/<experiment>/
├── README.md                          # Experiment report (7-field header, Pass/Fail gate, ↑/↓ metrics)
├── logs/                              # Lightweight, git-tracked run logs & telemetry (auto-rotated >20 MB)
│   ├── <run_name>_train.log           # Full timestamped training log (GPU/env, batch/epoch summaries, warnings)
│   ├── <run_name>_eval.log            # Calibration (T, τ) & blind eval log (or combined <run_name>.log)
│   ├── <run_name>_config.json         # Frozen hyperparameters, data paths, seed, git commit, outputs list
│   ├── <run_name>_history.jsonl       # Append-only per-epoch JSONL metrics (crash-safe)
│   └── registry.json                  # Optional: run_name -> latest off-repo run/checkpoint path
├── plots/
│   ├── diagrams/                      # Interactive HTML-only Archify diagrams (overview_pipeline.html, data_pipeline.html)
│   └── benchmarks/                    # Visually verified PNG comparison & diagnostic charts
└── results/
    ├── <exp>_metrics.json             # Final consolidated metrics & Pass/Fail gate (script-written)
    ├── <exp>_scores.npz               # (gitignored) raw video/frame score arrays
    └── README.md                      # Optional index: consolidated artifacts (5W1H)

# Off-repo heavy storage (configured data mount — NEVER committed to git)
<data_mount>/<project>/
├── exp_checkpoints/<experiment>/
│   ├── <run_name>_best.pt             # Best tracked-metric full-state checkpoint
│   └── <run_name>_last.pt             # Every-epoch full-state checkpoint (resume source)
└── exp_runs/<experiment>/<YYYYmmdd_HHMMSS>_<run_name>/
    ├── tensorboard/                   # Optional TensorBoard event files (--tb)
    └── debug_media/                   # Optional debug videos / intermediate dumps
```

- Every artifact is written automatically by the script entry point itself;
  `docs/exp/<track>/<experiment>/logs/` stays lightweight and git-tracked while
  heavy binaries stay strictly off-repo under `<data_mount>/<project>/`.
- `results/` holds **consolidated cross-run outputs that scripts produce** (e.g.
  final metrics JSON, CSV tables, and gitignored NPZ score arrays). Notebooks
  may *read* them for analysis; they never *write* logs, histories, or
  checkpoints back into `logs/`, `results/`, or `<data_mount>/`.

## 3. Checkpoint File Format

Every checkpoint is a single `torch.save` dict, loaded with **`weights_only=True`** (safe against pickle RCE):

| Key                                                   | Content                                                                               |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `model_state_dict`                                  | full model parameters (required)                                                      |
| `optimizer_state_dict`                              | optimizer state — moments + step counters (required for resume)                      |
| `scheduler_state_dict`                              | scheduler state (if a scheduler is used)                                              |
| `epoch`                                             | last completed epoch                                                                  |
| `global_step`                                       | total optimizer steps so far                                                          |
| `best_val_loss` / `best_val_acc` / `best_epoch` | best tracked metrics                                                                  |
| `history`                                           | per-epoch metric lists (e.g.`{train_losses, val_losses, train_accs, val_accs}`)     |
| `config`                                            | hyperparameters, seed, transforms, 5W1H description,`outputs` list                  |
| `rng`                                               | serialized seeds + torch (CPU/GPU)/numpy/python RNG states (hex strings — JSON-safe) |
| `timestamp`                                         | ISO-8601 save time                                                                    |
| `commit`                                            | git commit the run was started from (best-effort)                                     |

Rationale: model+optimizer+scheduler+RNG+history together guarantee an **exact** resume, not just a weight reload.

## 4. Naming Rules

- Off-repo run directories: `<data_mount>/<project>/exp_runs/<experiment>/<YYYYmmdd_HHMMSS>_<run_name>/` (timestamp prefix keeps runs sortable).
- Checkpoints (off-repo): `<data_mount>/<project>/exp_checkpoints/<experiment>/<run_name>_best.pt` (best tracked metric) and `<run_name>_last.pt` (every epoch, resume source).
- Log files (in-repo, git-tracked): `<run_name>_train.log` and `<run_name>_eval.log` (or combined `<run_name>.log`) inside `docs/exp/<track>/<experiment>/logs/`; rotated archives `<run_name>_train.<n>.log.gz`.
- Config & history (in-repo, git-tracked): `<run_name>_config.json` and `<run_name>_history.jsonl` inside `docs/exp/<track>/<experiment>/logs/`.
- Optional registry (in-repo): `docs/exp/<track>/<experiment>/logs/registry.json` mapping `<run_name>` to the latest off-repo run/checkpoint path.
- `<run_name>` must be filesystem-safe: `[A-Za-z0-9_-]` (other chars → `_`).
- Consolidated artifacts in `results/`: lowercase `snake_case`, verb-first (e.g. `<exp>_metrics.json`, `<exp>_scores.npz`).

## 5. Resume Procedure

To continue an interrupted run **exactly** where it stopped:

1. Re-run the same feature command with its `--resume` flag.
2. The loader finds the latest run dir for the requested run and loads `<run_name>_last.pt`.
3. Restored in order: model weights → optimizer state → scheduler state → RNG states → history → best metrics; training continues at `epoch + 1` with `global_step` preserved.
4. Manual resume: pass the run directory or checkpoint path as `resume_from=` to `train_model(...)`; the procedure is identical.
5. Do **not** resume from `_best.pt` — it only reflects the best-epoch snapshot (model weights + optimizer at that epoch), which is still resumable but loses the latest epoch's progress; prefer `_last.pt`.

**Early stopping and resume:**
- Every checkpoint records `early_stop_triggered`. If the last checkpoint was saved
  on an early-stopped run, `--resume` **halts** (the run is complete) instead of
  silently continuing past the early-stop point — it will not retrain epochs after
  the stop.
- To **continue from the best epoch** (rewind) with a fresh early-stopping budget,
  use `--force-resume` (or `resume_from_best=True`): it loads `<run_name>_best.pt`,
  resets the early-stopping counter, and resumes at `best_epoch + 1`.

Interruption safety: `_last.pt` is written **after every epoch**, so at most one epoch of work is lost.

## 6. Metrics Storage & Compression

- **Automatic persistence is mandatory**: at the end of a successful (or
  interrupted-but-checkpointed) run, `docs/exp/<track>/<experiment>/logs/` must
  already contain the frozen config, the JSONL history, and the train/eval log
  file(s), while `<data_mount>/<project>/exp_checkpoints/<experiment>/` holds
  both `_best.pt` and `_last.pt` — produced by the run itself, with no notebook step.
- Per-epoch metrics append as one JSON line to `docs/exp/<track>/<experiment>/logs/<run_name>_history.jsonl` (append-only, cheap, crash-safe).
- Large derived arrays (probability matrices, raw video/frame score caches) are written automatically by the run as **compressed NPZ** (`np.savez_compressed`) — gitignored under `docs/exp/<track>/<experiment>/results/<exp>_scores.npz` or stored off-repo under `<data_mount>/<project>/exp_runs/<experiment>/`.
- Log files auto-rotate: when a `.log` exceeds **20 MB** it is gzip-archived (`<run_name>_train.<n>.log.gz`, keep 3 archives) and truncated so `logs/` stays safe to commit in Git.
- Rule of thumb: one JSON/JSONL file per *logical unit* (run history, config, consolidated results); never one file per epoch.
- Old consolidated artifacts under `results/` may be gzip-archived (`.json.gz`) when > 10 MB; keep the `results/README.md` index current.

## 7. Log Levels & Real-Time Monitoring

- Every run writes to: console (live progress line: epoch, batch, loss, acc, lr, ETA) and git-tracked `docs/exp/<track>/<experiment>/logs/` (`_train.log`, `_eval.log`, `_config.json`, `_history.jsonl`).
- Real-time monitoring options:
  - **Lightweight (always on, zero dependencies)**: `RunLogger.progress()` single-line updates + `epoch_summary()` per epoch.
  - **TensorBoard (optional)**: an opt-in `--tb` flag enables `SummaryWriter` per run off-repo under `<data_mount>/<project>/exp_runs/<experiment>/<YYYYmmdd_HHMMSS>_<run_name>/tensorboard/`; view with `tensorboard --logdir <data_mount>/<project>/exp_runs/<experiment>`.
- Log lines are timestamped `[HH:MM:SS] [LEVEL] message`; levels: `INFO`, `TRAIN` (epoch summaries), `WARN`, `ERROR`.

## 8. Acceptance Checklist

- [ ] Training/experiment launched from a script; notebook contains no training loop.
- [ ] Every run produced off-repo `<run>_best.pt` + `<run>_last.pt` (under `<data_mount>/<project>/exp_checkpoints/<experiment>/`) plus in-repo logs/config/history (under `docs/exp/<track>/<experiment>/logs/`) **automatically**.
- [ ] The run's config declares its `outputs`; every declared output was persisted by the run itself.
- [ ] `--resume` restores and continues (verified by re-running after interruption).
- [ ] Checkpoint loads with `weights_only=True`.
- [ ] Heavy artifacts (`*.pt`, `*.pth`, `*.safetensors`, `*.npz`, `tensorboard/`, `debug_media/`) are never committed to Git.
- [ ] Consolidated outputs are indexed in `results/README.md` with 5W1H context and `↑`/`↓` metric directionality.
- [ ] Optional registry updated: `docs/exp/<track>/<experiment>/logs/registry.json` points at the latest off-repo run/checkpoint path.

---

## Appendix A (optional) — Project-Specific Example

> This appendix is a worked example for THIS project only. Fill in your own
> script entry points, data mount path, run names, and result directories. Do
> not copy feature names from other projects into the core rules.

- **Off-repo data mount (`<data_mount>/<project>/`)**: e.g., `/data/<project>/exp_checkpoints/<experiment>/` and `/data/<project>/exp_runs/<experiment>/`.
- **Deliverable training script**: `python -m src.training.<feature>_train`
  (`--epochs`, `--seed`, `--resume`, `--force-resume`, `--tb`, `--smoke`).
- **Experiment scripts**: `python -m src.experiments.<experiment>_train` (if any).
- **Run names**: `<Model>-<variant>` (e.g. `<ModelA>-baseline`, `<ModelA>-finetune`).
- **In-repo logs (git-tracked)**: `docs/exp/<track>/<experiment>/logs/` (`_train.log`, `_eval.log`, `_config.json`, `_history.jsonl`, optional `registry.json`).
- **Consolidated outputs (script-written)**: `docs/exp/<track>/<experiment>/results/` — `<exp>_metrics.json`, CSV tables (`.npz`/`.pt` stay gitignored); index them in `docs/exp/<track>/<experiment>/results/README.md` with 5W1H.
- **Notebooks** (`notebooks/<analysis>.ipynb`) load these artifacts for
  analysis only.
