#!/usr/bin/env python3
"""Zero-dependency self-check for the public proof-loop repository.

Validates:
1. All internal relative Markdown links and heading anchors resolve.
2. SKILL.md (and bundled skills) have valid YAML frontmatter (name, description).
3. Beginner front door (START-HERE.md, README.md, SKILL.md) enforces narrow starter
   authority, explicit opt-in widening, zero agent-ops jargon, honest claims,
   automatic silent Stage 1 vs Stage 3 routing, and Kill Stupid Questions.
4. Genie read-only vs. human-blocker ledger ownership has zero contradiction.
5. Zero personal-path, private-IP, or personal-email leaks across the repo.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

MARKDOWN_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
MARKDOWN_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.MULTILINE)

BEGINNER_JARGON_PATTERNS: dict[str, re.Pattern[str]] = {
    "dag": re.compile(r"\bDAG\b"),
    "worktree": re.compile(r"\bworktrees?\b", re.IGNORECASE),
    "negative_control_falsifier": re.compile(r"negative-control\s+falsifier", re.IGNORECASE),
    "compaction_amnesia": re.compile(r"compaction\s+amnesia", re.IGNORECASE),
    "hot_route": re.compile(r"hot-route", re.IGNORECASE),
    "pool_headroom": re.compile(r"pool\s+headroom", re.IGNORECASE),
    "token_pool": re.compile(r"token\s+pools?", re.IGNORECASE),
    "plan_tier": re.compile(r"plan\s+tier", re.IGNORECASE),
    "unproven_multiplier_hype": re.compile(r"\b(?:100|1000)\s*x\b", re.IGNORECASE),
}

PRIVACY_HYGIENE_PATTERNS: dict[str, re.Pattern[str]] = {
    "windows_user_path": re.compile(r"[A-Za-z]:[\\/]Users[\\/][A-Za-z0-9._-]+", re.IGNORECASE),
    "posix_home_path": re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[A-Za-z0-9._-]+/"),
    "private_ipv4": re.compile(
        r"\b(?:"
        r"192\.168\.\d{1,3}\.\d{1,3}|"
        r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
        r"100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}"
        r")\b"
    ),
    "personal_email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@(?!example\.(?:com|org|net)\b|localhost\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),
}

# Affirmative directives inside Genie docs that would contradict Genie being read-only.
GENIE_MUTATION_CONTRADICTION_RE = re.compile(
    r"(?:^|\n)\s*[-*]\s*(?:Maintain|Create|Update|Edit|Write)\s+"
    r"(?:a\s+single\s+|one\s+|the\s+)?(?:canonical\s+)?(?:on-disk\s+)?"
    r"(?:human-blocker\s+)?ledger\b",
    re.IGNORECASE,
)


def iter_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            files.append(Path(dirpath) / name)
    return files


def markdown_heading_slugs(text: str) -> set[str]:
    slugs: set[str] = set()
    for heading in MARKDOWN_HEADING_RE.findall(text):
        slug = re.sub(r"[^\w\s-]", "", heading.lower()).strip()
        slugs.add(re.sub(r"\s", "-", slug))
    return slugs


def check_relative_links(root: Path) -> list[str]:
    errors: list[str] = []
    for doc in iter_repo_files(root):
        if doc.suffix.lower() != ".md":
            continue
        rel_doc = doc.relative_to(root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for target in MARKDOWN_LINK_RE.findall(text):
            if re.match(r"[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
                continue
            rel, _, anchor = target.partition("#")
            linked = (doc.parent / rel).resolve() if rel else doc.resolve()
            if linked.is_dir() and not anchor:
                continue
            if not linked.is_file():
                errors.append(f"BROKEN_LINK:{rel_doc} -> {target}")
            elif anchor and anchor not in markdown_heading_slugs(linked.read_text(encoding="utf-8")):
                errors.append(f"BROKEN_ANCHOR:{rel_doc} -> {target}")
    return errors


def parse_frontmatter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return None
    fields: dict[str, str] = {}
    for idx in range(1, len(lines)):
        line = lines[idx]
        if line.strip() == "---":
            return fields
        if ":" in line:
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return None


def check_skill_frontmatter(root: Path) -> list[str]:
    errors: list[str] = []
    skill_paths = [root / "SKILL.md"]
    genie_skill = root / "skills" / "genie" / "SKILL.md"
    if genie_skill.is_file():
        skill_paths.append(genie_skill)

    for skill_path in skill_paths:
        rel = skill_path.relative_to(root).as_posix()
        if not skill_path.is_file():
            errors.append(f"MISSING_SKILL:{rel}")
            continue
        fm = parse_frontmatter(skill_path.read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"INVALID_FRONTMATTER:{rel}")
            continue
        for key in ("name", "description"):
            if not fm.get(key):
                errors.append(f"MISSING_FRONTMATTER_FIELD:{rel}:{key}")
    return errors


def check_beginner_and_routing_invariants(root: Path) -> list[str]:
    errors: list[str] = []
    start_here = root / "START-HERE.md"
    readme = root / "README.md"
    skill = root / "SKILL.md"
    first_win_test = root / "references" / "first-win-test.md"

    for required in (start_here, readme, skill, first_win_test):
        if not required.is_file():
            errors.append(f"MISSING_REQUIRED_DOC:{required.relative_to(root).as_posix()}")

    if errors:
        return errors

    start_text = start_here.read_text(encoding="utf-8")
    readme_text = readme.read_text(encoding="utf-8")
    skill_text = skill.read_text(encoding="utf-8")
    test_text = first_win_test.read_text(encoding="utf-8")

    # START-HERE.md must stay concise and readable.
    start_lines = len(start_text.splitlines())
    if start_lines > 140:
        errors.append(f"START_HERE_TOO_LONG:{start_lines}_lines")

    if "START-HERE.md" not in readme_text:
        errors.append("README_MISSING_START_HERE_LINK")

    # Anti-jargon and honest-claims check on beginner surfaces.
    for label, text in (("START-HERE.md", start_text), ("README.md", readme_text)):
        for name, pattern in BEGINNER_JARGON_PATTERNS.items():
            for match in pattern.finditer(text):
                errors.append(f"BEGINNER_SURFACE_JARGON:{label}:{name}:{match.group(0)}")

    # Narrow default authority + explicit opt-in widening on beginner surfaces & SKILL.md.
    narrow_checks = [
        ("current_folder_only", re.compile(r"current\s+(?:project\s+|project/)?folder", re.IGNORECASE)),
        ("ask_before_git_push", re.compile(r"git\s+push", re.IGNORECASE)),
        ("explicit_opt_in_widening", re.compile(r"explicit\s+opt-in", re.IGNORECASE)),
    ]
    for label, text in (("START-HERE.md", start_text), ("README.md", readme_text), ("SKILL.md", skill_text)):
        for check_name, pattern in narrow_checks:
            if not pattern.search(text):
                errors.append(f"MISSING_NARROW_DEFAULT_RULE:{label}:{check_name}")

    # All-in-one automatic Stage 1 vs Stage 3 detection & Kill Stupid Questions in SKILL.md.
    skill_routing_checks = [
        ("front_door_routing_rule", re.compile(r"Front-Door\s+Routing\s+Rule", re.IGNORECASE)),
        ("stage1_silent_behind_the_scenes", re.compile(r"Stage\s+1\s*\(First\s+Win\)\s*\**\s*silently", re.IGNORECASE)),
        ("existing_setup_stage3_turn1", re.compile(r"Enter\s+Stage\s+3.*silently\s+on\s+Turn\s+1", re.IGNORECASE)),
        ("zero_beginner_walkthrough_configured", re.compile(r"zero\s+beginner\s+walkthrough", re.IGNORECASE)),
        ("no_plan_tier_question", re.compile(r"never\s+ask.*plan\s+tier|diagnose\s+their\s+(?:own\s+)?(?:subscription|plan)\s+tier", re.IGNORECASE)),
        ("kill_stupid_questions", re.compile(r"Kill\s+Stupid\s+Questions", re.IGNORECASE)),
        ("check_readable_before_asking", re.compile(r"inspect\s+what\s+is\s+already\s+readable", re.IGNORECASE)),
    ]
    for check_name, pattern in skill_routing_checks:
        if not pattern.search(skill_text):
            errors.append(f"MISSING_SKILL_ROUTING_RULE:{check_name}")

    # 5-question Real-Beginner Check presence.
    numbered_questions = re.findall(r"^\s*[1-5]\.\s+\*\*.+\?\*\*", test_text, re.MULTILINE)
    if len(numbered_questions) < 5:
        errors.append(f"INCOMPLETE_REAL_BEGINNER_CHECK:found_{len(numbered_questions)}_of_5")

    return errors


def _extract_genie_section(skill_text: str) -> str:
    match = re.search(r"^#{2,3}\s+3\.\s+Genie\b.*?(?=^#{2,3}\s+4\.|\Z)", skill_text, re.MULTILINE | re.DOTALL)
    return match.group(0) if match else ""


def check_genie_readonly_ledger_contract(root: Path) -> list[str]:
    errors: list[str] = []
    skill_path = root / "SKILL.md"
    genie_ref = root / "references" / "genie.md"
    genie_skill = root / "skills" / "genie" / "SKILL.md"

    targets: list[tuple[str, str]] = []
    if skill_path.is_file():
        genie_section = _extract_genie_section(skill_path.read_text(encoding="utf-8"))
        if not genie_section:
            errors.append("MISSING_GENIE_SECTION:SKILL.md")
        else:
            targets.append(("SKILL.md#Genie", genie_section))
    if genie_ref.is_file():
        targets.append(("references/genie.md", genie_ref.read_text(encoding="utf-8")))
    if genie_skill.is_file():
        targets.append(("skills/genie/SKILL.md", genie_skill.read_text(encoding="utf-8")))

    required_contract = [
        ("genie_never_mutates_ledger", re.compile(r"NEVER\s+creates?,\s*edits?,\s*(?:repairs?,\s*)?or\s+updates?\s+`?HUMAN-BLOCKERS\.json`?", re.IGNORECASE)),
        ("execution_sessions_own_ledger", re.compile(r"normal\s+execution\s+sessions", re.IGNORECASE)),
        ("reports_missing_or_stale_plainly", re.compile(r"no\s+ledger\s+exists\s+yet|looks?\s+stale", re.IGNORECASE)),
    ]

    for label, text in targets:
        if GENIE_MUTATION_CONTRADICTION_RE.search(text):
            errors.append(f"GENIE_LEDGER_MUTATION_CONTRADICTION:{label}")
        for check_name, pattern in required_contract:
            if not pattern.search(text):
                errors.append(f"MISSING_GENIE_CONTRACT:{label}:{check_name}")

    return errors


def check_privacy_hygiene(root: Path) -> list[str]:
    errors: list[str] = []
    for path in iter_repo_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root).as_posix()
        for category, pattern in PRIVACY_HYGIENE_PATTERNS.items():
            for match in pattern.finditer(text):
                errors.append(f"PRIVACY_LEAK:{rel}:{category}:{match.group(0)}")
    return errors


def run_all_checks(root: Path) -> dict[str, list[str]]:
    return {
        "relative_links": check_relative_links(root),
        "skill_frontmatter": check_skill_frontmatter(root),
        "beginner_and_routing": check_beginner_and_routing_invariants(root),
        "genie_readonly_ledger": check_genie_readonly_ledger_contract(root),
        "privacy_hygiene": check_privacy_hygiene(root),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify public proof-loop invariants.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to the proof-loop repository root.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"FAIL: repository root does not exist: {root}", file=sys.stderr)
        return 1

    results = run_all_checks(root)
    total_errors = sum(len(v) for v in results.values())
    for check_name, errors in results.items():
        status = "PASS" if not errors else "FAIL"
        print(f"[{status}] {check_name} ({len(errors)} issues)")
        for err in errors:
            print(f"  - {err}")

    if total_errors == 0:
        print("PASS: proof-loop self-check passed with 0 issues.")
        return 0
    print(f"FAIL: proof-loop self-check found {total_errors} issue(s).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
