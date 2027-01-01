"""Read-only, on-demand analysis of registered Python workspaces."""

import os
from pathlib import Path

from backend.config import settings
from backend.services.agent_commit_service import COMMIT_LOCK
from backend.services.file_access_service import (
    FileAccessError, SUPPORTED_WORKSPACES, resolve_file_path, resolve_workspace,
)
from backend.services.file_tree_service import build_file_tree
from backend.ast_engine.analysis import AnalysisLimit, MAX_BYTES, SCHEMA, analyze_source


MAX_FILES = 512
MAX_TOTAL_BYTES = 4 * 1024 * 1024
MAX_TOTAL_NODES = 180000
MAX_SYMBOL_BYTES = 4 * 1024 * 1024
SUFFIXES = {".py", ".pyi"}


def _root(project_id, workspace):
    # Workspace provisioning is a separate operation.
    if workspace not in SUPPORTED_WORKSPACES or not (settings.workspaces_dir / workspace).is_dir():
        raise FileAccessError("Workspace unavailable.")
    return resolve_workspace(project_id, workspace)


def _identity(info):
    return info.st_dev, info.st_ino, info.st_nlink, info.st_size, info.st_mtime_ns


def _snapshot(root, path):
    file = resolve_file_path(root, path)
    if file.suffix.lower() not in SUFFIXES:
        raise FileAccessError("Python files only.")
    original = file.stat()
    if original.st_size > MAX_BYTES:
        raise AnalysisLimit("Python source exceeds 256 KiB.")
    with file.open("rb") as handle:
        if original.st_nlink != 1 or _identity(os.fstat(handle.fileno())) != _identity(original):
            raise FileAccessError("File changed.")
        data = handle.read(MAX_BYTES + 1)
        if len(data) != original.st_size or _identity(os.fstat(handle.fileno())) != _identity(original):
            raise FileAccessError("File changed.")
    if _identity(resolve_file_path(root, path).stat()) != _identity(original):
        raise FileAccessError("File changed.")
    try:
        return file.relative_to(root).as_posix(), data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AnalysisLimit("UTF-8 source required.") from exc


def inspect_file(project_id, workspace, path):
    with COMMIT_LOCK:
        canonical, source = _snapshot(_root(project_id, workspace), path)
    return dict(analyze_source(source, canonical), project_id=project_id, workspace=workspace)


def _python_files(entries):
    for entry in entries:
        if entry["type"] == "directory":
            yield from _python_files(entry["children"])
        elif entry["extension"] in SUFFIXES:
            yield entry


def index_workspace(project_id, workspace):
    with COMMIT_LOCK:
        root = _root(project_id, workspace)
        tree = build_file_tree(project_id, workspace)
    candidates = list(_python_files(tree["tree"]))
    files = []
    remaining, nodes, symbols = MAX_TOTAL_BYTES, MAX_TOTAL_NODES, MAX_SYMBOL_BYTES
    for item in candidates[:MAX_FILES]:
        path = item["path"]
        if nodes <= 0 or remaining <= 0 or symbols <= 0:
            break
        try:
            if item["size"] > remaining:
                raise AnalysisLimit("Index byte budget exceeded.")
            with COMMIT_LOCK:
                canonical, source = _snapshot(root, path)
            size = len(source.encode())
            if size > remaining:
                raise AnalysisLimit("Index byte budget exceeded.")
            remaining -= size
            result = analyze_source(source, canonical)
            count = len(result["nodes"])
            cost = sum(len(s["id"].encode()) + len(s["name"].encode()) + 256
                       for s in result["symbols"])
            nodes -= count
            symbols -= cost
            if nodes < 0 or symbols < 0:
                raise AnalysisLimit("Index structure budget exceeded.")
            summary = {k: result[k] for k in ("path", "status", "source_sha256", "fingerprint",
                                              "symbols", "error")}
            files.append(dict(summary, node_count=count))
        except (ValueError, OSError) as exc:
            message = str(exc) if isinstance(exc, AnalysisLimit) else "File unavailable."
            files.append({"path": path, "status": "skipped", "error": {"message": message},
                          "symbols": [], "node_count": 0})
    omitted = len(candidates) - len(files)
    return {"schema": SCHEMA, "workspace": workspace, "project_id": project_id,
            "total_files": len(candidates), "omitted": omitted, "files": files,
            "partial": bool(omitted) or any(f["status"] != "ok" for f in files)}
