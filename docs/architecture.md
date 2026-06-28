# Vibe Engine Architecture

## 目标

这份文档用于固定 `vibe-engine-server` 的当前模块边界、运行时约定和核心调用链，方便后续维护、重构和功能扩展。

## 总体分层

当前项目可以分为 5 层：

1. 运行时引导层
2. 兼容入口层
3. 核心业务层
4. 协议接入层
5. 界面交互层

```text
runtime_bootstrap.py   -> 运行时引导层
vibe_core.py           -> 兼容入口层
core/                  -> 核心业务层
vibe_server.py         -> 协议接入层
vibe_ui.py             -> 界面交互层
```

## 运行时约定

### 目录约定

- 容器工作目录为 `/app`
- 业务项目通过 volume 挂载到 `/workspace`
- 所有业务数据最终都写入宿主机项目下的 `.vibe/`

### 引导层

`runtime_bootstrap.py` 负责：

- 切换当前工作目录到 `/workspace`
- 将 `/app` 注入模块搜索路径
- 统一加载 `vibe_core`

这样 `vibe_server.py` 和 `vibe_ui.py` 不需要分别维护重复的运行时初始化逻辑。

## 核心业务包

`core/` 是现在的主要维护目标，业务能力按职责拆分如下。

### `core/config.py`

职责：

- 管理目录布局常量
- 管理嵌入模型配置
- 管理元数据文件路径和默认内容

适合放入这里的改动：

- 模型切换
- `.vibe/` 目录结构变更
- 索引 schema 版本升级

### `core/common.py`

职责：

- 放通用工具函数
- 不承载具体业务状态

当前包含：

- 时间格式化
- 统一结果结构
- JSON 写盘
- 文件哈希
- Markdown 切片
- 文件名清洗
- 递增 ID 生成

### `core/metadata.py`

职责：

- 维护系统运行元数据

当前维护两类元数据：

- `index_state.json`
  - 记录向量索引状态
  - 记录模型名、规约哈希、chunk 数量、同步时间
- `context_state.json`
  - 记录最近一次 `assemble`
  - 记录 ticket 来源、上下文文件哈希、关联 spec 数量

### `core/workspace.py`

职责：

- 初始化 `.vibe/` 工作区
- 补齐默认文件和目录
- 确保 `.gitignore`、元数据文件存在

这是所有业务入口的最底层前置步骤。

### `core/indexing.py`

职责：

- 提供 ChromaDB collection
- 执行 `system_spec.md` 切片
- 执行向量重建
- 更新 `index_state.json`

对外核心能力：

- `get_vector_collection()`
- `sync_index_result()`
- `cmd_init_db()`

### `core/context.py`

职责：

- 根据 Ticket 组装 `CURRENT_CONTEXT.md`
- 查询相关 Spec
- 更新 `context_state.json`

对外核心能力：

- `assemble_context_result()`
- `cmd_assemble()`

### `core/tickets.py`

职责：

- 创建 Ticket
- 归档 Ticket
- 生成 Ticket Markdown 格式

对外核心能力：

- `create_ticket_result()`
- `merge_ticket_result()`
- `cmd_create_ticket()`
- `cmd_merge()`

### `core/specs.py`

职责：

- 创建 Spec 提案
- 列出待审核提案
- 应用提案到 `system_spec.md`

对外核心能力：

- `propose_spec_update_result()`
- `list_spec_proposals_result()`
- `apply_spec_update_result()`

## 稳定公开接口

`core/__init__.py` 现在承担“稳定公开接口”职责。

推荐外部调用方式：

```python
from core import (
    ensure_workspace_structure,
    sync_index_result,
    assemble_context_result,
    create_ticket_result,
    propose_spec_update_result,
    list_spec_proposals_result,
    apply_spec_update_result,
)
```

不推荐直接依赖的内容：

- `core/common.py` 中的低层辅助函数
- `core/config.py` 中与内部实现强绑定的细节常量
- 某个子模块内部尚未声明为稳定接口的辅助函数

## 兼容层设计

`vibe_core.py` 目前保留的原因是：

- 兼容既有 CLI 调用
- 兼容 `entrypoint.sh` 的命令分发
- 兼容已有代码对 `vibe_core.py` 的引用

它现在应该被视为：

- 稳定入口
- 轻量分发层

而不再是业务主实现文件。

## 协议与界面层

### `vibe_server.py`

职责：

- 暴露 HTTP API
- 暴露 MCP SSE
- 负责协议适配和参数分发

原则：

- 不直接承载复杂业务逻辑
- 所有业务动作统一转调 `vibe_core` 或 `core`

### `vibe_ui.py`

职责：

- 提供 Streamlit 控制台
- 承担人工查看、编辑、审核的交互入口

原则：

- UI 不应维护独立的数据写入规则
- 所有核心写入逻辑应复用 `vibe_core` / `core`

## 关键调用链

### 1. 初始化链路

```text
entrypoint.sh
  -> runtime_bootstrap.py
  -> vibe_core / vibe_ui / vibe_server
  -> core.workspace.ensure_workspace_structure()
```

### 2. 索引同步链路

```text
system_spec.md
  -> core.indexing.sync_index_result()
  -> ChromaDB collection
  -> meta/index_state.json
```

### 3. 上下文组装链路

```text
tickets/active/*.md
  -> core.context.assemble_context_result()
  -> vector_db 检索相关 spec
  -> CURRENT_CONTEXT.md
  -> meta/context_state.json
```

### 4. Spec 提案应用链路

```text
spec_proposals/pending/*.md
  -> core.specs.apply_spec_update_result()
  -> system_spec.md
  -> spec_proposals/applied/*.md
  -> sync_index_result()
```

## Docker 相关影响

由于核心实现已经从单文件拆成包，镜像构建时必须复制：

- `runtime_bootstrap.py`
- `core/`
- `vibe_core.py`
- `vibe_server.py`
- `vibe_ui.py`

如果后续继续新增入口层或核心模块，需要同步检查 `Dockerfile` 是否覆盖了新增文件。

## 后续演进建议

优先级较高的后续方向：

1. 给 `core/specs.py` 增加 `rejected/` 提案流转
2. 给 `core/tickets.py` 增加 `drafts/` 工作流
3. 为 MCP tools 增加更明确的错误码和机器可读返回
4. 为 `meta/` 增加 schema migration 策略
5. 为核心链路补自动化测试
