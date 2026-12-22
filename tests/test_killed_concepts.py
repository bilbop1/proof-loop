"""Fail-closed tests for universal killed-concepts tombstone and viral-edge gate."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.killed_concepts import (
    REASON_KILLED_RESURFACED,
    REASON_MISSING_VIRAL_EDGE,
    evaluate_candidate,
    load_registry,
)

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def _sample_registry() -> dict:
    return {
        "schema_version": 1,
        "killed_concepts": [
            {
                "id": "deprecated-archival-scans",
                "scope": "local-page",
                "killed_date": "2026-12-21",
                "reason": "Sleepy B&W archival scans are retired permanently.",
                "banned_ids": ["legacy.post-7", "post-7"],
                "banned_patterns": [r"\b1938\b", r"\barchival\s+scan\b", r"\blegacy\s+dance\b"],
                "replacement_mandate": "Modern vivid debate and utility cards with clear share triggers.",
            },
            {
                "id": "global-code-slop",
                "scope": "global",
                "killed_date": "2026-12-21",
                "reason": "Raw flat code-drawn graphics are banned everywhere.",
                "banned_ids": [],
                "banned_patterns": [r"\braw\s+pillow\s+card\b"],
                "replacement_mandate": "Photorealistic or bespoke editorial creative.",
            },
        ],
    }


def _valid_edge() -> dict:
    return {
        "rival_ref": "Top regional food debate post (240 shares in 48h)",
        "why_this_beats_rival": "Opens with a cleaner visual contrast and a sharper two-option local debate hook.",
        "scroll_stop_hook": "Two steaming plates side by side with a 3-word choice caption.",
    }


class KilledConceptsTests(unittest.TestCase):
    def test_blocks_resurfaced_killed_id_even_with_valid_edge(self):
        cand = {
            "id": "legacy.post-7",
            "scope": "local-page",
            "title": "Modern remix",
            "viral_edge_vs_rival": _valid_edge(),
        }
        res = evaluate_candidate(cand, _sample_registry())
        self.assertFalse(res["ok"])
        self.assertEqual(res["exit_code"], 2)
        self.assertIn(REASON_KILLED_RESURFACED, res["reason_codes"])
        self.assertEqual(res["matches"][0]["killed_id"], "deprecated-archival-scans")

    def test_blocks_resurfaced_killed_pattern_in_copy_or_asset(self):
        cand = {
            "id": "fresh-reel-01",
            "scope": "local-page",
            "caption": "Restored 1938 archival scan from the county museum",
            "viral_edge_vs_rival": _valid_edge(),
        }
        res = evaluate_candidate(cand, _sample_registry())
        self.assertFalse(res["ok"])
        self.assertEqual(res["exit_code"], 2)
        self.assertIn(REASON_KILLED_RESURFACED, res["reason_codes"])

    def test_global_kill_applies_to_every_project_scope(self):
        cand = {
            "id": "pod-card-01",
            "scope": "merch-pilot",
            "render_method": "raw pillow card composite",
            "viral_edge_vs_rival": _valid_edge(),
        }
        res = evaluate_candidate(cand, _sample_registry())
        self.assertFalse(res["ok"])
        self.assertIn(REASON_KILLED_RESURFACED, res["reason_codes"])
        self.assertEqual(res["matches"][0]["killed_id"], "global-code-slop")

    def test_blocks_missing_or_generic_viral_edge(self):
        for edge in (None, {}, {"rival_ref": "tbd", "why_this_beats_rival": "good", "scroll_stop_hook": "cool"}):
            with self.subTest(edge=edge):
                cand = {"id": "modern-01", "scope": "local-page", "title": "Vivid seafood debate"}
                if edge is not None:
                    cand["viral_edge_vs_rival"] = edge
                res = evaluate_candidate(cand, _sample_registry())
                self.assertFalse(res["ok"])
                self.assertEqual(res["exit_code"], 2)
                self.assertIn(REASON_MISSING_VIRAL_EDGE, res["reason_codes"])

    def test_passes_clean_modern_viral_edged_candidate(self):
        cand = {
            "id": "modern-debate-01",
            "scope": "local-page",
            "title": "Gas station hot plate showdown",
            "viral_edge_vs_rival": _valid_edge(),
        }
        res = evaluate_candidate(cand, _sample_registry())
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual(res["decision"], "PASS")

    def test_cli_exits_2_on_resurfaced_kill_and_0_on_clean_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            reg_path = Path(tmp) / "KILLED-CONCEPTS.json"
            reg_path.write_text(json.dumps(_sample_registry()), encoding="utf-8")
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text(json.dumps({
                "id": "post-7",
                "scope": "local-page",
                "viral_edge_vs_rival": _valid_edge(),
            }), encoding="utf-8")
            good_path = Path(tmp) / "good.json"
            good_path.write_text(json.dumps({
                "id": "fresh-modern-1",
                "scope": "local-page",
                "title": "Fresh vivid food callout",
                "viral_edge_vs_rival": _valid_edge(),
            }), encoding="utf-8")

            r_val = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "killed_concepts.py"), "validate-registry", "--registry", str(reg_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_val.returncode, 0, r_val.stderr)

            r_bad = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "killed_concepts.py"), "check", "--registry", str(reg_path), "--input", str(bad_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_bad.returncode, 2, r_bad.stdout)
            self.assertIn(REASON_KILLED_RESURFACED, r_bad.stdout)

            r_good = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "killed_concepts.py"), "check", "--registry", str(reg_path), "--input", str(good_path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_good.returncode, 0, r_good.stdout)

    def test_load_registry_rejects_malformed_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"killed_concepts": [{"id": "x"}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_registry(bad)


if __name__ == "__main__":
    unittest.main()
