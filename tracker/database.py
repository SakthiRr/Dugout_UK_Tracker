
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
        """
        Safely add source film metadata to existing databases.
        Existing records and columns are preserved.
        """
        with self.session() as connection:
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(screening_sources)"
                ).fetchall()
            }

            if "source_film_id" not in columns:
                connection.execute(
                    """
                    ALTER TABLE screening_sources
                    ADD COLUMN source_film_id TEXT
                    """
                )

            if "source_movie_title" not in columns:
                connection.execute(
                    """
                    ALTER TABLE screening_sources
                    ADD COLUMN source_movie_title TEXT
                    """
                )

            connection.execute(
                """
                INSERT INTO schema_migrations (version)
                VALUES (1)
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

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(screening_sources)"
                ).fetchall()
            }

            return {
                "database": str(self.db_path),
                "integrity": integrity,
                "foreign_key_errors": len(foreign_keys),
                "source_film_id_column": (
                    "source_film_id" in columns
                ),
                "source_movie_title_column": (
                    "source_movie_title" in columns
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
