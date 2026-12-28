#!/usr/bin/env bash
set -euo pipefail

ONLY="${1:-all}"

echo "[demo] Starting PilotBox Split-View Studio on http://127.0.0.1:8899 ..."
python3 demos/studio/server.py >/tmp/pilotbox-demo-studio.log 2>&1 &
STUDIO_PID=$!
trap 'kill "${STUDIO_PID}" 2>/dev/null || true' EXIT

for i in $(seq 1 20); do
  curl -fsS http://127.0.0.1:8899/api/live/state >/dev/null 2>&1 && break
  sleep 0.5
done

echo "[demo] Resetting workload and PilotBox cooldowns..."
curl -fsS -X POST http://127.0.0.1:8899/api/live/reset >/dev/null
sleep 2

echo "[demo] Recording Split-View demos + Kokoro voiceover (only=${ONLY})..."
boxlang demos/record-voiced-demos.bxs --only="${ONLY}"

OUT_DIR="demos/output/voiced"
FFPROBE="${HOME}/.bxaudio/ffmpeg/9.0.2/ffprobe"
FFMPEG="${HOME}/.bxaudio/ffmpeg/9.0.2/ffmpeg"

rm -rf "${OUT_DIR}"/20*

# Concatenate all 3 voiced chapters into one complete walkthrough using bx-audio's FFmpeg
if [[ "${ONLY}" == "all" && -x "${FFMPEG}" ]]; then
  echo "[demo] Combining all 3 voiced chapters into pilotbox-complete-voiced.webm..."
  "${FFMPEG}" -y \
    -i "${OUT_DIR}/01-setup-and-modes-voiced.webm" \
    -i "${OUT_DIR}/02-grafana-alert-splitview-voiced.webm" \
    -i "${OUT_DIR}/03-api-requests-splitview-voiced.webm" \
    -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" \
    -map "[v]" -map "[a]" \
    -c:v libvpx -b:v 1800k -c:a libopus -b:a 96k \
    "${OUT_DIR}/pilotbox-complete-voiced.webm" >/dev/null 2>&1 || true
fi

for f in "${OUT_DIR}"/*.webm; do
  if [[ -x "${FFPROBE}" ]]; then
    echo "--- $f ---"
    "${FFPROBE}" -v error -show_entries format=duration -show_entries stream=codec_type,codec_name -of compact=p=0:nk=1 "$f" | tr '\n' ' '
    echo ""
  fi
done

ls -lh "${OUT_DIR}"/*.webm
