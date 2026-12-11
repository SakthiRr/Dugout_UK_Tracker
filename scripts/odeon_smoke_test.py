"""One-cinema, read-only ODEON smoke test.

Tests the existing guest-session collector against ODEON London Leicester Square
(ID 153). It never creates a basket, order, reservation, or payment.
"""
import argparse
import json
import time
from datetime import date, timedelta

from collectors.odeon import matching_movie, read_text
from collectors.odeon_sales import OdeonSalesCollector


CINEMA_ID = "153"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--movie", default="King")
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    args = parser.parse_args()

    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)
    if end < start:
        parser.error("End date cannot be before start date.")

    collector = OdeonSalesCollector()
    matching = []
    dates_checked = 0

    try:
        # Establish the normal guest session once. A 403 is reported and stops.
        collector._connect()
        print("ODEON_BOOTSTRAP_STATUS:", collector.diagnostics["bootstrap_status"])
        print("ODEON_TEST_CINEMA: London Leicester Square (ID 153)")

        current = start
        while current <= end:
            business_date = current.isoformat()
            print("CHECKING_DATE:", business_date)
            payload = collector._get(
                f"showtimes/by-business-date/{business_date}",
                params={"siteIds": CINEMA_ID},
            )
            dates_checked += 1

            related = payload.get("relatedData") or {}
            films = related.get("films") or []
            films_by_id = {}
            for film in films:
                if not isinstance(film, dict):
                    continue
                film_id = film.get("id")
                title = read_text(film.get("title"))
                if film_id is None or not title:
                    continue
                if matching_movie(title, args.movie):
                    films_by_id[str(film_id)] = title

            showtimes = payload.get("showtimes") or []
            print("SHOWTIMES_RETURNED:", len(showtimes))
            for show in showtimes:
                if not isinstance(show, dict):
                    continue
                film_id = show.get("filmId")
                title = films_by_id.get(str(film_id))
                show_id = show.get("id") or show.get("ID")
                if title and show_id is not None:
                    schedule = show.get("schedule") or {}
                    starts_at = (
                        schedule.get("startsAt")
                        or show.get("startsAt")
                        or show.get("Showtime")
                    )
                    matching.append({
                        "showtime_id": str(show_id),
                        "film_title": title,
                        "business_date": business_date,
                        "starts_at": starts_at,
                    })
            current += timedelta(days=1)
            if current <= end:
                time.sleep(1.0)

        print("MATCHING_SCREENINGS:", len(matching))
        print("SCREENINGS:", json.dumps(matching, ensure_ascii=False))

        if not matching:
            print("RESULT: CONNECTION_OK_NO_MATCHING_SCREENINGS")
            return

        # Capture one matching screening only, to keep this a small smoke test.
        first = matching[0]
        showtime_id = first["showtime_id"]
        print("SEAT_TEST_SHOWTIME_ID:", showtime_id)

        seats = collector.capture_seat_map(showtime_id)
        if seats.get("success"):
            print("SEAT_CAPTURE: SUCCESS")
            for key in (
                "total_seats", "sold_seats", "available_seats",
                "held_seats", "house_seats", "blocked_seats",
                "unknown_seats", "occupancy",
            ):
                print(f"SEAT_{key.upper()}:", seats.get(key))
        else:
            print("SEAT_CAPTURE: NOT_CONFIRMED")
            print("SEAT_REASON:", seats.get("reason"))

        prices = collector.capture_ticket_prices(showtime_id)
        if prices.get("success"):
            print("PRICE_CAPTURE: SUCCESS")
            print("PRICE_CURRENCY:", prices.get("currency"))
            print("PRICE_OPTIONS:", len(prices.get("ticket_prices") or []))
            for item in (prices.get("ticket_prices") or [])[:20]:
                print("PRICE_OPTION:", json.dumps({
                    "name": item.get("name"),
                    "price_including_tax": item.get("price_including_tax"),
                    "booking_fee_including_tax": item.get("booking_fee_including_tax"),
                    "area_category_id": item.get("area_category_id"),
                    "restricted_to_members": item.get("restricted_to_members"),
                }, ensure_ascii=False))
        else:
            print("PRICE_CAPTURE: NOT_CONFIRMED")
            print("PRICE_REASON:", prices.get("reason"))

        print("RESULT: READ_ONLY_SMOKE_TEST_COMPLETED")
    finally:
        collector.close()


if __name__ == "__main__":
    main()
