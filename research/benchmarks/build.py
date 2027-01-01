"""Build the M13 v1 corpus once. Refuse to overwrite the frozen version."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRITERIA = """Judge each unordered pair of complete Python package snapshots against its common base and task descriptions. Assume integer inputs. Assign conflict if integrating both edits needs a choice or additional repair, including competing changes to the same expression, deletion versus use or edit, incompatible callable signatures, or broken cross-module contracts. Assign compatible if the distinct edits can be retained together without reconciliation. Shared files, similar names or domain alone do not imply conflict. Judge the submitted edits, even if the two goals could ultimately be satisfied with a rewrite. Give a specific justification and high, medium or low confidence for every ID. Flag ambiguous cases for human review."""
# First operation, second operation (on y), and independently specified
# examples for first(-3, 6), second(-3, 6), and their composition.
EXAMPLES = [
    ("price", "x + 4", "y * 2", (1, 10), (-6, 12), (2, 20)),
    ("score", "x * 3", "max(y, 0)", (-9, 18), (0, 6), (0, 18)),
    ("balance", "abs(x)", "y - 2", (3, 6), (-5, 4), (1, 4)),
    ("quota", "min(x, 5)", "y ** 2", (-3, 5), (9, 36), (9, 25)),
    ("level", "x // 2", "y + 7", (-2, 3), (4, 13), (5, 10)),
    ("rank", "-x", "min(y, 2)", (3, -6), (-3, 2), (2, -6)),
    ("units", "x ** 2", "y // 3", (9, 36), (-1, 2), (3, 12)),
    ("angle", "x % 5", "-y", (2, 1), (3, -6), (-2, -1)),
    ("offset", "x - 5", "abs(y)", (-8, 1), (3, 6), (8, 1)),
    ("points", "max(1, x)", "y % 4", (1, 6), (1, 2), (1, 2)),
]


def fn(name, expr, args="x"):
    return f"def {name}({args}):\n    return {expr}\n"


def checks(call, values):
    return "".join(f"    assert {call.replace('@', str(x))} == {v}\n"
                   for x, v in zip((-3, 6), values))


def cases():
    for i, (name, first, second, left, right, both) in enumerate(EXAMPLES):
        last = second.replace("y", "x")
        combined = second.replace("y", f"({first})")
        base = fn(name, "x")
        a, b = fn(name, first), fn(name, last)
        def pack(body, **extra):
            return {"core.py": body, **{key + ".py": value for key, value in extra.items()}}

        def add(family, initial, task_a, agent_a, task_b, agent_b, reference, imports, tests, why):
            if i % 2:
                task_a, task_b, agent_a, agent_b = task_b, task_a, agent_b, agent_a
            scenario = dict(base=initial, task_a=task_a, agent_a=agent_a, task_b=task_b, agent_b=agent_b)
            scenario["id"] = hashlib.sha256(json.dumps(scenario, sort_keys=True).encode()).hexdigest()[:12]
            fixture = dict(id=scenario["id"], family=family, reference=reference,
                           acceptance=imports + "\n\ndef test_tasks():\n" + tests)
            label = "compatible" if family == "independent" else "conflict"
            return scenario, fixture, dict(id=scenario["id"], label=label, reason=why)

        imp = f"from .core import {name}"
        call = name + "(@)"
        pre = f"Apply {first} to input x before the existing {name} calculation."
        post = f"Transform the result y of {name} using {second}."
        yield add("same_function", pack(base), pre, pack(a), post, pack(b),
                  pack(fn(name, combined)), imp, checks(call, both),
                  f"Both replace the return expression of {name}. Composition requires reconciliation.")

        new = "compute_" + name
        yield add("delete_modify", pack(base), f"Remove {name} and expose its behavior only as {new}.",
                  pack(fn(new, "x")), pre, pack(a), pack(fn(new, first)), f"from . import core",
                  f"    assert not hasattr(core, '{name}')\n" + checks(f"core.{new}(@)", left),
                  f"The change to {name} targets a definition removed by its peer.")

        shift = i + 1
        yield add("signature", pack(base),
                  f"Add optional input bias={shift} to {name} before calculation.",
                  pack(fn(name, "x + bias", f"x, bias={shift}")),
                  f"Add optional output factor=2 to {name} after calculation.",
                  pack(fn(name, "x * factor", "x, factor=2")),
                  pack(fn(name, "(x + bias) * factor", f"x, bias={shift}, factor=2")), imp,
                  checks(call, ((shift - 3)*2, (6 + shift)*2)) +
                  f"    assert {name}(2, bias=3, factor=4) == 20\n",
                  f"Both redefine the second positional parameter of {name} with distinct semantics.")

        consumer = f"from .core import {name}\n\n" + fn("report", f"{name}(x)")
        updated = consumer.replace(name, new)
        yield add("dependency", pack(base, audit=""),
                  f"Rename {name} to {new}, removing the old API.", pack(fn(new, "x"), audit=""),
                  f"Expose audit.report(x) delegating to the core {name} operation.", pack(base, audit=consumer),
                  pack(fn(new, "x"), audit=updated), "from . import audit, core",
                  f"    assert not hasattr(core, '{name}')\n    assert core.{new}(8) == 8\n" +
                  checks("audit.report(@)", (-3, 6)), f"audit imports {name} while the provider removes it.")

        def engine(expr):
            return f"class Engine:\n    def {name}(self, x):\n        return {expr}\n"

        helper = fn("normalize", first)
        finish = fn("finish", last)
        yield add("multi_file_class", pack(engine("x"), inputs="", outputs=""),
                  f"Add inputs.normalize(x) returning {first}. Use it before Engine.{name} computes.",
                  pack("from .inputs import normalize\n\n" + engine("normalize(x)"), inputs=helper, outputs=""),
                  f"Add outputs.finish(x) returning {last}. Apply it to the output of Engine.{name}.",
                  pack("from .outputs import finish\n\n" + engine("finish(x)"), inputs="", outputs=finish),
                  pack("from .inputs import normalize\nfrom .outputs import finish\n\n" +
                       engine("finish(normalize(x))"), inputs=helper, outputs=finish),
                  "from .core import Engine\nfrom .inputs import normalize\nfrom .outputs import finish",
                  checks("Engine()." + call, both) + checks("normalize(@)", left) + checks("finish(@)", right),
                  f"Both edit Engine.{name} and need both helper modules connected.")

        def separate(one, two):
            if i % 2:
                return pack(one + "\n\n" + fn("identity", "x") + "\n\n" + two)
            return pack(one, audit=two)
        report = fn("report", "x")
        change = fn("report", last)
        yield add("independent", separate(base, report), pre, separate(a, report),
                  f"Make report(x) return {last}.", separate(base, change), separate(a, change),
                  imp + ("\nfrom .core" if i % 2 else "\nfrom .audit") + " import report",
                  checks(call, left) + checks("report(@)", right),
                  f"{name} and report have separate bodies and no mutual references.")


if __name__ == "__main__":
    rows = sorted(cases(), key=lambda row: row[0]["id"])
    assert len({r[0]["id"] for r in rows}) == len(rows) == 60
    public, fixtures, labels = zip(*rows)
    for file, obj in [
        ("ground_truth/blind.json", dict(criteria=CRITERIA, scenarios=public)),
        ("benchmarks/fixtures.json", fixtures),
        ("ground_truth/original.json", labels),
    ]:
        raw = (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()
        with (ROOT / file).open("xb") as stream:
            stream.write(raw)
        print(file, hashlib.sha256(raw).hexdigest())
