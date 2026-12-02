#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/4] Installing Linux audio dependencies..."
sudo apt-get update
sudo apt-get install -y libportaudio2 portaudio19-dev

echo "[2/4] Checking Nexora virtual environment..."
if [[ ! -d ".venv" ]]; then
  echo "ERROR: .venv was not found. Create it first with: python3 -m venv .venv"
  exit 1
fi
source .venv/bin/activate

echo "[3/4] Installing voice packages..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo "[4/4] Downloading local female voice models..."
mkdir -p models/voices models/whisper
python -m piper.download_voices \
  en_US-hfc_female-medium \
  hi_IN-priyamvada-medium \
  ur_PK-aegis_female-medium \
  --download-dir models/voices

echo
echo "Voice setup completed."
echo "Whisper tiny will download on first Voice Mode activation."
