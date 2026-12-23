"""Fail-closed unit tests for the Frontier-Research-First Gate (Anti-Pretraining-Ego Law)."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import frontier_research_gate as gate

REPO_ROOT = Path(__file__).resolve().parent.parent
GATE_SCRIPT = REPO_ROOT / "scripts" / "frontier_research_gate.py"
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify_proof_loop.py"


def _valid_receipt() -> dict:
    return {
        "topic": "Local real-time 3D scene reconstruction on consumer GPU",
        "as_of": "2026-12-23",
        "decision_type": "stack_selection",
        "recency_window_days": 90,
        "decision": "Select SceneMesh-v2 for local reconstruction; keep NeuralRoom as research reference only.",
        "sources": [
            {
                "channel": "paper",
                "title": "SceneMesh-v2: Metric Indoor Reconstruction from Sparse Views",
                "url": "https://arxiv.org/abs/2611.01234",
                "published_date": "2026-11-18",
            },
            {
                "channel": "social_demo",
                "title": "Builder benchmark thread running SceneMesh-v2 on 16 GB VRAM",
                "url": "https://x.com/builder_handle/status/2000123456789",
                "published_date": "2026-12-10",
            },
            {
                "channel": "repo_package",
                "title": "scenemesh/scenemesh-v2 v2.1.0 release",
                "url": "https://github.com/scenemesh/scenemesh-v2",
                "published_date": "2026-12-14",
            },
        ],
        "candidates": [
            {
                "name": "SceneMesh-v2",
                "status": "verified_runnable",
                "url": "https://github.com/scenemesh/scenemesh-v2",
                "published_date": "2026-12-14",
                "hardware_vram": "12 GB VRAM (CUDA 12.x)",
                "license": "Apache-2.0",
                "smoke_check": "pip install -e . succeeded; sample_room.png exported mesh.glb in 11s, exit 0",
            },
            {
                "name": "NeuralRoom-Pro",
                "status": "paper_only",
                "url": "https://arxiv.org/abs/2612.04567",
                "published_date": "2026-12-02",
                "limitation": "Code and weights not publicly released yet",
            },
            {
                "name": "CloudRoom-Studio",
                "status": "closed_demo",
                "url": "https://cloudroom.example.org/demo",
                "published_date": "2026-12-05",
                "limitation": "Waitlist web demo only; no local weights or public API",
            },
        ],
    }


def _run_cli(script: Path, *argv: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(script), *argv],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class FrontierResearchGateTests(unittest.TestCase):
    def test_valid_json_receipt_passes_both_cli_entry_points(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipt.json"
            path.write_text(json.dumps(_valid_receipt(), indent=2), encoding="utf-8")

            proc_direct = _run_cli(GATE_SCRIPT, "check", str(path))
            self.assertEqual(proc_direct.returncode, 0, proc_direct.stdout + proc_direct.stderr)
            report = json.loads(proc_direct.stdout)
            self.assertTrue(report["allowed"])
            self.assertEqual(report["decision"], "PASS")
            self.assertEqual(report["summary"]["fresh_30d_count"], 2)
            self.assertEqual(report["summary"]["fresh_window_count"], 3)
            self.assertEqual(report["summary"]["candidate_status_counts"], {
                "verified_runnable": 1,
                "paper_only": 1,
                "closed_demo": 1,
            })

            proc_verify = _run_cli(VERIFY_SCRIPT, "check-frontier-research", "--input", str(path))
            self.assertEqual(proc_verify.returncode, 0, proc_verify.stdout + proc_verify.stderr)
            self.assertEqual(json.loads(proc_verify.stdout)["decision"], "PASS")

    def test_valid_markdown_fenced_and_table_receipts_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fenced = Path(tmp) / "fenced.md"
            fenced.write_text(
                "# Research Receipt\n\n```json\n" + json.dumps(_valid_receipt(), indent=2) + "\n```\n",
                encoding="utf-8",
            )
            proc_fenced = _run_cli(GATE_SCRIPT, "check", str(fenced))
            self.assertEqual(proc_fenced.returncode, 0, proc_fenced.stdout + proc_fenced.stderr)

            table_md = Path(tmp) / "table.md"
            table_md.write_text(
                "\n".join([
                    "# Research Receipt",
                    "- topic: Local sparse-view mesh reconstruction",
                    "- as_of: 2026-12-23",
                    "- decision_type: architecture",
                    "- decision: Adopt SceneMesh-v2 for local reconstruction.",
                    "",
                    "## Sources",
                    "| channel | date | url | title |",
                    "| --- | --- | --- | --- |",
                    "| paper | 2026-11-18 | https://arxiv.org/abs/2611.01234 | SceneMesh-v2 paper |",
                    "| social_demo | 2026-12-10 | https://x.com/builder/status/123456 | 16GB GPU thread |",
                    "| repo_package | 2026-12-14 | https://github.com/scenemesh/scenemesh-v2 | v2.1 release |",
                    "",
                    "## Candidates",
                    "| name | status | date | url | hardware_vram | license | smoke_check | limitation |",
                    "| --- | --- | --- | --- | --- | --- | --- | --- |",
                    "| SceneMesh-v2 | verified_runnable | 2026-12-14 | https://github.com/scenemesh/scenemesh-v2 | 12 GB VRAM | Apache-2.0 | installed and exported sample glb, exit 0 | |",
                    "| NeuralRoom | paper_only | 2026-12-02 | https://arxiv.org/abs/2612.04567 | | | | weights not released |",
                ]) + "\n",
                encoding="utf-8",
            )
            proc_table = _run_cli(GATE_SCRIPT, "check", str(table_md))
            self.assertEqual(proc_table.returncode, 0, proc_table.stdout + proc_table.stderr)
            self.assertTrue(json.loads(proc_table.stdout)["allowed"])

    def test_missing_channel_or_duplicate_url_blocks(self) -> None:
        for removed in ("paper", "social_demo", "repo_package"):
            with self.subTest(missing_channel=removed):
                rec = _valid_receipt()
                rec["sources"] = [s for s in rec["sources"] if s["channel"] != removed]
                report = gate.check_receipt(rec)
                self.assertFalse(report["allowed"])
                self.assertIn(f"MISSING_CHANNEL:{removed}", report["errors"])

        dup = _valid_receipt()
        dup["sources"][1]["url"] = dup["sources"][0]["url"] + "/"
        report = gate.check_receipt(dup)
        self.assertFalse(report["allowed"])
        self.assertIn("DUPLICATE_SOURCE_URL:sources[1]", report["errors"])

        bare = _valid_receipt()
        bare["sources"][2]["url"] = "https://github.com/"
        report = gate.check_receipt(bare)
        self.assertFalse(report["allowed"])
        self.assertIn("INVALID_SOURCE_URL:sources[2]", report["errors"])

    def test_recency_window_enforced_and_niche_zero_release_evidence_works(self) -> None:
        stale = _valid_receipt()
        for src in stale["sources"]:
            src["published_date"] = "2026-06-01"
        report = gate.check_receipt(stale)
        self.assertFalse(report["allowed"])
        self.assertIn("STALE_SOURCES:no_source_within_90_days", report["errors"])

        # Adding dated tri-channel zero-result search evidence within 7 days allows niche domains cleanly.
        stale["no_recent_release_evidence"] = [
            {
                "channel": "paper",
                "checked_date": "2026-12-22",
                "query": "arXiv indoor layout mesh 2026-10..2026-12",
                "result_summary": "0 papers with new runnable benchmarks in window",
            },
            {
                "channel": "social_demo",
                "checked_date": "2026-12-22",
                "query": "X builder demos indoor mesh 90d",
                "result_summary": "Only legacy 2025 demos surfaced",
            },
            {
                "channel": "repo_package",
                "checked_date": "2026-12-23",
                "query": "GitHub pushed:>2026-09-25 indoor-mesh",
                "result_summary": "No active release tags found in past 90 days",
            },
        ]
        self.assertTrue(gate.check_receipt(stale)["allowed"])

        # Strict 30-day CLI override rejects a receipt whose freshest source is 45 days old.
        aging = _valid_receipt()
        for src in aging["sources"]:
            src["published_date"] = "2026-11-08"
        self.assertTrue(gate.check_receipt(aging)["allowed"])
        self.assertFalse(gate.check_receipt(aging, max_age_days=30)["allowed"])

        # Future dates and oversized windows (>90d) are refused.
        future = _valid_receipt()
        future["sources"][0]["published_date"] = "2027-01-05"
        self.assertIn("FUTURE_SOURCE_DATE:sources[0]:2027-01-05", gate.check_receipt(future)["errors"])

        over_window = _valid_receipt()
        over_window["recency_window_days"] = 180
        self.assertFalse(gate.check_receipt(over_window)["allowed"])

    def test_runnable_vs_vaporware_fields_and_stack_selection_requirement(self) -> None:
        for field in ("hardware_vram", "license", "smoke_check"):
            with self.subTest(missing_runnable_field=field):
                rec = _valid_receipt()
                rec["candidates"][0][field] = "TBD"
                report = gate.check_receipt(rec)
                self.assertFalse(report["allowed"])
                self.assertIn(f"MISSING_RUNNABLE_FIELD:candidates[0].{field}", report["errors"])

        no_limit = _valid_receipt()
        no_limit["candidates"][1]["limitation"] = ""
        self.assertIn("MISSING_VAPORWARE_LIMITATION:candidates[1].limitation", gate.check_receipt(no_limit)["errors"])

        # Picking a stack with only paper_only / closed_demo candidates fails closed.
        vapor_only = _valid_receipt()
        vapor_only["candidates"] = [c for c in vapor_only["candidates"] if c["status"] != "verified_runnable"]
        report = gate.check_receipt(vapor_only)
        self.assertFalse(report["allowed"])
        self.assertIn("NO_VERIFIED_RUNNABLE_CANDIDATE", report["errors"])

    def test_capability_rejection_blocks_pretraining_ego_and_unjustified_dismissal(self) -> None:
        # 1. Valid rejection when all swept candidates are paper_only / closed_demo + concrete evidence.
        valid_rej = _valid_receipt()
        valid_rej["decision_type"] = "capability_rejection"
        valid_rej["decision"] = "Defer real-time photorealistic lighting relighter; no runnable weights exist yet."
        valid_rej["rejection_evidence"] = (
            "Tri-source 90d sweep found only NeuralRoom-Pro (paper_only, weights withheld) and "
            "CloudRoom-Studio (closed_demo, waitlist only)."
        )
        valid_rej["candidates"] = [c for c in valid_rej["candidates"] if c["status"] != "verified_runnable"]
        self.assertTrue(gate.check_receipt(valid_rej)["allowed"])

        # 2. Pretraining memory appeals are always blocked.
        for phrase in (
            "Based on my pretraining, real-time relighting does not exist locally.",
            "Past my knowledge cutoff, this probably doesn't exist yet.",
            "From memory alone, consumer GPUs cannot run this.",
        ):
            with self.subTest(pretraining_phrase=phrase):
                bad_ego = copy.deepcopy(valid_rej)
                bad_ego["decision"] = phrase
                report = gate.check_receipt(bad_ego)
                self.assertFalse(report["allowed"])
                self.assertIn("PRETRAINING_MEMORY_APPEAL:decision", report["errors"])

        # 3. Rejecting while a verified_runnable candidate exists without a measured disqualifier fails closed.
        has_runnable = _valid_receipt()
        has_runnable["decision_type"] = "capability_rejection"
        has_runnable["decision"] = "Claim capability is not runnable on our target machine."
        has_runnable["rejection_evidence"] = "Checked sources and decided to skip."
        report = gate.check_receipt(has_runnable)
        self.assertFalse(report["allowed"])
        self.assertIn("UNJUSTIFIED_REJECTION_WITH_RUNNABLE_CANDIDATE:SceneMesh-v2", report["errors"])

        # Adding a concrete runnable_disqualifier makes the rejection pass.
        has_runnable["candidates"][0]["runnable_disqualifier"] = (
            "Requires 12 GB VRAM; target laptop only has 6 GB VRAM and OOMs on smoke input."
        )
        self.assertTrue(gate.check_receipt(has_runnable)["allowed"])

    def test_malformed_inputs_and_stdin_fail_closed(self) -> None:
        for bad in ("", "{", '{"a": 1, "a": 2}', '{"x": NaN}', "[]"):
            with self.subTest(raw=bad):
                proc = _run_cli(GATE_SCRIPT, "check", "-", stdin_text=bad)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(json.loads(proc.stdout)["allowed"])

        ok_stdin = _run_cli(GATE_SCRIPT, "check", "-", stdin_text=json.dumps(_valid_receipt()))
        self.assertEqual(ok_stdin.returncode, 0, ok_stdin.stdout + ok_stdin.stderr)

    def test_verify_proof_loop_guards_frontier_research_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "copy"
            shutil.copytree(REPO_ROOT, root, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))

            # Removing the SKILL.md route fails verify_proof_loop.py.
            skill = root / "SKILL.md"
            original = skill.read_text(encoding="utf-8")
            skill.write_text(original.replace("](references/frontier-research-first.md)", "](references/zoom-out.md)"),
                             encoding="utf-8", newline="\n")
            proc = _run_cli(VERIFY_SCRIPT, "--root", str(root))
            self.assertEqual(proc.returncode, 1)
            self.assertIn("MISSING_FRONTIER_RESEARCH_RULE:SKILL.md:route", proc.stdout)
            skill.write_text(original, encoding="utf-8", newline="\n")

            # Removing the reference doc fails verify_proof_loop.py.
            (root / "references" / "frontier-research-first.md").unlink()
            proc_missing = _run_cli(VERIFY_SCRIPT, "--root", str(root))
            self.assertEqual(proc_missing.returncode, 1)
            self.assertIn("MISSING_FRONTIER_RESEARCH_RULE:references/frontier-research-first.md:file", proc_missing.stdout)


if __name__ == "__main__":
    unittest.main()
