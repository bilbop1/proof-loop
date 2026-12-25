"""Internal scores answer to viewers, and missing viewer data is never dressed up as a result."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # Lets this file run on its own.
from scripts import attention_loop as loop

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "attention_loop.py"


def item(n: int, **extra) -> dict:
    return {"item_id": f"item-{n:02}", "channel": "demo", "published_at": f"2026-01-{n:02}", **extra}


def run(records: list, **options) -> dict:
    return loop.analyze(records, **options)["channels"]["demo"]


def gate(report: dict, name: str = "pacing") -> dict:
    return next(row for row in report["gates"] if row["gate"] == name)


class CalibrationTests(unittest.TestCase):
    def test_high_score_with_cratered_clicks_or_retention_is_a_blind_spot(self):
        report = run([item(1, internal_ai_score=9.1, ctr_pct=1.2, ret30_pct=70),
                      item(2, internal_ai_score=8.0, ctr_pct=7, ret30_pct=22),
                      item(3, internal_ai_score=9, ctr_pct=7, ret30_pct=70),
                      item(4, internal_ai_score=5, ctr_pct=1, ret30_pct=10)])
        rows = report["calibration"]["items"]
        self.assertEqual([r["flag"] for r in rows], [loop.BLIND_SPOT, loop.BLIND_SPOT, None, None])
        self.assertEqual([r["below_floor"] for r in rows[:2]], [["ctr_pct"], ["ret30_pct"]])
        self.assertIn(loop.BLIND_SPOT, report["flags"])
        self.assertEqual((rows[2]["human_score"], rows[2]["error"]), (10.0, -1.0))

    def test_good_results_and_missing_metrics_are_not_flagged(self):
        report = run([item(1, internal_ai_score=9, views=50), item(2, ctr_pct=1)])
        self.assertEqual(report["calibration"]["status"], "NOT_MEASURABLE")
        self.assertIsNone(report["calibration"]["mean_absolute_error"])
        self.assertNotIn(loop.BLIND_SPOT, report["flags"])

    def test_floors_are_adjustable_and_checked(self):
        records = [item(1, internal_ai_score=9, ctr_pct=4)]
        self.assertEqual(run(records)["flags"], [])
        self.assertEqual(run(records, ctr_floor=5)["flags"], [loop.BLIND_SPOT])
        for bad in (-1, 101, float("nan")):
            with self.assertRaises(loop.InputError):
                loop.analyze(records, ctr_floor=bad)

    def test_rank_agreement_needs_five_items_and_reads_direction(self):
        records = [item(n, internal_ai_score=n, ret30_pct=90 - n * 5) for n in range(1, 6)]
        self.assertEqual(run(records)["calibration"]["rank_agreement"],
                         {"metric": "ret30_pct", "n": 5, "spearman": -1.0})
        self.assertIsNone(run(records[:4])["calibration"]["rank_agreement"]["spearman"])
        flat = [item(n, internal_ai_score=8, ret30_pct=n) for n in range(1, 6)]
        self.assertIsNone(run(flat)["calibration"]["rank_agreement"]["spearman"])


class FatigueTests(unittest.TestCase):
    def test_three_in_a_row_is_flagged_whatever_the_input_order(self):
        records = [item(n, grammar_id=g, views=100) for n, g in enumerate("abbbc", 1)]
        for ordered in (records, records[::-1]):
            tired = run(ordered)["formula_fatigue"]
            self.assertEqual((tired["status"], tired["grammars"]), (loop.FATIGUE, ["b"]))
            self.assertEqual(tired["long_runs"][0]["item_ids"], ["item-02", "item-03", "item-04"])

    def test_variety_and_unlabeled_items_are_not_fatigue(self):
        self.assertEqual(run([item(n, grammar_id=g) for n, g in enumerate("aabbab", 1)])["formula_fatigue"]["status"], "OK")
        unlabeled = run([item(n) for n in range(1, 6)])["formula_fatigue"]
        self.assertEqual((unlabeled["status"], unlabeled["grammars"]), ("NOT_MEASURABLE", []))

    def test_dominance_needs_a_decline_too(self):
        grammars = "aabaabaa"  # Six of eight, never three in a row.
        falling = run([item(n, grammar_id=g, ret30_pct=80 - 6 * n) for n, g in enumerate(grammars, 1)])["formula_fatigue"]
        self.assertEqual((falling["grammars"], falling["declining_while_dominated"]), (["a"], True))
        steady = run([item(n, grammar_id=g, ret30_pct=60) for n, g in enumerate(grammars, 1)])["formula_fatigue"]
        self.assertEqual((steady["status"], steady["dominant_share"]), ("OK", 0.75))

    def test_an_old_streak_leaves_the_window(self):
        records = [item(n, grammar_id="a" if n < 4 else f"g{n % 2}") for n in range(1, 16)]
        self.assertEqual(run(records)["formula_fatigue"]["status"], "OK")

    def test_age_matched_views_stop_new_items_looking_worse(self):
        records = [item(n, grammar_id=g, views=1000 - 100 * n, views_matched=300) for n, g in enumerate("aabaabaa", 1)]
        self.assertEqual(run(records)["formula_fatigue"]["status"], "OK")
        raw = [{k: v for k, v in r.items() if k != "views_matched"} for r in records]
        report = run(raw)
        self.assertEqual(report["formula_fatigue"]["status"], loop.FATIGUE)
        self.assertTrue(any("not age-matched" in w for w in report["warnings"]))

    def test_a_few_age_matched_views_cannot_switch_off_the_batch(self):
        def tired(matched: int, falling: bool = True) -> dict:
            return run([item(n, grammar_id=g, views=1000 - (100 * n if falling else 0),
                             **({"views_matched": 300} if n <= matched else {}))
                        for n, g in enumerate("aabaabaaba", 1)])["formula_fatigue"]

        for matched in (0, 1, 3, 4):  # Four is enough for a trend, but not enough to speak for ten items.
            with self.subTest(matched=matched):
                self.assertEqual((tired(matched)["status"], tired(matched)["trends"][0]["metric"]), (loop.FATIGUE, "views"))
        for matched in (5, 10):
            with self.subTest(matched=matched):
                self.assertEqual((tired(matched)["status"], tired(matched)["trends"][0]["metric"]), ("OK", "views_matched"))
        self.assertEqual(tired(1, falling=False)["status"], "OK")


class GateTests(unittest.TestCase):
    def test_gate_whose_failures_do_fine_is_a_prune_candidate(self):
        records = [item(n, ret30_pct=70, failed_soft_gates=["pacing"]) for n in range(1, 4)]
        records += [item(n, ret30_pct=50, passed_gates=["pacing"]) for n in range(4, 8)]
        report = run(records)
        self.assertEqual(gate(report)["verdict"], loop.PRUNE)
        self.assertIn(("pacing", "LOG_ONLY_TRIAL"), [(m["target"], m["action"]) for m in report["next_batch"]])

    def test_gate_that_predicts_viewers_is_kept(self):
        records = [item(n, ret30_pct=20, failed_soft_gates=["pacing"]) for n in range(1, 4)]
        records += [item(n, ret30_pct=60, passed_gates=["pacing"]) for n in range(4, 8)]
        report = run(records)
        self.assertEqual(gate(report)["verdict"], "KEEP_PREDICTS_VIEWERS")
        self.assertNotIn(loop.PRUNE, report["flags"])

    def test_a_gate_is_never_relaxed_when_its_failures_did_worse(self):
        def shipped(first: int, scores: tuple, **extra) -> list:
            return [item(n, ret30_pct=r, **extra) for n, r in enumerate(scores, first)]

        failed, passed = {"failed_soft_gates": ["pacing"]}, {"passed_gates": ["pacing"]}
        held = [{**item(n, **failed), "published_at": None} for n in range(20, 23)]
        for name, records, verdict in (
            # Failures dominate the channel, so they used to be compared with their own median.
            ("mostly_failures", shipped(1, (10, 10, 10, 10, 10), **failed) + shipped(6, (90, 90, 90), **passed),
             "KEEP_PREDICTS_VIEWERS"),
            ("only_failures", shipped(1, (5, 5, 5, 5), **failed), loop.UNCLEAR),
            ("one_better_pass", shipped(1, (5, 5, 5, 5), **failed) + shipped(5, (90,), **passed), loop.UNCLEAR),
            # Unlabeled items must not hide that failures did worse than passes.
            ("weak_unlabeled", shipped(1, (40, 40, 40), **failed) + shipped(4, (60, 60, 60), **passed)
             + shipped(7, (10,) * 6), loop.UNCLEAR),
            ("held_back", held + shipped(1, (50, 50, 50), **passed) + shipped(4, (10,), **failed)
             + shipped(5, (90,) * 4), loop.UNCLEAR),
        ):
            with self.subTest(case=name):
                report = run(records)
                self.assertEqual(gate(report)["verdict"], verdict)
                self.assertNotIn(loop.PRUNE, report["flags"])
                self.assertNotIn("LOG_ONLY_TRIAL", [m["action"] for m in report["next_batch"]])
        # Known good: failures that did better, even as most of the channel, still suggest a trial.
        better = run(shipped(1, (90, 90, 90, 90), **failed) + shipped(5, (40, 40), **passed))
        self.assertEqual(gate(better)["verdict"], loop.PRUNE)

    def test_blocking_gate_is_judged_against_items_shipped_without_it(self):
        held = [{**item(n, failed_soft_gates=["pacing"]), "published_at": None} for n in range(20, 24)]
        before = [item(n, ret30_pct=60) for n in range(1, 5)]
        weak = run(held + before + [item(n, ret30_pct=55, passed_gates=["pacing"]) for n in range(5, 9)])
        self.assertEqual(gate(weak)["verdict"], loop.PRUNE)
        strong = run(held + before + [item(n, ret30_pct=80, passed_gates=["pacing"]) for n in range(5, 9)])
        self.assertEqual(gate(strong)["verdict"], "KEEP_PREDICTS_VIEWERS")
        alone = run(held + [item(n, ret30_pct=80, passed_gates=["pacing"]) for n in range(5, 9)])
        self.assertEqual(gate(alone)["verdict"], loop.UNTESTED)

    def test_a_verdict_that_hangs_on_one_item_or_on_retired_work_is_inconclusive(self):
        held = [{**item(n, failed_soft_gates=["pacing"]), "published_at": None} for n in range(20, 24)]
        passed = [item(n, ret30_pct=r, passed_gates=["pacing"]) for n, r in enumerate((40, 50, 60), 1)]
        close = run(held + passed + [item(n, ret30_pct=r) for n, r in enumerate((30, 51, 70), 4)])
        self.assertEqual(gate(close)["verdict"], loop.UNCLEAR)
        old = [item(n, ret30_pct=90, retired=True) for n in range(4, 9)] + [item(n, ret30_pct=20) for n in range(9, 12)]
        report = run(held + passed + old)
        self.assertEqual(gate(report)["verdict"], loop.UNCLEAR)
        self.assertNotIn(loop.PRUNE, report["flags"])

    def test_hard_gates_and_rare_failures_are_never_pruned(self):
        records = [item(n, ret30_pct=70, failed_soft_gates=["hard:rights"]) for n in range(1, 5)]
        records += [item(5, ret30_pct=70, failed_soft_gates=["pacing"]), item(6, ret30_pct=10, passed_gates=["pacing"])]
        report = run(records)
        self.assertEqual(gate(report, "hard:rights")["verdict"], "KEEP_HARD_GATE")
        self.assertEqual(gate(report)["verdict"], "NOT_ENOUGH_DATA")
        self.assertNotIn(loop.PRUNE, report["flags"])


class PreLaunchTests(unittest.TestCase):
    def test_no_records_is_an_honest_blank(self):
        report = loop.analyze([])
        self.assertEqual((report["ok"], report["status"], report["published_items"]), (True, loop.PRE_LAUNCH, 0))
        self.assertIn("unvalidated gates", report["warnings"][0])

    def test_endless_polish_with_no_viewers_raises_the_alert(self):
        draft = {**item(1), "published_at": None}
        for extra in ({"polish_cycles": 3}, {"failed_soft_gates": [f"g{n}" for n in range(13)]}):
            report = run([{**draft, **extra}])
            self.assertEqual((report["status"], report["flags"]), (loop.PRE_LAUNCH, [loop.PERFECTIONISM]))
            self.assertEqual(report["next_batch"][-1]["action"], "SHIP_OR_DROP")
        self.assertEqual(run([{**draft, "polish_cycles": 2}])["flags"], [])
        self.assertEqual(run([{**draft, "polish_cycles": 9}, item(2, views=5)])["flags"], [])

    def test_live_without_numbers_is_not_called_pre_launch(self):
        undated = {**item(1), "published_at": None, "published": True}
        for record in (item(1), undated):
            report = run([record])
            self.assertEqual((report["status"], report["items_with_viewer_data"]), (loop.NO_TELEMETRY, 0))


class NextBatchTests(unittest.TestCase):
    def moves(self, **extra) -> dict:
        records = [item(n, grammar_id=g, ret30_pct=r, **(extra if g == "win" else {})) for n, (g, r) in enumerate(
            [("win", 80), ("lose", 30), ("mid", 50), ("win", 82), ("lose", 31), ("mid", 52), ("win", 84),
             ("lose", 29), ("mid", 51), ("new", 90)], 1)]
        return {m["target"]: m for m in run(records)["next_batch"]}

    def test_weights_follow_results_and_small_samples_do_not_move(self):
        moves = self.moves()
        self.assertEqual({k: moves[k]["action"] for k in ("win", "lose", "mid", "new")},
                         {"win": "INCREASE", "lose": "DECREASE", "mid": "HOLD", "new": "RETEST"})

    def test_a_retired_concept_is_never_boosted_by_its_views(self):
        self.assertEqual((self.moves(retired=True)["win"]["action"], self.moves(retired=True)["win"]["weight"]),
                         ("NO_INCREASE", 0.75))

    def test_weak_opening_is_called_out(self):
        self.assertIn("first_30_seconds", {m["target"] for m in run([item(1, ret30_pct=33.3, ctr_pct=5.9)])["next_batch"]})

    def test_channels_do_not_mix_and_output_is_deterministic(self):
        records = [item(1, grammar_id="a", views=5), item(2, grammar_id="a", views=5),
                   {**item(3, grammar_id="a", views=5), "channel": "other"}]
        report = loop.analyze(records)
        self.assertEqual(list(report["channels"]), ["demo", "other"])
        self.assertEqual(report["flags"], [])
        self.assertEqual(report, loop.analyze(records[::-1]))


class MalformedInputTests(unittest.TestCase):
    def test_untrustworthy_records_are_rejected(self):
        good = item(1, views=10)
        for name, data in {
            "not_a_list": {}, "not_an_object": [1], "missing_date_key": [{"item_id": "a", "channel": "b"}],
            "blank_id": [{**good, "item_id": " "}], "duplicate": [good, good], "unknown_field": [{**good, "ctr": 4}],
            "boolean_number": [{**good, "views": True}], "string_number": [{**good, "ctr_pct": "4%"}],
            "negative": [{**good, "views": -1}], "over_100": [{**good, "ret30_pct": 101}],
            "score_over_10": [{**good, "internal_ai_score": 85}], "infinite": [{**good, "rpm_usd": float("inf")}],
            "fractional_views": [{**good, "views": 1.5}], "bad_date": [{**good, "published_at": "yesterday"}],
            "no_offset": [{**good, "published_at": "2026-01-01T10:00:00"}],
            "numeric_date": [{**good, "published_at": 20260101}],
            "unpublished_with_metrics": [{**good, "published_at": None}],
            "contradicting_publish": [{**good, "published": False}], "gate_string": [{**good, "passed_gates": "x"}],
            "gate_both_ways": [{**good, "passed_gates": ["x"], "failed_soft_gates": ["x"]}],
            "gate_repeated": [{**good, "passed_gates": ["x", "x"]}], "string_flag": [{**good, "retired": "yes"}],
        }.items():
            with self.subTest(case=name), self.assertRaises(loop.InputError):
                loop.analyze(data)

    def cli(self, *argv: str, stdin: bytes = b"") -> tuple[int, dict]:
        done = subprocess.run([sys.executable, "-B", str(SCRIPT), *argv], input=stdin, capture_output=True, check=False)
        return done.returncode, json.loads(done.stdout)

    def test_cli_reads_files_and_stdin_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.json"
            path.write_text(json.dumps([item(1, views=10)]), encoding="utf-8")
            self.assertEqual(self.cli("analyze", "--input", str(path))[1]["status"], loop.ANALYZED)
            self.assertEqual(self.cli("analyze", "--input", str(path) + ".gone")[0], 2)
        self.assertEqual(self.cli("analyze", "--input", "-", stdin=b"[]"), (0, loop.analyze([])))
        for bad in (b"", b"[", b"[NaN]", b'[{"item_id":"a","item_id":"b"}]', b"\xff"):
            with self.subTest(stdin=bad):
                code, report = self.cli("analyze", "--input", "-", stdin=bad)
                self.assertEqual((code, report["ok"], report["status"]), (2, False, "INVALID_INPUT"))
        self.assertEqual(self.cli("analyse")[0], 2)

    def test_schema_covers_every_accepted_field(self):
        code, report = self.cli("schema")
        self.assertEqual((code, set(report["fields"])), (0, set(loop.FIELDS)))


if __name__ == "__main__":
    unittest.main()
