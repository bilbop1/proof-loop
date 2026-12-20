"""Exercise the shipped dispute command and its evidence requirements."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECK = runpy.run_path(str(SCRIPTS / "fault_dispute.py"))["check_dispute"]
COMMAND = [sys.executable, "-B", str(SCRIPTS / "verify_proof_loop.py"), "check-dispute", "--input", "-"]


def case():
    common = dict(blind=True, prompt="Export the full table.", bucket="worker_execution_miss")
    return dict(
        coordinator_id="lead", worker_id="builder", needs_referee=False,
        coordinator=dict(common, finding="The brief explicitly required every row.", evidence="sent.log:9"),
        worker=dict(common, finding="I exported only the visible page.", evidence="run.log:23"),
        bucket=common["bucket"], fix_type="test", fix_target="test_export.py::test_all_pages",
    )


def disputed():
    packet = case()
    packet["worker"]["bucket"] = "coordinator_brief_gap"
    packet.update(referee_id="reviewer", referee_cold=True, referee_evidence="git:a1b2c3d",
                  referee_bucket="harness_or_gate_bug", bucket="harness_or_gate_bug", needs_referee=True)
    return packet


class FaultDisputeTests(unittest.TestCase):
    def run_case(self, packet, allowed=False):
        raw = packet if isinstance(packet, str) else json.dumps(packet)
        result = subprocess.run(COMMAND, input=raw, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if allowed else 2, result.stderr + result.stdout)
        self.assertNotIn("Export the full table", result.stdout + result.stderr)
        reply = json.loads(result.stdout)
        self.assertIs(reply["allowed"], allowed)
        self.assertEqual(reply["decision"], "PASS" if allowed else "HOLD_DISPUTE")
        self.assertEqual(bool(reply["errors"]), not allowed)

    def test_consensus_and_independent_ruling(self):
        self.run_case(case(), True)
        self.run_case(disputed(), True)
        for kind in ("test", "gate", "skill", "code"):
            self.assertEqual(CHECK(dict(case(), fix_type=kind)), [])

    def test_dual_apology_even_with_citations_and_referee(self):
        packet = disputed()
        packet["coordinator"]["finding"] = "100% my fault, so sorry!"
        packet["worker"]["finding"] = "I take full responsibility. My bad."
        self.run_case(packet)
        self.assertEqual(CHECK(packet), ["coordinator.finding", "worker.finding"])

    def test_uncited_dual_self_blame_cannot_claim_consensus(self):
        packet = case()
        for role in ("coordinator", "worker"):
            packet[role].update(finding="I take 100% of the blame. You are right!", evidence="")
        self.run_case(packet)
        for role in ("coordinator", "worker"):
            self.assertIn(role + ".finding", CHECK(packet))
            self.assertIn(role + ".evidence", CHECK(packet))

    def test_missing_worker(self):
        packet = case()
        del packet["worker"]
        self.run_case(packet)

    def test_referee_cannot_be_either_participant(self):
        for identity in ("lead", " Builder ", "le\u200bad", "", None):
            self.run_case(dict(disputed(), referee_id=identity))
        self.assertTrue(CHECK(dict(case(), coordinator_id=" BUILDER ")))

    def test_each_blind_account_requires_prompt_finding_and_citation(self):
        for role in ("coordinator", "worker"):
            for field, value in (("prompt", " "), ("finding", "Sorry!"), ("blind", 1),
                                 ("blind", "true"), ("evidence", "my fault"), ("evidence", ""),
                                 ("bucket", [])):
                packet = case()
                packet[role][field] = value
                self.assertIn(role + "." + field, CHECK(packet))

    def test_disagreement_cannot_be_overridden(self):
        for field, value in (("prompt", "Export one page."), ("bucket", "harness_or_gate_bug")):
            packet = case()
            packet["worker"][field] = value
            self.assertIn("referee_id", CHECK(packet))
        self.assertTrue(CHECK(dict(case(), needs_referee=True)))  # earlier collapse
        self.assertTrue(CHECK(dict(case(), needs_referee="false")))
        self.assertTrue(CHECK(dict(case(), bucket="coordinator_brief_gap")))
        for key in ("referee_id", "referee_cold", "referee_evidence", "referee_bucket"):
            packet = disputed()
            del packet[key]
            self.assertIn(key, CHECK(packet))
        self.assertTrue(CHECK(dict(disputed(), referee_cold="true")))

    def test_invalid_verdict_and_missing_fix(self):
        for field, bad in (("bucket", "shared"), ("fix_type", "apology"), ("fix_type", []),
                           ("fix_target", " "), ("fix_target", "Sorry!"), ("fix_target", 1)):
            self.assertIn(field, CHECK(dict(case(), **{field: bad})))

    def test_bad_json_holds(self):
        for raw in ("", "[]", '{"worker":null,' + json.dumps(case())[1:],
                    '{"other":NaN,' + json.dumps(case())[1:]):
            self.run_case(raw)
