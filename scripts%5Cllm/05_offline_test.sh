#!/usr/bin/env bash
# Person 2 | 05_offline_test.sh — 断网离线推理测试 (proposal 要求)
# 前置: 服务已启动 (03_start_server.sh 或 systemd llama-server)
#       且已断网: 拔网线/关Wi-Fi, 或 sudo nmcli networking off (测完 on)
# 用法: bash 05_offline_test.sh    结果写入 docs/offline_test_log.md
set -uo pipefail

API="http://127.0.0.1:8080/v1/chat/completions"
OUT="${OUT:-$(pwd)/docs/offline_test_log.md}"
mkdir -p "$(dirname "$OUT")"

echo "==> 检查离线状态"
if curl -s --max-time 5 https://huggingface.co >/dev/null 2>&1; then
    echo "警告: 网络仍然可达! 请先断网再测试 (sudo nmcli networking off)" >&2
    exit 1
fi
echo "确认离线 ✔"

QUESTIONS=(
  "你好，请用一句话介绍你自己。"
  "今天天气怎么样？"
  "帮我讲一个简短的睡前故事。"
  "What is a Raspberry Pi? Answer in one sentence."
  "1加到100等于多少？只给答案。"
)

{
  echo "## 离线推理测试 — $(date '+%F %T')"
  echo ""
  echo "| # | 问题 | 回答 | 响应耗时(s) |"
  echo "|---|------|------|------------|"
} >> "$OUT"

i=1
for q in "${QUESTIONS[@]}"; do
    echo "[$i/$#] $q"
    RESP=$(curl -s --max-time 120 "$API" -H "Content-Type: application/json" \
      -d "{\"messages\":[{\"role\":\"user\",\"content\":\"$q\"}],\"max_tokens\":150}" \
      -w "\n%{time_total}" )
    T="${RESP##*$'\n'}"
    BODY="${RESP%$'\n'*}"
    ANSWER=$(echo "$BODY" | python3 -c 'import sys,json;print(json.load(sys.stdin)["choices"][0]["message"]["content"].replace("\n"," "))' 2>/dev/null || echo "FAILED: $BODY")
    echo "| $i | $q | $ANSWER | $T |" >> "$OUT"
    i=$((i+1))
done

echo "测试完成，结果已写入 $OUT"
echo "提示: 恢复网络 sudo nmcli networking on"
