#!/usr/bin/env bash
set -euo pipefail

FORMAT="${1:-landscape}"
ONLY="${2:-all}"

echo "[demo] Resetting api-gateway workload and PilotBox cooldowns..."
curl -fsS --max-time 3 http://127.0.0.1:8000/reset >/dev/null || true
docker exec pilotbox_demo_app sh -c 'echo "{}" > /data/rebalance_cooldowns.json'
sleep 2

echo "[demo] Recording demos with bx-playwright (format=${FORMAT}, only=${ONLY})..."
boxlang demos/record-demos.bxs --format="${FORMAT}" --only="${ONLY}"

OUT_DIR="demos/output/${FORMAT}"
ls -lh "${OUT_DIR}"/*.webm
