import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import BaseModel, Field

from agent.tools.tool import Tool


WORKSPACE = Path(__file__).resolve().parents[3] / "workspace"
MAX_CHARS = 20_000


def safe_path(path: str) -> Path:
    requested_path = Path(path)
    if requested_path.anchor and not requested_path.is_relative_to(WORKSPACE):
        raise ValueError(f"{path} is outside the workspace, so you can't use it")

    if os.name == "nt":
        path_parts = requested_path.parts[1:] if requested_path.anchor else requested_path.parts
        if any(os.path.isreserved(part) for part in path_parts):
            raise ValueError(f"{path} contains a reserved path name")

    # Resolve traversal and links before checking where the path leads.
    full_path = (WORKSPACE / requested_path).resolve()
    if not full_path.is_relative_to(WORKSPACE):
        raise ValueError(f"{path} is outside the workspace, so you can't use it")
    return full_path


class ListFilesArgs(BaseModel):
    path: str = Field(default=".", description="The folder, relative to the workspace")


def list_files(args: ListFilesArgs) -> str:
    folder = safe_path(args.path)
    if not folder.is_dir():
        return f"There is no folder called {args.path}"
    names = [
        f"{item.name}/" if item.is_dir(follow_symlinks=False) else item.name
        for item in folder.iterdir()
    ]
    return "\n".join(sorted(names)) or "The folder is empty"


class ReadFileArgs(BaseModel):
    path: str = Field(description="The file, relative to the workspace")


def read_file(args: ReadFileArgs) -> str:
    file = safe_path(args.path)
    if not file.is_file():
        return f"There is no file called {args.path}"
    with file.open(encoding="utf-8") as source:
        text = source.read(MAX_CHARS + 1)
    if len(text) > MAX_CHARS:
        return f"{text[:MAX_CHARS]}\n\n(Cut: this is the first {MAX_CHARS} characters)"
    return text or "The file is empty"


class WriteFileArgs(BaseModel):
    path: str = Field(description="The file, relative to the workspace")
    content: str = Field(description="The full new content of the file")


def write_file(args: WriteFileArgs) -> str:
    file = safe_path(args.path)
    if file == WORKSPACE or file.is_dir():
        raise IsADirectoryError(f"{args.path} is a folder. Give a file path instead")
    file.parent.mkdir(parents=True, exist_ok=True)

    # Publish the new text only once the full write has succeeded.
    target = NamedTemporaryFile(mode="w", encoding="utf-8", dir=file.parent, delete=False)
    staged_file = Path(target.name)
    try:
        with target:
            target.write(args.content)
        staged_file.replace(file)
    finally:
        staged_file.unlink(missing_ok=True)
    return f"Wrote {len(args.content)} characters to {args.path}"


class AppendFileArgs(BaseModel):
    path: str = Field(description="The file, relative to the workspace")
    content: str = Field(description="The text to add at the end")


def append_file(args: AppendFileArgs) -> str:
    file = safe_path(args.path)
    if not file.is_file():
        return f"There is no file called {args.path}"
    with file.open("a", encoding="utf-8") as opened:
        opened.write(args.content)
    return f"Added {len(args.content)} characters to {args.path}"


class DeleteFileArgs(BaseModel):
    path: str = Field(description="The file, relative to the workspace")


def delete_file(args: DeleteFileArgs) -> str:
    file = safe_path(args.path)
    if not file.is_file():
        return f"There is no file called {args.path}"
    file.unlink()
    return f"Deleted {args.path}"


list_files_tool = Tool(
    name="list_files",
    description="List files and folders in the workspace. Folders end with /",
    args=ListFilesArgs,
    execute=list_files,
)

read_file_tool = Tool(
    name="read_file",
    description="Read a UTF-8 text file in the workspace",
    args=ReadFileArgs,
    execute=read_file,
)

write_file_tool = Tool(
    name="write_file",
    description=(
        "Create a text file in the workspace, or replace its full content. "
        "For partial edits, read the file first and then write the full updated text"
    ),
    args=WriteFileArgs,
    execute=write_file,
    needs_approval=True,
)

append_file_tool = Tool(
    name="append_file",
    description="Add text to the end of an existing text file in the workspace",
    args=AppendFileArgs,
    execute=append_file,
    needs_approval=True,
)

delete_file_tool = Tool(
    name="delete_file",
    description="Permanently delete one file in the workspace",
    args=DeleteFileArgs,
    execute=delete_file,
    needs_approval=True,
)
