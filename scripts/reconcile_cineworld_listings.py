"""Reconcile independent cinema listings against official Cineworld diagnostics.

This is an audit-only tool. It never inserts third-party sessions into the sales DB.
"""
import argparse
import json
import re
from pathlib import Path


def normalise(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def time_minutes(value):
    try:
        hour, minute = str(value).split(":", 1)
        hour, minute = int(hour), int(minute)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour * 60 + minute
    except (TypeError, ValueError):
        pass
    return None


def reconcile(diagnostics, listings, tolerance_minutes=5):
    """Return one audit row per independent listing candidate."""
    venues = diagnostics.get("venue_diagnostics", [])
    results = []

    for listing in listings:
        venue_name = listing.get("venue", "")
        date = listing.get("date", "")
        listed_time = listing.get("time", "")
        venue_rows = [
            row for row in venues
            if normalise(row.get("venue_name")) == normalise(venue_name)
            and row.get("business_date") == date
        ]

        if not venue_rows:
            status = "NO_OFFICIAL_API_DIAGNOSTIC"
            reason = "No successful official API diagnostic for this venue/date."
            matched = None
        else:
            row = venue_rows[0]
            official = row.get("candidate_showtimes", [])
            listed_minutes = time_minutes(listed_time)
            same_day = [
                item for item in official
                if item.get("screening_date") == date
            ]
            exact = [
                item for item in same_day
                if listed_minutes is not None
                and time_minutes(item.get("start_time")) is not None
                and abs(time_minutes(item.get("start_time")) - listed_minutes)
                <= tolerance_minutes
            ]

            if exact:
                status = "OFFICIAL_API_MATCH"
                reason = "Venue, date and start time match an official Cineworld API session."
                matched = exact[0]
            elif same_day:
                status = "OFFICIAL_TIME_MISMATCH"
                reason = "Official movie sessions exist at this venue/date, but not near the listed time."
                matched = same_day[0]
            else:
                film_name = normalise(listing.get("movie_title"))
                related = row.get("related_films", [])
                film_present = any(
                    film_name and film_name in normalise(item.get("title"))
                    for item in related
                )
                if film_present:
                    status = "API_FILM_METADATA_WITHOUT_SHOWTIME"
                    reason = "Official response contains the film metadata but no matching session."
                else:
                    status = "API_MISSING_FILM_METADATA"
                    reason = "Official response does not include this film in the venue's related film metadata."
                matched = None

        results.append({
            "movie_title": listing.get("movie_title"),
            "venue": venue_name,
            "date": date,
            "listed_time": listed_time,
            "source": listing.get("source"),
            "source_url": listing.get("source_url"),
            "status": status,
            "reason": reason,
            "official_match": matched,
            "sales_database_action": "NONE - audit only",
        })

    return {
        "summary": {
            "listing_candidates": len(results),
            "official_api_matches": sum(r["status"] == "OFFICIAL_API_MATCH" for r in results),
            "not_confirmed_by_api": sum(r["status"] != "OFFICIAL_API_MATCH" for r in results),
        },
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostics", required=True, help="JSON object containing venue_diagnostics")
    parser.add_argument("--listings", required=True, help="JSON array of independent listing candidates")
    parser.add_argument("--output", default="data/reconciliation/cineworld_report.json")
    parser.add_argument("--tolerance-minutes", type=int, default=5)
    args = parser.parse_args()

    diagnostics = json.loads(Path(args.diagnostics).read_text(encoding="utf-8"))
    listings = json.loads(Path(args.listings).read_text(encoding="utf-8"))
    report = reconcile(diagnostics, listings, args.tolerance_minutes)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
