"""Tests for scripts/wakeup_manifest.py."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "wakeup_manifest.py"
sys.path.insert(0, str(ROOT / "scripts"))

import wakeup_manifest  # noqa: E402


def valid_manifest() -> dict:
    return {
        "lane_id": "flagship-video-channel",
        "priority_rank": 1,
        "root_value_profile": {
            "objective": "Ship high-retention videos beating top real rivals cold.",
            "competitor_benchmark": "Top verified channel in niche (<60d)",
            "tradeoff_weights": {
                "quality_floor": 1.0,
                "speed": 0.6,
                "zero_slop": 1.0,
            },
            "external_walls": [
                "real_money_spend",
                "public_post_or_send",
                "account_or_billing_edit",
                "public_network_exposure",
                "major_direction_fork",
            ],
        },
        "wired_pipes": {
            "endpoints": ["http://127.0.0.1:4178/healthz"],
            "storage_rules": "Keep heavy renders on dedicated media volume.",
            "health_probe_cmd": "python scripts/check_health.py",
        },
        "negative_controls_and_kills": {
            "killed_concepts_ref": "KILLED-CONCEPTS.json",
            "rejected_hashes": ["deadbeef" * 8],
            "regression_cmd": "pytest -q",
        },
        "corpus_recall": {
            "fts_query_filter": "lane:flagship",
            "include_voice_transcripts": True,
        },
        "backup_baseline": {
            "backup_dir": "backups/pre-upgrade-baseline",
            "manifest_sha256": "backups/pre-upgrade-baseline/MANIFEST.sha256",
            "rollback_cmd": "git checkout baseline/pre-upgrade",
        },
        "ignition_protocol": {
            "branch_prefix": "remaster/upgrade-",
            "speedrun_cmd": "python scripts/run_speedrun.py",
            "blind_council_min_score": 9.0,
            "verifier_diff_family": True,
        },
    }


class WakeupManifestTests(unittest.TestCase):
    def test_valid_manifest_passes_api_and_cli(self) -> None:
        m = valid_manifest()
        self.assertEqual(wakeup_manifest.validate_manifest(m), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "WAKEUP-MANIFEST.json"
            path.write_text(json.dumps(m), encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPT), "validate", str(path), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["errors"], [])

    def test_rejects_self_certifying_verifier(self) -> None:
        m = valid_manifest()
        m["ignition_protocol"]["verifier_diff_family"] = False
        errors = wakeup_manifest.validate_manifest(m)
        self.assertTrue(any("verifier_diff_family" in e for e in errors))

    def test_rejects_weak_blind_score_floor(self) -> None:
        m = valid_manifest()
        m["ignition_protocol"]["blind_council_min_score"] = 7.0
        errors = wakeup_manifest.validate_manifest(m)
        self.assertTrue(any("blind_council_min_score" in e for e in errors))

    def test_rejects_missing_backup_baseline(self) -> None:
        m = valid_manifest()
        del m["backup_baseline"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "WAKEUP-MANIFEST.json"
            path.write_text(json.dumps(m), encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(SCRIPT), "validate", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 2)
            self.assertIn("backup_baseline", res.stdout)

    def test_rejects_empty_external_walls(self) -> None:
        m = copy.deepcopy(valid_manifest())
        m["root_value_profile"]["external_walls"] = []
        errors = wakeup_manifest.validate_manifest(m)
        self.assertTrue(any("external_walls" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
