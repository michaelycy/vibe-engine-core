import os
import re

from core.common import (
    find_markdown_file_by_id,
    make_result,
    next_sequential_id,
    now_str,
    sanitize_filename,
    validate_resource_id,
)
from core.config import (
    APPLIED_SPEC_PROPOSALS_DIR,
    DEFAULT_SPEC_CONTENT,
    PENDING_SPEC_PROPOSALS_DIR,
    SPEC_CONTENT_END,
    SPEC_CONTENT_START,
    SPEC_PATH,
)
from core.indexing import sync_index_result
from core.workspace import ensure_workspace_structure


def normalize_spec_sections(payload):
    sections = payload.get("sections") or []
    normalized = []
    for section in sections:
        if not isinstance(section, dict):
            continue
        heading = str(
            section.get("heading") or section.get("title") or section.get("name") or ""
        ).strip()
        content = str(section.get("content") or "").strip()
        if not heading or not content:
            continue
        if heading.startswith("## "):
            heading = heading[3:].strip()
        normalized.append({"heading": heading, "content": content})
    return normalized


def build_spec_markdown_from_sections(sections):
    blocks = []
    for section in sections:
        blocks.append(f"## {section['heading']}\n{section['content'].strip()}")
    return "\n\n".join(blocks).strip()


# Spec 提案文件里嵌入显式边界标记，后续 apply 时只提取真正要并入真理源的正文。
def build_spec_proposal_markdown(payload, proposal_id, spec_markdown):
    title = str(payload["title"]).strip()
    summary = str(payload.get("summary") or "待补充").strip()
    rationale = str(payload.get("rationale") or "待补充").strip()
    module = str(payload.get("module") or "未指定").strip()
    source_ticket_id = str(payload.get("source_ticket_id") or "未关联").strip()
    source_summary = str(payload.get("source_summary") or "待补充").strip()

    return "\n".join(
        [
            f"# Spec Proposal: {proposal_id} {title}",
            "- **Status**: Pending",
            f"- **Module**: {module}",
            f"- **Source Ticket**: {source_ticket_id}",
            f"- **Created At**: {now_str()}",
            "",
            "## 1. 变更摘要",
            summary,
            "",
            "## 2. 变更动机",
            rationale,
            "",
            "## 3. 来源摘要",
            source_summary,
            "",
            SPEC_CONTENT_START,
            spec_markdown,
            SPEC_CONTENT_END,
            "",
        ]
    )


def extract_spec_content_from_proposal(content):
    if SPEC_CONTENT_START not in content or SPEC_CONTENT_END not in content:
        return ""
    return (
        content.split(SPEC_CONTENT_START, 1)[1]
        .split(SPEC_CONTENT_END, 1)[0]
        .strip()
    )


# Spec 提案先进入 `pending/`，避免大模型直接覆盖全局真理源。
def propose_spec_update_result(payload):
    ensure_workspace_structure()
    title = str(payload.get("title") or "").strip()
    if not title:
        return make_result(False, "❌ 创建 Spec 提案失败：缺少标题。")

    content = str(payload.get("content") or "").strip()
    sections = normalize_spec_sections(payload)
    spec_markdown = content or build_spec_markdown_from_sections(sections)
    if not spec_markdown:
        return make_result(False, "❌ 创建 Spec 提案失败：缺少提案正文或结构化 sections。")

    proposal_id = str(payload.get("proposal_id") or "").strip()
    if not proposal_id:
        proposal_id = next_sequential_id(
            "SPEC-PROP", [PENDING_SPEC_PROPOSALS_DIR, APPLIED_SPEC_PROPOSALS_DIR]
        )
    else:
        valid, proposal_id_or_message = validate_resource_id(proposal_id, "Spec Proposal ID")
        if not valid:
            return make_result(False, proposal_id_or_message)
        proposal_id = proposal_id_or_message
        if find_markdown_file_by_id(
            PENDING_SPEC_PROPOSALS_DIR, proposal_id
        ) or find_markdown_file_by_id(APPLIED_SPEC_PROPOSALS_DIR, proposal_id):
            return make_result(False, f"❌ 创建 Spec 提案失败：{proposal_id} 已存在。")

    file_name = f"{proposal_id}_{sanitize_filename(title)}.md"
    proposal_path = os.path.join(PENDING_SPEC_PROPOSALS_DIR, file_name)
    with open(proposal_path, "w", encoding="utf-8") as f:
        f.write(build_spec_proposal_markdown(payload, proposal_id, spec_markdown))

    return make_result(
        True,
        f"✅ 已创建 Spec 提案：{proposal_id}",
        proposal_id=proposal_id,
        proposal_path=proposal_path,
    )


def cmd_propose_spec_update(payload):
    return propose_spec_update_result(payload)


# 审核列表是 UI 和后续 MCP 自动化的共用入口，因此这里返回的是可直接展示的轻量元数据。
def list_spec_proposals_result():
    ensure_workspace_structure()
    proposals = []
    if not os.path.exists(PENDING_SPEC_PROPOSALS_DIR):
        return make_result(True, "📭 当前没有待处理的 Spec 提案。", proposals=proposals)

    for file_name in sorted(os.listdir(PENDING_SPEC_PROPOSALS_DIR)):
        if not file_name.endswith(".md"):
            continue
        file_path = os.path.join(PENDING_SPEC_PROPOSALS_DIR, file_name)
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        header_match = re.search(r"^# Spec Proposal: ([^\s]+)\s+(.+)$", content, re.MULTILINE)
        module_match = re.search(r"^\- \*\*Module\*\*: (.+)$", content, re.MULTILINE)
        ticket_match = re.search(
            r"^\- \*\*Source Ticket\*\*: (.+)$", content, re.MULTILINE
        )
        created_match = re.search(r"^\- \*\*Created At\*\*: (.+)$", content, re.MULTILINE)
        proposals.append(
            {
                "proposal_id": header_match.group(1) if header_match else file_name,
                "title": header_match.group(2) if header_match else file_name,
                "module": module_match.group(1) if module_match else "未指定",
                "source_ticket_id": ticket_match.group(1) if ticket_match else "未关联",
                "created_at": created_match.group(1) if created_match else "",
                "proposal_path": file_path,
            }
        )

    if not proposals:
        return make_result(True, "📭 当前没有待处理的 Spec 提案。", proposals=[])
    return make_result(
        True,
        f"📋 当前共有 {len(proposals)} 个待处理的 Spec 提案。",
        proposals=proposals,
    )


def cmd_list_spec_proposals():
    return list_spec_proposals_result()


# `apply_spec_update` 会把提案正文合并进真理源，并把原提案从 `pending/` 转移到 `applied/`。
def apply_spec_update_result(proposal_id, sync_after_apply=True):
    ensure_workspace_structure()
    proposal_path = find_markdown_file_by_id(PENDING_SPEC_PROPOSALS_DIR, proposal_id)
    if not proposal_path:
        return make_result(False, f"❌ 未找到待应用的 Spec 提案：{proposal_id}")

    with open(proposal_path, "r", encoding="utf-8") as f:
        proposal_content = f.read()

    spec_content = extract_spec_content_from_proposal(proposal_content)
    if not spec_content:
        return make_result(False, f"❌ Spec 提案 {proposal_id} 缺少可写入的规约正文。")

    if os.path.exists(SPEC_PATH):
        with open(SPEC_PATH, "r", encoding="utf-8") as f:
            current_spec = f.read().rstrip()
    else:
        current_spec = DEFAULT_SPEC_CONTENT.rstrip()

    merged_spec = f"{current_spec}\n\n{spec_content.strip()}\n"
    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        f.write(merged_spec)

    applied_content = proposal_content.replace(
        "- **Status**: Pending", "- **Status**: Applied", 1
    )
    applied_content = applied_content.rstrip() + f"\n\n## 4. 应用记录\nApplied At: {now_str()}\n"
    applied_path = os.path.join(APPLIED_SPEC_PROPOSALS_DIR, os.path.basename(proposal_path))
    with open(applied_path, "w", encoding="utf-8") as f:
        f.write(applied_content)
    os.remove(proposal_path)

    result = make_result(
        True,
        f"✅ 已应用 Spec 提案：{proposal_id}",
        proposal_id=proposal_id,
        spec_path=SPEC_PATH,
        applied_proposal_path=applied_path,
    )

    if sync_after_apply:
        sync_result = sync_index_result()
        result["sync"] = sync_result
        if sync_result["success"]:
            result["message"] += f"；{sync_result['message']}"
        else:
            result["success"] = False
            result["message"] = (
                f"⚠️ Spec 提案 {proposal_id} 已应用，但索引同步失败：{sync_result['message']}"
            )

    return result


def cmd_apply_spec_update(proposal_id, sync_after_apply=True):
    return apply_spec_update_result(proposal_id, sync_after_apply=sync_after_apply)
