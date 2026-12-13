#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_latency.py — Voice pipeline latency & playback test harness
================================================================
Person 3 — Speech Processing Engineer

Runs the ASR and TTS modules repeatedly, records wall-clock timings, verifies
playback, and writes machine-readable results to CSV/JSON. The output format
matches the voice test record (voice_test_records.md) and the definitions in
§5.4 of the midterm report.

Usage:
    python3 test_latency.py --runs 10 --asr --tts
    python3 test_latency.py --runs 10 --asr --duration 5
    python3 test_latency.py --runs 10 --tts --text-file prompts.txt
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

# Allow running from the repository root without installing the modules.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "asr"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tts"))

import asr as asr_mod   # noqa: E402
import tts as tts_mod   # noqa: E402

DEFAULT_PROMPTS = [
    "Hello, please introduce yourself.",
    "What is the weather like today?",
    "Tell me a short story.",
    "How are you feeling now?",
    "Goodbye, see you next time.",
]


def summarise(values: list[float]) -> dict:
    """Return min / mean / max / stddev for a list of measurements."""
    if not values:
        return {}
    return {
        "min_ms": round(min(values), 2),
        "mean_ms": round(statistics.mean(values), 2),
        "max_ms": round(max(values), 2),
        "stdev_ms": round(statistics.pstdev(values), 2) if len(values) > 1 else 0.0,
    }


def run_asr_tests(runs: int, duration: float, model: str, out_dir: Path) -> list[dict]:
    """Run N recognition passes and return per-run timing rows."""
    rows: list[dict] = []
    print(f"\n=== ASR recognition test ({runs} runs, {duration:g}s each) ===")
    for i in range(1, runs + 1):
        print(f"  run {i}/{runs} ... recording", end="", flush=True)
        result = asr_mod.recognize(duration=duration, model_path=model)
        if result is None:
            print(" — SILENT, skipped")
            continue
        print(f" -> recognition={result.recognition_ms:.0f} ms")
        row = result.to_dict()
        row["run"] = i
        row["kind"] = "ASR"
        rows.append(row)
    return rows


def run_tts_tests(
    runs: int, prompts: list[str], voice: str, play: bool, out_dir: Path
) -> list[dict]:
    """Run N synthesis passes and return per-run timing rows."""
    rows: list[dict] = []
    print(f"\n=== TTS synthesis / playback test ({runs} runs) ===")
    for i in range(1, runs + 1):
        text = prompts[(i - 1) % len(prompts)]
        print(f"  run {i}/{runs} ... synthesising", end="", flush=True)
        result = tts_mod.speak(text, voice_model=voice, play_audio=play)
        print(f" -> synthesis={result.synthesis_ms:.0f} ms, "
              f"playback={result.playback_ms:.0f} ms")
        row = result.to_dict()
        row["run"] = i
        row["kind"] = "TTS"
        rows.append(row)
    return rows


def write_outputs(rows: list[dict], out_dir: Path) -> None:
    """Write per-run CSV, raw JSON, and a summary JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")

    json_path = out_dir / f"voice_latency_raw_{stamp}.json"
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_path = out_dir / f"voice_latency_raw_{stamp}.csv"
    if rows:
        keys = list(rows[0].keys())
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)

    summary = {
        "timestamp": stamp,
        "ASR_recognition_ms": summarise([r["recognition_ms"] for r in rows if r["kind"] == "ASR"]),
        "ASR_total_ms": summarise([r["total_ms"] for r in rows if r["kind"] == "ASR"]),
        "TTS_synthesis_ms": summarise([r["synthesis_ms"] for r in rows if r["kind"] == "TTS"]),
        "TTS_playback_ms": summarise([r["playback_ms"] for r in rows if r["kind"] == "TTS"]),
    }
    summary_path = out_dir / f"voice_latency_summary_{stamp}.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\nResults written to:\n  {csv_path}\n  {json_path}\n  {summary_path}")
    print("\n=== Summary ===")
    print(json.dumps(summary, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Voice pipeline latency test harness")
    parser.add_argument("--runs", type=int, default=10, help="Number of runs per module")
    parser.add_argument("--asr", action="store_true", help="Test ASR")
    parser.add_argument("--tts", action="store_true", help="Test TTS")
    parser.add_argument("--duration", type=float, default=5.0, help="ASR recording length (s)")
    parser.add_argument("--model", default=asr_mod.DEFAULT_MODEL, help="Whisper model path")
    parser.add_argument("--voice", default=tts_mod.DEFAULT_VOICE, help="Piper voice model path")
    parser.add_argument("--text-file", help="File with one prompt per line (for TTS)")
    parser.add_argument("--no-play", action="store_true", help="Do not play TTS audio")
    parser.add_argument("--out-dir", default=str(Path(__file__).parent / "results"),
                        help="Directory for result files")
    args = parser.parse_args()

    if not args.asr and not args.tts:
        parser.error("Specify at least one of --asr or --tts")

    out_dir = Path(args.out_dir)
    rows: list[dict] = []

    if args.asr:
        rows += run_asr_tests(args.runs, args.duration, args.model, out_dir)

    if args.tts:
        if args.text_file:
            prompts = [l.strip() for l in Path(args.text_file).read_text(encoding="utf-8").splitlines()
                       if l.strip()]
        else:
            prompts = DEFAULT_PROMPTS
        rows += run_tts_tests(args.runs, prompts, args.voice, not args.no_play, out_dir)

    write_outputs(rows, out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
