#!/usr/bin/env python3
"""Say what landed in proof-loop lately, and whether this copy is behind.

  python scripts/verify_proof_loop.py whats-new [--since YYYY-MM-DD]
  python scripts/verify_proof_loop.py check-upstream

whats-new reads local files and local git history only. It never touches the network.
check-upstream asks origin for its newest commit, gives up after 3 seconds, and never
fetches, pulls or changes anything. Updating stays your call.

whats-new prints a digest and exits 0. check-upstream prints a JSON report to stdout and
one plain message to stderr. Its exit codes:
  0 - Up to date, or could not tell (offline, or not a git checkout). Read "status".
  1 - Behind origin
Either command exits 2 when its arguments or the registry could not be used.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from typing import Any

if __package__:
    from .upgrade_alerts import load_alerts
else:
    from upgrade_alerts import load_alerts

PUBLIC_URL = "https://github.com/bilbop1/proof-loop/"
NETWORK_TIMEOUT = 3
LOCAL_TIMEOUT = 15
RECENT_ALERTS = 6
RECENT_COMMITS = 8
CLI = "python scripts/verify_proof_loop.py"


def _stop_tree(proc: subprocess.Popen) -> None:
    """git hands network work to a helper process, so stopping git alone leaves that running."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=LOCAL_TIMEOUT,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=False)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    proc.kill()
    proc.wait()


def _git(root: Path, *args: str, timeout: float = LOCAL_TIMEOUT) -> str | None:
    """Run one read-only git command. None means it failed, timed out or git is not installed."""
    # A git hook exports GIT_DIR and friends, which would point these commands at another repo.
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    # Output goes to a file: with a pipe, a leftover helper could hold it open past the timeout.
    with tempfile.TemporaryFile() as out:
        try:
            proc = subprocess.Popen(
                ["git", "-C", str(root), *args], stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                env=env, start_new_session=os.name != "nt",
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        except OSError:
            return None
        try:
            code = proc.wait(timeout)
        except subprocess.TimeoutExpired:
            _stop_tree(proc)
            return None
        out.seek(0)
        return out.read().decode("utf-8", "replace") if code == 0 else None


def _local_head(root: Path) -> str | None:
    """HEAD of this copy. None when the folder has no history of its own, even inside another repo."""
    lines = (_git(root, "rev-parse", "--show-prefix", "HEAD") or "").split("\n")
    return lines[1] if len(lines) > 1 and not lines[0] and lines[1] else None


def _is_public(origin: str) -> bool:
    """True for the public repo over https or ssh. False for a fork, a mirror or a local path."""
    slug = PUBLIC_URL.split("//")[1].strip("/")
    return re.search(rf"(?:^|[/@]){re.escape(slug)}$",
                     origin.replace(":", "/").removesuffix("/").removesuffix(".git"), re.IGNORECASE) is not None


def check_upstream(root: Path) -> dict[str, Any]:
    head = _local_head(root)
    report: dict[str, Any] = {"ok": True, "status": "", "behind": None, "local": head, "upstream": None,
                              "message": "", "next_steps": []}
    if head is None:
        report.update(status="NOT_A_GIT_CHECKOUT", message=(
            "This copy has no git history of its own, so it can't be compared with the public repo. "
            f"It never updates by itself. Get a current copy from {PUBLIC_URL} and replace this one."))
        return report

    listing = (_git(root, "ls-remote", "origin", "HEAD", timeout=NETWORK_TIMEOUT) or "").split()
    if not listing:
        report.update(status="COULD_NOT_CHECK", message=(
            f"Couldn't reach origin within {NETWORK_TIMEOUT} seconds. You may be offline. Nothing was changed, "
            f"and this copy may or may not be current. `{CLI} whats-new` works offline."))
        return report

    upstream = report["upstream"] = listing[0]
    note = "" if _is_public((_git(root, "remote", "get-url", "origin") or "").strip()) else (
        f" Your origin isn't {PUBLIC_URL}, so this only compares with your own remote.")
    # An upstream commit already in our history means we have everything, plus maybe local work.
    if upstream == head or _git(root, "merge-base", "--is-ancestor", upstream, head) is not None:
        report.update(status="UP_TO_DATE", behind=False, message="This proof-loop copy has everything on origin." + note)
        return report
    since = (_git(root, "log", "-1", "--format=%cs", head) or "").strip()
    report.update(status="BEHIND", behind=True, message=(
        "This proof-loop copy is behind origin. Nothing was changed. When you're ready, run the next steps from "
        "this folder. If you copied the skill into other folders, copy it there again afterwards." + note),
        next_steps=["git pull --ff-only", f"{CLI} whats-new" + (f" --since {since}" if since else ""),
                    f"{CLI} check-upgrades --project <repo>"])
    return report


def whats_new(root: Path, since: str | None = None) -> str:
    alerts = [a for a in reversed(load_alerts(root)) if not since or a["date"] >= since]
    shown = alerts if since else alerts[:RECENT_ALERTS]
    lines = [f"WHAT'S NEW IN PROOF LOOP{f' SINCE {since}' if since else ''}", "", "High-impact upgrades, newest first:"]
    for alert in shown:
        lines += [f"* {alert['date']}  {alert['headline']}", f"    Why:  {alert['why_high_value']}",
                  f"    Read: {', '.join(alert['docs'])}"]
    if not shown:
        lines.append("  none")
    if len(alerts) > len(shown):
        lines.append(f"  ({len(alerts) - len(shown)} older. Use --since YYYY-MM-DD to go further back.)")

    lines += ["", "Recent commits:"]
    if _local_head(root) is None:
        lines.append("  not available, because this copy has no git history of its own")
    else:
        # Dates are compared here because git's own --since guesses at a missing time and at far-off years.
        log = _git(root, "log", "--format=%cs  %s", *([] if since else [f"--max-count={RECENT_COMMITS}"]))
        commits = ["could not read git history"] if log is None else [
            line for line in log.splitlines() if not since or line[:10] >= since]
        lines += [f"  {commit}" for commit in commits] or ["  none"]
    lines += ["", f"Missing from a project?  {CLI} check-upgrades --project <repo>",
              f"Is this copy current?    {CLI} check-upstream"]
    return "\n".join(lines)


def _since(value: str) -> str:
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError(value)
    return value


def add_commands(sub: Any) -> None:
    news = sub.add_parser("whats-new", help="Print recent high-impact upgrades and commits. No network")
    news.add_argument("--since", type=_since, metavar="YYYY-MM-DD", help="Show everything from this date on")
    sub.add_parser("check-upstream", help="Say whether this copy is behind origin. Changes nothing")


def run(args: argparse.Namespace) -> int:
    root = args.root.resolve()
    if args.command == "check-upstream":
        report = check_upstream(root)
        print(json.dumps(report, indent=2), flush=True)
        print("\n  ".join([f"{report['status']}: {report['message']}", *report["next_steps"]]), file=sys.stderr)
        return 1 if report["behind"] else 0
    try:
        digest = whats_new(root, args.since)
    except (OSError, ValueError) as exc:
        print(f"INVALID_INPUT: {exc}", file=sys.stderr)
        return 2
    # Commit subjects can hold characters an older Windows console can't print.
    encoding = sys.stdout.encoding or "utf-8"
    print(digest.encode(encoding, "replace").decode(encoding))
    return 0
