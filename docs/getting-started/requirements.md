---
title: Requirements
description: Runtime, infrastructure, and credential prerequisites for running PilotBox.
---

# Requirements

## Runtime Options

Choose one of the following ways to run PilotBox:

- **CommandBox + BoxLang**: CommandBox 6+ with BoxLang 1.x (or Java 21+ when running via CommandBox/BoxLang MiniServer)
- **Docker**: Docker Engine 24+ and Docker Compose v2+

## External Services

PilotBox integrates with the following services in your Swarm environment:

| Service | Purpose | Required |
| --- | --- | --- |
| **Prometheus** | Queries node memory usage and top memory-consuming Swarm services per node | Yes |
| **Portainer** | Resolves Swarm service IDs and triggers force-updates (`POST /api/endpoints/{id}/docker/services/{serviceId}/update`) | Yes |
| **Grafana** | Sends alert webhooks to `POST /api/rebalance/grafana` when `REBALANCE_MODE` is `api` or `both` | Optional (for webhook mode) |
| **Slack** | Receives incoming webhook notifications when a service is rebalanced | Optional |

## Prometheus Metrics Expected

PilotBox queries Prometheus for:

1. **Node memory usage percentage** (nodes exceeding `DANGER_MEMORY_THRESHOLD`).
2. **Container memory usage** labeled with `container_label_com_docker_swarm_service_name` (top 5 services per high-memory node).

## Network & Security

- PilotBox must be able to reach `PROMETHEUS_SERVER`, `PORTAINER_URL`, and optionally `SLACK_WEBHOOK_URL`.
- If using Grafana webhooks, Grafana must be able to reach PilotBox on `POST /api/rebalance/grafana`.
- Protect public endpoints with TLS, network policies, and strong random tokens for `REBALANCE_API_TOKEN` and `GRAFANA_WEBHOOK_TOKEN`.
