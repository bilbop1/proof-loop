"""Tests for scripts/visual_slop_gate.py (banning vibe-gen / code-gen graphics)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "visual_slop_gate.py"
VERIFY = REPO_ROOT / "scripts" / "verify_proof_loop.py"


def _run_gate(target: Path, *extra: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(target), *extra],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, json.loads(proc.stdout)


class VisualSlopGateTests(unittest.TestCase):
    def test_clean_video_pipeline_using_real_raster_assets_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "build_video.py"
            p.write_text(
                "import subprocess\n"
                "def render(clip, title_png, out_mp4):\n"
                "    # Composites approved raster title art over real captured footage\n"
                "    subprocess.run(['ffmpeg', '-i', clip, '-i', title_png, '-filter_complex', 'overlay=0:0', out_mp4])\n",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 0)
            self.assertTrue(report["ok"])
            self.assertEqual(report["findings"], [])

    def test_playwright_html_overlay_in_video_pipeline_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "render_overlays.py"
            p.write_text(
                "from playwright.sync_api import sync_playwright\n"
                "import subprocess\n"
                "def bake_hud(out_mp4):\n"
                "    with sync_playwright() as pw:\n"
                "        page = pw.chromium.launch(headless=True).new_page()\n"
                "        page.screenshot(path='hud.png')\n"
                "    subprocess.run(['ffmpeg', '-i', 'raw.mp4', '-i', 'hud.png', '-filter_complex', 'overlay=0:0', out_mp4])\n",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 2)
            self.assertFalse(report["ok"])
            self.assertIn("CODEGEN_VIDEO_OVERLAY_SLOP", report["reason_codes"])

    def test_pillow_and_opencv_boxes_in_video_pipeline_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "stamp_hud.py"
            p.write_text(
                "from PIL import ImageDraw\n"
                "import cv2\n"
                "def draw_overlay(frame, out_mp4):\n"
                "    cv2.rectangle(frame, (10, 10), (300, 120), (0, 255, 0), 2)\n"
                "    return 'ffmpeg -i in.mp4 ' + out_mp4\n",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 2)
            self.assertIn("CODEGEN_BITMAP_OVERLAY_SLOP", report["reason_codes"])

    def test_claude_beige_serif_eyebrow_document_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "portfolio.html"
            p.write_text(
                "<!doctype html><html><style>"
                "body { background: #FAF7F2; font-family: 'Instrument Serif', serif; font-style: italic; }"
                "</style><body><div class='eyebrow'>PORTFOLIO // 2026</div></body></html>",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 2)
            self.assertIn("CLAUDE_DOC_AESTHETIC_SLOP", report["reason_codes"])

    def test_clean_white_editorial_document_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "portfolio.html"
            p.write_text(
                "<!doctype html><html><style>"
                "body { background: #FFFFFF; font-family: 'DM Sans', sans-serif; color: #141414; }"
                "</style><body><h1>Creator Portfolio, December 2026</h1><img src='photo.jpg'></body></html>",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 0)
            self.assertTrue(report["ok"])

    def test_hand_coded_multi_shape_svg_illustration_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "card.html"
            p.write_text(
                "<html><body><svg viewBox='0 0 200 200'>"
                "<rect x='0' y='0' width='200' height='200'/>"
                "<circle cx='50' cy='50' r='20'/><circle cx='120' cy='50' r='20'/>"
                "<path d='M10 10 L90 90'/><path d='M20 80 L150 80'/>"
                "<polygon points='10,10 20,20 30,10'/></svg></body></html>",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 2)
            self.assertIn("RAW_LLM_SVG_ILLUSTRATION", report["reason_codes"])

    def test_small_ui_play_icon_svg_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "card.html"
            p.write_text(
                "<html><body><svg width='8' height='9' viewBox='0 0 8 9'>"
                "<path d='M1 0.8L7.2 4.5L1 8.2V0.8Z' fill='white'/></svg></body></html>",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 0)

    def test_code_generated_synth_audio_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "make_bgm.py"
            p.write_text(
                "import numpy as np\n"
                "from scipy.io import wavfile\n"
                "wave = np.sin(2 * np.pi * 440 * t)\n"
                "wavfile.write('bgm.wav', 44100, wave)\n",
                encoding="utf-8",
            )
            rc, report = _run_gate(p)
            self.assertEqual(rc, 2)
            self.assertIn("CODEGEN_SYNTH_AUDIO_SLOP", report["reason_codes"])

    def test_verify_proof_loop_subcommand_routes_check_visual_slop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.html"
            p.write_text(
                "<html><style>body{background:#FAF7F2;font-family:'Playfair Display';}</style>"
                "<body>PORTFOLIO // 2026</body></html>",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(VERIFY), "check-visual-slop", str(p)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            self.assertIn("CLAUDE_DOC_AESTHETIC_SLOP", report["reason_codes"])


if __name__ == "__main__":
    unittest.main()
