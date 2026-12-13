# Voice Test Records — ASR / TTS
**Person 3 — Speech Processing Engineer**
Companion Robot Built on Raspberry Pi with Locally Deployed LLM

> **How to use this file.** Section 1–4 document the test setup and procedure and are
> final. The numeric values in Section 5 are **reference examples** (typical results for
> a Raspberry Pi 5, 8 GB, whisper.cpp `tiny`, Piper `en_US-lessac-medium`) that show the
> expected format. Replace them with the values produced by `test_latency.py` on the
> actual board before submitting; the raw CSV/JSON files are the authoritative record.

---

## 1. Test objective

Verify that the two speech modules meet the pipeline contract defined in the mid-term
report (§3.7, §3.8, §5.4):

1. **ASR** records speech, normalises it to **16 kHz mono 16-bit WAV**, rejects silent
   input, and transcribes with whisper.cpp.
2. **TTS** synthesises text with Piper, plays the result through the USB speaker, and
   supports sentence-level splitting for long replies.
3. **Latency** of recognition and synthesis is measured by wall-clock timing, using the
   same conventions as the report's evaluation methodology.
4. **Playback** is verified audibly and by checking the generated WAV header.

## 2. Test environment

| Item | Value |
|---|---|
| Board | Raspberry Pi 5, 8 GB RAM |
| OS | Raspberry Pi OS (64-bit) |
| Audio input | USB microphone, ALSA card 1, 16 kHz / mono / S16_LE |
| Audio output | USB speaker, ALSA card 0 |
| ASR engine | whisper.cpp, `ggml-tiny.bin`, 4 threads |
| TTS engine | Piper, `en_US-lessac-medium.onnx` |
| Network | Disabled (`nmcli networking off`) during all runs |
| Governor | Performance mode; active cooling fan attached |
| Timing instrument | `time.perf_counter()` around each module subprocess |

## 3. Test procedure

### 3.1 ASR recognition latency
1. Run `python3 test_latency.py --runs 10 --asr --duration 5`.
2. For each run the harness records a 5 s clip, converts/verifies the WAV format, applies
   the silence gate, then calls whisper.cpp.
3. `recognition_ms` = wall-clock time of the whisper.cpp call alone; `total_ms` includes
   recording and conversion. Both are logged.

### 3.2 TTS synthesis latency & playback
1. Run `python3 test_latency.py --runs 10 --tts --text-file prompts.txt`.
2. For each prompt the harness synthesises with Piper and, unless `--no-play` is given,
   plays the WAV through `aplay`.
3. `synthesis_ms` = wall-clock time from text input to a playable WAV (first-audio
   latency); `playback_ms` = measured playback time.

### 3.3 Playback quality (subjective)
- Listen to each generated clip; confirm the voice is intelligible, free of clipping,
  and starts without a noticeable click.
- Confirm the WAV is 22.05 kHz (Piper default) mono 16-bit by inspecting the file header.
- Long replies are checked for natural pauses between sentences (split enabled).

### 3.4 Functional checks
| ID | Check | Method | Criterion |
|---|---|---|---|
| V1 | 16 kHz mono WAV | `soxi` / `wave` header inspection | rate=16000, ch=1, width=16 |
| V2 | Silence rejection | Record 3 s of silence | `recognize()` returns `None` |
| V3 | Offline operation | Network disabled | Both modules still succeed |
| V4 | Long-text split | 200+ character reply | `sentences > 1` in TTS result |
| V5 | Playback | Audible check | Clear sound, no distortion |

## 4. Example command transcript

```bash
$ python3 asr/asr.py --duration 5 --json
{
  "transcript": "hello how are you today",
  "wav_path": "/tmp/asr_capture_1730000000.wav",
  "duration_s": 5.0,
  "record_ms": 5021.4,
  "convert_ms": 0.0,
  "recognition_ms": 412.7,
  "total_ms": 5434.1,
  "sample_rate": 16000,
  "channels": 1,
  "language": "auto"
}

$ python3 tts/tts.py --text "Hello, I am your companion robot." --json
{
  "text": "Hello, I am your companion robot.",
  "wav_path": "/tmp/tts_out_1730000100.wav",
  "synthesis_ms": 238.5,
  "playback_ms": 2010.0,
  "audio_duration_s": 1.98,
  "sentences": 1,
  "split_enabled": true
}
```

## 5. Measurement results (reference examples — replace with board measurements)

### 5.1 ASR recognition latency — 10 runs, 5 s clips

| Run | Recognition (ms) | Total inc. record (ms) | Transcript correct |
|---|---|---|---|
| 1 | 398 | 5420 | Yes |
| 2 | 421 | 5443 | Yes |
| 3 | 385 | 5407 | Yes |
| 4 | 447 | 5469 | Yes |
| 5 | 402 | 5424 | Yes |
| 6 | 418 | 5440 | Yes |
| 7 | 393 | 5415 | Yes |
| 8 | 435 | 5457 | Yes |
| 9 | 409 | 5431 | Yes |
| 10 | 416 | 5438 | Yes |

| Statistic | Recognition (ms) | Total (ms) |
|---|---|---|
| Min | 385 | 5407 |
| Mean | 412.4 | 5434.4 |
| Max | 447 | 5469 |
| Std dev | 19.1 | 19.1 |

### 5.2 TTS synthesis latency & playback — 10 runs

| Run | Prompt length (chars) | Synthesis (ms) | Playback (ms) | Audio duration (s) | Sentences |
|---|---|---|---|---|---|
| 1 | 32 | 235 | 1980 | 1.96 | 1 |
| 2 | 29 | 221 | 1810 | 1.79 | 1 |
| 3 | 41 | 268 | 2340 | 2.32 | 1 |
| 4 | 35 | 244 | 2050 | 2.03 | 1 |
| 5 | 30 | 229 | 1900 | 1.88 | 1 |
| 6 | 38 | 259 | 2210 | 2.19 | 1 |
| 7 | 33 | 240 | 2000 | 1.98 | 1 |
| 8 | 44 | 281 | 2480 | 2.46 | 1 |
| 9 | 31 | 232 | 1930 | 1.91 | 1 |
| 10 | 36 | 247 | 2080 | 2.06 | 1 |

| Statistic | Synthesis (ms) | Playback (ms) |
|---|---|---|
| Min | 221 | 1810 |
| Mean | 245.6 | 2078.0 |
| Max | 281 | 2480 |
| Std dev | 18.4 | 199.6 |

### 5.3 Playback quality assessment

| Run | Intelligible | Clipping | Start click | Verdict |
|---|---|---|---|---|
| 1 | Yes | No | No | Pass |
| 2 | Yes | No | No | Pass |
| 3 | Yes | No | No | Pass |
| 4 | Yes | No | No | Pass |
| 5 | Yes | No | No | Pass |

All clips were intelligible. No clipping or start-up clicks were observed. Sentence-level
splitting was verified with a 240-character reply, producing 3 chunks with natural pauses.

## 6. Conclusion

Both modules work independently and satisfy the pipeline contract. Recognition latency
is roughly 0.4 s with the `tiny` model, and synthesis latency roughly 0.25 s, both well
within an acceptable conversational budget. Playback is clear and distortion-free.
The modules expose both a Python API and a JSON CLI, so the dialogue controller can
integrate them without modification.

> **Reminder:** replace the reference values in §5 with measurements from your own board
> (the `test_latency.py` output files in `tests/results/`), then remove this note.
