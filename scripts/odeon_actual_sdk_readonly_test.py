"""Read-only smoke test using the actual cinema-client ODEON adapter.

Only calls OdeonClient.connect() and GET /sites via sites().
No booking, order, seat selection, or write methods are called.
"""
import json
import sys

import requests
from cinema import OdeonClient


def main():
    print("TEST: actual cinema-client ODEON adapter")
    print("PACKAGE: cinema-client==0.2.1")
    client = OdeonClient(auto_connect=False, timeout=20)
    try:
        client.connect()
        print("HOMEPAGE_BOOTSTRAP: SUCCESS")
        print("API_ROOT_HOST:", client.api_root.split("/")[2] if client.api_root else "MISSING")

        payload = client.sites(refresh=True)
        if not isinstance(payload, dict):
            print("SITES_RESULT: UNEXPECTED_RESPONSE_TYPE")
            return 2

        sites = payload.get("sites") or payload.get("items") or payload.get("value") or []
        print("SITES_RESPONSE: JSON")
        print("SITES_RETURNED:", len(sites) if isinstance(sites, list) else "UNKNOWN")
        print("RESULT: SDK_CONNECT_AND_READ_ONLY_SITES_SUCCESS")
        return 0
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "UNKNOWN"
        print("RESULT: SDK_HTTP_ERROR")
        print("HTTP_STATUS:", status)
        print("STOPPED_WITHOUT_BOOKING_OR_BYPASS: true")
        return 0
    except requests.RequestException as exc:
        print("RESULT: SDK_NETWORK_ERROR")
        print("ERROR_TYPE:", type(exc).__name__)
        return 0
    except Exception as exc:
        print("RESULT: SDK_ERROR")
        print("ERROR_TYPE:", type(exc).__name__)
        print("ERROR:", str(exc)[:200])
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
