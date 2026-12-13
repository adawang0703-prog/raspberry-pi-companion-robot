# Speech Processing Package — Companion Robot
**Person 3 — Speech Processing Engineer**
Companion Robot Built on Raspberry Pi with Locally Deployed LLM

This directory contains the complete, independently runnable deliverables for the
speech-input / speech-output role:

| Deliverable | File |
|---|---|
| USB microphone & speaker configuration | `scripts/01_setup_audio.sh`, `config/.asoundrc` |
| whisper.cpp installation | `scripts/02_install_whisper.sh` |
| Recording + 16 kHz mono WAV conversion | `asr/asr.py` (`record`, `ensure_16k_mono_wav`) |
| Speech-to-Text | `asr/asr.py` (`transcribe`, `recognize`) |
| Piper installation | `scripts/03_install_piper.sh` |
| Text-to-Speech | `tts/tts.py` (`synthesize`, `speak`) |
| Latency & playback tests | `tests/test_latency.py` |
| Voice test records | `tests/voice_test_records.md` |

---

## 1. Deployment on a fresh Raspberry Pi 5 (64-bit OS)

Run the scripts in order from the `speech_processing` directory:

```bash
chmod +x scripts/*.sh
bash scripts/01_setup_audio.sh      # configure USB mic & speaker, write ~/.asoundrc
bash scripts/02_install_whisper.sh  # build whisper.cpp + download ggml-tiny model
bash scripts/03_install_piper.sh    # install Piper + download en_US-lessac-medium voice
```

> If your USB devices map to different card numbers, re-run step 1 with explicit
> indices, e.g. `CARD_PLAY=2 CARD_CAPT=3 bash scripts/01_setup_audio.sh`.
> Check with `aplay -l` and `arecord -l`.

All engines run locally — no network access is needed at runtime.

## 2. Running the ASR module independently

```bash
# Record 5 s from the microphone, transcribe, print plain text + timings
python3 asr/asr.py --duration 5

# Same, but machine-readable JSON (used by the dialogue controller)
python3 asr/asr.py --duration 5 --json

# Transcribe an existing WAV (any rate/channels; it is converted automatically)
python3 asr/asr.py --wav /path/to/clip.wav --language en
```

Python API (for integration by the controller owner):

```python
import sys; sys.path.insert(0, "asr")
from asr import recognize
result = recognize(duration=5)      # ASRResult
if result:
    print(result.transcript, result.recognition_ms)
```

## 3. Running the TTS module independently

```bash
python3 tts/tts.py --text "Hello, I am your companion robot."
python3 tts/tts.py --file reply.txt --json
python3 tts/tts.py --text "A long reply ..." --no-play   # synthesise only
```

Python API:

```python
import sys; sys.path.insert(0, "tts")
from tts import speak
result = speak("Nice to meet you.")   # TTSResult
print(result.synthesis_ms, result.wav_path)
```

## 4. Running the latency tests

```bash
python3 tests/test_latency.py --runs 10 --asr --tts
```

Results (per-run CSV + JSON and a summary) are written to `tests/results/` and can be
used to fill in `tests/voice_test_records.md`.

## 5. Interface contract with the dialogue controller

- **ASR** exposes `recognize()` → `ASRResult` with `transcript`, `wav_path`,
  `recognition_ms`, `total_ms`; silent recordings return `None`.
- **TTS** exposes `speak()` → `TTSResult` with `wav_path`, `synthesis_ms`,
  `playback_ms`, `audio_duration_s`.
- Both modules also accept `--json` on the CLI, emitting the same fields. The controller
  may import them directly or call them as subprocesses and parse stdout.

## 6. Notes on design decisions (consistent with the mid-term report)

- **16 kHz mono WAV** is the fixed interchange format; `ensure_16k_mono_wav()` enforces
  it with ffmpeg when the input differs.
- **Silence gate** prevents Whisper hallucinating text from quiet recordings (§3.7).
- **Sentence-level splitting** lets playback begin sooner on long replies (§3.8).
- **Wall-clock timing** around each subprocess matches the evaluation definitions in
  §5.4, so the numbers are directly comparable with the report's methodology.
- **Locality**: all processing is on-device; no cloud service is contacted.
