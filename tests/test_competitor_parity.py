import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts.competitor_parity import check_parity


def evidence(**changes):
    return dict({
        "blueprint_ref": "slate.json",
        "fresh_within_days": 59,
        "rival_age_days": 18,
        "parity_checks": {"causal_setup": True, "pov_and_camera": True,
                          "asset_and_mod_fidelity": True, "runtime_and_pacing": True},
    }, **changes)


class ParityTests(unittest.TestCase):
    def errors(self, **spec):
        errors = {}
        check_parity(spec, errors.setdefault)
        return errors

    def test_legacy_and_required(self):
        self.assertFalse(self.errors())
        self.assertFalse(self.errors(require_parity=False))
        for spec in ({"require_parity": True}, {"require_parity": 0}, {"require_parity": "false"},
                     {"competitor_parity": None}, {"competitor_parity": []}, {"competitor_parity": {}}):
            self.assertIn("COMPETITOR_PARITY_FAILED", self.errors(**spec))

    def test_age_bounds_and_types(self):
        for age in (0, 60):
            self.assertFalse(self.errors(competitor_parity=evidence(fresh_within_days=age, rival_age_days=age),
                                         rival_benchmark={"age_days": age}))
        for bad in (True, False, None, "1", 1.0, -1, 61, 133):
            for key in ("fresh_within_days", "rival_age_days"):
                self.assertIn("EXPIRED_RIVAL_BENCHMARK", self.errors(
                    competitor_parity=evidence(**{key: bad})))
            self.assertIn("EXPIRED_RIVAL_BENCHMARK", self.errors(rival_benchmark={"age_days": bad}))
        self.assertTrue(self.errors(competitor_parity=evidence(rival_age_days=60)))
        self.assertTrue(self.errors(competitor_parity=evidence(), rival_benchmark={"age_days": 19}))

    def test_no_partial_pass_or_prose_carryover(self):
        for ref in (None, 1, "", " ", "a\nb", "x"*301):
            self.assertTrue(self.errors(competitor_parity=evidence(blueprint_ref=ref)))
        self.assertTrue(self.errors(competitor_parity=evidence(notes="old attempt")))
        for key in evidence()["parity_checks"]:
            for bad in (False, 1, "true", None):
                packet = evidence()
                packet["parity_checks"][key] = bad
                self.assertTrue(self.errors(require_parity=False, competitor_parity=packet))
                del packet["parity_checks"][key]
                self.assertTrue(self.errors(competitor_parity=packet))

    def test_dispatch_cli_requires_evidence(self):
        script = Path(__file__).resolve().parents[1] / "scripts/competitor_parity.py"
        for packet, code in (({}, 2), ({"competitor_parity": evidence()}, 0),
                             ({"competitor_parity": evidence(rival_age_days=133)}, 2)):
            result = subprocess.run([sys.executable, str(script)], input=json.dumps(packet),
                                    capture_output=True, text=True, timeout=10,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertIs(json.loads(result.stdout)["allowed"], code == 0)
