#!/usr/bin/env bash
# Person 2 | 04_benchmark.sh — 记录加载时间/生成速度/内存占用
# 用法: bash 04_benchmark.sh [模型路径]   (需先 01 编译完成)
# 结果追加写入 docs/benchmark.md
set -uo pipefail

INSTALL_DIR="${INSTALL_DIR:-$HOME/llm}"
MODEL="${1:-$INSTALL_DIR/models/qwen2.5-1.5b-instruct-q4_k_m.gguf}"
BIN="$INSTALL_DIR/llama.cpp/build/bin"
OUT="${OUT:-$INSTALL_DIR/docs/benchmark.md}"
mkdir -p "$(dirname "$OUT")"

[[ -f "$MODEL" ]] || { echo "模型不存在: $MODEL" >&2; exit 1; }
MODEL_NAME=$(basename "$MODEL")

echo "==> [1/3] llama-bench 标准压测 (pp512 / tg128)"
"$BIN/llama-bench" -m "$MODEL" | tee -a "$OUT"

echo "==> [2/3] 单次生成测试 + 内存/温度采样"
MEM_BEFORE=$(free -m | awk '/Mem:/{print $3}')
/usr/bin/time -v "$BIN/llama-cli" -m "$MODEL" -p "用两句话介绍你自己" -n 128 --no-display-prompt 2>&1 \
  | tee -a "$OUT" | grep -E "load time|eval time|tokens per second|Maximum resident"
MEM_AFTER=$(free -m | awk '/Mem:/{print $3}')
echo "memory used before=${MEM_BEFORE}MB after=${MEM_AFTER}MB delta=$((MEM_AFTER-MEM_BEFORE))MB" | tee -a "$OUT"
command -v vcgencmd >/dev/null && vcgencmd measure_temp | tee -a "$OUT"

echo "==> [3/3] llama-server 启动耗时"
START=$(date +%s%3N)
"$BIN/llama-server" -m "$MODEL" --host 127.0.0.1 --port 18080 -c 2048 --mlock > /tmp/ls_bench.log 2>&1 &
PID=$!
until curl -s http://127.0.0.1:18080/health >/dev/null 2>&1; do sleep 0.2; done
END=$(date +%s%3N)
echo "server_startup_ms=$((END-START))" | tee -a "$OUT"
grep -E "load time|load_tensors" /tmp/ls_bench.log | tee -a "$OUT"
RSS=$(ps -o rss= -p "$PID"); echo "server_rss_kb=$RSS" | tee -a "$OUT"
kill $PID

echo "结果已写入 $OUT"
