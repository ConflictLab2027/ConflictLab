"""Offline integrity audit for the two archived M13 pilot runs."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json

from backend.benchmark import methods, runner
from research.ground_truth.freeze import calculate

ARCHIVES = {
    "detection": "e79abfce8291729ba8feac82003923ea8acf6fb090860cd987b77baa3da30b57",
    "paired": "dd5f4701c74d9173fac95ceb2aa6a7d487f31d46e5f0a7f30fb9a3c540478f00",
}


def verify(mode, cases, fixtures, freeze):
    file = runner.ROOT / "research/results" / f"m13-{mode}.json"
    raw = file.read_bytes().replace(b"\r\n", b"\n")
    assert sha256(raw).hexdigest() == ARCHIVES[mode], file
    data = json.loads(raw)
    assert data["freeze_sha256"] == runner.FREEZE and data["freeze"] == freeze
    assert datetime.fromisoformat(freeze["frozen_at"]) < datetime.fromisoformat(
        data["started_at"]) <= datetime.fromisoformat(data["ended_at"])
    assert not data["candidate_execution"]
    paired = mode == "paired"
    ids = ["6d309fd33585", "c0e03e14de96"] if paired else list(cases)
    assert data["config"] == dict(ids=ids, repeats=2, seed=42, paired=paired)
    assert data["inputs"] == [dict(scenario=cases[k], fixture=fixtures[k]) for k in ids]
    assert len(data["trials"]) == 2*len(ids)
    changes = [name for name, digest in data["environment"]["sources"].items()
               if sha256((runner.ROOT/name).read_bytes()).hexdigest() != digest]
    if changes:
        print("Source bytes changed since pilot (including possible line endings)", changes)
    counts = Counter()
    generations = Counter()
    git_calls = 0
    for i, key in enumerate(ids):
        first, second = data["trials"][2*i:2*i+2]
        for number, trial in enumerate((first, second)):
            assert (trial["id"], trial["repeat"], trial["seed"]) == (key, number+1, 42+number)
            assert trial["git"]["files"] == first["git"]["files"]
            assert trial["ast"]["report"] == first["ast"]["report"]
            files = trial["git"]["files"].values()
            git_calls += sum(f["method"] == "merge-file" for f in files)
            expected = "conflict" if any(f["conflicts"] for f in files) else "compatible"
            assert trial["git"]["prediction"] == expected
            ast = trial["ast"]["report"]
            assert trial["ast"]["prediction"] == {"clear":"compatible", "review":"conflict"}[ast["status"]]
            counts[fixtures[key]["family"], expected, trial["ast"]["prediction"]] += 1
            if not paired:
                assert "resolution" not in trial
                continue
            order = ["slm_only", "ast_assisted"]
            if (i + number) % 2:
                order.reverse()
            for name, outcome in zip(order, trial["resolution"], strict=True):
                assert outcome["method"] == name and not outcome["executed"]
                evidence = ast if name == "ast_assisted" else None
                prompt, schema = methods.request(cases[key], evidence)
                assert outcome["request"] == dict(methods.OPTIONS, prompt=prompt, response_schema=schema,
                                                  seed=trial["seed"])
                assert outcome["response"]["model"] == methods.MODEL
                status = methods.inspect_candidate(outcome["response"], fixtures[key]["reference"])
                assert status == outcome["status"]
                generations[name, status] += 1
    print(mode, len(data["trials"]), "trials,", git_calls, "merge-file calls")
    print(dict(counts))
    if paired:
        print(dict(generations))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    cases, fixtures, freeze = runner.corpus()
    assert calculate() == {k: v for k, v in freeze.items() if k != "frozen_at"}
    for mode in ARCHIVES:
        verify(mode, cases, fixtures, freeze)
    print("Both archived pilot artifacts verified")
