import os

from core.common import get_file_sha256, now_str, write_json_file
from core.config import (
    COLLECTION_NAME,
    CONTEXT_OUTPUT,
    CONTEXT_STATE_PATH,
    EMBEDDING_MODEL_NAME,
    INDEX_SCHEMA_VERSION,
    INDEX_STATE_PATH,
    META_DIR,
    SPEC_PATH,
)


# `index_state.json` 记录索引侧的事实状态，用于长期维护、索引迁移和模型切换排查。
def update_index_state(indexed_chunks=0, status="not_initialized"):
    os.makedirs(META_DIR, exist_ok=True)
    payload = {
        "schema_version": INDEX_SCHEMA_VERSION,
        "status": status,
        "embedding_model": EMBEDDING_MODEL_NAME,
        "collection_name": COLLECTION_NAME,
        "spec_path": SPEC_PATH,
        "spec_sha256": get_file_sha256(SPEC_PATH),
        "indexed_chunks": indexed_chunks,
        "updated_at": now_str(),
    }
    write_json_file(INDEX_STATE_PATH, payload)


# `context_state.json` 记录最近一次 assemble 的输入和产出，方便定位“AI 拿到的上下文来自哪里”。
def update_context_state(
    status="not_generated",
    ticket_id="",
    ticket_path="",
    related_specs_count=0,
):
    os.makedirs(META_DIR, exist_ok=True)
    payload = {
        "schema_version": INDEX_SCHEMA_VERSION,
        "status": status,
        "ticket_id": ticket_id,
        "ticket_path": ticket_path,
        "context_output": CONTEXT_OUTPUT,
        "context_output_exists": os.path.exists(CONTEXT_OUTPUT),
        "context_output_sha256": get_file_sha256(CONTEXT_OUTPUT),
        "related_specs_count": related_specs_count,
        "updated_at": now_str(),
    }
    write_json_file(CONTEXT_STATE_PATH, payload)
