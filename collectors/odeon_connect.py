"""Read-only adapter for Vista Connect V1/V2.

This is a separate integration from ODEON's OCAPI bootstrap. Connect requires
an operator-issued base URL and connectApiToken. No public endpoint or token is
assumed. Only HTTP GET is exposed; no order/booking methods exist.
"""
import os
from urllib.parse import urljoin

from curl_cffi import requests


class VistaConnectConfigurationError(RuntimeError):
    pass


class VistaConnectClient:
    def __init__(
        self,
        base_url=None,
        api_token=None,
        tenant_id=None,
        timeout=25,
        session=None,
    ):
        self.base_url = (
            base_url or os.getenv("ODEON_CONNECT_BASE_URL", "")
        ).strip().rstrip("/") + "/"
        self.api_token = api_token or os.getenv("ODEON_CONNECT_API_TOKEN")
        self.tenant_id = tenant_id or os.getenv("ODEON_CONNECT_TENANT_ID")
        self.timeout = timeout
        self.session = session or requests.Session()

        if not self.base_url.strip("/"):
            raise VistaConnectConfigurationError(
                "Set ODEON_CONNECT_BASE_URL to the authorised ODEON Vista Connect URL."
            )
        if not self.api_token:
            raise VistaConnectConfigurationError(
                "Set ODEON_CONNECT_API_TOKEN. This token must be issued by the ODEON/Vista administrator."
            )
        if not self.base_url.startswith(("https://", "http://")):
            raise VistaConnectConfigurationError(
                "ODEON_CONNECT_BASE_URL must be an HTTP(S) URL."
            )

        self.headers = {
            "Accept": "application/json",
            "connectApiToken": self.api_token,
        }
        if self.tenant_id:
            self.headers["tenantId"] = self.tenant_id

    def get(self, path, params=None):
        """Perform a read-only GET against an explicitly configured path."""
        if not path or path.startswith(("http://", "https://")):
            raise ValueError("Pass a relative Vista Connect endpoint path.")
        url = urljoin(self.base_url, path.lstrip("/"))
        response = self.session.get(
            url,
            params=params,
            headers=self.headers,
            timeout=self.timeout,
        )
        if response.status_code != 200:
            preview = (response.text or "").replace("\n", " ")[:300]
            raise RuntimeError(
                f"Vista Connect GET failed: HTTP {response.status_code}; "
                f"path={path}; response={preview}"
            )
        try:
            return response.json()
        except ValueError as exc:
            raise RuntimeError(
                f"Vista Connect returned non-JSON data for {path}."
            ) from exc

    def close(self):
        self.session.close()
