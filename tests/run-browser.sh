#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CHROMIUM_PATH="$(python tests/browser_preflight.py)"
for script in tests/test_browser.py tests/test_weekend_browser.py tests/test_boss_browser.py; do
  if [[ -f "$script" ]]; then
    python "$script"
  else
    echo "BROWSER BLOCKED: missing required browser suite: $script" >&2
    exit 3
  fi
done
