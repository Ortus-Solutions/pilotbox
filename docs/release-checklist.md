---
title: Release & Validation Checklist
description: Syntax checks, TestBox suites, local E2E testing, and automated release workflows for PilotBox.
---

# PilotBox Release & Validation Checklist

This guide covers everything needed to validate, test locally with Docker Compose, and release PilotBox as a standalone ColdBox/BoxLang application (`box install pilotbox`) and container image.

## 1. Syntax & Test Suite Validation

1. **BoxLang syntax check** across app and tests:
   ```bash
   boxlang check --source app --quiet
   boxlang check --source tests/specs --quiet
   ```
2. **Code formatting check**:
   ```bash
   boxlang format --check --source app/,tests/specs/
   ```
3. **Run the TestBox suite** (via MiniServer or CommandBox):
   ```bash
   boxlang-miniserver --port 8899 --webroot ./public --configPath ./runtime/.boxlang.json --rewrites index.bxm &
   curl -sS "http://127.0.0.1:8899/tests/runner.bxm?reporter=text"
   ```
   Verify all specs pass with `0` failures and `0` errors.

## 2. Local End-to-End Docker Compose Testing

Use `docker-compose.test.yml` to spin up PilotBox, Prometheus, Grafana (pre-provisioned with an alerting rule + webhook contact point), and `mock-swarm` (Prometheus metrics exporter + mock Portainer API + mock Slack webhook):

```bash
docker compose -f docker-compose.test.yml up -d
```

### Verify the services
- PilotBox healthcheck: `curl -fsS http://localhost:8080/healthcheck`
- Cooldowns UI: open `http://localhost:8080/main/cooldowns`
- Prometheus targets: open `http://localhost:9090/targets` (verify `mock-swarm` is `UP`)
- Grafana UI: open `http://localhost:3000` (anonymous Admin enabled; inspect Alerting -> Contact points -> **PilotBox Webhook**)

### Test Grafana Webhook + 5-Service Fallback
1. Trigger the Grafana webhook directly (or wait ~15s for the provisioned Grafana alert rule to fire):
   ```bash
   curl -i -X POST http://localhost:8080/api/rebalance/grafana \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer local-grafana-token" \
     -d '{"alerts":[{"status":"firing","labels":{"instance":"swarm1"}}]}'
   ```
   Expected response: `HTTP/1.1 202` with `{"error":false,"data":{"queuedNodes":["swarm1"]},"message":"Grafana rebalance accepted for asynchronous processing."}`.

2. Inspect `mock-swarm` recorded events:
   ```bash
   curl -sS http://localhost:9100/_mock/history | jq .
   ```
   You should see:
   - `redis` (4.5 GB) skipped due to `PILOTBOX_EXCLUDE_TO_REBALANCE`
   - `svc_broken_first` (3.8 GB) looked up in Portainer -> not found -> fallback triggered
   - `svc_api_worker` (2.5 GB) looked up -> `portainer_force_update` called -> `slack_webhook` sent!

3. Tear down the test stack:
   ```bash
   docker compose -f docker-compose.test.yml down
   ```

## 3. Automated Release & Publishing Workflow

PilotBox uses GitHub Actions workflows mirrored from `ortus-boxlang/BoxLang`:

- **Pull Requests (`.github/workflows/pr.yml`)**: Runs BoxLang formatting checks (`boxlang format --check --source app/,tests/specs/`) and the TestBox suite on PRs targeting `development` or `main`.
- **Development Snapshots (`.github/workflows/snapshot.yml`)**: On push to `development`, auto-formats BoxLang source (`boxlang format`), runs tests, builds the distribution package (`Build.bx`), pushes `:snapshot` container images to Docker Hub (`ortussolutions/pilotbox`, when `DOCKER_USERNAME`/`DOCKER_PASSWORD` are set) and GHCR, and publishes snapshot builds when `FORGEBOX_API_TOKEN` is configured.
- **Production Releases (`.github/workflows/release.yml`)**: On push to `main`:
  1. Populates empty `## [Unreleased]` entries in `changelog.md` from Conventional Commits (`cliff.toml` / `git-cliff`).
  2. Finalizes `changelog.md` under `## [v<VERSION>]` (`keep-a-changelog-new-release` + `markdownlint`), commits `changelog.md`, and tags `v<VERSION>`.
  3. Builds the distribution package, pushes `:latest` and versioned container images to Docker Hub (`ortussolutions/pilotbox`) and GHCR, publishes to ForgeBox (if `FORGEBOX_API_TOKEN` is set), and creates the GitHub Release with release artifacts.
  4. Runs `prep_next_release` on `development` to sync the finalized `changelog.md` and bump `box.json` SemVer (`major` on breaking changes, `minor` on `feat:`, otherwise `patch`).

### Manual ForgeBox Publish (Fallback)

1. Update `version` in `box.json` and finalize `changelog.md`.
2. Package and publish to ForgeBox:
   ```bash
   box forgebox login
   box publish
   ```
3. Test installing into a fresh directory:
   ```bash
   box install pilotbox
   ```
