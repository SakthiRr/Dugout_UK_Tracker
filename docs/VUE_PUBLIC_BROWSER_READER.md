# Vue public browser reader

The first browser component is intentionally limited to ordinary public information pages:

- `/legal/accessibility` for the public UK cinema directory
- `/sitemap.xml`
- `/whats-on`
- `/cinema/{slug}/whats-on` for public cinema information

It uses a normal Playwright Chromium page and reads rendered HTML only. It does not inspect browser network traffic, extract guest tokens, call undocumented API routes, navigate to booking/session/seat/order/account routes, or interact with booking controls.

It stops on HTTP 401, 403, 429, unexpected status, off-domain redirects, or visible access challenges. It does not retry, rotate proxies, solve CAPTCHAs, or bypass restrictions. A caller must continue to check current Vue terms and robots instructions before deployment.

This is a safe first browser integration for public venue metadata. It is **not** the live showtime collector and does not establish live ticket-sales access. The undocumented API/guest-session adapter remains disabled pending permission/access clarification.

Playwright is optional; install it in a dedicated browser-enabled environment with its Chromium browser before running. It is not added to the main lightweight requirements file.
