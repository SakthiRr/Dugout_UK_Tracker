"""Export read-only DUGOUT API responses as static JSON files.

The files can be published with the dashboard on GitHub Pages. This avoids
requiring an always-on paid server while keeping one shared API contract.
"""
import argparse
import json
from pathlib import Path

from api.service import DugoutAPI


def export_api(output_dir="data/api", database=None):
    api = DugoutAPI(database=database)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    payloads = {
        "health.json": api.health(),
        "operators.json": api.operators(),
        "dashboard.json": api.dashboard(),
        "screenings.json": api.screenings(limit=5000),
    }
    for filename, payload in payloads.items():
        target = destination / filename
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
    return sorted(payloads)


def main():
    parser = argparse.ArgumentParser(description="Export DUGOUT API JSON files")
    parser.add_argument("--output-dir", default="data/api")
    args = parser.parse_args()
    files = export_api(args.output_dir)
    print(f"EXPORTED_FILES: {len(files)}")
    for filename in files:
        print(f"- {Path(args.output_dir) / filename}")


if __name__ == "__main__":
    main()
