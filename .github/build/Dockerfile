ARG BASE_IMAGE=ghcr.io/ortus-solutions-private/ortuscloud-engine-docker:v7.20.0-boxlang
FROM ${BASE_IMAGE}

COPY . $APP_DIR

ENV HEALTHCHECK_URI="http://127.0.0.1:${PORT}"

WORKDIR $APP_DIR

RUN box update --system --force
RUN box install --production