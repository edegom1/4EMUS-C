#!/usr/bin/env bash
# One-shot, idempotent setup for the 4E MUSIC VIDEO ENGINE (Codespaces / any Linux box).
#   bash scripts/setup.sh        -> core (CPU): analysis, FFmpeg edit, QC, EDL, UI
#   bash scripts/setup.sh ml     -> + torch/diffusers (SD1.5+LCM background plates), rembg, faster-whisper
set -euo pipefail
cd "$(dirname "$0")/.."
PROFILE="${1:-core}"
command -v ffmpeg >/dev/null || { echo "FFmpeg yok: sudo apt-get install -y ffmpeg fonts-dejavu-core"; exit 1; }
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r backend/requirements.txt pytest
if [ "$PROFILE" = "ml" ]; then pip install -q -r backend/requirements-ml.txt; fi
if command -v npm >/dev/null; then (cd frontend && npm install --no-audit --no-fund >/dev/null && npm run build >/dev/null); fi
mkdir -p storage renders exports
(cd backend && python -m app.cli hardware | tee ../docs/HARDWARE.md)
echo "Hazir. Test: make test   |   15 sn test klibi: make test-clip AUDIO=/yol/sarki.wav ARTIST=edo-demir"
