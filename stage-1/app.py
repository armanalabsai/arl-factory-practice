"""Stage-1 shared counter: one in-memory integer guarded by a lock.

Endpoints:
  GET  /health             -> 200 {"status":"ok"}
  GET  /counter            -> 200 {"value": N}
  POST /counter/increment  -> 200 {"value": N+1}   (request body is ignored)
  POST /_test/reset        -> 204, empty body       (body: {"value": <int>})
"""
from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

COUNTER = {"value": 0}
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    """Routes each request to a handler method."""
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send_json(self, status: int, payload) -> None:
        """Send `payload` as JSON, or an empty body when it is None."""
        body = b"" if payload is None else json.dumps(payload).encode()
        self.send_response(status)
        if body:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def fail(self, status: int, code: str) -> None:
        """Every 4xx and 5xx carries this shape."""
        self.send_json(status, {"error": {"code": code, "message": code}})

    def body(self) -> dict:
        """The JSON object in the request body; {} if empty, None if not an object."""
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else None
        except ValueError:
            return None          # caller turns this into 400 malformed_request

    def do_GET(self):  # pylint: disable=invalid-name
        """Route a GET request."""
        self.route("GET")

    def do_POST(self):  # pylint: disable=invalid-name
        """Route a POST request."""
        self.route("POST")

    def route(self, method: str) -> None:
        """Dispatch on method and path; anything unrouted answers 404."""
        path = urlparse(self.path).path.rstrip("/") or "/"

        if method == "GET" and path == "/health":
            return self.send_json(200, {"status": "ok"})

        if method == "GET" and path == "/counter":
            with LOCK:
                value = COUNTER["value"]
            return self.send_json(200, {"value": value})

        if method == "POST" and path == "/counter/increment":
            self.body()                      # drain the body; its content is ignored
            with LOCK:
                COUNTER["value"] += 1
                value = COUNTER["value"]
            return self.send_json(200, {"value": value})

        if method == "POST" and path == "/_test/reset":
            fixture = self.body()
            value = fixture.get("value") if fixture is not None else None
            if isinstance(value, bool) or not isinstance(value, int):
                return self.fail(400, "malformed_request")
            with LOCK:                       # synchronous: the next read sees `value`
                COUNTER["value"] = value
            return self.send_json(204, None)

        return self.fail(404, "not_found")


class Server(ThreadingHTTPServer):
    """A threaded server with a listen backlog deep enough for the harness."""
    request_queue_size = 256
    daemon_threads = True


def main() -> None:
    """Serve on PORT (default 8080) until killed."""
    port = int(os.environ.get("PORT", "8080"))
    print(f"counter listening on 0.0.0.0:{port}", flush=True)
    Server(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
