"""Conservative browser reader for Vue's ordinary public pages.

This is deliberately NOT a Vue API/guest-token client. It navigates only
robots-allowed public directory and cinema information pages, performs GET
page navigation, and stops on access-denied/challenge responses. It never
visits booking, screening, order, account, login, or API routes.
"""
import re
import time
from urllib.parse import urlparse

from collectors.vue_public import (
    VUE_HOST,
    parse_vue_cinema_directory,
    parse_vue_public_cinema_page,
    parse_vue_sitemap,
)

VUE_ORIGIN = f"https://{VUE_HOST}"
_PUBLIC_FIXED_PATHS = {"/", "/whats-on", "/legal/accessibility", "/sitemap.xml"}
_CINEMA_PATH = re.compile(r"^/cinema/[a-z0-9-]+/whats-on/?$", re.IGNORECASE)
_CHALLENGE_MARKERS = (
    "verify you are human",
    "verify that you are human",
    "access denied",
    "request blocked",
    "unusual traffic",
    "captcha",
    "too many requests",
)


class VuePublicAccessError(RuntimeError):
    """Vue's public page could not be read without crossing an access boundary."""


class VuePublicBrowser:
    """Read public Vue directory/cinema pages in a normal browser session.

    Playwright is optional and imported only when no test/browser factory is
    injected. This class does not inspect network requests or extract tokens.
    """

    def __init__(self, browser_factory=None, pause_seconds=1.0, timeout_ms=30000):
        self.browser_factory = browser_factory
        self.pause_seconds = max(0.0, float(pause_seconds))
        self.timeout_ms = int(timeout_ms)
        self._playwright = None
        self._browser = None
        self._page = None
        self._last_request = 0.0

    def __enter__(self):
        if self.browser_factory:
            self._page = self.browser_factory()
            return self
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Vue public browser requires optional Playwright installation."
            ) from exc
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        context = self._browser.new_context(
            locale="en-GB",
            timezone_id="Europe/London",
        )
        self._page = context.new_page()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
        return False

    def close(self):
        if self._page is not None:
            # Injected pages are owned by the caller/test.
            if not self.browser_factory:
                try:
                    self._page.context.close()
                except Exception:
                    pass
            self._page = None
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None

    @staticmethod
    def _validate_url(url):
        parsed = urlparse(url)
        path = parsed.path or "/"
        # Vue may canonicalise public pages by adding a trailing slash.
        normalised_path = path.rstrip("/") or "/"
        allowed = (
            normalised_path in _PUBLIC_FIXED_PATHS
            or bool(_CINEMA_PATH.fullmatch(path))
        )
        if (
            parsed.scheme != "https"
            or parsed.netloc.lower() != VUE_HOST
            or parsed.query
            or parsed.fragment
            or not allowed
        ):
            raise ValueError("URL is outside Vue's allowlisted public information pages.")
        return url

    def fetch_page(self, url):
        if self._page is None:
            raise RuntimeError("Use VuePublicBrowser as a context manager.")
        url = self._validate_url(url)
        delay = self._last_request + self.pause_seconds - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        try:
            response = self._page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=self.timeout_ms,
            )
        except Exception as exc:
            raise VuePublicAccessError(
                f"Vue public page navigation failed: {type(exc).__name__}"
            ) from None
        finally:
            self._last_request = time.monotonic()

        final_url = getattr(self._page, "url", "")
        try:
            self._validate_url(final_url)
        except ValueError:
            parsed_final = urlparse(final_url)
            # Report only routing metadata; never print query values or fragments.
            raise VuePublicAccessError(
                "Vue redirected outside the public-page allowlist: "
                f"scheme={parsed_final.scheme!r}, "
                f"host={parsed_final.netloc!r}, "
                f"path={parsed_final.path!r}, "
                f"has_query={bool(parsed_final.query)}. "
                "Navigation stopped; destination was not opened further."
            ) from None
        status = response.status if response is not None else None
        if status in (401, 403, 429):
            raise VuePublicAccessError(
                f"Vue refused public page access (HTTP {status}); stopping."
            )
        if status != 200:
            raise VuePublicAccessError(
                f"Vue public page returned HTTP {status}; stopping."
            )
        title = (self._page.title() or "").casefold()
        body = (self._page.locator("body").inner_text(timeout=5000) or "").casefold()
        if any(marker in title or marker in body for marker in _CHALLENGE_MARKERS):
            raise VuePublicAccessError(
                "Vue displayed an access challenge; stopping without attempting to bypass it."
            )
        return self._page.content()

    def discover_public_venues(self):
        """Read Vue's public accessibility directory and return UK venue links."""
        html = self.fetch_page(f"{VUE_ORIGIN}/legal/accessibility")
        venues = parse_vue_cinema_directory(
            html, f"{VUE_ORIGIN}/legal/accessibility"
        )
        if not venues:
            raise VuePublicAccessError(
                "Vue public directory structure was not recognised; no venues synced."
            )
        return venues

    def read_public_venue(self, venue):
        """Read one public cinema information page and parse its JSON-LD metadata."""
        url = f"{VUE_ORIGIN}/cinema/{venue.source_venue_id}/whats-on"
        html = self.fetch_page(url)
        parsed = parse_vue_public_cinema_page(html, url)
        return parsed or venue
