"""Offline by default. Only the dedicated, locally verified Linux image may run tests."""
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import monotonic
from uuid import uuid4

from backend.agents.edit_parser import reject_duplicate_keys
from backend.validator.static_checks import ValidationError, VERSIONS

# Activation requires a separate owner decision after real isolation checks.
ENABLED = False
IMAGE_ID = ""
CLI = Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
if not CLI.is_file() and os.name == "nt" and os.environ.get("LOCALAPPDATA"):
    user_cli = Path(os.environ["LOCALAPPDATA"]) / "Programs/DockerDesktop/resources/bin/docker.exe"
    if user_cli.is_absolute() and user_cli.is_file():
        CLI = user_cli
ENGINE = "npipe:////./pipe/dockerDesktopLinuxEngine"
LIMIT = 65536
LOCK = Lock()


def available():
    return bool(ENABLED and os.name == "nt" and re.fullmatch("sha256:[0-9a-f]{64}", IMAGE_ID)
                and CLI.is_file())


def _command(*args):
    return [str(CLI), "--host", ENGINE, *args]


def _create(name):
    return _command("create", "--name", name, "--pull=never", "--interactive",
                    "--network=none", "--read-only", "--cap-drop=ALL",
                    "--security-opt=no-new-privileges:true", "--user=65532:65532",
                    "--pids-limit=64", "--memory=512m", "--memory-swap=512m", "--cpus=1",
                    "--log-driver=none", "--ulimit", "nofile=256:256",
                    "--tmpfs", "/work:rw,nosuid,nodev,noexec,size=32m,uid=65532,gid=65532,mode=0700",
                    "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=32m,mode=1777",
                    "--workdir=/work", IMAGE_ID)


def _invoke(args, payload, timeout):
    """Bound both streams even on failure. Close the CLI before container cleanup."""
    buffers = [bytearray(), bytearray()]
    exceeded = Event()
    stop = monotonic() + timeout
    # A private CLI config prevents inheriting user contexts, proxy credentials and settings.
    env = {k: v for k, v in os.environ.items() if k.upper() in
           {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LOCALAPPDATA", "USERPROFILE"}}
    with (TemporaryDirectory(prefix="conflictlab_cli_") as config,
          subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, cwd=CLI.parent, shell=False,
                           env={**env, "DOCKER_CONFIG": config},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child):
        def drain(pipe, buf):
            while chunk := pipe.read1(8192):
                remaining = LIMIT - len(buf)
                buf.extend(chunk[:remaining])
                if len(chunk) > remaining:
                    exceeded.set()
                    return

        def send():
            try:
                with child.stdin:
                    child.stdin.write(payload)
            except OSError:
                pass

        workers = [Thread(target=drain, args=(pipe, buf), daemon=True)
                   for pipe, buf in zip((child.stdout, child.stderr), buffers)]
        workers.append(Thread(target=send, daemon=True))
        for worker in workers:
            worker.start()
        try:
            while child.poll() is None:
                if exceeded.wait(0.05) or monotonic() >= stop:
                    child.kill()
                    child.wait(timeout=5)
                    if not exceeded.is_set():
                        raise TimeoutError
                    break
        finally:
            for worker in workers:
                worker.join(timeout=2)
        if exceeded.is_set() or any(worker.is_alive() for worker in workers):
            raise ValidationError("Output limit or incomplete container stream.")
        return child.returncode, *(b.decode("utf-8", "replace") for b in buffers)


def _result(code, stdout, stderr):
    output, marker, raw = stdout.rpartition("\nCONFLICTLAB_RESULTS=")
    try:
        if not marker or "CONFLICTLAB_RESULTS=" in output:
            raise ValueError
        tests = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
        if (not isinstance(tests, dict) or len(tests) > 512
                or any(not k or len(k) > 512 or v not in ("passed", "failed", "skipped", "missing")
                       for k, v in tests.items())):
            raise ValueError
        for key in tests:
            key.encode()
    except (ValueError, RecursionError):
        return {"status": "error", "tests": {}, "exit": code,
                "output": stdout[:8192], "errors": stderr[:4096]}
    ok = tests and code == 0 and all(v == "passed" for v in tests.values())
    return {"status": "passed" if ok else "failed", "exit": code,
            "tests": tests, "output": output[:8192], "errors": stderr[:4096]}


def _run_one(files, timeout):
    if not available():
        raise ValidationError("The Docker test runner is disabled.")
    name = "conflictlab-validation-" + uuid4().hex
    started = monotonic()
    code, cid, _ = _invoke(_create(name), b"", 15)
    if code or not re.fullmatch("[0-9a-f]{64}", cid.strip()):
        raise ValidationError("Unable to create a restricted local container.")
    cid = cid.strip()
    try:
        try:
            result = _result(*_invoke(_command("start", "--attach", "--interactive", cid),
                                      json.dumps(files, ensure_ascii=False).encode(), timeout))
        except TimeoutError:
            result = {"status": "timeout", "tests": {}, "output": "", "errors": "Test timeout."}
    finally:
        if _invoke(_command("rm", "--force", cid), b"", 15)[0]:
            raise ValidationError("Container cleanup failed. Inspect the local Docker engine.")
    result["seconds"] = round(monotonic() - started, 3)
    return result


def run(sources, timeout):
    if not available():
        raise ValidationError("The Docker test runner is disabled.")
    if not 1 <= timeout <= 300:
        raise ValidationError("Validation timeout must be 1 to 300 seconds.")
    if not LOCK.acquire(blocking=False):
        raise ValidationError("A validation run is in progress.")
    try:
        try:
            return {key: _run_one(sources[key], timeout) for key in VERSIONS}
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValidationError("Docker operation failed. Verify local container cleanup.") from exc
    finally:
        LOCK.release()
