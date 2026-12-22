"""Fail-closed universal tombstone & viral-edge gate for creative work.

Prevents killed archetypes, deprecated aesthetics, and legacy non-viral assets from
ever resurfacing via historical view counts, stale ledgers, repurpose kits, or POCs,
and requires every creative concept/POC/template to declare a concrete competitive
viral edge before production.

Pure standard-library Python. Zero network calls. Zero private data.

  python scripts/killed_concepts.py check --registry KILLED-CONCEPTS.json --input candidate.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

REASON_KILLED_RESURFACED = "KILLED_CONCEPT_RESURFACED"
REASON_MISSING_VIRAL_EDGE = "MISSING_VIRAL_EDGE"
REASON_INVALID_REGISTRY = "INVALID_KILLED_REGISTRY"
REASON_INVALID_CANDIDATE = "INVALID_CANDIDATE_INPUT"

GENERIC_EDGE_PLACEHOLDERS = frozenset({
    "none",
    "n/a",
    "tbd",
    "todo",
    "viral",
    "good",
    "better",
    "engaging",
    "high quality",
    "looks good",
    "placeholder",
})


def load_registry(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"killed-concepts registry missing: {p}")
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("killed_concepts"), list):
        raise ValueError("registry must be a JSON object with a 'killed_concepts' list")
    for idx, entry in enumerate(data["killed_concepts"]):
        if not isinstance(entry, dict):
            raise ValueError(f"killed_concepts[{idx}] must be an object")
        for req in ("id", "scope", "reason", "replacement_mandate"):
            if not isinstance(entry.get(req), str) or not entry[req].strip():
                raise ValueError(f"killed_concepts[{idx}] missing non-empty string '{req}'")
        patterns = entry.get("banned_patterns", [])
        ids = entry.get("banned_ids", [])
        if not isinstance(patterns, list) or not isinstance(ids, list):
            raise ValueError(f"killed_concepts[{idx}] banned_patterns and banned_ids must be lists")
        if not patterns and not ids:
            raise ValueError(f"killed_concepts[{idx}] must define at least one banned_id or banned_pattern")
        for pat in patterns:
            if not isinstance(pat, str) or not pat.strip():
                raise ValueError(f"killed_concepts[{idx}] contains empty pattern")
            re.compile(pat, re.IGNORECASE)
    return data


def _collect_strings(obj: Any) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            # Never inspect the viral_edge's own negative contrast field if explicitly marked excluded,
            # but DO inspect all content, source, id, title, copy, image, and prompt fields.
            if k == "ruled_out_cliches":
                continue
            out.extend(_collect_strings(v))
    elif isinstance(obj, list):
        for item in obj:
            out.extend(_collect_strings(item))
    return out


def _collect_ids(candidate: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    for key in ("id", "item_id", "post_id", "source_id", "asset_id", "slug"):
        val = candidate.get(key)
        if isinstance(val, str) and val.strip():
            found.add(val.strip().lower())
    for key in ("source_ids", "asset_ids", "tags"):
        val = candidate.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    found.add(item.strip().lower())
    return found


def _validate_viral_edge(candidate: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    edge = candidate.get("viral_edge_vs_rival")
    if not isinstance(edge, dict):
        return [f"{REASON_MISSING_VIRAL_EDGE}: candidate must include a 'viral_edge_vs_rival' object"]
    rival = edge.get("rival_ref")
    why_beats = edge.get("why_this_beats_rival")
    hook = edge.get("scroll_stop_hook")
    if not isinstance(rival, str) or len(rival.strip()) < 4 or rival.strip().lower() in GENERIC_EDGE_PLACEHOLDERS:
        errors.append(f"{REASON_MISSING_VIRAL_EDGE}: viral_edge_vs_rival.rival_ref must name a concrete real competitor")
    if not isinstance(why_beats, str) or len(why_beats.strip()) < 15 or why_beats.strip().lower() in GENERIC_EDGE_PLACEHOLDERS:
        errors.append(f"{REASON_MISSING_VIRAL_EDGE}: viral_edge_vs_rival.why_this_beats_rival must explain the concrete edge (>=15 chars)")
    if not isinstance(hook, str) or len(hook.strip()) < 10 or hook.strip().lower() in GENERIC_EDGE_PLACEHOLDERS:
        errors.append(f"{REASON_MISSING_VIRAL_EDGE}: viral_edge_vs_rival.scroll_stop_hook must state the concrete 0-3s hook (>=10 chars)")
    return errors


def evaluate_candidate(
    candidate: dict[str, Any],
    registry: dict[str, Any],
    *,
    scope: str | None = None,
    require_viral_edge: bool = True,
) -> dict[str, Any]:
    if not isinstance(candidate, dict):
        return {
            "ok": False,
            "exit_code": 2,
            "decision": "HOLD",
            "reason_codes": [REASON_INVALID_CANDIDATE],
            "matches": [],
            "errors": ["candidate must be a JSON object"],
        }

    eff_scope = (scope or str(candidate.get("scope") or candidate.get("project") or "global")).strip().lower()
    haystack = "\n".join(_collect_strings(candidate))
    cand_ids = _collect_ids(candidate)

    matches: list[dict[str, Any]] = []
    for entry in registry.get("killed_concepts", []):
        entry_scope = str(entry.get("scope", "global")).strip().lower()
        if entry_scope != "global" and eff_scope != "global" and entry_scope != eff_scope:
            continue

        matched_by: list[str] = []
        for bid in entry.get("banned_ids", []):
            if str(bid).strip().lower() in cand_ids:
                matched_by.append(f"id:{bid}")
        for pat in entry.get("banned_patterns", []):
            m = re.search(pat, haystack, re.IGNORECASE)
            if m:
                matched_by.append(f"pattern:{pat}->{m.group(0)!r}")

        if matched_by:
            matches.append({
                "killed_id": entry["id"],
                "scope": entry_scope,
                "killed_date": entry.get("killed_date", ""),
                "reason": entry["reason"],
                "replacement_mandate": entry["replacement_mandate"],
                "matched_by": matched_by,
            })

    reason_codes: list[str] = []
    errors: list[str] = []
    if matches:
        reason_codes.append(REASON_KILLED_RESURFACED)
        for m in matches:
            errors.append(
                f"{REASON_KILLED_RESURFACED} [{m['killed_id']}]: {m['reason']} "
                f"(matched {', '.join(m['matched_by'])}; use instead: {m['replacement_mandate']})"
            )

    if require_viral_edge:
        edge_errs = _validate_viral_edge(candidate)
        if edge_errs:
            reason_codes.append(REASON_MISSING_VIRAL_EDGE)
            errors.extend(edge_errs)

    ok = len(errors) == 0
    return {
        "ok": ok,
        "exit_code": 0 if ok else 2,
        "decision": "PASS" if ok else "HOLD",
        "scope": eff_scope,
        "reason_codes": reason_codes,
        "matches": matches,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    chk = sub.add_parser("check", help="Check a candidate creative brief/post/POC against killed concepts and viral edge")
    chk.add_argument("--registry", required=True, type=Path, help="Path to KILLED-CONCEPTS.json")
    chk.add_argument("--input", required=True, type=Path, help="Path to candidate JSON")
    chk.add_argument("--scope", default=None, help="Project scope override (default: candidate.scope or global)")
    chk.add_argument("--no-viral-edge", action="store_true", help="Skip viral_edge_vs_rival check (for non-creative checks)")

    val = sub.add_parser("validate-registry", help="Validate a KILLED-CONCEPTS.json registry file")
    val.add_argument("--registry", required=True, type=Path, help="Path to KILLED-CONCEPTS.json")

    args = parser.parse_args(argv)
    try:
        reg = load_registry(args.registry)
    except Exception as exc:
        print(json.dumps({"ok": False, "exit_code": 2, "reason_codes": [REASON_INVALID_REGISTRY], "errors": [str(exc)]}, indent=2))
        return 2

    if args.cmd == "validate-registry":
        out = {"ok": True, "exit_code": 0, "count": len(reg["killed_concepts"])}
        print(json.dumps(out, indent=2))
        return 0

    try:
        cand = json.loads(args.input.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        print(json.dumps({"ok": False, "exit_code": 2, "reason_codes": [REASON_INVALID_CANDIDATE], "errors": [str(exc)]}, indent=2))
        return 2

    res = evaluate_candidate(cand, reg, scope=args.scope, require_viral_edge=not args.no_viral_edge)
    print(json.dumps(res, indent=2))
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
