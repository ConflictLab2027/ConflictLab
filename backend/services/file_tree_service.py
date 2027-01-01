"""Read-only repository file tree generation."""

import stat

from backend.services.file_access_service import (
    resolve_workspace,
    resolve_file_path,
    is_blocked_name,
    FileAccessError
)

from backend.services.repository_service import is_link


MAX_TREE_ENTRIES = 20000
MAX_TREE_DEPTH = 50


def build_file_tree(project_id, workspace_type):
    """Generate a bounded directory tree for a registered workspace."""

    root = resolve_workspace(project_id, workspace_type)

    entry_count = 0
    file_count = 0
    directory_count = 0

    def scan_directory(directory, depth):

        nonlocal entry_count, file_count, directory_count

        if depth > MAX_TREE_DEPTH:
            raise FileAccessError("Maximum directory depth exceeded.")

        children = []

        for item in directory.iterdir():

            entry_count += 1

            if entry_count > MAX_TREE_ENTRIES:
                raise FileAccessError("Maximum tree size exceeded.")

            if is_blocked_name(item.name):
                continue

            if is_link(item):
                continue

            if not item.resolve().is_relative_to(root):
                continue

            relative_path = item.relative_to(root).as_posix()

            mode = item.stat().st_mode

            if stat.S_ISDIR(mode):

                directory_count += 1

                children.append({
                    "name": item.name,
                    "path": relative_path,
                    "type": "directory",
                    "children": scan_directory(item, depth + 1)
                })

            elif stat.S_ISREG(mode):

                try:
                    safe_file = resolve_file_path(root, relative_path)
                except FileAccessError:
                    continue

                file_count += 1

                children.append({
                    "name": item.name,
                    "path": relative_path,
                    "type": "file",
                    "extension": item.suffix.lower(),
                    "size": safe_file.stat().st_size
                })

        children.sort(
            key=lambda item: (
                item["type"] != "directory",
                item["name"].casefold()
            )
        )

        return children

    tree = scan_directory(root, 0)

    return {
        "project_id": project_id,
        "workspace_type": workspace_type,
        "file_count": file_count,
        "directory_count": directory_count,
        "tree": tree
    }
