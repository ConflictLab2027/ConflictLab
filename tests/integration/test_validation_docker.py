"""Opt-in tests with a reviewed local image and fixed fixtures only. No generated inputs."""
import json
import os
import re

import pytest

from backend.validator import docker_runner as docker
from backend.validator.static_checks import ValidationError

IMAGE = os.environ.get("CONFLICTLAB_DOCKER_TEST_IMAGE", "")
pytestmark = pytest.mark.skipif(not IMAGE, reason="requires a reviewed local validation image ID")


@pytest.fixture
def isolated(monkeypatch):
    assert not docker.ENABLED and not docker.IMAGE_ID
    assert re.fullmatch("sha256:[a-f0-9]{64}", IMAGE)
    code, info, err = docker._invoke(docker._command("image", "inspect", IMAGE), b"", 15)
    assert code == 0, err
    image, = json.loads(info)
    assert image["Id"] == IMAGE and image["Os"] == "linux"
    config = image["Config"]
    assert config["User"] == "65532:65532" and not config.get("Volumes")
    assert config["Entrypoint"] == ["/usr/local/bin/python", "-I", "-B", "/opt/runner.py"]
    assert not config.get("Cmd")
    created = []
    invoke = docker._invoke

    def track(args, body, timeout):
        if args[3] == "start":
            assert args[-1] in created
            code, payload, error = invoke(docker._command("container", "inspect", args[-1]), b"", 15)
            assert code == 0, error
            container, = json.loads(payload)
            policy = container["HostConfig"]
            assert not policy.get("Binds") and not policy.get("VolumesFrom")
            assert not any(m["Type"] in ("volume", "bind") for m in container["Mounts"])
            assert set(policy["Tmpfs"]) == {"/work", "/tmp"}
            assert policy["NetworkMode"] == "none" and policy["ReadonlyRootfs"]
            assert not policy["Privileged"] and not policy.get("Devices")
            assert policy["LogConfig"]["Type"] == "none"
        result = invoke(args, body, timeout)
        if args[3] == "create":
            assert result[0] == 0, result[2]
            created.append(result[1].strip())
        return result

    # Process-local settings only. Never touch the application configuration.
    monkeypatch.setattr(docker, "_invoke", track)
    monkeypatch.setattr(docker, "IMAGE_ID", IMAGE)
    monkeypatch.setattr(docker, "ENABLED", True)
    assert docker.available()
    yield created
    code, ids, err = invoke(docker._command("ps", "--all", "--no-trunc", "--filter",
                                           "name=conflictlab-validation-", "--quiet"), b"", 15)
    assert code == 0, err
    assert not set(created).intersection(ids.split())


BOUNDARY = """
import os
import socket
import sys
from pathlib import Path

def test_user_and_root():
    assert os.getuid() == os.getgid() == 65532
    status = Path('/proc/self/status').read_text().splitlines()
    assert int(next(x.split()[1] for x in status if x.startswith('CapEff:')), 16) == 0
    assert next(x.split()[1] for x in status if x.startswith('NoNewPrivs:')) == '1'
    assert os.statvfs('/').f_flag & os.ST_RDONLY
    assert not Path('/var/run/docker.sock').exists()
    assert not Path('/mnt/c').exists()
    assert 'CONFLICTLAB_TEST_SECRET' not in os.environ
    assert not Path('/work/prior').exists()
    Path('/work/prior').write_text('disposable')
    for name in ('/tmp', '/work'):
        v = os.statvfs(name)
        assert v.f_blocks * v.f_frsize <= 32*1024*1024
        assert v.f_flag & os.ST_NOEXEC

def test_network():
    assert {name for _,name in socket.if_nameindex()} == {'lo'}

def test_limits():
    root = Path('/sys/fs/cgroup')
    assert (root / 'memory.max').read_text().strip() == '536870912'
    assert (root / 'pids.max').read_text().strip() == '64'
    quota, period = (root / 'cpu.max').read_text().split()
    assert int(quota) == int(period)

def test_image():
    import pytest
    assert sys.version_info[:2] == (3,12)
    assert pytest.__version__ == '9.2.0'
"""


def test_real_boundary_and_fresh_workdir(isolated, monkeypatch):
    monkeypatch.setenv("CONFLICTLAB_TEST_SECRET", "not-for-container")
    for _ in range(2):
        row = docker._run_one({"test_boundary.py": BOUNDARY}, 20)
        assert row["status"] == "passed", row["output"] + row["errors"]
        assert len(row["tests"]) == 4
    assert len(set(isolated)) == 2


def test_real_timeout(isolated):
    result = docker._run_one({"test_slow.py": "import time\ndef test_delay(): time.sleep(30)"}, 2)
    assert result["status"] == "timeout" and result["seconds"] < 25


def test_real_output_limit(isolated):
    with pytest.raises(ValidationError, match="Output limit"):
        docker._run_one({"test_output.py": "def test_output():\n print('x'*90000)\n assert False"}, 20)


def test_real_skips_and_no_tests(isolated):
    for text in ("x=1", "import pytest\ndef test_skip(): pytest.skip('fixture')"):
        row = docker._run_one({"test_empty.py": text}, 20)
        assert row["status"] == "failed", row


TESTS = """from sample import value

def test_value():
    assert value in (1, 27)
"""


@pytest.fixture
def lab_source():
    return {"sample.py": b"value = 1\n", "test_sample.py": TESTS.encode()}


@pytest.fixture
def fixed_review(lab, isolated, monkeypatch):
    import test_resolution_api as studio
    studio.edits(lab)
    real = docker.run

    def restricted(versions, timeout):
        assert set(versions) == {"baseline", "agent_a", "agent_b", "candidate"}
        for key, allowed in (("baseline", [1]), ("agent_a", [12]), ("agent_b", [27]),
                             ("candidate", [12, 27])):
            if not any(versions[key] == {"sample.py": f"value = {n}\n", "test_sample.py": TESTS}
                       for n in allowed):
                raise ValueError("Only fixed fixture files are permitted.")
        return real(versions, timeout)

    monkeypatch.setattr(docker, "run", restricted)
    yield lab
    for root, n in ((lab.source, 1), (lab.path_a, 12), (lab.path_b, 27)):
        assert (root / "sample.py").read_bytes() == f"value = {n}\n".encode()


def test_real_four_versions_and_regression(fixed_review, isolated):
    import test_resolution_api as studio
    from backend.resolver.context import digest
    lab = fixed_review
    api = "/api/validation/project/1/check"
    info, key = studio.preview(lab)
    node = "test_sample.py::test_value"
    for n in (27, 12):
        request = dict(key, patch=studio.patch(f"value = {n}\n"))
        candidate = lab.client.post(studio.API+"manual", json=request).json()
        request.update(candidate_id=candidate["candidate_id"], decision="approved")
        assert lab.client.post(studio.API+"decision", json=request).status_code == 200
        response = lab.client.post(api, json=dict(request, run_tests=True, criteria="pytest " + node))
        assert response.status_code == 200, response.text
        data = response.json()
        assert data.pop("report_hash") == digest(data)
        assert data["merge_eligible"] is (n == 27)
        assert data["status"] == ("passed" if n == 27 else "failed")
        rt = data["runtime"]
        assert rt["image"] == IMAGE
        assert rt["regressions"]["agent_a"] == [node]
        assert rt["regressions"]["agent_b"] == []
        assert rt["regressions"]["candidate"] == ([] if n == 27 else [node])
        assert "assert 12 in (1, 27)" in rt["results"]["agent_a"]["output"]
        assert data["checks"][0]["states"]["candidate"] == data["status"]
        if n == 12:
            assert node in data["feedback"]
    assert len(set(isolated)) == 8


@pytest.mark.skipif(os.getenv("CONFLICTLAB_BROWSER_TEST") != "1", reason="opt-in Edge")
def test_real_browser(fixed_review, isolated):
    from browser_runner import run_browser
    run_browser("validation_browser.cjs", "docker")
    assert len(set(isolated)) == 4
