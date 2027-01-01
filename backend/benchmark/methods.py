"""M13 baselines. Inputs are frozen snapshots. No candidate execution."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from backend.ast_engine.analysis import analyze_source
from backend.change_detector.structural import compare_trees, mark_identical
from backend.conflict_detector.engine import detect

MODEL = "qwen2.5-coder:3b"
OPTIONS = dict(model=MODEL, temperature=0.2, num_ctx=4096, num_predict=768, retry_limit=0)


def digest(data):
    return hashlib.sha256(data.encode()).hexdigest()


def git(*args, directory=None):
    # Standalone merge-file with no user/system configuration or inherited Git overrides.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(["git", *args], capture_output=True, timeout=10, cwd=directory, env=env)


def textual(case):
    files = {}
    for name, base in case["base"].items():
        left, right = case["agent_a"][name], case["agent_b"][name]
        if left == right or left == base or right == base:
            files[name] = dict(conflicts=0, text=right if left == base else left, method="trivial")
            continue
        with tempfile.TemporaryDirectory(prefix="m13_") as tmp:
            for key, source in (("A", left), ("base", base), ("B", right)):
                (Path(tmp) / key).write_bytes(source.encode())
            result = git("merge-file", "-p", "A", "base", "B", directory=tmp)
            if not 0 <= result.returncode <= 127 or result.stderr:
                raise RuntimeError("Git merge-file failed")
            files[name] = dict(conflicts=result.returncode, text=result.stdout.decode(), method="merge-file")
    return dict(prediction="conflict" if any(f["conflicts"] for f in files.values()) else "compatible",
                files=files)


def structural(case):
    base = case["base"]
    report = dict(baseline_commit=None, baseline_hash=digest(json.dumps(base, sort_keys=True)),
                  partial=False, project_id=None, identical_pairs=0, agents={
                      agent: dict(files=[], error=None, omitted=0) for agent in ("agent_a", "agent_b")})
    for path, original in base.items():
        before = analyze_source(original, path)
        pair = []
        for agent, group in report["agents"].items():
            source = case[agent][path]
            records = []
            if source != original:
                records = compare_trees(before, analyze_source(source, path))
                group["files"].append(dict(path=path, baseline_source=original, agent_source=source,
                                           baseline_sha256=digest(original), agent_sha256=digest(source),
                                           status="changed" if records else "unchanged_ast", records=records))
            pair.append(records)
        report["identical_pairs"] += mark_identical(*pair)
    result = detect(report)
    return dict(prediction={"review": "conflict", "clear": "compatible"}.get(result["status"]),
                report=result)


def request(case, evidence=None):
    names = sorted(case["base"])
    schema = dict(type="object", properties={key: {"type": "string"} for key in names},
                  required=names, additionalProperties=False)
    prompt = ("Combine both tasks into one Python package. Return only a JSON object mapping each "
              "original path to its complete Python source. Keep all files, including empty ones. "
              "Use relative imports within the package. Preserve both intentions. Inputs are integers.\n")
    prompt += json.dumps({k: case[k] for k in ("task_a", "task_b", "base", "agent_a", "agent_b")},
                         sort_keys=True)
    if evidence is not None:
        facts = [{key: row[key] for key in ("rule", "subject", "explanation")}
                 for row in evidence["findings"]]
        prompt += "\nAST analysis (heuristic): " + json.dumps(dict(findings=facts, edges=evidence["edges"]))
    return prompt, schema


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate keys")
    return dict(pairs)


def inspect_candidate(response, reference):
    """Syntactic and structural measurements only. No imports of submitted modules."""
    def tree(source, name):
        if not isinstance(source, str) or len(source.encode()) > 8192:
            raise ValueError("Bad source")
        parsed = ast.parse(source, filename=name)
        compile(parsed, name, "exec")
        return ast.dump(parsed)

    if response.get("done") is not True or response.get("done_reason") != "stop":
        return "incomplete"
    try:
        candidate = json.loads(response["response"], object_pairs_hook=unique)
        if not isinstance(candidate, dict) or candidate.keys() != reference.keys():
            return "invalid_paths"
        matches = [tree(candidate[k], k) == tree(reference[k], k) for k in reference]
        return "same_ast" if all(matches) else "different_ast"
    except (SyntaxError, TypeError, KeyError, ValueError, OverflowError, RecursionError):
        return "invalid_output"
