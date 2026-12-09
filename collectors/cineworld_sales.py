
"""Cineworld sales collector with complete ticket-price metadata capture."""

import json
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
    """Cineworld discovery, seat maps and full ticket-price catalogue."""

    @staticmethod
    def _read_value(value):
        if isinstance(value, dict):
            for key in ("text", "name", "label", "value", "code"):
                result = value.get(key)
                if result is not None and str(result).strip():
                    return str(result).strip()
            return ""
        if value is None:
            return ""
        return str(value).strip()

    @staticmethod
    def _number(value):
        if value is None:
            return None
        if isinstance(value, dict):
            value = value.get("amount", value.get("value"))
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if number >= 0 else None

    @staticmethod
    def _as_list(value):
        if value is None:
            return []
        return value if isinstance(value, list) else [value]

    def capture_ticket_prices(self, showtime_id):
        url = API_BASE + f"showtimes/{showtime_id}/ticket-prices"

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
                        "source_url": url,
                    }

                if response.status_code >= 500:
                    if attempt < MAX_REQUEST_ATTEMPTS - 1:
                        time.sleep(RETRY_DELAYS[attempt])
                        continue
                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                        "source_url": url,
                    }

                if response.status_code != 200:
                    return {
                        "success": False,
                        "reason": f"HTTP_{response.status_code}",
                        "showtime_id": str(showtime_id),
                        "source_url": url,
                    }

                payload = response.json()
                if not isinstance(payload, dict):
                    return {
                        "success": False,
                        "reason": "INVALID_JSON_STRUCTURE",
                        "showtime_id": str(showtime_id),
                        "source_url": url,
                    }

                related = payload.get("relatedData") or {}
                if not isinstance(related, dict):
                    related = {}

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

                normalised_prices = []

                for item in raw_prices:
                    if not isinstance(item, dict):
                        continue

                    type_id = item.get("ticketTypeId")
                    ticket_type = types_by_id.get(str(type_id), {})

                    name = (
                        self._read_value(ticket_type.get("description"))
                        or self._read_value(ticket_type.get("name"))
                        or self._read_value(item.get("description"))
                        or "Unknown"
                    )

                    long_description = (
                        self._read_value(
                            ticket_type.get("longDescription")
                        )
                        or self._read_value(
                            ticket_type.get("long_description")
                        )
                        or None
                    )

                    price_data = item.get("price") or {}
                    fee_data = item.get("bookingFee") or {}

                    if not isinstance(price_data, dict):
                        price_data = {}
                    if not isinstance(fee_data, dict):
                        fee_data = {}

                    restrictions = self._as_list(
                        item.get("restrictions")
                    )
                    voucher_codes = self._as_list(
                        item.get("voucherTypeCodes")
                    )

                    restricted = (
                        ticket_type.get("isRestrictedToMembers")
                        or item.get("isRestrictedToMembers")
                        or item.get("restrictedToMembers")
                    )

                    is_child = ticket_type.get(
                        "isChildTicket",
                        item.get("isChildTicket"),
                    )

                    discount = item.get("discount")
                    discount_id = (
                        item.get("discountId")
                        or (
                            discount.get("id")
                            if isinstance(discount, dict)
                            else None
                        )
                    )

                    normalised_prices.append({
                        "ticket_type_id": (
                            str(type_id) if type_id is not None else None
                        ),
                        "name": name,
                        "long_description": long_description,
                        "ticket_category": (
                            self._read_value(
                                ticket_type.get("category")
                            ) or None
                        ),
                        "ticket_type_code": (
                            self._read_value(
                                ticket_type.get("type")
                            ) or None
                        ),
                        "is_child_ticket": (
                            bool(is_child) if is_child is not None else None
                        ),
                        "area_category_id": (
                            str(
                                item.get("areaCategoryId")
                                or ticket_type.get("areaCategoryId")
                            )
                            if (
                                item.get("areaCategoryId")
                                or ticket_type.get("areaCategoryId")
                            ) is not None
                            else None
                        ),
                        "price_including_tax": self._number(
                            price_data.get("valueIncludingTax")
                        ),
                        "price_excluding_tax": self._number(
                            price_data.get("valueExcludingTax")
                        ),
                        "tax": self._number(price_data.get("tax")),
                        "booking_fee_including_tax": self._number(
                            fee_data.get("amountIncludingTax")
                        ),
                        "is_default": item.get("isDefault") is True,
                        "restrictions": restrictions,
                        "restricted_to_members": bool(restricted),
                        "third_party_member_scheme_id": (
                            item.get("thirdPartyMemberSchemeId")
                            or ticket_type.get(
                                "thirdPartyMemberSchemeId"
                            )
                        ),
                        "voucher_type_codes": voucher_codes,
                        "discount_id": (
                            str(discount_id)
                            if discount_id is not None
                            else None
                        ),
                        "discount": discount,
                        "raw_metadata": {
                            "ticket_type": ticket_type,
                            "ticket_price": item,
                        },
                    })

                if not normalised_prices:
                    return {
                        "success": False,
                        "reason": "NO_TICKET_PRICES",
                        "showtime_id": str(showtime_id),
                        "source_url": url,
                        "raw_payload": payload,
                    }

                return {
                    "success": True,
                    "captured_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "showtime_id": str(showtime_id),
                    "currency": "GBP",
                    "source_url": url,
                    "raw_payload": payload,
                    "ticket_prices": normalised_prices,
                }

            except Exception as error:
                if attempt < MAX_REQUEST_ATTEMPTS - 1:
                    time.sleep(RETRY_DELAYS[attempt])
                    continue

                return {
                    "success": False,
                    "reason": (
                        f"{type(error).__name__}: {str(error)[:250]}"
                    ),
                    "showtime_id": str(showtime_id),
                    "source_url": url,
                }

        return {
            "success": False,
            "reason": "MAX_RETRIES_EXCEEDED",
            "showtime_id": str(showtime_id),
            "source_url": url,
        }
