"""Local Windows launcher, preflight and private demonstration mode."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile
from threading import Thread
import time
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def preflight():
    if sys.version_info[:2] != (3, 12) or not shutil.which("git"):
        raise RuntimeError("Use conflictlab Python 3.12 and Git on PATH.")
    manifest = ROOT/"package-manifest.json"
    if manifest.exists():
        for name, expected in json.loads(manifest.read_bytes()).items():
            file = ROOT/name
            if (file.resolve()!=file or not file.is_relative_to(ROOT) or not file.is_file()
                    or sha256(file.read_bytes()).hexdigest()!=expected):
                raise RuntimeError("Missing or altered package file. Extract a fresh copy.")
    for row in (ROOT/"requirements.txt").read_text(encoding="utf-8-sig").splitlines():
        if "==" in row:
            package, expected = row.strip().split("==")
            if version(package)!=expected:
                raise RuntimeError(f"Expected {package} {expected}. Check the environment.")
    from backend.benchmark.pilot import pilot
    pilot()
    for name in ("backend/main.py","frontend/index.html","frontend/assets/monaco/package/min/vs/loader.js"):
        if not (ROOT/name).is_file():
            raise RuntimeError(f"Missing {name}")
    print("Verified Python, Git, pinned dependencies, frontend and pilot evidence.")


def use_storage(root):
    from backend.config import settings
    from backend.storage_lock import checked
    checked(root)
    settings.database_path = root/"data/conflictlab.db"
    settings.data_dir = root/"data"
    settings.workspaces_dir = root/"workspaces"
    settings.logs_dir = root/"logs"
    settings.log_file = root/"logs/conflictlab.log"
    for path in (settings.database_path,settings.workspaces_dir,settings.log_file):
        checked(path)


def demo_only(app):
    from fastapi.responses import JSONResponse, RedirectResponse

    @app.middleware("http")
    async def read_only(request, call_next):
        path = request.url.path
        if path=="/" and request.query_params.get("demo")!="1":
            return RedirectResponse("/?demo=1#reports")
        allowed = path in {"/","/health"} or path.startswith((
            "/scripts/", "/assets/", "/styles/", "/api/reports/demo/", "/api/analytics/"))
        if request.method!="GET" or not allowed:
            return JSONResponse({"detail":"Unavailable in offline demonstration mode."}, status_code=403)
        return await call_next(request)


def serve(args):
    import uvicorn
    from backend.config import settings
    with ExitStack() as stack:
        if args.demo or args.smoke:
            if args.storage:
                raise ValueError("Demo and smoke modes use temporary storage only.")
            use_storage(Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="cl_demo_"))).resolve())
            # Ephemeral sessions log to stderr only. Uvicorn reconfigures handlers at startup.
            import logging
            logging.getLogger("conflictlab").addHandler(logging.StreamHandler())
        elif args.storage:
            use_storage(args.storage)
            if not settings.database_path.is_file() or not settings.workspaces_dir.is_dir():
                raise ValueError("Expected a restored storage directory.")
        settings.debug = False
        from backend.main import app
        if args.demo:
            demo_only(app)
        port = 0 if args.smoke else args.port or (8015 if args.demo else settings.port)
        sock = stack.enter_context(socket.socket())
        sock.bind(("127.0.0.1",port))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
        page = base + ("/?demo=1#reports" if args.demo else "/")
        server = uvicorn.Server(uvicorn.Config(app,log_level="warning",lifespan="on"))
        def ready():
            for _ in range(300):
                if server.started:
                    print(page,flush=True)
                    if not args.no_browser:
                        webbrowser.open(page)
                    break
                time.sleep(.1)
        if not args.smoke:
            Thread(target=ready,daemon=True).start()
            server.run(sockets=[sock])
            if not server.started:
                raise RuntimeError("Backend failed to start.")
            return
        import httpx
        thread = Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started or not thread.is_alive():
                    break
                time.sleep(.05)
            if not server.started:
                raise RuntimeError("Backend startup failed.")
            with httpx.Client(base_url=base,timeout=10,trust_env=False) as client:
                for path in ("/health","/?demo=1","/scripts/reports.js","/api/analytics/pilot",
                             "/api/reports/demo/dependency","/api/analytics/download"):
                    client.get(path).raise_for_status()
                if args.demo and (client.get("/api/projects").status_code!=403 or
                                  client.post("/api/projects",json={"name":"blocked"}).status_code!=403):
                    raise RuntimeError("Demo isolation failed.")
            print("Private loopback smoke test passed.")
        finally:
            server.should_exit=True
            thread.join(15)
            if thread.is_alive():
                raise RuntimeError("Server did not stop.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--demo",action="store_true")
    parser.add_argument("--smoke",action="store_true")
    parser.add_argument("--no-browser",action="store_true")
    parser.add_argument("--port",type=int)
    parser.add_argument("--storage",type=Path)
    args=parser.parse_args()
    preflight()
    if not args.check:
        serve(args)
