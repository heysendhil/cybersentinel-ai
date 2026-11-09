"""Environment test for P1-T02: verifies the Python baseline and Phase 1 dependencies only."""

import importlib
import importlib.util
import sys

PHASE_1_MODULES = ["fastapi", "uvicorn", "pydantic", "pydantic_settings", "pytest", "httpx"]

PHASE_1_PACKAGES = [
    "app",
    "app.api",
    "app.agents",
    "app.core",
    "app.db",
    "app.detection",
    "app.models",
    "app.rag",
    "app.schemas",
    "app.services",
    "app.main",
]

# Dependencies that must NOT be present until their planned phases.
DEFERRED_MODULES = ["langgraph", "langchain", "chromadb", "pgvector", "sklearn"]


def test_python_baseline_is_3_11():
    assert sys.version_info[:2] == (3, 11)


def test_phase_1_dependencies_importable():
    for name in PHASE_1_MODULES:
        importlib.import_module(name)


def test_backend_packages_importable():
    for name in PHASE_1_PACKAGES:
        importlib.import_module(name)


def test_deferred_dependencies_not_installed():
    for name in DEFERRED_MODULES:
        assert importlib.util.find_spec(name) is None, f"{name} is not approved for Phase 1 yet"
