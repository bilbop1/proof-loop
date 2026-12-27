"""Instruction budget, link integrity, and privacy self-check tests for proof-loop."""
from __future__ import annotations

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repo_fixture import REPO_ROOT, RepoCopyCase, live_run, run_verify, verify


def _padded(text: str, target_bytes: int) -> str:
    current = text.encode("utf-8")
    if not current.endswith(b"\n"):
        current += b"\n"
    remaining = target_bytes - len(current)
    assert remaining > 2, f"Expected positive padding headroom, got {remaining}"
    lines: list[bytes] = []
    while remaining > 501:
        lines.append((b"a" * 500) + b"\n")
        remaining -= 501
    lines.append((b"b" * (remaining - 1)) + b"\n")
    padded = current + b"".join(lines)
    assert len(padded) == target_bytes, (len(padded), target_bytes)
    return padded.decode("utf-8")


def _add(extra: str):
    return lambda text: text + f"\n{extra}\n"


def _swap(old: str, new: str = "REMOVED"):
    return lambda text: text.replace(old, new)


# One planted defect for every check the command line runs: file, change, the issue it must print.
PLANTED = {
    "relative_links": ("references/zoom-out.md", _add("See [gone](not-there.md)."), "BROKEN_LINK:references/zoom-out.md"),
    "skill_frontmatter": ("skills/blast-radius/SKILL.md", _swap("description:", "about:"),
                          "MISSING_FRONTMATTER_FIELD:skills/blast-radius/SKILL.md:description"),
    "bundled_skills": ("skills/full-stop/SKILL.md", _swap("`WIP:`"),
                       "MISSING_SKILL_CONTRACT:skills/full-stop/SKILL.md:wip_lock_on_pushback"),
    "command_guide": ("SKILL.md", _swap('"coldwater"'), "MISSING_COMMAND_ROUTE:SKILL.md:coldwater"),
    "one_window": ("skills/catch-up/SKILL.md", _add("You can skip the Genie."),
                   "THREAD_HOPPING_ADVICE:skills/catch-up/SKILL.md:skip_genie"),
    "author_voice": ("references/author-voice.md", _swap("leave the box blank"),
                     "MISSING_AUTHOR_VOICE_RULE:references/author-voice.md:author_only_box_stays_blank"),
    "visual_slop_ban": ("references/visual-craft-ban.md", _swap("CODEGEN_VIDEO_OVERLAY_SLOP"),
                        "MISSING_VISUAL_SLOP_BAN:references/visual-craft-ban.md:codegen_ban"),
    "frontier_research": ("references/frontier-research-first.md", _swap("Never trust pretraining memory"),
                          "MISSING_FRONTIER_RESEARCH_RULE:references/frontier-research-first.md:anti_pretraining_ego"),
    "upgrade_alerts": ("references/upgrade-alerts.json", lambda text: "{", "INVALID_UPGRADE_ALERTS:"),
    "instruction_budget": ("references/orchestrator.md", _add("x" * 601), "LINE_TOO_LONG:references/orchestrator.md:"),
    "beginner_and_routing": ("START-HERE.md", _add("Draw a DAG."), "BEGINNER_SURFACE_JARGON:START-HERE.md:dag"),
    "honest_claims": ("references/comparisons.md", _add("It is 100x better."),
                      "UNPROVEN_HYPE_OR_FRACTION:references/comparisons.md:hundred_x_hype"),
    "genie_readonly_ledger": ("references/genie.md", _add("Genie must update the ledger."),
                              "GENIE_LEDGER_MUTATION_CONTRADICTION:references/genie.md"),
    "privacy_hygiene": ("references/youtube-creative.md", _add("/".join(("", "home", "alex", "notes.md"))),
                        "PRIVACY_LEAK:references/youtube-creative.md:posix_home_path"),
}


class CommandLineTests(RepoCopyCase):
    def test_live_repo_passes_all_checks(self) -> None:
        proc = live_run()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("PASS: proof-loop self-check passed with 0 issues.", proc.stdout)

    def test_every_check_reaches_the_command_line(self) -> None:
        """A real process, with one defect planted per check. A new check must add its own defect here."""
        self.assertEqual(set(PLANTED), set(verify.run_all_checks(self.root)))
        with ExitStack() as defects:
            for rel, change, _ in PLANTED.values():
                defects.enter_context(self.planted(rel, change))
            proc = run_verify(self.root)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        for name, (_, _, expected) in PLANTED.items():
            with self.subTest(check=name):
                section = proc.stdout.split(f"[FAIL] {name} (", 1)[-1].split("\n[", 1)[0]
                self.assertIn(f"  - {expected}", section)

    def test_one_failing_check_is_enough_to_exit_one(self) -> None:
        def status(results: dict[str, list[str]]) -> int:
            with mock.patch.object(verify, "run_all_checks", return_value=results), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                return verify.main(["--root", str(self.root)])

        clean: dict[str, list[str]] = {name: [] for name in PLANTED}
        self.assertEqual(status(clean), 0)
        for name in PLANTED:
            with self.subTest(check=name):
                self.assertEqual(status({**clean, name: ["DEFECT"]}), 1)


class InstructionBudgetTests(RepoCopyCase):
    def test_assumption_reset_is_required_in_both_stage_three_routes(self):
        for rel in ("SKILL.md", "references/orchestrator.md"):
            for term in ("First-Principles Assumption Reset", "goal_without_solution",
                         "verified_facts", "dropped_assumption", "cheapest_falsifier"):
                with self.subTest(file=rel, term=term):
                    self.assert_caught(f"MISSING_ASSUMPTION_RESET:{rel}:{term}", rel, _swap(term))

    def test_live_skill_keeps_breathing_room_ascii_and_lf(self) -> None:
        """New detail belongs in references/. Without this, SKILL.md creeps back to its hard limit."""
        raw = (REPO_ROOT / "SKILL.md").read_bytes()
        if sys.platform == "win32":
            raw = raw.replace(b"\r\n", b"\n")  # git may check it out with Windows line endings
        self.assertLessEqual(len(raw), 8_800)
        self.assertTrue(raw.isascii())
        self.assertNotIn(b"\r", raw)

    def test_skill_byte_budget_boundary_11999_passes_and_12000_fails(self) -> None:
        with self.planted("SKILL.md", lambda text: _padded(text, 11_999)):
            self.assertEqual(verify.check_instruction_budget(self.root), [])
        self.assert_caught("SKILL_OVERSIZE:SKILL.md:12000_bytes", "SKILL.md", lambda text: _padded(text, 12_000))

    def test_physical_line_length_600_passes_and_601_fails(self) -> None:
        rel = "references/orchestrator.md"
        with self.planted(rel, _add("x" * 600)):
            self.assertEqual(verify.check_instruction_budget(self.root), [])
        self.assert_caught(f"LINE_TOO_LONG:{rel}:", rel, _add("y" * 601))

    def test_broken_link_and_broken_anchor_are_caught(self) -> None:
        self.assert_caught("BROKEN_LINK:SKILL.md", "SKILL.md", _add("See [missing](references/not-there.md)."))
        self.assert_caught("BROKEN_ANCHOR:references/youtube-creative.md", "references/youtube-creative.md",
                           _add("See [missing anchor](orchestrator.md#absent-section)."))

    def test_creative_release_laws_are_pinned_with_negative_controls(self) -> None:
        rel = "references/orchestrator.md"
        removals = {
            "rival_studio_ceo_gate": "Rival Studio CEO Gate",
            "whole_piece_reviewed": "review the entire piece",
            "proudly_publish": "proudly publish this on my own main channel",
            "eleven_vs_eight": "11/10 against an 8/10 rival",
            "no_partial_proof": "Never surface a partial proof",
            "never_ask_owner_for_rival": "never ask the owner for a rival link",
            "stop_at_three": "Stop at 3.",
            "fourth_tweak_refused": "a fourth tweak is refused",
            "new_paradigm": "starts clean on a new paradigm",
            "fast_full_context_reviews": "fastest, cheapest model that can hold the whole context",
        }
        for name, phrase in removals.items():
            with self.subTest(removed=name):
                self.assert_caught(f"MISSING_CREATIVE_RELEASE_LAW:{rel}:{name}", rel, _swap(phrase))
        self.assert_caught("MISSING_CREATIVE_RELEASE_LAW:SKILL.md:route", "SKILL.md",
                           _swap("#creative-release-laws)", "#lightweight-graph-primitives)"))

    def test_zero_ask_local_action_law_is_pinned_with_negative_controls(self) -> None:
        reference_removals = {
            "heading": "## Zero-Ask Local Action Law",
            "stage_3_only": "Stage 3 only, once local authority is active",
            "hard_ban_on_closers": "Hard ban on permission-seeking closers",
            "want_me_to": '"Want me to..."',
            "should_i": '"Should I..."',
            "standing_by": '"Standing by on your word..."',
            "let_me_know": '"Let me know if you want me to..."',
            "local_lock_is_not_a_wall": "A local script lock is not an external wall",
            "upgrade_guard_same_turn": "upgrade the local guard with tests and run it in the same turn",
            "five_external_walls": "Ask only at the five external walls",
            "self_check": "Reread the last line of the reply",
        }
        skill_removals = {
            "route": "#zero-ask-local-action-law)",
            "names_the_law": "Zero-Ask Local Action Law",
            "bans_want_me_to": 'never close with "Want me to..."',
            "upgrade_guard_same_turn": "upgrade a self-imposed local guard with tests in the same turn",
            "ask_only_at_walls": "ask only at the external walls",
        }
        for rel, removals in (("references/orchestrator.md", reference_removals), ("SKILL.md", skill_removals)):
            for name, phrase in removals.items():
                with self.subTest(doc=rel, removed=name):
                    self.assert_caught(f"MISSING_ZERO_ASK_LAW:{rel}:{name}", rel, _swap(phrase))
        # Deleting the whole reference file fails closed too.
        self.assert_caught("MISSING_ZERO_ASK_LAW:references/orchestrator.md:file", "references/orchestrator.md", None)

    def test_harmless_rephrasing_preserving_linked_behavior_passes(self) -> None:
        """Rewording outside the pinned phrases is fine, in several places at once."""
        rewords = {
            "references/orchestrator.md": (
                ("Three rules keep half-finished creative work and endless tweaking away from the owner.",
                 "These three rules stop unfinished work and endless polishing from reaching the owner."),
                ("Asking again is the defect, and it costs them a turn every time.",
                 "Asking a second time wastes one of their turns."),
                ("Verify the exact cut and its packaging separately before approval.",
                 "Check the rendered cut and its publish metadata as two distinct proofs prior to approval."),
            ),
            "references/youtube-creative.md": (
                ("Verify the exact cut and its packaging separately before approval",
                 "Require independent evidence for the video cut and the publish metadata before approval"),
            ),
            "skills/catch-up/SKILL.md": (("in 15 seconds", "in about fifteen seconds"),),
        }
        with ExitStack() as changes:
            for rel, pairs in rewords.items():
                for old, new in pairs:
                    changes.enter_context(self.planted(rel, _swap(old, new)))
            found = {name: issues for name, issues in verify.run_all_checks(self.root).items() if issues}
        self.assertEqual(found, {})


class PrivacyScanTests(unittest.TestCase):
    """Every sample is assembled at run time, so neither this repo nor a push scanner sees a whole one."""

    def leaks(self, line: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "note.md").write_text(f"Check {line} before release.\n", encoding="utf-8")
            return verify.check_privacy_hygiene(Path(tmp))

    def test_each_private_identifier_is_named_by_its_own_rule(self) -> None:
        for rule, token in {
            "windows_user_path": "C:" + "\\Users\\" + "alex",
            "posix_home_path": "/".join(("", "home", "alex", "private", "notes.md")),
            "private_ipv4": ".".join(("172", "20", "14", "9")),
            "personal_email": "alex.dev" + "@" + "internal-studio.io",
            "ssh_user_uri": "ssh://" + "runner" + "@" + "buildbox.local",
        }.items():
            with self.subTest(rule=rule):
                self.assertTrue(any(leak.startswith(f"PRIVACY_LEAK:note.md:{rule}:") for leak in self.leaks(token)))

    def test_modern_credentials_are_caught_and_never_echoed(self) -> None:
        body = "Dummy0" * 6
        for name, (prefix, rest) in {
            "github_classic": ("gh" + "p_", body),
            "github_fine_grained": ("github" + "_pat_", body[:22] + "_" + body),
            "openai_legacy": ("s" + "k-", body),
            "openai_project": ("s" + "k-proj-", body[:12] + "-" + body[:12] + "_" + body[:12]),
            "anthropic": ("s" + "k-ant-", "api03-" + body[:18] + "_" + body[:18] + "-AA"),
            "aws_access_key": ("AK" + "IA", "DUMMY0DUMMY0DUMM"),
        }.items():
            with self.subTest(credential=name):
                self.assertEqual(self.leaks(prefix + rest), ["PRIVACY_LEAK:note.md:credential_token:[redacted]"])
                self.assertEqual(self.leaks(f"KEY={prefix + rest}"), ["PRIVACY_LEAK:note.md:credential_token:[redacted]"])

    def test_text_that_only_looks_like_a_key_is_fine(self) -> None:
        for text in ("the s" + "k-ant- prefix", "s" + "k-proj-<your key>", "github" + "_pat_ tokens", "AK" + "IA keys",
                     "AK" + "IAdummy0dummy0dumm", "AK" + "IA" + "DUMMY0" * 4, "task-anthropic-and-openai-comparison-notes",
                     "alex@example.com", "8.8.8.8"):
            with self.subTest(text=text):
                self.assertEqual(self.leaks(text), [])


if __name__ == "__main__":
    unittest.main()
