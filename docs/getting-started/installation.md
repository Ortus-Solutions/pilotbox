---
title: Installation
description: Install and start PilotBox via CommandBox, Docker, or as a ColdBox module.
---

# Installation

## Option 1: Standalone via CommandBox

Create or navigate to an empty directory, install PilotBox from ForgeBox, and start the server:

```bash
box install pilotbox
box server start
```

PilotBox will be available at `http://localhost:8080`. Verify it is running:

```bash
curl http://localhost:8080/healthcheck
```

Copy `.env.example` to `.env` (or export environment variables), configure your Prometheus and Portainer credentials, and restart:

```bash
box server restart
```

## Option 2: Docker Container

Pull and run the public container image:

```bash
docker pull ortussolutions/pilotbox
docker run -d \
  --name pilotbox \
  -p 8080:8080 \
  -e REBALANCE_MODE=api \
  -e PROMETHEUS_SERVER=https://prometheus.example/api/v1/query \
  -e PORTAINER_URL=https://portainer.example \
  -e PORTAINER_TOKEN=replace-me \
  -e REBALANCE_API_TOKEN=replace-me \
  -e GRAFANA_WEBHOOK_TOKEN=replace-me \
  -v $(pwd)/data:/data \
  ortussolutions/pilotbox
```

Or use the included `docker-compose.yml`:

```bash
docker compose up -d
```

## Option 3: From Source (Development)

```bash
git clone https://github.com/ortus-solutions/pilotbox.git
cd pilotbox
cp .env.example .env
box install
box server start
```
