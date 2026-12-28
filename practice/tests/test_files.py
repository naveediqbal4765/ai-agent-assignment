import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from agent.execute_tool import execute_tool as ask_and_execute
from agent.tools import files


def execute_tool(name: str, args: dict) -> str:
    return ask_and_execute(name, args, approve=lambda name, args: True)


class FileToolTests(TestCase):
    def setUp(self):
        temp_dir = self.enterContext(TemporaryDirectory())
        self.workspace = Path(temp_dir).resolve() / "workspace"
        self.workspace.mkdir()
        self.enterContext(patch.object(files, "WORKSPACE", self.workspace))

    def test_write_read_and_replace_text_in_a_nested_folder(self):
        args = {"path": "notes/today.txt", "content": "Café ☕"}
        self.assertEqual(execute_tool("write_file", args), "Wrote 6 characters to notes/today.txt")
        self.assertEqual(execute_tool("read_file", {"path": args["path"]}), "Café ☕")

        execute_tool("write_file", {**args, "content": "Hi"})
        self.assertEqual((self.workspace / args["path"]).read_text(encoding="utf-8"), "Hi")

    def test_append_keeps_the_rest(self):
        todo = self.workspace / "todo.txt"
        todo.write_text("Buy milk\n", encoding="utf-8")

        result = execute_tool("append_file", {"path": "todo.txt", "content": "Call the bank\n"})

        self.assertEqual(result, "Added 14 characters to todo.txt")
        self.assertEqual(todo.read_text(encoding="utf-8"), "Buy milk\nCall the bank\n")

    def test_list_sorts_entries_and_marks_folders(self):
        (self.workspace / "notes").mkdir()
        (self.workspace / "config.json").write_text("{}", encoding="utf-8")
        self.assertEqual(execute_tool("list_files", {}), "config.json\nnotes/")

    def test_explains_empty_and_missing_paths(self):
        self.assertEqual(execute_tool("list_files", {}), "The folder is empty")
        self.assertEqual(
            execute_tool("list_files", {"path": "missing"}), "There is no folder called missing"
        )
        self.assertEqual(
            execute_tool("read_file", {"path": "missing.txt"}), "There is no file called missing.txt"
        )
        (self.workspace / "empty.txt").touch()
        self.assertEqual(execute_tool("read_file", {"path": "empty.txt"}), "The file is empty")

    def test_long_reads_are_cut_at_the_limit(self):
        prefix = "a" * files.MAX_CHARS
        (self.workspace / "long.txt").write_text(prefix + "z", encoding="utf-8")
        result = execute_tool("read_file", {"path": "long.txt"})
        self.assertEqual(result, f"{prefix}\n\n(Cut: this is the first {files.MAX_CHARS} characters)")

    def test_blocks_traversal_and_absolute_paths_outside_the_workspace(self):
        secret = self.workspace.parent / "secret.txt"
        secret.write_text("outside", encoding="utf-8")
        for path in ("../secret.txt", "notes/../../secret.txt", str(secret)):
            with self.subTest(path=path):
                self.assertIn("outside the workspace", execute_tool("read_file", {"path": path}))
                self.assertIn(
                    "outside the workspace", execute_tool("write_file", {"path": path, "content": "x"})
                )
                self.assertIn(
                    "outside the workspace", execute_tool("append_file", {"path": path, "content": "x"})
                )
                self.assertIn("outside the workspace", execute_tool("delete_file", {"path": path}))
        self.assertIn("outside the workspace", execute_tool("list_files", {"path": ".."}))
        self.assertEqual(secret.read_text(encoding="utf-8"), "outside")

    def test_blocks_symlinks_outside_the_workspace(self):
        secret = self.workspace.parent / "secret.txt"
        secret.write_text("outside", encoding="utf-8")
        try:
            (self.workspace / "link.txt").symlink_to(secret)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows symlink creation requires Developer Mode or elevated privileges")
            raise
        self.assertIn("outside the workspace", execute_tool("read_file", {"path": "link.txt"}))
        self.assertIn(
            "outside the workspace", execute_tool("write_file", {"path": "link.txt", "content": "x"})
        )
        self.assertEqual(secret.read_text(encoding="utf-8"), "outside")

    def test_writing_the_workspace_root_is_rejected_before_staging(self):
        with patch.object(files, "NamedTemporaryFile") as stage:
            self.assertIn("is a folder", execute_tool("write_file", {"path": ".", "content": "x"}))
        stage.assert_not_called()

    @skipUnless(os.name == "nt", "Windows reserved names")
    def test_rejects_windows_device_names_and_alternate_streams(self):
        for path in ("NUL.txt", "notes.txt:stream"):
            with self.subTest(path=path):
                result = execute_tool("write_file", {"path": path, "content": "x"})
                self.assertIn("reserved path name", result)
