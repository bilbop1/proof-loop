"""Whole-program projection and invariant checks. All comparisons use exact ratios."""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import json
import math
from pathlib import Path
import posixpath
import re
import sys
import unicodedata


def _key(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("Expected a nonblank printable identifier")
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _path(value):
    parts = _key(value).replace("\\", "/").split("/")
    result = posixpath.normpath("/".join(part.strip() for part in parts)).strip("/")
    if result in ("", ".", "..") or result.startswith("../"):
        raise ValueError(f"Invalid item path {value!r}")
    return result


def _strings(values, field, normalize=_key):
    if not isinstance(values, list):
        raise ValueError(f"{field} must be a list")
    return {normalize(item): item for item in values}


def _amount(value, field):
    if type(value) not in (int, float, Decimal) or not math.isfinite(value) or float(value) <= 0:
        raise ValueError(f"{field} must be a finite positive number")
    return Fraction(str(value))


def _count(value, field):
    if type(value) is not int or value < 1:
        raise ValueError(f"{field} must be a positive integer")
    return value


def _unit(unit, completed):
    if not isinstance(unit, dict):
        raise ValueError("Expected a unit object")
    fields = {"id", "value", "tags", "asset_ids", "format", "location", "corridor", "group", "slot",
              "expected_group"}
    fields.add("qa_passed" if completed else "proven_format_sample_id")
    if unknown := unit.keys() - fields:
        raise ValueError(f"Unknown unit fields: {sorted(unknown)}")
    uid = _key(unit.get("id"))
    for field in ("format", "group", "slot", "proven_format_sample_id"):
        if field in unit:
            _key(unit[field])
    if completed and unit.get("qa_passed", True) is not True:
        raise ValueError(f"{uid} has not passed QA")
    value = _amount(unit.get("value"), uid) if completed or "value" in unit else None
    return uid, value


def _items(unit):
    items = set(_strings(unit.get("asset_ids", []), "asset_ids", _path))
    for field in ("location", "corridor"):
        if field in unit:
            items.add(_path(unit[field]))
    if "location" in unit and "corridor" in unit:
        items.add(_path(unit["location"] + "/" + unit["corridor"]))
    return items


def _group(unit, aliases, fail):
    """Aliases are whole ID tokens, so 'east' never matches 'northeast'."""
    def canonical(name):
        key = _key(name)
        return aliases.get(key, key)

    actual = []
    if "group" in unit:
        actual.append(canonical(unit["group"]))
    if "location" in unit:
        actual.append(canonical(_path(unit["location"]).split("/")[0]))
    uid = _key(unit["id"])
    expected = {group for tag, group in aliases.items()
                if re.search(r"(?<![^\W_])" + re.escape(tag) + r"(?![^\W_])", uid)}
    if "expected_group" in unit:
        expected.add(canonical(unit["expected_group"]))
    if expected and (not actual or set(actual) != expected or len(expected) != 1):
        fail("GROUP_IDENTITY_MISMATCH", unit_id=unit["id"], expected=sorted(expected), actual=actual)
    return actual[0] if actual else None


def _evaluate(spec):
    required = {"target_min_total", "planned_total_units", "completed_units", "planned_units",
                "banned_items", "required_slots"}
    optional = {"min_distinct_groups", "fixed_total", "unit_label", "group_aliases"}
    if not isinstance(spec, dict):
        raise ValueError("Expected a program budget object")
    if missing := required - spec.keys():
        raise ValueError(f"Missing fields: {sorted(missing)}")
    if unknown := spec.keys() - required - optional:
        raise ValueError(f"Unknown fields: {sorted(unknown)}")
    target = _amount(spec["target_min_total"], "target_min_total")
    fixed = _amount(spec["fixed_total"], "fixed_total") if "fixed_total" in spec else 0
    label = " " + _key(spec["unit_label"]) if "unit_label" in spec else ""
    raw_aliases = spec.get("group_aliases", {})
    if not isinstance(raw_aliases, dict):
        raise ValueError("group_aliases must map ID tokens to group names")
    aliases = {_key(k): _key(v) for k, v in raw_aliases.items()}
    if len(aliases) != len(raw_aliases) or any(aliases.get(v, v) != v for v in aliases.values()):
        raise ValueError("Duplicate or conflicting group_aliases")
    total = _count(spec["planned_total_units"], "planned_total_units")
    completed, planned = spec["completed_units"], spec["planned_units"]
    if not isinstance(completed, list) or not completed or not isinstance(planned, list):
        raise ValueError("List all units, including at least one completed unit")
    if len(completed) + len(planned) != total:
        raise ValueError("Completed and planned counts must add up to planned_total_units")
    banned = _strings(spec["banned_items"], "banned_items", _path)
    slots = _strings(spec["required_slots"], "required_slots")
    minimum = _count(spec["min_distinct_groups"], "min_distinct_groups") if "min_distinct_groups" in spec else 0
    groups, seen, covered = set(), set(), set()
    samples, estimates, failures = {}, [], []

    def fail(code, **detail):
        failures.append(dict(code=code, **detail))

    for rows, done in ((completed, True), (planned, False)):
        for row in rows:
            uid, amount = _unit(row, done)
            if uid in seen:
                raise ValueError(f"Duplicate unit id {uid}")
            seen.add(uid)
            if done:
                samples[uid] = (row, amount)
            else:
                estimates.append((row, amount))
            covered.add(uid)
            covered.update(_strings(row.get("tags", []), "tags"))
            if "slot" in row:
                covered.add(_key(row["slot"]))
            group = _group(row, aliases, fail)
            if group:
                groups.add(group)
            items = _items(row)
            if banned and not items:
                fail("MISSING_ITEM_IDENTITY", unit_id=row["id"])
            for key, name in banned.items():
                if any(f"/{key}/" in f"/{item}/" for item in items):
                    fail("EXCLUDED_ITEM_REUSE", unit_id=row["id"], banned_item=name)

    bank = sum(value for _, value in samples.values())
    average = bank / len(completed)
    projected = bank + fixed
    for row, amount in estimates:
        expected = average if amount is None else amount
        if expected * 5 > average * 6 or "proven_format_sample_id" in row:
            ref = row.get("proven_format_sample_id")
            sample, measured = samples.get(_key(ref), ({}, 0)) if ref else ({}, 0)
            if (sample.get("qa_passed") is not True or "format" not in sample
                    or "format" not in row or _key(row["format"]) != _key(sample["format"])
                    or measured < expected):
                fail("UNPROVEN_FORMAT", unit_id=row["id"], expected_value=float(expected))
        projected += expected

    shortfall = max(0, target - projected)
    remaining = max(0, target - bank - fixed)
    planned_sum = projected - bank - fixed
    pace = planned_sum / len(planned) if planned else average
    needed = remaining / len(planned) if planned else None
    count = len(completed) + math.ceil(remaining / pace)
    progress = (f"{float(bank)}{label} / {float(target)}{label} ({float(100 * bank / target):.2f}%)"
                f" \u00b7 {len(completed)} certified \u00b7 {count} needed")
    if shortfall:
        fail("BUDGET_PROJECTED_SHORTFALL", shortfall=float(shortfall),
             required_avg_remaining=float(needed) if planned else None)
    for key, name in slots.items():
        if key not in covered:
            fail("MISSING_REQUIRED_SLOT", slot=name)
    if len(groups) < minimum:
        fail("COVERAGE_SHORTFALL", distinct_groups=len(groups), required=minimum)
    return dict(decision="HOLD" if failures else "PASS", allowed=not failures,
                reason_codes=list(dict.fromkeys(f["code"] for f in failures)), failures=failures,
                target_min_total=float(target), planned_total_units=total, completed_count=len(completed),
                remaining_count=len(planned), completed_sum=float(bank), completed_avg=float(average),
                banked_total=float(bank), fixed_total=float(fixed), units_needed_for_target=count,
                progress_line=progress, remaining_expected_sum=float(planned_sum), projected_total=float(projected),
                shortfall=float(shortfall), required_avg_remaining=float(needed) if planned else None,
                distinct_groups=len(groups))


def _invalid(error):
    return dict(decision="HOLD", allowed=False, reason_codes=["INVALID_PROGRAM_BUDGET"], error=str(error))


def evaluate_program_budget(spec):
    try:
        return _evaluate(spec)
    except (ValueError, ArithmeticError, TypeError) as exc:
        return _invalid(exc)


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate field {key!r}")
        obj[key] = value
    return obj


def run_program_budget(args):
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        result = evaluate_program_budget(json.loads(raw, parse_float=Decimal, object_pairs_hook=unique_fields))
    except (OSError, ValueError, ArithmeticError, RecursionError) as exc:
        result = _invalid(exc)
    print(json.dumps(result, allow_nan=False, indent=2))
    return 0 if result["allowed"] else 2
