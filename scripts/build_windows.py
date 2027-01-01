"""Build the Windows source distribution without runtime state, credentials or caches."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipInfo, ZipFile

from backend.storage_lock import checked
from backend.benchmark.pilot import pilot

ROOT = Path(__file__).resolve().parents[1]
NAME = "ConflictLab-M16"
STATIC = (
    "scripts/build_windows.py", "validation_image/Dockerfile", "validation_image/.dockerignore", "validation_image/runner.py",
    "research/README.md", "research/experiments/profile_pilot.py", "research/results/m14-evidence.zip",
    "research/figures/detection.svg", "research/figures/families.svg", "research/figures/resolution.svg",
    "research/metrics/summary.json", "research/metrics/decisions.csv", "research/metrics/outcomes.csv",
    "research/metrics/tables.html",
    "docs/submission/README.md", "docs/submission/Report.pdf", "docs/submission/Diagrams.pdf",
    "docs/submission/Defense.pdf", "docs/submission/Defense.md", "docs/submission/render.py",
    "docs/submission/Manual.md", "docs/submission/Developer.md", "docs/submission/API.md",
    "docs/submission/openapi.json",
    "WINDOWS.md", "requirements.txt", "environment.yml", "frontend/index.html",
    "scripts/windows.py", "scripts/Setup_Windows.bat", "scripts/Start_Windows.bat", "scripts/Demo_Windows.bat",
    "frontend/assets/monaco/package/LICENSE", "frontend/assets/monaco/package/ThirdPartyNotices.txt",
    "research/metrics/M14-pilot.pdf", "research/experiments/verify.py", "research/ground_truth/freeze.py",
    "research/experiments/protocol.md", "research/ground_truth/README.md", "research/benchmarks/build.py",
    "research/benchmarks/acceptance_extra.json", "research/benchmarks/cooperbench.md",
    "research/M14.md", "docs/M14_SECURITY.md",
)


def contents():
    _, files = pilot()
    names = list(STATIC)
    for glob in ("tests/**/*.py", "tests/**/*.cjs", "backend/**/*.py","frontend/scripts/*.js","frontend/styles/*.css",
                 "frontend/assets/monaco/package/min/vs/**/*"):
        for p in ROOT.glob(glob):
            checked(p)
            if p.is_file():
                names.append(p.relative_to(ROOT).as_posix())
    for name in names:
        path = checked(ROOT/name)
        if (not path.is_file() or path.resolve()!=path or any(
                (part.startswith(".") and name!="validation_image/.dockerignore") or part=="__pycache__" for part in Path(name).parts)):
            raise ValueError(f"Unexpected package member {name}")
        files[name] = path.read_bytes()
    # pilot() returns paths relative to research/. Package only the pinned source set.
    for name in list(files):
        if name not in names:
            files["research/"+name]=files.pop(name)
    if len(set(name.casefold() for name in files))!=len(files):
        raise ValueError("Ambiguous package names")
    files["README.md"] = (b"# Conflict Lab M16\n\n[Submission index](docs/submission/README.md) | "
                          b"[Windows installation](WINDOWS.md)\n")
    manifest={k:sha256(raw).hexdigest() for k,raw in sorted(files.items())}
    files["package-manifest.json"]=json.dumps(manifest,indent=2,sort_keys=True).encode()
    return files


def build():
    files=contents()
    stream=BytesIO()
    with ZipFile(stream,"w") as archive:
        for name,raw in sorted(files.items()):
            archive.writestr(ZipInfo(NAME+"/"+name),raw,compress_type=ZIP_DEFLATED)
    raw=stream.getvalue()
    with ZipFile(BytesIO(raw)) as archive:
        if archive.testzip() or len(archive.namelist())!=len(files):
            raise ValueError("Archive verification failed")
    return raw


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    payload=build()
    with args.output.open("xb") as stream:
        stream.write(payload)
    print(args.output, len(payload), "bytes", sha256(payload).hexdigest())
