#!/usr/bin/env bash
set -euo pipefail
systemctl is-active --quiet control-panel-web && echo "web: ok" || echo "web: failed"
systemctl is-active --quiet control-panel-bot && echo "bot: ok" || echo "bot: failed"
