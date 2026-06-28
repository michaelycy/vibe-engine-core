# 🧠 Vibe-Engine: 需求驱动的 Vibe Coding 全生命周期闭环系统

> **"In the Vibe Coding era, a well-defined specification is the only source of truth."**
> 在氛围编程（Vibe Coding）时代，清晰的软件规约（Spec）才是唯一的真理源泉。人类掌控品味与意图，AI 织造代码与技术细节。

---

## 🌆 项目背景与行业痛点

### 什么是 Vibe Coding？

随着 **Claude Code**、**Cursor (Composer)** 等下一代 AI 编程工具的爆发，软件开发进入了 **Vibe Coding（氛围编程）** 时代。人类开发者不再需要逐行编写样板代码，只需向 AI 描述意图、调整代码“氛围”，AI 即可在几秒钟内完成多文件的并发编写、编译与测试。

### 🚨 核心痛点：氛围编程的“混乱陷阱”

尽管 AI 让单次 Coding 的速度提升了 10 倍，但在实际的**工程全生命周期（需求 -> 开发 -> 测试 -> 部署 -> 维护）**中，纯靠“感觉（Vibe）”编程很快会引发灾难性的工程危机：

1. **上下文窗口污染 (Context Pollution)**：随着项目历史越来越长，直接把几万行的 PRD（需求文档）和历史代码直接塞给 AI，会导致大模型**注意力分散**、胡思乱想，写出严重破坏既有逻辑的代码。
2. **天价 Token 账单 (Skyrocketing Token Cost)**：盲目让 Claude Code 在整个本地库乱搜，每次对话都要重复吃下巨大的、无关的代码和历史垃圾信息，导致 **Token 消耗按次指数级叠加**。
3. **“能跑就行”的质量黑盒 (Black-box Quality)**：Vibe Coding 极其容易导致开发者忽略单元测试和系统架构规约，系统在短期内堆积出大量无法维护的“AI 屎山代码”。
4. **环境配置地狱 (Environment Hell)**：团队协同中，为了配置 AI 专属的工作流、本地向量库和 RAG 脚本，每个人都要在本地重复配置复杂的 Python / AI 依赖环境。

---

## 💡 核心设计思路：Spec-Driven & Zero-Token RAG

`Vibe-Engine` 是一套**以需求为驱动、封装在 Docker 容器内的 AI 工作流引擎**。它通过构建 **“本地轻量化需求图谱”** 和 **“0 Token 消耗的本地向量库”**，完美打通了从需求下发到代码生成的全闭环。

### ⚙️ 核心架构逻辑：逻辑在容器，数据在项目

- **计算与算法隔离**：所有的 Python 依赖、本地嵌入模型（`BAAI/bge-small-zh-v1.5`，更适合中文语义检索）、统一后端 API 以及 MCP（模型上下文协议）服务，全部完美封装在 **Docker 镜像** 中，一键启动，即用即走。
- **数据在本地留痕**：所有的原子需求单（Tickets）、系统全局真理源文档（`system_spec.md`）以及 ChromaDB 向量数据库，**全部留存在你本地的业务项目目录中**，完美合入 Git 版本控制，团队成员完全同步。

---

## 🎨 3.0 完全版核心功能模块

项目通过一个统一的 Docker 镜像，对外提供三种互补的无感工作流模态：

- **🌐 模态一：Streamlit 可视化看板 (`vibe ui`)**
  提供极简的 Web 界面。人类可以在网页上用大白话下发原子需求（Ticket）、在线修正系统全局规约（Spec）。**完全运行在本地，0 Token 消耗**。
- **🔍 模态二：精准上下文打包器 (`vibe assemble <id>`)**
  利用本地免费的向量模型进行语义关联计算。当你要做 `TICKET-001` 时，它会从向量库瞬间捞取与之相关的全局功能模块章节，强行合并输出最高精度的 `.vibe/CURRENT_CONTEXT.md`。
- **🤖 模态三：长驻 MCP SSE 服务 (`vibe start-server`)**
  在项目后台启动标准的 Anthropic MCP（模型上下文协议）网络服务器。**Claude Code 等原生工具可以无感识别并直接自主调度 `Vibe-Engine`**。
- **🧩 模态四：结构化需求同步工具链**
  大模型不仅可以读取上下文，还可以将提炼出的结构化需求写回系统内部，包括创建 Ticket、提出 Spec 更新提案、列出待审核提案、应用提案并同步向量索引。

## 🔄 完整流程图

### 1. 业务闭环流程

```mermaid
flowchart TD
    A[开发者进入任意业务项目根目录] --> B{选择使用方式}

    B --> C[vibe ui]
    B --> D[vibe assemble TICKET-XXX]
    B --> E[vibe start-server]

    C --> C1[Docker 启动 UI 容器]
    C1 --> C2[自动初始化 .vibe 目录]
    C2 --> C3[创建 system_spec.md / tickets / vector_db]
    C3 --> C4[浏览器访问 Vibe Control Center]
    C4 --> C5[创建或编辑 Ticket]
    C4 --> C6[编辑系统规约 Spec]
    C6 --> C7[触发 init-db 重建向量索引]
    C5 --> F[形成活动需求单]

    D --> D1[CLI 读取活动 Ticket]
    D1 --> D2{本地向量库是否已有索引}
    D2 -->|没有| D3[从 system_spec.md 切片并建立向量索引]
    D2 -->|已有| D4[直接检索]
    D3 --> D4[使用 BAAI/bge-small-zh-v1.5 做中文语义检索]
    D4 --> D5[匹配相关 Spec 片段]
    D5 --> D6[生成 .vibe/CURRENT_CONTEXT.md]
    D6 --> G[AI 工具读取 CURRENT_CONTEXT.md 开发]

    E --> E1[Docker 启动后端服务]
    E1 --> E2[暴露 HTTP API]
    E1 --> E3[暴露 MCP SSE 入口 /mcp/sse]
    E3 --> E4[Claude Code 连接 MCP]
    E4 --> E5[用户说 我想开始做 TICKET-XXX]
    E5 --> E6[Claude 调用 assemble_vibe_context]
    E6 --> D1
    E2 --> H[外部客户端调用 /api/init-db 或 /api/assemble]

    G --> I[功能开发完成]
    I --> J{是否归档 Ticket}
    J -->|是| K[vibe merge TICKET-XXX]
    K --> L[移动到 archived]
    L --> M[重新同步向量基线]
    J -->|否| N[继续迭代 Spec / Ticket / Context]

    style C fill:#bbdefb,color:#0d47a1
    style D fill:#c8e6c9,color:#1a5e20
    style E fill:#fff3e0,color:#e65100
    style D6 fill:#f3e5f5,color:#7b1fa2
    style E3 fill:#f3e5f5,color:#7b1fa2
    style K fill:#ffebee,color:#b71c1c
```

### 2. 系统执行流程

```mermaid
flowchart LR
    A[宿主机业务项目目录] --> B[Docker 容器]
    B --> C[entrypoint.sh]
    C -->|ui| D[vibe_ui.py]
    C -->|server| E[vibe_server.py]
    C -->|assemble / init-db / merge| F[vibe_core.py]

    D --> D1[Streamlit 控制台]
    D1 --> F

    E --> E1[FastAPI]
    E1 --> E2["/api/init-db"]
    E1 --> E3["/api/assemble"]
    E1 --> E4["/mcp/sse"]
    E4 --> E5[SseServerTransport]
    E5 --> E6[MCP Tool: assemble_vibe_context]
    E6 --> F

    F --> F1["读取 .vibe/system_spec.md"]
    F --> F2["读取 .vibe/tickets/active"]
    F --> F3["写入 .vibe/CURRENT_CONTEXT.md"]
    F --> F4["读写 .vibe/vector_db"]
    F1 --> G[按 ## 切分规约块]
    G --> H[ChromaDB PersistentClient]
    H --> I["BAAI/bge-small-zh-v1.5 embedding"]
    F2 --> J[加载 Ticket 文本]
    J --> K[向量检索相关 Spec]
    I --> K
    K --> F3

    style C fill:#fff3e0,color:#e65100
    style F fill:#c8e6c9,color:#1a5e20
    style E fill:#bbdefb,color:#0d47a1
    style E5 fill:#f3e5f5,color:#7b1fa2
    style H fill:#f3e5f5,color:#7b1fa2
```

---

## 📂 项目目录结构指引

### 1. 镜像构建项目结构 (vibe-engine-server)

```text
vibe-engine-server/          # 构建 Docker 镜像的工程目录
├── requirements.txt         # 核心 Python 依赖 (chromadb, streamlit, mcp 等)
├── .env.example             # 本地开发环境变量模板 (复制为 .env 后使用)
├── .gitignore               # 本地开发忽略规则 (.env / .venv 等)
├── Dockerfile               # 镜像打包配置文件 (暴露 8501 和 8000 端口)
├── entrypoint.sh            # 容器多模式调度与自动化无感初始化引导脚本
├── scripts/                 # 本地开发脚本
│   ├── vibe-local.sh        # 推荐的统一本地开发入口
│   ├── vibe-local-setup.sh  # 本地 Python 3.10 虚拟环境初始化
│   ├── vibe-local-server.sh # 本地启动 FastAPI + MCP SSE
│   ├── vibe-local-ui.sh     # 本地启动 Streamlit UI
│   └── vibe-local-test.sh   # 本地运行核心回归测试
├── tests/                   # 核心主链路回归测试
│   └── test_core_flows.py   # unittest 测试：索引、上下文、Ticket、Spec 提案
├── docs/                    # 项目文档目录
│   ├── architecture.md      # 架构说明、模块边界与调用链
│   └── mcp-requirement-sync-plan.md # 需求同步工具链实施记录
├── runtime_bootstrap.py     # 统一运行时引导层 (负责 workspace 切换和模块加载)
├── vibe_core.py             # 兼容入口与 CLI 分发层 (对外保留稳定命令入口)
├── core/                    # 核心业务包 (推荐后续维护主要聚焦这里)
│   ├── config.py            # 目录布局、模型和常量配置
│   ├── common.py            # 通用工具函数
│   ├── metadata.py          # index/context 元数据维护
│   ├── workspace.py         # `.vibe` 工作区初始化
│   ├── indexing.py          # Spec 切片与向量索引
│   ├── context.py           # CURRENT_CONTEXT 组装
│   ├── tickets.py           # Ticket 创建与归档
│   └── specs.py             # Spec 提案、审核与应用
├── vibe_server.py           # 统一后端服务 (集成 Client API 与 MCP SSE 接口)
└── vibe_ui.py               # 可视化看板前端 (使用 Streamlit 编写)
```

### 2. 接入后的目标业务项目结构 (Your-App-Project)

```text
my-awesome-app/              # 你的任意语言业务项目根目录
├── .vibe/                   # 【自动生成】本地数据中枢
│   ├── .gitignore           # 【建议提交】忽略运行时生成物，只保留真理源和过程资产
│   ├── system_spec.md       # 【建议提交】全局系统架构与功能规约文档
│   ├── CURRENT_CONTEXT.md   # 【建议忽略】自动生成的热上下文文件，供 AI 开发工具直接读取
│   ├── vector_db/           # 【建议忽略】ChromaDB 本地索引缓存，可随时重建
│   ├── meta/                # 【建议提交】系统运行与索引元数据
│   │   ├── index_state.json # 记录模型、索引版本、最近同步时间和规约哈希
│   │   └── context_state.json # 【建议忽略】记录最近一次 assemble 的 Ticket 与上下文摘要
│   ├── spec_proposals/      # 【建议提交】由大模型或人工产生的待审核规约变更
│   │   ├── pending/         # 待确认、待应用的 Spec 提案
│   │   └── applied/         # 已应用并归档的 Spec 提案
│   └── tickets/             # 【建议提交】原子需求池
│       ├── active/          # 正在进行中或待开发的 Ticket 需求单
│       └── archived/        # 已开发测试通过并上线归档的 Ticket
└── src/                     # 你原本的业务代码目录
```

> 推荐的 `.vibe/.gitignore` 内容：
>
> ```gitignore
> CURRENT_CONTEXT.md
> vector_db/
> meta/context_state.json
> ```
>
> 建议纳入 Git 的内容：
>
> - `system_spec.md`
> - `meta/index_state.json`
> - `tickets/active`
> - `tickets/archived`
> - `spec_proposals/pending`
> - `spec_proposals/applied`
>
> 建议忽略的内容：
>
> - `CURRENT_CONTEXT.md`
> - `vector_db/`
> - `meta/context_state.json`

---

## 🚀 5分钟极速上手指南

### 1. 选择运行方式

当前版本同时支持两种运行方式：

- **方式 A：Docker 标准运行**
  - 适合交付、容器化部署、与 README 既有 `vibe` 命令保持一致的场景
- **方式 B：本地直跑**
  - 适合日常开发、联调、快速验证，不需要先启动 Docker

> 说明：
>
> - Docker 仍然是推荐的标准交付方式。
> - 本地直跑已经验证可用，但前提是本地 Python 版本需要 `>= 3.10`。

### 2. Docker 方式：构建镜像

克隆本项目后，在 `vibe-engine-server` 目录下执行构建：

```bash
docker build -t vibe-agent:3.0 .
```

说明：

- 当前根目录 `.env` 主要服务于本地脚本 `./scripts/vibe-local.sh`
- Docker 镜像不会把根目录 `.env` 打包进镜像，因此当前不需要因为 `.env` 管理而修改 `Dockerfile`
- 目前容器运行仍沿用固定约定：工作区为 `/workspace`，服务端口为 `8000`，UI 端口为 `8501`
- 如果未来希望 Docker 也完整消费 `.env`，优先应调整 `entrypoint.sh` 与宿主机启动命令，而不是把 `.env` 烘焙进镜像

### 3. Docker 方式：配置本地 Shell 全局命令

打开你电脑的终端配置文件（如 Mac 用户运行 `nano ~/.zshrc`），在最底部加上以下便捷函数：

```bash
vibe() {
    if [ "\$1" = "ui" ]; then
        echo "🌐 正在为您开启 Web 可视化看板，请在浏览器访问 http://localhost:8501"
        docker run --rm -v "\$(pwd)":/workspace -p 8501:8501 vibe-agent:3.0 ui
    elif [ "\$1" = "start-server" ]; then
        echo "🤖 后台服务正在启动，对外提供 API 和 MCP SSE 服务..."
        docker run -d --name vibe-service-pod -v "\$(pwd)":/workspace -p 8000:8000 vibe-agent:3.0 server
    elif [ "\$1" = "stop-server" ]; then
        docker stop vibe-service-pod && docker rm vibe-service-pod
    else
        docker run --rm -v "\$(pwd)":/workspace vibe-agent:3.0 "\$@"
    fi
}
```

保存退出后，在终端运行 `source ~/.zshrc`（或重启终端）激活该别名。

> 说明：
>
> - `vibe assemble TICKET-001` 这类命令依赖上面的 `else` 分支正确透传参数，请不要把 `"\$@"` 改写成 `"@"`。
> - `vibe stop-server` 仅用于停止名为 `vibe-service-pod` 的后台容器。

### 4. Docker 方式：三种完美的 Vibe Coding 开发体验

现在，切换到你的**任意现有代码项目文件夹下**，你可以：

- **体验 A：开箱即用的可视化控制台**
  终端输入 `vibe ui`。系统会自动在你的项目下初始化 `.vibe` 结构，并启动本地 Web 界面。随后请在浏览器手动访问 `http://localhost:8501`，直接在网页上创建你的第一个需求单。
- **体验 B：零代码侵入的“一键上下文打包”**
  在终端直接输入：
  ```bash
  vibe assemble TICKET-001
  ```
  引擎会在后台自动查找需求、检索本地向量库，并在当前目录下吐出一个极度干净、精准的 `.vibe/CURRENT_CONTEXT.md`。直接在 **Cursor / VS Code** 窗口中 `@` 这个文件，即可让 AI 极其精准且省钱地为你写出完美代码。
- **体验 C：与 Claude Code 无感人机协同 (MCP)**
  在项目下启动长驻服务：
  ```bash
  vibe start-server
  ```
  该服务会在 `http://localhost:8000` 提供普通 HTTP API，并通过 `/mcp/sse` 暴露 MCP SSE 入口。当前实现已适配新版 `mcp` Python 包，内部使用 SSE transport 接入。
  然后让你的 **Claude Code CLI** 连接此容器服务：
  ```bash
  claude mcp add vibe-engine -- http://localhost:8000/mcp/sse
  ```
  在这之后，你只需对 Claude Code 说一句：_“我想开始做 TICKET-001”_。Claude 就会**自主跨边界调用** Docker 内的需求图谱引擎，自动为你整理上下文，享受完美的规约驱动闭环。

### 5. 本地直跑方式

如果你不想启动 Docker，也可以直接在本机运行核心服务。

本地直跑前提：

- Python 版本 `>= 3.10`
- 已安装项目依赖

如果你的本机没有现成的 `python3.10` / `python3.11`，推荐直接使用 `uv` 创建虚拟环境：

```bash
cd /Users/muzhaoyang/Projects/vibe-engine-server
cp .env.example .env
./scripts/vibe-local.sh setup
```

推荐优先使用统一入口脚本：

- `./scripts/vibe-local.sh setup`
- `./scripts/vibe-local.sh ui`
- `./scripts/vibe-local.sh server`
- `./scripts/vibe-local.sh test`

统一入口现在支持更明确的命令行参数：

- `--workspace` / `-w`
- `--port` / `-p`
- `--python-version`
- `--venv-dir`

这层统一入口只是做命令分发，底层仍然复用 `vibe-local-setup.sh`、`vibe-local-ui.sh`、`vibe-local-server.sh` 和 `vibe-local-test.sh`，方便后续维护时统一保留清晰的职责边界。

推荐把本地配置沉淀到项目根目录的 `.env` 文件中，而不是每次临时 `export`。当前脚本会在启动时自动加载根目录 `.env`，适合保存端口、Python 版本、默认工作区等本地开发配置。

一个典型的 `.env` 示例：

```bash
VIBE_PYTHON_VERSION=3.10
VIBE_SERVER_PORT=8000
VIBE_UI_PORT=8501
# VIBE_WORKSPACE_DIR=/path/to/your-app
# VIBE_VENV_DIR=/Users/your-name/Projects/vibe-engine-server/.venv
# VIBE_APP_DIR=/Users/your-name/Projects/vibe-engine-server
# VIBE_DOTENV_PATH=/Users/your-name/Projects/vibe-engine-server/.env
```

如果你更习惯把参数沉淀到 `.env`，建议优先维护这几个字段：

- `VIBE_PYTHON_VERSION`
- `VIBE_VENV_DIR`
- `VIBE_SERVER_PORT`
- `VIBE_UI_PORT`
- `VIBE_WORKSPACE_DIR`

如果你希望把 `.vibe/` 数据直接落在当前仓库目录，可在仓库根目录执行：

```bash
./scripts/vibe-local.sh server
```

```bash
./scripts/vibe-local.sh ui
```

```bash
./scripts/vibe-local.sh test
```

如果你希望把 `.vibe/` 数据写入某个业务项目目录，推荐在该业务项目目录执行：

```bash
/path/to/vibe-engine-server/scripts/vibe-local.sh server --workspace .
```

```bash
/path/to/vibe-engine-server/scripts/vibe-local.sh ui --workspace .
```

补充说明：

- 当前 shell 所在目录会被视为工作区目录，并在其中创建 `.vibe/`
- 根目录 `.env` 会被自动加载；适合保存端口和本地路径配置
- 如果显式传入的工作区目录不存在，脚本会先自动创建该目录
- 脚本也支持直接传入任意工作区目录参数，例如：

```bash
./scripts/vibe-local.sh server --workspace /tmp/vibe-local-workspace --port 8011
./scripts/vibe-local.sh ui --workspace /tmp/vibe-local-workspace --port 8511
```

- `setup` 也支持显式参数，例如：

```bash
./scripts/vibe-local.sh setup --python-version 3.11 --venv-dir /tmp/vibe-venv
```

- 也可以通过环境变量显式指定：

```bash
export VIBE_WORKSPACE_DIR=/path/to/your-app
export VIBE_APP_DIR=/path/to/vibe-engine-server
```

- 可选环境变量：
  - `VIBE_SERVER_PORT`
  - `VIBE_UI_PORT`
  - `VIBE_VENV_DIR`
  - `VIBE_PYTHON_VERSION`
  - `VIBE_DOTENV_PATH`
- 环境变量覆盖优先级：
  - 命令行参数优先于 `.env`
  - 显式导出的环境变量优先于 `.env`
- 首次本地启动会下载 `BAAI/bge-small-zh-v1.5` 模型
- 未配置 `HF_TOKEN` 时可能会看到 Hugging Face 的未认证提示，但不影响运行
- `streamlit` 必须通过 `streamlit run` 启动；不要用 `python vibe_ui.py` 代替

### 6. 智能需求同步工具链

当前版本已经内置一套较完整的 MCP/HTTP 需求同步能力，大模型可以将提炼出的结构化结果直接写回 `.vibe` 数据中枢：

- `create_vibe_ticket`
  - 创建 `.vibe/tickets/active` 下的结构化需求单
- `propose_spec_update`
  - 创建 `.vibe/spec_proposals/pending` 下的规约变更提案
- `list_spec_proposals`
  - 列出当前待确认的 Spec 提案
- `apply_spec_update`
  - 将指定提案应用到 `.vibe/system_spec.md` 并可选自动重建索引
- `sync_vibe_context_index`
  - 手动同步当前规约到向量数据库
- `assemble_vibe_context`
  - 基于 Ticket 重新组装 `.vibe/CURRENT_CONTEXT.md`

推荐工作流如下：

1. 用户先与大模型讨论需求。
2. 大模型调用 `create_vibe_ticket` 将结构化需求写入本地。
3. 若识别出系统级规则变化，再调用 `propose_spec_update` 创建规约提案。
4. 人工或 UI 审核提案后，调用 `apply_spec_update` 应用到真理源。
5. 调用 `sync_vibe_context_index` 同步向量索引。
6. 最后调用 `assemble_vibe_context` 生成可直接用于开发的上下文文件。

除 MCP 外，服务也暴露了对应的 HTTP API：

```text
POST /api/tickets/create
GET  /api/spec/proposals
POST /api/spec/proposals/create
POST /api/spec/proposals/apply
POST /api/sync-index
POST /api/assemble
POST /api/init-db
```

### 7. 运行核心测试

当前仓库已经内置一组基于标准库 `unittest` 的核心回归测试，覆盖以下主链路：

- `sync_index_result`
- `assemble_context_result`
- `create_ticket_result`
- `apply_spec_update_result`

在 `vibe-engine-server` 根目录执行：

```bash
python3 -m unittest discover -s tests -v
```

这组测试会使用临时目录和 mock 隔离 `.vibe` 工作区、ChromaDB 与 embedding 依赖，因此可以直接在本地快速执行，不会污染真实业务项目数据。

### 8. 当前默认模型说明

当前版本默认使用本地嵌入模型：

```text
BAAI/bge-small-zh-v1.5
```

该模型相较于通用英文向量模型更适合中文语义检索，因此更适合本项目中以中文 Ticket 和中文系统规约为主的使用场景。

首次执行 `vibe ui`、`vibe assemble ...` 或 `vibe start-server` 时，如果本地还没有缓存该模型，容器可能会先下载模型文件，因此首次启动会比后续启动更慢一些。

---

## 🛡️ 开源协议与后续演进

本项目基于 MIT 协议开源。在未来的 4.0 版本中，我们计划引入：

- `Git Hooks 集成`：在本地代码 `git commit` 时，自动触发 `vibe merge`，实现无感的需求线上合并与基线重构。
- `非对称交叉审计`：在测试环节引入独立的测试 Agent 容器，对开发代码进行交叉博弈审计。
