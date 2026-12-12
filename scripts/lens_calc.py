#!/usr/bin/env python3
"""lens_calc.py: the arithmetic behind the valuation methods, as pure functions and a CLI.

    ttm_bridge            reported to normalized earnings, line by line, with the three tests
    wacc_build            low / base / high WACC from sourced components
    required_spread       beta * ERP - g, the spread the rate-adjusted test has to cover
    breakeven_g           the real growth the current earnings yield needs
    g_bounds              the upper bound on growth
    reverse_dcf           implied NOPAT CAGR, growth value share, no-growth EV
    value_driver_pe       P/E = (1 - g / ROIC) / (r - g) and whether it can be supported
    rolling_band          rolling percentile band with window diagnostics
    eps_pe_decomposition  log price = log EPS + log PE
    t2_t3_consistency     T2's breakeven growth against T3's implied growth

Units: rates are decimals everywhere, on the command line as well: 0.09 is 9 percent. A rate
outside -1 to 1 is refused, because it is almost always a percent written as a whole number.
Amounts, prices, and multiples are plain numbers.

Nothing here reads the network or a snapshot. Standard library only. The tests are in
scripts/test_lens_calc.py.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parent.parent


def release() -> str:
    """The release in `VERSION`, so the banner cannot drift from it."""
    try:
        return (ROOT / "VERSION").read_text(encoding="utf-8").strip() or "unknown"
    except OSError:
        return "unknown"


TOOL = f"lens-calc/{release()}"
EXIT_OK = 0
EXIT_USAGE = 2

ADJUSTMENT_TESTS = ("non_recurring", "non_cash", "not_maintenance")
DENOMINATOR_GRADES = ("Clean", "Watch", "Unverified")
ERP_FAMILIES = ("implied", "historical", "survey")
MAX_FORECAST_YEARS = 200
PINNED_MIN_OBSERVATIONS = 20
DECOMPOSITION_RESIDUAL_TOLERANCE = 0.01
BAND_EDGES = ("lower", "middle", "upper")


class CalcError(ValueError):
    """An input the function cannot use. The command line turns it into exit code 2."""


# --------------------------------------------------------------------------------------
# input checks
# --------------------------------------------------------------------------------------


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise CalcError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def _rate(value: Any, name: str, *, allow_negative: bool = True) -> float:
    number = _number(value, name)
    if abs(number) > 1:
        raise CalcError(f"{name} must be a decimal rate between -1 and 1 (9 percent is 0.09), got {value!r}")
    if not allow_negative and number < 0:
        raise CalcError(f"{name} cannot be negative, got {value!r}")
    return number


def _positive(value: Any, name: str) -> float:
    number = _number(value, name)
    if number <= 0:
        raise CalcError(f"{name} must be positive, got {value!r}")
    return number


# --------------------------------------------------------------------------------------
# earnings normalization
# --------------------------------------------------------------------------------------


def ttm_bridge(
    reported: float,
    lines: Sequence[Dict[str, Any]],
    *,
    threshold: float = 0.05,
    cycle_position: Optional[str] = None,
    mid_cycle_estimate: bool = False,
) -> Dict[str, Any]:
    """Reported net income to normalized net income, line by line.

    Each line is an object with `label`, `amount` (positive), `treatment` (`add` or
    `deduct`), `tests` (the three verdicts `non_recurring`, `non_cash`, `not_maintenance`,
    each true, false, or null when it was not assessed), and `source`. `estimated` and
    `judgmental` mark a soft input.

    An adjustment is applied only when all three tests pass. An item that fails any test
    stays in normalized earnings. A line whose tests were not all assessed means the
    bridge cannot be built, and the grade is `Unverified`.
    """
    reported = _number(reported, "reported")
    threshold = _rate(threshold, "threshold", allow_negative=False)
    if threshold <= 0:
        raise CalcError("threshold must be positive")
    if cycle_position not in (None, "mid", "peak", "trough"):
        raise CalcError("cycle_position must be 'mid', 'peak', 'trough', or null")
    if not isinstance(lines, (list, tuple)):
        raise CalcError("lines must be a list")
    materiality = threshold * abs(reported)
    total = reported
    rows: List[Dict[str, Any]] = []
    unassessed: List[str] = []
    unsourced: List[str] = []
    soft: List[str] = []
    for index, line in enumerate(lines):
        if not isinstance(line, dict):
            raise CalcError(f"line {index + 1} must be an object")
        label = str(line.get("label") or f"line {index + 1}")
        amount = _number(line.get("amount"), f"{label}: amount")
        if amount < 0:
            raise CalcError(f"{label}: amount must be positive; treatment gives the direction")
        treatment = line.get("treatment")
        if treatment not in ("add", "deduct"):
            raise CalcError(f"{label}: treatment must be 'add' or 'deduct'")
        given = line.get("tests")
        if given is None:
            given = {}
        if not isinstance(given, dict):
            raise CalcError(f"{label}: tests must be an object")
        verdicts = {name: given.get(name) for name in ADJUSTMENT_TESTS}
        for name, verdict in verdicts.items():
            if verdict not in (True, False, None):
                raise CalcError(f"{label}: test {name} must be true, false, or null")
        assessed = all(verdict is not None for verdict in verdicts.values())
        passes = assessed and all(verdicts.values())
        effect = 0.0
        if passes:
            effect = amount if treatment == "add" else -amount
        total += effect
        material = abs(amount) > materiality
        source = str(line.get("source") or "").strip()
        estimated = bool(line.get("estimated"))
        judgmental = bool(line.get("judgmental"))
        if not assessed:
            unassessed.append(label)
        if material and not source:
            unsourced.append(label)
        if passes and (estimated or judgmental):
            soft.append(label)
        rows.append(
            {
                "label": label,
                "amount": amount,
                "treatment": treatment,
                "tests": verdicts,
                "assessed": assessed,
                "passes": passes,
                "applied": passes,
                "effect": effect,
                "material": material,
                "source": source,
                "estimated": estimated,
                "judgmental": judgmental,
            }
        )

    if unassessed:
        grade = "Unverified"
        reason = "the three tests were not assessed for " + ", ".join(unassessed) + ", so the bridge cannot be built"
    elif cycle_position in ("peak", "trough") and not mid_cycle_estimate:
        grade = "Unverified"
        reason = f"earnings are at a cycle {cycle_position} and no mid-cycle estimate was given"
    elif unsourced:
        grade = "Unverified"
        reason = "a material line has no source: " + ", ".join(unsourced)
    elif soft:
        grade = "Watch"
        reason = "a material adjustment rests on an estimate or a judgement: " + ", ".join(soft)
    else:
        grade = "Clean"
        reason = "the bridge is complete and every material line is sourced and assessed"

    return {
        "reported": reported,
        "normalized": total,
        "change": total - reported,
        "threshold": threshold,
        "materiality": materiality,
        "material_lines": sum(1 for row in rows if row["material"]),
        "cycle_position": cycle_position,
        "mid_cycle_estimate": bool(mid_cycle_estimate),
        "lines": rows,
        "grade": grade,
        "grade_reason": reason,
    }


# --------------------------------------------------------------------------------------
# cost of capital
# --------------------------------------------------------------------------------------


def wacc_build(components: Dict[str, Any]) -> Dict[str, Any]:
    """Low, base, and high WACC from sourced components.

    `components` is an object. `rf`, `erp`, `beta`, and `cost_of_debt` each carry `low`,
    `base`, `high`, and `source`; `erp` also carries `family` (`implied`, `historical`, or
    `survey`). `tax_rate`, `equity_weight`, and `debt_weight` each carry `base` and
    `source`. `crp` and `size_premium` are optional and carry `base` and `source`.

    Every component must name its source and the ERP must name its family: a WACC without
    a component table is a guess, and the result is `not solvable` with no numbers.
    """
    if not isinstance(components, dict):
        raise CalcError("components must be an object")
    table: List[Dict[str, Any]] = []
    missing: List[str] = []
    estimated = False

    def entry(name: str, *, ranged: bool, is_rate: bool = True, non_negative: bool = False) -> Dict[str, Any]:
        nonlocal estimated
        raw = components.get(name)
        if not isinstance(raw, dict):
            raise CalcError(f"{name} must be an object")
        source = str(raw.get("source") or "").strip()
        if not source:
            missing.append(name)
        row: Dict[str, Any] = {"component": name, "source": source, "as_of": raw.get("as_of")}
        for point in ("low", "base", "high") if ranged else ("base",):
            if point not in raw:
                raise CalcError(f"{name}.{point} is required")
            row[point] = (
                _rate(raw[point], f"{name}.{point}", allow_negative=not non_negative)
                if is_rate
                else _number(raw[point], f"{name}.{point}")
            )
        estimated = estimated or bool(raw.get("estimated"))
        table.append(row)
        return row

    rf = entry("rf", ranged=True)
    erp = entry("erp", ranged=True)
    beta = entry("beta", ranged=True, is_rate=False)
    debt = entry("cost_of_debt", ranged=True)
    tax = entry("tax_rate", ranged=False, non_negative=True)
    equity = entry("equity_weight", ranged=False, non_negative=True)
    debt_weight = entry("debt_weight", ranged=False, non_negative=True)
    crp = entry("crp", ranged=False) if "crp" in components else None
    size = entry("size_premium", ranged=False) if "size_premium" in components else None
    family = components["erp"].get("family")
    if family not in ERP_FAMILIES:
        missing.append("erp.family")
    if abs(equity["base"] + debt_weight["base"] - 1) > 1e-6:
        raise CalcError("equity_weight and debt_weight must sum to 1")

    if missing:
        return {
            "status": "not solvable",
            "reason": "no source or family for: " + ", ".join(missing),
            "missing": missing,
            "low": None,
            "base": None,
            "high": None,
            "cost_of_equity": None,
            "component_table": table,
            "erp_family": family,
        }

    cost_of_equity: Dict[str, float] = {}
    after_tax_debt: Dict[str, float] = {}
    wacc: Dict[str, float] = {}
    above_debt: Dict[str, bool] = {}
    below_equity: Dict[str, bool] = {}
    for point in ("low", "base", "high"):
        re = rf[point] + beta[point] * erp[point] + (crp["base"] if crp else 0.0) + (size["base"] if size else 0.0)
        after_tax = debt[point] * (1 - tax["base"])
        rate = equity["base"] * re + debt_weight["base"] * after_tax
        cost_of_equity[point] = re
        after_tax_debt[point] = after_tax
        wacc[point] = rate
        above_debt[point] = rate > after_tax
        below_equity[point] = rate <= re + 1e-12

    warnings = []
    for point in ("low", "base", "high"):
        if not above_debt[point]:
            warnings.append(f"the {point} WACC does not exceed the after-tax cost of debt")
        if not below_equity[point]:
            warnings.append(f"the {point} WACC is above the cost of equity")
    return {
        "status": "ok",
        "low": wacc["low"],
        "base": wacc["base"],
        "high": wacc["high"],
        "cost_of_equity": cost_of_equity,
        "after_tax_cost_of_debt": after_tax_debt,
        "component_table": table,
        "erp_family": family,
        "checks": {
            "weights_sum_to_one": True,
            "above_after_tax_debt": above_debt,
            "at_or_below_cost_of_equity": below_equity,
        },
        "warnings": warnings,
        "conviction_bound": "medium" if estimated else None,
    }


def required_spread(beta: float, erp: float, g: float = 0.0) -> float:
    """The spread the rate-adjusted test has to cover: beta * ERP - g."""
    beta = _number(beta, "beta")
    erp = _rate(erp, "erp")
    g = _rate(g, "g")
    return beta * erp - g


def breakeven_g(earnings_yield: float, real_yield: float, beta: float, erp: float) -> Dict[str, Any]:
    """The real growth at which the current earnings yield exactly covers the required spread.

    `earnings_yield` and `real_yield` are decimals on the same inflation basis. The result
    is `beta * ERP - (earnings_yield - real_yield)`: the growth the price needs in
    perpetuity for the earnings yield to be enough.
    """
    earnings_yield = _rate(earnings_yield, "earnings_yield")
    real_yield = _rate(real_yield, "real_yield")
    beta = _number(beta, "beta")
    erp = _rate(erp, "erp")
    spread = earnings_yield - real_yield
    g_star = beta * erp - spread
    if g_star > 0:
        statement = (
            f"the current earnings yield is enough only if real earnings grow in perpetuity at "
            f"{100 * g_star:.2f} percent or more"
        )
    else:
        statement = "the current earnings yield already covers the required spread with no real growth"
    return {
        "earnings_yield": earnings_yield,
        "real_yield": real_yield,
        "spread": spread,
        "required_spread_at_zero_growth": beta * erp,
        "breakeven_g": g_star,
        "statement": statement,
    }


def g_bounds(
    reinvestment_rate: float,
    roiic: float,
    *,
    perpetual: bool = False,
    long_run_real_gdp_growth: Optional[float] = None,
) -> Dict[str, Any]:
    """The upper bound on growth: reinvestment rate x ROIIC, and for a perpetuity long-run real GDP growth."""
    reinvestment_rate = _rate(reinvestment_rate, "reinvestment_rate", allow_negative=False)
    roiic = _rate(roiic, "roiic")
    reinvestment_cap = reinvestment_rate * roiic
    if perpetual and long_run_real_gdp_growth is None:
        return {
            "status": "incomplete",
            "reason": "a perpetuity needs the long-run real GDP growth that caps it",
            "reinvestment_cap": reinvestment_cap,
            "perpetuity_cap": None,
            "max_g": None,
            "binding": None,
        }
    perpetuity_cap = _rate(long_run_real_gdp_growth, "long_run_real_gdp_growth") if perpetual else None
    caps = {"reinvestment": reinvestment_cap}
    if perpetuity_cap is not None:
        caps["perpetuity"] = perpetuity_cap
    binding = min(caps, key=lambda name: caps[name])
    return {
        "status": "ok",
        "reinvestment_cap": reinvestment_cap,
        "perpetuity_cap": perpetuity_cap,
        "max_g": caps[binding],
        "binding": binding,
    }


# --------------------------------------------------------------------------------------
# implied expectations
# --------------------------------------------------------------------------------------


def _growth_share_read(share: float) -> str:
    if share < 0.30:
        return "most of the value is in cash flow that already exists"
    if share < 0.60:
        return "a normal growth company; the forecast matters but does not carry everything"
    if share <= 0.80:
        return "the thesis is the growth path, not the current business"
    return "current earnings are almost irrelevant to the price; treat the valuation itself as a risk factor"


def reverse_dcf(
    ev: float,
    nopat: float,
    wacc: float,
    years: int,
    terminal_growth: float,
    reinvestment_rate: float,
    *,
    terminal_roic: Optional[float] = None,
    roiic: Optional[float] = None,
) -> Dict[str, Any]:
    """The NOPAT CAGR the enterprise value requires over the forecast period.

    Fix the observables and the assumptions, then solve for one variable. Cash flow is
    `NOPAT * (1 + g)^t * (1 - reinvestment_rate)` for `years`, then a terminal value
    growing at `terminal_growth` with reinvestment `terminal_growth / terminal_roic`.
    `terminal_roic` defaults to the WACC, which is the no-excess-return terminal value.
    `roiic`, when given, is the return on incremental capital: the solved growth must
    not exceed `reinvestment_rate * roiic`, or the price needs growth the reinvestment
    cannot fund. The solved `g` is what the price requires, not a forecast.
    """
    ev = _positive(ev, "ev")
    nopat = _positive(nopat, "nopat")
    wacc = _rate(wacc, "wacc")
    if wacc <= 0:
        raise CalcError("wacc must be positive")
    if isinstance(years, bool) or not isinstance(years, int) or years < 1:
        raise CalcError("years must be a positive integer")
    if years > MAX_FORECAST_YEARS:
        raise CalcError(f"years must be at most {MAX_FORECAST_YEARS}; a longer forecast is not a valuation input")
    terminal_growth = _rate(terminal_growth, "terminal_growth", allow_negative=False)
    reinvestment_rate = _rate(reinvestment_rate, "reinvestment_rate")
    if reinvestment_rate >= 1:
        raise CalcError("reinvestment_rate must be below 100 percent of NOPAT")
    terminal_roic = wacc if terminal_roic is None else _rate(terminal_roic, "terminal_roic")
    if terminal_roic <= 0:
        raise CalcError("terminal_roic must be positive")
    if roiic is not None:
        roiic = _rate(roiic, "roiic")
    no_growth_ev = nopat / wacc
    growth_value = ev - no_growth_ev
    share = growth_value / ev
    base = {
        "no_growth_ev": no_growth_ev,
        "growth_value": growth_value,
        "growth_value_share": share,
        "growth_share_read": _growth_share_read(share),
        "wacc": wacc,
        "years": years,
        "reinvestment_rate": reinvestment_rate,
        "terminal_growth": terminal_growth,
        "terminal_roic": terminal_roic,
    }

    def not_solvable(reason: str, root: Optional[float] = None) -> Dict[str, Any]:
        return {
            "status": "not solvable",
            "reason": reason,
            "implied_nopat_cagr": None,
            "terminal_nopat": None,
            "infeasible_root": root,
            **base,
        }

    if terminal_growth >= wacc:
        return not_solvable("terminal growth is at or above the discount rate, so the terminal value is undefined")
    terminal_reinvestment = terminal_growth / terminal_roic
    if terminal_reinvestment > 1:
        return not_solvable("terminal reinvestment exceeds 100 percent of NOPAT, which no business can fund")
    terminal_factor = (1 + terminal_growth) * (1 - terminal_reinvestment) / (wacc - terminal_growth)

    def present_value(g: float) -> float:
        total = 0.0
        try:
            for year in range(1, years + 1):
                total += nopat * (1 + g) ** year / (1 + wacc) ** year
            return (1 - reinvestment_rate) * total + nopat * (1 + g) ** years * terminal_factor / (1 + wacc) ** years
        except OverflowError:
            return math.inf

    low = -1 + 1e-12
    high = max(wacc, 0.01)
    while present_value(high) < ev and high < 1000:
        high *= 2
    if present_value(high) < ev:
        return not_solvable("no growth rate in the searched range supports this enterprise value")
    for _ in range(200):
        middle = (low + high) / 2
        if present_value(middle) < ev:
            low = middle
        else:
            high = middle
        if high - low < 1e-12:
            break
    g = (low + high) / 2
    if roiic is not None and g > reinvestment_rate * roiic + 1e-12:
        required = g / roiic
        return not_solvable(
            f"the enterprise value needs {100 * g:.2f} percent growth, which a {100 * reinvestment_rate:.2f} percent "
            f"reinvestment rate cannot fund at {100 * roiic:.2f} percent ROIIC; it would take {100 * required:.2f} percent",
            root=g,
        )
    warnings = []
    if g >= wacc:
        warnings.append("the implied growth is at or above the discount rate; read the terminal NOPAT as an absolute before believing it")
    if g < 0:
        warnings.append("the enterprise value is below the no-growth value, so the price implies a decline")
    return {
        "status": "solved",
        "reason": None,
        "implied_nopat_cagr": g,
        "terminal_nopat": nopat * (1 + g) ** years,
        "infeasible_root": None,
        "terminal_reinvestment_rate": terminal_reinvestment,
        "required_reinvestment_rate": None if roiic is None else g / roiic,
        "above_wacc": g >= wacc,
        "warnings": warnings,
        **base,
    }


def value_driver_pe(
    r: float,
    roic: float,
    *,
    pe: Optional[float] = None,
    g: Optional[float] = None,
    reinvestment_rate: Optional[float] = None,
    roiic: Optional[float] = None,
) -> Dict[str, Any]:
    """P/E = (1 - g / ROIC) / (r - g), and whether the inputs can support it.

    Give `pe` to solve the growth the multiple implies, or `g` to compute the multiple.
    Feasibility: `g < r`, and `g <= reinvestment_rate x ROIIC` when both are given; by
    default ROIIC is ROIC and the reinvestment rate is `g / ROIC`, which is consistent.
    When ROIC is at or below `r`, the highest multiple the identity supports at any
    non-negative growth is `1 / r`.
    """
    r = _rate(r, "r")
    roic = _rate(roic, "roic")
    if r <= 0:
        raise CalcError("r must be positive")
    if roic <= 0:
        raise CalcError("roic must be positive")
    if (pe is None) == (g is None):
        raise CalcError("give exactly one of pe and g")
    roiic = roic if roiic is None else _rate(roiic, "roiic")
    if reinvestment_rate is not None:
        reinvestment_rate = _rate(reinvestment_rate, "reinvestment_rate", allow_negative=False)
    max_defensible_pe = 1 / r if roic <= r else None

    root: Optional[float] = None
    if pe is not None:
        pe = _positive(pe, "pe")
        denominator = pe - 1 / roic
        if abs(denominator) < 1e-12:
            return {
                "status": "not solvable",
                "reason": "the multiple equals 1 / ROIC, where the identity does not solve for a growth rate",
                "pe": None,
                "g": None,
                "infeasible_root": None,
                "r": r,
                "roic": roic,
                "roiic": roiic,
                "reinvestment_rate": None,
                "checks": None,
                "max_defensible_pe": max_defensible_pe,
            }
        root = (pe * r - 1) / denominator
    else:
        g = _rate(g, "g")
        if abs(r - g) < 1e-12:
            return {
                "status": "not solvable",
                "reason": "growth equal to the discount rate has no finite multiple",
                "pe": None,
                "g": None,
                "infeasible_root": None,
                "r": r,
                "roic": roic,
                "roiic": roiic,
                "reinvestment_rate": None,
                "checks": None,
                "max_defensible_pe": max_defensible_pe,
            }
        root = g
        pe = (1 - g / roic) / (r - g)

    rate = root / roic if reinvestment_rate is None else reinvestment_rate
    g_below_r = root < r - 1e-9
    g_within_reinvestment = root <= rate * roiic + 1e-12
    reinvestment_within_nopat = rate <= 1 + 1e-12
    reasons = []
    if not g_below_r:
        reasons.append(f"the growth rate {100 * root:.2f} percent is at or above the {100 * r:.2f} percent discount rate")
    if not g_within_reinvestment:
        reasons.append(
            f"the growth rate {100 * root:.2f} percent exceeds what a {100 * rate:.2f} percent "
            f"reinvestment rate earns at {100 * roiic:.2f} percent ROIIC"
        )
    if not reinvestment_within_nopat:
        reasons.append(
            f"the growth rate needs {100 * rate:.0f} percent of NOPAT reinvested, more than a business can fund"
        )
    solved = not reasons
    return {
        "status": "solved" if solved else "not solvable",
        "reason": "; ".join(reasons) if reasons else None,
        "pe": pe if solved else None,
        "g": root if solved else None,
        "infeasible_root": None if solved else root,
        "r": r,
        "roic": roic,
        "roiic": roiic,
        "reinvestment_rate": rate,
        "checks": {
            "g_below_r": g_below_r,
            "g_within_reinvestment": g_within_reinvestment,
            "reinvestment_within_nopat": reinvestment_within_nopat,
        },
        "max_defensible_pe": max_defensible_pe,
        "implies_decline": root < 0,
    }


# --------------------------------------------------------------------------------------
# the band and its diagnostics
# --------------------------------------------------------------------------------------


def percentile(sorted_values: Sequence[float], pct: float) -> float:
    """Linear-interpolated percentile of an already sorted sample."""
    if not sorted_values:
        raise CalcError("percentile of an empty sample")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    position = (len(sorted_values) - 1) * pct / 100.0
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return float(sorted_values[low])
    return sorted_values[low] * (high - position) + sorted_values[high] * (position - low)


def longest_constant_run(dates: Sequence[Any], values: Sequence[Optional[float]]) -> Optional[Dict[str, Any]]:
    """The longest stretch on which one series does not move at all."""
    best: Optional[Dict[str, Any]] = None
    run_start: Optional[int] = None
    previous: Optional[float] = None
    for index in range(len(values) + 1):
        value = values[index] if index < len(values) else None
        if value is not None and previous is not None and round(value, 6) == round(previous, 6):
            continue
        if previous is not None and run_start is not None:
            length = index - run_start
            if best is None or length > best["observations"]:
                best = {
                    "observations": length,
                    "start": dates[run_start],
                    "end": dates[index - 1],
                    "value": round(previous, 4),
                }
        if value is not None:
            run_start = index
        previous = value
    return best


def band_diagnostics(
    dates: Sequence[Any],
    values: Sequence[float],
    band: Sequence[Dict[str, Any]],
    window: int,
) -> Dict[str, Any]:
    """How much information the latest window carries: effective sample, pinned edge, band width."""
    if len(dates) != len(values) or len(band) != len(values):
        raise CalcError("dates, values, and band must be the same length")
    start = max(0, len(values) - window)
    sample = list(values[start:])
    runs = {key: longest_constant_run(dates, [row[key] for row in band]) for key in BAND_EDGES}
    longest = max((run for run in runs.values() if run), key=lambda run: run["observations"], default=None)
    threshold = max(PINNED_MIN_OBSERVATIONS, window // 10)
    widths = [row["upper"] - row["lower"] for row in band if row["upper"] is not None and row["lower"] is not None]
    last = band[-1]
    width = None if last["upper"] is None or last["lower"] is None else last["upper"] - last["lower"]
    return {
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
    }


def rolling_band(
    dates: Sequence[Any],
    values: Sequence[float],
    *,
    window: int = 750,
    min_obs: int = 250,
    method: str = "percentile",
    lower: float = 20.0,
    upper: float = 80.0,
    k: float = 1.0,
) -> Dict[str, Any]:
    """A rolling band of a series with the diagnostics the band chart reports.

    Each date is compared with the window that ended on that date; no future value enters.
    `percentile` uses the lower, 50th, and upper percentiles of the window; `mean` uses
    the mean and `k` standard deviations. The band starts after `min_obs` observations.
    """
    if len(dates) != len(values):
        raise CalcError("dates and values must be the same length")
    if not values:
        raise CalcError("the series is empty")
    if window < 2:
        raise CalcError("window must be at least 2")
    if min_obs < 2 or min_obs > window:
        raise CalcError("min_obs must be at least 2 and no larger than window")
    if method not in ("percentile", "mean"):
        raise CalcError("method must be 'percentile' or 'mean'")
    if method == "percentile" and not (0 < lower < upper < 100):
        raise CalcError("lower and upper must satisfy 0 < lower < upper < 100")
    if method == "mean" and _number(k, "k") <= 0:
        raise CalcError("k must be positive")
    numbers = [_number(value, f"value {index + 1}") for index, value in enumerate(values)]
    band: List[Dict[str, Any]] = []
    for index, value in enumerate(numbers):
        sample = numbers[max(0, index - window + 1) : index + 1]
        if len(sample) < min_obs:
            band.append(
                {"date": dates[index], "value": value, "lower": None, "middle": None, "upper": None, "percentile": None}
            )
            continue
        current_pct = 100.0 * sum(1 for item in sample if item <= value) / len(sample)
        if method == "percentile":
            ordered = sorted(sample)
            low = percentile(ordered, lower)
            middle = percentile(ordered, 50)
            high = percentile(ordered, upper)
        else:
            middle = statistics.fmean(sample)
            spread = statistics.stdev(sample) if len(sample) > 1 else 0.0
            low = max(0.0, middle - k * spread)
            high = middle + k * spread
        band.append(
            {"date": dates[index], "value": value, "lower": low, "middle": middle, "upper": high, "percentile": current_pct}
        )
    return {"band": band, "diagnostics": {"date": dates[-1], "window": window, **band_diagnostics(dates, numbers, band, window)}}


def eps_pe_decomposition(
    price_start: Optional[float],
    eps_start: Optional[float],
    pe_start: Optional[float],
    price_end: Optional[float],
    eps_end: Optional[float],
    pe_end: Optional[float],
) -> Optional[Dict[str, Any]]:
    """Split a price move into its earnings and multiple parts: log price = log EPS + log PE.

    Returns None when any input is missing or not positive. The residual is zero when the
    two multiples are exactly price over earnings. A residual beyond the tolerance means
    the multiple is not price over earnings at both ends, which is what a share split
    between them looks like when one side is restated and the other is not: the result
    names the implied factor in `implied_ratio` and has no dominant side.
    """
    names = ("price_start", "eps_start", "pe_start", "price_end", "eps_end", "pe_end")
    given = (price_start, eps_start, pe_start, price_end, eps_end, pe_end)
    if any(value is None for value in given):
        return None
    start_price, start_eps, start_pe, end_price, end_eps, end_pe = (
        _number(value, name) for value, name in zip(given, names)
    )
    if min(start_price, start_eps, start_pe, end_price, end_eps, end_pe) <= 0:
        return None
    log_price = math.log(end_price / start_price)
    log_eps = math.log(end_eps / start_eps)
    log_pe = math.log(end_pe / start_pe)
    residual = log_price - log_eps - log_pe
    consistent = abs(residual) <= DECOMPOSITION_RESIDUAL_TOLERANCE
    if abs(log_eps) > abs(log_pe) * 1.05:
        dominant = "earnings"
    elif abs(log_pe) > abs(log_eps) * 1.05:
        dominant = "multiple"
    else:
        dominant = "mixed"
    return {
        "price_change_pct": round(100.0 * (end_price / start_price - 1), 2),
        "eps_change_pct": round(100.0 * (end_eps / start_eps - 1), 2),
        "pe_change_pct": round(100.0 * (end_pe / start_pe - 1), 2),
        "log_price_change": round(log_price, 6),
        "log_eps_change": round(log_eps, 6),
        "log_pe_change": round(log_pe, 6),
        "residual": round(residual, 9),
        "consistent": consistent,
        "implied_ratio": None if consistent else round(math.exp(residual), 6),
        "dominant": dominant if consistent else "inconsistent",
    }


# --------------------------------------------------------------------------------------
# cross-test consistency
# --------------------------------------------------------------------------------------


def t2_t3_consistency(
    g_t2: float,
    g_t3: float,
    *,
    basis_t2: str = "real",
    basis_t3: str = "real",
    inflation: Optional[float] = None,
    erp_family_t2: Optional[str] = None,
    erp_family_t3: Optional[str] = None,
    earnings_t2: str = "eps",
    earnings_t3: str = "eps",
    stable_leverage_and_tax: bool = False,
    tolerance_pp: float = 1.0,
) -> Dict[str, Any]:
    """T2's breakeven growth against T3's implied growth, on one basis.

    The two numbers are comparable only when the ERP family is the same and named, the
    earnings base is the same or leverage and the tax rate are stated to be stable, and a
    real rate can be compared with a nominal one through a stated inflation. When they are
    comparable and differ by more than `tolerance_pp` percentage points, `alert` is true.
    """
    g_t2 = _rate(g_t2, "g_t2")
    g_t3 = _rate(g_t3, "g_t3")
    for name, basis in (("basis_t2", basis_t2), ("basis_t3", basis_t3)):
        if basis not in ("real", "nominal"):
            raise CalcError(f"{name} must be 'real' or 'nominal'")
    for name, family in (("erp_family_t2", erp_family_t2), ("erp_family_t3", erp_family_t3)):
        if family is not None and family not in ERP_FAMILIES:
            raise CalcError(f"{name} must be one of {', '.join(ERP_FAMILIES)}")
    for name, base in (("earnings_t2", earnings_t2), ("earnings_t3", earnings_t3)):
        if base not in ("eps", "nopat"):
            raise CalcError(f"{name} must be 'eps' or 'nopat'")
    tolerance = _number(tolerance_pp, "tolerance_pp")
    if tolerance < 0:
        raise CalcError("tolerance_pp cannot be negative")
    if inflation is not None:
        inflation = _rate(inflation, "inflation")

    reasons: List[str] = []
    if erp_family_t2 is None or erp_family_t3 is None:
        reasons.append("the ERP family of each test must be named; an unstated ERP is not a comparison")
    elif erp_family_t2 != erp_family_t3:
        reasons.append(
            f"T2 uses the {erp_family_t2} ERP and T3 the {erp_family_t3} ERP; the two tests are answering different questions"
        )
    if earnings_t2 != earnings_t3 and not stable_leverage_and_tax:
        reasons.append(
            f"T2's growth is on {earnings_t2.upper()} and T3's on {earnings_t3.upper()}; they are comparable "
            "only when leverage and the tax rate are stable, which was not stated"
        )
    if basis_t2 != basis_t3 and inflation is None:
        reasons.append("one growth rate is real and the other nominal, and no inflation was given to put them on one basis")

    result: Dict[str, Any] = {
        "comparable": not reasons,
        "reasons": reasons,
        "g_t2_real": None,
        "g_t3_real": None,
        "difference_pp": None,
        "tolerance_pp": tolerance,
        "alert": False,
    }
    if not reasons:
        real_t2 = g_t2 if basis_t2 == "real" else (1 + g_t2) / (1 + inflation) - 1
        real_t3 = g_t3 if basis_t3 == "real" else (1 + g_t3) / (1 + inflation) - 1
        difference = (real_t2 - real_t3) * 100
        result.update(
            {
                "g_t2_real": real_t2,
                "g_t3_real": real_t3,
                "difference_pp": difference,
                "alert": abs(difference) > tolerance + 1e-9,
            }
        )
    return result


# --------------------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------------------


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CalcError(f"{path} is not valid JSON: {exc}") from None


def read_series(path: Path) -> Dict[str, Any]:
    """A CSV with `date` and `pe` (or `value`), sorted by date."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        value_col = "pe" if "pe" in fields else "value" if "value" in fields else None
        if "date" not in fields or value_col is None:
            raise CalcError(f"the series CSV needs date and pe (or value) columns; found {sorted(fields)}")
        rows = []
        for number, row in enumerate(reader, start=2):
            try:
                raw = row["date"].strip().replace("/", "-")
                if len(raw) == 8 and raw.isdigit():
                    raw = f"{raw[:4]}-{raw[4:6]}-{raw[6:]}"
                day = date.fromisoformat(raw)
                value = float(row[value_col])
            except (AttributeError, TypeError, ValueError):
                raise CalcError(f"the series CSV row {number} has no usable date and value") from None
            rows.append((day, value))
    if not rows:
        raise CalcError("the series CSV has no rows")
    rows.sort(key=lambda item: item[0])
    return {"dates": [day.isoformat() for day, _ in rows], "values": [value for _, value in rows]}


def write_band_table(path: Path, band: Sequence[Dict[str, Any]]) -> None:
    columns = ["date", "value", "lower", "middle", "upper", "percentile"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in band:
            writer.writerow({key: ("" if row[key] is None else row[key] if key == "date" else f"{row[key]:.10g}") for key in columns})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lens_calc.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    bridge = sub.add_parser("bridge", help="reported to normalized earnings")
    bridge.add_argument("--input", required=True, type=Path, help="JSON with reported, lines, and optional threshold, cycle_position, mid_cycle_estimate")

    wacc = sub.add_parser("wacc", help="low / base / high WACC from sourced components")
    wacc.add_argument("--input", required=True, type=Path, help="JSON with rf, erp, beta, cost_of_debt, tax_rate, equity_weight, debt_weight")

    spread = sub.add_parser("spread", help="required spread = beta * ERP - g")
    spread.add_argument("--beta", type=float, required=True)
    spread.add_argument("--erp", type=float, required=True)
    spread.add_argument("--g", type=float, default=0.0)

    breakeven = sub.add_parser("breakeven", help="the real growth the current earnings yield needs")
    breakeven.add_argument("--earnings-yield", type=float, required=True)
    breakeven.add_argument("--real-yield", type=float, required=True)
    breakeven.add_argument("--beta", type=float, required=True)
    breakeven.add_argument("--erp", type=float, required=True)

    bounds = sub.add_parser("g-bounds", help="the upper bound on growth")
    bounds.add_argument("--reinvestment-rate", type=float, required=True)
    bounds.add_argument("--roiic", type=float, required=True)
    bounds.add_argument("--perpetual", action="store_true")
    bounds.add_argument("--gdp-growth", type=float, help="long-run real GDP growth, required with --perpetual")

    reverse = sub.add_parser("reverse-dcf", help="implied NOPAT CAGR and growth value share")
    reverse.add_argument("--ev", type=float, required=True)
    reverse.add_argument("--nopat", type=float, required=True)
    reverse.add_argument("--wacc", type=float, required=True)
    reverse.add_argument("--years", type=int, required=True)
    reverse.add_argument("--terminal-growth", type=float, required=True)
    reverse.add_argument("--reinvestment-rate", type=float, required=True, help="share of NOPAT reinvested during the forecast")
    reverse.add_argument("--terminal-roic", type=float)
    reverse.add_argument("--roiic", type=float, help="return on incremental capital; enables the reinvestment check")

    driver = sub.add_parser("value-driver", help="P/E = (1 - g / ROIC) / (r - g)")
    driver.add_argument("--r", type=float, required=True)
    driver.add_argument("--roic", type=float, required=True)
    driver.add_argument("--pe", type=float, help="solve the growth this multiple implies")
    driver.add_argument("--g", type=float, help="compute the multiple this growth supports")
    driver.add_argument("--reinvestment-rate", type=float)
    driver.add_argument("--roiic", type=float)

    band = sub.add_parser("band", help="rolling percentile band with window diagnostics")
    band.add_argument("--input", required=True, type=Path, help="CSV with date and pe (or value)")
    band.add_argument("--window", type=int, default=750)
    band.add_argument("--min-obs", type=int, default=250)
    band.add_argument("--method", choices=("percentile", "mean"), default="percentile")
    band.add_argument("--lower", type=float, default=20.0)
    band.add_argument("--upper", type=float, default=80.0)
    band.add_argument("--k", type=float, default=1.0)
    band.add_argument("--table-output", type=Path, help="optional CSV with the band at every date")

    decompose = sub.add_parser("decompose", help="log price = log EPS + log PE")
    decompose.add_argument("--price-start", type=float, required=True)
    decompose.add_argument("--eps-start", type=float, required=True)
    decompose.add_argument("--pe-start", type=float, required=True)
    decompose.add_argument("--price-end", type=float, required=True)
    decompose.add_argument("--eps-end", type=float, required=True)
    decompose.add_argument("--pe-end", type=float, required=True)

    t2t3 = sub.add_parser("t2-t3", help="T2's breakeven growth against T3's implied growth")
    t2t3.add_argument("--g-t2", type=float, required=True)
    t2t3.add_argument("--g-t3", type=float, required=True)
    t2t3.add_argument("--basis-t2", choices=("real", "nominal"), default="real")
    t2t3.add_argument("--basis-t3", choices=("real", "nominal"), default="real")
    t2t3.add_argument("--inflation", type=float)
    t2t3.add_argument("--erp-family-t2", choices=ERP_FAMILIES)
    t2t3.add_argument("--erp-family-t3", choices=ERP_FAMILIES)
    t2t3.add_argument("--earnings-t2", choices=("eps", "nopat"), default="eps")
    t2t3.add_argument("--earnings-t3", choices=("eps", "nopat"), default="eps")
    t2t3.add_argument("--stable-leverage-and-tax", action="store_true")
    t2t3.add_argument("--tolerance-pp", type=float, default=1.0)
    return parser


def run(args: argparse.Namespace) -> Dict[str, Any]:
    if args.command == "bridge":
        data = load_json(args.input)
        if not isinstance(data, dict) or "reported" not in data or "lines" not in data:
            raise CalcError("the bridge input needs reported and lines")
        return ttm_bridge(
            data["reported"],
            data["lines"],
            threshold=data.get("threshold", 0.05),
            cycle_position=data.get("cycle_position"),
            mid_cycle_estimate=bool(data.get("mid_cycle_estimate", False)),
        )
    if args.command == "wacc":
        return wacc_build(load_json(args.input))
    if args.command == "spread":
        return {
            "beta": _number(args.beta, "beta"),
            "erp": _rate(args.erp, "erp"),
            "g": _rate(args.g, "g"),
            "required_spread": required_spread(args.beta, args.erp, args.g),
        }
    if args.command == "breakeven":
        return breakeven_g(args.earnings_yield, args.real_yield, args.beta, args.erp)
    if args.command == "g-bounds":
        return g_bounds(args.reinvestment_rate, args.roiic, perpetual=args.perpetual, long_run_real_gdp_growth=args.gdp_growth)
    if args.command == "reverse-dcf":
        return reverse_dcf(
            args.ev,
            args.nopat,
            args.wacc,
            args.years,
            args.terminal_growth,
            args.reinvestment_rate,
            terminal_roic=args.terminal_roic,
            roiic=args.roiic,
        )
    if args.command == "value-driver":
        return value_driver_pe(
            args.r,
            args.roic,
            pe=args.pe,
            g=args.g,
            reinvestment_rate=args.reinvestment_rate,
            roiic=args.roiic,
        )
    if args.command == "band":
        series = read_series(args.input)
        result = rolling_band(
            series["dates"],
            series["values"],
            window=args.window,
            min_obs=args.min_obs,
            method=args.method,
            lower=args.lower,
            upper=args.upper,
            k=args.k,
        )
        if args.table_output:
            write_band_table(args.table_output, result["band"])
        latest = result["band"][-1]
        return {
            "observations": len(result["band"]),
            "latest": latest,
            "diagnostics": result["diagnostics"],
            "table_output": str(args.table_output) if args.table_output else None,
        }
    if args.command == "decompose":
        return {
            "eps_pe_decomposition": eps_pe_decomposition(
                args.price_start, args.eps_start, args.pe_start, args.price_end, args.eps_end, args.pe_end
            )
        }
    if args.command == "t2-t3":
        return t2_t3_consistency(
            args.g_t2,
            args.g_t3,
            basis_t2=args.basis_t2,
            basis_t3=args.basis_t3,
            inflation=args.inflation,
            erp_family_t2=args.erp_family_t2,
            erp_family_t3=args.erp_family_t3,
            earnings_t2=args.earnings_t2,
            earnings_t3=args.earnings_t3,
            stable_leverage_and_tax=args.stable_leverage_and_tax,
            tolerance_pp=args.tolerance_pp,
        )
    raise CalcError(f"unknown command {args.command!r}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = run(args)
    except CalcError as exc:
        sys.stderr.write(f"{TOOL}: {exc}\n")
        return EXIT_USAGE
    except (OSError, csv.Error) as exc:
        sys.stderr.write(f"{TOOL}: {type(exc).__name__}: {exc}\n")
        return EXIT_USAGE
    sys.stdout.write(json.dumps({"unit": "decimal", **result}, indent=2, ensure_ascii=False) + "\n")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
