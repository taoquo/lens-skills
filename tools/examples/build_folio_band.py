#!/usr/bin/env python3
"""Build the Folio chart JSON for the NVIDIA valuation-band case.

The figure is a trend exhibit: the point-in-time PE(TTM) line against the lower and upper
edges of the rolling band each date carried, so every point is scored against the band it
actually faced. The latest point is the current multiple and carries no value label; the
current PE, its percentile, the slope, and the middle of the band are carried in the case
strip, the band-read table, and the caption instead.

The exhibit starts at 2023-12 rather than 2021: one linear axis that holds the 2023 peak at
214x and the 2026 value at 16.7x flattens the period the case is about. The 750-observation
window that ends in 2026-11 begins around 2023-11, so the plotted dates sit inside it. A Folio
line chart takes at most 12 categories, so twelve dates are spaced evenly on the calendar and
the x-axis is a time scale rather than an index.
"""

from __future__ import annotations

import csv
import json
import subprocess
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "reports" / "nvda-pe-band.csv"
JSON = ROOT / "examples" / "data" / "nvda-pe-band-folio.json"
SVG = ROOT / "reports" / "nvda-pe-band-folio.svg"
PNG = ROOT / "reports" / "nvda-pe-band-folio.png"

START = date(2023, 12, 29)
END = date(2026, 11, 24)
COUNT = 12


def main() -> None:
    rows = [(date.fromisoformat(row["date"]), row) for row in csv.DictReader(TABLE.open())]
    step = (END - START).days / (COUNT - 1)
    categories: list[str] = []
    pe_values: list[float] = []
    lower_values: list[float] = []
    upper_values: list[float] = []
    exact: list[dict] = []
    for index in range(COUNT):
        target = START + timedelta(days=round(index * step))
        day, row = [item for item in rows if item[0] <= target][-1]
        categories.append(day.isoformat())
        pe_values.append(round(float(row["pe"]), 1))
        lower_values.append(round(float(row["lower"]), 1))
        upper_values.append(round(float(row["upper"]), 1))
        exact.append(
            {
                "date": day.isoformat(),
                "pe": pe_values[-1],
                "lower": lower_values[-1],
                "middle": round(float(row["middle"]), 1),
                "upper": upper_values[-1],
                "percentile": round(float(row["percentile"]), 1),
            }
        )
    payload = {
        "schema_version": "3.0",
        "kind": "line-chart",
        "title": "NVIDIA PE(TTM) Band",
        "unit": "x",
        "locale": "en-US",
        "language": "en-US",
        "source": (
            "PE(TTM) and the rolling 750-observation P20/P80 at each date; reported-basis TTM; "
            "the band at each date uses only observations up to that date"
        ),
        "value_format": {"precision": 1, "compact": False, "grouping": False, "unit_position": "suffix"},
        "categories": categories,
        "series": [
            {"id": "pe", "label": "PE(TTM)", "values": pe_values},
            {"id": "lower", "label": "Lower band P20", "values": lower_values},
            {"id": "upper", "label": "Upper band P80", "values": upper_values},
        ],
        "focus_series": "pe",
        "x_scale": "time",
        "height": 440,
    }
    JSON.parent.mkdir(parents=True, exist_ok=True)
    SVG.parent.mkdir(parents=True, exist_ok=True)
    JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    subprocess.run(
        ["python3.12", str(Path.home() / ".claude/skills/folio/scripts/folio.py"), "validate-drawing", str(JSON)],
        check=True,
    )
    subprocess.run(
        [
            "python3.12",
            str(Path.home() / ".claude/skills/folio/scripts/folio.py"),
            "render-drawing",
            str(JSON),
            "--profile",
            "artifact",
            "--format",
            "svg",
            "--output",
            str(SVG),
        ],
        check=True,
    )
    subprocess.run(["rsvg-convert", "-w", "1200", str(SVG), "-o", str(PNG)], check=True)
    print(json.dumps(exact, indent=2))
    print(f"wrote {JSON} and {SVG}")


if __name__ == "__main__":
    main()
