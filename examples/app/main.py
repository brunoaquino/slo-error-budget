"""Lab emitter for http_requests_total / http_request_duration_seconds.

It does not invent a time series. Counters move when something hits /work.
Default FAIL_RATE is 0 — no synthetic errors unless you opt in.

    FAIL_RATE=0.05  # ~5% 5xx, enough to trip the 14.4× page if load is steady
"""

from __future__ import annotations

import os
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

SERVICE = os.environ.get("SERVICE_NAME", "checkout")
FAIL_RATE = float(os.environ.get("FAIL_RATE", "0"))
PORT = int(os.environ.get("PORT", "8080"))

REQUESTS = Counter(
    "http_requests_total",
    "HTTP requests leaving the service",
    ["service", "code", "method"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Request duration",
    ["service", "method"],
    buckets=(0.05, 0.1, 0.3, 0.5, 1.0, 2.5, 5.0),
)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path.split("?", 1)[0] == "/metrics":
            body = generate_latest()
            self._write(200, CONTENT_TYPE_LATEST, body)
            return
        if self.path.split("?", 1)[0] == "/health":
            self._write(200, "text/plain; charset=utf-8", b"ok\n")
            return
        self._work()

    def do_POST(self) -> None:
        self._work()

    def _work(self) -> None:
        started = time.perf_counter()
        failed = random.random() < FAIL_RATE
        code = "500" if failed else "200"
        # Cheap work so /work is a real request, not a sleep theatre.
        _ = sum(range(250))
        elapsed = time.perf_counter() - started
        REQUESTS.labels(SERVICE, code, "GET").inc()
        LATENCY.labels(SERVICE, "GET").observe(elapsed)
        body = b"error\n" if failed else b"ok\n"
        self._write(int(code), "text/plain; charset=utf-8", body)

    def _write(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(
        f"checkout lab on :{PORT}  FAIL_RATE={FAIL_RATE}  "
        f"metrics=/metrics  work=/work",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
