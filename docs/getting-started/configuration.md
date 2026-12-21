---
title: Configuration
description: Environment variables, operating modes, exclusions, and cooldown persistence.
---

# Configuration

PilotBox reads configuration from environment variables (or `.env` in local CommandBox development). Restart or reinitialize ColdBox after changing `.env`.

## Environment Variables

| Setting | Description | Default | Example |
| --- | --- | --- | --- |
| `APPNAME` | ColdBox application name | `Your app name here` | `PilotBox` |
| `ENVIRONMENT` | ColdBox environment profile | `production` | `development`, `staging`, `production` |
| `BOXLANG_DEBUG` | Enables BoxLang debug output | `false` | `true` or `false` |
| `REBALANCE_MODE` | Trigger mode (`scheduled`, `api`, or `both`) | `scheduled` | `api` |
| `PROMETHEUS_SERVER` | Prometheus instant-query endpoint | `""` | `https://prometheus.example/api/v1/query` |
| `DANGER_MEMORY_THRESHOLD` | Node memory usage percentage threshold | `65` | `70` |
| `PILOTBOX_EXCLUDE_TO_REBALANCE` | Comma-separated Swarm service names to skip | `""` | `redis,monitoring_prometheus` |
| `PORTAINER_URL` | Portainer base URL | `""` | `https://portainer.example` |
| `PORTAINER_ENDPOINT_ID` | Portainer Docker Swarm endpoint ID | `5` | `5` |
| `PORTAINER_TOKEN` | Portainer API access token | `""` | secret |
| `REBALANCE_API_TOKEN` | Bearer / `X-API-Key` token for standard API routes | `""` | secret |
| `GRAFANA_WEBHOOK_TOKEN` | Token for Grafana alert webhook requests | `""` | secret |
| `SLACK_WEBHOOK_URL` | Optional Slack incoming webhook URL | `""` | secret URL |
| `COOLDOWN_FILE_PATH` | Path to the JSON cooldown state file (outside `/public`) | `/app/logs/rebalance_cooldowns.json` | `/data/rebalance_cooldowns.json` |
| `REBALANCE_DRY_RUN` | Log candidate selection without calling Portainer | `false` | `true` or `false` |
| `COOLDOWN_MINUTES` | Cooldown window in minutes after a rebalance | `60` | `60` |
| `SCHEDULE_INTERVAL_SECONDS` | Scheduler interval in seconds (`scheduled`/`both` modes) | `15` | `15` |
| `COLDBOX_REINIT_PASSWORD` | Password required for `?fwreinit=true` (random in `production` if unset) | `""` | secret |
| `PILOTBOX_ALLOWED_HOSTS` | Comma-separated `Host` header allowlist (`cbsecurity`) | `localhost,localhost:8080,localhost:8081,127.0.0.1,127.0.0.1:8080,127.0.0.1:8081` | `localhost:8080,pilotbox:8080,pilotbox.example.com` |
| `PILOTBOX_UI_USER` | UI login username for `/main/cooldowns` (`cbsecurity`) | `admin` | `admin` |
| `PILOTBOX_UI_PASSWORD` | UI login password (optional in dev; `/main/cooldowns` fails closed in `production` when unset) | `""` | secret |
| `REDIS_HOST` | Optional Redis host (enables Redis cooldowns when set) | `""` | `redis` |
| `REDIS_PORT` | Redis server port | `6379` | `6379` |
| `REDIS_PASSWORD` | Optional Redis password | `""` | secret |
| `REDIS_DATABASE` | Redis database index | `0` | `0` |
| `REDIS_USE_SSL` | Enable TLS for Redis | `false` | `true` or `false` |

## Example `.env` (API Mode)

```dotenv
APPNAME=PilotBox
ENVIRONMENT=development
BOXLANG_DEBUG=true
REBALANCE_MODE=api
PROMETHEUS_SERVER=https://metrics.example/prometheus/api/v1/query
DANGER_MEMORY_THRESHOLD=65
PILOTBOX_EXCLUDE_TO_REBALANCE=redis,monitoring_prometheus
PORTAINER_URL=https://portainer.example
PORTAINER_ENDPOINT_ID=5
PORTAINER_TOKEN=replace-me
REBALANCE_API_TOKEN=replace-me
GRAFANA_WEBHOOK_TOKEN=replace-me
SLACK_WEBHOOK_URL=
COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json
```

## Rebalance Eligibility & Fallback

For each high-memory node, PilotBox queries the top 5 services by memory usage. A candidate service is eligible only when:

1. It is not listed in `PILOTBOX_EXCLUDE_TO_REBALANCE`.
2. It is not inside its 60-minute cooldown window.
3. Portainer can resolve its Swarm service ID.

If the top candidate is excluded, in cooldown, missing in Portainer, or fails to update, PilotBox falls back through up to 5 candidates per cycle and updates at most **one** service.

## Cooldown Persistence

Cooldowns are stored as a JSON map of service name to ISO-8601 timestamp:

```json
{
  "my-stack_api": "2026-09-10T04:01:22"
}
```

In containers, mount a persistent volume at `/data` and set `COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json`.
