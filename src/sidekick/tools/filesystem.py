from pathlib import Path
from langchain.tools import tool


WORKSPACE_DIR = (Path.cwd() / "workspace").resolve()


def get_safe_path(file_path: str) -> Path:
    """
    Resolve a file path and make sure it stays inside the workspace.
    """

    target_path = (WORKSPACE_DIR / file_path).resolve()

    if not target_path.is_relative_to(WORKSPACE_DIR):
        raise ValueError("Access denied: path is outside the workspace.")

    return target_path


def generate_directory_tree(directory: Path, prefix: str = "") -> list[str]:
    """
    Generate a tree-style representation of a directory.
    """

    results = []

    items = sorted(
        directory.iterdir(),
        key=lambda path: (path.is_file(), path.name.lower())
    )

    for index, item in enumerate(items):

        is_last = index == len(items) - 1

        if is_last:
            connector = "└── "
        else:
            connector = "├── "

        results.append(f"{prefix}{connector}{item.name}")

        if item.is_dir():
            if is_last:
                next_prefix = prefix + "    "
            else:
                next_prefix = prefix + "│   "

            results.extend(
                generate_directory_tree(item, next_prefix)
            )

    return results


@tool
def list_workspace_files() -> str:
    """
    Display all files and folders inside Sidekick's workspace as a directory tree.
    Use this when the user asks what files and folders are available.
    """

    if not WORKSPACE_DIR.exists():
        return "The workspace directory does not exist."

    results = generate_directory_tree(WORKSPACE_DIR)

    if not results:
        return "The workspace is currently empty."

    return (
        "Workspace contents:\n"
        "workspace/\n"
        + "\n".join(results)
    )
    



@tool
def read_file(file_path: str) -> str:
    """
    Read a text file from Sidekick's workspace.
    Use this when the user asks to read, inspect, or summarize a workspace file.
    """

    try:
        target_path = get_safe_path(file_path)

        if not target_path.exists():
            return f"File not found: {file_path}"

        if not target_path.is_file():
            return f"This is not a file: {file_path}"

        content = target_path.read_text(encoding="utf-8")

        # Prevent very large files from overwhelming the model.
        return content[:20000]

    except (ValueError, OSError, UnicodeDecodeError) as error:
        return f"Could not read the file: {error}"


@tool
def create_file(file_path: str, content: str) -> str:
    """
    Create a new text file inside Sidekick's workspace.
    Use this when the user asks to save information as a new file.
    Do not overwrite an existing file.
    """

    try:
        target_path = get_safe_path(file_path)

        if target_path.exists():
            return f"File already exists: {file_path}. No changes were made."

        if not target_path.parent.exists():
            return "The destination folder does not exist."

        if not target_path.parent.is_dir():
            return "The destination is not a valid folder."

        target_path.write_text(content, encoding="utf-8")

        return f"Successfully created file: {file_path}"

    except (ValueError, OSError) as error:
        return f"Could not create the file: {error}"



@tool
def append_to_file(file_path: str, content: str) -> str:
    """
    Append new text to the end of an existing text file
    inside Sidekick's workspace.

    Use this when the user asks to add information to an
    existing file without removing its current content.
    """

    try:
        target_path = get_safe_path(file_path)

        if not target_path.exists():
            return f"File not found: {file_path}"

        if not target_path.is_file():
            return f"This is not a file: {file_path}"

        with target_path.open("a", encoding="utf-8") as file:
            file.write("\n" + content)

        return f"Successfully appended content to: {file_path}"

    except (ValueError, OSError) as error:
        return f"Could not update the file: {error}"


@tool
def delete_file(file_path: str) -> str:
    """
    Delete an existing file from Sidekick's workspace.
    Use this when the user explicitly asks to delete a file.
    Human approval is required before execution.
    """
    try:
        target_path = get_safe_path(file_path)

        if not target_path.exists():
            return f"File not found: {file_path}"

        if not target_path.is_file():
            return f"This is not a file: {file_path}"

        target_path.unlink()

        return f"Successfully deleted file: {file_path}"

    except (ValueError, OSError) as error:
        return f"Could not delete the file: {error}"


@tool
def create_folder(folder_path: str) -> str:
    """
    Create a new folder inside Sidekick's workspace.
    Use this when the user asks to organize files into folders.
    Human approval is required before execution.
    """
    try:
        target_path = get_safe_path(folder_path)

        if target_path.exists():
            return f"Folder or file already exists: {folder_path}"

        target_path.mkdir(parents=True)

        return f"Successfully created folder: {folder_path}"

    except (ValueError, OSError) as error:
        return f"Could not create folder: {error}"


