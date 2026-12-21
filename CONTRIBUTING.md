# Contributing to PilotBox

Thank you for your interest in contributing to **PilotBox**! Before submitting an issue or pull request, please review these guidelines.

- [Code of Conduct](#code-of-conduct)
- [Bug Reporting](#bug-reporting)
- [Support Questions](#support-questions)
- [Pull Request Guidelines](#pull-request-guidelines)
- [Security Vulnerabilities](#security-vulnerabilities)
- [Development Setup](#development-setup)
- [Coding Style & Formatting](#coding-style--formatting)
- [Financial Contributions](#financial-contributions)

## Code of Conduct

This project is open source, and the maintainers contribute their time to build and maintain it for the community. Please be considerate towards maintainers and fellow contributors when raising issues or submitting pull requests. **We follow the Golden Rule: do to others as you would have them do to you.**

- Respect all participants across issues, feature requests, documentation updates, and pull requests.
- Keep feedback constructive and assume good intentions.
- Harassment, personal attacks, trolling, or abusive behavior are not tolerated and may result in removal from the project community.

## Bug Reporting

When filing a bug report on GitHub Issues, please include:

- A clear title and description of the problem
- Steps to reproduce (and whether you observed it in `scheduled`, `api`, or `both` mode)
- Relevant logs, HTTP status codes, and environment details (BoxLang/CommandBox version, Docker Engine version, Prometheus/Portainer version)

Issues without enough detail to reproduce may be closed until additional information is provided.

## Support Questions

If you have usage questions, deployment questions, or ideas to discuss, please use our community channels rather than opening a bug issue:

- **Ortus Community Discourse:** https://community.ortussolutions.com/c/communities/coldbox/13
- **Box Team Slack:** https://boxteam.ortussolutions.com/
- **Professional Support:** https://www.ortussolutions.com/services/support

## Pull Request Guidelines

- The `main` branch tracks stable releases. Send all pull requests against the `development` branch from a dedicated feature or fix branch.
- Ensure syntax checks, formatting checks, and TestBox suites pass locally before opening a pull request.
- Include companion TestBox unit/integration tests for bug fixes and new features.
- Update documentation under `docs/` and use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `perf:`, `docs:`, `chore:`, `BREAKING CHANGE:`) so `release.yml` and `cliff.toml` can automatically populate [changelog.md](changelog.md) and compute the next SemVer bump.
- Never commit `.env` files, real API tokens, Portainer credentials, or internal infrastructure hostnames.

## Security Vulnerabilities

If you discover a security vulnerability, please do **not** open a public issue. Email the team at [security@ortussolutions.com](mailto:security@ortussolutions.com?subject=PilotBox%20Security) or report it privately in the `#security` channel on Box Team Slack.

## Development Setup

```bash
cp .env.example .env
box install
boxlang check --source app --quiet
boxlang check --source tests/specs --quiet
box testbox run
```

To run the full local end-to-end test stack (PilotBox, Prometheus, Grafana, and `mock-swarm`):

```bash
docker compose -f docker-compose.test.yml up -d
```

See [docs/operations/grafana-and-docker.md](docs/operations/grafana-and-docker.md) for verification steps.

## Coding Style & Formatting

PilotBox uses [`.bxformat.json`](.bxformat.json) and follows the Ortus Solutions coding standards:

```bash
# Format source and specs
box run-script format

# Check formatting without modifying files
box run-script format:check
```

## Financial Contributions

You can support PilotBox and all of Ortus Solutions' open-source projects by becoming a sponsor:

- [Become a backer or sponsor on Patreon](https://www.patreon.com/ortussolutions)
- [One-time donations via PayPal](https://www.paypal.com/paypalme/ortussolutions)
