"""Small read-only ODEON discovery test via Showtimes API v5.

The test performs cinema discovery, film-title search and one showtime query.
It never calls seat, order, basket, reservation, hold or payment endpoints.
"""
import argparse
import json
from collectors.odeon_showtimes_api import OdeonShowtimesAPI, ShowtimesAPIError


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--movie", required=True)
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--release-year", type=int)
    args = parser.parse_args()

    api = OdeonShowtimesAPI()
    print("SOURCE: Showtimes API v5")
    print("CHAIN: odeon_gb")
    print("DATA_SCOPE: cinema and showtime discovery only")

    cinemas, cinema_meta = api.discover_odeon_cinemas()
    print("ODEON_CINEMAS_RETURNED:", len(cinemas))
    print("ODEON_CINEMA_PAGINATION:", json.dumps(cinema_meta))
    for cinema in cinemas[:10]:
        print("ODEON_CINEMA:", json.dumps({
            "id": cinema.get("id"),
            "name": cinema.get("name"),
            "address": cinema.get("address"),
            "closed": cinema.get("closed"),
            "link": cinema.get("link"),
        }, ensure_ascii=False))

    films, film_meta = api.search_films(args.movie)
    print("FILM_MATCHES:", len(films))
    print("FILM_SEARCH_META:", json.dumps(film_meta, ensure_ascii=False))
    for film in films:
        print("FILM_CANDIDATE:", json.dumps({
            "id": film.get("id"),
            "title": film.get("title"),
            "original_title": film.get("original_title"),
            "release_year": film.get("release_year"),
            "runtime": film.get("runtime"),
            "showtimes_count": film.get("showtimes_count"),
        }, ensure_ascii=False))

    matches = [
        film for film in films
        if args.release_year is None or film.get("release_year") == args.release_year
    ]
    if not matches:
        print("RESULT: NO_UNAMBIGUOUS_FILM_MATCH")
        print("Choose the correct candidate/release year before showtime lookup.")
        print("API_REQUESTS_USED:", api.requests_made)
        return

    if len(matches) > 1:
        print("RESULT: MULTIPLE_FILM_MATCHES")
        print("Set --release-year or refine the title; no showtime query made.")
        print("API_REQUESTS_USED:", api.requests_made)
        return

    film = matches[0]
    print("SELECTED_FILM:", json.dumps(film, ensure_ascii=False))
    showtimes, showtime_meta = api.discover_movie_showtimes(
        film["id"], args.start_date, args.end_date
    )
    print("ODEON_SHOWTIMES_RETURNED:", len(showtimes))
    print("SHOWTIME_META:", json.dumps(showtime_meta, ensure_ascii=False))
    for showtime in showtimes[:100]:
        print("ODEON_SHOWTIME:", json.dumps({
            "id": showtime.get("id"),
            "cinema_id": showtime.get("cinema_id"),
            "film_ids": showtime.get("film_ids"),
            "starts_at": showtime.get("starts_at"),
            "booking_link": showtime.get("booking_link"),
            "sold_out": showtime.get("sold_out"),
        }, ensure_ascii=False))
    print("API_REQUESTS_USED:", api.requests_made)
    print("SEAT_LEVEL_DATA: NOT_PROVIDED_BY_FREE_PLAN")
    print("TICKET_PRICES: NOT_PROVIDED_BY_FREE_PLAN")
    print("RESULT: DISCOVERY_TEST_COMPLETED")


if __name__ == "__main__":
    try:
        main()
    except (ShowtimesAPIError, ValueError) as error:
        raise SystemExit(f"TEST_FAILED: {error}")
