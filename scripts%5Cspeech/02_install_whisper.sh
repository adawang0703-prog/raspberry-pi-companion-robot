#!/usr/bin/env bash
# =============================================================================
# 02_install_whisper.sh
# Install whisper.cpp on Raspberry Pi 5 (64-bit OS) and download a GGML model.
# Person 3 — Speech Processing Engineer
# =============================================================================
set -euo pipefail

INSTALL_DIR="${INSTALL_DIR:-$HOME/whisper.cpp}"
MODEL="${MODEL:-tiny}"          # tiny | base | small (tiny/base recommended for Pi 5)
MODEL_DIR="$INSTALL_DIR/models"

echo "=== [1/5] Installing build dependencies ==="
sudo apt-get update -qq
sudo apt-get install -y -qq build-essential cmake git libasound2-dev

echo ""
echo "=== [2/5] Cloning / updating whisper.cpp ==="
if [ -d "$INSTALL_DIR/.git" ]; then
    echo "Existing checkout found at $INSTALL_DIR — pulling latest changes."
    git -C "$INSTALL_DIR" pull --ff-only || true
else
    git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git "$INSTALL_DIR"
fi

echo ""
echo "=== [3/5] Building whisper.cpp (Release, native ARM) ==="
cmake -S "$INSTALL_DIR" -B "$INSTALL_DIR/build" \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_NATIVE=ON
cmake --build "$INSTALL_DIR/build" --config Release -j"$(nproc)"

echo ""
echo "=== [4/5] Downloading GGML model: $MODEL ==="
mkdir -p "$MODEL_DIR"
# Official helper downloads ggml-<model>.bin into models/
bash "$INSTALL_DIR/models/download-ggml-model.sh" "$MODEL"

echo ""
echo "=== [5/5] Smoke test ==="
SAMPLE="$INSTALL_DIR/samples/jfk.wav"
if [ -f "$SAMPLE" ]; then
    "$INSTALL_DIR/build/bin/whisper-cli" -m "$MODEL_DIR/ggml-${MODEL}.bin" -f "$SAMPLE" -otxt -of /tmp/whisper_smoke
    echo "--- Transcript ---"
    cat /tmp/whisper_smoke.txt
else
    echo "Sample WAV not found; skipping smoke test."
fi

echo ""
echo "=== Done ==="
echo "whisper.cpp installed at: $INSTALL_DIR"
echo "Model:                    $MODEL_DIR/ggml-${MODEL}.bin"
echo "CLI binary:               $INSTALL_DIR/build/bin/whisper-cli"
echo "Use asr/asr.py to record and transcribe independently."
