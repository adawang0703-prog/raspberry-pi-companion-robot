#!/usr/bin/env bash
# Person 2 | 02_download_model.sh — 下载 GGUF 模型 (支持 hf-mirror 镜像)
# 用法: bash 02_download_model.sh [模型名] [安装目录，默认 ~/llm]
#   模型名可选: qwen1.5b(默认) | qwen0.5b | qwen1.5b-q8 | smollm2
set -euo pipefail

MODEL="${1:-qwen1.5b}"
INSTALL_DIR="${2:-$HOME/llm}"
BASE="${HF_MIRROR:-https://huggingface.co}"   # 慢则: HF_MIRROR=https://hf-mirror.com bash 02_download_model.sh

declare -A URLS=(
  [qwen1.5b]="${BASE}/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
  [qwen0.5b]="${BASE}/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
  [qwen1.5b-q8]="${BASE}/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q8_0.gguf"
  [smollm2]="${BASE}/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF/resolve/main/smollm2-1.7b-instruct-q4_k_m.gguf"
)

[[ -v URLS[$MODEL] ]] || { echo "未知模型: $MODEL (可选: ${!URLS[@]})" >&2; exit 1; }

MODELS_DIR="$INSTALL_DIR/models"
mkdir -p "$MODELS_DIR"
FILE="$MODELS_DIR/$(basename "${URLS[$MODEL]}")"

echo "==> 下载 $MODEL -> $FILE"
if [[ -f "$FILE" ]]; then
    echo "文件已存在，跳过 (如需重新下载请先删除: rm $FILE)"
else
    wget -c --show-progress -O "$FILE" "${URLS[$MODEL]}"
fi

echo "==> 校验文件大小:"
ls -lh "$FILE"
echo "下载完成。启动服务: bash 03_start_server.sh $FILE"
