#!/usr/bin/env python3
"""Compare what your internal checks predicted with what real viewers did.

  python scripts/attention_loop.py analyze --input records.json
  python scripts/attention_loop.py analyze --input -        # read stdin
  python scripts/attention_loop.py schema

Input is a JSON array with one record per item. Each channel is analyzed on its own.
Leave a metric null when the platform did not report it. Never estimate one.

Results are leads to test, not proof. Samples are small, and topic, timing and reach
all move the numbers. Nothing here edits a gate or publishes anything.

Prints one JSON report to stdout. Exit codes:
  0 - Analyzed, including an honest "no viewer data yet"
  2 - The input could not be trusted, so nothing was analyzed
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from statistics import fmean, median
import sys
from typing import Any

PRE_LAUNCH = "PRE_LAUNCH_NO_VIEWER_DATA"
NO_TELEMETRY = "PUBLISHED_NO_TELEMETRY"
ANALYZED = "ANALYZED"
BLIND_SPOT = "AI_BLIND_SPOT"
FATIGUE = "FORMULA_FATIGUE"
PRUNE = "CANDIDATE_GATE_PRUNE"
UNTESTED = "UNTESTED_AGAINST_VIEWERS"
UNCLEAR = "INCONCLUSIVE"
PERFECTIONISM = "PRE_LAUNCH_PERFECTIONISM_ALERT"

HARD_PREFIX = "hard:"
HIGH_AI_SCORE = 8.0
CTR_TARGET, RET30_TARGET = 6.0, 65.0
RUN_LIMIT = 3
DOMINANCE_LIMIT = 0.65
RECENT_WINDOW = 12
DECLINE_LIMIT = -0.15
MIN_GROUP = 3
MIN_TREND = 4
MIN_RANKED = 5
MAX_POLISH = 2
MAX_GATE_LOAD = 12

FIELDS: dict[str, str] = {
    "item_id": "Required. Unique within its channel.",
    "channel": "Required. Any stable label.",
    "published_at": "Required key. ISO date, ISO datetime with an offset, or null if unpublished.",
    "grammar_id": "Structural pattern of the piece, not its topic. Null if unlabeled.",
    "internal_ai_score": "0-10 score given before publishing.",
    "ctr_pct": "0-100 click-through rate.",
    "ret30_pct": "0-100 share still watching at 30 seconds.",
    "avd_pct": "0-100 average share of the piece watched.",
    "shares_per_1k": "Shares per 1,000 views.",
    "rpm_usd": "Revenue per 1,000 views.",
    "views": "Whole number of views at the latest reading.",
    "failed_soft_gates": f"Internal gates it failed. Prefix objective-defect gates with '{HARD_PREFIX}'.",
    "passed_gates": f"Internal gates it passed. Same '{HARD_PREFIX}' prefix rule.",
    "published": "Optional. true for an item known to be live whose date is unknown.",
    "views_matched": "Optional. Views at about the same age for every item, so old items get no head start.",
    "retired": "Optional. true if the owner killed this concept. It stays in the history and is never boosted.",
    "polish_cycles": "Optional. Whole number of rework rounds after the first complete version.",
}
PERCENTS = ("ctr_pct", "ret30_pct", "avd_pct")
METRICS = (*PERCENTS, "shares_per_1k", "rpm_usd", "views", "views_matched")
OUTCOMES = ("ret30_pct", "ctr_pct", "views_matched", "views")


class InputError(ValueError):
    """The records cannot be trusted."""


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InputError("duplicate key in a JSON object")
    return result


def _bad_constant(value: str) -> None:
    raise InputError(f"{value} is not a usable number")


def parse(text: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=_unique, parse_constant=_bad_constant)
    except InputError:
        raise
    except (ValueError, RecursionError) as exc:
        raise InputError(f"input is not valid JSON: {exc}") from None


def _when(value: Any, where: str) -> datetime | None:
    if value is None:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise InputError(f"{where}.published_at must be an ISO date, an ISO datetime or null") from None
    if moment.tzinfo is None:
        if len(value) > 10:
            raise InputError(f"{where}.published_at needs a UTC offset")
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def _number(record: dict[str, Any], key: str, where: str, high: float = math.inf, whole: bool = False) -> None:
    value = record.get(key)
    if value is None:
        return
    if type(value) not in ((int,) if whole else (int, float)) or not math.isfinite(value) or not 0 <= value <= high:
        kind = "a whole number" if whole else "a number"
        raise InputError(f"{where}.{key} must be {kind} from 0" + (f" to {high:g}" if high < math.inf else " up"))


def validate(data: Any) -> list[dict[str, Any]]:
    """Return clean records, or raise on the first thing that cannot be trusted."""
    if not isinstance(data, list):
        raise InputError("input must be a JSON array of records")
    seen: set[tuple[str, str]] = set()
    records = []
    for index, raw in enumerate(data):
        where = f"records[{index}]"
        if not isinstance(raw, dict):
            raise InputError(f"{where} must be an object")
        if unknown := sorted(raw.keys() - FIELDS.keys()):
            raise InputError(f"{where} has unknown fields: {', '.join(unknown)}")
        for key in ("item_id", "channel"):
            if not isinstance(raw.get(key), str) or not raw[key].strip():
                raise InputError(f"{where}.{key} must be a non-empty string")
        if "published_at" not in raw:
            raise InputError(f"{where}.published_at is required; use null if it is unpublished")
        identity = (raw["channel"], raw["item_id"])
        if identity in seen:
            raise InputError(f"{where} repeats item {raw['item_id']!r}")
        seen.add(identity)

        grammar = raw.get("grammar_id")
        if grammar is not None and (not isinstance(grammar, str) or not grammar.strip()):
            raise InputError(f"{where}.grammar_id must be a non-empty string or null")
        _number(raw, "internal_ai_score", where, 10)
        for key in PERCENTS:
            _number(raw, key, where, 100)
        for key in ("shares_per_1k", "rpm_usd"):
            _number(raw, key, where)
        for key in ("views", "views_matched", "polish_cycles"):
            _number(raw, key, where, whole=True)
        for key in ("published", "retired"):
            if key in raw and type(raw[key]) is not bool:
                raise InputError(f"{where}.{key} must be true or false")

        gates = {}
        for key in ("failed_soft_gates", "passed_gates"):
            gates[key] = [] if raw.get(key) is None else raw[key]
            names = gates[key]
            if not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names):
                raise InputError(f"{where}.{key} must be a list of gate names")
            if len(set(names)) != len(names):
                raise InputError(f"{where}.{key} repeats a gate")
        if set(gates["failed_soft_gates"]) & set(gates["passed_gates"]):
            raise InputError(f"{where} both passed and failed the same gate")

        moment = _when(raw["published_at"], where)
        published = raw.get("published", moment is not None)
        if moment is not None and not published:
            raise InputError(f"{where} has a publish date but says it is not published")
        if not published and any(raw.get(key) is not None for key in METRICS):
            raise InputError(f"{where} is unpublished but reports viewer metrics")
        records.append({**{key: raw.get(key) for key in FIELDS}, **gates, "published": published,
                        "retired": raw.get("retired", False), "_at": moment})
    return records


def _round(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(value, digits)


def _outcome_metric(items: list[dict[str, Any]]) -> str | None:
    """Prefer retention and clicks. Fall back to views only when neither is widely reported."""
    needed = max(MIN_GROUP, math.ceil(len(items) / 2))
    return next((key for key in OUTCOMES if sum(i[key] is not None for i in items) >= needed), None)


def _ranks(values: list[float]) -> list[float]:
    return [sum(o < v for o in values) + (sum(o == v for o in values) + 1) / 2 for v in values]


def _rank_agreement(items: list[dict[str, Any]], metric: str | None) -> dict[str, Any]:
    pairs = [(i["internal_ai_score"], i[metric]) for i in items
             if metric and i["internal_ai_score"] is not None and i[metric] is not None]
    result: dict[str, Any] = {"metric": metric, "n": len(pairs), "spearman": None}
    if len(pairs) >= MIN_RANKED:
        left, right = (_ranks(list(side)) for side in zip(*pairs))
        dx, dy = ([v - fmean(side) for v in side] for side in (left, right))
        scale = math.sqrt(sum(v * v for v in dx) * sum(v * v for v in dy))
        result["spearman"] = _round(sum(a * b for a, b in zip(dx, dy)) / scale) if scale else None
    return result


def calibration(items: list[dict[str, Any]], metric: str | None, ctr_floor: float, ret30_floor: float) -> dict[str, Any]:
    rows = []
    for item in items:
        score = item["internal_ai_score"]
        parts = [min(1.0, item[key] / target) for key, target in
                 (("ctr_pct", CTR_TARGET), ("ret30_pct", RET30_TARGET)) if item[key] is not None]
        if score is None or not parts:
            continue
        human = 10 * fmean(parts)
        low = [key for key, floor in (("ctr_pct", ctr_floor), ("ret30_pct", ret30_floor))
               if item[key] is not None and item[key] < floor]
        rows.append({"item_id": item["item_id"], "internal_ai_score": score, "human_score": _round(human),
                     "error": _round(score - human), "below_floor": low,
                     "flag": BLIND_SPOT if score >= HIGH_AI_SCORE and low else None})
    return {
        "status": "MEASURED" if rows else "NOT_MEASURABLE",
        "mean_absolute_error": _round(fmean(abs(r["error"]) for r in rows)) if rows else None,
        "items": rows,
        "rank_agreement": _rank_agreement(items, metric),
    }


def _trend(items: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    """Least-squares change from first to last item, as a share of the average."""
    values = [i[key] for i in items if i[key] is not None]
    if len(values) < MIN_TREND or not fmean(values):
        return None
    middle, average = (len(values) - 1) / 2, fmean(values)
    slope = sum((x - middle) * (y - average) for x, y in enumerate(values)) / sum(
        (x - middle) ** 2 for x in range(len(values)))
    change = slope * (len(values) - 1) / average
    return {"metric": key, "n": len(values), "change_share": _round(change, 3), "declining": change <= DECLINE_LIMIT}


def fatigue(items: list[dict[str, Any]]) -> dict[str, Any]:
    recent = sorted((i for i in items if i["_at"]), key=lambda i: (i["_at"], i["item_id"]))[-RECENT_WINDOW:]
    runs: list[dict[str, Any]] = []
    for item in recent:
        if runs and item["grammar_id"] and runs[-1]["grammar_id"] == item["grammar_id"]:
            runs[-1]["item_ids"].append(item["item_id"])
        else:
            runs.append({"grammar_id": item["grammar_id"], "item_ids": [item["item_id"]]})
    long_runs = [{**run, "length": len(run["item_ids"])} for run in runs
                 if run["grammar_id"] and len(run["item_ids"]) >= RUN_LIMIT]

    labels = [i["grammar_id"] for i in recent if i["grammar_id"]]
    top = min(set(labels), key=lambda g: (-labels.count(g), g)) if labels else None
    share = labels.count(top) / len(labels) if labels else None
    # Age-matched views are fairer, but a few of them must not hide the trend in the rest of the batch.
    matched = sum(i["views_matched"] is not None for i in recent)
    viewed = sum(i["views_matched"] is not None or i["views"] is not None for i in recent)
    views = "views_matched" if matched >= max(MIN_TREND, viewed / 2) else "views"
    trends = [t for t in (_trend(recent, "ret30_pct"), _trend(recent, views)) if t]
    dominated = bool(share and share > DOMINANCE_LIMIT and any(t["declining"] for t in trends))
    tired = sorted({run["grammar_id"] for run in long_runs} | ({top} if dominated else set()))
    return {
        "status": FATIGUE if tired else "OK" if len(labels) >= RUN_LIMIT else "NOT_MEASURABLE",
        "grammars": tired, "long_runs": long_runs, "items_checked": len(recent),
        "dominant_grammar": top, "dominant_share": _round(share), "declining_while_dominated": dominated,
        "trends": trends,
    }


def _gate_is_weak(items: list[dict[str, Any]], metric: str, inside: Any, outside: Any, better_inside: bool) -> bool | None:
    """Compare two groups. None means the answer changes when one item, or every retired item, is left out."""
    def weak(pool: list[dict[str, Any]]) -> bool | None:
        left = [i[metric] for i in pool if inside(i)]
        right = [i[metric] for i in pool if outside(i)]
        if not left or not right:
            return None
        return median(left) <= median(right) if better_inside else median(left) >= median(right)

    pools = [items, [i for i in items if not i["retired"]], *([o for o in items if o is not i] for i in items)]
    answers = {weak(pool) for pool in pools}
    return answers.pop() if len(answers) == 1 else None


def gate_review(items: list[dict[str, Any]], live: list[dict[str, Any]], metric: str | None) -> list[dict[str, Any]]:
    """Did failing this gate predict a worse result with viewers?"""
    measured = [i for i in live if metric and i[metric] is not None]
    rows = []
    for gate in sorted({g for i in items for g in (*i["failed_soft_gates"], *i["passed_gates"])}):
        failures = sum(gate in i["failed_soft_gates"] for i in items)
        failed = [i[metric] for i in measured if gate in i["failed_soft_gates"]]
        passed = [i[metric] for i in measured if gate in i["passed_gates"]]
        without = [i[metric] for i in measured if gate not in i["passed_gates"]]
        if gate.lower().startswith(HARD_PREFIX):
            verdict, why = "KEEP_HARD_GATE", "Objective defects stay blocked whatever the numbers say."
        elif failures < MIN_GROUP:
            verdict, why = "NOT_ENOUGH_DATA", f"It failed {failures} item(s). {MIN_GROUP} are needed."
        elif len(failed) >= MIN_GROUP or (len(passed) >= MIN_GROUP and len(without) >= MIN_GROUP):
            direct = len(failed) >= MIN_GROUP
            if direct:
                weak = _gate_is_weak(measured, metric, lambda i: gate in i["failed_soft_gates"],
                                     lambda i: gate not in i["failed_soft_gates"], False)
            else:
                weak = _gate_is_weak(measured, metric, lambda i: gate in i["passed_gates"],
                                     lambda i: gate not in i["passed_gates"], True)
            if direct and len(failed) == len(measured):
                verdict, why = UNCLEAR, "Every measured item failed it, so there is nothing to compare them with. Collect more."
            elif weak and failed and passed and median(failed) < median(passed):
                verdict, why = UNCLEAR, "Shipped items that failed it did worse than items that passed it. Keep it and collect more."
            elif weak is None:
                verdict, why = UNCLEAR, "The answer flips when one item, or the retired items, are left out. Collect more."
            elif direct:
                verdict = PRUNE if weak else "KEEP_PREDICTS_VIEWERS"
                why = f"Shipped items that failed it did {'as well as or better than' if weak else 'worse than'} the rest of the channel."
            else:
                verdict = PRUNE if weak else "KEEP_PREDICTS_VIEWERS"
                why = f"Shipped items that passed it did {'no better' if weak else 'better'} than shipped items without a pass."
        else:
            verdict, why = UNTESTED, "It blocks work, and too few items shipped without its pass to know if it helps."
        rows.append({
            "gate": gate, "verdict": verdict, "why": why, "failures": failures, "metric": metric,
            "shipped_failed": {"n": len(failed), "median": _round(median(failed)) if failed else None},
            "shipped_passed": {"n": len(passed), "median": _round(median(passed)) if passed else None},
            "shipped_without_pass": {"n": len(without), "median": _round(median(without)) if without else None},
        })
    return rows


def prelaunch(items: list[dict[str, Any]], has_data: bool) -> dict[str, Any]:
    waiting = [i for i in items if not i["published"]]
    over = [{"item_id": i["item_id"], "polish_cycles": i["polish_cycles"]} for i in waiting
            if (i["polish_cycles"] or 0) > MAX_POLISH]
    heavy = [{"item_id": i["item_id"], "gates": len(i["failed_soft_gates"]) + len(i["passed_gates"])}
             for i in waiting if len(i["failed_soft_gates"]) + len(i["passed_gates"]) > MAX_GATE_LOAD]
    return {"status": PERFECTIONISM if (over or heavy) and not has_data else "OK",
            "over_polish_limit": over, "over_gate_load": heavy}


def next_batch(live: list[dict[str, Any]], metric: str | None, tired: dict[str, Any], gates: list[dict[str, Any]],
               launch: dict[str, Any], ctr_floor: float, ret30_floor: float) -> list[dict[str, Any]]:
    moves: list[dict[str, Any]] = []

    def add(kind: str, target: str, action: str, weight: float | None, reason: str) -> None:
        moves.append({"kind": kind, "target": target, "action": action, "weight": weight, "reason": reason})

    measured = [i for i in live if metric and i[metric] is not None]
    middle = median(i[metric] for i in measured) if measured else 0
    for grammar in sorted({i["grammar_id"] for i in live if i["grammar_id"]}):
        values = [i[metric] for i in measured if i["grammar_id"] == grammar]
        ratio = median(values) / middle if values and middle else None
        evidence = f"{metric} is {ratio:.2f}x the channel median over {len(values)} item(s)" if ratio is not None else "no comparable result"
        if any(i["retired"] for i in live if i["grammar_id"] == grammar):
            add("grammar", grammar, "NO_INCREASE", 0.75, f"The owner retired work in this pattern; {evidence}.")
        elif grammar in tired["grammars"]:
            add("grammar", grammar, "VARY", 0.75, f"It repeated too often; {evidence}.")
        elif ratio is None or len(values) < MIN_GROUP:
            add("grammar", grammar, "RETEST", 1.0, f"Too few results to move it; {evidence}.")
        elif ratio >= 1.15:
            add("grammar", grammar, "INCREASE", 1.25, f"{evidence}.")
        elif ratio <= 0.85:
            add("grammar", grammar, "DECREASE", 0.75, f"{evidence}.")
        else:
            add("grammar", grammar, "HOLD", 1.0, f"{evidence}.")
    for key, floor, target in (("ret30_pct", ret30_floor, "first_30_seconds"), ("ctr_pct", ctr_floor, "title_and_thumbnail")):
        values = [i[key] for i in live if i[key] is not None]
        if values and median(values) < floor:
            add("hook", target, "REWORK", None, f"Median {key} is {median(values):g} over {len(values)} item(s), under the {floor:g} floor.")
    for row in gates:
        if row["verdict"] == PRUNE:
            add("gate", row["gate"], "LOG_ONLY_TRIAL", None, row["why"])
        elif row["verdict"] == UNTESTED:
            add("gate", row["gate"], "SHIP_A_HOLDOUT", None, row["why"])
    if launch["status"] == PERFECTIONISM:
        add("process", "pre_launch", "SHIP_OR_DROP", None,
            "No viewer has scored this channel yet. Clear hard defects, ship, then measure before adding a gate.")
    return moves


def analyze_channel(items: list[dict[str, Any]], ctr_floor: float, ret30_floor: float) -> dict[str, Any]:
    live = sorted((i for i in items if i["published"]),
                  key=lambda i: (i["_at"] is None, i["_at"] or datetime.min.replace(tzinfo=timezone.utc), i["item_id"]))
    measured = [i for i in live if any(i[key] is not None for key in METRICS)]
    metric = _outcome_metric(live) if live else None
    tired, gates = fatigue(live), gate_review(items, live, metric)
    launch = prelaunch(items, bool(measured))
    scores = calibration(live, metric, ctr_floor, ret30_floor)
    warnings = []
    if not live:
        warnings.append("Nothing is published. Do not add another internal gate until viewers have scored something.")
    elif not measured:
        warnings.append("Something is live but no viewer numbers were supplied. Collect them before the next change.")
    if metric in ("views", "views_matched"):
        warnings.append("Retention and click-through are missing, so comparisons use views, which also reflect reach.")
    if metric == "views" or any(t["metric"] == "views" for t in tired["trends"]):
        warnings.append("Views are not age-matched. Newer items look worse than they are.")
    flags = {r["flag"] for r in scores["items"]} | {r["verdict"] for r in gates} | {tired["status"], launch["status"]}
    return {
        "status": ANALYZED if measured else NO_TELEMETRY if live else PRE_LAUNCH,
        "flags": sorted(flags & {BLIND_SPOT, FATIGUE, PRUNE, UNTESTED, PERFECTIONISM}),
        "published_items": len(live), "items_with_viewer_data": len(measured),
        "unpublished_items": len(items) - len(live), "outcome_metric": metric,
        "calibration": scores, "formula_fatigue": tired, "gates": gates, "pre_launch": launch,
        "next_batch": next_batch(live, metric, tired, gates, launch, ctr_floor, ret30_floor),
        "warnings": warnings,
    }


def analyze(data: Any, *, ctr_floor: float = 3.0, ret30_floor: float = 40.0) -> dict[str, Any]:
    for name, floor in (("ctr_floor", ctr_floor), ("ret30_floor", ret30_floor)):
        if not math.isfinite(floor) or not 0 <= floor <= 100:
            raise InputError(f"{name} must be from 0 to 100")
    records = validate(data)
    channels = {name: analyze_channel([r for r in records if r["channel"] == name], ctr_floor, ret30_floor)
                for name in sorted({r["channel"] for r in records})}
    published = sum(c["published_items"] for c in channels.values())
    measured = sum(c["items_with_viewer_data"] for c in channels.values())
    return {
        "ok": True,
        "status": ANALYZED if measured else NO_TELEMETRY if published else PRE_LAUNCH,
        "published_items": published, "items_with_viewer_data": measured,
        "flags": sorted({flag for c in channels.values() for flag in c["flags"]}),
        "floors": {"ctr_pct": ctr_floor, "ret30_pct": ret30_floor},
        "warnings": [] if published else [
            "Nothing is published. More unvalidated gates cannot tell you what viewers want. Ship, then measure."],
        "channels": channels,
    }


def schema() -> dict[str, Any]:
    return {"input": "JSON array of records", "required": ["item_id", "channel", "published_at"], "fields": FIELDS}


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InputError(message)


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("analyze", help="Compare internal checks with platform results")
    run.add_argument("--input", required=True, help="JSON file path, or - for stdin")
    run.add_argument("--ctr-floor", type=float, default=3.0, help="Click-through percent that counts as a miss")
    run.add_argument("--ret30-floor", type=float, default=40.0, help="30-second retention percent that counts as a miss")
    commands.add_parser("schema", help="Describe the input record")
    try:
        args = parser.parse_args(argv)
        if args.command == "schema":
            report = schema()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            report = analyze(parse(raw.decode("utf-8-sig")), ctr_floor=args.ctr_floor, ret30_floor=args.ret30_floor)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "status": "INVALID_INPUT", "error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
