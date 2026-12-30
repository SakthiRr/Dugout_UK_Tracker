"""Safe ODEON public guest-token diagnostic.

Makes one ordinary request to the public ODEON page. If the page is publicly
available and contains its guest token, tests only the read-only /sites API.
It does not impersonate a browser, solve challenges, retry denials, or book.
"""
import base64
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

HOME_URL = "https://www.odeon.co.uk/my-account/"
ALLOWED_PAGE_HOST = "www.odeon.co.uk"
FALLBACK_API_BASE = "https://vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/"


def extract_initial_data(html):
    match = re.search(r"window\\.initialData\\s*=", html)
    if not match:
        return None
    start = html.find("{", match.end())
    if start < 0:
        return None
    depth = 0
    quoted = escaped = False
    for end in range(start, len(html)):
        char = html[end]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return json.loads(html[start:end + 1])
    return None


def jwt_expiry(token):
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
        return claims.get("exp")
    except (IndexError, ValueError, TypeError, json.JSONDecodeError):
        return None


def get_once(url, headers):
    request = Request(url, headers=headers, method="GET")
    with urlopen(request, timeout=25) as response:
        return response.status, response.geturl(), response.headers.get("Content-Type", ""), response.read(2_000_000)


def main():
    print("TEST: one ordinary public-page request; no challenge bypass")
    print("PAGE_URL:", HOME_URL)
    try:
        status, final_url, content_type, body = get_once(
            HOME_URL,
            {
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-GB,en;q=0.9",
                "User-Agent": "Dugout-UK-Cinema-Tracker/1.0 (read-only diagnostic)",
            },
        )
    except HTTPError as error:
        print("BOOTSTRAP_STATUS:", error.code)
        print("RESULT:", "PUBLIC_PAGE_DENIED" if error.code in (401, 403, 429) else "HTTP_ERROR")
        print("STOPPED_WITHOUT_RETRY_OR_BYPASS: true")
        return
    except URLError as error:
        print("RESULT: NETWORK_FAILURE")
        print("ERROR:", str(error.reason)[:200])
        return

    if status != 200:
        print("BOOTSTRAP_STATUS:", status)
        print("RESULT: PUBLIC_PAGE_UNAVAILABLE")
        return
    if urlparse(final_url).hostname != ALLOWED_PAGE_HOST:
        print("RESULT: REDIRECTED_OFF_ODEON_HOST; STOPPED")
        return
    if "html" not in content_type.casefold():
        print("RESULT: NON_HTML_RESPONSE")
        return

    print("BOOTSTRAP_STATUS:", status)
    data = extract_initial_data(body.decode("utf-8", errors="replace"))
    if not isinstance(data, dict):
        print("INITIAL_DATA: NOT_FOUND")
        print("RESULT: PAGE_RETRIEVED_BUT_NO_BOOTSTRAP_DATA")
        return

    api = data.get("api") or {}
    token = api.get("authToken")
    if not isinstance(token, str) or not token:
        print("INITIAL_DATA: FOUND")
        print("GUEST_TOKEN: MISSING")
        print("RESULT: NO_PUBLIC_GUEST_TOKEN")
        return

    expiry = jwt_expiry(token)
    if not isinstance(expiry, (int, float)) or expiry <= time.time():
        print("GUEST_TOKEN: FOUND_BUT_EXPIRY_INVALID")
        print("RESULT: TOKEN_NOT_USED")
        return

    api_url = api.get("apiUrl")
    if isinstance(api_url, str) and api_url.startswith("https://"):
        base = api_url.rstrip("/")
        if not base.endswith("/ocapi/v1"):
            base += "/ocapi/v1"
        api_base = base + "/"
    else:
        api_base = FALLBACK_API_BASE

    api_host = urlparse(api_base).hostname
    if api_host not in {"vwc.odeon.co.uk"}:
        print("RESULT: UNEXPECTED_API_HOST; STOPPED")
        print("API_HOST:", api_host)
        return

    print("INITIAL_DATA: FOUND")
    print("GUEST_TOKEN: FOUND (value deliberately hidden)")
    print("TOKEN_VALID_FOR_SECONDS_APPROX:", int(expiry - time.time()))
    print("API_HOST:", api_host)

    try:
        api_status, api_final, api_type, api_body = get_once(
            api_base + "sites",
            {
                "Authorization": "Bearer " + token,
                "connect-region-code": str(api.get("regionCode") or "UK"),
                "Accept": "application/json",
                "Origin": "https://www.odeon.co.uk",
                "Referer": HOME_URL,
                "User-Agent": "Dugout-UK-Cinema-Tracker/1.0 (read-only diagnostic)",
            },
        )
    except HTTPError as error:
        print("SITES_API_STATUS:", error.code)
        print("RESULT:", "VISTA_API_DENIED" if error.code in (401, 403, 429) else "VISTA_API_HTTP_ERROR")
        print("NO_RETRY_OR_BYPASS: true")
        return
    except URLError as error:
        print("RESULT: VISTA_API_NETWORK_FAILURE")
        print("ERROR:", str(error.reason)[:200])
        return

    print("SITES_API_STATUS:", api_status)
    if urlparse(api_final).hostname != api_host:
        print("RESULT: API_REDIRECTED_TO_UNEXPECTED_HOST")
        return
    if api_status != 200:
        print("RESULT: VISTA_API_NOT_CONFIRMED")
        return
    try:
        payload = json.loads(api_body)
    except (ValueError, TypeError):
        print("RESULT: VISTA_API_RETURNED_NON_JSON")
        return

    sites = payload.get("sites") or payload.get("items") or payload.get("value") or []
    print("SITES_RETURNED:", len(sites) if isinstance(sites, list) else "UNKNOWN")
    print("RESULT: PUBLIC_GUEST_TOKEN_AND_SITES_API_WORK")
    print("NEXT_TEST: use one real ODEON booking showtime ID to test seat availability and ticket prices separately")


if __name__ == "__main__":
    main()
