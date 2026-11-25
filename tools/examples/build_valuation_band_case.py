#!/usr/bin/env python3
"""Build the illustrative NVIDIA PE(TTM) dataset, chart, and v0.10 case."""

from __future__ import annotations

import csv
import json
import math
import os
import random
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_examples_v09 import one_pager, table  # noqa: E402

DATA = ROOT / "examples" / "data" / "nvda-pe-ttm-illustrative.csv"
SVG = ROOT / "reports" / "nvda-pe-band.svg"
TABLE = ROOT / "reports" / "nvda-pe-band.csv"
SUMMARY = ROOT / "reports" / "nvda-pe-band-summary.json"
CASE = ROOT / "examples" / "lens-v010-valuation-band-nvda.html"

ANCHORS = [
    (date(2021, 6, 30), 94.8),
    (date(2021, 9, 30), 73.9),
    (date(2021, 12, 31), 90.7),
    (date(2022, 3, 31), 70.9),
    (date(2022, 6, 30), 40.6),
    (date(2022, 9, 30), 39.8),
    (date(2022, 12, 30), 62.2),
    (date(2023, 3, 31), 159.6),
    (date(2023, 6, 30), 220.2),
    (date(2023, 9, 29), 105.0),
    (date(2023, 12, 29), 65.3),
    (date(2024, 3, 28), 75.7),
    (date(2024, 6, 28), 72.3),
    (date(2024, 9, 30), 57.0),
    (date(2024, 12, 31), 52.9),
    (date(2025, 3, 31), 36.9),
    (date(2025, 6, 30), 50.9),
    (date(2025, 9, 30), 53.1),
    (date(2025, 12, 31), 46.2),
    (date(2026, 3, 31), 35.6),
    (date(2026, 6, 30), 30.6),
    (date(2026, 9, 30), 28.9),
    (date(2026, 10, 6), 30.76),
    (date(2026, 11, 6), 25.30),
    (date(2026, 11, 16), 19.74),
    (date(2026, 11, 18), 16.21),
    (date(2026, 11, 20), 13.37),
    (date(2026, 11, 23), 17.73),
    (date(2026, 11, 24), 16.67),
]


def business_days(start: date, end: date) -> list[date]:
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def interpolate(day: date) -> float:
    for (left_day, left_value), (right_day, right_value) in zip(ANCHORS, ANCHORS[1:]):
        if left_day <= day <= right_day:
            span = (right_day - left_day).days
            if span == 0:
                return right_value
            weight = (day - left_day).days / span
            return left_value + (right_value - left_value) * weight
    return ANCHORS[-1][1]


def build_data_and_chart() -> dict:
    days = business_days(ANCHORS[0][0], ANCHORS[-1][0])
    rng = random.Random(42)
    rows = []
    for index, day in enumerate(days):
        base = interpolate(day)
        noise = 1 + 0.035 * math.sin(index / 23) + 0.015 * math.sin(index / 7) + rng.uniform(-0.018, 0.018)
        pe = max(15.0, base * noise)
        rows.append((day, pe))
    rows[-1] = (days[-1], ANCHORS[-1][1])
    SVG.parent.mkdir(parents=True, exist_ok=True)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    with DATA.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "pe"])
        for day, pe in rows:
            writer.writerow([day.isoformat(), f"{pe:.2f}"])

    subprocess.run(
        [
            "python3",
            str(ROOT / "scripts" / "pe_band_chart.py"),
            "--input",
            str(DATA),
            "--output",
            str(SVG),
            "--table-output",
            str(TABLE),
            "--summary-json",
            str(SUMMARY),
            "--window",
            "750",
            "--min-obs",
            "250",
            "--method",
            "percentile",
            "--lower",
            "20",
            "--upper",
            "80",
            "--height",
            "460",
            "--title",
            "NVIDIA PE(TTM) Band",
            "--subtitle",
            "NVDA · 1,410 observations · rolling 750-observation window · reported-basis TTM · through 2026-11-24",
            "--source",
            "Source: quarter-end PE anchors from a vendor series, daily path interpolated; not a live feed",
            "--note",
            "Point-in-time rolling band. The path is illustrative between anchors. Descriptive, not a signal or target price.",
        ],
        check=True,
    )
    return json.loads(SUMMARY.read_text())


def build_case(summary: dict) -> None:
    figure_html = '<figure data-folio-diagram-slot="pe-band"><p>PE(TTM) band chart</p></figure>'
    extra_css = """
figure[data-folio-diagram-slot="pe-band"], .folio-figure { margin: 4pt 0 6pt; break-inside: avoid; }
figure[data-folio-diagram-slot="pe-band"] svg, .folio-figure svg { width: 100%; height: auto; display: block; }
figure[data-folio-diagram-slot="pe-band"] figcaption, .folio-figure figcaption { font-size: 8pt; color: var(--color-text-muted); margin-top: 4pt; line-height: 1.45; }
.folio-data-summary { font-size: 7pt !important; margin-bottom: 2pt !important; }
.folio-data-fallback { margin-top: 4pt !important; }
.folio-data-fallback table { font-size: 6.8pt !important; }
.folio-data-fallback th, .folio-data-fallback td { padding: 0.5pt 4pt !important; }
.lead { font-size: 10.5pt; line-height: 1.4; margin-bottom: 6pt; }
.decision-strip { margin-bottom: 6pt; }
section { margin-bottom: 3pt; }
h2 { margin: 8pt 0 3pt 0; }
ul.dash li { font-size: 8.6pt; line-height: 1.35; margin-bottom: 0; }
.callout { margin: 2pt 0; }
table { margin: 2pt 0; }
table.compact th, table.compact td { padding: 0 4pt; }
table.compact td, table.compact th { font-size: 7pt; }
.tl-body { font-size: 8.1pt; line-height: 1.27; }
.footer { margin-top: 2pt; padding-top: 2pt; }
#freshness td, #freshness th { padding-top: 0; padding-bottom: 0; }
"""
    domain_table = table(
        ["Read", "Current", "Why it matters"],
        [
            ["Position", "16.7x vs 32.5x / 49.1x / 64.9x", "Below the lower band, not at an extreme high"],
            ["Percentile", "0.5th of 750 observations", "Almost nothing in the window is lower; the read is window-dependent"],
            ["Slope", "Falling", "The rolling median is 49.1x, down from roughly 87x in late 2023"],
            ["Regime", "AI earnings at peak; real 10y 2.88%", "A raw PE band is not rate-adjusted"],
            ["Decomposition", "Price +213%; EPS +1,125%; PE -74.4%", "EPS-led: TTM EPS rose 12.3x while the multiple fell from 65.2x to 16.7x; not a re-rating"],
        ],
        "compact financial",
    )
    one_pager(
        filename=CASE.name,
        title="NVIDIA at 17x: below the band, on peak earnings",
        eyebrow="$equity-research · v0.10 case",
        subtitle="The multiple is below its lower band and the reverse DCF now requires only 6.2% growth. The band is a cross-check, not a buy signal: the denominator is at a cyclical peak.",
        date="2026.11.24",
        metrics=[
            ("16.7x", "PE(TTM)"),
            ("0.5th", "Percentile"),
            ("32.5x", "Lower band"),
            ("64.9x", "Upper band"),
        ],
        lead="The band answers a narrow question: where does 16.7x sit in NVIDIA's own history? At the 0.5th percentile it is below the lower band of its trailing 750-observation window; almost nothing in the window is cheaper. The useful part is the decomposition: price rose 213% over the window, EPS rose 1,125%, and the multiple fell 74.4%. The move was entirely EPS-led. That is not a re-rating, and it is not proof of value. The band's denominator is peak-cycle earnings: TTM EPS of $9.31 is up 143% year on year, and Q3 operating cash flow covered only 0.74x net income. The band can say the multiple is low; it cannot say the earnings base is normal. The reverse DCF says only 6.2% growth is now required, which is undemanding; the earnings-quality screens are what keep the label at hold/watch.",
        figure_html=figure_html,
        extra_css=extra_css,
        decision_label="Valuation read",
        decision_text="Undemanding as a cross-check. The band alone cannot support add-candidate watch; the earnings base and cash conversion must be normalized first.",
        decision_owner="Confidence: Medium",
        domain_table=domain_table,
        red_flags=[
            "The PE series is interpolated between quarter-end anchors from a vendor series, not reconciled tick by tick. That is Tier 3; confidence is capped at Medium. The decomposition is arithmetic, not a second valuation model.",
            "The denominator is peak-cycle earnings. TTM EPS of $9.31 is up 143% year on year; a low PE on peak AI earnings is a warning, not a bargain.",
            "Cash conversion is weak: Q3 CFO/NI is 0.74 and receivables are up 143% year on year. A band on earnings that do not convert to cash is fragile.",
            "The band is raw PE, not rate-adjusted; a 2.88% real yield compresses the distribution. P20/P80 is a 60% central band, not a 68% band, and realized coverage is not computed.",
        ],
        decision_impact=[
            "Valuation layer: supports undemanding as a cross-check; cannot produce priced for perfection or not solvable alone.",
            "Company layer: 14/18 quality, with earnings quality at watch (three screen breaches) and an unresolved governance event.",
            "Label: hold/watch. The band alone cannot support add-candidate watch or trim-review.",
            "Confidence: Medium. The path is interpolated, the denominator is at a peak, and the 750-observation window is shorter than a full cycle.",
            "Output: the figure is a context exhibit, not a target price or a probability of reversion.",
        ],
        roadmap=[
            ("Upgrade", "Cash confirms", "PE stays below the lower band while EPS revisions are positive and CFO/NI returns above 0.8 for two quarters; then the band can support an add-candidate cross-check."),
            ("Downgrade", "Earnings roll", "EPS revisions turn negative while the PE rises above the mid-band; or the TTM denominator falls and the percentile rises for the wrong reason."),
            ("Review", "Every quarter", "Recompute on the announcement date, not the period end; switch the TTM denominator only when the filing is published."),
        ],
        callout="A band locates the multiple. It does not normalize the earnings.",
        freshness_rows=[
            ["PE(TTM) series", "1,410 daily observations", "2026-11-24", "n/a", "2026-11-24", "Quarter-end anchors + interpolation", "Lagged"],
            ["TTM EPS", "$9.31", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Band method", "P20/P80, 750-obs window", "2026-11-24", "n/a", "2026-11-24", "lens script", "Fresh"],
            ["Share count", "24.1B diluted", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Price / market cap", "$155.20 / ~$3.74T", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
        ],
        sources="Quarter-end PE anchors from a vendor series (2021-2026); NVIDIA Q3 FY27 and FY26 filings for TTM EPS; lens valuation-framework.md and scripts/pe_band_chart.py. The daily path is interpolated between anchors; not live market data.",
        description="NVIDIA at 16.7x is below its 750-observation PE band, but the denominator is peak-cycle earnings; the band is a cross-check, not a buy signal.",
        keywords="NVIDIA,NVDA,PE band,valuation,historical multiple,percentile,reverse DCF",
        version_label="v0.10 case",
    )


def build_folio_and_embed() -> None:
    subprocess.run(["python3", str(ROOT / "tools" / "examples" / "build_folio_band.py")], check=True)
    artifact_dir = ROOT / "examples" / "assets" / "folio"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for stale in artifact_dir.glob("line-chart-pe-band-*.svg"):
        stale.unlink()
    filled = CASE.with_suffix(".filled.html")
    subprocess.run(
        [
            "python3.12",
            str(Path.home() / ".claude/skills/folio/scripts/folio.py"),
            "embed-drawing",
            str(ROOT / "examples" / "data" / "nvda-pe-band-folio.json"),
            "--host-contract",
            "a4-portrait",
            "--host-file",
            str(CASE),
            "--output-host",
            str(filled),
            "--artifact-dir",
            str(artifact_dir),
            "--slot",
            "pe-band",
            "--caption",
            "Reported-basis TTM; 10 quarterly samples from 1,410 daily observations, with a "
            "rolling 750-observation band. The rule at 49.1x marks the current rolling median. "
            "The multiple was above its band in 2023 and is below it in November 2026; the "
            "denominator is peak-cycle earnings, so the band is descriptive, not a buy signal.",
            "--profile",
            "embed",
        ],
        check=True,
    )
    os.replace(filled, CASE)
    subprocess.run(
        [
            "python3.12",
            str(Path.home() / ".claude/skills/folio/scripts/folio.py"),
            "verify-drawing-host",
            str(CASE),
            "--format",
            "json",
        ],
        check=True,
    )


def main() -> None:
    summary = build_data_and_chart()
    build_case(summary)
    build_folio_and_embed()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
