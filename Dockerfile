FROM ghcr.io/ortus-solutions-private/ortuscloud-engine-docker:v7.20.0-boxlang

# Environment variables
ENV BOX_SERVER_APP_CFENGINE=boxlang@1
ENV COOLDOWN_FILE_PATH=/data/rebalance_cooldowns.json

# Copy application files
COPY ./ /app/

# Install dependencies (e.g. bx-esapi)
RUN cd /app && box install

# Ensure data directory exists for cooldown persistence
RUN mkdir -p /data && chown -R 1000:1000 /data
VOLUME /data

# Expose web port
EXPOSE 8080
