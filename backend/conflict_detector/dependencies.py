"""Static edges in the changed Python files captured by M07. Never import targets."""

from pathlib import PurePosixPath

from backend.ast_engine.analysis import AnalysisLimit, analyze_source


def module(path):
    parts = PurePosixPath(path).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def qualified(symbol):
    path, _, name = symbol.partition("::")
    return ".".join(filter(None, (module(path), name)))


def bindings(path, detail):
    """Yield local name and statically known target, including relative imports."""
    prefix = detail["module"] or ""
    if detail["level"]:
        package = list(PurePosixPath(path).parts[:-1])
        up = detail["level"] - 1
        if up > len(package):
            return
        prefix = ".".join(filter(None, (*package[:len(package) - up], prefix)))
    for item in detail["imports"]:
        name, alias = item["name"], item["alias"]
        if name == "*":
            continue
        if detail["level"] or detail["module"]:
            yield alias or name, ".".join(filter(None, (prefix, name)))
        else:
            root = name.split(".")[0]
            yield alias or root, name if alias else root


def _resolve(scope, label, names, classes):
    parts = label.split(".")
    if not all(p.isidentifier() for p in parts):
        return None
    path, chain = scope.split("::", 1)
    local = chain.split(".") if chain else []
    if parts[0] in ("self", "cls") and len(local) >= 2:
        owner = path + "::" + ".".join(local[:-1])
        if owner in classes:
            return ".".join([qualified(owner), *parts[1:]])
    for end in range(len(local), -1, -1):
        current = path + "::" + ".".join(local[:end])
        if current in classes and current != scope:
            continue
        key = current, parts[0]
        if key in names:
            target = names[key]
            return ".".join([target, *parts[1:]]) if target else None
    return ".".join(filter(None, (module(path), label)))


def inspect_version(path, source, records):
    """Return class headers, local import bindings and changed reference sites."""
    headers, imports, edges, calls, targets_by_site = {}, {}, [], set(), {}
    if source is None:
        return headers, imports, edges, calls, targets_by_site
    report = analyze_source(source, path)
    if report["status"] != "ok":
        raise AnalysisLimit("Cannot inspect invalid source.")
    nodes = report["nodes"]
    names, classes = {}, set()
    for node in nodes:
        scope, kind, detail = node["scope"], node["kind"], node["detail"]
        if "symbol" in node:
            names[scope, detail["name"]] = qualified(node["symbol"])
            if kind == "ClassDef":
                classes.add(node["symbol"])
                headers[node["symbol"]] = detail
        elif kind == "Expr" and node["parent"] == 0:
            value = nodes[node["fields"]["value"]["node"]]
            if value["kind"] == "Call":
                calls.add((value["span"]["line"], value["span"]["column"]))
        elif kind in ("Import", "ImportFrom"):
            for name, target in bindings(path, detail):
                names[scope, name] = target
                imports[scope, name] = (target, (node["span"]["line"], node["span"]["column"]))
        elif kind == "arg":
            owner = nodes[nodes[node["parent"]]["parent"]]
            if "symbol" in owner:
                names[owner["symbol"], node["fields"]["arg"]] = None
        elif "targets" in detail:
            span = node["span"]
            targets_by_site[span["line"], span["column"]] = detail["targets"]
            for name in detail["targets"]:
                if name.isidentifier():
                    names[scope, name] = ".".join(filter(None, (qualified(scope), name)))
    if not records:
        return headers, imports, edges, calls, targets_by_site

    # Link only references touched by this agent, including retained calls
    # within a changed caller. A reference in an untouched sibling is irrelevant.
    owners, sites = {}, {}
    for row in records:
        side = row["after"]
        if not side or row["identical"]:
            continue
        if row["kind"] in ("method", "function"):
            owners[side["name"]] = row
        elif row["kind"] in ("call", "variable", "statement", "import"):
            span = side["span"]
            sites[span["line"], span["column"]] = row
    edge_bytes = 0
    for node in nodes:
        kind = node["kind"]
        if kind not in ("Name", "Call", "ImportFrom"):
            continue
        if kind == "Name":
            if nodes[node["fields"]["ctx"]["node"]]["kind"] != "Load":
                continue
            parent = nodes[node["parent"]]
            if parent["kind"] == "Attribute" or (parent["kind"] == "Call" and node["field"] == "func"):
                continue
        scope, span = node["scope"], node["span"]
        cursor, row = node, None
        while cursor and "symbol" not in cursor:
            loc = cursor["span"]
            if loc:
                row = sites.get((loc["line"], loc["column"]))
                if row:
                    break
            cursor = nodes[cursor["parent"]] if cursor["parent"] is not None else None
        row = row or owners.get(scope)
        if not row:
            continue
        if kind == "ImportFrom":
            targets = [target for _, target in bindings(path, node["detail"])]
        else:
            label = node["detail"]["callee"] if kind == "Call" else node["fields"]["id"]
            targets = [_resolve(scope, label, names, classes)]
        for target in targets:
            if target and target != qualified(scope):
                edges.append((scope, target, kind, span["line"], row))
                edge_bytes += len(scope.encode()) + len(target.encode())
                if len(edges) > 5000 or edge_bytes > 6 * 1024 * 1024:
                    raise AnalysisLimit("Dependency limit exceeded.")
    return headers, imports, edges, calls, targets_by_site
