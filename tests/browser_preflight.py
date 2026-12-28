#!/usr/bin/env python3
"""Print a Chromium executable path only after real launch/DOM verification.
All diagnostics go to stderr. Exit 2 means no working browser; never a pass.
No network, credentials or production data are used.
"""
import os
import shutil
import sys
from pathlib import Path

def find_browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("BROWSER BLOCKED: Playwright Python package is absent.", file=sys.stderr)
        return None
    with sync_playwright() as p:
        candidates = [
            os.environ.get("CHROMIUM_PATH"),
            p.chromium.executable_path,
            *(shutil.which(x) for x in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome")),
            "/usr/lib/chromium/chromium",
            "/opt/google/chrome/chrome",
        ]
        seen = set()
        for candidate in candidates:
            if not candidate:
                continue
            path = str(Path(candidate).expanduser().absolute())
            if path in seen:
                continue
            seen.add(path)
            if not os.path.isfile(path) or not os.access(path, os.X_OK):
                print(f"Unavailable: {path}", file=sys.stderr)
                continue
            browser = None
            try:
                browser = p.chromium.launch(executable_path=path, headless=True,
                    timeout=15000, args=["--disable-dev-shm-usage", "--disable-background-networking"])
                page = browser.new_page()
                page.goto("data:text/html,<title>Browser%20QA</title><button%20id='probe'%20onclick='this.textContent=42'>ready</button>",
                          wait_until="domcontentloaded", timeout=10000)
                page.locator("#probe").click(timeout=5000)
                assert page.title() == "Browser QA" and page.locator("#probe").inner_text() == "42"
                print(f"PASS actual launch, DOM and click: {path} ({browser.version})", file=sys.stderr)
                return path
            except Exception as e:
                print(f"Failed: {path}: {str(e)[:1200]}", file=sys.stderr)
            finally:
                if browser:
                    browser.close()
    print("BROWSER BLOCKED: no executable passed real launch and DOM checks. Use isolated CI fallback; do not publish.", file=sys.stderr)
    return None

if __name__ == "__main__":
    path = find_browser()
    if not path:
        sys.exit(2)
    print(path)
