"""Offline, deterministic M14 dashboard exports. Only pinned data enter the ZIP."""
import csv
from hashlib import sha256
from html import escape
from io import BytesIO, StringIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .figures import NAMES, figures, pct
from .metrics import ARMS, DETECTORS
from .pilot import pilot


def seconds(v):
    return f"{v:.4f}" if v is not None else "N/A"


def tables(s):
    detection = []
    latency = []
    for method in DETECTORS:
        d = s["detection"][method]
        ci = d["accuracy_ci95"]
        detection.append([NAMES[method], d["tp"], d["tn"], d["fp"], d["fn"], d["unknown"],
                          pct(d["precision"]), pct(d["recall"]), pct(d["f1"]), pct(d["accuracy"]),
                          " – ".join(map(pct, ci)) if ci else "N/A"])
    resolution = []
    for method in ARMS:
        r = s["resolution"][method]
        resolution.append([NAMES[method], r["cases"], r["attempts"], r["matches"], r["evaluated"],
                           pct(r["success_rate"]), pct(r["test_pass_rate"]), pct(r["task_a"]),
                           pct(r["task_b"]), pct(r["both"])])
    for name, d in list(s["latency_seconds"].items()) + [
            (m, s["resolution"][m]["latency_seconds"]) for m in ARMS]:
        latency.append([NAMES[name], d["n"]] + [seconds(d[k]) for k in ("mean","median","sd","minimum","maximum")])
    categories = []
    for family, group in s["families"].items():
        d, r = group["detection"], group["resolution"]
        categories.append([family.replace("_"," "), d["git"]["cases"], pct(d["git"]["accuracy"]),
                           pct(d["ast"]["accuracy"]), r["slm_only"]["attempts"],
                           pct(r["slm_only"]["success_rate"]), pct(r["ast_assisted"]["success_rate"])])
    yield ("Detection by unique case", ["Detector","TP","TN","FP","FN","Unknown","Precision","Recall",
                                        "F1","Accuracy","95% interval"], detection,
           "Positive means conflict. Each ID counts once. Missing or inconsistent repeats are unknown and excluded "
           "from rates. Wilson intervals are descriptive. Shared templates limit independence.")
    yield ("Resolution by attempt", ["Method","Cases","Attempts","AST matches","Evaluated","Success",
                                      "Tests passed","Task A","Task B","Both"], resolution,
           "Each attempt is a method, case and seed. AST matches compare complete parsed packages. "
           "Behavioral rates use evaluated attempts only. N/A indicates missing evidence or an undefined rate.")
    yield ("Category comparison", ["Family","Cases","Git accuracy","AST accuracy","Attempts per arm",
                                   "SLM success","Assisted success"], categories,
           "No extrapolation to untested families. The paired pilot intentionally samples two cases.")
    yield ("Elapsed seconds per observation", ["Method","N","Mean","Median","Sample SD","Min","Max"], latency,
           "Detection includes each repeat and trivial Git merges. Resolution is client request time only. "
           "First-call loading, caching and operation order can affect timings.")
    if "resources" in s:
        rows = []
        for key, r in s["resources"].items():
            rows.append([key, seconds(s["runs"][key]["seconds"]), seconds(r["seconds"]), r["samples"],
                         seconds(r["cpu_seconds"]), pct(r["host_cpu_percent_mean"]/100),
                         round(r["peak_rss_bytes"]/2**20, 1),
                         round(r["model_vram_bytes"]/2**20, 1) if r["model_vram_bytes"] is not None else "N/A"])
        yield ("Resources on a separate replay", ["Batch","Original s","Replay s","Samples","CPU s",
                "Host CPU","Peak RSS MiB","Model VRAM MiB"], rows,
               "CPU seconds and sampled peak resident memory cover Python only. Host CPU includes unrelated work. "
               "VRAM is the peak sampled model allocation reported by Ollama. The replay is excluded from scoring.")


def findings(s):
    if "behavior" not in s:
        return "<p>Static input only. No behavioral record was supplied.</p>"
    return """<aside><h2>Scope and interpretation</h2>
<h3>Where detection differed</h3>
<p>The same ten provider renames explain all ten additional AST detections. The textual merge left each new
consumer pointing to a removed function. These repeated templates do not establish general accuracy.</p>
<h3>What passed in Docker</h3>
<p>Eight archived responses, four distinct packages, two selected cases. Each response had a combined
acceptance test and one probe per task. Success required all three. SLM-only passed 6 of 12 tests
and resolved the dependency case with both seeds. AST-assisted passed 4 of 12 tests, preserving task A
on all four attempts while missing task B each time. Neither method resolved the arithmetic case.</p>
<h3>Limits of the comparison</h3>
<p>The task probes were added after reviewing the outputs. They sample behavior. They do not establish
general correctness or implementation details such as delegation. The first SLM-only call took 4.519 s.
Model latency includes any loading cost. A separate one-time Docker assessment took 14.55 s in total.
No timeouts, infrastructure errors or observed security violations were recorded. Human sign-off remains pending.</p>
</aside>"""


def printable(s):
    sections = []
    def cells(tag, values):
        return "".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in values)
    for i, (title, columns, rows, note) in enumerate(tables(s), 1):
        body = "".join("<tr>"+cells("td", row)+"</tr>" for row in rows)
        sections.append(f"<section><table><caption>Table {i}. {title}</caption><thead><tr>"
                        f"{cells('th', columns)}</tr></thead><tbody>{body}</tbody></table><p>{note}</p></section>")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><title>Conflict Lab | M14 pilot</title>
<style>
@page{size:A4 landscape;margin:15mm}
body{margin:3% auto;max-width:1080px;color:#16293f;font:15px/1.45 Georgia,serif}
h1,caption{font-weight:bold;text-align:left}caption{padding:8px 0;font-size:17px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
thead{border-top:2px solid;border-bottom:1px solid}tbody{border-bottom:1px solid}
th,td{padding:6px;text-align:right;white-space:nowrap}td:first-child,th:first-child{text-align:left}
p,footer{font-size:13px;color:#374b62}section{break-inside:avoid;margin:1em 0 2em}
aside{margin:20px 0 24px;max-width:92%}aside h3{margin:14px 0 4px}aside p{margin:0;font-size:15px}
svg{width:100%;height:auto;max-height:148mm}figure{break-before:page;margin:0}
figcaption{margin-top:12px;padding-top:10px;border-top:1px solid #aab8c7;color:#374b62}
footer{border-top:1px solid #aab8c7;padding-top:8px;font-size:12px}
@media print {body{margin:0}section:nth-of-type(3),section:nth-of-type(5){break-before:page}}
</style><body><h1>Conflict Lab · Controlled Python pilot</h1>
<p>AI-reviewed labels. Human verification and formal evaluation pending. Synthetic cases share templates.</p>
""" + "".join(sections) + findings(s) + "<footer>Frozen label SHA-256 " + escape(s["freeze_sha256"]) + (
        "<br>Run IDs " + " · ".join(escape(v["run_id"]) for v in s["runs"].values()) + "</footer>") + (
        "".join(f"<figure>{svg}<figcaption>Figure {i}. {caption}</figcaption></figure>"
                for i, (svg, caption) in enumerate(zip(figures(s).values(), (
                    "Detection scores count each case once. Accuracy includes compatible pairs. Precision and recall use conflict as the positive label.",
                    "Within-family accuracy includes both correct conflict and compatible decisions. Some families share the same edit mechanism.",
                    "AST matches require the parsed package to match the reference. Behavioral success requires all three tests. Both tasks counts only the two task probes."
                )), 1)) + "</body></html>")


def csv_file(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: "|".join(v) if isinstance(v, list) else v for k, v in row.items()})
    return stream.getvalue().encode()


def encoded(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()


def derived(summary):
    files = {}
    files["metrics/summary.json"] = encoded(summary)
    files["metrics/decisions.csv"] = csv_file(summary["decisions"])
    files["metrics/outcomes.csv"] = csv_file(summary["outcomes"])
    files["metrics/tables.html"] = printable(summary).encode()
    for name, svg in figures(summary).items():
        files["figures/"+name] = svg.encode()
    return files


def bundle():
    summary, files = pilot()
    files.update(derived(summary))
    files["manifest.json"] = encoded({k: sha256(v).hexdigest() for k,v in files.items()})
    return files


def archive(files=None):
    data = BytesIO()
    with ZipFile(data, "w") as output:
        for name, raw in sorted((bundle() if files is None else files).items()):
            output.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED)
    return data.getvalue()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--detection", type=Path, help="Optional new M13 detection run, static review only")
    parser.add_argument("--paired", type=Path, help="Matching M13 paired run")
    args = parser.parse_args()
    if bool(args.detection) != bool(args.paired):
        parser.error("Supply both M13 archives or neither")
    if args.detection:
        from .metrics import summarize
        from .methods import unique
        def read_run(path):
            if not path.is_file() or path.stat().st_size > 64*1024*1024:
                parser.error("Expected a local M13 JSON file up to 64 MiB")
            return json.loads(path.read_bytes(), object_pairs_hook=unique)
        result = summarize(read_run(args.detection), read_run(args.paired))
        data = archive(derived(result))
    else:
        data = archive()
    with args.output.open("xb") as stream:
        stream.write(data)
    print(args.output, sha256(data).hexdigest())
