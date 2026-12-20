# Risk And Execution

Use this file to frame trade risk without giving personalized allocation or order instructions.

## Risk Unit

Risk unit language can be used only as a framework:

- Define one unit of planned risk as the distance from reference price to invalidation point, or the expected loss under the base adverse scenario.
- Express scenarios in R terms when possible: `+2R upside`, `-1R invalidation`, `gap risk could exceed planned R`.
- Never set a position size, share count, percentage of assets, or leverage ratio, even when the user supplies risk tolerance, portfolio size, or constraints. Express risk in risk units only.

## Risk Checks

| Risk | What to check | Registry | If no source |
|---|---|---|---|
| Volatility | ATR, realized volatility, implied volatility, or recent gap behavior if sourced | `price-*`, `vendor-eastmoney-kline`, `vendor-tencent-kline` for realized volatility; none for implied volatility | Mark the input `Unavailable`; no volatility-scaled stop distance or R arithmetic |
| Liquidity | Average daily turnover, free float, bid-ask spread, suspension or limit risk | `vendor-tencent-quote` for turnover (Tier 3, disabled); none for spread or depth; float is a filing or exchange record | Liquidity is unmeasured; cap the read at `conditional setup` |
| Event gap | Earnings, FDA/regulatory decision, policy decision, litigation, lockup, index change | `sec-submissions` for US filings; calendars are records a person reads | Add an event-risk caveat; no time stop can be set until the calendar is verified |
| Borrow / short | Borrow availability, borrow cost, short-sale rules, squeeze risk | none | Conditional row: omit it or mark it `Unavailable` |
| Option liquidity | Options spread and depth, expiry fit, assignment risk, IV rank and context | none | Conditional row: omit it or mark it `Unavailable` |
| Implied move | The implied move around the dated event, and the source that publishes it | none | Conditional row: omit it or mark it `Unavailable` |
| Slippage | Expected slippage against the reference price, the spread, and the venue | none | Conditional row: omit it or mark it `Unavailable` |
| FX / rates | Currency mismatch, rates sensitivity, funding cost, carry unwind | `fred-series` (`DEX*`), `treasury-nominal-yield`, `hkma-api` | Mark the input `Unavailable`; state the mismatch as unmeasured |
| Portfolio overlap | Existing same-factor, same-sector, same-catalyst, or same-currency exposure | user-provided | State overlap as unknown; do not assume the trade is additive |

Borrow, option liquidity, implied move, and slippage are conditional rows. None of the four has a registry feed, per the availability matrix in `../../references/market-data-feeds.md`. When no source exists for one of them, omit the row or keep it and mark the input `Unavailable`. Never estimate the value, never substitute a proxy from memory, and never let an omitted row read as a pass.

## Tradability Thresholds

"Liquid enough" is not a check. Without a threshold, a thin name passes the
execution checklist on a qualitative nod, and thin liquidity is the single most
reliable way for a good thesis to produce a bad outcome. State the measured values,
not only the band.

The band is decided by two measured inputs: average daily turnover and free float.
It never depends on position size, because this skill never sets a position size.
The turnover cut-offs below are lens defaults, not sourced facts: they are
`estimated` and pending review.

| Band | Average daily turnover (`estimated`) | Free float | Highest allowed read |
|---|---|---|---|
| Deep | At or above USD 100M | Measured, and no controlling, state, strategic, or locked-up block dominates the tradable float | `tradable setup` if all other gates pass |
| Adequate | USD 20M to USD 100M | Measured, and the tradable float is a usable share of the register | `tradable setup`, with slippage and gap risk stated explicitly or marked `Unavailable` |
| Thin | USD 5M to USD 20M | Measured, and the tradable float is small or concentrated | `conditional setup` at best, and no precise trigger levels |
| Impaired | Below USD 5M | Negligible, restricted, or the access channel is closed | `risk too high`, regardless of thesis quality |

Outside the US, use the local-currency equivalent of each cut-off and state the FX
rate and its date. Deep is defined only by average daily turnover and free float:
options, borrow, spread, and venue are separate checks and never raise a band.

Read the supporting checks against the horizon:

| Check | How to judge it |
|---|---|
| Turnover consistency | State the measured average daily turnover and the band it falls in. Turnover concentrated in short bursts rather than consistent across sessions is a thin-band signal, whatever the average |
| Free float versus reported market cap | State-owned, founder-held, strategic, and locked-up shares reduce tradable float. Judge on float, not market cap |
| Spread versus stop distance | If the round-trip spread is a meaningful fraction of the distance to invalidation, the stop is not implementable as stated. Conditional row: omit it or mark it `Unavailable` when no spread source exists |
| Gap behaviour | Gap frequency is the number of gaps in the last 60 trading days that exceed 1 risk unit, or 2σ of daily returns. Three or more is `frequent`. The window, the risk-unit test, and the count are lens defaults, `estimated` and pending review |
| Venue constraints | A-share limit moves and suspensions, Hong Kong tick and lot rules, Stock Connect eligibility, ADR liquidity versus the local line |
| Borrow, for any short-side leg | Availability, cost, and recall risk per `../../references/short-and-relative-value.md`. Conditional row: omit it or mark it `Unavailable` when there is no source |

Rules:

- If any liquidity input is unavailable, state that liquidity is unmeasured and cap the read at `conditional setup`. An unmeasured liquidity profile is not an adequate one.
- The cut-offs do not move with the horizon. The horizon still matters: a gap or an event inside it is judged against the plan's risk unit.
- State the measured average daily turnover, the free float, and the venue rather than only the band.
- When the same view is available through two lines, such as an ADR and its local listing, name the liquidity difference without recommending a venue.

## Input Freshness TTL

A plan is only as fresh as its weakest input. Grade each input using the five
freshness grades in `../../references/data-discipline.md` before labelling a setup.

| Input | Freshness target | If stale |
|---|---|---|
| Reference price, key levels | Latest completed trading session | No precise trigger levels; use conditional evidence triggers |
| Realized or implied volatility | Latest trading day | `Stale` or `Unavailable`: no volatility-scaled stop distance or R arithmetic |
| Liquidity, ADV, spread, free float | Latest trading day or latest disclosure | `Stale` or `Unavailable`: state that liquidity is unmeasured for this plan and cap the read at `conditional setup` |
| Event calendar for the horizon | Checked as of the plan date | Unchecked or unverifiable: no time stop can be set. State that no time stop can be set until the calendar is verified, and cap the read at `conditional setup` |
| Market regime read | Per `../../market-regime-monitor/SKILL.md`: A regime read has a shelf life: 5 trading days for a tactical read and 20 trading days for a multi-month read. | Past it the read is `Stale` for a current-condition question: half weight, bound conviction at `medium`, no precise level language, and cap the read at `conditional setup`. A missing regime input is `Unavailable`, not neutral (CC-07) |
| Company or sector research basis | Latest reporting period, or the last dated lens output | Cap at `conditional setup` and name the input to refresh |
| Borrow, short interest, options liquidity | Latest official or exchange release | Conditional row: omit it or mark the input `Unavailable`; no borrow, squeeze, implied-move, or spread claim |
| Credit and funding inputs for a levered name | Latest filing, plus the latest issuance or rating action | Treat the funding path as unstated and cap at `conditional setup`, per `../../references/credit-and-cross-asset.md` |
| Portfolio overlap | User-provided as of the plan date | State overlap as unknown; do not assume the trade is additive |

Record the provenance of every research input: a prior lens output with its
date, a user-provided view, or an assumption made in this run. An assumed input
cannot support a `tradable setup` read.

## Execution Checklist

Before calling a setup tradable, verify:

- The instrument is identifiable and its liquidity band is measured, per `Tradability Thresholds`.
- Current/reference price is dated.
- Event windows are known or marked unknown.
- The time stop names a dated review point: a filing date, an event date, or a review date.
- Stop-error is based on thesis evidence, not only discomfort.
- Gap risk is not larger than the planned risk framework unless explicitly accepted as a research risk.
- Market regime does not directly invalidate the setup.
- Portfolio overlap is known or clearly unavailable.

## Language Boundary

Say:

- "Risk should be framed around the thesis invalidation level."
- "This belongs in conditional setup until liquidity and event timing are verified."
- "Gap risk may exceed the planned risk unit."
- "The short leg carries borrow cost and recall risk that the long leg does not."
- "This expression removes sector beta but adds correlation-breakdown risk."

Do not say:

- "Buy now."
- "Sell at this stop."
- "Use 10% of your portfolio."
- "Use 3x leverage."
- "Open this exact option spread."
