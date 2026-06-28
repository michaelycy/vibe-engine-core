from core.common import find_markdown_file_by_id, make_result
from core.config import CONTEXT_OUTPUT, CONTEXT_STATE_PATH, TICKETS_DIR
from core.indexing import get_vector_collection, sync_index_result
from core.metadata import update_context_state
from core.workspace import ensure_workspace_structure


# `assemble` 的职责是把“当前 Ticket + 相关 Spec”收敛成一份可直接喂给 AI 的上下文文件。
def assemble_context_result(ticket_id):
    ensure_workspace_structure()
    ticket_file = find_markdown_file_by_id(TICKETS_DIR, ticket_id)
    if not ticket_file:
        update_context_state(status="ticket_not_found", ticket_id=ticket_id)
        return make_result(False, f"❌ 未能找到需求单: {ticket_id}")

    with open(ticket_file, "r", encoding="utf-8") as f:
        ticket_content = f.read()

    collection = get_vector_collection()
    if collection.count() == 0:
        sync_index_result()

    results = collection.query(query_texts=[ticket_content], n_results=2)
    related_specs = results["documents"][0] if results["documents"] else []

    context_template = f"""# ========================================================
# 【VIBE CODING 最高指示】请严格按照此上下文进行功能开发
# ========================================================

## 🎯 当前原子需求 (Active Ticket)
{ticket_content}

## 🏛️ 本地向量库为您自动匹配的历史关联规约 (Related System Spec)
"""
    for i, spec in enumerate(related_specs):
        context_template += f"### 关联参考资料 {i + 1}:\n{spec}\n\n---\n\n"

    with open(CONTEXT_OUTPUT, "w", encoding="utf-8") as f:
        f.write(context_template)
    update_context_state(
        status="ready",
        ticket_id=ticket_id,
        ticket_path=ticket_file,
        related_specs_count=len(related_specs),
    )

    return make_result(
        True,
        f"🎯 成功！精准上下文已生成至本地项目：{CONTEXT_OUTPUT}",
        ticket_id=ticket_id,
        context_output=CONTEXT_OUTPUT,
        related_specs_count=len(related_specs),
        context_state_path=CONTEXT_STATE_PATH,
    )


def cmd_assemble(ticket_id):
    return assemble_context_result(ticket_id)["message"]
