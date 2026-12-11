from collectors.vue_payloads import (
    parse_uk_cinemas,
    parse_vue_films,
    parse_vue_showing_groups,
    parse_vue_dates,
    parse_vue_seat_map,
    parse_vue_ticket_prices,
    filter_vue_showtimes,
)


def test_parse_uk_cinemas_filters_non_gbp_and_deduplicates():
    payload = {"result": [
        {"cinemas": [
            {"cinemaId": "10051", "cinemaName": "Accrington", "venueCurrency": "GBP"},
            {"cinemaId": "20001", "cinemaName": "Dublin", "venueCurrency": "EUR"},
            {"cinemaId": "10051", "cinemaName": "Accrington duplicate", "venueCurrency": "GBP"},
            {"cinemaId": "10052", "cinemaName": "Missing currency"},
        ]}
    ]}
    venues = parse_uk_cinemas(payload)
    assert len(venues) == 1
    assert venues[0].source_venue_id == "10051"
    assert venues[0].name == "Accrington"


def test_parse_vue_films_matches_requested_title_and_alias():
    payload = {"result": [
        {"filmId": "F1", "filmTitle": "Example Movie", "hasSessions": True},
        {"filmId": "F2", "filmTitle": "Example Movie (Hindi)", "hasSessions": True},
        {"filmId": "F3", "filmTitle": "Other Movie", "hasSessions": True},
        {"filmId": "F4", "filmTitle": "Example Movie", "hasSessions": False},
    ]}
    matches = parse_vue_films(payload, "Example Movie", aliases=["Example Movie (Hindi)"])
    assert [x["filmId"] for x in matches] == ["F1", "F2"]


def test_parse_showing_groups_maps_screening_and_booking_url():
    film = {"filmId": "F1", "filmTitle": "Example Movie"}
    payload = {"result": [{
        "date": "2026-12-20T00:00:00",
        "sessions": [{
            "sessionId": "S123",
            "startTime": "2026-12-20T19:30:00",
            "screenName": "EPIC",
            "bookingUrl": "/book-tickets/summary/10051/F1/S123",
            "attributes": [{"name": "Dolby Atmos", "shortName": "Atmos"}],
        }]
    }]}
    shows = parse_vue_showing_groups(
        payload, "10051", "Accrington", film, "Example Movie"
    )
    assert len(shows) == 1
    assert shows[0].source_screening_id == "S123"
    assert shows[0].screening_date == "2026-12-20"
    assert shows[0].start_time == "19:30:00"
    assert shows[0].format == "Atmos"
    assert shows[0].booking_url.endswith("/book-tickets/summary/10051/F1/S123")
    assert shows[0].source_film_id == "F1"

def test_parse_vue_dates_accepts_strings_and_objects():
    assert parse_vue_dates({"result": [
        "2026-12-20T00:00:00",
        {"date": "2026-12-21T00:00:00"},
        {"showingDate": "2026-12-20"},
        "not-a-date",
    ]}) == ["2026-12-20", "2026-12-21"]


def test_parse_vue_seat_map_never_labels_unavailable_as_sold():
    seats = parse_vue_seat_map({"result": {"seatRows": [{
        "columns": [
            {"name": "A1", "seatStatus": 0},
            {"name": "A2", "seatStatus": 1},
            {"name": "A3", "seatStatus": "blocked"},
        ]
    }]}})
    assert seats[0]["sales_status"] == "AVAILABLE"
    assert seats[1]["sales_status"] == "UNKNOWN_NOT_CONFIRMED_SOLD"
    assert seats[1]["raw_status"] == 1
    assert seats[2]["sales_status"] == "UNKNOWN_NOT_CONFIRMED_SOLD"


def test_parse_vue_ticket_prices_preserves_face_prices_and_restrictions():
    tickets = parse_vue_ticket_prices({"result": {"tickets": [
        {"code": "ADULT", "name": "Adult", "priceInCents": 1299},
        {"code": "MEMBER", "name": "Member", "priceInCents": 999, "memberOnly": True},
    ]}})
    assert [x["price_pence"] for x in tickets] == [1299, 999]
    assert tickets[0]["currency"] == "GBP"
    assert tickets[1]["member_only"] is True



def test_parse_nested_vue_api_collection_shapes():
    cinemas = parse_uk_cinemas({"result": {"cinemas": {"items": [
        {"cinemaId": "10051", "cinemaName": "Accrington", "venueCurrency": "GBP"},
        {"cinemaId": "20001", "cinemaName": "Dublin", "venueCurrency": "EUR"},
    ]}}})
    assert [venue.source_venue_id for venue in cinemas] == ["10051"]

    films = parse_vue_films({"result": {"films": {"items": [
        {"filmId": "F1", "filmTitle": "Example Movie", "hasSessions": True},
        {"filmId": "F2", "filmTitle": "Other Movie", "hasSessions": True},
    ]}}}, "Example Movie")
    assert [film["filmId"] for film in films] == ["F1"]

    prices = parse_vue_ticket_prices({"result": {"tickets": {"items": [
        {"code": "ADULT", "name": "Adult", "priceInCents": 1299},
        {"code": "CHILD", "name": "Child", "priceInCents": 899},
    ]}}})
    assert [ticket["price_pence"] for ticket in prices] == [1299, 899]


def test_parse_vue_dates_uses_valid_iso_prefix_without_regex_escape_bug():
    assert parse_vue_dates({"result": [
        "2026-12-20T00:00:00Z",
        "2026-12-21",
        "invalid",
    ]}) == ["2026-12-20", "2026-12-21"]


def test_parse_vue_showing_groups_supports_alternate_start_and_screen_fields():
    film = {"filmId": "F1", "filmTitle": "Example Movie"}
    shows = parse_vue_showing_groups({"result": [{
        "sessions": [{
            "sessionId": "S2",
            "showingTime": "2026-12-22T20:00:00",
            "screen": "Screen 4",
        }]
    }]}, "10051", "Accrington", film, "Example Movie")
    assert len(shows) == 1
    assert shows[0].source_screening_id == "S2"
    assert shows[0].screen_name == "Screen 4"



def test_filter_vue_showtimes_inclusive_range_and_deduplicates():
    film = {"filmId": "F1", "filmTitle": "Example Movie"}
    payload = {"result": [
        {"sessions": [
            {"sessionId": "BEFORE", "startTime": "2026-12-19T23:00:00"},
            {"sessionId": "FIRST", "startTime": "2026-12-20T19:00:00"},
            {"sessionId": "LAST", "startTime": "2026-12-22T20:00:00"},
            {"sessionId": "AFTER", "startTime": "2026-12-23T20:00:00"},
        ]}
    ]}
    shows = parse_vue_showing_groups(
        payload, "10051", "Accrington", film, "Example Movie"
    )
    # Simulate a repeated source session in a second response page.
    shows.append(shows[1])
    filtered = filter_vue_showtimes(shows, "2026-12-20", "2026-12-22")
    assert [show.source_screening_id for show in filtered] == ["FIRST", "LAST"]


def test_filter_vue_showtimes_rejects_invalid_or_reversed_dates():
    import pytest
    with pytest.raises(ValueError):
        filter_vue_showtimes([], "20-12-2026", "2026-12-22")
    with pytest.raises(ValueError):
        filter_vue_showtimes([], "2026-12-23", "2026-12-22")
