# PilotBox

PilotBox is a ColdBox application running on [BoxLang](https://boxlang.io) built for **Docker Swarm** clusters. It monitors Swarm node and service memory through Prometheus and rebalances eligible high-memory services through Portainer.

It supports three operating modes:

- `scheduled`: automatic checks run every 15 seconds through the ColdBox scheduler.
- `api`: automatic scheduling is disabled; an external trigger component—such as a **Grafana Alerting** webhook or any automation/script reaching the PilotBox API—is required to trigger rebalancing.
- `both`: scheduled checks and external API/Grafana-triggered rebalancing are enabled.

A successful service update records a 60-minute cooldown and sends a Slack notification when `SLACK_WEBHOOK_URL` is configured.

## Quick Start

### Install and Run with CommandBox

```bash
# Install PilotBox
box install pilotbox

# Run PilotBox
box server start
```

### Run as a Container

```bash
docker pull ortussolutions/pilotbox
docker run -p 8080:8080 ortussolutions/pilotbox
```

Or with Docker Compose:

```bash
docker compose up -d
```

Verify the server is running:

```bash
curl http://localhost:8080/healthcheck
```

---

## Architecture

```text
Prometheus
    |
    | node memory and service memory queries
    v
PilotBox / ColdBox
    |
    +-- PrometheusService
    |     +-- selects one highest-memory eligible service
    |     +-- applies exclusions and cooldowns
    |     +-- coordinates the update workflow
    |
    +-- PortainerClient ---- force-updates one Swarm service
    +-- CooldownStore ------ persists service timestamps
    +-- SlackNotifier ------ reports successful updates
```

Main application services:

- `app/models/PrometheusService.bx`: Prometheus queries, candidate selection, trigger modes, and orchestration.
- `app/models/PortainerClient.bx`: Portainer service lookup and force-update requests.
- `app/models/CooldownStore.bx`: JSON cooldown persistence and eligibility checks.
- `app/models/SlackNotifier.bx`: optional Slack incoming-webhook notifications.
- `app/handlers/Api.bx`: authenticated cooldown and rebalance endpoints.
- `app/config/Scheduler.bx`: scheduled task registration.
- `app/config/Coldbox.bx`: application settings and ColdBox configuration.
- `app/config/Router.bx`: HTTP routes.

## Requirements

- **CommandBox / BoxLang**: CommandBox 6+ with BoxLang 1.x (Java 21+)
- **Docker**: Docker Engine 24+ and Docker Compose v2+ (for container runs and E2E tests)
- **External services**: Prometheus, Portainer API access, and optionally Grafana Alerting + Slack incoming webhooks

See [docs/getting-started/requirements.md](docs/getting-started/requirements.md) for details.

## Configuration

Copy `.env.example` to `.env` for local development. Never commit `.env` or real credentials.

| Setting | Description | Example |
| --- | --- | --- |
| `APPNAME` | ColdBox application name | `PilotBox` |
| `ENVIRONMENT` | ColdBox environment profile | `development`, `staging`, `production` |
| `BOXLANG_DEBUG` | BoxLang debug mode | `true` or `false` |
| `REBALANCE_MODE` | Trigger mode | `scheduled`, `api`, or `both` |
| `PROMETHEUS_SERVER` | Prometheus query endpoint | `https://prometheus.example/api/v1/query` |
| `DANGER_MEMORY_THRESHOLD` | Node memory percentage threshold | `65` |
| `PILOTBOX_EXCLUDE_TO_REBALANCE` | Comma-separated service exclusions | `redis,monitoring_prometheus` |
| `PORTAINER_URL` | Portainer base URL | `https://portainer.example` |
| `PORTAINER_ENDPOINT_ID` | Portainer Docker endpoint ID | `5` |
| `PORTAINER_TOKEN` | Portainer API token | secret |
| `REBALANCE_API_TOKEN` | Token for the standard API | secret |
| `GRAFANA_WEBHOOK_TOKEN` | Token for Grafana webhook requests | secret |
| `SLACK_WEBHOOK_URL` | Optional Slack incoming webhook | secret URL |
| `COOLDOWN_FILE_PATH` | Cooldown JSON path | `/data/rebalance_cooldowns.json` |
| `REBALANCE_DRY_RUN` | Log candidate selection without updating Portainer | `false` |
| `COOLDOWN_MINUTES` | Cooldown window in minutes | `60` |
| `SCHEDULE_INTERVAL_SECONDS` | Scheduler interval in seconds | `15` |
| `COLDBOX_REINIT_PASSWORD` | Password for `?fwreinit=true` (auto-generated in `production` if unset) | secret |
| `PILOTBOX_ALLOWED_HOSTS` | Comma-separated `Host` header allowlist (`cbsecurity`) | `localhost:8080,pilotbox:8080` |
| `PILOTBOX_UI_USER` / `PILOTBOX_UI_PASSWORD` | UI auth for `/main/cooldowns` (`cbsecurity`; fails closed in `production` if unset) | `admin` / secret |
| `REDIS_HOST` / `REDIS_PORT` | Optional Redis host/port (enabled when `REDIS_HOST` is set) | `127.0.0.1` / `6379` |

Restart or reinitialize ColdBox after changing `.env`:

```bash
box server restart
```

## HTTP API

| Endpoint | Method | Auth | Description |
| --- | --- | --- | --- |
| `/healthcheck` | `GET` | None | Liveness check (`Ok!`) |
| `/api/rebalance/cooldowns` | `GET` | `X-API-Key` or `Bearer` (`REBALANCE_API_TOKEN`) | List active/expired service cooldowns |
| `/api/rebalance` | `POST` | `X-API-Key` or `Bearer` (`REBALANCE_API_TOKEN`) | Synchronously rebalance one eligible service on `instance`/`node` |
| `/api/rebalance/check` | `POST` | `X-API-Key` or `Bearer` (`REBALANCE_API_TOKEN`) | Trigger cluster-wide Prometheus check (`async: true/false`) |
| `/api/rebalance/grafana` | `POST` | `Bearer` (`GRAFANA_WEBHOOK_TOKEN`) | Asynchronous Grafana alert webhook (`202 Accepted`) |

Full payload examples and status codes are documented in [docs/operations/api-reference.md](docs/operations/api-reference.md).

## Testing

Run the syntax check and TestBox suite:

```bash
boxlang check --source app --quiet
boxlang check --source tests/specs --quiet
box install
box testbox run
```

Run the local Docker Compose end-to-end stack (PilotBox + Prometheus + Grafana + `mock-swarm`):

```bash
docker compose -f docker-compose.test.yml up -d
```

See [docs/operations/grafana-and-docker.md](docs/operations/grafana-and-docker.md) and [docs/release-checklist.md](docs/release-checklist.md) for verification steps.

## Documentation

Markdown documentation lives in `docs/` and is built with [bx-sites](https://forgebox.io/view/bx-sites) via `bxsites.yaml`:

```bash
box run-script docs:build
box run-script docs:serve
```

Guides & Resources:

- [Overview](docs/index.md)
- [Video Demos](docs/demos.md)
- [Launch Blog Post](docs/blog/posts/introducing-pilotbox.md)
- [Requirements](docs/getting-started/requirements.md)
- [Installation](docs/getting-started/installation.md)
- [Configuration](docs/getting-started/configuration.md)
- [API Reference](docs/operations/api-reference.md)
- [Docker Swarm Deployment Guide](docs/operations/docker-swarm-deployment.md)
- [Deployment Examples](docs/operations/deployments.md)
- [Grafana, Docker & Testing](docs/operations/grafana-and-docker.md)

## Docker Build

Build the image locally using the public `ortussolutions/commandbox:jre21-ocengine` base image:

```bash
docker build -t ortussolutions/pilotbox .
```

## Contributing & Changelog

- [Contributing Guidelines](CONTRIBUTING.md)
- [Changelog](changelog.md)
- [Security Policy](.github/SECURITY.md)

## License

PilotBox is open-source software licensed under the [Apache License, Version 2.0](LICENSE).
