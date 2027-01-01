"""Pinned pilot inputs. No user-controlled paths, runtime or remote access."""
import json
from hashlib import sha256
from statistics import mean
from datetime import datetime

from backend.benchmark import metrics, runner

FILES = {
    "results/m14-behavior.json": "ae04e82c73437a15f4d0e3511d87e1ae0b0f0c51db634a6198a22410fb165724",
    "results/m13-detection.json": "e79abfce8291729ba8feac82003923ea8acf6fb090860cd987b77baa3da30b57",
    "results/m13-paired.json": "dd5f4701c74d9173fac95ceb2aa6a7d487f31d46e5f0a7f30fb9a3c540478f00",
    "results/m14-profile.json": "80ace7cb4cc0343c737b19b7e08b5951df980de68103ea536830508170950705",
}


def resources(run, original, paired):
    replay = run["artifact"]
    metrics.validated(replay, paired, runner.corpus())
    metrics.check(replay["config"] == original["config"] and replay["inputs"] == original["inputs"])
    for key in ("sources", "git", "python", "model_digest", "ollama"):
        metrics.check(replay["environment"].get(key) == original["environment"].get(key))
    samples = run["samples"]
    metrics.check(bool(samples))
    vram = [r["model_vram"] for r in samples if r["model_vram"] is not None]
    return dict(seconds=run["elapsed"], cpu_seconds=run["runner_cpu_seconds"], samples=len(samples),
                host_cpu_percent_mean=mean(s["host_cpu_percent"] for s in samples),
                peak_rss_bytes=max(s["runner_rss"] for s in samples),
                peak_host_used_bytes=max(s["host_used"] for s in samples),
                model_vram_bytes=max(vram) if vram else None, run_id=replay["run_id"])


def verify_behavior(log, paired):
    """Verify a completed, single-use record. No code-loading or execution path."""
    metrics.check(log["archive_sha256"] == FILES["results/m13-paired.json"] and log["cleanup_verified"]
                  and not log["security_violations"] and not log["execution_errors"] and not log["timeouts"])
    expected = {f'{t["id"]}/{t["seed"]}/{o["method"]}': sha256(o["response"]["response"].encode()).hexdigest()
                for t in paired["trials"] for o in t["resolution"]}
    metrics.check(set(expected)==set(log["checks"]) and len(expected)==8)
    containers = set()
    for event in log["events"]:
        key = event["key"]
        metrics.check(expected.pop(key, None)==event["response_sha256"] and event["removed"])
        info = event["inspection"]
        containers.add(info["container_id"])
        limits = info["limits"]
        metrics.check(info["user"]=="65532:65532" and limits["NetworkMode"]=="none" and not limits["Privileged"]
                      and not info["mounts"] and not limits["Binds"] and limits["ReadonlyRootfs"]
                      and limits["CapDrop"]==["ALL"] and limits["SecurityOpt"]==["no-new-privileges:true"]
                      and limits["Memory"]==536870912 and limits["NanoCpus"]==10**9 and limits["PidsLimit"]==64)
        results = event["result"]
        checks = log["checks"][key]
        metrics.check(results["tests"] == {"case/test_solution.py::test_"+k:v for k,v in checks.items()})
        passed = all(v=="passed" for v in checks.values())
        metrics.check(results["status"]==("passed" if passed else "failed") and results["exit"]==int(not passed))
    metrics.check(not expected and len(containers)==8)
    return log["checks"]


def pilot():
    blobs = {k: runner.pinned(k, v) for k, v in FILES.items()}
    detection = json.loads(blobs["results/m13-detection.json"])
    paired = json.loads(blobs["results/m13-paired.json"])
    replay = json.loads(blobs["results/m14-profile.json"])
    log = json.loads(blobs["results/m14-behavior.json"])
    checks = verify_behavior(log, paired)
    summary = metrics.summarize(detection, paired, checks)
    summary["resources"] = {name: resources(replay[name], artifact, name=="paired")
                            for name, artifact in (("detection", detection), ("paired", paired))}
    summary["behavior"] = dict(containers=len(log["events"]), cleanup_verified=log["cleanup_verified"],
                               timeout_seconds=log["timeout_seconds"], timeouts=len(log["timeouts"]),
                               security_violations=len(log["security_violations"]),
                               execution_errors=len(log["execution_errors"]),
                               elapsed_seconds=(datetime.fromisoformat(log["ended_at"]) -
                                                datetime.fromisoformat(log["started_at"])).total_seconds())
    for row in summary["outcomes"]:
        if not row["success"]:
            if row["family"]=="dependency":
                row["reason"] = "The provider was renamed, but audit.report is missing (AttributeError)."
            elif row["task_a"]:
                row["reason"] = "The input shift survived. The output was not doubled."
            else:
                row["reason"] = "The original identity function retained neither requested change."
        else:
            row["reason"] = ""
    summary["source_sha256"] = FILES.copy()
    for name, digest in detection["freeze"]["sha256_lf"].items():
        blobs[name] = runner.pinned(name, digest)
    blobs["ground_truth/freeze.json"] = runner.pinned("ground_truth/freeze.json", runner.FREEZE)
    return summary, blobs
