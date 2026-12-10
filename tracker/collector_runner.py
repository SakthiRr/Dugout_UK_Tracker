import inspect
import json
import time

from tracker.cinemas import CinemaManager
from tracker.screenings import ScreeningManager
from tracker.database import Database
from tracker.movies import MovieManager
from tracker.operator_registry import create_default_registry


# Conservative Cineworld request pacing.
SALES_REQUEST_GAP_SECONDS = 10
PRICE_REQUEST_GAP_SECONDS = 0.5


class CollectorRunner:

    def __init__(self, database=None, registry=None):
        self.database = database or Database()
        self.cinemas = CinemaManager(self.database)
        self.screenings = ScreeningManager(self.database)
        self.movies = MovieManager(self.database)
        self.registry = registry or create_default_registry()

    def run_operator(
        self,
        operator_code,
        movie_id,
        start_date,
        end_date,
    ):
        """Create and run the registered collector for an operator."""

        collector = self.registry.create(operator_code)

        return self.run(
            collector=collector,
            movie_id=movie_id,
            start_date=start_date,
            end_date=end_date,
        )

    def registered_operators(self):
        """Return registered operator codes."""
        return self.registry.registered_operators()

    def _get_or_create_cinema(self, operator_code, venue):
        with self.database.session() as connection:
            existing = connection.execute(
                """
                SELECT cinema_id
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE o.code = ?
                  AND cs.source_venue_id = ?
                """,
                (
                    operator_code,
                    str(venue.source_venue_id),
                ),
            ).fetchone()

        if existing:
            return existing["cinema_id"]

        cinema_id = self.cinemas.add_cinema(
            name=venue.name,
            city=venue.city,
            postcode=venue.postcode,
            address=venue.address,
        )

        self.cinemas.link_operator_venue(
            cinema_id=cinema_id,
            operator_code=operator_code,
            source_venue_id=venue.source_venue_id,
            source_name=venue.name,
        )

        return cinema_id

    def _save_screening(
        self,
        movie_id,
        operator_code,
        show,
        cinema_id,
    ):
        with self.database.session() as connection:
            existing = connection.execute(
                """
                SELECT ss.screening_id
                FROM screening_sources ss
                JOIN operators o ON o.id = ss.operator_id
                WHERE o.code = ?
                  AND ss.source_screening_id = ?
                """,
                (
                    operator_code,
                    str(show.source_screening_id),
                ),
            ).fetchone()

        source_metadata = {
            "source_film_id": getattr(
                show,
                "source_film_id",
                None,
            ),
            "source_movie_title": getattr(
                show,
                "source_movie_title",
                None,
            ),
        }

        if existing:
            screening_id = existing["screening_id"]

            self.screenings.link_source(
                screening_id=screening_id,
                operator_code=operator_code,
                source_screening_id=show.source_screening_id,
                source_url=show.booking_url,
                **source_metadata,
            )

            return screening_id, False

        screening_id = self.screenings.add_screening(
            movie_id=movie_id,
            cinema_id=cinema_id,
            screening_date=show.screening_date,
            start_time=show.start_time,
            screening_format=show.format,
            language=show.language,
        )

        self.screenings.link_source(
            screening_id=screening_id,
            operator_code=operator_code,
            source_screening_id=show.source_screening_id,
            source_url=show.booking_url,
            **source_metadata,
        )

        return screening_id, True

    def _save_seat_capture(
        self,
        screening_id,
        run_id,
        seat_result,
    ):
        """Save one full seat snapshot and its summary observation."""

        captured_at = seat_result.get("captured_at")

        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO seat_snapshots (
                    screening_id,
                    run_id,
                    snapshot_type,
                    captured_at
                )
                VALUES (?, ?, 'full', COALESCE(?, CURRENT_TIMESTAMP))
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                ),
            )

            snapshot_id = cursor.lastrowid

            seat_statuses = seat_result.get(
                "seat_statuses",
                {},
            )

            records = [
                (
                    snapshot_id,
                    str(seat_id),
                    status,
                )
                for seat_id, status in seat_statuses.items()
            ]

            if records:
                connection.executemany(
                    """
                    INSERT INTO seat_records (
                        snapshot_id,
                        seat_id,
                        seat_status
                    )
                    VALUES (?, ?, ?)
                    """,
                    records,
                )

            connection.execute(
                """
                INSERT INTO screening_observations (
                    screening_id,
                    run_id,
                    observed_at,
                    availability_status,
                    available_seats,
                    sold_seats,
                    occupancy
                )
                VALUES (
                    ?, ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    'captured',
                    ?, ?, ?
                )
                ON CONFLICT(screening_id, run_id)
                DO UPDATE SET
                    observed_at = excluded.observed_at,
                    availability_status = excluded.availability_status,
                    available_seats = excluded.available_seats,
                    sold_seats = excluded.sold_seats,
                    occupancy = excluded.occupancy
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                    seat_result.get("available_seats"),
                    seat_result.get("sold_seats"),
                    seat_result.get("occupancy"),
                ),
            )

        return snapshot_id

    def _save_availability_summary(
        self,
        screening_id,
        run_id,
        availability_result,
        operator_code,
    ):
        """Persist an availability-derived estimate separately from sales."""
        if not availability_result or not availability_result.get("success"):
            return False

        payload = availability_result.get("raw_payload")
        raw_json = (
            json.dumps(payload, ensure_ascii=False, default=str)
            if payload is not None else None
        )

        with self.database.session() as connection:
            operator = connection.execute(
                "SELECT id FROM operators WHERE code = ?",
                (operator_code,),
            ).fetchone()

            connection.execute(
                """
                INSERT INTO availability_summary_snapshots (
                    screening_id,
                    run_id,
                    operator_id,
                    captured_at,
                    total_seats,
                    available_seats,
                    unavailable_seats,
                    occupancy_estimate,
                    is_sold_out,
                    calculation_basis,
                    sales_status,
                    source_url,
                    raw_payload_json
                )
                VALUES (?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP),
                        ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    screening_id,
                    run_id,
                    operator["id"] if operator else None,
                    availability_result.get("captured_at"),
                    availability_result.get("total_seats"),
                    availability_result.get("available_seats"),
                    availability_result.get("unavailable_seats"),
                    availability_result.get("occupancy_estimate"),
                    (
                        int(bool(availability_result["is_sold_out"]))
                        if availability_result.get("is_sold_out") is not None
                        else None
                    ),
                    availability_result.get("calculation_basis"),
                    availability_result.get(
                        "sales_status",
                        "AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES",
                    ),
                    availability_result.get("source_url"),
                    raw_json,
                ),
            )

        return True

    def _save_price_capture(
        self,
        screening_id,
        run_id,
        price_result,
        operator_code,
    ):
        """
        Save every ticket category, price, booking fee
        and available ticket metadata.
        """

        captured_at = price_result.get("captured_at")

        def to_pence(value):
            if value is None:
                return None

            try:
                return round(float(value) * 100)
            except (TypeError, ValueError):
                return None

        def to_json(value):
            if value is None:
                return None

            return json.dumps(
                value,
                ensure_ascii=False,
                default=str,
            )

        with self.database.session() as connection:
            cursor = connection.execute(
                """
                INSERT INTO price_snapshots (
                    screening_id,
                    run_id,
                    captured_at,
                    currency
                )
                VALUES (
                    ?, ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    'GBP'
                )
                """,
                (
                    screening_id,
                    run_id,
                    captured_at,
                ),
            )

            snapshot_id = cursor.lastrowid
            records = []

            for item in price_result.get("ticket_prices", []):
                if not isinstance(item, dict):
                    continue

                price_pence = to_pence(
                    item.get("price_including_tax")
                )

                if price_pence is None or price_pence < 0:
                    continue

                fee_pence = to_pence(
                    item.get("booking_fee_including_tax")
                )

                ticket_type = (
                    item.get("name")
                    or item.get("ticket_type_id")
                    or "Unknown"
                )

                child_value = item.get("is_child_ticket")
                default_value = item.get("is_default")
                restricted_value = item.get(
                    "restricted_to_members"
                )

                records.append((
                    snapshot_id,
                    str(ticket_type),
                    price_pence,
                    max(0, fee_pence or 0),
                    item.get("ticket_type_id"),
                    item.get("long_description"),
                    item.get("ticket_category"),
                    item.get("ticket_type_code"),
                    (
                        int(bool(child_value))
                        if child_value is not None else None
                    ),
                    item.get("area_category_id"),
                    to_pence(item.get("price_excluding_tax")),
                    to_pence(item.get("tax")),
                    (
                        int(bool(default_value))
                        if default_value is not None else None
                    ),
                    to_json(item.get("restrictions")),
                    (
                        int(bool(restricted_value))
                        if restricted_value is not None else None
                    ),
                    (
                        str(item["third_party_member_scheme_id"])
                        if item.get("third_party_member_scheme_id")
                        is not None else None
                    ),
                    to_json(item.get("voucher_type_codes")),
                    (
                        str(item["discount_id"])
                        if item.get("discount_id") is not None
                        else None
                    ),
                    to_json(item.get("discount")),
                    to_json(item.get("raw_metadata")),
                ))

            if records:
                connection.executemany(
                    """
                    INSERT INTO ticket_prices (
                        price_snapshot_id,
                        ticket_type,
                        price_pence,
                        booking_fee_pence,
                        ticket_type_id,
                        long_description,
                        ticket_category,
                        ticket_type_code,
                        is_child_ticket,
                        area_category_id,
                        price_excluding_tax_pence,
                        tax_pence,
                        is_default,
                        restrictions_json,
                        restricted_to_members,
                        third_party_member_scheme_id,
                        voucher_type_codes_json,
                        discount_id,
                        discount_json,
                        raw_metadata_json
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    records,
                )

            raw_payload = price_result.get("raw_payload")

            if raw_payload is not None:
                operator = connection.execute(
                    """
                    SELECT id
                    FROM operators
                    WHERE code = ?
                    """,
                    (operator_code,),
                ).fetchone()

                connection.execute(
                    """
                    INSERT INTO raw_responses (
                        run_id,
                        operator_id,
                        source_url,
                        content_type,
                        payload
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        operator["id"] if operator else None,
                        price_result.get("source_url"),
                        "application/json",
                        to_json(raw_payload),
                    ),
                )

        return snapshot_id, len(records)

    @staticmethod
    def _calculate_equal_weight_atp(price_result, operator_code=None):
        """
        Calculate an indicative ATP from the current screening price capture.

        Each distinct standard ticket type/face-price combination has equal
        weight. Duplicate copies of the same ticket type at the same price
        across seating areas are counted once. Different prices for the same
        ticket type remain separate price options.

        For ODEON, only unrestricted Adult ticket types are eligible.
        Adult prices are retained separately when their face prices differ
        by seating area/category (for example, standard vs Superscreen).

        Booking fees are excluded. Face prices include applicable tax.
        """
        if not price_result or not price_result.get("success"):
            return None

        import json
        from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

        excluded_name_terms = (
            "member", "voucher", "discount", "offer", "bundle",
            "family", "group", "complimentary", "comp ticket",
            "free ticket", "employee", "staff",
        )

        eligible = {}
        for item in price_result.get("ticket_prices", []):
            if not isinstance(item, dict):
                continue

            if item.get("restricted_to_members") is True:
                continue
            if item.get("third_party_member_scheme_id"):
                continue
            if item.get("voucher_type_codes"):
                continue
            if item.get("restrictions"):
                continue
            if item.get("discount_id") is not None:
                continue
            if item.get("discount"):
                continue

            raw_name = item.get("name") or item.get("long_description")
            if isinstance(raw_name, dict):
                raw_name = (
                    raw_name.get("text")
                    or raw_name.get("name")
                    or raw_name.get("label")
                    or ""
                )
            name = " ".join(str(raw_name or "").casefold().split())
            if not name:
                name = str(item.get("ticket_type_id") or "").strip().casefold()
            if not name:
                continue
            if any(term in name for term in excluded_name_terms):
                continue

            # ODEON's public price feed contains child, senior and other
            # ticket types alongside Adult. Use Adult-only face prices for
            # its ATP proxy; never silently mix concession prices into it.
            if str(operator_code or "").strip().casefold() == "odeon":
                if "adult" not in name.split():
                    continue

            try:
                price = Decimal(str(item.get("price_including_tax")))
                if not price.is_finite() or price <= 0:
                    continue
                price_pence = int(
                    (price * 100).quantize(
                        Decimal("1"), rounding=ROUND_HALF_UP
                    )
                )
            except (InvalidOperation, TypeError, ValueError):
                continue

            if price_pence <= 0:
                continue

            ticket_id = str(item.get("ticket_type_id") or name).strip()
            # Deduplicate repeated area rows for the same ticket type and
            # face price, while retaining genuinely different area prices.
            key = (ticket_id.casefold(), price_pence)
            eligible.setdefault(key, {
                "ticket_type_id": item.get("ticket_type_id"),
                "ticket_type": str(raw_name or ticket_id),
                "price_pence": price_pence,
            })

        categories = list(eligible.values())
        if not categories:
            return None

        total_pence = sum(row["price_pence"] for row in categories)
        atp_pence = (
            Decimal(total_pence) / Decimal(len(categories))
        )

        return {
            "atp_pence": atp_pence,
            "category_count": len(categories),
            "categories": categories,
        }

    def _save_gross_estimate(
        self,
        screening_id,
        run_id,
        sold_seats,
        atp_result,
    ):
        """Save sold seats multiplied by the current capture's equal-weight ATP."""

        if not atp_result:
            return False

        try:
            atp_pence = float(atp_result["atp_pence"])
            category_count = int(atp_result["category_count"])
            sold_seats = int(sold_seats or 0)
        except (KeyError, TypeError, ValueError):
            return False

        if atp_pence <= 0 or category_count <= 0 or sold_seats < 0:
            return False

        from decimal import Decimal, ROUND_HALF_UP

        estimated_gross_pence = int(
            (Decimal(sold_seats) * Decimal(str(atp_pence))).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        categories_json = json.dumps(
            atp_result.get("categories", []),
            ensure_ascii=False,
            default=str,
        )
        calculation_basis = (
            "Indicative proxy: sold-status seats multiplied by the "
            "equal-weight mean of eligible standard ticket face prices "
            "from this screening's current price capture. Booking fees "
            "excluded; face prices include tax. Duplicate ticket-type/"
            "price rows across areas counted once. Not confirmed revenue."
        )

        with self.database.session() as connection:
            connection.execute(
                """
                INSERT INTO gross_estimates (
                    screening_id,
                    run_id,
                    estimated_sold,
                    estimated_gross_pence,
                    calculation_basis,
                    atp_pence,
                    atp_category_count,
                    atp_categories_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(screening_id, run_id)
                DO UPDATE SET
                    estimated_sold = excluded.estimated_sold,
                    estimated_gross_pence = excluded.estimated_gross_pence,
                    calculation_basis = excluded.calculation_basis,
                    atp_pence = excluded.atp_pence,
                    atp_category_count = excluded.atp_category_count,
                    atp_categories_json = excluded.atp_categories_json,
                    calculated_at = CURRENT_TIMESTAMP
                """,
                (
                    screening_id,
                    run_id,
                    sold_seats,
                    estimated_gross_pence,
                    calculation_basis,
                    atp_pence,
                    category_count,
                    categories_json,
                ),
            )

        return True

    def _record_sales_log(
        self,
        run_id,
        operator_code,
        status,
        records_found,
        errors,
    ):
        """Record sales collection status."""

        with self.database.session() as connection:
            operator = connection.execute(
                """
                SELECT id
                FROM operators
                WHERE code = ?
                """,
                (operator_code,),
            ).fetchone()

            connection.execute(
                """
                INSERT INTO collection_logs (
                    run_id,
                    operator_id,
                    collector_name,
                    status,
                    records_found,
                    error_message,
                    completed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    run_id,
                    operator["id"] if operator else None,
                    "sales_capture",
                    status,
                    records_found,
                    "\n".join(errors)[:5000] if errors else None,
                ),
            )

    def _collect_sales(
        self,
        collector,
        screenings,
        run_id,
    ):
        """
        Capture seats and prices for collectors that support both
        operations. Collectors without these methods remain compatible.
        """

        summary = {
            "seat_snapshots_saved": 0,
            "price_snapshots_saved": 0,
            "price_entries_saved": 0,
            "gross_estimates_saved": 0,
            "availability_summaries_saved": 0,
            "errors": [],
        }

        capture_seats = getattr(
            collector,
            "capture_seat_map",
            None,
        )

        capture_prices = getattr(
            collector,
            "capture_ticket_prices",
            None,
        )
        capture_availability = getattr(
            collector,
            "capture_availability_summary",
            None,
        )

        if (
            not callable(capture_seats)
            or not callable(capture_prices)
        ):
            return summary

        rate_limited = False

        for index, item in enumerate(screenings):
            screening_id = item["screening_id"]
            show = item["show"]
            source_id = str(show.source_screening_id)

            print(
                f"SALES_CAPTURE_STARTED: "
                f"{source_id} "
                f"({index + 1}/{len(screenings)})"
            )

            seat_result = None
            price_result = None

            try:
                seat_result = capture_seats(source_id)

                # ODEON's showtime-level availability is a fallback only.
                # It is stored separately and never converted into sold seats.
                if (
                    not seat_result.get("success")
                    and callable(capture_availability)
                ):
                    availability_result = capture_availability(source_id)
                    if availability_result.get("success"):
                        saved = self._save_availability_summary(
                            screening_id,
                            run_id,
                            availability_result,
                            operator_code=collector.operator_code,
                        )
                        if saved:
                            summary["availability_summaries_saved"] += 1
                    else:
                        summary["errors"].append(
                            f"{source_id} availability summary: "
                            f"{availability_result.get('reason', 'Unknown failure')}"
                        )

                if seat_result.get("success"):
                    self._save_seat_capture(
                        screening_id,
                        run_id,
                        seat_result,
                    )

                    summary["seat_snapshots_saved"] += 1

                else:
                    reason = seat_result.get(
                        "reason",
                        "Unknown seat capture failure",
                    )

                    summary["errors"].append(
                        f"{source_id} seat capture: {reason}"
                    )

                    if reason == "RATE_LIMIT":
                        rate_limited = True

                if rate_limited:
                    print(
                        "SALES_CAPTURE_STOPPED: "
                        "Cineworld rate limit detected."
                    )
                    break

                time.sleep(PRICE_REQUEST_GAP_SECONDS)

                price_result = capture_prices(source_id)

                if price_result.get("success"):
                    _, saved_entries = self._save_price_capture(
                        screening_id,
                        run_id,
                        price_result,
                        operator_code=collector.operator_code,
                    )

                    summary["price_snapshots_saved"] += 1
                    summary["price_entries_saved"] += saved_entries

                else:
                    reason = price_result.get(
                        "reason",
                        "Unknown price capture failure",
                    )

                    summary["errors"].append(
                        f"{source_id} price capture: {reason}"
                    )

                    if reason == "RATE_LIMIT":
                        rate_limited = True

                if (
                    seat_result
                    and seat_result.get("success")
                    and price_result
                    and price_result.get("success")
                ):
                    atp_result = self._calculate_equal_weight_atp(
                        price_result,
                        operator_code=collector.operator_code,
                    )

                    if atp_result is None:
                        summary["errors"].append(
                            f"{source_id}: no eligible standard ticket "
                            "categories in the current price capture; "
                            "gross estimate skipped."
                        )
                    else:
                        saved = self._save_gross_estimate(
                            screening_id=screening_id,
                            run_id=run_id,
                            sold_seats=seat_result.get("sold_seats", 0),
                            atp_result=atp_result,
                        )

                        if saved:
                            summary["gross_estimates_saved"] += 1
                            print(
                                "ATP_ESTIMATE:",
                                source_id,
                                json.dumps(atp_result, ensure_ascii=False, default=str),
                            )
                        else:
                            summary["errors"].append(
                                f"{source_id}: ATP gross estimate could "
                                "not be saved."
                            )

            except Exception as error:
                message = (
                    f"{source_id}: "
                    f"{type(error).__name__}: "
                    f"{str(error)[:300]}"
                )

                summary["errors"].append(message)

                print("SALES_CAPTURE_ERROR:", message)

            print(
                f"SALES_CAPTURE_COMPLETED: {source_id}"
            )

            if rate_limited:
                print(
                    "SALES_CAPTURE_STOPPED: "
                    "No further screening requests will be sent."
                )
                break

            if index < len(screenings) - 1:
                time.sleep(SALES_REQUEST_GAP_SECONDS)

        log_status = (
            "completed"
            if not summary["errors"]
            else "partial"
        )

        records_found = (
            summary["seat_snapshots_saved"]
            + summary["price_snapshots_saved"]
            + summary["availability_summaries_saved"]
        )

        self._record_sales_log(
            run_id=run_id,
            operator_code=collector.operator_code,
            status=log_status,
            records_found=records_found,
            errors=summary["errors"],
        )

        return summary

    @staticmethod
    def _collect_with_aliases(
        collector,
        movie_title,
        start_date,
        end_date,
        aliases,
    ):
        """
        Pass registered aliases when supported.

        Older test collectors with the three-argument collect()
        interface continue to work.
        """

        collect_method = collector.collect

        try:
            signature = inspect.signature(collect_method)
            signature.bind(
                movie_title,
                start_date,
                end_date,
                aliases=aliases,
            )
            supports_aliases = True

        except (TypeError, ValueError):
            supports_aliases = False

        if supports_aliases:
            return collect_method(
                movie_title,
                start_date,
                end_date,
                aliases=aliases,
            )

        return collect_method(
            movie_title,
            start_date,
            end_date,
        )

    def run(
        self,
        collector,
        movie_id,
        start_date,
        end_date,
    ):
        """Run discovery, save screenings, then collect sales data."""

        movie = self.movies.get_movie(movie_id)

        if not movie:
            raise ValueError(
                "Movie is not registered in the database."
            )

        aliases = [
            item["alias"]
            for item in movie.get("aliases", [])
        ]

        run_id = self.database.create_tracking_run(
            run_type="manual",
            notes=(
                f"{collector.operator_code}: "
                f"{movie['canonical_title']} "
                f"({start_date} to {end_date})"
            ),
        )

        result = None

        saved_cinemas = 0
        saved_screenings = 0
        saved_screening_records = []

        sales_summary = {
            "seat_snapshots_saved": 0,
            "price_snapshots_saved": 0,
            "price_entries_saved": 0,
            "gross_estimates_saved": 0,
            "errors": [],
        }

        status = "failed"

        try:
            result = self._collect_with_aliases(
                collector=collector,
                movie_title=movie["canonical_title"],
                start_date=start_date,
                end_date=end_date,
                aliases=aliases,
            )

            venue_map = {}

            for venue in result.venues:
                cinema_id = self._get_or_create_cinema(
                    collector.operator_code,
                    venue,
                )

                venue_map[venue.source_venue_id] = cinema_id
                saved_cinemas += 1

            for show in result.screenings:
                cinema_id = venue_map.get(
                    show.source_venue_id
                )

                if cinema_id is None:
                    continue

                screening_id, created = self._save_screening(
                    movie_id=movie_id,
                    operator_code=collector.operator_code,
                    show=show,
                    cinema_id=cinema_id,
                )

                if created:
                    saved_screenings += 1

                saved_screening_records.append({
                    "screening_id": screening_id,
                    "show": show,
                })

            # Screening IDs are now saved. Sales collection can begin.
            sales_summary = self._collect_sales(
                collector=collector,
                screenings=saved_screening_records,
                run_id=run_id,
            )

            discovery_errors = list(result.errors or [])
            all_errors = (
                discovery_errors
                + sales_summary["errors"]
            )

            # No saved venues or screenings + failed discovery
            # must be marked failed, not partial.
            if (
                not saved_cinemas
                and not saved_screening_records
                and (discovery_errors or not result.success)
            ):
                status = "failed"

            # Some records were saved, but one or more stages failed.
            elif all_errors or not result.success:
                status = "partial"

            else:
                status = "completed"

        except Exception:
            status = "failed"
            raise

        finally:
            try:
                self.database.finish_tracking_run(
                    run_id,
                    status=status,
                )

            finally:
                close = getattr(
                    collector,
                    "close",
                    None,
                )

                if callable(close):
                    close()

        combined_errors = (
            list(result.errors or []) if result else []
        ) + sales_summary["errors"]

        return {
            "run_id": run_id,
            "operator": collector.operator_code,
            "status": status,
            "venues_processed": saved_cinemas,
            "screenings_added": saved_screenings,
            "screenings_processed": len(
                saved_screening_records
            ),
            "seat_snapshots_saved": (
                sales_summary["seat_snapshots_saved"]
            ),
            "price_snapshots_saved": (
                sales_summary["price_snapshots_saved"]
            ),
            "price_entries_saved": (
                sales_summary["price_entries_saved"]
            ),
            "gross_estimates_saved": (
                sales_summary["gross_estimates_saved"]
            ),
            "availability_summaries_saved": (
                sales_summary["availability_summaries_saved"]
            ),
            "errors": combined_errors,
        }