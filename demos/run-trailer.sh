#!/usr/bin/env bash
set -euo pipefail

echo "[trailer] Starting PilotBox Demo Studio on http://127.0.0.1:8899 ..."
python3 demos/studio/server.py >/tmp/pilotbox-demo-studio.log 2>&1 &
STUDIO_PID=$!
trap 'kill "${STUDIO_PID}" 2>/dev/null || true' EXIT

for i in $(seq 1 20); do
  curl -fsS http://127.0.0.1:8899/api/live/state >/dev/null 2>&1 && break
  sleep 0.5
done

echo "[trailer] Recording BxLens-style trailer with bx-playwright + bx-audio..."
boxlang demos/record-trailer.bxs

OUT_DIR="demos/output/trailer"
FFMPEG="${HOME}/.bxaudio/ffmpeg/9.0.2/ffmpeg"
FFPROBE="${HOME}/.bxaudio/ffmpeg/9.0.2/ffprobe"

rm -rf "${OUT_DIR}"/20*

if [[ -x "${FFMPEG}" && -f "${OUT_DIR}/pilotbox-trailer.webm" ]]; then
  echo "[trailer] Transcoding to H.264 + AAC MP4 (${OUT_DIR}/pilotbox-trailer.mp4)..."
  "${FFMPEG}" -y -i "${OUT_DIR}/pilotbox-trailer.webm" \
    -c:v libx264 -pix_fmt yuv420p -crf 20 -preset veryfast \
    -c:a aac -b:a 128k -movflags +faststart \
    "${OUT_DIR}/pilotbox-trailer.mp4" >/dev/null 2>&1
fi

for f in "${OUT_DIR}"/pilotbox-trailer.*; do
  if [[ -x "${FFPROBE}" ]]; then
    echo "--- $f ---"
    "${FFPROBE}" -v error -show_entries format=duration -show_entries stream=codec_type,codec_name,width,height -of compact=p=0:nk=1 "$f" | tr '\n' ' '
    echo ""
  fi
done

ls -lh "${OUT_DIR}"/pilotbox-trailer.*
