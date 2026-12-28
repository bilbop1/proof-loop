#!/usr/bin/env python3
"""Compile a PROJECT-LEDGER.json into one small STATE-CAPSULE.md, or refuse to.

  python scripts/context_glue.py validate PROJECT-LEDGER.json [--capsule STATE-CAPSULE.md]
  python scripts/context_glue.py render PROJECT-LEDGER.json [--output STATE-CAPSULE.md]
  python scripts/context_glue.py render SEED.json --out-dir DIR      # {"projects": [...]}
  python scripts/context_glue.py check-size STATE-CAPSULE.md [...]
  python scripts/context_glue.py check-fresh STATE-CAPSULE.md [--repo DIR] [--max-age-days N]

The ledger keeps the full detail. The capsule is what every agent reads on turn 1, so
it has a hard byte limit and nothing is ever cut to fit. Give a long entry a short
`capsule` line, or mark a goal, a fact or a verified live asset `ledger_only`. Killed
concepts, experiments, unproven or dead assets and bottlenecks can never be hidden.
A `capsule` line may only use numbers that appear in the entry it shortens.

The format is described in references/context-glue.md. Exit codes: 0 is fine, 2 is not.
Nothing is written unless every project in the file passes.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile
from typing import Any, Callable

MAX_BYTES = 2500
MAX_AGE_DAYS = 7
AS_OF_RE = re.compile(r"\A# STATE CAPSULE: .*\(as of (\S+)\)[ \t]*\r?$", re.MULTILINE)
CAPSULE_NAME = "STATE-CAPSULE.md"
SECTIONS = ("pinned_intent", "live_vs_dead_assets", "experiments_ledger", "proven_facts",
            "top_real_world_bottlenecks", "active_locks_and_next_step")
VERDICTS = ("WORKED", "PARTIAL", "FAILED_0_PCT", "UNTESTED_LIVE", "KILLED")
STATUSES = {
    "LIVE_VERIFIED": "LIVE_VERIFIED",
    "BUILT_NEVER_RUN_LIVE": "BUILT_NEVER_RUN_LIVE (exists, don't rebuild)",
    "DEPRECATED_DO_NOT_TOUCH": "DEPRECATED_DO_NOT_TOUCH",
}
EXPERIMENT_FIELDS = ("what_tried", "why_tried", "measured_before", "measured_after", "target", "root_cause")
PLACEHOLDERS = {"", "-", "?", "tbd", "todo", "unknown", "n/a", "na"}
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def load_projects(path: Path) -> list[Any]:
    """Return the ledgers in a file: one project, or everything under `projects`."""
    try:
        data = json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=_unique_object)
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"{path.name} is not readable JSON: {exc}") from None
    projects = data["projects"] if isinstance(data, dict) and "projects" in data else [data]
    if not isinstance(projects, list) or not projects:
        raise ValueError(f"{path.name} holds no projects")
    return projects


def slug_of(ledger: dict[str, Any]) -> str:
    return ledger.get("slug") or re.sub(r"[^a-z0-9]+", "-", ledger["project"].lower()).strip("-")


def _line(text: str) -> str:
    return " ".join(text.split())


def _filled(value: Any) -> bool:
    return isinstance(value, str) and value.strip().lower() not in PLACEHOLDERS


def _is_moment(value: Any) -> bool:
    try:
        return isinstance(value, str) and bool(datetime.fromisoformat(value))
    except ValueError:
        return False


def validate_ledger(ledger: Any) -> list[str]:
    """List every defect in one project's ledger. An empty list means it can be rendered."""
    if not isinstance(ledger, dict):
        return ["ledger must be an object"]
    errors: list[str] = []

    def need(holder: dict[str, Any], key: str, where: str) -> None:
        if not _filled(holder.get(key)):
            errors.append(f"{where}{key}: missing, empty or a placeholder")

    def rows(holder: Any, key: str, where: str = "", *, may_be_empty: bool = False) -> list[Any]:
        value = holder.get(key) if isinstance(holder, dict) else None
        if not isinstance(value, list) or not (value or may_be_empty):
            errors.append(f"{where}{key}: must be a {'list' if may_be_empty else 'non-empty list'}")
            return []
        return value

    def shortened(entry: dict[str, Any], where: str, *, may_hide: bool) -> None:
        """Check the optional `capsule` and `ledger_only` keys on one entry."""
        if "capsule" in entry:
            if not _filled(entry["capsule"]):
                errors.append(f"{where}.capsule: empty")
            else:
                source = " ".join(v for k, v in entry.items() if k != "capsule" and isinstance(v, str))
                invented = set(NUMBER_RE.findall(entry["capsule"])) - set(NUMBER_RE.findall(source))
                if invented:
                    errors.append(f"{where}.capsule: numbers not in the entry: {', '.join(sorted(invented))}")
        if "ledger_only" in entry:
            if entry["ledger_only"] is not True:
                errors.append(f"{where}.ledger_only: must be true when present")
            elif not may_hide:
                errors.append(f"{where}.ledger_only: this entry must stay in the capsule")

    def texts(holder: Any, key: str, where: str = "", *, may_hide: bool = False, may_be_empty: bool = False,
              field: str = "text") -> list[Any]:
        entries = rows(holder, key, where, may_be_empty=may_be_empty)
        for i, entry in enumerate(entries):
            spot = f"{where}{key}[{i}]"
            if isinstance(entry, dict):
                need(entry, field, f"{spot}.")
                shortened(entry, spot, may_hide=may_hide)
            elif not _filled(entry):
                errors.append(f"{spot}: missing, empty or a placeholder")
        if entries and all(isinstance(e, dict) and e.get("ledger_only") for e in entries):
            errors.append(f"{where}{key}: every entry is ledger_only, so the capsule would say nothing")
        return entries

    need(ledger, "project", "")
    if not _is_moment(ledger.get("as_of")):
        errors.append("as_of: must be an ISO date or date and time")
    if "slug" in ledger and not (isinstance(ledger["slug"], str) and SLUG_RE.fullmatch(ledger["slug"])):
        errors.append("slug: use lowercase letters, digits and single hyphens")
    elif _filled(ledger.get("project")) and not SLUG_RE.fullmatch(slug_of(ledger)):
        errors.append("slug: required because the project name has no plain letters or digits")

    intent = ledger.get("pinned_intent")
    texts(intent, "goals", "pinned_intent.", may_hide=True)
    # An empty list is a claim that nothing was killed. A missing one means nobody looked.
    texts(intent, "killed_concepts", "pinned_intent.", may_be_empty=True)

    inventory = ledger.get("live_vs_dead_assets")
    active = inventory.get("active_path") if isinstance(inventory, dict) else None
    if not _filled(active):
        errors.append("live_vs_dead_assets.active_path: name the one active path")
    paths: dict[str, int] = {}
    labels: dict[str, int] = {}
    for i, asset in enumerate(rows(inventory, "assets", "live_vs_dead_assets.")):
        spot = f"live_vs_dead_assets.assets[{i}]"
        if not isinstance(asset, dict):
            errors.append(f"{spot}: must be an object with path and status")
            continue
        need(asset, "path", f"{spot}.")
        status = asset.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            errors.append(f"{spot}.status: must be one of {', '.join(STATUSES)}")
        shortened(asset, spot, may_hide=status == "LIVE_VERIFIED")
        if not _filled(asset.get("path")):
            continue
        path_key = _path_key(asset["path"])
        if status == "DEPRECATED_DO_NOT_TOUCH" and _filled(active) and path_key == _path_key(active):
            errors.append(f"{spot}: the active path is marked deprecated")
        if path_key in paths:
            errors.append(f"{spot}.path: already listed at assets[{paths[path_key]}]")
        paths.setdefault(path_key, i)
        # Two copies of one file name, one live and one dead, is exactly the mix-up to prevent.
        label = _path_key(_asset_label(asset))
        if not asset.get("ledger_only"):
            if label in labels:
                errors.append(f"{spot}: shows as '{_asset_label(asset)}', the same as assets[{labels[label]}]. "
                              "Give each a distinct capsule label")
            labels.setdefault(label, i)

    for i, row in enumerate(rows(ledger, "experiments_ledger")):
        spot = f"experiments_ledger[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{spot}: must be an object")
            continue
        for key in EXPERIMENT_FIELDS:
            need(row, key, f"{spot}.")
        if row.get("effectiveness_verdict") not in VERDICTS:
            errors.append(f"{spot}.effectiveness_verdict: must be one of {', '.join(VERDICTS)}")
        shortened(row, spot, may_hide=False)

    for i, fact in enumerate(texts(ledger, "proven_facts", may_hide=True, field="fact")):
        if not isinstance(fact, dict) or not _is_moment(fact.get("as_of")):
            errors.append(f"proven_facts[{i}].as_of: a fact needs the ISO date it was measured or checked")

    if len(texts(ledger, "top_real_world_bottlenecks")) > 3:
        errors.append("top_real_world_bottlenecks: rank them and keep the top 3")

    now = ledger.get("active_locks_and_next_step")
    texts(now, "locks", "active_locks_and_next_step.")
    texts(now, "waiting_on_owner", "active_locks_and_next_step.", may_be_empty=True)
    step = now.get("next_step") if isinstance(now, dict) else None
    texts({"next_step": [step]}, "next_step", "active_locks_and_next_step.")
    return errors


def _path_key(path: str) -> str:
    """One key per place, however it is spelled: slash style, case, spacing, `./`, `//` or `x/../`."""
    return posixpath.normpath(_line(path).replace("\\", "/")).lower()


def _asset_label(asset: dict[str, Any]) -> str:
    if _filled(asset.get("capsule")):
        return _line(asset["capsule"])
    return re.split(r"[\\/]", asset["path"].rstrip("\\/"))[-1]


def _short(entry: Any, field: str = "text") -> str:
    return _line(entry if isinstance(entry, str) else entry.get("capsule") or entry[field])


def _experiment(row: dict[str, Any]) -> str:
    if row.get("capsule"):
        return _line(row["capsule"])
    return _line(f"{row['what_tried']}. Why: {row['why_tried']}. Before: {row['measured_before']}. "
                 f"After: {row['measured_after']}. Target: {row['target']}. Cause: {row['root_cause']}")


def render_capsule(ledger: dict[str, Any]) -> str:
    """Render one valid ledger. The same ledger always gives the same bytes."""
    def shown(entries: list[Any]) -> list[Any]:
        return [e for e in entries if not (isinstance(e, dict) and e.get("ledger_only"))]

    def more(entries: list[Any]) -> str:
        hidden = len(entries) - len(shown(entries))
        return f" (+{hidden} in ledger)" if hidden else ""

    intent, inventory = ledger["pinned_intent"], ledger["live_vs_dead_assets"]
    facts, now = ledger["proven_facts"], ledger["active_locks_and_next_step"]
    out = [f"# STATE CAPSULE: {_line(ledger['project'])} (as of {ledger['as_of']})",
           "Turn-1 read. Generated: edit PROJECT-LEDGER.json, not this."]

    out.append(f"## pinned_intent{more(intent['goals'])}")
    out += [f"- {_short(goal)}" for goal in shown(intent["goals"])]
    out.append("- KILLED: " + ("; ".join(map(_short, intent["killed_concepts"])) or "none recorded"))

    out += ["## live_vs_dead_assets", f"- ACTIVE: {_line(inventory['active_path'])}"]
    for status, heading in STATUSES.items():
        group = [a for a in inventory["assets"] if a["status"] == status]
        out.append(f"- {heading}: " + (", ".join(map(_asset_label, shown(group))) or "none shown" if group
                                          else "none recorded") + more(group))

    out.append("## experiments_ledger")
    out += [f"- {row['effectiveness_verdict']}: {_experiment(row)}" for row in ledger["experiments_ledger"]]

    out.append(f"## proven_facts{more(facts)}")
    for fact in shown(facts):
        # The header already carries the ledger's date, so only an older fact repeats one.
        stamp = "" if fact["as_of"][:10] == ledger["as_of"][:10] else f" [{fact['as_of'][:10]}]"
        out.append(f"- {_short(fact, 'fact')}{stamp}")

    out.append("## top_real_world_bottlenecks")
    out += [f"{i}. {_short(b)}" for i, b in enumerate(ledger["top_real_world_bottlenecks"], start=1)]

    out.append("## active_locks_and_next_step")
    out += [f"- {_short(lock)}" for lock in now["locks"]]
    out.append("- OWNER: " + ("; ".join(map(_short, now["waiting_on_owner"])) or "nothing waiting"))
    out.append(f"- NEXT: {_short(now['next_step'])}")
    return "\n".join(out) + "\n"


def compile_projects(projects: list[Any], max_bytes: int = MAX_BYTES) -> tuple[dict[str, str], list[str]]:
    """Return ({slug: capsule text}, errors). Callers must not write anything when errors exist."""
    capsules: dict[str, str] = {}
    errors: list[str] = []
    for i, ledger in enumerate(projects):
        name = ledger.get("project") if isinstance(ledger, dict) else None
        label = name if _filled(name) else f"projects[{i}]"
        problems = validate_ledger(ledger)
        if not problems:
            slug, text = slug_of(ledger), render_capsule(ledger)
            size = len(text.encode("utf-8"))
            if slug in capsules:
                problems = [f"slug '{slug}' is used twice"]
            elif size > max_bytes:
                problems = [f"capsule is {size} bytes, {size - max_bytes} over the {max_bytes} limit. "
                            "Distill entries with `capsule`, don't raise the limit"]
            capsules.setdefault(slug, text)
        errors += [f"{label}: {problem}" for problem in problems]
    return capsules, errors


def check_capsule_bytes(data: bytes, max_bytes: int = MAX_BYTES) -> list[str]:
    """Check a finished capsule without its ledger: size, encoding and all six headings in order."""
    errors = [f"{len(data)} bytes is over the {max_bytes} limit"] if len(data) > max_bytes else []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return [*errors, "not UTF-8"]
    found = tuple(re.findall(r"^## (\w+)", text, re.MULTILINE))
    if found != SECTIONS:
        errors.append(f"needs exactly these headings in order: {', '.join(SECTIONS)}")
    return errors


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            out.write(text)
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


def _report(errors: list[str], **fields: Any) -> int:
    print(json.dumps({"ok": not errors, **fields, "errors": errors}, indent=2))
    return 2 if errors else 0


def _sizes(capsules: dict[str, str]) -> dict[str, int]:
    return {slug: len(text.encode("utf-8")) for slug, text in capsules.items()}


def _validate(args: argparse.Namespace) -> int:
    capsules, errors = compile_projects(load_projects(args.ledger), args.max_bytes)
    if args.capsule and not errors:
        if len(capsules) != 1:
            errors.append("--capsule needs a ledger with exactly one project")
        elif args.capsule.read_bytes() != next(iter(capsules.values())).encode("utf-8"):
            errors.append(f"{args.capsule.name} does not match its ledger. Render it again")
    return _report(errors, max_bytes=args.max_bytes, capsule_bytes=_sizes(capsules))


def _render(args: argparse.Namespace) -> int:
    capsules, errors = compile_projects(load_projects(args.ledger), args.max_bytes)
    if not errors and len(capsules) != 1 and not args.out_dir:
        errors.append("several projects need --out-dir")
    if errors:
        return _report(errors, max_bytes=args.max_bytes, capsule_bytes=_sizes(capsules))
    if not (args.out_dir or args.output):
        # Bytes, so a Windows console never adds carriage returns or changes the encoding.
        sys.stdout.buffer.write(next(iter(capsules.values())).encode("utf-8"))
        return 0
    targets = {slug: args.output or args.out_dir / slug / CAPSULE_NAME for slug in capsules}
    for slug, target in targets.items():
        write_atomic(target, capsules[slug])
    return _report([], capsule_bytes=_sizes(capsules), written=[str(t) for t in targets.values()])


def _check_size(args: argparse.Namespace) -> int:
    sizes: dict[str, int] = {}
    errors: list[str] = []
    for path in args.capsules:
        data = path.read_bytes()
        sizes[str(path)] = len(data)
        errors += [f"{path}: {problem}" for problem in check_capsule_bytes(data, args.max_bytes)]
    return _report(errors, max_bytes=args.max_bytes, capsule_bytes=sizes)


def last_commit(repo: Path) -> datetime:
    """Return the time of the newest commit on any branch. Raises ValueError if it can't be read."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        done = subprocess.run(["git", "-C", str(repo), "log", "-1", "--all", "--format=%cI"],
                              capture_output=True, text=True, timeout=30, creationflags=flags, check=False)
        return datetime.fromisoformat(done.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        raise ValueError(f"{repo}: no readable git history, so freshness is not checked") from None


def check_fresh(text: str, today: date, max_age_days: int = MAX_AGE_DAYS,
                moved: datetime | None = None) -> list[str]:
    """A well-formed capsule can still describe a repo that no longer exists. Say when it might."""
    match = AS_OF_RE.search(text)
    if not match or not _is_moment(match[1]):
        return ["no readable 'as of' date in the first line, so its age is unknown"]
    stamp = datetime.fromisoformat(match[1])
    age = (today - stamp.date()).days
    errors = []
    if age < 0:
        errors.append(f"as of {match[1]} is in the future")
    elif age > max_age_days:
        errors.append(f"STALE_BY_AGE: as of {match[1]} is {age} days old, over the {max_age_days}-day limit")
    if moved is not None:
        # A date with no time covers its whole day, so a same-day commit is not proof of drift.
        behind = moved.date() > stamp.date() if len(match[1]) <= 10 else (
            moved.replace(tzinfo=None) > stamp.replace(tzinfo=None))
        if behind:
            errors.append(f"REPO_MOVED: the repo has a commit from {moved.date()}, after the capsule's date")
    if errors:
        errors.append("Check the ledger against the live repo, update as_of and render again")
    return errors


def _check_fresh(args: argparse.Namespace) -> int:
    today = date.fromisoformat(args.today) if args.today else date.today()
    moved = last_commit(args.repo) if args.repo else None
    errors: list[str] = []
    for path in args.capsules:
        text = path.read_bytes().decode("utf-8")
        errors += [f"{path}: {problem}" for problem in check_fresh(text, today, args.max_age_days, moved)]
    return _report(errors, today=today.isoformat(), max_age_days=args.max_age_days)


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive number of bytes")
    return number


def route_skills(task, project, catalog):
    """Catalog maps trusted skill paths to allowed project names or *."""
    import sqlite3
    from contextlib import closing

    words = sorted(set(re.findall(r"[^\W_]{3,}", task.casefold())))[:64]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIRTUAL TABLE skills USING fts5(path UNINDEXED, body, tokenize='porter')")
        for path, scopes in catalog.items():
            tokens = re.split(r"[,\s]+", scopes) if isinstance(scopes, str) else scopes
            allowed = {token.strip() for token in tokens if token.strip()}
            if project in allowed or "*" in allowed:
                db.execute("INSERT INTO skills VALUES(?,?)", (str(path), Path(path).read_text("utf-8-sig")))
        ranked = []
        if words:
            ranked = [r[0] for r in db.execute(
                "SELECT path FROM skills WHERE skills MATCH ? ORDER BY rank,path LIMIT 2",
                (" OR ".join(words),))]
        return ranked or [r[0] for r in db.execute("SELECT path FROM skills ORDER BY path LIMIT 1")]


def compile_run_brief(project, intent, source, task, negatives, tools, truth, catalog, checks, validate):
    """Keep instructions distinct from prohibitions. Never truncate a lock to fit."""
    if not all(isinstance(v, str) and v.strip() for v in (project, intent, source, task)):
        raise ValueError("Missing intent, project, source or task")
    if not checks or not all(isinstance(v, str) and v.strip() for v in checks):
        raise ValueError("Missing acceptance checks")
    validate(task)
    skills = route_skills(task, project, catalog)
    if not skills:
        raise ValueError("No permitted skill")
    brief = {"project": project, "INTENT-LOCK": intent, "source": source, "deliverable": task,
             "KILLED-CONCEPTS": negatives, "OWNED-TOOLING": tools, "COMPILED TRUTH": truth,
             "skills": skills, "checks": checks}
    result = json.dumps(brief, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(result.encode("utf8")) > 3000:
        raise ValueError("Run brief exceeds 3000 bytes")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile project ledgers into small, checked state capsules.")
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name: str, action: Callable[[argparse.Namespace], int], summary: str) -> argparse.ArgumentParser:
        child = sub.add_parser(name, help=summary, description=summary)
        child.add_argument("--max-bytes", type=_positive, default=MAX_BYTES)
        child.set_defaults(action=action)
        return child

    validate = command("validate", _validate, "Check a ledger and the size of the capsule it renders to")
    validate.add_argument("ledger", type=Path)
    validate.add_argument("--capsule", type=Path, help="Also fail if this file was edited by hand or is stale")
    render = command("render", _render, "Render capsules to stdout, one file or a folder per project")
    render.add_argument("ledger", type=Path)
    where = render.add_mutually_exclusive_group()
    where.add_argument("--output", type=Path, help="Write a single project's capsule here")
    where.add_argument("--out-dir", type=Path, help=f"Write DIR/<slug>/{CAPSULE_NAME} for every project")
    size = command("check-size", _check_size, "Check finished capsules for size and the six headings")
    size.add_argument("capsules", type=Path, nargs="+")

    fresh = command("check-fresh", _check_fresh, "Fail a capsule that is old or older than the repo's last commit")
    fresh.add_argument("capsules", type=Path, nargs="+")
    fresh.add_argument("--repo", type=Path, help="Also fail if this git repo has a commit after the capsule's date")
    fresh.add_argument("--max-age-days", type=int, default=MAX_AGE_DAYS)
    fresh.add_argument("--today", help="ISO date to measure age from. Defaults to the local date")

    args = parser.parse_args(argv)
    try:
        return args.action(args)
    except (OSError, ValueError) as exc:
        return _report([str(exc)])


if __name__ == "__main__":
    raise SystemExit(main())
