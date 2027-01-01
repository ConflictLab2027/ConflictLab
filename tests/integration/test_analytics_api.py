import os
import pytest


def test_read_only_analytics(lab, monkeypatch):
    from backend.benchmark import pilot
    url = "/api/analytics/"
    assert lab.client.post(url+"pilot",json={}).status_code==405
    assert lab.client.get(url+"pilot").json()["behavior"]["containers"]==8
    assert lab.client.get(url+"download").headers["content-type"]=="application/zip"
    assert "default-src 'none'" in lab.client.get(url+"tables").headers["content-security-policy"]
    for k in pilot.FILES:
        with monkeypatch.context() as patch:
            patch.setitem(pilot.FILES,k,"0"*64)
            for route in ("pilot","tables","download"):
                response=lab.client.get(url+route)
                assert response.status_code==409 and "evidence" in response.json()["detail"]


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST")!="1",reason="opt-in Edge")
def test_analytics_browser(lab):
    from browser_runner import run_browser
    run_browser("analytics_browser.cjs","fixture")
