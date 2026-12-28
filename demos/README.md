# PilotBox Demo Stack & `bx-playwright` Video Recordings

This directory contains a self-contained demo harness that spins up **Docker Swarm**, **Portainer CE**, **Prometheus**, **Grafana**, and **PilotBox**, and records short demo videos with **`bx-playwright`**.

## Prerequisites

- Docker Engine & Docker Compose v2+
- BoxLang CLI (`boxlang`) with `bx-playwright` and `bx-audio`:
  ```bash
  bx-module install bx-playwright bx-audio
  bxplaywright install
  boxlang demos/setup-audio.bxs
  ```

## 1. Start the Demo Stack

```bash
docker compose -f docker-compose.demo.yml up -d
```

This initializes Docker Swarm on `127.0.0.1` (if not already active), deploys three Swarm services (`api-gateway`, `worker-jobs`, and excluded `redis`), starts Portainer CE (`:9000`) with an API token for PilotBox, starts the live Swarm Prometheus exporter (`:9101`) + Prometheus (`:9090`) + Grafana (`:3000`), and starts PilotBox (`:8080`).

| Service | URL | Credentials |
| --- | --- | --- |
| PilotBox UI | http://127.0.0.1:8080/main/cooldowns | `admin` / `DemoPassword123!` |
| Portainer CE | http://127.0.0.1:9000 | `admin` / `DemoPassword123!` |
| Grafana | http://127.0.0.1:3000/d/pilotbox-swarm-demo | Anonymous Admin |
| Prometheus | http://127.0.0.1:9090 | — |
| Demo Workload | http://127.0.0.1:8000/health | — |

## 2. Record the BxLens-Style Trailer (`bx-playwright` + `bx-audio`)

Starts the Split-View Demo Studio (`http://127.0.0.1:8899`), records a fast-paced ~65s `1280x720` HD tour with an animated cursor, kinetic lower-thirds, synthesized synth/drum soundtrack, and ducked Kokoro voiceover:

```bash
./demos/run-trailer.sh
```

Outputs in `demos/output/trailer/`:
- `pilotbox-trailer.mp4` (`1280x720` H.264 + AAC)
- `pilotbox-trailer.webm` (`1280x720` VP8 + Opus)

## 3. Record Longer Chaptered Split-View Videos

Starts the Split-View Demo Studio (`http://127.0.0.1:8899`), synthesizes Kokoro TTS voiceovers (`am_michael`), records all 3 Split-View scenes, and muxes audio onto `.webm`:

```bash
./demos/run-voiced-demos.sh all
```

Outputs in `demos/output/voiced/`:
- `01-setup-and-modes-voiced.webm` — CommandBox & Container setup, `.env` configuration, and `scheduled` / `api` / `both` modes
- `02-grafana-alert-splitview-voiced.webm` — Split view: live Grafana alert firing (left) + PilotBox logs, Portainer services & cooldowns (right)
- `03-api-requests-splitview-voiced.webm` — Split view: live `curl` / HTTP API requests & JSON responses (left) + PilotBox logs & cooldowns (right)
- `pilotbox-complete-voiced.webm` — Combined 3-chapter walkthrough

## 3. Record Silent Clips (`bx-playwright` only)

Record 9:16 vertical Shorts (`720x1280`):

```bash
./demos/run-demos.sh shorts all
```

Record 16:9 landscape clips (`1280x720`) or the single full end-to-end walkthrough:

```bash
./demos/run-demos.sh landscape all
./demos/run-demos.sh landscape full
```

Recorded `.webm` files are written to `demos/output/shorts/` and `demos/output/landscape/`.

## 3. Tear Down

```bash
docker compose -f docker-compose.demo.yml down -v
docker service rm api-gateway worker-jobs redis
```

If you initialized Docker Swarm strictly for this demo and want to return Docker to non-Swarm mode:

```bash
docker swarm leave --force
```
