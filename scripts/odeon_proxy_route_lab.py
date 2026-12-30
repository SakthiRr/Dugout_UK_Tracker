#!/usr/bin/env python3
"""Compare direct and verified proxy reachability for public ODEON/Vista endpoints.

No credentials, guest-token extraction, booking actions, or challenge bypasses.
"""
import json
import os
from datetime import datetime, timezone

from curl_cffi import requests

TARGETS = {
    "odeon_homepage": "https://www.odeon.co.uk/",
    "vista_sites": "https://vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/sites",
}


def probe(route, proxy):
    session = requests.Session(impersonate="chrome")
    results = []
    for name, url in TARGETS.items():
        headers = {
            "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
            "Accept-Language": "en-GB,en;q=0.9",
            "Connect-Region-Code": "UK",
            "Referer": "https://www.odeon.co.uk/",
        }
        row = {"target": name, "url": url}
        try:
            response = session.get(
                url, headers=headers, proxy=proxy, timeout=25,
                allow_redirects=True,
            )
            row.update({
                "http_status": response.status_code,
                "final_host": response.url.split("/")[2],
                "content_type": response.headers.get("content-type", ""),
                "body_bytes": len(response.content),
                "cf_mitigated": response.headers.get("cf-mitigated"),
            })
            if name == "vista_sites" and response.status_code == 200:
                try:
                    payload = response.json()
                    row["json_valid"] = isinstance(payload, (dict, list))
                    row["top_level_keys"] = (
                        sorted(payload.keys())[:30] if isinstance(payload, dict) else []
                    )
                    row["sites_returned"] = len(payload.get("sites", [])) if isinstance(payload, dict) else None
                except Exception:
                    row["json_valid"] = False
            row["body_preview"] = response.text[:180].replace("\\n", " ")
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
        results.append(row)
    return {"route": route, "results": results}


def main():
    proxy = os.environ.get("ODEON_TEST_PROXY")
    report = {
        "report_type": "odeon_public_route_comparison",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "credentials_used": False,
        "booking_actions": False,
        "proxy_configured": bool(proxy),
        "routes": [probe("direct", None)],
    }
    if proxy:
        report["routes"].append(probe("warp", proxy))
    print(json.dumps(report, indent=2))
    os.makedirs("output", exist_ok=True)
    with open("output/odeon_route_comparison.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
