"""Quantitative measures for Conflict Lab. A case, a repeat and a test are distinct units."""
from collections import Counter, defaultdict
from datetime import datetime
from math import isfinite, sqrt
from statistics import mean, median, stdev

from backend.benchmark.runner import Batch, FREEZE, corpus

DETECTORS = ("git", "ast")
ARMS = ("slm_only", "ast_assisted")
PREDICTIONS = ("compatible", "conflict")
STATUS = ("same_ast", "different_ast", "error", "missing_evidence", "incomplete",
          "invalid_paths", "invalid_output")


def ratio(n, d):
    return n/d if d else None


def interval(n, total):
    """Nominal 95% Wilson interval, conditional on independent units."""
    if not total:
        return None
    z = 1.959963984540054
    p = n/total
    c = p + z*z/(2*total)
    delta = z*sqrt((p*(1-p) + z*z/(4*total))/total)
    scale = 1+z*z/total
    return [0 if not n else (c-delta)/scale, 1 if n == total else (c+delta)/scale]


def distribution(values):
    data = sorted(v for v in values if v is not None)
    if not data:
        return dict(n=0, mean=None, median=None, sd=None, minimum=None, maximum=None)
    return dict(n=len(data), mean=mean(data), median=median(data),
                sd=stdev(data) if len(data)>1 else None, minimum=data[0], maximum=data[-1])


def confusion(pairs):
    counts = Counter()
    for actual, predicted in pairs:
        if actual not in PREDICTIONS or predicted not in (*PREDICTIONS, None):
            raise ValueError("Unexpected label")
        if predicted is None:
            counts["unknown"] += 1
        else:
            counts[("t" if actual == predicted else "f") + ("p" if predicted == "conflict" else "n")] += 1
    tp, tn, fp, fn, unknown = (counts[k] for k in ("tp", "tn", "fp", "fn", "unknown"))
    n = tp+tn+fp+fn
    return dict(tp=tp, tn=tn, fp=fp, fn=fn, unknown=unknown, classified=n, cases=n+unknown,
                coverage=ratio(n, n+unknown), precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                f1=ratio(2*tp, 2*tp+fp+fn), accuracy=ratio(tp+tn, n), accuracy_ci95=interval(tp+tn, n))


def check(condition):
    if not condition:
        raise ValueError("Inconsistent M13 evidence")


def duration(value):
    check(type(value) in (int, float) and isfinite(value) and value >= 0)
    return value


def validated(artifact, paired, sources):
    public, fixtures, freeze = sources
    config = Batch(**artifact["config"])
    check(artifact["schema"] == "conflictlab.m13.v1" and artifact["freeze_sha256"] == FREEZE
          and artifact["freeze"] == freeze and config.paired == paired
          and artifact["candidate_execution"] is False and set(config.ids) <= public.keys())
    check(artifact["inputs"] == [dict(scenario=public[k], fixture=fixtures[k]) for k in config.ids])
    start = datetime.fromisoformat(artifact["started_at"])
    check(start >= datetime.fromisoformat(freeze["frozen_at"]))
    elapsed = duration((datetime.fromisoformat(artifact["ended_at"])-start).total_seconds())
    expected = {(k, i+1): config.seed+i for k in config.ids for i in range(config.repeats)}
    for row in artifact["trials"]:
        check(expected.pop((row["id"], row["repeat"]), None) == row["seed"] and type(row["seed"]) is int)
        for detector in DETECTORS:
            check(row[detector]["prediction"] in (*PREDICTIONS, None))
            duration(row[detector]["seconds"])
        check(("resolution" in row) == paired)
        if paired:
            check(sorted(o["method"] for o in row["resolution"]) == sorted(ARMS))
            for o in row["resolution"]:
                check(o["status"] in STATUS and o["executed"] is False)
                if o["status"] != "missing_evidence":
                    check(o["request"]["seed"] == row["seed"])
                if o["status"] not in ("error", "missing_evidence"):
                    duration(o["response"]["wall_time_seconds"])
    check(not expected)
    return dict(run_id=artifact["run_id"], seconds=elapsed, trials=len(artifact["trials"]),
                cases=len(config.ids), repeats=config.repeats)


def detection_rows(trials, labels, families):
    grouped = defaultdict(list)
    for trial in trials:
        grouped[trial["id"]].append(trial)
    rows = []
    for key, group in grouped.items():
        row = dict(id=key, family=families[key], label=labels[key])
        for method in DETECTORS:
            predictions = {t[method]["prediction"] for t in group}
            row[method] = next(iter(predictions)) if len(predictions) == 1 else None
            row[method+"_variable"] = len(predictions)>1
        rows.append(row)
    return rows


def detection_stats(rows):
    return {m: dict(confusion((r["label"], r[m]) for r in rows),
                    variable=sum(r[m+"_variable"] for r in rows)) for m in DETECTORS}


def resolution_stats(rows):
    evaluated = [r for r in rows if r["passed"] is not None]
    cases = defaultdict(list)
    for r in rows:
        cases[r["id"]].append(r["match"])
    rates = [mean(items) for items in cases.values()]
    return dict(attempts=len(rows), cases=len(cases), matches=sum(r["match"] for r in rows),
                matched_case_rates=distribution(rates), static_rate=ratio(sum(r["match"] for r in rows), len(rows)),
                statuses=dict(Counter(r["status"] for r in rows)), evaluated=len(evaluated),
                successes=sum(r["success"] for r in evaluated) if evaluated else None,
                success_rate=ratio(sum(r["success"] for r in evaluated), len(evaluated)),
                passed=sum(r["passed"] for r in evaluated) if evaluated else None,
                tests=sum(r["tests"] for r in evaluated) if evaluated else None,
                test_pass_rate=ratio(sum(r["passed"] for r in evaluated), sum(r["tests"] for r in evaluated)),
                task_a=ratio(sum(r["task_a"] for r in evaluated), len(evaluated)),
                task_b=ratio(sum(r["task_b"] for r in evaluated), len(evaluated)),
                both=ratio(sum(r["task_a"] and r["task_b"] for r in evaluated), len(evaluated)),
                latency_seconds=distribution(r["seconds"] for r in rows))


def outcomes(trials, families, checks=None):
    records = []
    pending = {} if checks is None else dict(checks)
    for t in trials:
        for o in t["resolution"]:
            key = f'{t["id"]}/{t["seed"]}/{o["method"]}'
            row = dict(id=t["id"], family=families[t["id"]], seed=t["seed"], method=o["method"],
                       status=o["status"], match=o["status"]=="same_ast",
                       seconds=o.get("response", {}).get("wall_time_seconds"), passed=None, tests=None,
                       task_a=None, task_b=None, success=None, failed=[])
            if checks is not None:
                results = pending.pop(key, None)
                check(isinstance(results, dict) and set(results)=={"task_a", "task_b", "tasks"}
                      and all(s in ("passed", "failed") for s in results.values()))
                failed = sorted(k for k, s in results.items() if s=="failed")
                row.update(task_a=results["task_a"]=="passed", task_b=results["task_b"]=="passed",
                           passed=len(results)-len(failed), tests=len(results), success=not failed, failed=failed)
            records.append(row)
    check(not pending)
    return records


def summarize(detection, paired, checks=None):
    sources = corpus()
    _, fixtures, freeze = sources
    families = {k: v["family"] for k, v in fixtures.items()}
    runs = dict(detection=validated(detection, False, sources), paired=validated(paired, True, sources))
    trials = detection["trials"]
    decisions = detection_rows(trials, freeze["labels"], families)
    records = outcomes(paired["trials"], families, checks)

    def resolution(rows):
        return {m: resolution_stats([r for r in rows if r["method"]==m]) for m in ARMS}

    groups = {}
    for family in sorted(set(families.values())):
        cases = [r for r in decisions if r["family"]==family]
        attempts = [r for r in records if r["family"]==family]
        if cases or attempts:
            groups[family] = dict(detection=detection_stats(cases), resolution=resolution(attempts))
    paired_correct = Counter()
    for r in decisions:
        if None in (r["git"], r["ast"]):
            paired_correct["excluded"] += 1
        else:
            right = [m for m in DETECTORS if r[m]==r["label"]]
            winner = "both" if len(right)==2 else right[0] if right else "neither"
            paired_correct[winner] += 1
    return dict(schema="conflictlab.m14.v1", freeze_sha256=FREEZE, human_sign_off=freeze["human_sign_off"],
                scope="engineering pilot", runs=runs, detection=detection_stats(decisions),
                correctness=dict(paired_correct), decisions=decisions, outcomes=records,
                latency_seconds={m: distribution(t[m]["seconds"] for t in trials) for m in DETECTORS},
                resolution=resolution(records), families=groups)
