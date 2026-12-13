#!/usr/bin/env bash
# Person 2 | 01_install_llama_cpp.sh — 在树莓派上编译 llama.cpp
# 用法: bash 01_install_llama_cpp.sh [安装目录，默认 ~/llm]
set -euo pipefail

INSTALL_DIR="${1:-$HOME/llm}"
JOBS=4   # Pi 5 四核; 若编译 OOM 改为 2

echo "==> [1/4] 检查架构 (必须是 aarch64)"
if [[ "$(uname -m)" != "aarch64" ]]; then
    echo "错误: 当前系统不是 64-bit ARM (aarch64)，请重新刷写 64-bit Raspberry Pi OS。" >&2
    exit 1
fi

echo "==> [2/4] 安装编译依赖"
sudo apt update
sudo apt install -y build-essential cmake git curl wget libcurl4-openssl-dev

echo "==> [3/4] 克隆 llama.cpp"
cd "$INSTALL_DIR"
if [[ -d llama.cpp ]]; then
    echo "已存在 llama.cpp，执行 git pull 更新"
    git -C llama.cpp pull
else
    git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
fi
cd llama.cpp

echo "==> [4/4] 编译 (Release, 本地 NEON 优化)"
cmake -B build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON
cmake --build build --config Release -j"$JOBS"

echo ""
echo "编译完成! 产物位于: $INSTALL_DIR/llama.cpp/build/bin/"
./build/bin/llama-cli --version
echo "下一步: bash 02_download_model.sh"
