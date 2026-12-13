import json
import re
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from curl_cffi import requests

from collectors.base import CinemaCollector, CinemaVenue, MovieShow
from tracker.movies import normalize_title


HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

UK_TZ = ZoneInfo("Europe/London")

REQUEST_TIMEOUT = 30
MAX_REQUEST_ATTEMPTS = 3
RETRY_DELAYS = (2, 5)


LANGUAGE_KEYS = {
    "language",
    "languagename",
    "languagecode",
    "audiolanguage",
    "spokenlanguage",
    "filmlanguage",
}


def _read_language_value(value):
    if isinstance(value, str):
        return value.strip() or None

    if isinstance(value, dict):
        for key in ("text", "name", "label", "value", "code"):
            result = value.get(key)

            if isinstance(result, str) and result.strip():
                return result.strip()

    return None


def extract_api_language(*objects):
    for obj in objects:
        if not isinstance(obj, dict):
            continue

        for key, value in obj.items():
            normalized_key = key.casefold().replace("_", "")

            if normalized_key in LANGUAGE_KEYS:
                language = _read_language_value(value)

                if language:
                    return language

    return None


def identify_movie_version(
    source_title,
    requested_title,
    aliases=None,
    source_language=None,
):
    source_title = (source_title or "").strip()
    source_normalized = normalize_title(source_title)

    targets = {normalize_title(requested_title)}

    for alias in aliases or []:
        normalized_alias = normalize_title(alias)

        if normalized_alias:
            targets.add(normalized_alias)

    targets.discard("")

    if not source_normalized or not targets:
        return None

    if source_normalized in targets:
        return {
            "matched": True,
            "language": source_language,
        }

    # Cinema feeds may append several bracketed labels, for example
    # "Dada (2026) (Telugu)". Strip trailing groups one at a time.
    base_title = source_title
    suffix_labels = []

    while True:
        match = re.fullmatch(
            r"(.*?)\s*[\(\[]\s*([^\)\]]+?)\s*[\)\]]\s*",
            base_title,
        )

        if not match:
            break

        base_title = match.group(1).strip()
        suffix_labels.append(match.group(2).strip())

    if normalize_title(base_title) not in targets:
        return None

    # Ignore year labels when deriving the language.
    version_labels = [
        label
        for label in reversed(suffix_labels)
        if not re.fullmatch(r"(?:19|20)\d{2}", label)
    ]
    detected_language = version_labels[-1] if version_labels else None

    return {
        "matched": True,
        "language": source_language or detected_language,
    }


class CineworldCollector(CinemaCollector):

    operator_code = "cineworld"

    def __init__(self):
        self.session = requests.Session(impersonate="chrome")
        self.headers = None
        self._venues = None

        self.diagnostics = {
            "requests_attempted": 0,
            "requests_successful": 0,
            "requests_failed": 0,
            "request_retries": 0,
            "showtimes_returned": 0,
            "matching_showtimes": 0,
            "film_titles": set(),
            "candidate_film_metadata": {},
            "venue_diagnostics": [],
            "matched_languages": set(),
            "errors": [],
        }

    def _get_headers(self):
        if self.headers:
            return self.headers

        response = self.session.get(
            HOME_URL,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        script = soup.select_one("script#__NEXT_DATA__")

        if not script:
            raise RuntimeError("Cineworld guest token not found.")

        data = json.loads(script.string or script.get_text())

        token = (
            data["props"]["pageProps"]["environment"]["gasToken"]
        )

        self.headers = {
            "Authorization": f"Bearer {token}",
            "Connect-Region-Code": "GB",
            "Accept": "application/json",
            "Origin": "https://web.cineworld.co.uk",
            "Referer": "https://web.cineworld.co.uk/",
        }

        return self.headers

    def discover_venues(self):
        headers = self._get_headers()

        response = self.session.get(
            API_BASE + "sites",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        venues = []

        for site in response.json().get("sites", []):
            source_id = str(site.get("id", ""))

            if not source_id:
                continue

            name_data = site.get("name", {})

            name = (
                name_data.get("text", "Unknown")
                if isinstance(name_data, dict)
                else str(name_data)
            )

            venues.append(
                CinemaVenue(
                    source_venue_id=source_id,
                    name=name,
                )
            )

        self._venues = venues

        print(f"CINEWORLD_VENUES_DISCOVERED: {len(venues)}")

        return venues

    def discover_showtimes(
        self,
        movie_title,
        start_date,
        end_date,
        aliases=None,
    ):
        headers = self._get_headers()

        if self._venues is None:
            self.discover_venues()

        if not normalize_title(movie_title):
            raise ValueError("A valid movie title is required.")

        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()

        if end < start:
            raise ValueError("End date cannot be before start date.")

        venues_by_id = {
            venue.source_venue_id: venue
            for venue in self._venues
        }

        discovered = {}
        current_date = start

        while current_date <= end:
            business_date = current_date.isoformat()

            print(f"CINEWORLD_DATE_STARTED: {business_date}")

            for source_id, venue in venues_by_id.items():
                cinema_id = source_id.zfill(3)
                response = None

                try:
                    for attempt in range(MAX_REQUEST_ATTEMPTS):
                        self.diagnostics["requests_attempted"] += 1

                        try:
                            response = self.session.get(
                                API_BASE
                                + f"showtimes/by-business-date/{business_date}",
                                params={"siteIds": cinema_id},
                                headers=headers,
                                timeout=REQUEST_TIMEOUT,
                            )

                        except Exception as request_error:
                            if attempt == MAX_REQUEST_ATTEMPTS - 1:
                                raise

                            self.diagnostics["request_retries"] += 1
                            delay = RETRY_DELAYS[attempt]

                            print(
                                f"CINEWORLD_RETRY: "
                                f"{venue.name} ({cinema_id}) "
                                f"{business_date} - "
                                f"{type(request_error).__name__}; "
                                f"waiting {delay}s"
                            )

                            time.sleep(delay)
                            continue

                        status_code = response.status_code

                        if (
                            status_code == 429 or status_code >= 500
                        ) and attempt < MAX_REQUEST_ATTEMPTS - 1:

                            self.diagnostics["request_retries"] += 1
                            delay = RETRY_DELAYS[attempt]

                            print(
                                f"CINEWORLD_RETRY: "
                                f"{venue.name} ({cinema_id}) "
                                f"{business_date} - "
                                f"HTTP {status_code}; "
                                f"waiting {delay}s"
                            )

                            time.sleep(delay)
                            continue

                        break

                    if response.status_code != 200:
                        self.diagnostics["requests_failed"] += 1

                        error = (
                            f"{venue.name} ({cinema_id}) "
                            f"{business_date}: "
                            f"HTTP {response.status_code}"
                        )

                        self.diagnostics["errors"].append(error)
                        print("CINEWORLD_REQUEST_FAILED:", error)
                        continue

                    self.diagnostics["requests_successful"] += 1

                    payload = response.json()
                    related_data = payload.get("relatedData", {})
                    films = related_data.get("films", [])

                    film_metadata = {}

                    for film in films:
                        film_id = film.get("id")
                        title_data = film.get("title", {})

                        title = (
                            title_data.get("text", "")
                            if isinstance(title_data, dict)
                            else str(title_data or "")
                        )

                        if not title:
                            continue

                        self.diagnostics["film_titles"].add(title)

                        language = extract_api_language(film)

                        match = identify_movie_version(
                            title,
                            movie_title,
                            aliases=aliases,
                            source_language=language,
                        )

                        if not match:
                            continue

                        key = (
                            str(film_id)
                            if film_id is not None
                            else title
                        )

                        film_metadata[key] = film
                        self.diagnostics[
                            "candidate_film_metadata"
                        ][key] = film

                    showtimes = payload.get("showtimes", [])

                    self.diagnostics["showtimes_returned"] += len(
                        showtimes
                    )

                    # Keep a compact per-venue trace so missing screenings
                    # can be separated into absent film metadata, mismatched
                    # film IDs, or genuinely absent showtime records.
                    showtime_film_counts = Counter(
                        str(item.get("filmId"))
                        for item in showtimes
                        if item.get("filmId") is not None
                    )
                    candidate_ids = sorted(film_metadata.keys())
                    related_films = []
                    for related_film in films:
                        related_film_id = related_film.get("id")
                        related_title_data = related_film.get("title", {})
                        related_title = (
                            related_title_data.get("text", "")
                            if isinstance(related_title_data, dict)
                            else str(related_title_data or "")
                        )
                        if related_title:
                            related_films.append({
                                "film_id": (
                                    str(related_film_id)
                                    if related_film_id is not None
                                    else None
                                ),
                                "title": related_title,
                            })

                    candidate_showtimes = []
                    for item in showtimes:
                        item_film_id = item.get("filmId")
                        item_film_key = (
                            str(item_film_id)
                            if item_film_id is not None
                            else None
                        )
                        if item_film_key not in film_metadata:
                            continue
                        item_starts_at = item.get("schedule", {}).get("startsAt")
                        if not item.get("id") or not item_starts_at:
                            continue
                        try:
                            item_start = datetime.fromisoformat(
                                item_starts_at.replace("Z", "+00:00")
                            ).astimezone(UK_TZ)
                        except (TypeError, ValueError):
                            continue
                        item_film = film_metadata[item_film_key]
                        item_title_data = item_film.get("title", {})
                        item_title = (
                            item_title_data.get("text", "")
                            if isinstance(item_title_data, dict)
                            else str(item_title_data or "")
                        )
                        candidate_showtimes.append({
                            "showtime_id": str(item["id"]),
                            "film_id": item_film_key,
                            "movie_title": item_title,
                            "screening_date": item_start.date().isoformat(),
                            "start_time": item_start.strftime("%H:%M"),
                        })

                    self.diagnostics["venue_diagnostics"].append({
                        "venue_id": source_id,
                        "venue_name": venue.name,
                        "business_date": business_date,
                        "showtimes_returned": len(showtimes),
                        "related_films": related_films[:100],
                        "candidate_showtimes": candidate_showtimes[:500],
                        "candidate_films": [
                            {
                                "film_id": film_id,
                                "title": (
                                    film_metadata[film_id].get("title", {}).get("text", "")
                                    if isinstance(film_metadata[film_id].get("title"), dict)
                                    else str(film_metadata[film_id].get("title") or "")
                                ),
                            }
                            for film_id in candidate_ids
                        ],
                        "candidate_film_showtime_counts": {
                            film_id: showtime_film_counts.get(film_id, 0)
                            for film_id in candidate_ids
                        },
                        "other_showtime_film_ids": [
                            {"film_id": film_id, "count": count}
                            for film_id, count in showtime_film_counts.most_common(20)
                            if film_id not in film_metadata
                        ],
                    })

                    for show in showtimes:
                        film_id = show.get("filmId")

                        film_key = (
                            str(film_id)
                            if film_id is not None
                            else None
                        )

                        film = film_metadata.get(film_key)

                        if film is None:
                            continue

                        source_title_data = film.get("title", {})

                        source_title = (
                            source_title_data.get("text", "")
                            if isinstance(source_title_data, dict)
                            else str(source_title_data or "")
                        )

                        api_language = extract_api_language(
                            show,
                            film,
                        )

                        match = identify_movie_version(
                            source_title,
                            movie_title,
                            aliases=aliases,
                            source_language=api_language,
                        )

                        if not match:
                            continue

                        language = match["language"]
                        show_id = show.get("id")

                        starts_at = (
                            show.get("schedule", {}).get("startsAt")
                        )

                        if not show_id or not starts_at:
                            continue

                        start_datetime = datetime.fromisoformat(
                            starts_at.replace("Z", "+00:00")
                        ).astimezone(UK_TZ)

                        discovered[str(show_id)] = MovieShow(
                            source_screening_id=str(show_id),
                            source_venue_id=source_id,
                            movie_title=movie_title,
                            screening_date=(
                                start_datetime.date().isoformat()
                            ),
                            start_time=start_datetime.strftime("%H:%M"),
                            language=language,
                            booking_url=(
                                "https://web.cineworld.co.uk/order/showtimes/"
                                + str(show_id)
                                + "/seats"
                            ),
                            source_film_id=(
                                str(film_id)
                                if film_id is not None
                                else None
                            ),
                            source_movie_title=source_title,
                        )

                        if language:
                            self.diagnostics[
                                "matched_languages"
                            ].add(language)

                except Exception as error:
                    self.diagnostics["requests_failed"] += 1

                    error_message = (
                        f"{venue.name} ({cinema_id}) "
                        f"{business_date}: "
                        f"{type(error).__name__}: "
                        f"{str(error)[:300]}"
                    )

                    self.diagnostics["errors"].append(error_message)

                    print(
                        "CINEWORLD_REQUEST_ERROR:",
                        error_message,
                    )

                finally:
                    time.sleep(0.15)

            print(f"CINEWORLD_DATE_COMPLETED: {business_date}")

            current_date += timedelta(days=1)

        self.diagnostics["matching_showtimes"] = len(discovered)

        diagnostic_output = dict(self.diagnostics)

        diagnostic_output["film_titles"] = sorted(
            diagnostic_output["film_titles"]
        )[:100]

        diagnostic_output["matched_languages"] = sorted(
            diagnostic_output["matched_languages"]
        )

        metadata = diagnostic_output["candidate_film_metadata"]

        diagnostic_output["candidate_film_count"] = len(metadata)

        diagnostic_output["candidate_film_metadata"] = list(
            metadata.values()
        )[:30]

        print(
            "CINEWORLD_DIAGNOSTICS:",
            json.dumps(diagnostic_output, ensure_ascii=False),
        )

        return list(discovered.values())

    @staticmethod
    def _money_to_number(value):
        if value is None:
            return None

        try:
            number = float(value)

            if number < 0:
                return None

            return number

        except (TypeError, ValueError):
            return None

    @staticmethod
    def _read_ticket_name(value):
        if isinstance(value, dict):
            return (
                value.get("text")
                or value.get("name")
                or value.get("label")
                or ""
            )

        if isinstance(value, str):
            return value

        return ""

    def capture_seat_map(self, showtime_id):
        """Capture and normalize one screening's seat map."""

        url = (
            API_BASE
            + f"showtimes/{showtime_id}/seat-availability"
        )

        for attempt in range(MAX_REQUEST_ATTEMPTS):
            try:
                response = self.session.get(
                    url,
                    headers=self._get_headers(),
                    timeout=REQUEST_TIMEOUT,
                )

                if response.status_code == 429:
                    return {
                        "success": False,
                        "reason": "RATE_LIMIT",
                        "showtime_id": str(showtime_id),
                    }

                if response.status_code >= 500:
                    if attempt < MAX_REQUEST_ATTEMPTS - 1:
                        time.sleep(RETRY_DELAYS[attempt])
                        continue

                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                    }

                if response.status_code != 200:
                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                    }

                payload = response.json()
                seats = payload.get("seatAvailabilities", [])

                if not isinstance(seats, list) or not seats:
                    return {
                        "success": False,
                        "reason": "NO_SEATS",
                        "showtime_id": str(showtime_id),
                    }

                status_map = {
                    "available": "available",
                    "sold": "sold",
                    "held": "held",
                    "reserved": "held",
                    "house": "house",
                    "broken": "blocked",
                    "blocked": "blocked",
                }

                seat_statuses = {}

                for seat in seats:
                    seat_id = seat.get("seatId") or seat.get("id")

                    if not seat_id:
                        continue

                    raw_status = str(
                        seat.get("status", "unknown")
                    ).strip().lower()

                    seat_statuses[str(seat_id)] = status_map.get(
                        raw_status,
                        "unknown",
                    )

                if not seat_statuses:
                    return {
                        "success": False,
                        "reason": "NO_USABLE_SEATS",
                        "showtime_id": str(showtime_id),
                    }

                counts = Counter(seat_statuses.values())

                sold = counts["sold"]
                available = counts["available"]

                occupancy = None

                if sold + available:
                    occupancy = round(
                        sold / (sold + available) * 100,
                        2,
                    )

                return {
                    "success": True,
                    "captured_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "showtime_id": str(showtime_id),
                    "total_seats": len(seat_statuses),
                    "seat_statuses": seat_statuses,
                    "sold_seats": sold,
                    "available_seats": available,
                    "held_seats": counts["held"],
                    "house_seats": counts["house"],
                    "blocked_seats": counts["blocked"],
                    "unknown_seats": counts["unknown"],
                    "occupancy": occupancy,
                    "cache_status": response.headers.get(
                        "CF-Cache-Status",
                        "Unknown",
                    ),
                }

            except Exception as error:
                if attempt < MAX_REQUEST_ATTEMPTS - 1:
                    time.sleep(RETRY_DELAYS[attempt])
                    continue

                return {
                    "success": False,
                    "reason": (
                        f"{type(error).__name__}: "
                        f"{str(error)[:200]}"
                    ),
                    "showtime_id": str(showtime_id),
                }

        return {
            "success": False,
            "reason": "MAX_RETRIES_EXCEEDED",
            "showtime_id": str(showtime_id),
        }

    @staticmethod
    def get_standard_adult_price(
        price_result,
        screening_format=None,
    ):
        """
        Select an unrestricted default Adult face price.

        Superscreen screenings prefer Adult Superscreen.
        Other screenings prefer Adult.

        If the preferred category is unavailable, use the
        other qualifying Adult category as a fallback.

        Booking fees are excluded from the face price.
        """

        if not price_result or not price_result.get("success"):
            return None

        def normalize(value):
            if isinstance(value, dict):
                value = (
                    value.get("text")
                    or value.get("name")
                    or value.get("label")
                    or value.get("value")
                    or ""
                )

            value = str(value or "").strip().casefold()
            return " ".join(value.split())

        candidates = {
            "adult": [],
            "adult superscreen": [],
        }

        for item in price_result.get("ticket_prices", []):
            if not isinstance(item, dict):
                continue

            names = {
                normalize(item.get("name")),
                normalize(item.get("long_description")),
            }

            category = None

            if "adult superscreen" in names:
                category = "adult superscreen"
            elif "adult" in names:
                category = "adult"

            if category is None:
                continue

            if item.get("is_default") is not True:
                continue

            if item.get("restricted_to_members") is True:
                continue

            if item.get("third_party_member_scheme_id"):
                continue

            if item.get("voucher_type_codes"):
                continue

            if item.get("restrictions"):
                continue

            price = item.get("price_including_tax")

            try:
                price = float(price)
            except (TypeError, ValueError):
                continue

            if price <= 0:
                continue

            candidates[category].append(price)

        format_name = normalize(screening_format)

        if "superscreen" in format_name:
            preferred_order = [
                "adult superscreen",
                "adult",
            ]
        else:
            preferred_order = [
                "adult",
                "adult superscreen",
            ]

        for category in preferred_order:
            if candidates[category]:
                return min(candidates[category])

        return None

    def close(self):
        """Close the underlying HTTP session."""

        session = getattr(self, "session", None)

        if session is not None:
            session.close()