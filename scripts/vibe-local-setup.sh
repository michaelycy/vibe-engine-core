#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=./_local_common.sh
source "${SCRIPT_DIR}/_local_common.sh"

PYTHON_VERSION="${VIBE_PYTHON_VERSION:-3.10}"
VENV_DIR="$(resolve_venv_dir)"

cd "${REPO_ROOT}"

if ! command -v uv >/dev/null 2>&1; then
  echo "未检测到 uv，请先安装 uv 后再执行本脚本。" >&2
  exit 1
fi

uv venv --python "${PYTHON_VERSION}" "${VENV_DIR}"
# shellcheck disable=SC1090
source "${VENV_DIR}/bin/activate"
python -m ensurepip >/dev/null 2>&1 || true
python -m pip install -r "${REPO_ROOT}/requirements.txt"

echo "本地开发环境已准备完成。"
echo "虚拟环境: ${VENV_DIR}"
