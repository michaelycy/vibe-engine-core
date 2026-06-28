import os

from core.common import (
    find_markdown_file_by_id,
    format_bullet_section,
    make_result,
    next_sequential_id,
    normalize_lines,
    now_str,
    sanitize_filename,
    validate_resource_id,
)
from core.config import ARCHIVED_TICKETS_DIR, TICKETS_DIR
from core.indexing import sync_index_result
from core.workspace import ensure_workspace_structure


# Ticket 是最稳定的“需求落盘格式”，UI、HTTP API、MCP tools 都复用这套结构。
def build_ticket_markdown(payload, ticket_id):
    title = str(payload["title"]).strip()
    module = str(payload.get("module") or "未指定").strip()
    priority = str(payload.get("priority") or "Medium").strip()
    tags = normalize_lines(payload.get("tags"))
    background = str(payload.get("background") or "待补充").strip()
    acceptance_criteria = normalize_lines(payload.get("acceptance_criteria"))
    constraints = normalize_lines(payload.get("constraints"))
    source_summary = str(payload.get("source_summary") or "待补充").strip()

    lines = [
        f"# Ticket: {ticket_id} {title}",
        f"- **Module**: {module}",
        "- **Status**: Active",
        f"- **Priority**: {priority}",
        f"- **Created At**: {now_str()}",
    ]
    if tags:
        lines.append(f"- **Tags**: {', '.join(tags)}")
    lines.extend(
        [
            "",
            "## 1. 业务背景",
            background,
            "",
            format_bullet_section("2. 验收标准", acceptance_criteria, "- 待补充"),
            "",
            format_bullet_section("3. 约束条件", constraints, "- 暂无"),
            "",
            "## 4. 来源摘要",
            source_summary,
            "",
        ]
    )
    return "\n".join(lines)


# `create_ticket` 负责把大模型输出的结构化需求转成稳定的本地资产，并可串联后续动作。
def create_ticket_result(payload):
    ensure_workspace_structure()
    title = str(payload.get("title") or "").strip()
    acceptance_criteria = normalize_lines(payload.get("acceptance_criteria"))
    if not title:
        return make_result(False, "❌ 创建 Ticket 失败：缺少标题。")
    if not acceptance_criteria:
        return make_result(False, "❌ 创建 Ticket 失败：至少需要一条验收标准。")

    ticket_id = str(payload.get("ticket_id") or "").strip()
    if not ticket_id:
        ticket_id = next_sequential_id("TICKET", [TICKETS_DIR, ARCHIVED_TICKETS_DIR])
    else:
        valid, ticket_id_or_message = validate_resource_id(ticket_id, "Ticket ID")
        if not valid:
            return make_result(False, ticket_id_or_message)
        ticket_id = ticket_id_or_message
        if find_markdown_file_by_id(TICKETS_DIR, ticket_id) or find_markdown_file_by_id(
            ARCHIVED_TICKETS_DIR, ticket_id
        ):
            return make_result(False, f"❌ 创建 Ticket 失败：{ticket_id} 已存在。")

    file_name = f"{ticket_id}_{sanitize_filename(title)}.md"
    ticket_path = os.path.join(TICKETS_DIR, file_name)
    with open(ticket_path, "w", encoding="utf-8") as f:
        f.write(build_ticket_markdown(payload, ticket_id))

    result = make_result(
        True,
        f"✅ 已创建需求单：{ticket_id}",
        ticket_id=ticket_id,
        ticket_path=ticket_path,
    )

    if payload.get("auto_sync", True):
        sync_result = sync_index_result()
        result["sync"] = sync_result
        if sync_result["success"]:
            result["message"] += f"；{sync_result['message']}"
        else:
            result["success"] = False
            result["message"] = (
                f"⚠️ 需求单 {ticket_id} 已创建，但索引同步失败：{sync_result['message']}"
            )
            return result

    if payload.get("auto_assemble", False):
        from core.context import assemble_context_result

        assemble_result = assemble_context_result(ticket_id)
        result["assemble"] = assemble_result
        if assemble_result["success"]:
            result["message"] += f"；{assemble_result['message']}"
        else:
            result["success"] = False
            result["message"] = (
                f"⚠️ 需求单 {ticket_id} 已创建，但上下文组装失败：{assemble_result['message']}"
            )

    return result


def cmd_create_ticket(payload):
    return create_ticket_result(payload)


# 归档 Ticket 之后立即同步索引，保证后续上下文构建面对的是最新真理源与需求池状态。
def merge_ticket_result(ticket_id):
    ensure_workspace_structure()
    active_path = find_markdown_file_by_id(TICKETS_DIR, ticket_id)
    if not active_path:
        return make_result(False, f"❌ 未找到要归档的 Ticket: {ticket_id}")

    archived_path = os.path.join(ARCHIVED_TICKETS_DIR, os.path.basename(active_path))
    os.rename(active_path, archived_path)
    sync_result = sync_index_result()
    return make_result(
        True,
        f"🏁 {ticket_id} 已成功归档，基线同步更新完成！",
        ticket_id=ticket_id,
        archived_path=archived_path,
        sync=sync_result,
    )


def cmd_merge(ticket_id):
    return merge_ticket_result(ticket_id)["message"]
