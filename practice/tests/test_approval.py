import pytest

from agent.execute_tool import DENIED, execute_tool
from agent.tools import TOOLS, files


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    folder = (tmp_path / "workspace").resolve()
    folder.mkdir()
    (folder / "todo.txt").write_text("Buy milk\n", encoding="utf-8")
    monkeypatch.setattr(files, "WORKSPACE", folder)
    return folder


@pytest.mark.parametrize(
    ("name", "args", "expected"),
    [
        ("write_file", {"path": "todo.txt", "content": "Call the bank\n"}, "Call the bank\n"),
        ("append_file", {"path": "todo.txt", "content": "Call the bank\n"}, "Buy milk\nCall the bank\n"),
        ("delete_file", {"path": "todo.txt"}, None),
    ],
)
def test_file_change_needs_explicit_approval(workspace, name, args, expected):
    todo = workspace / "todo.txt"
    assert execute_tool(name, args) == DENIED
    assert execute_tool(name, args, approve=lambda name, args: False) == DENIED
    assert todo.read_text(encoding="utf-8") == "Buy milk\n"

    requests = []

    def approve(tool_name, checked_args):
        requests.append((tool_name, checked_args))
        assert todo.read_text(encoding="utf-8") == "Buy milk\n"
        return True

    execute_tool(name, args, approve=approve)
    assert requests == [(name, args)]
    if expected is None:
        assert not todo.exists()
    else:
        assert todo.read_text(encoding="utf-8") == expected


def test_reading_does_not_request_approval(workspace):
    def unexpected_approval(name, args):
        pytest.fail("Reading should not request approval")

    assert execute_tool("read_file", {"path": "todo.txt"}, approve=unexpected_approval) == "Buy milk\n"


def test_invalid_arguments_do_not_request_approval(workspace):
    def unexpected_approval(name, args):
        pytest.fail("Invalid arguments should be rejected before approval")

    assert "Invalid arguments" in execute_tool("write_file", {"path": "todo.txt"}, approve=unexpected_approval)


def test_which_tools_need_approval():
    assert {tool.name for tool in TOOLS.values() if tool.needs_approval} == {
        "write_file",
        "append_file",
        "delete_file",
    }
