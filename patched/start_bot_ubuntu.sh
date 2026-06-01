#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/bot"
source "$ROOT/venv/bin/activate"
python main.py
