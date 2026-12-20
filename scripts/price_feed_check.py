#!/usr/bin/env python3
"""price_feed_check.py: admit a vendor daily close as the price input of a point-in-time band.

    price_feed_check.py --primary EASTMONEY.json --secondary TENCENT.json \\
        --symbol NVDA --start 2021-08-27 --end 2026-08-27 \\
        --splits 2021-07-20:4 --splits 2024-06-10:10 --output prices.csv

Two local snapshots of one symbol, fetched through different hosts, are compared bar for
bar. The eight checks are the `Two-Source Fidelity Check` in
`references/market-data-feeds.md`. The script opens no connection: it reads snapshots, so
it runs in isolated mode like every command that reads one.

Contract
--------
* Text on stdout, or JSON with `--json`; diagnostics on stderr.
* Exit codes: 0 no check failed; 1 a check failed; 2 usage error.
* A check that was not run is reported as `not run` and does not fail the run.
* `--output` writes `date,close` only when no check failed. The close is the primary
  source's, unadjusted, one row per trading day.
* The price stays Tier 3. The check shows that one mirror reproduces another mirror of
  the same upstream, not that the close is the exchange record.

Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

SCRIPTS = Path(__file__).resolve().parent
ISOLATED_ENV = "PRICE_FEED_CHECK_ISOLATED"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MARKET_PREFIXES = ("us", "sh", "sz", "hk")
# How a reader's echo names the symbol. The Tencent key carries the market prefix
# (`usNVDA.OQ`) and the Eastmoney code does not (`NVDA`), so the prefix comes off one and
# not the other. A ticker that itself begins with `sh`, as `SHW` does, is the reason.
ECHO_HAS_PREFIX = {"vendor-tencent-kline": True, "vendor-eastmoney-kline": False}
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
MAX_LISTED = 5


class UsageError(Exception):
    """An error in how the tool was called."""


class Bar(NamedTuple):
    day: date
    open: float
    close: float
    high: float
    low: float
    volume: float


class Source(NamedTuple):
    label: str
    feed_id: str
    path: Path
    symbol: Optional[str]
    bars: Dict[date, Bar]
    bad: List[Tuple[str, str]]
    problem: Optional[str]
    sha256: str
    envelope_sha256: Optional[str]
    envelope_url: Optional[str]
    digest: str
    close_digest: str
    raw_bars: int


class Check(NamedTuple):
    number: int
    name: str
    status: str  # "pass", "fail", or "not run"
    detail: str


CHECK_NAMES = {
    1: "identifier echo",
    2: "window span",
    3: "date-set equality",
    4: "close equality",
    5: "bar consistency",
    6: "adjustment basis",
    7: "determinism",
    8: "visible failure states",
}


def result(number: int, status: str, detail: str) -> Check:
    """One of the eight checks, named by its number so the report and the catalogue cannot drift."""
    return Check(number, CHECK_NAMES[number], status, detail)


def ensure_isolated(argv: List[str]) -> None:
    """Re-run under `python -I` before any snapshot is read."""
    if sys.flags.isolated:
        return
    if os.environ.get(ISOLATED_ENV):
        raise UsageError("Python would not start in isolated mode; run this script with `python3 -I`")
    if not sys.executable:
        raise UsageError("cannot find the Python interpreter to restart in isolated mode")
    os.environ[ISOLATED_ENV] = "1"
    os.execv(sys.executable, [sys.executable, "-I", str(Path(__file__).resolve()), *argv])


# This directory is the repository's own code; the snapshots it reads live elsewhere.
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import lens_data as ld  # noqa: E402


def to_bar(cells: List[Any]) -> Tuple[Optional[Bar], Optional[str]]:
    """One bar from its string cells, or the reason it is not one."""
    if len(cells) < 6:
        return None, f"has {len(cells)} cells and a bar needs six"
    try:
        day = date.fromisoformat(str(cells[0]).strip())
    except ValueError:
        return None, f"carries no ISO date: {cells[0]!r}"
    values = []
    for cell in cells[1:6]:
        try:
            value = float(cell)
        except (TypeError, ValueError):
            return None, f"carries a non-numeric cell {cell!r}"
        if not math.isfinite(value):
            return None, f"carries a non-finite cell {cell!r}"
        values.append(value)
    return Bar(day, *values), None


def read_source(label: str, feed_id: str, path: Path) -> Source:
    """Read one snapshot with its feed's own reader. The file is data: parsed, never executed."""
    if feed_id not in ld.FEED_PARSERS:
        raise UsageError(f"{feed_id} has no kline reader in lens_data.py; this tool compares vendor kline snapshots")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise UsageError(f"cannot read {path}: {exc}") from None
    sha = hashlib.sha256(raw).hexdigest()
    sidecar = path.with_name(path.name + ld.SIDECAR_SUFFIX)
    envelope: Dict[str, Any] = {}
    if sidecar.is_file():
        try:
            stored = json.loads(sidecar.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            stored = {}
        if isinstance(stored, dict):
            inner = stored.get("envelope", stored)
            envelope = inner if isinstance(inner, dict) else {}
    empty = Source(label, feed_id, path, None, {}, [], None, sha, envelope.get("sha256"), envelope.get("url"), "", "", 0)
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return empty._replace(problem=f"not valid JSON: {exc}")
    result = ld.FEED_PARSERS[feed_id](data)
    bars: Dict[date, Bar] = {}
    bad: List[Tuple[str, str]] = []
    for number, cells in enumerate(result.bars, start=1):
        bar, reason = to_bar(cells)
        if reason:
            bad.append((f"row {number}", reason))
            continue
        if bar.day in bars:
            bad.append((bar.day.isoformat(), "a second bar carries this date"))
            continue
        bars[bar.day] = bar
    usable = [cells for cells in result.bars if isinstance(cells, list)]
    digest = hashlib.sha256("\n".join(",".join(str(cell) for cell in cells[:6]) for cells in usable).encode("utf-8")).hexdigest()
    # The price file carries the date and the close, so that is what a repeat must reproduce.
    close_digest = hashlib.sha256("\n".join(f"{cells[0]},{cells[2]}" for cells in usable).encode("utf-8")).hexdigest()
    return Source(
        label,
        feed_id,
        path,
        result.symbol,
        bars,
        bad,
        result.problem,
        sha,
        envelope.get("sha256"),
        envelope.get("url"),
        digest,
        close_digest,
        len(result.bars),
    )


def normalize_symbol(value: str, strip_prefix: bool) -> str:
    text = value.strip().lower()
    if strip_prefix:
        for prefix in MARKET_PREFIXES:
            if text.startswith(prefix) and len(text) > len(prefix):
                text = text[len(prefix):]
                break
    return text.rsplit(".", 1)[0]


def count_weekdays(start: date, end: date) -> int:
    days = (end - start).days + 1
    full, rest = divmod(days, 7)
    return full * 5 + sum(1 for step in range(rest) if (start + timedelta(days=full * 7 + step)).weekday() < 5)


def listed(items: List[str]) -> str:
    shown = items[:MAX_LISTED]
    more = len(items) - len(shown)
    return "; ".join(shown) + (f"; and {more} more" if more else "")


def check_identifier(symbol: str, sources: List[Source]) -> Check:
    expected = normalize_symbol(symbol, strip_prefix=False)
    failures = []
    for source in sources:
        if source.symbol is None:
            failures.append(f"{source.label} echoes no symbol")
            continue
        got = normalize_symbol(source.symbol, ECHO_HAS_PREFIX.get(source.feed_id, True))
        if got != expected:
            failures.append(f"{source.label} echoes {source.symbol!r}, which is not {symbol!r}")
    if failures:
        return result(1, "fail", listed(failures))
    return result(1, "pass", f"both payloads echo {symbol}")


def check_window(start: date, end: date, min_coverage: float, sources: List[Source]) -> Check:
    weekdays = count_weekdays(start, end)
    floor = math.ceil(weekdays * min_coverage)
    failures = []
    spans = []
    for source in sources:
        if not source.bars:
            failures.append(f"{source.label} carries no bars")
            continue
        first, last = min(source.bars), max(source.bars)
        spans.append(f"{source.label} {first.isoformat()}..{last.isoformat()} ({len(source.bars)} bars)")
        if first < start or last > end:
            failures.append(f"{source.label} spans {first.isoformat()}..{last.isoformat()}, outside {start.isoformat()}..{end.isoformat()}")
        if len(source.bars) < floor:
            failures.append(
                f"{source.label} carries {len(source.bars)} bars and the window needs at least {floor} "
                f"({min_coverage:g} of {weekdays} weekdays)"
            )
    if failures:
        return result(2, "fail", listed(failures))
    return result(2, "pass", f"{start.isoformat()}..{end.isoformat()}; " + "; ".join(spans))


def check_dates(primary: Source, secondary: Source) -> Check:
    if not primary.bars or not secondary.bars:
        return result(3, "fail", "a source carries no bars, so the dates cannot be compared")
    left, right = set(primary.bars), set(secondary.bars)
    only_primary = sorted(left - right)
    only_secondary = sorted(right - left)
    if only_primary or only_secondary:
        parts = []
        if only_primary:
            parts.append(f"{len(only_primary)} date(s) only in {primary.label}: {listed([d.isoformat() for d in only_primary])}")
        if only_secondary:
            parts.append(f"{len(only_secondary)} date(s) only in {secondary.label}: {listed([d.isoformat() for d in only_secondary])}")
        return result(3, "fail", "; ".join(parts))
    return result(3, "pass", f"{len(left)} trading dates in both sources")


def check_closes(primary: Source, secondary: Source, tolerance: float) -> Check:
    if not primary.bars or not secondary.bars:
        return result(4, "fail", "a source carries no bars, so the closes cannot be compared")
    gaps = []
    for day in sorted(set(primary.bars) & set(secondary.bars)):
        left, right = primary.bars[day].close, secondary.bars[day].close
        gap = abs(left - right)
        if gap > tolerance:
            gaps.append((gap, f"{day.isoformat()} {left:g} against {right:g}"))
    if gaps:
        gaps.sort(reverse=True)
        return result(4, "fail", f"{len(gaps)} date(s) differ by more than {tolerance:g}: " + listed([text for _, text in gaps]))
    return result(4, "pass", f"every common close is within {tolerance:g}")


def check_bars(sources: List[Source]) -> Check:
    failures = []
    counted = 0
    for source in sources:
        if not source.bars:
            failures.append(f"{source.label} carries no bars to check")
            continue
        problems = list(source.bad)
        for day, bar in sorted(source.bars.items()):
            if bar.low <= 0:
                problems.append((day.isoformat(), f"low is {bar.low:g}"))
            elif not (bar.low <= bar.open <= bar.high and bar.low <= bar.close <= bar.high):
                problems.append(
                    (day.isoformat(), f"open {bar.open:g} and close {bar.close:g} lie outside low {bar.low:g} and high {bar.high:g}")
                )
            if bar.volume < 0:
                problems.append((day.isoformat(), f"volume is {bar.volume:g}"))
        counted += len(source.bars)
        if problems:
            failures.append(f"{source.label}: {len(problems)} bar(s): " + listed([f"{where} {why}" for where, why in problems]))
    if failures:
        return result(5, "fail", " | ".join(failures))
    return result(5, "pass", f"{counted} bars checked")


def check_basis(splits: List[Tuple[date, float]], sources: List[Source]) -> Check:
    if not splits:
        return result(6, "not run", "no split was declared")
    failures = []
    notes = []
    outside = []
    observed = 0
    for source in sources:
        days = sorted(source.bars)
        declared_days = set()
        for split_day, ratio in splits:
            index = next((position for position, day in enumerate(days) if day >= split_day), None)
            if index is None or index == 0:
                outside.append(f"{source.label} {split_day.isoformat()}")
                continue
            declared_days.add(days[index])
            current = source.bars[days[index]].close
            if current <= 0:
                failures.append(f"{source.label} closes at {current:g} on {days[index].isoformat()}")
                continue
            observed += 1
            seen = source.bars[days[index - 1]].close / current
            if not (ratio / 1.5 <= seen <= ratio * 1.5):
                failures.append(
                    f"{source.label} shows {seen:.3g}x on {days[index].isoformat()} where a {ratio:g}:1 split was declared; "
                    "a forward-adjusted series shows about 1x"
                )
        for previous, day in zip(days, days[1:]):
            if source.bars[previous].close <= 0:
                continue
            factor = source.bars[day].close / source.bars[previous].close
            if factor <= 0.5 and day not in declared_days:
                notes.append(f"{source.label} falls to {factor:.3g}x on {day.isoformat()} and no split was declared there")
    if failures:
        return result(6, "fail", listed(failures))
    if not observed:
        return result(6, "not run", "no declared split falls inside the series")
    detail = "every declared split inside the series shows its gap in both sources"
    if outside:
        detail += "; outside the series: " + listed(outside)
    if notes:
        detail += "; undeclared gap(s): " + listed(notes)
    return result(6, "pass", detail)


def moved_cells(source: Source, repeat: Source) -> Tuple[int, float]:
    """How many bars differ in open, high, low, or volume between two fetches, and by how much at most."""
    moved = 0
    largest = 0.0
    for day in sorted(set(source.bars) & set(repeat.bars)):
        left, right = source.bars[day], repeat.bars[day]
        gaps = [abs(a - b) for a, b in zip((left.open, left.high, left.low, left.volume), (right.open, right.high, right.low, right.volume)) if a != b]
        if gaps:
            moved += 1
            largest = max(largest, max(gaps))
    return moved, largest


def check_determinism(repeats: List[Tuple[Source, Source]]) -> Check:
    if not repeats:
        return result(7, "not run", "no repeat snapshot was given")
    failures = []
    notes = []
    for source, repeat in repeats:
        if repeat.problem or not repeat.raw_bars:
            failures.append(f"the repeat of {source.label} carries no bars")
            continue
        if source.envelope_url and repeat.envelope_url and source.envelope_url != repeat.envelope_url:
            failures.append(f"the repeat of {source.label} was fetched for a different request")
        if repeat.close_digest != source.close_digest:
            failures.append(f"the repeat of {source.label} carries different dates or closes")
        elif repeat.digest != source.digest:
            # The host's other cells are not byte-stable. The price file does not carry them,
            # so they are reported rather than failed.
            moved, largest = moved_cells(source, repeat)
            notes.append(
                f"the repeat of {source.label} carries the same dates and closes; {moved} bar(s) differ in "
                f"open, high, low, or volume, by at most {largest:g}"
            )
    if failures:
        return result(7, "fail", listed(failures))
    detail = f"{len(repeats)} repeat fetch(es) carry the same dates and closes"
    if notes:
        detail += "; " + listed(notes)
    return result(7, "pass", detail)


def check_states(sources: List[Source]) -> Check:
    failures = []
    for source in sources:
        if source.problem:
            failures.append(f"{source.label}: {source.problem}")
            continue
        if source.envelope_sha256 and source.envelope_sha256 != source.sha256:
            failures.append(f"{source.label}: the snapshot does not match the sha256 in its envelope")
        if not source.raw_bars:
            failures.append(f"{source.label}: the payload carries no bars")
    if failures:
        return result(8, "fail", listed(failures))
    return result(8, "pass", "both snapshots match their envelopes and were recognized")


def write_prices(path: Path, source: Source) -> int:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "close"])
        for day in sorted(source.bars):
            writer.writerow([day.isoformat(), ld.format_number(source.bars[day].close)])
    return len(source.bars)


def iso_day(value: str, option: str) -> date:
    if not DATE_RE.match(value):
        raise UsageError(f"{option} expects YYYY-MM-DD, got {value!r}")
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="price_feed_check.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--primary", required=True, type=Path, help="snapshot of the source whose close is used")
    parser.add_argument("--secondary", required=True, type=Path, help="snapshot of the second source, from another host")
    parser.add_argument("--primary-feed", default="vendor-eastmoney-kline")
    parser.add_argument("--secondary-feed", default="vendor-tencent-kline")
    parser.add_argument("--symbol", required=True, help="the bare code that was requested, without a market prefix or exchange suffix, for example NVDA")
    parser.add_argument("--start", required=True, help="first date of the requested window, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="last date of the requested window, YYYY-MM-DD")
    parser.add_argument("--tolerance", type=float, default=0.005, help="largest close difference that passes (default 0.005)")
    parser.add_argument("--min-coverage", type=float, default=0.9, help="smallest bar count as a share of the window's weekdays (default 0.9)")
    parser.add_argument("--splits", action="append", default=[], metavar="DATE:RATIO", help="a split inside the window, for example 2024-06-10:10; repeatable")
    parser.add_argument("--primary-repeat", type=Path, help="a second fetch of the primary request")
    parser.add_argument("--secondary-repeat", type=Path, help="a second fetch of the secondary request")
    parser.add_argument("--output", type=Path, help="write date,close here when no check failed")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    return parser


def run(args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    if args.primary_feed == args.secondary_feed:
        raise UsageError("the two sources must be different feeds; a second fetch of one feed is the determinism check")
    start = iso_day(args.start, "--start")
    end = iso_day(args.end, "--end")
    if start > end:
        raise UsageError("--start is after --end")
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        raise UsageError("--tolerance expects a non-negative number")
    if not (0 < args.min_coverage <= 1):
        raise UsageError("--min-coverage expects a share between 0 and 1")
    splits = [ld.parse_split(item) for item in args.splits]

    primary = read_source("primary", args.primary_feed, args.primary)
    secondary = read_source("secondary", args.secondary_feed, args.secondary)
    sources = [primary, secondary]
    repeats = []
    if args.primary_repeat:
        repeats.append((primary, read_source("primary repeat", args.primary_feed, args.primary_repeat)))
    if args.secondary_repeat:
        repeats.append((secondary, read_source("secondary repeat", args.secondary_feed, args.secondary_repeat)))

    checks = [
        check_identifier(args.symbol, sources),
        check_window(start, end, args.min_coverage, sources),
        check_dates(primary, secondary),
        check_closes(primary, secondary, args.tolerance),
        check_bars(sources),
        check_basis(splits, sources),
        check_determinism(repeats),
        check_states(sources),
    ]
    failed = [check for check in checks if check.status == "fail"]
    not_run = [check for check in checks if check.status == "not run"]
    passed = [check for check in checks if check.status == "pass"]
    price_source = f"{primary.feed_id}@sha256:{primary.sha256[:12]}"
    report: Dict[str, Any] = {
        "result": "fail" if failed else "pass",
        "symbol": args.symbol,
        "window": {"start": start.isoformat(), "end": end.isoformat()},
        "checks": [check._asdict() for check in checks],
        "sources": {
            source.label: {
                "feed_id": source.feed_id,
                "path": str(source.path),
                "sha256": source.sha256,
                "bars": len(source.bars),
                "first": min(source.bars).isoformat() if source.bars else None,
                "last": max(source.bars).isoformat() if source.bars else None,
            }
            for source in sources
        },
        "price_source": price_source,
        "output": None,
    }
    if args.output and not failed and primary.bars:
        report["output"] = str(args.output)
        report["rows"] = write_prices(args.output, primary)
    return report, EXIT_FAILED if failed else EXIT_OK


def print_text(report: Dict[str, Any]) -> None:
    width = max(len(check["name"]) for check in report["checks"])
    for check in report["checks"]:
        sys.stdout.write(f"  {check['number']}  {check['name']:<{width}}  {check['status']:<7}  {check['detail']}\n")
    statuses = [check["status"] for check in report["checks"]]
    sys.stdout.write(
        f"checks: {statuses.count('pass')} pass, {statuses.count('fail')} fail, {statuses.count('not run')} not run\n"
    )
    sys.stdout.write(f"result: {report['result']}\n")
    sys.stdout.write(f"price-source: {report['price_source']}\n")
    if report["output"]:
        sys.stdout.write(f"wrote {report['output']} ({report['rows']} rows)\n")


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        ensure_isolated(argv)
        args = build_parser().parse_args(argv)
        report, code = run(args)
    except (UsageError, ld.UsageError) as exc:
        sys.stderr.write(f"price-feed-check: {exc}\n")
        return EXIT_USAGE
    except OSError as exc:
        sys.stderr.write(f"price-feed-check: {type(exc).__name__}: {exc}\n")
        return EXIT_USAGE
    if args.json:
        sys.stdout.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    else:
        print_text(report)
    return code


if __name__ == "__main__":
    sys.exit(main())
