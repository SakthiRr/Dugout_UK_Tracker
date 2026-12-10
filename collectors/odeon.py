import base64
import json
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from curl_cffi import requests

from collectors.base import CinemaCollector, CinemaVenue, MovieShow
from tracker.movies import normalize_title


HOME_URL = "https://www.odeon.co.uk/my-account/"
FALLBACK_API_BASE = (
    "https://vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/"
)

UK_TZ = ZoneInfo("Europe/London")
REQUEST_TIMEOUT = 30
REQUEST_GAP_SECONDS = 0.5
MAX_ATTEMPTS = 3


def extract_initial_data(html):
    match = re.search(
        r"window\.initialData\s*=",
        html,
    )

    if not match:
        raise RuntimeError(
            "ODEON bootstrap data was not found."
        )

    start = html.find("{", match.end())

    if start < 0:
        raise RuntimeError(
            "ODEON bootstrap JSON was not found."
        )

    depth = 0
    quoted = False
    escaped = False

    for end in range(start, len(html)):
        char = html[end]

        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False

        elif char == '"':
            quoted = True

        elif char == "{":
            depth += 1

        elif char == "}":
            depth -= 1

            if depth == 0:
                return json.loads(
                    html[start:end + 1]
                )

    raise RuntimeError(
        "ODEON bootstrap data was incomplete."
    )


def read_text(value):
    if isinstance(value, str):
        return value.strip()

    if isinstance(value, dict):
        for key in (
            "text",
            "name",
            "label",
            "value",
        ):
            result = value.get(key)

            if isinstance(result, str) and result.strip():
                return result.strip()

    return ""


def matching_movie(
    source_title,
    requested_title,
    aliases=None,
):
    source = normalize_title(source_title)

    targets = {
        normalize_title(requested_title),
    }

    for alias in aliases or []:
        normalized = normalize_title(alias)

        if normalized:
            targets.add(normalized)

    targets.discard("")

    if source in targets:
        return {
            "matched": True,
            "language": None,
        }

    match = re.fullmatch(
        r"\s*(.*?)\s*[\(\[]\s*([^\)\]]+)\s*[\)\]]\s*",
        source_title or "",
    )

    if not match:
        return None

    base_title = normalize_title(match.group(1))
    version = match.group(2).strip()

    if base_title in targets and version:
        return {
            "matched": True,
            "language": version,
        }

    return None


def extract_language(*objects):
    keys = {
        "language",
        "languagename",
        "languagecode",
        "audiolanguage",
        "spokenlanguage",
        "filmlanguage",
    }

    for obj in objects:
        if not isinstance(obj, dict):
            continue

        for key, value in obj.items():
            normalized = key.casefold().replace("_", "")

            if normalized in keys:
                result = read_text(value)

                if result:
                    return result

    return None


class OdeonCollector(CinemaCollector):

    operator_code = "odeon"

    def __init__(self):
        # Keep the browser fingerprint and generated headers consistent.
        self.session = requests.Session(
            impersonate="chrome150"
        )

        self.headers = None
        self.api_base = None
        self._guest_token = None
        self._guest_token_expires_at = None
        self._venues = None

        self.diagnostics = {
            "bootstrap_status": None,
            "api_base": None,
            "requests_attempted": 0,
            "requests_successful": 0,
            "requests_failed": 0,
            "request_retries": 0,
            "showtimes_returned": 0,
            "matching_showtimes": 0,
            "errors": [],
            "matched_languages": set(),
        }

    @staticmethod
    def _jwt_expiry(token):
        """Read the exp claim without treating the JWT as trusted data."""
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            claims = json.loads(
                base64.urlsafe_b64decode(payload.encode("ascii"))
            )
            expiry = claims.get("exp")
            return float(expiry) if expiry is not None else None
        except (IndexError, ValueError, TypeError, json.JSONDecodeError):
            return None

    def _connect(self, force_refresh=False):
        now = time.time()
        token_is_fresh = (
            self._guest_token
            and self._guest_token_expires_at is not None
            and self._guest_token_expires_at - now > 3600
        )
        if not force_refresh and token_is_fresh and self.headers:
            return

        response = self.session.get(
            HOME_URL,
            timeout=REQUEST_TIMEOUT,
            headers={
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,image/avif,"
                    "image/webp,*/*;q=0.8"
                ),
                "Accept-Language": "en-GB,en;q=0.9",
                "Upgrade-Insecure-Requests": "1",
            },
        )

        self.diagnostics["bootstrap_status"] = response.status_code

        if response.status_code != 200:
            preview = (
                response.text or ""
            ).replace("\\n", " ")[:250]
            raise RuntimeError(
                "ODEON bootstrap request failed: "
                f"HTTP {response.status_code}; "
                f"URL: {HOME_URL}; response: {preview}"
            )

        data = extract_initial_data(response.text)
        api = data.get("api") or {}
        token = api.get("authToken")
        region = api.get("regionCode") or "UK"

        if not isinstance(token, str) or not token:
            raise RuntimeError(
                "ODEON guest token was not found in the bootstrap data."
            )

        expires_at = self._jwt_expiry(token)
        if expires_at is None or expires_at <= now:
            raise RuntimeError(
                "ODEON guest token has no readable future expiry."
            )

        api_url = api.get("apiUrl")
        if isinstance(api_url, str) and api_url.strip():
            base = api_url.strip().rstrip("/")
            if not base.endswith("/ocapi/v1"):
                base += "/ocapi/v1"
            self.api_base = base + "/"
        else:
            self.api_base = FALLBACK_API_BASE

        self._guest_token = token
        self._guest_token_expires_at = expires_at
        self.headers = {
            "Authorization": f"Bearer {token}",
            "connect-region-code": region,
            "Accept": "application/json",
            "Origin": "https://www.odeon.co.uk",
            "Referer": HOME_URL,
            "Accept-Language": "en-GB,en;q=0.9",
        }
        self.diagnostics["api_base"] = self.api_base

        print("ODEON_BOOTSTRAP_SUCCESS")
        print(
            "ODEON_TOKEN_EXPIRES_AT:",
            datetime.fromtimestamp(expires_at, UK_TZ).isoformat(),
        )
        print("ODEON_API_BASE:", self.api_base)

    def _get(self, path, params=None):
        self._connect()
        url = self.api_base + path.lstrip("/")
        token_refresh_attempted = False

        for attempt in range(MAX_ATTEMPTS):
            self.diagnostics["requests_attempted"] += 1
            response = self.session.get(
                url,
                params=params,
                headers=self.headers,
                timeout=REQUEST_TIMEOUT,
            )

            if response.status_code == 401 and not token_refresh_attempted:
                # A 401 means the API rejected authentication. Refresh once;
                # a 403 is deliberately not retried or treated as token expiry.
                token_refresh_attempted = True
                self._connect(force_refresh=True)
                self.diagnostics["request_retries"] += 1
                continue

            if (
                response.status_code in (429, 502, 503, 504)
                and attempt < MAX_ATTEMPTS - 1
            ):
                self.diagnostics["request_retries"] += 1
                wait_seconds = 2 * (attempt + 1)
                print(
                    "ODEON_RETRY:", path, response.status_code,
                    "waiting", wait_seconds, "seconds",
                )
                time.sleep(wait_seconds)
                continue

            if response.status_code != 200:
                self.diagnostics["requests_failed"] += 1
                preview = (
                    response.text or ""
                ).replace("\\n", " ")[:200]
                raise RuntimeError(
                    f"ODEON API HTTP {response.status_code}: "
                    f"{path}; response: {preview}"
                )

            self.diagnostics["requests_successful"] += 1
            try:
                return response.json()
            except ValueError as error:
                raise RuntimeError(
                    f"ODEON returned invalid JSON for {path}."
                ) from error

        self.diagnostics["requests_failed"] += 1
        raise RuntimeError(f"ODEON maximum retries exceeded: {path}")

    @staticmethod
    def _items(payload, *keys):
        if not isinstance(payload, dict):
            return []

        for key in keys:
            value = payload.get(key)

            if isinstance(value, list):
                return value

        return []

    def discover_venues(self):
        payload = self._get("sites")

        sites = self._items(
            payload,
            "sites",
            "items",
            "value",
        )

        venues = []

        for site in sites:
            if not isinstance(site, dict):
                continue

            source_id = (
                site.get("id")
                or site.get("siteId")
            )

            if source_id is None:
                continue

            source_id = str(source_id)

            if source_id.isdigit():
                source_id = source_id.zfill(3)

            name = read_text(site.get("name"))

            if not name:
                continue

            contact = site.get("contactDetails") or {}
            address_data = contact.get("address") or {}

            address = (
                address_data.get("line1")
                or address_data.get("addressLine1")
            )

            city = (
                address_data.get("city")
                or address_data.get("town")
            )

            postcode = (
                address_data.get("postcode")
                or address_data.get("postalCode")
            )

            venues.append(
                CinemaVenue(
                    source_venue_id=source_id,
                    name=name,
                    city=city,
                    postcode=postcode,
                    address=address,
                )
            )

        if not venues:
            raise RuntimeError(
                "ODEON returned no usable UK cinema records."
            )

        self._venues = venues

        print(
            "ODEON_VENUES_DISCOVERED:",
            len(venues),
        )

        return venues

    def discover_showtimes(
        self,
        movie_title,
        start_date,
        end_date,
        aliases=None,
    ):
        if not normalize_title(movie_title):
            raise ValueError(
                "A valid movie title is required."
            )

        start = datetime.strptime(
            start_date,
            "%Y-%m-%d",
        ).date()

        end = datetime.strptime(
            end_date,
            "%Y-%m-%d",
        ).date()

        if end < start:
            raise ValueError(
                "End date cannot be before start date."
            )

        if self._venues is None:
            self.discover_venues()

        discovered = {}
        current_date = start

        while current_date <= end:
            business_date = current_date.isoformat()

            print(
                "ODEON_DATE_STARTED:",
                business_date,
            )

            for venue in self._venues:
                try:
                    payload = self._get(
                        (
                            "showtimes/by-business-date/"
                            f"{business_date}"
                        ),
                        params={
                            "siteIds": venue.source_venue_id,
                        },
                    )

                    related = payload.get("relatedData") or {}
                    films = related.get("films", [])

                    films_by_id = {}

                    for film in films:
                        if not isinstance(film, dict):
                            continue

                        film_id = film.get("id")

                        source_title = read_text(
                            film.get("title")
                        )

                        if film_id is None or not source_title:
                            continue

                        match = matching_movie(
                            source_title,
                            movie_title,
                            aliases,
                        )

                        if match:
                            films_by_id[str(film_id)] = {
                                "title": source_title,
                                "language": (
                                    extract_language(film)
                                    or match["language"]
                                ),
                            }

                    showtimes = self._items(
                        payload,
                        "showtimes",
                    )

                    self.diagnostics[
                        "showtimes_returned"
                    ] += len(showtimes)

                    for show in showtimes:
                        if not isinstance(show, dict):
                            continue

                        film_id = show.get("filmId")

                        film = films_by_id.get(
                            str(film_id)
                        )

                        if not film:
                            continue

                        show_id = (
                            show.get("id")
                            or show.get("ID")
                        )

                        schedule = show.get("schedule") or {}

                        starts_at = (
                            schedule.get("startsAt")
                            or show.get("startsAt")
                            or show.get("Showtime")
                        )

                        if not show_id or not starts_at:
                            continue

                        start_datetime = datetime.fromisoformat(
                            str(starts_at).replace(
                                "Z",
                                "+00:00",
                            )
                        )

                        if start_datetime.tzinfo is None:
                            start_datetime = start_datetime.replace(
                                tzinfo=UK_TZ
                            )

                        start_datetime = start_datetime.astimezone(
                            UK_TZ
                        )

                        language = (
                            extract_language(show)
                            or film["language"]
                        )

                        screening_format = (
                            read_text(show.get("format"))
                            or read_text(
                                show.get("screeningFormat")
                            )
                            or None
                        )

                        discovered[str(show_id)] = MovieShow(
                            source_screening_id=str(show_id),
                            source_venue_id=venue.source_venue_id,
                            movie_title=movie_title,
                            screening_date=(
                                start_datetime.date().isoformat()
                            ),
                            start_time=start_datetime.strftime(
                                "%H:%M"
                            ),
                            format=screening_format,
                            language=language,
                            booking_url=(
                                "https://www.odeon.co.uk/"
                            ),
                            source_film_id=str(film_id),
                            source_movie_title=film["title"],
                        )

                        if language:
                            self.diagnostics[
                                "matched_languages"
                            ].add(language)

                except Exception as error:
                    message = (
                        f"{venue.name} "
                        f"({venue.source_venue_id}) "
                        f"{business_date}: "
                        f"{type(error).__name__}: "
                        f"{str(error)[:250]}"
                    )

                    self.diagnostics["errors"].append(
                        message
                    )

                    print(
                        "ODEON_REQUEST_ERROR:",
                        message,
                    )

                time.sleep(REQUEST_GAP_SECONDS)

            print(
                "ODEON_DATE_COMPLETED:",
                business_date,
            )

            current_date += timedelta(days=1)

        self.diagnostics["matching_showtimes"] = len(
            discovered
        )

        output = dict(self.diagnostics)
        output["matched_languages"] = sorted(
            output["matched_languages"]
        )

        print(
            "ODEON_DIAGNOSTICS:",
            json.dumps(
                output,
                ensure_ascii=False,
                default=str,
            ),
        )

        return list(discovered.values())

    def close(self):
        if self.session:
            self.session.close()