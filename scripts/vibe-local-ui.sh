#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=./_local_common.sh
source "${SCRIPT_DIR}/_local_common.sh"

WORKSPACE_DIR="$(ensure_workspace_dir "${1:-}")"
PORT="${VIBE_UI_PORT:-8501}"

activate_venv

cd "${WORKSPACE_DIR}"

echo "正在启动本地界面..."
echo "工作区目录: ${WORKSPACE_DIR}"
echo "应用目录: ${REPO_ROOT}"
echo "访问地址: http://127.0.0.1:${PORT}"

exec streamlit run "${REPO_ROOT}/vibe_ui.py" \
  --browser.gatherUsageStats false \
  --server.headless true \
  --server.fileWatcherType none \
  --server.port "${PORT}" \
  --logger.level error
