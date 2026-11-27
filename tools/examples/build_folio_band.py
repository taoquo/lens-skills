#!/usr/bin/env python3
"""Build the Folio line-chart JSON for the NVIDIA valuation-band case.

The chart plots the percentile, not the multiple: a linear PE axis has to cover the
2023 peak at 214x and the 2026 value at 16.7x in one frame, which compresses the period
the case is about into the bottom fifth of the plot. The percentile channel keeps the
whole history readable and is what test T1 actually reads.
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
    "2022-06-30",
    "2022-12-30",
    "2023-06-30",
    "2023-12-29",
    "2024-06-28",
    "2024-12-31",
    "2025-12-31",
    "2026-11-24",
]


def main() -> None:
    rows = [(date.fromisoformat(row["date"]), row) for row in csv.DictReader(TABLE.open())]
    categories: list[str] = []
    percentile_values: list[float] = []
    exact: list[dict] = []
    for target in POINTS:
        day, row = [item for item in rows if item[0] <= date.fromisoformat(target)][-1]
        categories.append(day.isoformat())
        percentile_values.append(round(float(row["percentile"]), 1))
        exact.append(
            {
                "date": day.isoformat(),
                "pe": round(float(row["pe"]), 2),
                "lower": round(float(row["lower"]), 2),
                "upper": round(float(row["upper"]), 2),
                "percentile": percentile_values[-1],
            }
        )
    payload = {
        "schema_version": "3.0",
        "kind": "line-chart",
        "title": "NVIDIA PE(TTM): percentile of its rolling window",
        "unit": "%",
        "locale": "en-US",
        "language": "en-US",
        "source": (
            "Percentile of PE(TTM) within its own trailing window of up to 750 observations; "
            "samples from 2022-06 to 2026-11; reported-basis TTM"
        ),
        "value_format": {"precision": 1, "compact": False, "grouping": False, "unit_position": "suffix"},
        "categories": categories,
        "x_scale": "time",
        "series": [
            {"id": "pct", "label": "Percentile", "values": percentile_values},
        ],
        "focus_series": "pct",
        "missing_policy": "error",
        "height": 460,
        "reference_lines": [
            {"id": "p20", "label": "P20", "value": 20},
            {"id": "p80", "label": "P80", "value": 80},
        ],
        "annotations": [
            {"id": "peak", "text": "214x · P99.8", "series": "pct", "category": "2023-06-30"},
            {"id": "current", "text": "16.7x · P0.5", "series": "pct", "category": "2026-11-24"},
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
