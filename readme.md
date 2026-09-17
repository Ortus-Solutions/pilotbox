# PilotBox

PilotBox is a ColdBox application running on BoxLang that monitors Docker Swarm node memory through Prometheus and can rebalance one eligible service through Portainer.

It supports three operating modes:

- `scheduled`: automatic checks run through the ColdBox scheduler.
- `api`: automatic scheduling is disabled; rebalancing is triggered by API or Grafana webhooks.
- `both`: scheduled checks and API-triggered rebalancing are enabled.

A successful service update records a cooldown and sends a Slack notification when a webhook is configured.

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

For local development:

- BoxLang OS runtime
- CommandBox 6 or newer
- Docker and Docker Compose for container testing
- Access to the private GHCR base/image repositories when building or pulling private images

The application currently uses ColdBox 8, BoxLang, WireBox, LogBox, and TestBox.

## Local development

Install dependencies from the repository root:

```bash
box install
```

Start the application with CommandBox:

```bash
box.old server start
```

The application is normally available at:

```text
http://localhost:8080
```

Useful local commands:

```bash
# Restart after changing .env or application configuration
box.old server restart

# Run the complete test suite
box testbox run

# Inspect the environment loaded by CommandBox
box.old env show

# Check the application health endpoint
curl http://localhost:8080/healthcheck
```

When using the legacy CommandBox installation in this workspace, set the same home explicitly if needed:

```bash
COMMANDBOX_HOME=/home/otisnado/.CommandBox_old box.old server restart
```

Environment changes are loaded at application startup. Restart or reinitialize ColdBox after changing `.env`.

## Configuration

Copy `.env.example` to `.env` for local development. Never commit `.env` or real credentials.

Important settings:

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

A typical API-only local configuration is:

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
COOLDOWN_FILE_PATH=/home/your-user/pilotbox/tmp_cooldowns.json
```

## Rebalance behavior

The service queries Prometheus for nodes whose calculated memory usage exceeds `DANGER_MEMORY_THRESHOLD`.

For each high-memory node it queries the top five services by memory usage. A service is eligible only when:

- It is not in `PILOTBOX_EXCLUDE_TO_REBALANCE`.
- It is not within the 60-minute cooldown window.
- Portainer can resolve the service ID.

The scheduler selects the highest-memory eligible service across the high-memory nodes and updates only one service per cycle.

An API or Grafana request evaluates the requested node and selects one eligible service for that node.

After a successful Portainer update:

1. The service timestamp is written to the cooldown JSON file.
2. A Slack notification is sent when `SLACK_WEBHOOK_URL` is configured.
3. Portainer warnings are retained in the result and notification.

## HTTP API

The API is exposed by `app/handlers/Api.bx` and routed in `app/config/Router.bx`.

### Health check

```http
GET /healthcheck
```

Example:

```bash
curl http://localhost:8080/healthcheck
```

### Get cooldowns

```http
GET /api/rebalance/cooldowns
X-API-Key: <REBALANCE_API_TOKEN>
```

Example:

```bash
curl \
  -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
  http://localhost:8080/api/rebalance/cooldowns
```

The response contains each service, its last update, cooldown expiry, remaining minutes, and status.

### Synchronous node rebalance

```http
POST /api/rebalance
X-API-Key: <REBALANCE_API_TOKEN>
Content-Type: application/json
```

Request body:

```json
{
  "instance": "swarm3"
}
```

`node` is also accepted instead of `instance`.

Example:

```bash
curl -i -X POST \
  -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"instance":"swarm3"}' \
  http://localhost:8080/api/rebalance
```

This endpoint waits for the rebalance result. It returns `200` on success, `409` when no service can be rebalanced, `400` for an invalid request, and `403` when API mode is disabled.

### Grafana webhook rebalance

```http
POST /api/rebalance/grafana
Authorization: Bearer <GRAFANA_WEBHOOK_TOKEN>
Content-Type: application/json
```

`X-Grafana-Token`, `X-Webhook-Token`, and `X-API-Key` are also accepted for compatibility with local CommandBox and webhook configurations.

Grafana payload example:

```json
{
  "status": "firing",
  "alerts": [
    {
      "status": "firing",
      "labels": {
        "alertname": "NodeHighMemory",
        "instance": "swarm1"
      }
    },
    {
      "status": "firing",
      "labels": {
        "alertname": "NodeHighMemory",
        "instance": "swarm2"
      },
      "annotations": {
        "summary": "Node memory is above threshold"
      }
    }
  ]
}
```

Example:

```bash
curl -i -X POST \
  -H "Authorization: Bearer ${GRAFANA_WEBHOOK_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "status":"firing",
    "alerts":[
      {"status":"firing","labels":{"alertname":"NodeHighMemory","instance":"swarm1"}},
      {"status":"firing","labels":{"alertname":"NodeHighMemory","instance":"swarm2"}}
    ]
  }' \
  http://localhost:8080/api/rebalance/grafana
```

Grafana requests are asynchronous. The endpoint queues one background job per unique firing node and returns `202 Accepted` immediately so Grafana does not hit its webhook timeout. Resolved alerts are ignored.

Expected acknowledgment:

```json
{
  "error": false,
  "message": "Grafana rebalance accepted for asynchronous processing.",
  "data": {
    "queuedNodes": ["swarm1", "swarm2"]
  }
}
```

For a grouped Grafana notification, check the application logs for a separate entry for every queued node:

```text
[api] Rebalance requested node=swarm1 sourceIp=...
[api] Rebalance requested node=swarm2 sourceIp=...
```

Each request is followed by a node-specific `Rebalance completed` or `Rebalance skipped` entry. After confirming grouped delivery, restore the Grafana rule expression and its normal `for` duration before returning it to production.

## Grafana setup

1. Set `REBALANCE_MODE=api` or `REBALANCE_MODE=both`.
2. Set `GRAFANA_WEBHOOK_TOKEN` in the runtime environment.
3. Create a Grafana contact point of type Webhook.
4. Use:

```text
https://your-pilotbox-host/api/rebalance/grafana
```

5. Send the token as:

```http
Authorization: Bearer <GRAFANA_WEBHOOK_TOKEN>
```

6. Configure the alert labels so the node is available as `instance` or `node`.

Grafana must be able to reach the PilotBox URL from its network. The webhook is authenticated but should still be protected by network policy, TLS, and rate limiting at the ingress layer.

## Scheduled task

The scheduled task is configured in `app/config/Scheduler.bx` and runs every 15 seconds when the mode is `scheduled` or `both`.

```text
REBALANCE_MODE=scheduled
```

The scheduler is not registered when the mode is `api`. The service also checks the mode internally as a second guard.

Logs include source markers:

```text
[scheduler] Starting automatic swarm metrics check.
[api] Rebalance requested node=swarm3 sourceIp=...
[api] Rebalance completed node=swarm3 service=... success=true durationMs=...
```

## Cooldown persistence

Cooldown timestamps are stored as a service-to-ISO-timestamp JSON map:

```json
{
  "www-example_app": "2026-09-10T04:01:22"
}
```

The default cooldown is 60 minutes. In containers, use the shared Swarm host path:

```text
/opt/shared-data/docker-stacks/ops-pilotbox/data:/data
```

The application writes:

```text
/data/rebalance_cooldowns.json
```

The shared directory must exist on every Swarm node where the service can run:

```bash
mkdir -p /opt/shared-data/docker-stacks/ops-pilotbox/data
```

The JSON file is suitable for a single active scheduler. For multiple application replicas, replace it with a shared database or distributed cache with locking.

## Docker image

The application image is built from:

```text
ghcr.io/ortus-solutions-private/ortuscloud-engine-docker:v7.20.0-boxlang
```

The image follows the base image application layout:

```text
/application
```

The CI Dockerfile is:

```text
.github/build/Dockerfile
```

Build the snapshot image locally:

```bash
docker build \
  --file .github/build/Dockerfile \
  --tag ghcr.io/ortus-solutions-private/ops-pilotbox/app:snapshot \
  .
```

Push it to GHCR:

```bash
docker push ghcr.io/ortus-solutions-private/ops-pilotbox/app:snapshot
```

The GHCR token must have permission to push to the private package.

Use a specific immutable tag for production instead of reusing `snapshot`:

```text
ghcr.io/ortus-solutions-private/ops-pilotbox/app:2026-09-10-001
```

## Container deployments

Compose files consume a prebuilt image. They do not build the image.

- `.github/build/env/staging/docker-compose.yml`
- `.github/build/env/production/docker-compose.yml`
- `docker-compose.yml` for local development

Override the image tag with:

```bash
PILOTBOX_IMAGE=ghcr.io/ortus-solutions-private/ops-pilotbox/app:snapshot
```

Deploy staging:

```bash
export PROMETHEUS_SERVER=https://prometheus.example/api/v1/query
export PORTAINER_URL=https://portainer.example
export PORTAINER_TOKEN=replace-me
export REBALANCE_API_TOKEN=replace-me
export GRAFANA_WEBHOOK_TOKEN=replace-me

PILOTBOX_IMAGE=ghcr.io/ortus-solutions-private/ops-pilotbox/app:snapshot \
docker compose \
  -f .github/build/env/staging/docker-compose.yml \
  up -d
```

Deploy production:

```bash
PILOTBOX_IMAGE=ghcr.io/ortus-solutions-private/ops-pilotbox/app:2026-09-10-001 \
docker compose \
  -f .github/build/env/production/docker-compose.yml \
  up -d
```

Pull the image before starting:

```bash
docker compose -f .github/build/env/staging/docker-compose.yml pull
```

Inspect logs:

```bash
docker compose -f .github/build/env/staging/docker-compose.yml logs -f pilotbox
```

The image exposes port `8080`. The Compose files may map it to a different host port, such as `62002` for staging or `62006` for production.

## Build configuration

Environment-specific files live under:

```text
.github/build/env/
├── staging/
│   ├── .boxlang.json
│   ├── docker-compose.yml
│   └── server.json
└── production/
    ├── .boxlang.json
    ├── docker-compose.yml
    └── server.json
```

The environment Compose files mount their `server.json` and `.boxlang.json` into the image application directory. Keep the application directory consistent with the base image: `/application`.

## Testing

Run all tests:

```bash
box testbox run
```

The repository includes integration and unit bundles under `tests/specs`:

- `tests/specs/integration/MainSpec.bx`
- `tests/specs/unit/CooldownStoreSpec.bx`
- `tests/specs/unit/PortainerClientSpec.bx`
- `tests/specs/unit/PrometheusServiceSpec.bx`
- `tests/specs/unit/SlackNotifierSpec.bx`

Run a focused bundle when debugging:

```bash
box testbox run bundles=tests.specs.unit.CooldownStoreSpec
```

## Documentation

The project uses BxSites as the documentation portal. It combines Markdown guides with generated ColdBox and DocBox API reference pages.

Install the documentation modules:

```bash
box install
install-bx-module bx-sites
install-bx-module bx-docbox

# Make the installed BoxLang CLI modules available to the shell
export PATH="$HOME/.boxlang/bin:$PATH"
```

The site configuration is in `bxsites.yaml`. Content lives under `docs/`, and generated output is written to `site/`.

Build and serve the documentation:

```bash
bxSites coldbox --appRoot=app
bxSites docbox \
  --mappings:models=app/models \
  --projectTitle="PilotBox API" \
  --pagePathPrefix=api/docbox \
  --tags=api,docbox
bxSites build
bxSites serve
```

Or use the project scripts:

```bash
box run-script docs:build
box run-script docs:serve
box run-script docs:doctor
box run-script docs:audit
```

The site includes:

- Handwritten local-development, configuration, Docker, rebalancing, Grafana, cooldown, and troubleshooting guides.
- `bxSites coldbox` output for routes, handlers, models, modules, and scheduler configuration.
- `bxSites docbox` output for the documented service classes under `app/models`.
- Static search, Markdown extensions, MCP index output, and a responsive Bootstrap theme.

The generated site is not committed. Open the local preview at the URL printed by `bxSites serve`.

For direct DocBox output without BxSites, the service classes contain DocBox annotations. Generate standalone HTML documentation with:

```bash
install-bx-module bx-docbox
boxlang module:docbox \
  --source=./app/models \
  --mapping=models \
  --output-dir=./docs/api \
  --project-title="PilotBox Rebalancing Services" \
  --theme=default
```

Open the generated docs:

```bash
xdg-open docs/api/index.html
```

Or serve them locally:

```bash
python3 -m http.server 9000 --directory docs/api
```

## Troubleshooting

### API returns 401

Check that the request uses the correct token and that the application was restarted after changing `.env`:

```bash
box.old server restart
```

Standard API request:

```http
X-API-Key: <REBALANCE_API_TOKEN>
```

Grafana request:

```http
Authorization: Bearer <GRAFANA_WEBHOOK_TOKEN>
```

The Grafana endpoint also accepts `X-Grafana-Token`, `X-Webhook-Token`, and `X-API-Key`.

### API returns 403

Check `REBALANCE_MODE`. API and Grafana requests require:

```text
REBALANCE_MODE=api
```

or:

```text
REBALANCE_MODE=both
```

### Grafana reports a webhook timeout

The Grafana endpoint must be:

```text
POST /api/rebalance/grafana
```

It should return `202 Accepted` immediately. Do not use the synchronous `/api/rebalance` endpoint for Grafana alerts.

### Container fails with a BoxLang mapping or class resolver error

Confirm that the image uses `/application`, not `/app`:

```bash
docker run --rm <image> sh -c 'pwd; ls -la /application'
```

The warm base image expects the application in `/application`.

### Container fails with `ConsoleAppender` not found

Do not restore custom ColdBox LogBox appender classes unless they are present in the exact ColdBox dependency installed in the image. The application uses the base image and ColdBox default logging configuration.

### Cooldown data disappears

Confirm that `/data` is mounted to the shared host path:

```text
/opt/shared-data/docker-stacks/ops-pilotbox/data:/data
```

The directory must exist on every Swarm node.

## Security notes

- Never commit `.env`, Portainer tokens, Grafana tokens, or Slack webhook URLs.
- Rotate credentials that have appeared in shell history, logs, screenshots, or chat.
- Use HTTPS for public API and Grafana webhook traffic.
- Restrict the webhook endpoint at the network or ingress layer where possible.
- Keep the Grafana token separate from the Portainer and standard API tokens.
- Use immutable image tags in production.
- Do not expose the cooldown dashboard or API publicly without authentication.
- The rebalance operation can restart production services; keep `REBALANCE_MODE=api` until Grafana integration is verified.

## License and ownership

This project is an internal PilotBox service built with ColdBox and BoxLang. Refer to the repository and organization policies for deployment, credentials, and operational ownership.
