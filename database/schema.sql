
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS operators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_title TEXT NOT NULL,
    original_title TEXT,
    release_date TEXT,
    release_year INTEGER,
    language TEXT,
    country TEXT,
    external_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS movie_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL,
    alias TEXT NOT NULL,
    normalized_alias TEXT NOT NULL,
    source TEXT,
    FOREIGN KEY (movie_id) REFERENCES movies(id),
    UNIQUE(movie_id, normalized_alias)
);

CREATE TABLE IF NOT EXISTS cinemas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT,
    city TEXT,
    region TEXT,
    postcode TEXT,
    country TEXT NOT NULL DEFAULT 'UK',
    latitude REAL,
    longitude REAL,
    venue_type TEXT DEFAULT 'cinema',
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cinema_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cinema_id INTEGER NOT NULL,
    operator_id INTEGER NOT NULL,
    source_venue_id TEXT NOT NULL,
    source_name TEXT,
    source_url TEXT,
    first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    active INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (cinema_id) REFERENCES cinemas(id),
    FOREIGN KEY (operator_id) REFERENCES operators(id),
    UNIQUE(operator_id, source_venue_id)
);

CREATE TABLE IF NOT EXISTS screens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cinema_id INTEGER NOT NULL,
    screen_name TEXT NOT NULL,
    capacity INTEGER,
    format TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (cinema_id) REFERENCES cinemas(id),
    UNIQUE(cinema_id, screen_name)
);

CREATE TABLE IF NOT EXISTS screen_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screen_id INTEGER NOT NULL,
    operator_id INTEGER NOT NULL,
    source_screen_id TEXT,
    source_screen_name TEXT,
    FOREIGN KEY (screen_id) REFERENCES screens(id),
    FOREIGN KEY (operator_id) REFERENCES operators(id)
);

CREATE TABLE IF NOT EXISTS screenings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL,
    cinema_id INTEGER NOT NULL,
    screen_id INTEGER,
    screening_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    format TEXT,
    language TEXT,
    status TEXT NOT NULL DEFAULT 'scheduled',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (movie_id) REFERENCES movies(id),
    FOREIGN KEY (cinema_id) REFERENCES cinemas(id),
    FOREIGN KEY (screen_id) REFERENCES screens(id)
);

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

CREATE TABLE IF NOT EXISTS tracking_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    run_type TEXT NOT NULL DEFAULT 'manual',
    status TEXT NOT NULL DEFAULT 'running',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS screening_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id INTEGER NOT NULL,
    run_id INTEGER NOT NULL,
    observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    availability_status TEXT,
    available_seats INTEGER,
    sold_seats INTEGER,
    occupancy REAL,
    FOREIGN KEY (screening_id) REFERENCES screenings(id),
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
    UNIQUE(screening_id, run_id)
);

CREATE TABLE IF NOT EXISTS seat_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id INTEGER NOT NULL,
    run_id INTEGER NOT NULL,
    snapshot_type TEXT NOT NULL DEFAULT 'full'
        CHECK (snapshot_type IN ('full', 'delta')),
    base_snapshot_id INTEGER,
    captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (screening_id) REFERENCES screenings(id),
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
    FOREIGN KEY (base_snapshot_id) REFERENCES seat_snapshots(id)
);

CREATE TABLE IF NOT EXISTS seat_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_id INTEGER NOT NULL,
    seat_id TEXT NOT NULL,
    seat_status TEXT NOT NULL
        CHECK (seat_status IN (
            'available', 'sold', 'held',
            'blocked', 'house', 'unknown'
        )),
    FOREIGN KEY (snapshot_id) REFERENCES seat_snapshots(id),
    UNIQUE(snapshot_id, seat_id)
);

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
);

CREATE INDEX IF NOT EXISTS idx_availability_summary_screening
ON availability_summary_snapshots(screening_id, captured_at);

CREATE INDEX IF NOT EXISTS idx_availability_summary_run
ON availability_summary_snapshots(run_id);

CREATE TABLE IF NOT EXISTS price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id INTEGER NOT NULL,
    run_id INTEGER NOT NULL,
    captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    currency TEXT NOT NULL DEFAULT 'GBP',
    FOREIGN KEY (screening_id) REFERENCES screenings(id),
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id)
);

CREATE TABLE IF NOT EXISTS ticket_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    price_snapshot_id INTEGER NOT NULL,
    ticket_type TEXT NOT NULL,
    price_pence INTEGER NOT NULL CHECK (price_pence >= 0),
    booking_fee_pence INTEGER NOT NULL DEFAULT 0
        CHECK (booking_fee_pence >= 0),
    FOREIGN KEY (price_snapshot_id) REFERENCES price_snapshots(id)
);

CREATE TABLE IF NOT EXISTS gross_estimates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screening_id INTEGER NOT NULL,
    run_id INTEGER NOT NULL,
    estimated_sold INTEGER NOT NULL DEFAULT 0,
    estimated_gross_pence INTEGER NOT NULL DEFAULT 0,
    calculation_basis TEXT,
    atp_pence REAL,
    atp_category_count INTEGER NOT NULL DEFAULT 0,
    atp_categories_json TEXT,
    calculated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (screening_id) REFERENCES screenings(id),
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
    UNIQUE(screening_id, run_id)
);

CREATE TABLE IF NOT EXISTS collection_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    operator_id INTEGER,
    collector_name TEXT,
    status TEXT NOT NULL,
    records_found INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
    FOREIGN KEY (operator_id) REFERENCES operators(id)
);

CREATE TABLE IF NOT EXISTS raw_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    operator_id INTEGER,
    source_url TEXT,
    content_type TEXT,
    payload BLOB,
    captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id) REFERENCES tracking_runs(id),
    FOREIGN KEY (operator_id) REFERENCES operators(id)
);

CREATE INDEX IF NOT EXISTS idx_screenings_movie_date
ON screenings(movie_id, screening_date);

CREATE INDEX IF NOT EXISTS idx_screenings_cinema_date
ON screenings(cinema_id, screening_date);

CREATE INDEX IF NOT EXISTS idx_observations_run
ON screening_observations(run_id);

CREATE INDEX IF NOT EXISTS idx_seat_snapshots_screening
ON seat_snapshots(screening_id, captured_at);

CREATE INDEX IF NOT EXISTS idx_price_snapshots_screening
ON price_snapshots(screening_id, captured_at);

CREATE INDEX IF NOT EXISTS idx_cinema_sources_operator
ON cinema_sources(operator_id);

CREATE INDEX IF NOT EXISTS idx_movie_aliases_normalized
ON movie_aliases(normalized_alias);
