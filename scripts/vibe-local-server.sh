#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=./_local_common.sh
source "${SCRIPT_DIR}/_local_common.sh"

WORKSPACE_DIR="$(ensure_workspace_dir "${1:-}")"
PORT="${VIBE_SERVER_PORT:-8000}"

activate_venv

cd "${WORKSPACE_DIR}"

echo "正在启动本地服务端..."
echo "工作区目录: ${WORKSPACE_DIR}"
echo "应用目录: ${REPO_ROOT}"
echo "访问地址: http://127.0.0.1:${PORT}"

exec env PYTHONWARNINGS=ignore uvicorn vibe_server:app \
  --app-dir "${REPO_ROOT}" \
  --host 127.0.0.1 \
  --port "${PORT}" \
  --log-level warning \
  --no-access-log
