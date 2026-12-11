"""Inspect one normal public ODEON seat-picker page without authentication.

This diagnostic performs exactly one ordinary HTTPS GET to www.odeon.co.uk.
It does not impersonate a browser, solve challenges, fetch API endpoints, create
orders, reserve/hold seats, or submit forms. A 403/queue/CAPTCHA response is
reported and not worked around.
"""
import argparse
import json
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, parse_qs, urlunparse
from urllib.request import Request, urlopen

DEFAULT_URL = "https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=955-200539"
ALLOWED_HOST = "www.odeon.co.uk"


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title_parts = []
        self.in_title = False
        self.script_sources = []
        self.meta_names = []
        self.form_actions = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "script" and attrs.get("src"):
            self.script_sources.append(attrs["src"])
        elif tag == "meta" and attrs.get("name"):
            self.meta_names.append(attrs["name"])
        elif tag == "form" and attrs.get("action"):
            self.form_actions.append(attrs["action"])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data.strip())


def safe_url(value):
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        raise ValueError(f"Only HTTPS pages on {ALLOWED_HOST} are allowed.")
    if not parsed.path.startswith("/ticketing/seat-picker/"):
        raise ValueError("URL must be an ODEON seat-picker page.")
    showtime_id = parse_qs(parsed.query).get("showtimeId", [])
    if len(showtime_id) != 1 or not showtime_id[0]:
        raise ValueError("URL must contain exactly one showtimeId parameter.")
    # Drop fragments; preserve the provider's exact showtimeId.
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", parsed.query, ""))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    args = parser.parse_args()
    url = safe_url(args.url)
    request = Request(url, headers={
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-GB,en;q=0.9",
        "User-Agent": "Dugout-UK-Cinema-Tracker/1.0 (public page diagnostic)",
    }, method="GET")

    print("TEST: single unauthenticated public-page GET")
    print("HOST:", ALLOWED_HOST)
    print("SHOWTIME_ID:", parse_qs(urlparse(url).query)["showtimeId"][0])
    try:
        with urlopen(request, timeout=25) as response:
            status = response.status
            final_url = response.geturl()
            content_type = response.headers.get("Content-Type", "")
            body = response.read(2_000_001)
    except HTTPError as error:
        print("HTTP_STATUS:", error.code)
        print("FINAL_URL_HOST:", urlparse(error.geturl()).hostname)
        print("RESULT:", "PUBLIC_PAGE_ACCESS_DENIED" if error.code in (401, 403, 429) else "HTTP_ERROR")
        print("NO_RETRY_OR_BYPASS: true")
        return
    except URLError as error:
        print("NETWORK_ERROR:", str(error.reason)[:200])
        print("RESULT: NETWORK_FAILURE")
        return

    final = urlparse(final_url)
    print("HTTP_STATUS:", status)
    print("FINAL_URL_HOST:", final.hostname)
    print("CONTENT_TYPE:", content_type)
    print("HTML_BYTES_READ:", len(body))
    if final.hostname != ALLOWED_HOST:
        print("RESULT: REDIRECTED_OFF_ODEON_HOST; STOPPED")
        return
    if "text/html" not in content_type.lower():
        print("RESULT: NON_HTML_RESPONSE")
        return

    html = body.decode("utf-8", errors="replace")
    inspector = PageInspector()
    inspector.feed(html)
    low = html.casefold()
    print("PAGE_TITLE:", " ".join(" ".join(inspector.title_parts).split())[:160])
    print("SCRIPT_SOURCES:", json.dumps(inspector.script_sources[:20]))
    print("FORM_ACTIONS:", json.dumps(inspector.form_actions[:10]))
    print("BOOTSTRAP_MARKERS:", json.dumps({
        "window_initial_data": "window.initialdata" in low,
        "next_data": "__next_data__" in low,
        "seat_availability_text": "seatavailability" in low,
        "seat_layout_text": "seat-layout" in low or "seatlayout" in low,
        "showtime_id_present": parse_qs(urlparse(url).query)["showtimeId"][0] in html,
        "captcha_or_queue_text": any(x in low for x in ("captcha", "queue-it", "waiting room")),
    }))
    print("RESULT: PUBLIC_HTML_RETRIEVED_FOR_STATIC_INSPECTION")
    print("SAFETY: No scripts were executed and no discovered API endpoint was called.")


if __name__ == "__main__":
    main()
