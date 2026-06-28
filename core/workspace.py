import os

from core.config import (
    APPLIED_SPEC_PROPOSALS_DIR,
    ARCHIVED_TICKETS_DIR,
    CONTEXT_STATE_PATH,
    DB_PATH,
    DEFAULT_SPEC_CONTENT,
    DEFAULT_VIBE_GITIGNORE,
    INDEX_STATE_PATH,
    PENDING_SPEC_PROPOSALS_DIR,
    SPEC_PATH,
    TICKETS_DIR,
    META_DIR,
    VIBE_GITIGNORE_PATH,
)
from core.metadata import update_context_state, update_index_state


# 首次接入任意业务项目时，自动补齐 `.vibe/` 目录、默认文档和元数据文件。
def ensure_workspace_structure():
    os.makedirs(TICKETS_DIR, exist_ok=True)
    os.makedirs(ARCHIVED_TICKETS_DIR, exist_ok=True)
    os.makedirs(PENDING_SPEC_PROPOSALS_DIR, exist_ok=True)
    os.makedirs(APPLIED_SPEC_PROPOSALS_DIR, exist_ok=True)
    os.makedirs(META_DIR, exist_ok=True)
    os.makedirs(DB_PATH, exist_ok=True)
    if not os.path.exists(SPEC_PATH):
        with open(SPEC_PATH, "w", encoding="utf-8") as f:
            f.write(DEFAULT_SPEC_CONTENT)
    if not os.path.exists(VIBE_GITIGNORE_PATH):
        with open(VIBE_GITIGNORE_PATH, "w", encoding="utf-8") as f:
            f.write(DEFAULT_VIBE_GITIGNORE)
    if not os.path.exists(INDEX_STATE_PATH):
        update_index_state()
    if not os.path.exists(CONTEXT_STATE_PATH):
        update_context_state()
