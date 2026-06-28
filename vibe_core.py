import sys

from core import (
    apply_spec_update_result,
    assemble_context_result,
    cmd_assemble,
    cmd_init_db,
    cmd_merge,
    create_ticket_result,
    ensure_workspace_structure,
    list_spec_proposals_result,
    propose_spec_update_result,
    sync_index_result,
)

# 兼容层：对外仍保留 `vibe_core.py` 作为稳定入口，内部实现已经拆分到 `core/` 包。
# 除了 CLI 分发以外，也对 UI / Server 暴露一层兼容 re-export，避免既有入口失效。

__all__ = [
    "cmd_assemble",
    "cmd_init_db",
    "cmd_merge",
    "sync_index_result",
    "assemble_context_result",
    "create_ticket_result",
    "ensure_workspace_structure",
    "propose_spec_update_result",
    "list_spec_proposals_result",
    "apply_spec_update_result",
]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd in {"init-db", "sync-index"}:
        print(cmd_init_db())
    elif cmd == "assemble" and len(sys.argv) > 2:
        print(cmd_assemble(sys.argv[2]))
    elif cmd == "merge" and len(sys.argv) > 2:
        print(cmd_merge(sys.argv[2]))
