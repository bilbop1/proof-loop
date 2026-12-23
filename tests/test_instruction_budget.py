"""Instruction budget, link integrity, and privacy self-check tests for proof-loop."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify_proof_loop.py"


def _copy_repo(dst: Path) -> Path:
    shutil.copytree(
        REPO_ROOT,
        dst,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
    )
    return dst


def _run_verify(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(VERIFY_SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


def _pad_skill_to_exact_bytes(skill_path: Path, target_bytes: int) -> None:
    current = skill_path.read_bytes()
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
    skill_path.write_bytes(padded)


class InstructionBudgetTests(unittest.TestCase):
    def test_assumption_reset_is_required_in_both_stage_three_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_repo(Path(tmp) / "reset")
            for rel in ("SKILL.md", "references/orchestrator.md"):
                path = root / rel
                original = path.read_text(encoding="utf-8")
                for term in ("First-Principles Assumption Reset", "goal_without_solution",
                             "verified_facts", "dropped_assumption", "cheapest_falsifier"):
                    with self.subTest(file=rel, term=term):
                        path.write_text(original.replace(term, "REMOVED"), encoding="utf-8")
                        proc = _run_verify(root)
                        self.assertEqual(proc.returncode, 1)
                        self.assertIn(f"MISSING_ASSUMPTION_RESET:{rel}:{term}", proc.stdout)
                path.write_text(original, encoding="utf-8")

    def test_live_repo_passes_all_checks(self) -> None:
        proc = _run_verify(REPO_ROOT)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("PASS: proof-loop self-check passed with 0 issues.", proc.stdout)

    def test_live_skill_keeps_breathing_room_ascii_and_lf(self) -> None:
        """New detail belongs in references/. Without this, SKILL.md creeps back to its hard limit."""
        raw = (REPO_ROOT / "SKILL.md").read_bytes()
        if sys.platform == "win32":
            raw = raw.replace(b"\r\n", b"\n")  # git may check it out with Windows line endings
        self.assertLessEqual(len(raw), 8_800)
        self.assertTrue(raw.isascii())
        self.assertNotIn(b"\r", raw)

    def test_skill_byte_budget_boundary_11999_passes_and_12000_exits_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_root = _copy_repo(Path(tmp) / "ok_11999")
            _pad_skill_to_exact_bytes(ok_root / "SKILL.md", 11_999)
            ok_proc = _run_verify(ok_root)
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)

            bad_root = _copy_repo(Path(tmp) / "bad_12000")
            _pad_skill_to_exact_bytes(bad_root / "SKILL.md", 12_000)
            bad_proc = _run_verify(bad_root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout + bad_proc.stderr)
            self.assertIn("SKILL_OVERSIZE:SKILL.md:12000_bytes", bad_proc.stdout)

    def test_physical_line_length_600_passes_and_601_exits_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_root = _copy_repo(Path(tmp) / "line_600")
            ref_ok = ok_root / "references" / "orchestrator.md"
            ref_ok.write_text(
                ref_ok.read_text(encoding="utf-8") + "\n" + ("x" * 600) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(_run_verify(ok_root).returncode, 0)

            bad_root = _copy_repo(Path(tmp) / "line_601")
            ref_bad = bad_root / "references" / "orchestrator.md"
            ref_bad.write_text(
                ref_bad.read_text(encoding="utf-8") + "\n" + ("y" * 601) + "\n",
                encoding="utf-8",
            )
            bad_proc = _run_verify(bad_root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout + bad_proc.stderr)
            self.assertIn("LINE_TOO_LONG:references/orchestrator.md:", bad_proc.stdout)

    def test_broken_link_and_broken_anchor_exit_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_file_root = _copy_repo(Path(tmp) / "broken_file")
            skill_a = missing_file_root / "SKILL.md"
            skill_a.write_text(
                skill_a.read_text(encoding="utf-8") + "\nSee [missing](references/not-there.md).\n",
                encoding="utf-8",
            )
            proc_a = _run_verify(missing_file_root)
            self.assertEqual(proc_a.returncode, 1, proc_a.stdout)
            self.assertIn("BROKEN_LINK:SKILL.md", proc_a.stdout)

            bad_anchor_root = _copy_repo(Path(tmp) / "broken_anchor")
            yt_doc = bad_anchor_root / "references" / "youtube-creative.md"
            yt_doc.write_text(
                yt_doc.read_text(encoding="utf-8") + "\nSee [missing anchor](orchestrator.md#absent-section).\n",
                encoding="utf-8",
            )
            proc_b = _run_verify(bad_anchor_root)
            self.assertEqual(proc_b.returncode, 1, proc_b.stdout)
            self.assertIn("BROKEN_ANCHOR:references/youtube-creative.md", proc_b.stdout)

    def test_synthetic_private_identifiers_exit_one(self) -> None:
        synthetic_cases = {
            "posix_home": "/".join(("", "home", "alex", "private", "notes.md")),
            "private_lan": ".".join(("172", "20", "14", "9")),
            "personal_mail": "alex.dev" + "@" + "internal-studio.io",
            "ssh_target": "ssh://" + "runner" + "@" + "buildbox.local",
        }
        with tempfile.TemporaryDirectory() as tmp:
            for label, token in synthetic_cases.items():
                with self.subTest(case=label):
                    bad_root = _copy_repo(Path(tmp) / label)
                    doc = bad_root / "references" / "zoom-out.md"
                    doc.write_text(
                        doc.read_text(encoding="utf-8") + f"\nCheck {token} before release.\n",
                        encoding="utf-8",
                    )
                    proc = _run_verify(bad_root)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn("PRIVACY_LEAK:references/zoom-out.md:", proc.stdout)

    def test_creative_release_laws_are_pinned_with_negative_controls(self) -> None:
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
        with tempfile.TemporaryDirectory() as tmp:
            for name, phrase in removals.items():
                with self.subTest(removed=name):
                    bad_root = _copy_repo(Path(tmp) / name)
                    doc = bad_root / "references" / "orchestrator.md"
                    original = doc.read_text(encoding="utf-8")
                    self.assertIn(phrase, original)
                    doc.write_text(original.replace(phrase, "REMOVED"), encoding="utf-8")
                    proc = _run_verify(bad_root)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn(f"MISSING_CREATIVE_RELEASE_LAW:references/orchestrator.md:{name}", proc.stdout)

            unrouted = _copy_repo(Path(tmp) / "unrouted")
            skill = unrouted / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace("#creative-release-laws)", "#lightweight-graph-primitives)"),
                encoding="utf-8",
            )
            proc = _run_verify(unrouted)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("MISSING_CREATIVE_RELEASE_LAW:SKILL.md:route", proc.stdout)

            # A harmless reword outside the pinned phrases still passes.
            reworded = _copy_repo(Path(tmp) / "reworded")
            doc = reworded / "references" / "orchestrator.md"
            original = doc.read_text(encoding="utf-8")
            updated = original.replace(
                "Three rules keep half-finished creative work and endless tweaking away from the owner.",
                "These three rules stop unfinished work and endless polishing from reaching the owner.",
            )
            self.assertNotEqual(original, updated)
            doc.write_text(updated, encoding="utf-8")
            proc = _run_verify(reworded)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_zero_ask_local_action_law_is_pinned_with_negative_controls(self) -> None:
        self.assertEqual(_run_verify(REPO_ROOT).returncode, 0)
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
        with tempfile.TemporaryDirectory() as tmp:
            for rel, removals in (("references/orchestrator.md", reference_removals), ("SKILL.md", skill_removals)):
                for name, phrase in removals.items():
                    with self.subTest(doc=rel, removed=name):
                        bad_root = _copy_repo(Path(tmp) / f"{Path(rel).stem}-{name}")
                        doc = bad_root / rel
                        original = doc.read_text(encoding="utf-8")
                        self.assertIn(phrase, original)
                        doc.write_text(original.replace(phrase, "REMOVED"), encoding="utf-8")
                        proc = _run_verify(bad_root)
                        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                        self.assertIn(f"MISSING_ZERO_ASK_LAW:{rel}:{name}", proc.stdout)

            # Deleting the whole reference file fails closed too.
            gone = _copy_repo(Path(tmp) / "gone")
            (gone / "references" / "orchestrator.md").unlink()
            proc = _run_verify(gone)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("MISSING_ZERO_ASK_LAW:references/orchestrator.md:file", proc.stdout)

            # A harmless reword outside the pinned phrases still passes.
            reworded = _copy_repo(Path(tmp) / "reworded")
            doc = reworded / "references" / "orchestrator.md"
            original = doc.read_text(encoding="utf-8")
            updated = original.replace(
                "Asking again is the defect, and it costs them a turn every time.",
                "Asking a second time wastes one of their turns.",
            )
            self.assertNotEqual(original, updated)
            doc.write_text(updated, encoding="utf-8")
            proc = _run_verify(reworded)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_harmless_rephrasing_preserving_linked_behavior_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rephrased_root = _copy_repo(Path(tmp) / "rephrased")
            orch_doc = rephrased_root / "references" / "orchestrator.md"
            original = orch_doc.read_text(encoding="utf-8")
            updated = original.replace(
                "Verify the exact cut and its packaging separately before approval.",
                "Check the rendered cut and its publish metadata as two distinct proofs prior to approval.",
            )
            self.assertNotEqual(original, updated)
            orch_doc.write_text(updated, encoding="utf-8")

            yt_doc = rephrased_root / "references" / "youtube-creative.md"
            yt_orig = yt_doc.read_text(encoding="utf-8")
            yt_updated = yt_orig.replace(
                "Verify the exact cut and its packaging separately before approval",
                "Require independent evidence for the video cut and the publish metadata before approval",
            )
            self.assertNotEqual(yt_orig, yt_updated)
            yt_doc.write_text(yt_updated, encoding="utf-8")

            proc = _run_verify(rephrased_root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
