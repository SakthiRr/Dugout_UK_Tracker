
from datetime import date, time

from tracker.database import Database


class ScreeningManager:

    def __init__(self, database=None):
        self.database = database or Database()

    def add_screening(
        self,
        movie_id,
        cinema_id,
        screening_date,
        start_time,
        screen_id=None,
        screening_format=None,
        language=None,
    ):
        if not movie_id or not cinema_id:
            raise ValueError("Movie ID and cinema ID are required.")

        try:
            date.fromisoformat(screening_date)
            time.fromisoformat(start_time)
        except (ValueError, TypeError):
            raise ValueError("Use YYYY-MM-DD for date and HH:MM for time.")

        with self.database.session() as connection:
            movie = connection.execute(
                "SELECT id FROM movies WHERE id = ?",
                (movie_id,),
            ).fetchone()

            cinema = connection.execute(
                "SELECT id FROM cinemas WHERE id = ?",
                (cinema_id,),
            ).fetchone()

            if not movie:
                raise ValueError("Movie not found.")

            if not cinema:
                raise ValueError("Cinema not found.")

            if screen_id is not None:
                screen = connection.execute(
                    """
                    SELECT id FROM screens
                    WHERE id = ? AND cinema_id = ?
                    """,
                    (screen_id, cinema_id),
                ).fetchone()

                if not screen:
                    raise ValueError(
                        "Screen does not belong to this cinema."
                    )

            cursor = connection.execute(
                """
                INSERT INTO screenings (
                    movie_id,
                    cinema_id,
                    screen_id,
                    screening_date,
                    start_time,
                    format,
                    language
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    movie_id,
                    cinema_id,
                    screen_id,
                    screening_date,
                    start_time,
                    screening_format,
                    language,
                ),
            )

            return cursor.lastrowid

    def link_source(
        self,
        screening_id,
        operator_code,
        source_screening_id,
        source_url=None,
        source_film_id=None,
        source_movie_title=None,
    ):
        if not source_screening_id:
            raise ValueError("Source screening ID is required.")

        with self.database.session() as connection:
            operator = connection.execute(
                """
                SELECT id FROM operators
                WHERE code = ? AND active = 1
                """,
                (operator_code,),
            ).fetchone()

            if not operator:
                raise ValueError("Unknown or inactive operator.")

            screening = connection.execute(
                "SELECT id FROM screenings WHERE id = ?",
                (screening_id,),
            ).fetchone()

            if not screening:
                raise ValueError("Screening not found.")

            connection.execute(
                """
                INSERT INTO screening_sources (
                    screening_id,
                    operator_id,
                    source_screening_id,
                    source_film_id,
                    source_movie_title,
                    source_url
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(operator_id, source_screening_id)
                DO UPDATE SET
                    screening_id = excluded.screening_id,
                    source_film_id = COALESCE(
                        excluded.source_film_id,
                        screening_sources.source_film_id
                    ),
                    source_movie_title = COALESCE(
                        excluded.source_movie_title,
                        screening_sources.source_movie_title
                    ),
                    source_url = excluded.source_url,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (
                    screening_id,
                    operator["id"],
                    str(source_screening_id),
                    source_film_id,
                    source_movie_title,
                    source_url,
                ),
            )

    def get_screening(self, screening_id):
        with self.database.session() as connection:
            row = connection.execute(
                """
                SELECT
                    s.*,
                    m.canonical_title AS movie_title,
                    c.name AS cinema_name,
                    c.city AS cinema_city,
                    sc.screen_name
                FROM screenings s
                JOIN movies m ON m.id = s.movie_id
                JOIN cinemas c ON c.id = s.cinema_id
                LEFT JOIN screens sc ON sc.id = s.screen_id
                WHERE s.id = ?
                """,
                (screening_id,),
            ).fetchone()

            if not row:
                return None

            result = dict(row)

            sources = connection.execute(
                """
                SELECT
                    o.name AS operator,
                    o.code AS operator_code,
                    ss.source_screening_id,
                    ss.source_film_id,
                    ss.source_movie_title,
                    ss.source_url,
                    ss.first_seen_at,
                    ss.last_seen_at
                FROM screening_sources ss
                JOIN operators o ON o.id = ss.operator_id
                WHERE ss.screening_id = ?
                """,
                (screening_id,),
            ).fetchall()

            result["sources"] = [dict(source) for source in sources]
            return result

    def find_screenings(
        self,
        movie_id=None,
        cinema_id=None,
        screening_date=None,
        operator_code=None,
    ):
        query = """
            SELECT DISTINCT
                s.*,
                m.canonical_title AS movie_title,
                c.name AS cinema_name,
                c.city AS cinema_city,
                o.code AS operator_code
            FROM screenings s
            JOIN movies m ON m.id = s.movie_id
            JOIN cinemas c ON c.id = s.cinema_id
            LEFT JOIN screening_sources ss
                ON ss.screening_id = s.id
            LEFT JOIN operators o
                ON o.id = ss.operator_id
            WHERE 1 = 1
        """

        parameters = []

        if movie_id is not None:
            query += " AND s.movie_id = ?"
            parameters.append(movie_id)

        if cinema_id is not None:
            query += " AND s.cinema_id = ?"
            parameters.append(cinema_id)

        if screening_date is not None:
            query += " AND s.screening_date = ?"
            parameters.append(screening_date)

        if operator_code is not None:
            query += " AND o.code = ?"
            parameters.append(operator_code)

        query += """
            ORDER BY s.screening_date, s.start_time, c.name
        """

        with self.database.session() as connection:
            rows = connection.execute(
                query, parameters
            ).fetchall()

            return [dict(row) for row in rows]
