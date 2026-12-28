---
title: Video Demos
description: Interactive walkthrough videos showing PilotBox installation, operating modes, Grafana webhook rebalancing, and HTTP API execution in real time.
order: 2
---

# Video Demos

See **PilotBox** in action running against a live **Docker Swarm** node, **Portainer CE**, **Prometheus**, and **Grafana Alerting** stack—recorded directly with [bx-playwright](https://forgebox.io/view/bx-playwright) and narrated with [bx-audio](https://forgebox.io/view/bx-audio).

## Product Trailer (65s Overview)

Fast-paced end-to-end overview covering CommandBox & container setup, the three `REBALANCE_MODE` options (`scheduled`, `api`, `both`), a firing Grafana alert triggering a Portainer force-update on `api-gateway`, and live HTTP API execution alongside real-time Cooldowns & Logs.

<div class="my-3">
  <video controls preload="metadata" playsinline style="width: 100%; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: #070d16;">
    <source src="../assets/videos/pilotbox-trailer.mp4" type="video/mp4">
    <source src="../assets/videos/pilotbox-trailer.webm" type="video/webm">
    Your browser does not support HTML5 video. Download the <a href="../assets/videos/pilotbox-trailer.mp4">PilotBox trailer MP4</a>.
  </video>
</div>

---

## Feature Walkthroughs (Split View)

### 1. Installation, Environment Setup & Execution Modes

Covers `box install pilotbox`, Docker / Docker Swarm setup, required environment variables, and how `REBALANCE_MODE=scheduled`, `api`, and `both` map to PilotBox endpoints and schedulers.

<div class="my-3">
  <video controls preload="metadata" playsinline style="width: 100%; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: #070d16;">
    <source src="../assets/videos/01-setup-and-modes.mp4" type="video/mp4">
    Download <a href="../assets/videos/01-setup-and-modes.mp4">01-setup-and-modes.mp4</a>.
  </video>
</div>

### 2. Firing Grafana Alert -> Portainer Rebalance

Shows node memory crossing `DANGER_MEMORY_THRESHOLD` (`65%`), Grafana firing `POST /api/rebalance/grafana` (`202 Accepted`), Portainer force-updating `api-gateway` while skipping excluded `redis`, and PilotBox recording a 60-minute cooldown.

<div class="my-3">
  <video controls preload="metadata" playsinline style="width: 100%; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: #070d16;">
    <source src="../assets/videos/02-grafana-alert-splitview.mp4" type="video/mp4">
    Download <a href="../assets/videos/02-grafana-alert-splitview.mp4">02-grafana-alert-splitview.mp4</a>.
  </video>
</div>

### 3. Live HTTP API Calls & Cooldown State

Demonstrates authenticated requests against `GET /api/rebalance/cooldowns`, `POST /api/rebalance/check`, `POST /api/rebalance`, and `POST /api/rebalance/grafana` on the left while PilotBox logs and cooldown timers update live on the right.

<div class="my-3">
  <video controls preload="metadata" playsinline style="width: 100%; border-radius: 12px; border: 1px solid rgba(255,255,255,0.14); background: #070d16;">
    <source src="../assets/videos/03-api-requests-splitview.mp4" type="video/mp4">
    Download <a href="../assets/videos/03-api-requests-splitview.mp4">03-api-requests-splitview.mp4</a>.
  </video>
</div>

---

## Re-Recording Locally

The reproducible recording scripts live under `demos/` in the repository:

```bash
# Fast-paced product trailer (MP4 + WebM)
./demos/run-trailer.sh

# Individual voiced Split-View walkthroughs
./demos/run-voiced-demos.sh
```
