ARG BASE_IMAGE=ghcr.io/ortus-solutions-private/ortuscloud-engine-docker:v7.20.0-boxlang
FROM ${BASE_IMAGE}

ENV APP_DIR=/application

COPY . $APP_DIR

ENV COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json \
	HEALTHCHECK_URI="http://127.0.0.1:${PORT}/healthcheck"

WORKDIR $APP_DIR

RUN box update --system --force
RUN box install --production \
	&& mkdir -p /data \
	&& chown -R 1000:1000 /data

VOLUME ["/data"]

EXPOSE 8080
ENV PORT=8080