"""Offline Vue payload-to-collection integration.

This module only combines supplied fixture/approved payload objects. It performs
no network requests and is not a live Vue collector.
"""
from collectors.base import CollectionResult
from collectors.vue_payloads import (
    parse_uk_cinemas,
    parse_vue_films,
    parse_vue_showing_groups,
    filter_vue_showtimes,
)


def build_vue_collection_result(
    cinema_payload,
    film_payloads_by_venue,
    showing_groups_by_venue_film,
    movie_title,
    start_date,
    end_date,
    aliases=None,
):
    """Build a runner-compatible result from already obtained Vue payloads.

    film_payloads_by_venue: {venue_id: film-list response}
    showing_groups_by_venue_film: {(venue_id, film_id): showing-groups response}
    Missing venue/film payloads are treated as incomplete discovery, not as
    proof that a cinema has no screenings.
    """
    venues = parse_uk_cinemas(cinema_payload)
    errors = []
    shows = []

    for venue in venues:
        film_payload = (film_payloads_by_venue or {}).get(
            venue.source_venue_id
        )
        if film_payload is None:
            errors.append(
                f"Vue film payload missing for venue {venue.source_venue_id}"
            )
            continue

        films = parse_vue_films(
            film_payload,
            movie_title,
            aliases=aliases or [],
        )
        for film in films:
            film_id = str(film.get("filmId") or film.get("id") or "")
            group_payload = (showing_groups_by_venue_film or {}).get(
                (venue.source_venue_id, film_id)
            )
            if group_payload is None:
                errors.append(
                    f"Vue showing-group payload missing for venue "
                    f"{venue.source_venue_id}, film {film_id}"
                )
                continue
            shows.extend(parse_vue_showing_groups(
                group_payload,
                venue.source_venue_id,
                venue.name,
                film,
                movie_title,
            ))

    shows = filter_vue_showtimes(shows, start_date, end_date)
    # A missing payload makes this a partial collection; an empty but complete
    # response is a successful discovery with zero matching screenings.
    return CollectionResult(
        operator_code="vue",
        success=not errors,
        venues=venues,
        screenings=shows,
        errors=errors,
    )
