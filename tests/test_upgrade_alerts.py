"""An older project must hear about every high-impact upgrade until it deals with it."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import upgrade_alerts, verify_proof_loop

ROOT = Path(__file__).resolve().parent.parent
YIELD = "2026-12-22-yield-factory"
VOICE = "2026-12-22-author-voice"
DWM = "2026-12-23-windows-dwm-gpu-headroom"
ATTENTION = "2026-12-23-attention-os-inverse-selection"
GLUE = "2026-12-23-context-glue-state-capsule"
HUMAN = "2026-12-23-motivated-humanization-anti-self-validation"
FRONTIER = "2026-12-23-frontier-research-first"
FORGE = "2026-12-24-additive-subtractive-forge"
VISUAL = "2026-12-27-visual-slop-ban"
CEV = "2026-12-29-personalized-cev-harness"


class CheckUpgradesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "older project"
        self.project.mkdir()
        self.receipt = self.project / upgrade_alerts.RECEIPT_NAME

    def cli(self, expected: int, *argv, project: Path | None = None) -> tuple[dict, str]:
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "verify_proof_loop.py"), "check-upgrades",
             "--project", str(project or self.project), *argv],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return json.loads(proc.stdout), proc.stderr

    def pending(self, report: dict) -> list[str]:
        return [alert["id"] for alert in report["pending"]]

    def test_fresh_project_sees_all_alerts_and_the_check_writes_nothing(self):
        report, banner = self.cli(1)
        self.assertEqual((report["status"], report["pending_count"]), ("UPGRADES_AVAILABLE", 11))
        self.assertEqual(self.pending(report), [YIELD, VOICE, DWM, ATTENTION, GLUE, HUMAN, FRONTIER, FORGE, VISUAL, CEV, upgrade_alerts.CONTEXT_ID])
        for text in ("11 HIGH-IMPACT", YIELD, VOICE, DWM, ATTENTION, GLUE, HUMAN, FRONTIER, FORGE, VISUAL, CEV,
                     "references/yield-factory.md", "scripts/voice_gate.py",
                     "references/windows-dwm-gpu-headroom.md", "references/attention-os.md",
                     "references/context-glue.md", "references/motivated-humanization.md",
                     "references/frontier-research-first.md", "scripts/frontier_research_gate.py",
                     "references/additive-subtractive-forge.md",
                     "references/visual-craft-ban.md", "scripts/visual_slop_gate.py",
                     "references/personalized-cev-harness.md", "scripts/wakeup_manifest.py"):
            self.assertIn(text, banner)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_acknowledging_one_clears_only_that_one_then_all(self):
        report, banner = self.cli(1, "--ack", YIELD)
        self.assertEqual(self.pending(report), [VOICE, DWM, ATTENTION, GLUE, HUMAN, FRONTIER, FORGE, VISUAL, CEV, upgrade_alerts.CONTEXT_ID])
        self.assertNotIn(YIELD, banner)
        self.assertEqual(self.pending(self.cli(1)[0]), [VOICE, DWM, ATTENTION, GLUE, HUMAN, FRONTIER, FORGE, VISUAL, CEV, upgrade_alerts.CONTEXT_ID])

        report, banner = self.cli(0, "--ack", VOICE, "--ack", DWM, "--ack", ATTENTION, "--ack", GLUE,
                                  "--ack", HUMAN, "--ack", FRONTIER, "--ack", FORGE, "--ack", VISUAL, "--ack", CEV, "--context-decision", "declined")
        self.assertEqual((report["status"], report["pending_count"], report["pending"]), ("UP_TO_DATE", 0, []))
        self.assertIn("UP TO DATE", banner)
        self.cli(0)
        self.assertEqual({p.name for p in self.project.iterdir()}, {self.receipt.name, ".proof-loop"})

    def test_acknowledging_twice_keeps_the_first_date_and_newer_ids(self):
        saved = {"acknowledged": {YIELD: "2026-12-23", "2027-02-01-something-newer": "2027-02-02"}}
        self.receipt.write_text(json.dumps(saved), encoding="utf-8")
        self.cli(0, "--ack", YIELD, "--ack", VOICE, "--ack", DWM, "--ack", ATTENTION, "--ack", GLUE,
                 "--ack", HUMAN, "--ack", FRONTIER, "--ack", FORGE, "--ack", VISUAL, "--ack", CEV, "--context-decision", "declined")
        after = json.loads(self.receipt.read_text(encoding="utf-8"))["acknowledged"]
        self.assertEqual({k: after[k] for k in saved["acknowledged"]}, saved["acknowledged"])
        self.assertEqual(set(after), {*saved["acknowledged"], VOICE, DWM, ATTENTION, GLUE, HUMAN, FRONTIER, FORGE, VISUAL, CEV})

    def test_malformed_receipt_fails_closed_and_is_never_overwritten(self):
        for bad in ("", "{", "[]", "{}", '{"acknowledged": []}', '{"acknowledged": {"x": true}}',
                    '{"acknowledged": {"x": "yesterday"}}', '{"acknowledged": {"": "2026-12-22"}}',
                    '{"acknowledged": {}, "extra": 1}',
                    '{"acknowledged": {"x": "2026-12-22", "x": "2026-12-23"}}'):
            with self.subTest(receipt=bad):
                self.receipt.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    upgrade_alerts.check_upgrades(ROOT, self.project, [YIELD])
                self.assertEqual(self.receipt.read_text(encoding="utf-8"), bad)
        report, _ = self.cli(2, "--ack", YIELD)
        self.assertEqual((report["ok"], report["status"]), (False, "INVALID_INPUT"))

    def test_explicit_context_decisions(self):
        for _ in range(2):
            report, banner = self.cli(1)
            self.assertEqual(report["pending"][-1]["status"], "PENDING_HUMAN_DECISION")
            self.assertIn("ENABLE or DECLINE", banner)
        self.cli(2, "--ack", upgrade_alerts.CONTEXT_ID)
        for choice in ("accepted", "declined"):
            self.cli(1, "--context-decision", choice)
            saved = json.loads((self.project / upgrade_alerts.DECISIONS).read_text())
            self.assertEqual(saved[upgrade_alerts.CONTEXT_ID]["decision"], choice)
            self.assertTrue(saved[upgrade_alerts.CONTEXT_ID]["timestamp"])
            self.assertNotIn(upgrade_alerts.CONTEXT_ID, self.pending(self.cli(1)[0]))
        (self.project / upgrade_alerts.DECISIONS).write_text(json.dumps({
            upgrade_alerts.CONTEXT_ID: {"decision": "accepted"}}))
        self.cli(2)

    def test_bad_requests_fail_closed_without_writing(self):
        self.assertIn("unknown upgrade id", self.cli(2, "--ack", YIELD, "--ack", "typo")[0]["error"])
        self.assertFalse(self.receipt.exists())
        self.cli(2, project=self.project / "missing")
        self.assertIs(self.cli(2, "--acknowledge", YIELD)[0]["ok"], False)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.alerts = json.loads((ROOT / upgrade_alerts.REGISTRY).read_text(encoding="utf-8"))["alerts"]
        for rel in ["SKILL.md", *(doc for alert in self.alerts for doc in alert["docs"])]:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.root / rel)

    def check(self, alerts: list) -> list[str]:
        (self.root / upgrade_alerts.REGISTRY).write_text(json.dumps({"alerts": alerts}), encoding="utf-8")
        return verify_proof_loop.check_upgrade_alerts(self.root)

    def test_registry_defects_are_caught(self):
        first, second = self.alerts[0], self.alerts[1]
        self.assertEqual(self.check(self.alerts), [])
        for name, bad in {
            "empty": [], "duplicate_id": [first, first], "missing_doc": [{**first, "docs": ["references/gone.md"]}],
            "outside_doc": [{**first, "docs": ["../secret.md"]}], "no_docs": [{**first, "docs": []}],
            "blank_reason": [{**first, "why_high_value": " "}], "bad_date": [{**first, "date": "2026-13-01"}],
            "id_without_date": [{**first, "id": "yield-factory"}], "extra_field": [{**first, "note": "x"}],
            "out_of_order": [first, {**second, "date": "2026-12-21", "id": "2026-12-21-author-voice"}],
        }.items():
            with self.subTest(defect=name):
                self.assertEqual(len(self.check(bad)), 1)
        (self.root / upgrade_alerts.REGISTRY).unlink()
        self.assertEqual(len(verify_proof_loop.check_upgrade_alerts(self.root)), 1)

    def test_skill_top_names_every_way_to_hear_about_updates(self):
        top = (ROOT / "SKILL.md").read_text(encoding="ascii").split("\n## ", 1)[0]
        for needle in ("whats-new", "check-upstream", "check-upgrades --project", "](references/upgrade-alerts.json)",
                       "](references/motivated-humanization.md)"):
            self.assertIn(needle, top)

    def test_humanization_guide_is_reachable_from_every_creative_entry_point(self):
        for rel in ("README.md", "references/attention-os.md", "skills/deep-concept-bootstrap/SKILL.md"):
            self.assertIn("motivated-humanization.md", (ROOT / rel).read_text(encoding="utf-8"), rel)
        for rel in ("references/attention-os.md", "skills/deep-concept-bootstrap/SKILL.md"):
            self.assertIn("Anti-Self-Validation", (ROOT / rel).read_text(encoding="utf-8"), rel)
        start = (ROOT / "START-HERE.md").read_text(encoding="utf-8")
        for command in ("whats-new", "check-upstream", "check-upgrades --project"):
            self.assertIn(f"verify_proof_loop.py {command}", start)

    def test_callout_must_come_before_the_first_section(self):
        self.assertEqual(self.check(self.alerts), [])
        skill = self.root / "SKILL.md"
        top, rest = skill.read_text(encoding="utf-8").split("\n## ", 1)
        kept = [line for line in top.splitlines() if "UPGRADES" not in line and "check-upgrades" not in line]
        moved = [line for line in top.splitlines() if line not in kept]
        skill.write_text("\n".join(kept) + "\n\n## " + rest + "\n" + "\n".join(moved), encoding="utf-8")
        self.assertEqual(len(self.check(self.alerts)), 2)


if __name__ == "__main__":
    unittest.main()
