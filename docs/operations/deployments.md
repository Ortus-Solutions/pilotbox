---
title: Deployment Examples
description: Deployment patterns for PilotBox across CommandBox, Docker, Docker Compose, Docker Swarm, and ColdBox.
---

# Deployment Examples

Choose the deployment pattern that fits your Docker Swarm environment. For a full walkthrough covering prerequisites, storage permissions, host-header allowlists, dry-run verification, and Grafana setup, follow the [Docker Swarm Deployment Guide](docker-swarm-deployment.md).

> **Important:** PilotBox is designed specifically for **Docker Swarm** clusters. It queries Prometheus for Swarm service memory metrics (`container_label_com_docker_swarm_service_name`) and force-updates services through Portainer's Docker Swarm endpoint.
>
> When running in `api` mode (recommended for production), an **external trigger component**—such as a **Grafana Alerting webhook**, a cron job, or a monitoring script—must call PilotBox's HTTP API (`/api/rebalance/grafana`, `/api/rebalance`, or `/api/rebalance/check`) to initiate a rebalance.

---

## 1. Standalone CommandBox Server

Best for running PilotBox directly on a host or VM with CommandBox 6+:

```bash
mkdir pilotbox && cd pilotbox
box install pilotbox
```

Create `.env` in the same directory:

```dotenv
APPNAME=PilotBox
ENVIRONMENT=production
REBALANCE_MODE=api
PROMETHEUS_SERVER=https://prometheus.example/api/v1/query
DANGER_MEMORY_THRESHOLD=65
PILOTBOX_EXCLUDE_TO_REBALANCE=redis,monitoring_prometheus
PORTAINER_URL=https://portainer.example
PORTAINER_ENDPOINT_ID=5
PORTAINER_TOKEN=replace-me
REBALANCE_API_TOKEN=replace-me
GRAFANA_WEBHOOK_TOKEN=replace-me
SLACK_WEBHOOK_URL=
COOLDOWN_FILE_PATH=./app/logs/rebalance_cooldowns.json
PILOTBOX_UI_USER=admin
PILOTBOX_UI_PASSWORD=replace-me
```

Start the server:

```bash
box server start
```

---

## 2. Single Docker Container

Run the public container image (`ortussolutions/pilotbox`) with a persistent volume for cooldown state:

```bash
docker pull ortussolutions/pilotbox

docker run -d \
  --name pilotbox \
  --restart unless-stopped \
  -p 8080:8080 \
  -e ENVIRONMENT=production \
  -e REBALANCE_MODE=api \
  -e PROMETHEUS_SERVER=https://prometheus.example/api/v1/query \
  -e DANGER_MEMORY_THRESHOLD=65 \
  -e PILOTBOX_EXCLUDE_TO_REBALANCE=redis,monitoring_prometheus \
  -e PORTAINER_URL=https://portainer.example \
  -e PORTAINER_ENDPOINT_ID=5 \
  -e PORTAINER_TOKEN=replace-me \
  -e REBALANCE_API_TOKEN=replace-me \
  -e GRAFANA_WEBHOOK_TOKEN=replace-me \
  -e COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json \
  -v $(pwd)/data:/data \
  ortussolutions/pilotbox
```

---

## 3. Docker Compose

Save as `docker-compose.yml` and run `docker compose up -d`:

```yaml
services:
  pilotbox:
    image: ortussolutions/pilotbox:latest
    ports:
      - "8080:8080"
    environment:
      APPNAME: PilotBox
      ENVIRONMENT: production
      REBALANCE_MODE: api
      PROMETHEUS_SERVER: ${PROMETHEUS_SERVER}
      DANGER_MEMORY_THRESHOLD: 65
      PILOTBOX_EXCLUDE_TO_REBALANCE: redis,monitoring_prometheus
      PORTAINER_URL: ${PORTAINER_URL}
      PORTAINER_ENDPOINT_ID: 5
      PORTAINER_TOKEN: ${PORTAINER_TOKEN}
      REBALANCE_API_TOKEN: ${REBALANCE_API_TOKEN}
      GRAFANA_WEBHOOK_TOKEN: ${GRAFANA_WEBHOOK_TOKEN}
      SLACK_WEBHOOK_URL: ${SLACK_WEBHOOK_URL:-}
      COOLDOWN_FILE_PATH: /data/rebalance_cooldowns.json
    volumes:
      - ./data:/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://127.0.0.1:8080/healthcheck || exit 1"]
      interval: 30s
      timeout: 5s
      retries: 5
      start_period: 30s
```

---

## 4. Docker Swarm Stack (`docker stack deploy`)

For complete step-by-step instructions (network creation, UID `1000:1000` volume permissions, `PILOTBOX_ALLOWED_HOSTS`, dry-run validation, and rolling updates), see the [Docker Swarm Deployment Guide](docker-swarm-deployment.md).

When deploying PilotBox inside a **Docker Swarm** cluster:

- Keep **`replicas: 1`** so only one instance writes to the cooldown JSON file and evaluates cluster metrics.
- Mount `/data` to shared storage (or pin placement to a single node that hosts the volume).

```yaml
services:
  pilotbox:
    image: ghcr.io/ortus-solutions/pilotbox:latest
    ports:
      - "8080:8080"
    environment:
      APPNAME: PilotBox
      ENVIRONMENT: production
      REBALANCE_MODE: both
      PROMETHEUS_SERVER: http://prometheus:9090/api/v1/query
      DANGER_MEMORY_THRESHOLD: 65
      PILOTBOX_EXCLUDE_TO_REBALANCE: redis,monitoring_prometheus,pilotbox_pilotbox
      PORTAINER_URL: https://portainer.example
      PORTAINER_ENDPOINT_ID: 5
      PORTAINER_TOKEN: ${PORTAINER_TOKEN}
      REBALANCE_API_TOKEN: ${REBALANCE_API_TOKEN}
      GRAFANA_WEBHOOK_TOKEN: ${GRAFANA_WEBHOOK_TOKEN}
      SLACK_WEBHOOK_URL: ${SLACK_WEBHOOK_URL:-}
      COOLDOWN_FILE_PATH: /data/rebalance_cooldowns.json
      PILOTBOX_ALLOWED_HOSTS: localhost,localhost:8080,127.0.0.1,127.0.0.1:8080,pilotbox:8080
      PILOTBOX_UI_USER: ${PILOTBOX_UI_USER:-admin}
      PILOTBOX_UI_PASSWORD: ${PILOTBOX_UI_PASSWORD:?PILOTBOX_UI_PASSWORD is required}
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
    healthcheck:
      test: ["CMD-SHELL", "curl -fsS http://127.0.0.1:8080/healthcheck || exit 1"]
      interval: 30s
      timeout: 5s
      retries: 5
      start_period: 30s

networks:
  monitoring:
    external: true
```

Deploy to the Swarm:

```bash
docker stack deploy -c docker-compose.swarm.yml pilotbox
```

---

## 5. Multi-Replica Docker Swarm with Optional Redis

When scaling beyond a single replica or sharing cooldowns across nodes, set `REDIS_HOST` (and optionally `REDIS_PASSWORD`, `REDIS_PORT`, `REDIS_DATABASE`, `REDIS_USE_SSL`). PilotBox only initializes Redis when `REDIS_HOST` is present; otherwise it uses in-memory CacheBox stores and the JSON cooldown file.
