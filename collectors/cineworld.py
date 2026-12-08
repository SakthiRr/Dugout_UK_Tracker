
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from curl_cffi import requestss

from collectors.base import CinemaCollector, CinemaVenue, MovieShow
from tracker.movies import normalize_title


HOME_URL = "https://web.cineworld.co.uk/"
API_BASE = "https://digital-api.cineworld.co.uk/ocapi/v1/"

UK_TZ = ZoneInfo("Europe/London")


class CineworldCollector(CinemaCollector):

    operator_code = "cineworld"

    def __init__(self):
        self.session = requests.Session(impersonate="chrome")
        self.headers = None
        self._venues = None

    def _get_headers(self):
        if self.headers:
            return self.headers

        response = self.session.get(HOME_URL, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        script = soup.select_one("script#__NEXT_DATA__")

        if not script:
            raise RuntimeError("Cineworld guest token not found.")

        import json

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
            timeout=30,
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
        return venues

    def discover_showtimes(self, movie_title, start_date, end_date):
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

        venues_by_id = {
            venue.source_venue_id: venue
            for venue in self._venues
        }

        discovered = {}

        current_date = start

        while current_date <= end:
            business_date = current_date.isoformat()

            for source_id, venue in venues_by_id.items():
                cinema_id = source_id.zfill(3)

                try:
                    response = self.session.get(
                        API_BASE
                        + f"showtimes/by-business-date/{business_date}",
                        params={"siteIds": cinema_id},
                        headers=headers,
                        timeout=30,
                    )

                    if response.status_code != 200:
                        print(
                            "Cineworld discovery failed:",
                            venue.name,
                            response.status_code,
                        )
                        continue

                    payload = response.json()

                    films = {
                        film.get("id"): film.get(
                            "title", {}
                        ).get("text", "")
                        for film in payload.get(
                            "relatedData", {}
                        ).get("films", [])
                    }

                    for show in payload.get("showtimes", []):
                        film_name = films.get(show.get("filmId"), "")

                        if normalize_title(film_name) != target:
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

                        discovered[show_id] = MovieShow(
                            source_screening_id=str(show_id),
                            source_venue_id=source_id,
                            movie_title=film_name,
                            screening_date=start_datetime.date().isoformat(),
                            start_time=start_datetime.strftime("%H:%M"),
                            booking_url=(
                                "https://web.cineworld.co.uk/order/showtimes/"
                                + str(show_id)
                                + "/seats"
                            ),
                        )

                except Exception as error:
                    print(
                        "Cineworld error:",
                        venue.name,
                        type(error).__name__,
                    )

                # Gentle pacing between cinema requests.
                import time
                time.sleep(0.15)

            current_date += timedelta(days=1)

        return list(discovered.values())

    def close(self):
        self.session.close()
