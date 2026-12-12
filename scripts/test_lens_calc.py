#!/usr/bin/env python3
"""Tests for scripts/lens_calc.py. Standard library only, no network.

Every expected number is arithmetic a reader can check by hand, or a case the method
files state in words (the 8 percent ROIC / 30x multiple that the value-driver identity
cannot support, the highest defensible P/E of 1 / r, the 100 to 80 normalization bridge).
The command-line tests run the tool as a subprocess.
"""

import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import lens_calc as lc  # noqa: E402
import pe_band_chart as pc  # noqa: E402

EXAMPLE_SERIES = ROOT / "examples" / "data" / "chain-nvda-band.csv"

PASS = {"non_recurring": True, "non_cash": True, "not_maintenance": True}


def line(label, amount, treatment, tests=PASS, source="10-K 2025, note 4", **extra):
    return {"label": label, "amount": amount, "treatment": treatment, "tests": tests, "source": source, **extra}


def components(**overrides):
    base = {
        "rf": {"low": 0.038, "base": 0.042, "high": 0.046, "source": "US Treasury 10-year, 2026-11-24"},
        "erp": {
            "low": 0.040,
            "base": 0.045,
            "high": 0.050,
            "source": "implied ERP from index earnings yield, 2026-11-24",
            "family": "implied",
        },
        "beta": {"low": 0.9, "base": 1.2, "high": 1.5, "source": "peer median unlevered beta, relevered"},
        "cost_of_debt": {"low": 0.05, "base": 0.06, "high": 0.07, "source": "traded debt yield, 2026-11-24"},
        "tax_rate": {"base": 0.25, "source": "marginal federal and state"},
        "equity_weight": {"base": 0.8, "source": "market values at target structure"},
        "debt_weight": {"base": 0.2, "source": "market values at target structure"},
    }
    base.update(overrides)
    return base


def days(count):
    first = date(2024, 1, 1)
    return [(first + timedelta(days=index)).isoformat() for index in range(count)]


class BridgeTests(unittest.TestCase):
    def test_the_bridge_applies_only_items_that_pass_the_three_tests(self):
        result = lc.ttm_bridge(
            100,
            [
                line("one-off asset gain", 15, "deduct"),
                line("stock-based compensation", 10, "deduct", {"non_recurring": False, "non_cash": True, "not_maintenance": False}),
                line("excess R&D capitalisation", 5, "add"),
            ],
        )
        self.assertEqual(result["reported"], 100)
        self.assertEqual(result["normalized"], 90)
        self.assertEqual(result["change"], -10)
        self.assertEqual(result["grade"], "Clean")
        self.assertEqual([row["applied"] for row in result["lines"]], [True, False, True])
        self.assertEqual([row["effect"] for row in result["lines"]], [-15, 0, 5])
        self.assertEqual(result["material_lines"], 2)

    def test_an_item_that_fails_a_test_stays_in_earnings(self):
        result = lc.ttm_bridge(100, [line("recurring restructuring", 30, "add", {"non_recurring": False, "non_cash": True, "not_maintenance": True})])
        self.assertEqual(result["normalized"], 100)
        self.assertFalse(result["lines"][0]["passes"])
        self.assertEqual(result["grade"], "Clean")

    def test_an_unassessed_test_makes_the_bridge_unverified(self):
        result = lc.ttm_bridge(100, [line("one-off gain", 20, "deduct", {"non_recurring": True, "non_cash": None, "not_maintenance": True})])
        self.assertEqual(result["normalized"], 100)
        self.assertEqual(result["grade"], "Unverified")
        self.assertIn("one-off gain", result["grade_reason"])

    def test_a_cycle_peak_without_a_mid_cycle_estimate_is_unverified(self):
        self.assertEqual(lc.ttm_bridge(100, [], cycle_position="peak")["grade"], "Unverified")
        self.assertEqual(lc.ttm_bridge(100, [], cycle_position="trough")["grade"], "Unverified")
        self.assertEqual(lc.ttm_bridge(100, [], cycle_position="peak", mid_cycle_estimate=True)["grade"], "Clean")
        self.assertEqual(lc.ttm_bridge(100, [], cycle_position="mid")["grade"], "Clean")

    def test_an_estimated_or_judgmental_adjustment_is_watch(self):
        estimated = lc.ttm_bridge(100, [line("one-off charge", 20, "add", estimated=True)])
        self.assertEqual((estimated["normalized"], estimated["grade"]), (120, "Watch"))
        judgmental = lc.ttm_bridge(100, [line("excess R&D", 8, "add", judgmental=True)])
        self.assertEqual((judgmental["normalized"], judgmental["grade"]), (108, "Watch"))

    def test_a_material_line_without_a_source_is_unverified(self):
        result = lc.ttm_bridge(100, [line("one-off gain", 20, "deduct", source="")])
        self.assertEqual(result["grade"], "Unverified")
        self.assertEqual(result["normalized"], 80)
        small = lc.ttm_bridge(100, [line("rounding", 4, "deduct", source="")])
        self.assertEqual(small["grade"], "Clean")

    def test_materiality_is_a_share_of_reported_net_income(self):
        self.assertEqual(lc.ttm_bridge(100, [])["materiality"], 5)
        self.assertEqual(lc.ttm_bridge(100, [], threshold=0.10)["materiality"], 10)
        self.assertEqual(lc.ttm_bridge(-50, [])["materiality"], 2.5)
        result = lc.ttm_bridge(100, [line("small item", 4, "deduct")])
        self.assertFalse(result["lines"][0]["material"])

    def test_a_loss_still_builds_a_bridge(self):
        result = lc.ttm_bridge(-50, [line("one-off gain", 20, "deduct")])
        self.assertEqual(result["normalized"], -70)
        self.assertEqual(result["grade"], "Clean")

    def test_bad_lines_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, [line("negative", -5, "deduct")])
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, [line("direction", 5, "remove")])
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, [line("verdict", 5, "deduct", {"non_recurring": "yes", "non_cash": True, "not_maintenance": True})])
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, "not a list")
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, [], cycle_position="bottom")
        with self.assertRaises(lc.CalcError):
            lc.ttm_bridge(100, [], threshold=5)


class WaccTests(unittest.TestCase):
    def test_low_base_and_high_wacc_are_known_answers(self):
        result = lc.wacc_build(components())
        self.assertEqual(result["status"], "ok")
        self.assertAlmostEqual(result["low"], 0.0667, places=10)
        self.assertAlmostEqual(result["base"], 0.0858, places=10)
        self.assertAlmostEqual(result["high"], 0.1073, places=10)
        self.assertAlmostEqual(result["cost_of_equity"]["base"], 0.096, places=10)
        self.assertAlmostEqual(result["after_tax_cost_of_debt"]["base"], 0.045, places=10)

    def test_the_low_point_uses_the_low_inputs_and_the_high_point_the_high_inputs(self):
        result = lc.wacc_build(components())
        self.assertLess(result["low"], result["base"])
        self.assertLess(result["base"], result["high"])
        self.assertTrue(all(result["checks"]["above_after_tax_debt"].values()))
        self.assertTrue(all(result["checks"]["at_or_below_cost_of_equity"].values()))
        self.assertEqual(result["warnings"], [])
        self.assertIsNone(result["conviction_bound"])

    def test_country_risk_and_size_premium_enter_the_cost_of_equity(self):
        result = lc.wacc_build(
            components(
                crp={"base": 0.010, "source": "sovereign spread, 2026-11-24"},
                size_premium={"base": 0.005, "source": "small-cap decile, 2026"},
            )
        )
        self.assertAlmostEqual(result["cost_of_equity"]["base"], 0.111, places=10)
        self.assertAlmostEqual(result["base"], 0.0978, places=10)
        self.assertEqual(len(result["component_table"]), 9)

    def test_the_component_table_carries_every_source(self):
        table = lc.wacc_build(components())["component_table"]
        self.assertEqual([row["component"] for row in table][:7], ["rf", "erp", "beta", "cost_of_debt", "tax_rate", "equity_weight", "debt_weight"])
        self.assertTrue(all(row["source"] for row in table))
        self.assertEqual(table[0]["as_of"], None)

    def test_a_component_without_a_source_is_not_solvable(self):
        data = components()
        data["beta"] = {**data["beta"], "source": ""}
        result = lc.wacc_build(data)
        self.assertEqual(result["status"], "not solvable")
        self.assertEqual(result["missing"], ["beta"])
        self.assertIsNone(result["base"])
        self.assertIsNone(result["low"])
        self.assertIsNone(result["high"])

    def test_an_unnamed_erp_family_is_not_solvable(self):
        data = components()
        data["erp"] = {key: value for key, value in data["erp"].items() if key != "family"}
        result = lc.wacc_build(data)
        self.assertEqual(result["status"], "not solvable")
        self.assertEqual(result["missing"], ["erp.family"])
        self.assertIsNone(result["base"])

    def test_an_unknown_erp_family_is_not_solvable(self):
        data = components()
        data["erp"] = {**data["erp"], "family": "vibes"}
        self.assertEqual(lc.wacc_build(data)["status"], "not solvable")

    def test_an_estimated_component_bounds_conviction_at_medium(self):
        data = components()
        data["beta"] = {**data["beta"], "estimated": True}
        self.assertEqual(lc.wacc_build(data)["conviction_bound"], "medium")

    def test_an_all_equity_structure_gives_the_cost_of_equity(self):
        data = components()
        data["equity_weight"] = {"base": 1.0, "source": "no debt"}
        data["debt_weight"] = {"base": 0.0, "source": "no debt"}
        result = lc.wacc_build(data)
        self.assertAlmostEqual(result["base"], 0.096, places=10)
        self.assertTrue(result["checks"]["at_or_below_cost_of_equity"]["base"])

    def test_bad_components_are_refused(self):
        data = components()
        data["equity_weight"] = {"base": 0.7, "source": "market values"}
        with self.assertRaises(lc.CalcError):
            lc.wacc_build(data)
        with self.assertRaises(lc.CalcError):
            lc.wacc_build(components(rf={"low": 3.8, "base": 4.2, "high": 4.6, "source": "percent, not decimal"}))
        with self.assertRaises(lc.CalcError):
            lc.wacc_build(components(beta={"low": 0.9, "base": 1.2, "source": "no high point"}))
        missing = components()
        del missing["cost_of_debt"]
        with self.assertRaises(lc.CalcError):
            lc.wacc_build(missing)
        with self.assertRaises(lc.CalcError):
            lc.wacc_build([1, 2, 3])


class SpreadTests(unittest.TestCase):
    def test_the_required_spread_is_beta_times_erp_less_growth(self):
        self.assertAlmostEqual(lc.required_spread(1.2, 0.05), 0.06, places=12)
        self.assertAlmostEqual(lc.required_spread(1.2, 0.05, 0.02), 0.04, places=12)

    def test_the_breakeven_growth_is_where_the_earnings_yield_covers_the_spread(self):
        result = lc.breakeven_g(0.06, 0.0288, 1.2, 0.05)
        self.assertAlmostEqual(result["spread"], 0.0312, places=12)
        self.assertAlmostEqual(result["required_spread_at_zero_growth"], 0.06, places=12)
        self.assertAlmostEqual(result["breakeven_g"], 0.0288, places=12)
        self.assertIn("2.88 percent", result["statement"])

    def test_a_yield_that_already_covers_the_spread_needs_no_growth(self):
        result = lc.breakeven_g(0.08, 0.02, 1.0, 0.05)
        self.assertAlmostEqual(result["breakeven_g"], -0.01, places=12)
        self.assertIn("already covers", result["statement"])

    def test_a_negative_real_yield_raises_the_breakeven_growth(self):
        result = lc.breakeven_g(0.05, -0.005, 1.0, 0.045)
        self.assertAlmostEqual(result["spread"], 0.055, places=12)
        self.assertAlmostEqual(result["breakeven_g"], -0.01, places=12)

    def test_rates_written_as_percents_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.required_spread(1.2, 5)
        with self.assertRaises(lc.CalcError):
            lc.breakeven_g(6, 2.88, 1.2, 5)


class BoundsTests(unittest.TestCase):
    def test_reinvestment_and_roiic_cap_growth(self):
        result = lc.g_bounds(0.40, 0.15)
        self.assertEqual(result["status"], "ok")
        self.assertAlmostEqual(result["reinvestment_cap"], 0.06, places=12)
        self.assertIsNone(result["perpetuity_cap"])
        self.assertAlmostEqual(result["max_g"], 0.06, places=12)
        self.assertEqual(result["binding"], "reinvestment")

    def test_a_perpetuity_is_also_capped_by_long_run_real_gdp_growth(self):
        result = lc.g_bounds(0.40, 0.15, perpetual=True, long_run_real_gdp_growth=0.025)
        self.assertAlmostEqual(result["max_g"], 0.025, places=12)
        self.assertEqual(result["binding"], "perpetuity")
        wide = lc.g_bounds(0.40, 0.15, perpetual=True, long_run_real_gdp_growth=0.08)
        self.assertAlmostEqual(wide["max_g"], 0.06, places=12)
        self.assertEqual(wide["binding"], "reinvestment")

    def test_a_perpetuity_without_the_gdp_cap_is_incomplete(self):
        result = lc.g_bounds(0.40, 0.15, perpetual=True)
        self.assertEqual(result["status"], "incomplete")
        self.assertIsNone(result["max_g"])
        self.assertIsNone(result["binding"])

    def test_a_negative_roiic_means_growth_must_be_negative(self):
        result = lc.g_bounds(0.5, -0.02)
        self.assertAlmostEqual(result["max_g"], -0.01, places=12)


class ReverseDcfTests(unittest.TestCase):
    def test_a_one_year_forecast_has_a_closed_form_answer(self):
        # PV = NOPAT * (1 + g) / r when reinvestment is zero and terminal growth is zero.
        result = lc.reverse_dcf(1200, 100, 0.10, 1, 0.0, 0.0)
        self.assertEqual(result["status"], "solved")
        self.assertAlmostEqual(result["implied_nopat_cagr"], 0.20, places=9)
        self.assertAlmostEqual(result["terminal_nopat"], 120, places=6)
        self.assertAlmostEqual(result["no_growth_ev"], 1000, places=12)
        self.assertAlmostEqual(result["growth_value"], 200, places=12)
        self.assertAlmostEqual(result["growth_value_share"], 200 / 1200, places=12)
        self.assertIn("already exists", result["growth_share_read"])

    def test_reinvestment_lowers_the_value_at_the_same_growth(self):
        # PV = NOPAT * (1 + g) * ((1 - RR) + 1 / r) / (1 + r); RR = 25 percent gives 1075 at g = 10 percent.
        result = lc.reverse_dcf(1075, 100, 0.10, 1, 0.0, 0.25)
        self.assertAlmostEqual(result["implied_nopat_cagr"], 0.10, places=9)

    def test_a_long_forecast_reproduces_the_value_driver_perpetuity(self):
        # NOPAT * (1 + g) * (1 - g / ROIC) / (r - g) = 100 * 1.05 * (2/3) / 0.04 = 1750.
        result = lc.reverse_dcf(1750, 100, 0.09, 50, 0.05, 1 / 3, terminal_roic=0.15)
        self.assertEqual(result["status"], "solved")
        self.assertAlmostEqual(result["implied_nopat_cagr"], 0.05, places=9)
        self.assertAlmostEqual(result["growth_value_share"], (1750 - 100 / 0.09) / 1750, places=12)
        self.assertIn("normal growth company", result["growth_share_read"])

    def test_the_horizon_does_not_change_a_constant_growth_path(self):
        result = lc.reverse_dcf(1750, 100, 0.09, 10, 0.05, 1 / 3, terminal_roic=0.15, roiic=0.15)
        self.assertAlmostEqual(result["implied_nopat_cagr"], 0.05, places=9)
        self.assertAlmostEqual(result["terminal_nopat"], 100 * 1.05**10, places=6)
        self.assertAlmostEqual(result["terminal_reinvestment_rate"], 1 / 3, places=12)
        self.assertAlmostEqual(result["required_reinvestment_rate"], 1 / 3, places=9)
        self.assertFalse(result["above_wacc"])

    def test_the_growth_share_bands_follow_the_method(self):
        reads = [lc.reverse_dcf(ev, 100, 0.09, 10, 0.03, 0.3)["growth_share_read"] for ev in (1400, 2500, 4500, 9000)]
        self.assertIn("already exists", reads[0])
        self.assertIn("normal growth company", reads[1])
        self.assertIn("growth path", reads[2])
        self.assertIn("almost irrelevant", reads[3])

    def test_a_higher_enterprise_value_needs_more_growth(self):
        implied = [lc.reverse_dcf(ev, 100, 0.09, 10, 0.03, 0.3)["implied_nopat_cagr"] for ev in (1500, 2000, 3000)]
        self.assertLess(implied[0], implied[1])
        self.assertLess(implied[1], implied[2])

    def test_a_value_below_the_no_growth_value_implies_a_decline(self):
        result = lc.reverse_dcf(900, 100, 0.09, 10, 0.05, 1 / 3, terminal_roic=0.15)
        self.assertEqual(result["status"], "solved")
        self.assertLess(result["implied_nopat_cagr"], 0)
        self.assertLess(result["growth_value"], 0)
        self.assertTrue(any("decline" in warning for warning in result["warnings"]))

    def test_growth_the_reinvestment_cannot_fund_is_not_solvable(self):
        result = lc.reverse_dcf(1750, 100, 0.09, 50, 0.05, 0.20, terminal_roic=0.15, roiic=0.15)
        self.assertEqual(result["status"], "not solvable")
        self.assertIsNone(result["implied_nopat_cagr"])
        self.assertAlmostEqual(result["infeasible_root"], 0.0423497267760677, places=9)
        self.assertIn("28.23 percent", result["reason"])
        # PV = NOPAT * (1 + g) * ((1 - RR) + 1 / r) / (1 + r); RR = 40 percent gives 1011.818... at g = 5 percent.
        funded = lc.reverse_dcf(100 * 1.05 * 10.6 / 1.1, 100, 0.10, 1, 0.0, 0.40, roiic=0.15)
        self.assertEqual(funded["status"], "solved")
        self.assertAlmostEqual(funded["implied_nopat_cagr"], 0.05, places=9)
        self.assertAlmostEqual(funded["required_reinvestment_rate"], 1 / 3, places=9)

    def test_terminal_growth_at_or_above_the_discount_rate_is_not_solvable(self):
        result = lc.reverse_dcf(1750, 100, 0.09, 10, 0.09, 0.3)
        self.assertEqual(result["status"], "not solvable")
        self.assertIn("terminal growth", result["reason"])
        self.assertIsNone(result["implied_nopat_cagr"])

    def test_terminal_reinvestment_above_one_hundred_percent_is_not_solvable(self):
        result = lc.reverse_dcf(1750, 100, 0.09, 10, 0.06, 0.3, terminal_roic=0.05)
        self.assertEqual(result["status"], "not solvable")
        self.assertIn("100 percent", result["reason"])

    def test_an_enterprise_value_beyond_the_searched_range_is_not_solvable(self):
        result = lc.reverse_dcf(1e300, 100, 0.10, 1, 0.0, 0.0)
        self.assertEqual(result["status"], "not solvable")
        self.assertIn("no growth rate", result["reason"])

    def test_an_implausible_growth_is_flagged_not_hidden(self):
        result = lc.reverse_dcf(1e12, 100, 0.09, 10, 0.05, 1 / 3, terminal_roic=0.15)
        self.assertEqual(result["status"], "solved")
        self.assertTrue(result["above_wacc"])
        self.assertTrue(any("at or above the discount rate" in warning for warning in result["warnings"]))

    def test_bad_inputs_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.reverse_dcf(1200, 100, 0.0, 1, 0.0, 0.0)
        with self.assertRaises(lc.CalcError):
            lc.reverse_dcf(1200, 100, 9, 1, 0.0, 0.0)
        with self.assertRaises(lc.CalcError):
            lc.reverse_dcf(0, 100, 0.10, 1, 0.0, 0.0)
        for years in (0, 2.5, True, 201):
            with self.assertRaises(lc.CalcError):
                lc.reverse_dcf(1200, 100, 0.10, years, 0.0, 0.0)
        with self.assertRaises(lc.CalcError):
            lc.reverse_dcf(1200, 100, 0.10, 1, 0.0, 1.0)
        with self.assertRaises(lc.CalcError):
            lc.reverse_dcf(1200, 100, 0.10, 1, 0.0, 0.0, terminal_roic=0.0)


class ValueDriverTests(unittest.TestCase):
    def test_thirty_times_at_fifteen_percent_roic_implies_about_seven_percent_growth(self):
        result = lc.value_driver_pe(0.09, 0.15, pe=30)
        self.assertEqual(result["status"], "solved")
        self.assertAlmostEqual(result["g"], 0.07285714285714284, places=12)
        self.assertAlmostEqual(result["pe"], 30, places=12)
        self.assertIsNone(result["max_defensible_pe"])
        self.assertTrue(result["checks"]["g_below_r"])
        self.assertTrue(result["checks"]["g_within_reinvestment"])

    def test_thirty_times_at_eight_percent_roic_is_not_solvable(self):
        result = lc.value_driver_pe(0.09, 0.08, pe=30)
        self.assertEqual(result["status"], "not solvable")
        self.assertIsNone(result["pe"])
        self.assertIsNone(result["g"])
        self.assertAlmostEqual(result["infeasible_root"], 0.09714285714285713, places=12)
        self.assertAlmostEqual(result["max_defensible_pe"], 1 / 0.09, places=12)
        self.assertFalse(result["checks"]["g_below_r"])
        self.assertFalse(result["checks"]["reinvestment_within_nopat"])
        self.assertIn("9.71 percent", result["reason"])
        self.assertIn("above the 9.00 percent discount rate", result["reason"])

    def test_the_highest_defensible_multiple_below_the_cost_of_capital_is_one_over_r(self):
        result = lc.value_driver_pe(0.09, 0.08, g=0.0)
        self.assertEqual(result["status"], "solved")
        self.assertAlmostEqual(result["pe"], 1 / 0.09, places=12)
        self.assertAlmostEqual(result["max_defensible_pe"], 1 / 0.09, places=12)

    def test_the_multiple_at_a_given_growth_is_the_identity(self):
        result = lc.value_driver_pe(0.09, 0.15, g=0.05)
        self.assertAlmostEqual(result["pe"], (1 - 0.05 / 0.15) / (0.09 - 0.05), places=12)
        self.assertAlmostEqual(result["pe"], 16.666666666666668, places=12)
        self.assertAlmostEqual(result["reinvestment_rate"], 1 / 3, places=12)

    def test_the_two_directions_round_trip(self):
        forward = lc.value_driver_pe(0.09, 0.15, g=0.05)
        back = lc.value_driver_pe(0.09, 0.15, pe=forward["pe"])
        self.assertAlmostEqual(back["g"], 0.05, places=12)

    def test_a_multiple_between_one_over_r_and_one_over_roic_implies_a_decline(self):
        result = lc.value_driver_pe(0.09, 0.08, pe=12)
        self.assertEqual(result["status"], "solved")
        self.assertAlmostEqual(result["g"], -0.16, places=12)
        self.assertTrue(result["implies_decline"])
        self.assertAlmostEqual(result["max_defensible_pe"], 1 / 0.09, places=12)

    def test_a_multiple_equal_to_one_over_roic_does_not_solve(self):
        result = lc.value_driver_pe(0.09, 0.125, pe=8)
        self.assertEqual(result["status"], "not solvable")
        self.assertIsNone(result["g"])

    def test_growth_at_or_above_the_discount_rate_is_not_solvable(self):
        self.assertEqual(lc.value_driver_pe(0.09, 0.15, g=0.09)["status"], "not solvable")
        above = lc.value_driver_pe(0.09, 0.15, g=0.10)
        self.assertEqual(above["status"], "not solvable")
        self.assertFalse(above["checks"]["g_below_r"])
        self.assertIsNone(above["pe"])

    def test_roic_equal_to_the_discount_rate_supports_only_one_over_r(self):
        result = lc.value_driver_pe(0.09, 0.09, pe=20)
        self.assertEqual(result["status"], "not solvable")
        self.assertAlmostEqual(result["max_defensible_pe"], 1 / 0.09, places=12)
        self.assertAlmostEqual(lc.value_driver_pe(0.09, 0.09, g=0.04)["pe"], 1 / 0.09, places=12)

    def test_growth_beyond_what_the_reinvestment_earns_is_not_solvable(self):
        result = lc.value_driver_pe(0.09, 0.15, pe=30, reinvestment_rate=0.20, roiic=0.15)
        self.assertEqual(result["status"], "not solvable")
        self.assertAlmostEqual(result["infeasible_root"], 0.07285714285714284, places=12)
        self.assertFalse(result["checks"]["g_within_reinvestment"])
        funded = lc.value_driver_pe(0.09, 0.15, pe=30, reinvestment_rate=0.50, roiic=0.15)
        self.assertEqual(funded["status"], "solved")

    def test_bad_inputs_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(0.0, 0.15, pe=30)
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(0.09, 0.0, pe=30)
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(9, 15, pe=30)
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(0.09, 0.15)
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(0.09, 0.15, pe=30, g=0.05)
        with self.assertRaises(lc.CalcError):
            lc.value_driver_pe(0.09, 0.15, pe=0)


class BandTests(unittest.TestCase):
    def band(self, values, **overrides):
        options = {"window": 100, "min_obs": 20, "method": "percentile", "lower": 20.0, "upper": 80.0, "k": 1.0}
        options.update(overrides)
        return lc.rolling_band(days(len(values)), [float(value) for value in values], **options)

    def test_the_percentiles_of_one_to_one_hundred_are_known(self):
        result = self.band(range(1, 101), window=100, min_obs=100)
        last = result["band"][-1]
        self.assertAlmostEqual(last["lower"], 20.8, places=9)
        self.assertAlmostEqual(last["middle"], 50.5, places=9)
        self.assertAlmostEqual(last["upper"], 80.2, places=9)
        self.assertAlmostEqual(last["percentile"], 100.0, places=9)

    def test_a_constant_series_has_no_width(self):
        result = self.band([10] * 50, window=20, min_obs=10)
        last = result["band"][-1]
        self.assertEqual((last["lower"], last["middle"], last["upper"]), (10.0, 10.0, 10.0))
        self.assertEqual(result["diagnostics"]["effective_sample"], 1)
        self.assertEqual(result["diagnostics"]["band_width"], 0.0)

    def test_the_band_starts_after_the_minimum_observations(self):
        result = self.band(range(1, 51), window=50, min_obs=20)
        self.assertIsNone(result["band"][18]["middle"])
        self.assertIsNotNone(result["band"][19]["middle"])
        self.assertEqual(result["diagnostics"]["window_observations"], 50)

    def test_no_future_value_enters_a_date(self):
        result = self.band([10] * 60 + [100], window=20, min_obs=20)
        self.assertEqual(result["band"][59]["upper"], 10.0)
        self.assertEqual(result["band"][60]["upper"], 10.0)
        self.assertEqual(result["band"][60]["value"], 100.0)
        self.assertAlmostEqual(result["band"][60]["percentile"], 100.0, places=9)

    def test_the_window_expands_then_rolls(self):
        result = self.band(range(1, 151), window=100, min_obs=20)
        self.assertAlmostEqual(result["band"][99]["middle"], 50.5, places=9)
        self.assertAlmostEqual(result["band"][149]["middle"], 100.5, places=9)

    def test_the_mean_method_uses_k_standard_deviations(self):
        result = self.band([1, 2, 3, 4, 5], window=5, min_obs=5, method="mean", k=1.0)
        last = result["band"][-1]
        self.assertAlmostEqual(last["middle"], 3.0, places=12)
        self.assertAlmostEqual(last["lower"], 3.0 - math.sqrt(2.5), places=12)
        self.assertAlmostEqual(last["upper"], 3.0 + math.sqrt(2.5), places=12)
        wide = self.band([1, 2, 3, 4, 5], window=5, min_obs=5, method="mean", k=2.0)
        self.assertAlmostEqual(wide["band"][-1]["upper"], 3.0 + 2 * math.sqrt(2.5), places=12)

    def test_the_effective_sample_counts_distinct_values_in_the_window(self):
        result = self.band([10 + (index % 3) for index in range(60)])
        self.assertEqual(result["diagnostics"]["window_observations"], 60)
        self.assertEqual(result["diagnostics"]["effective_sample"], 3)
        capped = self.band([20 + index for index in range(150)])
        self.assertEqual(capped["diagnostics"]["window_observations"], 100)
        self.assertEqual(capped["diagnostics"]["effective_sample"], 100)

    def test_a_pinned_edge_is_reported(self):
        result = self.band([100.0] * 120 + [50.0] * 80)
        diagnostics = result["diagnostics"]
        self.assertTrue(diagnostics["pinned_segment"])
        self.assertEqual(diagnostics["pinned_threshold"], 20)
        self.assertEqual(diagnostics["longest_constant_run"]["observations"], 180)
        self.assertEqual(diagnostics["longest_constant_run"]["value"], 100.0)
        self.assertEqual(diagnostics["longest_constant_run"]["start"], "2024-01-20")
        self.assertEqual(diagnostics["longest_constant_run"]["end"], "2024-07-17")

    def test_a_moving_edge_is_not_pinned(self):
        result = self.band([20 + index * 0.5 for index in range(300)])
        self.assertFalse(result["diagnostics"]["pinned_segment"])
        self.assertEqual(result["diagnostics"]["longest_constant_run"]["observations"], 1)

    def test_the_band_width_percentile_is_a_percent(self):
        result = self.band([20 + index for index in range(150)])
        diagnostics = result["diagnostics"]
        self.assertIsNotNone(diagnostics["band_width"])
        self.assertGreaterEqual(diagnostics["band_width_percentile"], 0.0)
        self.assertLessEqual(diagnostics["band_width_percentile"], 100.0)

    def test_the_percentile_function_interpolates(self):
        self.assertAlmostEqual(lc.percentile([1, 2, 3, 4], 50), 2.5, places=12)
        self.assertAlmostEqual(lc.percentile([1, 2, 3, 4], 20), 1.6, places=12)
        self.assertAlmostEqual(lc.percentile([7], 80), 7.0, places=12)
        with self.assertRaises(lc.CalcError):
            lc.percentile([], 50)

    def test_the_longest_constant_run_skips_gaps(self):
        dates = days(7)
        run = lc.longest_constant_run(dates, [1, 1, 2, 2, 2, None, 3])
        self.assertEqual(run, {"observations": 3, "start": dates[2], "end": dates[4], "value": 2})
        self.assertIsNone(lc.longest_constant_run(dates, [None] * 7))

    def test_bad_band_inputs_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.rolling_band(days(3), [1, 2])
        with self.assertRaises(lc.CalcError):
            lc.rolling_band([], [])
        with self.assertRaises(lc.CalcError):
            self.band([1, 2, 3], window=1, min_obs=1)
        with self.assertRaises(lc.CalcError):
            self.band([1, 2, 3], window=2, min_obs=3)
        with self.assertRaises(lc.CalcError):
            self.band([1, 2, 3], method="median")
        with self.assertRaises(lc.CalcError):
            self.band([1, 2, 3], lower=80.0, upper=20.0)
        with self.assertRaises(lc.CalcError):
            self.band([1, 2, 3], method="mean", k=0)
        with self.assertRaises(lc.CalcError):
            lc.rolling_band(days(2), [1, "x"])

    def test_the_chart_and_the_calculator_agree_on_the_tracked_example(self):
        points, info = pc.read_rows(EXAMPLE_SERIES)
        chart_band = pc.build_band(points, 750, 250, "percentile", 20.0, 80.0, 1.0)
        result = lc.rolling_band(
            [point.day.isoformat() for point in points],
            [point.pe for point in points],
            window=750,
            min_obs=250,
        )
        self.assertEqual(len(result["band"]), len(chart_band))
        for row, point in zip(result["band"], chart_band):
            self.assertEqual(row["date"], point.day.isoformat())
            self.assertEqual(row["lower"], point.lower)
            self.assertEqual(row["middle"], point.middle)
            self.assertEqual(row["upper"], point.upper)
            self.assertEqual(row["percentile"], point.percentile)
        chart_diagnostics = pc.diagnostics(
            chart_band, points, pc.argparse.Namespace(window=750, min_obs=250, method="percentile", lower=20.0, upper=80.0, k=1.0), info
        )
        for key, value in result["diagnostics"].items():
            self.assertEqual(value, chart_diagnostics[key], key)
        self.assertEqual(result["diagnostics"]["effective_sample"], 745)
        self.assertTrue(result["diagnostics"]["pinned_segment"])
        self.assertAlmostEqual(result["band"][-1]["value"], 43.55465344, places=6)


class DecompositionTests(unittest.TestCase):
    def test_the_decomposition_adds_up(self):
        result = lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.6, 50.0)
        self.assertAlmostEqual(result["price_change_pct"], 50.0)
        self.assertAlmostEqual(result["eps_change_pct"], 20.0)
        self.assertAlmostEqual(result["pe_change_pct"], 25.0)
        self.assertAlmostEqual(result["residual"], 0.0, places=9)
        self.assertEqual(result["dominant"], "multiple")

    def test_the_dominant_side_is_named(self):
        self.assertEqual(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 24.0, 0.6, 40.0)["dominant"], "earnings")
        self.assertEqual(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.5, 60.0)["dominant"], "multiple")
        self.assertEqual(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 28.8, 0.6, 48.0)["dominant"], "mixed")

    def test_a_consistent_decomposition_says_so(self):
        result = lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.6, 50.0)
        self.assertTrue(result["consistent"])
        self.assertIsNone(result["implied_ratio"])

    def test_a_rounded_multiple_is_still_consistent(self):
        self.assertTrue(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.6, 50.2)["consistent"])
        self.assertFalse(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.6, 51.0)["consistent"])

    def test_a_split_between_the_two_ends_is_named_as_an_implied_ratio(self):
        # A ten-for-one split after the start: the end price is restated and the end EPS and PE are not.
        result = lc.eps_pe_decomposition(20.0, 0.5, 40.0, 3.0, 0.6, 50.0)
        self.assertFalse(result["consistent"])
        self.assertAlmostEqual(result["implied_ratio"], 0.1)
        self.assertEqual(result["dominant"], "inconsistent")

    def test_a_multiple_that_is_not_price_over_earnings_leaves_a_residual(self):
        result = lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, 0.6, 40.0)
        self.assertAlmostEqual(result["residual"], math.log(1.5) - math.log(1.2), places=9)
        self.assertFalse(result["consistent"])
        self.assertAlmostEqual(result["implied_ratio"], 1.25)
        self.assertEqual(result["dominant"], "inconsistent")

    def test_missing_or_non_positive_inputs_give_no_decomposition(self):
        self.assertIsNone(lc.eps_pe_decomposition(None, 0.5, 40.0, 30.0, 0.6, 50.0))
        self.assertIsNone(lc.eps_pe_decomposition(20.0, 0.0, 40.0, 30.0, 0.6, 50.0))
        self.assertIsNone(lc.eps_pe_decomposition(20.0, 0.5, 40.0, 30.0, -0.6, 50.0))


class ConsistencyTests(unittest.TestCase):
    def test_more_than_one_point_apart_is_an_alert(self):
        result = lc.t2_t3_consistency(0.040, 0.055, erp_family_t2="implied", erp_family_t3="implied")
        self.assertTrue(result["comparable"])
        self.assertAlmostEqual(result["difference_pp"], -1.5, places=9)
        self.assertTrue(result["alert"])

    def test_one_point_or_less_is_not_an_alert(self):
        result = lc.t2_t3_consistency(0.040, 0.050, erp_family_t2="implied", erp_family_t3="implied")
        self.assertAlmostEqual(result["difference_pp"], -1.0, places=9)
        self.assertFalse(result["alert"])
        self.assertEqual(lc.t2_t3_consistency(0.040, 0.050, erp_family_t2="implied", erp_family_t3="implied", tolerance_pp=0.5)["alert"], True)

    def test_a_nominal_rate_is_converted_to_real_before_the_comparison(self):
        result = lc.t2_t3_consistency(
            0.040, 0.055, basis_t2="real", basis_t3="nominal", inflation=0.025, erp_family_t2="implied", erp_family_t3="implied"
        )
        self.assertTrue(result["comparable"])
        self.assertAlmostEqual(result["g_t3_real"], 1.055 / 1.025 - 1, places=12)
        self.assertAlmostEqual(result["difference_pp"], (0.040 - (1.055 / 1.025 - 1)) * 100, places=9)
        self.assertTrue(result["alert"])

    def test_two_bases_without_inflation_are_not_comparable(self):
        result = lc.t2_t3_consistency(0.040, 0.055, basis_t2="real", basis_t3="nominal", erp_family_t2="implied", erp_family_t3="implied")
        self.assertFalse(result["comparable"])
        self.assertFalse(result["alert"])
        self.assertIsNone(result["difference_pp"])
        self.assertTrue(any("inflation" in reason for reason in result["reasons"]))

    def test_two_erp_families_are_not_comparable(self):
        result = lc.t2_t3_consistency(0.040, 0.055, erp_family_t2="implied", erp_family_t3="historical")
        self.assertFalse(result["comparable"])
        self.assertTrue(any("ERP" in reason for reason in result["reasons"]))
        self.assertFalse(lc.t2_t3_consistency(0.040, 0.055)["comparable"])

    def test_eps_and_nopat_growth_are_comparable_only_when_leverage_and_tax_are_stable(self):
        unstated = lc.t2_t3_consistency(0.040, 0.055, erp_family_t2="implied", erp_family_t3="implied", earnings_t2="eps", earnings_t3="nopat")
        self.assertFalse(unstated["comparable"])
        stated = lc.t2_t3_consistency(
            0.040, 0.055, erp_family_t2="implied", erp_family_t3="implied", earnings_t2="eps", earnings_t3="nopat", stable_leverage_and_tax=True
        )
        self.assertTrue(stated["comparable"])
        self.assertTrue(stated["alert"])

    def test_bad_inputs_are_refused(self):
        with self.assertRaises(lc.CalcError):
            lc.t2_t3_consistency(4, 5.5, erp_family_t2="implied", erp_family_t3="implied")
        with self.assertRaises(lc.CalcError):
            lc.t2_t3_consistency(0.04, 0.055, basis_t3="mixed", erp_family_t2="implied", erp_family_t3="implied")
        with self.assertRaises(lc.CalcError):
            lc.t2_t3_consistency(0.04, 0.055, erp_family_t2="guessed", erp_family_t3="implied")
        with self.assertRaises(lc.CalcError):
            lc.t2_t3_consistency(0.04, 0.055, earnings_t3="ebitda", erp_family_t2="implied", erp_family_t3="implied")
        with self.assertRaises(lc.CalcError):
            lc.t2_t3_consistency(0.04, 0.055, erp_family_t2="implied", erp_family_t3="implied", tolerance_pp=-1)


class CommandCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_calc(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "lens_calc.py"), *(str(arg) for arg in args)],
            capture_output=True,
            text=True,
        )

    def write_json(self, name, data):
        path = self.dir / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def ok(self, *args):
        result = self.run_calc(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)


class CommandTests(CommandCase):
    def test_the_value_driver_command_prints_json(self):
        result = self.ok("value-driver", "--r", 0.09, "--roic", 0.08, "--pe", 30)
        self.assertEqual(result["unit"], "decimal")
        self.assertEqual(result["status"], "not solvable")
        self.assertAlmostEqual(result["max_defensible_pe"], 1 / 0.09, places=12)
        self.assertIsNone(result["pe"])

    def test_a_rate_written_as_a_percent_is_a_usage_error(self):
        result = self.run_calc("value-driver", "--r", 9, "--roic", 8, "--pe", 30)
        self.assertEqual(result.returncode, 2)
        self.assertIn("decimal", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_the_value_driver_command_solves_for_a_multiple(self):
        result = self.ok("value-driver", "--r", 0.09, "--roic", 0.15, "--g", 0.05)
        self.assertAlmostEqual(result["pe"], 16.666666666666668, places=12)

    def test_the_wacc_command_builds_from_a_json_file(self):
        result = self.ok("wacc", "--input", self.write_json("wacc.json", components()))
        self.assertAlmostEqual(result["low"], 0.0667, places=10)
        self.assertAlmostEqual(result["base"], 0.0858, places=10)
        self.assertAlmostEqual(result["high"], 0.1073, places=10)

    def test_the_wacc_command_reports_a_missing_source_without_numbers(self):
        data = components()
        data["erp"] = {**data["erp"], "source": ""}
        result = self.ok("wacc", "--input", self.write_json("wacc.json", data))
        self.assertEqual(result["status"], "not solvable")
        self.assertIsNone(result["base"])

    def test_the_bridge_command_normalizes_from_a_json_file(self):
        path = self.write_json(
            "bridge.json",
            {
                "reported": 100,
                "lines": [
                    line("one-off asset gain", 15, "deduct"),
                    line("stock-based compensation", 10, "deduct", {"non_recurring": False, "non_cash": True, "not_maintenance": False}),
                    line("excess R&D capitalisation", 5, "add"),
                ],
            },
        )
        result = self.ok("bridge", "--input", path)
        self.assertEqual(result["normalized"], 90)
        self.assertEqual(result["grade"], "Clean")

    def test_the_reverse_dcf_command_solves_from_flags(self):
        result = self.ok(
            "reverse-dcf", "--ev", 1200, "--nopat", 100, "--wacc", 0.10, "--years", 1, "--terminal-growth", 0.0, "--reinvestment-rate", 0.0
        )
        self.assertAlmostEqual(result["implied_nopat_cagr"], 0.20, places=9)
        with_roiic = self.ok(
            "reverse-dcf", "--ev", 1750, "--nopat", 100, "--wacc", 0.09, "--years", 50, "--terminal-growth", 0.05,
            "--reinvestment-rate", 0.20, "--terminal-roic", 0.15, "--roiic", 0.15,
        )
        self.assertEqual(with_roiic["status"], "not solvable")

    def test_the_spread_and_breakeven_commands(self):
        spread = self.ok("spread", "--beta", 1.2, "--erp", 0.05, "--g", 0.02)
        self.assertAlmostEqual(spread["required_spread"], 0.04, places=12)
        breakeven = self.ok("breakeven", "--earnings-yield", 0.06, "--real-yield", 0.0288, "--beta", 1.2, "--erp", 0.05)
        self.assertAlmostEqual(breakeven["breakeven_g"], 0.0288, places=12)

    def test_the_g_bounds_command(self):
        plain = self.ok("g-bounds", "--reinvestment-rate", 0.40, "--roiic", 0.15)
        self.assertAlmostEqual(plain["max_g"], 0.06, places=12)
        incomplete = self.ok("g-bounds", "--reinvestment-rate", 0.40, "--roiic", 0.15, "--perpetual")
        self.assertEqual(incomplete["status"], "incomplete")
        perpetual = self.ok("g-bounds", "--reinvestment-rate", 0.40, "--roiic", 0.15, "--perpetual", "--gdp-growth", 0.025)
        self.assertEqual(perpetual["binding"], "perpetuity")

    def test_the_band_command_reads_the_tracked_example(self):
        table = self.dir / "band.csv"
        result = self.ok("band", "--input", EXAMPLE_SERIES, "--table-output", table)
        self.assertEqual(result["observations"], 1255)
        self.assertAlmostEqual(result["latest"]["value"], 43.55465344, places=6)
        self.assertEqual(result["diagnostics"]["effective_sample"], 745)
        self.assertTrue(result["diagnostics"]["pinned_segment"])
        self.assertEqual(result["table_output"], str(table))
        with table.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1255)
        self.assertEqual(rows[0]["lower"], "")
        self.assertEqual(rows[-1]["date"], result["latest"]["date"])

    def test_the_band_command_accepts_a_value_column_and_sorts_by_date(self):
        path = self.dir / "series.csv"
        path.write_text("date,value\n2026-01-03,12\n2026-01-01,10\n2026-01-02,11\n", encoding="utf-8")
        result = self.ok("band", "--input", path, "--window", 3, "--min-obs", 2)
        self.assertEqual(result["latest"]["date"], "2026-01-03")
        self.assertEqual(result["latest"]["middle"], 11.0)
        self.assertIsNone(result["table_output"])

    def test_the_band_command_refuses_a_csv_without_a_series(self):
        path = self.dir / "bad.csv"
        path.write_text("date,close\n2026-01-01,10\n", encoding="utf-8")
        result = self.run_calc("band", "--input", path)
        self.assertEqual(result.returncode, 2)
        self.assertIn("date and pe", result.stderr)

    def test_the_decompose_command(self):
        result = self.ok(
            "decompose", "--price-start", 20, "--eps-start", 0.5, "--pe-start", 40, "--price-end", 30, "--eps-end", 0.6, "--pe-end", 50
        )
        self.assertEqual(result["eps_pe_decomposition"]["dominant"], "multiple")

    def test_the_t2_t3_command(self):
        result = self.ok(
            "t2-t3", "--g-t2", 0.040, "--g-t3", 0.055, "--basis-t2", "real", "--basis-t3", "nominal", "--inflation", 0.025,
            "--erp-family-t2", "implied", "--erp-family-t3", "implied", "--earnings-t2", "eps", "--earnings-t3", "nopat",
            "--stable-leverage-and-tax",
        )
        self.assertTrue(result["comparable"])
        self.assertTrue(result["alert"])

    def test_usage_errors_exit_with_code_two(self):
        self.assertEqual(self.run_calc().returncode, 2)
        self.assertEqual(self.run_calc("nonsense").returncode, 2)
        missing = self.run_calc("wacc", "--input", self.dir / "absent.json")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("FileNotFoundError", missing.stderr)
        broken = self.dir / "broken.json"
        broken.write_text("{", encoding="utf-8")
        invalid = self.run_calc("wacc", "--input", broken)
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("not valid JSON", invalid.stderr)
        incomplete = self.run_calc("bridge", "--input", self.write_json("bridge.json", {"reported": 100}))
        self.assertEqual(incomplete.returncode, 2)
        self.assertIn("reported and lines", incomplete.stderr)


class ReleaseTests(unittest.TestCase):
    """The banner names the release in `VERSION`."""

    def test_the_banner_is_the_release_in_VERSION(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(lc.release(), version)
        self.assertEqual(lc.TOOL, f"lens-calc/{version}")

    def test_a_missing_VERSION_file_does_not_stop_the_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(lc, "ROOT", Path(tmp)):
                self.assertEqual(lc.release(), "unknown")


if __name__ == "__main__":
    unittest.main()
