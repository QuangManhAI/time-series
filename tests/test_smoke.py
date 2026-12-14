"""Smoke tests: verify the project skeleton imports, Medallion data layout, multi-track labs, and governance isolation."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

LAB_TRACKS = (
    "labs/lab1_ts_foundations",
    "labs/lab2_ts_exploration",
    "labs/lab3_ml_forecasting",
    "labs/lab4_multivariate_forecasting",
)

ASSIGNMENT_PDFS = (
    "docs/assignments/Lab1_Chapter1_Overview.pdf",
    "docs/assignments/Lab2_Chapter2_Exploration.pdf",
    "docs/assignments/Lab3_ML_Models.pdf",
    "docs/assignments/Lab4_Multivariate_Forecasting.pdf",
)


def test_src_packages_importable():
    import labs  # noqa: F401
    import labs.lab1_ts_foundations  # noqa: F401
    import labs.lab2_ts_exploration  # noqa: F401
    import labs.lab3_ml_forecasting  # noqa: F401
    import labs.lab4_multivariate_forecasting  # noqa: F401
    import src  # noqa: F401
    import src.utils  # noqa: F401


def test_core_directories_exist():
    for rel in (
        "agents/rules",
        "agents/templates",
        "data/bronze",
        "data/silver",
        "data/gold",
        "docs/assignments",
        "docs/AI-Human-logs",
        "docs/references",
        "docs/shared",
        "labs",
        "requirements",
        "src/utils",
        "tests",
    ):
        assert (PROJECT_ROOT / rel).is_dir(), f"missing directory: {rel}"

    removed_archetype_a_dirs = (
        "notebooks",
        "experiments",
        "configs",
        "data/raw",
        "data/processed",
        "data/external",
        "docs/phases",
        "docs/progress",
        "docs/experiments",
        "docs/bugs",
        "src/data",
        "src/models",
        "src/training",
        "src/eval",
        "src/experiments",
    )
    for rel in removed_archetype_a_dirs:
        assert not (PROJECT_ROOT / rel).exists(), f"stale Archetype A directory must not exist: {rel}"


def test_multi_track_labs_layout():
    for lab in LAB_TRACKS:
        lab_dir = PROJECT_ROOT / lab
        assert (lab_dir / "README.md").is_file(), f"missing lab README: {lab}"
        for sub in (
            "src",
            "tests",
            "configs",
            "notebooks",
            "docs/phases",
            "docs/progress",
            "docs/experiments",
            "docs/bugs",
            "experiments/example/runs",
            "experiments/example/results",
            "experiments/example/plots",
            "experiments/example/checkpoints",
        ):
            assert (lab_dir / sub).is_dir(), f"missing lab dir: {lab}/{sub}"


def test_constitutional_agents_isolation():
    """Assert agents/ strictly contains rules, templates, and README.md with no mutable project files."""
    agents_dir = PROJECT_ROOT / "agents"
    assert (agents_dir / "README.md").is_file()
    assert (agents_dir / "rules").is_dir()
    assert (agents_dir / "templates").is_dir()

    # Forbidden mutable directories inside agents/
    forbidden_dirs = ("phases", "progress", "experiments", "bugs", "references")
    for d in forbidden_dirs:
        assert not (agents_dir / d).exists(), f"mutable directory '{d}' must not exist in agents/"

    # Forbidden mutable root docs inside agents/
    forbidden_files = (
        "DEFINE.md",
        "DESIGN.md",
        "PURPOSE.md",
        "OVERVIEW.md",
        "HOW_TO_SETUP_AI_AGENT.md",
        "ML_PIPELINE_REFERENCE_v3.md",
    )
    for f in forbidden_files:
        assert not (agents_dir / f).exists(), f"mutable file '{f}' must be under docs/, not agents/"


def test_documentation_and_assignments_exist():
    required_files = [
        "agents/README.md",
        "data/README.md",
        "data/bronze/.gitkeep",
        "data/silver/.gitkeep",
        "data/gold/.gitkeep",
        "docs/README.md",
        "docs/DEFINE.md",
        "docs/DESIGN.md",
        "docs/shared/HOW_TO_SETUP_AI_AGENT.md",
        "docs/shared/HANDOFF_TEMPLATE.md",
        "docs/AI-Human-logs/README.md",
        "agents/templates/CREATE_FOLDER_STRUCTURE_TEMPLATE.md",
        "agents/templates/AI_USAGE_LOG_TEMPLATE.md",
        "agents/rules/LOGGING_CHECKPOINT_RULES.md",
        "agents/rules/RESULTS_REPORTING.md",
        "agents/rules/CODEBASE_AUDIT.md",
        "agents/rules/NAMING_CONVENTION.md",
        "agents/rules/MD_CONVENTION.md",
        "agents/rules/PYTORCH_FRAMEWORK_RULES.md",
        "agents/templates/SMOKE_TEST_CHECKLIST.md",
        "agents/templates/PROJECT_ROADMAP_TEMPLATE.md",
        "agents/templates/PHASE_DOC_TEMPLATE.md",
        "agents/templates/PROGRESS_STATUS_TEMPLATE.md",
        "agents/templates/EXPERIMENT_TEMPLATE.md",
        "agents/templates/BUG_TEMPLATE.md",
        "agents/templates/REFERENCE_TEMPLATE.md",
        "requirements/base.txt",
        "requirements/dev.txt",
        "requirements.txt",
        "pyproject.toml",
    ]
    required_files.extend(ASSIGNMENT_PDFS)

    for rel in required_files:
        assert (PROJECT_ROOT / rel).is_file(), f"missing file: {rel}"
