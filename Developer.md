# Vibe Engine Developer Guide

## 1. 文档目标

这份文档面向 `vibe-engine-server` 的后续维护者，沉淀当前版本已经明确的：

- 项目定位
- 架构分层
- 核心数据结构
- 关键调用链
- 开发约束
- 测试与验证方式
- 后续扩展建议

它不是用户使用说明，用户如何使用系统请优先参考 `README.md`；本文件重点回答的是：

- 代码应该改哪里
- 什么地方不能随便改
- 如何验证改动没有破坏主链路
- Docker、本地运行、测试之间的边界是什么

## 2. 项目定位

`Vibe-Engine` 是一个面向 AI 开发的上下文编排引擎，核心目标是通过：

- `Spec`
- `Ticket`
- 本地向量检索
- MCP

构建“需求沉淀 -> 规约同步 -> 上下文组装 -> AI 开发”的闭环。

当前系统的核心理念有两条：

1. `system_spec.md` 是全局真理源。
2. 向量库和上下文文件都是从真理源和 Ticket 推导出的派生资产。

因此，后续维护时必须区分：

- 真理源资产：应尽量稳定、可审计、可提交 Git
- 运行时产物：可重建、可忽略、不应反向成为真理源

## 3. 当前分层

当前代码结构可以稳定理解为 5 层：

```text
runtime_bootstrap.py   -> 运行时引导层
vibe_core.py           -> 兼容入口层
core/                  -> 核心业务层
vibe_server.py         -> 协议接入层
vibe_ui.py             -> 界面交互层
```

各层职责如下。

### 3.1 运行时引导层

文件：

- `runtime_bootstrap.py`

职责：

- 统一设置工作目录
- 统一注入模块搜索路径
- 统一延迟加载 `vibe_core`

当前约束：

- 容器内假定应用目录为 `/app`
- 容器内假定业务项目挂载目录为 `/workspace`

影响：

- `vibe_server.py`
- `vibe_ui.py`

目前都属于 Docker-first 入口。

也就是说：

- 核心能力可以本地直接验证
- UI 和 Server 入口当前更适合放在 Docker 中运行

### 3.2 兼容入口层

文件：

- `vibe_core.py`

职责：

- 保留既有 CLI 兼容入口
- 分发 `init-db` / `sync-index` / `assemble` / `merge`

设计原则：

- 它是“稳定入口”
- 它不是业务主实现

后续不要再把复杂业务逻辑重新塞回 `vibe_core.py`。

### 3.3 核心业务层

目录：

- `core/`

这是后续维护、测试、扩展的主战场。新增业务能力时，优先考虑是否应该落在 `core/` 中，再由 UI、HTTP API、MCP 去复用。

### 3.4 协议接入层

文件：

- `vibe_server.py`

职责：

- 暴露 HTTP API
- 暴露 MCP SSE 服务
- 做协议适配和参数分发

原则：

- 不承载复杂业务逻辑
- 不直接写多份业务规则
- 一切核心动作都应转调 `core` 或 `vibe_core`

### 3.5 界面交互层

文件：

- `vibe_ui.py`

职责：

- 提供 Streamlit 可视化控制台
- 作为人工创建 Ticket、编辑 Spec、审核 Proposal 的操作面板

原则：

- UI 不应维护独立写入格式
- UI 只调用核心能力，不重新实现核心能力

## 4. 核心模块职责

### 4.1 `core/config.py`

职责：

- 管理目录布局常量
- 管理嵌入模型配置
- 管理默认文件内容
- 管理元数据路径

当前关键约束：

- 向量模型统一使用 `BAAI/bge-small-zh-v1.5`
- `.vibe/` 是业务项目中的本地数据中枢

适合在这里修改的内容：

- 模型切换
- `.vibe/` 目录结构演进
- 索引 schema 版本升级

### 4.2 `core/common.py`

职责：

- 承载无状态通用工具函数

当前包含：

- 统一结果结构
- JSON 写盘
- 文件哈希
- Markdown 切片
- 文件名清洗
- 顺序 ID 生成

原则：

- 不在这里塞业务流程
- 不在这里维护需要跨模块共享的状态

### 4.3 `core/metadata.py`

职责：

- 维护运行元数据

当前元数据：

- `meta/index_state.json`
- `meta/context_state.json`

用途：

- 判断索引状态
- 判断上下文产物来自哪个 Ticket
- 排查模型切换、规约变更、上下文失效

### 4.4 `core/workspace.py`

职责：

- 初始化 `.vibe/` 工作区
- 补齐默认目录和基础文件
- 初始化元数据文件

原则：

- 所有核心入口在真正执行业务动作前都应该先保证 workspace 完整

### 4.5 `core/indexing.py`

职责：

- 提供 ChromaDB collection
- 对 `system_spec.md` 做切片
- 执行索引同步
- 更新 `index_state.json`

稳定能力：

- `get_vector_collection()`
- `sync_index_result()`
- `cmd_init_db()`

关键约束：

- `system_spec.md` 的内容是索引真理源
- 一旦 Spec 有变化，应触发 `sync_index_result()`

### 4.6 `core/context.py`

职责：

- 根据 Ticket 组装 `CURRENT_CONTEXT.md`
- 从本地向量库检索相关 Spec
- 更新 `context_state.json`

稳定能力：

- `assemble_context_result()`
- `cmd_assemble()`

关键约束：

- `CURRENT_CONTEXT.md` 是派生产物
- 不应被人工长期维护为真理源

### 4.7 `core/tickets.py`

职责：

- 创建 Ticket
- 归档 Ticket
- 生成 Ticket Markdown 格式

稳定能力：

- `create_ticket_result()`
- `merge_ticket_result()`
- `cmd_create_ticket()`
- `cmd_merge()`

关键约束：

- Ticket 是最稳定的“原子需求落盘格式”
- UI、HTTP API、MCP Tool 都应复用这套格式

### 4.8 `core/specs.py`

职责：

- 创建 Spec Proposal
- 列出待审核 Proposal
- 应用 Proposal 到 `system_spec.md`

稳定能力：

- `propose_spec_update_result()`
- `list_spec_proposals_result()`
- `apply_spec_update_result()`

关键约束：

- 不允许模型直接覆盖全局 `system_spec.md`
- 必须先进入 `spec_proposals/pending`
- 经审核后再应用到真理源

## 5. 稳定公开接口

推荐外部优先从 `core/__init__.py` 导入，而不是直接深入各子模块。

推荐方式：

```python
from core import (
    ensure_workspace_structure,
    sync_index_result,
    assemble_context_result,
    create_ticket_result,
    merge_ticket_result,
    propose_spec_update_result,
    list_spec_proposals_result,
    apply_spec_update_result,
)
```

不推荐直接依赖：

- 仅服务于内部实现的辅助函数
- 与底层目录结构强耦合的细节常量
- 尚未作为公开接口沉淀下来的内部拼装逻辑

## 6. `.vibe/` 数据结构约定

接入业务项目后，核心资产位于：

```text
.vibe/
├── .gitignore
├── system_spec.md
├── CURRENT_CONTEXT.md
├── vector_db/
├── meta/
│   ├── index_state.json
│   └── context_state.json
├── spec_proposals/
│   ├── pending/
│   └── applied/
└── tickets/
    ├── active/
    └── archived/
```

提交建议：

- 建议提交：
  - `system_spec.md`
  - `meta/index_state.json`
  - `tickets/active`
  - `tickets/archived`
  - `spec_proposals/pending`
  - `spec_proposals/applied`
- 建议忽略：
  - `CURRENT_CONTEXT.md`
  - `vector_db/`
  - `meta/context_state.json`

理由：

- `system_spec.md`、Ticket、Proposal 属于过程资产或真理源
- `CURRENT_CONTEXT.md` 和本地向量库都可以重建
- `context_state.json` 更偏运行态快照

## 7. 关键业务链路

### 7.1 索引同步链路

```text
system_spec.md
  -> parse_markdown_sections()
  -> sync_index_result()
  -> ChromaDB collection
  -> meta/index_state.json
```

触发时机：

- 初始化
- 手工修改 Spec 后
- 应用 Spec Proposal 后

### 7.2 上下文组装链路

```text
tickets/active/*.md
  -> assemble_context_result()
  -> vector_db 检索相关 spec
  -> CURRENT_CONTEXT.md
  -> meta/context_state.json
```

输出目标：

- 给 AI 工具直接读取的上下文文件

### 7.3 Ticket 链路

```text
create_ticket_result()
  -> tickets/active/*.md
  -> 可选 sync_index_result()
  -> 可选 assemble_context_result()
```

设计意图：

- 大模型提炼出的结构化需求可以直接沉淀为本地资产

### 7.4 Spec Proposal 链路

```text
propose_spec_update_result()
  -> spec_proposals/pending/*.md
  -> 人工或 UI 审核
  -> apply_spec_update_result()
  -> system_spec.md
  -> spec_proposals/applied/*.md
  -> sync_index_result()
```

设计意图：

- 防止模型直接改写真理源
- 保证规约更新可审核、可追踪、可回滚分析

## 8. MCP / HTTP 能力边界

当前服务层已经提供一套较完整的需求同步工具链。

HTTP API：

- `POST /api/init-db`
- `POST /api/sync-index`
- `POST /api/assemble`
- `POST /api/tickets/create`
- `GET /api/spec/proposals`
- `POST /api/spec/proposals/create`
- `POST /api/spec/proposals/apply`

MCP Tools：

- `assemble_vibe_context`
- `create_vibe_ticket`
- `propose_spec_update`
- `list_spec_proposals`
- `apply_spec_update`
- `sync_vibe_context_index`

原则：

- HTTP 和 MCP 应复用同一套核心能力
- 协议层只做 schema、格式和返回转换

## 9. 运行时约束

### 9.1 当前支持 Docker / 本地双模式

当前运行时已经同时支持两种模式：

- Docker 模式
- 本地开发模式

运行时解析规则如下：

1. 优先读取环境变量 `VIBE_WORKSPACE_DIR` 与 `VIBE_APP_DIR`
2. 如果检测到容器目录存在，则回退到 `/workspace` 与 `/app`
3. 如果不在容器内，则回退到：
   - `workspace_dir = 当前 shell 工作目录`
   - `app_dir = 当前项目源码目录`

因此当前结论是：

- Docker 仍然是标准交付方式
- 本地开发与本地联调已经可用

### 9.2 本地运行前提

本地运行的前提条件：

- Python 版本建议为 `>= 3.10`
- 需要先安装 `requirements.txt`

本轮真实验证发现：

- 当前机器默认 `python3` 为 `3.9.6`
- 该版本无法安装当前 `mcp` SDK

因此若本机没有 `python3.10` 或 `python3.11`，推荐直接使用 `uv` 创建环境：

```bash
cd /Users/muzhaoyang/Projects/vibe-engine-server
cp .env.example .env
./scripts/vibe-local.sh setup
```

说明：

- `mcp` 当前应使用 `mcp>=1.0.0,<2.0.0`
- 旧的 `mcp>=0.1.0` 声明会导致本地安装判断失真
- 当前脚本会自动加载项目根目录 `.env`
- 推荐把端口、Python 版本、默认工作区这类本地配置沉淀到 `.env`

### 9.3 本地可直接验证的范围

无需 Docker 也可以直接做的验证：

- `python3 -m unittest discover -s tests -v`
- `python3 vibe_core.py init-db`
- `python3 vibe_core.py assemble TICKET-001`
- 直接 import `core` 调用核心函数
- 直接本地启动 `uvicorn`
- 直接本地启动 `streamlit`

适合本地直跑的场景：

- 核心逻辑开发
- 单元测试
- 快速 smoke test
- HTTP API 联调
- UI 页面联调

### 9.4 本地启动命令

当前仓库已经补充了一组本地开发脚本：

- `scripts/vibe-local.sh`
- `scripts/vibe-local-setup.sh`
- `scripts/vibe-local-server.sh`
- `scripts/vibe-local-ui.sh`
- `scripts/vibe-local-test.sh`

推荐优先使用 `scripts/vibe-local.sh` 作为统一入口。
这样做的原因是：

- 使用方式更短、更稳定
- 对外入口统一，便于 README 教学
- 内部仍然保留细分脚本，便于各职责独立维护
- 支持显式参数，便于后续继续扩展成正式 CLI

推荐搭配项目根目录 `.env` 使用，例如：

```bash
VIBE_PYTHON_VERSION=3.10
VIBE_SERVER_PORT=8000
VIBE_UI_PORT=8501
# VIBE_WORKSPACE_DIR=/path/to/your-app
# VIBE_VENV_DIR=/Users/your-name/Projects/vibe-engine-server/.venv
# VIBE_APP_DIR=/Users/your-name/Projects/vibe-engine-server
# VIBE_DOTENV_PATH=/Users/your-name/Projects/vibe-engine-server/.env
```

如果不想使用默认位置，也可以通过 `VIBE_DOTENV_PATH` 指向其他环境文件。

#### 方式 A：在仓库根目录直接启动

如果希望 `.vibe/` 数据直接落在当前仓库目录，可在项目根目录执行：

```bash
./scripts/vibe-local.sh server
```

```bash
./scripts/vibe-local.sh ui
```

```bash
./scripts/vibe-local.sh test
```

#### 方式 B：把任意业务项目目录作为工作区启动

如果希望把数据写入某个业务项目目录，推荐在业务项目目录执行：

```bash
/path/to/vibe-engine-server/scripts/vibe-local.sh server --workspace .
```

```bash
/path/to/vibe-engine-server/scripts/vibe-local.sh ui --workspace .
```

在这种模式下：

- 当前 shell 所在目录会被视为 `workspace_dir`
- `.vibe/` 会创建在业务项目目录下

脚本也支持显式传入目录：

```bash
./scripts/vibe-local.sh server --workspace /tmp/vibe-local-workspace --port 8011
./scripts/vibe-local.sh ui --workspace /tmp/vibe-local-workspace --port 8511
```

统一入口当前支持的显式参数：

- `setup --python-version <版本> --venv-dir <目录>`
- `ui --workspace <目录> --port <端口>`
- `server --workspace <目录> --port <端口>`
- `test` 当前无额外参数

如果需要显式指定目录，也可以使用：

```bash
export VIBE_WORKSPACE_DIR=/path/to/your-app
export VIBE_APP_DIR=/path/to/vibe-engine-server
```

如果需要调整脚本行为，也可以使用：

```bash
export VIBE_SERVER_PORT=8010
export VIBE_UI_PORT=8510
export VIBE_VENV_DIR=/custom/path/to/.venv
export VIBE_PYTHON_VERSION=3.11
```

当前脚本的配置优先级为：

- 命令行参数
- 显式导出的环境变量
- 项目根目录 `.env`
- 脚本默认值

### 9.5 本轮已修复的本地运行问题

本轮为了支持本地直跑，已经修复了以下问题：

1. `runtime_bootstrap.py` 写死 `/workspace` 与 `/app`
   - 现已改为：环境变量优先，Docker 路径次之，本地路径兜底
2. `vibe_core.py` 兼容层导出不完整
   - 现已补齐 UI / Server 所需的兼容 re-export
3. `requirements.txt` 中 `mcp` 版本声明过旧
   - 现已改为 `mcp>=1.0.0,<2.0.0`
4. 本地开发命令过长、重复、容易敲错
   - 现已收敛为 `scripts/` 下的固定入口脚本
5. 本地脚本入口过多，首次使用不容易记住
   - 现已新增 `scripts/vibe-local.sh` 作为统一分发入口
6. 本地端口和路径配置不便于沉淀
   - 现已支持自动加载项目根目录 `.env`
   - 并新增 `.env.example` 作为模板
7. 显式指定不存在的工作区目录时，脚本会直接失败
   - 现已改为：启动前自动创建工作区目录
8. 本地 CLI 只能依赖位置参数，表达不够清晰
   - 现已支持 `--workspace`、`--port`、`--python-version`、`--venv-dir`
9. 终端提示中存在英文说明，不符合当前使用习惯
   - 现已统一改为中文提示

### 9.5.1 Dockerfile 审核结论

针对新增的根目录 `.env` 管理，当前结论是：`Dockerfile` 暂时不需要修改。

原因如下：

- 当前 `.env` 只由本地脚本层自动加载
- `Dockerfile` 采用显式 `COPY`，并不会把根目录 `.env` 打入镜像
- 容器模式当前仍然明确约定 `/workspace`、`8000`、`8501`
- 若未来要让 Docker 也完整支持 `.env`，关键修改点应是 `entrypoint.sh` 和宿主机 `docker run` / Compose 层，而不是 `Dockerfile`

### 9.6 本轮真实验证结果

本轮在本地做过如下验证：

- `python3 -m unittest discover -s tests -v` 通过
- 使用 `uv` 创建 `Python 3.10` 虚拟环境成功安装依赖
- `import vibe_server` 成功
- `import vibe_ui` 成功
- `./scripts/vibe-local-setup.sh` 成功创建 `.venv`
- `./scripts/vibe-local.sh setup` 等价可用
- `./scripts/vibe-local-test.sh` 通过
- `./scripts/vibe-local.sh test` 等价可用
- `./scripts/vibe-local.sh help` 已统一输出中文帮助信息
- 根目录 `.env` 中的端口配置可被本地脚本自动读取
- 从外部工作目录启动 `uvicorn vibe_server:app --app-dir ...` 成功
- `./scripts/vibe-local-server.sh /tmp/vibe-local-workspace` 成功
- `./scripts/vibe-local.sh server /tmp/vibe-local-workspace` 等价可用
- `./scripts/vibe-local.sh server --workspace /tmp/vibe-local-workspace --port 8011` 可用
- 显式传入一个不存在的工作区目录时，脚本会自动创建后继续启动
- 请求 `GET /api/spec/proposals` 返回 `200`
- 从外部工作目录启动 `streamlit run ...` 成功输出本地访问地址
- `./scripts/vibe-local-ui.sh /tmp/vibe-local-workspace` 成功输出本地访问地址
- `./scripts/vibe-local.sh ui /tmp/vibe-local-workspace` 等价可用
- `./scripts/vibe-local.sh ui --workspace /tmp/vibe-local-workspace --port 8511` 可用

### 9.7 仍需注意的事项

- 首次本地启动会下载 `BAAI/bge-small-zh-v1.5` 模型，速度取决于网络
- 未配置 `HF_TOKEN` 时 Hugging Face 会给出未认证请求提示，但不影响运行
- `streamlit` 必须使用 `streamlit run` 启动；直接 `python -c "import vibe_ui"` 只适合做导入级验证，会出现 bare mode 警告
- 为避免历史上出现的文件监听问题，本地跑 `streamlit` 时依然建议加 `--server.fileWatcherType none`

## 10. 测试策略

当前项目已补充一组核心主链路回归测试：

- `tests/test_core_flows.py`

覆盖范围：

- `sync_index_result()`
- `assemble_context_result()`
- `create_ticket_result()`
- `apply_spec_update_result()`

执行方式：

```bash
python3 -m unittest discover -s tests -v
```

测试设计原则：

- 使用标准库 `unittest`
- 使用 `unittest.mock`
- 使用临时目录隔离 `.vibe/`
- 避免真实下载 embedding 模型
- 避免真实依赖 ChromaDB 成为测试不稳定源

为什么选择这套方案：

- 当前仓库没有现成 `pytest` 体系
- 核心目标是先稳定主链路回归验证能力
- 不希望为了测试再引入额外复杂度

## 11. 开发时的硬约束

### 11.1 真理源保护

最重要的约束之一：

- 不允许模型直接覆盖 `system_spec.md`
- 必须走 Proposal 流程

原因：

- 讨论过程中的临时结论不应直接污染全局规约
- 审核机制是长期维护稳定性的关键

### 11.2 索引同步一致性

只要下列资产发生变化，就需要考虑同步索引：

- `system_spec.md`
- 已应用的 Spec Proposal

否则：

- 向量检索结果可能与真理源不一致

### 11.3 UI / Server 不应复制业务规则

不要在这些文件里重复实现写盘逻辑：

- `vibe_ui.py`
- `vibe_server.py`

正确方式是：

- 让它们调用 `core` / `vibe_core`

### 11.4 修改结构时同步检查 Dockerfile

当前核心文件已经拆分，任何新增入口或新增核心目录后，都必须同步检查：

- `Dockerfile`
- `entrypoint.sh`

否则容器内运行会与本地代码不一致。

### 11.5 运行时产物与过程资产分离

需要保持边界清晰：

- 过程资产：可审计、可提交 Git
- 运行时产物：可忽略、可重建

不要把运行时产物重新纳入关键业务决策链。

## 12. 常见修改建议

### 12.1 如果要新增一个核心业务能力

推荐步骤：

1. 先落到 `core/` 中
2. 补充统一返回结构
3. 如涉及 `.vibe/` 结构变更，更新 `core/config.py` 和 `core/workspace.py`
4. 如涉及外部入口，接入 `vibe_server.py` / `vibe_ui.py`
5. 更新 `README.md`
6. 补充或更新测试

### 12.2 如果要新增一个 MCP Tool

推荐步骤：

1. 先确认核心能力是否已存在于 `core`
2. 在 `vibe_server.py` 中补 schema 和 tool 分发
3. 保持 HTTP 和 MCP 的语义一致
4. 更新 README 和相关开发文档

### 12.3 如果要调整 `.vibe/` 目录结构

务必同步检查：

- `core/config.py`
- `core/workspace.py`
- `README.md`
- `docs/architecture.md`
- 测试用例

如果目录结构变化会影响历史数据兼容性，还应考虑：

- schema version
- migration 策略

## 13. 已知局限

当前版本已经稳定可用，但仍有一些明确局限：

- `runtime_bootstrap.py` 仍偏 Docker-first
- 目前没有 `rejected/` proposal 流转
- 目前没有 `tickets/drafts/` 工作流
- MCP 返回仍以文本为主，机器可读错误码不够充分
- `meta/` 还没有正式 migration 机制

## 14. 后续优先建议

后续建议按优先级推进：

1. 让 `runtime_bootstrap.py` 支持本地 / Docker 双模式
2. 为 `core/specs.py` 增加 `rejected/` 流转
3. 为 `core/tickets.py` 增加 `drafts/` 阶段
4. 为 MCP / HTTP 返回增加更稳定的机器可读错误结构
5. 为 `meta/` 增加 schema migration 机制
6. 继续补协议层与 UI 层测试

## 15. 维护者快速检查清单

每次做完较大改动后，至少确认以下事项：

1. 核心能力是否仍然统一收敛在 `core/`
2. `system_spec.md` 是否仍被当作唯一真理源保护
3. Proposal 流程是否未被绕开
4. `.vibe/` 新增资产是否明确了“提交还是忽略”
5. `Dockerfile` 是否覆盖新增文件
6. `README.md` 和开发文档是否同步
7. `python3 -m unittest discover -s tests -v` 是否通过

---

如果后续继续演进，这份文档应优先保持为“工程维护视角”的说明，而不是重复 `README.md` 的用户教程。
