"""Inspect bounded Python sources without importing the project or collecting tests."""
import ast
from collections import Counter
import json
import math
from pathlib import PurePosixPath

from backend.ast_engine.analysis import DEFINITIONS, FUNCTIONS, analyze_source, AnalysisLimit

VERSIONS = ("baseline", "agent_a", "agent_b", "candidate")
UNKNOWN = object()


class ValidationError(ValueError):
    pass


def is_test(path):
    file = PurePosixPath(path)
    return file.suffix == ".py" and (file.stem.startswith("test_") or file.stem.endswith("_test"))


def protected(path):
    return is_test(path) or PurePosixPath(path).name == "conftest.py"


def discover(path, tree):
    if not is_test(path):
        return []
    names = []
    for node in tree.body:
        if isinstance(node, FUNCTIONS) and node.name.startswith("test"):
            names.append(node.name)
        if isinstance(node, ast.ClassDef) and (node.name.startswith("Test") or any(
                isinstance(base, ast.Name) and base.id == "TestCase"
                or isinstance(base, ast.Attribute) and base.attr == "TestCase" for base in node.bases)):
            names.extend(node.name + "::" + child.name for child in node.body
                         if isinstance(child, FUNCTIONS) and child.name.startswith("test"))
    return [path + "::" + name for name in names]


def _declarations(body, prefix=""):
    for node in body:
        if not isinstance(node, DEFINITIONS):
            continue
        name = prefix + node.name
        auxiliary = any((isinstance(d, ast.Name) and d.id == "overload")
                        or (isinstance(d, ast.Attribute) and d.attr in {"overload", "setter", "deleter"})
                        for d in node.decorator_list)
        if not auxiliary:
            yield name, type(node).__name__
        if isinstance(node, ast.ClassDef):
            yield from _declarations(node.body, name + ".")


def _literal(node):
    if isinstance(node, ast.Constant) and type(node.value) in (str, bool, int, float, type(None)):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _literal(node.operand)
        if type(value) in (int, float):
            return -value if isinstance(node.op, ast.USub) else value
    return UNKNOWN


def _bindings(tree):
    values = {}
    for node in tree.body:
        if isinstance(node, (ast.AnnAssign, ast.Assign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and node.value is not None:
                    values[target.id] = _literal(node.value)
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            values[node.target.id] = UNKNOWN
    return values


def inspect_file(path, text):
    try:
        analysis = analyze_source(text, path)
        if analysis["status"] != "ok":
            return {"error": "Invalid Python at line " + str(analysis["error"]["line"] or "?")}
        tree = ast.parse(text, filename=path)
    except (AnalysisLimit, RecursionError, OverflowError, SyntaxError):
        return {"error": "Python analysis limit or parse error"}
    definitions = list(_declarations(tree.body))
    counts = Counter(name for name, _ in definitions)
    return {"declarations": dict(definitions), "values": _bindings(tree),
            "duplicates": sorted(name for name in counts if counts[name] > 1),
            "tests": discover(path, tree)}


def parse_criteria(text, paths):
    """Accept file.py::symbol or file.py::name == JSON scalar. No Python expressions."""
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        target, comparator, raw = line.strip().partition("==")
        path, sep, name = target.strip().partition("::")
        if (not sep or path not in paths or not all(p.isidentifier() for p in name.split("."))
                or (comparator and "." in name) or len(line) > 256 or len(rows) >= 12):
            raise ValidationError("Use up to 12 known paths with file.py::name or file.py::name == 27.")
        value = UNKNOWN
        if comparator:
            try:
                value = json.loads(raw)
                if (type(value) not in (int, float, bool, str, type(None))
                        or (type(value) is float and not math.isfinite(value))):
                    raise ValueError
                if type(value) is str:
                    value.encode()
            except (ValueError, RecursionError) as exc:
                raise ValidationError("Expected one JSON scalar after ==.") from exc
        rows.append((line.strip(), path, name, value))
    return rows


def _check(module, name, expected):
    if module is None:
        return "missing"
    if "error" in module:
        return "unknown"
    if expected is UNKNOWN:
        return "match" if name in module["declarations"] or name in module["values"] else "missing"
    if name not in module["values"]:
        return "missing"
    actual = module["values"][name]
    if actual is UNKNOWN:
        return "unknown"
    return "match" if type(actual) is type(expected) and actual == expected else "mismatch"


def compare(sources, criteria):
    paths = set().union(*(sources[k] for k in VERSIONS))
    rows = parse_criteria(criteria, paths)
    cache, versions, summaries = {}, {}, {}
    for key in VERSIONS:
        files = versions[key] = {}
        tests, issues = [], []
        for path, text in sorted(sources[key].items()):
            if (path, text) not in cache:
                cache[path, text] = inspect_file(path, text)
            item = files[path] = cache[path, text]
            if "error" in item:
                issues.append(f"{path} · {item['error']}")
                continue
            tests.extend(item["tests"])
            issues.extend(f"{path}::{name} · duplicate definition" for name in item["duplicates"])
            if key == "baseline":
                continue
            base = versions["baseline"].get(path, {})
            for name, kind in base.get("declarations", {}).items():
                current = item["declarations"].get(name)
                if current != kind:
                    reason = "missing definition" if current is None else "definition kind changed"
                    issues.append(f"{path}::{name} · {reason}")
            for name in base.get("values", {}).keys() - item["values"].keys():
                issues.append(f"{path}::{name} · missing module assignment")
        if key != "baseline":
            for path in sorted(set(versions["baseline"]) - set(files)):
                issues.append(f"{path} · baseline module removed")
            for path in sorted(paths):
                if protected(path) and sources["baseline"].get(path) != sources[key].get(path):
                    issues.append(f"{path} · test suite changed")
        summaries[key] = {"files": len(files), "tests": tests[:100], "test_count": len(tests),
                          "issues": sorted(issues)[:50], "issue_count": len(issues),
                          "syntax_errors": sum("error" in v for v in files.values())}
    checks = []
    for label, path, name, value in rows:
        states = {key: _check(versions[key].get(path), name, value) for key in VERSIONS}
        checks.append({"criterion": label, "states": states,
                       "regression": states["baseline"] == "match" and states["candidate"] != "match"})
    return summaries, checks
