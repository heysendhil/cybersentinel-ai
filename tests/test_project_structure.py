"""Structural test for P1-T01: verifies the expected repository layout only."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_DIRS = [
    "backend/app/api",
    "backend/app/agents",
    "backend/app/approvals",
    "backend/app/core",
    "backend/app/db",
    "backend/app/detection",
    "backend/app/models",
    "backend/app/rag",
    "backend/app/schemas",
    "backend/app/services",
    "backend/app/threat_intel",
    "backend/tests",
    "frontend",
    "data/logs",
    "data/threat_intel",
    "data/knowledge_base",
    "docs",
    "tests",
    "scripts",
]

REQUIRED_FILES = [
    "backend/app/main.py",
    ".env.example",
    ".gitignore",
    "README.md",
    "docker-compose.yml",
    "understanding.md",
    "plan.md",
    "test.md",
    "docs/adr/0000-adr-template.md",
    "docs/adr/0001-backend-module-boundaries.md",
    "docs/conventions.md",
]

PYTHON_PACKAGES = [
    "backend/app",
    "backend/app/api",
    "backend/app/agents",
    "backend/app/approvals",
    "backend/app/core",
    "backend/app/db",
    "backend/app/detection",
    "backend/app/models",
    "backend/app/rag",
    "backend/app/schemas",
    "backend/app/services",
    "backend/app/threat_intel",
]

SECRET_KEY_MARKERS = ("PASSWORD", "SECRET", "KEY", "TOKEN")
ALLOWED_SECRET_PLACEHOLDERS = {"", "CHANGE_ME"}


def test_required_directories_exist():
    missing = [d for d in REQUIRED_DIRS if not (ROOT / d).is_dir()]
    assert not missing, f"Missing directories: {missing}"


def test_required_files_exist():
    missing = [f for f in REQUIRED_FILES if not (ROOT / f).is_file()]
    assert not missing, f"Missing files: {missing}"


def test_python_packages_have_init():
    missing = [p for p in PYTHON_PACKAGES if not (ROOT / p / "__init__.py").is_file()]
    assert not missing, f"Missing __init__.py in: {missing}"


def test_gitignore_covers_key_patterns():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    for pattern in [".env", "node_modules/", ".next/", "__pycache__/", ".venv/", ".pytest_cache/", ".coverage"]:
        assert pattern in lines, f".gitignore missing {pattern}"
    assert "!.env.example" in lines
    assert ".env.example" not in lines


def test_env_example_has_placeholders_only():
    for raw in (ROOT / ".env.example").read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        assert key, f"Malformed line: {raw}"
        if any(marker in key for marker in SECRET_KEY_MARKERS):
            assert value in ALLOWED_SECRET_PLACEHOLDERS, f"{key} must be a placeholder"


def test_readme_states_current_phase():
    # Phase 1 completed at P1-T12; the exact wording has evolved since P1-T01 (originally
    # "Implementation is currently at Phase 1 — Project Foundation."), but the README must always
    # name the current phase and say plainly whether it is complete or still in progress.
    text = (ROOT / "README.md").read_text()
    assert "Phase 1" in text
    assert "complete" in text.lower() or "in progress" in text.lower() or "currently at" in text.lower()


def test_adr_template_has_required_sections():
    # plan.md P1-T01 acceptance criterion: "ADR template exists".
    text = (ROOT / "docs/adr/0000-adr-template.md").read_text()
    for section in ("Status", "Date", "## Context", "## Decision", "## Alternatives considered", "## Consequences"):
        assert section in text, f"ADR template missing {section!r}"


def test_placeholder_modules_contain_no_logic():
    for pkg in PYTHON_PACKAGES:
        content = (ROOT / pkg / "__init__.py").read_text().strip()
        assert content == "", f"{pkg}/__init__.py should be empty"
    # main.py stays a thin entry point: no functions or classes (updated in P1-T03).
    main = (ROOT / "backend/app/main.py").read_text()
    for token in ("def ", "class "):
        assert token not in main, f"main.py must not contain {token!r}"
    assert len(main.splitlines()) <= 10, "main.py must stay a thin entry point"
