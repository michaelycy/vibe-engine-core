import streamlit as st
import os
from runtime_bootstrap import get_runtime_summary, load_vibe_core

vibe_core = load_vibe_core()
vibe_core.ensure_workspace_structure()
runtime_summary = get_runtime_summary()

st.set_page_config(page_title="Vibe Control Center", layout="wide")
st.title("🧠 Vibe Coding 本地需求与架构控制台")
st.caption(
    f"工作目录: `{runtime_summary['workspace_dir']}` | 运行模式: `{runtime_summary['mode']}`"
)

# 左侧聚焦需求单生命周期，右侧聚焦真理源和规约提案审核。
col1, col2 = st.columns(2)

with col1:
    st.header("🎟️ 原子需求管理")
    active_dir = ".vibe/tickets/active"
    if os.path.exists(active_dir):
        tickets = [f for f in os.listdir(active_dir) if f.endswith(".md")]
        if tickets:
            sel_ticket = st.selectbox("当前处于进行中的需求单", tickets)
            with open(os.path.join(active_dir, sel_ticket), "r", encoding="utf-8") as f:
                st.code(f.read(), language="markdown")

            t_id = sel_ticket.split("_")[0]
            if st.button(f"🎯 为 {t_id} 一键打包上下文"):
                msg = vibe_core.cmd_assemble(t_id)
                st.success(msg)
        else:
            st.info("暂无活动需求单。")

    st.subheader("➕ 快速下发新需求")
    new_id = st.text_input("Ticket ID (如 TICKET-002)")
    new_title = st.text_input("需求标题")
    new_ac = st.text_area("验收标准 (Acceptance Criteria)")
    if st.button("将需求下发至本地"):
        if new_id and new_title:
            result = vibe_core.create_ticket_result(
                {
                    "ticket_id": new_id,
                    "title": new_title,
                    "acceptance_criteria": new_ac.splitlines(),
                    "auto_sync": True,
                }
            )
            if result["success"]:
                st.success(result["message"])
            else:
                st.error(result["message"])
            st.rerun()

with col2:
    # 真理源编辑和提案审核都走 `vibe_core`，避免 UI 与 API 使用不同的数据写入规则。
    st.header("🏛️ 全局系统架构基线")
    if os.path.exists(".vibe/system_spec.md"):
        with open(".vibe/system_spec.md", "r", encoding="utf-8") as f:
            spec_content = f.read()

        edited = st.text_area(
            "系统规约源文件 (支持直接在此处修正真理源)", spec_content, height=400
        )
        if edited != spec_content:
            if st.button("💾 保存规约并重新对向量库建立索引"):
                with open(".vibe/system_spec.md", "w", encoding="utf-8") as f:
                    f.write(edited)
                msg = vibe_core.cmd_init_db()
                st.success(msg)

    st.divider()
    st.subheader("📝 待确认 Spec 提案")
    proposals_result = vibe_core.list_spec_proposals_result()
    proposals = proposals_result.get("proposals", [])
    if proposals:
        proposal_labels = [
            f"{item['proposal_id']} | {item['title']}" for item in proposals
        ]
        selected_label = st.selectbox("选择待处理提案", proposal_labels)
        selected_proposal = proposals[proposal_labels.index(selected_label)]
        with open(selected_proposal["proposal_path"], "r", encoding="utf-8") as f:
            st.code(f.read(), language="markdown")

        if st.button(f"✅ 应用 {selected_proposal['proposal_id']}"):
            result = vibe_core.apply_spec_update_result(selected_proposal["proposal_id"])
            if result["success"]:
                st.success(result["message"])
            else:
                st.error(result["message"])
            st.rerun()
    else:
        st.info("当前没有待确认的 Spec 提案。")
