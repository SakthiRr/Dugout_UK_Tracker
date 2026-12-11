"""Offline parsers for Vue's ordinary public pages.

This module never makes HTTP requests. It parses supplied sitemap XML and
public cinema-page HTML fixtures. Callers must independently respect Vue's
current robots.txt, terms, and access controls before retrieving any page.
"""
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

from collectors.base import CinemaVenue

VUE_HOST = "www.myvue.com"
# The official accessibility index currently includes these Republic of
# Ireland venues as well as UK venues. This tracker is UK-only.
VUE_NON_UK_VENUE_SLUGS = {"dublin", "limerick"}
CINEMA_PATH = re.compile(r"^/cinema/([^/?#]+)(?:/(?:whats-on|accessibility))?/?$")


class _SitemapLocParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_loc = False
        self.current = []
        self.locations = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "loc":
            self.in_loc = True
            self.current = []

    def handle_data(self, data):
        if self.in_loc:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "loc" and self.in_loc:
            value = "".join(self.current).strip()
            if value:
                self.locations.append(value)
            self.in_loc = False
            self.current = []


def parse_vue_sitemap(xml_text):
    """Return unique public cinema /whats-on page URLs from sitemap XML."""
    parser = _SitemapLocParser()
    parser.feed(xml_text or "")
    urls = []
    seen = set()
    for url in parser.locations:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc.lower() != VUE_HOST:
            continue
        match = CINEMA_PATH.fullmatch(parsed.path)
        if not match:
            continue
        canonical = f"https://{VUE_HOST}/cinema/{match.group(1)}/whats-on"
        if canonical not in seen:
            seen.add(canonical)
            urls.append(canonical)
    return urls


class _JsonLdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._inside = False
        self._parts = []
        self.documents = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            values = dict(attrs)
            if values.get("type", "").lower() == "application/ld+json":
                self._inside = True
                self._parts = []

    def handle_data(self, data):
        if self._inside:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self._inside:
            raw = "".join(self._parts).strip()
            if raw:
                try:
                    self.documents.append(json.loads(raw))
                except json.JSONDecodeError:
                    pass
            self._inside = False
            self._parts = []


def _walk_jsonld(value):
    if isinstance(value, dict):
        yield value
        graph = value.get("@graph")
        if isinstance(graph, list):
            for item in graph:
                yield from _walk_jsonld(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_jsonld(item)


def _type_matches(value, wanted):
    types = value.get("@type", [])
    if isinstance(types, str):
        types = [types]
    return any(str(item).split("/")[-1].casefold() == wanted.casefold()
               for item in types)


def parse_vue_public_cinema_page(html_text, page_url):
    """Parse one public venue page's JSON-LD into a CinemaVenue.

    Returns None unless a valid Vue cinema URL and a named JSON-LD
    Place/LocalBusiness/Cinema entity are present.
    """
    parsed_url = urlparse(page_url)
    match = CINEMA_PATH.fullmatch(parsed_url.path)
    if parsed_url.scheme != "https" or parsed_url.netloc.lower() != VUE_HOST or not match:
        return None

    parser = _JsonLdParser()
    parser.feed(html_text or "")
    candidates = []
    for document in parser.documents:
        candidates.extend(_walk_jsonld(document))

    for item in candidates:
        if not (_type_matches(item, "MovieTheater")
                or _type_matches(item, "LocalBusiness")
                or _type_matches(item, "Place")):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            continue

        address_data = item.get("address") or {}
        if isinstance(address_data, str):
            address = address_data.strip()
            city = None
            postcode = None
        elif isinstance(address_data, dict):
            parts = [
                address_data.get("streetAddress"),
                address_data.get("addressLocality"),
                address_data.get("addressRegion"),
                address_data.get("postalCode"),
            ]
            address = ", ".join(str(part).strip() for part in parts if part)
            city = address_data.get("addressLocality")
            postcode = address_data.get("postalCode")
        else:
            address = ""
            city = None
            postcode = None

        return CinemaVenue(
            source_venue_id=match.group(1),
            name=name.strip(),
            city=str(city).strip() if city else None,
            postcode=str(postcode).strip() if postcode else None,
            address=address or None,
        )
    return None



class _CinemaLinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self._active = None
        self._parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = dict(attrs).get("href", "")
        parsed = urlparse(href)
        match = CINEMA_PATH.fullmatch(parsed.path)
        if parsed.netloc and parsed.netloc.lower() != VUE_HOST:
            return
        if not match:
            return
        self._active = match.group(1)
        self._parts = []

    def handle_data(self, data):
        if self._active is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._active is not None:
            name = " ".join("".join(self._parts).split())
            if name:
                self.links.append((self._active, name))
            self._active = None
            self._parts = []


def parse_vue_cinema_directory(html_text, page_url):
    """Extract cinema links from Vue's public directory or accessibility index.

    This is an offline parser only. It accepts the public homepage,
    /whats-on, or /legal/accessibility and extracts Vue cinema links.
    """
    parsed = urlparse(page_url)
    public_directory_paths = {"/", "/whats-on", "/legal/accessibility"}
    normalized_path = parsed.path.rstrip("/") or "/"
    if (parsed.scheme != "https" or parsed.netloc.lower() != VUE_HOST
            or normalized_path not in public_directory_paths):
        return []

    parser = _CinemaLinkParser()
    parser.feed(html_text or "")
    venues = []
    seen = set()
    for slug, name in parser.links:
        if slug.casefold() in VUE_NON_UK_VENUE_SLUGS:
            continue
        if slug in seen:
            continue
        seen.add(slug)
        venues.append(CinemaVenue(
            source_venue_id=slug,
            name=name,
            city=None,
            postcode=None,
            address=None,
        ))
    return venues
