"""Dependency-free validation shared by both bootstrap entry points."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unicodedata


BIBLE = ("why_exist", "hidden_rules", "audience_tension", "mechanics_and_taste", "scalability")
PLATFORM = ("warmup_and_humanization", "niche_engagement_position", "native_entry_format",
            "sustainment_metric", "platform_falsifier")
FILLER = {
    "", "tbd", "todo", "tba", "na", "none", "null", "unknown", "unsure", "pending", "later",
    "good", "great", "fine", "ok", "okay", "yes", "no", "true", "false", "placeholder", "test",
    "example", "sample", "filler", "something", "whatever", "loremipsum", "notapplicable",
    "tobedetermined", "tobedecided", "tobeconfirmed", "notyet", "notavailable", "fixme", "xxx",
    "noneed", "notneeded", "noneyet", "fillmein", "inserttext", "lipsum", "asdf", "blah",
}


def _key(value: object, *, platform_name=False) -> str:
    """Ignore case, whitespace and punctuation when counting ideas or spotting filler."""
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKC", value).casefold()
    words = re.findall(r"[^\W_]+", text)
    key = "".join(words)
    if not platform_name and key in {"x", "xx", "foo", "bar", "baz"}:
        return ""
    if any(word in {"tbd", "todo", "placeholder"} for word in words):
        return ""
    if key in FILLER or all(w in FILLER or w.isdigit() for w in words):
        return ""
    return key


def check_bootstrap(brief: object) -> list[str]:
    """Return paths that need attention, without echoing the submitted answers."""
    if not isinstance(brief, dict):
        return ["brief"]
    errors = []

    def require(record, fields, prefix=""):
        for field in fields:
            if not isinstance(record, dict) or not _key(record.get(field)):
                errors.append(prefix + field)

    def distinct(items, minimum, path):
        keys = {_key(item) for item in items} if isinstance(items, list) else set()
        if "" in keys or len(keys) < minimum:
            errors.append(path)

    distinct(brief.get("banned_cliches"), 5, "banned_cliches")
    require(brief, ("non_art_constraint", "primary_evidence", "cheapest_falsifier"))
    threshold = brief.get("failure_threshold")
    numeric_cutoff = isinstance(threshold, str) and re.fullmatch(r"[<>]=?\s*\d+(?:\.\d+)?%?", threshold.strip())
    if not _key(threshold) and not numeric_cutoff:
        errors.append("failure_threshold")
    require(brief.get("universe_bible"), BIBLE, "universe_bible.")
    debate = brief.get("debate")
    if not isinstance(debate, dict):
        errors.append("debate")
    else:
        distinct(debate.get("mechanisms"), 3, "debate.mechanisms")
        require(debate.get("real_rival"), ("work", "evidence"), "debate.real_rival.")

    platforms = brief.get("platforms")
    if not isinstance(platforms, dict):
        errors.append("platforms")
    else:
        seen, research = set(), set()
        for name, entry in platforms.items():
            key = _key(name, platform_name=True)
            if not key or key in seen:
                errors.append("platforms.name")
            seen.add(key)
            require(entry, PLATFORM, f"platforms.{name}.")
            if isinstance(entry, dict):
                answers = tuple(_key(entry.get(field)) for field in PLATFORM)
                if answers in research or len(set(answers)) == 1:
                    errors.append(f"platforms.{name}.repeated_research")
                research.add(answers)
    return errors


def _unique_object(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate JSON key")
    return record


def _invalid_constant(value):
    raise ValueError("non-finite JSON number")


def run_bootstrap(args) -> int:
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        brief = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
        errors = check_bootstrap(brief)
    except (OSError, ValueError, RecursionError):
        errors = ["Unreadable or invalid JSON. Use unique keys and finite numbers."]
    print(json.dumps({"allowed": not errors, "decision": "HOLD_BOOTSTRAP" if errors else "PASS",
                      "errors": errors}))
    return 2 if errors else 0
