import unittest

from collectors.base import CinemaVenue
from collectors.vue_public_browser import (
    VuePublicAccessError,
    VuePublicBrowser,
)


class FakeResponse:
    def __init__(self, status=200):
        self.status = status


class FakeLocator:
    def __init__(self, text):
        self.text = text

    def inner_text(self, timeout=None):
        return self.text


class FakePage:
    def __init__(self, pages):
        self.pages = pages
        self.url = ""

    def goto(self, url, **kwargs):
        self.url = url
        item = self.pages[url]
        return FakeResponse(item.get("status", 200))

    def title(self):
        return self.pages[self.url].get("title", "Vue")

    def locator(self, selector):
        return FakeLocator(self.pages[self.url].get("body", ""))

    def content(self):
        return self.pages[self.url].get("html", "")


class VuePublicBrowserTests(unittest.TestCase):
    def test_reads_public_directory_and_filters_non_uk_venues(self):
        url = "https://www.myvue.com/legal/accessibility"
        html = (
            '<a href="/cinema/finchley-road/whats-on">Vue Finchley Road</a>'
            '<a href="/cinema/dublin/whats-on">Vue Dublin</a>'
        )
        browser = VuePublicBrowser(
            browser_factory=lambda: FakePage({url: {"html": html}})
        )
        with browser:
            venues = browser.discover_public_venues()
        self.assertEqual([v.source_venue_id for v in venues], ["finchley-road"])

    def test_refuses_booking_api_and_non_vue_urls(self):
        with self.assertRaises(ValueError):
            VuePublicBrowser._validate_url(
                "https://www.myvue.com/book-tickets/summary/1"
            )
        with self.assertRaises(ValueError):
            VuePublicBrowser._validate_url(
                "https://example.com/legal/accessibility"
            )
        with self.assertRaises(ValueError):
            VuePublicBrowser._validate_url(
                "https://www.myvue.com/api/microservice/showings/cinemas"
            )

    def test_allows_canonical_trailing_slash_on_public_directory(self):
        self.assertEqual(
            VuePublicBrowser._validate_url(
                "https://www.myvue.com/legal/accessibility/"
            ),
            "https://www.myvue.com/legal/accessibility/",
        )

    def test_allows_query_string_on_exact_public_page(self):
        url = "https://www.myvue.com/legal/accessibility?utm_source=github"
        self.assertEqual(VuePublicBrowser._validate_url(url), url)

    def test_still_rejects_fragment_on_public_page(self):
        with self.assertRaises(ValueError):
            VuePublicBrowser._validate_url(
                "https://www.myvue.com/legal/accessibility#booking"
            )

    def test_stops_on_forbidden_or_rate_limited_status(self):
        for status in (403, 429):
            url = "https://www.myvue.com/whats-on"
            browser = VuePublicBrowser(
                browser_factory=lambda status=status: FakePage({
                    url: {"status": status}
                })
            )
            with browser:
                with self.assertRaises(VuePublicAccessError):
                    browser.fetch_page(url)

    def test_stops_on_human_verification_challenge(self):
        url = "https://www.myvue.com/whats-on"
        browser = VuePublicBrowser(
            browser_factory=lambda: FakePage({
                url: {"body": "Please verify you are human"}
            })
        )
        with browser:
            with self.assertRaisesRegex(VuePublicAccessError, "challenge"):
                browser.fetch_page(url)

    def test_reads_public_venue_jsonld(self):
        url = "https://www.myvue.com/cinema/finchley-road/whats-on"
        html = '''<script type="application/ld+json">
        {"@type":"MovieTheater","name":"Vue Finchley Road",
         "address":{"streetAddress":"O2 Centre","addressLocality":"London",
                    "postalCode":"NW3 6LU"}}
        </script>'''
        browser = VuePublicBrowser(
            browser_factory=lambda: FakePage({url: {"html": html}})
        )
        venue = CinemaVenue("finchley-road", "Finchley Road")
        with browser:
            result = browser.read_public_venue(venue)
        self.assertEqual(result.name, "Vue Finchley Road")
        self.assertEqual(result.postcode, "NW3 6LU")


if __name__ == "__main__":
    unittest.main()
