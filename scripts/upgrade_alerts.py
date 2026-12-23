#!/usr/bin/env python3
"""Show which high-impact proof-loop upgrades a project has not dealt with yet.

  python scripts/verify_proof_loop.py check-upgrades --project PATH
  python scripts/verify_proof_loop.py check-upgrades --project PATH --ack ID

The check only reads. --ack records an upgrade in PATH/.proof-loop-upgrades.json, and
that is the only file this ever writes. An alert is advice. It never widens what an
agent is allowed to change.

Prints one JSON report to stdout and a short banner to stderr. Exit codes:
  0 - Nothing pending
  1 - Upgrades available
  2 - The project, receipt, registry or arguments could not be used
"""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY = Path("references", "upgrade-alerts.json")
RECEIPT_NAME = ".proof-loop-upgrades.json"
TEXT_FIELDS = ("id", "date", "headline", "why_high_value", "applies_to", "verification_hint")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=_unique_object)
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"{path.name} is not readable JSON: {exc}") from None


def _is_date(value: Any) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def load_alerts(root: Path) -> list[dict[str, Any]]:
    """Read the registry, oldest first. Any malformed entry rejects the whole file."""
    data = _load(root / REGISTRY)
    alerts = data.get("alerts") if isinstance(data, dict) and set(data) == {"alerts"} else None
    if not isinstance(alerts, list) or not alerts:
        raise ValueError(f"{REGISTRY.name} must hold a non-empty 'alerts' list")
    seen: set[str] = set()
    newest = ""
    for i, alert in enumerate(alerts):
        if not isinstance(alert, dict) or set(alert) != {*TEXT_FIELDS, "docs"}:
            raise ValueError(f"alert {i} must have exactly these fields: {', '.join((*TEXT_FIELDS, 'docs'))}")
        if not all(isinstance(alert[key], str) and alert[key].strip() for key in TEXT_FIELDS):
            raise ValueError(f"alert {i} has a blank or non-text field")
        if not _is_date(alert["date"]) or not alert["id"].startswith(alert["date"] + "-"):
            raise ValueError(f"alert {i} needs a YYYY-MM-DD date that also starts its id")
        if alert["id"] in seen or alert["date"] < newest:
            raise ValueError(f"alert {i} repeats an id or is out of date order")
        docs = alert["docs"]
        if not isinstance(docs, list) or not docs:
            raise ValueError(f"alert {i} needs at least one doc")
        for doc in docs:
            target = (root / doc).resolve() if isinstance(doc, str) else root
            if not target.is_relative_to(root.resolve()) or not target.is_file():
                raise ValueError(f"alert {i} points to a missing doc: {doc}")
        seen.add(alert["id"])
        newest = alert["date"]
    return alerts


def load_receipt(project: Path) -> dict[str, str]:
    """Return {alert id: date acknowledged}. A missing receipt is an empty one."""
    path = project / RECEIPT_NAME
    if not os.path.lexists(path):
        return {}
    data = _load(path)
    done = data.get("acknowledged") if isinstance(data, dict) and set(data) == {"acknowledged"} else None
    if not isinstance(done, dict) or not all(key.strip() and _is_date(value) for key, value in done.items()):
        raise ValueError(f"{RECEIPT_NAME} must be {{\"acknowledged\": {{\"<alert id>\": \"YYYY-MM-DD\"}}}}")
    return done


def _save_receipt(project: Path, done: dict[str, str]) -> None:
    # Write beside the target, then swap, so an interrupted run never leaves half a receipt.
    handle, temp = tempfile.mkstemp(dir=project, prefix=RECEIPT_NAME, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
            json.dump({"acknowledged": done}, out, indent=2)
            out.write("\n")
        os.replace(temp, project / RECEIPT_NAME)
    except BaseException:
        os.unlink(temp)
        raise


def check_upgrades(root: Path, project: Path, ack: list[str]) -> dict[str, Any]:
    if not project.is_dir():
        raise ValueError(f"project folder does not exist: {project}")
    alerts = load_alerts(root)
    done = load_receipt(project)
    unknown = sorted(set(ack) - {alert["id"] for alert in alerts})
    if unknown:
        raise ValueError(f"unknown upgrade id: {', '.join(unknown)}")
    new = [item for item in dict.fromkeys(ack) if item not in done]
    if new:
        done = {**done, **{item: date.today().isoformat() for item in new}}
        _save_receipt(project, done)
    # Ids this copy doesn't know came from a newer copy. They stay in the receipt untouched.
    pending = [alert for alert in alerts if alert["id"] not in done]
    return {
        "ok": True,
        "status": "UPGRADES_AVAILABLE" if pending else "UP_TO_DATE",
        "pending_count": len(pending),
        "pending": pending,
        "acknowledged": done,
    }


def _banner(report: dict[str, Any]) -> str:
    if not report["pending"]:
        return "UP TO DATE: no high-impact proof-loop upgrades pending."
    lines = [f"=== {report['pending_count']} HIGH-IMPACT PROOF-LOOP UPGRADE(S) NOT APPLIED HERE ==="]
    for alert in report["pending"]:
        lines += [
            f"* {alert['headline']} [{alert['id']}]",
            f"  Why:   {alert['why_high_value']}",
            f"  For:   {alert['applies_to']}",
            f"  Read:  {', '.join(alert['docs'])}",
            f"  Proof: {alert['verification_hint']}",
        ]
    lines.append("Record one with --ack ID after it is applied and proven, or after deciding it does not fit this project.")
    return "\n".join(lines)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project", type=Path, required=True, help="Project folder to check")
    parser.add_argument("--ack", action="append", default=[], metavar="ID",
                        help="Record an upgrade as applied, or as not a fit. Repeat for more.")


def run(args: argparse.Namespace) -> int:
    try:
        report = check_upgrades(REPO_ROOT, args.project, args.ack)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "status": "INVALID_INPUT", "error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2), flush=True)
    print(_banner(report), file=sys.stderr)
    return 1 if report["pending"] else 0
