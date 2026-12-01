#!/usr/bin/env python3
"""Build the Folio chart JSON for the NVIDIA valuation-band case.

The bars are PE(TTM) levels, one per dated reading, so the current multiple is an ordinary
bar rather than a callout. The two band edges stay dashed reference lines: the lower edge at
the 20th percentile and the upper at the 80th, taken from the current 750-observation window.
Earlier dates are levels, not scored against those edges; the rolling band behind each date
is in the table, and the percentile read is in the case strip.

The exhibit starts at 2023-12 rather than 2021: one linear axis that holds the 2023 peak at
214x and the 2026 value at 16.7x flattens the period the case is about. The 750-observation
window that ends in 2026-11 begins around 2023-11, so the plotted dates sit inside it.
"""

from __future__ import annotations

import csv
import json
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "reports" / "nvda-pe-band.csv"
JSON = ROOT / "examples" / "data" / "nvda-pe-band-folio.json"
SVG = ROOT / "reports" / "nvda-pe-band-folio.svg"
PNG = ROOT / "reports" / "nvda-pe-band-folio.png"

POINTS = [
    "2023-12-29",
    "2024-06-28",
    "2024-12-31",
    "2025-06-30",
    "2025-12-31",
    "2026-03-31",
    "2026-09-30",
    "2026-11-24",
]


def main() -> None:
    rows = [(date.fromisoformat(row["date"]), row) for row in csv.DictReader(TABLE.open())]
    categories: list[str] = []
    pe_values: list[float] = []
    lower_values: list[float] = []
    upper_values: list[float] = []
    exact: list[dict] = []
    for target in POINTS:
        day, row = [item for item in rows if item[0] <= date.fromisoformat(target)][-1]
        categories.append(day.isoformat())
        pe_values.append(round(float(row["pe"]), 1))
        lower_values.append(round(float(row["lower"]), 1))
        upper_values.append(round(float(row["upper"]), 1))
        exact.append(
            {
                "date": day.isoformat(),
                "pe": pe_values[-1],
                "lower": lower_values[-1],
                "upper": upper_values[-1],
                "percentile": round(float(row["percentile"]), 1),
            }
        )
    payload = {
        "schema_version": "3.0",
        "kind": "bar-chart",
        "title": "NVIDIA PE(TTM) against its own band",
        "unit": "x",
        "locale": "en-US",
        "language": "en-US",
        "source": (
            "PE(TTM) levels from 2023-12 to 2026-11; dashed edges are P20 and P80 of the current "
            "750-observation window; reported-basis TTM"
        ),
        "value_format": {"precision": 1, "compact": False, "grouping": False, "unit_position": "suffix"},
        "categories": categories,
        "series": [
            {"id": "pe", "label": "PE(TTM)", "values": pe_values},
        ],
        "focus_series": "pe",
        "height": 520,
        "reference_lines": [
            {"id": "p20", "label": f"Lower band {lower_values[-1]:.1f}x", "value": lower_values[-1]},
            {"id": "p80", "label": f"Upper band {upper_values[-1]:.1f}x", "value": upper_values[-1]},
        ],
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
