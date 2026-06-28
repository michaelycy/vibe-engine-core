import importlib
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def purge_core_modules():
    for name in list(sys.modules):
        if name == "core" or name.startswith("core."):
            sys.modules.pop(name, None)


def fake_chromadb_modules():
    chromadb_module = types.ModuleType("chromadb")

    class FakePersistentClient:
        def __init__(self, path):
            self.path = path

        def get_or_create_collection(self, name, embedding_function):
            collection = Mock()
            collection.name = name
            collection.embedding_function = embedding_function
            return collection

    chromadb_module.PersistentClient = FakePersistentClient

    utils_module = types.ModuleType("chromadb.utils")
    embedding_functions_module = types.ModuleType("chromadb.utils.embedding_functions")

    class FakeEmbeddingFunction:
        def __init__(self, model_name):
            self.model_name = model_name

    embedding_functions_module.SentenceTransformerEmbeddingFunction = FakeEmbeddingFunction
    utils_module.embedding_functions = embedding_functions_module

    return {
        "chromadb": chromadb_module,
        "chromadb.utils": utils_module,
        "chromadb.utils.embedding_functions": embedding_functions_module,
    }


def load_core_modules():
    purge_core_modules()
    for name, module in fake_chromadb_modules().items():
        sys.modules[name] = module

    config = importlib.import_module("core.config")
    workspace = importlib.import_module("core.workspace")
    metadata = importlib.import_module("core.metadata")
    indexing = importlib.import_module("core.indexing")
    context = importlib.import_module("core.context")
    tickets = importlib.import_module("core.tickets")
    specs = importlib.import_module("core.specs")

    return SimpleNamespace(
        config=config,
        workspace=workspace,
        metadata=metadata,
        indexing=indexing,
        context=context,
        tickets=tickets,
        specs=specs,
    )


class CoreFlowTestCase(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.previous_cwd = os.getcwd()
        os.chdir(self.tempdir.name)
        self.addCleanup(os.chdir, self.previous_cwd)
        self.modules = load_core_modules()

    def write_text(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def read_json(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def test_sync_index_result_rebuilds_collection_and_updates_metadata(self):
        self.modules.workspace.ensure_workspace_structure()
        spec_path = Path(self.modules.config.SPEC_PATH)
        self.write_text(
            spec_path,
            "# System Spec\n\n## Auth\nSupport login.\n\n## Billing\nSupport invoices.\n",
        )

        collection = Mock()
        collection.get.return_value = {"ids": ["spec_chunk_legacy"]}

        with patch.object(self.modules.indexing, "get_vector_collection", return_value=collection):
            result = self.modules.indexing.sync_index_result()

        self.assertTrue(result["success"])
        self.assertEqual(result["indexed_chunks"], 3)
        collection.delete.assert_called_once_with(ids=["spec_chunk_legacy"])
        collection.add.assert_called_once()

        add_kwargs = collection.add.call_args.kwargs
        self.assertEqual(add_kwargs["ids"], ["spec_chunk_0", "spec_chunk_1", "spec_chunk_2"])
        self.assertEqual(len(add_kwargs["documents"]), 3)
        self.assertEqual(add_kwargs["metadatas"], [{"source": "system_spec"}] * 3)

        index_state = self.read_json(Path(self.modules.config.INDEX_STATE_PATH))
        self.assertEqual(index_state["status"], "ready")
        self.assertEqual(index_state["indexed_chunks"], 3)
        self.assertEqual(index_state["embedding_model"], "BAAI/bge-small-zh-v1.5")

    def test_assemble_context_result_writes_context_and_state(self):
        self.modules.workspace.ensure_workspace_structure()
        ticket_path = Path(self.modules.config.TICKETS_DIR) / "TICKET-001_demo.md"
        ticket_content = "# Ticket: TICKET-001 Improve auth\n\n- acceptance: login works\n"
        self.write_text(ticket_path, ticket_content)

        collection = Mock()
        collection.count.return_value = 2
        collection.query.return_value = {
            "documents": [["## Auth\nUse JWT.\n", "## Audit\nTrack login history.\n"]]
        }

        with patch.object(self.modules.context, "get_vector_collection", return_value=collection), patch.object(
            self.modules.context, "sync_index_result"
        ) as sync_mock:
            result = self.modules.context.assemble_context_result("TICKET-001")

        self.assertTrue(result["success"])
        sync_mock.assert_not_called()

        context_output = Path(self.modules.config.CONTEXT_OUTPUT)
        self.assertTrue(context_output.exists())
        context_text = context_output.read_text(encoding="utf-8")
        self.assertIn(ticket_content.strip(), context_text)
        self.assertIn("## Auth\nUse JWT.", context_text)
        self.assertIn("## Audit\nTrack login history.", context_text)

        context_state = self.read_json(Path(self.modules.config.CONTEXT_STATE_PATH))
        self.assertEqual(context_state["status"], "ready")
        self.assertEqual(context_state["ticket_id"], "TICKET-001")
        self.assertEqual(context_state["related_specs_count"], 2)
        self.assertTrue(context_state["context_output_exists"])

    def test_create_ticket_result_assigns_next_id_and_runs_followups(self):
        self.modules.workspace.ensure_workspace_structure()
        existing_ticket = Path(self.modules.config.TICKETS_DIR) / "TICKET-001_existing.md"
        self.write_text(existing_ticket, "# Existing ticket\n")

        payload = {
            "title": "Role management",
            "module": "auth",
            "priority": "High",
            "acceptance_criteria": ["create role", "assign permission"],
            "constraints": ["keep audit log"],
            "source_summary": "derived from product review",
            "auto_sync": True,
            "auto_assemble": True,
        }

        sync_result = {"success": True, "message": "sync ok"}
        assemble_result = {"success": True, "message": "assemble ok"}

        with patch.object(self.modules.tickets, "sync_index_result", return_value=sync_result) as sync_mock, patch.object(
            self.modules.context, "assemble_context_result", return_value=assemble_result
        ) as assemble_mock:
            result = self.modules.tickets.create_ticket_result(payload)

        self.assertTrue(result["success"])
        self.assertEqual(result["ticket_id"], "TICKET-002")
        self.assertIn("sync ok", result["message"])
        self.assertIn("assemble ok", result["message"])
        sync_mock.assert_called_once()
        assemble_mock.assert_called_once_with("TICKET-002")

        ticket_path = Path(result["ticket_path"])
        self.assertTrue(ticket_path.exists())
        ticket_text = ticket_path.read_text(encoding="utf-8")
        self.assertIn("# Ticket: TICKET-002 Role management", ticket_text)
        self.assertIn("- create role", ticket_text)
        self.assertIn("- assign permission", ticket_text)
        self.assertIn("- keep audit log", ticket_text)

    def test_create_ticket_result_rejects_invalid_custom_ticket_id(self):
        payload = {
            "ticket_id": "../TICKET-999",
            "title": "Unsafe id",
            "acceptance_criteria": ["should fail"],
        }

        result = self.modules.tickets.create_ticket_result(payload)

        self.assertFalse(result["success"])
        self.assertIn("Ticket ID 格式非法", result["message"])

    def test_find_markdown_file_by_id_uses_exact_resource_id_match(self):
        self.modules.workspace.ensure_workspace_structure()
        target_dir = Path(self.modules.config.TICKETS_DIR)
        self.write_text(target_dir / "TICKET-010_demo.md", "# Ticket 10\n")
        self.write_text(target_dir / "TICKET-01_demo.md", "# Ticket 01\n")

        matched = self.modules.tickets.find_markdown_file_by_id(
            self.modules.config.TICKETS_DIR, "TICKET-01"
        )

        self.assertTrue(str(matched).endswith("TICKET-01_demo.md"))

    def test_create_ticket_result_returns_failure_when_auto_sync_fails(self):
        payload = {
            "title": "Role management",
            "acceptance_criteria": ["create role"],
            "auto_sync": True,
            "auto_assemble": False,
        }
        sync_result = {"success": False, "message": "索引同步失败"}

        with patch.object(self.modules.tickets, "sync_index_result", return_value=sync_result):
            result = self.modules.tickets.create_ticket_result(payload)

        self.assertFalse(result["success"])
        self.assertEqual(result["ticket_id"], "TICKET-001")
        self.assertIn("已创建，但索引同步失败", result["message"])
        self.assertEqual(result["sync"], sync_result)
        self.assertTrue(Path(result["ticket_path"]).exists())

    def test_apply_spec_update_result_merges_spec_and_archives_proposal(self):
        self.modules.workspace.ensure_workspace_structure()
        spec_path = Path(self.modules.config.SPEC_PATH)
        self.write_text(spec_path, "# System Spec\n\n## Existing\nKeep current flows.\n")

        proposal_payload = {
            "proposal_id": "SPEC-PROP-001",
            "title": "Add audit spec",
            "summary": "Add audit trail rules",
            "rationale": "Security review requires it",
            "module": "audit",
            "source_ticket_id": "TICKET-123",
            "sections": [
                {"heading": "Audit", "content": "Store actor and timestamp for every change."}
            ],
        }

        create_result = self.modules.specs.propose_spec_update_result(proposal_payload)
        self.assertTrue(create_result["success"])
        pending_path = Path(create_result["proposal_path"])
        self.assertTrue(pending_path.exists())

        sync_result = {"success": True, "message": "sync ok"}
        with patch.object(self.modules.specs, "sync_index_result", return_value=sync_result) as sync_mock:
            result = self.modules.specs.apply_spec_update_result("SPEC-PROP-001")

        self.assertTrue(result["success"])
        sync_mock.assert_called_once()
        self.assertFalse(pending_path.exists())

        merged_spec = spec_path.read_text(encoding="utf-8")
        self.assertIn("## Existing", merged_spec)
        self.assertIn("## Audit\nStore actor and timestamp for every change.", merged_spec)

        applied_path = Path(result["applied_proposal_path"])
        self.assertTrue(applied_path.exists())
        applied_text = applied_path.read_text(encoding="utf-8")
        self.assertIn("- **Status**: Applied", applied_text)
        self.assertIn("## 4. 应用记录", applied_text)
        self.assertIn("sync ok", result["message"])

    def test_apply_spec_update_result_returns_failure_when_sync_fails(self):
        self.modules.workspace.ensure_workspace_structure()
        create_result = self.modules.specs.propose_spec_update_result(
            {
                "proposal_id": "SPEC-PROP-001",
                "title": "Add audit spec",
                "sections": [{"heading": "Audit", "content": "Record actor."}],
            }
        )
        self.assertTrue(create_result["success"])

        sync_result = {"success": False, "message": "索引同步失败"}
        with patch.object(self.modules.specs, "sync_index_result", return_value=sync_result):
            result = self.modules.specs.apply_spec_update_result("SPEC-PROP-001")

        self.assertFalse(result["success"])
        self.assertIn("已应用，但索引同步失败", result["message"])
        self.assertEqual(result["sync"], sync_result)
        self.assertTrue(Path(result["applied_proposal_path"]).exists())

    def test_embedding_function_is_lazy_loaded(self):
        self.assertIsNone(self.modules.config._local_embed_fn)

        embed_fn = self.modules.config.get_local_embedding_function()

        self.assertIsNotNone(embed_fn)
        self.assertEqual(embed_fn.model_name, "BAAI/bge-small-zh-v1.5")
        self.assertIs(embed_fn, self.modules.config.get_local_embedding_function())


if __name__ == "__main__":
    unittest.main()
