"""Compare two valid M06 trees from one relative Python path."""

import hashlib
import json
from collections import Counter, defaultdict, deque

from backend.ast_engine.analysis import AnalysisLimit

BINDINGS = {"Assign", "AnnAssign", "AugAssign", "NamedExpr", "TypeAlias"}


def _digest(node, nodes, fields):
    """Reconstruct a component hash using child hashes instead of preorder IDs."""
    def canonical(value):
        if isinstance(value, list):
            return [canonical(item) for item in value]
        if isinstance(value, dict) and "node" in value:
            return nodes[value["node"]]["fingerprint"]
        return value

    parts = {key: canonical(node["fields"][key]) for key in fields}
    data = json.dumps([node["kind"], parts], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def _side(node, label, digest=None, start=None):
    span = node["span"]
    if start:
        span = dict(span, line=start["line"], column=start["column"])
    return {"name": label, "span": span, "fingerprint": digest or node["fingerprint"]}


def _site(node, nodes):
    """Location in the enclosing definition, independent of whitespace and lines."""
    steps = []
    while node["parent"] is not None:
        steps.append((node["field"], node["position"]))
        node = nodes[node["parent"]]
        if "symbol" in node:
            break
    return hashlib.sha256(json.dumps(steps).encode()).hexdigest()


def _reordered(before, after):
    """Check relative order of surviving module statements even amid other edits."""
    def body(tree):
        nodes = tree["nodes"]
        return [nodes[ref["node"]]["fingerprint"] for ref in nodes[0]["fields"]["body"]]

    left, right = body(before), body(after)
    common = Counter(left) & Counter(right)

    def retained(order):
        remaining = common.copy()
        for digest in order:
            if remaining[digest]:
                remaining[digest] -= 1
                yield digest

    return list(retained(left)) != list(retained(right))


def _inventory(report):
    definitions, groups = {}, defaultdict(list)
    if report is None:
        return definitions, groups
    nodes = report["nodes"]
    for symbol in report["symbols"]:
        node = nodes[symbol["node"]]
        kind = symbol["kind"].removeprefix("async_")
        fields = node["fields"]
        decorators = fields["decorator_list"]
        first = nodes[decorators[0]["node"]]["span"] if decorators else None
        if first:
            first = dict(first, column=max(0, first["column"] - 1))
        entry = _side(node, symbol["id"], start=first)
        shape = _digest(node, nodes, fields.keys() - {"name"})
        if kind == "class":
            facet, keys = "inheritance", ("bases", "keywords")
        else:
            facet, keys = "signature", ("args", "returns", "type_params")
        component = dict(entry, fingerprint=_digest(node, nodes, keys))
        definitions[(kind, symbol["id"])] = (node["scope"], entry, shape, facet, component)

    for node in nodes:
        kind, info = node["kind"], node["detail"]
        if kind in BINDINGS:
            category, label = "variable", ", ".join(info["targets"])
        elif kind in ("Import", "ImportFrom"):
            category = "import"
            prefix = "." * info["level"] + (info["module"] or "")
            label = ("from " + prefix + " " if prefix else "") + "import " + ", ".join(
                item["name"] + (" as " + item["alias"] if item["alias"] else "")
                for item in info["imports"])
        elif kind == "Call":
            category, label = "call", info["callee"]
        elif node["parent"] == 0 and "symbol" not in node:
            if kind == "Expr" and nodes[node["fields"]["value"]["node"]]["kind"] == "Call":
                continue
            category, label = "statement", kind
        else:
            continue
        entry = _side(node, label)
        entry["site"] = _site(node, nodes)
        groups[(node["scope"], category)].append(entry)
    return definitions, groups


def _pair(left, right, key):
    """Stable multiset match so an inserted occurrence does not shift every call."""
    choices = defaultdict(deque)
    for i, row in enumerate(right):
        choices[row[key]].append(i)
    matches, rest, used = [], [], set()
    for row in left:
        queue = choices[row[key]]
        if queue:
            index = queue.popleft()
            used.add(index)
            matches.append((row, right[index]))
        else:
            rest.append(row)
    return matches, rest, [row for i, row in enumerate(right) if i not in used]


def _renames(definitions, keys):
    candidates = defaultdict(list)
    for key in keys:
        scope, _, shape, _, _ = definitions[key]
        candidates[scope, key[0], shape].append(key)
    return candidates


def compare_trees(before, after):
    """None represents an absent file. Invalid parses must never look like deletions."""
    if before is None and after is None:
        raise ValueError("At least one tree required.")
    if any(tree and tree["status"] != "ok" for tree in (before, after)):
        raise ValueError("Invalid tree.")
    if before and after:
        if before["path"] != after["path"]:
            raise ValueError("Paths differ.")
        if before["fingerprint"] == after["fingerprint"]:
            return []
    path = (before or after)["path"]
    old, left = _inventory(before)
    new, right = _inventory(after)
    records = []

    def emit(scope, kind, a, b, action=None):
        if a and b and a["fingerprint"] == b["fingerprint"]:
            return
        if len(records) >= 5000:
            raise AnalysisLimit("Too many changes in one file.")
        change = action or ("modified" if a and b else "deleted" if a else "added")
        records.append({"scope": scope, "kind": kind, "change": change,
                        "before": a, "after": b, "identical": False})

    removed, added = old.keys() - new.keys(), new.keys() - old.keys()
    previous, current = _renames(old, removed), _renames(new, added)
    # A unique exact subtree match, excluding only the declaration name.
    # Its unchanged nested definitions and expressions move with it.
    moved_old, moved_new = set(), set()
    for shape in sorted(previous.keys() & current.keys()):
        if len(previous[shape]) == len(current[shape]) == 1:
            a, b = previous[shape][0], current[shape][0]
            emit(shape[0], a[0], old[a][1], new[b][1], "possible_rename")
            moved_old.add(a[1])
            moved_new.add(b[1])
    for table, keys, moved, deleting in ((old, removed, moved_old, True),
                                         (new, added, moved_new, False)):
        for key in sorted(keys, key=lambda k: k[1]):
            scope, entry, *_ = table[key]
            if scope in moved or key[1] in moved:
                moved.add(key[1])
                continue
            emit(scope, key[0], entry if deleting else None, None if deleting else entry)
    for key in sorted(old.keys() & new.keys()):
        scope, entry, _, facet, component = old[key]
        emit(scope, key[0], entry, new[key][1])
        emit(key[1], facet, component, new[key][4])

    for scope, kind in sorted(left.keys() | right.keys()):
        if scope in moved_old or scope in moved_new:
            continue
        _, a, b = _pair(left[scope, kind], right[scope, kind], "fingerprint")
        matched, a, b = _pair(a, b, "name")
        if kind in ("call", "import") and len(a) == len(b) == 1:
            matched.append((a.pop(), b.pop()))
        for x, y in matched:
            emit(scope, kind, x, y)
        for x in a:
            emit(scope, kind, x, None)
        for y in b:
            emit(scope, kind, None, y)

    # Retain file presence and order-only edits even for empty modules.
    if not records or not (before and after) or _reordered(before, after):
        emit(path + "::", "module", _side(before["nodes"][0], path) if before else None,
             _side(after["nodes"][0], path) if after else None)
    return sorted(records, key=lambda r: (((r["after"] or r["before"])["span"] or
                                         {"line": 0})["line"], r["kind"]))


def mark_identical(left, right):
    """Pair equal edits once within a common baseline path, ignoring line shifts."""
    def key(record):
        a, b = record["before"], record["after"]
        baseline_span = (a or {}).get("span") or {}
        return (record["kind"], record["scope"], record["change"],
                a and a["fingerprint"], b and b["fingerprint"],
                baseline_span.get("line"), baseline_span.get("column"),
                b and b.get("site") if not a else None)

    waiting = defaultdict(deque)
    for row in left:
        waiting[key(row)].append(row)
    count = 0
    for row in right:
        matches = waiting[key(row)]
        if matches:
            matches.popleft()["identical"] = row["identical"] = True
            count += 1
    return count
