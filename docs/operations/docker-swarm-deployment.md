---
title: Docker Swarm Deployment Guide
description: Step-by-step guide to deploying PilotBox into a Docker Swarm cluster with Prometheus, Portainer, and optional Grafana or Redis.
---

# Docker Swarm Deployment Guide

This guide walks through deploying **PilotBox** into a **Docker Swarm** cluster from scratch, verifying connectivity with Prometheus and Portainer in dry-run mode, and connecting optional Grafana Alerting and Redis.

---

## Prerequisites

Before deploying PilotBox, make sure your cluster has:

1. **An initialized Docker Swarm cluster** (`docker swarm init`) with at least one manager node.
2. **Prometheus** collecting two metric sets from your Swarm nodes:
   - **Node Exporter** metrics (`node_memory_MemAvailable_bytes` and `node_memory_MemTotal_bytes`) with an `instance` label identifying each Swarm node.
   - **cAdvisor** container metrics (`container_memory_working_set_bytes`) with `container_label_com_docker_swarm_service_name` and matching `instance` labels.
3. **Portainer** connected to your Swarm environment, plus:
   - A **Portainer API token** (**My account -> Access tokens -> Add access token**).
   - Your Swarm **Endpoint / Environment ID** (visible in Portainer's URL, e.g. `/#!/5/docker/services` means `PORTAINER_ENDPOINT_ID=5`).
4. **A container image** accessible to your Swarm nodes (see Step 1).
5. *(Optional)* **Grafana Alerting** (when using `REBALANCE_MODE=api` or `both`), a **Slack incoming webhook**, and **Redis** (if scaling beyond 1 replica).

---

## Step 1: Choose or Build the Container Image

You can pull a published image from GitHub Container Registry (built by `.github/workflows/release.yml` and `.github/workflows/snapshot.yml`):

```bash
docker pull ghcr.io/ortus-solutions/pilotbox:latest
```

Or build and push your own image from this repository:

```bash
docker build -t registry.example.com/pilotbox:1.0.0 .
docker push registry.example.com/pilotbox:1.0.0
```

> **Note:** The image runs as non-root user `1000:1000`, exposes port `8080`, stores cooldown state in `/data` by default (`COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json`), and exposes `/healthcheck`.

---

## Step 2: Create the Overlay Network and Data Directory

### 2.1 Create an attachable overlay network

If your monitoring stack (Prometheus / Grafana) already runs on an overlay network (for example, `monitoring`), reuse that network name in Step 4. Otherwise, create one on a Swarm manager node:

```bash
docker network create --driver overlay --attachable monitoring
```

### 2.2 Prepare persistent storage for `/data`

PilotBox persists service cooldown timestamps to `COOLDOWN_FILE_PATH` (default `/data/rebalance_cooldowns.json` in the container). Because the container runs as UID/GID `1000:1000`, ensure the host directory is writable by UID `1000` on the node where PilotBox will run (or use a shared filesystem such as NFS mounted on all managers):

```bash
sudo mkdir -p /opt/pilotbox/data
sudo chown -R 1000:1000 /opt/pilotbox/data
```

*(If you run multiple replicas with Redis in Step 4, you can omit the host bind mount and rely on Redis instead.)*

---

## Step 3: Generate Tokens and Prepare Environment Variables

Generate strong random tokens on a manager node for the API, Grafana webhook, UI login, and ColdBox reinit password:

```bash
echo "REBALANCE_API_TOKEN=$(openssl rand -hex 32)"
echo "GRAFANA_WEBHOOK_TOKEN=$(openssl rand -hex 32)"
echo "COLDBOX_REINIT_PASSWORD=$(openssl rand -hex 32)"
echo "PILOTBOX_UI_PASSWORD=$(openssl rand -hex 24)"
```

Create an environment file `.env.swarm` (never commit this file to source control):

```dotenv
PILOTBOX_IMAGE=ghcr.io/ortus-solutions/pilotbox:latest
APPNAME=PilotBox
ENVIRONMENT=production
BOXLANG_DEBUG=false

# Trigger mode: scheduled | api | both
REBALANCE_MODE=both
SCHEDULE_INTERVAL_SECONDS=15
COOLDOWN_MINUTES=60
REBALANCE_DRY_RUN=true

# Prometheus & thresholds
PROMETHEUS_SERVER=http://prometheus:9090/api/v1/query
DANGER_MEMORY_THRESHOLD=65

# Always exclude PilotBox itself and critical infrastructure services
PILOTBOX_EXCLUDE_TO_REBALANCE=pilotbox_pilotbox,monitoring_prometheus,monitoring_grafana,portainer_portainer,redis

# Portainer API
PORTAINER_URL=https://portainer.example.com
PORTAINER_ENDPOINT_ID=5
PORTAINER_TOKEN=replace-with-portainer-token

# API & Webhook auth
REBALANCE_API_TOKEN=replace-with-generated-token
GRAFANA_WEBHOOK_TOKEN=replace-with-generated-token
COLDBOX_REINIT_PASSWORD=replace-with-generated-password

# Web UI auth for /main/cooldowns (required in production; fails closed if empty)
PILOTBOX_UI_USER=admin
PILOTBOX_UI_PASSWORD=replace-with-generated-ui-password

# Host header allowlist (required by cbsecurity hostHeaderValidation)
PILOTBOX_ALLOWED_HOSTS=localhost,localhost:8080,127.0.0.1,127.0.0.1:8080,pilotbox:8080,pilotbox.example.com

# Optional Slack notifications
SLACK_WEBHOOK_URL=
```

> **Important:**
> - **Keep `REBALANCE_DRY_RUN=true` on your first deploy** so you can verify Prometheus queries and Portainer service lookups without restarting any services.
> - **Configure `PILOTBOX_ALLOWED_HOSTS`** with every hostname/port callers use to reach PilotBox (including `127.0.0.1:8080` for the Docker healthcheck, `pilotbox:8080` for overlay calls from Grafana, and your external domain if exposed through a reverse proxy).
> - **Set `PILOTBOX_UI_PASSWORD`** in `production`. When unset in `production`, `/main/cooldowns` intentionally fails closed.

---

## Step 4: Create the Swarm Stack File (`docker-compose.swarm.yml`)

Create `docker-compose.swarm.yml` on your Swarm manager:

```yaml
services:
  pilotbox:
    image: ${PILOTBOX_IMAGE:-ghcr.io/ortus-solutions/pilotbox:latest}
    ports:
      - "8080:8080"
    environment:
      APPNAME: ${APPNAME:-PilotBox}
      ENVIRONMENT: ${ENVIRONMENT:-production}
      BOXLANG_DEBUG: ${BOXLANG_DEBUG:-false}
      REBALANCE_MODE: ${REBALANCE_MODE:-both}
      PROMETHEUS_SERVER: ${PROMETHEUS_SERVER:?PROMETHEUS_SERVER is required}
      DANGER_MEMORY_THRESHOLD: ${DANGER_MEMORY_THRESHOLD:-65}
      PILOTBOX_EXCLUDE_TO_REBALANCE: ${PILOTBOX_EXCLUDE_TO_REBALANCE:-pilotbox_pilotbox}
      PORTAINER_URL: ${PORTAINER_URL:?PORTAINER_URL is required}
      PORTAINER_ENDPOINT_ID: ${PORTAINER_ENDPOINT_ID:-5}
      PORTAINER_TOKEN: ${PORTAINER_TOKEN:?PORTAINER_TOKEN is required}
      REBALANCE_API_TOKEN: ${REBALANCE_API_TOKEN:?REBALANCE_API_TOKEN is required}
      GRAFANA_WEBHOOK_TOKEN: ${GRAFANA_WEBHOOK_TOKEN:?GRAFANA_WEBHOOK_TOKEN is required}
      SLACK_WEBHOOK_URL: ${SLACK_WEBHOOK_URL:-}
      COOLDOWN_FILE_PATH: /data/rebalance_cooldowns.json
      REBALANCE_DRY_RUN: ${REBALANCE_DRY_RUN:-false}
      COOLDOWN_MINUTES: ${COOLDOWN_MINUTES:-60}
      SCHEDULE_INTERVAL_SECONDS: ${SCHEDULE_INTERVAL_SECONDS:-15}
      COLDBOX_REINIT_PASSWORD: ${COLDBOX_REINIT_PASSWORD:-}
      PILOTBOX_ALLOWED_HOSTS: ${PILOTBOX_ALLOWED_HOSTS:-localhost,localhost:8080,127.0.0.1,127.0.0.1:8080,pilotbox:8080}
      PILOTBOX_UI_USER: ${PILOTBOX_UI_USER:-admin}
      PILOTBOX_UI_PASSWORD: ${PILOTBOX_UI_PASSWORD:?PILOTBOX_UI_PASSWORD is required}
      REDIS_HOST: ${REDIS_HOST:-}
      REDIS_PORT: ${REDIS_PORT:-6379}
      REDIS_PASSWORD: ${REDIS_PASSWORD:-}
      REDIS_DATABASE: ${REDIS_DATABASE:-0}
      REDIS_USE_SSL: ${REDIS_USE_SSL:-false}
    volumes:
      - /opt/pilotbox/data:/data
    networks:
      - monitoring
    deploy:
      replicas: 1
      placement:
        constraints:
          - node.role == manager
      restart_policy:
        condition: on-failure
        delay: 10s
      update_config:
        parallelism: 1
        delay: 10s
        failure_action: rollback
      resources:
        limits:
          memory: 1024M
        reservations:
          memory: 512M
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://127.0.0.1:8080/healthcheck || exit 1"]
      interval: 30s
      timeout: 5s
      retries: 5
      start_period: 45s

networks:
  monitoring:
    external: true
```

### Optional: Multi-Replica Deployment with Redis

If you want `replicas > 1` (recommended with `REBALANCE_MODE=api` so multiple replicas do not run redundant scheduled loops simultaneously), add a `redis` service to the stack and set `REDIS_HOST=redis` in `.env.swarm`. PilotBox automatically uses Redis-backed CacheBox stores for cooldowns, sessions, and rate limits whenever `REDIS_HOST` is non-empty:

```yaml
  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis_data:/data
    networks:
      - monitoring
    deploy:
      replicas: 1
      placement:
        constraints:
          - node.role == manager
```

*(Add `redis_data:` under top-level `volumes:` when including Redis.)*

> **Security Tip:** If PilotBox is only called by Grafana/Prometheus inside the Swarm overlay network or fronted by a TLS-terminating reverse proxy (Traefik/Nginx), remove the `ports: - "8080:8080"` block so port `8080` is not exposed directly on the Swarm ingress mesh.

---

## Step 5: Deploy the Stack to Docker Swarm

Load `.env.swarm` into your shell and deploy the stack:

```bash
set -a
source .env.swarm
set +a

docker stack deploy --with-registry-auth -c docker-compose.swarm.yml pilotbox
```

*(Omit `--with-registry-auth` if pulling from a public registry.)*

Verify that the task starts and becomes healthy:

```bash
docker stack ps pilotbox
docker service ls --filter name=pilotbox
docker service logs -f pilotbox_pilotbox
```

Wait until `CURRENT STATE` shows `Running` and the container healthcheck passes.

---

## Step 6: Verify Health, Dry-Run, and Live Operation

1. **Check the health endpoint:**

   ```bash
   curl -fsS http://127.0.0.1:8080/healthcheck
   ```

   Expected output: `Ok!`

2. **Check the cooldowns API:**

   ```bash
   curl -fsS \
     -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
     http://127.0.0.1:8080/api/rebalance/cooldowns
   ```

3. **Run a dry-run cluster check:**

   ```bash
   curl -i -X POST \
     -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{"async": false}' \
     http://127.0.0.1:8080/api/rebalance/check
   ```

   Inspect `docker service logs pilotbox_pilotbox` to confirm Prometheus queries succeeded, excluded services were skipped, and Portainer resolved service IDs without triggering live updates.

4. **Enable live rebalancing:**

   Update `REBALANCE_DRY_RUN=false` in `.env.swarm`, reload variables, and re-run `docker stack deploy`:

   ```bash
   set -a
   source .env.swarm
   set +a

   docker stack deploy --with-registry-auth -c docker-compose.swarm.yml pilotbox
   ```

5. **Open the Cooldowns UI:**

   Navigate to `http://<swarm-host>:8080/main/cooldowns` (or your reverse-proxy URL) and sign in with `PILOTBOX_UI_USER` and `PILOTBOX_UI_PASSWORD`.

---

## Step 7: Configure Grafana Alerting Webhook (Optional)

If `REBALANCE_MODE` is `api` or `both`:

1. In Grafana, open **Alerting -> Contact points -> Add contact point**.
2. Set **Integration** to **Webhook**.
3. Set **URL** to:
   - `http://pilotbox_pilotbox:8080/api/rebalance/grafana` (if Grafana is on the same `monitoring` overlay network; include `pilotbox_pilotbox:8080` in `PILOTBOX_ALLOWED_HOSTS`), or
   - `https://pilotbox.example.com/api/rebalance/grafana` (via your TLS reverse proxy).
4. Set **HTTP Method** to `POST`.
5. Under **Optional Webhook Settings** / **Authorization**, configure:
   - **Authorization Header / Scheme**: `Bearer`
   - **Credentials**: `<GRAFANA_WEBHOOK_TOKEN>`
6. Create an alert rule using:
   ```promql
   (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100
   ```
   and ensure the alert's labels include `instance` (or `node`) matching your Prometheus node label.

---

## Updating, Rolling Back, and Removing the Stack

### Update to a new image version

```bash
docker service update \
  --image ghcr.io/ortus-solutions/pilotbox:1.0.1 \
  pilotbox_pilotbox
```

### Roll back to the previous revision

```bash
docker service rollback pilotbox_pilotbox
```

### Remove the stack

```bash
docker stack rm pilotbox
```

---

## Troubleshooting

- **Healthcheck failing or `400`/`403` on reverse-proxy requests**: Add the hostname and port (e.g., `pilotbox:8080`, `pilotbox_pilotbox:8080`, `pilotbox.example.com`) to `PILOTBOX_ALLOWED_HOSTS`.
- **Permission denied writing `/data/rebalance_cooldowns.json`**: Ensure `/opt/pilotbox/data` on the host is owned by UID/GID `1000:1000`.
- **`/main/cooldowns` redirects to `/login` and cannot log in**: In `ENVIRONMENT=production`, `PILOTBOX_UI_PASSWORD` must be non-empty.
- **Grafana webhook returns `401` or `403`**: Verify `GRAFANA_WEBHOOK_TOKEN` matches the `Bearer` token and `REBALANCE_MODE` is `api` or `both`.
- **Portainer service lookup fails**: Confirm `PORTAINER_URL` is reachable from the `monitoring` overlay network, `PORTAINER_TOKEN` is valid, and `PORTAINER_ENDPOINT_ID` matches your Swarm endpoint in Portainer.
