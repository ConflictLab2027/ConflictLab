"""Build three-way regions with server-owned paths. Never run proposed code."""

from difflib import SequenceMatcher, unified_diff
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from backend.agents.edit_parser import reject_constant, reject_duplicate_keys, validate_relative_path
from backend.ast_engine.analysis import MAX_BYTES, analyze_source
from backend.resolver.context import digest

AGENTS = ("agent_a", "agent_b")


class PatchError(ValueError):
    pass


def _anchor(line):
    match = re.match(r"^(\s*(?:(?:async\s+)?def\s+\w+|class\s+\w+|[\w.]+(?=\s*[:=(])))", line)
    return match.group(1) if match else line


def _edits(base, side, agent):
    for tag, i, j, u, v in SequenceMatcher(None, base, side, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and j - i != v - u:
            # A changed assignment next to an insertion is often one text diff.
            # Align by declaration or target to keep the insertion separate.
            align = SequenceMatcher(None, list(map(_anchor, base[i:j])),
                                    list(map(_anchor, side[u:v])), autojunk=False)
            for _, l, r, m, n in align.get_opcodes():
                if r - l == n - m:
                    for k in range(r - l):
                        yield i+l+k, i+l+k+1, agent, u+m+k, [side[u+m+k]]
                else:
                    yield i+l, i+r, agent, u+m, side[u+m:u+n]
        elif j - i == v - u:
            # Keep adjacent independent changes out of a conflict.
            for k in range(j - i):
                yield i+k, i+k+1, agent, u+k, [side[u+k]]
        else:
            yield i, j, agent, u, side[u:v]


def _groups(base, a, b):
    edits = sorted([*_edits(base, a, AGENTS[0]), *_edits(base, b, AGENTS[1])])
    group, end = [], -1
    for edit in edits:
        start, stop = edit[:2]
        if group and start >= end and not (start == stop == group[0][0] == end):
            yield group
            group = []
        group.append(edit)
        end = max(end, stop)
    if group:
        yield group


def _version(base, group, start, end, agent):
    result, cursor = [], start
    for i, j, owner, _, lines in group:
        if agent == owner:
            result.extend(base[cursor:i])
            result.extend(lines)
            cursor = j
    return "".join(result + base[cursor:end])


def _touches(edit, row):
    i, j, _, u, lines = edit
    for side, start, stop in (("before", i, j), ("after", u, u + len(lines))):
        if row[side] and start < stop:
            span = row[side]["span"]
            if not span or (start < span["end_line"] and stop >= span["line"]):
                return True
    return False


def _parts(path, original, a, b, findings):
    if a == b:
        return [a]
    if not findings and (a == original or b == original):
        return [b if a == original else a]
    if None in (original, a, b):
        return [dict(line=1, original=original, agent_a=a, agent_b=b, whole_file=True)]
    base, left, right = (s.splitlines(keepends=True) for s in (original, a, b))
    if max(map(len, (base, left, right))) > 3000:
        raise PatchError("File too long for automatic alignment.")
    groups = list(_groups(base, left, right))
    overlaps = {k for k, group in enumerate(groups) if len({e[2] for e in group}) > 1}
    selected = set()
    for finding in findings:
        # Prefer real overlaps to a whole enclosing class or function.
        hits = {k for k, group in enumerate(groups)
                if any(finding[e[2]]["path"] == path and _touches(e, finding[e[2]]) for e in group)}
        if not hits:
            raise PatchError("Cannot locate a conflict in the captured edits.")
        if finding.get("rule") in ("C06", "C09", "C12"):
            selected.update(hits)
        else:
            selected.update(hits & overlaps or hits)
    result, cursor = [], 0
    for k, group in enumerate(groups):
        start, end = group[0][0], max(e[1] for e in group)
        result.append("".join(base[cursor:start]))
        x, y = (_version(base, group, start, end, name) for name in AGENTS)
        if k in overlaps and k not in selected and x != y:
            # Only auto-combine distinct, simple top-level assignment insertions.
            targets = [re.fullmatch(r"([^\W\d]\w*)\s*=[^=\r\n]+[\r\n]*", text) for text in (x, y)]
            if start == end and all(targets) and targets[0][1] != targets[1][1]:
                result.append(x + ("" if x.endswith(("\n", "\r")) else "\n") + y)
            else:
                raise PatchError("Unclassified overlapping lines require manual review outside Studio.")
        elif k in selected and x != y:
            result.append(dict(line=start+1, original="".join(base[start:end]),
                               agent_a=x, agent_b=y, whole_file=False))
        else:
            result.append(x if group[0][2] == "agent_a" else y)
        cursor = end
    result.append("".join(base[cursor:]))
    return result


def build_plan(report, detection):
    if report["partial"] or detection["status"] != "review":
        raise PatchError("A complete scan with at least one conflict is required.")
    if len(detection["findings"]) > 32:
        raise PatchError("Too many findings in this batch. Review manually.")
    a, b = ({item["path"]: item for item in report["agents"][name]["files"]} for name in AGENTS)
    paths = sorted(a.keys() | b.keys())
    if len(paths) > 32 or len({p.casefold() for p in paths}) != len(paths):
        raise PatchError("Too many paths or ambiguous case variants.")
    files, slots = {}, []
    for path in paths:
        validate_relative_path(path)
        if Path(path).suffix.lower() not in (".py", ".pyi"):
            raise PatchError("Unsupported path.")
        original = (a.get(path) or b[path])["baseline_source"]
        left = a[path]["agent_source"] if path in a else original
        right = b[path]["agent_source"] if path in b else original
        findings = [f for f in detection["findings"]
                    if path in (f["agent_a"]["path"], f["agent_b"]["path"])]
        parts = _parts(path, original, left, right, findings)
        for part in parts:
            if isinstance(part, dict):
                part.update(id=f"S{len(slots)+1}", path=path)
                slots.append(part)
        files[path] = {"original": original, "parts": parts}
    if not 1 <= len(slots) <= 24:
        raise PatchError("No safely editable regions or too many conflicts. Review manually.")
    return {"files": files, "slots": slots}


def parse_patch(raw, slots):
    if not isinstance(raw, str) or len(raw.encode()) > 262144:
        raise PatchError("Invalid response size.")
    try:
        data = json.loads(raw, object_pairs_hook=reject_duplicate_keys, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        raise PatchError("Expected one JSON object with unique keys.") from exc
    if not isinstance(data, dict) or set(data) != {"explanation", "patches"}:
        raise PatchError("Expected only explanation and patches.")
    reason, patches = data["explanation"], data["patches"]
    if not isinstance(reason, str) or not reason.strip() or len(reason.encode()) > 3000:
        raise PatchError("A short explanation is required.")
    if not isinstance(patches, list) or len(patches) != len(slots):
        raise PatchError("Every region needs one replacement.")
    remaining = {slot["id"]: slot for slot in slots}
    for patch in patches:
        if not isinstance(patch, dict) or set(patch) != {"id", "code"}:
            raise PatchError("Only id and code are allowed per patch.")
        key, code = patch["id"], patch["code"]
        if not isinstance(key, str) or key not in remaining:
            raise PatchError("Unknown or repeated region ID.")
        slot = remaining.pop(key)
        if code is None and slot["whole_file"] and None in (slot["agent_a"], slot["agent_b"]):
            continue
        if not isinstance(code, str) or len(code.encode()) > MAX_BYTES or "\0" in code:
            raise PatchError("Invalid replacement text.")
        if re.search(r"(?m)^\s*(?:<<<<<<<|=======|>>>>>>>|\x60{3})", code):
            raise PatchError("Unresolved markers or Markdown in replacement.")
        if not code.strip() and all((s or "").strip() for s in (slot["agent_a"], slot["agent_b"])):
            raise PatchError("An empty replacement would drop both edits.")
    return data


def stage(plan, raw):
    patch = parse_patch(raw, plan["slots"])
    codes = {p["id"]: p["code"] for p in patch["patches"]}
    files = []
    with TemporaryDirectory(prefix="conflictlab_resolution_") as folder:
        root = Path(folder).resolve()
        for path, info in plan["files"].items():
            original, parts = info["original"], info["parts"]
            chunks = []
            for index, part in enumerate(parts):
                if not isinstance(part, dict):
                    chunks.append(part)
                    continue
                code = codes[part["id"]]
                if code and not code.endswith(("\r", "\n")) and any(parts[index+1:]):
                    code += "\n"
                chunks.append(code)
            result = chunks[0] if len(chunks) == 1 else "".join(chunks)
            if result and re.search(r"(?m)^\s*(?:<<<<<<<|=======|>>>>>>>)", result):
                raise PatchError("Candidate contains unresolved merge markers.")
            if result is not None:
                if len(result.encode()) > MAX_BYTES or analyze_source(result, path)["status"] != "ok":
                    raise PatchError("Candidate is too large or contains invalid Python.")
                target = root / path
                if not target.resolve().is_relative_to(root):
                    raise PatchError("Unsafe temporary path.")
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as stream:
                    stream.write(result.encode())
                if target.read_bytes() != result.encode():
                    raise PatchError("Temporary write verification failed.")
            diff = unified_diff((original or "").splitlines(), (result or "").splitlines(),
                                fromfile="original/" + path, tofile="candidate/" + path, lineterm="")
            files.append({"path": path, "original": original, "resolved": result,
                          "sha256": hashlib.sha256(result.encode()).hexdigest() if result is not None else None,
                          "diff": "\n".join(diff)})
    return {"candidate_id": digest([(f["path"], f["sha256"]) for f in files]),
            "patch": patch, "files": files, "temporary_copy_verified": True}
