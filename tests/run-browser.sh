#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CHROMIUM_PATH="$(python tests/browser_preflight.py)"
status=0
for script in tests/test_browser.py tests/test_weekend_browser.py tests/test_boss_browser.py tests/test_review_browser.py tests/test_audio_browser.py tests/test_memory_browser.py tests/test_learning_usability_browser.py tests/test_sentence_clues_browser.py tests/test_weekly_skills_browser.py tests/test_academy_curated_browser.py; do
  if [[ -f "$script" ]]; then
    echo "=== $script ==="
    timeout 240s python "$script" || status=1
  else
    echo "BROWSER BLOCKED: missing required browser suite: $script" >&2
    status=1
  fi
done
exit "$status"
