---
title: PilotBox
description: Automated Docker Swarm service rebalancing for ColdBox and BoxLang using Prometheus, Grafana webhooks, and Portainer.
---

# PilotBox

**PilotBox** is a ColdBox application running on [BoxLang](https://boxlang.io) built for **Docker Swarm** clusters. It monitors Swarm node and service memory via Prometheus and automatically rebalances eligible high-memory services through Portainer.

## Operating Modes & Triggers

- **`scheduled`**: PilotBox polls Prometheus every 15 seconds via the ColdBox scheduler.
- **`api`**: Automatic scheduling is disabled; rebalancing requires an external trigger component (such as a **Grafana Alerting** webhook or any monitoring script/automation calling the PilotBox HTTP API).
- **`both`**: Both scheduled checks and external API/Grafana-triggered rebalancing are enabled.

## Architecture

```mermaid
flowchart LR
    P[Prometheus] -->|Node & Service Memory Queries| PB[PilotBox / ColdBox]
    G[Grafana Alerting] -->|Webhook POST /api/rebalance/grafana| PB
    PB -->|Force-update 1 eligible service| PT[Portainer API]
    PB -->|Persist 60m cooldown| CS[CooldownStore JSON]
    PB -->|Optional notification| SL[Slack Webhook]
```

## Quick Start

### Run with CommandBox

```bash
# Install PilotBox
box install pilotbox

# Start PilotBox
box server start
```

### Run as a Container

```bash
docker pull ortussolutions/pilotbox
docker run -p 8080:8080 ortussolutions/pilotbox
```

## Next Steps

- [Requirements](getting-started/requirements.md)
- [Installation](getting-started/installation.md)
- [Configuration](getting-started/configuration.md)
- [API Reference](operations/api-reference.md)
- [Docker Swarm Deployment Guide](operations/docker-swarm-deployment.md)
- [Deployment Examples](operations/deployments.md)
- [Grafana & Docker](operations/grafana-and-docker.md)
