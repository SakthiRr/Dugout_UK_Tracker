import inspect
import json
import time

from tracker.cinemas import CinemaManager
from tracker.screenings import ScreeningManager
from tracker.database import Database
from tracker.movies import MovieManager
from tracker.operator_registry import create_default_registry


# Conservative Cineworld request pacing.
SALES_REQUEST_GAP_SECONDS = 10
PRICE_REQUEST_GAP_SECONDS = 0.5


class CollectorRunner:

    def __init__(self, database=None, registry=None):
        self.database = database or Database()
        self.cinemas = CinemaManager(self.database)
        self.screenings = ScreeningManager(self.database)
        self.movies = MovieManager(self.database)
        self.registry = registry or create_default_registry()

    def run_operator(
        self,
        operator_code,
        movie_id,
        start_date,
        end_date,
    ):
        """Create and run the registered collector for an operator."""

        collector = self.registry.create(operator_code)

        return self.run(
            collector=collector,
            movie_id=movie_id,
            start_date=start_date,
            end_date=end_date,
        )

    def registered_operators(self):
        """Return registered operator codes."""
        return self.registry.registered_operators()

    def _get_or_create_cinema(self, operator_code, venue):
        with self.database.session() as connection:
            existing = connection.execute(
                """
                SELECT cinema_id
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE o.code = ?
                  AND cs.source_venue_id = ?
                """,
                (
                    operator_code,
                    str(venue.source_venue_id),
                ),
            ).fetchone()

        if existing:
            return existing["cinema_id"]

        cinema_id = self.cinemas.add_cinema(
            name=venue.name,
            city=venue.city,
            postcode=venue.postcode,
            address=venue.address,
        )

        self.cinemas.link_operator_venue(
            cinema_id=cinema_id,
            operator_code=operator_code,
            source_venue_id=venue.source_venue_id,
            source_name=venue.name,
        )

        return cinema_id

    def _save_screening(
        self,
        movie_id,
        operator_code,
        show,
        cinema_id,
    ):
        with self.database.session() as connection:
            existing = connection.execute(
                """
                SELECT ss.screening_id
                FROM screening_sources ss
                JOIN operators o ON o.id = ss.operator_id
                WHERE o.code = ?
                  AND ss.source_screening_id = ?
                """,
                (
                    operator_code,
                    str(show.source_screening_id),
                ),
            ).fetchone()

        source_metadata = {
            "source_film_id": getattr(
                show,
                "source_film_id",
                None,
            ),
            "source_movie_title": getattr(
                show,
                "source_movie_title",
                None,
            ),
        }

        if existing:
            screening_id = existing["screening_id"]

            self.screenings.link_source(
                screening_id=screening_id,
                operator_code=operator_code,
                source_screening_id=show.source_screening_id,
                source_url=show.booking_url,
                **source_metadata,
            )

            return screening_id, False

        screening_id = self.screenings.add_screening(
            movie_id=movie_id,
            cinema_id=cinema_id,
            screening_date=show.screening_date,
            start_time=show.start_time,
            screening_format=show.format,
            language=show.language,
        )

        self.screenings.link_source(
            screening_id=screening_id,
            operator_code=operator_code,
            source_screening_id=show.source_screening_id,
            source_url=show.booking_url,
            **source_metadata,
        )

        return screening_id, True

    def _save_seat_capture(
        self,
        screening_id,
        run_id,
        seat_result,
    ):
        """Save one full seat snapshot and its summary observation."""

        captured_at = seat_result.get("captured_at")

        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO seat_snapshots (
                    screening_id,
                    run_id,
                    snapshot_type,
                    captured_at
                )
                VALUES (?, ?, 'full', COALESCE(?, CURRENT_TIMESTAMP))
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                ),
            )

            snapshot_id = cursor.lastrowid

            seat_statuses = seat_result.get(
                "seat_statuses",
                {},
            )

            records = [
                (
                    snapshot_id,
                    str(seat_id),
                    status,
                )
                for seat_id, status in seat_statuses.items()
            ]

            if records:
                connection.executemany(
                    """
                    INSERT INTO seat_records (
                        snapshot_id,
                        seat_id,
                        seat_status
                    )
                    VALUES (?, ?, ?)
                    """,
                    records,
                )

            connection.execute(
                """
                INSERT INTO screening_observations (
                    screening_id,
                    run_id,
                    observed_at,
                    availability_status,
                    available_seats,
                    sold_seats,
                    occupancy
                )
                VALUES (
                    ?, ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    'captured',
                    ?, ?, ?
                )
                ON CONFLICT(screening_id, run_id)
                DO UPDATE SET
                    observed_at = excluded.observed_at,
                    availability_status = excluded.availability_status,
                    available_seats = excluded.available_seats,
                    sold_seats = excluded.sold_seats,
                    occupancy = excluded.occupancy
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                    seat_result.get("available_seats"),
                    seat_result.get("sold_seats"),
                    seat_result.get("occupancy"),
                ),
            )

        return snapshot_id

    def _save_price_capture(
        self,
        screening_id,
        run_id,
        price_result,
    ):
        """Save one ticket-price snapshot."""

        captured_at = price_result.get("captured_at")

        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO price_snapshots (
                    screening_id,
                    run_id,
                    captured_at,
                    currency
                )
                VALUES (
                    ?, ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    'GBP'
                )
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                ),
            )

            snapshot_id = cursor.lastrowid

            records = []

            for item in price_result.get("ticket_prices", []):
                price = item.get("price_including_tax")

                if price is None:
                    continue

                try:
                    price_pence = round(float(price) * 100)
                except (TypeError, ValueError):
                    continue

                if price_pence < 0:
                    continue

                fee = item.get("booking_fee_including_tax")

                try:
                    fee_pence = (
                        round(float(fee) * 100)
                        if fee is not None
                        else 0
                    )
                except (TypeError, ValueError):
                    fee_pence = 0

                ticket_type = (
                    item.get("name")
                    or item.get("ticket_type_id")
                    or "Unknown"
                )

                records.append(
                    (
                        snapshot_id,
                        str(ticket_type),
                        price_pence,
                        max(0, fee_pence),
                    )
                )

            if records:
                connection.executemany(
                    """
                    INSERT INTO ticket_prices (
                        price_snapshot_id,
                        ticket_type,
                        price_pence,
                        booking_fee_pence
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    records,
                )

        return snapshot_id, len(records)