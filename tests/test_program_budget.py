"""Exercise the installed entry point as well as exact boundary arithmetic."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECK = runpy.run_path(str(SCRIPTS / "program_budget.py"))["evaluate_program_budget"]
CLI = SCRIPTS / "verify_proof_loop.py"


def plan(value=10, n=3, done=1, target=30):
    return dict(target_min_total=target, planned_total_units=n,
                completed_units=[dict(id=f"u{i}", value=value) for i in range(done)],
                planned_units=[dict(id=f"u{i}") for i in range(done, n)],
                banned_items=[], required_slots=[])


class ProgramBudgetTests(unittest.TestCase):
    def cli(self, spec, status, code=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "budget.json"
            path.write_text(spec if isinstance(spec, str) else json.dumps(spec), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(CLI), "check-program-budget", "--input", str(path)],
                                    text=True, capture_output=True, timeout=15,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["allowed"], status == 0)
        if code:
            self.assertIn(code, data["reason_codes"])
        return data

    def test_shortfall_from_first_sample_and_six_samples(self):
        for k in (1, 6):
            result = self.cli(plan(7.41, 28, k, 485), 2, "BUDGET_PROJECTED_SHORTFALL")
            self.assertEqual(result["projected_total"], 207.48)
            self.assertEqual(result["shortfall"], 277.52)
            self.assertAlmostEqual(result["required_avg_remaining"], (485 - k * 7.41) / (28 - k))

    def test_longer_format_still_needs_more_slots(self):
        spec = dict(plan(13.3, 28, 1, 485), fixed_total=2.6, unit_label="s")
        result = self.cli(spec, 2, "BUDGET_PROJECTED_SHORTFALL")
        self.assertEqual(result["banked_total"], 13.3)
        self.assertEqual(result["projected_total"], 375)
        self.assertEqual(result["shortfall"], 110)
        self.assertEqual(result["units_needed_for_target"], 37)
        self.assertIn("13.3 s / 485.0 s", result["progress_line"])
        self.assertIn("37 needed", result["progress_line"])
        self.assertEqual(CHECK(dict(spec, target_min_total=512))["units_needed_for_target"], 39)
        self.cli(dict(plan(13.3, 37, 1, 485), fixed_total=2.6), 0)

    def test_exact_boundary_and_exhausted_plan(self):
        self.assertTrue(CHECK(plan(0.1, 3, 1, 0.3))["allowed"])
        result = CHECK(plan(0.1, 3, 3, 0.31))
        self.assertFalse(result["allowed"])
        self.assertEqual(result["shortfall"], 0.01)
        self.assertEqual(result["units_needed_for_target"], 4)
        self.assertIsNone(result["required_avg_remaining"])

    def test_growth_requires_measured_qa_of_matching_format(self):
        spec = plan(5, 3, 2, 30)
        sample = spec["completed_units"][1]
        sample.update(value=15, format="long", qa_passed=True)
        row = spec["planned_units"][0]
        row.update(value=12, format="long")
        self.assertTrue(CHECK(spec)["allowed"])
        row["value"] = 12.001
        self.cli(spec, 2, "UNPROVEN_FORMAT")
        row.update(proven_format_sample_id="u1", value=15)
        self.cli(spec, 0)
        for change in (dict(value=15.01), dict(format="short"), dict(proven_format_sample_id="u2"),
                       dict(proven_format_sample_id="missing"), dict(proven_format_sample_id="u0")):
            bad = dict(spec, planned_units=[dict(row, **change)])
            self.assertIn("UNPROVEN_FORMAT", CHECK(bad)["reason_codes"])
        del sample["qa_passed"]
        self.assertIn("UNPROVEN_FORMAT", CHECK(spec)["reason_codes"])
        for bad in (False, "true", 1):
            sample["qa_passed"] = bad
            self.assertFalse(CHECK(spec)["allowed"])

    def test_all_exclusion_sources_and_no_partial_matches(self):
        spec = dict(plan(), banned_items=["North / Ridge", "old"])
        spec["completed_units"][0].update(asset_ids=["archive/OLD"])
        spec["planned_units"][0].update(id="u16", location="north", corridor="RIDGE")
        spec["planned_units"][1].update(location=r" NORTH \ ./new/../Ridge// ")
        result = self.cli(spec, 2, "EXCLUDED_ITEM_REUSE")
        self.assertEqual([(f["unit_id"], f["banned_item"]) for f in result["failures"]],
                         [("u0", "old"), ("u16", "North / Ridge"), ("u2", "North / Ridge")])
        self.assertTrue(CHECK(dict(spec, banned_items=["north/ridgeway", "older"]))["allowed"])
        spec["planned_units"][0] = dict(id="x")
        self.assertIn("MISSING_ITEM_IDENTITY", CHECK(spec)["reason_codes"])

    def test_group_alias_and_declared_expectation_cannot_disagree(self):
        spec = dict(plan(), group_aliases={"italy": "Italy", "wc": "west_coast_usa"})
        row = spec["planned_units"][0]
        row.update(id="s02_italy", location="west_coast_usa/road")
        self.cli(spec, 2, "GROUP_IDENTITY_MISMATCH")
        row["group"] = "Italy"
        self.assertIn("GROUP_IDENTITY_MISMATCH", CHECK(spec)["reason_codes"])
        row.update(location="Italy/road", expected_group="wc")
        self.assertIn("GROUP_IDENTITY_MISMATCH", CHECK(spec)["reason_codes"])
        row.update(id="s02_wc", group="west_coast_usa", location="WC/road")
        self.assertTrue(CHECK(spec)["allowed"])
        spec["completed_units"][0].update(expected_group="north")
        self.assertIn("GROUP_IDENTITY_MISMATCH", CHECK(spec)["reason_codes"])

    def test_anchor_and_diversity_across_whole_plan(self):
        spec = dict(plan(), required_slots=["u0", "hero", "finale"], min_distinct_groups=2)
        spec["completed_units"][0].update(location="north/one", tags=["Hero"])
        spec["planned_units"][0].update(location="NORTH/two")
        result = CHECK(spec)
        self.assertEqual(result["reason_codes"], ["MISSING_REQUIRED_SLOT", "COVERAGE_SHORTFALL"])
        spec["planned_units"][1].update(group="south", slot="finale")
        self.assertTrue(CHECK(spec)["allowed"])

    def test_invalid_schema_never_passes(self):
        for field in plan():
            spec = plan()
            del spec[field]
            self.assertFalse(CHECK(spec)["allowed"], field)
        for value in (None, False, True, 0, -1, [], "10", float("nan"), float("inf"), -float("inf")):
            for key in ("target_min_total", "planned_total_units", "min_distinct_groups"):
                self.assertFalse(CHECK(dict(plan(), **{key: value}))["allowed"])
            for key in ("completed_units", "planned_units"):
                spec = plan()
                spec[key][0]["value"] = value
                self.assertFalse(CHECK(spec)["allowed"])
        for bad in (dict(planned_total_units=3.0), dict(planned_total_units=4), dict(banned_items="one"),
                    dict(required_slots=[" "]), dict(group_aliases=[]), dict(typo=5), dict(completed_units=[])):
            self.assertFalse(CHECK(dict(plan(), **bad))["allowed"])
        for change in (dict(id=" U0 "), dict(id=""), dict(location=1), dict(corridor=".."),
                       dict(asset_ids="a"), dict(tags=[False]), dict(assets_ids=["a"])):
            spec = plan()
            spec["planned_units"][0].update(change)
            self.assertFalse(CHECK(spec)["allowed"])

    def test_invalid_json_and_ambiguous_fields(self):
        raw = json.dumps(plan())
        for bad in ("{", raw.replace("30", "NaN"), raw.replace("30", "1e999"),
                    raw.replace("30", "Infinity"), '{"target_min_total": 1,' + raw[1:]):
            self.cli(bad, 2, "INVALID_PROGRAM_BUDGET")
