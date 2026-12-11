
from tracker.database import Database


class CinemaManager:

    def __init__(self, database=None):
        self.database = database or Database()

    def add_cinema(
        self,
        name,
        city=None,
        postcode=None,
        address=None,
        region=None,
        country="UK",
        latitude=None,
        longitude=None,
        venue_type="cinema",
    ):
        if not name or not name.strip():
            raise ValueError("Cinema name cannot be empty.")

        if latitude is not None and not -90 <= latitude <= 90:
            raise ValueError("Invalid latitude.")

        if longitude is not None and not -180 <= longitude <= 180:
            raise ValueError("Invalid longitude.")

        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO cinemas (
                    name, address, city, region, postcode,
                    country, latitude, longitude, venue_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name.strip(),
                    address,
                    city,
                    region,
                    postcode,
                    country,
                    latitude,
                    longitude,
                    venue_type,
                ),
            )
            return cursor.lastrowid

    def link_operator_venue(
        self,
        cinema_id,
        operator_code,
        source_venue_id,
        source_name=None,
        source_url=None,
    ):
        if not source_venue_id:
            raise ValueError("Source venue ID is required.")

        with self.database.session() as connection:
            operator = connection.execute(
                "SELECT id FROM operators WHERE code = ? AND active = 1",
                (operator_code,),
            ).fetchone()

            if not operator:
                raise ValueError(
                    f"Unknown or inactive operator: {operator_code}"
                )

            cinema = connection.execute(
                "SELECT id FROM cinemas WHERE id = ?",
                (cinema_id,),
            ).fetchone()

            if not cinema:
                raise ValueError("Cinema not found.")

            connection.execute(
                """
                INSERT INTO cinema_sources (
                    cinema_id, operator_id, source_venue_id,
                    source_name, source_url
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(operator_id, source_venue_id)
                DO UPDATE SET
                    source_name = excluded.source_name,
                    source_url = excluded.source_url,
                    last_seen_at = CURRENT_TIMESTAMP,
                    active = 1
                """,
                (
                    cinema_id,
                    operator["id"],
                    str(source_venue_id),
                    source_name,
                    source_url,
                ),
            )

    def sync_operator_venues(
        self,
        venues,
        operator_code,
        source_url_builder=None,
    ):
        """Upsert operator venue metadata without deactivating unseen venues.

        This supports partial public directories: a venue missing from one
        page response is not assumed closed or removed.
        """
        synced = 0
        created = 0
        updated = 0

        with self.database.session() as connection:
            operator = connection.execute(
                "SELECT id FROM operators WHERE code = ? AND active = 1",
                (operator_code,),
            ).fetchone()
            if not operator:
                raise ValueError(f"Unknown or inactive operator: {operator_code}")

            for venue in venues:
                source_id = str(getattr(venue, "source_venue_id", "") or "").strip()
                name = str(getattr(venue, "name", "") or "").strip()
                if not source_id or not name:
                    continue

                source_url = (
                    source_url_builder(venue)
                    if callable(source_url_builder) else None
                )
                existing = connection.execute(
                    """
                    SELECT cinema_id
                    FROM cinema_sources
                    WHERE operator_id = ? AND source_venue_id = ?
                    """,
                    (operator["id"], source_id),
                ).fetchone()

                if existing:
                    cinema_id = existing["cinema_id"]
                    connection.execute(
                        """
                        UPDATE cinemas
                        SET name = ?, city = COALESCE(?, city),
                            postcode = COALESCE(?, postcode),
                            address = COALESCE(?, address),
                            country = 'UK', active = 1
                        WHERE id = ?
                        """,
                        (
                            name,
                            getattr(venue, "city", None),
                            getattr(venue, "postcode", None),
                            getattr(venue, "address", None),
                            cinema_id,
                        ),
                    )
                    connection.execute(
                        """
                        UPDATE cinema_sources
                        SET source_name = ?, source_url = ?,
                            last_seen_at = CURRENT_TIMESTAMP, active = 1
                        WHERE operator_id = ? AND source_venue_id = ?
                        """,
                        (name, source_url, operator["id"], source_id),
                    )
                    updated += 1
                else:
                    cursor = connection.execute(
                        """
                        INSERT INTO cinemas (name, address, city, postcode, country)
                        VALUES (?, ?, ?, ?, 'UK')
                        """,
                        (
                            name,
                            getattr(venue, "address", None),
                            getattr(venue, "city", None),
                            getattr(venue, "postcode", None),
                        ),
                    )
                    cinema_id = cursor.lastrowid
                    connection.execute(
                        """
                        INSERT INTO cinema_sources (
                            cinema_id, operator_id, source_venue_id,
                            source_name, source_url
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            cinema_id,
                            operator["id"],
                            source_id,
                            name,
                            source_url,
                        ),
                    )
                    created += 1

                synced += 1

        return {
            "operator_code": operator_code,
            "synced": synced,
            "created": created,
            "updated": updated,
        }

    def add_screen(
        self,
        cinema_id,
        screen_name,
        capacity=None,
        screen_format=None,
    ):
        if not screen_name or not screen_name.strip():
            raise ValueError("Screen name is required.")

        if capacity is not None and capacity <= 0:
            raise ValueError("Screen capacity must be positive.")

        with self.database.session() as connection:
            cinema = connection.execute(
                "SELECT id FROM cinemas WHERE id = ?",
                (cinema_id,),
            ).fetchone()

            if not cinema:
                raise ValueError("Cinema not found.")

            existing = connection.execute(
                """
                SELECT id FROM screens
                WHERE cinema_id = ? AND screen_name = ?
                """,
                (cinema_id, screen_name.strip()),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE screens
                    SET capacity = COALESCE(?, capacity),
                        format = COALESCE(?, format),
                        active = 1
                    WHERE id = ?
                    """,
                    (
                        capacity,
                        screen_format,
                        existing["id"],
                    ),
                )
                return existing["id"]

            cursor = connection.execute(
                """
                INSERT INTO screens (
                    cinema_id, screen_name, capacity, format
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    cinema_id,
                    screen_name.strip(),
                    capacity,
                    screen_format,
                ),
            )

            return cursor.lastrowid

    def link_operator_screen(
        self,
        screen_id,
        operator_code,
        source_screen_id=None,
        source_screen_name=None,
    ):
        with self.database.session() as connection:
            operator = connection.execute(
                "SELECT id FROM operators WHERE code = ? AND active = 1",
                (operator_code,),
            ).fetchone()

            if not operator:
                raise ValueError(
                    f"Unknown or inactive operator: {operator_code}"
                )

            screen = connection.execute(
                "SELECT id FROM screens WHERE id = ?",
                (screen_id,),
            ).fetchone()

            if not screen:
                raise ValueError("Screen not found.")

            connection.execute(
                """
                INSERT INTO screen_sources (
                    screen_id, operator_id,
                    source_screen_id, source_screen_name
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    screen_id,
                    operator["id"],
                    source_screen_id,
                    source_screen_name,
                ),
            )

    def find_cinemas(self, name=None, city=None, operator_code=None):
        query = """
            SELECT DISTINCT
                c.id, c.name, c.city, c.region,
                c.postcode, c.country
            FROM cinemas c
            LEFT JOIN cinema_sources cs
                ON cs.cinema_id = c.id
            LEFT JOIN operators o
                ON o.id = cs.operator_id
            WHERE c.active = 1
        """

        parameters = []

        if name:
            query += " AND LOWER(c.name) LIKE LOWER(?)"
            parameters.append(f"%{name}%")

        if city:
            query += " AND LOWER(c.city) = LOWER(?)"
            parameters.append(city)

        if operator_code:
            query += " AND o.code = ?"
            parameters.append(operator_code)

        query += " ORDER BY c.name"

        with self.database.session() as connection:
            rows = connection.execute(
                query, parameters
            ).fetchall()

            return [dict(row) for row in rows]

    def get_cinema(self, cinema_id):
        with self.database.session() as connection:
            cinema = connection.execute(
                "SELECT * FROM cinemas WHERE id = ?",
                (cinema_id,),
            ).fetchone()

            if not cinema:
                return None

            sources = connection.execute(
                """
                SELECT
                    o.name AS operator,
                    o.code AS operator_code,
                    cs.source_venue_id,
                    cs.source_name,
                    cs.source_url
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE cs.cinema_id = ?
                """,
                (cinema_id,),
            ).fetchall()

            screens = connection.execute(
                """
                SELECT id, screen_name, capacity, format
                FROM screens
                WHERE cinema_id = ? AND active = 1
                ORDER BY screen_name
                """,
                (cinema_id,),
            ).fetchall()

            result = dict(cinema)
            result["sources"] = [dict(row) for row in sources]
            result["screens"] = [dict(row) for row in screens]

            return result
