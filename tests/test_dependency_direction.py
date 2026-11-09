"""Dependency-direction check for plan.md P1-T01 (rules: docs/adr/0001-backend-module-boundaries.md).

Every import between top-level packages of backend/app must be listed in ALLOWED_IMPORTS below. The
table is the single, enforced copy of the rules; the ADR and docs/CONVENTIONS.md explain them. A new
top-level package fails this check until it is added here, so boundaries are decided, not drifted into.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "backend" / "app"
FRONTEND_SRC = ROOT / "frontend" / "src"

FOUNDATION = {"core", "schemas", "db", "models"}

# importer package -> packages it may import (importing from itself is always allowed).
ALLOWED_IMPORTS: dict[str, set[str]] = {
    # Foundation: shared infrastructure, imports nothing above it.
    "core": {"schemas"},
    "schemas": {"core"},
    "db": {"core"},
    "models": {"core", "db"},
    # Domain modules (NFR-01). Deterministic modules never import AI modules (Architecture Principle 1,
    # plan.md rule 2); detection may use the threat-intel provider interface (P4-T04 depends on P8-T01).
    "detection": FOUNDATION | {"threat_intel"},
    "threat_intel": FOUNDATION,
    "rag": FOUNDATION,
    "approvals": FOUNDATION,
    "agents": FOUNDATION | {"detection", "threat_intel", "rag"},
    # Application layer: use cases, then the HTTP surface on top of them.
    "services": FOUNDATION | {"detection", "threat_intel", "rag", "approvals", "agents"},
    "api": {"core", "schemas", "db", "services"},
}

# Per-file rules, checked instead of the file's package rule. The composition root (main.py and the
# application factory) assembles the application, so it may import the HTTP layer; nothing else may.
FILE_RULES: dict[str, set[str]] = {
    "__init__.py": set(),  # the app package marker stays empty
    "main.py": {"core"},
    "core/factory.py": {"core", "schemas", "api"},
}

# The pairs the architecture most depends on, asserted explicitly so a careless edit to the table above
# can't silently allow them.
FORBIDDEN_PAIRS = [
    ("detection", "agents"),  # plan.md P1-T01: detection must not import agent code
    ("detection", "rag"),
    ("approvals", "agents"),  # human governance: approval logic never depends on AI output handling
    ("approvals", "rag"),
    ("agents", "approvals"),  # agents propose; they cannot approve or execute
]


def imported_app_packages(path: Path, app_root: Path) -> set[str]:
    """Top-level app packages imported by one module, including relative imports resolved to absolute."""
    tree = ast.parse(path.read_text(), filename=str(path))
    package_parts = list(path.relative_to(app_root).parent.parts)  # same for a module and an __init__.py
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative: resolve against this module's package inside app
                base = package_parts[: len(package_parts) - (node.level - 1)] if node.level > 1 else package_parts
                target = [*base, *(node.module.split(".") if node.module else [])]
                if target:
                    found.add(target[0])
                else:  # `from .. import x` at the app root: x is the package
                    found.update(alias.name for alias in node.names)
                continue
            if node.module == "app":
                names = [f"app.{alias.name}" for alias in node.names]
            else:
                names = [node.module or ""]
        else:
            continue
        for name in names:
            parts = name.split(".")
            if parts[0] == "app" and len(parts) > 1:
                found.add(parts[1])
    return found


def violations(app_root: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted(app_root.rglob("*.py")):
        relative = path.relative_to(app_root).as_posix()
        if relative in FILE_RULES:
            importer, allowed = relative, FILE_RULES[relative]
        else:
            importer = relative.split("/")[0]
            if importer not in ALLOWED_IMPORTS:
                problems.append(f"{relative}: package {importer!r} has no dependency rule in ALLOWED_IMPORTS")
                continue
            allowed = ALLOWED_IMPORTS[importer]
        own_package = relative.split("/")[0]
        for imported in sorted(imported_app_packages(path, app_root) - allowed - {own_package}):
            problems.append(f"{relative}: {importer!r} must not import app.{imported}")
    return problems


def test_backend_imports_follow_the_dependency_rules():
    problems = violations(APP)
    assert not problems, "Dependency-direction violations:\n" + "\n".join(problems)


def test_every_backend_package_has_a_rule():
    packages = {p.name for p in APP.iterdir() if p.is_dir() and (p / "__init__.py").is_file()}
    assert packages == set(ALLOWED_IMPORTS), "ALLOWED_IMPORTS must list exactly the top-level app packages"


def test_architecturally_critical_imports_stay_forbidden():
    for importer, imported in FORBIDDEN_PAIRS:
        assert imported not in ALLOWED_IMPORTS[importer], f"{importer} must never be allowed to import {imported}"
    for importer, allowed in ALLOWED_IMPORTS.items():
        assert "api" not in allowed, f"{importer} must not import the HTTP layer"
        if importer in FOUNDATION | {"detection", "threat_intel", "rag", "approvals", "agents"}:
            assert "services" not in allowed, f"{importer} must not import the application layer"


def test_check_detects_violations(tmp_path):
    # Prove the checker actually catches each import style, so a passing run means something.
    app = tmp_path / "app"
    for package in ALLOWED_IMPORTS:
        (app / package).mkdir(parents=True)
        (app / package / "__init__.py").write_text("")
    (app / "detection" / "absolute.py").write_text("from app.agents.investigation import run\n")
    (app / "detection" / "plain.py").write_text("import app.agents\n")
    (app / "detection" / "package_from.py").write_text("from app import agents\n")
    (app / "detection" / "relative.py").write_text("from ..agents import workflow\n")
    (app / "detection" / "fine.py").write_text("from app.threat_intel import provider\nfrom . import rules\n")
    (app / "unlisted").mkdir()
    (app / "unlisted" / "__init__.py").write_text("")

    problems = violations(app)
    for module in ("absolute.py", "plain.py", "package_from.py", "relative.py"):
        assert any(f"detection/{module}: 'detection' must not import app.agents" in p for p in problems), module
    assert not any("fine.py" in p for p in problems)
    assert any("'unlisted' has no dependency rule" in p for p in problems)


def test_frontend_calls_the_backend_only_through_the_api_client():
    # plan.md P1-T04 boundary, documented alongside the backend rules: one typed client makes all calls.
    offenders = [
        path.relative_to(ROOT).as_posix()
        for path in FRONTEND_SRC.rglob("*.ts*")
        if not path.name.endswith((".test.ts", ".test.tsx"))
        and path.relative_to(FRONTEND_SRC).as_posix() != "lib/api/client.ts"
        and "fetch(" in path.read_text()
    ]
    assert not offenders, f"Backend calls must go through frontend/src/lib/api/client.ts: {offenders}"
