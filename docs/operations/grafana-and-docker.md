---
title: Grafana, Docker & Testing
description: Configuring Grafana webhooks, Docker Swarm deployments, and running the local E2E test stack.
---

# Grafana, Docker & Testing

## Grafana Webhook Setup

1. Set `REBALANCE_MODE=api` or `REBALANCE_MODE=both`.
2. Set `GRAFANA_WEBHOOK_TOKEN` in the runtime environment.
3. In Grafana, create a **Webhook** contact point pointing to:
   ```text
   https://your-pilotbox-host/api/rebalance/grafana
   ```
4. Add header:
   ```http
   Authorization: Bearer <GRAFANA_WEBHOOK_TOKEN>
   ```
5. Ensure alert rules include the node name in the `instance` or `node` label.

## Local End-to-End Test Stack

Use `docker-compose.test.yml` to spin up PilotBox alongside Prometheus, Grafana (pre-provisioned with an alert rule and webhook contact point), and `mock-swarm` (a mock Prometheus exporter, Portainer API, and Slack webhook receiver):

```bash
docker compose -f docker-compose.test.yml up -d
```

Verify the services:

- PilotBox healthcheck: `curl -fsS http://localhost:8080/healthcheck`
- Cooldowns dashboard: `http://localhost:8080/main/cooldowns`
- Prometheus targets: `http://localhost:9090/targets`
- Grafana UI: `http://localhost:3000` (anonymous Admin enabled)

Inspect mock Portainer/Slack calls:

```bash
curl -sS http://localhost:9100/_mock/history | jq .
```

Tear down when finished:

```bash
docker compose -f docker-compose.test.yml down
```

## Running Unit & Integration Tests

```bash
boxlang check --source app --quiet
boxlang check --source tests/specs --quiet
boxlang check --source packages/pilotbox --quiet
box testbox run
```

## Troubleshooting

- **`401 Unauthorized`**: Verify `REBALANCE_API_TOKEN` or `GRAFANA_WEBHOOK_TOKEN` and restart the server after editing `.env`.
- **`403 Forbidden`**: Ensure `REBALANCE_MODE` is `api` or `both`.
- **Grafana webhook timeout**: Point Grafana to `/api/rebalance/grafana` (async `202 Accepted`), not `/api/rebalance` (synchronous).
- **Cooldowns reset after container restart**: Mount a persistent volume to `/data` and set `COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json`.
