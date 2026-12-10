
import argparse
import csv
import html
import os
import sqlite3
from pathlib import Path


def build_report(database_path, output_dir, run_id=None):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    db = sqlite3.connect(database_path)
    db.row_factory = sqlite3.Row

    try:
        if run_id is None:
            row = db.execute(
                "SELECT MAX(id) FROM tracking_runs"
            ).fetchone()
            run_id = row[0]

        if run_id is None:
            raise RuntimeError("No tracking runs found")

        run = db.execute(
            "SELECT * FROM tracking_runs WHERE id = ?",
            (run_id,)
        ).fetchone()

        if not run:
            raise RuntimeError("Tracking run not found")

        seats = db.execute("""
            SELECT sr.seat_status, COUNT(*) AS total
            FROM seat_records sr
            JOIN seat_snapshots ss
              ON ss.id = sr.snapshot_id
            WHERE ss.run_id = ?
              AND ss.id = (
                SELECT MAX(s2.id)
                FROM seat_snapshots s2
                WHERE s2.run_id = ss.run_id
                  AND s2.screening_id = ss.screening_id
              )
            GROUP BY sr.seat_status
        """, (run_id,)).fetchall()

        counts = {
            row["seat_status"]: row["total"]
            for row in seats
        }

        observations = db.execute("""
            SELECT COUNT(*) AS screenings,
                   AVG(occupancy) AS occupancy
            FROM screening_observations
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        gross = db.execute("""
            SELECT COUNT(*) AS estimates,
                   SUM(estimated_sold) AS sold,
                   SUM(estimated_gross_pence) AS gross,
                   CASE
                     WHEN SUM(estimated_sold) > 0
                     THEN CAST(SUM(estimated_gross_pence) AS REAL)
                          / SUM(estimated_sold)
                     ELSE NULL
                   END AS weighted_atp_pence,
                   AVG(atp_pence) AS average_screening_atp_pence,
                   SUM(atp_category_count) AS categories_used
            FROM gross_estimates
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        seat_maps = db.execute("""
            SELECT COUNT(*)
            FROM seat_snapshots
            WHERE run_id = ?
        """, (run_id,)).fetchone()[0]

        prices = db.execute("""
            SELECT COUNT(*)
            FROM price_snapshots
            WHERE run_id = ?
        """, (run_id,)).fetchone()[0]

        availability = db.execute("""
            SELECT COUNT(*) AS captures,
                   AVG(occupancy_estimate) AS average_occupancy
            FROM availability_summary_snapshots
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        gross_value = (gross["gross"] or 0) / 100
        occupancy_value = observations["occupancy"]

        metrics = [
            ("Tickets sold", counts.get("sold", 0)),
            ("Estimated gross (GBP)", f"{gross_value:.2f}"),
            (
                "Weighted estimated ATP (GBP)",
                (
                    f"{gross['weighted_atp_pence'] / 100:.2f}"
                    if gross["weighted_atp_pence"] is not None
                    else "N/A"
                ),
            ),
            (
                "Average screening ATP (GBP)",
                (
                    f"{gross['average_screening_atp_pence'] / 100:.2f}"
                    if gross["average_screening_atp_pence"] is not None
                    else "N/A"
                ),
            ),
            ("Eligible category entries used", gross["categories_used"] or 0),
            ("House seats", counts.get("house", 0)),
            ("Available seats", counts.get("available", 0)),
            ("Blocked seats", counts.get("blocked", 0)),
            ("Held seats", counts.get("held", 0)),
            ("Unknown seats", counts.get("unknown", 0)),
            ("Screenings captured", observations["screenings"]),
            ("Seat maps captured", seat_maps),
            ("Price captures", prices),
            ("Availability summary captures (fallback)", availability["captures"]),
            (
                "Average availability-derived occupancy (%)",
                (
                    f"{availability['average_occupancy']:.2f}"
                    if availability["average_occupancy"] is not None
                    else "N/A"
                ),
            ),
            ("Gross estimates saved", gross["estimates"]),
            (
                "Average occupancy (%)",
                (
                    f"{occupancy_value:.2f}"
                    if occupancy_value is not None
                    else "N/A"
                ),
            ),
        ]

        def display_value(metric, value):
            if metric in (
                "Estimated gross (GBP)",
                "Weighted estimated ATP (GBP)",
                "Average screening ATP (GBP)",
            ):
                if value == "N/A":
                    return value
                return f"£{float(value):,.2f}"

            if metric in (
                "Average occupancy (%)",
                "Average availability-derived occupancy (%)",
            ):
                if value == "N/A":
                    return value
                return f"{float(value):.2f}%"

            if metric in ("Tickets sold", "House seats",
                          "Available seats", "Blocked seats",
                          "Held seats", "Unknown seats",
                          "Screenings captured", "Seat maps captured",
                          "Price captures",
                          "Availability summary captures (fallback)",
                          "Gross estimates saved",
                          "Eligible category entries used"):
                return f"{int(value):,}"

            return str(value)

        # CSV retains machine-friendly numeric values.
        csv_path = output_dir / f"run_{run_id}_summary.csv"

        with csv_path.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file)
            writer.writerow(["Metric", "Value"])
            writer.writerows(metrics)

        # Screening-level ATP and gross detail for this run.
        detail_rows = db.execute("""
            SELECT ge.screening_id,
                   sc.screening_date,
                   sc.start_time,
                   sc.format,
                   sc.language,
                   ge.estimated_sold,
                   ge.atp_pence,
                   ge.atp_category_count,
                   ge.estimated_gross_pence,
                   ge.atp_categories_json
            FROM gross_estimates ge
            JOIN screenings sc ON sc.id = ge.screening_id
            WHERE ge.run_id = ?
            ORDER BY sc.screening_date, sc.start_time, ge.screening_id
        """, (run_id,)).fetchall()

        detail_path = output_dir / f"run_{run_id}_screening_atp.csv"
        with detail_path.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file)
            writer.writerow([
                "Screening ID", "Date", "Start Time", "Format",
                "Language", "Sold Seats", "ATP GBP",
                "Eligible Categories", "Estimated Gross GBP",
                "Eligible Category Price Details JSON",
            ])
            for row in detail_rows:
                writer.writerow([
                    row["screening_id"],
                    row["screening_date"],
                    row["start_time"],
                    row["format"],
                    row["language"],
                    row["estimated_sold"],
                    (
                        f"{row['atp_pence'] / 100:.2f}"
                        if row["atp_pence"] is not None else ""
                    ),
                    row["atp_category_count"],
                    f"{row['estimated_gross_pence'] / 100:.2f}",
                    row["atp_categories_json"] or "",
                ])

        print(f"SCREENING_ATP_CSV={detail_path}")

        # HTML uses reader-friendly currency and percentage formatting.
        cards = "".join(
            f"<article><span>{html.escape(str(key))}</span>"
            f"<strong>{html.escape(display_value(key, value))}</strong>"
            f"</article>"
            for key, value in metrics[:6]
        )

        rows = "".join(
            f"<tr><th>{html.escape(str(key))}</th>"
            f"<td>{html.escape(display_value(key, value))}</td></tr>"
            for key, value in metrics
        )

        html_path = output_dir / f"run_{run_id}_summary.html"

        html_path.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dugout UK Tracker - Run {run_id}</title>
<style>
*{{box-sizing:border-box}}
body{{font-family:Arial,sans-serif;background:#111827;
color:#f9fafb;margin:0;padding:18px}}
main{{max-width:760px;margin:auto}}
h1{{font-size:25px}}
.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}}
article,section{{background:#1f2937;border:1px solid #374151;
border-radius:12px;padding:15px;margin-bottom:12px}}
article span{{display:block;color:#cbd5e1;font-size:13px}}
article strong{{display:block;font-size:25px;margin-top:8px;
overflow-wrap:anywhere}}
table{{width:100%;border-collapse:collapse}}
td,th{{padding:11px 6px;border-bottom:1px solid #374151;
text-align:left;font-size:14px}}
td{{text-align:right;font-variant-numeric:tabular-nums}}
.note{{color:#cbd5e1;font-size:13px;line-height:1.6}}
@media(max-width:420px){{
body{{padding:10px}}
h1{{font-size:21px}}
article{{padding:11px}}
article strong{{font-size:20px}}
td,th{{font-size:12px;padding:10px 4px}}
}}
</style>
</head>
<body>
<main>
<h1>DUGOUT UK TRACKER</h1>
<p>Run #{run_id} - {html.escape(run["status"].upper())}</p>
<div class="grid">{cards}</div>
<section>
<h2>Complete report</h2>
<table>{rows}</table>
</section>
<p class="note">
Estimated gross is an indicative estimate based on sold seats
multiplied by the equal-weight average of eligible standard ticket
face prices captured for that screening. Booking fees are excluded;
face prices include tax. Repeated ticket-type/price rows across
seating areas are counted once. This is not confirmed ticket revenue.
Seat totals use the latest captured seat map per screening
in this run.
Seat-map occupancy is calculated from sold and available seats.
When a seat map fails, the separate availability-summary fallback
estimates occupancy from unavailable versus total seats. Unavailable
seats are not confirmed sales and are excluded from sold-ticket and
gross totals.
</p>
</main>
</body>
</html>""", encoding="utf-8")

        summary = os.environ.get("GITHUB_STEP_SUMMARY")

        if summary:
            with open(summary, "a", encoding="utf-8") as file:
                file.write(
                    f"# Dugout UK Tracker - Run {run_id}\n\n"
                )
                file.write("| Metric | Value |\n|---|---:|\n")

                for key, value in metrics:
                    file.write(
                        f"| {key} | {display_value(key, value)} |\n"
                    )

        print(f"HTML_REPORT={html_path}")
        print(f"CSV_REPORT={csv_path}")

    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--database",
        default="data/tracker.db"
    )
    parser.add_argument(
        "--output-dir",
        default="data/reports"
    )
    parser.add_argument(
        "--run-id",
        type=int
    )

    args = parser.parse_args()

    build_report(
        args.database,
        args.output_dir,
        args.run_id
    )


if __name__ == "__main__":
    main()
