from typing import Any

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field
from starlette.responses import Response
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from runtime_bootstrap import load_vibe_core

vibe_core = load_vibe_core()

app = FastAPI(title="Vibe Agent Server")


# ----------------------------------------------------------------
# 1. 传统 Client HTTP API 接口
# ----------------------------------------------------------------
# 这些请求模型同时服务于 HTTP API 和 MCP tool schema，对外暴露的字段尽量保持一致。
class TicketRequest(BaseModel):
    ticket_id: str


class CreateTicketRequest(BaseModel):
    ticket_id: str | None = None
    title: str
    module: str | None = None
    background: str | None = None
    acceptance_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    priority: str | None = None
    tags: list[str] = Field(default_factory=list)
    source_summary: str | None = None
    auto_sync: bool = True
    auto_assemble: bool = False


class SpecSectionRequest(BaseModel):
    heading: str
    content: str


class SpecProposalRequest(BaseModel):
    proposal_id: str | None = None
    title: str
    module: str | None = None
    summary: str | None = None
    rationale: str | None = None
    source_ticket_id: str | None = None
    source_summary: str | None = None
    content: str | None = None
    sections: list[SpecSectionRequest] = Field(default_factory=list)


class ApplySpecProposalRequest(BaseModel):
    proposal_id: str
    sync_after_apply: bool = True


# 统一 API 返回结构，避免不同接口各自拼装 status/message/data。
def api_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "success" if result.get("success") else "error",
        "message": result.get("message", ""),
        "data": {k: v for k, v in result.items() if k not in {"success", "message"}},
    }


# MCP 返回纯文本内容，这里把结构化结果压平，方便模型直接读取和继续决策。
def tool_result_text(title: str, result: dict[str, Any]) -> list[TextContent]:
    lines = [f"【Vibe 引擎消息】{title}: {result.get('message', '')}"]
    data = {k: v for k, v in result.items() if k not in {"success", "message"}}
    for key, value in data.items():
        lines.append(f"- {key}: {value}")
    return [TextContent(type="text", text="\n".join(lines))]


@app.post("/api/init-db")
def api_init_db():
    return api_result(vibe_core.sync_index_result())


@app.post("/api/sync-index")
def api_sync_index():
    return api_result(vibe_core.sync_index_result())


@app.post("/api/assemble")
def api_assemble(req: TicketRequest):
    return api_result(vibe_core.assemble_context_result(req.ticket_id))


@app.post("/api/tickets/create")
def api_create_ticket(req: CreateTicketRequest):
    return api_result(vibe_core.create_ticket_result(req.model_dump()))


@app.get("/api/spec/proposals")
def api_list_spec_proposals():
    return api_result(vibe_core.list_spec_proposals_result())


@app.post("/api/spec/proposals/create")
def api_create_spec_proposal(req: SpecProposalRequest):
    return api_result(vibe_core.propose_spec_update_result(req.model_dump()))


@app.post("/api/spec/proposals/apply")
def api_apply_spec_proposal(req: ApplySpecProposalRequest):
    return api_result(
        vibe_core.apply_spec_update_result(
            req.proposal_id, sync_after_apply=req.sync_after_apply
        )
    )


# ----------------------------------------------------------------
# 2. 对外暴露的扩展：Anthropic 官方 MCP SSE 服务
# ----------------------------------------------------------------
# 所有 MCP tools 都收敛到 `vibe_core`，这里仅承担协议层适配和参数分发。
mcp_server = Server("vibe-engine-mcp")


@mcp_server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """向大模型宣告本系统拥有的原子工具能力"""
    return [
        Tool(
            name="assemble_vibe_context",
            description="当用户要求开发某个原子需求 Ticket 时调用。本工具会利用本地向量数据库动态捞取历史关联规约，并全自动打包输出最高精度的 `.vibe/CURRENT_CONTEXT.md` 供你下一步编程时读取。",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "原子需求单的ID，例如 TICKET-001",
                    }
                },
                "required": ["ticket_id"],
            },
        ),
        Tool(
            name="create_vibe_ticket",
            description="将大模型整理出的结构化需求写入 `.vibe/tickets/active`，并可选自动同步索引与自动生成 CURRENT_CONTEXT。",
            inputSchema={
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "string"},
                    "title": {"type": "string", "description": "需求标题"},
                    "module": {"type": "string"},
                    "background": {"type": "string"},
                    "acceptance_criteria": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "constraints": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "priority": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "source_summary": {"type": "string"},
                    "auto_sync": {"type": "boolean", "default": True},
                    "auto_assemble": {"type": "boolean", "default": False},
                },
                "required": ["title", "acceptance_criteria"],
            },
        ),
        Tool(
            name="propose_spec_update",
            description="将大模型总结出的系统规约变更写入 `.vibe/spec_proposals/pending`，作为待确认提案而非直接覆盖真理源。",
            inputSchema={
                "type": "object",
                "properties": {
                    "proposal_id": {"type": "string"},
                    "title": {"type": "string"},
                    "module": {"type": "string"},
                    "summary": {"type": "string"},
                    "rationale": {"type": "string"},
                    "source_ticket_id": {"type": "string"},
                    "source_summary": {"type": "string"},
                    "content": {"type": "string"},
                    "sections": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "heading": {"type": "string"},
                                "content": {"type": "string"},
                            },
                            "required": ["heading", "content"],
                        },
                    },
                },
                "required": ["title"],
            },
        ),
        Tool(
            name="list_spec_proposals",
            description="列出当前所有待确认的 Spec 提案，便于大模型或用户决定是否应用。",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="apply_spec_update",
            description="将指定的 Spec 提案合并进 `.vibe/system_spec.md`，并可选自动同步向量索引。",
            inputSchema={
                "type": "object",
                "properties": {
                    "proposal_id": {"type": "string"},
                    "sync_after_apply": {"type": "boolean", "default": True},
                },
                "required": ["proposal_id"],
            },
        ),
        Tool(
            name="sync_vibe_context_index",
            description="手动同步 `.vibe/system_spec.md` 到本地向量数据库。",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@mcp_server.call_tool()
async def handle_call_tool(name: str, arguments: dict | None) -> list[TextContent]:
    """大模型直接发起工具调用时的内部容器调度"""
    arguments = arguments or {}
    if name == "assemble_vibe_context":
        ticket_id = arguments.get("ticket_id")
        result = vibe_core.assemble_context_result(ticket_id)
        return tool_result_text(
            "上下文组装完成",
            result,
        )
    if name == "create_vibe_ticket":
        return tool_result_text(
            "需求单创建完成",
            vibe_core.create_ticket_result(arguments),
        )
    if name == "propose_spec_update":
        return tool_result_text(
            "Spec 提案创建完成",
            vibe_core.propose_spec_update_result(arguments),
        )
    if name == "list_spec_proposals":
        return tool_result_text(
            "Spec 提案列表",
            vibe_core.list_spec_proposals_result(),
        )
    if name == "apply_spec_update":
        proposal_id = arguments.get("proposal_id")
        sync_after_apply = arguments.get("sync_after_apply", True)
        return tool_result_text(
            "Spec 提案应用完成",
            vibe_core.apply_spec_update_result(
                proposal_id, sync_after_apply=sync_after_apply
            ),
        )
    if name == "sync_vibe_context_index":
        return tool_result_text(
            "索引同步完成",
            vibe_core.sync_index_result(),
        )
    raise ValueError(f"未知工具调用: {name}")


# 使用当前 mcp 版本提供的 SSE 传输层接入 FastAPI
sse_transport = SseServerTransport("/mcp/messages/")


@app.get("/mcp/sse")
async def handle_mcp_sse(request: Request) -> Response:
    """供大模型开发工具（如 Claude Code）长连接握手的标准 SSE 接口"""
    async with sse_transport.connect_sse(
        request.scope,
        request.receive,
        request._send,  # 当前 starlette/fapi 版本下可用的底层 ASGI send
    ) as streams:
        await mcp_server.run(
            streams[0],
            streams[1],
            mcp_server.create_initialization_options(),
        )
    return Response()


app.mount("/mcp/messages/", sse_transport.handle_post_message)
