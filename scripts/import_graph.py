"""Audit the Python import graph of any directory and fail on circular imports.

Reads source only and never runs it. Every import counts, including ones inside
functions, TYPE_CHECKING blocks and try/except fallbacks, because moving an import
into a function hides a cycle without removing it. importlib.import_module and
__import__ count when the module name is a plain string.

  python scripts/import_graph.py                 # this repository's scripts/
  python scripts/import_graph.py PATH [PATH ...] # any other repository or folder

Exit codes:
  0 - No circular imports
  1 - At least one circular import
  2 - A path is missing, holds no Python, or has a file that cannot be parsed
"""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import sys
from typing import Any, Iterator
import warnings

DEFAULT_ROOT = Path(__file__).resolve().parent
SKIP_DIRS = frozenset({"__pycache__", "node_modules", "site-packages", "venv"})
# Listing every cycle can grow exponentially in a tangled graph. Past this many search
# steps the list is marked as partial. The pass or fail result never depends on it.
MAX_SEARCH_STEPS = 200_000

Graph = dict[str, set[str]]


def _python_files(root: Path) -> list[Path]:
    found = []

    def stop(exc: OSError) -> None:
        raise exc  # An unreadable folder must not look like a clean one.

    for folder, dirs, files in os.walk(root, onerror=stop):
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not d.startswith(".") and not (Path(folder) / d / "pyvenv.cfg").exists()
        )
        found += [Path(folder) / name for name in sorted(files) if name.endswith(".py")]
    return found


def _module_file(base: Path, parts: list[str], known: set[Path]) -> Path | None:
    target = base.joinpath(*parts)
    for candidate in (target.with_name(target.name + ".py"), target / "__init__.py"):
        if candidate in known:
            return candidate
    return None


def _absolute(parts: list[str], importer: Path, root: Path, known: set[Path]) -> Path | None:
    """Resolve like Python would from the importer's folder, any parent up to root, or root's parent."""
    if not parts or parts[0] in sys.builtin_module_names:
        return None
    base = importer.parent
    while True:
        # A package folder is not on sys.path, so its logging.py does not replace the real logging.
        shadowed = parts[0] in sys.stdlib_module_names and (base / "__init__.py") in known
        found = None if shadowed else _module_file(base, parts, known)
        # `import requests` inside requests.py means the installed package.
        if found and not (found == importer and len(parts) == 1):
            return found
        if base == root.parent or base == base.parent:
            return None
        base = base.parent


def _targets(node: ast.AST, importer: Path, root: Path, known: set[Path]) -> Iterator[Path]:
    """Yield each scanned file that one import statement or literal import call loads."""
    if isinstance(node, ast.Import):
        found = [_absolute(alias.name.split("."), importer, root, known) for alias in node.names]
    elif isinstance(node, ast.ImportFrom):
        parts = node.module.split(".") if node.module else []
        base = importer.parent
        for _ in range(node.level - 1):
            base = base.parent

        def resolve(names: list[str]) -> Path | None:
            if node.level:
                return _module_file(base, names, known) if names else (
                    base / "__init__.py" if base / "__init__.py" in known else None)
            return _absolute(names, importer, root, known)

        # `from package import name` loads package/name.py when it exists, else a name in package.
        found = [resolve([*parts, alias.name]) or resolve(parts) for alias in node.names]
    elif isinstance(node, ast.Call) and node.args:
        func, name = node.func, node.args[0]
        called = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
        if called not in ("import_module", "__import__") or not (
                isinstance(name, ast.Constant) and isinstance(name.value, str) and name.value[:1] not in ("", ".")):
            return
        found = [_absolute(name.value.split("."), importer, root, known)]
    else:
        return
    yield from (path for path in found if path)


def _peel(graph: Graph) -> tuple[list[list[str]], Graph]:
    """Remove modules whose imports are all removed, layer by layer. A remainder means a cycle."""
    left = {name: set(deps) for name, deps in graph.items()}
    layers = []
    while ready := sorted(name for name, deps in left.items() if not deps):
        layers.append(ready)
        for name in ready:
            del left[name]
        for deps in left.values():
            deps.difference_update(ready)
    return layers, left


def _cycles(graph: Graph) -> tuple[list[list[str]], bool]:
    """List each distinct cycle once, starting at its first name. Also say if the list is complete."""
    found: list[list[str]] = []
    steps = 0
    for start in sorted(graph):
        # Only follow modules that lead back to start. Earlier names already had their turn.
        importers: Graph = {}
        for name, deps in graph.items():
            for dep in deps:
                if name >= start and dep >= start:
                    importers.setdefault(dep, set()).add(name)
        useful, queue = {start}, [start]
        while queue:
            for name in importers.get(queue.pop(), set()) - useful:
                useful.add(name)
                queue.append(name)
        stack = [[start]]
        while stack:
            steps += 1
            if steps > MAX_SEARCH_STEPS:
                return sorted(found, key=lambda c: (len(c), c)), False
            path = stack.pop()
            for dep in graph[path[-1]] & useful:
                if dep == start:
                    found.append([*path, start])
                elif dep not in path:
                    stack.append([*path, dep])
    return sorted(found, key=lambda c: (len(c), c)), True


def audit_imports(root: Path | str = DEFAULT_ROOT) -> dict[str, Any]:
    """Report the import layers and every circular import under root."""
    root = Path(root).resolve()
    errors: list[str] = []
    try:
        files = _python_files(root)
    except OSError as exc:
        files = []
        errors.append(f"cannot read {root}: {exc}")
    if not files and not errors:
        errors.append(f"no Python files under {root}")

    known = set(files)
    names = {path: path.relative_to(root).as_posix() for path in files}
    graph: Graph = {name: set() for name in names.values()}
    lines: dict[tuple[str, str], list[int]] = {}
    for path in files:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # Style warnings in audited files are not ours to report.
                tree = ast.parse(path.read_bytes(), filename=str(path))
        except (OSError, SyntaxError, ValueError, RecursionError) as exc:
            errors.append(f"cannot parse {names[path]}: {exc}")
            continue
        for node in ast.walk(tree):
            for target in _targets(node, path, root, known):
                graph[names[path]].add(names[target])
                lines.setdefault((names[path], names[target]), []).append(node.lineno)

    layers, tangled = _peel(graph)
    cycles, complete = _cycles(tangled)
    return {
        "root": str(root),
        "ok": not errors and not tangled,
        "exit_code": 2 if errors else 1 if tangled else 0,
        "modules": len(graph),
        "edges": sum(map(len, graph.values())),
        "layers": layers,
        "cycle_count": len(cycles),
        "cycle_list_complete": complete,
        "cycles": [
            {"path": cycle, "imports": [
                {"from": a, "to": b, "lines": sorted(set(lines[a, b]))} for a, b in zip(cycle, cycle[1:])]}
            for cycle in cycles
        ],
        "errors": errors,
    }


def format_report(report: dict[str, Any]) -> str:
    count = f"{report['cycle_count']}{'' if report['cycle_list_complete'] else '+'}"
    verdict = {0: "PASS", 1: "FAIL", 2: "ERROR"}[report["exit_code"]]
    out = [f"[{verdict}] {report['root']}: {report['modules']} modules, {report['edges']} imports, "
           f"{count} circular"]
    out += [f"  ERROR {error}" for error in report["errors"]]
    for cycle in report["cycles"]:
        out.append(f"  CYCLE {' -> '.join(cycle['path'])}")
        out += [f"    {step['from']}:{','.join(map(str, step['lines']))} imports {step['to']}"
                for step in cycle["imports"]]
    if report["ok"]:
        out += [f"  layer {number}: {', '.join(layer)}" for number, layer in enumerate(report["layers"])]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roots", nargs="*", type=Path, metavar="PATH", help="Folders to audit (default: scripts/)")
    parser.add_argument("--json", action="store_true", help="Print the full reports as JSON")
    args = parser.parse_args(argv)
    reports = [audit_imports(root) for root in args.roots or [DEFAULT_ROOT]]
    print(json.dumps(reports, indent=2) if args.json else "\n".join(map(format_report, reports)))
    return max(report["exit_code"] for report in reports)


if __name__ == "__main__":
    sys.exit(main())
