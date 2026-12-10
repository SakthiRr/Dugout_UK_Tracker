
import sqlite3
from pathlib import Path
from contextlib import contextmanager


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_FILE = PROJECT_ROOT / "database" / "schema.sql"
DATABASE_FILE = PROJECT_ROOT / "data" / "tracker.db"

OPERATORS = [
    ("Cineworld", "cineworld"),
    ("ODEON", "odeon"),
    ("Vue", "vue"),
    ("Showcase", "showcase"),
    ("The Light", "the_light"),
    ("Arc Cinemas", "arc"),
    ("Omniplex", "omniplex"),
]

TICKET_PRICE_COLUMNS = {
    "ticket_type_id": "TEXT",
    "long_description": "TEXT",
    "ticket_category": "TEXT",
    "ticket_type_code": "TEXT",
    "is_child_ticket": "INTEGER",
    "area_category_id": "TEXT",
    "price_excluding_tax_pence": "INTEGER",
    "tax_pence": "INTEGER",
    "is_default": "INTEGER",
    "restrictions_json": "TEXT",
    "restricted_to_members": "INTEGER",
    "third_party_member_scheme_id": "TEXT",
    "voucher_type_codes_json": "TEXT",
    "discount_id": "TEXT",
    "discount_json": "TEXT",
    "raw_metadata_json": "TEXT",
}


class Database:

    def __init__(self, db_path=DATABASE_FILE):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    @contextmanager
    def session(self):
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialise(self):
        if not SCHEMA_FILE.exists():
            raise FileNotFoundError(
                f"Database schema not found: {SCHEMA_FILE}"
            )

        schema = SCHEMA_FILE.read_text(encoding="utf-8")

        with self.session() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(schema)

        self.apply_migrations()
        self.seed_operators()

    def apply_migrations(self):
        """Apply additive, repeatable migrations without losing history."""

        with self.session() as connection:
            source_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(screening_sources)"
                ).fetchall()
            }

            for name in (
                "source_film_id",
                "source_movie_title",
            ):
                if name not in source_columns:
                    connection.execute(
                        f"ALTER TABLE screening_sources "
                        f"ADD COLUMN {name} TEXT"
                    )

            ticket_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(ticket_prices)"
                ).fetchall()
            }

            for name, sql_type in TICKET_PRICE_COLUMNS.items():
                if name not in ticket_columns:
                    connection.execute(
                        f"ALTER TABLE ticket_prices "
                        f"ADD COLUMN {name} {sql_type}"
                    )

            connection.execute(
                """
                INSERT INTO schema_migrations (version)
                VALUES (1)
                ON CONFLICT(version) DO NOTHING
                """
            )

            gross_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(gross_estimates)"
                ).fetchall()
            }

            gross_migrations = {
                "atp_pence": "REAL",
                "atp_category_count": "INTEGER NOT NULL DEFAULT 0",
                "atp_categories_json": "TEXT",
            }

            for name, sql_type in gross_migrations.items():
                if name not in gross_columns:
                    connection.execute(
                        f"ALTER TABLE gross_estimates "
                        f"ADD COLUMN {name} {sql_type}"
                    )

            connection.execute(
                """
                INSERT INTO schema_migrations (version)
                VALUES (2)
                ON CONFLICT(version) DO NOTHING
                """
            )

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS availability_summary_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    screening_id INTEGER NOT NULL,
                    run_id INTEGER NOT NULL,
                    operator_id INTEGER,
                    captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    total_seats INTEGER NOT NULL CHECK (total_seats >= 0),
                    available_seats INTEGER NOT NULL CHECK (available_seats >= 0),
                    unavailable_seats INTEGER NOT NULL CHECK (unavailable_seats >= 0),
                    occupancy_estimate REAL,
                    is_sold_out INTEGER CHECK (is_sold_out IN (0, 1)),
                    calculation_basis TEXT,
                    sales_status TEXT NOT NULL DEFAULT
                        'AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES',
                    source_url TEXT,
                    raw_payload_json TEXT,
                    FOREIGN KEY (screening_id) REFERENCES screenings(id),
                    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
                    FOREIGN KEY (operator_id) REFERENCES operators(id)
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_availability_summary_screening
                ON availability_summary_snapshots(screening_id, captured_at)
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_availability_summary_run
                ON availability_summary_snapshots(run_id)
                """
            )
            connection.execute(
                """
                INSERT INTO schema_migrations (version)
                VALUES (4)
                ON CONFLICT(version) DO NOTHING
                """
            )

    def seed_operators(self):
        with self.session() as connection:
            connection.executemany(
                """
                INSERT INTO operators (name, code)
                VALUES (?, ?)
                ON CONFLICT(code) DO NOTHING
                """,
                OPERATORS,
            )

    def create_tracking_run(self, run_type="manual", notes=None):
        with self.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tracking_runs (run_type, status, notes)
                VALUES (?, 'running', ?)
                """,
                (run_type, notes),
            )
            return cursor.lastrowid

    def finish_tracking_run(self, run_id, status="completed"):
        allowed = {"completed", "failed", "partial"}

        if status not in allowed:
            raise ValueError(f"Invalid run status: {status}")

        with self.session() as connection:
            cursor = connection.execute(
                """
                UPDATE tracking_runs
                SET status = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, run_id),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Tracking run not found: {run_id}")

    def get_operators(self):
        with self.session() as connection:
            return connection.execute(
                """
                SELECT id, name, code, active
                FROM operators
                ORDER BY id
                """
            ).fetchall()

    def get_database_info(self):
        with self.session() as connection:
            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            foreign_keys = connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            source_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(screening_sources)"
                ).fetchall()
            }

            ticket_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(ticket_prices)"
                ).fetchall()
            }

            return {
                "database": str(self.db_path),
                "integrity": integrity,
                "foreign_key_errors": len(foreign_keys),
                "source_film_id_column": (
                    "source_film_id" in source_columns
                ),
                "source_movie_title_column": (
                    "source_movie_title" in source_columns
                ),
                "ticket_metadata_columns": sorted(
                    ticket_columns.intersection(
                        TICKET_PRICE_COLUMNS
                    )
                ),
            }

    def backup(self, destination):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as source:
            with sqlite3.connect(destination) as target:
                source.backup(target)


if __name__ == "__main__":
    database = Database()
    database.initialise()

    print("Database initialised.")
    print("Operators registered:")

    for operator in database.get_operators():
        print(f"- {operator['name']} ({operator['code']})")

    print("Database verification:")
    print(database.get_database_info())
