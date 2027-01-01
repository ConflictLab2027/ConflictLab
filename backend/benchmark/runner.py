"""Stateless controlled experiment runner. Never open workspaces or import candidate code."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time
from uuid import uuid4

import httpx
import psutil
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.slm.client import OllamaClient, SLMError
from . import methods

ROOT = Path(__file__).resolve().parents[2]
FREEZE = "7824cff9b0564e54e74714cbad6390da61f5418613eb0221d4508a42ca75216a"
LOCAL = "http://127.0.0.1:11434"


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ids: list[str] = Field(min_length=1, max_length=60)
    repeats: int = Field(default=2, ge=1, le=5)
    seed: int = Field(default=42, ge=0, le=2147483642)
    paired: bool = False

    @model_validator(mode="after")
    def check(self):
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("Duplicate cases")
        return self


def pinned(name, expected):
    raw = (ROOT / "research" / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError("Benchmark integrity check failed")
    return raw


def corpus():
    freeze = json.loads(pinned("ground_truth/freeze.json", FREEZE))
    if freeze["status"] != "frozen-ai-reviewed" or freeze["review"]["human_adjudication"]:
        raise RuntimeError("Unresolved review")
    data = {k: pinned(k, v) for k, v in freeze["sha256_lf"].items()}
    cases = {row["id"]: row for row in json.loads(data["ground_truth/blind.json"])["scenarios"]}
    fixtures = {row["id"]: row for row in json.loads(data["benchmarks/fixtures.json"])}
    return cases, fixtures, freeze


def environment(paired):
    files = [Path(__file__), Path(methods.__file__), ROOT / "backend/slm/client.py"]
    for sub in ("ast_engine", "change_detector", "conflict_detector"):
        files.extend(sorted((ROOT / "backend" / sub).glob("*.py")))
    record = dict(os=platform.platform(), python=platform.python_version(), arch=platform.machine(),
                  cpu=platform.processor(), logical_cpus=os.cpu_count(), ram_bytes=psutil.virtual_memory().total,
                  sources={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in files})
    try:
        version = methods.git("--version")
        version.check_returncode()
        record["git"] = version.stdout.decode().strip()
    except (OSError, subprocess.SubprocessError):
        record["git"] = None
    if paired:
        with httpx.Client(base_url=LOCAL, timeout=5, trust_env=False) as client:
            record["ollama"] = client.get("/api/version").raise_for_status().json()["version"]
            models = client.get("/api/tags").raise_for_status().json()["models"]
            selected = next((m for m in models if m["name"] == methods.MODEL), None)
            if selected is None:
                raise SLMError("Benchmark model unavailable")
            record["model_digest"] = selected["digest"]
            record["model_details"] = selected.get("details")
    return record


def measure(method, case):
    start = time.perf_counter()
    try:
        result = method(case)
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as exc:
        result = dict(prediction=None, error=type(exc).__name__)
    return dict(result, seconds=time.perf_counter()-start)


def resolve(client, case, fixture, seed, structural, reverse):
    order = ["slm_only", "ast_assisted"]
    rows = []
    for name in reversed(order) if reverse else order:
        assisted = name == "ast_assisted"
        row = dict(method=name, executed=False)
        rows.append(row)
        if assisted and structural["prediction"] is None:
            row.update(status="missing_evidence")
            continue
        prompt, schema = methods.request(case, structural["report"] if assisted else None)
        args = dict(methods.OPTIONS, prompt=prompt, response_schema=schema, seed=seed)
        row.update(request=args)
        try:
            response = client.generate(**args)
            row.update(response=response, status=methods.inspect_candidate(response, fixture["reference"]))
        except SLMError as exc:
            row.update(status="error", error=str(exc))
    return rows


def now():
    return datetime.now(timezone.utc).isoformat()


def run(batch):
    cases, fixtures, freeze = corpus()
    if set(batch.ids) - cases.keys():
        raise ValueError("Unknown benchmark case")
    started = now()
    config = environment(batch.paired)
    if batch.paired:
        client = OllamaClient()
        client.base_url = LOCAL
    rows = []
    for i, key in enumerate(batch.ids):
        case = cases[key]
        for repeat in range(batch.repeats):
            seed = batch.seed + repeat
            row = dict(id=key, repeat=repeat+1, seed=seed, git=measure(methods.textual, case),
                       ast=measure(methods.structural, case))
            if batch.paired:
                row["resolution"] = resolve(client, case, fixtures[key], seed, row["ast"], (i+repeat) % 2)
            rows.append(row)
    return dict(schema="conflictlab.m13.v1", run_id=uuid4().hex, started_at=started, ended_at=now(),
                config=batch.model_dump(), environment=config, freeze_sha256=FREEZE, freeze=freeze,
                inputs=[dict(scenario=cases[k], fixture=fixtures[k]) for k in batch.ids],
                trials=rows, purpose="engineering pilot", candidate_execution=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", action="append", dest="ids", help="Repeat to select cases. Default all.")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--paired", action="store_true", help="Add two loopback model calls per trial.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    batch = Batch(ids=args.ids or list(corpus()[0]), repeats=args.repeats, seed=args.seed, paired=args.paired)
    if args.output.exists():
        parser.error("Refusing to replace an existing artifact")
    artifact = run(batch)
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(artifact, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(artifact["run_id"], len(artifact["trials"]), "trials saved to", args.output)


if __name__ == "__main__":
    main()
