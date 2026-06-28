# MCP Requirement Sync Toolchain Plan

## 目标

为 `vibe-engine-server` 增加一套相对完整的需求同步工具链，使大模型可以：

1. 将对话中提炼出的结构化需求写入 `.vibe/tickets/active`
2. 将系统级规约变更写入 `.vibe/spec_proposals/pending`
3. 列出待处理的 Spec 提案
4. 将确认后的 Spec 提案合并进 `.vibe/system_spec.md`
5. 在写入或应用后自动触发向量索引同步
6. 继续复用现有 `assemble_vibe_context` 生成开发上下文

## 范围

### 核心层

- 扩展 `vibe_core.py`
- 新增目录自动初始化：
  - `.vibe/spec_proposals/pending`
  - `.vibe/spec_proposals/applied`
- 新增能力：
  - `create_ticket_result()`
  - `propose_spec_update_result()`
  - `list_spec_proposals_result()`
  - `apply_spec_update_result()`
  - `sync_index_result()`

### 服务层

- 扩展 `vibe_server.py`
- 新增 HTTP API：
  - `/api/tickets/create`
  - `/api/spec/proposals`
  - `/api/spec/proposals/create`
  - `/api/spec/proposals/apply`
  - `/api/sync-index`
- 新增 MCP tools：
  - `create_vibe_ticket`
  - `propose_spec_update`
  - `list_spec_proposals`
  - `apply_spec_update`
  - `sync_vibe_context_index`

### 文档层

- 更新 `README.md`
- 补充新工具链的使用方式、推荐工作流、目录结构变化

## 执行步骤

1. 实现核心数据结构与文件写入逻辑
2. 实现 Spec proposal 的落盘与应用逻辑
3. 为 FastAPI 增加对应接口
4. 为 MCP SSE 增加工具声明与调用分发
5. 更新 README 使用说明
6. 通过 Docker 进行端到端验证

## 当前状态

- `已完成`: 核心层实现
- `已完成`: 服务层接口
- `已完成`: README 更新
- `已完成`: Docker 端到端验证
