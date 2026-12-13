#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tts.py — Standalone Text-to-Speech module
=========================================
Person 3 — Speech Processing Engineer
Companion Robot Built on Raspberry Pi with Locally Deployed LLM

Responsibilities implemented here:
  * Synthesise text with Piper (ONNX neural voice, runs locally on ARM CPU).
  * Split long replies into sentences so playback can start sooner.
  * Play the generated audio through the USB speaker with `aplay`.
  * Measure TTS first-audio (synthesis) latency and playback duration.

This file runs INDEPENDENTLY of the rest of the robot:

    python3 tts.py --text "Hello, I am your companion robot."
    python3 tts.py --file reply.txt
    python3 tts.py --text "..." --json
    python3 tts.py --text "..." --no-play          # synthesise only

The controller can import `synthesize()` / `speak()` directly, or call this
script as a subprocess and parse its JSON output.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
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
DEFAULT_VOICE = os.environ.get(
    "PIPER_VOICE",
    str(Path.home() / "piper" / "voices" / "en_US-lessac-medium.onnx"),
)
DEFAULT_PLAYER = os.environ.get("TTS_PLAYER", "default")


@dataclass
class TTSResult:
    """Result of one synthesis / playback pass."""

    text: str
    wav_path: str
    synthesis_ms: float          # first-audio latency (text -> playable WAV)
    playback_ms: float           # measured playback wall-clock time
    audio_duration_s: float
    sentences: int
    split_enabled: bool

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# 1. Sentence-level splitting
# --------------------------------------------------------------------------- #
def split_sentences(text: str, max_chars: int = 200) -> list[str]:
    """Split text into sentence-sized chunks for streaming-friendly playback.

    Long replies are broken at sentence boundaries so synthesis of the first
    chunk can overlap playback of later chunks (the midterm report, §3.8,
    describes this strategy). `max_chars` guards against very long sentences.
    """
    text = text.strip()
    if not text:
        return []

    # Split after . ! ? (and Chinese equivalents), keeping the delimiter.
    parts = re.split(r"(?<=[.!?。！？])\s+", text)
    chunks: list[str] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        while len(part) > max_chars:
            cut = part.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            chunks.append(part[:cut].strip())
            part = part[cut:].strip()
        if part:
            chunks.append(part)
    return chunks or [text]


# --------------------------------------------------------------------------- #
# 2. Synthesis (Piper)
# --------------------------------------------------------------------------- #
def _piper_cmd(voice_model: str | Path, wav_path: str | Path) -> list[str]:
    """Build the Piper CLI command, auto-detecting binary vs. pip module."""
    if shutil.which("piper"):
        return ["piper", "--model", str(voice_model), "--output_file", str(wav_path)]
    # Fallback: `python3 -m piper` when installed via pip into user site.
    return [sys.executable, "-m", "piper", "--model", str(voice_model),
            "--output_file", str(wav_path)]


def synthesize(
    text: str,
    voice_model: str | Path = DEFAULT_VOICE,
    out_path: Optional[str | Path] = None,
    split: bool = True,
) -> tuple[Path, float, int]:
    """Synthesise `text` to a WAV file with Piper.

    Returns (wav_path, synthesis_latency_ms, sentence_count). Latency is
    wall-clock time around the Piper subprocess — the midterm report calls
    this the TTS first-audio latency.
    """
    voice_model = Path(voice_model)
    if not voice_model.exists():
        raise FileNotFoundError(f"Piper voice model not found: {voice_model}")

    if out_path is None:
        out_path = Path("/tmp") / f"tts_out_{int(time.time() * 1000)}.wav"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    chunks = split_sentences(text) if split else ([text.strip()] if text.strip() else [])
    if not chunks:
        raise ValueError("No text to synthesise")

    cmd = _piper_cmd(voice_model, out_path)
    start = time.perf_counter()
    if len(chunks) == 1:
        # Single sentence: stream text directly to Piper stdin.
        proc = subprocess.run(
            cmd, input=chunks[0], text=True, capture_output=True, check=False
        )
    else:
        # Multiple chunks: concatenate on a single Piper process to avoid
        # repeated model loads (each load costs several hundred ms on the Pi).
        joined = " ".join(chunks)
        proc = subprocess.run(
            cmd, input=joined, text=True, capture_output=True, check=False
        )
    latency_ms = (time.perf_counter() - start) * 1000.0

    if proc.returncode != 0:
        raise RuntimeError(f"Piper failed: {proc.stderr.decode(errors='replace')}")
    if not out_path.exists():
        raise RuntimeError("Piper produced no WAV output")

    return out_path, latency_ms, len(chunks)


# --------------------------------------------------------------------------- #
# 3. Playback (aplay)
# --------------------------------------------------------------------------- #
def play(wav_path: str | Path, device: str = DEFAULT_PLAYER) -> float:
    """Play a WAV file through the speaker; return playback wall-clock ms."""
    wav_path = Path(wav_path)
    if not wav_path.exists():
        raise FileNotFoundError(f"WAV file not found: {wav_path}")
    start = time.perf_counter()
    subprocess.run(["aplay", "-D", device, str(wav_path)], check=True)
    return (time.perf_counter() - start) * 1000.0


def wav_duration(wav_path: str | Path) -> float:
    """Return the exact duration of a WAV file in seconds."""
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


# --------------------------------------------------------------------------- #
# 4. High-level API
# --------------------------------------------------------------------------- #
def speak(
    text: str,
    voice_model: str | Path = DEFAULT_VOICE,
    play_audio: bool = True,
    split: bool = True,
    device: str = DEFAULT_PLAYER,
    out_path: Optional[str | Path] = None,
) -> TTSResult:
    """Synthesise and (optionally) play text, with full timing."""
    wav_path, synthesis_ms, n_sentences = synthesize(
        text, voice_model=voice_model, out_path=out_path, split=split
    )
    playback_ms = play(wav_path, device=device) if play_audio else 0.0
    return TTSResult(
        text=text,
        wav_path=str(wav_path),
        synthesis_ms=round(synthesis_ms, 2),
        playback_ms=round(playback_ms, 2),
        audio_duration_s=round(wav_duration(wav_path), 3),
        sentences=n_sentences,
        split_enabled=split,
    )


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description="Standalone TTS (Piper) for companion robot")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Text to synthesise")
    src.add_argument("--file", help="Read text from a UTF-8 file")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="Path to .onnx voice model")
    parser.add_argument("--no-play", action="store_true", help="Synthesise only, do not play")
    parser.add_argument("--no-split", action="store_true", help="Disable sentence-level splitting")
    parser.add_argument("--device", default=DEFAULT_PLAYER, help="ALSA playback device")
    parser.add_argument("--out", help="Output WAV path")
    parser.add_argument("--json", action="store_true", help="Emit result as JSON on stdout")
    args = parser.parse_args()

    text = args.text if args.text is not None else Path(args.file).read_text(encoding="utf-8")
    try:
        result = speak(
            text,
            voice_model=args.voice,
            play_audio=not args.no_play,
            split=not args.no_split,
            device=args.device,
            out_path=args.out,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"[TTS] Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"Text       : {result.text[:80]}{'...' if len(result.text) > 80 else ''}")
        print(f"Audio      : {result.wav_path} ({result.audio_duration_s}s)")
        print(f"Sentences  : {result.sentences} (split={'on' if result.split_enabled else 'off'})")
        print(f"Timings    : synthesis={result.synthesis_ms:.0f} ms, "
              f"playback={result.playback_ms:.0f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
