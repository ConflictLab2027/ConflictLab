"""Browser acceptance against a private, short-lived local fixture server."""

import os
import socket
import subprocess
import threading
import time
from pathlib import Path


def run_browser(script, mode):
    import uvicorn
    from backend.main import app

    # The lab TestClient already owns the application lifespan and worker.
    server = uvicorn.Server(uvicorn.Config(app, lifespan="off", log_level="error"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = "http://127.0.0.1:" + str(sock.getsockname()[1])
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and time.monotonic() < deadline:
                time.sleep(0.05)
            assert server.started
            subprocess.run([os.getenv("CONFLICTLAB_NODE", "node"),
                            str(Path(__file__).with_name(script)), url, mode],
                           check=True, timeout=200)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive()
