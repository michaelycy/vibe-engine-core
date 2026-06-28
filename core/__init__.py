"""Stable public API for Vibe Engine core modules.

External callers should prefer importing from `core` instead of reaching into
each submodule directly, unless they are extending an internal implementation.
"""

from core.config import (
    CONTEXT_OUTPUT,
    CONTEXT_STATE_PATH,
    EMBEDDING_MODEL_NAME,
    INDEX_STATE_PATH,
    SPEC_PATH,
    TICKETS_DIR,
    VIBE_ROOT,
)
from core.context import assemble_context_result, cmd_assemble
from core.indexing import cmd_init_db, get_vector_collection, sync_index_result
from core.specs import (
    apply_spec_update_result,
    cmd_apply_spec_update,
    cmd_list_spec_proposals,
    cmd_propose_spec_update,
    list_spec_proposals_result,
    propose_spec_update_result,
)
from core.tickets import (
    cmd_create_ticket,
    cmd_merge,
    create_ticket_result,
    merge_ticket_result,
)
from core.workspace import ensure_workspace_structure

__all__ = [
    "EMBEDDING_MODEL_NAME",
    "VIBE_ROOT",
    "SPEC_PATH",
    "TICKETS_DIR",
    "CONTEXT_OUTPUT",
    "INDEX_STATE_PATH",
    "CONTEXT_STATE_PATH",
    "ensure_workspace_structure",
    "get_vector_collection",
    "sync_index_result",
    "cmd_init_db",
    "assemble_context_result",
    "cmd_assemble",
    "create_ticket_result",
    "cmd_create_ticket",
    "merge_ticket_result",
    "cmd_merge",
    "propose_spec_update_result",
    "cmd_propose_spec_update",
    "list_spec_proposals_result",
    "cmd_list_spec_proposals",
    "apply_spec_update_result",
    "cmd_apply_spec_update",
]
