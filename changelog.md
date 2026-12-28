# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

----

## [Unreleased]

### Added

- Interactive demo suite (`demos/`) with `bx-playwright` + `bx-audio` trailer and Split-View walkthrough videos embedded in the static site (`docs/demos.md`, `docs/assets/videos/`)
- Launch blog post in `docs/blog/posts/introducing-pilotbox.md` and author profile in `docs/blog/authors.yml`
- Step-by-step Docker Swarm deployment guide (`docs/operations/docker-swarm-deployment.md`)
- `PILOTBOX_ALLOWED_HOSTS` configuration template support in `.env.example` and `docker-compose.yml`
- Community and open-source repository files (`CONTRIBUTING.md`, `changelog.md`, `.github/FUNDING.YML`, issue/PR templates, and `pr.yml` workflow)

### Changed

- Updated `.github/workflows/release.yml` to publish `ortussolutions/pilotbox` images to Docker Hub alongside GHCR using `DOCKER_USERNAME` and `DOCKER_PASSWORD`
- Cleaned CI/CD workflows to build and publish container images without internal deployment targets

## [1.0.0] - 2026-12-20

### Added

- Automated Docker Swarm node memory monitoring and service rebalancing via Prometheus and Portainer
- Three trigger modes (`REBALANCE_MODE=scheduled|api|both`) with ColdBox Scheduler and asynchronous Grafana Alerting webhook (`POST /api/rebalance/grafana`)
- Cluster-wide and per-node API endpoints (`POST /api/rebalance`, `POST /api/rebalance/check`, `GET /api/rebalance/cooldowns`) and `/healthcheck`
- 5-service fallback ordering, exclusion list (`PILOTBOX_EXCLUDE_TO_REBALANCE`), configurable cooldown window (`COOLDOWN_MINUTES`), and `REBALANCE_DRY_RUN` mode
- Persistent JSON cooldown storage (`COOLDOWN_FILE_PATH`) and optional Redis-backed CacheBox storage (`REDIS_HOST`)
- Operations dashboard (`/main/cooldowns`) protected by `cbsecurity` session login (`/login`), CSRF protection, host-header validation (`PILOTBOX_ALLOWED_HOSTS`), and constant-time API token checks
- Optional Slack incoming webhook notifications (`SLACK_WEBHOOK_URL`)
- Local end-to-end test stack (`docker-compose.test.yml`) with Prometheus, Grafana, and `mock-swarm`, plus TestBox unit, integration, and security suites
