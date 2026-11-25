#!/usr/bin/env python3
"""Build the Folio line-chart JSON for the NVIDIA valuation-band case."""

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
    ("2023-Q4", "2023-12-29"),
    ("2024-Q2", "2024-06-28"),
    ("2024-Q4", "2024-12-31"),
    ("2025-Q1", "2025-03-31"),
    ("2025-Q3", "2025-09-30"),
    ("2025-Q4", "2025-12-31"),
    ("2026-Q1", "2026-03-31"),
    ("2026-Q2", "2026-06-30"),
    ("2026-Q3", "2026-09-30"),
    ("2026-Q4", "2026-11-24"),
]


def main() -> None:
    rows = [(date.fromisoformat(row["date"]), row) for row in csv.DictReader(TABLE.open())]
    categories: list[str] = []
    pe: list[float] = []
    lower: list[float] = []
    upper: list[float] = []
    exact: list[dict] = []
    for label, target in POINTS:
        day, row = [item for item in rows if item[0] <= date.fromisoformat(target)][-1]
        categories.append(label)
        pe.append(round(float(row["pe"]), 2))
        lower.append(round(float(row["lower"]), 2))
        upper.append(round(float(row["upper"]), 2))
        exact.append({"label": label, "date": day.isoformat(), "pe": pe[-1], "lower": lower[-1], "upper": upper[-1]})
    last = rows[-1][1]
    payload = {
        "schema_version": "3.0",
        "kind": "line-chart",
        "title": "NVIDIA PE(TTM) Band",
        "unit": "x",
        "locale": "en-US",
        "language": "en-US",
        "source": "Quarter-end PE anchors with an interpolated daily path; P20/P80 band from a trailing window of up to 750 observations; quarterly samples",
        "value_format": {"precision": 1, "compact": False, "grouping": False, "unit_position": "suffix"},
        "categories": categories,
        "series": [
            {"id": "pe", "label": "PE(TTM)", "values": pe},
            {"id": "lower", "label": "P20 lower", "values": lower},
            {"id": "upper", "label": "P80 upper", "values": upper},
        ],
        "focus_series": "pe",
        "missing_policy": "error",
        "height": 460,
        "reference_lines": [
            {"id": "median", "label": "median 49.1x", "value": 49.14}
        ],
        "annotations": [
            {"id": "current", "text": f"{float(last['pe']):.1f}x · P{float(last['percentile']):.1f}", "series": "pe", "category": "2026-Q4"}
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
