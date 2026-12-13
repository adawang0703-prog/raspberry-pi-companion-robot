#!/usr/bin/env bash
# =============================================================================
# 01_setup_audio.sh
# Configure USB microphone and speaker on Raspberry Pi OS (64-bit).
# Person 3 — Speech Processing Engineer
# =============================================================================
set -euo pipefail

echo "=== [1/5] Detecting USB audio devices ==="
echo "--- Playback devices (speakers) ---"
aplay -l || true
echo "--- Capture devices (microphones) ---"
arecord -l || true

echo ""
echo "=== [2/5] Installing ALSA utilities ==="
sudo apt-get update -qq
sudo apt-get install -y -qq alsa-utils ffmpeg

echo ""
echo "=== [3/5] Writing ALSA configuration (~/.asoundrc) ==="
# Use card indices reported by `aplay -l` / `arecord -l`.
# Defaults below assume card 0 = USB speaker, card 1 = USB microphone.
# Run `aplay -l` and `arecord -l` and edit CARD_PLAY/CARD_CAPT if needed.
CARD_PLAY="${CARD_PLAY:-0}"
CARD_CAPT="${CARD_CAPT:-1}"

cat > "$HOME/.asoundrc" <<EOF
# ALSA configuration for Companion Robot (Person 3)
pcm.!default {
    type asym
    playback.pcm "plughw:${CARD_PLAY},0"
    capture.pcm  "plughw:${CARD_CAPT},0"
}
ctl.!default {
    type hw
    card ${CARD_PLAY}
}
EOF
echo "Wrote $HOME/.asoundrc using playback card ${CARD_PLAY}, capture card ${CARD_CAPT}."

echo ""
echo "=== [4/5] Setting mixer levels ==="
# Raise capture gain; adjust values if audio is too quiet or distorted.
amixer -c "${CARD_CAPT}" sset Mic 100% 2>/dev/null || true
amixer -c "${CARD_CAPT}" sset 'Capture' 100% 2>/dev/null || true
amixer -c "${CARD_PLAY}" sset Master 90% 2>/dev/null || true
amixer -c "${CARD_PLAY}" sset Speaker 90% 2>/dev/null || true

echo ""
echo "=== [5/5] Verifying hardware ==="
TEST_WAV="/tmp/audio_test_$(date +%s).wav"
echo "Recording a 3-second test clip at 16 kHz mono ..."
arecord -D default -f S16_LE -r 16000 -c 1 -d 3 "$TEST_WAV"
echo "Playing back the test clip ..."
aplay -D default "$TEST_WAV"
echo "Test clip: $TEST_WAV (kept for inspection)"

echo ""
echo "=== Done. ==="
echo "If no sound was heard or levels were wrong, edit ~/.asoundrc or re-run with:"
echo "  CARD_PLAY=<n> CARD_CAPT=<m> bash $0"
echo "Check device indices with: aplay -l | arecord -l"
