---
title: API Reference
description: HTTP endpoints, authentication headers, request payloads, and response codes.
---

# API Reference

All API routes are defined in `app/config/Router.bx` and handled by `app/handlers/Api.bx`.

## Authentication

- **Standard API endpoints** (`/api/rebalance/*`): Send `X-API-Key: <REBALANCE_API_TOKEN>` or `Authorization: Bearer <REBALANCE_API_TOKEN>`.
- **Grafana webhook** (`/api/rebalance/grafana`): Send `Authorization: Bearer <GRAFANA_WEBHOOK_TOKEN>` (also accepts `X-Grafana-Token`, `X-Webhook-Token`, or `X-API-Key`).

Missing or invalid tokens return `401 Unauthorized`. Requests when `REBALANCE_MODE=scheduled` return `403 Forbidden`.

---

## `GET /healthcheck`

Unauthenticated liveness check.

```bash
curl http://localhost:8080/healthcheck
```

Returns `200 OK` with `"Ok!"`.

---

## `GET /api/rebalance/cooldowns`

Returns all recorded service cooldowns with expiry timestamps and remaining minutes.

```bash
curl \
  -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
  http://localhost:8080/api/rebalance/cooldowns
```

Response (`200 OK`):

```json
{
  "error": false,
  "data": [
    {
      "service": "my-stack_api",
      "lastRebalance": "2026-09-10T04:01:22",
      "expiresAt": "2026-09-10T05:01:22",
      "remainingMinutes": 42,
      "active": true,
      "invalid": false
    }
  ]
}
```

---

## `POST /api/rebalance`

Synchronously evaluates a specific Swarm node and rebalances one eligible service.

Request body:

```json
{
  "instance": "swarm3"
}
```

(`node` is also accepted instead of `instance`.)

```bash
curl -i -X POST \
  -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"instance":"swarm3"}' \
  http://localhost:8080/api/rebalance
```

Status codes:

- `200 OK` — Service rebalanced
- `400 Bad Request` — Missing or invalid `instance`/`node` identifier (`^[a-zA-Z0-9._:-]+$`)
- `401 Unauthorized` — Invalid or missing token
- `403 Forbidden` — API mode disabled (`REBALANCE_MODE=scheduled`)
- `409 Conflict` — No eligible service could be rebalanced

---

## `POST /api/rebalance/check`

Triggers a cluster-wide Prometheus check without Grafana. Supports synchronous execution (default) or asynchronous execution (`"async": true`).

```bash
curl -i -X POST \
  -H "X-API-Key: ${REBALANCE_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"async": false}' \
  http://localhost:8080/api/rebalance/check
```

Status codes:

- `200 OK` — Synchronous check completed
- `202 Accepted` — Asynchronous check queued (`{"async": true}`)
- `400 Bad Request` — Invalid `instance`/`node` identifier (`^[a-zA-Z0-9._:-]+$`)
- `401 Unauthorized` / `403 Forbidden` — Auth or mode failure

---

## `POST /api/rebalance/grafana`

Asynchronous webhook endpoint for Grafana Alerting. Queues one background rebalance job per unique `firing` alert node (`labels.instance` or `labels.node`) and returns `202 Accepted` immediately so Grafana does not time out. `resolved` alerts are ignored.

```bash
curl -i -X POST \
  -H "Authorization: Bearer ${GRAFANA_WEBHOOK_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "firing",
    "alerts": [
      {"status": "firing", "labels": {"alertname": "NodeHighMemory", "instance": "swarm1"}},
      {"status": "firing", "labels": {"alertname": "NodeHighMemory", "instance": "swarm2"}}
    ]
  }' \
  http://localhost:8080/api/rebalance/grafana
```

Response (`202 Accepted`):

```json
{
  "error": false,
  "message": "Grafana rebalance accepted for asynchronous processing.",
  "data": {
    "queuedNodes": ["swarm1", "swarm2"]
  }
}
```
