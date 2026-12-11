"""Offline parsers for Vue UK public-page response shapes.

No network requests or booking actions are performed here. Supported response
shapes are based on third-party code research and fixtures; they still require
validation against a permitted, current Vue data source before production use.
"""
from datetime import datetime
from urllib.parse import urljoin


from collectors.base import CinemaVenue, MovieShow
from tracker.movies import normalize_title

VUE_BASE_URL = "https://www.myvue.com"


def _at_path(value, path):
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _collection(payload, paths):
    """Return the first list found at one of the supplied response paths."""
    for path in paths:
        value = _at_path(payload, path)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            for key in ("items", "results"):
                nested = value.get(key)
                if isinstance(nested, list):
                    return nested
    return []


def _currency(item):
    for key in ("venueCurrency", "currency", "currencyCode"):
        value = item.get(key)
        if isinstance(value, dict):
            value = value.get("code") or value.get("symbol") or value.get("name")
        if value:
            return str(value).strip().upper()
    return ""


def parse_uk_cinemas(payload):
    """Return GBP Vue venues only; EUR and unknown currency are excluded."""
    entries = _collection(payload, (
        ("result", "cinemas", "items"),
        ("result", "cinemas"),
        ("cinemas", "items"),
        ("cinemas",),
    ))
    if not entries:
        # Compatibility with older grouped fixtures: result=[{cinemas:[...]}].
        groups = _collection(payload, (("result",),))
        entries = [
            cinema
            for group in groups if isinstance(group, dict)
            for cinema in (group.get("cinemas") or [])
        ]

    venues = []
    for item in entries:
        if not isinstance(item, dict) or _currency(item) not in {"GBP", "£", "GBP£"}:
            continue
        venue_id = item.get("cinemaId") or item.get("id")
        name = item.get("cinemaName") or item.get("name")
        if not venue_id or not name:
            continue
        address = item.get("address")
        if isinstance(address, dict):
            address = ", ".join(
                str(address.get(key)).strip()
                for key in ("addressLine1", "addressLine2", "town", "postcode")
                if address.get(key)
            )
        venues.append(CinemaVenue(
            source_venue_id=str(venue_id),
            name=str(name).strip(),
            city=str(item.get("city") or item.get("town") or "") or None,
            postcode=str(item.get("postcode") or "") or None,
            address=str(address).strip() if address else None,
        ))

    unique = {}
    for venue in venues:
        unique.setdefault(venue.source_venue_id, venue)
    return list(unique.values())


def _title_matches(source_title, requested_title, aliases=None):
    source = normalize_title(source_title or "")
    targets = {normalize_title(requested_title or "")}
    targets.update(normalize_title(value) for value in (aliases or []))
    targets.discard("")
    if not source or not targets:
        return False
    if source in targets:
        return True

    import re
    match = re.fullmatch(r"\s*(.*?)\s*[\(\[]\s*([^\)\]]+)\s*[\)\]]\s*", source_title or "")
    return bool(match and normalize_title(match.group(1)) in targets)


def parse_vue_dates(payload):
    """Extract unique valid ISO dates from Vue's advertised date response."""
    import re
    values = _collection(payload, (
        ("result", "dates", "items"),
        ("result", "dates"),
        ("result",),
        ("dates", "items"),
        ("dates",),
    ))
    dates = []
    for value in values:
        raw = (value.get("date") or value.get("showingDate")
               if isinstance(value, dict) else value)
        if isinstance(raw, str):
            match = re.match(r"^(\d{4}-\d{2}-\d{2})", raw.strip())
            if match and match.group(1) not in dates:
                dates.append(match.group(1))
    return dates


def parse_vue_films(payload, movie_title, aliases=None):
    """Return matching source film objects without changing their raw fields."""
    films = _collection(payload, (
        ("result", "films", "items"),
        ("result", "films"),
        ("result",),
        ("films", "items"),
        ("films",),
    ))
    return [
        film for film in films
        if isinstance(film, dict)
        and film.get("hasSessions", True)
        and _title_matches(
            film.get("filmTitle") or film.get("title") or film.get("name"),
            movie_title,
            aliases,
        )
        and (film.get("filmId") or film.get("id"))
    ]


def parse_vue_showing_groups(payload, cinema_id, cinema_name, film, requested_title):
    """Map Vue date-group/session data into Dugout MovieShow records."""
    groups = _collection(payload, (
        ("result", "showingGroups", "items"),
        ("result", "showingGroups"),
        ("result",),
        ("showingGroups", "items"),
        ("showingGroups",),
    ))
    film_id = str(film.get("filmId") or film.get("id") or "")
    source_title = str(film.get("filmTitle") or film.get("title") or requested_title)
    shows = []

    for group in groups:
        if not isinstance(group, dict):
            continue
        sessions = group.get("sessions") or []
        if not isinstance(sessions, list):
            continue
        for session in sessions:
            if not isinstance(session, dict):
                continue
            session_id = session.get("sessionId") or session.get("id")
            start = (session.get("startTime") or session.get("showingTime")
                     or session.get("start") or session.get("showTimeWithTimeZone"))
            if not session_id or not start:
                continue
            try:
                parsed = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
            except ValueError:
                continue
            attributes = session.get("attributes") or []
            labels = [
                str(item.get("shortName") or item.get("name"))
                for item in attributes
                if isinstance(item, dict) and (item.get("shortName") or item.get("name"))
            ]
            booking_path = session.get("bookingUrl") or ""
            booking_url = urljoin(VUE_BASE_URL, booking_path) if booking_path else None
            shows.append(MovieShow(
                source_screening_id=str(session_id),
                source_venue_id=str(cinema_id),
                movie_title=requested_title,
                screening_date=parsed.date().isoformat(),
                start_time=parsed.strftime("%H:%M:%S"),
                screen_name=str(session.get("screenName") or session.get("screen") or "") or None,
                format=", ".join(labels) or None,
                language=None,
                booking_url=booking_url,
                source_film_id=film_id or None,
                source_movie_title=source_title,
            ))
    return shows


def parse_vue_seat_map(payload):
    """Preserve raw seat status; non-zero values are NOT assumed sold."""
    result = payload.get("result", {}) if isinstance(payload, dict) else {}
    rows = result.get("seatRows", []) if isinstance(result, dict) else []
    seats = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        columns = row.get("columns", [])
        for seat in columns if isinstance(columns, list) else []:
            if not isinstance(seat, dict) or not seat.get("name"):
                continue
            raw_status = seat.get("seatStatus")
            try:
                available = int(raw_status or 0) == 0
            except (TypeError, ValueError):
                available = False
            seats.append({
                "seat_id": str(seat["name"]),
                "raw_status": raw_status,
                "available": available,
                "sales_status": "AVAILABLE" if available else "UNKNOWN_NOT_CONFIRMED_SOLD",
                "raw_payload": seat,
            })
    return seats


def parse_vue_ticket_prices(payload):
    """Extract ticket face prices in GBP pence; preserve ticket metadata."""
    tickets = _collection(payload, (
        ("result", "tickets", "items"),
        ("result", "tickets"),
        ("result", "ticketTiers", "items"),
        ("result", "ticketTiers"),
        ("result", "items"),
        ("result",),
        ("tickets", "items"),
        ("tickets",),
        ("items",),
        ("ticketTiers", "items"),
        ("ticketTiers",),
    ))
    parsed = []
    for item in tickets:
        if not isinstance(item, dict):
            continue
        cents = item.get("priceInCents")
        if cents is None:
            cents = item.get("price")
        try:
            pence = int(cents)
        except (TypeError, ValueError):
            continue
        if pence < 0:
            continue
        parsed.append({
            "ticket_type_id": str(item.get("code") or item.get("ticketTypeId") or item.get("id") or "") or None,
            "name": str(item.get("name") or item.get("description") or "Unknown"),
            "price_pence": pence,
            "currency": "GBP",
            "member_only": item.get("memberOnly"),
            "restrictions": item.get("restrictions"),
            "area_category_id": item.get("areaCategoryCode"),
            "raw_metadata": item,
        })
    return parsed


def filter_vue_showtimes(shows, start_date, end_date):
    """Keep screenings inside an inclusive ISO date range and deduplicate IDs.

    Dates are compared as ISO YYYY-MM-DD strings after strict validation.
    The first occurrence of a source screening ID is retained.
    """
    from datetime import date

    try:
        start = date.fromisoformat(str(start_date))
        end = date.fromisoformat(str(end_date))
    except (TypeError, ValueError) as exc:
        raise ValueError("start_date and end_date must be valid ISO dates") from exc

    if end < start:
        raise ValueError("end_date must be on or after start_date")

    filtered = []
    seen = set()
    for show in shows or []:
        screening_id = getattr(show, "source_screening_id", None)
        raw_date = getattr(show, "screening_date", None)
        if not screening_id or not raw_date:
            continue
        try:
            screening_date = date.fromisoformat(str(raw_date))
        except (TypeError, ValueError):
            continue
        if not start <= screening_date <= end:
            continue
        key = str(screening_id)
        if key in seen:
            continue
        seen.add(key)
        filtered.append(show)
    return filtered
