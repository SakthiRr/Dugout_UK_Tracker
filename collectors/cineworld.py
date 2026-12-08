

import json
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from curl_cffi import requests

from collectors.base import CinemaCollector, CinemaVenue, MovieShow
from tracker.movies import normalize_title


HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

UK_TZ = ZoneInfo("Europe/London")
REQUEST_TIMEOUT = 15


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
            "showtimes_returned": 0,
            "matching_showtimes": 0,
            "film_titles": set(),
            "candidate_film_metadata": {},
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
        token = data["props"]["pageProps"]["environment"]["gasToken"]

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

            name = site.get("name", {}).get("text", "Unknown")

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

        target = normalize_title(movie_title)

        if not target:
            raise ValueError("A valid movie title is required.")

        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()

        if end < start:
            raise ValueError("End date cannot be before start date.")

        targets = {target}

        for alias in aliases or []:
            normalized_alias = normalize_title(alias)

            if normalized_alias:
                targets.add(normalized_alias)

        venues_by_id = {
            venue.source_venue_id: venue
            for venue in self._venues
        }

        discovered = {}
        current_date = start

        while current_date <= end:
            business_date = current_date.isoformat()

            print(
                f"CINEWORLD_DATE_STARTED: {business_date}"
            )

            for source_id, venue in venues_by_id.items():
                cinema_id = source_id.zfill(3)

                self.diagnostics["requests_attempted"] += 1

                try:
                    response = self.session.get(
                        API_BASE
                        + f"showtimes/by-business-date/{business_date}",
                        params={"siteIds": cinema_id},
                        headers=headers,
                        timeout=REQUEST_TIMEOUT,
                    )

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

                    film_titles = {}

                    for film in films:
                        film_id = film.get("id")
                        title = film.get("title", {}).get("text", "")

                        if film_id is not None:
                            film_titles[str(film_id)] = title

                        if title:
                            self.diagnostics["film_titles"].add(title)

                            normalized_title = normalize_title(title)

                            # Temporary metadata collection only.
                            # No automatic language-version matching yet.
                            if any(
                                candidate in normalized_title
                                for candidate in targets
                            ):
                                key = (
                                    str(film_id)
                                    if film_id is not None
                                    else title
                                )

                                self.diagnostics[
                                    "candidate_film_metadata"
                                ][key] = film

                    showtimes = payload.get("showtimes", [])

                    self.diagnostics["showtimes_returned"] += len(
                        showtimes
                    )

                    for show in showtimes:
                        film_id = show.get("filmId")
                        film_name = film_titles.get(str(film_id), "")

                        if normalize_title(film_name) not in targets:
                            continue

                        show_id = show.get("id")
                        starts_at = show.get(
                            "schedule", {}
                        ).get("startsAt")

                        if not show_id or not starts_at:
                            continue

                        start_datetime = datetime.fromisoformat(
                            starts_at.replace("Z", "+00:00")
                        ).astimezone(UK_TZ)

                        discovered[str(show_id)] = MovieShow(
                            source_screening_id=str(show_id),
                            source_venue_id=source_id,
                            movie_title=film_name,
                            screening_date=(
                                start_datetime.date().isoformat()
                            ),
                            start_time=start_datetime.strftime("%H:%M"),
                            booking_url=(
                                "https://web.cineworld.co.uk/order/showtimes/"
                                + str(show_id)
                                + "/seats"
                            ),
                        )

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

            print(
                f"CINEWORLD_DATE_COMPLETED: {business_date}"
            )

            current_date += timedelta(days=1)

        self.diagnostics["matching_showtimes"] = len(discovered)

        metadata = self.diagnostics["candidate_film_metadata"]

        diagnostic_output = dict(self.diagnostics)

        diagnostic_output["film_titles"] = sorted(
            diagnostic_output["film_titles"]
        )[:100]

        diagnostic_output["candidate_film_count"] = len(metadata)

        diagnostic_output["candidate_film_metadata"] = list(
            metadata.values()
        )[:30]

        print(
            "CINEWORLD_DIAGNOSTICS:",
            json.dumps(diagnostic_output, ensure_ascii=False),
        )

        return list(discovered.values())

    def close(self):
        self.session.close()
