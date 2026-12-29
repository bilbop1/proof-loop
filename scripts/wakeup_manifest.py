#!/usr/bin/env python3
"""Validate per-lane WAKEUP-MANIFEST.json files for model-swap ignition.

Zero external dependencies. Fails closed (exit 2) when a manifest omits
explicit value profiles, negative controls, backup baselines, or independent
blind verification rules.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_SECTIONS: dict[str, tuple[str, ...]] = {
    "root_value_profile": (
        "objective",
        "competitor_benchmark",
        "tradeoff_weights",
        "external_walls",
    ),
    "wired_pipes": (
        "endpoints",
        "storage_rules",
        "health_probe_cmd",
    ),
    "negative_controls_and_kills": (
        "killed_concepts_ref",
        "rejected_hashes",
        "regression_cmd",
    ),
    "corpus_recall": (
        "fts_query_filter",
        "include_voice_transcripts",
    ),
    "backup_baseline": (
        "backup_dir",
        "manifest_sha256",
        "rollback_cmd",
    ),
    "ignition_protocol": (
        "branch_prefix",
        "speedrun_cmd",
        "blind_council_min_score",
        "verifier_diff_family",
    ),
}


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_manifest(data: Any) -> list[str]:
    """Return a list of violation strings; empty list means valid."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest root must be a JSON object"]

    if not _non_empty_str(data.get("lane_id")):
        errors.append("lane_id must be a non-empty string")

    rank = data.get("priority_rank")
    if isinstance(rank, bool) or not isinstance(rank, int) or rank < 1:
        errors.append("priority_rank must be an integer >= 1")

    for section, keys in REQUIRED_SECTIONS.items():
        block = data.get(section)
        if not isinstance(block, dict):
            errors.append(f"missing object section: {section}")
            continue
        for key in keys:
            if key not in block:
                errors.append(f"{section}.{key} is required")

    rvp = data.get("root_value_profile")
    if isinstance(rvp, dict):
        for key in ("objective", "competitor_benchmark"):
            if key in rvp and not _non_empty_str(rvp[key]):
                errors.append(f"root_value_profile.{key} must be a non-empty string")
        walls = rvp.get("external_walls")
        if "external_walls" in rvp and (
            not isinstance(walls, list)
            or not walls
            or not all(_non_empty_str(w) for w in walls)
        ):
            errors.append(
                "root_value_profile.external_walls must be a non-empty list of strings"
            )
        weights = rvp.get("tradeoff_weights")
        if "tradeoff_weights" in rvp and (
            not isinstance(weights, dict) or not weights
        ):
            errors.append(
                "root_value_profile.tradeoff_weights must be a non-empty object"
            )

    pipes = data.get("wired_pipes")
    if isinstance(pipes, dict):
        if "endpoints" in pipes and (
            not isinstance(pipes["endpoints"], list) or not pipes["endpoints"]
        ):
            errors.append("wired_pipes.endpoints must be a non-empty list")
        if "storage_rules" in pipes and not _non_empty_str(pipes["storage_rules"]):
            errors.append("wired_pipes.storage_rules must be a non-empty string")
        if "health_probe_cmd" in pipes and not _non_empty_str(
            pipes["health_probe_cmd"]
        ):
            errors.append("wired_pipes.health_probe_cmd must be a non-empty string")

    neg = data.get("negative_controls_and_kills")
    if isinstance(neg, dict):
        if "killed_concepts_ref" in neg and not _non_empty_str(
            neg["killed_concepts_ref"]
        ):
            errors.append(
                "negative_controls_and_kills.killed_concepts_ref must be a non-empty string"
            )
        if "rejected_hashes" in neg and not isinstance(neg["rejected_hashes"], list):
            errors.append(
                "negative_controls_and_kills.rejected_hashes must be a list"
            )
        if "regression_cmd" in neg and not _non_empty_str(neg["regression_cmd"]):
            errors.append(
                "negative_controls_and_kills.regression_cmd must be a non-empty string"
            )

    corpus = data.get("corpus_recall")
    if isinstance(corpus, dict):
        if "fts_query_filter" in corpus and not _non_empty_str(
            corpus["fts_query_filter"]
        ):
            errors.append("corpus_recall.fts_query_filter must be a non-empty string")
        if "include_voice_transcripts" in corpus and not isinstance(
            corpus["include_voice_transcripts"], bool
        ):
            errors.append("corpus_recall.include_voice_transcripts must be a boolean")

    backup = data.get("backup_baseline")
    if isinstance(backup, dict):
        for key in ("backup_dir", "manifest_sha256", "rollback_cmd"):
            if key in backup and not _non_empty_str(backup[key]):
                errors.append(f"backup_baseline.{key} must be a non-empty string")

    ign = data.get("ignition_protocol")
    if isinstance(ign, dict):
        for key in ("branch_prefix", "speedrun_cmd"):
            if key in ign and not _non_empty_str(ign[key]):
                errors.append(f"ignition_protocol.{key} must be a non-empty string")
        score = ign.get("blind_council_min_score")
        if "blind_council_min_score" in ign:
            if (
                isinstance(score, bool)
                or not isinstance(score, (int, float))
                or score < 8.5
                or score > 10.0
            ):
                errors.append(
                    "ignition_protocol.blind_council_min_score must be between 8.5 and 10.0"
                )
        if "verifier_diff_family" in ign and ign["verifier_diff_family"] is not True:
            errors.append(
                "ignition_protocol.verifier_diff_family must be true (writer cannot self-certify)"
            )

    return errors


def validate_file(path: Path) -> tuple[bool, list[str]]:
    if not path.is_file():
        return False, [f"manifest file not found: {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return False, [f"invalid JSON: {exc}"]
    errors = validate_manifest(data)
    return not errors, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate per-lane WAKEUP-MANIFEST.json files."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    val = sub.add_parser("validate", help="Validate a WAKEUP-MANIFEST.json file")
    val.add_argument("path", type=Path, help="Path to manifest JSON")
    val.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args(argv)

    ok, errors = validate_file(args.path)
    if args.json:
        print(json.dumps({"ok": ok, "path": str(args.path), "errors": errors}, indent=2))
    elif ok:
        print(f"PASS: valid wakeup manifest ({args.path.name})")
    else:
        print(f"FAIL: invalid wakeup manifest ({args.path.name})")
        for err in errors:
            print(f"  - {err}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
