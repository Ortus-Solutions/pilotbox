#!/usr/bin/env python3
"""Local Split-View Demo Studio backend for PilotBox + bx-playwright demos."""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("DEMO_STUDIO_PORT", "8899"))

PILOTBOX_URL = "http://127.0.0.1:8080"
PORTAINER_URL = "http://127.0.0.1:9000"
WORKLOAD_URL = "http://127.0.0.1:8000"

API_TOKEN = "demo-api-token"
GRAFANA_TOKEN = "demo-grafana-token"
PORTAINER_USER = "admin"
PORTAINER_PASS = "DemoPassword123!"

_portainer_jwt = None


def http_req(url, method="GET", headers=None, body=None, timeout=8.0):
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif isinstance(body, str):
            data = body.encode("utf-8")
        else:
            data = body
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            dt = int((time.time() - t0) * 1000)
            return resp.status, raw, dt
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        dt = int((time.time() - t0) * 1000)
        return err.code, raw, dt


def get_portainer_jwt(force=False):
    global _portainer_jwt
    if _portainer_jwt and not force:
        return _portainer_jwt
    status, raw, _ = http_req(
        f"{PORTAINER_URL}/api/auth",
        method="POST",
        body={"Username": PORTAINER_USER, "Password": PORTAINER_PASS},
    )
    if status == 200:
        _portainer_jwt = json.loads(raw).get("jwt")
    return _portainer_jwt


def get_portainer_services():
    jwt = get_portainer_jwt()
    if not jwt:
        return []
    status, raw, _ = http_req(
        f"{PORTAINER_URL}/api/endpoints/1/docker/services",
        headers={"Authorization": f"Bearer {jwt}"},
    )
    if status == 401:
        jwt = get_portainer_jwt(force=True)
        status, raw, _ = http_req(
            f"{PORTAINER_URL}/api/endpoints/1/docker/services",
            headers={"Authorization": f"Bearer {jwt}"},
        )
    if status != 200:
        return []
    services = json.loads(raw)

    # Also fetch running tasks to display state/node
    _, tasks_raw, _ = http_req(
        f'{PORTAINER_URL}/api/endpoints/1/docker/tasks?filters=%7B%22desired-state%22%3A%5B%22running%22%5D%7D',
        headers={"Authorization": f"Bearer {jwt}"},
    )
    tasks_by_svc = {}
    try:
        for t in json.loads(tasks_raw):
            sid = t.get("ServiceID", "")
            tasks_by_svc.setdefault(sid, []).append(t.get("Status", {}).get("State", "unknown"))
    except Exception:
        pass

    out = []
    for svc in sorted(services, key=lambda s: s.get("Spec", {}).get("Name", "")):
        sid = svc.get("ID", "")
        name = svc.get("Spec", {}).get("Name", "")
        img = svc.get("Spec", {}).get("TaskTemplate", {}).get("ContainerSpec", {}).get("Image", "")
        img_short = img.split("@")[0]
        updated = svc.get("UpdatedAt", "")[:19].replace("T", " ")
        states = tasks_by_svc.get(sid, [])
        running_count = sum(1 for st in states if st == "running")
        out.append({
            "id": sid[:12],
            "name": name,
            "image": img_short,
            "updatedAt": updated,
            "replicas": f"{running_count} / 1",
            "state": "running" if running_count >= 1 else (states[0] if states else "updating"),
        })
    return out


def get_pilotbox_logs(tail=24):
    res = subprocess.run(
        ["docker", "logs", "--tail", str(tail), "pilotbox_demo_app"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    combined = (res.stdout or "") + "\n" + (res.stderr or "")
    lines = []
    for ln in combined.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        # Strip noisy runwar timestamp prefix slightly for readability while keeping app timestamps
        if "app.models." in ln or "app.handlers." in ln or "[api]" in ln or "[scheduler]" in ln or "Updated service" in ln or "Skipping" in ln:
            idx = ln.find("app.")
            if idx != -1:
                ln = ln[idx:]
        lines.append(ln)
    return lines[-tail:]


class StudioHandler(BaseHTTPRequestHandler):
    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path, ctype):
        with open(path, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_file(os.path.join(STUDIO_DIR, "index.html"), "text/html; charset=utf-8")
            return

        if parsed.path == "/api/live/state":
            _, health_raw, _ = http_req(f"{PILOTBOX_URL}/healthcheck")
            _, cd_raw, _ = http_req(
                f"{PILOTBOX_URL}/api/rebalance/cooldowns",
                headers={"X-API-Key": API_TOKEN},
            )
            try:
                cooldowns = json.loads(cd_raw).get("data", [])
            except Exception:
                cooldowns = []

            self._send_json(200, {
                "health": health_raw.strip(),
                "cooldowns": cooldowns,
                "services": get_portainer_services(),
                "logs": get_pilotbox_logs(18),
            })
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/live/spike":
            status, raw, _ = http_req(f"{WORKLOAD_URL}/spike")
            self._send_json(status, json.loads(raw) if raw else {})
            return

        if parsed.path == "/api/live/reset":
            http_req(f"{WORKLOAD_URL}/reset")
            subprocess.run(
                ["docker", "exec", "pilotbox_demo_app", "sh", "-c", 'echo "{}" > /data/rebalance_cooldowns.json'],
                capture_output=True,
                timeout=5,
            )
            self._send_json(200, {"ok": True})
            return

        if parsed.path == "/api/live/proxy":
            req_data = self._read_json()
            method = req_data.get("method", "GET").upper()
            path = req_data.get("path", "/healthcheck")
            headers = req_data.get("headers", {})
            body = req_data.get("body", None)
            status, raw, dt = http_req(f"{PILOTBOX_URL}{path}", method=method, headers=headers, body=body, timeout=15.0)
            try:
                parsed_body = json.loads(raw)
            except Exception:
                parsed_body = raw
            self._send_json(200, {
                "status": status,
                "durationMs": dt,
                "body": parsed_body,
            })
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), StudioHandler)
    print(f"PilotBox Demo Studio listening on http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()
