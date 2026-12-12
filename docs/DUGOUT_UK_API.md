# DUGOUT UK API - Foundation

## Purpose

DUGOUT UK API is the shared normalized data interface for the Universal UK Cinema Tracker. Independent chain collectors retrieve data from permitted sources and write into the existing central SQLite schema. The API reads that database and presents consistent cross-chain views.

## Initial components

- `api/service.py`: framework-free, read-only service methods.
- `scripts/export_api_data.py`: exports JSON read views for the Android-friendly dashboard and GitHub Pages.
- `data/api/`: generated output directory.
- Existing collectors and database schema remain the source of truth.

## Initial read views

| File | Purpose |
|---|---|
| `health.json` | API/database health and version |
| `operators.json` | Registered cinema operators |
| `dashboard.json` | Combined counts, per-chain screening totals, latest run |
| `screenings.json` | Normalized screening list |

Python methods: `health()`, `operators()`, `dashboard()`, and filtered/paginated `screenings()`.

## Data rules

- Only an explicit source status of `sold` counts as confirmed sales.
- Held, blocked, house, unavailable and unknown are never silently converted to sold.
- Availability-only figures remain estimates and must be labelled as such.
- Showtime discovery does not imply seat-level sales or ticket-price access.
- Each chain remains independent; one collector failure must not stop other chains.

## Free-first deployment

GitHub Actions runs collectors and the exporter in the same workflow job, using the same restored SQLite database. After a successful database integrity check, the workflow exports and validates the four JSON files, then commits only those generated JSON files to `data/api/`. The SQLite database itself remains an Actions artifact and is not committed. The workflow has `contents: write` permission for this automated publication. GitHub Pages can later serve these static JSON files as API-style read endpoints; GitHub Pages is not an always-on Python server. A continuously running HTTP API would need separate hosting and is outside this first milestone.

## Run

After initializing the existing database and running collectors:

```bash
python -m scripts.export_api_data
```

JSON files are written to `data/api/`. The export includes up to 5,000 screenings. The Python service supports filters and pagination for larger datasets. During a manual tracking workflow run, export and JSON validation happen automatically after the database checkpoint, and the generated files are pushed to the repository.

## Validation

The repository workflow `.github/workflows/tests.yml` runs:

```bash
python -m unittest discover -s tests -v
```

## Limitation

The API standardizes and serves data already collected. It does not create access to private cinema seat maps or prices. Each operator still needs a permitted, working source for each metric.
