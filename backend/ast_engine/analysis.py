"""Bounded Python 3.12 structural analysis. Never import or execute inspected code."""

import ast
import hashlib
import json
import sys
import warnings
from collections import Counter


MAX_BYTES = 256 * 1024
MAX_NODES = 20000
MAX_DEPTH = 100
SCHEMA = "conflictlab.ast.v1"
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DEFINITIONS = (*FUNCTIONS, ast.ClassDef)
ASSIGNMENTS = (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr, ast.TypeAlias)


class AnalysisLimit(ValueError):
    """The source or representation exceeded a structural analysis bound."""


def _text(node):
    return ast.unparse(node) if node is not None else None


def _span(node):
    if not hasattr(node, "lineno"):
        return None
    return {"line": node.lineno, "column": node.col_offset,
            "end_line": node.end_lineno, "end_column": node.end_col_offset}


def _value(value):
    # Literal repr preserves bytes, complex numbers, Ellipsis and type distinctions.
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            # Keep escaped surrogates distinct from a literal backslash sequence.
            return {"type": "str", "repr": repr(value)}
        return value
    if value is None or isinstance(value, bool):
        return value
    return {"type": type(value).__name__, "repr": repr(value)}


def _targets(node):
    if isinstance(node, (ast.Tuple, ast.List)):
        for child in node.elts:
            yield from _targets(child)
    elif isinstance(node, ast.Starred):
        yield from _targets(node.value)
    else:
        yield _text(node)


def _describe(node):
    if isinstance(node, DEFINITIONS):
        params = [_text(p) for p in node.type_params]
        info = {"name": node.name, "decorators": [_text(d) for d in node.decorator_list],
                "type_parameters": params}
        if isinstance(node, ast.ClassDef):
            info.update(bases=[_text(b) for b in node.bases],
                        keywords=[_text(k) for k in node.keywords])
        else:
            async_prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            generics = "[" + ", ".join(params) + "]" if params else ""
            signature = f"{async_prefix}def {node.name}{generics}({_text(node.args)})"
            if node.returns:
                signature += " -> " + _text(node.returns)
            info.update(signature=signature, annotation=_text(node.returns))
        return info
    if isinstance(node, ASSIGNMENTS):
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.TypeAlias):
            targets = [node.name]
        else:
            targets = [node.target]
        return {"targets": [name for t in targets for name in _targets(t)],
                "annotation": _text(getattr(node, "annotation", None)),
                "value": _text(node.value)}
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return {"module": getattr(node, "module", None), "level": getattr(node, "level", 0),
                "imports": [{"name": a.name, "alias": a.asname} for a in node.names]}
    if isinstance(node, ast.Return):
        return {"value": _text(node.value)}
    if isinstance(node, ast.Call):
        return {"callee": _text(node.func)}
    return {}


def _check_size(tree):
    stack = [(tree, 0)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if depth > MAX_DEPTH or count > MAX_NODES:
            raise AnalysisLimit("Python tree exceeds node or depth limit.")
        if (isinstance(node, ast.Constant) and isinstance(node.value, int)
                and node.value.bit_length() > 14000):
            raise AnalysisLimit("Integer exceeds representation limit.")
        stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))


def _structure(tree, path):
    nodes, symbols = [], []
    occurrences = Counter()
    detail_size = 0
    module = path + "::"

    def visit(node, parent, field, position, scope, enclosing):
        nonlocal detail_size
        node_id = len(nodes)
        kind = type(node).__name__
        detail = _describe(node)
        detail_size += len(json.dumps(detail)) + len(scope.encode("utf-8"))
        if detail_size > 2_000_000:
            raise AnalysisLimit("Analysis exceeds detail limit.")
        record = {"id": node_id, "kind": kind, "parent": parent, "field": field,
                  "position": position, "scope": scope, "span": _span(node),
                  "detail": detail, "fields": {}}
        nodes.append(record)
        child_scope = scope
        if isinstance(node, DEFINITIONS):
            category = ("class" if isinstance(node, ast.ClassDef) else
                        "method" if isinstance(enclosing, ast.ClassDef) else "function")
            if isinstance(node, ast.AsyncFunctionDef):
                category = "async_" + category
            prefix = scope if scope == module else scope + "."
            qualified = prefix + node.name
            occurrences[qualified] += 1
            if occurrences[qualified] > 1:
                qualified += "#" + str(occurrences[qualified])
            child_scope = qualified
            record["symbol"] = qualified
            symbols.append({"id": qualified, "node": node_id, "name": node.name,
                            "kind": category, "module_level": scope == module,
                            "span": record["span"]})

        def encode(value, key, index):
            if isinstance(value, ast.AST):
                # Decorators, default expressions and bases belong to the outer scope.
                body = isinstance(node, DEFINITIONS) and key == "body"
                child = visit(value, node_id, key, index, child_scope if body else scope,
                              node if body else enclosing)
                return {"node": child["id"]}, {"hash": child["fingerprint"]}
            scalar = _value(value)
            return scalar, scalar

        canonical = {}
        for key, value in ast.iter_fields(node):
            if isinstance(value, list):
                entries = [encode(item, key, n) for n, item in enumerate(value)]
                record["fields"][key] = [v for v, _ in entries]
                canonical[key] = [h for _, h in entries]
            else:
                record["fields"][key], canonical[key] = encode(value, key, None)
        data = json.dumps([kind, canonical], separators=(",", ":"), sort_keys=True)
        record["fingerprint"] = hashlib.sha256(data.encode()).hexdigest()
        return record

    root = visit(tree, None, None, None, module, None)
    for symbol in symbols:
        symbol["fingerprint"] = nodes[symbol["node"]]["fingerprint"]
    return {"nodes": nodes, "symbols": symbols, "fingerprint": root["fingerprint"]}


def analyze_source(source: str, path: str) -> dict:
    """Return plain JSON data. Lines are one-based, AST columns UTF-8 byte offsets."""
    raw = source.encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise AnalysisLimit("Python source exceeds 256 KiB.")
    result = {"schema": SCHEMA, "python": ".".join(map(str, sys.version_info[:2])),
              "path": path, "source_sha256": hashlib.sha256(raw).hexdigest(),
              "source": source, "nodes": [], "symbols": [], "fingerprint": None,
              "error": None, "status": "ok"}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(source, filename=path, mode="exec")
            _check_size(tree)
            # Catch context errors (e.g. a top-level return) without executing code.
            compile(tree, path, "exec", dont_inherit=True)
        result.update(_structure(tree, path))
    except SyntaxError as exc:
        result.update(status="invalid", error={"message": exc.msg, "line": exc.lineno,
                                              "offset": exc.offset})
    except (RecursionError, OverflowError) as exc:
        raise AnalysisLimit("Python parser complexity limit reached.") from exc
    except AnalysisLimit:
        raise
    except ValueError as exc:
        raise AnalysisLimit("Unsupported Python representation.") from exc
    return result
