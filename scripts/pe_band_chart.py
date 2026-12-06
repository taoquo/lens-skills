#!/usr/bin/env python3
"""Render a point-in-time PE(TTM) valuation band as an SVG.

The script takes a CSV of daily PE observations (or market cap and TTM net
profit), computes a rolling lower/middle/upper band at every date using only
the observations available up to that date, and writes a self-contained SVG.
It is a reference implementation for the lens `Historical Valuation
Band` method; it is deliberately dependency-free.

Examples:
    python3 scripts/pe_band_chart.py --input pe.csv --output pe-band.svg
    python3 scripts/pe_band_chart.py --input pe.csv --method percentile \
        --lower 20 --upper 80 --window 750 --min-obs 250
    python3 scripts/pe_band_chart.py --input pe.csv --method mean --k 1
    python3 scripts/pe_band_chart.py --input pe.csv --real-yield-input real10y.csv \
        --spread-table-output spread.csv --summary-json summary.json
    python3 scripts/pe_band_chart.py --input pit.csv --output pe-band.svg \
        --diagnostics diagnostics.json --normalized-input normalized.csv

Input columns:
    date,pe
    date,market_cap,ttm_net_profit
    date,price,ttm_eps,published_at   (PE = price / ttm_eps, published_at <= date)
    date,price,ttm_ni,shares,known_at   (the output of `lens_data.py pit`)

Optional real-yield columns (for the rate-adjusted test):
    date,real_yield

Dates are ISO `YYYY-MM-DD` (or `YYYY/MM/DD`). PE values must be positive;
non-positive observations are skipped and reported on stderr. Real-yield
values are percentages and may be negative.

A row whose earnings were published after its price date is a look-ahead error:
in the price-and-earnings formats it is skipped and counted, never plotted.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import statistics
import sys
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable


PARCHMENT = "#F6F0EA"
INK = "#2E2622"
MUTED = "#7A6E66"
GRID = "#DED3C8"
PE_COLOR = "#2F5D8A"
BAND_COLOR = "#B83D2E"
TTM_FORMULA = "PE(TTM) = total market cap / TTM net profit attributable to parent"
MAX_RATE_GAP_DAYS = 7


@dataclass(frozen=True)
class Point:
    day: date
    pe: float
    price: float | None = None
    eps: float | None = None
    published: date | None = None


@dataclass(frozen=True)
class YieldPoint:
    day: date
    value: float


@dataclass
class BandPoint:
    day: date
    pe: float
    lower: float | None
    middle: float | None
    upper: float | None
    percentile: float | None


def parse_day(raw: str) -> date:
    value = raw.strip().replace("/", "-")
    if len(value) == 8 and value.isdigit():
        value = f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return date.fromisoformat(value)


def read_rows(
    path: Path,
    date_col: str = "date",
    pe_col: str = "pe",
    cap_col: str = "market_cap",
    profit_col: str = "ttm_net_profit",
    price_col: str = "price",
    eps_col: str = "ttm_eps",
    published_col: str = "published_at",
    ni_col: str = "ttm_ni",
    shares_col: str = "shares",
) -> tuple[list[Point], dict]:
    """Read a PE series in one of three formats. Returns the points and what was read.

    A ready-made `pe` column wins, then `market_cap` with `ttm_net_profit`, then
    `price` with earnings and a knowledge date. The knowledge date is `published_at`
    or `known_at`; a row whose earnings were published after its price date is dropped.
    When the file also carries `price`, earnings and a knowledge date, as the output of
    `lens_data.py pit` does, the knowledge date is checked in every mode and the price
    and earnings feed the decomposition.
    """
    points: list[Point] = []
    skipped = 0
    lookahead = 0
    not_ok = 0
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise SystemExit("input CSV has no header row")
        fields = set(reader.fieldnames)
        has_status = "status" in fields
        use_pe = pe_col in fields
        use_ratio = cap_col in fields and profit_col in fields
        knowledge_col = published_col if published_col in fields else "known_at" if "known_at" in fields else None
        use_price = price_col in fields and knowledge_col is not None and (
            eps_col in fields or (ni_col in fields and shares_col in fields)
        )
        if not (use_pe or use_ratio or use_price):
            raise SystemExit(
                f"input CSV needs {pe_col!r}, or both {cap_col!r} and {profit_col!r}, or {price_col!r} "
                f"with {eps_col!r} (or {ni_col!r} and {shares_col!r}) and {published_col!r}; "
                f"found {sorted(fields)}"
            )
        mode = "pe" if use_pe else "ratio" if use_ratio else "price"
        for row in reader:
            if has_status and (row.get("status") or "").strip() not in ("", "ok"):
                not_ok += 1
                continue
            price = eps = published = None
            try:
                day = parse_day(row[date_col])
                if use_pe:
                    pe = float(row[pe_col])
                elif use_ratio:
                    cap = float(row[cap_col])
                    profit = float(row[profit_col])
                    pe = cap / profit if profit else float("nan")
                else:
                    price = float(row[price_col])
                    eps = float(row[eps_col]) if eps_col in fields else float(row[ni_col]) / float(row[shares_col])
                    published = parse_day(row[knowledge_col])
                    pe = price / eps if eps else float("nan")
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                skipped += 1
                continue
            if use_price and published is None:
                # The PE column stands on its own; the knowledge date, when the row carries one, is still checked.
                try:
                    price = float(row[price_col])
                    eps = float(row[eps_col]) if eps_col in fields else float(row[ni_col]) / float(row[shares_col])
                    published = parse_day(row[knowledge_col])
                except (KeyError, TypeError, ValueError, ZeroDivisionError):
                    price = eps = published = None
            if published is not None and published > day:
                lookahead += 1
                continue
            if not math.isfinite(pe) or pe <= 0:
                skipped += 1
                continue
            points.append(Point(day, pe, price, eps, published))
    if not points:
        raise SystemExit("no positive PE observations found")
    points.sort(key=lambda p: p.day)
    if skipped:
        print(f"skipped {skipped} row(s) with missing, non-numeric, or non-positive values", file=sys.stderr)
    if lookahead:
        print(
            f"skipped {lookahead} row(s) whose earnings were published after the price date (look-ahead)",
            file=sys.stderr,
        )
    if not_ok:
        print(f"skipped {not_ok} row(s) whose status is not ok", file=sys.stderr)
    return points, {"mode": mode, "skipped": skipped, "lookahead": lookahead, "not_ok": not_ok}


def longest_constant_run(band: list[BandPoint], key: str) -> dict | None:
    """The longest stretch on which one band value does not move at all."""
    best: dict | None = None
    run_start: int | None = None
    previous: float | None = None
    for index in range(len(band) + 1):
        value = getattr(band[index], key) if index < len(band) else None
        if value is not None and previous is not None and round(value, 6) == round(previous, 6):
            continue
        if previous is not None and run_start is not None:
            length = index - run_start
            if best is None or length > best["observations"]:
                best = {
                    "observations": length,
                    "start": band[run_start].day.isoformat(),
                    "end": band[index - 1].day.isoformat(),
                    "value": round(previous, 4),
                }
        if value is not None:
            run_start = index
        previous = value
    return best


def decompose(first: Point, last: Point) -> dict | None:
    """Split a price move into its earnings and multiple parts: log P = log EPS + log PE."""
    if first.price is None or first.eps is None or last.price is None or last.eps is None:
        return None
    if min(first.price, first.eps, last.price, last.eps) <= 0:
        return None
    log_price = math.log(last.price / first.price)
    log_eps = math.log(last.eps / first.eps)
    log_pe = math.log(last.pe / first.pe)
    if abs(log_eps) > abs(log_pe) * 1.05:
        dominant = "earnings"
    elif abs(log_pe) > abs(log_eps) * 1.05:
        dominant = "multiple"
    else:
        dominant = "mixed"
    return {
        "start": first.day.isoformat(),
        "end": last.day.isoformat(),
        "price_change_pct": round(100.0 * (last.price / first.price - 1), 2),
        "eps_change_pct": round(100.0 * (last.eps / first.eps - 1), 2),
        "pe_change_pct": round(100.0 * (last.pe / first.pe - 1), 2),
        "log_price_change": round(log_price, 6),
        "log_eps_change": round(log_eps, 6),
        "log_pe_change": round(log_pe, 6),
        "residual": round(log_price - log_eps - log_pe, 9),
        "dominant": dominant,
    }


def diagnostics(
    band: list[BandPoint],
    points: list[Point],
    args: argparse.Namespace,
    info: dict,
    normalized: list[BandPoint] | None = None,
) -> dict:
    """How much information the latest window carries, and what it is made of."""
    start = max(0, len(points) - args.window)
    sample = [point.pe for point in points[start:]]
    runs = {key: longest_constant_run(band, key) for key in ("lower", "middle", "upper")}
    longest = max((run for run in runs.values() if run), key=lambda run: run["observations"], default=None)
    threshold = max(20, args.window // 10)
    widths = [point.upper - point.lower for point in band if point.upper is not None and point.lower is not None]
    last = band[-1]
    width = None if last.upper is None or last.lower is None else last.upper - last.lower
    result = {
        "date": last.day.isoformat(),
        "input_mode": info["mode"],
        "window": args.window,
        "window_observations": len(sample),
        "effective_sample": len({round(value, 6) for value in sample}),
        "pinned_threshold": threshold,
        "pinned_segment": bool(longest and longest["observations"] >= threshold),
        "longest_constant_run": longest,
        "constant_runs": runs,
        "band_width": None if width is None else round(width, 4),
        "band_width_percentile": (
            None if width is None else round(100.0 * sum(1 for value in widths if value <= width) / len(widths), 2)
        ),
        "eps_pe_decomposition": decompose(points[start], points[-1]),
        "skipped_rows": info["skipped"],
        "lookahead_rows": info["lookahead"],
        "not_ok_rows": info["not_ok"],
        "normalized": None,
    }
    if normalized:
        result["normalized"] = {
            "effective_sample": len({round(point.pe, 6) for point in normalized[start:]}),
            "pinned_segment": bool(
                (run := longest_constant_run(normalized, "upper")) and run["observations"] >= threshold
            ),
        }
    return result


def read_yields(path: Path, date_col: str, yield_col: str) -> list[YieldPoint]:
    rows: dict[date, float] = {}
    skipped = 0
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        if date_col not in fields or yield_col not in fields:
            raise SystemExit(
                f"yield CSV needs {date_col!r} and {yield_col!r}; found {sorted(fields)}"
            )
        for row in reader:
            try:
                day = parse_day(row[date_col])
                value = float(row[yield_col])
            except (KeyError, TypeError, ValueError):
                skipped += 1
                continue
            if not math.isfinite(value):
                skipped += 1
                continue
            rows[day] = value
    if not rows:
        raise SystemExit("no usable real-yield observations found")
    if skipped:
        print(f"skipped {skipped} yield row(s) with missing or non-numeric values", file=sys.stderr)
    return [YieldPoint(day, rows[day]) for day in sorted(rows)]


def build_spread_rows(
    points: list[Point], yields: list[YieldPoint]
) -> tuple[list[tuple[date, float, float, float]], int]:
    """Join the earnings yield to the latest real yield within MAX_RATE_GAP_DAYS."""
    days = [item.day for item in yields]
    rows: list[tuple[date, float, float, float]] = []
    missing = 0
    for point in points:
        index = bisect_right(days, point.day) - 1
        if index < 0 or (point.day - days[index]).days > MAX_RATE_GAP_DAYS:
            missing += 1
            continue
        real_yield = yields[index].value
        earnings_yield = 100.0 / point.pe
        rows.append((point.day, earnings_yield, real_yield, earnings_yield - real_yield))
    return rows, missing


def spread_summary(
    rows: list[tuple[date, float, float, float]],
    missing: int,
    args: argparse.Namespace,
) -> dict | None:
    if not rows:
        return None
    values = [row[3] for row in rows]
    sample = values[max(0, len(values) - args.window) :]
    result: dict = {
        "date": rows[-1][0].isoformat(),
        "earnings_yield": round(rows[-1][1], 4),
        "real_yield": round(rows[-1][2], 4),
        "spread": round(values[-1], 4),
        "lower": None,
        "middle": None,
        "upper": None,
        "percentile": None,
        "window": args.window,
        "min_obs": args.min_obs,
        "observations": len(rows),
        "missing_rate_dates": missing,
        "status": "Partial",
    }
    if len(sample) >= args.min_obs:
        ordered = sorted(sample)
        result["lower"] = round(percentile(ordered, args.lower), 4)
        result["middle"] = round(percentile(ordered, 50), 4)
        result["upper"] = round(percentile(ordered, args.upper), 4)
        result["percentile"] = round(
            100.0 * sum(1 for value in sample if value <= values[-1]) / len(sample), 2
        )
        result["status"] = "Full"
    return result


def write_spread_table(path: Path, rows: list[tuple[date, float, float, float]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "earnings_yield", "real_yield", "spread"])
        for day, earnings_yield, real_yield, spread in rows:
            writer.writerow(
                [day.isoformat(), f"{earnings_yield:.4f}", f"{real_yield:.4f}", f"{spread:.4f}"]
            )


def percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        raise ValueError("percentile of empty list")
    if len(sorted_values) == 1:
        return sorted_values[0]
    position = (len(sorted_values) - 1) * pct / 100.0
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return sorted_values[low]
    return sorted_values[low] * (high - position) + sorted_values[high] * (position - low)


def build_band(points: list[Point], window: int, min_obs: int, method: str, lower_pct: float, upper_pct: float, k: float) -> list[BandPoint]:
    values = [p.pe for p in points]
    band: list[BandPoint] = []
    for index, point in enumerate(points):
        start = max(0, index - window + 1)
        sample = values[start : index + 1]
        if len(sample) < min_obs:
            band.append(BandPoint(point.day, point.pe, None, None, None, None))
            continue
        ordered = sorted(sample)
        current_pct = 100.0 * sum(1 for value in sample if value <= point.pe) / len(sample)
        if method == "percentile":
            middle = percentile(ordered, 50)
            lower = percentile(ordered, lower_pct)
            upper = percentile(ordered, upper_pct)
        else:
            middle = statistics.fmean(sample)
            spread = statistics.stdev(sample) if len(sample) > 1 else 0.0
            lower = max(0.0, middle - k * spread)
            upper = middle + k * spread
        band.append(BandPoint(point.day, point.pe, lower, middle, upper, current_pct))
    return band


def slope_label(values: list[float], lookback: int) -> str:
    if len(values) < lookback * 2:
        return "n/a"
    recent = percentile(sorted(values[-lookback:]), 50)
    prior = percentile(sorted(values[-2 * lookback : -lookback]), 50)
    if prior <= 0:
        return "n/a"
    change = (recent - prior) / prior
    if change > 0.02:
        return "rising"
    if change < -0.02:
        return "falling"
    return "flat"


def nice_max(value: float) -> float:
    if value <= 0:
        return 10.0
    magnitude = 10 ** math.floor(math.log10(value))
    for step in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        candidate = step * magnitude
        if value <= candidate * 1.02:
            return candidate
    return 10 * magnitude


def fmt_tick(value: float, ymax: float) -> str:
    return f"{value:.1f}" if ymax < 10 else f"{value:.0f}"


def text(x: float, y: float, value: str, size: int, fill: str, *, anchor: str = "start", family: str = "Charter, Georgia, serif", weight: str = "400", extra: str = "") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>'
        f"{html.escape(value)}</text>"
    )


def path_for(points: list[BandPoint], key: str, x_of, y_of, n: int) -> str:
    parts: list[str] = []
    for index, point in enumerate(points):
        value = getattr(point, key)
        if value is None:
            continue
        command = "M" if not parts else "L"
        parts.append(f"{command}{x_of(index):.1f},{y_of(value):.1f}")
    return " ".join(parts)


def render_svg(band: list[BandPoint], args: argparse.Namespace, normalized: list[BandPoint] | None = None) -> str:
    width, height = args.width, args.height
    left, right, top, bottom = 64, 112, 82, 78
    plot_w = width - left - right
    plot_h = height - top - bottom
    n = len(band)
    values = [p.pe for p in band]
    valid_upper = [p.upper for p in band if p.upper is not None]
    raw_max = max(max(values + [p.pe for p in normalized] if normalized else values), max(valid_upper) if valid_upper else 0)
    ymax = nice_max(raw_max * 1.08)
    last = band[-1]
    last_band = next((p for p in reversed(band) if p.middle is not None), None)
    slope = slope_label(values, args.slope_window)

    def x_of(index: int) -> float:
        return left if n == 1 else left + (index / (n - 1)) * plot_w

    def y_of(value: float) -> float:
        return top + (1 - value / ymax) * plot_h

    pieces: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f"<title id=\"title\">{html.escape(args.title)}</title>",
        f"<desc id=\"desc\">{html.escape(args.title)}: point-in-time PE(TTM) line with a rolling lower, middle, and upper valuation band. Descriptive, not a forecast or a trading signal.</desc>",
        f'<rect width="{width}" height="{height}" fill="{PARCHMENT}"/>',
        text(left, 34, args.title, 22, INK, weight="500"),
    ]
    if args.subtitle:
        pieces.append(text(left, 55, args.subtitle, 12, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    pieces.append(f'<line x1="{left}" y1="70" x2="{left + 22}" y2="70" stroke="{PE_COLOR}" stroke-width="2"/>')
    pieces.append(text(left + 28, 74, "PE(TTM) line", 10, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    pieces.append(f'<line x1="{left + 112}" y1="70" x2="{left + 134}" y2="70" stroke="{BAND_COLOR}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    pieces.append(text(left + 140, 74, "rolling band", 10, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    if normalized:
        pieces.append(f'<line x1="{left + 236}" y1="70" x2="{left + 258}" y2="70" stroke="{MUTED}" stroke-width="1.4"/>')
        pieces.append(text(left + 264, 74, "PE on normalized earnings", 10, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))

    for tick in range(5):
        value = ymax * tick / 4
        y = y_of(value)
        pieces.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="{GRID}" stroke-width="0.6" stroke-dasharray="2 4"/>')
        pieces.append(text(left - 10, y + 4, fmt_tick(value, ymax), 10, MUTED, anchor="end", family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))

    tick_count = min(6, n)
    tick_indices = sorted({round(i * (n - 1) / max(1, tick_count - 1)) for i in range(tick_count)}) if n > 1 else [0]
    for index in tick_indices:
        x = x_of(index)
        pieces.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" stroke="{GRID}" stroke-width="0.4" opacity="0.6"/>')
        pieces.append(text(x, top + plot_h + 18, band[index].day.strftime("%Y-%m"), 10, MUTED, anchor="middle", family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))

    valid_indices = [i for i, p in enumerate(band) if p.upper is not None]
    if len(valid_indices) >= 2:
        upper_points = " ".join(f"{x_of(i):.1f},{y_of(band[i].upper):.1f}" for i in valid_indices)
        lower_points = " ".join(f"{x_of(i):.1f},{y_of(band[i].lower):.1f}" for i in reversed(valid_indices))
        pieces.append(f'<polygon points="{upper_points} {lower_points}" fill="{BAND_COLOR}" fill-opacity="0.10" stroke="none"/>')

    pieces.append(f'<path d="{path_for(band, "upper", x_of, y_of, n)}" fill="none" stroke="{BAND_COLOR}" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.75"/>')
    pieces.append(f'<path d="{path_for(band, "middle", x_of, y_of, n)}" fill="none" stroke="{BAND_COLOR}" stroke-width="1.2" stroke-dasharray="2 4" opacity="0.55"/>')
    pieces.append(f'<path d="{path_for(band, "lower", x_of, y_of, n)}" fill="none" stroke="{BAND_COLOR}" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.75"/>')
    pieces.append(f'<path d="{path_for(band, "pe", x_of, y_of, n)}" fill="none" stroke="{PE_COLOR}" stroke-width="1.8"/>')
    if normalized:
        pieces.append(f'<path d="{path_for(normalized, "pe", x_of, y_of, n)}" fill="none" stroke="{MUTED}" stroke-width="1.4"/>')

    if last_band is not None:
        x = left + plot_w + 10
        for key, label in (("upper", "Upper"), ("middle", "Mid"), ("lower", "Lower")):
            value = getattr(last_band, key)
            pieces.append(text(x, y_of(value) + 4, f"{label} {value:.1f}", 10, BAND_COLOR, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))

    # The latest point marks the current value and carries no label: the figure shows the
    # trend and the position against the band, and the numbers live in the summary and table.
    last_x, last_y = x_of(n - 1), y_of(last.pe)
    pieces.append(f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4.5" fill="{PE_COLOR}" stroke="{PARCHMENT}" stroke-width="1.5"/>')

    source = args.source or "Source: user-supplied CSV"
    method = f"{args.method} band"
    if args.method == "percentile":
        method += f" P{args.lower:g}/P{args.upper:g} ({args.upper - args.lower:g}% central)"
    else:
        method += f" μ ± {args.k:g}σ"
    pieces.append(text(left, height - 46, f"{source} · {TTM_FORMULA}", 9, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    latest_window = min(len(band), args.window)
    pieces.append(text(left, height - 30, f"{method} · window ≤ {args.window} obs · latest window {latest_window} obs · min {args.min_obs} obs · slope {slope}", 9, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    pieces.append(text(left, height - 14, args.note, 9, MUTED, family="-apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"))
    pieces.append("</svg>")
    return "\n".join(pieces)


def write_table(path: Path, band: list[BandPoint]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "pe", "lower", "middle", "upper", "percentile"])
        for point in band:
            writer.writerow([
                point.day.isoformat(),
                f"{point.pe:.4f}",
                "" if point.lower is None else f"{point.lower:.4f}",
                "" if point.middle is None else f"{point.middle:.4f}",
                "" if point.upper is None else f"{point.upper:.4f}",
                "" if point.percentile is None else f"{point.percentile:.2f}",
            ])


def band_read(band: list[BandPoint]) -> dict:
    last = band[-1]
    return {
        "date": last.day.isoformat(),
        "pe": round(last.pe, 4),
        "lower": None if last.lower is None else round(last.lower, 4),
        "middle": None if last.middle is None else round(last.middle, 4),
        "upper": None if last.upper is None else round(last.upper, 4),
        "percentile": None if last.percentile is None else round(last.percentile, 2),
    }


def summary(
    band: list[BandPoint],
    args: argparse.Namespace,
    spread: dict | None = None,
    info: dict | None = None,
    normalized: list[BandPoint] | None = None,
) -> dict:
    result = band_read(band)
    result.update(
        {
            "slope": slope_label([p.pe for p in band], args.slope_window),
            "window": args.window,
            "window_observations": min(len(band), args.window),
            "min_obs": args.min_obs,
            "method": args.method,
            "observations": len(band),
            "input_mode": None if info is None else info["mode"],
            "spread": spread,
            "normalized": None,
        }
    )
    if normalized:
        read = band_read(normalized)
        read["gap_vs_reported"] = round(read["pe"] - result["pe"], 4)
        read["percentile_gap"] = (
            None
            if read["percentile"] is None or result["percentile"] is None
            else round(read["percentile"] - result["percentile"], 2)
        )
        result["normalized"] = read
    return result


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a point-in-time PE(TTM) valuation band as SVG, with an optional "
        "rate-adjusted earnings-yield spread."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="CSV with date,pe; date,market_cap,ttm_net_profit; or date,price,ttm_eps,published_at",
    )
    parser.add_argument(
        "--normalized-input",
        type=Path,
        help="second CSV, same dates as --input, with the multiple on normalized earnings; "
        "required when the denominator grade is Watch",
    )
    parser.add_argument(
        "--diagnostics",
        type=Path,
        help="optional JSON with the window's effective sample, the longest pinned run, the "
        "band-width percentile, and the EPS/PE decomposition",
    )
    parser.add_argument("--output", type=Path, default=Path("pe-band.svg"), help="SVG output path")
    parser.add_argument("--table-output", type=Path, help="optional CSV with date,pe,lower,middle,upper,percentile")
    parser.add_argument("--summary-json", type=Path, help="optional JSON summary of the latest observation")
    parser.add_argument(
        "--real-yield-input",
        type=Path,
        help="optional CSV with date,real_yield (percent) for the rate-adjusted earnings-yield spread",
    )
    parser.add_argument("--yield-col", default="real_yield", help="real-yield column name")
    parser.add_argument(
        "--spread-table-output",
        type=Path,
        help="optional CSV with date,earnings_yield,real_yield,spread",
    )
    parser.add_argument("--date-col", default="date")
    parser.add_argument("--pe-col", default="pe")
    parser.add_argument("--market-cap-col", default="market_cap")
    parser.add_argument("--profit-col", default="ttm_net_profit")
    parser.add_argument("--price-col", default="price")
    parser.add_argument("--eps-col", default="ttm_eps")
    parser.add_argument("--published-col", default="published_at", help="knowledge date column; known_at is accepted too")
    parser.add_argument("--window", type=int, default=750, help="trailing observations in the rolling band")
    parser.add_argument("--min-obs", type=int, default=250, help="minimum observations before drawing a band")
    parser.add_argument("--method", choices=("percentile", "mean"), default="percentile")
    parser.add_argument("--lower", type=float, default=20.0, help="lower percentile for --method percentile")
    parser.add_argument("--upper", type=float, default=80.0, help="upper percentile for --method percentile")
    parser.add_argument("--k", type=float, default=1.0, help="standard-deviation multiplier for --method mean")
    parser.add_argument("--slope-window", type=int, default=250, help="observations in each half of the slope comparison")
    parser.add_argument("--width", type=int, default=960, help="SVG viewBox width")
    parser.add_argument("--height", type=int, default=520, help="SVG viewBox height")
    parser.add_argument("--title", default="PE(TTM) Band")
    parser.add_argument("--subtitle", default="")
    parser.add_argument("--source", default="")
    parser.add_argument("--note", default="Point-in-time rolling band. Descriptive, not a signal.")
    args = parser.parse_args(argv)

    if args.window < 2:
        parser.error("--window must be at least 2")
    if args.min_obs < 2 or args.min_obs > args.window:
        parser.error("--min-obs must be at least 2 and no larger than --window")
    if args.method == "percentile" and not (0 < args.lower < args.upper < 100):
        parser.error("--lower and --upper must satisfy 0 < lower < upper < 100")
    if args.method == "mean" and args.k <= 0:
        parser.error("--k must be positive")
    if args.width < 640 or args.height < 360:
        parser.error("--width must be at least 640 and --height at least 360")

    columns = {
        "date_col": args.date_col,
        "pe_col": args.pe_col,
        "cap_col": args.market_cap_col,
        "profit_col": args.profit_col,
        "price_col": args.price_col,
        "eps_col": args.eps_col,
        "published_col": args.published_col,
    }
    points, info = read_rows(args.input, **columns)
    band = build_band(points, args.window, args.min_obs, args.method, args.lower, args.upper, args.k)
    normalized = None
    if args.normalized_input:
        normalized_points, _ = read_rows(args.normalized_input, **columns)
        if [point.day for point in normalized_points] != [point.day for point in points]:
            raise SystemExit(
                "--normalized-input must carry the same dates as --input; build both from the same price series"
            )
        normalized = build_band(normalized_points, args.window, args.min_obs, args.method, args.lower, args.upper, args.k)
    args.output.write_text(render_svg(band, args, normalized), encoding="utf-8")
    if args.table_output:
        write_table(args.table_output, band)

    spread = None
    if args.real_yield_input:
        yields = read_yields(args.real_yield_input, args.date_col, args.yield_col)
        spread_rows, missing = build_spread_rows(points, yields)
        if not spread_rows:
            raise SystemExit(
                "no PE observation has a real yield within "
                f"{MAX_RATE_GAP_DAYS} days; check the two series' dates"
            )
        spread = spread_summary(spread_rows, missing, args)
        if args.spread_table_output:
            write_spread_table(args.spread_table_output, spread_rows)
        if spread["status"] == "Partial":
            print(
                f"spread level only: {len(spread_rows)} matched dates is below --min-obs "
                f"{args.min_obs}; the rate-adjusted test is Partial",
                file=sys.stderr,
            )

    result = summary(band, args, spread, info, normalized)
    if args.summary_json:
        args.summary_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.diagnostics:
        args.diagnostics.write_text(
            json.dumps(diagnostics(band, points, args, info, normalized), indent=2) + "\n", encoding="utf-8"
        )
    line = (
        f"Latest: {result['date']} PE {result['pe']:.2f} | "
        f"lower {result['lower']} | mid {result['middle']} | upper {result['upper']} | "
        f"percentile {result['percentile']} | slope {result['slope']} | "
        f"window {result['window']} | observations {result['observations']}"
    )
    if spread is not None:
        line += f" | spread {spread['spread']:.2f}pp"
        if spread["percentile"] is not None:
            line += f" P{spread['percentile']:.0f} of {spread['observations']}"
        else:
            line += " (level only)"
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
