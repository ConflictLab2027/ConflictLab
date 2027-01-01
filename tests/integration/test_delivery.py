"""Offline M15 integration. Only disposable local roots and controlled edits."""
import logging
import os
from pathlib import Path
from types import SimpleNamespace
import socket
import tempfile
from threading import Thread
import time
from zipfile import ZipFile

import pytest


@pytest.fixture
def clean(monkeypatch):
    if os.getenv("CONFLICTLAB_TEMP_GIT_TESTS")!="1":
        pytest.skip("Private Windows Temp Git fixtures only")
    from fastapi.testclient import TestClient
    from backend.config import settings
    with tempfile.TemporaryDirectory(prefix="cl15_") as target:
        folder=Path(target).resolve()
        assert folder.parent==Path(tempfile.gettempdir()).resolve()
        monkeypatch.setattr(logging.getLogger("conflictlab"),"handlers",[logging.NullHandler()])
        monkeypatch.setattr(settings,"log_file",folder/"logs/app.log")
        monkeypatch.setattr(settings,"workspaces_dir",folder/"workspaces")
        monkeypatch.setattr(settings,"database_path",folder/"data/local.db")
        from backend import database
        monkeypatch.setattr(database,"DATABASE_PATH",settings.database_path)
        from backend.main import app

        def move_to(new):
            monkeypatch.setattr(settings,"database_path",new/"data/conflictlab.db")
            monkeypatch.setattr(database,"DATABASE_PATH",settings.database_path)
            monkeypatch.setattr(settings,"workspaces_dir",new/"workspaces")

        yield SimpleNamespace(folder=folder, connect=lambda: TestClient(app), settings=settings,
                              change=move_to, db=settings.database_path, work=settings.workspaces_dir)


def test_end_to_end_restart_and_restore(clean):
    from backend.maintenance import backup, restore
    from backend.agents.task_database import create_task, get_task
    from backend.agents.task_lifecycle import request_cancellation, transition_task
    from test_application_api import fixture_task, identity
    from backend.resolver.context import digest

    source=clean.folder/"input"
    source.mkdir()
    original="def price(x):\n    return x\n"
    (source/"sample.py").write_bytes(original.encode())
    (source/".env").write_text("test marker only")
    with clean.connect() as c:
        assert c.get("/api/projects").json()==[]
        assert c.post("/api/projects",json={"name":"Local acceptance"}).status_code==201
        response=c.post("/api/repositories/import/local",json={"project_id":1,"source_path":str(source)})
        assert response.status_code==201,response.text
        repo=response.json()["id"]
        assert not (clean.work/"original"/repo/".env").exists()
        assert c.post("/api/experiments",json={"project_id":1,"name":"Persistent trial"}).status_code==201
        agents=[]
        for name,op in (("agent-a","+ 1"),("agent-b","* 2")):
            r=c.post("/api/workspaces/project/1/"+name)
            assert r.status_code==201,r.text
            agent=r.json()
            agents.append(agent)
            url=fixture_task(agent,[dict(operation="modify",path="sample.py",
                                        content=original.replace("return x","return x "+op))])
            applied=c.post(url+"/apply",json={**identity(agent),"confirmed":True})
            assert applied.status_code==200,applied.text
            assert not applied.json()["code_executed"] and not applied.json()["commit_created"]
        report=c.get("/api/conflicts/project/1")
        assert report.json()["status"]=="review" and report.headers["X-Conflict-Snapshot"]==digest(report.json())
        assert c.get("/api/repositories/project/1/baseline/verify").json()["integrity_valid"]
        assert (source/"sample.py").read_bytes()==original.encode()
        assert (clean.work/"original"/repo/"sample.py").read_bytes()==original.encode()
        with pytest.raises(RuntimeError,match="in use"):
            backup(clean.db,clean.work,clean.folder/"blocked")
        pending=[]
        for agent in agents:
            task=create_task(**identity(agent),instruction="Interrupted")["id"]
            transition_task(task,"preparing")
            transition_task(task,"generating")
            pending.append(task)
        request_cancellation(pending[1])
    with pytest.raises(ValueError,match="recover"):
        backup(clean.db,clean.work,clean.folder/"wait")
    with clean.connect() as c:
        assert [get_task(k)["status"] for k in pending]==["failed","cancelled"]
        assert c.get("/api/dashboard").json()["total_experiments"]==1
        assert c.get("/api/conflicts/project/1").json()==report.json()
    copy=clean.folder/"copy"
    dest=clean.folder/"restored"
    sig=backup(clean.db,clean.work,copy)
    with pytest.raises(ValueError):
        restore(copy,dest,"0"*64)
    assert not dest.exists()
    restore(copy,dest,sig)
    with pytest.raises(ValueError):
        restore(copy,dest,sig)
    clean.change(dest)
    with clean.connect() as c:
        assert c.get("/api/experiments").json()[0]["name"]=="Persistent trial"
        assert c.get("/api/repositories/project/1/baseline/verify").json()["integrity_valid"]
        assert c.get("/api/conflicts/project/1").json()==report.json()
        for row in c.get("/api/workspaces/project/1").json():
            assert Path(row["workspace_path"]).is_relative_to(dest)
        assert get_task(pending[0])["status"]=="failed"
    (copy/"workspaces/agent_a"/repo/"sample.py").write_text("tampered")
    with pytest.raises(ValueError,match="changed"):
        restore(copy,clean.folder/"another",sig)


def test_bad_imports_and_storage_links(clean):
    from backend.maintenance import inventory
    base=clean.folder
    with clean.connect() as c:
        c.post("/api/projects",json={"name":"Import limits"}).raise_for_status()
        src=base/"input"
        src.mkdir()
        archive=base/"input.zip"
        with ZipFile(archive,"w") as a:
            a.writestr("../escaped.py","pass")
        for kind, fields in [
            ("local",dict(source_path="relative")),
            ("local",dict(source_path=str(src))),
            ("local",dict(source_path=str(clean.work))),
            ("local",dict(source_path="\\\\server\\share")),
            ("zip",dict(zip_path=str(archive))),
            ("git",dict(repository_url="file:///untrusted")),
        ]:
            assert c.post("/api/repositories/import/"+kind,json=dict(project_id=1,**fields)).status_code==400
        sample=src/"bad.py"
        sample.write_text("pass")
        (src/"alias.py").hardlink_to(sample)
        assert c.post("/api/repositories/import/local",json=dict(project_id=1,source_path=str(src))).status_code==400
        assert c.get("/api/repositories/project/1").status_code==404
        with pytest.raises(ValueError,match="Linked"):
            inventory(src)
        assert not (base/"escaped.py").exists()


def test_local_model_disconnect_and_timeout(clean,monkeypatch):
    from backend.slm.client import OllamaClient, SLMError
    with clean.connect() as client, socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url="http://127.0.0.1:"+str(sock.getsockname()[1])
        monkeypatch.setattr(clean.settings,"ollama_url",url)
        assert client.get("/api/slm/models").status_code==503
        assert client.get("/api/slm/health").json()["connected"] is False
        sock.listen()
        sock.settimeout(3)
        accepted=[]
        def slow():
            with sock.accept()[0]:
                accepted.append(True)
                time.sleep(.45)
        t=Thread(target=slow)
        t.start()
        monkeypatch.setattr(clean.settings,"model_timeout",.1)
        with pytest.raises(SLMError,match="retry limit"):
            OllamaClient().generate("offline check","fixture",0,1024,64,retry_limit=0)
        t.join(4)
        assert accepted==[True] and not t.is_alive()


def test_health_coalescing(clean,monkeypatch):
    from backend.api import system
    calls=[]
    monkeypatch.setattr(system,"_sample",None)
    monkeypatch.setattr(system,"_sample_system",lambda:calls.append(1) or {"cpu":{}})
    with clean.connect() as c:
        for _ in range(5):
            assert c.get("/api/system/health").json()["database"]=="Operational"
        assert calls==[1]
        monkeypatch.setattr(system,"monotonic",lambda:system._sample[1]+3)
        c.get("/api/system/health").raise_for_status()
        assert len(calls)==2


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST")!="1",reason="opt-in Edge")
def test_reports_and_navigation(lab):
    from browser_runner import run_browser
    for key,git,ast in [("dependency","compatible","conflict"),("overlap","conflict","conflict"),
                         ("independent","compatible","compatible")]:
        url="/api/reports/demo/"+key
        data=lab.client.get(url).json()
        assert data==lab.client.get(url).json()
        assert data["git"]["prediction"]==git and data["ast"]["prediction"]==ast
        assert not any(data[k] for k in ("inference","executed","workspace_modified"))
    assert lab.client.get("/api/reports/demo/unknown").status_code==422
    run_browser("reports_browser.cjs","fixture")
