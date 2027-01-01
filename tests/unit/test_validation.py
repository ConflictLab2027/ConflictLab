import json
import sys

import pytest

from backend.validator import docker_runner as docker
from backend.validator.service import assess_runtime
from backend.validator.static_checks import VERSIONS, ValidationError, compare, inspect_file, parse_criteria


def sources(text, final, tests="def test_ok(): pass\n"):
    versions = {name: {"sample.py": text, "test_sample.py": tests} for name in VERSIONS}
    versions["candidate"]["sample.py"] = final
    return versions


def test_syntax_discovery_and_no_execution(tmp_path):
    marker = tmp_path / "marker"
    tests = f"""open({str(marker)!r}, 'w')
def test_one(): pass
class TestUnit:
    async def test_two(self): pass
class Something(unittest.TestCase):
    def test_three(self): pass
"""
    summary, checks = compare(sources("x = 1", "return 1", tests), "sample.py::x == 1")
    assert not marker.exists()
    assert summary["baseline"]["test_count"] == 3
    assert summary["candidate"]["syntax_errors"] == 1
    assert checks[0]["states"]["candidate"] == "unknown"
    assert checks[0]["regression"]


def test_structural_consistency():
    initial = "class C:\n def method(self): pass\nx = 1\nasync def g(): pass"
    final = "class C: pass\ndef g(): pass\ndef g(): pass\n"
    summary, _ = compare(sources(initial, final), "")
    issues = " ".join(summary["candidate"]["issues"])
    for expected in ("C.method · missing definition", "g · duplicate", "g · definition kind",
                     "x · missing module assignment"):
        assert expected in issues


def test_property_and_overload():
    item = inspect_file("model.py", """class A:
    @property
    def x(self): pass
    @x.setter
    def x(self, v): pass
@overload
def a(b: int): ...
def a(b): pass""")
    assert not item["duplicates"]


def test_task_criteria_and_suite_changes():
    versions = sources("x=1", "x=True\ny=-1\nz=get_value()")
    versions["candidate"].pop("test_sample.py")
    summary, checks = compare(versions, "sample.py::x == 1\nsample.py::y == -1\nsample.py::z == 4\nsample.py::x")
    assert [row["states"]["candidate"] for row in checks] == ["mismatch", "match", "unknown", "match"]
    assert any("test suite changed" in issue for issue in summary["candidate"]["issues"])


@pytest.mark.parametrize("text", ["bad.py::a", "../sample.py::a", "sample.py::a == f()",
                                  "sample.py::a == []", "sample.py::a == NaN", "sample.py::a\n" * 13])
def test_criteria_invalid(text):
    with pytest.raises(ValidationError):
        parse_criteria(text, {"sample.py"})


def test_off_by_default_and_no_host_fallback(monkeypatch):
    monkeypatch.setattr(docker, "_invoke", lambda *a: pytest.fail("unexpected child process"))
    assert not docker.available()
    with pytest.raises(ValidationError):
        docker.run({}, 120)


def test_docker_policy_and_payload(monkeypatch):
    calls = []
    cid = "a"*64

    def fake(command, payload, timeout):
        calls.append((command, payload, timeout))
        if "create" in command:
            return 0, cid, ""
        if "start" in command:
            return 0, 'ok\nCONFLICTLAB_RESULTS={"t":"passed"}\n', ""
        return 0, "", ""

    monkeypatch.setattr(docker, "_invoke", fake)
    monkeypatch.setattr(docker, "available", lambda: True)
    monkeypatch.setattr(docker, "IMAGE_ID", "sha256:" + "c"*64)
    versions = sources("value=1", "value=42")
    runs = docker.run(versions, 9)
    assert assess_runtime(runs)[0]
    assert len(calls) == 12 and len({c[0][5] for c in calls[::3]}) == 4
    for i, key in enumerate(VERSIONS):
        create, start, cleanup = calls[3*i:3*i+3]
        args = create[0]
        for flag in ("--network=none", "--read-only", "--user=65532:65532", "--cap-drop=ALL",
                     "--security-opt=no-new-privileges:true", "--memory=512m", "--pids-limit=64",
                     "--cpus=1", "--pull=never", "--log-driver=none"):
            assert flag in args
        assert args.count("--tmpfs") == 2
        assert not any(arg.startswith(("--mount", "--volume", "-v", "--privileged")) for arg in args)
        assert "sample.py" not in " ".join(args)
        assert start[2] == 9 and json.loads(start[1]) == versions[key]
        assert cleanup[0][-3:] == ["rm", "--force", cid]


def test_timeout_and_cleanup(monkeypatch):
    called = []

    def fake(command, payload, timeout):
        called.append(command[3])
        if "start" in command:
            raise TimeoutError
        return 0, "c"*64, ""

    monkeypatch.setattr(docker, "available", lambda: True)
    monkeypatch.setattr(docker, "_invoke", fake)
    assert docker._run_one({}, 2)["status"] == "timeout"
    assert called == ["create", "start", "rm"]
    with pytest.raises(ValidationError):
        docker.run({}, 0)


@pytest.mark.parametrize("output", ['{}', '{"t":"skipped"}', '{"t":"missing"}', 'bad',
                                    '{"t":"failed","t":"passed"}', '{"t":"passed","s":"failed"}'])
def test_fail_closed(output):
    result = docker._result(0, "logs\nCONFLICTLAB_RESULTS=" + output, "details")
    assert result["status"] != "passed" and result["errors"] == "details"


def test_detect_runtime_regression_and_missing_case():
    ok = docker._result(0, '\nCONFLICTLAB_RESULTS={"a":"passed","b":"passed"}', "")
    runs = {key: ok for key in VERSIONS}
    runs["candidate"] = docker._result(1, '\nCONFLICTLAB_RESULTS={"a":"failed"}', "err")
    success, changes = assess_runtime(runs)
    assert not success and changes["candidate"] == ["a", "b"]
    runs["candidate"] = {"status":"timeout","tests":{}}
    assert not assess_runtime(runs)[0]


def test_bounded_process_io_on_trusted_helpers(monkeypatch):
    # Only these fixed, authored snippets test the transport. No project code is supplied.
    from pathlib import Path
    monkeypatch.setattr(docker, "CLI", Path(sys.executable))
    def helper(code, duration=5):
        return docker._invoke([sys.executable, "-I", "-B", "-c", code], b"input", duration)
    assert helper("import sys;print(sys.stdin.read(),end='');sys.stderr.write('err')") == (0,"input","err")
    monkeypatch.setenv("DOCKER_HOST", "test-only")
    monkeypatch.setenv("CONFLICTLAB_TEST_SECRET", "test-only")
    assert helper("import os;print(os.path.isdir(os.environ['DOCKER_CONFIG']),"
                  "'DOCKER_HOST' in os.environ, 'CONFLICTLAB_TEST_SECRET' in os.environ)")[1].strip() == "True False False"
    with pytest.raises(TimeoutError):
        helper("import time;time.sleep(5)", 0.3)
    with pytest.raises(ValidationError):
        helper("print('x'*80000)")


def test_selected_pytest():
    from backend.validator.service import _outcome, _split_criteria
    node = "test_sample.py::test_value"
    assert _split_criteria("sample.py::value == 27\npytest " + node) == ("sample.py::value == 27", [node])
    assert _outcome({node+"2":"passed"}, node) == "missing"
    for status in ("passed", "failed", "skipped"):
        assert _outcome({node+"[1]":"passed", node+"[2]":status}, node) == status
    with pytest.raises(ValidationError):
        _split_criteria(("pytest " + node + "\n") * 13)
