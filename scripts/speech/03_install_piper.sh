#!/usr/bin/env bash
# =============================================================================
# 03_install_piper.sh
# Install Piper TTS on Raspberry Pi 5 (64-bit OS) and download a voice model.
# Person 3 — Speech Processing Engineer
# =============================================================================
set -euo pipefail

INSTALL_DIR="${INSTALL_DIR:-$HOME/piper}"
VOICE="${VOICE:-en_US-lessac-medium}"   # en_US-lessac-medium | en_GB-alba-medium
VOICE_DIR="$INSTALL_DIR/voices"

echo "=== [1/5] Installing dependencies ==="
sudo apt-get update -qq
sudo apt-get install -y -qq curl unzip python3-pip libasound2-dev
python3 -m pip install --user --quiet --upgrade pip

echo ""
echo "=== [2/5] Creating install directory ==="
mkdir -p "$INSTALL_DIR" "$VOICE_DIR"

echo ""
echo "=== [3/5] Installing Piper (CPU, aarch64) ==="
# Option A: pip package — pulls the compiled onnxruntime wheel for aarch64.
python3 -m pip install --user piper-tts

# Option B (fallback): manually fetch a prebuilt aarch64 binary if pip fails.
if ! command -v piper >/dev/null 2>&1; then
    echo "piper not on PATH after pip install; trying GitHub release binary ..."
    PIPER_VER="1.2.0"
    URL="https://github.com/rhasspy/piper/releases/download/${PIPER_VER}/piper_linux_aarch64.tar.gz"
    curl -L --fail -o /tmp/piper_aarch64.tar.gz "$URL"
    tar -xzf /tmp/piper_aarch64.tar.gz -C "$INSTALL_DIR" --strip-components=1
    export PATH="$INSTALL_DIR:$PATH"
fi

echo ""
echo "=== [4/5] Downloading voice model: $VOICE ==="
# Voices are hosted on Hugging Face; each voice has a .onnx and a .onnx.json file.
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en"
case "$VOICE" in
    en_US-lessac-medium) BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium" ;;
    en_GB-alba-medium)   BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alba/medium" ;;
    *) echo "Unknown voice '$VOICE'. Pass VOICE=<name> and edit BASE accordingly."; exit 1 ;;
esac
curl -L --fail -o "$VOICE_DIR/${VOICE}.onnx"      "$BASE/${VOICE}.onnx"
curl -L --fail -o "$VOICE_DIR/${VOICE}.onnx.json" "$BASE/${VOICE}.onnx.json"

echo ""
echo "=== [5/5] Smoke test ==="
echo "Hello, I am your companion robot." | \
    piper --model "$VOICE_DIR/${VOICE}.onnx" --output_file /tmp/piper_smoke.wav
aplay /tmp/piper_smoke.wav

echo ""
echo "=== Done ==="
echo "Voice model: $VOICE_DIR/${VOICE}.onnx"
echo "Use tts/tts.py to synthesise independently."
