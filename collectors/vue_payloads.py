"""Offline parsers for Vue UK public-page response shapes.

This module deliberately performs no network requests and no booking actions.
The response shapes are based on third-party research and must be revalidated
against an authorised source before production collection is enabled.
"""
from datetime import datetime
from urllib.parse import urljoin

from collectors.base import CinemaVenue, MovieShow
from tracker.movies import normalize_title

VUE_BASE_URL = "https://www.myvue.com"


def _items(payload, *keys):
    value = payload
    for key in keys:
        if not isinstance(value, dict):
            return []
        value = value.get(key)
    return value if isinstance(value, list) else []


def _currency(item):
    for key in ("venueCurrency", "currency", "currencyCode"):
        value = item.get(key)
        if isinstance(value, dict):
            value = value.get("code") or value.get("symbol") or value.get("name")
        if value:
            return str(value).strip().upper()
    return ""


def parse_uk_cinemas(payload):
    """Return GBP Vue venues only; EUR/unknown currency entries are excluded."""
    groups = _items(payload, "result")
    venues = []

    for group in groups:
        entries = group.get("cinemas", []) if isinstance(group, dict) else []
        if not isinstance(entries, list):
            continue

        for item in entries:
            if not isinstance(item, dict):
                continue
            currency = _currency(item)
            if currency not in {"GBP", "£", "GBP£"}:
                continue

            venue_id = item.get("cinemaId") or item.get("id")
            name = item.get("cinemaName") or item.get("name")
            if not venue_id or not name:
                continue

            address = item.get("address")
            if isinstance(address, dict):
                address = ", ".join(
                    str(address.get(k)).strip()
                    for k in ("addressLine1", "addressLine2", "town", "postcode")
                    if address.get(k)
                )

            venues.append(CinemaVenue(
                source_venue_id=str(venue_id),
                name=str(name).strip(),
                city=str(item.get("city") or item.get("town") or "") or None,
                postcode=str(item.get("postcode") or "") or None,
                address=str(address).strip() if address else None,
            ))

    # Preserve source order while removing duplicate venue IDs.
    unique = {}
    for venue in venues:
        unique.setdefault(venue.source_venue_id, venue)
    return list(unique.values())


def _title_matches(source_title, requested_title, aliases=None):
    source = normalize_title(source_title or "")
    targets = {normalize_title(requested_title or "")}
    targets.update(normalize_title(x) for x in (aliases or []))
    targets.discard("")
    if not source or not targets:
        return False
    if source in targets:
        return True

    # Vue may append language/version descriptors in brackets.
    import re
    match = re.fullmatch(r"\s*(.*?)\s*[\(\[]\s*([^\)\]]+)\s*[\)\]]\s*", source_title or "")
    return bool(match and normalize_title(match.group(1)) in targets)



def parse_vue_dates(payload):
    """Extract advertised dates while retaining only valid ISO date strings."""
    import re
    values = payload.get("result") or payload.get("dates") or []
    if not isinstance(values, list):
        return []
    dates = []
    for value in values:
        raw = (value.get("date") or value.get("showingDate") if isinstance(value, dict) else value)
        if isinstance(raw, str):
            match = re.match(r"^(\\d{4}-\\d{2}-\\d{2})", raw.strip())
            if match and match.group(1) not in dates:
                dates.append(match.group(1))
    return dates

def parse_vue_films(payload, movie_title, aliases=None):
    """Return matching source film objects without changing their raw fields."""
    result = payload.get("result", []) if isinstance(payload, dict) else []
    if not isinstance(result, list):
        return []
    return [
        film for film in result
        if isinstance(film, dict)
        and film.get("hasSessions", True)
        and _title_matches(
            film.get("filmTitle") or film.get("title") or film.get("name"),
            movie_title,
            aliases,
        )
        and (film.get("filmId") or film.get("id"))
    ]


def parse_vue_showing_groups(
    payload,
    cinema_id,
    cinema_name,
    film,
    requested_title,
):
    """Map Vue date-group/session data into Dugout MovieShow records."""
    groups = payload.get("result", []) if isinstance(payload, dict) else []
    if not isinstance(groups, list):
        return []

    film_id = str(film.get("filmId") or film.get("id") or "")
    source_title = str(
        film.get("filmTitle") or film.get("title") or requested_title
    )
    shows = []

    for group in groups:
        if not isinstance(group, dict):
            continue
        sessions = group.get("sessions", [])
        if not isinstance(sessions, list):
            continue

        for session in sessions:
            if not isinstance(session, dict):
                continue
            session_id = session.get("sessionId") or session.get("id")
            start = session.get("startTime") or session.get("showTimeWithTimeZone")
            if not session_id or not start:
                continue
            try:
                parsed = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
            except ValueError:
                continue

            attributes = session.get("attributes") or []
            labels = [
                str(x.get("shortName") or x.get("name"))
                for x in attributes
                if isinstance(x, dict) and (x.get("shortName") or x.get("name"))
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
    """Preserve raw Vue seat status; non-zero values are NOT assumed sold."""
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
    result = payload.get("result", {}) if isinstance(payload, dict) else {}
    tickets = result if isinstance(result, list) else []
    if isinstance(result, dict):
        for key in ("tickets", "items", "ticketTiers"):
            if isinstance(result.get(key), list):
                tickets = result[key]
                break
    if not tickets and isinstance(payload, dict):
        for key in ("tickets", "items", "ticketTiers"):
            if isinstance(payload.get(key), list):
                tickets = payload[key]
                break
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
