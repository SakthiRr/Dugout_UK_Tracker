"""Export read-only API views as static JSON for the dashboard."""
import argparse
import json
from pathlib import Path

from api import DugoutAPI


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/api")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    api = DugoutAPI()
    documents = {
        "health.json": api.health(),
        "operators.json": api.operators(),
        "dashboard.json": api.dashboard(),
        "screenings.json": api.screenings(limit=5000),
    }
    for filename, document in documents.items():
        target = output / filename
        target.write_text(json.dumps(document, ensure_ascii=False, indent=2, default=str) + "\\n", encoding="utf-8")
        print(f"EXPORTED: {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
