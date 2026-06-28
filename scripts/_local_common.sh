#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DEFAULT_VENV_DIR="${REPO_ROOT}/.venv"
DEFAULT_DOTENV_PATH="${REPO_ROOT}/.env"

# 这组公共函数专门服务于本地开发脚本，统一处理 venv、workspace 和环境变量。
print_local_usage_hint() {
  cat <<EOF
本地开发脚本说明：

环境变量：
  VIBE_VENV_DIR       覆盖 Python 虚拟环境目录
  VIBE_PYTHON_VERSION 覆盖 setup 脚本使用的 Python 版本，默认 3.10
  VIBE_WORKSPACE_DIR  覆盖本地 UI / Server 使用的工作区目录
  VIBE_APP_DIR        覆盖应用目录，默认当前仓库根目录
  VIBE_SERVER_PORT    覆盖本地 FastAPI 服务端口，默认 8000
  VIBE_UI_PORT        覆盖本地 Streamlit 界面端口，默认 8501
  VIBE_DOTENV_PATH    覆盖 .env 文件路径，默认 <仓库根目录>/.env
EOF
}

# 自动加载项目根目录下的 .env，优先为本地开发脚本提供端口和路径配置。
# .env 采用 shell-compatible 的 KEY=value 语法，因此不额外引入 Python 依赖。
load_project_env() {
  local dotenv_path
  dotenv_path="${VIBE_DOTENV_PATH:-${DEFAULT_DOTENV_PATH}}"

  if [[ -f "${dotenv_path}" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "${dotenv_path}"
    set +a
  fi
}

resolve_venv_dir() {
  if [[ -n "${VIBE_VENV_DIR:-}" ]]; then
    echo "${VIBE_VENV_DIR}"
  else
    echo "${DEFAULT_VENV_DIR}"
  fi
}

ensure_venv_exists() {
  local venv_dir
  venv_dir="$(resolve_venv_dir)"
  if [[ ! -f "${venv_dir}/bin/activate" ]]; then
    echo "未找到本地虚拟环境: ${venv_dir}" >&2
    echo "请先执行: ${REPO_ROOT}/scripts/vibe-local-setup.sh" >&2
    exit 1
  fi
}

activate_venv() {
  local venv_dir
  venv_dir="$(resolve_venv_dir)"
  ensure_venv_exists
  # shellcheck disable=SC1090
  source "${venv_dir}/bin/activate"
}

# workspace 解析顺序为：命令行参数 -> 环境变量 -> 当前 shell 目录。
resolve_workspace_dir() {
  if [[ -n "${1:-}" ]]; then
    python3 -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$1"
  elif [[ -n "${VIBE_WORKSPACE_DIR:-}" ]]; then
    python3 -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "${VIBE_WORKSPACE_DIR}"
  else
    pwd
  fi
}

ensure_workspace_dir() {
  local workspace_dir
  workspace_dir="$(resolve_workspace_dir "${1:-}")"
  mkdir -p "${workspace_dir}"
  echo "${workspace_dir}"
}

load_project_env
