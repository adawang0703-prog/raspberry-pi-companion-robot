#!/usr/bin/env bash
# Person 2 | 03_start_server.sh — 前台启动 llama-server (HTTP 127.0.0.1:8080)
# 用法: bash 03_start_server.sh [模型路径]
# 常驻服务请用 systemd: sudo cp config/llama-server.service /etc/systemd/system/
set -euo pipefail

INSTALL_DIR="${INSTALL_DIR:-$HOME/llm}"
MODEL="${1:-$INSTALL_DIR/models/qwen2.5-1.5b-instruct-q4_k_m.gguf}"
HOST="127.0.0.1"
PORT="8080"
CTX="2048"
THREADS="4"

[[ -f "$MODEL" ]] || { echo "模型不存在: $MODEL — 先运行 02_download_model.sh" >&2; exit 1; }

echo "==> 启动 llama-server: $MODEL"
echo "    地址: http://$HOST:$PORT  (OpenAI 兼容: /v1/chat/completions)"
echo "    context=$CTX threads=$THREADS  (Ctrl+C 停止)"
"$INSTALL_DIR/llama.cpp/build/bin/llama-server" \
    -m "$MODEL" \
    --host "$HOST" --port "$PORT" \
    -c "$CTX" -t "$THREADS" \
    --mlock
