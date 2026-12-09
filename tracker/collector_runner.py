"price_including_tax": ticket_price,
                                "is_default": ticket.get("is_default"),
                                "restricted_to_members": ticket.get(
                                    "restricted_to_members"
                                ),
                                "third_party_member_scheme_id": ticket.get(
                                    "third_party_member_scheme_id"
                                ),
                                "voucher_type_codes": ticket.get(
                                    "voucher_type_codes"
                                ),
                                "restrictions": ticket.get(
                                    "restrictions"
                                ),
                                "rejected_by": rejected_by,
                            })

                        print(
                            "ADULT_PRICE_DIAGNOSTIC:",
                            source_id,
                            json.dumps(
                                diagnostic_rows,
                                ensure_ascii=False,
                                default=str,
                            )[:12000],
                        )

                    saved = self._save_gross_estimate(
                        screening_id=screening_id,
                        run_id=run_id,
                        sold_seats=seat_result.get(
                            "sold_seats",
                            0,
                        ),
                        adult_price=adult_price,
                    )

                    if saved:
                        summary["gross_estimates_saved"] += 1
                    else:
                        summary["errors"].append(
                            f"{source_id}: Standard Adult price "
                            "unavailable; gross estimate skipped."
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
            "errors": combined_errors,
        }