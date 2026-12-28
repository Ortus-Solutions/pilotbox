---
title: Introducing PilotBox — Automated Docker Swarm Rebalancing for ColdBox & BoxLang
description: How PilotBox pairs Prometheus, Grafana Alerting webhooks, and Portainer to keep Docker Swarm nodes balanced automatically without manual restarts or thrashing.
date: 2026-12-28
authors: [otisnado]
categories: [Releases, Docker Swarm]
tags: [pilotbox, boxlang, coldbox, docker-swarm, prometheus, grafana, portainer]
draft: false
---

**PilotBox** is an open-source ColdBox application running on [BoxLang](https://boxlang.io) built to solve a recurring operations problem in **Docker Swarm** clusters: one runaway or memory-heavy service gradually starves a Swarm node while peer nodes sit with plenty of headroom—forcing engineers to wake up, inspect Prometheus, log into Portainer, and manually force-update services one by one.

PilotBox automates that entire loop safely with **scheduled monitoring**, **Grafana Alerting webhooks**, **exclusion rules**, **5-service fallback**, and **per-service cooldowns**.

<!-- more -->

<div class="my-4">
  <video controls preload="metadata" playsinline style="width: 100%; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: #070d16;">
    <source src="../../assets/videos/pilotbox-trailer.mp4" type="video/mp4">
    <source src="../../assets/videos/pilotbox-trailer.webm" type="video/webm">
    Your browser does not support embedded HTML5 video. Watch or download the <a href="../../assets/videos/pilotbox-trailer.mp4">PilotBox trailer MP4</a>.
  </video>
</div>

## Why Automated Rebalancing Needs Guardrails

Blindly restarting containers the moment a threshold trips causes thrashing—especially if you bounce stateful databases or keep restarting the exact same service every 15 seconds. PilotBox avoids those failure modes by design:

1. **One service per cycle**: For each high-memory node above `DANGER_MEMORY_THRESHOLD`, PilotBox queries Prometheus for the top 5 Swarm services (`container_label_com_docker_swarm_service_name`) sorted by memory usage and rebalances **at most one** eligible service per evaluation.
2. **Exclusions & 5-candidate fallback**: Critical stateful workloads (like `redis`, `monitoring_prometheus`, or `pilotbox_pilotbox` itself) stay protected via `PILOTBOX_EXCLUDE_TO_REBALANCE`. If the top candidate is excluded, in cooldown, missing in Portainer, or fails to update, PilotBox automatically falls back through the next candidate.
3. **60-minute cooldown window**: Every successful force-update through Portainer records a timestamp in `CooldownStore` (persisted JSON or optional Redis-backed CacheBox) and suppresses duplicate updates during `COOLDOWN_MINUTES`.
4. **Optional Slack & live operations dashboard**: Teams get immediate visibility via `SLACK_WEBHOOK_URL` and the authenticated `/main/cooldowns` UI.

## Three Operating Modes for Every Cluster

| Mode | Behavior | Best For |
| --- | --- | --- |
| `scheduled` | ColdBox Scheduler evaluates cluster memory every `SCHEDULE_INTERVAL_SECONDS` (default `15s`) | Standalone automation with only Prometheus + Portainer |
| `api` | Scheduler paused; rebalancing fires only from external triggers (Grafana Alerting webhooks or HTTP API calls) | Production clusters with existing Grafana alert rules |
| `both` | Scheduled safety polling plus instant Grafana webhooks and on-demand API endpoints | Defense-in-depth monitoring & ChatOps workflows |

In Grafana mode, `POST /api/rebalance/grafana` validates a constant-time Bearer token, queues unique firing node names asynchronously, and returns **`202 Accepted`** immediately so Grafana webhooks never time out waiting on Swarm rescheduling.

## Get Started in Seconds

Run PilotBox as a standalone CommandBox / BoxLang server:

```bash
box install pilotbox
cp .env.example .env
box server start
```

Or run the official Docker image from Docker Hub:

```bash
docker pull ortussolutions/pilotbox:latest
docker run -d -p 8080:8080 \
  -e ENVIRONMENT=production \
  -e REBALANCE_MODE=api \
  -e PROMETHEUS_SERVER=http://prometheus:9090/api/v1/query \
  -e PORTAINER_URL=https://portainer.example.com \
  -e PORTAINER_TOKEN=replace-me \
  -e REBALANCE_API_TOKEN=replace-me \
  -e GRAFANA_WEBHOOK_TOKEN=replace-me \
  -v $(pwd)/data:/data \
  ortussolutions/pilotbox:latest
```

## Explore Further

- Watch every walkthrough on the [Video Demos](../../demos.md) page
- Follow the [Docker Swarm Deployment Guide](../../operations/docker-swarm-deployment.md)
- Inspect endpoints and payloads in the [API Reference](../../operations/api-reference.md)
