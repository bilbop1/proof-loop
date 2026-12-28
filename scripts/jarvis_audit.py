"""Read-only workspace checks. Pass explicit data and skill roots for external state."""
import argparse
from contextlib import closing, contextmanager
import shutil
import tempfile
import hashlib
import json
from pathlib import Path
import re
import sqlite3


@contextmanager
def inspect_database(path):
    # Immutable reads never create journals, but ignore outstanding WAL frames.
    wal = Path(str(path) + "-wal")
    if not wal.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            yield db
        return

    def version():
        return [(s.st_size, s.st_mtime_ns) for s in (path.stat(), wal.stat())]

    with tempfile.TemporaryDirectory() as folder:
        snapshot = Path(folder) / "snapshot.sqlite"
        before = version()
        shutil.copyfile(path, snapshot)
        shutil.copyfile(wal, str(snapshot) + "-wal")
        if before != version():
            raise OSError("Database changed during inspection")
        with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro", uri=True)) as db:
            yield db


def audit(root, mirrors=(), databases=()):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected workspace directory")
    issues, sizes, tables = [], {}, {}
    for name, limit in (("AGENTS.md", 8000), ("docs/runbooks.md", 12000), ("runbooks.md", 12000)):
        path = root / name
        if path.is_file():
            sizes[name] = path.stat().st_size
            if sizes[name] > limit:
                issues.append(f"Shorten {name} to {limit} bytes.")
    scripts = sorted((root / "scripts").glob("*.py"))
    code = {f: f.read_text("utf8", errors="replace") for f in scripts}
    procedures = list((root / "skills").glob("*/SKILL.md")) + [root / "AGENTS.md", root / "docs/runbooks.md"]
    procedures.extend((root / "docs").glob("*.md"))
    procedures.extend((root / "references").glob("*.md"))
    instructions = "\n".join(path.read_text("utf8", errors="replace") for path in procedures if path.is_file())
    for f in scripts:
        if f.stem.endswith("_gate") and f.stem not in instructions and not any(f.stem in text for other, text in code.items() if other != f):
            issues.append(f"Check wiring for {f.name}. No script or procedure references it.")
    for name in ("TASKS.json", "goals.json", "state.json", "LOCKED-CLAUSES.json"):
        copies = [base / name for base in (root, root / "state", root / "config") if (base / name).is_file()]
        if len({f.read_bytes() for f in copies}) > 1:
            issues.append(f"Resolve conflicting copies of {name}.")
    roots = [root / "skills", *map(Path, mirrors)]
    for f in sorted(roots[0].glob("*/SKILL.md")):
        digest = hashlib.sha256(f.read_bytes()).digest()
        for n, base in enumerate(roots[1:], 1):
            other = base / f.parent.name / f.name
            if not other.is_file() or hashlib.sha256(other.read_bytes()).digest() != digest:
                issues.append(f"Reconcile {f.parent.name} in skill mirror {n}.")
    for folder in (root, root / "services", root / "deploy", root / ".config"):
        for f in sorted(folder.glob("*")):
            if f.name in ("goals.json", "state.json", "TASKS.json", "LOCKED-CLAUSES.json"):
                continue
            if f.suffix in (".service", ".plist", ".xml", ".timer", ".json") and f.is_file():
                if re.search(r"[/\\]worktrees[/\\]", f.read_text("utf8", errors="replace"), re.I):
                    issues.append(f"Check temporary worktree dependency in {f.name}.")
    defaults = [f for base in (root, root / "state", root / "canon") for f in base.glob("*.sqlite*")
                if f.suffix in (".sqlite", ".sqlite3") and f.is_file()]
    for path in sorted(set(defaults + list(map(Path, databases)))):
        try:
            if not path.is_file():
                raise OSError("Expected a database file")
            with inspect_database(path) as db:
                for name in ("evidence", "supersession", "supersessions", "canon_facts"):
                    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone():
                        continue
                    column = "superseded_by" if name == "canon_facts" else "*"
                    count = db.execute(f"SELECT count({column}) FROM {name}").fetchone()[0]
                    tables[f"{path.name}/{name}"] = count
                    if not count:
                        issues.append(f"No {column if column != '*' else name} entries in {path.name}.")
        except (sqlite3.Error, OSError):
            issues.append(f"Could not check {path.name}.")
    summary = "1 item to review." if len(issues) == 1 else f"{len(issues)} items to review."
    return {"summary": summary, "bytes": sizes, "counts": tables,
            "mirrors": len(mirrors), "findings": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--mirror", type=Path, action="append", default=[])
    parser.add_argument("--db", type=Path, action="append", default=[])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = audit(args.project, args.mirror, args.db)
    if args.json:
        print(json.dumps(result))
    else:
        print(result["summary"], *result["findings"], sep="\n")


if __name__ == "__main__":
    main()
