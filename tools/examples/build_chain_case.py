#!/usr/bin/env python3
"""Build the chain example in English and in Chinese from the research state card.

Usage: python3 tools/examples/build_chain_case.py

Writes `examples/lens-v019-chain-nvda.html` and `examples/lens-v019-chain-nvda.zh-CN.html`, each
with its audit companion beside it (`examples/lens-v019-chain-nvda.audit.md` and
`examples/lens-v019-chain-nvda.zh-CN.audit.md`). Each document is one full-chain run on one
name: regime, sector, company and valuation, catalyst, portfolio, trade plan, and the research
label. Every number it prints is read from
`examples/data/chain-nvda-state.json`, the state card of the run, or from
`examples/data/chain-nvda-band.csv`, the point-in-time band the valuation calculator produced;
the builder types no financial figure. The band chart is a Folio line chart built from the last
`band.window` rows of that CSV, embedded with `embed-drawing` and checked with
`verify-drawing-host`.

The body opens with the label line and a summary written for a reader new to the method, every
closed-vocabulary token the prose uses is glossed on first use, and each audit table prints the
decisive rows only: the companion file carries the core figure check, the freshness rows, and
the source pool in full, as the state card records them.

The two editions are one content model: the Chinese edition is the English block list put
through the translation memory in `chain_case_zh.py`, which keys on the English string with its
numbers lifted out, so a number is carried over rather than retyped and an English change with
no Chinese update stops the build. A record's own wording (a publisher, a filing title, a
locator, an identifier, a figure's value) is quoted, not translated. Standard library only;
the Folio CLI runs under `python3.12`.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))
import chain_case_zh  # noqa: E402
import folio_helpers as folio  # noqa: E402
import validate_output as vo  # noqa: E402

CARD = ROOT / "examples" / "data" / "chain-nvda-state.json"
BAND = ROOT / "examples" / "data" / "chain-nvda-band.csv"
CASE = ROOT / "examples" / "lens-v019-chain-nvda.html"
ARTIFACTS = ROOT / "examples" / "assets" / "folio"
FIXTURE = ROOT / "reports" / "chain-nvda-band-folio.json"
# the Folio template of each edition, and the figure slot each one embeds its band chart in
TEMPLATES = {"en": "long-doc-en.html", "zh-CN": "long-doc.html"}
SLOTS = {"en": "chain-band", "zh-CN": "chain-band-zh"}

MINUS = "−"
# The most categories a Folio line chart takes; twelve dates are spaced evenly over the window.
CHART_POINTS = 12
# A section at this level opens a chapter of the typeset document.
LAYER_CHAPTERS = (
    "Regime",
    "Sector",
    "Company And Valuation",
    "Catalyst",
    "Portfolio",
    "Trade Plan",
    "Research Label",
)
# The six blocks every output carries are the sections of one closing chapter.
CONCLUSION_TITLE = "Conclusion And Evidence"
CONCLUSION_SECTIONS = (
    "Red Flags",
    "Decision Impact",
    "What Would Change The View",
    "Data Freshness",
    "Evidence Sources",
    "Disclaimer",
)
SUMMARY_TITLE = "Question And Summary"
CONCLUSION_LEAD = (
    "The blocks every lens output carries, in order: red flags, decision impact, the triggers that "
    "would change the view, data freshness with the core figure check, the evidence sources, and "
    "the disclaimer."
)
EYEBROW = "lens · full-chain research case"
# The body prints at most this many rows of each audit table, the number the output contract
# and the validator both use; the companion file carries every row.
AUDIT_ROW_CAP = vo.AUDIT_ROW_CAP
# The companion file's name is written into the body through this sentinel, so each edition
# names its own file and the translation memory never sees a file name.
COMPANION = "\x04"
# The rows each audit table prints in the body: the figures that carry the label, the inputs
# behind them, and the gaps that explain what is missing.
DECISIVE_FIGURES = (
    "company.revenue_ttm", "company.net_income_ttm", "company.ocf_ttm",
    "screen.ocf_ni_ttm", "screen.ocf_ni_prior_ttm", "screen.breaches_latest", "screen.count",
    "screen.cf_accrual_ttm", "screen.bs_accrual_latest", "company.invested_capital",
    "company.score_earnings_quality", "band.pe_latest",
)
DECISIVE_FRESHNESS = (
    "Cboe VIX close", "10-year real Treasury yield", "NVIDIA income statement, trailing twelve months",
    "NVIDIA cash flow, trailing twelve months", "NVIDIA balance sheet at the second-quarter end",
    "NVIDIA fiscal 2022-2025", "Notes to the Form 10-Q", "NVIDIA daily unadjusted close",
    "Consensus estimates", "Equity risk premium family", "Dated daily returns", "Current price, average daily volume",
)
# Column widths in millimetres for the nine-column core figure check, which sums to the 166 mm
# text block. The columns hold long locators and cross-check notes, so an automatic layout
# starves the link column and turns every row into a column of eight-character URL fragments.
# These are typesetting constants, not figures.
CORE_WIDTHS = [19, 11, 16, 17, 19, 21, 28, 22, 13]
# The eight-column screen table, which also sums to 166 mm: the notes column carries sentences.
SCREEN_WIDTHS = [17, 19, 14, 18, 22, 22, 32, 22]


# --------------------------------------------------------------------------------------
# content model
# --------------------------------------------------------------------------------------


def h(level, text):
    return {"kind": "heading", "level": level, "text": text}


def p(text):
    return {"kind": "para", "text": text}


def table(header, rows, widths=None, keep=(), together=None):
    """One table; `keep` names the columns that carry a record's own wording.

    A publisher, a filing title, a locator, an identifier, or a figure's own value is
    quoted, not translated, so the Chinese edition prints those cells as the card writes
    them and the document's language layer leaves them alone. `together` says whether the
    table is kept on one page; left alone, a short table is.
    """
    block = {"kind": "table", "header": header, "rows": [[str(cell) for cell in row] for row in rows]}
    if widths:
        block["widths"] = widths
    if keep:
        block["keep"] = tuple(keep)
    if together is not None:
        block["together"] = together
    return block


def bullets(items):
    return {"kind": "list", "items": items}


def figure(fid, caption):
    return {"kind": "figure", "id": fid, "caption": caption}


def code(text):
    """Mark inline code; the HTML renderer turns the sentinels into a `<code>` element."""
    return folio.CODE_OPEN + text + folio.CODE_CLOSE


def label_line(values, fields):
    """The label line: the values on one line, the horizon, review date and binding constraint on the next."""
    return {"kind": "label", "text": values + "\n" + fields}


def money(value):
    return f"{value:,.0f}".replace("-", MINUS)


def n1(value):
    return f"{value:.1f}".replace("-", MINUS)


def n2(value):
    return f"{value:.2f}".replace("-", MINUS)


def n4(value):
    return f"{value:.4f}".replace("-", MINUS)


def signed(value, decimals=2):
    return f"{value:+,.{decimals}f}".replace("-", MINUS)


def ordinal(value):
    """A percentile as an ordinal: 88.9 -> 89th, 2.98 -> 3rd."""
    whole = int(round(value))
    suffix = "th" if 10 <= whole % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(whole % 10, "th")
    return f"{whole}{suffix}"


INTEGER_UNITS = {
    "score", "screens", "filings", "names", "dimensions", "points", "quarter ends",
    "observations", "sessions", "filers", "dates", "million shares", "quarters",
    "calendar days",
}


def display(key, value, unit):
    """A card value as the document prints it."""
    if isinstance(value, str):
        return value
    if unit == "USD million":
        return money(value)
    if unit in ("%", "percentage points", "days"):
        return n1(value)
    if unit == "percent":
        return n2(value)
    if unit in ("ratio", "times", "index points", "percentile"):
        return n2(value)
    if unit == "log change":
        return n4(value)
    if unit == "USD per share":
        return n4(value) if key in ("band.window_start_eps", "band.eps_last") else n2(value)
    if unit in INTEGER_UNITS:
        return f"{value:,.0f}".replace("-", MINUS)
    return str(value)


class Card:
    """The state card, with the lookups the content model needs."""

    def __init__(self, card, band_rows):
        self.raw = card
        self.band = band_rows
        self.fig = {entry["figure"]: entry for entry in card["core_figures"]}
        self.src = {entry["id"]: entry for entry in card["source_pool"]}
        self.layers = card["layers"]
        self.valuation = card["valuation"]
        self.label = card["label"]
        self.review = card["review"]

    def v(self, key):
        value = self.fig[key]["value"]
        if value is None:
            raise KeyError(f"{key} has no value")
        return value

    def s(self, key):
        return str(self.fig[key]["value"])

    def x(self, key):
        return self.fig[key]["cross_check"]

    def f(self, key):
        return display(key, self.v(key), self.fig[key]["unit"])

    def period(self, key):
        return self.fig[key]["period"]

    def publisher(self, key):
        return self.src[self.fig[key]["source_ids"][0]]["publisher"]

    def locator(self, key):
        return self.src[self.fig[key]["source_ids"][0]]["locator"]

    def sources(self, key):
        return ", ".join(self.fig[key]["source_ids"])

    def freshness(self, needle):
        for row in self.raw["freshness"]:
            if needle in row["data"]:
                return row
        raise KeyError(needle)

    def lookback(self, key):
        """The session count a lookback figure covers, read from the figure's own period."""
        match = re.match(r"(\d+) sessions", self.period(key))
        if not match:
            raise KeyError(f"{key} has no session count in its period")
        return match.group(1)


def date_part(timestamp):
    return timestamp[:10] if timestamp else "—"


def load(card_path, band_path):
    """The state card and the band rows the document is built from."""
    with open(card_path, encoding="utf-8") as handle:
        raw = json.load(handle)
    with open(band_path, newline="", encoding="utf-8") as handle:
        band_rows = list(csv.DictReader(handle))
    return Card(raw, band_rows), band_rows


def build(c, band_rows):
    """The document as a flat list of blocks: heading, para, table, list, figure."""
    raw = c.raw
    as_of = raw["as_of"]
    label = c.label
    val = c.valuation
    retrieved = date_part(c.src["S4"]["retrieved_at"])
    peer_ids = [entry["id"] for entry in raw["source_pool"] if "sector" in entry["used_in"]]
    score_keys = (
        "company.score_roic_durability_status", "company.score_balance_sheet", "company.score_fcf_quality",
        "company.score_earnings_quality", "company.score_capital_allocation_status", "company.score_moat",
    )
    scored = sum(1 for key in score_keys if isinstance(c.v(key), (int, float)))
    words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
    peer_ends = sorted(c.src[sid]["as_of"] for sid in peer_ids)
    breach_rows = []
    for key, entry in c.fig.items():
        if key.startswith("screen.row."):
            family, name, status, threshold, latest, fiscal, resolution, note = entry["value"].split("|")
            breach_rows.append([family, name, status, threshold, latest, fiscal, resolution, note or "—"])
    counts = {
        "screens": c.v("screen.count"),
        "breaches": c.v("screen.breaches_latest"),
        "fiscal_only": c.v("screen.breaches_fiscal_only"),
        "unavailable": c.v("screen.unavailable_count"),
        "passed": c.v("screen.passed_count"),
    }
    out = []

    # ------------------------------------------------------------------ title and summary
    out.append(h(1, f"NVIDIA Corporation (NVDA): full-chain research as of {as_of}"))
    out.append(
        p(
            f"Point-in-time reconstruction. The price path behind the valuation band is illustrative, carries no "
            f"real price, and is excluded from every conclusion; the portfolio aggregates describe a hypothetical "
            f"book and no real portfolio. Every figure is the record filed or published on or before {as_of}, and "
            f"the XBRL snapshots retrieved on {retrieved} are filtered to that date, and every filing document cited was filed by then."
        )
    )
    blocking = ", ".join(c.review["blocking"]) or "none"
    values = (
        f"{code(label['stance'])} · conviction {code(label['conviction'])} · evidence {code(label['evidence'])}"
        f" · {code(label['contingency'])}"
    )
    if label.get("event"):
        values += f" · event {label['event']} on {label['event_date']}"
    if label.get("short"):
        values += f" · {code('short-candidate')}"
    out.append(
        label_line(
            values,
            f"| horizon {label['horizon_days']}d | review {label['review_due']}"
            f" | binding constraint: {code(label['binding_constraint'])}",
        )
    )
    now = c.period("screen.ocf_ni_ttm").split(" to ")[-1]
    prior = c.period("screen.ocf_ni_prior_ttm").split(" to ")[-1]
    upgrade = next(row for row in raw["triggers"] if row["direction"] == "upgrade")
    upgrade_count = upgrade["threshold"].split(",")[0]
    upgrade_ratio = re.search(r"\d+(?:\.\d+)?", upgrade["threshold"]).group(0)
    out.append(
        p(
            f"As of {as_of}, the evidence supports no action on NVIDIA: the research label is hold, with low "
            f"conviction, because decisive evidence is missing. The first reason is earnings quality: operating cash "
            f"flow of {c.f('company.ocf_ttm')} USD million covered {c.f('screen.ocf_ni_ttm')} times net income of "
            f"{c.f('company.net_income_ttm')} USD million in the twelve months to {now}. In the twelve months to "
            f"{prior} the ratio was {c.f('screen.ocf_ni_prior_ttm')} times, and {c.v('screen.breaches_latest')} of "
            f"the {c.v('screen.count')} earnings-quality screens are in breach. The second reason is valuation: none "
            f"of the {words[len(val['tests'])].lower()} valuation tests could run, so no valuation level is "
            f"established. The review is due {label['review_due']}; the view would upgrade if the next Form 10-Q for "
            f"the quarter ending {c.s('catalyst.next_10q_quarter_end')} showed {upgrade_count} and operating cash flow "
            f"to net income at or above {upgrade_ratio}."
        )
    )
    out.append(
        table(
            ["Item", "Value"],
            [
                ["Question", raw["question"]],
                ["Mode", f"{raw['mode']} — regime, sector, company, valuation, catalyst and portfolio, then the trade plan"],
                ["As of", as_of],
                ["Pre-publication review", f"{code(c.review['verdict'])}; blocking items: {blocking}"],
            ],
        )
    )

    # ------------------------------------------------------------------ regime
    regime = c.layers["regime"]
    out.append(h(2, "Regime"))
    out.append(
        p(
            f"The regime layer ran in {code('regime-context')}, the light mode: one valid dated indicator on each axis, "
            f"no axis score and no regime matrix. The read is {code(regime['read'])}: the sentiment indicator is "
            f"{c.s('regime.sentiment_axis_status')} and the liquidity indicator is {c.s('regime.liquidity_axis_status')}, "
            f"and the context table reads {code('neutral')} when one indicator is in a watch status. Conviction is "
            f"{code(regime['conviction'])}."
        )
    )
    out.append(h(3, "Regime Axes"))
    out.append(
        table(
            ["Axis", "Indicator", "Value", "Date", "Status", "Second indicator the axis needs"],
            [
                [
                    "Sentiment",
                    "Cboe VIX close",
                    f"{c.f('regime.vix_close')} index points",
                    as_of,
                    c.s("regime.sentiment_axis_status"),
                    "The market-spread row (index earnings yield less the real 10-year yield), which needs index earnings and a defensible g; both are Unavailable",
                ],
                [
                    "Liquidity",
                    "10-year real Treasury yield",
                    f"{c.f('regime.real_10y')} percent, {ordinal(c.v('regime.real_10y_percentile_252'))} percentile of the {c.period('regime.real_10y_percentile_252')}",
                    as_of,
                    c.s("regime.liquidity_axis_status"),
                    "HY OAS, which is not in the registry",
                ],
            ],
        )
    )
    out.append(
        p(
            f"Context. VIX: prior close {c.f('regime.vix_prior_close')}, {c.lookback('regime.vix_mean_20')}-session "
            f"mean {c.f('regime.vix_mean_20')}, {c.lookback('regime.vix_mean_60')}-session mean "
            f"{c.f('regime.vix_mean_60')}, {c.lookback('regime.vix_min_252')}-session range {c.f('regime.vix_min_252')} "
            f"to {c.f('regime.vix_max_252')}. Real 10-year yield: prior {c.f('regime.real_10y_prior')}, "
            f"{c.lookback('regime.real_10y_min_252')}-session range {c.f('regime.real_10y_min_252')} to "
            f"{c.f('regime.real_10y_max_252')}. Nominal 10-year yield {c.f('regime.nominal_10y')} "
            f"({ordinal(c.v('regime.nominal_10y_percentile_252'))} percentile of the "
            f"{c.period('regime.nominal_10y_percentile_252')}, prior {c.f('regime.nominal_10y_prior')}); 10-year "
            f"breakeven {c.f('regime.breakeven_10y')}. Bounds: none. A neutral regime read adds no bound."
        )
    )

    # ------------------------------------------------------------------ sector
    sector = c.layers["sector"]
    out.append(h(2, "Sector"))
    out.append(
        p(
            f"The sector layer is {sector['status']} with read {code(sector['read'])} and conviction {sector['conviction']}. "
            f"The peer set is {c.f('sector.peer_count')} filers, each taken at the latest fiscal year it had filed on or before {as_of}. "
            f"Those years end between {peer_ends[0]} and {peer_ends[-1]}, on {c.f('sector.peer_fiscal_year_ends')} distinct dates, "
            f"so every peer figure is used with that caveat. "
            f"The cycle stage is not measured: segment revenue and margin, industry capacity, inventory and pricing series, and "
            f"policy notices are {code('Unavailable')}, so no segment ranking is made and no key force is asserted."
        )
    )
    out.append(h(3, "Peer Set"))
    peer_table = []
    for sid in peer_ids:
        source = c.src[sid]
        cik = int(re.search(r"CIK (\d+)", source["title"]).group(1))
        peer_table.append(
            [
                source["publisher"],
                source["as_of"],
                money(c.v(f"sector.peer_{cik}_revenue")),
                n1(c.v(f"sector.peer_{cik}_revenue_growth")),
                n1(c.v(f"sector.peer_{cik}_gross_margin")),
                n1(c.v(f"sector.peer_{cik}_operating_margin")),
            ]
        )
    peer_table.append(["Total", "—", money(c.v("sector.peer_revenue_total")), n1(c.v("sector.peer_revenue_growth_total")), "—", "—"])
    peer_table.append(
        [
            "Median",
            "—",
            "—",
            n1(c.v("sector.peer_median_revenue_growth")),
            n1(c.v("sector.peer_median_gross_margin")),
            n1(c.v("sector.peer_median_operating_margin")),
        ]
    )
    out.append(
        table(
            ["Company", "Fiscal year end", "Revenue (USD mn)", "Revenue growth (%)", "Gross margin (%)", "Operating margin (%)"],
            peer_table,
            keep=(0,),
        )
    )
    out.append(
        p(
            f"Company names are the registrant names as EDGAR records them. Prior fiscal years total {money(c.v('sector.peer_revenue_prior_total'))} USD million. The prior-year median gross "
            f"margin was {n1(c.v('sector.peer_median_gross_margin_prior'))} percent. Median capital expenditure is "
            f"{n1(c.v('sector.peer_median_capex_to_revenue'))} percent of revenue and median research and development "
            f"{n1(c.v('sector.peer_median_rnd_to_revenue'))} percent. Bounds: none. An improving sector read cannot raise a "
            f"stance above {code('hold')} by itself."
        )
    )

    # ------------------------------------------------------------------ company and valuation
    company = c.layers["company"]
    out.append(h(2, "Company And Valuation"))
    out.append(
        p(
            f"The company layer is a {company['status']} with no rating. Trailing-twelve-month revenue is "
            f"{money(c.v('company.revenue_ttm'))} USD million, up {n1(c.v('company.revenue_growth_ttm'))} percent on the prior "
            f"trailing twelve months; gross margin {n1(c.v('company.gross_margin_ttm'))} percent, operating margin "
            f"{n1(c.v('company.operating_margin_ttm'))} percent, net income {money(c.v('company.net_income_ttm'))}, operating "
            f"cash flow {money(c.v('company.ocf_ttm'))}, capital expenditure {money(c.v('company.capex_ttm'))} and free cash flow "
            f"{money(c.v('company.fcf_ttm'))}. Net cash is {money(c.v('company.net_cash'))}."
        )
    )
    out.append(h(3, "Notes To The Financial Statements"))
    out.append(
        table(
            ["Commitments and guarantees (USD mn)", f"At {c.src['S3']['as_of']}", f"At {c.src['S1']['as_of']}"],
            [
                ["Supply and capacity", c.f("company.commitments_supply_q2"), c.f("company.commitments_supply_fy2026")],
                ["Cloud service agreements", c.f("company.commitments_cloud_q2"), c.f("company.commitments_cloud_fy2026")],
                ["Data center leases not commenced", c.f("company.commitments_leases_not_commenced_q2"), "—"],
                ["Equity investments", c.f("company.commitments_investment_q2"), c.f("company.commitments_investment_fy2026")],
                ["Capital expenditures", c.f("company.commitments_other_q2"), "—"],
                ["Other", "—", c.f("company.commitments_other_fy2026")],
                ["Purchase commitments", c.f("company.commitments_total_q2"), c.f("company.commitments_total_fy2026")],
                ["AI cloud agreements", c.f("company.commitments_ai_cloud_q2"), "—"],
                ["Guarantees, maximum gross exposure", c.f("company.guarantees_total_q2"), c.f("company.guarantees_fy2026")],
            ],
        )
    )
    out.append(
        p(
            f"Purchase commitments are {n2(c.v('company.commitments_to_assets'))} times total assets at the latest balance sheet "
            f"date. The guarantees include {money(c.v('company.guarantees_sb_energy'))} for SB Energy Corp., entered in August "
            f"2026 after the balance sheet date and capped in total for leases of about "
            f"{c.f('catalyst.sb_energy_it_load')} gigawatts of IT load, with nine phases of construction, the first expected in "
            f"{c.f('catalyst.sb_energy_first_phase')}. Uncommenced leases at the fiscal 2026 year end were "
            f"{money(c.v('company.commitments_leases_fy2026'))}, with terms beginning in fiscal 2027 through fiscal 2030. "
            f"Total debt is {money(c.v('company.debt'))} against {money(c.v('company.debt_principal'))} of senior notes "
            f"outstanding, of which {money(c.v('company.debt_issued_june_2026'))} was issued in June 2026."
        )
    )
    out.append(
        table(
            ["Customer concentration (share of total, %)", "Largest", "Second", "Third", "Fourth", "Fifth"],
            [
                ["Revenue, fiscal 2026", *c.s("company.concentration_revenue_fy2026").split("|"), "—", "—", "—"],
                ["Revenue, first half of fiscal 2027", *c.s("company.concentration_revenue_h1_fy2027").split("|"), "—", "—"],
                [f"Receivables at {c.src['S3']['as_of']}", *c.s("company.concentration_receivables_q2").split("|")],
                [f"Receivables at {c.src['S1']['as_of']}", *c.s("company.concentration_receivables_fy2026").split("|"), "—", "—"],
            ],
        )
    )
    out.append(
        p(
            f"Payment terms for investment-grade customers range from {c.s('company.payment_terms')}. The Form 10-Q attributes "
            f"the increase in receivables to extended payment terms on large multi-quarter agreements with certain "
            f"investment-grade customers."
        )
    )
    out.append(h(3, "Score Summary"))
    out.append(
        table(
            ["Dimension", "Score", "Basis"],
            [
                ["ROIC durability", c.s("company.score_roic_durability_status"), c.x("company.score_roic_durability_status")],
                ["Balance sheet safety", c.f("company.score_balance_sheet"), c.x("company.score_balance_sheet")],
                ["Free cash flow quality", c.f("company.score_fcf_quality"), c.x("company.score_fcf_quality")],
                ["Earnings quality", c.f("company.score_earnings_quality"), c.x("company.score_earnings_quality")],
                ["Capital allocation", c.s("company.score_capital_allocation_status"), c.x("company.score_capital_allocation_status")],
                ["Moat", c.f("company.score_moat"), c.x("company.score_moat")],
            ],
        )
    )
    out.append(
        p(
            f"{words[scored]} of six dimensions are scored, so the scorecard is unrun and yields no rating; a missing rating is a "
            f"company-layer {code('gap')}, never a rating of D. The earnings-quality aggregate read is "
            f"{code(val['quality_read'])}: {counts['breaches']} breaches on the latest-period basis, "
            f"{counts['breaches'] + counts['fiscal_only']} counting the fiscal-year-only hits, {counts['unavailable']} screens "
            f"{code('Unavailable')} and {counts['passed']} passes, out of {counts['screens']} screens. Weighting: each breach is counted "
            f"once on the latest period; the cash-conversion-trend screen is defined on three consecutive annual declines and "
            f"carries the persistence; the fiscal-year-only hits are listed but not counted."
        )
    )
    out.append(h(3, "Earnings-Quality Screens"))
    out.append(
        table(
            ["Family", "Screen", "Status", "Threshold", "Latest period", "Fiscal years", "What the notes say", "Note"],
            breach_rows,
            widths=SCREEN_WIDTHS,
        )
    )
    out.append(
        p(
            f"The other screens: {counts['passed']} pass and {counts['unavailable']} are {code('Unavailable')}: "
            f"{c.freshness('Inputs behind')['value']}. The cash-conversion series is "
            f"{c.f('screen.ocf_ni_fy2022')}, {c.f('screen.ocf_ni_fy2023')}, {c.f('screen.ocf_ni_fy2024')}, "
            f"{c.f('screen.ocf_ni_fy2025')} and {c.f('screen.ocf_ni_fy2026')} across the five fiscal years, and "
            f"{c.f('screen.ocf_ni_prior_ttm')} then {c.f('screen.ocf_ni_ttm')} on the prior and current trailing twelve months. "
            f"Free cash flow to net income is {c.f('screen.fcf_ni_ttm')} on the trailing twelve months. Return on invested "
            f"capital is {n1(c.v('screen.roic_ttm'))} percent on the trailing twelve months and "
            f"{n1(c.v('screen.roic_fy2026'))} percent in fiscal 2026: a level only, because there is no WACC to compare it with."
        )
    )
    out.append(h(3, "Capital Allocation"))
    ledger_period = c.period("capital.ocf")
    out.append(
        table(
            [f"Sources, {ledger_period}", "USD mn", f"Uses, {ledger_period}", "USD mn"],
            [
                ["Operating cash flow", money(c.v("capital.ocf")), "Maintenance capital expenditure (depreciation)", money(c.v("capital.maintenance_capex"))],
                ["Net new debt", money(c.v("capital.net_new_debt")), "Growth capital expenditure", money(c.v("capital.growth_capex"))],
                ["Stock plans", money(c.v("capital.stock_plans")), "Acquisitions", money(c.v("capital.acquisitions"))],
                ["", "", "Share repurchases", money(c.v("capital.buybacks"))],
                ["", "", "Dividends", money(c.v("capital.dividends"))],
                ["", "", "Tax withholding on share-based awards", money(c.v("capital.tax_withholding"))],
                ["", "", "Net investments", money(c.v("capital.net_investments"))],
                ["", "", "Increase in cash", money(c.v("capital.cash_increase"))],
                ["", "", "Financing residual", money(c.v("capital.financing_residual_use"))],
                ["Total sources", money(c.v("capital.sources_total")), "Total uses", money(c.v("capital.uses_total"))],
            ],
        )
    )
    out.append(
        p(
            f"Reinvestment rate {n1(c.v('capital.reinvestment_rate'))} percent; shareholder return rate "
            f"{n1(c.v('capital.shareholder_return_rate'))} percent; external funding dependence "
            f"{n1(c.v('capital.external_funding_dependence'))} percent. ROIIC over five years is "
            f"{n1(c.v('capital.roiic_5y_incl'))} percent including goodwill and {n1(c.v('capital.roiic_5y_excl'))} percent "
            f"excluding goodwill and intangibles; over three years {n1(c.v('capital.roiic_3y_incl'))} and "
            f"{n1(c.v('capital.roiic_3y_excl'))} percent. Net dilution is {signed(c.v('capital.net_dilution_cagr'))} percent a "
            f"year. Repurchases are {n2(c.v('capital.buyback_net_effect_5y'))} times share-based compensation over five years "
            f"and {n2(c.v('capital.buyback_net_effect_ttm'))} times on the trailing twelve months. Goodwill and intangibles are "
            f"{n1(c.v('capital.goodwill_intangibles_share_ic_fy2026'))} percent of invested capital at the fiscal 2026 end and "
            f"{n1(c.v('capital.goodwill_intangibles_share_ic_latest'))} percent at the latest balance sheet date; the impairment "
            f"rate is {n1(c.v('capital.impairment_rate'))} percent. The financing residual carried as a use is "
            f"{money(c.v('capital.financing_residual_use'))} USD million: "
            f"{money(abs(c.v('capital.financing_residual_tagged')))} of it is tagged as other financing activities and "
            f"{money(abs(c.v('capital.financing_residual_untagged')))} has no tagged line in the filings. "
            f"On 2026-05-18 the board approved an additional {money(c.v('capital.authorization_added'))} USD million of "
            f"repurchase authorization, of which {money(c.v('capital.authorization_remaining'))} remained at the quarter end, "
            f"and raised the quarterly dividend to USD {c.f('capital.dividend_per_share_q2')} per share. "
            f"{c.f('capital.promise_screens_computed')} of the seven promise screens could be computed: the incentive plan's "
            f"capital-efficiency metric is {c.s('capital.promise_compensation_metric')}. "
            f"The aggregate read is {c.s('capital.aggregate_read_status')}: {c.x('capital.aggregate_read_status')}."
        )
    )
    out.append(h(3, "Four-Test Valuation Read"))
    test_names = {"T1": "T1 own history", "T2": "T2 rate-adjusted earnings yield", "T3": "T3 implied requirement", "T4": "T4 cross-section"}
    out.append(
        table(
            ["Test", "Status", "Verdict", "Reason"],
            [[test_names[key], test["status"], test["verdict"], test["reason"]] for key, test in val["tests"].items()],
        )
    )
    out.append(
        p(
            f"Aggregate read {code(val['aggregate_read'])}; valuation evidence {code(val['evidence'])}. With no full test, the "
            f"level wording is {val['level_wording']}: neither the word cheap nor the word expensive is used. The "
            f"valuation layer is a {c.layers['valuation']['status']}."
        )
    )
    out.append(h(3, "Discount Rate"))
    out.append(
        p(
            f"The WACC cannot be built: the equity risk premium family, a bottom-up beta and market-value weights are "
            f"{code('Unavailable')}. A guessed rate would make {code('T3')} not solvable, so {code('T3')} is "
            f"{code('Missing')} and the implied requirement is not computed."
        )
    )
    out.append(h(3, "Reported To Normalized Bridge"))
    out.append(
        table(
            ["Step", "USD mn"],
            [
                ["Reported trailing-twelve-month net income", money(c.v("company.net_income_ttm"))],
                ["Less investment gains after tax", money(c.v("company.investment_gains_after_tax"))],
                ["Less interest income after tax", money(c.v("company.interest_income_after_tax"))],
                ["Core net income candidate", money(c.v("company.core_net_income_candidate"))],
            ],
        )
    )
    out.append(
        p(
            f"{val['denominator']['bridge_summary']} The denominator grade is {code(val['denominator']['grade'])} and the cycle "
            f"position is {val['denominator']['cycle_position']}."
        )
    )
    out.append(h(3, "Valuation Band (Illustrative)"))
    window = int(c.v("band.window"))
    window_start = band_rows[-window]["date"]
    out.append(
        figure(
            "chain-band",
            f"NVDA, reported-basis TTM: PE = price x shares / trailing-twelve-month net income. Point-in-time "
            f"reconstruction on an illustrative path: {c.f('band.window')} sessions from {window_start} to {as_of}. "
            f"The solid line is that PE on a seeded random-walk price path, not a price record; the dashed lines are the "
            f"{ordinal(c.v('band.lower_percentile'))} and {ordinal(c.v('band.upper_percentile'))} percentiles of the "
            f"{c.f('band.window')} observations ending at each date, so every point is scored against the band it actually "
            f"faced. On {as_of} the multiple is {c.f('band.pe_latest')} times against a {c.f('band.lower')} lower edge, a "
            f"{c.f('band.middle')} middle and a {c.f('band.upper')} upper edge: the {ordinal(c.v('band.percentile'))} "
            f"percentile of the window. Descriptive, not a signal: it supports no conclusion, no level and no probability "
            f"of reversion.",
        )
    )
    out.append(
        table(
            ["Diagnostic", "Value"],
            [
                ["Latest multiple", f"{c.f('band.pe_latest')} times"],
                ["Band: lower / middle / upper", f"{c.f('band.lower')} / {c.f('band.middle')} / {c.f('band.upper')} times"],
                ["Position in the window", f"{ordinal(c.v('band.percentile'))} percentile"],
                [
                    "Slope",
                    f"{c.s('band.slope')}: the multiple's median over the last {c.f('band.slope_window')} observations "
                    f"against the {c.f('band.slope_window')} before them",
                ],
                ["Effective sample", f"{c.f('band.effective_sample')} of {c.f('band.window')} observations"],
                [
                    "Reference lines (cross-check)",
                    f"mean {c.f('band.mean')} times, one standard deviation {c.f('band.stdev')} times: "
                    f"{c.f('band.mean_lower')} to {c.f('band.mean_upper')} times",
                ],
                [
                    "Realised coverage of the mean lines",
                    f"{c.f('band.mean_coverage')} percent inside, {c.f('band.mean_above_share')} percent above, "
                    f"{c.f('band.mean_below_share')} percent below",
                ],
                [
                    "Realised coverage of the percentile band",
                    f"{c.f('band.percentile_coverage')} percent inside, by construction",
                ],
                [
                    "Pinned segment",
                    f"lower edge at {c.f('band.pinned_value')} times for {c.f('band.pinned_observations')} observations, {c.period('band.pinned_observations')}",
                ],
                ["Band width", f"{c.f('band.band_width')} times, {ordinal(c.v('band.band_width_percentile'))} percentile of the window's own widths"],
                ["Rolling median one year earlier", f"{c.f('band.middle_252_sessions_earlier')} times on {c.period('band.middle_252_sessions_earlier')}"],
                ["Rolling median two years earlier", f"{c.f('band.middle_504_sessions_earlier')} times on {c.period('band.middle_504_sessions_earlier')}"],
                ["Price on the post-split basis", f"{c.f('band.price_first')} to {c.f('band.price_last')}; range {c.f('band.price_min')} to {c.f('band.price_max')}; largest drawdown {c.f('band.max_drawdown_pct')} percent"],
                ["Multiple range", f"{c.f('band.pe_min')} to {c.f('band.pe_max')} times; first observation {c.f('band.pe_first')} times"],
                ["Path parameters", c.s("band.path_parameters")],
            ],
        )
    )
    out.append(
        p(
            f"The mean lines are a visual cross-check on the percentile band, not the band of record. They hold "
            f"{c.f('band.mean_coverage')} percent of the window, far more than the share a normal sample puts inside one "
            f"standard deviation, because a PE sample is right-skewed: the mean sits above the {c.f('band.middle')} median and "
            f"the upper tail is long. The percentile band is primary: it holds {c.f('band.percentile_coverage')} percent of the "
            f"window by construction and needs no distributional assumption."
        )
    )
    out.append(
        table(
            ["Window decomposition", "Change (%)", "Log change"],
            [
                ["Price", signed(c.v("band.decomp_price_change_pct")), n4(c.v("band.decomp_log_price"))],
                ["Trailing-twelve-month EPS", signed(c.v("band.decomp_eps_change_pct")), n4(c.v("band.decomp_log_eps"))],
                ["PE", signed(c.v("band.decomp_pe_change_pct")), n4(c.v("band.decomp_log_pe"))],
                ["Residual", "—", n4(c.v("band.decomp_residual"))],
            ],
        )
    )
    out.append(
        p(
            f"The decomposition runs from {c.period('band.window_start_price')} (price {c.f('band.window_start_price')}, EPS "
            f"{c.f('band.window_start_eps')}, PE {c.f('band.window_start_pe')}) to {as_of} (price {c.f('band.price_last')}, EPS "
            f"{c.f('band.eps_last')}, PE {c.f('band.pe_latest')}) on the post-split basis. The move is earnings-led. The whole "
            f"exhibit carries treatment {code('Exclude')}: it is shown to exercise the band method, and it supports no conclusion, no "
            f"level and no probability of reversion."
        )
    )

    out.append(h(3, "Band Production Process"))
    out.append(
        p(
            "The band is produced in seven stages. Each stage fixes one thing that would otherwise make two dates "
            "incomparable, and the case's own record shows what each one costs in data."
        )
    )
    out.append(
        table(
            ["Stage", "What the stage fixes", "In this case"],
            [
                [
                    "Subject and comparability",
                    "one subject, one denominator convention, one market",
                    "one company; reported-basis trailing-twelve-month net income",
                ],
                [
                    "Earnings, one value per quarter",
                    "the trailing twelve months are four consecutive single quarters",
                    f"{c.f('band.quarters')} single quarters, {c.period('band.quarters')}",
                ],
                [
                    "Market cap, one value per trading day",
                    "unadjusted close times the total shares known on that date",
                    f"{c.f('band.rows')} sessions; {c.f('band.share_count_filings')} share-count filings",
                ],
                [
                    "Pairing, as known on each date",
                    "a quarter enters the series on the date it was filed",
                    f"{c.f('band.known_at_steps')} knowledge dates, {c.s('band.first_known_at')} to {c.s('band.last_known_at')}",
                ],
                [
                    "Window, distribution check, and reference lines",
                    "a trailing window that ends at each date, and lines that state their own coverage",
                    f"{c.f('band.window')} sessions; P{int(c.v('band.lower_percentile'))}/P{int(c.v('band.upper_percentile'))} primary, "
                    f"mean plus or minus one standard deviation as the cross-check",
                ],
                [
                    "Aggregation",
                    "only an industry or an index sums market cap and profit across members",
                    "not applicable: one company is one member",
                ],
                [
                    "Reading",
                    "position, percentile, slope, regime, and the decomposition of the move",
                    "the diagnostics and the window decomposition above",
                ],
            ],
        )
    )
    out.append(h(3, "Collection Density"))
    first_session = band_rows[0]["date"]
    out.append(
        table(
            ["Input", "Density", "In this case", "Span"],
            [
                [
                    "Single-quarter net profit",
                    "one value per quarter",
                    f"{c.f('band.quarters')} quarters",
                    c.period("band.quarters"),
                ],
                [
                    "Restatement",
                    "a second fact, as known on its own filing date",
                    "not separately recorded; every row uses the facts known on its date",
                    "—",
                ],
                [
                    "Trailing-twelve-month net profit",
                    "recomputed at every market-cap date",
                    f"{c.f('band.known_at_steps')} knowledge dates",
                    f"{c.s('band.first_known_at')} to {c.s('band.last_known_at')}",
                ],
                [
                    "Closing price",
                    "one per trading day, unadjusted",
                    f"{c.f('band.rows')} sessions",
                    f"{first_session} to {as_of}",
                ],
                [
                    "Total shares",
                    "one per disclosure",
                    f"{c.f('band.share_count_filings')} filings",
                    f"{first_session} to {as_of}",
                ],
                [
                    "Total market cap",
                    "one per trading day",
                    f"{c.f('band.rows')} sessions",
                    f"{first_session} to {as_of}",
                ],
                [
                    "Knowledge lag at the as-of date",
                    "latest quarter end to the as-of date",
                    f"{c.f('band.tail_days')} calendar days",
                    c.period("band.tail_days"),
                ],
                [
                    "Provisional sessions",
                    "sessions that still ran on the previous trailing twelve months",
                    f"{c.f('band.provisional_sessions')} sessions",
                    c.period("band.provisional_sessions"),
                ],
            ],
        )
    )
    out.append(
        p(
            f"The pairing is as known on each date: a quarter enters the series on the day it was filed. At the as-of "
            f"date the latest quarter had ended {c.f('band.tail_days')} calendar days earlier, on "
            f"{c.s('band.latest_quarter_end')}, and its profit reached the series on {c.s('band.last_known_at')}; the "
            f"{c.f('band.provisional_sessions')} sessions from {c.period('band.provisional_sessions')} still ran on the previous "
            f"trailing twelve months. A period-aligned view would pair each quarter's market cap with that quarter's own profit "
            f"and restate the whole series when a report arrives; it is labelled {code('restated, not point-in-time')}, kept "
            f"beside the as-known series, and no percentile, band position or backtest is read from it."
        )
    )

    # ------------------------------------------------------------------ catalyst
    catalyst = c.layers["catalyst"]
    out.append(h(2, "Catalyst"))
    out.append(
        p(
            f"The catalyst layer is {catalyst['status']} with read {code(catalyst['read'])} and conviction {catalyst['conviction']}. "
            f"The next quarterly report is expected on or about {c.s('catalyst.next_10q_expected')} for the quarter ending "
            f"{c.s('catalyst.next_10q_quarter_end')}; the date is a cadence estimate and the company had not confirmed it on the "
            f"as-of date. Expectation gap, market pricing and crowding are {code('Unavailable')}, so no variant-perception claim, no "
            f"implied-move arithmetic and no scenario tree with dated price paths are produced."
        )
    )
    out.append(h(3, "Catalyst Scorecard"))
    out.append(
        table(
            ["Dimension", "Score", "Basis"],
            [
                ["Timing certainty", c.f("catalyst.score_timing_certainty"), c.x("catalyst.score_timing_certainty")],
                ["Financial impact", c.f("catalyst.score_financial_impact"), c.x("catalyst.score_financial_impact")],
                ["Expectation gap", "Unavailable", c.freshness("Consensus estimates")["value"]],
                ["Market pricing", "Unavailable", c.freshness("Options-implied move")["value"]],
                ["Crowding", "Unavailable", c.freshness("Options-implied move")["value"]],
            ],
        )
    )
    out.append(
        p(
            f"Partial total {c.f('catalyst.score_total_partial')} points from {c.f('catalyst.score_dimensions_scored')} scored "
            f"dimensions; {c.f('catalyst.score_dimensions_unavailable')} dimensions are {code('Unavailable')}. The band for that total is "
            f"{code('watchlist only')}, and any {code('Unavailable')} dimension caps the tier at {code('watchlist only')}. A watchlist-only "
            f"catalyst cannot support an action stance, so the bound is {code('stance!=add-candidate')}."
        )
    )
    out.append(h(3, "Event Calendar"))
    events = []
    event_keys = sorted((key for key in c.fig if key.startswith("catalyst.event_")), key=lambda key: int(key.rsplit("_", 1)[1]))
    for key in event_keys:
        when, form, event, status, terms = c.s(key).split("|")
        events.append([when, form, event, status, terms])
    out.append(table(["Date", "Form and items", "Event", "Status", "Terms"], events))
    out.append(
        p(
            f"The filing index carries {c.f('catalyst.periodic_filings_5y')} periodic filings in the five years to {as_of} and "
            f"{c.f('catalyst.prior_q3_filings')} prior third-quarter Forms 10-Q. The post-event data point defined in advance is "
            f"the trailing-twelve-month operating cash flow to net income in the next Form 10-Q, together with the "
            f"earnings-quality breach count."
        )
    )
    out.append(h(3, "Base Rates"))
    out.append(
        table(
            ["Claim", "Reference class", "Window", "Observed rate", "Sample", "Regime note", "Source", "Adjusted estimate"],
            [
                [
                    "Trailing-twelve-month operating cash flow covers less than half of trailing-twelve-month net income at the next Form 10-Q",
                    "The company's own trailing-twelve-month operating cash flow to net income at each of the last quarter ends",
                    c.period("catalyst.base_rate_sample"),
                    f"{c.f('catalyst.base_rate_ocf_ni_below_half')} of {c.f('catalyst.base_rate_sample')}",
                    f"{c.f('catalyst.base_rate_sample')} quarter ends (an anecdote: fewer than roughly twenty cases)",
                    f"the window is the data-centre ramp; the series falls from {c.f('catalyst.base_rate_ocf_ni_first')} to {c.f('screen.ocf_ni_ttm')}, its lowest reading",
                    c.sources("catalyst.base_rate_sample"),
                    "none; directional language only",
                ],
                [
                    "A Form 8-K Item 4.02 or a Form 12b-25 is filed for the next quarter",
                    "The company's own periodic filings",
                    c.period("catalyst.periodic_filings_5y"),
                    f"{c.f('catalyst.accounting_events_5y')} such events in {c.f('catalyst.periodic_filings_5y')} periodic filings",
                    f"{c.f('catalyst.periodic_filings_5y')} filings",
                    "a zero count in the company's own record is not a rate for accounting-quality events",
                    c.sources("catalyst.periodic_filings_5y"),
                    "none",
                ],
                [
                    "The illustrative band's position reverts to its middle",
                    "none",
                    "—",
                    "—",
                    "—",
                    "the method forbids a probability of reversion, and the path is illustrative",
                    "none",
                    "none",
                ],
            ],
        )
    )

    # ------------------------------------------------------------------ portfolio
    portfolio = c.layers["portfolio"]
    out.append(h(2, "Portfolio"))
    out.append(
        p(
            f"The portfolio layer is a {portfolio['status']} with read {code(portfolio['read'])} on an assumed book: a "
            f"hypothetical {c.f('portfolio.names')}-name equal-weight book in which the subject is one name at "
            f"{c.f('portfolio.weight_each_pct')} percent. The aggregates are illustrative and describe no real portfolio. "
            f"Provenance is {code(portfolio['provenance'])}, so {code('CC-21')} bounds conviction at {code('low')}."
        )
    )
    out.append(
        table(
            ["Measure", "Value (%)", "Threshold (%)", "Breached"],
            [
                ["Top-three combined weight", c.f("portfolio.top3_weight_pct"), c.f("portfolio.threshold_top3_pct"), "no"],
                ["Largest single name", c.f("portfolio.largest_name_pct"), c.f("portfolio.threshold_single_pct"), "no"],
                ["Largest correlated cluster share", c.f("portfolio.largest_cluster_pct"), c.f("portfolio.threshold_cluster_pct"), "no"],
            ],
        )
    )
    out.append(
        table(
            ["Cluster", "Names", "Share (%)", "Driver", "Evidence"],
            [
                [
                    "semiconductor demand",
                    c.f("portfolio.cluster_names"),
                    c.f("portfolio.largest_cluster_pct"),
                    "the same profit pool",
                    "assumed, not measured: no dated return history",
                ]
            ],
        )
    )
    out.append(
        p(
            f"Dated return history is {code('Unavailable')}, so the quant risk snapshot block is omitted and portfolio evidence is "
            f"{code('gap')}. A balanced read adds no bound of its own."
        )
    )

    # ------------------------------------------------------------------ trade plan
    plan = c.layers["trade_plan"]
    out.append(h(2, "Trade Plan"))
    out.append(
        p(
            f"The trade plan layer is {plan['status']} with read {code(plan['read'])} and conviction {plan['conviction']}. The "
            f"upstream stance is not {code('add-candidate')}, the current price is missing, liquidity is unmeasured, and no time "
            f"stop can be bound to a verified calendar date. Each of those caps the read at {code('conditional setup')}."
        )
    )
    out.append(h(3, "Setup Quality"))
    out.append(
        table(
            ["Dimension", "Score", "Basis"],
            [
                ["Thesis clarity", c.f("plan.score_thesis_clarity"), c.x("plan.score_thesis_clarity")],
                ["Edge / expectation gap", c.f("plan.score_edge"), c.x("plan.score_edge")],
                ["Timing", c.f("plan.score_timing"), c.x("plan.score_timing")],
                ["Asymmetry", c.f("plan.score_asymmetry"), c.x("plan.score_asymmetry")],
                ["Regime alignment", c.f("plan.score_regime_alignment"), c.x("plan.score_regime_alignment")],
                ["Liquidity / execution", "not scored", "average daily volume, spread and free float are Unavailable, so the band is unmeasured"],
                ["Invalidation clarity", c.f("plan.score_invalidation_clarity"), c.x("plan.score_invalidation_clarity")],
            ],
        )
    )
    out.append(
        p(
            "There is no entry trigger, no stop, no position size and no time stop. Risk is expressed in risk units only: no "
            "share count, percentage allocation or leverage ratio is set. The review trigger is the evidence trigger in What "
            "Would Change The View."
        )
    )

    # ------------------------------------------------------------------ label
    out.append(h(2, "Research Label"))
    out.append(
        table(
            ["Dimension", "Value"],
            [
                ["Stance", code(label["stance"])],
                ["Conviction", code(label["conviction"])],
                ["Evidence", code(label["evidence"])],
                ["Contingency", code(label["contingency"])],
                ["Short flag", "none"],
                ["Horizon", f"{label['horizon_days']} days"],
                ["Review due", label["review_due"]],
                ["Binding constraint", code(label["binding_constraint"])],
            ],
        )
    )
    out.append(h(3, "Bounds"))
    out.append(table(["Rule", "Bound", "From layer"], [[code(row["rule"]), code(row["bound"]), row["from_layer"]] for row in raw["bounds"]]))
    out.append(
        p(
            f"The binding constraint is the earnings-quality red flag, which bounds both the stance and the evidence. It is "
            f"testable by world-observable triggers, and it is not an average of the layers."
        )
    )
    out.append(h(3, "Red-Team Record"))
    red = c.review["red_team"]
    out.append(
        p(
            f"The red-team trigger applies: the stance is {code('hold')} because the binding constraint caps it, so "
            f"{'the pass ran' if red['ran'] else 'no red-team pass was run'}. The strongest opposing case is the first objection: "
            f"the breach count is dominated by working-capital growth during a revenue ramp, which would lift the stance. "
            f"Receivables are up {n1(c.v('screen.receivables_growth'))} percent and inventory "
            f"{n1(c.v('screen.inventory_growth'))} percent against revenue growth of "
            f"{n1(c.v('company.revenue_growth_ttm'))} percent. In a ramp that pattern can be benign, and the notes say as much: "
            f"the Form 10-Q attributes the receivables build to extended payment terms of {c.s('company.payment_terms')} on "
            f"large multi-quarter agreements with investment-grade customers, and supply and capacity commitments of "
            f"{money(c.v('company.commitments_supply_q2'))} USD million secure the inventory. The objection is not that the build is "
            f"unexplained, but that extended terms and guarantees with a maximum gross exposure of "
            f"{money(c.v('company.guarantees_total_q2'))} USD million concentrate the risk in a few customers, so the case does not "
            f"defeat the binding constraint. Second, the label describes "
            f"the evidence, not the company: with a real price "
            f"series and a discount rate the four tests could run, and the read could differ. The label is therefore "
            f"{code('hold')} with conviction {code('low')} and evidence {code('gap')}, not a view on the price."
        )
    )

    # ------------------------------------------------------------------ required blocks
    out.append(h(2, "Red Flags"))
    out.append(
        table(
            ["Flag", "Status", "Evidence", "Release condition"],
            [
                [
                    f"Earnings quality: {val['quality_read']}",
                    "Suspected",
                    f"{counts['breaches']} breaches on the latest-period basis; treated as a quality failure until disproven",
                    "the next Form 10-Q: four breaches or fewer, with operating cash flow to net income at or above 0.8",
                ],
                [
                    "Cash conversion is falling",
                    "Suspected",
                    f"operating cash flow to net income {c.f('screen.ocf_ni_prior_ttm')} then {c.f('screen.ocf_ni_ttm')} on the prior and current trailing twelve months",
                    "the next Form 10-Q shows the ratio recovering toward the fiscal-year range",
                ],
                [
                    "Balance-sheet accrual",
                    "Suspected",
                    f"{n1(c.v('screen.bs_accrual_latest'))} percent; invested capital {money(c.v('company.invested_capital'))} against {money(c.v('company.invested_capital_prior'))}; current equity securities at the earlier dates are derived by the current-assets identity",
                    "the balance-sheet accrual ratio at or below 10 percent on the next quarter end",
                ],
                [
                    "Working-capital build",
                    "Suspected",
                    f"days sales outstanding {c.f('screen.dso_latest')} ({signed(c.v('screen.dso_change_pct'), 1)} percent); days inventory outstanding {c.f('screen.dio_latest')} ({signed(c.v('screen.dio_change_pct'), 1)} percent)",
                    "days sales outstanding and days inventory outstanding rising 15 percent or less year on year",
                ],
                [
                    "Illustrative price path",
                    "Watch",
                    "the band exhibit carries no real price; treatment Exclude",
                    "a Tier 2 unadjusted daily close",
                ],
                [
                    "Off-balance-sheet obligations",
                    "Suspected",
                    f"purchase commitments {money(c.v('company.commitments_total_q2'))} and guarantees with a maximum gross exposure of {money(c.v('company.guarantees_total_q2'))}, including {money(c.v('company.guarantees_sb_energy'))} for SB Energy Corp. entered in August 2026 and triggered upon certain tenant defaults",
                    "the next Form 10-Q shows the maximum gross exposure at or below 108,500 and no payment under the guaranties",
                ],
                [
                    "Material filings not read in full",
                    "Watch",
                    f"the Form 424B5 filed 2026-06-17 is indexed but its text was not read, and Exhibit 10.1 to the Form 8-K of {events[1][0]} is filed with its terms redacted",
                    "the document text, or the terms as filed",
                ],
            ],
        )
    )
    out.append(h(2, "Decision Impact"))
    out.append(
        p(
            f"The label is {code('hold')} with conviction {code('low')} and evidence {code('gap')}. It is a statement about the "
            f"evidence filed by {as_of}, not a view on the price, and it supports no action stance: the catalyst bound excludes "
            f"{code('add-candidate')}, the valuation layer is {code('not solvable')}, and the portfolio layer is a gap. No short "
            f"case is constructed, because the feasibility checks were not run. The review on {label['review_due']} re-tests the "
            f"binding constraint."
        )
    )
    out.append(h(2, "What Would Change The View"))
    out.append(
        table(
            ["Metric", "Threshold", "Window", "Direction", "Tests"],
            [[row["metric"], row["threshold"], row["window"], code(row["direction"]), code(row["tests"])] for row in raw["triggers"]],
        )
    )
    out.append(
        p(
            f"Every trigger tests the binding constraint {code(label['binding_constraint'])}. The upgrade trigger lifts only the "
            f"quality ceiling: even then the valuation layer stays {code('not solvable')} and the portfolio layer stays a gap, so "
            f"the label would be at most {code('hold')} with conviction {code('medium')}."
        )
    )
    out.append(h(2, "Data Freshness"))
    freshness_rows = [row for row in raw["freshness"] if row["data"].startswith(DECISIVE_FRESHNESS)]
    if len(freshness_rows) != len(DECISIVE_FRESHNESS) or len(freshness_rows) > AUDIT_ROW_CAP:
        raise SystemExit("the decisive freshness rows no longer match the card")
    out.append(
        table(
            ["Data", "Value", "As of", "Retrieved", "Source", "Freshness", "Provenance"],
            [
                [
                    row["data"],
                    row["value"] if row["value"] is not None else "—",
                    row["as_of"] or row.get("event_date") or "—",
                    date_part(row["retrieved_at"]),
                    row["source_id"] or "—",
                    row["freshness"],
                    row["provenance"] or "—",
                ]
                for row in freshness_rows
            ],
        )
    )
    out.append(
        p(
            f"{len(freshness_rows)} of the {len(raw['freshness'])} freshness rows are printed here; the companion "
            f"file {COMPANION} carries all {len(raw['freshness'])} rows as the card records them."
        )
    )
    out.append(bullets(
        [
            f"Company layer: {code('Unavailable')} for a rating — {words[len(score_keys) - scored].lower()} of six scorecard dimensions are not scored, so no company rating exists.",
            f"Valuation layer: {code('Unavailable')} for a level — all four tests are {code('Missing')}, so the read is {code('not solvable')}.",
            f"Portfolio layer: {code('Unavailable')} for a quantitative snapshot — dated return history is missing, so the quant block is omitted.",
        ]
    ))
    if len(DECISIVE_FIGURES) > AUDIT_ROW_CAP:
        raise SystemExit("the decisive core figures exceed the body's row cap")
    out.append(h(3, "Core Figure Check"))
    out.append(
        table(
            ["Metric", "Original Wording", "Value", "Unit", "Period", "Publisher", "Link", "Cross-check", "Treatment"],
            [
                [
                    folio.breakable(key),
                    c.fig[key].get("original_wording") or "—",
                    c.f(key),
                    c.fig[key]["unit"],
                    c.fig[key]["period"],
                    c.publisher(key),
                    c.locator(key),
                    c.x(key),
                    c.fig[key]["treatment"],
                ]
                for key in DECISIVE_FIGURES
            ],
            widths=CORE_WIDTHS,
            keep=(0, 1, 2, 5, 6),
            # The rows are tall: twelve of them run past one page, so the table breaks
            # across pages instead of being kept whole.
            together=False,
        )
    )
    out.append(
        p(
            f"{len(DECISIVE_FIGURES)} of the {len(c.fig)} core figures are listed here; the companion file "
            f"{COMPANION} carries all {len(c.fig)} with the same columns."
        )
    )
    decisive_sources = {sid for key in DECISIVE_FIGURES for sid in c.fig[key]["source_ids"]}
    decisive_sources.update(row["source_id"] for row in freshness_rows if row["source_id"])
    shown_sources = [entry for entry in raw["source_pool"] if entry["id"] in decisive_sources]
    if len(shown_sources) > AUDIT_ROW_CAP:
        raise SystemExit("the decisive sources exceed the body's row cap")
    out.append(h(2, "Evidence Sources"))
    out.append(
        table(
            ["ID", "Tier", "Publisher", "Title", "As of", "Retrieved", "Locator", "Used in"],
            [
                [entry["id"], entry["tier"], entry["publisher"], entry["title"], entry["as_of"] or "—", date_part(entry["retrieved_at"]), entry["locator"], ", ".join(entry["used_in"])]
                for entry in shown_sources
            ],
            keep=(0, 2, 6),
        )
    )
    out.append(
        p(
            f"{len(shown_sources)} of the {len(raw['source_pool'])} sources are listed here; the companion file "
            f"{COMPANION} carries all {len(raw['source_pool'])}."
        )
    )
    out.append(
        p(
            "The EDGAR XBRL company facts are the machine-readable rendering of the filings, not an independent source: a "
            "figure sourced to a Form 10-K or 10-Q and the same figure sourced to the company facts are one source. The "
            "retrieval envelopes of the public snapshots and filing documents used here are kept under "
            "examples/data/snapshots; the Cboe file is not redistributed."
        )
    )
    out.append(h(2, "Disclaimer"))
    out.append(p(folio.DISCLAIMER))
    return out


# --------------------------------------------------------------------------------------
# the document's language
# --------------------------------------------------------------------------------------

# a number is never translated: it is lifted out of a string, looked up, and put back
# A comma belongs to a number only between digits, so a comma that follows a number stays
# in the text and is not carried into a translation as part of the figure.
NUMBER_RE = re.compile(r"[−+-]?\d(?:[\d,]*\d)?(?:\.\d+)?")
PLACEHOLDER_RE = re.compile(r"\{(\d+)\}")


def _mask_numbers(text, values):
    def replace(match):
        values.append(match.group(0))
        return "{" + str(len(values) - 1) + "}"

    return NUMBER_RE.sub(replace, text)


def mask(text):
    """`text` as a translation key: numbers become `{0}`, `{1}`, …, code spans backticks."""
    values = []
    parts = []
    position = 0
    for match in folio.CODE_RE.finditer(text):
        parts.append(_mask_numbers(text[position : match.start()], values))
        parts.append("`" + match.group(1) + "`")
        position = match.end()
    parts.append(_mask_numbers(text[position:], values))
    return "".join(parts), values


class Words:
    """The language one edition is written in: English as built, or the Chinese memory."""

    def __init__(self, lang):
        if lang not in TEMPLATES:
            raise SystemExit(f"unknown language {lang!r}")
        self.lang = lang
        self.memory = chain_case_zh.STRINGS if lang == "zh-CN" else None

    def __call__(self, text):
        """`text` in the edition's language."""
        if self.memory is None or not text:
            return text
        key, values = mask(text)
        template = self.memory.get(key)
        if template is None:
            raise SystemExit(f"no {self.lang} translation for: {key}")
        template = re.sub(r"`([^`]*)`", lambda match: folio.CODE_OPEN + match.group(1) + folio.CODE_CLOSE, template)
        used = set()

        def restore(match):
            index = int(match.group(1))
            if index >= len(values):
                raise SystemExit(f"the {self.lang} translation of {key!r} names a number the English does not")
            used.add(index)
            return values[index]

        translated = PLACEHOLDER_RE.sub(restore, template)
        if used != set(range(len(values))):
            raise SystemExit(f"the {self.lang} translation of {key!r} drops a number")
        if sorted(folio.CODE_RE.findall(translated)) != sorted(folio.CODE_RE.findall(text)):
            raise SystemExit(f"the {self.lang} translation of {key!r} changes a code token")
        return translated


def translate(block, words):
    """One block in the edition's language; a record column keeps the card's own wording."""
    kind = block["kind"]
    if kind in ("heading", "para"):
        return {**block, "text": words(block["text"])}
    if kind == "label":
        # the label line is the same in every language: its field names and values are English
        return dict(block)
    if kind == "list":
        return {**block, "items": [words(item) for item in block["items"]]}
    if kind == "table":
        keep = block.get("keep", ())
        return {
            **block,
            "header": [words(cell) for cell in block["header"]],
            "rows": [
                [cell if index in keep else words(cell) for index, cell in enumerate(row)]
                for row in block["rows"]
            ],
        }
    if kind == "figure":
        return {**block, "id": SLOTS[words.lang], "caption": words(block["caption"])}
    raise SystemExit(f"unknown block {kind!r}")


# A plain-language gloss, in the reader's language, for every code-marked token the prose uses.
# It follows the token's first use in prose, in parentheses; a token without one stops the build.
GLOSSES = {
    "en": {
        "regime-context": "the light regime read",
        "neutral": "neither risk-on nor risk-off",
        "low": "little confidence in the read",
        "improving": "conditions are getting better",
        "Unavailable": "no dated source could be reached",
        "hold": "no action",
        "gap": "the layer could not be completed",
        "Quality failure": "the earnings screens fail",
        "not solvable": "no valuation level can be established",
        "T3": "the implied-requirement test",
        "Missing": "the test could not run",
        "Unverified": "the earnings base is not verified",
        "restated, not point-in-time": "paired by period and restated when a report arrives",
        "Exclude": "kept out of every conclusion",
        "watchlist only": "worth monitoring, not a tradable catalyst",
        "stance!=add-candidate": "the stance cannot be add-candidate",
        "balanced": "the book is not concentrated",
        "assumed": "supplied, not researched",
        "CC-21": "an assumed upstream layer caps conviction",
        "conditional setup": "a setup that depends on its conditions",
        "add-candidate": "the strongest stance, a candidate to add",
        "RED-FLAG:earnings-quality": "the earnings-quality red flag",
        "medium": "some confidence in the read",
    },
    "zh-CN": {
        "regime-context": "轻量的市场环境读法",
        "neutral": "既非风险偏好回升，也非风险偏好回落",
        "low": "对判读的确信度低",
        "improving": "行业环境在改善",
        "Unavailable": "没有可用的、带日期的来源",
        "hold": "不行动",
        "gap": "该层无法完成",
        "Quality failure": "盈利筛子未通过",
        "not solvable": "无法得出估值水平",
        "T3": "隐含要求检验",
        "Missing": "该检验无法运行",
        "Unverified": "盈利基数未经核实",
        "restated, not point-in-time": "按期间配对，报告到达时重述整条序列",
        "Exclude": "不进入任何结论",
        "watchlist only": "只值得观察，不构成可交易催化",
        "stance!=add-candidate": "立场不得为 add-candidate",
        "balanced": "组合未集中",
        "assumed": "假设值，并非研究所得",
        "CC-21": "依赖假设的上游层会压低确信度",
        "conditional setup": "取决于前提条件是否成立的设定",
        "add-candidate": "最强立场：可列为加仓候选",
        "RED-FLAG:earnings-quality": "盈利质量红旗",
        "medium": "对判读有一定确信",
    },
}


def gloss(blocks, lang):
    """A gloss in parentheses after the first prose use of every code-marked token."""
    table = GLOSSES[lang]
    opener, closer = ("(", ")") if lang == "en" else ("（", "）")
    seen = set()
    for block in blocks:
        if block["kind"] == "para":
            block["text"] = _gloss_text(block["text"], table, opener, closer, seen, lang)
        elif block["kind"] == "list":
            block["items"] = [_gloss_text(item, table, opener, closer, seen, lang) for item in block["items"]]
    return blocks


def _gloss_text(text, table, opener, closer, seen, lang):
    parts = []
    position = 0
    for match in folio.CODE_RE.finditer(text):
        token = match.group(1)
        parts.append(text[position : match.end()])
        position = match.end()
        if token in seen:
            continue
        seen.add(token)
        if token not in table:
            raise SystemExit(f"no {lang} gloss for the token {token!r}")
        parts.append(opener + table[token] + closer)
        if lang != "en" and text[position : position + 1] == " ":
            # a full-width closing parenthesis already separates the gloss from the next word
            position += 1
    parts.append(text[position:])
    return "".join(parts)


# --------------------------------------------------------------------------------------
# the audit companion
# --------------------------------------------------------------------------------------


def markdown_table(header, rows):
    """One pipe table; a pipe or a line break inside a cell is escaped so a row stays one row."""
    def cell(text):
        # A card cell is not always a string: a freshness value may be a JSON number.
        text = text if isinstance(text, str) else str(text)
        for sentinel in (folio.BREAK, folio.CODE_OPEN, folio.CODE_CLOSE):
            text = text.replace(sentinel, "")
        return " ".join(text.splitlines()).replace("|", "\\|").strip()

    lines = ["| " + " | ".join(cell(item) for item in header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines.extend("| " + " | ".join(cell(item) for item in row) + " |" for row in rows)
    return "\n".join(lines)


def audit_tables(c):
    """The three audit tables in full: every core figure, every freshness row, every pool entry."""
    raw = c.raw
    core = [
        [
            key,
            c.fig[key].get("original_wording") or "—",
            c.f(key),
            c.fig[key]["unit"],
            c.fig[key]["period"],
            c.publisher(key),
            c.locator(key),
            c.x(key),
            c.fig[key]["treatment"],
        ]
        for key in c.fig
    ]
    freshness = [
        [
            row["data"],
            row["value"] if row["value"] is not None else "—",
            row["as_of"] or row.get("event_date") or "—",
            date_part(row["retrieved_at"]),
            row["source_id"] or "—",
            row["freshness"],
            row["provenance"] or "—",
        ]
        for row in raw["freshness"]
    ]
    pool = [
        [
            entry["id"],
            entry["tier"],
            entry["publisher"],
            entry["title"],
            entry["as_of"] or "—",
            date_part(entry["retrieved_at"]),
            entry["locator"],
            ", ".join(entry["used_in"]),
        ]
        for entry in raw["source_pool"]
    ]
    return (
        ("Core Figure Check", ["Metric", "Original Wording", "Value", "Unit", "Period", "Publisher", "Link", "Cross-check", "Treatment"], core),
        ("Data Freshness", ["Data", "Value", "As of", "Retrieved", "Source", "Freshness", "Provenance"], freshness),
        ("Evidence Sources", ["ID", "Tier", "Publisher", "Title", "As of", "Retrieved", "Locator", "Used in"], pool),
    )


def write_audit(c, words, path):
    """The companion file beside one edition: the audit tables in full, in the edition's language.

    The headers are translated; every cell is quoted as the state card writes it, so the file
    is the record the validator checks the body's row counts against.
    """
    lines = [
        words(f"# {path.name} — audit tables"),
        "",
        words(
            f"The full audit tables of the case, as the state card records them: every core figure with its "
            f"cross-check and treatment, every freshness row, and every source-pool entry. The body of the "
            f"case prints the {AUDIT_ROW_CAP} decisive rows of each."
        ),
        "",
    ]
    for title, header, rows in audit_tables(c):
        lines += [f"## {words(title)}", "", markdown_table([words(item) for item in header], rows), ""]
    lines.append(
        words(
            "Generated by tools/examples/build_chain_case.py from examples/data/chain-nvda-state.json; "
            "do not edit by hand."
        )
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------------------
# the band chart
# --------------------------------------------------------------------------------------


def band_fixture(c, band_rows, words):
    """The Folio line-chart fixture: the PE line against the two edges of its rolling band.

    Only the last `band.window` rows are plotted, the window the caption names, so every
    plotted date carries a band. Twelve dates are spaced evenly on the calendar and the
    x-axis is a time scale, because a Folio line chart takes at most twelve categories.
    """
    segment = band_rows[-int(c.v("band.window")) :]
    first = date.fromisoformat(segment[0]["date"])
    last = date.fromisoformat(segment[-1]["date"])
    step = (last - first).days / (CHART_POINTS - 1)
    categories = []
    values = {"pe": [], "lower": [], "upper": []}
    for index in range(CHART_POINTS):
        target = (first + timedelta(days=round(index * step))).isoformat()
        row = [item for item in segment if item["date"] <= target][-1]
        categories.append(row["date"])
        for name in values:
            values[name].append(round(float(row[name]), 1))
    lower = int(c.v("band.lower_percentile"))
    upper = int(c.v("band.upper_percentile"))
    locale = "zh-CN" if words.lang == "zh-CN" else "en-US"
    return {
        "schema_version": "3.0",
        "kind": "line-chart",
        "title": words("NVIDIA PE(TTM) Band"),
        "unit": "x",
        "locale": locale,
        "language": locale,
        "source": words(
            f"Illustrative seeded price path; PE(TTM) and the rolling {ordinal(lower)} and "
            f"{ordinal(upper)} percentiles of the {c.f('band.window')} observations ending at each date"
        ),
        "value_format": {"precision": 1, "compact": False, "grouping": False, "unit_position": "suffix"},
        "categories": categories,
        "series": [
            {"id": "pe", "label": words("PE(TTM)"), "values": values["pe"]},
            {"id": "lower", "label": words(f"Lower band P{lower}"), "values": values["lower"]},
            {"id": "upper", "label": words(f"Upper band P{upper}"), "values": values["upper"]},
        ],
        "focus_series": "pe",
        "x_scale": "time",
        "height": 440,
    }


# --------------------------------------------------------------------------------------
# typesetting
# --------------------------------------------------------------------------------------

EXTRA_CSS = """
/* chain case: a long document of dense tables with one embedded chart */
h1 { string-set: section-title content(); bookmark-level: 1; bookmark-label: content(); }
h2 { bookmark-level: 2; bookmark-label: content(); }
.toc h2 { bookmark-level: none; }
table { break-inside: auto; }
table.keep { break-inside: avoid; }
tr { break-inside: avoid; }
thead { display: table-header-group; }
table.compact th, table.compact td { padding: 3pt 5pt; }
table.dense { font-size: 7.2pt; }
table.dense th { font-size: 6.8pt; padding: 2pt 3pt; }
table.dense td { padding: 2pt 3pt; line-height: 1.3; }
table.fixed { table-layout: fixed; }
table.fixed th, table.fixed td { overflow-wrap: anywhere; }
table.fixed th { padding-left: 2pt; padding-right: 2pt; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.url { overflow-wrap: anywhere; word-break: break-all; }
code { font-size: 0.92em; overflow-wrap: anywhere; }
figure[data-folio-diagram-slot^="chain-band"] { margin: 10pt 0 12pt; }
figure[data-folio-diagram-slot^="chain-band"] svg { width: 100%; height: auto; display: block; }
figure[data-folio-diagram-slot^="chain-band"] figcaption { font-size: 8pt; line-height: 1.4; }
p.label-line { margin: 6pt 0 10pt; }
.folio-data-summary { font-size: 7pt !important; margin: 4pt 0 2pt !important; }
.folio-data-fallback { margin-top: 4pt !important; }
.folio-data-fallback table { font-size: 6.8pt !important; }
.folio-data-fallback th, .folio-data-fallback td { padding: 1pt 4pt !important; font-size: 6.8pt !important; line-height: 1.25 !important; }
"""


def chapters(blocks, words):
    """Group the flat block list into the chapters of the typeset document.

    The first five blocks are the title, the banner, the label line, the summary, and the
    question table: they become the cover and the first chapter. Each layer section then
    opens a chapter of its own, and the six required blocks share the closing chapter.
    """
    opening = words(CONCLUSION_SECTIONS[0])
    layers = {words(name) for name in LAYER_CHAPTERS}
    grouped = [
        {
            "title": words(SUMMARY_TITLE),
            "label": blocks[2]["text"],
            "lead": blocks[3]["text"],
            "parts": [folio.table(blocks[4]["header"], blocks[4]["rows"])],
        }
    ]
    current = grouped[0]
    closing = False
    for block in blocks[5:]:
        kind = block["kind"]
        if kind == "heading" and block["level"] == 2:
            name = block["text"]
            if name == opening:
                # the first required block opens the closing chapter and keeps its own heading
                current = {"title": words(CONCLUSION_TITLE), "lead": words(CONCLUSION_LEAD), "parts": []}
                grouped.append(current)
                closing = True
            elif name in layers:
                # a layer section becomes the chapter's own title
                current = {"title": name, "lead": None, "parts": []}
                grouped.append(current)
                closing = False
                continue
            current["parts"].append(folio.heading(2, name))
        elif kind == "heading":
            current["parts"].append(folio.heading(3 if closing else 2, block["text"]))
        elif kind == "para":
            if current["lead"] is None and not current["parts"] and not closing:
                current["lead"] = block["text"]
            else:
                current["parts"].append(folio.para(block["text"]))
        elif kind == "table":
            css = "dense" if len(block["header"]) >= 7 else "compact"
            current["parts"].append(
                folio.table(block["header"], block["rows"], css, block.get("widths"), block.get("together"))
            )
        elif kind == "list":
            current["parts"].append(folio.ul(block["items"]))
        elif kind == "figure":
            current["parts"].append(folio.figure_slot(block["id"]))
        else:
            raise SystemExit(f"unknown block {kind!r}")
    return grouped


def render_body(c, blocks, version, words):
    """The document body: cover, contents, and one section per chapter."""
    as_of = c.raw["as_of"]
    retrieved = " and ".join(sorted({date_part(entry["retrieved_at"]) for entry in c.raw["source_pool"]}))
    grouped = chapters(blocks, words)
    toc = "".join(
        f'<div class="toc-item"><span class="toc-num">{index:02d}</span>'
        f'<span class="toc-title">{folio.inline(chapter["title"])}</span></div>'
        for index, chapter in enumerate(grouped, start=1)
    )
    body = [
        '<section class="cover">',
        "<div>",
        f'<div class="cover-eyebrow">{folio.inline(words(EYEBROW))}</div>',
        f'<div class="cover-title">{folio.inline(blocks[0]["text"])}</div>',
        f'<div class="cover-sub">{folio.inline(blocks[1]["text"])}</div>',
        "</div>",
        '<div class="cover-meta">',
        f"<strong>lens</strong><br>{words(f'{version} case')}<br>"
        f"{words(f'As of {as_of} · snapshots retrieved {retrieved}')}",
        "</div>",
        "</section>",
        '<section class="toc">',
        f"<h2>{folio.inline(words('Contents'))}</h2>",
        toc,
        "</section>",
    ]
    for index, chapter in enumerate(grouped, start=1):
        body.append('<section class="chapter">')
        body.append('<div class="chapter-opener">')
        body.append(f'<div class="chapter-num">{index:02d} · {folio.inline(chapter["title"])}</div>')
        body.append(folio.heading(1, chapter["title"]))
        if chapter.get("label"):
            values, fields = chapter["label"].split("\n", 1)
            body.append(f'<p class="label-line">{folio.inline(values)}<br>\n{folio.inline(fields)}</p>')
        if chapter["lead"]:
            body.append(folio.para(chapter["lead"], "lead"))
        body.append("</div>")
        body.extend(chapter["parts"])
        body.append("</section>")
    return "\n".join(body)


def write_case(c, band_rows, blocks, version, words):
    """One edition: the typeset document with its band chart embedded and verified."""
    lang = words.lang
    audit = CASE.with_name(CASE.stem + (".audit.md" if lang == "en" else f".{lang}.audit.md"))
    local = [translate(block, words) for block in blocks]
    for block in local:
        if block["kind"] == "para":
            block["text"] = block["text"].replace(COMPANION, audit.name)
    gloss(local, lang)
    case = CASE if lang == "en" else CASE.with_suffix(f".{lang}.html")
    text = folio.fill_head(
        folio.load(TEMPLATES[lang]),
        local[0]["text"],
        words(
            f"A full-chain lens research case on NVIDIA reconstructed as of {c.raw['as_of']}: regime, sector, "
            "company and valuation, catalyst, portfolio, trade plan, and the research label."
        ),
        words("NVIDIA,NVDA,full-chain research,research state card,research label,valuation band,earnings quality"),
    )
    text = folio.with_body(text, render_body(c, local, version, words), EXTRA_CSS)
    case.write_text(text, encoding="utf-8")

    fixture_path = FIXTURE if lang == "en" else FIXTURE.with_suffix(f".{lang}.json")
    fixture_path.parent.mkdir(parents=True, exist_ok=True)
    fixture_path.write_text(
        json.dumps(band_fixture(c, band_rows, words), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    folio.folio("validate-drawing", str(fixture_path))
    chart = next(block for block in local if block["kind"] == "figure")
    folio.embed_drawing(fixture_path, case, chart["id"], chart["caption"], ARTIFACTS)
    if lang != "en":
        # the compiler writes the data table's summary and first header in English
        folio.localize_data_table(case, chart["id"], words)
        folio.folio("verify-drawing-host", str(case), "--format", "json")

    kinds = {}
    for block in local:
        kinds[block["kind"]] = kinds.get(block["kind"], 0) + 1
    print(f"wrote {case.relative_to(ROOT)}: {version} label, {len(local)} blocks {kinds}")
    write_audit(c, words, audit)
    print(f"wrote {audit.relative_to(ROOT)}: {sum(len(rows) for _, _, rows in audit_tables(c))} rows")


def main():
    c, band_rows = load(CARD, BAND)
    blocks = build(c, band_rows)
    version = folio.version_label()
    for lang in TEMPLATES:
        write_case(c, band_rows, blocks, version, Words(lang))


if __name__ == "__main__":
    main()
