#!/usr/bin/env python3
"""Real-time Prometheus exporter for the PilotBox Docker Swarm demo.

Queries the local Docker Swarm engine over /var/run/docker.sock to expose real
Swarm container memory usage (`container_memory_working_set_bytes`) and node
memory metrics (`node_memory_MemTotal_bytes`, `node_memory_MemAvailable_bytes`)
using the actual Swarm node hostname.
"""

import http.client
import json
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("EXPORTER_PORT", "9101"))
DOCKER_SOCK = os.environ.get("DOCKER_SOCK", "/var/run/docker.sock")
# Simulated per-node RAM capacity (2 GiB) so real ~950 MiB demo services cross 65% cleanly
NODE_TOTAL_BYTES = int(os.environ.get("NODE_TOTAL_BYTES", str(2 * 1024 * 1024 * 1024)))
BASE_OS_BYTES = int(os.environ.get("BASE_OS_BYTES", str(380 * 1024 * 1024)))

_cache_lock = threading.Lock()
_cached_metrics = "# waiting for first swarm poll\n"


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str, timeout: float = 5.0):
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self.socket_path)
        self.sock = sock


def docker_get(path: str, timeout: float = 5.0):
    conn = UnixHTTPConnection(DOCKER_SOCK, timeout=timeout)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        if resp.status >= 400:
            raise RuntimeError(f"Docker API {path} returned {resp.status}: {raw}")
        return json.loads(raw)
    finally:
        conn.close()


def collect_metrics() -> str:
    lines = [
        "# HELP node_memory_MemTotal_bytes Total node memory in bytes",
        "# TYPE node_memory_MemTotal_bytes gauge",
        "# HELP node_memory_MemAvailable_bytes Available node memory in bytes",
        "# TYPE node_memory_MemAvailable_bytes gauge",
        "# HELP container_memory_working_set_bytes Container working set memory in bytes",
        "# TYPE container_memory_working_set_bytes gauge",
    ]

    node_id_to_name = {}
    node_used_bytes = {}
    service_samples = []

    try:
        nodes = docker_get("/nodes")
        for node in nodes:
            nid = node.get("ID", "")
            hostname = node.get("Description", {}).get("Hostname", nid)
            if nid and hostname:
                node_id_to_name[nid] = hostname
                node_used_bytes.setdefault(hostname, BASE_OS_BYTES)
    except Exception as exc:
        lines.append(f"# error polling /nodes: {exc}")

    try:
        tasks = docker_get('/tasks?filters=%7B%22desired-state%22%3A%5B%22running%22%5D%7D')
        for task in tasks:
            status = task.get("Status", {})
            if status.get("State") != "running":
                continue
            cid = status.get("ContainerStatus", {}).get("ContainerID", "")
            nid = task.get("NodeID", "")
            node_name = node_id_to_name.get(nid, "")
            if not cid or not node_name:
                continue

            labels = task.get("Spec", {}).get("ContainerSpec", {}).get("Labels", {})
            service_name = labels.get("com.docker.swarm.service.name", "")
            if not service_name:
                try:
                    cinfo = docker_get(f"/containers/{cid}/json")
                    service_name = (
                        cinfo.get("Config", {})
                        .get("Labels", {})
                        .get("com.docker.swarm.service.name", "")
                    )
                except Exception:
                    service_name = ""

            if not service_name:
                continue

            try:
                stats = docker_get(f"/containers/{cid}/stats?stream=false", timeout=6.0)
                mem_stats = stats.get("memory_stats", {})
                usage = int(mem_stats.get("usage", 0))
                inactive_file = int(mem_stats.get("stats", {}).get("inactive_file", 0))
                working_set = max(0, usage - inactive_file)
                node_used_bytes[node_name] = node_used_bytes.get(node_name, BASE_OS_BYTES) + working_set
                service_samples.append((node_name, service_name, cid[:12], working_set))
            except Exception as exc:
                lines.append(f"# stats error {node_name}/{cid[:12]}: {exc}")
    except Exception as exc:
        lines.append(f"# error polling /tasks: {exc}")

    for node_name in sorted(node_used_bytes.keys()):
        used = node_used_bytes[node_name]
        avail = max(0, NODE_TOTAL_BYTES - used)
        lines.append(f'node_memory_MemTotal_bytes{{instance="{node_name}"}} {NODE_TOTAL_BYTES}')
        lines.append(f'node_memory_MemAvailable_bytes{{instance="{node_name}"}} {avail}')

    for node_name, svc_name, short_id, working_set in service_samples:
        lines.append(
            f'container_memory_working_set_bytes{{instance="{node_name}",'
            f'container_label_com_docker_swarm_service_name="{svc_name}",'
            f'id="{short_id}"}} {working_set}'
        )

    return "\n".join(lines) + "\n"


def poll_loop():
    global _cached_metrics
    while True:
        data = collect_metrics()
        with _cache_lock:
            _cached_metrics = data
        time.sleep(2)


class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            with _cache_lock:
                body = _cached_metrics.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/health":
            body = b'{"status":"ok"}\n'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    t = threading.Thread(target=poll_loop, daemon=True)
    t.start()
    server = HTTPServer(("0.0.0.0", PORT), MetricsHandler)
    print(f"swarm-exporter listening on 0.0.0.0:{PORT}", flush=True)
    server.serve_forever()
