"""Validate a private continuity manifest without printing owner content."""
import argparse
import hashlib
import json
from pathlib import Path
import time


def validate(root, required=(), now=None):
    root = Path(root).resolve(strict=True)
    data = json.loads((root / "INDEX.json").read_text("utf-8"))
    age = (time.time() if now is None else now) - data["synced_at"]
    if not 0 <= age <= 86400:
        raise ValueError("invalid freshness")
    modules, projects = data["modules"], data["projects"]
    if not modules or not projects or set(required) - projects.keys():
        raise ValueError("incomplete scope")

    def verify(name, digest):
        path = (root / name).resolve(strict=True)
        if not path.is_relative_to(root) or Path(name).is_absolute():
            raise ValueError("outside private root")
        body = path.read_bytes()
        if not body.strip() or hashlib.sha256(body).hexdigest() != digest:
            raise ValueError("empty or changed artifact")
        return path

    seen = set()
    for name, digest in modules.items():
        seen.add(verify(name, digest))
    for project in projects.values():
        slices = project["slices"]
        if not isinstance(slices, list) or not slices or set(slices) - modules.keys():
            raise ValueError("invalid project scope")
        seen.add(verify(project["lock"], project["digest"]))
    if len(seen) != len(modules) + len(projects):
        raise ValueError("reused artifact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--require", action="append", default=[])
    args = parser.parse_args()
    try:
        validate(args.root, args.require)
    except (OSError, TypeError, AttributeError, KeyError, ValueError, RuntimeError):
        raise SystemExit("Continuity check failed. Reconcile sources and regenerate.")
    print("Continuity check passed.")
