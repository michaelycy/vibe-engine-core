import chromadb

from core.common import make_result, parse_markdown_sections
from core.config import (
    COLLECTION_NAME,
    DB_PATH,
    INDEX_STATE_PATH,
    SPEC_PATH,
    get_local_embedding_function,
)
from core.metadata import update_index_state
from core.workspace import ensure_workspace_structure


def get_vector_collection():
    ensure_workspace_structure()
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=get_local_embedding_function()
    )


# `sync-index` 是所有入口的公共底座：只要 Spec 被修改，就应重建向量索引并刷新元数据。
def sync_index_result():
    ensure_workspace_structure()
    chunks = parse_markdown_sections(SPEC_PATH)
    if not chunks:
        update_index_state(indexed_chunks=0, status="empty_spec")
        return make_result(False, "⚠️ 未找到有效的全局规约内容。", indexed_chunks=0)

    collection = get_vector_collection()
    try:
        existing = collection.get()
        if existing["ids"]:
            collection.delete(ids=existing["ids"])
    except Exception:
        pass

    documents, ids, metadatas = [], [], []
    for i, chunk in enumerate(chunks):
        documents.append(chunk)
        ids.append(f"spec_chunk_{i}")
        metadatas.append({"source": "system_spec"})

    collection.add(documents=documents, ids=ids, metadatas=metadatas)
    update_index_state(indexed_chunks=len(chunks), status="ready")
    return make_result(
        True,
        f"✅ 向量库同步成功！已成功索引 {len(chunks)} 个功能规约模块。",
        indexed_chunks=len(chunks),
        index_state_path=INDEX_STATE_PATH,
    )


def cmd_init_db():
    return sync_index_result()["message"]
