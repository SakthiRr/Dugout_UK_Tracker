"""Read-only ODEON SDK-style connection probe.

Mirrors only cinema-client's public homepage bootstrap and GET /sites call.
No booking/order methods, challenge bypass, proxy, or retry after denial.
"""
import base64
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

HOME = "https://www.odeon.co.uk/"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)
ALLOWED_HOSTS = {"www.odeon.co.uk", "odeon.co.uk", "vwc.odeon.co.uk"}


def initial_data(page):
    marker = re.search(r"window\.initialData", page)
    if not marker:
        return None
    start = page.find("{", marker.end())
    if start < 0:
        return None
    depth = 0
    quoted = escaped = False
    for end in range(start, len(page)):
        char = page[end]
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
                return json.loads(page[start:end + 1])
    return None


def get_once(url, headers):
    request = Request(url, headers=headers, method="GET")
    with urlopen(request, timeout=25) as response:
        return response.status, response.geturl(), response.headers.get("Content-Type", ""), response.read(2_000_000)


def expiry(token):
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part)).get("exp")
    except (IndexError, ValueError, TypeError, json.JSONDecodeError):
        return None


def main():
    print("PROBE: ODEON homepage bootstrap using cinema-client connection pattern")
    print("PAGE_URL:", HOME)
    headers = {
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-GB,en;q=0.9",
        "User-Agent": USER_AGENT,
    }
    try:
        status, final_url, content_type, body = get_once(HOME, headers)
    except HTTPError as exc:
        print("HOMEPAGE_STATUS:", exc.code)
        print("RESULT:", "HOMEPAGE_DENIED" if exc.code in (401, 403, 429) else "HOMEPAGE_HTTP_ERROR")
        print("STOPPED_WITHOUT_RETRY_OR_BYPASS: true")
        return
    except URLError as exc:
        print("RESULT: NETWORK_FAILURE")
        print("ERROR:", str(exc.reason)[:200])
        return

    print("HOMEPAGE_STATUS:", status)
    if status != 200 or urlparse(final_url).hostname not in ALLOWED_HOSTS:
        print("RESULT: HOMEPAGE_UNAVAILABLE_OR_UNEXPECTED_REDIRECT")
        return
    if "html" not in content_type.casefold():
        print("RESULT: NON_HTML_RESPONSE")
        return

    data = initial_data(body.decode("utf-8", errors="replace"))
    if not isinstance(data, dict):
        print("INITIAL_DATA: NOT_FOUND")
        print("RESULT: NO_SDK_BOOTSTRAP_DATA")
        return

    api = data.get("api") or {}
    token = api.get("authToken")
    api_url = api.get("apiUrl")
    region = api.get("regionCode")
    print("INITIAL_DATA: FOUND")
    if not isinstance(token, str) or not token:
        print("GUEST_TOKEN: MISSING")
        print("RESULT: NO_PUBLIC_GUEST_TOKEN")
        return
    print("GUEST_TOKEN: FOUND (value hidden)")
    exp = expiry(token)
    if isinstance(exp, (int, float)):
        print("TOKEN_EXPIRY_VALID:", exp > time.time())
    else:
        print("TOKEN_EXPIRY: NOT_READABLE")

    if not isinstance(api_url, str) or not api_url.startswith("https://"):
        print("RESULT: API_URL_MISSING_OR_INVALID")
        return
    api_root = api_url.rstrip("/")
    if not api_root.endswith("/ocapi/v1"):
        api_root += "/ocapi/v1"
    api_host = urlparse(api_root).hostname
    if api_host not in ALLOWED_HOSTS:
        print("RESULT: UNEXPECTED_API_HOST; STOPPED")
        print("API_HOST:", api_host)
        return

    sites_url = urljoin(api_root + "/", "sites")
    try:
        api_status, api_final, api_type, api_body = get_once(
            sites_url,
            {
                "Accept": "application/json",
                "Authorization": "Bearer " + token,
                "connect-region-code": str(region or "UK"),
                "Origin": HOME.rstrip("/"),
                "Referer": HOME,
                "User-Agent": USER_AGENT,
            },
        )
    except HTTPError as exc:
        print("SITES_API_STATUS:", exc.code)
        print("RESULT:", "VISTA_SITES_DENIED" if exc.code in (401, 403, 429) else "VISTA_SITES_HTTP_ERROR")
        print("STOPPED_WITHOUT_RETRY_OR_BYPASS: true")
        return
    except URLError as exc:
        print("RESULT: SITES_API_NETWORK_FAILURE")
        print("ERROR:", str(exc.reason)[:200])
        return

    print("SITES_API_STATUS:", api_status)
    if urlparse(api_final).hostname != api_host:
        print("RESULT: API_REDIRECTED_TO_UNEXPECTED_HOST")
        return
    if api_status != 200:
        print("RESULT: SITES_API_NOT_CONFIRMED")
        return
    try:
        payload = json.loads(api_body)
    except (ValueError, TypeError):
        print("RESULT: SITES_API_NON_JSON")
        return
    sites = payload.get("sites") or payload.get("items") or payload.get("value") or []
    print("SITES_RETURNED:", len(sites) if isinstance(sites, list) else "UNKNOWN")
    print("RESULT: SDK_STYLE_CONNECTION_AND_SITES_API_WORK")
    print("NEXT: only then test read-only seat layout, seat availability, and ticket prices for one King showtime")


if __name__ == "__main__":
    main()
