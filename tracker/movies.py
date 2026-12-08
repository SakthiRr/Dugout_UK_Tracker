
import re
import sqlite3
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from tracker.database import Database


def normalize_title(title):
    """Normalize a movie title for reliable matching."""
    if not title or not title.strip():
        return ""

    title = unicodedata.normalize("NFKD", title)
    title = "".join(
        char for char in title
        if not unicodedata.combining(char)
    )

    title = title.casefold()
    title = re.sub(r"[^\w\s]", " ", title)
    title = re.sub(r"\s+", " ", title)

    return title.strip()


class MovieManager:

    def __init__(self, database=None):
        self.database = database or Database()

    def add_movie(
        self,
        title,
        original_title=None,
        release_date=None,
        release_year=None,
        language=None,
        country=None,
        external_id=None,
        aliases=None,
    ):
        """Register a movie without automatically merging titles."""

        if not title or not title.strip():
            raise ValueError("Movie title cannot be empty.")

        aliases = aliases or []

        with self.database.session() as connection:

            # Reuse an existing movie only when its external ID matches.
            if external_id:
                existing = connection.execute(
                    """
                    SELECT id FROM movies
                    WHERE external_id = ?
                    LIMIT 1
                    """,
                    (external_id,),
                ).fetchone()

                if existing:
                    movie_id = existing["id"]

                    connection.execute(
                        """
                        UPDATE movies
                        SET canonical_title = ?,
                            original_title = COALESCE(?, original_title),
                            release_date = COALESCE(?, release_date),
                            release_year = COALESCE(?, release_year),
                            language = COALESCE(?, language),
                            country = COALESCE(?, country),
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (
                            title.strip(),
                            original_title,
                            release_date,
                            release_year,
                            language,
                            country,
                            movie_id,
                        ),
                    )

                    self._add_aliases(
                        connection, movie_id, aliases
                    )
                    return movie_id

            cursor = connection.execute(
                """
                INSERT INTO movies (
                    canonical_title,
                    original_title,
                    release_date,
                    release_year,
                    language,
                    country,
                    external_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip(),
                    original_title,
                    release_date,
                    release_year,
                    language,
                    country,
                    external_id,
                ),
            )

            movie_id = cursor.lastrowid

            self._add_aliases(
                connection, movie_id, aliases
            )

            return movie_id

    def _add_aliases(self, connection, movie_id, aliases):
        for alias in aliases:
            if not alias or not alias.strip():
                continue

            alias = alias.strip()
            normalized = normalize_title(alias)

            if not normalized:
                continue

            connection.execute(
                """
                INSERT OR IGNORE INTO movie_aliases (
                    movie_id,
                    alias,
                    normalized_alias,
                    source
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    movie_id,
                    alias,
                    normalized,
                    "manual",
                ),
            )

    def add_alias(self, movie_id, alias, source="manual"):
        if not alias or not alias.strip():
            raise ValueError("Alias cannot be empty.")

        normalized = normalize_title(alias)

        with self.database.session() as connection:
            movie = connection.execute(
                "SELECT id FROM movies WHERE id = ?",
                (movie_id,),
            ).fetchone()

            if not movie:
                raise ValueError("Movie not found.")

            connection.execute(
                """
                INSERT OR IGNORE INTO movie_aliases (
                    movie_id,
                    alias,
                    normalized_alias,
                    source
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    movie_id,
                    alias.strip(),
                    normalized,
                    source,
                ),
            )

    def get_movie(self, movie_id):
        with self.database.session() as connection:
            movie = connection.execute(
                "SELECT * FROM movies WHERE id = ?",
                (movie_id,),
            ).fetchone()

            if not movie:
                return None

            aliases = connection.execute(
                """
                SELECT alias, source
                FROM movie_aliases
                WHERE movie_id = ?
                ORDER BY alias
                """,
                (movie_id,),
            ).fetchall()

            result = dict(movie)
            result["aliases"] = [
                dict(alias) for alias in aliases
            ]

            return result

    def list_movies(self):
        with self.database.session() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM movies
                ORDER BY release_date, canonical_title
                """
            ).fetchall()

            return [dict(row) for row in rows]

    def find_exact_matches(self, title):
        """Find exact normalized title or alias matches."""

        normalized = normalize_title(title)

        if not normalized:
            return []

        matches = []

        with self.database.session() as connection:
            movies = connection.execute(
                "SELECT * FROM movies"
            ).fetchall()

            for movie in movies:
                canonical = normalize_title(
                    movie["canonical_title"]
                )

                alias_rows = connection.execute(
                    """
                    SELECT alias, normalized_alias
                    FROM movie_aliases
                    WHERE movie_id = ?
                    """,
                    (movie["id"],),
                ).fetchall()

                matched_aliases = [
                    row["alias"]
                    for row in alias_rows
                    if row["normalized_alias"] == normalized
                ]

                if canonical == normalized or matched_aliases:
                    result = dict(movie)
                    result["matched_aliases"] = matched_aliases
                    matches.append(result)

        return matches

    def suggest_similar_movies(self, title, limit=5):
        """Return fuzzy suggestions, never automatic matches."""

        normalized = normalize_title(title)

        if not normalized:
            return []

        suggestions = []

        with self.database.session() as connection:
            movies = connection.execute(
                "SELECT * FROM movies"
            ).fetchall()

            for movie in movies:
                candidates = [
                    movie["canonical_title"]
                ]

                aliases = connection.execute(
                    """
                    SELECT alias
                    FROM movie_aliases
                    WHERE movie_id = ?
                    """,
                    (movie["id"],),
                ).fetchall()

                candidates.extend(
                    row["alias"] for row in aliases
                )

                score = max(
                    SequenceMatcher(
                        None,
                        normalized,
                        normalize_title(candidate),
                    ).ratio()
                    for candidate in candidates
                )

                if score >= 0.65:
                    result = dict(movie)
                    result["similarity"] = round(score, 3)
                    suggestions.append(result)

        suggestions.sort(
            key=lambda item: item["similarity"],
            reverse=True,
        )

        return suggestions[:limit]
