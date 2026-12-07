# Self-Healing Docker Swarm Nodes with PilotBox, BoxLang, Prometheus, Grafana, and Portainer

Managing a Docker Swarm cluster in production often means dealing with one persistent headache: a single noisy node creeping toward memory exhaustion while other nodes sit with plenty of headroom. Manual `docker service update --force` commands work at 2 PM, not at 3 AM.

**PilotBox** is an open-source ColdBox application and module built on **BoxLang** that automates Docker Swarm service rebalancing using the observability stack you already run: **Prometheus**, **Grafana**, **Portainer**, and **Slack**.

---

## How PilotBox Works

PilotBox supports two complementary triggers (configurable via `REBALANCE_MODE=scheduled|api|both`):

1. **Scheduled Polling (`scheduled`)**: A ColdBox scheduled task queries Prometheus every 15 seconds for nodes exceeding `DANGER_MEMORY_THRESHOLD`.
2. **Grafana Alerting Webhooks (`api`)**: Grafana fires a webhook to `POST /api/rebalance/grafana` as soon as a node alert triggers. PilotBox immediately responds `202 Accepted` and processes each distinct firing node asynchronously on BoxLang's `io-tasks` executor.

When a node is overloaded, PilotBox:
1. Queries Prometheus for the **top 5 memory-consuming Swarm services** on that node, sorted descending.
2. Filters out protected services (`PILOTBOX_EXCLUDE_TO_REBALANCE`) and services still inside their **60-minute cooldown window**.
3. **Falls back cleanly up to 5 candidates**: if the #1 consumer is excluded, in cooldown, missing in Portainer, or fails to update, PilotBox automatically moves to the #2, #3, #4, or #5 service—stopping at 5 to prevent runaway loops.
4. Calls Portainer's `forceupdateservice` endpoint, records the cooldown, and posts a summary to Slack.

---

## Testing Everything Locally with Docker Compose

You don't need a multi-node production Swarm cluster to test PilotBox. The repository includes `docker-compose.test.yml`, which spins up:

- **PilotBox** (`http://localhost:8080`)
- **Prometheus** (`http://localhost:9090`)
- **Grafana** (`http://localhost:3000`) pre-provisioned with a Prometheus datasource, a high-memory alert rule, and a webhook contact point
- **mock-swarm** (`http://localhost:9100`) simulating node/container metrics, Portainer service lookups/updates (including a failing top candidate to exercise the fallback), and Slack webhooks

```bash
docker compose -f docker-compose.test.yml up -d
```

Within seconds, you can watch Grafana fire an alert, PilotBox fall back past an excluded service and a failing service, force-update `svc_api_worker`, and record the cooldown at `http://localhost:8080/main/cooldowns`.

---

## Install as a ColdBox Module (`box install pilotbox`)

Want to embed PilotBox directly into an existing ColdBox application—just like ContentBox or any ForgeBox module? PilotBox is packaged as a ColdBox module under `packages/pilotbox`:

```bash
box install pilotbox
```

Then configure it in `config/Coldbox.bx`:

```boxlang
variables.moduleSettings = {
    pilotbox : {
        prometheusServer      : getSystemSetting( "PROMETHEUS_SERVER", "" ),
        dangerMemoryThreshold : 65,
        rebalanceMode         : "both",
        excludedServices      : "redis,stachebox_elasticsearch,monitoring_prometheus",
        portainerUrl          : getSystemSetting( "PORTAINER_URL", "" ),
        portainerEndpointId   : 5,
        portainerToken        : getSystemSetting( "PORTAINER_TOKEN", "" ),
        apiToken              : getSystemSetting( "REBALANCE_API_TOKEN", "" ),
        grafanaWebhookToken   : getSystemSetting( "GRAFANA_WEBHOOK_TOKEN", "" ),
        slackWebhookUrl       : getSystemSetting( "SLACK_WEBHOOK_URL", "" )
    }
};
```

Your app immediately gains `/pilotbox/cooldowns`, `/pilotbox/api/rebalance/grafana`, `/pilotbox/api/rebalance`, and `/pilotbox/api/rebalance/cooldowns`.

---

## What's Next

Check out the full [Release & Validation Checklist](./release-checklist.md) and run the TestBox suite to verify your environment before deploying to production.
