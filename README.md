# [PROJECT_NAME]

- **Motivation/Background**: Built from **Project_template** — a modular, spec-first, reproducible project template supporting software, data, ML/DL, reinforcement learning, and research projects with disciplined AI-assisted engineering.
- **Purpose**: Serve as the central project overview, problem statement, architecture map, installation/test manual, empirical results showcase, and roadmap.
- **Overview Pipeline**: Define (`docs/DEFINE.md`) → Design (`docs/DESIGN.md`) → MVP First → Iterative Build (`Describe → Generate → Review → Run → Test → Refactor → Commit`) → Verified Evaluation & Reporting.
- **Detailed Plan**: §1 Overview & Problem Statement; §2 Main Features; §3 System Architecture; §4 Folder Structure; §5 Installation, Run & Test; §6 Example Input / Output; §7 Results; §8 Limitations; §9 Future Improvements; §10 Governance & AI Usage Logs.
- **References**: `docs/DEFINE.md`, `docs/DESIGN.md`, `agents/rules/`, `docs/AI-Human-logs/`, `pyproject.toml`.
- **Created**: 2026-07-25T00:00:00+07:00
- **Last Updated**: 2026-12-09T16:00:00+07:00

---

## 1. Project Overview & Problem Statement

- **Project Summary:** `[1–2 sentence summary of what this project does and who uses it — aligned with docs/DEFINE.md.]`
- **Problem Statement:** `[Describe the problem being solved, why current solutions fall short, and the measurable success criteria.]`
- **Target Users:** `[Primary users, graders, or downstream systems.]`

---

## 2. Main Features

- **Spec-First Workflow (No Vibe Coding):** Pre-code specification contract via [docs/DEFINE.md](docs/DEFINE.md) and [docs/DESIGN.md](docs/DESIGN.md) before writing implementation code.
- **MVP-First Execution:** Prioritize a verified end-to-end Minimal Viable Product before tuning, ablations, or UI polish.
- **Modular Package Architecture:** Decoupled source packages (`src/`), isolated per-experiment outputs (`experiments/<experiment>/`), and automated tests (`tests/`).
- **Reproducible Runs & Checkpointing:** Script-driven runs with full-state checkpointing and logs per [agents/rules/LOGGING_CHECKPOINT_RULES.md](agents/rules/LOGGING_CHECKPOINT_RULES.md) (notebooks remain analysis/demo only).
- **5W1H Empirical Context & AI Accountability:** Verified metric reporting ([agents/rules/RESULTS_REPORTING.md](agents/rules/RESULTS_REPORTING.md)) and per-contributor AI usage tracking ([docs/AI-Human-logs/](docs/AI-Human-logs/README.md)).

---

## 3. System Architecture

Update this diagram to reflect your system in [docs/DESIGN.md](docs/DESIGN.md):

```mermaid
flowchart LR
    subgraph DATA["Data / Input Layer (src/data)"]
        A1["ingest / transforms"] --> A2["dataloader / validation"]
    end

    subgraph MODEL["Core / Model Layer (src/models)"]
        B1["core logic / model / agent"]
    end

    subgraph TRAIN["Execution / Training Layer (src/training) — scripts only"]
        C1["CLI entry point"]
        C2["loop + full-state checkpoints + resume"]
        C3["run_logger (logs + JSONL)"]
    end

    subgraph EVAL["Evaluation Layer (src/eval)"]
        D1["evaluate / verify"]
    end

    subgraph EXP["Experiment Layer (src/experiments)"]
        E1["experiment runners + analysis"]
    end

    subgraph OUT["Artifacts (experiments/<experiment>/)"]
        F1["<experiment>/runs/<ts>_<run>/ checkpoints + logs + metrics"]
        F2["<experiment>/results/ (JSON, NPZ) + plots/"]
    end

    subgraph NB["Analysis (notebooks/) — demos & viz only"]
        G1["<analysis>.ipynb"]
    end

    A2 --> B1 --> C1 --> C2 --> C3
    C1 -->|"best/last checkpoints"| F1
    C2 -->|"history JSONL + config"| F1
    E1 -->|"loads checkpoints"| F1
    E1 -->|"artifacts"| F2
    D1 -->|"test metrics"| F2
    NB -->|"reads artifacts"| F1
    NB -->|"reads artifacts"| F2
    NB -->|"references"| GOV["agents/ (constitutional rules)"]
```

---

## 4. Folder Structure

The template supports **Single-Track** (default layout below) and **Multi-Track / Feature-Modular** layouts — see [agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md](agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md):

```text
[PROJECT_NAME]/
├── agents/                    # Constitutional AI Governance (immutable rules & templates)
│   ├── README.md              # Governance navigation guide
│   ├── rules/                 # Binding standards (AGENT_AI, CODEBASE_AUDIT, MD, etc.)
│   └── templates/             # Reusable skeletons (AI_USAGE_LOG, BUG, EXP, PHASE, etc.)
│
├── docs/                      # Evolving Project Specs, Design & Memory
│   ├── README.md              # Master research & docs index
│   ├── DEFINE.md              # Pre-code Gate 1: problem, users, I/O, constraints, eval criteria
│   ├── DESIGN.md              # Pre-code Gate 2: architecture, modules, data flow, APIs, risks
│   ├── shared/                # Universal SOPs (HOW_TO_SETUP_AI_AGENT, HANDOFF_TEMPLATE)
│   ├── phases/                # Milestone & phase specifications
│   ├── progress/              # Live phase status tracking (*_STATUS.md)
│   ├── experiments/           # Experiment hypotheses and comparative writeups
│   ├── bugs/                  # Debug intake & root-cause reports (BUG_*.md)
│   ├── AI-Human-logs/         # Per-contributor AI usage & modification accountability logs
│   └── references/            # Reusable technical guides (Git, Optuna, ML pipeline, etc.)
│
├── configs/                   # Configuration files (YAML)
│   └── config.yaml.example    # Configuration skeleton
│
├── data/                      # Dataset / input assets (ignored in git)
│   ├── raw/                   # Immutable raw inputs (never written by scripts)
│   └── processed/             # Cleaned splits and extracted features
│
├── src/                       # Maintained Python packages (adapt layers to your domain)
│   ├── data/                  # Loading, transforms, validation
│   ├── models/                # Core logic, neural nets, or domain models
│   ├── training/              # Script-only training / execution entry points
│   ├── eval/                  # Evaluation metrics & benchmark tables
│   ├── experiments/           # Experiment & ablation runners
│   └── utils/                 # Logging, checkpoints, telemetry
│
├── notebooks/                 # Exploratory analysis & demo notebooks (NEVER train)
│
├── experiments/               # Per-experiment runtime outputs (example/ shows the layout)
│   └── <experiment>/          # e.g. example/ (runs/, results/, plots/, checkpoints/)
│       ├── runs/<ts>_<run>/   # checkpoints/ logs/ metrics/ tensorboard/
│       └── results/           # Consolidated metrics & export plots
│
├── requirements/              # Multi-tier dependency specs (base.txt, dev.txt)
├── requirements.txt           # Unified dependency proxy (-r requirements/dev.txt)
├── pyproject.toml             # Build system & package discovery config
└── tests/                     # Unit and integration test suite
```

---

## 5. Installation, Run & Test

### Installation
```bash
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\activate      # Windows (use: source .venv/bin/activate on Linux/macOS)

# 2. Install dependencies and package in editable mode
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# Optional: NVIDIA GPU Workstations (CUDA wheels)
# pip install torch torchvision --index-url https://download.pytorch.org/whl/cu130
```

### Run (MVP / Main Entry Point)
```bash
# Replace with your project's actual entry point from docs/DESIGN.md
python -m src.<module> --config configs/config.yaml
```

### Test & Lint Verification
```bash
pytest tests/ -v -m "not gpu"
ruff check src tests
python -c "import src; print('Package import verified!')"
```

---

## 6. Example Input / Output

Provide a concrete minimal example showing what goes in and what comes out:

- **Example Input:**
  ```text
  [e.g., command, config snippet, sample JSON/CSV row, or environment state]
  ```
- **Example Output:**
  ```text
  [e.g., predicted label/action, generated JSON artifact, exit summary, or figure path]
  ```

---

## 7. Results

Summarize verified results with **5W1H context** ([agents/rules/RESULTS_REPORTING.md](agents/rules/RESULTS_REPORTING.md)) — never report bare numbers without split, seed, checkpoint/version, and command:

| Variant / Milestone | Primary Metric | Secondary Metric | Notes / Artifact Path |
| :--- | :---: | :---: | :--- |
| Baseline / MVP | `[TBD]` | `[TBD]` | `experiments/<experiment>/results/...` |
| Final / Proposed | `[TBD]` | `[TBD]` | `experiments/<experiment>/results/...` |

---

## 8. Limitations

- `[Known edge cases, dataset/environment assumptions, hardware constraints, or scope excluded in docs/DEFINE.md.]`

---

## 9. Future Improvements

- `[Post-MVP enhancements, scalability upgrades, extra baselines, or deployment work.]`

---

## 10. Governance & AI Usage Logs

- **AI Workflow Rules:** [agents/rules/AGENT_AI.md](agents/rules/AGENT_AI.md) (`AUDIT → PLAN → IMPLEMENT → VERIFY → COMMIT → MERGE`, plus `Describe → Generate → Review → Run → Test → Refactor → Commit`).
- **Agent Setup & Prompting SOP:** [docs/shared/HOW_TO_SETUP_AI_AGENT.md](docs/shared/HOW_TO_SETUP_AI_AGENT.md).
- **Per-Contributor AI Usage Logs:** Document tools used, prompts, AI outputs, human edits, and validation methods in [docs/AI-Human-logs/](docs/AI-Human-logs/README.md).
