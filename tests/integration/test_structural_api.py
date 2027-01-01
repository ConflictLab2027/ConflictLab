"""Real Git baseline and independent agent comparisons in disposable storage."""

import os

import pytest

API = "/api/changes/project/1/structural"


@pytest.fixture
def lab_source():
    return {"sample.py": b"def total(a):\n    return a\n",
            "helper.py": b"x = 1\n"}


def edit_agents(lab):
    for root in (lab.path_a, lab.path_b):
        (root / "sample.py").write_bytes(b"def total(a, b=1):\n    return a + b\n")
    (lab.path_a / "helper.py").write_bytes(b"# formatting only\nx=1\n")
    (lab.path_b / "helper.py").write_bytes(b"x = 9\n")
    (lab.path_a / "extra.py").write_bytes(b"def fresh(): return '<img src=x>'\n")


def test_verified_commit_and_agent_matches(lab):
    edit_agents(lab)
    # A changed original checkout must not replace the captured Git snapshot.
    original = lab.source / "sample.py"
    original.write_bytes(b"uncommitted = 123\n")
    res = lab.client.get(API)
    assert res.status_code == 200 and res.headers["cache-control"] == "no-store"
    report = res.json()
    assert report["baseline_commit"] == lab.baseline["commit_id"]
    assert not report["partial"] and report["identical_pairs"] == 2
    a, b = (report["agents"][name]["files"] for name in ("agent_a", "agent_b"))
    assert [r["status"] for r in a] == ["changed", "unchanged_ast", "changed"]
    assert a[0]["baseline_source"] is None
    assert b[0]["records"][0]["kind"] == "variable"
    assert b[1]["baseline_source"] == "def total(a):\n    return a\n"
    assert all(row["identical"] for row in b[1]["records"])
    assert original.read_bytes() == b"uncommitted = 123\n"
    assert lab.client.get(API).json() == report


def test_file_removal_invalid_and_excluded_paths(lab):
    # Move only a disposable fixture file to simulate a removed Python module.
    (lab.path_a / "sample.py").rename(lab.path_a / "sample.txt")
    (lab.path_b / "sample.py").write_bytes(b"def oops(:")
    (lab.path_b / ".env.hidden.py").write_bytes(b"restricted_fixture = True\n")
    (lab.path_b / "encoding.py").write_bytes(b"\xff")
    response = lab.client.get(API)
    assert "restricted_fixture" not in response.text and ".env.hidden" not in response.text
    report = response.json()
    assert report["partial"] and report["identical_pairs"] == 0
    deleted, = report["agents"]["agent_a"]["files"]
    assert deleted["agent_source"] is None
    assert {r["change"] for r in deleted["records"]} == {"deleted"}
    skipped, invalid = report["agents"]["agent_b"]["files"]
    assert skipped["status"] == "skipped" and invalid["status"] == "invalid"
    assert not invalid["records"] and "line 1" in invalid["reason"]


def test_refuse_unsafe_or_mismatched_workspaces(lab, monkeypatch):
    from backend.change_detector import structural_service as service
    assert lab.client.get("/api/changes/project/999/structural").status_code == 404
    assert lab.client.get("/api/changes/project/0/structural").status_code == 422
    (lab.path_b / "linked.py").hardlink_to(lab.path_b / "sample.py")
    (lab.path_a / "helper.py").write_bytes(b"x = 5\n")
    report = lab.client.get(API).json()
    assert report["partial"] and report["agents"]["agent_b"]["error"]
    assert report["agents"]["agent_a"]["files"][0]["records"]
    real = service.get_agent_workspace
    monkeypatch.setattr(service, "get_agent_workspace",
                        lambda *args: dict(real(*args), baseline_hash="0" * 64))
    response = lab.client.get(API)
    assert all(r["error"] for r in response.json()["agents"].values())
    assert str(lab.root) not in response.text
    monkeypatch.setattr(service, "get_baseline",
                        lambda _: dict(lab.baseline, manifest_hash="0" * 64))
    assert lab.client.get(API).status_code == 409


def test_limits_and_scan_race(lab, monkeypatch):
    from backend.change_detector import structural_service as service
    edit_agents(lab)
    monkeypatch.setattr(service, "MAX_PATHS", 1)
    monkeypatch.setattr(service, "MAX_OUTPUT", 10)
    report = lab.client.get(API).json()
    a = report["agents"]["agent_a"]
    assert report["partial"] and a["omitted"] == 2
    assert a["files"][0]["status"] == "skipped" and "agent_source" not in a["files"][0]
    read = service.read_agent_content

    def race(project, agent, path, digest):
        if agent == "agent_a":
            (lab.path_a / path).write_bytes(b"changed = True\n")
        return read(project, agent, path, digest)

    monkeypatch.setattr(service, "read_agent_content", race)
    assert lab.client.get(API).json()["agents"]["agent_a"]["error"]


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge test")
def test_structural_browser(lab):
    from browser_runner import run_browser
    edit_agents(lab)
    run_browser("structural_browser.cjs", "structural")
    assert (lab.source / "helper.py").read_bytes() == b"x = 1\n"
