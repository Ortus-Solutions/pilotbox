#!/usr/bin/env python3
"""Bootstraps demo Docker Swarm services and Portainer CE for the PilotBox demo.

Uses the Docker Engine UNIX socket directly (no docker CLI or apk install needed).
"""

import base64
import http.client
import json
import os
import socket
import time
import urllib.error
import urllib.request

DOCKER_SOCK = os.environ.get("DOCKER_SOCK", "/var/run/docker.sock")
PORTAINER_URL = "http://127.0.0.1:9000"
ADMIN_USER = os.environ.get("PORTAINER_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("PORTAINER_ADMIN_PASSWORD", "DemoPassword123!")
SHARED_ENV_FILE = "/demo-shared/portainer.env"
WORKLOAD_SCRIPT_PATH = "/opt/demo-workload/app.py"


class UnixHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str, timeout: float = 15.0):
        super().__init__("localhost", timeout=timeout)
        self.socket_path = socket_path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self.socket_path)
        self.sock = sock


def docker_api(method: str, path: str, payload=None, timeout: float = 30.0):
    conn = UnixHTTPConnection(DOCKER_SOCK, timeout=timeout)
    try:
        headers = {}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        if resp.status >= 400:
            raise RuntimeError(f"Docker API {method} {path} returned {resp.status}: {raw}")
        return json.loads(raw) if raw.strip() else {}
    finally:
        conn.close()


def http_json(url, method="GET", data=None, headers=None, timeout=10.0):
    hdrs = headers or {}
    body = None
    if data is not None:
        if isinstance(data, (dict, list)):
            body = json.dumps(data).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        elif isinstance(data, bytes):
            body = data
        else:
            body = str(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw.strip() else {})


def wait_for_http(url, label, timeout_sec=60, accepted=(200, 404)):
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if resp.status in accepted:
                    print(f"[bootstrap] {label} ready ({resp.status})", flush=True)
                    return
        except urllib.error.HTTPError as err:
            if err.code in accepted:
                print(f"[bootstrap] {label} ready ({err.code})", flush=True)
                return
        except Exception:
            pass
        time.sleep(1.5)
    raise RuntimeError(f"Timed out waiting for {label} at {url}")


def ensure_swarm():
    info = docker_api("GET", "/info")
    state = info.get("Swarm", {}).get("LocalNodeState", "inactive")
    if state != "active":
        docker_api(
            "POST",
            "/swarm/init",
            {"ListenAddr": "0.0.0.0:2377", "AdvertiseAddr": "127.0.0.1"},
        )
        print("[bootstrap] Initialized Docker Swarm on 127.0.0.1", flush=True)
    else:
        print("[bootstrap] Docker Swarm already active", flush=True)


def deploy_demo_services():
    with open(WORKLOAD_SCRIPT_PATH, "rb") as fh:
        b64_script = base64.b64encode(fh.read()).decode("ascii")

    services = docker_api("GET", "/services")
    existing = {s.get("Spec", {}).get("Name", "") for s in services}

    if "redis" not in existing:
        docker_api(
            "POST",
            "/services/create",
            {
                "Name": "redis",
                "TaskTemplate": {
                    "ContainerSpec": {"Image": "redis:7-alpine"},
                },
                "Mode": {"Replicated": {"Replicas": 1}},
            },
        )
        print("[bootstrap] Created Swarm service: redis", flush=True)

    if "worker-jobs" not in existing:
        worker_cmd = (
            f"echo '{b64_script}' | base64 -d > /tmp/app.py && "
            "BASE_MB=220 SERVICE_NAME=worker-jobs PORT=8001 python3 /tmp/app.py"
        )
        docker_api(
            "POST",
            "/services/create",
            {
                "Name": "worker-jobs",
                "TaskTemplate": {
                    "ContainerSpec": {
                        "Image": "python:3.12-alpine",
                        "Args": ["sh", "-c", worker_cmd],
                    },
                },
                "Mode": {"Replicated": {"Replicas": 1}},
            },
        )
        print("[bootstrap] Created Swarm service: worker-jobs", flush=True)

    if "api-gateway" not in existing:
        api_cmd = (
            f"echo '{b64_script}' | base64 -d > /tmp/app.py && "
            "BASE_MB=160 SPIKE_TARGET_MB=980 SPIKE_STEP_MB=140 SERVICE_NAME=api-gateway PORT=8000 python3 /tmp/app.py"
        )
        docker_api(
            "POST",
            "/services/create",
            {
                "Name": "api-gateway",
                "TaskTemplate": {
                    "ContainerSpec": {
                        "Image": "python:3.12-alpine",
                        "Args": ["sh", "-c", api_cmd],
                    },
                },
                "Mode": {"Replicated": {"Replicas": 1}},
                "EndpointSpec": {
                    "Ports": [
                        {
                            "Protocol": "tcp",
                            "PublishedPort": 8000,
                            "TargetPort": 8000,
                            "PublishMode": "ingress",
                        }
                    ]
                },
            },
        )
        print("[bootstrap] Created Swarm service: api-gateway", flush=True)

    print(f"[bootstrap] Swarm services ready: {sorted(existing | {'redis', 'worker-jobs', 'api-gateway'})}", flush=True)


def multipart_form(fields: dict):
    boundary = "----PilotBoxDemoBoundary7f9a2b"
    parts = []
    for k, v in fields.items():
        parts.append(f"--{boundary}\r\n".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8"))
        parts.append(f"{v}\r\n".encode("utf-8"))
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def setup_portainer():
    wait_for_http(f"{PORTAINER_URL}/api/users/admin/check", "Portainer", timeout_sec=60, accepted=(200, 204, 404))

    try:
        http_json(f"{PORTAINER_URL}/api/users/admin/check")
        print("[bootstrap] Portainer admin already initialized", flush=True)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            http_json(
                f"{PORTAINER_URL}/api/users/admin/init",
                method="POST",
                data={"Username": ADMIN_USER, "Password": ADMIN_PASS},
            )
            print("[bootstrap] Portainer admin user created", flush=True)
        else:
            raise

    _, auth = http_json(
        f"{PORTAINER_URL}/api/auth",
        method="POST",
        data={"Username": ADMIN_USER, "Password": ADMIN_PASS},
    )
    jwt = auth["jwt"]
    auth_headers = {"Authorization": f"Bearer {jwt}"}

    _, endpoints = http_json(f"{PORTAINER_URL}/api/endpoints", headers=auth_headers)
    endpoint_id = None
    for ep in endpoints:
        if ep.get("Name") in ("local", "demo-swarm") or "docker.sock" in ep.get("URL", ""):
            endpoint_id = ep.get("Id")
            break

    if endpoint_id is None:
        body, ctype = multipart_form({
            "Name": "demo-swarm",
            "EndpointCreationType": "1",
            "URL": "unix:///var/run/docker.sock",
        })
        _, created_ep = http_json(
            f"{PORTAINER_URL}/api/endpoints",
            method="POST",
            data=body,
            headers={**auth_headers, "Content-Type": ctype},
        )
        endpoint_id = created_ep["Id"]
        print(f"[bootstrap] Created Portainer Swarm endpoint ID={endpoint_id}", flush=True)
    else:
        print(f"[bootstrap] Using existing Portainer endpoint ID={endpoint_id}", flush=True)

    _, me = http_json(f"{PORTAINER_URL}/api/users/me", headers=auth_headers)
    user_id = me["Id"]
    _, token_resp = http_json(
        f"{PORTAINER_URL}/api/users/{user_id}/tokens",
        method="POST",
        data={"description": f"pilotbox-demo-{int(time.time())}", "password": ADMIN_PASS},
        headers=auth_headers,
    )
    raw_api_key = token_resp["rawAPIKey"]

    os.makedirs(os.path.dirname(SHARED_ENV_FILE), exist_ok=True)
    with open(SHARED_ENV_FILE, "w", encoding="utf-8") as fh:
        fh.write(f"PORTAINER_ENDPOINT_ID={endpoint_id}\n")
        fh.write(f"PORTAINER_TOKEN={raw_api_key}\n")
    print(f"[bootstrap] Wrote {SHARED_ENV_FILE} (PORTAINER_ENDPOINT_ID={endpoint_id})", flush=True)


def main():
    ensure_swarm()
    deploy_demo_services()
    setup_portainer()
    print("[bootstrap] Demo cluster bootstrap complete!", flush=True)


if __name__ == "__main__":
    main()
