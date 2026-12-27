#!/usr/bin/env python3
"""Measure an exported mix instead of trusting that "the file has an audio track".

  python scripts/audio_gate.py MIX.wav
  python scripts/audio_gate.py MIX.wav --plan PLAN.json
  python scripts/verify_proof_loop.py check-audio MIX.wav --plan PLAN.json

With no plan the whole file must be audible, with no dropout and no dead channel.
A plan names the windows that matter, in seconds:

  {"windows": [{"start": 0, "end": 4.5, "expect": "audible"},
               {"start": 4.5, "end": 6, "expect": "silent"}]}

- `audible` fails as MUTED when the window is quieter than -45 dBFS, and as
  SILENT_GAP when it holds a dropout of half a second or more.
- `silent` fails as BLEED when anything in the window peaks above -60 dBFS. Use it
  where a source clip, a previous scene or a music bed must be fully cut.
- DEAD_CHANNEL is one channel silent while another carries sound.

Reads uncompressed PCM WAV with the standard library only. Anything else reports
NOT_CHECKED and exits 2, because an unmeasured mix is never a pass. Convert first.
Levels cannot tell you the mix is good. They only catch sound that is missing or
present where it must not be.

Prints one JSON report. Exit codes: 0 every window measured as expected, 2 otherwise.
"""
from __future__ import annotations

import argparse
import array
import json
import math
from pathlib import Path
import sys
from typing import Any
import wave

AUDIBLE_DBFS = -45.0
SILENT_DBFS = -60.0
GAP_SECONDS = 0.5
BLOCK_SECONDS = 0.05
TYPECODES = {1: "b", 2: "h", 4: "i"}


class NotChecked(ValueError):
    """The file could not be measured, so the gate stays closed."""


def _dbfs(value: float, full_scale: int) -> float:
    return -120.0 if value <= 0 else max(-120.0, 20 * math.log10(value / full_scale))


def read_blocks(path: Path) -> tuple[list[list[tuple[float, float]]], float]:
    """Return per-channel lists of (rms_dbfs, peak_dbfs) per 50 ms block, and the duration."""
    try:
        with wave.open(str(path), "rb") as handle:
            channels, width, rate = handle.getnchannels(), handle.getsampwidth(), handle.getframerate()
            if handle.getcomptype() != "NONE" or width not in (1, 2, 3, 4) or not channels or not rate:
                raise NotChecked("only uncompressed PCM WAV is measured")
            frames = handle.getnframes()
            raw = handle.readframes(frames)
    except (OSError, EOFError, wave.Error) as exc:
        raise NotChecked(f"not a readable PCM WAV: {exc}") from None
    if width == 3:
        # Widen 24-bit samples to 32-bit so one code path measures every depth.
        padded = bytearray(len(raw) // 3 * 4)
        padded[1::4], padded[2::4], padded[3::4] = raw[0::3], raw[1::3], raw[2::3]
        raw, width = bytes(padded), 4
    samples = array.array(TYPECODES[width])
    samples.frombytes(raw[: len(raw) - len(raw) % width])
    if sys.byteorder == "big":
        samples.byteswap()
    if width == 1:
        samples = array.array("h", (value - 128 for value in array.array("B", raw)))
        full_scale = 128
    else:
        full_scale = 1 << (8 * width - 1)
    total = len(samples) // channels
    if not total:
        raise NotChecked("the file holds no audio frames")
    block = max(1, int(rate * BLOCK_SECONDS))
    levels: list[list[tuple[float, float]]] = []
    for channel in range(channels):
        lane = samples[channel::channels]
        rows = []
        for start in range(0, total, block):
            chunk = lane[start:start + block]
            peak = max(max(chunk), -min(chunk))
            rms = math.sqrt(sum(value * value for value in chunk) / len(chunk))
            rows.append((_dbfs(rms, full_scale), _dbfs(peak, full_scale)))
        levels.append(rows)
    return levels, total / rate


def _windows(plan: Any, duration: float) -> list[dict[str, Any]]:
    if plan is None:
        return [{"start": 0.0, "end": duration, "expect": "audible"}]
    rows = plan.get("windows") if isinstance(plan, dict) else None
    if not isinstance(rows, list) or not rows:
        raise NotChecked("the plan needs a non-empty windows list")
    for row in rows:
        ok = (isinstance(row, dict) and row.keys() == {"start", "end", "expect"}
              and row["expect"] in ("audible", "silent")
              and all(type(row[k]) in (int, float) for k in ("start", "end"))
              and 0 <= row["start"] < row["end"])
        if not ok:
            raise NotChecked("each window needs start < end in seconds and expect audible or silent")
        if row["end"] > duration + BLOCK_SECONDS:
            # A window past the end of the file measures nothing and would pass as silent.
            raise NotChecked(f"window ends at {row['end']}s but the file is {duration:.2f}s long")
    return rows


def check_audio(path: Path, plan: Any = None) -> dict[str, Any]:
    report: dict[str, Any] = {"ok": False, "status": "NOT_CHECKED", "failures": [], "windows": []}
    try:
        levels, duration = read_blocks(path)
        windows = _windows(plan, duration)
    except NotChecked as exc:
        report["failures"].append({"code": "NOT_CHECKED", "detail": str(exc)})
        return report
    report.update(status="CHECKED", duration_seconds=round(duration, 3), channels=len(levels))
    failures = report["failures"]
    blocks = len(levels[0])
    # Loudest channel per block. One live channel still counts as sound in the window.
    mix = [max(lane[i] for lane in levels) for i in range(blocks)]

    for window in windows:
        first = min(blocks - 1, int(window["start"] / BLOCK_SECONDS))
        last = max(first + 1, min(blocks, math.ceil(window["end"] / BLOCK_SECONDS)))
        span = mix[first:last]
        power = sum(10 ** (rms / 10) for rms, _ in span) / len(span)
        rms = max(-120.0, 10 * math.log10(power)) if power > 0 else -120.0
        peak = max(p for _, p in span)
        row = {**window, "rms_dbfs": round(rms, 1), "peak_dbfs": round(peak, 1)}
        report["windows"].append(row)
        where = {"start": window["start"], "end": window["end"]}
        if window["expect"] == "silent":
            if peak > SILENT_DBFS:
                failures.append({"code": "BLEED", **where, "peak_dbfs": round(peak, 1)})
            continue
        if rms < AUDIBLE_DBFS:
            failures.append({"code": "MUTED", **where, "rms_dbfs": round(rms, 1)})
            continue
        run = longest = 0
        for _, block_peak in span:
            run = run + 1 if block_peak <= SILENT_DBFS else 0
            longest = max(longest, run)
        if longest * BLOCK_SECONDS >= GAP_SECONDS:
            failures.append({"code": "SILENT_GAP", **where, "gap_seconds": round(longest * BLOCK_SECONDS, 2)})
        for index, lane in enumerate(levels):
            lane_peak = max(p for _, p in lane[first:last])
            if len(levels) > 1 and lane_peak <= SILENT_DBFS:
                failures.append({"code": "DEAD_CHANNEL", **where, "channel": index})
    report["ok"] = not failures
    return report


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("file", type=Path, help="Exported mix as uncompressed PCM WAV")
    parser.add_argument("--plan", type=Path, help="JSON file with the windows to measure")


def run(args: argparse.Namespace) -> int:
    plan = None
    if args.plan is not None:
        try:
            plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, RecursionError):
            plan = {}  # An unreadable plan fails as NOT_CHECKED below. It never falls back to no plan.
    report = check_audio(args.file, plan)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_arguments(parser)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
