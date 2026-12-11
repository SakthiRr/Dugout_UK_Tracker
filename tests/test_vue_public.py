import json

from collectors.vue_public import (
    parse_vue_sitemap,
    parse_vue_public_cinema_page,
    parse_vue_cinema_directory,
)


def test_parse_vue_sitemap_keeps_only_vue_cinema_pages():
    xml = """<?xml version="1.0"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://www.myvue.com/cinema/finchley-road/whats-on</loc></url>
      <url><loc>https://www.myvue.com/cinema/finchley-road</loc></url>
      <url><loc>https://www.myvue.com/book-tickets/summary/123</loc></url>
      <url><loc>https://example.com/cinema/other/whats-on</loc></url>
      <url><loc>https://www.myvue.com/cinema/finchley-road/whats-on</loc></url>
    </urlset>"""
    assert parse_vue_sitemap(xml) == [
        "https://www.myvue.com/cinema/finchley-road/whats-on"
    ]


def test_parse_public_cinema_page_jsonld():
    document = {
        "@context": "https://schema.org",
        "@type": "MovieTheater",
        "name": "Vue Finchley Road",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "O2 Centre, 255 Finchley Road",
            "addressLocality": "London",
            "postalCode": "NW3 6LU",
        },
    }
    html = (
        '<html><script type="application/ld+json">'
        + json.dumps(document)
        + "</script></html>"
    )
    venue = parse_vue_public_cinema_page(
        html,
        "https://www.myvue.com/cinema/finchley-road/whats-on",
    )
    assert venue.source_venue_id == "finchley-road"
    assert venue.name == "Vue Finchley Road"
    assert venue.city == "London"
    assert venue.postcode == "NW3 6LU"


def test_public_cinema_parser_rejects_non_vue_and_non_cinema_urls():
    assert parse_vue_public_cinema_page(
        '<script type="application/ld+json">{}</script>',
        "https://example.com/cinema/finchley-road/whats-on",
    ) is None
    assert parse_vue_public_cinema_page(
        '<script type="application/ld+json">{}</script>',
        "https://www.myvue.com/book-tickets/summary/123",
    ) is None


def test_public_cinema_parser_supports_jsonld_graph():
    document = {"@graph": [{
        "@type": ["Place", "MovieTheater"],
        "name": "Vue Test Cinema",
        "address": "Test Street, Test Town",
    }]}
    html = (
        '<script type="application/ld+json">'
        + json.dumps(document)
        + "</script>"
    )
    venue = parse_vue_public_cinema_page(
        html, "https://www.myvue.com/cinema/test-town/whats-on"
    )
    assert venue.name == "Vue Test Cinema"
    assert venue.address == "Test Street, Test Town"



def test_parse_public_whats_on_cinema_directory_links():
    html = """
    <a href="/cinema/finchley-road/whats-on">London - Finchley Road</a>
    <a href="https://www.myvue.com/cinema/acc rington/whats-on">Bad slug</a>
    <a href="/cinema/finchley-road">Duplicate venue</a>
    <a href="/book-tickets/summary/123">Booking path</a>
    <a href="https://example.com/cinema/other/whats-on">Other host</a>
    <a href="/cinema/glasgow-fort/whats-on">Glasgow (Glasgow Fort Shopping Centre)</a>
    """
    venues = parse_vue_cinema_directory(
        html, "https://www.myvue.com/whats-on"
    )
    assert [(v.source_venue_id, v.name) for v in venues] == [
        ("finchley-road", "London - Finchley Road"),
        ("glasgow-fort", "Glasgow (Glasgow Fort Shopping Centre)"),
    ]


def test_directory_excludes_republic_of_ireland_venues():
    html = """
    <a href="/cinema/dublin/whats-on">Dublin</a>
    <a href="/cinema/limerick/whats-on">Limerick</a>
    <a href="/cinema/glasgow-fort/whats-on">Glasgow Fort</a>
    """
    venues = parse_vue_cinema_directory(
        html, "https://www.myvue.com/legal/accessibility"
    )
    assert [venue.source_venue_id for venue in venues] == ["glasgow-fort"]


def test_directory_parser_requires_public_whats_on_url():
    assert parse_vue_cinema_directory(
        '<a href="/cinema/test/whats-on">Test</a>',
        "https://www.myvue.com/book-tickets/summary/123",
    ) == []
    assert parse_vue_cinema_directory(
        '<a href="/cinema/test/whats-on">Test</a>',
        "https://www.myvue.com/",
    )[0].source_venue_id == "test"
    assert parse_vue_cinema_directory(
        '<a href="/cinema/accrington/accessibility">Vue Accrington</a>',
        "https://www.myvue.com/legal/accessibility",
    )[0].source_venue_id == "accrington"
