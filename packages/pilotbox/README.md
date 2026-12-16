# PilotBox ColdBox Module

Automated Docker Swarm service rebalancing for ColdBox / BoxLang applications via Prometheus metrics, Grafana alerting webhooks, Portainer force-updates, and Slack notifications.

## Installation

```bash
box install cbpilotbox
```

## Configuration

Configure PilotBox in your host application's `config/Coldbox.bx` under `moduleSettings.pilotbox` (or via environment variables):

```boxlang
variables.moduleSettings = {
    pilotbox : {
        prometheusServer      : getSystemSetting( "PROMETHEUS_SERVER", "http://prometheus:9090/api/v1/query" ),
        dangerMemoryThreshold : 65,
        rebalanceMode         : "both", // scheduled | api | both
        excludedServices      : "redis,stachebox_elasticsearch,monitoring_prometheus",
        portainerUrl          : getSystemSetting( "PORTAINER_URL", "" ),
        portainerEndpointId   : 5,
        portainerToken        : getSystemSetting( "PORTAINER_TOKEN", "" ),
        apiToken              : getSystemSetting( "REBALANCE_API_TOKEN", "" ),
        grafanaWebhookToken   : getSystemSetting( "GRAFANA_WEBHOOK_TOKEN", "" ),
        slackWebhookUrl       : getSystemSetting( "SLACK_WEBHOOK_URL", "" ),
        cooldownFilePath      : expandPath( "./rebalance_cooldowns.json" ),
        cooldownMinutes       : 60,
        maxFallbackServices   : 5
    }
};
```

## Endpoints

Mounted under `/pilotbox` by default:

- `GET  /pilotbox/cooldowns` — Cooldown & configuration dashboard
- `GET  /pilotbox/api/rebalance/cooldowns` — JSON cooldown status (`X-API-Key` or `Authorization: Bearer`)
- `POST /pilotbox/api/rebalance/check` — General cluster-wide (or node-specific) rebalance check without Grafana (`X-API-Key` or `Authorization: Bearer`)
- `POST /pilotbox/api/rebalance` — Trigger rebalance for a specific node (`X-API-Key` or `Authorization: Bearer`)
- `POST /pilotbox/api/rebalance/grafana` — Grafana alerting webhook (`Authorization: Bearer <token>`)
- `GET  /pilotbox/healthcheck` — Module health check
