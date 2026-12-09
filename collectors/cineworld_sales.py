
"""Cineworld sales capture.

Keeps the existing Cineworld discovery and seat-map implementation,
and adds the missing ticket-price API capture.
"""

import time
from datetime import datetime, timezone

from collectors.cineworld import (
    API_BASE,
    MAX_REQUEST_ATTEMPTS,
    REQUEST_TIMEOUT,
    RETRY_DELAYS,
    CineworldCollector,
)


class CineworldSalesCollector(CineworldCollector):
    """Cineworld discovery, seat maps and ticket prices."""

    def capture_ticket_prices(self, showtime_id):
        url = (
            API_BASE
            + f"showtimes/{showtime_id}/ticket-prices"
        )

        for attempt in range(MAX_REQUEST_ATTEMPTS):
            try:
                response = self.session.get(
                    url,
                    headers=self._get_headers(),
                    timeout=REQUEST_TIMEOUT,
                )

                if response.status_code == 429:
                    return {
                        "success": False,
                        "reason": "RATE_LIMIT",
                        "showtime_id": str(showtime_id),
                    }

                if response.status_code >= 500:
                    if attempt < MAX_REQUEST_ATTEMPTS - 1:
                        time.sleep(RETRY_DELAYS[attempt])
                        continue

                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                    }

                if response.status_code != 200:
                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                    }

                payload = response.json()

                related = payload.get("relatedData") or {}

                ticket_types = related.get("ticketTypes") or []
                raw_prices = payload.get("ticketPrices") or []

                if not isinstance(ticket_types, list):
                    ticket_types = []

                if not isinstance(raw_prices, list):
                    raw_prices = []

                types_by_id = {}

                for ticket_type in ticket_types:
                    if not isinstance(ticket_type, dict):
                        continue

                    type_id = ticket_type.get("id")

                    if type_id is not None:
                        types_by_id[str(type_id)] = ticket_type

                def to_number(value):
                    if value is None:
                        return None

                    try:
                        number = float(value)
                    except (TypeError, ValueError):
                        return None

                    if number < 0:
                        return None

                    return number

                def read_name(value):
                    if value is None:
                        return ""

                    if isinstance(value, dict):
                        value = value.get("text", "")

                    return str(value).strip()

                normalised_prices = []

                for item in raw_prices:
                    if not isinstance(item, dict):
                        continue

                    type_id = item.get("ticketTypeId")

                    ticket_type = types_by_id.get(
                        str(type_id),
                        {},
                    )

                    name = (
                        read_name(
                            ticket_type.get("description")
                        )
                        or read_name(
                            ticket_type.get("name")
                        )
                        or read_name(
                            item.get("description")
                        )
                        or "Unknown"
                    )

                    price_data = item.get("price") or {}
                    fee_data = item.get("bookingFee") or {}

                    if not isinstance(price_data, dict):
                        price_data = {}

                    if not isinstance(fee_data, dict):
                        fee_data = {}

                    restrictions = (
                        item.get("restrictions") or []
                    )

                    voucher_codes = (
                        item.get("voucherTypeCodes") or []
                    )

                    if not isinstance(restrictions, list):
                        restrictions = [restrictions]

                    if not isinstance(voucher_codes, list):
                        voucher_codes = [voucher_codes]

                    normalised_prices.append({
                        "ticket_type_id": (
                            str(type_id)
                            if type_id is not None
                            else None
                        ),
                        "name": name,
                        "long_description": (
                            read_name(
                                ticket_type.get(
                                    "longDescription"
                                )
                            ) or None
                        ),
                        "price_including_tax": to_number(
                            price_data.get(
                                "valueIncludingTax"
                            )
                        ),
                        "price_excluding_tax": to_number(
                            price_data.get(
                                "valueExcludingTax"
                            )
                        ),
                        "tax": to_number(
                            price_data.get("tax")
                        ),
                        "booking_fee_including_tax": to_number(
                            fee_data.get(
                                "amountIncludingTax"
                            )
                        ),
                        "is_default": (
                            item.get("isDefault") is True
                        ),
                        "restrictions": restrictions,
                        "restricted_to_members": bool(
                            ticket_type.get(
                                "isRestrictedToMembers"
                            )
                            or item.get(
                                "isRestrictedToMembers"
                            )
                            or item.get(
                                "restrictedToMembers"
                            )
                        ),
                        "third_party_member_scheme_id": (
                            item.get(
                                "thirdPartyMemberSchemeId"
                            )
                            or ticket_type.get(
                                "thirdPartyMemberSchemeId"
                            )
                        ),
                        "voucher_type_codes": voucher_codes,
                    })

                if not normalised_prices:
                    return {
                        "success": False,
                        "reason": "NO_TICKET_PRICES",
                        "showtime_id": str(showtime_id),
                    }

                return {
                    "success": True,
                    "captured_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "showtime_id": str(showtime_id),
                    "currency": "GBP",
                    "ticket_prices": normalised_prices,
                }

            except Exception as error:
                if attempt < MAX_REQUEST_ATTEMPTS - 1:
                    time.sleep(RETRY_DELAYS[attempt])
                    continue

                return {
                    "success": False,
                    "reason": (
                        f"{type(error).__name__}: "
                        f"{str(error)[:250]}"
                    ),
                    "showtime_id": str(showtime_id),
                }

        return {
            "success": False,
            "reason": "MAX_RETRIES_EXCEEDED",
            "showtime_id": str(showtime_id),
        }
