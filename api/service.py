"""Framework-free, read-only API service over the central SQLite database."""
from datetime import datetime, timezone
from tracker.database import Database

API_VERSION = "1.0.0"
SUPPORTED_OPERATORS = ("cineworld", "odeon", "vue", "showcase", "the_light", "arc", "omniplex")


class DugoutAPI:
    """Shared read interface for every cinema-chain collector."""

    def __init__(self, database=None):
        self.database = database or Database()

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat()

    def health(self):
        info = self.database.get_database_info()
        return {
            "service": "DUGOUT UK API",
            "api_version": API_VERSION,
            "status": "ok" if info["integrity"] == "ok" and not info["foreign_key_errors"] else "degraded",
            "database_integrity": info["integrity"],
            "foreign_key_errors": info["foreign_key_errors"],
            "generated_at": self._utc_now(),
        }

    def operators(self):
        return {"api_version": API_VERSION, "operators": [dict(row) for row in self.database.get_operators()]}

    def dashboard(self):
        """Compact cross-chain counts; estimated metrics stay labelled."""
        with self.database.session() as conn:
            counts = {}
            for table, key in (
                ("movies", "movies"), ("cinemas", "cinemas"),
                ("screenings", "screenings"), ("tracking_runs", "tracking_runs"),
                ("seat_snapshots", "seat_snapshots"), ("price_snapshots", "price_snapshots"),
            ):
                counts[key] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            chain_rows = conn.execute("""
                SELECT o.code, o.name, COUNT(DISTINCT ss.screening_id) AS screenings
                FROM operators o
                LEFT JOIN screening_sources ss ON ss.operator_id = o.id
                GROUP BY o.id, o.code, o.name ORDER BY o.id
            """).fetchall()
            latest_run = conn.execute("""
                SELECT id, started_at, completed_at, status, run_type
                FROM tracking_runs ORDER BY id DESC LIMIT 1
            """).fetchone()
        return {
            "api_version": API_VERSION,
            "generated_at": self._utc_now(),
            "counts": counts,
            "operators": [dict(row) for row in chain_rows],
            "latest_run": dict(latest_run) if latest_run else None,
            "sales_note": "Only explicit seat status 'sold' is confirmed sales. Availability-derived figures are estimates.",
        }

    def screenings(self, movie_title=None, operator_code=None, screening_date=None, limit=500, offset=0):
        """List normalized screenings with source/operator details."""
        if operator_code is not None and operator_code not in SUPPORTED_OPERATORS:
            raise ValueError(f"Unsupported operator_code: {operator_code}")
        if not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError("limit must be an integer from 1 to 5000")
        if not isinstance(offset, int) or offset < 0:
            raise ValueError("offset must be a non-negative integer")
        clauses, params = [], []
        if movie_title:
            clauses.append("m.canonical_title LIKE ?")
            params.append(f"%{movie_title}%")
        if operator_code:
            clauses.append("o.code = ?")
            params.append(operator_code)
        if screening_date:
            clauses.append("s.screening_date = ?")
            params.append(screening_date)
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        query = f"""
            SELECT s.id AS screening_id, m.canonical_title AS movie_title,
                   s.screening_date, s.start_time, s.format, s.language,
                   c.name AS cinema_name, c.city AS city,
                   o.code AS operator_code, o.name AS operator_name,
                   ss.source_screening_id, ss.source_url AS booking_url
            FROM screenings s
            JOIN movies m ON m.id = s.movie_id
            JOIN cinemas c ON c.id = s.cinema_id
            LEFT JOIN screening_sources ss ON ss.screening_id = s.id
            LEFT JOIN operators o ON o.id = ss.operator_id
            {where}
            ORDER BY s.screening_date, s.start_time, c.name
            LIMIT ? OFFSET ?
        """
        with self.database.session() as conn:
            rows = conn.execute(query, [*params, limit, offset]).fetchall()
        return {
            "api_version": API_VERSION,
            "filters": {"movie_title": movie_title, "operator_code": operator_code, "screening_date": screening_date},
            "limit": limit, "offset": offset, "returned": len(rows),
            "screenings": [dict(row) for row in rows],
        }
