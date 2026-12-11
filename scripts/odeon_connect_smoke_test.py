"""Read-only smoke test for an operator-authorised Vista Connect instance.

Configure the base URL, API token and exact endpoint paths supplied by Vista /
ODEON. The script only sends GET requests. It does not create orders, bookings,
holds, reservations or payments.
"""
import json
import os
import sys

from collectors.odeon_connect import (
    VistaConnectClient,
    VistaConnectConfigurationError,
)


def main():
    try:
        client = VistaConnectClient()
    except VistaConnectConfigurationError as exc:
        print("CONFIGURATION_REQUIRED:", exc)
        print("RESULT: NOT_TESTED_NO_AUTHORISED_CONNECT_CREDENTIALS")
        return 2

    checks = [
        ("cinemas", os.getenv("ODEON_CONNECT_CINEMAS_PATH")),
        ("sessions", os.getenv("ODEON_CONNECT_SESSIONS_PATH")),
        ("seat_plan", os.getenv("ODEON_CONNECT_SEATPLAN_PATH")),
        ("session_tickets", os.getenv("ODEON_CONNECT_TICKETS_PATH")),
    ]
    configured = [(name, path) for name, path in checks if path]

    if not configured:
        print("CONFIGURATION_REQUIRED: Set at least ODEON_CONNECT_CINEMAS_PATH.")
        print("Use exact relative paths supplied by the ODEON/Vista administrator.")
        client.close()
        return 2

    failures = 0
    try:
        for name, path in configured:
            if "{" in path or "}" in path:
                print(f"SKIPPED {name}: path requires a session/site identifier.")
                continue
            try:
                payload = client.get(path)
                count = None
                if isinstance(payload, list):
                    count = len(payload)
                elif isinstance(payload, dict):
                    for key in ("value", "items", "cinemas", "sessions", "data"):
                        if isinstance(payload.get(key), list):
                            count = len(payload[key])
                            break
                print(
                    "CONNECT_GET_SUCCESS:",
                    json.dumps({"check": name, "path": path, "items": count}),
                )
            except Exception as exc:
                failures += 1
                print(f"CONNECT_GET_FAILED {name}: {type(exc).__name__}: {exc}")
    finally:
        client.close()

    if failures:
        print("RESULT: CONNECT_CONFIGURED_BUT_ONE_OR_MORE_READS_FAILED")
        return 1
    print("RESULT: CONNECT_READ_ONLY_SMOKE_TEST_COMPLETED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
