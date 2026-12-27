#!/usr/bin/env python3
"""Recount a blind comparison from its raw ballots and refuse a claim they don't support.

  python scripts/blind_receipt.py RECEIPT.json
  python scripts/verify_proof_loop.py check-blind --input RECEIPT.json

The counting rules are the ones in references/comparisons.md:

- A pair is one opponent seen by one judge in both orders. The candidate wins the
  pair only when it wins both orders. A split, a tie and "both fail" stay in the
  denominator as non-wins.
- CERTIFIED needs at least 60% of pairs and a clean win over the single strongest
  opponent from every judge who saw it.
- The verifier is never the writer, and a judge who made an entry is never counted.
- A repeated pair is a copied vote, never a new one.

Prints one JSON report. Exit codes: 0 the claim matches the ballots, 2 it does not
or the receipt cannot be read. The script never trusts a tally written in the receipt.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

VOTES = ("candidate", "rival", "tie", "both_fail")
CLAIMS = ("CERTIFIED", "NOT_CERTIFIED")
WIN_BAR_PERCENT = 60
FIELDS = {"candidate", "writer", "verifier", "top_rival", "claimed", "pairs", "makers"}
PAIR_FIELDS = {"rival", "judge", "order_ab", "order_ba"}


def _name(value: Any) -> str:
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


def check_receipt(receipt: Any) -> dict[str, Any]:
    """Return the recount. `errors` is empty only when the claim matches the ballots."""
    errors: list[str] = []
    report: dict[str, Any] = {"ok": False, "computed": None, "claimed": None, "errors": errors}
    if not isinstance(receipt, dict):
        errors.append("RECEIPT_NOT_OBJECT")
        return report
    if receipt.keys() - FIELDS:
        # A written tally such as "win_rate" is exactly what this script exists to distrust.
        errors.append("UNEXPECTED_FIELD:" + ",".join(sorted(receipt.keys() - FIELDS)))
    names = {key: _name(receipt.get(key)) for key in ("candidate", "writer", "verifier", "top_rival")}
    for key, value in names.items():
        if not value:
            errors.append(f"MISSING:{key}")
    if names["writer"] and names["writer"] == names["verifier"]:
        errors.append("VERIFIER_IS_WRITER")
    claimed = receipt.get("claimed")
    report["claimed"] = claimed if claimed in CLAIMS else None
    if claimed not in CLAIMS:
        errors.append("CLAIM_INVALID")
    makers = receipt.get("makers", [])
    if not isinstance(makers, list) or not all(_name(m) for m in makers):
        errors.append("MAKERS_INVALID")
        makers = []
    barred = {_name(m) for m in makers} | {names["writer"]}

    pairs = receipt.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        errors.append("PAIRS_MISSING")
        return report
    seen: set[tuple[str, str]] = set()
    wins = total = top_wins = top_total = 0
    per_rival: dict[str, list[int]] = {}
    for index, pair in enumerate(pairs):
        if not isinstance(pair, dict) or pair.keys() != PAIR_FIELDS:
            errors.append(f"PAIR_INVALID:{index}")
            continue
        rival, judge = _name(pair["rival"]), _name(pair["judge"])
        votes = (pair["order_ab"], pair["order_ba"])
        if not rival or not judge or any(v not in VOTES for v in votes):
            # One order missing is half a pair. It can't count as a win or be dropped.
            errors.append(f"PAIR_INVALID:{index}")
            continue
        if rival == names["candidate"]:
            errors.append(f"RIVAL_IS_CANDIDATE:{index}")
            continue
        if judge in barred:
            errors.append(f"JUDGE_IS_MAKER:{index}")
            continue
        if (rival, judge) in seen:
            errors.append(f"DUPLICATE_PAIR:{index}")
            continue
        seen.add((rival, judge))
        won = votes == ("candidate", "candidate")
        total += 1
        wins += won
        tally = per_rival.setdefault(rival, [0, 0])
        tally[0] += won
        tally[1] += 1
        if rival == names["top_rival"]:
            top_total += 1
            top_wins += won

    if names["top_rival"] and not top_total:
        errors.append("TOP_RIVAL_NOT_JUDGED")
    # Integer arithmetic. 3 of 5 is exactly the bar and 59.9% is not.
    clears_bar = total > 0 and wins * 100 >= WIN_BAR_PERCENT * total
    beats_top = top_total > 0 and top_wins == top_total
    computed = "CERTIFIED" if clears_bar and beats_top and not errors else "NOT_CERTIFIED"
    report.update(
        computed=computed, pairs=total, pair_wins=wins, clears_60_percent=clears_bar,
        top_rival_pairs=top_total, top_rival_wins=top_wins, beats_top_rival=beats_top,
        per_rival={name: {"wins": w, "pairs": n} for name, (w, n) in sorted(per_rival.items())},
    )
    if claimed == "CERTIFIED" and computed != "CERTIFIED":
        if total and not clears_bar:
            errors.append("BELOW_60_PERCENT_OF_PAIRS")
        if top_total and not beats_top:
            errors.append("TOP_RIVAL_NOT_BEATEN")
        errors.append("CLAIM_NOT_SUPPORTED")
    report["ok"] = not errors
    return report


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", required=True, help="JSON receipt path (or '-' for stdin)")


def run(args: argparse.Namespace) -> int:
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        receipt = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        receipt = None
    report = check_receipt(receipt)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", help="JSON receipt path (or '-' for stdin)")
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
