#!/usr/bin/env python3
"""Fail-closed verifier for the Frontier-Research-First Gate (Anti-Pretraining-Ego Law).

Checks a JSON or Markdown research receipt before any new technical project,
module/pipeline architecture, stack/model/tool selection, or capability rejection.

Usage:
  python scripts/frontier_research_gate.py check RESEARCH-RECEIPT.json
  python scripts/frontier_research_gate.py check RESEARCH-RECEIPT.md --max-age-days 30
  python scripts/verify_proof_loop.py check-frontier-research --input RESEARCH-RECEIPT.json

Exit codes:
  0 - PASS (live tri-source sweep verified, runnable vs vaporware separated)
  2 - BLOCK_PRETRAINING_EGO or INVALID_INPUT
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata
from urllib.parse import urlparse

REQUIRED_CHANNELS: tuple[str, ...] = ("paper", "social_demo", "repo_package")
VALID_DECISION_TYPES: tuple[str, ...] = (
    "new_project",
    "architecture",
    "stack_selection",
    "capability_rejection",
)
VALID_STATUSES: tuple[str, ...] = ("verified_runnable", "paper_only", "closed_demo")
DEFAULT_MAX_AGE_DAYS = 90
MAX_ALLOWED_WINDOW_DAYS = 90
SEARCH_EVIDENCE_MAX_STALE_DAYS = 7

FILLER = {
    "", "tbd", "todo", "tba", "na", "none", "null", "unknown", "unsure", "pending", "later",
    "good", "great", "fine", "ok", "okay", "yes", "no", "true", "false", "placeholder", "test",
    "example", "sample", "filler", "something", "whatever", "loremipsum", "notapplicable",
    "tobedetermined", "tobedecided", "tobeconfirmed", "notyet", "notavailable", "fixme", "xxx",
    "noneed", "notneeded", "noneyet", "fillmein", "inserttext", "lipsum", "asdf", "blah",
}

PRETRAINING_APPEAL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:from|based\s+on)\s+my\s+(?:pre)?training\b", re.IGNORECASE),
    re.compile(r"\b(?:as\s+of|past|beyond)\s+my\s+(?:training|knowledge)\s+cutoff\b", re.IGNORECASE),
    re.compile(r"\bmy\s+(?:training|knowledge)\s+cutoff\b", re.IGNORECASE),
    re.compile(r"\bfrom\s+(?:pretraining\s+)?memory\s+alone\b", re.IGNORECASE),
    re.compile(r"\bas\s+far\s+as\s+I(?:\s+know|(?:\s+am|['\u2019]m)\s+aware)\b", re.IGNORECASE),
    re.compile(r"\b(?:probably|likely)\s+(?:does\s+not|doesn't)\s+exist(?:\s+yet)?\b", re.IGNORECASE),
    re.compile(
        r"\bto\s+my\s+knowledge(?:\s+alone)?\s*,?\s*(?:this|that|it|there)?\s*"
        r"(?:does\s+not|doesn't|isn't|is\s+not|cannot|can't)\s+(?:exist|run|work)\b",
        re.IGNORECASE,
    ),
)

FENCED_JSON_RE = re.compile(
    r"```(?:json|frontier-research)\s*\n(.*?)\n```",
    re.DOTALL | re.IGNORECASE,
)


def _clean_key(value: object) -> str:
    """Normalize text and reject empty or filler placeholders."""
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKC", value).casefold()
    words = re.findall(r"[^\W_]+", text)
    key = "".join(words)
    if key in {"x", "xx", "foo", "bar", "baz"}:
        return ""
    if any(word in {"tbd", "todo", "placeholder", "fixme"} for word in words):
        return ""
    if key in FILLER or all(word in FILLER or word.isdigit() for word in words):
        return ""
    return key


def _parse_iso_date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    try:
        parsed = date.fromisoformat(stripped)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == stripped else None


def _normalize_url(value: object) -> str | None:
    """Validate an http(s) URL with a real host and return a normalized key for deduping."""
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or any(ch.isspace() for ch in raw):
        return None
    parsed = urlparse(raw)
    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    host = (parsed.hostname or "").lower()
    if not host or "." not in host or host in {"example.invalid", "tbd.invalid"}:
        return None
    if parsed.path in {"", "/"} and not parsed.query:
        # Require a specific primary source path (paper, post, or repo), not just a bare homepage.
        return None
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{parsed.scheme.lower()}://{host}{path}{query}"


def _has_pretraining_appeal(text: object) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    return any(pattern.search(text) for pattern in PRETRAINING_APPEAL_PATTERNS)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _invalid_constant(value: str) -> Any:
    raise ValueError(f"non-finite JSON number: {value}")


def _parse_markdown_table(lines: list[str]) -> list[dict[str, str]]:
    table_lines = [line.strip() for line in lines if line.strip().startswith("|") and line.strip().endswith("|")]
    if len(table_lines) < 3:
        return []
    headers = [cell.strip().lower().replace(" ", "_") for cell in table_lines[0].strip("|").split("|")]
    sep_cells = [cell.strip() for cell in table_lines[1].strip("|").split("|")]
    if not headers or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in sep_cells):
        return []
    rows: list[dict[str, str]] = []
    for raw_row in table_lines[2:]:
        cells = [cell.strip() for cell in raw_row.strip("|").split("|")]
        if len(cells) != len(headers):
            raise ValueError("malformed markdown table row width")
        row = {header: cell for header, cell in zip(headers, cells) if cell != ""}
        # Accept 'date' as a readable alias for 'published_date'.
        if "date" in row and "published_date" not in row:
            row["published_date"] = row.pop("date")
        rows.append(row)
    return rows


def parse_markdown_receipt(text: str) -> dict[str, Any]:
    """Parse either a fenced JSON block or structured Markdown sections/tables."""
    fenced = FENCED_JSON_RE.findall(text)
    if len(fenced) > 1:
        raise ValueError("multiple fenced JSON blocks found; include exactly one receipt block")
    if len(fenced) == 1:
        parsed = json.loads(fenced[0], object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
        if not isinstance(parsed, dict):
            raise ValueError("fenced receipt block must be a JSON object")
        return parsed

    receipt: dict[str, Any] = {"sources": [], "candidates": []}
    sections: dict[str, list[str]] = {"_top": []}
    current = "_top"
    for line in text.splitlines():
        heading = re.match(r"^#{2,3}\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip().lower()
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)

    meta_lines = sections.get("_top", []) + sections.get("metadata", []) + sections.get("decision", [])
    meta_keys = {
        "topic", "as_of", "decision_type", "decision", "recency_window_days", "rejection_evidence",
    }
    for line in meta_lines:
        match = re.match(r"^\s*(?:[-*]\s+)?\*{0,2}([a-z_]+)\*{0,2}\s*:\s*(.+?)\s*$", line, re.IGNORECASE)
        if not match:
            continue
        key = match.group(1).strip().lower()
        val = match.group(2).strip().strip("`")
        if key in meta_keys:
            if key == "recency_window_days":
                try:
                    receipt[key] = int(val)
                except ValueError as exc:
                    raise ValueError("recency_window_days must be an integer") from exc
            else:
                receipt[key] = val

    for title, body in sections.items():
        if "source" in title:
            receipt["sources"] = _parse_markdown_table(body)
        elif "candidate" in title:
            receipt["candidates"] = _parse_markdown_table(body)
        elif "no recent" in title or "search evidence" in title:
            receipt["no_recent_release_evidence"] = _parse_markdown_table(body)

    return receipt


def load_receipt(raw: str, suffix: str = "") -> dict[str, Any]:
    stripped = raw.lstrip("\ufeff").strip()
    if not stripped:
        raise ValueError("receipt input is empty")
    if suffix.lower() == ".json" or stripped.startswith("{"):
        parsed = json.loads(stripped, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
        if not isinstance(parsed, dict):
            raise ValueError("JSON receipt must be an object")
        return parsed
    return parse_markdown_receipt(stripped)


def check_receipt(receipt: object, *, max_age_days: int | None = None) -> dict[str, Any]:
    """Validate a Frontier-Research-First receipt. Fail-closed on any missing or stale proof."""
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return {
            "allowed": False,
            "decision": "INVALID_INPUT",
            "errors": ["RECEIPT_NOT_OBJECT"],
            "summary": {},
        }

    # 1. Required metadata
    if not _clean_key(receipt.get("topic")):
        errors.append("MISSING_FIELD:topic")

    as_of = _parse_iso_date(receipt.get("as_of"))
    if as_of is None:
        errors.append("INVALID_DATE:as_of")

    decision_type = receipt.get("decision_type")
    if not isinstance(decision_type, str) or decision_type not in VALID_DECISION_TYPES:
        errors.append(f"INVALID_DECISION_TYPE:{decision_type}")

    decision_text = receipt.get("decision")
    if not _clean_key(decision_text):
        errors.append("MISSING_FIELD:decision")
    elif _has_pretraining_appeal(decision_text):
        errors.append("PRETRAINING_MEMORY_APPEAL:decision")

    # Resolve recency window (1..90 days)
    window_days = max_age_days
    if window_days is None:
        raw_window = receipt.get("recency_window_days", DEFAULT_MAX_AGE_DAYS)
        if isinstance(raw_window, bool) or not isinstance(raw_window, int):
            errors.append("INVALID_RECENCY_WINDOW:must_be_int")
            window_days = DEFAULT_MAX_AGE_DAYS
        else:
            window_days = raw_window
    if not (1 <= window_days <= MAX_ALLOWED_WINDOW_DAYS):
        errors.append(f"INVALID_RECENCY_WINDOW:{window_days}_must_be_between_1_and_{MAX_ALLOWED_WINDOW_DAYS}")
        window_days = DEFAULT_MAX_AGE_DAYS

    # 2. Live tri-source sweep
    sources = receipt.get("sources")
    channel_counts = {channel: 0 for channel in REQUIRED_CHANNELS}
    seen_source_urls: set[str] = set()
    fresh_30d_count = 0
    fresh_window_count = 0

    if not isinstance(sources, list) or not sources:
        errors.append("MISSING_SOURCES:list_required")
    else:
        for idx, item in enumerate(sources):
            prefix = f"sources[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"INVALID_SOURCE:{prefix}")
                continue
            channel = item.get("channel")
            if not isinstance(channel, str) or channel not in REQUIRED_CHANNELS:
                errors.append(f"INVALID_CHANNEL:{prefix}:{channel}")
            else:
                channel_counts[channel] += 1
            if not _clean_key(item.get("title")):
                errors.append(f"MISSING_SOURCE_TITLE:{prefix}")
            norm_url = _normalize_url(item.get("url"))
            if norm_url is None:
                errors.append(f"INVALID_SOURCE_URL:{prefix}")
            elif norm_url in seen_source_urls:
                errors.append(f"DUPLICATE_SOURCE_URL:{prefix}")
            else:
                seen_source_urls.add(norm_url)
            pub_date = _parse_iso_date(item.get("published_date"))
            if pub_date is None:
                errors.append(f"INVALID_SOURCE_DATE:{prefix}")
            elif as_of is not None:
                age = (as_of - pub_date).days
                if age < 0:
                    errors.append(f"FUTURE_SOURCE_DATE:{prefix}:{pub_date.isoformat()}")
                else:
                    if age <= 30:
                        fresh_30d_count += 1
                    if age <= window_days:
                        fresh_window_count += 1

    for channel in REQUIRED_CHANNELS:
        if channel_counts[channel] == 0:
            errors.append(f"MISSING_CHANNEL:{channel}")

    # Recency enforcement (past 30-90 days; or explicit dated tri-channel zero-result search log)
    if as_of is not None and isinstance(sources, list) and sources and fresh_window_count == 0:
        no_recent = receipt.get("no_recent_release_evidence")
        if not isinstance(no_recent, list) or not no_recent:
            errors.append(f"STALE_SOURCES:no_source_within_{window_days}_days")
        else:
            ev_channels: set[str] = set()
            for idx, ev in enumerate(no_recent):
                ep = f"no_recent_release_evidence[{idx}]"
                if not isinstance(ev, dict):
                    errors.append(f"INVALID_SEARCH_EVIDENCE:{ep}")
                    continue
                ch = ev.get("channel")
                if not isinstance(ch, str) or ch not in REQUIRED_CHANNELS:
                    errors.append(f"INVALID_SEARCH_EVIDENCE_CHANNEL:{ep}")
                else:
                    ev_channels.add(ch)
                checked = _parse_iso_date(ev.get("checked_date"))
                if checked is None:
                    errors.append(f"INVALID_SEARCH_EVIDENCE_DATE:{ep}")
                else:
                    stale_age = (as_of - checked).days
                    if stale_age < 0 or stale_age > SEARCH_EVIDENCE_MAX_STALE_DAYS:
                        errors.append(f"STALE_OR_FUTURE_SEARCH_EVIDENCE:{ep}")
                if not _clean_key(ev.get("query")):
                    errors.append(f"MISSING_SEARCH_EVIDENCE_QUERY:{ep}")
                if not _clean_key(ev.get("result_summary")):
                    errors.append(f"MISSING_SEARCH_EVIDENCE_RESULT:{ep}")
            for channel in REQUIRED_CHANNELS:
                if channel not in ev_channels:
                    errors.append(f"MISSING_SEARCH_EVIDENCE_CHANNEL:{channel}")

    # 3. Runnable-vs-vaporware split
    candidates = receipt.get("candidates")
    status_counts = {status: 0 for status in VALID_STATUSES}
    seen_names: set[str] = set()
    runnable_without_disqualifier: list[str] = []

    if not isinstance(candidates, list) or not candidates:
        errors.append("MISSING_CANDIDATES:list_required")
    else:
        for idx, cand in enumerate(candidates):
            prefix = f"candidates[{idx}]"
            if not isinstance(cand, dict):
                errors.append(f"INVALID_CANDIDATE:{prefix}")
                continue
            name_key = _clean_key(cand.get("name"))
            if not name_key:
                errors.append(f"MISSING_CANDIDATE_NAME:{prefix}")
            elif name_key in seen_names:
                errors.append(f"DUPLICATE_CANDIDATE_NAME:{prefix}")
            else:
                seen_names.add(name_key)

            status = cand.get("status")
            if not isinstance(status, str) or status not in VALID_STATUSES:
                errors.append(f"INVALID_CANDIDATE_STATUS:{prefix}:{status}")
            else:
                status_counts[status] += 1

            if _normalize_url(cand.get("url")) is None:
                errors.append(f"INVALID_CANDIDATE_URL:{prefix}")

            cand_date = _parse_iso_date(cand.get("published_date"))
            if cand_date is None:
                errors.append(f"INVALID_CANDIDATE_DATE:{prefix}")
            elif as_of is not None and cand_date > as_of:
                errors.append(f"FUTURE_CANDIDATE_DATE:{prefix}:{cand_date.isoformat()}")

            for text_field in ("smoke_check", "limitation", "runnable_disqualifier", "notes"):
                if _has_pretraining_appeal(cand.get(text_field)):
                    errors.append(f"PRETRAINING_MEMORY_APPEAL:{prefix}.{text_field}")

            if status == "verified_runnable":
                for field in ("hardware_vram", "license", "smoke_check"):
                    if not _clean_key(cand.get(field)):
                        errors.append(f"MISSING_RUNNABLE_FIELD:{prefix}.{field}")
                if not _clean_key(cand.get("runnable_disqualifier")):
                    runnable_without_disqualifier.append(str(cand.get("name") or prefix))
            elif status in {"paper_only", "closed_demo"}:
                if not _clean_key(cand.get("limitation")):
                    errors.append(f"MISSING_VAPORWARE_LIMITATION:{prefix}.limitation")

    # 4. Decision consistency & anti-pretraining-ego rejection blocker
    if decision_type in {"new_project", "architecture", "stack_selection"}:
        if status_counts["verified_runnable"] == 0:
            errors.append("NO_VERIFIED_RUNNABLE_CANDIDATE")
    elif decision_type == "capability_rejection":
        rej = receipt.get("rejection_evidence")
        if not _clean_key(rej):
            errors.append("MISSING_REJECTION_EVIDENCE")
        elif _has_pretraining_appeal(rej):
            errors.append("PRETRAINING_MEMORY_APPEAL:rejection_evidence")
        for name in runnable_without_disqualifier:
            errors.append(f"UNJUSTIFIED_REJECTION_WITH_RUNNABLE_CANDIDATE:{name}")

    allowed = not errors
    return {
        "allowed": allowed,
        "decision": "PASS" if allowed else "BLOCK_PRETRAINING_EGO",
        "errors": errors,
        "summary": {
            "topic": receipt.get("topic") if isinstance(receipt.get("topic"), str) else "",
            "as_of": receipt.get("as_of") if isinstance(receipt.get("as_of"), str) else "",
            "decision_type": decision_type if isinstance(decision_type, str) else "",
            "recency_window_days": window_days,
            "channel_counts": channel_counts,
            "fresh_30d_count": fresh_30d_count,
            "fresh_window_count": fresh_window_count,
            "candidate_status_counts": status_counts,
        },
    }


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", required=True, help="Research receipt JSON or Markdown file path (or '-' for stdin)")
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=None,
        help="Override maximum source age in days (1-90; default 90)",
    )


def run_check(input_arg: str, max_age_days: int | None = None) -> int:
    try:
        if input_arg == "-":
            raw = sys.stdin.read()
            suffix = ""
        else:
            path = Path(input_arg)
            raw = path.read_text(encoding="utf-8-sig")
            suffix = path.suffix
        receipt = load_receipt(raw, suffix=suffix)
    except (OSError, ValueError, RecursionError) as exc:
        report = {
            "allowed": False,
            "decision": "INVALID_INPUT",
            "errors": [f"INVALID_INPUT:{exc}"],
            "summary": {},
        }
        print(json.dumps(report, indent=2))
        return 2

    report = check_receipt(receipt, max_age_days=max_age_days)
    print(json.dumps(report, indent=2))
    return 0 if report["allowed"] else 2


def run(args: argparse.Namespace) -> int:
    return run_check(args.input, max_age_days=args.max_age_days)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a Frontier-Research-First receipt (JSON or Markdown).")
    sub = parser.add_subparsers(dest="command")
    chk = sub.add_parser("check", help="Validate a JSON or Markdown research receipt")
    chk.add_argument("path", nargs="?", help="Path to receipt (.json or .md), or '-' for stdin")
    chk.add_argument("--input", dest="input_opt", help="Path to receipt (.json or .md), or '-' for stdin")
    chk.add_argument("--max-age-days", type=int, default=None, help="Maximum source age in days (1-90; default 90)")
    args = parser.parse_args(argv)
    if args.command != "check":
        parser.print_help(sys.stderr)
        return 2
    target = args.input_opt or args.path
    if not target:
        print(json.dumps({"allowed": False, "decision": "INVALID_INPUT", "errors": ["MISSING_INPUT_PATH"]}))
        return 2
    return run_check(target, max_age_days=args.max_age_days)


if __name__ == "__main__":
    raise SystemExit(main())
