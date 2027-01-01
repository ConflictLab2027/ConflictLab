"""M14 offline tests. Never execute candidate code or start a container."""
from copy import deepcopy
import hashlib
import io
import json
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pytest

from backend.benchmark import metrics as m, pilot, reports


def test_confusion():
    c, n = m.PREDICTIONS
    d = m.confusion([(c,c),(c,n),(n,c),(n,n),(n,None)])
    assert [d[k] for k in ("tp","tn","fp","fn","unknown")] == [1]*5
    assert [d[k] for k in ("precision","recall","f1","accuracy")] == [0.5]*4
    assert d["coverage"] == .8
    with pytest.raises(ValueError):
        m.confusion([(c, "other")])


def test_undefined_and_uncertainty():
    c = m.confusion([("compatible","compatible")])
    assert c["precision"] is c["recall"] is c["f1"] is None and c["accuracy"]==1
    assert m.confusion([])["accuracy_ci95"] is None
    assert m.interval(50,60) == pytest.approx([.71968386836,.9068682302])
    assert m.interval(0,10)[0]==0 and m.interval(10,10)[1]==1
    assert m.distribution([1,2,3])["sd"]==1 and m.distribution([1])["sd"] is None
    assert m.resolution_stats([])["success_rate"] is None


def test_grouping_unstable_or_incomplete():
    rows = [dict(id="one", git=dict(prediction=p), ast=dict(prediction="conflict"))
            for p in ("compatible","conflict",None)]
    cases=m.detection_rows(rows, {"one":"conflict"}, {"one":"example"})
    assert len(cases)==1 and cases[0]["git"] is None and cases[0]["git_variable"]
    result=m.detection_stats(cases)
    assert result["ast"]["tp"]==1 and result["git"]["classified"]==0


def test_detection_and_static_evidence():
    s,_ = pilot.pilot()
    assert s["runs"]["detection"]["trials"]==120
    assert s["detection"]["ast"]["tp"]==50 and s["detection"]["ast"]["tn"]==10
    assert s["detection"]["git"]["fn"]==10 and s["detection"]["git"]["f1"]==pytest.approx(8/9)
    assert s["correctness"]=={"both":50,"ast":10}
    assert {r["family"] for r in s["decisions"] if r["ast"]!=r["git"]}=={"dependency"}
    assert s["resolution"]["slm_only"]["matches"]==2
    assert s["resolution"]["ast_assisted"]["matches"]==0
    assert s["resources"]["paired"]["model_vram_bytes"]==2163568803
    assert s["resources"]["detection"]["model_vram_bytes"] is None


def test_behavior_and_missing_records():
    s,blobs=pilot.pilot()
    plain,augmented=(s["resolution"][a] for a in m.ARMS)
    assert plain["passed"]==6 and plain["tests"]==12 and plain["success_rate"]==plain["both"]==.5
    assert augmented["passed"]==4 and augmented["test_pass_rate"]==pytest.approx(1/3)
    assert augmented["task_a"]==1 and augmented["task_b"]==augmented["success_rate"]==0
    assert s["behavior"]["cleanup_verified"] and s["behavior"]["containers"]==8
    assert s["families"]["signature"]["resolution"]["slm_only"]["test_pass_rate"] is None
    a,b=[json.loads(blobs[f"results/m13-{k}.json"]) for k in ("detection","paired")]
    static=m.summarize(a,b)
    assert static["resolution"]["slm_only"]["success_rate"] is None
    with pytest.raises(ValueError):
        m.summarize(a,b,{})


def test_reject_drift_and_duplicate_trials():
    _,blobs=pilot.pilot()
    paired=json.loads(blobs["results/m13-paired.json"])
    log=json.loads(blobs["results/m14-behavior.json"])
    for edit in (lambda e:e.update(removed=False),lambda e:e.update(response_sha256="stale"),
                 lambda e:e["inspection"]["limits"].update(Privileged=True),
                 lambda e:e["inspection"]["limits"].update(NetworkMode="bridge")):
        bad=deepcopy(log)
        edit(bad["events"][0])
        with pytest.raises(ValueError):
            pilot.verify_behavior(bad,paired)
    for edit in (lambda a:a["trials"].pop(),lambda a:a["trials"].append(a["trials"][0]),
                 lambda a:a.update(freeze_sha256="x"),lambda a:a["trials"][0]["git"].update(seconds=-1),
                 lambda a:a["trials"][0]["resolution"][0]["request"].update(seed=123)):
        bad=deepcopy(paired)
        edit(bad)
        with pytest.raises(ValueError):
            m.validated(bad,True,m.corpus())


def test_evidence_package_roundtrip():
    raw=reports.archive()
    assert reports.archive()==raw
    with ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        hashes=json.loads(z.read("manifest.json"))
        assert set(hashes)==set(z.namelist())-{"manifest.json"}
        for file,digest in hashes.items():
            assert hashlib.sha256(z.read(file)).hexdigest()==digest
            if file.endswith(".svg"):
                ET.fromstring(z.read(file))
        assert len(z.read("metrics/decisions.csv").splitlines())==61
        assert len(z.read("metrics/outcomes.csv").splitlines())==9
        assert z.read("metrics/tables.html").count(b"<table>")==5
        assert "results/m14-behavior.json" in hashes


def test_static_cli_cannot_inherit_behavior(tmp_path):
    from pathlib import Path
    import subprocess
    import sys
    out=tmp_path/"static.zip"
    cmd=[sys.executable,"-B","-m","backend.benchmark.reports","--output",str(out),
         "--detection","research/results/m13-detection.json","--paired","research/results/m13-paired.json"]
    subprocess.run(cmd,check=True,cwd=Path(__file__).resolve().parents[2],timeout=25)
    with ZipFile(out) as archive:
        summary=json.loads(archive.read("metrics/summary.json"))
        assert "behavior" not in summary and "resources" not in summary
        assert summary["resolution"]["ast_assisted"]["test_pass_rate"] is None
        assert "results/m14-behavior.json" not in archive.namelist()
        assert b"Static input only" in archive.read("metrics/tables.html")
    before=out.read_bytes()
    assert subprocess.run(cmd,capture_output=True,timeout=25).returncode != 0
    assert before==out.read_bytes()
