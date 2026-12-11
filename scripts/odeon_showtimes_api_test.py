"""Read-only ODEON showtime discovery test via Showtimes API v5.

This is a third-party showtime discovery source, not ODEON seat-sales access.
It never requests seat maps, prices, orders, holds, or reservations.
"""
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from datetime import date, timedelta

API_BASE = "https://api.showtimes-api.com/v5"


def request_json(path, params, token):
    url = f"{API_BASE}/{path.lstrip('/')}?{urlencode(params)}"
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "Dugout-UK-Cinema-Tracker/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(
            f"Showtimes API returned HTTP {error.code}: {body}"
        ) from error
    except URLError as error:
        raise RuntimeError(f"Showtimes API connection failed: {error}") from error


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--movie-title", default="King")
    args = parser.parse_args()

    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)
    if end < start:
        parser.error("End date cannot be before start date.")
    if (end - start).days > 14:
        parser.error("Test range is limited to 15 calendar days.")

    token = os.environ.get("SHOWTIMES_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("Missing SHOWTIMES_API_TOKEN GitHub Actions secret.")

    payload = request_json(
        "showtimes",
        {
            "country": "GB",
            "chain": "odeon_gb",
            "from": start.isoformat(),
            "to": (end + timedelta(days=1)).isoformat(),
            "per_page": 50,
        },
        token,
    )

    rows = payload.get("data") or []
    meta = payload.get("meta") or {}
    print("SOURCE: Showtimes API v5")
    print("CHAIN_FILTER: odeon_gb")
    print("COUNTRY: GB")
    print("REQUESTED_DATE_RANGE_INCLUSIVE:", start.isoformat(), "to", end.isoformat())
    print("API_DATE_RANGE:", start.isoformat(), "to", (end + timedelta(days=1)).isoformat(), "(exclusive end)")
    print("MOVIE_REQUESTED:", args.movie_title)
    print("ODEON_SHOWTIMES_RETURNED:", len(rows))
    print("TOTAL_COUNT_REPORTED:", meta.get("total_count"))
    print("DATA_AS_OF:", json.dumps(meta.get("data_as_of"), ensure_ascii=False))
    print("NEXT_PAGE_AVAILABLE:", bool(meta.get("next_cursor")))

    # Show a small, safe sample so we can inspect the provider's actual schema.
    for index, row in enumerate(rows[:10], start=1):
        if not isinstance(row, dict):
            continue
        sample = {
            key: row.get(key)
            for key in (
                "id", "chain", "cinema_id", "cinema_name",
                "film_id", "film_ids", "film_title", "title",
                "starts_at", "booking_link", "sold_out",
            )
            if key in row
        }
        print(f"SHOWTIME_SAMPLE_{index}:", json.dumps(sample, ensure_ascii=False))

    if not rows:
        print("RESULT: API_CONNECTED_BUT_NO_ODEON_SHOWTIMES_IN_RANGE")
    elif meta.get("next_cursor"):
        print("RESULT: API_CONNECTED_FIRST_PAGE_ONLY_MORE_RESULTS_AVAILABLE")
    else:
        print("RESULT: ODEON_SHOWTIME_DISCOVERY_SUCCESS")
    print("LIMITATION: Free plan does not provide seat-level status or ticket prices.")


if __name__ == "__main__":
    main()
