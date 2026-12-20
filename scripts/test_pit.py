#!/usr/bin/env python3
"""Tests for the point-in-time stitching in scripts/lens_data.py and for the input modes
and diagnostics added to scripts/pe_band_chart.py. Standard library only, no network.

The fixture is a fictional filer with a calendar fiscal year, so every expected number is
arithmetic a reader can check by hand. The command-line tests run the tool as a subprocess
under `python -I` with a dead proxy, so a stray connection fails instead of leaving the machine.
"""

import argparse
import contextlib
import csv
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import lens_data as ld  # noqa: E402
import pe_band_chart as pc  # noqa: E402

NI = "us-gaap:NetIncomeLoss"
DILUTED = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
EPS = "us-gaap:EarningsPerShareDiluted"
COVER = "dei:EntityCommonStockSharesOutstanding"


def fact(start, end, val, filed, accn, form="10-Q"):
    entry = {"end": end, "val": val, "accn": accn, "fy": int(end[:4]), "form": form, "filed": filed}
    if start:
        entry["start"] = start
    return entry


def companyfacts(ni=None, diluted=None, eps=None, cover=None, cik=1):
    return {
        "cik": cik,
        "entityName": "Example Filer",
        "facts": {
            "us-gaap": {
                "NetIncomeLoss": {"label": "Net Income (Loss)", "units": {"USD": list(ni or [])}},
                "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": list(diluted or [])}},
                "EarningsPerShareDiluted": {"units": {"USD/shares": list(eps or [])}},
            },
            "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": list(cover or [])}}},
        },
    }


# Year-to-date net income in USD. The 2026 first quarter is restated from 100,000 to 120,000
# by a filing dated 2026-06-01, so the same period has two facts and only the date decides.
NI_FACTS = [
    fact("2025-01-01", "2025-03-31", 80_000, "2025-05-01", "0001-25-0001"),
    fact("2025-01-01", "2025-06-30", 170_000, "2025-08-01", "0001-25-0002"),
    fact("2025-01-01", "2025-09-30", 280_000, "2025-11-01", "0001-25-0003"),
    fact("2025-01-01", "2025-12-31", 400_000, "2026-02-15", "0001-26-0001", "10-K"),
    fact("2026-01-01", "2026-03-31", 100_000, "2026-05-01", "0001-26-0002"),
    fact("2026-01-01", "2026-03-31", 120_000, "2026-06-01", "0001-26-0003", "10-Q/A"),
    fact("2026-01-01", "2026-06-30", 250_000, "2026-08-01", "0001-26-0004"),
    fact("2026-01-01", "2026-09-30", 450_000, "2026-11-01", "0001-26-0005"),
    fact("2026-01-01", "2026-12-31", 700_000, "2027-02-15", "0001-27-0001", "10-K"),
]

# Cover-page share counts: an instant fact per filing, dated a few weeks before the filing.
COVER_FACTS = [
    fact(None, "2025-04-25", 990_000, "2025-05-01", "0001-25-0001"),
    fact(None, "2025-07-25", 995_000, "2025-08-01", "0001-25-0002"),
    fact(None, "2025-10-24", 998_000, "2025-11-01", "0001-25-0003"),
    fact(None, "2026-02-10", 1_000_000, "2026-02-15", "0001-26-0001", "10-K"),
    fact(None, "2026-04-24", 1_000_000, "2026-05-01", "0001-26-0002"),
    fact(None, "2026-07-24", 1_010_000, "2026-08-01", "0001-26-0004"),
    fact(None, "2026-10-23", 1_020_000, "2026-11-01", "0001-26-0005"),
    fact(None, "2027-02-10", 1_030_000, "2027-02-15", "0001-27-0001", "10-K"),
]

DILUTED_FACTS = [
    fact("2025-01-01", "2025-03-31", 1_000_000, "2025-05-01", "0001-25-0001"),
    fact("2025-01-01", "2025-06-30", 1_000_000, "2025-08-01", "0001-25-0002"),
    fact("2025-01-01", "2025-09-30", 1_000_000, "2025-11-01", "0001-25-0003"),
    fact("2025-01-01", "2025-12-31", 1_000_000, "2026-02-15", "0001-26-0001", "10-K"),
    fact("2026-01-01", "2026-03-31", 1_000_000, "2026-05-01", "0001-26-0002"),
    fact("2026-01-01", "2026-06-30", 1_005_000, "2026-08-01", "0001-26-0004"),
    fact("2026-01-01", "2026-09-30", 1_010_000, "2026-11-01", "0001-26-0005"),
    fact("2026-01-01", "2026-12-31", 1_015_000, "2027-02-15", "0001-27-0001", "10-K"),
]

EPS_FACTS = [
    fact("2025-01-01", "2025-03-31", 0.08, "2025-05-01", "0001-25-0001"),
    fact("2025-01-01", "2025-06-30", 0.17, "2025-08-01", "0001-25-0002"),
    fact("2025-01-01", "2025-09-30", 0.28, "2025-11-01", "0001-25-0003"),
    fact("2025-01-01", "2025-12-31", 0.40, "2026-02-15", "0001-26-0001", "10-K"),
    fact("2026-01-01", "2026-03-31", 0.10, "2026-05-01", "0001-26-0002"),
    fact("2026-01-01", "2026-03-31", 0.12, "2026-06-01", "0001-26-0003", "10-Q/A"),
    fact("2026-01-01", "2026-06-30", 0.25, "2026-08-01", "0001-26-0004"),
    fact("2026-01-01", "2026-09-30", 0.45, "2026-11-01", "0001-26-0005"),
    fact("2026-01-01", "2026-12-31", 0.70, "2027-02-15", "0001-27-0001", "10-K"),
]

PRICES = [("2026-05-15", 21.0), ("2026-06-15", 22.0), ("2026-11-15", 23.0), ("2027-03-01", 24.0)]
PRICE_DAYS = [(date.fromisoformat(day), price) for day, price in PRICES]


def full_payload():
    return companyfacts(NI_FACTS, DILUTED_FACTS, EPS_FACTS, COVER_FACTS)


def filed_on_or_before(entries, cutoff):
    return [entry for entry in entries if entry["filed"] <= cutoff]


# A ten-for-one split. The cover-page count moves from 1,000,000 to 10,100,000 between the
# count dated 2026-04-24 and the count dated 2026-07-24 (filed 2026-08-01), and the price
# falls from 200 to 20 on 2026-06-10.
SPLIT_COVER = [
    fact(None, "2025-04-25", 990_000, "2025-05-01", "0001-25-0001"),
    fact(None, "2025-07-25", 995_000, "2025-08-01", "0001-25-0002"),
    fact(None, "2025-10-24", 998_000, "2025-11-01", "0001-25-0003"),
    fact(None, "2026-02-10", 1_000_000, "2026-02-15", "0001-26-0001", "10-K"),
    fact(None, "2026-04-24", 1_000_000, "2026-05-01", "0001-26-0002"),
    fact(None, "2026-07-24", 10_100_000, "2026-08-01", "0001-26-0004"),
    fact(None, "2026-10-23", 10_200_000, "2026-11-01", "0001-26-0005"),
    fact(None, "2027-02-10", 10_300_000, "2027-02-15", "0001-27-0001", "10-K"),
]
SPLIT_PRICES = [
    ("2026-05-15", 210.0),
    ("2026-06-09", 200.0),
    ("2026-06-10", 20.0),
    ("2026-06-15", 22.0),
    ("2026-11-15", 23.0),
    ("2027-03-01", 24.0),
]
SPLIT_PRICE_DAYS = [(date.fromisoformat(day), price) for day, price in SPLIT_PRICES]
# The same series with the price already restated for the split: the gap is gone.
ADJUSTED_PRICES = [
    ("2026-05-15", 21.0),
    ("2026-06-09", 20.0),
    ("2026-06-10", 20.0),
    ("2026-06-15", 22.0),
    ("2026-11-15", 23.0),
    ("2027-03-01", 24.0),
]
ADJUSTED_PRICE_DAYS = [(date.fromisoformat(day), price) for day, price in ADJUSTED_PRICES]
# EPS for the filer that split. The filings after 2026-06-10 report the post-split basis and
# carry no restated first-quarter comparative, so the second quarter of 2026 is the
# difference of a post-split year-to-date figure and a pre-split one.
SPLIT_EPS_FACTS = [
    fact("2025-01-01", "2025-03-31", 0.08, "2025-05-01", "0001-25-0001"),
    fact("2025-01-01", "2025-06-30", 0.17, "2025-08-01", "0001-25-0002"),
    fact("2025-01-01", "2025-09-30", 0.28, "2025-11-01", "0001-25-0003"),
    fact("2025-01-01", "2025-12-31", 0.40, "2026-02-15", "0001-26-0001", "10-K"),
    fact("2026-01-01", "2026-03-31", 0.10, "2026-05-01", "0001-26-0002"),
    fact("2026-01-01", "2026-03-31", 0.12, "2026-06-01", "0001-26-0003", "10-Q/A"),
    fact("2026-01-01", "2026-06-30", 0.025, "2026-08-01", "0001-26-0004"),
    fact("2026-01-01", "2026-09-30", 0.045, "2026-11-01", "0001-26-0005"),
    fact("2026-01-01", "2026-12-31", 0.070, "2027-02-15", "0001-27-0001", "10-K"),
]


class TempCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path


class QuarterTests(unittest.TestCase):
    def setUp(self):
        self.facts = ld.concept_facts(full_payload(), NI)

    def test_year_to_date_facts_yield_single_quarters(self):
        quarters = ld.quarter_values(self.facts, date(2027, 3, 1))
        self.assertEqual(
            {day.isoformat(): value for day, (value, _, _) in quarters.items()},
            {
                "2025-03-31": 80_000,
                "2025-06-30": 90_000,
                "2025-09-30": 110_000,
                "2025-12-31": 120_000,
                "2026-03-31": 120_000,
                "2026-06-30": 130_000,
                "2026-09-30": 200_000,
                "2026-12-31": 250_000,
            },
        )

    def test_the_latest_filing_wins_for_a_period_at_a_later_date(self):
        before = ld.quarter_values(self.facts, date(2026, 5, 15))
        after = ld.quarter_values(self.facts, date(2026, 6, 15))
        self.assertEqual(before[date(2026, 3, 31)][0], 100_000)
        self.assertEqual(after[date(2026, 3, 31)][0], 120_000)

    def test_a_direct_quarter_is_not_replaced_by_the_year_to_date_difference(self):
        entries = NI_FACTS + [fact("2025-04-01", "2025-06-30", 91_000, "2025-08-01", "0001-25-0009")]
        quarters = ld.quarter_values(ld.concept_facts(companyfacts(entries), NI), date(2026, 5, 15))
        self.assertEqual(quarters[date(2025, 6, 30)][0], 91_000)

    def test_an_instant_fact_is_not_a_quarter(self):
        entries = NI_FACTS + [fact(None, "2025-12-31", 999_000, "2026-02-15", "0001-26-0009", "10-K")]
        quarters = ld.quarter_values(ld.concept_facts(companyfacts(entries), NI), date(2026, 5, 15))
        self.assertEqual(quarters[date(2025, 12, 31)][0], 120_000)

    def test_a_gap_in_the_chain_leaves_the_quarter_missing(self):
        entries = [entry for entry in NI_FACTS if entry["end"] != "2025-06-30"]
        quarters = ld.quarter_values(ld.concept_facts(companyfacts(entries), NI), date(2026, 5, 15))
        self.assertNotIn(date(2025, 6, 30), quarters)
        self.assertNotIn(date(2025, 9, 30), quarters)
        self.assertEqual(quarters[date(2025, 3, 31)][0], 80_000)

    def test_a_fact_filed_after_the_date_is_invisible(self):
        quarters = ld.quarter_values(self.facts, date(2026, 4, 30))
        self.assertNotIn(date(2026, 3, 31), quarters)
        self.assertEqual(quarters[date(2025, 12, 31)][0], 120_000)

    def test_trailing_twelve_needs_four_consecutive_quarters(self):
        self.assertIsNone(ld.trailing_twelve({}))
        quarters = ld.quarter_values(self.facts, date(2026, 5, 15))
        three = {day: value for day, value in quarters.items() if day < date(2025, 12, 31)}
        self.assertIsNone(ld.trailing_twelve(three))
        total, identifiers, known = ld.trailing_twelve(quarters)
        self.assertEqual(total, 420_000)
        self.assertEqual(known, date(2026, 5, 1))
        self.assertEqual(len(identifiers), 7)

    def test_a_fiscal_year_ending_in_june_reconstructs_across_the_boundary(self):
        entries = [
            fact("2024-07-01", "2024-09-30", 30_000, "2024-11-01", "0002-24-0001"),
            fact("2024-07-01", "2024-12-31", 70_000, "2025-02-01", "0002-25-0001"),
            fact("2024-07-01", "2025-03-31", 120_000, "2025-05-01", "0002-25-0002"),
            fact("2024-07-01", "2025-06-30", 200_000, "2025-08-15", "0002-25-0003", "10-K"),
            fact("2025-07-01", "2025-09-30", 40_000, "2025-11-01", "0002-25-0004"),
            fact("2025-07-01", "2025-12-31", 90_000, "2026-02-01", "0002-26-0001"),
        ]
        cover = [fact(None, "2026-01-25", 1_000_000, "2026-02-01", "0002-26-0001")]
        payload = companyfacts(entries, cover=cover)
        rows, _ = ld.build_pit(payload, [(date(2026, 2, 15), 11.0)], [NI])
        self.assertEqual(rows[0]["ttm_ni"], 220_000)
        self.assertEqual(rows[0]["known_at"], "2026-02-01")
        self.assertAlmostEqual(rows[0]["pe"], 50.0)


class PitTests(unittest.TestCase):
    def setUp(self):
        self.payload = full_payload()

    def build(self, payload=None, prices=None, tags=None, **kwargs):
        rows, summary = ld.build_pit(payload or self.payload, prices or PRICE_DAYS, tags or [NI], **kwargs)
        return {row["date"]: row for row in rows}, summary

    def test_every_price_date_is_paired_with_what_was_known_then(self):
        rows, summary = self.build()
        self.assertEqual(summary["price_dates"], 4)
        self.assertEqual(summary["ok"], 4)
        self.assertEqual(
            [(row["date"], row["ttm_ni"], row["shares"], row["known_at"]) for row in rows.values()],
            [
                ("2026-05-15", 420_000, 1_000_000, "2026-05-01"),
                ("2026-06-15", 440_000, 1_000_000, "2026-06-01"),
                ("2026-11-15", 570_000, 1_020_000, "2026-11-01"),
                ("2027-03-01", 700_000, 1_030_000, "2027-02-15"),
            ],
        )
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 50.0)
        self.assertAlmostEqual(rows["2026-06-15"]["pe"], 50.0)
        self.assertAlmostEqual(rows["2026-11-15"]["pe"], 41.1578947368421)
        self.assertAlmostEqual(rows["2027-03-01"]["pe"], 35.314285714285715)
        self.assertEqual(
            rows["2026-05-15"]["basis"],
            "ni=us-gaap:NetIncomeLoss;shares=dei-cover-page;pe=price*shares/ttm_ni",
        )
        self.assertEqual(summary["warnings"], [])

    def test_the_price_source_is_written_into_every_row(self):
        rows, summary = self.build(price_source="vendor-eastmoney-kline@sha256:ab12cd34")
        self.assertEqual(summary["price_source"], "vendor-eastmoney-kline@sha256:ab12cd34")
        self.assertEqual(
            rows["2026-05-15"]["basis"],
            "price=vendor-eastmoney-kline@sha256:ab12cd34;ni=us-gaap:NetIncomeLoss;shares=dei-cover-page;pe=price*shares/ttm_ni",
        )
        self.assertTrue(all(row["basis"].startswith("price=") for row in rows.values()))

    def test_a_price_source_that_would_break_the_basis_column_is_refused(self):
        for bad in ("a;b", "a b", "", "=x"):
            with self.subTest(bad):
                with self.assertRaises(ld.UsageError):
                    self.build(price_source=bad)

    def test_without_a_price_source_the_basis_is_unchanged(self):
        rows, summary = self.build()
        self.assertIsNone(summary["price_source"])
        self.assertNotIn("price=", rows["2026-05-15"]["basis"])

    def test_the_trailing_twelve_months_cross_the_fiscal_year(self):
        rows, _ = self.build()
        identifiers = rows["2026-05-15"]["fact_ids"].split(";")
        self.assertTrue(any("|2026-03-31|" in item for item in identifiers))
        self.assertTrue(any("|2025-06-30|" in item for item in identifiers))
        self.assertEqual(len(identifiers), 8)

    def test_a_restatement_cannot_change_an_earlier_date(self):
        rows, _ = self.build()
        before = rows["2026-05-15"]
        after = rows["2026-06-15"]
        self.assertEqual(before["ttm_ni"], 420_000)
        self.assertIn("us-gaap:NetIncomeLoss|2026-01-01|2026-03-31|2026-05-01|0001-26-0002", before["fact_ids"])
        self.assertNotIn("0001-26-0003", before["fact_ids"])
        self.assertEqual(after["ttm_ni"], 440_000)
        self.assertIn("us-gaap:NetIncomeLoss|2026-01-01|2026-03-31|2026-06-01|0001-26-0003", after["fact_ids"])

    def test_rebuilding_now_equals_rebuilding_then(self):
        cutoff = "2026-05-15"
        then = companyfacts(
            filed_on_or_before(NI_FACTS, cutoff),
            filed_on_or_before(DILUTED_FACTS, cutoff),
            filed_on_or_before(EPS_FACTS, cutoff),
            filed_on_or_before(COVER_FACTS, cutoff),
        )
        rows_now, _ = self.build(as_of=date(2026, 5, 15))
        rows_then, _ = self.build(payload=then)
        self.assertEqual(rows_now[cutoff], rows_then[cutoff])

    def test_fewer_than_four_quarters_is_missing(self):
        payload = companyfacts(
            [entry for entry in NI_FACTS if entry["start"] == "2026-01-01" and entry["end"] != "2026-12-31"],
            cover=COVER_FACTS,
        )
        rows, summary = self.build(payload=payload, prices=[(date(2026, 11, 15), 23.0)])
        row = rows["2026-11-15"]
        self.assertEqual(row["status"], "missing:ttm")
        self.assertIsNone(row["ttm_ni"])
        self.assertIsNone(row["pe"])
        self.assertEqual(row["shares"], 1_020_000)
        self.assertEqual(row["known_at"], "2026-11-01")
        self.assertEqual(summary["missing_ttm"], 1)

    def test_a_gap_in_the_chain_is_missing(self):
        payload = companyfacts(
            [entry for entry in NI_FACTS if entry["end"] != "2025-06-30"],
            cover=COVER_FACTS,
        )
        rows, _ = self.build(payload=payload, prices=[(date(2026, 5, 15), 21.0)])
        self.assertEqual(rows["2026-05-15"]["status"], "missing:ttm")

    def test_the_cover_page_count_is_the_market_cap_share_count(self):
        rows, _ = self.build()
        self.assertIn("shares=dei-cover-page", rows["2027-03-01"]["basis"])
        self.assertEqual(rows["2027-03-01"]["shares"], 1_030_000)

    def test_the_diluted_average_is_a_fallback_and_says_so(self):
        payload = companyfacts(NI_FACTS, DILUTED_FACTS)
        rows, _ = self.build(payload=payload, prices=[(date(2026, 5, 15), 21.0), (date(2027, 3, 1), 24.0)])
        self.assertIn("shares=weighted-average-diluted-fallback", rows["2026-05-15"]["basis"])
        self.assertEqual(rows["2026-05-15"]["shares"], 1_000_000)
        self.assertEqual(rows["2027-03-01"]["shares"], 1_015_000)
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 50.0)

    def test_no_share_count_anywhere_is_missing(self):
        rows, summary = self.build(payload=companyfacts(NI_FACTS), prices=[(date(2026, 5, 15), 21.0)])
        self.assertEqual(rows["2026-05-15"]["status"], "missing:shares")
        self.assertIsNone(rows["2026-05-15"]["pe"])
        self.assertEqual(rows["2026-05-15"]["ttm_ni"], 420_000)
        self.assertEqual(summary["missing_shares"], 1)

    def test_the_eps_method_sums_reported_quarterly_eps(self):
        rows, _ = self.build(pe_method="eps")
        self.assertAlmostEqual(rows["2026-05-15"]["ttm_eps"], 0.42)
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 50.0)
        self.assertAlmostEqual(rows["2026-06-15"]["ttm_eps"], 0.44)
        self.assertAlmostEqual(rows["2026-06-15"]["pe"], 50.0)
        self.assertAlmostEqual(rows["2027-03-01"]["ttm_eps"], 0.70)
        self.assertIn("pe=price/ttm_diluted_eps;eps=" + EPS, rows["2026-05-15"]["basis"])
        self.assertEqual(rows["2026-06-15"]["known_at"], "2026-06-01")

    def test_the_eps_method_does_not_need_net_income(self):
        payload = companyfacts(eps=EPS_FACTS, cover=COVER_FACTS)
        rows, _ = self.build(payload=payload, prices=[(date(2026, 5, 15), 21.0)], pe_method="eps")
        self.assertEqual(rows["2026-05-15"]["status"], "ok")
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 50.0)

    def test_the_eps_method_reports_missing_eps(self):
        payload = companyfacts(NI_FACTS, cover=COVER_FACTS)
        rows, summary = self.build(payload=payload, prices=[(date(2026, 5, 15), 21.0)], pe_method="eps")
        self.assertEqual(rows["2026-05-15"]["status"], "missing:eps")
        self.assertEqual(summary["missing_eps"], 1)

    def test_non_positive_earnings_has_no_multiple(self):
        entries = [entry for entry in NI_FACTS if entry["accn"] != "0001-26-0002"]
        entries.append(fact("2026-01-01", "2026-03-31", -500_000, "2026-05-01", "0001-26-0002"))
        rows, summary = self.build(payload=companyfacts(entries, cover=COVER_FACTS), prices=[(date(2026, 5, 15), 21.0)])
        row = rows["2026-05-15"]
        self.assertEqual(row["ttm_ni"], -180_000)
        self.assertEqual(row["status"], "non-positive-earnings")
        self.assertIsNone(row["pe"])
        self.assertEqual(summary["non_positive_earnings"], 1)

    def test_as_of_caps_the_series(self):
        rows, summary = self.build(as_of=date(2026, 6, 15))
        self.assertEqual(list(rows), ["2026-05-15", "2026-06-15"])
        self.assertEqual(summary["last_date"], "2026-06-15")
        self.assertEqual(summary["as_of"], "2026-06-15")
        with self.assertRaises(ld.UsageError):
            self.build(as_of=date(2026, 1, 1))

    def test_net_income_tags_are_tried_in_order(self):
        rows, _ = self.build(tags=["us-gaap:ProfitLoss", NI])
        self.assertIn("ni=us-gaap:NetIncomeLoss", rows["2026-05-15"]["basis"])
        rows, _ = self.build(tags=["us-gaap:ProfitLoss"])
        self.assertEqual(rows["2026-05-15"]["status"], "missing:ttm")

    def test_the_summary_counts_every_status(self):
        payload = companyfacts(
            [entry for entry in NI_FACTS if entry["start"] == "2026-01-01"],
            cover=COVER_FACTS,
        )
        _, summary = self.build(payload=payload)
        self.assertEqual(
            {key: summary[key] for key in ("price_dates", "ok", "missing_ttm", "missing_shares", "missing_eps")},
            {"price_dates": 4, "ok": 1, "missing_ttm": 3, "missing_shares": 0, "missing_eps": 0},
        )

    def test_profit_loss_with_minorities_is_flagged(self):
        payload = full_payload()
        payload["facts"]["us-gaap"]["ProfitLoss"] = {
            "units": {"USD": [dict(entry, val=entry["val"] + 5_000) for entry in NI_FACTS]}
        }
        payload["facts"]["us-gaap"]["NetIncomeLossAttributableToNoncontrollingInterest"] = {
            "units": {"USD": [fact("2025-01-01", "2025-12-31", 5_000, "2026-02-15", "0001-26-0001", "10-K")]}
        }
        rows, summary = self.build(payload=payload, tags=["us-gaap:ProfitLoss"])
        self.assertEqual(rows["2026-05-15"]["ttm_ni"], 425_000)
        self.assertEqual(len(summary["warnings"]), 1)
        self.assertIn("noncontrolling", summary["warnings"][0])

    def test_profit_loss_without_minorities_is_not_flagged(self):
        payload = full_payload()
        payload["facts"]["us-gaap"]["ProfitLoss"] = {"units": {"USD": list(NI_FACTS)}}
        _, summary = self.build(payload=payload, tags=["us-gaap:ProfitLoss"])
        self.assertEqual(summary["warnings"], [])

    def test_an_unknown_method_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.build(pe_method="forward")


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.payload = companyfacts(NI_FACTS, DILUTED_FACTS, SPLIT_EPS_FACTS, SPLIT_COVER)

    def build(self, payload=None, prices=None, **kwargs):
        rows, summary = ld.build_pit(payload or self.payload, prices or SPLIT_PRICE_DAYS, [NI], **kwargs)
        return {row["date"]: row for row in rows}, summary

    def test_a_row_before_the_split_is_untouched(self):
        rows, _ = self.build()
        self.assertEqual(rows["2026-05-15"]["shares"], 1_000_000)
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 500.0)
        self.assertNotIn("split-adjusted", rows["2026-05-15"]["basis"])

    def test_a_forward_split_restates_the_earlier_count_from_the_gap_onward(self):
        rows, _ = self.build()
        before = rows["2026-06-09"]
        after = rows["2026-06-10"]
        self.assertEqual(before["shares"], 1_000_000)
        self.assertAlmostEqual(before["pe"], 200.0 * 1_000_000 / 440_000)
        self.assertEqual(after["shares"], 10_000_000)
        self.assertAlmostEqual(after["pe"], before["pe"])
        self.assertEqual(after["status"], "ok")
        self.assertIn("split-adjusted=10@2026-06-10", after["basis"])
        self.assertIn("|split-adjusted/10", after["fact_ids"])
        # The row still says what was filed by its own date; the restatement is an event, not a filing.
        self.assertEqual(after["known_at"], "2026-06-01")

    def test_a_row_after_the_split_says_which_share_basis_it_is_on(self):
        rows, _ = self.build()
        self.assertNotIn("after-split", rows["2026-06-09"]["basis"])
        self.assertTrue(rows["2026-06-10"]["basis"].endswith("after-split=10@2026-06-10"))
        self.assertTrue(rows["2026-11-15"]["basis"].endswith("after-split=10@2026-06-10"))
        adjusted, _ = self.build(prices=ADJUSTED_PRICE_DAYS, price_basis="adjusted")
        self.assertNotIn("after-split", adjusted["2026-05-15"]["basis"])

    def test_the_count_filed_after_the_split_is_used_as_filed(self):
        rows, _ = self.build()
        self.assertEqual(rows["2026-11-15"]["shares"], 10_200_000)
        self.assertNotIn("split-adjusted", rows["2026-11-15"]["basis"])
        self.assertAlmostEqual(rows["2026-11-15"]["pe"], 23.0 * 10_200_000 / 570_000)
        self.assertNotIn("split-adjusted", rows["2027-03-01"]["basis"])

    def test_the_split_is_recorded_in_the_summary(self):
        _, summary = self.build()
        self.assertEqual(
            summary["splits"],
            [
                {
                    "date": "2026-06-10",
                    "ratio": 10.0,
                    "source": "price-gap",
                    "before": "2026-04-24",
                    "after": "2026-07-24",
                    "confirmed_at": "2026-08-01",
                    "price_factor": 0.1,
                }
            ],
        )
        self.assertEqual(summary["basis_unverified"], 0)
        self.assertEqual(summary["price_basis"], "unadjusted")
        self.assertEqual(summary["warnings"], [])

    def test_the_ratio_is_the_count_jump_snapped_to_a_simple_fraction(self):
        # The count jump is 10.1x because the filer issued shares; the split itself is ten for one.
        _, summary = self.build()
        self.assertEqual(summary["splits"][0]["ratio"], 10.0)
        self.assertEqual(ld.simple_ratio(9.855), 10.0)
        self.assertEqual(ld.simple_ratio(1.62), 1.6)
        self.assertEqual(ld.simple_ratio(0.101), 0.1)

    def test_a_count_jump_no_price_move_confirms_is_unverified(self):
        rows, summary = self.build(prices=ADJUSTED_PRICE_DAYS)
        for day in ("2026-05-15", "2026-06-09", "2026-06-10", "2026-06-15"):
            self.assertEqual(rows[day]["status"], "basis_unverified")
            self.assertIsNone(rows[day]["pe"])
            self.assertIsNone(rows[day]["ttm_eps"])
            self.assertIn("basis-unverified", rows[day]["basis"])
        self.assertEqual(rows["2026-05-15"]["shares"], 1_000_000)
        self.assertEqual(rows["2026-11-15"]["status"], "ok")
        self.assertEqual(summary["basis_unverified"], 4)
        self.assertEqual(summary["splits"], [])
        self.assertIn("no single-day price move matches it", summary["warnings"][0])

    def test_a_declared_split_is_used_as_given(self):
        rows, summary = self.build(prices=ADJUSTED_PRICE_DAYS, declared_splits=[(date(2026, 6, 10), 10.0)])
        self.assertEqual(rows["2026-06-09"]["shares"], 1_000_000)
        self.assertEqual(rows["2026-06-10"]["status"], "ok")
        self.assertEqual(rows["2026-06-10"]["shares"], 10_000_000)
        self.assertEqual(summary["splits"][0]["source"], "declared")
        self.assertEqual(summary["splits"][0]["ratio"], 10.0)
        self.assertEqual(summary["basis_unverified"], 0)
        self.assertEqual(summary["warnings"], [])

    def test_declaring_no_splits_turns_the_check_off(self):
        rows, summary = self.build(prices=ADJUSTED_PRICE_DAYS, declared_splits=[])
        self.assertEqual(rows["2026-06-10"]["status"], "ok")
        self.assertEqual(rows["2026-06-10"]["shares"], 1_000_000)
        self.assertEqual(summary["splits"], [])
        self.assertEqual(summary["warnings"], [])

    def test_the_eps_method_restates_earnings_filed_before_the_split(self):
        rows, _ = self.build(pe_method="eps")
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 500.0)
        self.assertAlmostEqual(rows["2026-06-09"]["ttm_eps"], 0.44)
        self.assertAlmostEqual(rows["2026-06-10"]["ttm_eps"], 0.044)
        self.assertAlmostEqual(rows["2026-06-10"]["pe"], rows["2026-06-09"]["pe"])
        self.assertIn("split-adjusted=10@2026-06-10", rows["2026-06-10"]["basis"])

    def test_a_year_to_date_difference_across_the_split_is_taken_on_one_basis(self):
        rows, _ = self.build(pe_method="eps")
        # Q2 2026 is H1 (0.025, filed after the split) less Q1 (0.12, filed before it, restated to 0.012).
        # The four quarters known on 2026-11-15 are Q4 2025 through Q3 2026, all on the post-split basis.
        self.assertAlmostEqual(rows["2026-11-15"]["ttm_eps"], 0.012 + 0.012 + 0.013 + 0.020)
        self.assertAlmostEqual(rows["2026-11-15"]["pe"], 23.0 / 0.057)
        self.assertAlmostEqual(rows["2027-03-01"]["ttm_eps"], 0.012 + 0.013 + 0.020 + 0.025)

    def test_the_eps_method_flags_rows_that_use_pre_jump_earnings(self):
        rows, summary = self.build(prices=ADJUSTED_PRICE_DAYS, pe_method="eps")
        self.assertEqual({row["status"] for row in rows.values()}, {"basis_unverified"})
        self.assertEqual(summary["basis_unverified"], 6)

    def test_a_reverse_split_is_detected(self):
        cover = [entry for entry in SPLIT_COVER if entry["filed"] < "2026-08-01"] + [
            fact(None, "2026-07-24", 101_000, "2026-08-01", "0001-26-0004"),
            fact(None, "2026-10-23", 102_000, "2026-11-01", "0001-26-0005"),
            fact(None, "2027-02-10", 103_000, "2027-02-15", "0001-27-0001", "10-K"),
        ]
        prices = [
            (date(2026, 5, 15), 21.0),
            (date(2026, 6, 9), 20.0),
            (date(2026, 6, 10), 200.0),
            (date(2026, 11, 15), 230.0),
        ]
        rows, summary = ld.build_pit(companyfacts(NI_FACTS, cover=cover), prices, [NI])
        rows = {row["date"]: row for row in rows}
        self.assertEqual(summary["splits"][0]["ratio"], 0.1)
        self.assertAlmostEqual(rows["2026-06-10"]["pe"], rows["2026-06-09"]["pe"])
        self.assertEqual(rows["2026-06-10"]["shares"], 100_000)
        self.assertEqual(rows["2026-11-15"]["shares"], 102_000)

    def test_a_price_move_of_a_different_size_does_not_confirm_a_jump(self):
        prices = [(date(2026, 6, 9), 200.0), (date(2026, 6, 10), 140.0)]
        window = (date(2026, 4, 24), date(2026, 8, 1))
        self.assertIsNone(ld.matching_price_gap(prices, 10.0, *window))
        self.assertIsNone(ld.matching_price_gap(prices, 1.6, *window))
        self.assertEqual(ld.matching_price_gap(prices, 1.45, *window), (date(2026, 6, 10), 0.7))

    def test_a_gap_outside_the_window_is_not_a_match(self):
        prices = [(date(2026, 4, 20), 200.0), (date(2026, 4, 21), 20.0)]
        self.assertIsNone(ld.matching_price_gap(prices, 10.0, date(2026, 4, 24), date(2026, 8, 1)))

    def test_a_split_confirmed_after_the_as_of_date_still_restates_the_rows(self):
        rows, summary = self.build(as_of=date(2026, 6, 15))
        self.assertEqual(rows["2026-06-10"]["status"], "ok")
        self.assertEqual(rows["2026-06-10"]["shares"], 10_000_000)
        self.assertEqual(rows["2026-06-10"]["known_at"], "2026-06-01")
        self.assertEqual(summary["splits"][0]["confirmed_at"], "2026-08-01")
        self.assertIn("after the last price date", summary["warnings"][0])

    def test_a_rebuild_from_a_snapshot_truncated_to_the_row_date_flags_instead_of_restating(self):
        cutoff = "2026-06-15"
        then = companyfacts(
            filed_on_or_before(NI_FACTS, cutoff),
            filed_on_or_before(DILUTED_FACTS, cutoff),
            filed_on_or_before(SPLIT_EPS_FACTS, cutoff),
            filed_on_or_before(SPLIT_COVER, cutoff),
        )
        rows, summary = self.build(payload=then)
        self.assertEqual(rows["2026-05-15"]["status"], "ok")
        self.assertEqual(rows["2026-06-10"]["status"], "basis_unverified")
        self.assertIsNone(rows["2026-06-10"]["pe"])
        self.assertEqual(summary["splits"], [])
        self.assertIn("the price fell to 0.1x on 2026-06-10", summary["warnings"][0])

    def test_adjusted_prices_are_paired_with_counts_restated_to_the_latest_basis(self):
        rows, summary = self.build(prices=ADJUSTED_PRICE_DAYS, price_basis="adjusted")
        self.assertEqual(rows["2026-05-15"]["shares"], 10_000_000)
        self.assertAlmostEqual(rows["2026-05-15"]["pe"], 21.0 * 10_000_000 / 420_000)
        self.assertEqual(rows["2026-11-15"]["shares"], 10_200_000)
        self.assertEqual(summary["splits"][0]["source"], "count-jump")
        self.assertEqual({row["status"] for row in rows.values()}, {"ok"})
        self.assertIn("adjusted prices are taken to be on the basis", summary["warnings"][0])

    def test_the_adjusted_mode_restates_eps_to_the_latest_basis(self):
        rows, _ = self.build(prices=ADJUSTED_PRICE_DAYS, price_basis="adjusted", pe_method="eps")
        self.assertAlmostEqual(rows["2026-06-09"]["ttm_eps"], 0.044)
        self.assertAlmostEqual(rows["2026-11-15"]["ttm_eps"], 0.057)

    def test_an_unknown_price_basis_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.build(price_basis="split-adjusted")

    def test_a_split_argument_is_parsed(self):
        self.assertEqual(ld.parse_split("2024-06-10:10"), (date(2024, 6, 10), 10.0))
        self.assertEqual(ld.parse_split("2024-06-10=10:1"), (date(2024, 6, 10), 10.0))
        self.assertEqual(ld.parse_split("2020-03-02=1:10"), (date(2020, 3, 2), 0.1))
        for bad in ("2024-06-10", "10-06-2024:2", "2024-06-10:0", "2024-06-10:-2", "2024-06-10=2:0", "2024-06-10:x"):
            with self.assertRaises(ld.UsageError):
                ld.parse_split(bad)


class PriceCsvTests(TempCase):
    def test_prices_are_sorted_and_deduplicated(self):
        path = self.write("prices.csv", "date,close\n2026-06-15,22\n2026-05-15,21\n2026-05-15,21.5\n")
        self.assertEqual(ld.read_prices(path), [(date(2026, 5, 15), 21.5), (date(2026, 6, 15), 22.0)])

    def test_a_price_file_without_a_close_column_is_refused(self):
        path = self.write("prices.csv", "date,adj_close\n2026-05-15,21\n")
        with self.assertRaises(ld.UsageError):
            ld.read_prices(path)

    def test_a_non_positive_close_is_refused(self):
        path = self.write("prices.csv", "date,close\n2026-05-15,0\n")
        with self.assertRaises(ld.UsageError):
            ld.read_prices(path)

    def test_an_empty_price_file_is_refused(self):
        path = self.write("prices.csv", "date,close\n")
        with self.assertRaises(ld.UsageError):
            ld.read_prices(path)


class PitCommandTests(TempCase):
    def setUp(self):
        super().setUp()
        self.facts = self.dir / "facts.json"
        self.facts.write_text(json.dumps(full_payload()), encoding="utf-8")
        self.prices = self.write("prices.csv", "date,close\n" + "".join(f"{day},{price}\n" for day, price in PRICES))

    def run_pit(self, *args):
        env = dict(os.environ)
        env.update({"HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "lens_data.py"), "pit", *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=self.dir,
        )

    def test_the_command_writes_the_band_chart_input(self):
        out = self.dir / "pit.csv"
        result = self.run_pit(
            "--facts", str(self.facts),
            "--prices", str(self.prices),
            "--ni-tag", NI,
            "--cik", "1",
            "--output", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["ok"], 4)
        self.assertEqual(summary["last_date"], "2027-03-01")
        self.assertEqual(summary["warnings"], [])
        self.assertEqual(result.stderr, "")
        with out.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(reader.fieldnames, ld.PIT_COLUMNS)
            rows = list(reader)
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["date"], "2026-05-15")
        self.assertEqual(rows[0]["price"], "21")
        self.assertEqual(rows[0]["ttm_ni"], "420000")
        self.assertEqual(rows[0]["shares"], "1000000")
        self.assertEqual(rows[0]["ttm_eps"], "0.42")
        self.assertEqual(rows[0]["pe"], "50")
        self.assertEqual(rows[0]["known_at"], "2026-05-01")
        self.assertEqual(rows[0]["status"], "ok")
        self.assertEqual(rows[2]["pe"], "41.15789474")

    def test_as_of_and_the_eps_method(self):
        out = self.dir / "pit.csv"
        result = self.run_pit(
            "--facts", str(self.facts),
            "--prices", str(self.prices),
            "--ni-tag", NI,
            "--as-of", "2026-06-15",
            "--pe-method", "eps",
            "--output", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["price_dates"], 2)
        with out.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[1]["ttm_eps"], "0.44")
        self.assertEqual(rows[1]["pe"], "50")

    def test_the_price_source_reaches_the_summary_and_the_rows(self):
        out = self.dir / "pit.csv"
        result = self.run_pit(
            "--facts", str(self.facts),
            "--prices", str(self.prices),
            "--ni-tag", NI,
            "--price-source", "vendor-eastmoney-kline@sha256:ab12cd34",
            "--output", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["price_source"], "vendor-eastmoney-kline@sha256:ab12cd34")
        with out.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(all(row["basis"].startswith("price=vendor-eastmoney-kline@sha256:ab12cd34;") for row in rows))

    def test_usage_errors_exit_two(self):
        out = str(self.dir / "pit.csv")
        base = ["--facts", str(self.facts), "--prices", str(self.prices), "--output", out]
        cases = {
            "tag without taxonomy": base + ["--ni-tag", "NetIncomeLoss"],
            "bad as-of": base + ["--ni-tag", NI, "--as-of", "2026/06/15"],
            "wrong cik": base + ["--ni-tag", NI, "--cik", "2"],
            "price source with a semicolon": base + ["--ni-tag", NI, "--price-source", "a;b"],
        }
        for name, args in cases.items():
            with self.subTest(name):
                result = self.run_pit(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(ld.TOOL, result.stderr)
                self.assertFalse((self.dir / "pit.csv").exists())

    def test_an_unknown_tag_is_a_missing_series_not_an_error(self):
        out = self.dir / "pit.csv"
        result = self.run_pit(
            "--facts", str(self.facts),
            "--prices", str(self.prices),
            "--ni-tag", "us-gaap:NoSuchTag",
            "--output", str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["ok"], 0)
        self.assertEqual(summary["missing_ttm"], 4)
        with out.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual({row["status"] for row in rows}, {"missing:ttm"})
        self.assertEqual(rows[0]["pe"], "")

    def test_files_that_are_not_what_they_claim_to_be_exit_two(self):
        out = str(self.dir / "pit.csv")
        broken = self.write("broken.json", "{not json")
        not_facts = self.write("other.json", json.dumps({"cik": 1, "data": []}))
        no_close = self.write("no_close.csv", "date,adj_close\n2026-05-15,21\n")
        cases = {
            "invalid json": ["--facts", str(broken), "--prices", str(self.prices)],
            "not a companyfacts payload": ["--facts", str(not_facts), "--prices", str(self.prices)],
            "price file without close": ["--facts", str(self.facts), "--prices", str(no_close)],
        }
        for name, args in cases.items():
            with self.subTest(name):
                result = self.run_pit(*args, "--ni-tag", NI, "--output", out)
                self.assertEqual(result.returncode, 2, result.stderr)


class SplitCommandTests(TempCase):
    def setUp(self):
        super().setUp()
        self.facts = self.dir / "facts.json"
        self.facts.write_text(
            json.dumps(companyfacts(NI_FACTS, DILUTED_FACTS, SPLIT_EPS_FACTS, SPLIT_COVER)), encoding="utf-8"
        )
        self.prices = self.write(
            "prices.csv", "date,close\n" + "".join(f"{day},{price}\n" for day, price in SPLIT_PRICES)
        )
        self.adjusted = self.write(
            "adjusted.csv", "date,close\n" + "".join(f"{day},{price}\n" for day, price in ADJUSTED_PRICES)
        )
        self.out = self.dir / "pit.csv"

    def run_split(self, prices, *args):
        env = dict(os.environ)
        env.update({"HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "lens_data.py"), "pit",
             "--facts", str(self.facts),
             "--prices", str(prices),
             "--ni-tag", NI,
             "--output", str(self.out),
             *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=self.dir,
        )

    def rows(self):
        with self.out.open(newline="", encoding="utf-8") as handle:
            return {row["date"]: row for row in csv.DictReader(handle)}

    def test_the_command_restates_a_confirmed_split(self):
        result = self.run_split(self.prices)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["splits"][0]["date"], "2026-06-10")
        self.assertEqual(summary["splits"][0]["ratio"], 10.0)
        self.assertEqual(summary["basis_unverified"], 0)
        rows = self.rows()
        self.assertEqual(rows["2026-06-09"]["shares"], "1000000")
        self.assertEqual(rows["2026-06-10"]["shares"], "10000000")
        self.assertEqual(rows["2026-06-10"]["status"], "ok")

    def test_adjusted_prices_without_a_declared_split_are_unverified(self):
        result = self.run_split(self.adjusted)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["splits"], [])
        self.assertEqual(summary["basis_unverified"], 4)
        self.assertIn("basis_unverified", result.stderr)
        rows = self.rows()
        self.assertEqual(rows["2026-06-10"]["status"], "basis_unverified")
        self.assertEqual(rows["2026-06-10"]["pe"], "")
        self.assertEqual(rows["2026-11-15"]["status"], "ok")

    def test_a_declared_split_replaces_detection(self):
        result = self.run_split(self.adjusted, "--splits", "2026-06-10=10:1")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["splits"][0]["source"], "declared")
        self.assertEqual(summary["basis_unverified"], 0)
        self.assertEqual(self.rows()["2026-06-10"]["shares"], "10000000")

    def test_the_adjusted_price_basis_restates_every_count(self):
        result = self.run_split(self.adjusted, "--price-basis", "adjusted")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["price_basis"], "adjusted")
        self.assertEqual(summary["splits"][0]["source"], "count-jump")
        rows = self.rows()
        self.assertEqual(rows["2026-05-15"]["shares"], "10000000")
        self.assertEqual(rows["2026-11-15"]["shares"], "10200000")

    def test_declaring_no_splits_is_accepted(self):
        result = self.run_split(self.adjusted, "--splits", "none")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["splits"], [])
        self.assertEqual(summary["basis_unverified"], 0)

    def test_a_malformed_split_argument_is_a_usage_error(self):
        for bad in ("June 2024", "2024-06-10:0"):
            result = self.run_split(self.prices, "--splits", bad)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("--splits", result.stderr)
        result = self.run_split(self.prices, "--splits", "none", "--splits", "2026-06-10:10")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("cannot be combined", result.stderr)


class BandInputTests(TempCase):
    def read(self, path, **kwargs):
        with contextlib.redirect_stderr(io.StringIO()):
            return pc.read_rows(path, **kwargs)

    def test_date_and_pe_is_read_as_before(self):
        path = self.write("pe.csv", "date,pe\n2026-01-03,20\n2026-01-02,18\n2026-01-05,-4\n")
        points, info = self.read(path)
        self.assertEqual([(p.day.isoformat(), p.pe) for p in points], [("2026-01-02", 18.0), ("2026-01-03", 20.0)])
        self.assertEqual(info, {"mode": "pe", "skipped": 1, "lookahead": 0, "not_ok": 0})

    def test_market_cap_over_profit(self):
        path = self.write("cap.csv", "date,market_cap,ttm_net_profit\n2026-01-02,1000,50\n")
        points, info = self.read(path)
        self.assertEqual(info["mode"], "ratio")
        self.assertAlmostEqual(points[0].pe, 20.0)

    def test_price_over_eps_drops_a_look_ahead_row(self):
        path = self.write(
            "price.csv",
            "date,price,ttm_eps,published_at\n2026-05-15,21,0.42,2026-05-01\n2026-05-14,21,0.42,2026-05-15\n",
        )
        points, info = self.read(path)
        self.assertEqual(info["mode"], "price")
        self.assertEqual(info["lookahead"], 1)
        self.assertEqual([p.day.isoformat() for p in points], ["2026-05-15"])
        self.assertAlmostEqual(points[0].pe, 50.0)
        self.assertEqual(points[0].published, date(2026, 5, 1))

    def test_known_at_with_net_income_and_shares(self):
        path = self.write("pit.csv", "date,price,ttm_ni,shares,known_at\n2026-05-15,21,420000,1000000,2026-05-01\n")
        points, info = self.read(path)
        self.assertEqual(info["mode"], "price")
        self.assertAlmostEqual(points[0].pe, 50.0)
        self.assertAlmostEqual(points[0].eps, 0.42)

    def test_a_row_whose_status_is_not_ok_is_skipped(self):
        path = self.write(
            "pit.csv",
            "date,price,ttm_eps,known_at,status\n2026-05-15,21,0.42,2026-05-01,ok\n2026-05-14,21,,2026-05-01,missing:ttm\n",
        )
        points, info = self.read(path)
        self.assertEqual(info["not_ok"], 1)
        self.assertEqual(info["skipped"], 0)
        self.assertEqual(len(points), 1)

    def test_an_unusable_header_is_refused(self):
        for name, text in {
            "close.csv": "date,close\n2026-01-02,10\n",
            "no_knowledge.csv": "date,price,ttm_eps\n2026-01-02,10,0.5\n",
        }.items():
            with self.subTest(name):
                with self.assertRaises(SystemExit):
                    self.read(self.write(name, text))

    def test_the_knowledge_date_is_checked_even_with_a_pe_column(self):
        path = self.write(
            "both.csv",
            "date,pe,price,ttm_eps,published_at\n"
            "2026-05-15,50,21,0.42,2026-05-01\n"
            "2026-05-14,50,21,0.42,2026-05-15\n"
            "2026-05-13,48,,,\n",
        )
        points, info = self.read(path)
        self.assertEqual(info["mode"], "pe")
        self.assertEqual(info["lookahead"], 1)
        self.assertEqual([p.day.isoformat() for p in points], ["2026-05-13", "2026-05-15"])
        self.assertEqual((points[0].price, points[0].eps, points[0].published), (None, None, None))
        self.assertEqual((points[1].price, points[1].eps, points[1].published), (21.0, 0.42, date(2026, 5, 1)))

    def test_a_look_ahead_series_that_is_all_look_ahead_is_refused(self):
        path = self.write("price.csv", "date,price,ttm_eps,published_at\n2026-05-14,21,0.42,2026-05-15\n")
        with self.assertRaises(SystemExit):
            self.read(path)


class DiagnosticsTests(unittest.TestCase):
    def args(self, **overrides):
        defaults = {"window": 100, "min_obs": 20, "method": "percentile", "lower": 20.0, "upper": 80.0, "k": 1.0}
        defaults.update(overrides)
        return argparse.Namespace(**defaults)

    def series(self, values):
        first = date(2024, 1, 1)
        points = [pc.Point(first + timedelta(days=index), float(value)) for index, value in enumerate(values)]
        args = self.args()
        return points, pc.build_band(points, args.window, args.min_obs, args.method, args.lower, args.upper, args.k)

    def diagnose(self, values, **overrides):
        points, band = self.series(values)
        info = {"mode": "pe", "skipped": 0, "lookahead": 0, "not_ok": 0}
        return pc.diagnostics(band, points, self.args(**overrides), info)

    def test_effective_sample_counts_distinct_values_in_the_window(self):
        result = self.diagnose([10 + (index % 3) for index in range(60)])
        self.assertEqual(result["window_observations"], 60)
        self.assertEqual(result["effective_sample"], 3)

    def test_the_window_is_capped_at_the_requested_length(self):
        result = self.diagnose([20 + index for index in range(150)])
        self.assertEqual(result["window_observations"], 100)
        self.assertEqual(result["effective_sample"], 100)

    def test_a_pinned_edge_is_reported(self):
        result = self.diagnose([100.0] * 120 + [50.0] * 80)
        self.assertTrue(result["pinned_segment"])
        self.assertEqual(result["pinned_threshold"], 20)
        self.assertEqual(result["longest_constant_run"]["observations"], 180)
        self.assertEqual(result["longest_constant_run"]["value"], 100.0)
        self.assertEqual(result["longest_constant_run"]["start"], "2024-01-20")
        self.assertEqual(result["longest_constant_run"]["end"], "2024-07-17")

    def test_a_moving_edge_is_not_pinned(self):
        result = self.diagnose([20 + index * 0.5 for index in range(300)])
        self.assertFalse(result["pinned_segment"])
        self.assertEqual(result["longest_constant_run"]["observations"], 1)

    def test_an_oscillating_series_pins_its_edge_for_a_while(self):
        values = [30 + 8 * math.sin(index / 9.0) + (index % 17) * 0.37 for index in range(300)]
        result = self.diagnose(values)
        self.assertEqual(result["effective_sample"], 100)
        self.assertGreater(result["longest_constant_run"]["observations"], 20)

    def test_the_band_width_percentile_is_reported(self):
        result = self.diagnose([20 + index for index in range(150)])
        self.assertIsNotNone(result["band_width"])
        self.assertGreaterEqual(result["band_width_percentile"], 0.0)
        self.assertLessEqual(result["band_width_percentile"], 100.0)

    def test_the_decomposition_adds_up(self):
        first = pc.Point(date(2026, 1, 1), 40.0, price=20.0, eps=0.5)
        last = pc.Point(date(2026, 12, 1), 50.0, price=30.0, eps=0.6)
        result = pc.decompose(first, last)
        self.assertAlmostEqual(result["residual"], 0.0, places=9)
        self.assertAlmostEqual(result["price_change_pct"], 50.0)
        self.assertAlmostEqual(result["eps_change_pct"], 20.0)
        self.assertAlmostEqual(result["pe_change_pct"], 25.0)
        self.assertEqual(result["dominant"], "multiple")

    def test_the_decomposition_names_the_dominant_side(self):
        day = date(2026, 1, 1)
        earnings = pc.decompose(pc.Point(day, 40.0, 20.0, 0.5), pc.Point(day, 40.0, 24.0, 0.6))
        self.assertEqual(earnings["dominant"], "earnings")
        multiple = pc.decompose(pc.Point(day, 40.0, 20.0, 0.5), pc.Point(day, 60.0, 30.0, 0.5))
        self.assertEqual(multiple["dominant"], "multiple")
        mixed = pc.decompose(pc.Point(day, 40.0, 20.0, 0.5), pc.Point(day, 48.0, 28.8, 0.6))
        self.assertEqual(mixed["dominant"], "mixed")
        self.assertAlmostEqual(mixed["residual"], 0.0, places=9)

    def test_a_split_between_the_two_ends_makes_the_stored_decomposition_inconsistent(self):
        first = pc.Point(date(2026, 1, 1), 40.0, price=200.0, eps=5.0, basis="pe=price*shares/ttm_ni")
        last = pc.Point(
            date(2026, 12, 1),
            50.0,
            price=30.0,
            eps=0.6,
            basis="pe=price*shares/ttm_ni;after-split=10@2026-06-10",
        )
        result = pc.decompose(first, last)
        # The identity holds on the stored values, and the bases still differ.
        self.assertAlmostEqual(result["residual"], 0.0, places=9)
        self.assertFalse(result["consistent"])
        self.assertEqual(result["basis_ratio"], 10.0)
        self.assertEqual(result["dominant"], "inconsistent")
        restated = result["restated"]
        self.assertAlmostEqual(restated["price_change_pct"], 50.0)
        self.assertAlmostEqual(restated["eps_change_pct"], 20.0)
        self.assertAlmostEqual(restated["pe_change_pct"], 25.0)
        self.assertAlmostEqual(restated["residual"], 0.0, places=9)
        self.assertEqual(restated["dominant"], "multiple")

    def test_two_ends_on_one_share_basis_are_consistent(self):
        basis = "pe=price*shares/ttm_ni;after-split=10@2026-06-10"
        first = pc.Point(date(2026, 1, 1), 40.0, price=20.0, eps=0.5, basis=basis)
        last = pc.Point(date(2026, 12, 1), 50.0, price=30.0, eps=0.6, basis=basis)
        result = pc.decompose(first, last)
        self.assertTrue(result["consistent"])
        self.assertIsNone(result["basis_ratio"])
        self.assertNotIn("restated", result)
        self.assertEqual(result["dominant"], "multiple")

    def test_the_decomposition_needs_price_and_earnings(self):
        day = date(2026, 1, 1)
        self.assertIsNone(pc.decompose(pc.Point(day, 40.0), pc.Point(day, 50.0)))

    def test_a_series_without_prices_has_no_decomposition(self):
        self.assertIsNone(self.diagnose([20 + index for index in range(60)])["eps_pe_decomposition"])


class BandChartSplitTests(TempCase):
    def test_a_split_inside_the_window_is_reported_and_restated(self):
        rows = ["date,pe,price,ttm_eps,known_at,basis"]
        for index in range(40):
            day = (date(2026, 1, 1) + timedelta(days=index)).isoformat()
            if index < 20:
                rows.append(f"{day},40,200,5.0,{day},pe=price*shares/ttm_ni")
            else:
                rows.append(f"{day},40,20,0.5,{day},pe=price*shares/ttm_ni;after-split=10@2026-01-21")
        source = self.write("pit.csv", "\n".join(rows) + "\n")
        diagnostics_path = self.dir / "diagnostics.json"
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
            code = pc.main(
                [
                    "--input", str(source),
                    "--output", str(self.dir / "band.svg"),
                    "--window", "30",
                    "--min-obs", "10",
                    "--diagnostics", str(diagnostics_path),
                ]
            )
        self.assertEqual(code, 0, errors.getvalue())
        self.assertIn("a split falls between 2026-01-11 and 2026-02-09", errors.getvalue())
        result = json.loads(diagnostics_path.read_text(encoding="utf-8"))["eps_pe_decomposition"]
        self.assertFalse(result["consistent"])
        self.assertEqual(result["basis_ratio"], 10.0)
        self.assertEqual(result["dominant"], "inconsistent")
        self.assertAlmostEqual(result["restated"]["price_change_pct"], 0.0)
        self.assertAlmostEqual(result["restated"]["eps_change_pct"], 0.0)
        self.assertEqual(result["restated"]["dominant"], "mixed")


class BandChartTests(TempCase):
    def run_chart(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return pc.main([str(arg) for arg in args])

    def test_the_latest_point_carries_no_value_label(self):
        svg_path = self.dir / "band.svg"
        summary_path = self.dir / "summary.json"
        diagnostics_path = self.dir / "diagnostics.json"
        code = self.run_chart(
            "--input", ROOT / "examples" / "data" / "chain-nvda-band.csv",
            "--output", svg_path,
            "--summary-json", summary_path,
            "--diagnostics", diagnostics_path,
        )
        self.assertEqual(code, 0)
        svg = svg_path.read_text(encoding="utf-8")
        result = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertNotIn(f"PE {result['pe']:.2f}", svg)
        self.assertIsNone(re.search(r">PE \d+\.\d+", svg))
        self.assertEqual(len(re.findall(r"<circle ", svg)), 1)
        self.assertIn("latest window 750 obs", svg)
        self.assertEqual(result["input_mode"], "pe")
        self.assertEqual(result["window_observations"], 750)
        self.assertEqual(result["observations"], 1255)
        self.assertIsNone(result["normalized"])
        report = json.loads(diagnostics_path.read_text(encoding="utf-8"))
        self.assertEqual(report["window_observations"], 750)
        self.assertEqual(report["effective_sample"], 745)
        self.assertTrue(report["pinned_segment"])
        self.assertEqual(report["lookahead_rows"], 0)
        self.assertEqual(report["not_ok_rows"], 0)
        # The tracked series carries price and earnings as well as `pe`, so the decomposition
        # is reported; its window spans the split-basis switch in the price column, so only
        # the log identity is asserted here. The state card restates the window start.
        self.assertAlmostEqual(report["eps_pe_decomposition"]["residual"], 0.0, places=9)

    def test_a_normalized_series_is_drawn_and_reported(self):
        reported = self.write("pe.csv", "date,pe\n2026-01-02,20\n2026-01-03,21\n2026-01-04,22\n")
        normalized = self.write("norm.csv", "date,pe\n2026-01-02,25\n2026-01-03,26\n2026-01-04,27\n")
        svg_path = self.dir / "band.svg"
        summary_path = self.dir / "summary.json"
        code = self.run_chart(
            "--input", reported,
            "--normalized-input", normalized,
            "--output", svg_path,
            "--summary-json", summary_path,
            "--window", 2,
            "--min-obs", 2,
        )
        self.assertEqual(code, 0)
        result = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(result["normalized"]["pe"], 27.0)
        self.assertEqual(result["normalized"]["gap_vs_reported"], 5.0)
        self.assertEqual(result["normalized"]["percentile_gap"], 0.0)
        self.assertIn("PE on normalized earnings", svg_path.read_text(encoding="utf-8"))

    def test_a_normalized_series_must_share_the_dates(self):
        reported = self.write("pe.csv", "date,pe\n2026-01-02,20\n2026-01-03,21\n")
        normalized = self.write("norm.csv", "date,pe\n2026-01-02,25\n")
        with self.assertRaises(SystemExit):
            self.run_chart(
                "--input", reported,
                "--normalized-input", normalized,
                "--output", self.dir / "band.svg",
            )

    def test_the_pit_output_feeds_the_band_chart(self):
        rows, _ = ld.build_pit(full_payload(), PRICE_DAYS, [NI])
        path = self.dir / "pit.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=ld.PIT_COLUMNS, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({key: ("" if row[key] is None else ld.format_number(row[key])) for key in ld.PIT_COLUMNS})
        with contextlib.redirect_stderr(io.StringIO()):
            points, info = pc.read_rows(path)
        self.assertEqual(info["mode"], "pe")
        self.assertEqual((info["lookahead"], info["not_ok"], info["skipped"]), (0, 0, 0))
        self.assertEqual(len(points), 4)
        for point, row in zip(points, rows):
            self.assertAlmostEqual(point.pe, row["pe"], places=6)
            self.assertAlmostEqual(point.price, row["price"])
            self.assertAlmostEqual(point.eps, row["ttm_eps"], places=9)
        self.assertEqual([point.published.isoformat() for point in points], [row["known_at"] for row in rows])

    def test_a_pit_output_with_a_missing_row_reports_it(self):
        payload = companyfacts([entry for entry in NI_FACTS if entry["start"] == "2026-01-01"], cover=COVER_FACTS)
        rows, _ = ld.build_pit(payload, PRICE_DAYS, [NI])
        path = self.dir / "pit.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=ld.PIT_COLUMNS, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({key: ("" if row[key] is None else ld.format_number(row[key])) for key in ld.PIT_COLUMNS})
        with contextlib.redirect_stderr(io.StringIO()):
            points, info = pc.read_rows(path)
        self.assertEqual(info["not_ok"], 3)
        self.assertEqual(info["skipped"], 0)
        self.assertEqual(len(points), 1)


if __name__ == "__main__":
    unittest.main()
