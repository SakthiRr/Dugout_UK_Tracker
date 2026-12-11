"""Read-only ODEON showtime discovery test via Showtimes API v5.

Searches for the requested film first, then fetches showtimes for that film ID
and retains only ODEON records. It never requests seats, prices, orders or holds.
"""
import argparse
import json
import os
import time
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_BASE = "https://api.showtimes-api.com/v5"
REQUEST_GAP_SECONDS = 1.05
MAX_PAGES = 20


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
        raise RuntimeError(f"Showtimes API returned HTTP {error.code}: {body}") from error
    except URLError as error:
        raise RuntimeError(f"Showtimes API connection failed: {error}") from error


def paged_showtimes(params, token):
    rows = []
    cursor = None
    page_count = 0
    meta = {}
    while page_count < MAX_PAGES:
        query = dict(params)
        query["per_page"] = 50
        if cursor:
            query["cursor"] = cursor
        if page_count:
            time.sleep(REQUEST_GAP_SECONDS)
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

    # First resolve the requested title to a provider film ID.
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

    # v5 showtimes are filtered by film_id; chain is filtered locally from
    # the returned chain field because /showtimes has no chain query parameter.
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
