#!/usr/bin/env python3
"""One-request diagnostic for the legacy independent ODEON HTML scraper.

Uses the public cinema page pattern documented by colons/odeon-scraper.
No Vista API, login, token extraction, retries, proxy, browser impersonation,
booking, seat selection, or challenge handling.
"""
import os
import re
import sys
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

cinema_id = os.environ.get("ODEON_CINEMA_ID", "104").strip()
if not re.fullmatch(r"[0-9]{1,6}", cinema_id):
    print("RESULT: INVALID_CINEMA_ID")
    sys.exit(0)

url = f"https://www.odeon.co.uk/cinemas/a/{cinema_id}/"
headers = {
    "User-Agent": "Dugout-ODEON-public-page-check/1.0",
    "Accept": "text/html,application/xhtml+xml",
}
print("METHOD: legacy independent HTML scraper")
print("SOURCE: public ODEON cinema page")
print("REQUESTS: exactly one ordinary GET; redirects allowed; no retries")
print("VISTA_API: not used")
print("CINEMA_ID:", cinema_id)

try:
    response = requests.get(url, headers=headers, timeout=(10, 25), allow_redirects=True)
except requests.RequestException as exc:
    print("RESULT: NETWORK_ERROR")
    print("ERROR_TYPE:", type(exc).__name__)
    print("DETAIL:", str(exc)[:300])
    sys.exit(0)

print("HTTP_STATUS:", response.status_code)
print("FINAL_HOST:", urlparse(response.url).netloc)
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
cards = soup.select(".film-detail")
screenings = []
for card in cards:
    title_node = card.select_one(".presentation-info h4")
    time_nodes = card.select(".times li a[data-start]")
    title = title_node.get_text(" ", strip=True) if title_node else ""
    times = [node.get("data-start", "").strip() for node in time_nodes]
    times = [value for value in times if value]
    if title:
        screenings.append({"title": title, "times": times})

print("LEGACY_FILM_DETAIL_CARDS:", len(cards))
print("PARSED_FILMS:", len(screenings))
print("PARSED_SHOWTIMES:", sum(len(item["times"]) for item in screenings))
if screenings:
    print("RESULT: HTML_SCRAPE_SUCCESS")
    for item in screenings[:10]:
        print("FILM:", item["title"], "| SHOWTIMES:", ", ".join(item["times"][:12]))
else:
    print("RESULT: PAGE_REACHED_BUT_LEGACY_SELECTORS_EMPTY")
    markers = [m for m in ("film-detail", "presentation-info", "data-start", "showtime", "cinema") if m in response.text.lower()]
    print("PAGE_MARKERS:", ",".join(markers) if markers else "none")
print("NOTE: this is showtime discovery only; it does not provide seat status or ticket prices.")
