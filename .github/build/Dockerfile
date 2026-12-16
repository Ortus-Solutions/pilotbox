ARG BASE_IMAGE=ortussolutions/commandbox:jre21-ocengine
FROM ${BASE_IMAGE}

ENV APP_DIR=/srv/app \
    PORT=8080

ENV COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json \
    HEALTHCHECK_URI="http://127.0.0.1:${PORT}/healthcheck"

USER root

RUN mkdir -p ${APP_DIR} /data \
    && chown -R 1000:1000 ${APP_DIR} /data

COPY --chown=1000:1000 . ${APP_DIR}

WORKDIR ${APP_DIR}

USER 1000:1000

RUN box update --system --force \
    && box install --production

VOLUME ["/data"]

EXPOSE 8080
