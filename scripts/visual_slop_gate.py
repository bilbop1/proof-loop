#!/usr/bin/env python3
"""Fail-closed detector for vibe-gen / code-gen visual and synth-audio slop.

Scans video render pipelines, overlay builders, HTML/PDF templates, or directories
before rendering or shipping, blocking programmatic HUD overlays, raw bitmap
code-drawn graphics, stock LLM beige/serif PDF templates, inline hand-coded SVG
illustrations, and code-generated synthetic background music.

  python scripts/visual_slop_gate.py PATH
  python scripts/verify_proof_loop.py check-visual-slop PATH

Exit codes:
  0 - No banned vibe-gen / code-gen graphics patterns found
  2 - Banned visual slop pattern detected or invalid path
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", "dist", "build"}
SCAN_EXTS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".htm", ".css", ".sh", ".ps1"}

VIDEO_CONTEXT_RE = re.compile(
    r"\b(?:ffmpeg|moviepy|cv2\.VideoWriter|overlay=|libx264|libx265|video_overlay|"
    r"render_overlays|build_video|composite|burn[_-]?in|out_mp4|\.mp4\b|\.mov\b)\b",
    re.IGNORECASE,
)
BROWSER_RENDER_RE = re.compile(
    r"\b(?:playwright|sync_playwright|async_playwright|puppeteer|chromium\.launch|"
    r"headless\s*=\s*True|page\.screenshot|element\.screenshot)\b",
    re.IGNORECASE,
)
HUD_SLOP_CSS_RE = re.compile(
    r"(?:\.hud-card|\.split-pill|\.menu-strip|backdrop-filter\s*:\s*blur|"
    r"rgba\(\s*15\s*,\s*23\s*,\s*42|bg-slate-9[05]0)",
    re.IGNORECASE,
)
CODEGEN_DRAW_RE = re.compile(
    r"(?:ImageDraw\.Draw\s*\(|cv2\.rectangle\s*\(|drawbox\s*=|"
    r"cairosvg\.svg2png|rsvg-convert|matplotlib\.pyplot)",
    re.IGNORECASE,
)
CLAUDE_DOC_BG_RE = re.compile(r"#(?:faf7f2|f5f0e8|f7f3eb|f9f6f0)\b", re.IGNORECASE)
CLAUDE_DOC_SERIF_RE = re.compile(
    r"(?:Instrument\s+Serif|Playfair\s+Display|Cormorant|font-style\s*:\s*italic)",
    re.IGNORECASE,
)
CLAUDE_DOC_EYEBROW_RE = re.compile(
    r"(?:PORTFOLIO|MEDIA\s+KIT|DOSSIER|BRIEF|STUDIO)\s*//\s*\d{2,4}",
    re.IGNORECASE,
)
SVG_BLOCK_RE = re.compile(r"<svg\b[^>]*>(.*?)</svg>", re.IGNORECASE | re.DOTALL)
SVG_SHAPE_RE = re.compile(r"<(?:path|circle|rect|polygon|ellipse|polyline|line)\b", re.IGNORECASE)
SYNTH_AUDIO_RE = re.compile(
    r"(?:np\.sin\s*\(\s*2\s*\*\s*np\.pi|scipy\.io\.wavfile\.write|"
    r"sine_wave|sawtooth|square_wave|midiutil|synthesize_music|generate_bgm)",
    re.IGNORECASE,
)

# Opt-out marker strictly for genuine interactive web apps / tests, never video overlays.
ALLOW_MARKER = "visual-slop-gate: allow-interactive-ui"


def _iter_targets(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if p.suffix.lower() in SCAN_EXTS:
                files.append(p)
    return files


def inspect_text(text: str, rel: str, *, mode: str = "auto") -> list[dict[str, Any]]:
    """Return structured findings for banned code-gen visual patterns."""
    if ALLOW_MARKER in text and mode != "video":
        return []
    findings: list[dict[str, Any]] = []
    is_video = mode == "video" or bool(VIDEO_CONTEXT_RE.search(text))
    is_markup = rel.lower().endswith((".html", ".htm", ".css")) or "<html" in text.lower()

    # 1. Playwright / Chromium HTML-to-PNG overlays stamped onto video
    if is_video and BROWSER_RENDER_RE.search(text):
        m = BROWSER_RENDER_RE.search(text)
        findings.append({
            "code": "CODEGEN_VIDEO_OVERLAY_SLOP",
            "file": rel,
            "match": m.group(0) if m else "browser_render",
            "message": "Headless browser / HTML-to-PNG overlay rendering inside a video pipeline is banned. Use real footage or dedicated studio raster craft.",
        })
    elif is_video and HUD_SLOP_CSS_RE.search(text):
        m = HUD_SLOP_CSS_RE.search(text)
        findings.append({
            "code": "CODEGEN_VIDEO_OVERLAY_SLOP",
            "file": rel,
            "match": m.group(0) if m else "hud_css",
            "message": "Code-generated HUD card CSS inside a video pipeline is banned.",
        })

    # 2. Raw Pillow / OpenCV / drawbox / matplotlib overlays in video pipelines
    if is_video and CODEGEN_DRAW_RE.search(text):
        m = CODEGEN_DRAW_RE.search(text)
        findings.append({
            "code": "CODEGEN_BITMAP_OVERLAY_SLOP",
            "file": rel,
            "match": m.group(0) if m else "codegen_draw",
            "message": "Code-drawn bitmap boxes/charts (PIL.ImageDraw, cv2.rectangle, drawbox, svg2png, matplotlib) are banned in video renders.",
        })

    # 3. Stock LLM/Claude beige-parchment + serif-italic + mono-eyebrow document aesthetic
    if is_markup or mode == "document":
        doc_hits = 0
        matched_parts: list[str] = []
        for label, rx in (
            ("parchment_bg", CLAUDE_DOC_BG_RE),
            ("serif_italic", CLAUDE_DOC_SERIF_RE),
            ("mono_eyebrow", CLAUDE_DOC_EYEBROW_RE),
        ):
            hit = rx.search(text)
            if hit:
                doc_hits += 1
                matched_parts.append(f"{label}:{hit.group(0)}")
        if doc_hits >= 2:
            findings.append({
                "code": "CLAUDE_DOC_AESTHETIC_SLOP",
                "file": rel,
                "match": ", ".join(matched_parts),
                "message": "Stock AI document aesthetic (parchment beige + serif italic + '//' eyebrow) is banned. Use clean modern Figma/InDesign editorial craft.",
            })

    # 4. Inline hand-coded LLM SVG illustrations (>= 6 primitives inside one <svg>)
    for m in SVG_BLOCK_RE.finditer(text):
        body = m.group(1)
        shape_count = len(SVG_SHAPE_RE.findall(body))
        if shape_count >= 6:
            findings.append({
                "code": "RAW_LLM_SVG_ILLUSTRATION",
                "file": rel,
                "match": f"<svg> with {shape_count} shapes",
                "message": "Hand-coded multi-shape inline SVG illustration is banned. Use real photography, dedicated raster art, or a proven icon kit.",
            })
            break

    # 5. Code-generated synthetic background music
    if SYNTH_AUDIO_RE.search(text):
        m = SYNTH_AUDIO_RE.search(text)
        findings.append({
            "code": "CODEGEN_SYNTH_AUDIO_SLOP",
            "file": rel,
            "match": m.group(0) if m else "synth_audio",
            "message": "Code-generated synthetic background music is banned. Use licensed studio audio, real recordings, or native game sound.",
        })

    return findings


def scan_path(target: Path, *, mode: str = "auto") -> dict[str, Any]:
    if not target.exists():
        return {
            "ok": False,
            "reason_codes": ["MISSING_PATH"],
            "scanned_files": 0,
            "findings": [{"code": "MISSING_PATH", "file": str(target), "message": "Target path does not exist."}],
        }
    files = _iter_targets(target)
    all_findings: list[dict[str, Any]] = []
    base = target.parent if target.is_file() else target
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = f.relative_to(base).as_posix() if base in f.parents else f.name
        all_findings.extend(inspect_text(text, rel, mode=mode))
    codes = sorted({item["code"] for item in all_findings})
    return {
        "ok": len(all_findings) == 0,
        "reason_codes": codes,
        "scanned_files": len(files),
        "findings": all_findings,
    }


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("path", type=Path, help="File or directory to check for vibe-gen / code-gen visual slop.")
    parser.add_argument(
        "--mode",
        choices=("auto", "video", "document"),
        default="auto",
        help="Force video or document rules, or auto-detect per file.",
    )


def run(args: argparse.Namespace) -> int:
    report = scan_path(args.path, mode=args.mode)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail-closed detector for vibe-gen / code-gen visual slop.")
    add_arguments(parser)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
