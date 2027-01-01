"""Only disposable lab repositories. Never feed model-generated files to Docker."""
from types import SimpleNamespace

import pytest


@pytest.fixture
def lab_source():
    return {"sample.py":b"x=1\ny=1\n", "unrelated.py":b"keep = True\n",
            "test_sample.py":b"from sample import x,y\n\ndef test_pair():\n    assert x+y in (2, 5)\n"}


def edits(lab):
    (lab.path_a / "sample.py").write_bytes(b"x=2\ny=1\n")
    (lab.path_b / "sample.py").write_bytes(b"x=1\ny=3\n")


def test_independent_preview(lab):
    from backend.merge_engine.planning import assess, prepare
    edits(lab)
    selection = SimpleNamespace(review=None, criteria="sample.py::x == 2")
    plan, sources, raw = prepare(1, selection)
    assert plan["mode"] == "independent" and plan["files"] == 3
    assert [c["path"] for c in plan["changes"]] == ["sample.py"]
    assert raw["candidate"]["unrelated.py"] == b"keep = True\n"
    assert sources["candidate"]["sample.py"] == "x=2\ny=3\n"
    checked = assess(plan, sources, selection)
    assert checked["static_passed"] and not checked["merge_eligible"]
    assert (lab.source / "sample.py").read_bytes() == b"x=1\ny=1\n"


def test_conflicts_nonpython_and_drift(lab):
    from backend.merge_engine.planning import prepare
    from backend.validator.static_checks import ValidationError
    edits(lab)
    q = SimpleNamespace(review=None, criteria="")
    (lab.path_b / "sample.py").write_bytes(b"x=3\ny=1\n")
    with pytest.raises(ValidationError, match="Conflicts"):
        prepare(1, q)
    edits(lab)
    (lab.path_a / "notes.md").write_bytes(b"additional")
    with pytest.raises(ValidationError, match="Non-Python"):
        prepare(1, q)
    (lab.source / "sample.py").write_bytes(b"x=9\n")
    with pytest.raises(ValidationError, match="Baseline changed"):
        prepare(1, q)

import io
import json
import os
from zipfile import ZipFile

API = "/api/merge/project/1/"


def preview(lab, selection=None):
    selection = selection or {}
    res = lab.client.post(API+"preview",json=selection)
    assert res.status_code == 200, res.text
    item = res.json()
    return item,dict(head=item["history"]["head"], confirmed=True, decision="accept",
                     plan_hash=item["plan"]["plan_hash"], selection=selection)


def enable(lab, monkeypatch):
    import tempfile
    from pathlib import Path
    from backend.merge_engine import service
    assert lab.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    assert not service.INTEGRATION_ENABLED
    monkeypatch.setattr(service, "INTEGRATION_ENABLED", True)


def test_off_and_rejection(lab, monkeypatch):
    edits(lab)
    info, request = preview(lab)
    assert not info["history"]["enabled"] and not info["validation"]["merge_eligible"]
    for bad in (request,dict(request,confirmed=1),dict(request,report={"status":"passed"}),
                dict(request,decision="reject")):
        assert lab.client.post(API+"decision",json=bad).status_code == 422
    assert not (lab.root/"integration").exists()
    enable(lab,monkeypatch)
    assert lab.client.post(API+"decision",json=request).status_code == 422
    assert lab.client.post(API+"decision",json=dict(request,confirmed=False)).status_code == 422
    assert lab.client.post(API+"decision",json=dict(request,plan_hash="0"*64)).status_code == 409
    reject=dict(request,decision="reject")
    response=lab.client.post(API+"decision",json=reject)
    assert response.status_code == 200,response.text
    state=lab.client.get(API+"history").json()
    assert [e["action"] for e in state["events"]] == ["rejected","snapshot"]
    assert state["events"][0]["tree"] == state["events"][1]["tree"]
    assert lab.client.post(API+"export",json={"head":state["head"]}).status_code == 422
    assert lab.client.post(API+"decision",json=reject).status_code == 409


@pytest.fixture
def allowed(lab,monkeypatch):
    import test_validation_docker as td
    if not td.IMAGE:
        pytest.skip("Requires the reviewed Docker test image")
    from contextlib import contextmanager
    from backend.validator import docker_runner as docker
    enable(lab,monkeypatch)
    with contextmanager(td.isolated.__wrapped__)(monkeypatch) as ids:
        real = docker.run
        def fixed(versions, timeout):
            assert set(versions)=={"baseline","agent_a","agent_b","candidate"}
            for k,choices in {"baseline":[(1,1)], "agent_a":[(2,1)], "agent_b":[(1,3),(1,4),(4,1)],
                              "candidate":[(2,3),(2,4),(4,1)]}.items():
                if not any(versions[k]=={"sample.py":f"x={x}\ny={y}\n","unrelated.py":"keep = True\n",
                          "test_sample.py":"from sample import x,y\n\ndef test_pair():\n    assert x+y in (2, 5)\n"}
                          for x,y in choices):
                    raise ValueError("Only fixed M12 fixtures allowed")
            return real(versions,timeout)
        monkeypatch.setattr(docker,"run",fixed)
        yield ids


def verify_merge(lab, key, final):
    result=lab.client.post(API+"decision",json=key)
    assert result.status_code==200,result.text
    data=result.json()
    assert data["action"]=="accepted" and data["validation"]["status"]=="passed"
    state=lab.client.get(API+"history").json()
    current,base=state["events"][:2]
    assert current["commit"]==state["head"]==data["commit"]
    assert len(set(current["parents"]))==3 and current["snapshot"]==base["commit"]
    archive=lab.client.post(API+"export",json={"head":state["head"]})
    assert archive.status_code==200
    with ZipFile(io.BytesIO(archive.content)) as z:
        assert sorted(z.namelist())==["sample.py","test_sample.py","unrelated.py"]
        assert z.read("sample.py")==final and z.read("unrelated.py")==b"keep = True\n"
    assert lab.client.post(API+"decision",json=key).status_code==409
    rollback=dict(head=state["head"],confirmed=True)
    assert lab.client.post(API+"rollback",json=dict(rollback,confirmed=False)).status_code==422
    res=lab.client.post(API+"rollback",json=rollback)
    assert res.status_code==200,res.text
    restored=lab.client.get(API+"history").json()["events"]
    assert restored[0]["action"]=="rollback" and restored[0]["tree"]==base["tree"]
    assert restored[0]["parents"]==[current["commit"]]
    assert lab.client.post(API+"rollback",json=rollback).status_code==409
    assert lab.client.post(API+"export",json={"head":state["head"]}).status_code==409
    assert (lab.source/"sample.py").read_bytes()==b"x=1\ny=1\n"
    assert (lab.path_a/"sample.py").read_bytes()==b"x=2\ny=1\n"


def test_independent_real_validation(lab,allowed):
    edits(lab)
    info,key=preview(lab,{"criteria":"pytest test_sample.py::test_pair"})
    assert info["validation"]["runtime"]["ready"]
    verify_merge(lab,key,b"x=2\ny=3\n")
    assert (lab.path_b/"sample.py").read_bytes()==b"x=1\ny=3\n"
    assert len(allowed)==4


def test_validation_failure_never_publishes(lab,allowed):
    edits(lab)
    (lab.path_b/"sample.py").write_bytes(b"x=1\ny=4\n")
    _,key=preview(lab)
    res=lab.client.post(API+"decision",json=key)
    assert res.status_code==200,res.text
    assert res.json()["action"]=="blocked" and not res.json()["committed"]
    assert not lab.client.get(API+"history").json()["events"]
    assert not (lab.root/"integration").exists()
    assert len(allowed)==4


def test_reviewed_resolution(lab,allowed):
    import test_resolution_api as studio
    edits(lab)
    (lab.path_b/"sample.py").write_bytes(b"x=4\ny=1\n")
    info,key=studio.preview(lab)
    q=dict(key,patch=studio.patch("x=4\n"))
    candidate=lab.client.post(studio.API+"manual",json=q).json()
    review=dict(q,candidate_id=candidate["candidate_id"],decision="approved")
    assert lab.client.post(studio.API+"decision",json=review).status_code==200
    assert lab.client.post(API+"preview",json={"review":dict(review,decision="rejected")}).status_code==422
    info,request=preview(lab,{"review":review})
    assert info["plan"]["mode"]=="resolution"
    verify_merge(lab,request,b"x=4\ny=1\n")
    assert len(allowed)==4


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge")
def test_merge_browser(lab, allowed):
    from browser_runner import run_browser
    edits(lab)
    run_browser("merge_browser.cjs","fixture")
    assert len(allowed)==4
    events=lab.client.get(API+"history").json()["events"]
    assert [e["action"] for e in events]==["rollback","accepted","rejected","snapshot"]
    assert events[0]["tree"]==events[-1]["tree"]
    assert (lab.source/"sample.py").read_bytes()==b"x=1\ny=1\n"


def test_lost_ack_and_interrupted_publication(lab,monkeypatch):
    from backend.merge_engine import journal
    enable(lab,monkeypatch)
    edits(lab)
    _,key=preview(lab)
    key["decision"]="reject"
    publish=journal._publish

    def before(*args):
        raise OSError("interrupted before ref update")

    monkeypatch.setattr(journal,"_publish",before)
    assert lab.client.post(API+"decision",json=key).status_code==409
    assert lab.client.get(API+"history").json()["events"]==[]

    def after(*args):
        publish(*args)
        raise OSError("lost response")

    monkeypatch.setattr(journal,"_publish",after)
    assert lab.client.post(API+"decision",json=key).status_code==409
    events=lab.client.get(API+"history").json()["events"]
    assert [e["action"] for e in events]==["rejected","snapshot"]
    assert lab.client.post(API+"decision",json=key).status_code==409
    repo=lab.root/"integration"/events[0]["repository"]
    (repo/".git"/"config").write_bytes(b"[unexpected]\n")
    assert lab.client.get(API+"history").status_code==422


def test_preview_keeps_unrelated_assets(lab,monkeypatch):
    from backend.merge_engine import journal
    from backend.validator.static_checks import ValidationError
    from backend.merge_engine.planning import safe_names, independent, manifest
    from pathlib import Path
    import tempfile
    assert lab.root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    files={"assets/nested/item.dat":b"\x00\xfe\x02", "sample.py":b"value=2\n","empty.txt":b""}
    repo=lab.root/"test-assets"
    journal._initialize(repo)
    journal._check(repo)
    tree=journal._tree(repo,files)
    assert journal._files(repo,tree,manifest(files))==files
    with pytest.raises(ValidationError):
        journal._files(repo,tree,"0"*64)
    for paths in (["D/m.py","d/q.py"],["foo.py","foo.py/x.py"],["a.py","A.py"]):
        with pytest.raises(ValidationError):
            safe_names(paths)
    for bad in ("../x.py", ".git/HEAD", "secrets.json", "NUL"):
        with pytest.raises(ValueError):
            safe_names([bad])
    assert independent({"a.py":"a=1"}, {}, {"a.py":"a=1","b.py":"x=2"})=={"b.py":"x=2"}
    with pytest.raises(ValidationError):
        independent({"a.py":"a=1"}, {}, {"a.py":"a=2"})
