# Cineworld independent-listing reconciliation

This audit compares independent listing candidates with the official Cineworld API diagnostics captured by the existing collector.

## Safety and data separation

- Audit only: this tool does not write to SQLite, create screenings, or trigger seat/pricing collection.
- Third-party listings are leads, not proof of a bookable session.
- A session is marked `OFFICIAL_API_MATCH` only when venue, date and start time match an official API session (default tolerance: 5 minutes).
- Missing metadata, missing sessions and time conflicts are reported separately.
- The collector's seat and pricing logic is not changed.

## Input formats

Save the `CINEWORLD_DIAGNOSTICS` JSON object from the Actions log as `diagnostics.json`. It must contain `venue_diagnostics`; the collector now includes `candidate_showtimes` with official session IDs and UK-local times.

Create `listings.json` as an array of independent-source candidates:

```json
[
  {
    "movie_title": "Dada",
    "venue": "Feltham",
    "date": "2026-12-23",
    "time": "19:40",
    "source": "Clusterflick",
    "source_url": "https://example.invalid/listing"
  }
]
```

Use the actual source URL; do not use placeholder URLs in a real report.

## Run

```bash
python -m scripts.reconcile_cineworld_listings \
  --diagnostics diagnostics.json \
  --listings listings.json \
  --output data/reconciliation/cineworld_report.json
```

Statuses:
- `OFFICIAL_API_MATCH`: matching official Cineworld session found.
- `OFFICIAL_TIME_MISMATCH`: official sessions exist, but at a different time.
- `API_FILM_METADATA_WITHOUT_SHOWTIME`: official venue response includes the film but no session.
- `API_MISSING_FILM_METADATA`: official venue response omits the film metadata.
- `NO_OFFICIAL_API_DIAGNOSTIC`: no successful venue/date diagnostic was supplied.

The report includes source provenance and an explicit `sales_database_action: NONE - audit only` for every candidate. Independent sources must be refreshed and entered as structured evidence; the script does not scrape websites or bypass access controls.
