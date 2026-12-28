#!/usr/bin/env python3
"""Demo Swarm workload with controllable memory spike for PilotBox demos."""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("PORT", "8000"))
BASE_MB = int(os.environ.get("BASE_MB", "100"))
SPIKE_TARGET_MB = int(os.environ.get("SPIKE_TARGET_MB", "950"))
SPIKE_STEP_MB = int(os.environ.get("SPIKE_STEP_MB", "120"))

_blocks = []
_lock = threading.Lock()
_spiking = False


def alloc_mb(mb: int):
    # Touch pages so Linux actually faults them into RSS / working_set
    chunk = bytearray(mb * 1024 * 1024)
    for i in range(0, len(chunk), 4096):
        chunk[i] = 1
    _blocks.append(chunk)


def current_mb() -> int:
    with _lock:
        return sum(len(b) for b in _blocks) // (1024 * 1024)


def spike_worker():
    global _spiking
    while _spiking and current_mb() < SPIKE_TARGET_MB:
        with _lock:
            step = min(SPIKE_STEP_MB, max(0, SPIKE_TARGET_MB - sum(len(b) for b in _blocks) // (1024 * 1024)))
            if step > 0:
                alloc_mb(step)
        time.sleep(1.5)


class DemoHandler(BaseHTTPRequestHandler):
    def _json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global _spiking
        if self.path == "/health":
            self._json(200, {"status": "ok", "allocated_mb": current_mb(), "spiking": _spiking})
            return
        if self.path == "/spike":
            if not _spiking:
                _spiking = True
                threading.Thread(target=spike_worker, daemon=True).start()
            self._json(200, {"status": "spiking", "allocated_mb": current_mb(), "target_mb": SPIKE_TARGET_MB})
            return
        if self.path == "/reset":
            _spiking = False
            with _lock:
                _blocks.clear()
                alloc_mb(BASE_MB)
            self._json(200, {"status": "reset", "allocated_mb": current_mb()})
            return
        self._json(200, {"service": os.environ.get("SERVICE_NAME", "demo-worker"), "allocated_mb": current_mb()})

    def do_POST(self):
        self.do_GET()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    alloc_mb(BASE_MB)
    server = HTTPServer(("0.0.0.0", PORT), DemoHandler)
    print(f"demo workload listening on :{PORT} (base={BASE_MB}MB)", flush=True)
    server.serve_forever()
