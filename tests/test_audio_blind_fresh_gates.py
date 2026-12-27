"""Deterministic gate tests for blind_receipt, audio_gate, edit_guard extensions, and context_glue.check_fresh."""
from contextlib import redirect_stdout
from datetime import date, datetime
import io
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from scripts import audio_gate, blind_receipt, context_glue, edit_guard

WIN = ("candidate", "candidate")
LOSS = ("rival", "rival")
SPLIT = ("candidate", "rival")

CLEAN_SWEEP = [
    ("top-rival", "family-x", *WIN),
    ("top-rival", "family-y", *WIN),
    ("rival-2", "family-x", *WIN),
    ("rival-2", "family-y", *WIN),
    ("rival-3", "family-x", *WIN),
    ("rival-3", "family-y", *WIN),
]
RANK_TWO = [
    ("top-rival", "family-x", *LOSS),
    ("top-rival", "family-y", *LOSS),
    ("rival-2", "family-x", *WIN),
    ("rival-2", "family-y", *WIN),
    ("rival-3", "family-x", *WIN),
    ("rival-3", "family-y", *WIN),
]
SIX_OF_EIGHT_READS = [
    ("top-rival", "family-x", *WIN),
    ("top-rival", "family-y", *WIN),
    ("rival-2", "family-x", *SPLIT),
    ("rival-2", "family-y", *SPLIT),
]
CUT_PLAN = {
    "windows": [
        {"start": 0.0, "end": 2.0, "expect": "audible"},
        {"start": 2.0, "end": 3.0, "expect": "silent"},
    ]
}
QUEUE = [
    {"id": f"ep-0{11 + i}", "title": f"Episode {11 + i}", "status": "draft"}
    for i in range(4)
]


def _receipt(pairs, *, claimed="CERTIFIED", verifier="verifier-b", makers=None):
    return {
        "candidate": "ours-v7",
        "writer": "worker-a",
        "verifier": verifier,
        "top_rival": "top-rival",
        "claimed": claimed,
        "makers": makers if makers is not None else [],
        "pairs": [
            {"rival": rival, "judge": judge, "order_ab": ab, "order_ba": ba}
            for rival, judge, ab, ba in pairs
        ],
    }


def _write_json(path: Path, data) -> str:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return str(path)


def _wav(path: Path, spans, channels: int = 1, dead: int | None = None) -> str:
    rate = 8000
    frames = bytearray()
    for seconds, level in spans:
        for n in range(int(seconds * rate)):
            value = int(level * 32767 * math.sin(2 * math.pi * 440 * n / rate))
            for channel in range(channels):
                frames += struct.pack("<h", 0 if channel == dead else value)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(frames)
    return str(path)


def _codes(report):
    return set(report["errors"])


class BlindReceiptTests(unittest.TestCase):
    def test_rank_two_is_never_certified(self):
        report = blind_receipt.check_receipt(_receipt(RANK_TWO))
        self.assertFalse(report["ok"])
        self.assertEqual((report["pair_wins"], report["pairs"], report["computed"]), (4, 6, "NOT_CERTIFIED"))
        self.assertTrue(report["clears_60_percent"])
        self.assertLessEqual({"TOP_RIVAL_NOT_BEATEN", "CLAIM_NOT_SUPPORTED"}, _codes(report))

    def test_the_bar_is_exactly_sixty_percent_of_pairs(self):
        rivals = [("top-rival", WIN), ("rival-2", WIN), ("rival-3", WIN), ("rival-4", LOSS), ("rival-5", SPLIT)]
        three_of_five = [(name, "family-x", *votes) for name, votes in rivals]
        self.assertTrue(blind_receipt.check_receipt(_receipt(three_of_five))["ok"])
        two_of_four = blind_receipt.check_receipt(_receipt(SIX_OF_EIGHT_READS))
        self.assertEqual((two_of_four["pair_wins"], two_of_four["pairs"]), (2, 4))
        self.assertIn("BELOW_60_PERCENT_OF_PAIRS", _codes(two_of_four))

    def test_an_honest_or_modest_claim_passes(self):
        for pairs in (SIX_OF_EIGHT_READS, CLEAN_SWEEP):
            report = blind_receipt.check_receipt(_receipt(pairs, claimed="NOT_CERTIFIED"))
            self.assertTrue(report["ok"], report)

    def test_who_may_judge_and_what_counts_as_a_pair(self):
        sweep = CLEAN_SWEEP
        cases = {
            "VERIFIER_IS_WRITER": _receipt(sweep, verifier=" WORKER-A "),
            "JUDGE_IS_MAKER:0": _receipt(sweep, makers=["Family-X"]),
            "DUPLICATE_PAIR:6": _receipt(sweep + sweep[:1]),
            "UNEXPECTED_FIELD:win_rate": {**_receipt(sweep), "win_rate": 1.0},
            "TOP_RIVAL_NOT_JUDGED": _receipt(sweep[2:]),
            "RIVAL_IS_CANDIDATE:0": _receipt([("ours-v7", "family-x", *WIN)] + sweep),
            "CLAIM_INVALID": _receipt(sweep, claimed="WON"),
            "PAIRS_MISSING": _receipt([]),
        }
        for code, receipt in cases.items():
            with self.subTest(code=code):
                report = blind_receipt.check_receipt(receipt)
                self.assertFalse(report["ok"])
                self.assertIn(code, _codes(report))
        half = _receipt(sweep)
        del half["pairs"][0]["order_ba"]
        self.assertIn("PAIR_INVALID:0", _codes(blind_receipt.check_receipt(half)))
        self.assertEqual(_codes(blind_receipt.check_receipt([])), {"RECEIPT_NOT_OBJECT"})

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = _write_json(Path(tmp) / "good.json", _receipt(CLEAN_SWEEP))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(blind_receipt.main([good]), 0)
                self.assertEqual(blind_receipt.main([str(Path(tmp) / "missing.json")]), 2)


class AudioGateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def codes(self, spans, plan=None, **wav):
        report = audio_gate.check_audio(Path(_wav(self.tmp / "mix.wav", spans, **wav)), plan)
        return [failure["code"] for failure in report["failures"]]

    def test_missing_and_leaking_sound(self):
        self.assertEqual(self.codes([(2, 0.3)]), [])
        self.assertEqual(self.codes([(2, 0)]), ["MUTED"])
        self.assertEqual(self.codes([(1, 0.3), (0.8, 0), (1.2, 0.3)]), ["SILENT_GAP"])
        self.assertEqual(self.codes([(1, 0.3), (0.3, 0), (1, 0.3)]), [])
        self.assertEqual(self.codes([(2, 0.3), (1, 0.01)], CUT_PLAN), ["BLEED"])
        self.assertEqual(self.codes([(2, 0.3), (1, 0)], CUT_PLAN), [])
        self.assertEqual(self.codes([(2, 0.3)], channels=2, dead=1), ["DEAD_CHANNEL"])
        self.assertEqual(self.codes([(2, 0.3)], channels=2), [])

    def test_anything_unmeasured_is_not_checked(self):
        late = {"windows": [{"start": 0, "end": 9, "expect": "silent"}]}
        for plan in (late, {"windows": []}, {"windows": [{"start": 1, "end": 1, "expect": "audible"}]}, {}):
            with self.subTest(plan=plan):
                self.assertEqual(self.codes([(2, 0.3)], plan), ["NOT_CHECKED"])
        not_wav = self.tmp / "clip.mp4"
        not_wav.write_bytes(b"not audio")
        report = audio_gate.check_audio(not_wav)
        self.assertEqual((report["ok"], report["status"]), (False, "NOT_CHECKED"))
        self.assertEqual(audio_gate.check_audio(self.tmp / "missing.wav")["status"], "NOT_CHECKED")

    def test_cli_never_falls_back_when_the_plan_is_unreadable(self):
        mix = _wav(self.tmp / "mix.wav", [(2, 0.3)])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(audio_gate.main([mix]), 0)
            self.assertEqual(audio_gate.main([mix, "--plan", str(self.tmp / "missing.json")]), 2)


class ReplaceAndQuotingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.queue = _write_json(Path(tmp.name) / "queue.json", QUEUE)

    def test_replace_and_json_integrity(self):
        reason, facts = edit_guard.check_replace(self.queue, '"status": "draft"', '"status": "ready"')
        self.assertEqual((reason, facts["matches"], facts["lines"]), ("ambiguous_match", 4, [5, 10, 15, 20]))
        self.assertIsNone(edit_guard.check_replace(self.queue, '"status": "draft"', '"status": "ready"', 4)[0])
        self.assertEqual(edit_guard.check_replace(self.queue, '"status": "live"')[0], "no_match")
        old = '"title": "Episode 14"'
        self.assertEqual(edit_guard.check_replace(self.queue, old, '"title": "Episode "14""')[0], "breaks_json")
        self.assertIsNone(edit_guard.check_replace(self.queue, old, '"title": "Episode 14b"')[0])

    def test_shell_quoting_and_heredocs(self):
        table = [
            ("bash", 'python -c "print("two words")"', "nested_quotes"),
            ("bash", "git commit -m 'it's done'", "unbalanced_quotes"),
            ("bash", 'echo "$env:PATH"', "wrong_shell_syntax"),
            ("bash", "cd repo && npm test", None),
            ("powershell", "cd repo && npm test", "wrong_shell_syntax"),
            ("powershell", "npm test 2>/dev/null", "wrong_shell_syntax"),
            ("powershell", "git pull; if ($?) { npm test }", None),
            ("pwsh", "cd repo && npm test", None),
            ("cmd", "echo 'two words'", "wrong_shell_syntax"),
            ("cmd", 'dir "C:\\Program Files" && echo ok', None),
        ]
        for shell, command, reason in table:
            with self.subTest(shell=shell, command=command):
                self.assertEqual(edit_guard.check_quoting(command, shell), reason)
        body = "python - <<'EOF'\nprint(\"it's done\")\nEOF"
        self.assertIsNone(edit_guard.strip_heredocs(body)[0])
        self.assertEqual(edit_guard.strip_heredocs("bash <<EOF\nrm -rf /\nEOF")[0], "nested_shell")


class CapsuleFreshnessTests(unittest.TestCase):
    CAPSULE = "# STATE CAPSULE: Example Shop (as of 2026-03-02)\nTurn-1 read.\n"

    def test_age_and_repo_moved_and_cli(self):
        self.assertEqual(context_glue.check_fresh(self.CAPSULE, date(2026, 3, 9)), [])
        self.assertIn("STALE_BY_AGE", context_glue.check_fresh(self.CAPSULE, date(2026, 3, 10))[0])
        next_day = datetime.fromisoformat("2026-03-03T01:00:00+00:00")
        self.assertIn("REPO_MOVED", context_glue.check_fresh(self.CAPSULE, date(2026, 3, 3), moved=next_day)[0])
        with tempfile.TemporaryDirectory() as tmp:
            capsule = Path(tmp) / "STATE-CAPSULE.md"
            capsule.write_text(self.CAPSULE, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(context_glue.main(["check-fresh", str(capsule), "--today", "2026-03-03"]), 0)
                self.assertEqual(context_glue.main(["check-fresh", str(capsule), "--today", "2026-03-03",
                                                    "--repo", str(Path(tmp) / "no-repo")]), 2)


if __name__ == "__main__":
    unittest.main()
