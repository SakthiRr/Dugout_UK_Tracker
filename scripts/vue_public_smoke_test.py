"""Manual smoke test for Vue's ordinary public directory and one venue page.

This intentionally does not call undocumented APIs or booking/session routes.
"""
from collectors.vue_public_browser import VuePublicBrowser


def main():
    with VuePublicBrowser(pause_seconds=1.5) as browser:
        venues = browser.discover_public_venues()
        print(f"UK_PUBLIC_VENUES_FOUND={len(venues)}")
        sample = browser.read_public_venue(venues[0])
        print(f"SAMPLE_VENUE_ID={sample.source_venue_id}")
        print(f"SAMPLE_VENUE_NAME={sample.name}")
        print(f"SAMPLE_CITY={sample.city or ''}")
        print(f"SAMPLE_POSTCODE={sample.postcode or ''}")
        print("PUBLIC_PAGE_SMOKE_TEST=PASSED")


if __name__ == "__main__":
    main()
