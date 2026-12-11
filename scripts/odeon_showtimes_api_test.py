"""Read-only ODEON showtime discovery test via Showtimes API v5.

Searches for the requested film first, then fetches showtimes for that film ID
and retains only ODEON records. It never requests seats, prices, orders or holds.
"""
import argparse
import json
import os
import time
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from datetime import datetime, timezone

API_BASE = "https://api.showtimes-api.com/v5"
MIN_REQUEST_GAP_SECONDS = 1.2
MAX_429_RETRIES = 3
MAX_AUTOMATIC_WAIT_SECONDS = 10
_last_request_at = 0.0


def wait_for_rate_limit():
    global _last_request_at
    elapsed = time.monotonic() - _last_request_at
    if _last_request_at and elapsed < MIN_REQUEST_GAP_SECONDS:
        time.sleep(MIN_REQUEST_GAP_SECONDS - elapsed)


def retry_after_seconds(error):
    value = error.headers.get("Retry-After") if error.headers else None
    if not value:
        return 1.5
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            reset_at = parsedate_to_datetime(value)
            if reset_at.tzinfo is None:
                reset_at = reset_at.replace(tzinfo=timezone.utc)
            return max(0.0, (reset_at - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return 1.5


def request_json(path, params, token):
    global _last_request_at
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
    for attempt in range(MAX_429_RETRIES + 1):
        wait_for_rate_limit()
        _last_request_at = time.monotonic()
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")[:500]
            if error.code == 429:
                delay = retry_after_seconds(error)
                if attempt >= MAX_429_RETRIES or delay > MAX_AUTOMATIC_WAIT_SECONDS:
                    raise RuntimeError(
                        "Showtimes API rate limit (HTTP 429). "
                        f"Retry-After={delay:.1f}s. No further requests were sent. "
                        "If this is the weekly quota, wait until the provider reset; "
                        "do not rerun repeatedly. Provider response: " + body
                    ) from error
                time.sleep(max(delay, MIN_REQUEST_GAP_SECONDS))
                continue
            raise RuntimeError(f"Showtimes API returned HTTP {error.code}: {body}") from error
        except URLError as error:
            raise RuntimeError(f"Showtimes API connection failed: {error}") from error
    raise RuntimeError("Showtimes API request retries exhausted.")


def paged_showtimes(params, token):
    rows = []
    cursor = None
    page_count = 0
    meta = {}
    while page_count < 20:
        query = dict(params)
        query["per_page"] = 50
        if cursor:
            query["cursor"] = cursor
        payload = request_json("showtimes", query, token)
        batch = payload.get("data") or []
        if not isinstance(batch, list):
            raise RuntimeError("Showtimes API returned an invalid data array.")
        rows.extend(row for row in batch if isinstance(row, dict))
        meta = payload.get("meta") or {}
        page_count += 1
        cursor = meta.get("next_cursor")
        if not cursor:
            return rows, meta, page_count, True
    return rows, meta, page_count, False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--movie-title", default="King")
    parser.add_argument("--release-year", type=int)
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

    film_payload = request_json(
        "films",
        {"country": "GB", "search_query": args.movie_title, "per_page": 10},
        token,
    )
    candidates = film_payload.get("data") or []
    title_key = " ".join(args.movie_title.casefold().split())
    exact = [
        film for film in candidates
        if " ".join(str(film.get("title", "")).casefold().split()) == title_key
    ]
    if args.release_year:
        exact = [film for film in exact if film.get("release_year") == args.release_year]
    if not exact:
        print("SOURCE: Showtimes API v5")
        print("MOVIE_REQUESTED:", args.movie_title)
        print("RELEASE_YEAR_REQUESTED:", args.release_year)
        print("FILM_SEARCH_CANDIDATES:", json.dumps(
            [{"id": x.get("id"), "title": x.get("title"),
              "release_year": x.get("release_year")} for x in candidates],
            ensure_ascii=False))
        print("RESULT: EXACT_FILM_MATCH_NOT_FOUND")
        return
    film = exact[0]
    film_id = film.get("id")
    if not film_id:
        raise RuntimeError("Matched film has no provider ID.")

    all_rows, meta, pages, complete = paged_showtimes(
        {
            "country": "GB",
            "film_id": film_id,
            "from": start.isoformat(),
            "to": (end + timedelta(days=1)).isoformat(),
        },
        token,
    )
    odeon_rows = [row for row in all_rows if row.get("chain") == "odeon_gb"]

    print("SOURCE: Showtimes API v5")
    print("CHAIN_FILTER: odeon_gb (applied to returned rows)")
    print("COUNTRY: GB")
    print("MOVIE_MATCHED:", film.get("title"))
    print("FILM_ID:", film_id)
    print("RELEASE_YEAR:", film.get("release_year"))
    print("REQUESTED_DATE_RANGE_INCLUSIVE:", start.isoformat(), "to", end.isoformat())
    print("API_DATE_RANGE:", start.isoformat(), "to", (end + timedelta(days=1)).isoformat(), "(exclusive end)")
    print("FILM_SHOWTIMES_RETURNED_ALL_CHAINS:", len(all_rows))
    print("ODEON_SHOWTIMES_RETURNED:", len(odeon_rows))
    print("PAGES_READ:", pages)
    print("TOTAL_COUNT_REPORTED:", meta.get("total_count"))
    print("DATA_AS_OF:", json.dumps(meta.get("data_as_of"), ensure_ascii=False))
    print("ALL_PAGES_READ:", complete)
    for index, row in enumerate(odeon_rows[:10], start=1):
        sample = {key: row.get(key) for key in (
            "id", "chain", "cinema_id", "film_ids", "starts_at",
            "booking_link", "sold_out") if key in row}
        print(f"ODEON_SHOWTIME_SAMPLE_{index}:", json.dumps(sample, ensure_ascii=False))

    if not odeon_rows:
        print("RESULT: FILM_MATCHED_BUT_NO_ODEON_SHOWTIMES_IN_RANGE")
    elif complete:
        print("RESULT: ODEON_MOVIE_SHOWTIME_DISCOVERY_SUCCESS")
    else:
        print("RESULT: ODEON_MOVIE_SHOWTIME_DISCOVERY_PARTIAL_PAGE_LIMIT")
    print("LIMITATION: Free plan does not provide seat-level status or ticket prices.")


if __name__ == "__main__":
    main()
