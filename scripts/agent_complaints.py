"""Private task-end friction ledger. No network, shell, or Git operations."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

CATEGORIES = ("flaky_test", "broken_script", "stale_doc", "missing_api", "dev_dx")
STATES = ("open", "pr_opened", "fixed", "wontfix")
FIELDS = ("project", "category", "summary", "repro", "workaround")
WARNING = "Rejected sensitive or unsafe input. Report security holes directly to the user, never in a complaint"
BLOCK = re.compile(
    r"@|://|(?:users|home)[/\\]|(?:\d{1,3}\.){3}\d{1,3}|(?:[a-f0-9]{0,4}:){3,}"
    r"|\b\d{1,6}\s+(?:[\w.-]+\s+){1,6}(?:st|street|road|rd|ave|avenue|dr|drive|lane|ln|blvd|boulevard|way|court|ct|pl|place|cir|circle|highway|hwy|terrace|pkwy)\b"
    r"|p\.?\s*o\.?\s*box\s*\d|(?:\d[ .()+-]*){9}|\b\d{3}-\d{2}-\d{4}\b"
    r"|api[ _-]?key|token|secret|passw(?:or)?d|bearer|authorization|private.key|cookie|credential"
    r"|(?:sk-|gh[pousr]_|github_pat_|akia|asia|xox[baprs]-|aiza|glpat-|eyj)[\w-]{6,}|[a-z0-9_+/=-]{32,}"
    r"|vulnerab|security|exploit|injection|auth.*bypass|bypass.*auth|privilege.escalation|unauthenticated"
    r"|path.traversal|cross.site|remote.code|arbitrary.code|data.leak|\b(?:cve|cwe|rce|sqli|xss|ssrf|csrf|idor)\b",
    re.I,
)
RISK = re.compile(r"deploy|prod\b|production|billing|payment|auth|permission|push|merge|publish|delete|wipe|migrat|install|external|network|upload|release|sudo|admin|database|gpu|cloud", re.I)


def directory():
    config = Path.home() / ".config/proof-loop/complaints-dir"
    root = Path(config.read_text(encoding="utf-8").strip()) if config.exists() else config.parent / "private"
    if not root.is_absolute() or str(root).startswith(("//", "\\\\")):
        raise ValueError
    root = root.resolve()
    if any((p / ".git").exists() for p in (root, *root.parents)):
        raise ValueError
    return root


def check(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 300 or not value.isprintable():
        raise ValueError
    if BLOCK.search(unicodedata.normalize("NFKC", value)):
        raise ValueError


def fingerprint(row):
    key = [" ".join(row[k].casefold().split()) for k in ("project", "category", "summary")]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def validate(row):
    if not isinstance(row, dict) or set(row) != set(FIELDS) | {
        "id", "fingerprint", "cost", "hits", "comments", "status", "reported_at", "last_seen_at"
    }:
        raise ValueError
    for key in FIELDS:
        check(row[key])
    if row["category"] not in CATEGORIES or row["status"] not in STATES:
        raise ValueError
    if row["fingerprint"] != fingerprint(row) or row["id"] != row["fingerprint"][:16]:
        raise ValueError
    if any(type(row[k]) is not int or row[k] < 1 for k in ("hits", "cost")):
        raise ValueError
    if not isinstance(row["comments"], list) or len(row["comments"]) != row["hits"] - 1:
        raise ValueError
    for comment in row["comments"]:
        if set(comment) != {"at", "text"}:
            raise ValueError
        check(comment["text"])
        datetime.fromisoformat(comment["at"])
    for key in ("reported_at", "last_seen_at"):
        datetime.fromisoformat(row[key])


def read(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    for row in rows:
        validate(row)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError
    return rows


@contextmanager
def writer(root):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (root / ".agent-complaints.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield  # Closing the handle releases the OS lock even on failure.


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        tmp.write_text(data, encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def ranked(rows):
    return sorted((r for r in rows if r["status"] == "open"),
                  key=lambda r: (-r["hits"], -r["cost"], r["id"]))


def render(rows):
    lines = ["# Open agent complaints", "", "Hits | Minutes | Project | Category | Summary | ID",
             "---: | ---: | --- | --- | --- | ---"]
    for row in ranked(rows):
        cells = [str(row[k]) for k in ("hits", "cost", "project", "category", "summary", "id")]
        lines.append(" | ".join(re.sub(r"([^\w .-])", lambda m: f"&#{ord(m[0])};", s) for s in cells))
    return "\n".join(lines) + "\n"


def report(rows, args):
    data = {k: getattr(args, k).strip() for k in FIELDS}
    fp = fingerprint(data)
    now = datetime.now(timezone.utc).isoformat()
    row = next((r for r in rows if r["fingerprint"] == fp), None)
    if row is None:
        row = dict(data, fingerprint=fp, id=fp[:16], reported_at=now, status="open",
                   hits=1, comments=[], cost=args.cost, last_seen_at=now)
        rows.append(row)
    else:
        if row["status"] == "fixed":
            row["status"] = "open"
        row["hits"] += 1
        row["cost"] += args.cost
        row["last_seen_at"] = now
        row["comments"].append({"at": now, "text": data["repro"]})
    validate(row)
    return row["id"]


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes untrusted values on malformed calls.
        self.exit(2, WARNING + "\n")


def main(argv=None):
    parser = SafeParser(allow_abbrev=False)
    parser.add_argument("action", choices=("report", "nightly-candidates", "status", "render", "draft"))
    parser.add_argument("--source", choices=("task", "nightly", "subagent"), default="task")
    for field in FIELDS:
        parser.add_argument("--" + field, default="none" if field == "workaround" else "")
    parser.add_argument("--cost", type=int)
    parser.add_argument("--id")
    parser.add_argument("--status", choices=STATES)
    parser.add_argument("--github-private-repo")
    try:
        args = parser.parse_args(argv)
        if args.source != "task" and args.action != "nightly-candidates":
            parser.exit(2, "Nightly runs cannot file. Subagents report friction to their parent.\n")
        if args.github_private_repo is not None and args.action != "draft":
            raise ValueError
        if args.action == "report":
            if not any((args.project, args.category, args.summary, args.repro, args.cost is not None,
                        args.workaround != "none")):
                return 0
            for field in FIELDS:
                check(getattr(args, field))
            if args.category not in CATEGORIES or not args.cost or args.cost < 1:
                raise ValueError
        root = directory()
        path = root / "AGENT-COMPLAINTS.jsonl"
        if args.action == "nightly-candidates":
            for row in ranked(read(path)):
                if (row["hits"] >= 2 and row["category"] in ("stale_doc", "flaky_test")
                        and not RISK.search(json.dumps(row, ensure_ascii=False))):
                    print(json.dumps({k: row[k] for k in ("id", "project", "category", "summary", "hits", "cost")}))
            return 0
        if args.action == "draft":
            repo = args.github_private_repo or ""
            check(repo)
            if not re.fullmatch(r"[\w-]+/[\w-][\w.-]*", repo, re.ASCII):
                raise ValueError
            row = next(r for r in read(path) if r["id"] == args.id)
            print(json.dumps(dict(unverified_private_target=repo, title=row["summary"],
                                  body=f"{row['category']} | {row['hits']} reports | {row['cost']} minutes")))
            return 0
        with writer(root):
            rows = read(path)
            if args.action == "report":
                result = report(rows, args)
            elif args.action == "status":
                row = next(r for r in rows if r["id"] == args.id)
                row["status"] = args.status
                validate(row)
            if args.action != "render":
                replace(path, "".join(json.dumps(r) + "\n" for r in rows))
            replace(path.with_suffix(".md"), render(rows))
            if args.action == "report":
                print(result)
        return 0
    except (ValueError, TypeError, KeyError, StopIteration):
        print(WARNING, file=sys.stderr)
        return 2
    except OSError:
        print("Private storage unavailable. Check the ledger before retrying. Use render to refresh Markdown.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
