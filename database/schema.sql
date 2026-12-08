
CREATE TABLE IF NOT EXISTS screening_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id INTEGER NOT NULL,
    operator_id INTEGER NOT NULL,
    source_screening_id TEXT,
    source_film_id TEXT,
    source_movie_title TEXT,
    source_url TEXT,
    first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (screening_id) REFERENCES screenings(id),
    FOREIGN KEY (operator_id) REFERENCES operators(id),
    UNIQUE(operator_id, source_screening_id)
);
