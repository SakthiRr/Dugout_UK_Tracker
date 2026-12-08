
from tracker.cinemas import CinemaManager
from tracker.screenings import ScreeningManager
from tracker.database import Database
from tracker.movies import MovieManager
from tracker.operator_registry import create_default_registry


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
        """Return the operator codes with available collectors."""
        return self.registry.registered_operators()

    def _get_or_create_cinema(self, operator_code, venue):
        with self.database.session() as connection:
            existing = connection.execute(
                """
                SELECT cinema_id
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE o.code = ? AND cs.source_venue_id = ?
                """,
                (operator_code, venue.source_venue_id),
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
                show, "source_film_id", None
            ),
            "source_movie_title": getattr(
                show, "source_movie_title", None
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

    def run(self, collector, movie_id, start_date, end_date):
        movie = self.movies.get_movie(movie_id)

        if not movie:
            raise ValueError(
                "Movie is not registered in the database."
            )

        run_id = self.database.create_tracking_run(
            run_type="manual",
            notes=(
                f"{collector.operator_code}: "
                f"{movie['canonical_title']} "
                f"({start_date} to {end_date})"
            ),
        )

        result = None
        saved_cinemas = 0
        saved_screenings = 0
        status = "failed"

        try:
            result = collector.collect(
                movie["canonical_title"],
                start_date,
                end_date,
            )

            venue_map = {}

            for venue in result.venues:
                cinema_id = self._get_or_create_cinema(
                    collector.operator_code,
                    venue,
                )

                venue_map[venue.source_venue_id] = cinema_id
                saved_cinemas += 1

            for show in result.screenings:
                cinema_id = venue_map.get(
                    show.source_venue_id
                )

                if cinema_id is None:
                    continue

                _, created = self._save_screening(
                    movie_id,
                    collector.operator_code,
                    show,
                    cinema_id,
                )

                if created:
                    saved_screenings += 1

            if result.success and not result.errors:
                status = "completed"
            elif result.success or result.venues or result.screenings:
                status = "partial"
            else:
                status = "failed"

        except Exception:
            status = "failed"
            raise

        finally:
            try:
                self.database.finish_tracking_run(
                    run_id,
                    status=status,
                )
            finally:
                close = getattr(collector, "close", None)

                if callable(close):
                    close()

        return {
            "run_id": run_id,
            "operator": collector.operator_code,
            "status": status,
            "venues_processed": saved_cinemas,
            "screenings_added": saved_screenings,
            "errors": result.errors if result else [],
        }
