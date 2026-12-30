#!/usr/bin/env python3
"""Safe ODEON public-page diagnostics. No login, token extraction, booking, or challenge bypass."""
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
import re

PAGES = [
    ("homepage", "https://www.odeon.co.uk/"),
    ("cinema_listing", "https://www.odeon.co.uk/cinemas/"),
    ("film_listing", "https://www.odeon.co.uk/films/"),
    # Public booking-page shape documented by the independent odeon_uk project.
    # The example showtime may be expired; this tests only whether the route responds.
    ("seat_picker_sample", "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=824-69206"),
]
UA = "Mozilla/5.0 (compatible; DugoutPublicDiagnostics/1.0; +https://github.com/SakthiRr/Dugout_UK_Tracker)"
opener = build_opener()

def classify(status, final_url, body):
    low_url = final_url.lower()
    low_body = body.lower()
    if "queue-it" in low_url or "queue-it" in low_body or "queue-it" in low_body[:10000]:
        return "QUEUE_IT"
    if status in (401, 403, 429):
        return f"HTTP_{status}"
    if status >= 400:
        return f"HTTP_{status}"
    if "access denied" in low_body[:20000] or "request blocked" in low_body[:20000]:
        return "POSSIBLE_EDGE_BLOCK"
    if status == 200:
        return "HTTP_200"
    return f"HTTP_{status}"

print("ODEON PUBLIC PAGE DIAGNOSTIC")
print("Policy: ordinary GET only; no account page, login, token, retries, browser impersonation, or challenge bypass.")
for name, url in PAGES:
    req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"})
    try:
        with opener.open(req, timeout=20) as response:
            status = response.status
            final_url = response.geturl()
            body = response.read(1_500_000).decode("utf-8", errors="replace")
    except HTTPError as exc:
        status = exc.code
        final_url = exc.geturl()
        body = exc.read(300_000).decode("utf-8", errors="replace")
    except (URLError, TimeoutError) as exc:
        print(f"{name}: NETWORK_ERROR {type(exc).__name__}: {exc}")
        continue

    result = classify(status, final_url, body)
    host = urlparse(final_url).netloc
    ids = sorted(set(re.findall(r"\b\d{2,5}-\d{3,8}\b", body)))
    markers = []
    for marker in ("__next", "initialdata", "application/ld+json", "seat", "showtime", "cinema", "film"):
        if marker in body.lower():
            markers.append(marker)
    print(f"{name}: {result}; status={status}; final_host={host}; bytes={len(body)}")
    print(f"  final_url={final_url}")
    print(f"  page_markers={','.join(markers) if markers else 'none'}")
    if ids:
        print(f"  showtime_id_like_values={','.join(ids[:10])}")
    if result in ("HTTP_403", "HTTP_429", "QUEUE_IT"):
        print("  note=Access restriction detected; no further requests to this page.")
print("DONE")
