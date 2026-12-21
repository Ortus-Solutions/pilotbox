# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in PilotBox, please do **not** report it via public GitHub issues.

Instead, please review [CONTRIBUTING.md](../CONTRIBUTING.md#security-vulnerabilities) and email [security@ortussolutions.com](mailto:security@ortussolutions.com?subject=PilotBox%20Security) with details and steps to reproduce.

## Deployment Security Reminders

- Never commit `.env` files or real `PORTAINER_TOKEN`, `REBALANCE_API_TOKEN`, `GRAFANA_WEBHOOK_TOKEN`, or `SLACK_WEBHOOK_URL` values.
- Always configure `PILOTBOX_UI_PASSWORD` and `PILOTBOX_ALLOWED_HOSTS` in production environments.
- Validate new clusters with `REBALANCE_DRY_RUN=true` before enabling live service updates.
