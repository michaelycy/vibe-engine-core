#!/bin/bash
set -e

if [ ! -d "/workspace" ]; then
  echo "❌ 错误: 请将本地项目目录挂载到容器的 /workspace 目录"
  exit 1
fi

cd /workspace

# 自动化初始化本地项目基础设施
if [ ! -d ".vibe" ]; then
  echo "📦 [Vibe Engine] 检测到新项目，正在初始化本地 .vibe 神经中枢..."
  mkdir -p .vibe/tickets/active .vibe/tickets/archived .vibe/vector_db .vibe/spec_proposals/pending .vibe/spec_proposals/applied .vibe/meta

  cat << 'EOF' > .vibe/.gitignore
CURRENT_CONTEXT.md
vector_db/
meta/context_state.json
EOF
  
  echo -e "# 全局系统规约 (System Spec)\n\n## 模块: 用户管理 (User)\n定义用户基本信息。" > .vibe/system_spec.md
  
  cat << 'EOF' > .vibe/tickets/active/TICKET-001_demo.md
# Ticket: TICKET-001 演示功能需求
- **Module**: User
- **Status**: Active

## 1. 业务背景
系统需要新增一个功能演示锚点。

## 2. 验收标准
Given 用户进入主页
When 点击右上角演示按钮
Then 系统应弹窗提示 "Vibe Coding 闭环成功！"
EOF
  echo "✨ 初始化完成！"
fi

# 根据命令参数分流服务
if [ "$1" = "ui" ]; then
  echo "🌐 [Vibe Engine] 正在为您启动本地可视化管理界面..."
  exec streamlit run /app/vibe_ui.py --server.address=0.0.0.0 --server.port=8501 --server.fileWatcherType none
elif [ "$1" = "server" ]; then
  echo "🤖 [Vibe Engine] 正在启动统一后端服务 (包含 Client API 和 MCP SSE 服务)..."
  exec uvicorn vibe_server:app --host 0.0.0.0 --port 8000 --app-dir /app
else
  # 兼容传统的纯命令行调用模式
  exec python /app/vibe_core.py "$@"
fi
