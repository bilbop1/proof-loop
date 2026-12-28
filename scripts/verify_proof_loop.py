#!/usr/bin/env python3
"""Zero-dependency self-check for the public proof-loop repository.

Validates:
1. All internal relative Markdown links and heading anchors resolve.
2. SKILL.md and every bundled skills/*/SKILL.md have valid YAML frontmatter (name,
   description). Bundled skills are also pure ASCII, small, named after their folder,
   led by a quoted trigger phrase, never slash-locked (no disable-model-invocation),
   and keep their workflow contracts. README.md teaches every stackable command in
   one "one window" table, SKILL.md routes each one, and no public surface tells the
   user to skip Genie or hop between threads by hand.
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
7. Prose a person signs is routed through references/author-voice.md and
   scripts/voice_gate.py, and no personal voice profile sits in the repo.
8. references/upgrade-alerts.json is well formed and SKILL.md announces it up top.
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
    "credential_token": re.compile(
        r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|"
        r"sk-(?:ant|proj)-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16})\b"
    ),
    "private_host": re.compile(r"\b[\w.-]+\.(?:ts\.net|internal|lan)\b", re.I),
    "assigned_secret": re.compile(r"""\b(?:api[_-]?key|password|access_token)\s*[:=]\s*["']?[\w./+-]{8,}""", re.I),
}

SKILL_MAX_UTF8_BYTES = 12_000
BUNDLED_SKILL_MAX_UTF8_BYTES = 8_000
MAX_PHYSICAL_LINE_CHARS = 600

CONCEPT_SKILL = "deep-concept-bootstrap"
CONCEPT_PATH = Path("skills", CONCEPT_SKILL, "SKILL.md")
REQUIRED_BUNDLED_SKILLS = ("do-it-all", "catch-up", "full-stop", "genie", "video-editing-taste", "fault-dispute", "blast-radius", CONCEPT_SKILL)
STACKABLE_COMMANDS: tuple[str, ...] = (
    "catch up",
    "full stop",
    "blast radius",
    "blind test",
    "coldwater",
    "Genie",
    "Genie blockers",
    "good night",
)
QUOTED_TRIGGER_RE = re.compile(r"\"[^\"\n]{2,}\"")

ONE_WINDOW_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "one_window_heading": re.compile(r"^###\s+One\s+window,\s+zero\s+thread-dancing\s*$", re.IGNORECASE | re.MULTILINE),
    "user_stays_in_one_chat": re.compile(r"The\s+user\s+stays\s+in\s+one\s+chat", re.IGNORECASE),
    "every_command_from_one_chat": re.compile(r"Every\s+command\s+works\s+from\s+the\s+one\s+chat", re.IGNORECASE),
    "route_check_answer_here": re.compile(r"Route,\s+check,\s+answer\s+here", re.IGNORECASE),
    "sidebar_only": re.compile(r"human sidebar flag only.*never deletes history or changes schedules"),
    "auto_settle": re.compile(r"Automatically settle an agent-spawned worker or audit thread.*verified and delivered"),
    "keep_open": re.compile(r"active threads, human-messaged sessions, live hubs.*`Now`.*`TASKS.json` open"),
    "stale_jobs_only": re.compile(r"Cancel only stale schedules owned solely by dropped work"),
    "genie_stays_read_only": re.compile(r"`Genie`\s+stays\s+read-only", re.IGNORECASE),
    "thin_rules_file": re.compile(r"Keep\s+`AGENTS\.md`\s*/\s*`CLAUDE\.md`\s+thin", re.IGNORECASE),
}
ONE_WINDOW_SKILL_ROUTE_RE = re.compile(
    r"\*\*One\s+window:\*\*\s+the\s+user\s+stays\s+in\s+one\s+chat\s+and\s+never\s+hops\s+threads", re.IGNORECASE
)

README_COMMAND_GUIDE_PATTERNS: dict[str, re.Pattern[str]] = {
    "one_window_heading": re.compile(
        r"^##\s+One\s+window,\s+zero\s+thread-dancing\s+\(how\s+to\s+rub\s+the\s+Genie\)\s*$",
        re.IGNORECASE | re.MULTILINE,
    ),
    "cheat_sheet_columns": re.compile(r"^\|\s*Say\s*\|\s*What\s+happens\s*\|\s*Best\s+for\s*\|", re.IGNORECASE | re.MULTILINE),
    "stacking_example": re.compile(r"catch\s+up,\s+then\s+full\s+stop", re.IGNORECASE),
    "one_chat_promise": re.compile(r"You\s+stay\s+in\s+one\s+chat", re.IGNORECASE),
    "single_project_runs_here": re.compile(r"\*\*One\s+project\s+\(Stage\s+1\s+or\s+2\)\.\*\*", re.IGNORECASE),
    "many_projects_one_genie_chat": re.compile(r"\*\*Many\s+projects\s+\(Stage\s+3\)\.\*\*\s+Say\s+it\s+in\s+your\s+one\s+Genie\s+chat", re.IGNORECASE),
    "project_scoped_command_example": re.compile(r"`catch\s+up\s+the\s+\w+`", re.IGNORECASE),
    "never_open_another_tab": re.compile(r"You\s+never\s+open\s+another\s+tab", re.IGNORECASE),
    "genie_is_read_only": re.compile(r"`Genie`\s+and\s+`Genie\s+blockers`\s+only\s+look", re.IGNORECASE),
    "tstack_credit": re.compile(r"\]\(https://github\.com/t3dotgg/tstack\)"),
    "one_step_past_thread_hopping": re.compile(r"Proof\s+Loop\s+goes\s+one\s+step\s+further", re.IGNORECASE),
    "blind_checks_run_by_default": re.compile(r"\*\*Quality\s+checks\s+run\s+by\s+default\.\*\*\s+You\s+never\s+have\s+to\s+remember\s+to\s+ask", re.IGNORECASE),
    "blind_test_is_optional_override": re.compile(r"`blind\s+test`\s+is\s+only\s+there\s+for\s+when\s+you\s+want\s+to\s+pit\s+two\s+specific\s+options", re.IGNORECASE),
    "pinned_task_lists": re.compile(r"pins\s+a\s+tiny\s+`TASKS\.md`", re.IGNORECASE),
}

SKILL_DEFAULT_BEHAVIOR_PATTERNS: dict[str, re.Pattern[str]] = {
    "blind_proof_runs_automatically": re.compile(r"\*\*Runs\s+automatically\s+by\s+default:\*\*\s+before\s+any\s+creative\s+or\s+shippable\s+result", re.IGNORECASE),
    "blind_test_is_override_only": re.compile(r"`\"blind\s+test\"`\s+is\s+only\s+an\s+on-demand\s+override", re.IGNORECASE),
    "previous_best_included": re.compile(r"previous\s+best", re.IGNORECASE),
    "pinned_task_lists": re.compile(r"Read\s+the\s+project's\s+`TASKS\.md`\s+\(40\s+lines\s+max\)\s+on\s+turn\s+1", re.IGNORECASE),
}

PINNED_TASK_LIST_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "heading": re.compile(r"^##\s+Pinned\s+task\s+lists\s*$", re.IGNORECASE | re.MULTILINE),
    "project_list_40_lines": re.compile(r"Every\s+active\s+project\s+pins\s+a\s+`TASKS\.md`\s+of\s+40\s+lines\s+or\s+fewer", re.IGNORECASE),
    "four_sections": re.compile(r"`Now`,\s+`Next`,\s+`Waiting\s+on\s+Owner`,\s+`Recently\s+Done`"),
    "read_turn_1_update_before_finishing": re.compile(r"reads\s+it\s+on\s+turn\s+1\s+and\s+updates\s+it\s+before\s+finishing", re.IGNORECASE),
    "coordinator_rollup": re.compile(r"The\s+coordinator\s+keeps\s+a\s+thin\s+rollup\s+`TASKS\.md`", re.IGNORECASE),
    "freshness_check_48h": re.compile(r"more\s+than\s+48\s+hours", re.IGNORECASE),
    "dead_thread_pointer": re.compile(r"thread\s+that\s+was\s+settled\s+or\s+archived", re.IGNORECASE),
}

CREATIVE_RELEASE_LAW_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "heading": re.compile(r"^##\s+Creative\s+release\s+laws\s*$", re.IGNORECASE | re.MULTILINE),
    "rival_studio_ceo_gate": re.compile(r"Rival\s+Studio\s+CEO\s+Gate", re.IGNORECASE),
    "whole_piece_reviewed": re.compile(r"review\s+the\s+entire\s+piece", re.IGNORECASE),
    "proudly_publish": re.compile(r"proudly\s+publish\s+this\s+on\s+my\s+own\s+main\s+channel", re.IGNORECASE),
    "eleven_vs_eight": re.compile(r"11/10\s+against\s+an\s+8/10\s+rival", re.IGNORECASE),
    "no_partial_proof": re.compile(r"Never\s+surface\s+a\s+partial\s+proof", re.IGNORECASE),
    "never_ask_owner_for_rival": re.compile(r"never\s+ask\s+the\s+owner\s+for\s+a\s+rival\s+link", re.IGNORECASE),
    "stop_at_three": re.compile(r"Stop\s+at\s+3\.", re.IGNORECASE),
    "fourth_tweak_refused": re.compile(r"a\s+fourth\s+tweak\s+is\s+refused", re.IGNORECASE),
    "new_paradigm": re.compile(r"starts\s+clean\s+on\s+a\s+new\s+paradigm", re.IGNORECASE),
    "fast_full_context_reviews": re.compile(
        r"fastest,\s+cheapest\s+model\s+that\s+can\s+hold\s+the\s+whole\s+context", re.IGNORECASE
    ),
}
CREATIVE_RELEASE_LAW_SKILL_ROUTE = "(references/orchestrator.md#creative-release-laws)"
RESET_TERMS = ("First-Principles Assumption Reset", "goal_without_solution", "verified_facts",
               "dropped_assumption", "cheapest_falsifier")

# Zero-Ask Local Action Law: local work is done, never offered. Only the external walls get a question.
ZERO_ASK_LAW_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "heading": re.compile(r"^##\s+Zero-Ask\s+Local\s+Action\s+Law\s*$", re.IGNORECASE | re.MULTILINE),
    "stage_3_only": re.compile(r"Stage\s+3\s+only,\s+once\s+local\s+authority\s+is\s+active", re.IGNORECASE),
    "hard_ban_on_closers": re.compile(r"Hard\s+ban\s+on\s+permission-seeking\s+closers", re.IGNORECASE),
    "want_me_to": re.compile(r"\"Want\s+me\s+to\.\.\.\"", re.IGNORECASE),
    "should_i": re.compile(r"\"Should\s+I\.\.\.\"", re.IGNORECASE),
    "standing_by": re.compile(r"\"Standing\s+by\s+on\s+your\s+word\.\.\.\"", re.IGNORECASE),
    "let_me_know": re.compile(r"\"Let\s+me\s+know\s+if\s+you\s+want\s+me\s+to\.\.\.\"", re.IGNORECASE),
    "local_lock_is_not_a_wall": re.compile(r"A\s+local\s+script\s+lock\s+is\s+not\s+an\s+external\s+wall", re.IGNORECASE),
    "upgrade_guard_same_turn": re.compile(
        r"upgrade\s+the\s+local\s+guard\s+with\s+tests\s+and\s+run\s+it\s+in\s+the\s+same\s+turn", re.IGNORECASE
    ),
    "five_external_walls": re.compile(r"Ask\s+only\s+at\s+the\s+five\s+external\s+walls", re.IGNORECASE),
    "self_check": re.compile(r"Reread\s+the\s+last\s+line\s+of\s+the\s+reply", re.IGNORECASE),
}
ZERO_ASK_LAW_SKILL_ROUTE = "(references/orchestrator.md#zero-ask-local-action-law)"
ZERO_ASK_LAW_SKILL_PATTERNS: dict[str, re.Pattern[str]] = {
    "names_the_law": re.compile(r"Zero-Ask\s+Local\s+Action\s+Law", re.IGNORECASE),
    "bans_want_me_to": re.compile(r"never\s+close\s+with\s+\"Want\s+me\s+to\.\.\.\"", re.IGNORECASE),
    "upgrade_guard_same_turn": re.compile(
        r"upgrade\s+a\s+self-imposed\s+local\s+guard\s+with\s+tests\s+in\s+the\s+same\s+turn", re.IGNORECASE
    ),
    "ask_only_at_walls": re.compile(r"ask\s+only\s+at\s+the\s+external\s+walls", re.IGNORECASE),
}

# Author voice: prose a person signs comes from their real writing and passes the gate first.
AUTHOR_VOICE_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "never_generic": re.compile(r"Never\s+default\s+to\s+generic\s+model\s+prose", re.IGNORECASE),
    "author_only_box_stays_blank": re.compile(r"leave\s+the\s+box\s+blank", re.IGNORECASE),
    "profile_outside_repos": re.compile(r"\*\*outside\s+every\s+repository\*\*", re.IGNORECASE),
    "no_ai_samples": re.compile(r"\*\*Bad\s+samples:\*\*\s+anything\s+an\s+assistant\s+drafted", re.IGNORECASE),
    "ask_once": re.compile(r"ask\s+once\s+for\s+two\s+or\s+three\s+raw\s+voice\s+notes", re.IGNORECASE),
    "clean_edited_register": re.compile(r"^##\s+2\.\s+Draft\s+in\s+their\s+clean-edited\s+register", re.IGNORECASE | re.MULTILINE),
    "never_invent": re.compile(r"\*\*Don't\s+invent\*\*\s+facts", re.IGNORECASE),
    "run_gate": re.compile(r"python\s+scripts/voice_gate\.py"),
    "cold_voice_match": re.compile(r"Would\s+someone\s+who\s+knows\s+the\s+author\s+think\s+they\s+wrote\s+this", re.IGNORECASE),
    "pass_is_not_proof": re.compile(r"a\s+pass\s+is\s+never\s+the\s+final\s+word", re.IGNORECASE),
}

FRONTIER_RESEARCH_REFERENCE_PATTERNS: dict[str, re.Pattern[str]] = {
    "anti_pretraining_ego": re.compile(r"Never\s+trust\s+pretraining\s+memory", re.IGNORECASE),
    "recency_window": re.compile(r"past\s+30-90\s+days", re.IGNORECASE),
    "tri_source_paper": re.compile(r"`paper`"),
    "tri_source_social": re.compile(r"`social_demo`"),
    "tri_source_repo": re.compile(r"`repo_package`"),
    "status_runnable": re.compile(r"`verified_runnable`"),
    "status_paper_only": re.compile(r"`paper_only`"),
    "status_closed_demo": re.compile(r"`closed_demo`"),
    "run_gate": re.compile(r"python\s+scripts/frontier_research_gate\.py\s+check"),
}

# One window: no public surface may tell the user to skip Genie or hop between threads by hand.
ONE_WINDOW_SURFACES: tuple[str, ...] = ("README.md", "START-HERE.md", "SKILL.md", "references/orchestrator.md")
THREAD_HOPPING_ADVICE_PATTERNS: dict[str, re.Pattern[str]] = {
    "skip_genie": re.compile(r"\bskip(?:ping)?\s+(?:the\s+)?Genie\b", re.IGNORECASE),
    "skip_it_table_cell": re.compile(r"\|\s*Skip\s+it\s*\|", re.IGNORECASE),
    "direct_thread_versus": re.compile(r"\bDirect\s+thread\s+vs\b", re.IGNORECASE),
    "open_that_thread": re.compile(r"\bopen\s+(?:that|the|each)\s+(?:project's\s+|old\s+|owning\s+)?thread\s+and\s+(?:say|type)\b", re.IGNORECASE),
    "work_in_the_project_thread": re.compile(
        r"\b(?:work|talk)\s+(?:directly\s+)?(?:in|inside)\s+(?:that|the)\s+project's\s+(?:own\s+)?thread\b", re.IGNORECASE
    ),
    "go_do_it_in_that_thread": re.compile(r"\bgo\s+do\s+the\s+work\s+in\s+that\s+thread\b", re.IGNORECASE),
}
ONE_WINDOW_SKILL_CONTRACT = re.compile(r"Never\s+send\s+the\s+user\s+to\s+another\s+thread", re.IGNORECASE)

BUNDLED_SKILL_CONTRACTS: dict[str, dict[str, re.Pattern[str]]] = {
    "video-editing-taste": {
        "pacing": re.compile(r"## Pacing & Story"),
        "motion": re.compile(r"## Motion & Visual Focus Across Cuts"),
        "sound": re.compile(r"## Sound Design Across Cuts"),
        "audit": re.compile(r"## Pre-Judge Flow Audit Checklist"),
        "hold": re.compile(r"Hold blind judging"),
        **{f"rule_{n:02}": re.compile(rf"^\| #{n:02} (?:[^\s|][^|\n]*\| ){{4}}[^\s|][^|\n]*\|$", re.M)
           for n in range(1, 17)},
    },
    "catch-up": {
        "runs_from_one_coordinator_chat": re.compile(r"From\s+one\s+coordinator\s+chat", re.IGNORECASE),
        "project_scoped_trigger": re.compile(r"\"catch\s+up\s+<project>\"", re.IGNORECASE),
        "sweeps_quiet_threads": re.compile(r"sweep\s+every\s+thread\s+gone\s+quiet", re.IGNORECASE),
        "never_sends_user_away": ONE_WINDOW_SKILL_CONTRACT,
        "drop_path": re.compile(r"^##\s+2A\.\s+DROP\b", re.MULTILINE),
        "continue_path": re.compile(r"^##\s+2B\.\s+CONTINUE\b", re.MULTILINE),
        "live_state_first": re.compile(r"Never\s+answer\s+from\s+chat\s+memory", re.IGNORECASE),
        "non_code_work": re.compile(r"non-code\s+work", re.IGNORECASE),
        "cancel_stale_schedules": re.compile(r"Cancel\s+stale\s+schedules", re.IGNORECASE),
        "cleanup_by_handle_only": re.compile(r"by\s+recorded\s+handle", re.IGNORECASE),
        "drift_in_meaning": re.compile(r"drift\s+in\s+meaning", re.IGNORECASE),
        "force_with_lease": re.compile(r"--force-with-lease"),
        "range_diff": re.compile(r"git\s+range-diff"),
        "starter_asks_first": re.compile(r"Ask\s+plainly\s+before", re.IGNORECASE),
        "never_touch_others_pr": re.compile(r"never\s+close\s+someone\s+else's\s+PR", re.IGNORECASE),
        "bullet_what_this_is": re.compile(r"\*\*What\s+this\s+is:\*\*"),
        "bullet_where_its_at": re.compile(r"\*\*Where\s+it's\s+at:\*\*"),
        "bullet_whats_left": re.compile(r"\*\*What's\s+left:\*\*"),
        "bullet_next_step": re.compile(r"\*\*Next\s+step:\*\*"),
    },
    "full-stop": {
        "runs_from_one_coordinator_chat": re.compile(r"From\s+one\s+coordinator\s+chat", re.IGNORECASE),
        "project_scoped_trigger": re.compile(r"\"full\s+stop\s+<project>\"", re.IGNORECASE),
        "never_sends_user_away": ONE_WINDOW_SKILL_CONTRACT,
        "never_merge": re.compile(r"Never\s+merge", re.IGNORECASE),
        "never_publish_or_spend": re.compile(r"Never\s+publish\s+publicly,\s+send,\s+post,\s+spend\s+money", re.IGNORECASE),
        "starter_asks_first": re.compile(r"ask\s+plainly\s+before", re.IGNORECASE),
        "negative_control": re.compile(r"negative\s+control", re.IGNORECASE),
        "independent_review": re.compile(r"did\s+not\s+build\s+it", re.IGNORECASE),
        "blind_test_without_being_asked": re.compile(r"`blind\s+test`\s+without\s+being\s+asked", re.IGNORECASE),
        "anti_scope_creep": re.compile(r"Prefer\s+deleting\s+or\s+narrowing\s+code\s+over\s+adding\s+helpers", re.IGNORECASE),
        "round_limit_is_not_approval": re.compile(r"round\s+limit\s+is\s+not\s+approval", re.IGNORECASE),
        "wip_lock_on_pushback": re.compile(r"`WIP:`"),
        "non_public_draft": re.compile(r"non-public\s+draft|private\s+draft", re.IGNORECASE),
    },
}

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
            if name == ".git" or name.endswith(".pyc"):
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


def bundled_skill_dirs(root: Path) -> list[Path]:
    """Every directory directly under skills/ is one bundled on-demand skill."""
    skills_root = root / "skills"
    if not skills_root.is_dir():
        return []
    return sorted(p for p in skills_root.iterdir() if p.is_dir() and p.name != "__pycache__")


def _is_truthy_flag(value: str) -> bool:
    return value.strip().strip("\"'").lower() in {"true", "yes", "on", "1"}


def check_skill_frontmatter(root: Path) -> list[str]:
    errors: list[str] = []
    skill_paths = [root / "SKILL.md"]
    skill_paths.extend(skill_dir / "SKILL.md" for skill_dir in bundled_skill_dirs(root))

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


def check_concept_bootstrap(text: str) -> list[str]:
    """Keep the briefing sequence ordered and the public route provider-neutral."""
    errors = []
    # Restrict this skill to two plain YAML scalars so the verifier stays dependency-free.
    header = re.match(r'---\nname: deep-concept-bootstrap\ndescription: ([A-Za-z][^:#\n]*)\n---\n', text)
    if not header or not all(word in header[1].lower() for word in
                             ("start", "reboot", "live-yap", "content", "video", "music", "game",
                              "platform launch", "distribution channel", "cross-post rollout")):
        errors.append("CONCEPT_FRONTMATTER")
    if "never blind-fire" not in text.lower():
        errors.append("CONCEPT_PLATFORM_RESEARCH")
    sections = re.split(r"^## ", text, flags=re.M)[1:]
    if len(sections) != 7 or not sections[0].startswith("Fast live-yap") or any(
        not section.startswith(f"{i}. ") for i, section in enumerate(sections[1:], 1)
    ):
        return errors + ["CONCEPT_STAGE_ORDER"]
    required = (
        ("fast high-context model tier", "stages 1-6", "before committing production resources"),
        ("ban gacha-rolling", "5-8", "cliches", "ban them"),
        ("before art direction", "non-art", "real-world constraint", "evidence"),
        ("universe and product bible", "deserve to exist", "hidden rules", "audience tension",
         "technical mechanics", "creative taste", "scale"),
        ("three genuinely distinct approaches", "coldwater", "first principles", "cut gimmicks",
         "real competitor", "8/10", "11/10", "rival studio ceo gate", "independent blind review"),
        ("world rule", "visual", "camera", "audio", "engineering", "video-editing-taste"),
        ("cheapest falsifier", "failure threshold", "run the smallest real-world test",
         "evidence", "hold production", "scale only after a pass", "check-bootstrap --input",
         "warmup_and_humanization", "niche_engagement_position", "native_entry_format",
         "sustainment_metric", "platform_falsifier"),
    )
    for i, (section, terms) in enumerate(zip(sections, required)):
        normalized = " ".join(section.lower().split())
        for term in terms:
            if term not in normalized:
                errors.append(f"CONCEPT_REQUIREMENT:{i}:{term}")
    return errors


def check_concept_mirrors(root: Path, bases: list[Path]) -> list[str]:
    """Check both direct installs and copies bundled with the parent skill."""
    source = root / CONCEPT_PATH
    if not source.is_file():
        return ["MISSING_CONCEPT_SOURCE"]
    expected = source.read_bytes()
    errors = []
    for i, base in enumerate(bases, 1):
        for path in (Path(CONCEPT_SKILL, "SKILL.md"), Path("proof-loop") / CONCEPT_PATH):
            copy = base / path
            if not copy.is_file() or copy.read_bytes() != expected:
                errors.append(f"MIRROR_DRIFT:{i}:{path.as_posix()}")
    return errors


def check_bundled_skills(root: Path) -> list[str]:
    """Bundled skills stay small, pure ASCII, trigger-led, and stackable (never slash-locked)."""
    errors: list[str] = []
    parent = root / "SKILL.md"
    if parent.is_file() and not any(
        CONCEPT_PATH.as_posix() in line and all(
            term in line.lower() for term in ("platform launch", "distribution channel", "cross-post rollout")
        )
        for line in parent.read_text(encoding="utf-8").splitlines()
    ):
        errors.append("MISSING_CONCEPT_PLATFORM_ROUTE")
    for required in REQUIRED_BUNDLED_SKILLS:
        if not (root / "skills" / required / "SKILL.md").is_file():
            errors.append(f"MISSING_BUNDLED_SKILL:skills/{required}/SKILL.md")

    for skill_dir in bundled_skill_dirs(root):
        skill_path = skill_dir / "SKILL.md"
        rel = skill_path.relative_to(root).as_posix()
        if not skill_path.is_file():
            continue  # reported by check_skill_frontmatter
        raw = skill_path.read_bytes()
        if any(b > 127 for b in raw):
            errors.append(f"BUNDLED_SKILL_NON_ASCII:{rel}")
        if len(raw) >= BUNDLED_SKILL_MAX_UTF8_BYTES:
            errors.append(f"BUNDLED_SKILL_OVERSIZE:{rel}:{len(raw)}_bytes")
        text = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
        if skill_dir.name == CONCEPT_SKILL:
            errors.extend(check_concept_bootstrap(text))
        fm = parse_frontmatter(text)
        if fm is None:
            continue  # reported by check_skill_frontmatter
        if fm.get("name") and fm["name"] != skill_dir.name:
            errors.append(f"SKILL_NAME_MISMATCH:{rel}:{fm['name']}")
        if _is_truthy_flag(fm.get("disable-model-invocation", "")):
            errors.append(f"SLASH_LOCKED_SKILL:{rel}")
        if fm.get("description") and not QUOTED_TRIGGER_RE.search(fm["description"]):
            errors.append(f"MISSING_TRIGGER_PHRASE:{rel}")
        for contract_name, pattern in BUNDLED_SKILL_CONTRACTS.get(skill_dir.name, {}).items():
            if not pattern.search(text):
                errors.append(f"MISSING_SKILL_CONTRACT:{rel}:{contract_name}")
    return errors


def check_command_guide(root: Path) -> list[str]:
    """README teaches every stackable command fast, and SKILL.md routes each one."""
    errors: list[str] = []
    readme = root / "README.md"
    skill = root / "SKILL.md"
    if not readme.is_file() or not skill.is_file():
        return errors  # reported by check_beginner_and_routing_invariants
    readme_text = readme.read_text(encoding="utf-8")
    skill_text = skill.read_text(encoding="utf-8")

    for name, pattern in README_COMMAND_GUIDE_PATTERNS.items():
        if not pattern.search(readme_text):
            errors.append(f"MISSING_COMMAND_GUIDE:README.md:{name}")
    for command in STACKABLE_COMMANDS:
        row = re.compile(rf"^\|\s*`{re.escape(command)}`\s*\|", re.MULTILINE)
        if not row.search(readme_text):
            errors.append(f"MISSING_COMMAND_GUIDE:README.md:row:{command}")
        if f'"{command}"' not in skill_text:
            errors.append(f"MISSING_COMMAND_ROUTE:SKILL.md:{command}")
    for required in REQUIRED_BUNDLED_SKILLS:
        link = f"](skills/{required}/SKILL.md)"
        for label, text in (("README.md", readme_text), ("SKILL.md", skill_text)):
            if link not in text:
                errors.append(f"MISSING_BUNDLED_SKILL_LINK:{label}:{required}")
    for name, pattern in SKILL_DEFAULT_BEHAVIOR_PATTERNS.items():
        if not pattern.search(skill_text):
            errors.append(f"MISSING_DEFAULT_BEHAVIOR:SKILL.md:{name}")
    orch_ref = root / "references" / "orchestrator.md"
    if orch_ref.is_file():
        ref_text = orch_ref.read_text(encoding="utf-8")
        if f"](../{CONCEPT_PATH.as_posix()})" not in ref_text or "fast high-context model tier" not in ref_text:
            errors.append("MISSING_CONCEPT_ROUTE:references/orchestrator.md")
        for name, pattern in PINNED_TASK_LIST_REFERENCE_PATTERNS.items():
            if not pattern.search(ref_text):
                errors.append(f"MISSING_PINNED_TASK_LIST_RULE:references/orchestrator.md:{name}")
        for name, pattern in CREATIVE_RELEASE_LAW_REFERENCE_PATTERNS.items():
            if not pattern.search(ref_text):
                errors.append(f"MISSING_CREATIVE_RELEASE_LAW:references/orchestrator.md:{name}")
        if CREATIVE_RELEASE_LAW_SKILL_ROUTE not in skill_text:
            errors.append("MISSING_CREATIVE_RELEASE_LAW:SKILL.md:route")
        for label, text in (("SKILL.md", skill_text), ("references/orchestrator.md", ref_text)):
            for term in RESET_TERMS:
                if term not in text:
                    errors.append(f"MISSING_ASSUMPTION_RESET:{label}:{term}")
        for name, pattern in ZERO_ASK_LAW_REFERENCE_PATTERNS.items():
            if not pattern.search(ref_text):
                errors.append(f"MISSING_ZERO_ASK_LAW:references/orchestrator.md:{name}")
    else:
        errors.append("MISSING_ZERO_ASK_LAW:references/orchestrator.md:file")
    if ZERO_ASK_LAW_SKILL_ROUTE not in skill_text:
        errors.append("MISSING_ZERO_ASK_LAW:SKILL.md:route")
    for name, pattern in ZERO_ASK_LAW_SKILL_PATTERNS.items():
        if not pattern.search(skill_text):
            errors.append(f"MISSING_ZERO_ASK_LAW:SKILL.md:{name}")
    return errors


def check_author_voice(root: Path) -> list[str]:
    """Signed prose is routed to the voice guide and gate, and nobody's voice profile is in the repo."""
    errors: list[str] = []
    guide = root / "references" / "author-voice.md"
    if guide.is_file():
        text = guide.read_text(encoding="utf-8")
        for name, pattern in AUTHOR_VOICE_REFERENCE_PATTERNS.items():
            if not pattern.search(text):
                errors.append(f"MISSING_AUTHOR_VOICE_RULE:references/author-voice.md:{name}")
    else:
        errors.append("MISSING_AUTHOR_VOICE_RULE:references/author-voice.md:file")
    if not (root / "scripts" / "voice_gate.py").is_file():
        errors.append("MISSING_AUTHOR_VOICE_RULE:scripts/voice_gate.py:file")
    for label in ("SKILL.md", "README.md"):
        surface = root / label
        if surface.is_file():
            text = surface.read_text(encoding="utf-8")
            for name, needle in (("route", "](references/author-voice.md)"), ("gate", "python scripts/voice_gate.py")):
                if needle not in text:
                    errors.append(f"MISSING_AUTHOR_VOICE_RULE:{label}:{name}")
    for path in iter_repo_files(root):
        if path.name.lower().startswith("voice-profile"):
            errors.append(f"PERSONAL_VOICE_PROFILE_IN_REPO:{path.relative_to(root).as_posix()}")
    return errors


def check_visual_slop_ban(root: Path) -> list[str]:
    """Vibe-gen / code-gen graphics ban doc, detector script, and SKILL.md route stay intact."""
    errors: list[str] = []
    guide = root / "references" / "visual-craft-ban.md"
    if guide.is_file():
        text = guide.read_text(encoding="utf-8")
        for name, needle in (
            ("codegen_ban", "CODEGEN_VIDEO_OVERLAY_SLOP"),
            ("doc_ban", "CLAUDE_DOC_AESTHETIC_SLOP"),
            ("svg_ban", "RAW_LLM_SVG_ILLUSTRATION"),
            ("run_gate", "python scripts/visual_slop_gate.py"),
        ):
            if needle not in text:
                errors.append(f"MISSING_VISUAL_SLOP_BAN:references/visual-craft-ban.md:{name}")
    else:
        errors.append("MISSING_VISUAL_SLOP_BAN:references/visual-craft-ban.md:file")
    if not (root / "scripts" / "visual_slop_gate.py").is_file():
        errors.append("MISSING_VISUAL_SLOP_BAN:scripts/visual_slop_gate.py:file")
    skill = root / "SKILL.md"
    if skill.is_file():
        st = skill.read_text(encoding="utf-8")
        for name, needle in (("route", "](references/visual-craft-ban.md)"), ("gate", "python scripts/visual_slop_gate.py")):
            if needle not in st:
                errors.append(f"MISSING_VISUAL_SLOP_BAN:SKILL.md:{name}")
    return errors


def check_frontier_research(root: Path) -> list[str]:
    """Frontier-Research-First Gate doc, verifier script, and SKILL.md route stay intact."""
    errors: list[str] = []
    guide = root / "references" / "frontier-research-first.md"
    if guide.is_file():
        text = guide.read_text(encoding="utf-8")
        for name, pattern in FRONTIER_RESEARCH_REFERENCE_PATTERNS.items():
            if not pattern.search(text):
                errors.append(f"MISSING_FRONTIER_RESEARCH_RULE:references/frontier-research-first.md:{name}")
    else:
        errors.append("MISSING_FRONTIER_RESEARCH_RULE:references/frontier-research-first.md:file")
    if not (root / "scripts" / "frontier_research_gate.py").is_file():
        errors.append("MISSING_FRONTIER_RESEARCH_RULE:scripts/frontier_research_gate.py:file")
    skill = root / "SKILL.md"
    if skill.is_file() and "](references/frontier-research-first.md)" not in skill.read_text(encoding="utf-8"):
        errors.append("MISSING_FRONTIER_RESEARCH_RULE:SKILL.md:route")
    return errors


def check_upgrade_alerts(root: Path) -> list[str]:
    """The registry loads, and an agent reading SKILL.md meets the callout before any other rule."""
    if __package__:
        from .upgrade_alerts import load_alerts
    else:
        from upgrade_alerts import load_alerts
    errors: list[str] = []
    try:
        load_alerts(root)
    except (OSError, ValueError) as exc:
        errors.append(f"INVALID_UPGRADE_ALERTS:{exc}")
    skill = root / "SKILL.md"
    if skill.is_file():
        top = skill.read_text(encoding="utf-8").split("\n## ", 1)[0]
        for needle in ("NEW HIGH-IMPACT UPGRADES", "python scripts/verify_proof_loop.py check-upgrades --project"):
            if needle not in top:
                errors.append(f"MISSING_UPGRADE_CALLOUT:SKILL.md:{needle}")
    return errors


def check_one_window(root: Path) -> list[str]:
    """Every command works from one chat: reject advice to skip Genie or hop between threads by hand."""
    errors: list[str] = []
    surfaces = [root / rel for rel in ONE_WINDOW_SURFACES]
    surfaces.extend(skill_dir / "SKILL.md" for skill_dir in bundled_skill_dirs(root))
    for path in surfaces:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for name, pattern in THREAD_HOPPING_ADVICE_PATTERNS.items():
            for match in pattern.finditer(text):
                errors.append(f"THREAD_HOPPING_ADVICE:{rel}:{name}:{match.group(0)}")
    orch_ref = root / "references" / "orchestrator.md"
    if orch_ref.is_file():
        ref_text = orch_ref.read_text(encoding="utf-8")
        for name, pattern in ONE_WINDOW_REFERENCE_PATTERNS.items():
            if not pattern.search(ref_text):
                errors.append(f"MISSING_ONE_WINDOW_RULE:references/orchestrator.md:{name}")
    skill = root / "SKILL.md"
    if skill.is_file() and not ONE_WINDOW_SKILL_ROUTE_RE.search(skill.read_text(encoding="utf-8")):
        errors.append("MISSING_ONE_WINDOW_RULE:SKILL.md:one_window_route")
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
        if path == root / CONCEPT_PATH and re.search(r"\b(?:gemini|claude|gpt|model[_-]id)\b", text, re.I):
            errors.append(f"PRIVACY_LEAK:{rel}:named_model")
        for category, pattern in PRIVACY_HYGIENE_PATTERNS.items():
            for match in pattern.finditer(text):
                value = "[redacted]" if category in {"credential_token", "assigned_secret"} else match[0]
                errors.append(f"PRIVACY_LEAK:{rel}:{category}:{value}")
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
        "bundled_skills": check_bundled_skills(root),
        "command_guide": check_command_guide(root),
        "one_window": check_one_window(root),
        "author_voice": check_author_voice(root),
        "visual_slop_ban": check_visual_slop_ban(root),
        "frontier_research": check_frontier_research(root),
        "upgrade_alerts": check_upgrade_alerts(root),
        "instruction_budget": check_instruction_budget(root),
        "beginner_and_routing": check_beginner_and_routing_invariants(root),
        "honest_claims": check_repo_wide_honest_claims(root),
        "genie_readonly_ledger": check_genie_readonly_ledger_contract(root),
        "privacy_hygiene": check_privacy_hygiene(root),
    }


def main(argv: list[str] | None = None) -> int:
    if __package__:
        from . import audio_gate, blind_receipt, edit_guard, frontier_research_gate, update_check, upgrade_alerts, visual_slop_gate, voice_gate
    else:
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import audio_gate
        import blind_receipt
        import edit_guard
        import frontier_research_gate
        import update_check
        import upgrade_alerts
        import visual_slop_gate
        import voice_gate
    argv = sys.argv[1:] if argv is None else argv
    guard = argv and argv[0] in ("check-cmd", "check-edit", "check-replace", "check-voice", "check-visual-slop", "check-upgrades")
    parser_type = edit_guard.GuardParser if guard else argparse.ArgumentParser
    parser = parser_type(description="Verify public proof-loop invariants.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to the proof-loop repository root.",
    )
    parser.add_argument("--mirror-base", type=Path, action="append",
                        help="Check both concept skill copies under this skills directory. Repeat per install.")
    sub = parser.add_subparsers(dest="command")
    budget = sub.add_parser("check-program-budget", help="Check the whole plan after Unit 1 and before every wave")
    budget.add_argument("--input", required=True, help="JSON file path (or '-' for stdin)")
    bootstrap = sub.add_parser("check-bootstrap", help="Check a concept or platform-entry brief")
    bootstrap.add_argument("--input", required=True, help="JSON file path (or '-' for stdin)")
    dispute = sub.add_parser("check-dispute", help="Check blind testimony, ruling and permanent fix")
    dispute.add_argument("--input", required=True, help="JSON file path (or '-' for stdin)")
    edit_guard.add_commands(sub)
    voice_gate.add_arguments(sub.add_parser("check-voice", help="Block stock AI prose in a draft a person will sign"))
    visual_slop_gate.add_arguments(sub.add_parser("check-visual-slop", help="Block vibe-gen/code-gen overlays, stock AI docs, inline SVG art and synth audio"))
    frontier_research_gate.add_arguments(
        sub.add_parser("check-frontier-research", help="Verify a live tri-source 30-90d research receipt")
    )
    upgrade_alerts.add_arguments(sub.add_parser("check-upgrades", help="List high-impact upgrades a project has not applied"))
    blind_receipt.add_arguments(sub.add_parser("check-blind", help="Recount a blind comparison from its raw ballots"))
    audio_gate.add_arguments(sub.add_parser("check-audio", help="Measure an exported mix for missing or leaking sound"))
    update_check.add_commands(sub)
    args = parser.parse_args(argv)
    if args.command in ("check-cmd", "check-edit", "check-replace"):
        return edit_guard.run(args)
    if args.command == "check-blind":
        return blind_receipt.run(args)
    if args.command == "check-audio":
        return audio_gate.run(args)
    if args.command == "check-voice":
        return voice_gate.run(args)
    if args.command == "check-visual-slop":
        return visual_slop_gate.run(args)
    if args.command == "check-frontier-research":
        return frontier_research_gate.run(args)
    if args.command == "check-upgrades":
        return upgrade_alerts.run(args)
    if args.command in ("whats-new", "check-upstream"):
        return update_check.run(args)
    if args.command == "check-program-budget":
        if __package__:
            from .program_budget import run_program_budget
        else:
            from program_budget import run_program_budget
        return run_program_budget(args)
    if args.command == "check-dispute":
        if __package__:
            from .fault_dispute import run_dispute
        else:
            from fault_dispute import run_dispute
        return run_dispute(args)
    if args.command == "check-bootstrap":
        if __package__:
            from .bootstrap_brief import run_bootstrap
        else:
            from bootstrap_brief import run_bootstrap
        return run_bootstrap(args)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"FAIL: repository root does not exist: {root}", file=sys.stderr)
        return 1

    results = run_all_checks(root)
    if args.mirror_base:
        drift = check_concept_mirrors(root, args.mirror_base)
        results["concept_mirrors"] = drift
        print(f"MIRROR_PARITY: {'FAIL' if drift else 'PASS'} ({len(args.mirror_base)} checked)")
    total_errors = sum(len(v) for v in results.values())
    for check_name, errors in results.items():
        status = "PASS" if not errors else "FAIL"
        print(f"[{status}] {check_name} ({len(errors)} issues)")
        for err in errors:
            print(f"  - {err}")
    print(f"BUNDLED_SKILLS: {len(bundled_skill_dirs(root))}")
    print(f"PRIVACY_HITS: {len(results['privacy_hygiene'])}")

    if total_errors == 0:
        print("PASS: proof-loop self-check passed with 0 issues.")
        return 0
    print(f"FAIL: proof-loop self-check found {total_errors} issue(s).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
