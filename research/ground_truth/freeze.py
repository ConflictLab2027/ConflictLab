"""Recompute agreement and verify the v1 label freeze without running detectors."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
LABELS = ("compatible", "conflict")


def compare(original, review):
    def index(rows):
        result = {r["id"]: r for r in rows}
        if not rows or len(result) != len(rows) or any(
            r["label"] not in LABELS or not r["reason"].strip() for r in rows
        ):
            raise ValueError("Incomplete or duplicate judgments")
        return result
    a, b = index(original), index(review)
    if a.keys() != b.keys():
        raise ValueError("Unpaired IDs")
    table = {x: {y: 0 for y in LABELS} for x in LABELS}
    queue = []
    for key in sorted(a):
        first, second = a[key]["label"], b[key]["label"]
        table[first][second] += 1
        if b[key]["confidence"] not in ("low", "medium", "high") or b[key]["flag"] not in ("yes", "no"):
            raise ValueError("Invalid review")
        if first != second or b[key]["flag"] == "yes" or b[key]["confidence"] == "low":
            queue.append(dict(id=key, original=a[key], reviewer=b[key], human_decision=None,
                              human_reason=None, adjudicator=None, adjudicated_at=None))
    n = len(a)
    agreements = sum(table[k][k] for k in LABELS)
    expected = sum(sum(table[k].values()) * sum(row[k] for row in table.values()) for k in LABELS)
    return dict(n=n, agreements=agreements, disagreement_count=n-agreements,
                agreement_percent=100*agreements/n, expected_agreement=expected/n**2,
                cohens_kappa=(n*agreements-expected)/(n*n-expected) if expected != n*n else None,
                original_by_reviewer=table, confidence=dict(Counter(r["confidence"] for r in review)),
                human_adjudication=queue)


def calculate():
    files = {}
    def load(name):
        raw = (ROOT.parent / name).read_bytes().replace(b"\r\n", b"\n")
        files[name] = sha256(raw).hexdigest()
        return raw
    scenarios = json.loads(load("ground_truth/blind.json"))["scenarios"]
    fixtures = json.loads(load("benchmarks/fixtures.json"))
    original = json.loads(load("ground_truth/original.json"))
    review = [dict(zip(("id", "label", "confidence", "flag", "reason"), line.split("\t"), strict=True))
              for line in load("ground_truth/reviewer.tsv").decode().splitlines()]
    ids = [s["id"] for s in scenarios]
    if len(ids) != 60 or any(ids != [r["id"] for r in rows] for rows in (fixtures, original)):
        raise ValueError("Unexpected corpus")
    result = compare(original, review)
    clear = not result["human_adjudication"]
    return dict(version="m13-v1", reviewer_model="GPT-6 (Codex)", human_verification="pending",
                human_sign_off="pending", status="frozen-ai-reviewed" if clear else "awaiting-adjudication",
                sha256_lf=files, review=result,
                labels={r["id"]: r["label"] for r in original} if clear else None)


if __name__ == "__main__":
    path = ROOT / "freeze.json"
    data = calculate()
    if sys.argv[1:] == ["--create"]:
        with path.open("x", encoding="utf8", newline="\n") as f:
            json.dump(dict(data, frozen_at=datetime.now(timezone.utc).isoformat()), f, indent=2, sort_keys=True)
            f.write("\n")
    saved = json.loads(path.read_bytes())
    print(saved.pop("frozen_at"), data["review"])
    if saved != data:
        raise SystemExit("Mismatch against frozen v1")
    print(sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
