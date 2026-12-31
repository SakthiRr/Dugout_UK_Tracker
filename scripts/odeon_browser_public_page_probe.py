#!/usr/bin/env python3
"""Read-only public ODEON page probe using a standard remote Chromium browser.

No login, token extraction, Vista API calls, CAPTCHA handling, stealth mode,
proxy, booking, seat selection, or checkout actions.
"""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

slug = os.environ.get("ODEON_CINEMA_SLUG", "brighton").strip().lower()
token = os.environ.get("BROWSERLESS_TOKEN", "").strip()
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
    print("RESULT: INVALID_CINEMA_SLUG")
    sys.exit(0)
if not token:
    print("RESULT: BROWSERLESS_TOKEN_MISSING")
    print("ACTION: Add a valid token as repository Actions secret BROWSERLESS_TOKEN.")
    sys.exit(0)

url = f"https://www.odeon.co.uk/cinemas/{slug}/"
endpoint = f"wss://production-lon.browserless.io?token={token}"
out_dir = Path("artifacts")
out_dir.mkdir(exist_ok=True)
result = {
    "source": "public_odeon_cinema_page",
    "method": "standard_remote_chromium",
    "cinema_slug": slug,
    "requested_url": url,
    "vista_api_used": False,
    "login_used": False,
    "captcha_or_challenge_handling": False,
}

print("METHOD: Browserless standard Chromium via Playwright CDP")
print("TARGET:", url)
print("REGION: Browserless London")
print("ACTIONS: one public page navigation; read-only inspection")
print("VISTA_API: not used")

try:
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(endpoint, timeout=30000)
        try:
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            page = context.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except PlaywrightTimeoutError:
                pass
            title = page.title()
            body_text = page.locator("body").inner_text(timeout=15000)
            headings = page.locator("h1, h2, h3").all_inner_texts()
            status = response.status if response else None
            final_url = page.url
            host = urlparse(final_url).netloc
            path = urlparse(final_url).path
            markers = [
                marker for marker in (
                    "showtime", "screening", "session", "film-detail",
                    "presentation", "cinema", "tickets", "book"
                ) if marker in body_text.lower()
            ]
            result.update({
                "http_status": status,
                "final_host": host,
                "final_path": path,
                "page_title": title[:200],
                "headings": [h[:160] for h in headings[:30]],
                "visible_text_chars": len(body_text),
                "visible_text_sample": body_text[:12000],
                "page_markers": markers,
            })
            page.screenshot(path=str(out_dir / f"odeon_{slug}_browser.png"), full_page=True)
            if status in (401, 403, 429):
                result["result"] = "ACCESS_RESTRICTED"
            elif status and status >= 400:
                result["result"] = "HTTP_ERROR"
            elif status == 200:
                result["result"] = "PUBLIC_PAGE_REACHED"
            else:
                result["result"] = "NO_HTTP_RESPONSE"
            print("HTTP_STATUS:", status)
            print("FINAL_HOST:", host)
            print("FINAL_PATH:", path)
            print("PAGE_TITLE:", title[:160])
            print("HEADINGS_FOUND:", len(headings))
            print("VISIBLE_TEXT_CHARS:", len(body_text))
            print("PAGE_MARKERS:", ",".join(markers) if markers else "none")
            print("RESULT:", result["result"])
        finally:
            browser.close()
except Exception as exc:
    result["result"] = "BROWSER_PROBE_ERROR"
    result["error_type"] = type(exc).__name__
    result["error_detail"] = str(exc)[:400]
    print("RESULT: BROWSER_PROBE_ERROR")
    print("ERROR_TYPE:", type(exc).__name__)
    print("DETAIL:", str(exc)[:300])

(out_dir / "odeon_browser_probe.json").write_text(
    json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
)
print("ARTIFACT: artifacts/odeon_browser_probe.json")
