"""A state capsule is small, complete and honest, or it is not written at all."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import context_glue

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "context_glue.py"

LEDGER = {
    "project": "Example Shop",
    "as_of": "2026-12-23",
    "pinned_intent": {
        "goals": ["Ship checkout v2 before any redesign", {"text": "Keep page weight under 200 KB", "ledger_only": True}],
        "killed_concepts": ["Countdown timers"],
    },
    "live_vs_dead_assets": {
        "active_path": "app/checkout (branch checkout-v2)",
        "assets": [
            {"path": "app/checkout/cart.py", "status": "LIVE_VERIFIED"},
            {"path": "app/checkout/tax.py", "status": "LIVE_VERIFIED", "ledger_only": True},
            {"path": "app/checkout/retry_queue.py", "status": "BUILT_NEVER_RUN_LIVE"},
            {"path": "legacy/cart.py", "status": "DEPRECATED_DO_NOT_TOUCH", "capsule": "legacy/cart.py"},
        ],
    },
    "experiments_ledger": [
        {"what_tried": "One-page checkout", "why_tried": "Too many drop-offs", "measured_before": "41% finish",
         "measured_after": "58% finish over 1,200 visits", "target": "55% finish",
         "effectiveness_verdict": "WORKED", "root_cause": "Fewer page loads",
         "capsule": "One-page checkout: 41% -> 58% finish"},
        {"what_tried": "Exit popup", "why_tried": "Recover carts", "measured_before": "0 recovered",
         "measured_after": "0 of 300 recovered", "target": "15 recovered",
         "effectiveness_verdict": "FAILED_0_PCT", "root_cause": "People close it unread"},
    ],
    "proven_facts": [
        {"fact": "The payment API times out at 30 s", "as_of": "2026-12-20"},
        {"fact": "Phones are 71% of visits", "as_of": "2026-12-23"},
    ],
    "top_real_world_bottlenecks": ["Retry queue has never handled a real failed payment"],
    "active_locks_and_next_step": {
        "locks": ["checkout-v2 has one writer"],
        "waiting_on_owner": [],
        "next_step": "Send 1 real failed payment through retry_queue.py",
    },
}


def edited(change) -> dict:
    ledger = copy.deepcopy(LEDGER)
    change(ledger)
    return ledger


class LedgerRulesTests(unittest.TestCase):
    def rejects(self, change, expected: str) -> None:
        capsules, errors = context_glue.compile_projects([edited(change)])
        self.assertTrue(any(expected in e for e in errors), errors or "accepted")

    def test_valid_ledger_renders_every_section_within_the_limit(self):
        capsules, errors = context_glue.compile_projects([LEDGER])
        self.assertEqual(errors, [])
        text = capsules["example-shop"]
        self.assertEqual(context_glue.check_capsule_bytes(text.encode("utf-8")), [])
        for line in (
            "## pinned_intent (+1 in ledger)",
            "- KILLED: Countdown timers",
            "- ACTIVE: app/checkout (branch checkout-v2)",
            "- LIVE_VERIFIED: cart.py (+1 in ledger)",
            "- BUILT_NEVER_RUN_LIVE (exists, don't rebuild): retry_queue.py",
            "- DEPRECATED_DO_NOT_TOUCH: legacy/cart.py",
            "- WORKED: One-page checkout: 41% -> 58% finish",
            "- The payment API times out at 30 s [2026-12-20]",
            "- Phones are 71% of visits",
            "1. Retry queue has never handled a real failed payment",
            "- OWNER: nothing waiting",
            "- NEXT: Send 1 real failed payment through retry_queue.py",
        ):
            self.assertIn(line, text.splitlines())
        # Without a short line, the whole experiment is shown, including why and the cause.
        self.assertIn("Why: Recover carts. Before: 0 recovered. After: 0 of 300 recovered.", text)

    def test_every_section_is_required_and_cannot_be_empty(self):
        for section in context_glue.SECTIONS:
            with self.subTest(missing=section):
                self.rejects(lambda d: d.pop(section), section)
            with self.subTest(empty=section):
                self.rejects(lambda d: d.update({section: type(d[section])()}), section)
        self.rejects(lambda d: d["pinned_intent"].pop("killed_concepts"), "killed_concepts")
        self.rejects(lambda d: d["live_vs_dead_assets"].update(assets=[]), "assets")
        self.rejects(lambda d: d["live_vs_dead_assets"].pop("active_path"), "active_path")
        self.rejects(lambda d: d["active_locks_and_next_step"].update(next_step=" "), "next_step")

    def test_experiment_without_reason_result_or_verdict_is_rejected(self):
        for field in (*context_glue.EXPERIMENT_FIELDS, "effectiveness_verdict"):
            with self.subTest(missing=field):
                self.rejects(lambda d: d["experiments_ledger"][1].pop(field), f"experiments_ledger[1].{field}")
        for bad in ("SUCCESS", "worked", "", None, True, ["WORKED"]):
            with self.subTest(verdict=bad):
                self.rejects(lambda d: d["experiments_ledger"][0].update(effectiveness_verdict=bad), "verdict")
        for bad in ("TBD", "n/a", " ", 12):
            with self.subTest(measured_after=bad):
                self.rejects(lambda d: d["experiments_ledger"][0].update(measured_after=bad), "measured_after")

    def test_asset_without_an_explicit_status_is_rejected(self):
        for bad in (None, "DEAD", "live_verified", ["LIVE_VERIFIED"]):
            with self.subTest(status=bad):
                self.rejects(lambda d: d["live_vs_dead_assets"]["assets"][3].update(status=bad), "assets[3].status")
        self.rejects(lambda d: d["live_vs_dead_assets"]["assets"][0].pop("status"), "assets[0].status")

    def test_live_and_dead_copies_cannot_be_confused(self):
        def same_label(d):
            del d["live_vs_dead_assets"]["assets"][3]["capsule"]

        def listed_twice(d):
            d["live_vs_dead_assets"]["assets"][3]["path"] = "app\\checkout\\cart.py"

        def dead_active_path(d):
            d["live_vs_dead_assets"]["active_path"] = "legacy/cart.py"

        self.rejects(same_label, "Give each a distinct capsule label")
        self.rejects(listed_twice, "already listed")
        self.rejects(dead_active_path, "active path is marked deprecated")

    def test_a_dead_active_path_is_caught_however_it_is_spelled(self):
        for active in ("legacy/cart.py", "legacy\\cart.py", "Legacy/Cart.py", "./legacy/cart.py", "legacy//cart.py",
                       "legacy/old/../cart.py", " legacy/cart.py "):
            with self.subTest(active=active):
                self.rejects(lambda d: d["live_vs_dead_assets"].update(active_path=active), "active path is marked deprecated")
        for active in ("legacy/cart.pyc", "app/legacy/cart.py", "../legacy/cart.py"):
            with self.subTest(active=active):
                good = edited(lambda d: d["live_vs_dead_assets"].update(active_path=active))
                self.assertEqual(context_glue.compile_projects([good])[1], [])

    def test_live_and_dead_labels_clash_in_either_order(self):
        live = {"path": "app/cart.py", "status": "LIVE_VERIFIED"}
        dead = {"path": "cart.py", "status": "DEPRECATED_DO_NOT_TOUCH"}
        for name, pair in {
            "live_first": [live, dead], "dead_first": [dead, live],
            "respelled_label": [live, {**dead, "path": "old/x.py", "capsule": ".\\Cart.py"}],
        }.items():
            with self.subTest(order=name):
                self.rejects(lambda d: d["live_vs_dead_assets"].update(assets=pair), "Give each a distinct capsule label")
        for pair in ([live, {**dead, "capsule": "old cart.py"}], [{**dead, "capsule": "old cart.py"}, live]):
            good = edited(lambda d: d["live_vs_dead_assets"].update(assets=pair))
            self.assertEqual(context_glue.compile_projects([good])[1], [])
        self.rejects(lambda d: d["live_vs_dead_assets"].update(assets=[live, {**dead, "path": "app//./cart.py"}]),
                     "already listed")

    def test_bad_news_cannot_be_hidden_in_the_ledger(self):
        hide = {"ledger_only": True}
        for name, change in {
            "killed": lambda d: d["pinned_intent"].update(killed_concepts=[{"text": "Timers", **hide}]),
            "never_run": lambda d: d["live_vs_dead_assets"]["assets"][2].update(hide),
            "dead": lambda d: d["live_vs_dead_assets"]["assets"][3].update(hide),
            "failed": lambda d: d["experiments_ledger"][1].update(hide),
            "bottleneck": lambda d: d.update(top_real_world_bottlenecks=[{"text": "No sales", **hide}]),
        }.items():
            with self.subTest(hidden=name):
                self.rejects(change, "must stay in the capsule")
        self.rejects(lambda d: d["pinned_intent"]["goals"].pop(0), "every entry is ledger_only")

    def test_short_line_cannot_invent_a_number(self):
        self.rejects(lambda d: d["experiments_ledger"][0].update(capsule="One-page checkout: 41% -> 85%"),
                     "numbers not in the entry: 85")

    def test_facts_need_a_date_and_bottlenecks_stop_at_three(self):
        self.rejects(lambda d: d["proven_facts"][0].pop("as_of"), "proven_facts[0].as_of")
        self.rejects(lambda d: d["proven_facts"].append("Undated claim"), "proven_facts[2].as_of")
        self.rejects(lambda d: d.update(top_real_world_bottlenecks=list("abcd")), "keep the top 3")

    def test_slug_cannot_escape_the_output_folder(self):
        for bad in ("../outside", "a/b", "A", "", "a--b"):
            with self.subTest(slug=bad):
                self.rejects(lambda d: d.update(slug=bad), "slug")


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def save(self, data, name: str = "PROJECT-LEDGER.json") -> Path:
        path = self.dir / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def cli(self, expected: int, *argv) -> bytes:
        proc = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, argv)], capture_output=True, check=False)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return proc.stdout

    def test_round_trip_is_deterministic_and_catches_hand_edits(self):
        ledger = self.save(LEDGER)
        first = self.cli(0, "render", ledger)
        self.assertEqual(first, self.cli(0, "render", ledger))
        self.assertNotIn(b"\r", first)

        # Neither key order nor formatting in the ledger changes the capsule.
        reordered = self.dir / "reordered.json"
        reordered.write_text(json.dumps(LEDGER, indent=4, sort_keys=True), encoding="utf-8-sig")
        self.assertEqual(self.cli(0, "render", reordered), first)

        capsule = self.dir / "STATE-CAPSULE.md"
        self.cli(0, "render", ledger, "--output", capsule)
        self.assertEqual(capsule.read_bytes(), first)
        self.cli(0, "validate", ledger, "--capsule", capsule)
        self.cli(0, "check-size", capsule)
        capsule.write_bytes(first.replace(b"58%", b"98%"))
        self.assertIn(b"does not match its ledger", self.cli(2, "validate", ledger, "--capsule", capsule))

    def test_oversized_capsule_is_rejected_at_the_exact_byte_and_never_written(self):
        size = len(context_glue.render_capsule(LEDGER).encode("utf-8"))
        ledger, target = self.save(LEDGER), self.dir / "out.md"
        self.cli(0, "validate", ledger, "--max-bytes", size)
        self.assertIn(b"1 over the", self.cli(2, "validate", ledger, "--max-bytes", size - 1))
        self.cli(2, "render", ledger, "--max-bytes", size - 1, "--output", target)
        self.assertFalse(target.exists())

        # Bytes count, not characters: this fits at 2,500 characters and not at 2,500 bytes.
        wide = edited(lambda d: d["proven_facts"].append({"fact": "\u00e9" * 1000, "as_of": "2026-12-23"}))
        self.assertLess(len(context_glue.render_capsule(wide)), context_glue.MAX_BYTES)
        self.assertIn(b"over the 2500 limit", self.cli(2, "validate", self.save(wide)))

    def test_seed_writes_one_capsule_per_project_or_none(self):
        other = edited(lambda d: d.update(project="Second", slug="second-app"))
        out = self.dir / "capsules"
        seed = self.save({"projects": [LEDGER, other]}, "seed.json")
        self.cli(2, "render", seed)
        self.cli(2, "render", seed, "--output", self.dir / "one.md")
        self.cli(0, "render", seed, "--out-dir", out)
        written = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        self.assertEqual(written, ["example-shop/STATE-CAPSULE.md", "second-app/STATE-CAPSULE.md"])

        for name, projects in {
            "one_bad_project": [LEDGER, edited(lambda d: d["experiments_ledger"][0].pop("why_tried"))],
            "same_slug_twice": [LEDGER, LEDGER], "no_projects": [], "not_an_object": ["Example Shop"],
        }.items():
            with self.subTest(seed=name):
                blocked = self.dir / name
                self.cli(2, "render", self.save({"projects": projects}, "bad.json"), "--out-dir", blocked)
                self.assertFalse(blocked.exists())

    def test_check_size_rejects_oversized_gutted_and_missing_files(self):
        good = context_glue.render_capsule(LEDGER)
        path = self.dir / "capsule.md"
        for name, text in {"oversized": good + "x" * context_glue.MAX_BYTES, "empty": "",
                           "lost_section": good.replace("## experiments_ledger", "")}.items():
            with self.subTest(capsule=name):
                path.write_text(text, encoding="utf-8", newline="\n")
                self.cli(2, "check-size", path)
        self.cli(2, "check-size", self.dir / "gone.md")

    def test_unreadable_ledgers_and_bad_limits_exit_two(self):
        bad = self.dir / "bad.json"
        for text in ("", "{", "[]", "null", '{"project": "a", "project": "b"}'):
            with self.subTest(ledger=text):
                bad.write_text(text, encoding="utf-8")
                self.cli(2, "validate", bad)
        self.cli(2, "validate", self.dir / "gone.json")
        self.cli(2, "validate", self.save(LEDGER), "--max-bytes", 0)


if __name__ == "__main__":
    unittest.main()
