"""ODEON seat and ticket-price capture built on the existing discovery client.

This collector only reads public showtime, seat-layout, seat-availability and
ticket-price endpoints. It never creates orders or reserves seats.
"""

from datetime import datetime, timezone

from collectors.odeon import OdeonCollector


class OdeonSalesCollector(OdeonCollector):
    """ODEON discovery plus normalised seat and ticket-price captures."""

    def __init__(self):
        super().__init__()
        self._layout_by_showtime = {}

    def _get(self, path, params=None):
        payload = super()._get(path, params=params)

        # The showtime response carries the layout identifier needed by the
        # separate seat-layout endpoint. Capture it without changing the
        # existing discovery implementation.
        if path.startswith("showtimes/by-business-date/"):
            for show in self._items(payload, "showtimes"):
                if not isinstance(show, dict):
                    continue
                show_id = show.get("id") or show.get("ID")
                layout_id = (
                    show.get("seatLayoutId")
                    or show.get("layoutId")
                )
                if show_id is not None and layout_id is not None:
                    self._layout_by_showtime[str(show_id)] = str(layout_id)

        return payload

    @staticmethod
    def _number(value):
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, dict):
            value = value.get("amount", value.get("value"))
        if value is None or isinstance(value, bool):
            return None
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

    def capture_availability_summary(self, showtime_id):
        """Capture Vista's showtime-level availability summary.

        This is not a sold-seat feed: unavailable seats may include held,
        house, blocked or otherwise unavailable seats.
        """
        showtime_id = str(showtime_id)
        path = f"showtimes/{showtime_id}/availability"

        try:
            payload = self._get(path)
            summary = payload.get("showtimeAvailability") or payload
            if not isinstance(summary, dict):
                return {
                    "success": False,
                    "reason": "INVALID_AVAILABILITY_RESPONSE",
                    "showtime_id": showtime_id,
                    "raw_payload": payload,
                }

            area_summaries = summary.get("areaCategorySeatSummaries") or []
            if not isinstance(area_summaries, list):
                area_summaries = []

            parsed_areas = []
            for area in area_summaries:
                if not isinstance(area, dict):
                    continue
                total = area.get("totalCount")
                available = area.get("availableCount")
                if not isinstance(total, int) or not isinstance(available, int):
                    continue
                if total < 0 or available < 0 or available > total:
                    continue
                parsed_areas.append({
                    "area_category_id": area.get("areaCategoryId"),
                    "total_count": total,
                    "available_count": available,
                    "unavailable_count": total - available,
                })

            if parsed_areas:
                total_count = sum(x["total_count"] for x in parsed_areas)
                available_count = sum(
                    x["available_count"] for x in parsed_areas
                )
                calculation_basis = "area_category_summaries"
            else:
                seat_summary = summary.get("seatSummary") or {}
                if not isinstance(seat_summary, dict):
                    seat_summary = {}
                total_count = seat_summary.get("totalCount")
                available_count = seat_summary.get("availableCount")
                if (
                    not isinstance(total_count, int)
                    or not isinstance(available_count, int)
                    or total_count < 0
                    or available_count < 0
                    or available_count > total_count
                ):
                    return {
                        "success": False,
                        "reason": "AVAILABILITY_COUNTS_MISSING_OR_INVALID",
                        "showtime_id": showtime_id,
                        "raw_payload": payload,
                    }
                calculation_basis = "overall_seat_summary"

            unavailable_count = total_count - available_count
            occupancy_estimate = (
                round(unavailable_count / total_count * 100, 2)
                if total_count else None
            )

            return {
                "success": True,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "showtime_id": showtime_id,
                "is_sold_out": summary.get("isSoldOut"),
                "total_seats": total_count,
                "available_seats": available_count,
                "unavailable_seats": unavailable_count,
                "occupancy_estimate": occupancy_estimate,
                "calculation_basis": calculation_basis,
                "area_category_summaries": parsed_areas,
                "sales_status": "AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES",
                "source_url": self.api_base + path,
                "raw_payload": payload,
            }
        except Exception as error:
            return {
                "success": False,
                "reason": f"{type(error).__name__}: {str(error)[:250]}",
                "showtime_id": showtime_id,
                "source_url": (
                    self.api_base + path if self.api_base else path
                ),
            }

    def capture_seat_map(self, showtime_id):
        """Fetch layout + availability and preserve every raw seat status."""
        showtime_id = str(showtime_id)
        layout_id = self._layout_by_showtime.get(showtime_id)

        if not layout_id:
            return {
                "success": False,
                "reason": "SEAT_LAYOUT_ID_NOT_FOUND",
                "showtime_id": showtime_id,
            }

        try:
            layout_payload = self._get(f"seat-layouts/{layout_id}")
            availability_payload = self._get(
                f"showtimes/{showtime_id}/seat-availability"
            )

            seat_layout = layout_payload.get("seatLayout") or {}
            areas = seat_layout.get("areas") or []
            availability = availability_payload.get(
                "seatAvailabilities"
            ) or []

            if not isinstance(areas, list) or not areas:
                return {
                    "success": False,
                    "reason": "NO_SEAT_LAYOUT_AREAS",
                    "showtime_id": showtime_id,
                    "raw_layout": layout_payload,
                }

            status_map = {
                "available": "available",
                "sold": "sold",
                "held": "held",
                "reserved": "held",
                "house": "house",
                "broken": "blocked",
                "blocked": "blocked",
                "unavailable": "unknown",
            }

            raw_statuses = {}
            if isinstance(availability, list):
                for item in availability:
                    if not isinstance(item, dict):
                        continue
                    seat_id = item.get("seatId") or item.get("id")
                    if seat_id is None:
                        continue
                    raw_status = str(item.get("status") or "unknown").strip()
                    raw_statuses[str(seat_id)] = status_map.get(
                        raw_status.casefold(), "unknown"
                    )

            layout_seat_ids = set()
            seat_statuses = {}
            seat_metadata = {}

            for area in areas:
                if not isinstance(area, dict):
                    continue
                area_id = str(
                    area.get("areaCategoryId") or area.get("id") or ""
                )
                area_name = self._read_area_name(area.get("name"))

                for row in area.get("rows") or []:
                    if not isinstance(row, dict):
                        continue
                    for seat in row.get("seats") or []:
                        if not isinstance(seat, dict):
                            continue
                        seat_id = seat.get("id") or seat.get("seatId")
                        if seat_id is None:
                            continue
                        seat_id = str(seat_id)
                        layout_seat_ids.add(seat_id)
                        seat_statuses[seat_id] = raw_statuses.get(
                            seat_id, "unknown"
                        )
                        seat_metadata[seat_id] = {
                            "area_category_id": str(
                                seat.get("areaCategoryId") or area_id
                            ),
                            "area_name": area_name,
                            "row": str(
                                seat.get("rowLabel") or row.get("label") or ""
                            ),
                            "seat_label": str(seat.get("label") or ""),
                            "seat_type": str(seat.get("type") or "Normal"),
                        }

            # Retain API availability records not represented in the layout
            # rather than silently discarding potentially valid seats.
            for seat_id, status in raw_statuses.items():
                seat_statuses.setdefault(seat_id, status)

            if not seat_statuses:
                return {
                    "success": False,
                    "reason": "NO_USABLE_SEATS",
                    "showtime_id": showtime_id,
                    "raw_layout": layout_payload,
                    "raw_availability": availability_payload,
                }

            counts = {
                status: sum(1 for value in seat_statuses.values() if value == status)
                for status in (
                    "available", "sold", "held", "house", "blocked", "unknown"
                )
            }
            denominator = counts["sold"] + counts["available"]
            occupancy = (
                round(counts["sold"] / denominator * 100, 2)
                if denominator else None
            )

            return {
                "success": True,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "showtime_id": showtime_id,
                "layout_id": layout_id,
                "total_seats": len(seat_statuses),
                "layout_seats": len(layout_seat_ids),
                "seat_statuses": seat_statuses,
                "seat_metadata": seat_metadata,
                "sold_seats": counts["sold"],
                "available_seats": counts["available"],
                "held_seats": counts["held"],
                "house_seats": counts["house"],
                "blocked_seats": counts["blocked"],
                "unknown_seats": counts["unknown"],
                "occupancy": occupancy,
                "raw_layout": layout_payload,
                "raw_availability": availability_payload,
            }
        except Exception as error:
            return {
                "success": False,
                "reason": f"{type(error).__name__}: {str(error)[:250]}",
                "showtime_id": showtime_id,
                "layout_id": layout_id,
            }

    @staticmethod
    def _read_area_name(value):
        if isinstance(value, dict):
            return str(
                value.get("text") or value.get("name")
                or value.get("label") or ""
            )
        return str(value or "")

    def capture_ticket_prices(self, showtime_id):
        """Capture all ticket price options and related ticket metadata."""
        showtime_id = str(showtime_id)
        path = f"showtimes/{showtime_id}/ticket-prices"

        try:
            payload = self._get(path)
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
                identifier = ticket_type.get("id")
                if identifier is not None:
                    types_by_id[str(identifier)] = ticket_type

            normalised = []
            for item in raw_prices:
                if not isinstance(item, dict):
                    continue

                type_id = item.get("ticketTypeId")
                metadata = types_by_id.get(str(type_id), {})
                price = item.get("price") or {}
                fee = item.get("bookingFee") or {}

                if not isinstance(price, dict):
                    price = {}
                if not isinstance(fee, dict):
                    fee = {}

                # A price option without a valid tax-inclusive face price
                # cannot be used for ATP/gross estimation. Do not preserve
                # malformed values as apparently usable ticket-price rows.
                price_including_tax = self._number(
                    price.get("valueIncludingTax")
                )
                if price_including_tax is None:
                    continue

                name = (
                    self._read_area_name(metadata.get("description"))
                    or self._read_area_name(metadata.get("name"))
                    or str(type_id or "Unknown")
                )
                restrictions = self._as_list(item.get("restrictions"))
                member_only = bool(
                    metadata.get("isMemberOnly")
                    or metadata.get("memberOnly")
                    or metadata.get("isRestrictedToMembers")
                    or item.get("isRestrictedToMembers")
                    or item.get("restrictedToMembers")
                )
                subscription_id = (
                    metadata.get("subscriptionId")
                    or item.get("subscriptionId")
                )
                discount = item.get("discount")
                discount_id = (
                    item.get("discountId")
                    or (
                        discount.get("id")
                        if isinstance(discount, dict) else None
                    )
                )

                normalised.append({
                    "ticket_type_id": (
                        str(type_id) if type_id is not None else None
                    ),
                    "name": name,
                    "long_description": (
                        self._read_area_name(metadata.get("longDescription"))
                        or None
                    ),
                    "ticket_category": (
                        self._read_area_name(metadata.get("category")) or None
                    ),
                    "ticket_type_code": (
                        self._read_area_name(metadata.get("type")) or None
                    ),
                    "is_child_ticket": (
                        bool(metadata.get("isChildTicket"))
                        if metadata.get("isChildTicket") is not None else None
                    ),
                    "area_category_id": (
                        str(
                            item.get("areaCategoryId")
                            or metadata.get("areaCategoryId")
                        )
                        if (
                            item.get("areaCategoryId")
                            or metadata.get("areaCategoryId")
                        ) is not None else None
                    ),
                    "price_including_tax": price_including_tax,
                    "price_excluding_tax": self._number(
                        price.get("valueExcludingTax")
                    ),
                    "tax": self._number(price.get("tax")),
                    "booking_fee_including_tax": self._number(
                        fee.get("amountIncludingTax")
                    ),
                    "is_default": item.get("isDefault") is True,
                    "restrictions": restrictions,
                    "restricted_to_members": member_only,
                    "third_party_member_scheme_id": (
                        str(subscription_id) if subscription_id else None
                    ),
                    "voucher_type_codes": self._as_list(
                        item.get("voucherTypeCodes")
                    ),
                    "discount_id": (
                        str(discount_id) if discount_id is not None else None
                    ),
                    "discount": discount,
                    "raw_metadata": {
                        "ticket_type": metadata,
                        "ticket_price": item,
                    },
                })

            if not normalised:
                return {
                    "success": False,
                    "reason": "NO_TICKET_PRICES",
                    "showtime_id": showtime_id,
                    "source_url": self.api_base + path,
                    "raw_payload": payload,
                }

            return {
                "success": True,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "showtime_id": showtime_id,
                "currency": "GBP",
                "source_url": self.api_base + path,
                "raw_payload": payload,
                "ticket_prices": normalised,
            }
        except Exception as error:
            return {
                "success": False,
                "reason": f"{type(error).__name__}: {str(error)[:250]}",
                "showtime_id": showtime_id,
                "source_url": (
                    self.api_base + path if self.api_base else path
                ),
            }
