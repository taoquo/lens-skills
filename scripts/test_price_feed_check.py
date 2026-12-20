#!/usr/bin/env python3
"""Tests for scripts/price_feed_check.py. Standard library only, no network.

The fixtures are synthetic series with the shape of the two vendor payloads: a weekday
calendar, a declared split, and prices a reader can check by hand. No vendor data is in
this repository, so no test can reproduce a host's numbers. The command-line tests run the
script as a subprocess with a dead proxy, so a stray connection fails instead of leaving
the machine.
"""

import contextlib
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import lens_data as ld  # noqa: E402
import price_feed_check as pfc  # noqa: E402

SESSIONS = 260
SPLIT_AT = 130
SPLIT_RATIO = 10


def make_bars(count=SESSIONS, split_at=SPLIT_AT, ratio=SPLIT_RATIO, adjusted=False):
    """Weekday bars from 2024-01-01. The unadjusted series falls by `ratio` on the split
    session; the adjusted one is smooth across it."""
    bars = []
    price = 200.0
    day = date(2024, 1, 1)
    while len(bars) < count:
        if day.weekday() < 5:
            if len(bars) == split_at and not adjusted:
                price /= ratio
            else:
                price = round(price * 1.001, 3)
            bars.append([day.isoformat(), f"{price - 0.5:.3f}", f"{price:.3f}", f"{price + 1:.3f}", f"{price - 1:.3f}", "1000"])
        day += timedelta(days=1)
    return bars


def eastmoney_payload(bars, code="NVDA", rc=0):
    rows = [",".join(bar + ["1000000.000", "1.00", "0.10", "0.20", "0.50"]) for bar in bars]
    return json.dumps({"rc": rc, "rt": 17, "data": {"code": code, "market": 105, "klines": rows}}).encode()


def tencent_payload(bars, symbol="usNVDA.OQ", message=""):
    return json.dumps({"code": 0, "msg": message, "data": {symbol: {"day": bars, "qt": {symbol: ["1", "2"]}}}}).encode()


class CheckCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.bars = make_bars()
        self.start = self.bars[0][0]
        self.end = self.bars[-1][0]
        self.split_day = self.bars[SPLIT_AT][0]
        self.primary = self.write("primary.json", eastmoney_payload(self.bars))
        self.secondary = self.write("secondary.json", tencent_payload(self.bars))

    def write(self, name, body, sha256=None, url=None):
        path = self.dir / name
        path.write_bytes(body)
        sidecar = path.with_name(path.name + ld.SIDECAR_SUFFIX)
        sidecar.write_text(
            json.dumps({"exit_code": 0, "envelope": {"sha256": sha256 or hashlib.sha256(body).hexdigest(), "url": url or "https://example.test/primary.json"}}),
            encoding="utf-8",
        )
        return path

    def run_check(self, **overrides):
        options = {
            "primary": str(self.primary),
            "secondary": str(self.secondary),
            "symbol": "NVDA",
            "start": self.start,
            "end": self.end,
        }
        options.update(overrides)
        argv = []
        for key, value in options.items():
            if value is None:
                continue
            flag = "--" + key.replace("_", "-")
            if isinstance(value, list):
                argv.extend([flag, *value])
            elif isinstance(value, bool):
                if value:
                    argv.append(flag)
            else:
                argv.extend([flag, str(value)])
        args = pfc.build_parser().parse_args(argv)
        return pfc.run(args)

    def status(self, report, number):
        return next(check["status"] for check in report["checks"] if check["number"] == number)


class AgreementTests(CheckCase):
    def test_two_sources_that_agree_pass_and_write_the_price_file(self):
        output = self.dir / "prices.csv"
        report, code = self.run_check(splits=[f"{self.split_day}:{SPLIT_RATIO}"], output=str(output))
        self.assertEqual(code, pfc.EXIT_OK)
        self.assertEqual(report["result"], "pass")
        self.assertEqual([check["number"] for check in report["checks"]], list(range(1, 9)))
        self.assertEqual({check["status"] for check in report["checks"] if check["number"] != 7}, {"pass"})
        self.assertEqual(self.status(report, 7), "not run")
        self.assertTrue(report["price_source"].startswith("vendor-eastmoney-kline@sha256:"))
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), SESSIONS)
        self.assertEqual(list(rows[0]), ["date", "close"])
        self.assertEqual(rows[0]["date"], self.start)
        self.assertEqual(float(rows[0]["close"]), float(self.bars[0][2]))
        self.assertEqual(rows[-1]["date"], self.end)

    def test_no_declared_split_and_no_repeat_are_reported_as_not_run(self):
        report, code = self.run_check()
        self.assertEqual(code, pfc.EXIT_OK)
        self.assertEqual(self.status(report, 6), "not run")
        self.assertEqual(self.status(report, 7), "not run")

    def test_a_split_outside_the_series_is_not_run(self):
        report, code = self.run_check(splits=["2020-06-10:10"])
        self.assertEqual(code, pfc.EXIT_OK)
        self.assertEqual(self.status(report, 6), "not run")

    def test_the_split_gap_is_found_on_its_own_session(self):
        report, _ = self.run_check(splits=[f"{self.split_day}:{SPLIT_RATIO}"])
        self.assertEqual(self.status(report, 6), "pass")

    def test_a_repeat_fetch_with_the_same_bars_passes_determinism(self):
        repeat = self.write("primary-repeat.json", eastmoney_payload(self.bars))
        self.assertEqual(pfc.read_source("primary", "vendor-eastmoney-kline", repeat).envelope_url, pfc.read_source("primary", "vendor-eastmoney-kline", self.primary).envelope_url)
        report, code = self.run_check(primary_repeat=str(repeat))
        self.assertEqual(code, pfc.EXIT_OK)
        self.assertEqual(self.status(report, 7), "pass")

    def test_a_ticker_that_begins_with_a_market_prefix_is_not_misread(self):
        self.primary = self.write("primary.json", eastmoney_payload(self.bars, code="SHW"))
        self.secondary = self.write("secondary.json", tencent_payload(self.bars, symbol="usSHW.OQ"))
        report, code = self.run_check(symbol="SHW")
        self.assertEqual(code, pfc.EXIT_OK)
        self.assertEqual(self.status(report, 1), "pass")


class FailureTests(CheckCase):
    def test_a_close_that_differs_fails_and_writes_nothing(self):
        bars = [list(bar) for bar in self.bars]
        bars[40][2] = f"{float(bars[40][2]) + 0.05:.3f}"
        self.secondary = self.write("secondary.json", tencent_payload(bars))
        output = self.dir / "prices.csv"
        report, code = self.run_check(output=str(output))
        self.assertEqual(code, pfc.EXIT_FAILED)
        self.assertEqual(report["result"], "fail")
        self.assertEqual(self.status(report, 4), "fail")
        self.assertEqual(self.status(report, 3), "pass")
        self.assertFalse(output.exists())
        self.assertIsNone(report["output"])

    def test_a_date_only_one_source_carries_fails(self):
        self.secondary = self.write("secondary.json", tencent_payload(self.bars[:-1]))
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 3), "fail")
        self.assertIn(self.end, next(check["detail"] for check in report["checks"] if check["number"] == 3))

    def test_a_damaged_bar_fails_bar_consistency(self):
        bars = [list(bar) for bar in self.bars]
        bars[10][4] = "0.000"
        self.primary = self.write("primary.json", eastmoney_payload(bars))
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 5), "fail")
        self.assertIn("low is 0", next(check["detail"] for check in report["checks"] if check["number"] == 5))

    def test_a_high_below_the_open_fails_bar_consistency(self):
        bars = [list(bar) for bar in self.bars]
        bars[10][3] = "1.000"
        self.secondary = self.write("secondary.json", tencent_payload(bars))
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 5), "fail")

    def test_a_short_series_fails_the_window(self):
        self.secondary = self.write("secondary.json", tencent_payload(self.bars[-100:]))
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 2), "fail")
        self.assertIn("needs at least", next(check["detail"] for check in report["checks"] if check["number"] == 2))

    def test_two_forward_adjusted_sources_fail_the_declared_split(self):
        adjusted = make_bars(adjusted=True)
        self.primary = self.write("primary.json", eastmoney_payload(adjusted))
        self.secondary = self.write("secondary.json", tencent_payload(adjusted))
        report, code = self.run_check(splits=[f"{self.split_day}:{SPLIT_RATIO}"])
        self.assertEqual(code, pfc.EXIT_FAILED)
        self.assertEqual(self.status(report, 4), "pass")
        self.assertEqual(self.status(report, 6), "fail")
        self.assertIn("forward-adjusted", next(check["detail"] for check in report["checks"] if check["number"] == 6))

    def test_the_identifier_echo_catches_another_symbol(self):
        self.secondary = self.write("secondary.json", tencent_payload(self.bars, symbol="usMSFT.OQ"))
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 1), "fail")

    def test_a_business_code_is_a_visible_failure(self):
        self.primary = self.write("primary.json", json.dumps({"rc": 100, "data": None}).encode())
        report, code = self.run_check()
        self.assertEqual(code, pfc.EXIT_FAILED)
        self.assertEqual(self.status(report, 8), "fail")
        self.assertIn("business code 100", next(check["detail"] for check in report["checks"] if check["number"] == 8))

    def test_an_empty_series_fails_rather_than_passing_as_two_empty_sets(self):
        self.secondary = self.write("secondary.json", tencent_payload([]))
        report, code = self.run_check()
        self.assertEqual(code, pfc.EXIT_FAILED)
        for number in (2, 3, 4, 5, 8):
            self.assertEqual(self.status(report, number), "fail", number)

    def test_a_snapshot_that_does_not_match_its_envelope_fails(self):
        self.primary = self.write("primary.json", eastmoney_payload(self.bars), sha256="0" * 64)
        report, _ = self.run_check()
        self.assertEqual(self.status(report, 8), "fail")
        self.assertIn("does not match", next(check["detail"] for check in report["checks"] if check["number"] == 8))

    def test_a_repeat_fetch_with_a_different_close_fails_determinism(self):
        bars = [list(bar) for bar in self.bars]
        bars[5][2] = f"{float(bars[5][2]) + 0.01:.3f}"
        repeat = self.write("primary-repeat.json", eastmoney_payload(bars))
        report, _ = self.run_check(primary_repeat=str(repeat))
        self.assertEqual(self.status(report, 7), "fail")
        self.assertIn("dates or closes", next(check["detail"] for check in report["checks"] if check["number"] == 7))

    def test_a_repeat_fetch_with_a_different_date_set_fails_determinism(self):
        repeat = self.write("primary-repeat.json", eastmoney_payload(self.bars[:-1]))
        report, _ = self.run_check(primary_repeat=str(repeat))
        self.assertEqual(self.status(report, 7), "fail")

    def test_a_repeat_fetch_whose_open_or_low_moved_is_reported_and_not_failed(self):
        bars = [list(bar) for bar in self.bars]
        bars[3][4] = f"{float(bars[3][4]) - 0.005:.3f}"
        bars[9][1] = f"{float(bars[9][1]) + 0.003:.3f}"
        repeat = self.write("primary-repeat.json", eastmoney_payload(bars))
        report, code = self.run_check(primary_repeat=str(repeat))
        self.assertEqual(code, pfc.EXIT_OK)
        detail = next(check["detail"] for check in report["checks"] if check["number"] == 7)
        self.assertEqual(self.status(report, 7), "pass")
        self.assertIn("2 bar(s) differ in open, high, low, or volume, by at most 0.005", detail)


class UsageTests(CheckCase):
    def test_the_two_sources_must_be_different_feeds(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(secondary_feed="vendor-eastmoney-kline")

    def test_a_window_that_runs_backwards_is_a_usage_error(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(start=self.end, end=self.start)

    def test_a_bad_date_is_a_usage_error(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(start="2024/01/01")

    def test_a_negative_tolerance_and_a_coverage_above_one_are_usage_errors(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(tolerance=-0.01)
        with self.assertRaises(pfc.UsageError):
            self.run_check(min_coverage=1.5)

    def test_a_missing_snapshot_is_a_usage_error(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(primary=str(self.dir / "absent.json"))

    def test_a_feed_without_a_kline_reader_is_a_usage_error(self):
        with self.assertRaises(pfc.UsageError):
            self.run_check(primary_feed="cboe-vix-history")


class CommandLineTests(CheckCase):
    def run_script(self, *args):
        env = dict(os.environ)
        env.update({"HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
        env.pop(pfc.ISOLATED_ENV, None)
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "price_feed_check.py"), *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=self.dir,
        )

    def base(self):
        return ["--primary", str(self.primary), "--secondary", str(self.secondary), "--symbol", "NVDA", "--start", self.start, "--end", self.end]

    def test_a_passing_run_exits_zero_and_prints_the_price_source(self):
        result = self.run_script(*self.base(), "--splits", f"{self.split_day}:{SPLIT_RATIO}")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("result: pass", result.stdout)
        self.assertIn("checks: 7 pass, 0 fail, 1 not run", result.stdout)
        self.assertIn("price-source: vendor-eastmoney-kline@sha256:", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_a_failing_run_exits_one(self):
        bars = [list(bar) for bar in self.bars]
        bars[40][2] = f"{float(bars[40][2]) + 0.05:.3f}"
        self.secondary = self.write("secondary.json", tencent_payload(bars))
        result = self.run_script(*self.base())
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("result: fail", result.stdout)
        self.assertIn("close equality", result.stdout)

    def test_a_usage_error_exits_two(self):
        result = self.run_script(*self.base(), "--tolerance", "-1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("price-feed-check:", result.stderr)

    def test_the_json_report_carries_every_check(self):
        result = self.run_script(*self.base(), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["result"], "pass")
        self.assertEqual([check["number"] for check in report["checks"]], list(range(1, 9)))
        self.assertEqual(report["sources"]["primary"]["bars"], SESSIONS)

    def test_the_text_report_lists_every_check(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            pfc.print_text(pfc.run(pfc.build_parser().parse_args(self.base()))[0])
        lines = [line for line in buffer.getvalue().split("\n") if line.startswith("  ")]
        self.assertEqual(len(lines), 8)
        for number, line in enumerate(lines, start=1):
            match = re.match(r"^  (\d)  (.+?)  +(pass|fail|not run)  +(\S.*)$", line)
            self.assertIsNotNone(match, line)
            self.assertEqual(int(match.group(1)), number)
            self.assertEqual(match.group(2), pfc.CHECK_NAMES[number])


if __name__ == "__main__":
    unittest.main()
