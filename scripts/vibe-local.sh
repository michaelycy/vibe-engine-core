#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# shellcheck source=./_local_common.sh
source "${REPO_ROOT}/scripts/_local_common.sh"

print_usage() {
  cat <<EOF
vibe-local.sh：本地开发统一入口

用法：
  ./scripts/vibe-local.sh setup [--python-version 3.10] [--venv-dir /path/to/.venv]
  ./scripts/vibe-local.sh test
  ./scripts/vibe-local.sh ui [--workspace /path/to/workspace] [--port 8501]
  ./scripts/vibe-local.sh server [--workspace /path/to/workspace] [--port 8000]
  ./scripts/vibe-local.sh help

示例：
  ./scripts/vibe-local.sh setup
  ./scripts/vibe-local.sh setup --python-version 3.11
  ./scripts/vibe-local.sh ui --workspace /tmp/vibe-local-workspace --port 8511
  ./scripts/vibe-local.sh server --workspace /tmp/vibe-local-workspace --port 8011
  ./scripts/vibe-local.sh test

环境变量：
  VIBE_SERVER_PORT
  VIBE_UI_PORT
  VIBE_VENV_DIR
  VIBE_PYTHON_VERSION
  VIBE_WORKSPACE_DIR
  VIBE_APP_DIR
  VIBE_DOTENV_PATH
EOF
}

print_subcommand_help() {
  case "${1:-}" in
    setup)
      cat <<EOF
setup：初始化本地开发环境

可选参数：
  --python-version <版本>  指定 Python 版本，例如 3.10 / 3.11
  --venv-dir <目录>        指定虚拟环境目录
EOF
      ;;
    ui)
      cat <<EOF
ui：启动本地 Streamlit 界面

可选参数：
  --workspace, -w <目录>   指定工作区目录
  --port, -p <端口>        指定 UI 端口
EOF
      ;;
    server)
      cat <<EOF
server：启动本地 FastAPI 与 MCP SSE 服务

可选参数：
  --workspace, -w <目录>   指定工作区目录
  --port, -p <端口>        指定服务端口
EOF
      ;;
    test)
      cat <<EOF
test：运行核心回归测试

该命令当前不需要额外参数。
EOF
      ;;
  esac
}

COMMAND="${1:-help}"
shift || true

WORKSPACE_DIR=""
PORT=""
PYTHON_VERSION=""
VENV_DIR=""

parse_common_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --workspace|-w)
        if [[ $# -lt 2 ]]; then
          echo "缺少参数值：$1" >&2
          exit 1
        fi
        WORKSPACE_DIR="$2"
        shift 2
        ;;
      --port|-p)
        if [[ $# -lt 2 ]]; then
          echo "缺少参数值：$1" >&2
          exit 1
        fi
        PORT="$2"
        shift 2
        ;;
      --python-version)
        if [[ $# -lt 2 ]]; then
          echo "缺少参数值：$1" >&2
          exit 1
        fi
        PYTHON_VERSION="$2"
        shift 2
        ;;
      --venv-dir)
        if [[ $# -lt 2 ]]; then
          echo "缺少参数值：$1" >&2
          exit 1
        fi
        VENV_DIR="$2"
        shift 2
        ;;
      help|-h|--help)
        print_subcommand_help "${COMMAND}"
        exit 0
        ;;
      *)
        if [[ -z "${WORKSPACE_DIR}" && "${COMMAND}" =~ ^(ui|server)$ ]]; then
          WORKSPACE_DIR="$1"
          shift
        else
          echo "不支持的参数：$1" >&2
          print_subcommand_help "${COMMAND}" >&2
          exit 1
        fi
        ;;
    esac
  done
}

# 统一入口只负责命令分发，具体逻辑仍复用各自的细分脚本，避免重复维护。
case "${COMMAND}" in
  setup)
    parse_common_args "$@"
    if [[ -n "${PYTHON_VERSION}" ]]; then
      export VIBE_PYTHON_VERSION="${PYTHON_VERSION}"
    fi
    if [[ -n "${VENV_DIR}" ]]; then
      export VIBE_VENV_DIR="${VENV_DIR}"
    fi
    exec "${REPO_ROOT}/scripts/vibe-local-setup.sh"
    ;;
  test)
    parse_common_args "$@"
    exec "${REPO_ROOT}/scripts/vibe-local-test.sh"
    ;;
  ui)
    parse_common_args "$@"
    if [[ -n "${PORT}" ]]; then
      export VIBE_UI_PORT="${PORT}"
    fi
    exec "${REPO_ROOT}/scripts/vibe-local-ui.sh" "${WORKSPACE_DIR}"
    ;;
  server)
    parse_common_args "$@"
    if [[ -n "${PORT}" ]]; then
      export VIBE_SERVER_PORT="${PORT}"
    fi
    exec "${REPO_ROOT}/scripts/vibe-local-server.sh" "${WORKSPACE_DIR}"
    ;;
  help|-h|--help)
    print_usage
    ;;
  *)
    echo "未知命令: ${COMMAND}" >&2
    echo >&2
    print_usage >&2
    exit 1
    ;;
esac
