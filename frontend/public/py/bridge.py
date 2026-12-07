"""Runs the real Threadelle FastAPI backend inside the browser (Pyodide).

The website on GitHub Pages has no server. A Web Worker (worker.js) loads Python, unpacks the
backend code to /backend and runs this file. ``handle`` then serves each API request by calling
the FastAPI app directly (ASGI), so the chart engine and PDFs are exactly the same as on a PC.

Browser limits handled here:
* no threads: work that the server runs on a thread pool runs right away instead;
* files live in /data, which the worker keeps in the browser's IndexedDB.
"""

import os
import sys
import threading

os.environ.update(
    THREADELLE_ENV="browser",
    THREADELLE_LOG_LEVEL="WARNING",
    THREADELLE_STORAGE_DIR="/data/storage",
    THREADELLE_BACKUP_DIR="/data/backups",
    THREADELLE_AUTO_BACKUP="false",
    THREADELLE_BACKUP_DELAY="0",
    THREADELLE_BACKUP_KEEP="5",
    # The database is only used by the health check; saved charts are folders in /data/storage.
    THREADELLE_DATABASE_URL="sqlite:///:memory:",
    THREADELLE_CORS_ORIGINS="*",
)


def _run_now(self):  # threading.Thread.start without threads
    self.run()


threading.Thread.start = _run_now

import anyio.to_thread  # noqa: E402


async def _run_sync(func, *args, abandon_on_cancel=False, cancellable=None, limiter=None):
    return func(*args)


anyio.to_thread.run_sync = _run_sync

sys.path.insert(0, "/backend")

import app.models  # noqa: E402,F401
from app.main import app as asgi_app  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402

Base.metadata.create_all(engine)


async def handle(method, path, query, headers, body):
    """Calls the FastAPI app once. Returns (status, [[name, value], ...], body bytes)."""
    headers = [(str(k).lower().encode("latin-1"), str(v).encode("latin-1")) for k, v in headers]
    body = bytes(body)
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "root_path": "",
        "headers": headers,
        "server": ("browser", 80),
        "client": ("browser", 0),
        "state": {},
    }
    sent_body = False

    async def receive():
        nonlocal sent_body
        if not sent_body:
            sent_body = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    out = {"status": 500, "headers": [], "body": []}

    async def send(message):
        if message["type"] == "http.response.start":
            out["status"] = message["status"]
            out["headers"] = [[k.decode("latin-1"), v.decode("latin-1")] for k, v in message.get("headers", [])]
        elif message["type"] == "http.response.body":
            out["body"].append(message.get("body", b""))

    await asgi_app(scope, receive, send)
    return out["status"], out["headers"], b"".join(out["body"])
