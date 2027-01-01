"""Exercise actual project routes against the isolated Git/SQLite fixture."""

import os

import pytest

from browser_runner import run_browser

API = "/api/ast/project/1/"


@pytest.fixture
def lab_source():
    return {"sample.py": b"class Example:\n    def run(self): return 42\n"}


def test_independent_files_and_fresh_index(lab):
    client = lab.client
    agent = lab.path_a / "sample.py"
    agent.write_bytes(b"\xef\xbb\xbfasync def task(): pass\n")
    (lab.path_b / "sample.py").write_bytes(b"def bad(:")
    reports = []
    for workspace, status in (("original", "ok"), ("agent_a", "ok"), ("agent_b", "invalid")):
        params = {"workspace": workspace}
        index = client.get(API + "index", params=params).json()
        assert index["total_files"] == 1 and index["partial"] == (status != "ok")
        entry, = index["files"]
        assert "source" not in entry and "nodes" not in entry
        response = client.get(API + "file", params=dict(params, path="sample.py"))
        assert response.headers["cache-control"] == "no-store"
        file = response.json()
        assert entry["status"] == file["status"] == status
        assert entry["symbols"] == file["symbols"]
        assert entry["source_sha256"] == file["source_sha256"]
        assert entry["node_count"] == len(file["nodes"])
        reports.append(file)
    assert reports[0]["symbols"][1]["id"] == "sample.py::Example.run"
    assert reports[1]["symbols"][0]["kind"] == "async_function"
    assert reports[2]["error"]["line"] == 1
    agent.write_bytes(b"# replaced\n")
    assert not client.get(API + "index?workspace=agent_a").json()["files"][0]["symbols"]
    assert reports[0]["source"].encode() == (lab.source / "sample.py").read_bytes()


def test_boundary_and_missing_storage(lab):
    from backend.config import settings
    root = lab.path_a
    (root / ".env.private.py").write_bytes(b"restricted = True")
    (root / "other.txt").write_bytes(b"x = 1")
    (root / "alias.py").hardlink_to(root / "sample.py")
    for path in ("../sample.py", "C:/sample.py", ".git/config", ".env.private.py",
                 "other.txt", "sample.py", "alias.py", "unknown.py", "foo\\bar.py"):
        res = lab.client.get(API + "file", params={"workspace": "agent_a", "path": path})
        assert res.status_code == 400 and str(root) not in res.text
    assert lab.client.get(API + "index?workspace=agent_a").json()["total_files"] == 0
    assert lab.client.get(API + "index?workspace=unknown").status_code == 422
    assert lab.client.get("/api/ast/project/2/index").status_code == 400
    assert lab.client.get("/api/ast/project/9223372036854775808/index").status_code == 422
    previous = settings.workspaces_dir
    try:
        settings.workspaces_dir = lab.root / "absent"
        assert lab.client.get(API + "index?workspace=agent_b").status_code == 400
        assert not settings.workspaces_dir.exists()
    finally:
        settings.workspaces_dir = previous


def test_partial_index_and_limits(lab, monkeypatch):
    from backend.ast_engine import workspace
    pkg = lab.path_b / "pkg"
    pkg.mkdir()
    (pkg / "demo.pyi").write_bytes(b"def stub(x: int) -> int: ...")
    (pkg / "bad.py").write_bytes(b"\xff")
    (pkg / "large.py").write_bytes(b" " * (workspace.MAX_BYTES + 1))
    url = API + "index?workspace=agent_b"
    index = lab.client.get(url).json()
    assert index["total_files"] == 4 and index["partial"] and not index["omitted"]
    assert [e["status"] for e in index["files"]] == ["skipped", "ok", "skipped", "ok"]
    assert index["files"][1]["symbols"][0]["id"] == "pkg/demo.pyi::stub"
    for path in ("pkg/bad.py", "pkg/large.py"):
        assert lab.client.get(API + "file?workspace=agent_b&path=" + path).status_code == 422
    monkeypatch.setattr(workspace, "MAX_FILES", 1)
    assert lab.client.get(url).json()["omitted"] == 3
    monkeypatch.setattr(workspace, "MAX_FILES", 10)
    monkeypatch.setattr(workspace, "MAX_TOTAL_NODES", 1)
    limited = lab.client.get(url).json()
    assert limited["omitted"] == 2 and limited["files"][1]["status"] == "skipped"


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge test")
def test_ast_explorer(lab):
    original = (lab.source / "sample.py").read_bytes()
    (lab.path_a / "sample.py").write_bytes(
        b"class Revised:\n    async def fetch(self): return '<img src=x>'\n")
    (lab.path_a / "second.py").write_bytes(b"def another(): pass\n")
    (lab.path_b / "sample.py").write_bytes(b"def broken(:\n")
    run_browser("ast_browser.cjs", "ast")
    assert (lab.source / "sample.py").read_bytes() == original
