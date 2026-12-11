"""Read-only ODEON discovery adapter using the Showtimes API v5.

This source provides cinema and showtime discovery only. It does not expose
seat maps, confirmed ticket sales, occupancy, or free-plan ticket prices.
"""
import os
import time
from datetime import date
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

API_BASE = "https://api.showtimes-api.com/v5"
CHAIN_ID = "odeon_gb"
COUNTRY = "GB"
REQUEST_GAP_SECONDS = 1.05
MAX_PAGES = 20


class ShowtimesAPIError(RuntimeError):
    pass


class OdeonShowtimesAPI:
    def __init__(self, token=None):
        self.token = (token or os.getenv("SHOWTIMES_API_TOKEN", "")).strip()
        if not self.token:
            raise ShowtimesAPIError(
                "Missing SHOWTIMES_API_TOKEN. Add it as a GitHub Actions secret."
            )
        self.last_request = 0.0
        self.requests_made = 0

    def _get(self, path, params=None):
        elapsed = time.monotonic() - self.last_request
        if self.last_request and elapsed < REQUEST_GAP_SECONDS:
            time.sleep(REQUEST_GAP_SECONDS - elapsed)
        query = "?" + urlencode(params or {}) if params else ""
        url = API_BASE + path + query
        request = Request(
            url,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
                "User-Agent": "Dugout-UK-Cinema-Tracker/1.0",
            },
            method="GET",
        )
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
                status = response.status
        except HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            raise ShowtimesAPIError(
                f"Showtimes API HTTP {error.code} for {path}: {detail}"
            ) from error
        except (URLError, TimeoutError) as error:
            raise ShowtimesAPIError(
                f"Showtimes API connection failed for {path}: {error}"
            ) from error
        self.last_request = time.monotonic()
        self.requests_made += 1
        import json
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError) as error:
            raise ShowtimesAPIError(f"Invalid JSON from {path}") from error
        if not isinstance(payload, dict):
            raise ShowtimesAPIError(f"Unexpected response shape from {path}")
        if status < 200 or status >= 300:
            raise ShowtimesAPIError(f"Unexpected HTTP status {status} for {path}")
        return payload

    def _list_all(self, path, params):
        rows = []
        cursor = None
        pages = 0
        while pages < MAX_PAGES:
            page_params = dict(params)
            if cursor:
                page_params["cursor"] = cursor
            payload = self._get(path, page_params)
            data = payload.get("data")
            if not isinstance(data, list):
                raise ShowtimesAPIError(f"Missing data array from {path}")
            rows.extend(item for item in data if isinstance(item, dict))
            pages += 1
            cursor = (payload.get("meta") or {}).get("next_cursor")
            if not cursor:
                return rows, {"pages": pages, "complete": True}
        return rows, {"pages": pages, "complete": False, "next_cursor": cursor}

    def discover_odeon_cinemas(self):
        return self._list_all(
            f"/chains/{CHAIN_ID}/cinemas",
            {"country": COUNTRY, "per_page": 50},
        )

    def search_films(self, title):
        payload = self._get(
            "/films",
            {"country": COUNTRY, "search_query": title, "per_page": 10},
        )
        films = payload.get("data")
        if not isinstance(films, list):
            raise ShowtimesAPIError("Missing films data array")
        return [film for film in films if isinstance(film, dict)], payload.get("meta") or {}

    def discover_movie_showtimes(self, film_id, start_date, end_date):
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        if end < start:
            raise ValueError("End date cannot be before start date.")
        payload = self._get(
            "/showtimes",
            {
                "country": COUNTRY,
                "chain": CHAIN_ID,
                "film_id": str(film_id),
                "from": start.isoformat(),
                "to": end.isoformat(),
                "per_page": 50,
            },
        )
        showtimes = payload.get("data")
        if not isinstance(showtimes, list):
            raise ShowtimesAPIError("Missing showtimes data array")
        return [item for item in showtimes if isinstance(item, dict)], payload.get("meta") or {}
