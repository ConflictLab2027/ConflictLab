"""Image entry point only. Never collect or run project tests on the host."""
import json
import os
from pathlib import Path, PurePosixPath
import sys


class Results:
    def __init__(self):
        self.outcomes = {}

    def pytest_collection_finish(self, session):
        for test in session.items:
            if test.nodeid in self.outcomes or len(self.outcomes) >= 512:
                raise ValueError("Duplicate or excessive test IDs")
            self.outcomes[test.nodeid] = "missing"

    def pytest_runtest_logreport(self, report):
        key = report.nodeid
        if report.failed:
            self.outcomes[key] = "failed"
        elif report.skipped or hasattr(report, "wasxfail"):
            self.outcomes[key] = "skipped"
        elif report.when == "call" and report.passed:
            self.outcomes[key] = "passed"


def main():
    if os.getuid() != 65532 or Path.cwd() != Path("/work"):
        raise SystemExit("Expected the dedicated Linux validation container.")
    import pytest
    files = json.load(sys.stdin)
    for name, text in files.items():
        path = PurePosixPath(name)
        if (path.is_absolute() or ".." in path.parts or str(path) != name or "\\" in name
                or path.suffix.lower() not in {".py", ".pyi"}):
            raise ValueError("Unexpected snapshot path")
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(text.encode("utf-8"))
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    sys.path.insert(0, "/work")
    results = Results()
    code = pytest.main(["-q", "--tb=short", "--color=no", "-p", "no:cacheprovider", "/work"],
                       plugins=[results])
    print("\nCONFLICTLAB_RESULTS=" + json.dumps(results.outcomes), flush=True)
    return int(code)


if __name__ == "__main__":
    sys.exit(main())
