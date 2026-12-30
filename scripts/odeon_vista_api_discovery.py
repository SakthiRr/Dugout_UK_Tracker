#!/usr/bin/env python3
"""One-shot, unauthenticated reachability check for ODEON's known Vista OCAPI host.

This deliberately sends no credentials, does not request ODEON website pages,
does not follow browser/queue challenges, and does not retry.
"""
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import json

BASE = "https://vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/"
URL = BASE + "sites"

def main():
    request = Request(
        URL,
        headers={
            "Accept": "application/json",
            "Connect-Region-Code": "UK",
            "User-Agent": "Dugout-ODEON-API-Discovery/1.0",
        },
        method="GET",
    )
    print("ODEON_VISTA_API_REACHABILITY")
    print("request=GET /ocapi/v1/sites")
    print("credentials=NONE")
    print("retries=0")
    try:
        with urlopen(request, timeout=20) as response:
            status = response.status
            final_url = response.geturl()
            body = response.read(200_000).decode("utf-8", errors="replace")
            content_type = response.headers.get("Content-Type", "")
            server = response.headers.get("Server", "")
    except HTTPError as exc:
        status = exc.code
        final_url = exc.geturl()
        body = exc.read(200_000).decode("utf-8", errors="replace")
        content_type = exc.headers.get("Content-Type", "")
        server = exc.headers.get("Server", "")
    except (URLError, TimeoutError) as exc:
        print("result=NETWORK_ERROR")
        print("error_type=" + type(exc).__name__)
        print("error=" + str(exc)[:300])
        return

    print("http_status=" + str(status))
    print("final_host=" + urlparse(final_url).netloc)
    print("content_type=" + content_type[:120])
    print("server_header=" + server[:120])
    print("body_bytes=" + str(len(body.encode("utf-8"))))
    if status == 200:
        try:
            payload = json.loads(body)
            print("json_valid=true")
            print("top_level_type=" + type(payload).__name__)
            if isinstance(payload, dict):
                print("top_level_keys=" + ",".join(sorted(payload.keys())[:30]))
        except ValueError:
            print("json_valid=false")
            print("body_preview=" + body[:250].replace("\\n", " "))
    elif status in (401, 403):
        print("result=API_HOST_REACHABLE_AUTH_OR_ACCESS_REQUIRED")
        print("body_preview=" + body[:250].replace("\\n", " "))
    elif status == 404:
        print("result=HOST_REACHABLE_PATH_NOT_FOUND_OR_API_VERSION_CHANGED")
        print("body_preview=" + body[:250].replace("\\n", " "))
    elif status == 429:
        print("result=RATE_LIMITED_NO_RETRY")
    else:
        print("result=HTTP_RESPONSE")
        print("body_preview=" + body[:250].replace("\\n", " "))
    print("DONE")

if __name__ == "__main__":
    main()
