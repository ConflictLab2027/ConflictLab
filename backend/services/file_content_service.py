"""Read-only file content retrieval for Monaco Editor."""

from backend.services.file_access_service import (
    resolve_workspace,
    resolve_file_path,
    FileAccessError
)


MAX_FILE_SIZE = 2 * 1024 * 1024

LANGUAGE_MAP = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".md": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".xml": "xml",
    ".sql": "sql",
    ".sh": "shell",
    ".ps1": "powershell",
    ".bat": "bat",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "cpp",
    ".java": "java",
    ".txt": "plaintext",
    ".toml": "ini",
    ".ini": "ini",
    ".cfg": "ini"
}


def read_file_content(project_id, workspace_type, relative_path):
    """Read a permitted text file from a registered workspace."""

    root = resolve_workspace(project_id, workspace_type)

    file_path = resolve_file_path(root, relative_path)

    metadata = file_path.stat()

    if metadata.st_nlink > 1:
        raise FileAccessError("Hard-linked files are forbidden.")

    if metadata.st_size > MAX_FILE_SIZE:
        raise FileAccessError("File exceeds the 2 MB preview limit.")

    with file_path.open("rb") as file:
        raw = file.read(MAX_FILE_SIZE + 1)

    if len(raw) > MAX_FILE_SIZE:
        raise FileAccessError("File exceeds the preview limit.")

    if b"\x00" in raw:
        raise FileAccessError("Binary file preview is not supported.")

    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise FileAccessError(
            "Only UTF-8 text files are supported."
        ) from error

    if any(
        ord(character) < 32
        and character not in "\n\r\t\f"
        for character in content
    ):
        raise FileAccessError("Unsupported binary or control data.")

    extension = file_path.suffix.lower()

    language = LANGUAGE_MAP.get(extension, "plaintext")

    return {
        "project_id": project_id,
        "workspace_type": workspace_type,
        "name": file_path.name,
        "path": relative_path,
        "extension": extension,
        "language": language,
        "encoding": "UTF-8",
        "size": len(raw),
        "line_count": len(content.splitlines()),
        "read_only": True,
        "content": content
    }
