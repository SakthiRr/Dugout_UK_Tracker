
import argparse
import csv
import html
import os
import sqlite3
from pathlib import Paths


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
                   SUM(estimated_gross_pence) AS gross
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

        gross_value = (gross["gross"] or 0) / 100
        occupancy_value = observations["occupancy"]

        metrics = [
            ("Tickets sold", counts.get("sold", 0)),
            ("Estimated gross (GBP)", f"{gross_value:.2f}"),
            ("House seats", counts.get("house", 0)),
            ("Available seats", counts.get("available", 0)),
            ("Blocked seats", counts.get("blocked", 0)),
            ("Held seats", counts.get("held", 0)),
            ("Unknown seats", counts.get("unknown", 0)),
            ("Screenings captured", observations["screenings"]),
            ("Seat maps captured", seat_maps),
            ("Price captures", prices),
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
            if metric == "Estimated gross (GBP)":
                return f"£{float(value):,.2f}"

            if metric == "Average occupancy (%)":
                if value == "N/A":
                    return value
                return f"{float(value):.2f}%"

            if metric in ("Tickets sold", "House seats",
                          "Available seats", "Blocked seats",
                          "Held seats", "Unknown seats",
                          "Screenings captured", "Seat maps captured",
                          "Price captures", "Gross estimates saved"):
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
multiplied by the qualifying Adult ticket price for the screening
format. It is not confirmed ticket revenue.
Seat totals use the latest captured seat map per screening
in this run.
Occupancy is calculated from sold and available seats.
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
