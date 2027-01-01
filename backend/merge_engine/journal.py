"""Append-only integration history. No checkout, reset, staging index or source-repository writes."""
import io
import json
import re
from datetime import datetime, timezone
from zipfile import ZIP_DEFLATED, ZipFile

from backend.merge_engine.planning import MAX_TOTAL, manifest, safe_names
from backend.resolver.capture import StaleFinding
from backend.services.agent_commit_service import execute_git
from backend.services.repository_service import is_link
from backend.validator.static_checks import ValidationError

REF = "refs/heads/integration"
ZERO = "0" * 40
CONFIG = b"[core]\n\trepositoryformatversion = 0\n\tbare = false\n\tautocrlf = false\n"


def _oid(data):
    oid = data.decode("ascii").strip()
    if not re.fullmatch("[0-9a-f]{40}", oid):
        raise ValidationError("Invalid integration object.")
    return oid


def _git(root, *args, data=None):
    return execute_git(root, "-c", "user.name=ConflictLab Integration",
                       "-c", "user.email=integration@localhost", *args, input_data=data)


def _tree(root, files):
    safe_names(files)
    directory = {}
    for path, content in files.items():
        parts = path.split("/")
        cursor = directory
        for folder in parts[:-1]:
            cursor = cursor.setdefault(folder, {})
        cursor[parts[-1]] = _oid(_git(root, "hash-object", "-w", "--stdin", data=content))

    def write(items):
        rows = []
        for name, item in sorted(items.items()):
            entry = "040000 tree " + write(item) if isinstance(item, dict) else "100644 blob " + item
            rows.append((entry + "\t" + name + "\0").encode())
        return _oid(_git(root, "mktree", "-z", data=b"".join(rows)))

    return write(directory)


def _commit(root, tree, parents, message):
    args = [arg for parent in parents for arg in ("-p", parent)]
    return _oid(_git(root, "commit-tree", tree, *args,
                     data=(json.dumps(message, sort_keys=True) + "\n").encode()))


def _initialize(root):
    root.mkdir()
    _git(root, "init", "--template=", "--object-format=sha1", "--initial-branch=integration")
    # Only the freshly created, metadata-only integration repository is initialized here.
    meta = root / ".git"
    if any(is_link(p) for p in (root, meta, meta/"config")) or (meta/"config").stat().st_nlink != 1:
        raise ValidationError("Invalid integration initialization.")
    (meta/"config").write_bytes(CONFIG)
    with (meta/"conflictlab-integration").open("xb") as marker:
        marker.write(root.name.encode("ascii"))


def _check(root):
    meta = root / ".git"
    if not meta.is_dir() or any(is_link(p) for p in (meta, root, *root.parents)):
        raise ValidationError("Unsafe integration repository.")
    if any(p.name != ".git" for p in root.iterdir()):
        raise ValidationError("Unexpected integration working files.")
    pending = [meta]
    while pending:
        for p in pending.pop().iterdir():
            if is_link(p) or (p.is_file() and p.stat().st_nlink != 1):
                raise ValidationError("Linked integration metadata.")
            if p.is_dir():
                pending.append(p)
    if ((meta/"conflictlab-integration").read_bytes() != root.name.encode("ascii")
            or (meta/"config").read_bytes() != CONFIG
            or (meta/"HEAD").read_bytes().strip() != b"ref: refs/heads/integration"):
        raise ValidationError("Integration repository ownership or configuration changed.")
    pointer = meta / REF
    if pointer.exists() and not re.fullmatch(rb"[a-f0-9]{40}", pointer.read_bytes().strip()):
        raise ValidationError("Invalid integration branch.")
    if any((meta/path).exists() for path in ("commondir", "objects/info/alternates",
                                            "info/grafts", "shallow", "config.worktree")):
        raise ValidationError("External Git storage is not supported.")


def history(root):
    if not root.exists():
        return []
    _check(root)
    if not _git(root, "for-each-ref", "--format=%(objectname)", REF).strip():
        return []
    rows = _git(root, "log", "--first-parent", "--format=%H%x09%T%x09%P%x09%s", REF)
    result = []
    for line in rows.decode("utf-8").splitlines():
        commit, tree, parents, message = line.split("\t", 3)
        event = json.loads(message)
        if not isinstance(event, dict) or event.get("action") not in ("snapshot", "accepted", "rejected", "rollback"):
            raise ValidationError("Invalid integration event.")
        result.append(dict(event, commit=commit, tree=tree, parents=parents.split()))
    if not result or result[-1]["action"] != "snapshot":
        raise ValidationError("Initial snapshot missing.")
    for i, entry in enumerate(result):
        if entry["action"] == "snapshot":
            if i != len(result)-1 or entry["parents"]:
                raise ValidationError("Invalid baseline snapshot.")
            continue
        prior = result[i+1]
        count = 3 if entry["action"] == "accepted" else 1
        if (len(entry["parents"]) != count or entry["parents"][0] != prior["commit"]
                or entry.get("snapshot", prior["commit"]) != prior["commit"]):
            raise ValidationError("Broken integration history.")
        if entry["action"] != "accepted" and entry["tree"] != result[-1]["tree"]:
            raise ValidationError("Invalid restored tree.")
    return result


def active(entries):
    return next((r for r in entries if r["action"] != "rejected"), None)


def head(entries):
    return entries[0]["commit"] if entries else ZERO


def _publish(root, commit, expected):
    # Compare-and-swap is the only publication step. A competing decision wins intact.
    _check(root)
    _git(root, "update-ref", "--no-deref", REF, commit, expected)
    return commit


def record(root, plan, raw, expected, accepted, report):
    entries = history(root)
    if head(entries) != expected:
        raise StaleFinding()
    if any(plan["versions"][k] != manifest(files) for k, files in raw.items()):
        raise StaleFinding()
    if accepted and (not report["merge_eligible"] or report["status"] != "passed"
                     or report["plan_hash"] != plan["plan_hash"]):
        raise ValidationError("Fresh successful validation required.")
    state = active(entries)
    if state and state["action"] == "accepted":
        raise ValidationError("Roll back the existing integration before a replacement.")
    if not root.exists():
        _initialize(root)
    _check(root)
    base = {"project_id":plan["project_id"], "repository":plan["repository"],
            "baseline_commit":plan["baseline_commit"], "baseline_hash":plan["baseline_hash"],
            "at":datetime.now(timezone.utc).isoformat()}
    if entries:
        initial = entries[-1]
        if (any(initial[k] != base[k] for k in base if k != "at")
                or initial["manifest"] != plan["versions"]["baseline"]
                or initial["tree"] != state["tree"]):
            raise StaleFinding()
        snapshot, before = expected, initial["tree"]
    else:
        before = _tree(root, raw["baseline"])
        snapshot = _commit(root, before, [], dict(base, action="snapshot", manifest=manifest(raw["baseline"])))
    parents = [snapshot]
    tree = before
    if accepted:
        for agent in ("agent_a", "agent_b"):
            parents.append(_commit(root, _tree(root, raw[agent]), [snapshot],
                                   dict(base, action=agent, manifest=plan["versions"][agent])))
        tree = _tree(root, raw["candidate"])
    event = dict(base, action="accepted" if accepted else "rejected", snapshot=snapshot,
                 plan_hash=plan["plan_hash"], candidate_id=plan["candidate_id"],
                 report_hash=report["report_hash"], mode=plan["mode"],
                 paths=[c["path"] for c in plan["changes"]],
                 manifest=plan["versions"]["candidate" if accepted else "baseline"])
    commit = _commit(root, tree, parents, event)
    if accepted:
        _files(root, before, plan["versions"]["baseline"])
        _files(root, tree, event["manifest"])
    return _publish(root, commit, expected)


def rollback(root, expected):
    entries = history(root)
    if not entries or head(entries) != expected:
        raise StaleFinding()
    state = entries[0]
    if state["action"] != "accepted" or state["snapshot"] != entries[1]["commit"]:
        raise ValidationError("No current merge to roll back.")
    prior = entries[1]
    _files(root, prior["tree"], prior["manifest"])
    event = {k:state[k] for k in ("project_id","repository","baseline_commit","baseline_hash")}
    event.update(action="rollback", restored=prior["commit"], manifest=prior["manifest"],
                 at=datetime.now(timezone.utc).isoformat())
    commit = _commit(root, prior["tree"], [expected], event)
    return _publish(root, commit, expected)


def _files(root, tree, expected):
    items = {}
    remaining = MAX_TOTAL
    for row in _git(root, "ls-tree", "-rz", tree).split(b"\0"):
        if not row:
            continue
        detail, name = row.split(b"\t", 1)
        mode, kind, object_id = detail.split()
        if mode != b"100644" or kind != b"blob" or name.decode() in items:
            raise ValidationError("Invalid integration tree.")
        oid = _oid(object_id)
        size = int(_git(root, "cat-file", "-s", oid))
        if not 0 <= size <= remaining:
            raise ValidationError("Export limit exceeded.")
        remaining -= size
        data = _git(root, "cat-file", "blob", oid)
        if len(data) != size:
            raise ValidationError("Git object size mismatch.")
        items[name.decode()] = data
    safe_names(items)
    if manifest(items) != expected:
        raise ValidationError("Integration manifest mismatch.")
    return items


def export(root, expected):
    entries = history(root)
    if not entries or head(entries) != expected:
        raise StaleFinding()
    current = entries[0]
    if current["action"] != "accepted":
        raise ValidationError("Only a current accepted integration can be exported.")
    files = _files(root, current["tree"], current["manifest"])
    buf = io.BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as archive:
        for path, data in sorted(files.items()):
            archive.writestr(path, data)
    return buf.getvalue()
