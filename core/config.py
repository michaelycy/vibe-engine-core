_local_embed_fn = None

# 使用完全运行在本地、免费的 BAAI/bge-small-zh-v1.5 模型（更适合中文语义检索，0 Token 消耗）
EMBEDDING_MODEL_NAME = "BAAI/bge-small-zh-v1.5"


def get_local_embedding_function():
    """懒加载 embedding 模型，避免非检索链路在导入阶段就依赖模型环境。"""
    global _local_embed_fn
    if _local_embed_fn is None:
        from chromadb.utils import embedding_functions

        _local_embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL_NAME
        )
    return _local_embed_fn

# `.vibe/` 是挂载到业务项目中的本地数据中枢，下面这些常量统一约束目录布局。
VIBE_ROOT = "./.vibe"
DB_PATH = f"{VIBE_ROOT}/vector_db"
SPEC_PATH = f"{VIBE_ROOT}/system_spec.md"
TICKETS_DIR = f"{VIBE_ROOT}/tickets/active"
ARCHIVED_TICKETS_DIR = f"{VIBE_ROOT}/tickets/archived"
SPEC_PROPOSALS_DIR = f"{VIBE_ROOT}/spec_proposals"
PENDING_SPEC_PROPOSALS_DIR = f"{SPEC_PROPOSALS_DIR}/pending"
APPLIED_SPEC_PROPOSALS_DIR = f"{SPEC_PROPOSALS_DIR}/applied"
META_DIR = f"{VIBE_ROOT}/meta"
INDEX_STATE_PATH = f"{META_DIR}/index_state.json"
CONTEXT_STATE_PATH = f"{META_DIR}/context_state.json"
VIBE_GITIGNORE_PATH = f"{VIBE_ROOT}/.gitignore"
CONTEXT_OUTPUT = f"{VIBE_ROOT}/CURRENT_CONTEXT.md"

DEFAULT_SPEC_CONTENT = (
    "# 全局系统规约 (System Spec)\n\n## 模块: 用户管理 (User)\n定义用户基本信息。\n"
)
# `CURRENT_CONTEXT.md` 和 `context_state.json` 都是运行时产物，不建议直接纳入版本控制。
DEFAULT_VIBE_GITIGNORE = "CURRENT_CONTEXT.md\nvector_db/\nmeta/context_state.json\n"

COLLECTION_NAME = "vibe_project_spec"
INDEX_SCHEMA_VERSION = 1
SPEC_CONTENT_START = "<!-- SPEC_CONTENT_START -->"
SPEC_CONTENT_END = "<!-- SPEC_CONTENT_END -->"
