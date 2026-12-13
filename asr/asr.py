#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
asr.py — Standalone Automatic Speech Recognition module
========================================================
Person 3 — Speech Processing Engineer
Companion Robot Built on Raspberry Pi with Locally Deployed LLM

Responsibilities implemented here:
  * Record audio from a USB microphone (ALSA `arecord`).
  * Convert / normalise the clip to 16 kHz mono 16-bit WAV (ffmpeg fallback).
  * Reject silent / near-silent recordings (RMS-based silence gate).
  * Transcribe with whisper.cpp, producing plain text.
  * Measure recognition latency with wall-clock timing.

This file runs INDEPENDENTLY of the rest of the robot:

    python3 asr.py --duration 5
    python3 asr.py --wav /path/to/sample.wav
    python3 asr.py --duration 5 --json

The controller (another team member) can import `record()` and `transcribe()`
directly, or call this script as a subprocess and parse its JSON output.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
import wave
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

# --------------------------------------------------------------------------- #
# Configuration — override with CLI flags or environment variables
# --------------------------------------------------------------------------- #
DEFAULT_MODEL = os.environ.get(
    "WHISPER_MODEL", str(Path.home() / "whisper.cpp" / "models" / "ggml-tiny.bin")
)
DEFAULT_WHISPER_CLI = os.environ.get(
    "WHISPER_CLI", str(Path.home() / "whisper.cpp" / "build" / "bin" / "whisper-cli")
)
SAMPLE_RATE = 16000          # 16 kHz, as required by the pipeline contract
CHANNELS = 1                 # mono
SAMPLE_WIDTH = 2             # 16-bit PCM (S16_LE)
SILENCE_RMS_THRESHOLD = 200  # below this RMS level a clip is treated as silence


@dataclass
class ASRResult:
    """Result of one recognition pass."""

    transcript: str
    wav_path: str
    duration_s: float
    record_ms: float
    convert_ms: float
    recognition_ms: float
    total_ms: float
    sample_rate: int
    channels: int
    language: str

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# 1. Recording
# --------------------------------------------------------------------------- #
def record(duration: float, out_path: str | Path, device: str = "default") -> Path:
    """Record `duration` seconds from the USB microphone as 16 kHz mono S16_LE WAV.

    Uses ALSA `arecord`, which is installed by scripts/01_setup_audio.sh.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "arecord",
        "-D", device,
        "-f", "S16_LE",
        "-r", str(SAMPLE_RATE),
        "-c", str(CHANNELS),
        "-d", f"{duration:g}",
        str(out_path),
    ]
    print(f"[ASR] Recording {duration:g}s -> {out_path}", file=sys.stderr)
    subprocess.run(cmd, check=True)
    return out_path


# --------------------------------------------------------------------------- #
# 2. Format conversion / verification
# --------------------------------------------------------------------------- #
def ensure_16k_mono_wav(src: str | Path, dst: Optional[str | Path] = None) -> Path:
    """Ensure the audio file is 16 kHz mono 16-bit PCM WAV.

    If `src` already matches the target format it is returned unchanged;
    otherwise ffmpeg resamples / remuxes it into `dst` (or a `_16k.wav`
    sibling when `dst` is omitted).
    """
    src = Path(src)
    if not src.exists():
        raise FileNotFoundError(f"Audio file not found: {src}")

    with wave.open(str(src), "rb") as wf:
        compliant = (
            wf.getframerate() == SAMPLE_RATE
            and wf.getnchannels() == CHANNELS
            and wf.getsampwidth() == SAMPLE_WIDTH
            and wf.getcomptype() == "NONE"
        )

    if compliant:
        return src

    if dst is None:
        dst = src.with_name(src.stem + "_16k.wav")
    dst = Path(dst)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required to convert audio to 16 kHz mono WAV")

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(src),
        "-ar", str(SAMPLE_RATE),
        "-ac", str(CHANNELS),
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    print(f"[ASR] Converting {src} -> 16 kHz mono WAV: {dst}", file=sys.stderr)
    subprocess.run(cmd, check=True)
    return dst


# --------------------------------------------------------------------------- #
# 3. Silence gate
# --------------------------------------------------------------------------- #
def rms_level(wav_path: str | Path) -> float:
    """Compute the root-mean-square amplitude of a 16-bit PCM WAV file."""
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
    if not frames:
        return 0.0
    samples = struct.unpack("<" + "h" * (len(frames) // 2), frames)
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def is_silent(wav_path: str | Path, threshold: float = SILENCE_RMS_THRESHOLD) -> bool:
    """Return True when the clip is empty or near-silent."""
    return rms_level(wav_path) < threshold


# --------------------------------------------------------------------------- #
# 4. Speech-to-text (whisper.cpp)
# --------------------------------------------------------------------------- #
def transcribe(
    wav_path: str | Path,
    model_path: str | Path = DEFAULT_MODEL,
    cli_path: str | Path = DEFAULT_WHISPER_CLI,
    language: str = "auto",
    threads: int = 4,
) -> tuple[str, float]:
    """Transcribe a WAV file with whisper.cpp.

    Returns (transcript, recognition_latency_ms). The latency is wall-clock
    time around the whisper.cpp subprocess call, matching the midterm report's
    definition of ASR recognition latency.
    """
    wav_path, model_path, cli_path = Path(wav_path), Path(model_path), Path(cli_path)
    if not wav_path.exists():
        raise FileNotFoundError(f"WAV file not found: {wav_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Whisper model not found: {model_path}")
    if not cli_path.exists():
        raise FileNotFoundError(f"whisper.cpp CLI not found: {cli_path}")

    cmd = [
        str(cli_path),
        "-m", str(model_path),
        "-f", str(wav_path),
        "-t", str(threads),
        "-otxt",
        "-of", "/tmp/asr_transcript",
        "--no-prints",
    ]
    if language and language != "auto":
        cmd += ["-l", language]

    start = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    latency_ms = (time.perf_counter() - start) * 1000.0

    transcript_file = Path("/tmp/asr_transcript.txt")
    transcript = transcript_file.read_text(encoding="utf-8").strip() if transcript_file.exists() else ""
    return transcript, latency_ms


# --------------------------------------------------------------------------- #
# 5. High-level pipeline
# --------------------------------------------------------------------------- #
def recognize(
    duration: float = 5.0,
    wav_path: Optional[str | Path] = None,
    model_path: str | Path = DEFAULT_MODEL,
    device: str = "default",
    language: str = "auto",
    keep_silent: bool = False,
) -> Optional[ASRResult]:
    """Record → convert → silence-gate → transcribe, with full timing.

    Returns None when the recording is silent (unless keep_silent=True).
    """
    t0 = time.perf_counter()

    if wav_path is None:
        wav_path = Path("/tmp") / f"asr_capture_{int(time.time())}.wav"
        record(duration, wav_path, device=device)
        t1 = time.perf_counter()
        record_ms = (t1 - t0) * 1000.0
        convert_ms = 0.0
    else:
        t1 = time.perf_counter()
        record_ms = 0.0
        wav_path = Path(wav_path)

    wav_path = ensure_16k_mono_wav(wav_path)
    t2 = time.perf_counter()
    convert_ms = (t2 - t1) * 1000.0

    if is_silent(wav_path) and not keep_silent:
        print("[ASR] Silence detected — rejecting clip before recognition.", file=sys.stderr)
        return None

    transcript, recognition_ms = transcribe(wav_path, model_path=model_path, language=language)
    t3 = time.perf_counter()

    with wave.open(str(wav_path), "rb") as wf:
        duration_s = wf.getnframes() / wf.getframerate()

    return ASRResult(
        transcript=transcript,
        wav_path=str(wav_path),
        duration_s=round(duration_s, 3),
        record_ms=round(record_ms, 2),
        convert_ms=round(convert_ms, 2),
        recognition_ms=round(recognition_ms, 2),
        total_ms=round((t3 - t0) * 1000.0, 2),
        sample_rate=SAMPLE_RATE,
        channels=CHANNELS,
        language=language,
    )


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description="Standalone ASR (whisper.cpp) for companion robot")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--duration", type=float, default=5.0, help="Recording length in seconds")
    src.add_argument("--wav", type=str, help="Transcribe an existing WAV instead of recording")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Path to ggml-*.bin model")
    parser.add_argument("--device", default="default", help="ALSA capture device")
    parser.add_argument("--language", default="auto", help="Language code (e.g. en, zh) or auto")
    parser.add_argument("--json", action="store_true", help="Emit result as JSON on stdout")
    parser.add_argument("--keep-silent", action="store_true", help="Do not reject silent clips")
    args = parser.parse_args()

    try:
        result = recognize(
            duration=args.duration,
            wav_path=args.wav,
            model_path=args.model,
            device=args.device,
            language=args.language,
            keep_silent=args.keep_silent,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, RuntimeError) as exc:
        print(f"[ASR] Error: {exc}", file=sys.stderr)
        return 1

    if result is None:
        if args.json:
            print(json.dumps({"transcript": "", "status": "silent"}))
        else:
            print("[ASR] No speech detected (silent recording).")
        return 0

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"Transcript : {result.transcript}")
        print(f"Audio      : {result.wav_path} ({result.duration_s}s, "
              f"{result.sample_rate} Hz, {result.channels} ch)")
        print(f"Timings    : record={result.record_ms:.0f} ms, "
              f"convert={result.convert_ms:.0f} ms, "
              f"recognition={result.recognition_ms:.0f} ms, "
              f"total={result.total_ms:.0f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
