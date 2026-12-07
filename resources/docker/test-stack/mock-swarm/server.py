#!/usr/bin/env python3
"""Lightweight mock server for PilotBox local Docker Compose testing.

Simulates:
  - Prometheus /metrics exporter (node_memory_* and container_memory_working_set_bytes)
  - Portainer Docker Swarm service lookup & force-update endpoints
  - Slack incoming webhook receiver
  - /_mock/history endpoint to inspect recorded Portainer & Slack calls
"""

import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

PORT = int(os.environ.get("MOCK_PORT", "9100"))
PORTAINER_TOKEN = os.environ.get("PORTAINER_TOKEN", "local-portainer-token")

# Services on swarm1:
# 1. redis (4.5 GB) - excluded via PILOTBOX_EXCLUDE_TO_REBALANCE
# 2. svc_broken_first (3.8 GB) - not found in Portainer to exercise fallback
# 3. svc_api_worker (2.5 GB) - eligible & succeeds
# 4. svc_cache (1.2 GB) - eligible & succeeds
SERVICES = {
    "redis": {"id": "id-redis-001", "bytes": int(4.5 * 1073741824), "found": True},
    "svc_broken_first": {"id": "", "bytes": int(3.8 * 1073741824), "found": False},
    "svc_api_worker": {"id": "id-worker-002", "bytes": int(2.5 * 1073741824), "found": True},
    "svc_cache": {"id": "id-cache-003", "bytes": int(1.2 * 1073741824), "found": True},
}

HISTORY = []


class MockSwarmHandler(BaseHTTPRequestHandler):
    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/metrics":
            # 85% memory usage on swarm1 (16 GB total, 2.4 GB available)
            total = 16 * 1073741824
            available = int(2.4 * 1073741824)
            lines = [
                "# HELP node_memory_MemTotal_bytes Total memory",
                "# TYPE node_memory_MemTotal_bytes gauge",
                f'node_memory_MemTotal_bytes{{instance="swarm1"}} {total}',
                "# HELP node_memory_MemAvailable_bytes Available memory",
                "# TYPE node_memory_MemAvailable_bytes gauge",
                f'node_memory_MemAvailable_bytes{{instance="swarm1"}} {available}',
                "# HELP container_memory_working_set_bytes Container working set memory",
                "# TYPE container_memory_working_set_bytes gauge",
            ]
            for name, info in SERVICES.items():
                lines.append(
                    f'container_memory_working_set_bytes{{instance="swarm1",container_label_com_docker_swarm_service_name="{name}"}} {info["bytes"]}'
                )
            body = ("\n".join(lines) + "\n").encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/_mock/history":
            self._send_json(200, {"count": len(HISTORY), "events": HISTORY})
            return

        if parsed.path.endswith("/docker/services"):
            if self.headers.get("X-API-Key", "") != PORTAINER_TOKEN:
                self._send_json(401, {"message": "Invalid Portainer API key"})
                return

            qs = parse_qs(parsed.query)
            requested_name = ""
            if "filters" in qs:
                try:
                    filters = json.loads(unquote(qs["filters"][0]))
                    names = filters.get("name", [])
                    if names:
                        requested_name = names[0]
                except Exception:
                    pass

            svc = SERVICES.get(requested_name)
            HISTORY.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "portainer_lookup",
                "service": requested_name,
                "found": bool(svc and svc["found"]),
            })
            if svc and svc["found"]:
                self._send_json(200, [{"ID": svc["id"], "Spec": {"Name": requested_name}}])
            else:
                self._send_json(200, [])
            return

        self._send_json(404, {"error": "Not found", "path": parsed.path})

    def do_PUT(self):
        parsed = urlparse(self.path)
        if parsed.path.endswith("/forceupdateservice"):
            if self.headers.get("X-API-Key", "") != PORTAINER_TOKEN:
                self._send_json(401, {"message": "Invalid Portainer API key"})
                return
            payload = self._read_json_body()
            HISTORY.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "portainer_force_update",
                "payload": payload,
            })
            self._send_json(200, {"Warnings": None})
            return

        self._send_json(404, {"error": "Not found", "path": parsed.path})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/slack-webhook":
            payload = self._read_json_body()
            HISTORY.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "slack_webhook",
                "payload": payload,
            })
            self._send_json(200, {"ok": True})
            return

        self._send_json(404, {"error": "Not found", "path": parsed.path})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), MockSwarmHandler)
    print(f"mock-swarm listening on 0.0.0.0:{PORT}", flush=True)
    server.serve_forever()
