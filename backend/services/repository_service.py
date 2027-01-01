"""Safe local repository importing for Conflict Lab."""

import shutil
import stat
from pathlib import Path
from uuid import uuid4

from backend.config import settings


EXCLUDED_DIRECTORIES = {
    ".git", ".ssh", ".aws", ".idea", ".vscode", ".venv",
    "venv", "env", "__pycache__", "node_modules",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "dist", "build", ".tox"
}

EXCLUDED_FILES = {
    ".env", "credentials.json", "secrets.json",
    "id_rsa", "id_ed25519"
}

EXCLUDED_EXTENSIONS = {
    ".pyc", ".pyo", ".pem", ".key", ".pfx", ".p12"
}

MAX_FILES = 10000
MAX_BYTES = 200 * 1024 * 1024


class RepositoryImportError(ValueError):
    """Raised when a repository cannot be imported."""


def is_link(path: Path) -> bool:
    info = path.lstat()
    return (
        path.is_symlink()
        or bool(
            getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        )
    )


def import_local_project(source_path: str) -> dict:
    """Copy a local Python project into managed storage."""

    managed_root = settings.workspaces_dir / "original"

    for component in (managed_root, *managed_root.parents):
        if component.exists() or component.is_symlink():
            if is_link(component):
                raise RepositoryImportError(
                    "Linked repository storage is prohibited."
                )

    if "\0" in source_path or source_path.replace("/", "\\").startswith("\\\\"):
        raise RepositoryImportError("Use a local folder path.")
    raw_source = Path(source_path).expanduser()

    if not raw_source.is_absolute():
        raise RepositoryImportError(
            "An absolute folder path is required."
        )

    if not raw_source.is_dir():
        raise RepositoryImportError(
            "Source directory does not exist."
        )

    if any(is_link(p) for p in (raw_source, *raw_source.parents)):
        raise RepositoryImportError(
            "Linked directories are not supported."
        )

    source = raw_source.resolve()
    application = settings.base_dir.resolve()
    workspace = settings.workspaces_dir.resolve()

    for protected in (application, workspace):
        if (
            source == protected
            or source.is_relative_to(protected)
            or protected.is_relative_to(source)
        ):
            raise RepositoryImportError(
                "Cannot import Conflict Lab or its parent directories."
            )

    if source == Path(source.anchor):
        raise RepositoryImportError(
            "Cannot import an entire drive."
        )

    storage = workspace / "original"
    storage.mkdir(parents=True, exist_ok=True)

    repository_id = uuid4().hex
    destination = storage / repository_id
    destination.mkdir(exist_ok=False)

    file_count = 0
    python_count = 0
    total_bytes = 0

    try:
        pending = [(source, destination)]

        while pending:
            current, target = pending.pop()

            for item in current.iterdir():
                name = item.name.lower()

                if is_link(item):
                    continue

                if item.is_dir():
                    if name in EXCLUDED_DIRECTORIES:
                        continue

                    child = target / item.name
                    child.mkdir()
                    pending.append((item, child))
                    continue

                if not item.is_file():
                    continue

                if (
                    name in EXCLUDED_FILES
                    or name.startswith(".env.")
                    or item.suffix.lower() in EXCLUDED_EXTENSIONS
                ):
                    continue

                if item.stat().st_nlink != 1:
                    raise RepositoryImportError("Hard-linked files are not supported.")
                file_count += 1
                total_bytes += item.stat().st_size

                if file_count > MAX_FILES:
                    raise RepositoryImportError(
                        "Repository exceeds the file limit."
                    )

                if total_bytes > MAX_BYTES:
                    raise RepositoryImportError(
                        "Repository exceeds the 200 MB limit."
                    )

                shutil.copy2(item, target / item.name)

                if item.suffix.lower() == ".py":
                    python_count += 1

        if python_count == 0:
            raise RepositoryImportError(
                "No Python source files were found."
            )

        return {
            "repository_id": repository_id,
            "name": source.name,
            "workspace_path": str(destination),
            "file_count": file_count,
            "python_file_count": python_count,
            "total_bytes": total_bytes,
            "status": "imported",
        }

    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
