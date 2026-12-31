#!/usr/bin/env python3
"""Read-only ODEON Vista OCAPI probe using a user-supplied authorised guest JWT.

The token is read only from ODEON_TOKEN, never printed or persisted. This
collector does not acquire tokens, impersonate browsers, handle challenges,
log in, book, select seats, or call seat-map/checkout endpoints.
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

BASE_URL = "https://vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/"
TOKEN = os.environ.get("ODEON_TOKEN", "").strip()
CINEMA_ID = os.environ.get("ODEON_CINEMA_ID", "824").strip()
BUSINESS_DATE = os.environ.get("ODEON_BUSINESS_DATE", "").strip()
if not BUSINESS_DATE:
    BUSINESS_DATE = datetime.now(ZoneInfo("Europe/London")).date().isoformat()

out = Path("artifacts/odeon_vista")
out.mkdir(parents=True, exist_ok=True)
report = {
    "collector": "odeon_vista_readonly_probe",
    "base_url": BASE_URL,
    "cinema_id": CINEMA_ID,
    "business_date": BUSINESS_DATE,
    "token_saved": False,
    "token_logged": False,
    "result": "NOT_STARTED",
}

def finish(result, message):
    report["result"] = result
    report["message"] = message
    (out / "probe_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print("RESULT:", result)
    print("DETAIL:", message)
    print("TOKEN_VALUE: never displayed or stored")
    print("REPORT: artifacts/odeon_vista/probe_report.json")

if not TOKEN:
    finish("TOKEN_SECRET_MISSING",
           "Add an authorised current guest JWT as Actions secret ODEON_TOKEN.")
    sys.exit(0)

if not CINEMA_ID.isdigit():
    finish("INVALID_CINEMA_ID", "Cinema ID must contain digits only.")
    sys.exit(0)

try:
    datetime.strptime(BUSINESS_DATE, "%Y-%m-%d")
except ValueError:
    finish("INVALID_DATE", "Business date must use YYYY-MM-DD.")
    sys.exit(0)

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Connect-Region-Code": "UK",
    "Accept": "application/json",
    "User-Agent": "Dugout-UK-Tracker-readonly/1.0",
})

def get_json(label, path, params=None):
    url = BASE_URL + path
    try:
        response = session.get(url, params=params or {}, timeout=(10, 35))
    except requests.RequestException as exc:
        report[label] = {"status": "NETWORK_ERROR", "error_type": type(exc).__name__}
        return None, "NETWORK_ERROR"
    report[label] = {
        "http_status": response.status_code,
        "content_type": response.headers.get("content-type", ""),
        "body_bytes": len(response.content),
    }
    if response.status_code in (401, 403, 429):
        return None, f"HTTP_{response.status_code}"
    if not response.ok:
        return None, f"HTTP_{response.status_code}"
    try:
        payload = response.json()
    except ValueError:
        return None, "INVALID_JSON"
    (out / f"{label}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return payload, "OK"

print("SOURCE: ODEON legacy Vista OCAPI")
print("MODE: read-only GET requests; no token acquisition")
print("CINEMA_ID:", CINEMA_ID)
print("BUSINESS_DATE:", BUSINESS_DATE)
print("REQUEST_1: GET sites")

sites, status = get_json("sites", "sites")
if status != "OK":
    finish("SITES_" + status, "Cinema directory request did not succeed; showtimes request skipped.")
    sys.exit(0)

site_rows = sites.get("sites", []) if isinstance(sites, dict) else []
report["sites_count"] = len(site_rows)
matched = [s for s in site_rows if str(s.get("id", "")).lstrip("0") == CINEMA_ID.lstrip("0")]
report["selected_cinema_found"] = bool(matched)
print("SITES_HTTP_STATUS:", report["sites"].get("http_status"))
print("SITES_COUNT:", len(site_rows))
print("SELECTED_CINEMA_FOUND:", bool(matched))

print("REQUEST_2: GET showtimes/by-business-date")
showtimes, status = get_json(
    "showtimes",
    f"showtimes/by-business-date/{BUSINESS_DATE}",
    {"siteIds": CINEMA_ID},
)
if status != "OK":
    finish("SHOWTIMES_" + status, "Cinema directory succeeded but showtimes request did not.")
    sys.exit(0)

# Preserve the API response as an artifact; report only a conservative count.
if isinstance(showtimes, dict):
    performances = showtimes.get("performances", [])
    report["performances_count"] = len(performances) if isinstance(performances, list) else None
    films = showtimes.get("films", [])
    report["films_count"] = len(films) if isinstance(films, list) else None
print("SHOWTIMES_HTTP_STATUS:", report["showtimes"].get("http_status"))
print("PERFORMANCES_COUNT:", report.get("performances_count", "field not present"))
finish("API_READS_SUCCEEDED",
       "Both read-only Vista endpoints returned JSON. Inspect the artifacts for the exact response schema.")
session.close()
