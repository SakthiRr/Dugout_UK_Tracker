"""Vue public cinema directory ingestion.

No HTTP client is used here. The caller must supply HTML obtained through
an approved, robots-compliant method. This module parses Vue's public
accessibility index and writes discovered venues to SQLite.
"""

from collectors.vue_public import parse_vue_cinema_directory
from tracker.cinemas import CinemaManager

VUE_DIRECTORY_URL = "https://www.myvue.com/legal/accessibility"


def sync_vue_public_directory(html_text, database=None):
    """Parse supplied public directory HTML and upsert Vue venues.

    Returns parser/sync counts. An empty parse is treated as an error so an
    unexpected page, consent wall, or bot challenge cannot silently look
    like a successful empty venue refresh.
    """
    venues = parse_vue_cinema_directory(
        html_text,
        VUE_DIRECTORY_URL,
    )
    if not venues:
        raise ValueError(
            "No Vue cinema links found on the public accessibility index; "
            "directory structure was not recognised. No database changes made."
        )

    manager = CinemaManager(database)
    result = manager.sync_operator_venues(
        venues,
        "vue",
        source_url_builder=lambda venue: (
            f"https://www.myvue.com/cinema/{venue.source_venue_id}/whats-on"
        ),
    )
    result["source"] = VUE_DIRECTORY_URL
    result["parser"] = "public_accessibility_venue_index"
    return result
