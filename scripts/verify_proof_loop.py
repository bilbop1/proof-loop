#!/usr/bin/env python3
"""Zero-dependency self-check for the public proof-loop repository.

Validates:
1. All internal relative Markdown links and heading anchors resolve.
2. SKILL.md (and bundled skills) have valid YAML frontmatter (name, description).
3. Beginner front door (START-HERE.md, README.md, SKILL.md) enforces narrow starter
   authority (rejecting unprompted push/commit/delete wording), explicit opt-in
   widening, zero agent-ops jargon, explicit Stage 1 precedence over configured
   folders, explicit pre-configured authority for silent Stage 3 entry (never a
   lone ledger file), zero mandatory plan-tier questions, and Kill Stupid Questions.
4. Honest claims across all Markdown files (zero 100x hype or unmeasured
   cost-fraction multipliers like 1/20th-cost).
5. Genie read-only vs. human-blocker ledger ownership and stage-scoped reads have
   zero contradiction (rejecting any prose or bullet instructing Genie to mutate
   the ledger).
6. Zero personal-path, RFC 1918 / CGNAT private-IP (10/8, 172.16/12, 192.168/16,
   100.64/10), or personal-email leaks across the repo.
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
    "plan_tier": re.compile(r"(?:plan|subscription)\s+tier", re.IGNORECASE),
    "kill_gate": re.compile(r"\bkill-gates?\b", re.IGNORECASE),
    "fork_jargon": re.compile(r"\bforks?\b", re.IGNORECASE),
    "unproven_multiplier_hype": re.compile(r"\b(?:100|1000)\s*x\b", re.IGNORECASE),
}

REPO_WIDE_HYPE_PATTERNS: dict[str, re.Pattern[str]] = {
    "hundred_x_hype": re.compile(r"\b100\s*x\b", re.IGNORECASE),
    "unmeasured_cost_fraction": re.compile(
        r"\b1/\d+(?:st|nd|rd|th)?(?:\s*-\s*|\s+)(?:the\s+)?cost\b",
        re.IGNORECASE,
    ),
}

UNPROMPTED_PUSH_OR_COMMIT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:do\s+not|don't|never)\s+ask(?:\s+me|\s+the\s+user)?\s+(?:plainly\s+)?before\s+"
        r"(?:running\s+)?(?:uploading\s+changes\s*\(?\s*)?"
        r"(?:git\s+push|pushing|committing|saving\s+a?\s*snapshots?|deleting)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:git\s+)?(?:push|commit|delete\s+files?)\s+without\s+asking\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bauto-(?:push|commit)\s+(?:by\s+default|in\s+stage\s+1)\b",
        re.IGNORECASE,
    ),
)

PLAN_TIER_QUESTION_RE = re.compile(
    r"(?:ask|confirm|pick|choose|tell\s+me|name|diagnose|specify|state|select|require)"
    r"[^.!?\n]{0,80}(?:plan|subscription)\s+tier|"
    r"(?:plan|subscription)\s+tier[^.!?\n]{0,60}(?:question|first|before\s+starting|\?)",
    re.IGNORECASE,
)

PROHIBITION_RE = re.compile(
    r"\b(?:never|do\s+not|don't|must\s+not|cannot|can't|"
    r"without\s+(?:[a-z0-9-]+\s+){0,6}(?:asking|writing|editing|creating|updating|mutating|touching|modifying)|"
    r"instead\s+of\s+asking|stop\s+asking)\b",
    re.IGNORECASE,
)

PRIVACY_HYGIENE_PATTERNS: dict[str, re.Pattern[str]] = {
    "windows_user_path": re.compile(r"[A-Za-z]:[\\/]Users[\\/][A-Za-z0-9._-]+", re.IGNORECASE),
    "posix_home_path": re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[A-Za-z0-9._-]+/"),
    "private_ipv4": re.compile(
        r"\b(?:"
        r"192\.168\.\d{1,3}\.\d{1,3}|"
        r"172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|"
        r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
        r"100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}"
        r")\b"
    ),
    "personal_email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@(?!example\.(?:com|org|net)\b|localhost\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),
    "ssh_user_uri": re.compile(r"\bssh://[A-Za-z0-9._-]+@[A-Za-z0-9.-]+\b", re.IGNORECASE),
    "credential_token": re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})\b"),
}

SKILL_MAX_UTF8_BYTES = 12_000
MAX_PHYSICAL_LINE_CHARS = 600

LEDGER_MENTION_RE = re.compile(
    r"HUMAN-BLOCKERS\.(?:json|md)|\bledgers?\b",
    re.IGNORECASE,
)
MUTATION_VERB_RE = re.compile(
    r"\b(?:maintain|create|update|edit|mutate|repair|write|modify)(?:s|d|ing)?\b",
    re.IGNORECASE,
)
GENIE_AFFIRMATIVE_MUTATION_RE = re.compile(
    r"`?Genie`?(?:\s+blockers)?\s+(?:must|should|will|can|may|needs\s+to|has\s+to)?\s*"
    r"(?:maintain|create|update|edit|mutate|repair|write|modify)s?\b"
    r"[^.!?\n]*(?:HUMAN-BLOCKERS|ledger)",
    re.IGNORECASE,
)
NON_GENIE_OWNER_RE = re.compile(
    r"\b(?:normal\s+execution\s+sessions?|coordinator\s+or\s+worker)\b",
    re.IGNORECASE,
)


def iter_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in (".git", "__pycache__"))
        for name in sorted(filenames):
            if name.endswith(".pyc"):
                continue
            files.append(Path(dirpath) / name)
    return files


def markdown_heading_slugs(text: str) -> set[str]:
    slugs: set[str] = set()
    for heading in MARKDOWN_HEADING_RE.findall(text):
        slug = re.sub(r"[^\w\s-]", "", heading.lower()).strip()
        slugs.add(re.sub(r"\s", "-", slug))
    return slugs


def _split_clauses(text: str) -> list[str]:
    clauses: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        for part in re.split(r"(?<=[.!?])\s+(?=[A-Z`\"'*])|;\s+", stripped):
            part = part.strip()
            if part:
                clauses.append(part)
    return clauses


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


def _extract_skill_starter_surface(skill_text: str) -> str:
    """Return Front-Door, Stage 1, Stage 2, and Default Starter Authority sections."""
    parts: list[str] = []
    before_stage3 = re.split(r"^##\s+Stage\s+3\b", skill_text, maxsplit=1, flags=re.MULTILINE)[0]
    parts.append(before_stage3)
    default_auth = re.search(
        r"\*\*Default\s+Starter\s+Authority.*?(?=\*\*Stage\s+3\s+Autonomous|\Z)",
        skill_text,
        re.DOTALL | re.IGNORECASE,
    )
    if default_auth:
        parts.append(default_auth.group(0))
    return "\n\n".join(parts)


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

    # Anti-jargon check on beginner surfaces.
    for label, text in (("START-HERE.md", start_text), ("README.md", readme_text)):
        for name, pattern in BEGINNER_JARGON_PATTERNS.items():
            for match in pattern.finditer(text):
                errors.append(f"BEGINNER_SURFACE_JARGON:{label}:{name}:{match.group(0)}")

    # Reject unprompted push/commit/delete wording in starter prompts & Stage 1 defaults.
    starter_surfaces = (
        ("START-HERE.md", start_text),
        ("README.md", readme_text),
        ("SKILL.md#Stage1", _extract_skill_starter_surface(skill_text)),
    )
    for label, text in starter_surfaces:
        for pattern in UNPROMPTED_PUSH_OR_COMMIT_PATTERNS:
            for match in pattern.finditer(text):
                errors.append(f"UNPROMPTED_PUSH_OR_COMMIT:{label}:{match.group(0)}")

    # Reject mandatory plan-tier / subscription interrogation across START-HERE, README, SKILL.md.
    for label, text in (("START-HERE.md", start_text), ("README.md", readme_text), ("SKILL.md", skill_text)):
        for clause in _split_clauses(text):
            if PLAN_TIER_QUESTION_RE.search(clause) and not PROHIBITION_RE.search(clause):
                errors.append(f"MANDATORY_PLAN_TIER_QUESTION:{label}:{clause[:80]}")

    # Narrow default authority + explicit opt-in widening on beginner surfaces & SKILL.md.
    narrow_checks = [
        ("current_folder_only", re.compile(r"current\s+(?:project\s+|project/)?folder", re.IGNORECASE)),
        ("ask_before_git_push", re.compile(r"ask\s+(?:me\s+|the\s+user\s+)?plainly\s+before[^.\n]*git\s+push|asks\s+(?:first|plainly)\s+before[^.\n]*git\s+push", re.IGNORECASE)),
        ("explicit_opt_in_widening", re.compile(r"explicit\s+opt-in", re.IGNORECASE)),
    ]
    for label, text in (("START-HERE.md", start_text), ("README.md", readme_text), ("SKILL.md", skill_text)):
        for check_name, pattern in narrow_checks:
            if not pattern.search(text):
                errors.append(f"MISSING_NARROW_DEFAULT_RULE:{label}:{check_name}")

    # All-in-one automatic Stage 1 vs Stage 3 precedence, explicit trigger, & Kill Stupid Questions.
    skill_routing_checks = [
        ("front_door_routing_rule", re.compile(r"Front-Door\s+Routing\s+Rule", re.IGNORECASE)),
        ("stage1_precedence_in_configured_folder", re.compile(r"stay\s+in\s+\*\*Stage\s+1\s*\(First\s+Win\)\*\*|stay\s+in\s+Stage\s+1", re.IGNORECASE)),
        ("explicit_authority_not_lone_ledger", re.compile(r"Never\s+treat\s+a\s+lone\s+ledger\s+file", re.IGNORECASE)),
        ("existing_setup_stage3_turn1", re.compile(r"enter\s+Stage\s+3.*silently\s+on\s+Turn\s+1", re.IGNORECASE)),
        ("zero_beginner_walkthrough_configured", re.compile(r"zero\s+beginner\s+walkthrough", re.IGNORECASE)),
        ("no_plan_tier_question", re.compile(r"never\s+ask.*plan\s+tier|diagnose\s+their\s+(?:own\s+)?(?:subscription|plan)\s+tier", re.IGNORECASE)),
        ("kill_stupid_questions", re.compile(r"Kill\s+Stupid\s+Questions", re.IGNORECASE)),
        ("scoped_prior_inspection", re.compile(r"within\s+the\s+active\s+stage's\s+authorized\s+scope", re.IGNORECASE)),
    ]
    for check_name, pattern in skill_routing_checks:
        if not pattern.search(skill_text):
            errors.append(f"MISSING_SKILL_ROUTING_RULE:{check_name}")

    # 5-question Real-Beginner Check presence.
    numbered_questions = re.findall(r"^\s*[1-5]\.\s+\*\*.+\?\*\*", test_text, re.MULTILINE)
    if len(numbered_questions) < 5:
        errors.append(f"INCOMPLETE_REAL_BEGINNER_CHECK:found_{len(numbered_questions)}_of_5")

    return errors


def check_repo_wide_honest_claims(root: Path) -> list[str]:
    """Reject unproven 100x hype and unmeasured cost-fraction multipliers across all .md files."""
    errors: list[str] = []
    for doc in iter_repo_files(root):
        if doc.suffix.lower() != ".md":
            continue
        rel = doc.relative_to(root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for category, pattern in REPO_WIDE_HYPE_PATTERNS.items():
            for match in pattern.finditer(text):
                errors.append(f"UNPROVEN_HYPE_OR_FRACTION:{rel}:{category}:{match.group(0)}")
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
        ("active_stage_authorized_scope", re.compile(r"authorized\s+for\s+the\s+active\s+stage", re.IGNORECASE)),
    ]

    for label, text in targets:
        # Reject ANY prose sentence or bullet instructing Genie to mutate the ledger.
        for clause in _split_clauses(text):
            if GENIE_AFFIRMATIVE_MUTATION_RE.search(clause):
                errors.append(f"GENIE_LEDGER_MUTATION_CONTRADICTION:{label}:{clause[:80]}")
                continue
            if LEDGER_MENTION_RE.search(clause) and MUTATION_VERB_RE.search(clause):
                if not PROHIBITION_RE.search(clause) and not NON_GENIE_OWNER_RE.search(clause):
                    errors.append(f"GENIE_LEDGER_MUTATION_CONTRADICTION:{label}:{clause[:80]}")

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


def check_instruction_budget(root: Path) -> list[str]:
    """Enforce SKILL.md < 12,000 UTF-8 pure-ASCII bytes and <= 600 Unicode chars per physical Markdown line."""
    errors: list[str] = []
    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        skill_bytes = skill_path.read_bytes()
        if len(skill_bytes) >= SKILL_MAX_UTF8_BYTES:
            errors.append(f"SKILL_OVERSIZE:SKILL.md:{len(skill_bytes)}_bytes")
        if any(b > 127 for b in skill_bytes):
            errors.append("SKILL_NON_ASCII:SKILL.md")

    for doc in iter_repo_files(root):
        if doc.suffix.lower() != ".md":
            continue
        rel = doc.relative_to(root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), start=1):
            if len(line) > MAX_PHYSICAL_LINE_CHARS:
                errors.append(f"LINE_TOO_LONG:{rel}:{line_no}:{len(line)}_chars")
    return errors


def run_all_checks(root: Path) -> dict[str, list[str]]:
    return {
        "relative_links": check_relative_links(root),
        "skill_frontmatter": check_skill_frontmatter(root),
        "instruction_budget": check_instruction_budget(root),
        "beginner_and_routing": check_beginner_and_routing_invariants(root),
        "honest_claims": check_repo_wide_honest_claims(root),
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
