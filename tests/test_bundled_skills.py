"""Bundled stackable skills, the one-window command table, and no-thread-hopping guidance tests."""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify_proof_loop.py"
WORKFLOW_SKILLS = ("catch-up", "full-stop")
# Target sizes for the two workflow skills: small enough to load on demand without a tax.
SIZE_BOUNDS = {"catch-up": (2_500, 3_800), "full-stop": (2_000, 3_400)}
TRIGGERS = {
    "catch-up": ('"catch up"', '"catchup"', '"where are we on this"', '"resume this thread"'),
    "full-stop": ('"full stop"', '"finish this up"', '"get this ready to merge"', '"get this ready to ship"'),
}
COMMANDS = ("catch up", "full stop", "blast radius", "blind test", "coldwater", "Genie", "Genie blockers", "good night")


def _copy_repo(dst: Path) -> Path:
    shutil.copytree(REPO_ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    return dst


def _run_verify(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(VERIFY_SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def _frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    assert lines[0] == "---", "skill must open with YAML frontmatter"
    end = lines.index("---", 1)
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


class BundledSkillTests(unittest.TestCase):
    def test_video_rules_have_four_review_questions_and_a_whole_cut_audit(self):
        rel = "skills/video-editing-taste/SKILL.md"
        text = (REPO_ROOT / rel).read_text(encoding="ascii")
        fm = _frontmatter(text)
        self.assertEqual(fm["name"], "video-editing-taste")
        self.assertIn('"check the flow"', fm["description"])
        lens = "| What breaks if removed | Why it works | When to skip | How to spot the flaw |"
        self.assertEqual(text.count(lens), 3)
        topics = ("hero object", "on the beat", "rhythm", "pause", "need", "pan", "frame zone",
                  "velocity", "flash", "before/after", "colors", "Solo-SFX Test", "Drop-the-Music Rule",
                  "pulse", "Tail-Only Reverb", "Unbroken Sound Bridges")
        rows = [line for line in text.splitlines() if line.startswith("| #")]
        self.assertEqual(len(rows), len(topics))
        for n, (row, topic) in enumerate(zip(rows, topics), 1):
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            self.assertEqual(len(cells), 5)
            self.assertTrue(all(cells))
            self.assertTrue(cells[0].startswith(f"#{n:02} "))
            self.assertIn(topic, cells[0])
        audit = text.split("## Pre-Judge Flow Audit Checklist")[1]
        for check in ("whole cut", "Replay muted", "Solo effects", "Hold blind judging", "NOT CHECKED"):
            self.assertIn(check, audit)
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_repo(Path(tmp) / "broken")
            (root / rel).write_text(text.replace(rows[-1].split("|")[3], " "), encoding="ascii")
            proc = _run_verify(root)
            self.assertEqual(proc.returncode, 1)
            self.assertIn(f"MISSING_SKILL_CONTRACT:{rel}:rule_16", proc.stdout)

    def test_workflow_skills_exist_ascii_small_and_trigger_only(self) -> None:
        for name in WORKFLOW_SKILLS:
            with self.subTest(skill=name):
                path = REPO_ROOT / "skills" / name / "SKILL.md"
                self.assertTrue(path.is_file(), f"Missing {path}")
                raw = path.read_bytes().replace(b"\r\n", b"\n")  # Measure the published LF bytes.
                self.assertEqual([b for b in raw if b > 127], [], f"{name} is not pure ASCII")
                low, high = SIZE_BOUNDS[name]
                self.assertTrue(low <= len(raw) <= high, f"{name} is {len(raw)} B, expected {low}-{high} B")

                fm = _frontmatter(raw.decode("ascii"))
                self.assertEqual(set(fm), {"name", "description"}, f"{name} frontmatter must be trigger-only")
                self.assertEqual(fm["name"], name)
                self.assertTrue(fm["description"].startswith("Trigger this if the user says "))
                for trigger in TRIGGERS[name]:
                    self.assertIn(trigger, fm["description"])
                self.assertIn("catch up, then full stop", fm["description"])
                self.assertNotIn("disable-model-invocation", raw.decode("ascii"))

    def test_every_bundled_skill_is_publishable_not_gitignored(self) -> None:
        if not (REPO_ROOT / ".git").exists():
            self.skipTest("not a git checkout (installed skill copy)")
        for skill_dir in sorted(p for p in (REPO_ROOT / "skills").iterdir() if p.is_dir()):
            rel = f"skills/{skill_dir.name}/SKILL.md"
            with self.subTest(skill=rel):
                ignored = subprocess.run(
                    ["git", "-C", str(REPO_ROOT), "check-ignore", "-q", rel], capture_output=True, check=False
                )
                self.assertEqual(ignored.returncode, 1, f"{rel} is git-ignored and would never be published")
        # Negative control: the allowlist still ignores stray files beside a skill.
        stray = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "check-ignore", "-q", "skills/catch-up/notes.txt"],
            capture_output=True,
            check=False,
        )
        self.assertEqual(stray.returncode, 0, "allowlist unexpectedly publishes non-skill files")

    def test_verifier_reports_bundled_skills_and_zero_privacy_hits(self) -> None:
        proc = _run_verify(REPO_ROOT)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[PASS] bundled_skills (0 issues)", proc.stdout)
        self.assertIn("[PASS] command_guide (0 issues)", proc.stdout)
        self.assertIn("[PASS] one_window (0 issues)", proc.stdout)
        self.assertIn("BUNDLED_SKILLS: 7", proc.stdout)
        self.assertIn("PRIVACY_HITS: 0", proc.stdout)

    def test_readme_one_window_command_table_and_no_thread_hopping(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        cheat_at = readme.index("## One window, zero thread-dancing (how to rub the Genie)")
        split_at = readme.index("Every one of these works from the chat you're already in:")
        self.assertLess(cheat_at, split_at)
        # Near the top: before the stage table and every deep-dive section.
        self.assertLess(split_at, readme.index("## Grow in 3 stages"))
        self.assertLess(cheat_at, len(readme) // 3)

        cheat_sheet = readme[cheat_at:split_at]
        self.assertIn("| Say | What happens | Best for |", cheat_sheet)
        for command in COMMANDS:
            self.assertRegex(cheat_sheet, re.compile(rf"^\| `{re.escape(command)}` \|", re.MULTILINE))
        self.assertIn("`catch up, then full stop`", cheat_sheet)
        self.assertIn("Optional. Shippable work is already compared blind", cheat_sheet)
        # Readable in under a minute at an ordinary ~240 words a minute (table pipes are not words).
        words = [token for token in cheat_sheet.split() if re.search(r"[A-Za-z0-9]", token)]
        self.assertLess(len(words), 240, f"command table is {len(words)} words and no longer reads in 60 seconds")

        guidance = readme[split_at:readme.index("## Grow in 3 stages")]
        self.assertIn("**One project (Stage 1 or 2).** Say it right there.", guidance)
        self.assertIn("**Many projects (Stage 3).** Say it in your one Genie chat", guidance)
        self.assertIn("`catch up the channel`", guidance)
        self.assertIn("`full stop the client app`", guidance)
        self.assertIn("You never open another tab", guidance)
        self.assertIn("`Genie` and `Genie blockers` only look", guidance)
        self.assertIn("**Quality checks run by default.** You never have to remember to ask for one.", guidance)
        self.assertIn("your own previous best", guidance)
        self.assertIn("](references/orchestrator.md#pinned-task-lists)", readme)

        # One window: the whole README never tells anyone to skip Genie or hop threads by hand.
        for banned in ("Skip it", "skip the Genie", "skip Genie", "Direct thread vs", "open that thread"):
            self.assertNotIn(banned.lower(), readme.lower())
        self.assertIn("](https://github.com/t3dotgg/tstack)", readme)
        self.assertIn("Proof Loop goes one step further.", readme)

    def test_skill_md_routes_every_command_and_points_at_bundled_skills(self) -> None:
        skill = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
        for command in COMMANDS:
            self.assertIn(f'"{command}"', skill)
        for name in WORKFLOW_SKILLS:
            self.assertIn(f"](skills/{name}/SKILL.md)", skill)
        self.assertIn("](references/orchestrator.md#one-window-zero-thread-dancing)", skill)
        self.assertIn("**One window:** the user stays in one chat and never hops threads.", skill)

        orchestrator = (REPO_ROOT / "references" / "orchestrator.md").read_text(encoding="utf-8")
        self.assertIn("### One window, zero thread-dancing", orchestrator)
        self.assertIn("Every command works from the one chat.", orchestrator)
        self.assertIn("Keep `AGENTS.md` / `CLAUDE.md` thin, and put workflows in skills.", orchestrator)
        self.assertIn("Cancel only stale schedules owned solely by dropped work.", orchestrator)
        self.assertIn("Stop review creep.", orchestrator)

        # Blind proof is the default gate, and pinned task lists replace transcript digging.
        self.assertIn("**Runs automatically by default:** before any creative or shippable result", skill)
        self.assertIn('`"blind test"` is only an on-demand override', skill)
        self.assertIn("](references/orchestrator.md#pinned-task-lists)", skill)
        self.assertIn("## Pinned task lists", orchestrator)
        self.assertIn("`Now`, `Next`, `Waiting on Owner`, `Recently Done`", orchestrator)

        for name in WORKFLOW_SKILLS:
            text = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="ascii")
            self.assertIn("From one coordinator chat", text)
            self.assertIn("Never send the user to another thread.", text)
            self.assertIn("the thread that owns the", text)

    def test_negative_controls_catch_each_bundled_skill_defect(self) -> None:
        def append(text: str, extra: str) -> str:
            return text + extra

        scenarios: list[tuple[str, str, object, str]] = [
            (
                "slash_locked_catch_up",
                "skills/catch-up/SKILL.md",
                lambda t: t.replace("name: catch-up\n", "name: catch-up\ndisable-model-invocation: true\n", 1),
                "SLASH_LOCKED_SKILL:skills/catch-up/SKILL.md",
            ),
            (
                "slash_locked_full_stop_quoted_yes",
                "skills/full-stop/SKILL.md",
                lambda t: t.replace("name: full-stop\n", 'name: full-stop\ndisable-model-invocation: "Yes"\n', 1),
                "SLASH_LOCKED_SKILL:skills/full-stop/SKILL.md",
            ),
            (
                "non_ascii_typography",
                "skills/full-stop/SKILL.md",
                lambda t: append(t, "\nShip it — fast.\n"),
                "BUNDLED_SKILL_NON_ASCII:skills/full-stop/SKILL.md",
            ),
            (
                "missing_description",
                "skills/catch-up/SKILL.md",
                lambda t: re.sub(r"^description:.*\n", "", t, count=1, flags=re.MULTILINE),
                "MISSING_FRONTMATTER_FIELD:skills/catch-up/SKILL.md:description",
            ),
            (
                "essay_description_without_trigger",
                "skills/catch-up/SKILL.md",
                lambda t: re.sub(
                    r"^description:.*$", "description: Helps with old threads.", t, count=1, flags=re.MULTILINE
                ),
                "MISSING_TRIGGER_PHRASE:skills/catch-up/SKILL.md",
            ),
            (
                "name_does_not_match_folder",
                "skills/full-stop/SKILL.md",
                lambda t: t.replace("name: full-stop\n", "name: full-send\n", 1),
                "SKILL_NAME_MISMATCH:skills/full-stop/SKILL.md:full-send",
            ),
            (
                "broken_frontmatter",
                "skills/catch-up/SKILL.md",
                lambda t: t.replace("---\n", "", 1),
                "INVALID_FRONTMATTER:skills/catch-up/SKILL.md",
            ),
            (
                "oversize_skill",
                "skills/full-stop/SKILL.md",
                lambda t: append(t, ("pad " * 100 + "\n") * 14),
                "BUNDLED_SKILL_OVERSIZE:skills/full-stop/SKILL.md",
            ),
            (
                "private_path_leak",
                "skills/full-stop/SKILL.md",
                lambda t: append(t, "\nSee " + "/".join(("", "home", "alex", "notes.md")) + " first.\n"),
                "PRIVACY_LEAK:skills/full-stop/SKILL.md:posix_home_path",
            ),
            (
                "stale_schedule_cleanup_removed",
                "skills/catch-up/SKILL.md",
                lambda t: t.replace("Cancel stale schedules", "Leave schedules running"),
                "MISSING_SKILL_CONTRACT:skills/catch-up/SKILL.md:cancel_stale_schedules",
            ),
            (
                "four_bullet_summary_broken",
                "skills/catch-up/SKILL.md",
                lambda t: t.replace("**Next step:**", "**Later:**"),
                "MISSING_SKILL_CONTRACT:skills/catch-up/SKILL.md:bullet_next_step",
            ),
            (
                "merge_gate_removed",
                "skills/full-stop/SKILL.md",
                lambda t: re.sub(r"never\s+merge", "merge when green", t, flags=re.IGNORECASE),
                "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:never_merge",
            ),
            (
                "negative_control_removed",
                "skills/full-stop/SKILL.md",
                lambda t: re.sub(r"negative\s+control", "extra run", t, flags=re.IGNORECASE),
                "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:negative_control",
            ),
            (
                "wip_lock_removed",
                "skills/full-stop/SKILL.md",
                lambda t: t.replace("`WIP:`", "`READY:`"),
                "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:wip_lock_on_pushback",
            ),
            (
                "cheat_sheet_row_removed",
                "README.md",
                lambda t: re.sub(r"^\| `full stop` \|.*\n", "", t, count=1, flags=re.MULTILINE),
                "MISSING_COMMAND_GUIDE:README.md:row:full stop",
            ),
            (
                "one_window_heading_removed",
                "README.md",
                lambda t: t.replace("## One window, zero thread-dancing (how to rub the Genie)", "## Commands"),
                "MISSING_COMMAND_GUIDE:README.md:one_window_heading",
            ),
            (
                "many_projects_one_chat_removed",
                "README.md",
                lambda t: t.replace("Say it in your one Genie chat", "Open each project and say it there"),
                "MISSING_COMMAND_GUIDE:README.md:many_projects_one_genie_chat",
            ),
            (
                "skip_genie_table_planted_in_readme",
                "README.md",
                lambda t: append(t, "\n| An old thread | Skip it | Open that thread and say `catch up`. |\n"),
                "THREAD_HOPPING_ADVICE:README.md:skip_it_table_cell",
            ),
            (
                "skip_the_genie_planted_in_start_here",
                "START-HERE.md",
                lambda t: append(t, "\nFor one project, skip the Genie.\n"),
                "THREAD_HOPPING_ADVICE:START-HERE.md:skip_genie",
            ),
            (
                "direct_thread_section_planted_in_reference",
                "references/orchestrator.md",
                lambda t: append(t, "\n### Direct thread vs. coordinator\n"),
                "THREAD_HOPPING_ADVICE:references/orchestrator.md:direct_thread_versus",
            ),
            (
                "work_in_project_thread_planted_in_skill",
                "skills/full-stop/SKILL.md",
                lambda t: append(t, "\nTell the user to work directly in that project's own thread.\n"),
                "THREAD_HOPPING_ADVICE:skills/full-stop/SKILL.md:work_in_the_project_thread",
            ),
            (
                "catch_up_coordinator_routing_removed",
                "skills/catch-up/SKILL.md",
                lambda t: t.replace("From one coordinator chat", "From any other place"),
                "MISSING_SKILL_CONTRACT:skills/catch-up/SKILL.md:runs_from_one_coordinator_chat",
            ),
            (
                "full_stop_sends_user_away",
                "skills/full-stop/SKILL.md",
                lambda t: t.replace("Never send the user to another thread.", "Ask the user to switch threads."),
                "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:never_sends_user_away",
            ),
            (
                "reference_one_window_rule_removed",
                "references/orchestrator.md",
                lambda t: t.replace("Every command works from the one chat.", "Commands work somewhere."),
                "MISSING_ONE_WINDOW_RULE:references/orchestrator.md:every_command_from_one_chat",
            ),
            (
                "readme_makes_blind_test_manual_again",
                "README.md",
                lambda t: t.replace("**Quality checks run by default.**", "**Ask for a quality check when you want one.**"),
                "MISSING_COMMAND_GUIDE:README.md:blind_checks_run_by_default",
            ),
            (
                "skill_md_blind_proof_no_longer_automatic",
                "SKILL.md",
                lambda t: t.replace("**Runs automatically by default:**", "**Runs when asked:**"),
                "MISSING_DEFAULT_BEHAVIOR:SKILL.md:blind_proof_runs_automatically",
            ),
            (
                "full_stop_waits_to_be_asked_for_blind_test",
                "skills/full-stop/SKILL.md",
                lambda t: t.replace("`blind test` without being asked", "`blind test` if the user asks"),
                "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:blind_test_without_being_asked",
            ),
            (
                "pinned_task_list_line_cap_removed",
                "references/orchestrator.md",
                lambda t: t.replace("of 40 lines or fewer", "of any length"),
                "MISSING_PINNED_TASK_LIST_RULE:references/orchestrator.md:project_list_40_lines",
            ),
            (
                "skill_md_pinned_task_list_removed",
                "SKILL.md",
                lambda t: t.replace("(40 lines max) on turn 1", "when convenient"),
                "MISSING_DEFAULT_BEHAVIOR:SKILL.md:pinned_task_lists",
            ),
            (
                "skill_md_one_window_route_removed",
                "SKILL.md",
                lambda t: t.replace("never hops threads", "may hop threads"),
                "MISSING_ONE_WINDOW_RULE:SKILL.md:one_window_route",
            ),
            (
                "tstack_credit_removed",
                "README.md",
                lambda t: t.replace("](https://github.com/t3dotgg/tstack)", "](https://example.com/x)"),
                "MISSING_COMMAND_GUIDE:README.md:tstack_credit",
            ),
            (
                "skill_md_drops_command_route",
                "SKILL.md",
                lambda t: t.replace('"coldwater"', "the hype check"),
                "MISSING_COMMAND_ROUTE:SKILL.md:coldwater",
            ),
            (
                "skill_md_drops_bundled_skill_link",
                "SKILL.md",
                lambda t: t.replace("](skills/catch-up/SKILL.md)", "](skills/genie/SKILL.md)"),
                "MISSING_BUNDLED_SKILL_LINK:SKILL.md:catch-up",
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for name, rel_path, mutate, expected in scenarios:
                with self.subTest(case=name):
                    root = _copy_repo(Path(tmp) / name)
                    target = root / rel_path
                    original = target.read_text(encoding="utf-8")
                    mutated = mutate(original)
                    self.assertNotEqual(original, mutated, f"{name} mutation did not change {rel_path}")
                    target.write_text(mutated, encoding="utf-8", newline="\n")
                    proc = _run_verify(root)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn(expected, proc.stdout)

            # A whole bundled skill going missing is caught too.
            gone = _copy_repo(Path(tmp) / "missing_skill")
            shutil.rmtree(gone / "skills" / "full-stop")
            proc = _run_verify(gone)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("MISSING_BUNDLED_SKILL:skills/full-stop/SKILL.md", proc.stdout)

            # An empty skill folder is not a skill.
            hollow = _copy_repo(Path(tmp) / "hollow_skill")
            (hollow / "skills" / "new-idea").mkdir()
            proc = _run_verify(hollow)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("MISSING_SKILL:skills/new-idea/SKILL.md", proc.stdout)

    def test_harmless_reword_of_a_bundled_skill_still_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_repo(Path(tmp) / "reworded")
            path = root / "skills" / "catch-up" / "SKILL.md"
            original = path.read_text(encoding="utf-8")
            updated = original.replace("in 15 seconds", "in about fifteen seconds")
            self.assertNotEqual(original, updated)
            path.write_text(updated, encoding="utf-8", newline="\n")
            proc = _run_verify(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
