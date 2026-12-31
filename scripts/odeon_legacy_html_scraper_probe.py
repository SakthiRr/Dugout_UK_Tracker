#!/usr/bin/env python3
"""One-request diagnostic for the current public ODEON cinema page URL.

Ordinary public HTML GET only. No Vista API, login, token extraction, retries,
proxy, browser impersonation, booking, seat selection, or challenge handling.
"""
import os
import re
import sys
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

slug = os.environ.get("ODEON_CINEMA_SLUG", "brighton").strip().lower()
if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
    print("RESULT: INVALID_CINEMA_SLUG")
    sys.exit(0)

url = f"https://www.odeon.co.uk/cinemas/{slug}/"
headers = {
    "User-Agent": "Dugout-ODEON-public-page-check/1.1",
    "Accept": "text/html,application/xhtml+xml",
}
print("METHOD: current public ODEON cinema-page HTML probe")
print("SOURCE: public ODEON cinema page")
print("REQUESTS: exactly one ordinary GET; redirects allowed; no retries")
print("VISTA_API: not used")
print("CINEMA_SLUG:", slug)
print("REQUEST_URL:", url)

try:
    response = requests.get(url, headers=headers, timeout=(10, 25), allow_redirects=True)
except requests.RequestException as exc:
    print("RESULT: NETWORK_ERROR")
    print("ERROR_TYPE:", type(exc).__name__)
    print("DETAIL:", str(exc)[:300])
    sys.exit(0)

print("HTTP_STATUS:", response.status_code)
print("FINAL_HOST:", urlparse(response.url).netloc)
print("FINAL_PATH:", urlparse(response.url).path)
print("CONTENT_TYPE:", response.headers.get("content-type", "unknown"))
print("BODY_BYTES:", len(response.content))

if response.status_code in (401, 403, 429):
    print("RESULT: ACCESS_RESTRICTED")
    print("STOPPED: no retry or alternate route attempted")
    sys.exit(0)
if response.status_code != 200:
    print("RESULT: HTTP_ERROR")
    sys.exit(0)

soup = BeautifulSoup(response.content, "html5lib")
text = soup.get_text(" ", strip=True)
lower_html = response.text.lower()
markers = (
    "film-detail", "presentation-info", "data-start", "showtime",
    "cinema", "screening", "session", "initialdata", "__next_data__",
    "application/ld+json",
)
print("PAGE_TITLE:", soup.title.get_text(" ", strip=True)[:180] if soup.title else "missing")
print("PAGE_MARKERS:", ",".join(m for m in markers if m in lower_html) or "none")
print("LEGACY_FILM_DETAIL_CARDS:", len(soup.select(".film-detail")))
print("LEGACY_DATA_START_LINKS:", len(soup.select("a[data-start]")))
print("SCRIPT_TAGS:", len(soup.find_all("script")))
print("VISIBLE_TEXT_CHARS:", len(text))
print("RESULT: PAGE_REACHED_INSPECT_MARKERS")
print("NOTE: no seat availability or ticket prices are requested or collected.")
