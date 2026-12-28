#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f tests/audio-candidate.patch ]]; then
  git apply --check tests/audio-candidate.patch
  git apply tests/audio-candidate.patch
  echo 'cf5848f8ee9f38875b8d39a819f45fe068ba559d8c4d3960c2fbb78fcb0e94fe  index.html' | sha256sum -c -
fi
if [[ -f tests/no-hints-candidate.patch ]]; then
  git apply --check tests/no-hints-candidate.patch
  git apply tests/no-hints-candidate.patch
  echo 'f7b155a0499e5187f886c379db56c14134f555eb0106c6d04bb7a6314d9ac5cf  index.html' | sha256sum -c -
fi
export CHROMIUM_PATH="$(python tests/browser_preflight.py)"
status=0
for script in tests/test_browser.py tests/test_weekend_browser.py tests/test_boss_browser.py tests/test_review_browser.py tests/test_audio_browser.py; do
  if [[ -f "$script" ]]; then
    echo "=== $script ==="
    timeout 240s python "$script" || status=1
  else
    echo "BROWSER BLOCKED: missing required browser suite: $script" >&2
    status=1
  fi
done
exit "$status"
