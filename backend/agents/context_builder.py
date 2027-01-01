"""Bounded repository context for independent coding agents."""

import re
import hashlib

from pathlib import PurePosixPath

from backend.database import get_connection
from backend.agents.registry import get_agent
from backend.services.file_tree_service import build_file_tree
from backend.services.file_access_service import (
    resolve_workspace,
    resolve_file_path,
    FileAccessError,
)

from backend.services.agent_commit_service import COMMIT_LOCK


MAX_CONTEXT_CHARS = 6000
MAX_FILE_CHARS = 3500
MAX_SELECTED_FILES = 4
MAX_INVENTORY_FILES = 80

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".html", ".css", ".json", ".md",
    ".txt", ".toml", ".yaml", ".yml",
    ".sql", ".java", ".c", ".cpp", ".h",
}

STOP_WORDS = {
    "the", "and", "for", "with", "from",
    "this", "that", "into", "file", "code",
    "please", "should", "make", "change",
}


def tokenize(text):
    return {
        word.casefold()
        for word in re.findall(
            r"[A-Za-z][A-Za-z0-9_]*", text
        )
        if len(word) >= 3
        and word.casefold() not in STOP_WORDS
    }


def flatten_tree(nodes):
    files = []

    for node in nodes:
        if node["type"] == "directory":
            files.extend(
                flatten_tree(node.get("children", []))
            )
        elif node["type"] == "file":
            files.append(node)

    return files


def rank_files(files, instruction):
    terms = tokenize(instruction)
    instruction_lower = instruction.casefold()
    ranked = []

    for file in files:
        path = file["path"]
        suffix = PurePosixPath(path).suffix.lower()

        if suffix not in SUPPORTED_EXTENSIONS:
            continue

        path_terms = tokenize(
            path.replace("_", " ").replace("-", " ")
        )

        score = 5 * len(terms & path_terms)

        if path.casefold() in instruction_lower:
            score += 30

        if suffix == ".py":
            score += 2

        if PurePosixPath(path).name.lower() == "readme.md":
            score += 1

        ranked.append((score, path))

    ranked.sort(
        key=lambda item: (-item[0], item[1].casefold())
    )

    return [path for score, path in ranked]


def require_owned_workspace(workspace_id, agent_name):
    agent = get_agent(agent_name)

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                w.id,
                w.agent_name,
                w.repository_id,
                r.project_id
            FROM agent_workspaces AS w
            JOIN repositories AS r
                ON r.id = w.repository_id
            WHERE w.id = ?
            """,
            (workspace_id,)
        ).fetchone()

    if row is None:
        raise ValueError("Workspace does not exist.")

    if row["agent_name"] != agent.name:
        raise ValueError("Agent does not own this workspace.")

    return dict(row)


def _collect_context_unlocked(workspace_id, agent_name, instruction):
    if not isinstance(instruction, str):
        raise ValueError("Instruction must be text.")

    if not instruction.strip():
        raise ValueError("Instruction cannot be empty.")

    workspace = require_owned_workspace(
        workspace_id, agent_name
    )

    project_id = workspace["project_id"]

    tree = build_file_tree(project_id, agent_name)

    files = flatten_tree(tree["tree"])

    ranked_paths = rank_files(files, instruction)

    selected = []
    skipped = []
    remaining = MAX_CONTEXT_CHARS

    for path in ranked_paths:
        if len(selected) >= MAX_SELECTED_FILES:
            break

        if remaining <= 0:
            break

        try:
            root = resolve_workspace(
                project_id, agent_name
            )

            safe_file = resolve_file_path(root, path)

            with safe_file.open("rb") as stream:
                raw = stream.read(MAX_FILE_CHARS * 4 + 1)

            if len(raw) > MAX_FILE_CHARS * 4:
                raise FileAccessError(
                    "File exceeds byte limit."
                )

            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError as error:
                raise FileAccessError(
                    "Unsupported text encoding."
                ) from error

            if "\x00" in content:
                raise FileAccessError(
                    "Binary content rejected."
                )

            result = {"content": content}
        except (FileAccessError, OSError) as error:
            skipped.append({
                "path": path,
                "reason": str(error),
            })
            continue

        content = result["content"]

        if len(content) > MAX_FILE_CHARS:
            skipped.append({
                "path": path,
                "reason": "File exceeds context file limit",
            })
            continue

        if len(content) > remaining:
            continue

        selected.append({
            "path": path,
            "content": content,
            "characters": len(content),
            "sha256": hashlib.sha256(
                content.encode("utf-8")
            ).hexdigest(),
        })

        remaining -= len(content)

    return {
        "workspace_id": workspace_id,
        "agent_name": agent_name,
        "project_id": project_id,
        "instruction": instruction,
        "available_file_count": len(files),
        "inventory": ranked_paths[:MAX_INVENTORY_FILES],
        "selected_files": selected,
        "skipped_files": skipped,
        "context_characters": (
            MAX_CONTEXT_CHARS - remaining
        ),
    }


def collect_context(workspace_id, agent_name, instruction):
    """Collect a consistent snapshot under the shared mutation lock."""

    with COMMIT_LOCK:
        return _collect_context_unlocked(
            workspace_id,
            agent_name,
            instruction,
        )

