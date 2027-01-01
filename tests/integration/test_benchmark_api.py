import os
import pytest


def test_batch_api(lab, monkeypatch):
    from backend.api import benchmark
    from backend.benchmark import runner
    api = "/api/benchmark/"
    catalog = lab.client.get(api+"cases").json()
    assert len(catalog["cases"]) == 60
    key = "6d309fd33585"
    def send(**kwargs):
        return lab.client.post(api+"run", json={"ids":[key], **kwargs})
    for bad in (dict(ids=[]), dict(ids=["unknown"]), dict(ids=[key,key]), dict(ids=[key,"125cd8e7eba3"],
                paired=True), dict(repeats=6), dict(seed=-1), dict(seed=True), dict(output="x.json"),
                dict(paired=1), dict(source="pass")):
        assert send(**bad).status_code == 422
    with benchmark.busy:
        assert send().status_code == 409
    with benchmark.generation_lock:
        assert send(paired=True).status_code == 409
    response = send(ids=[key, "125cd8e7eba3", "c0e03e14de96"])
    assert response.headers["cache-control"] == "no-store"
    rows = response.json()["trials"]
    assert [(r["git"]["prediction"], r["ast"]["prediction"]) for r in rows] == (
        [("conflict","conflict")]*2 + [("compatible","compatible")]*2 + [("compatible","conflict")]*2)
    monkeypatch.setattr(runner, "FREEZE", "0"*64)
    assert send(paired=True).status_code == 503
    assert not benchmark.generation_lock.locked() and not benchmark.busy.locked()
    assert lab.client.get(api+"cases").status_code == 409


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge")
def test_benchmark_browser(lab):
    from browser_runner import run_browser
    run_browser("benchmark_browser.cjs", "fixture")


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1" or
                    os.getenv("CONFLICTLAB_LIVE_TEST") != "1", reason="opt-in Edge and local inference")
def test_benchmark_live_browser(lab):
    from browser_runner import run_browser
    run_browser("benchmark_browser.cjs", "live")
