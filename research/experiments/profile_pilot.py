"""Instrument a separate replay. Repository inputs and M13 runs stay unchanged."""
import argparse
import json
import time
from pathlib import Path
from threading import Event, Thread

import httpx
import psutil

from backend.benchmark import runner, methods


def resident(client):
    """Ollama model allocation at a sample, not total GPU use."""
    try:
        rows = client.get("/api/ps").raise_for_status().json()["models"]
        return next((m["size_vram"] for m in rows if m["name"] == methods.MODEL), None)
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return None


def profile(batch):
    process = psutil.Process()
    stop = Event()
    samples = []
    start = time.perf_counter()
    cpu = process.cpu_times()

    def collect():
        with httpx.Client(base_url=runner.LOCAL, timeout=1, trust_env=False) as client:
            psutil.cpu_percent()
            while True:
                stop.wait(0.2)
                samples.append(dict(t=time.perf_counter()-start, host_cpu_percent=psutil.cpu_percent(),
                                    runner_rss=process.memory_info().rss,
                                    host_used=psutil.virtual_memory().used,
                                    model_vram=resident(client) if batch.paired else None))
                if stop.is_set():
                    return

    sampler = Thread(target=collect)
    sampler.start()
    try:
        artifact = runner.run(batch)
        end = time.perf_counter()
        finish = process.cpu_times()
    finally:
        stop.set()
        sampler.join()
    if not samples:
        raise RuntimeError("Missing resource measurements")
    return dict(artifact=artifact, elapsed=end-start, samples=samples,
                runner_cpu_seconds=(finish.user-cpu.user)+(finish.system-cpu.system))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new file")
    data = dict(schema="conflictlab.profile.v1",
                detection=profile(runner.Batch(ids=list(runner.corpus()[0]))),
                paired=profile(runner.Batch(ids=["6d309fd33585", "c0e03e14de96"], paired=True)))
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    for name in ("detection", "paired"):
        item = data[name]
        print(name, len(item["samples"]), item["elapsed"], item["runner_cpu_seconds"],
              set(s["model_vram"] for s in item["samples"]))


if __name__ == "__main__":
    main()
