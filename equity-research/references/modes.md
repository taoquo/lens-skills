# Equity Research Modes

Step-by-step checks for each mode selected in `SKILL.md`. Load this file after choosing
the mode; the mode table there gives the minimum input, the output depth, and the
minimum evidence each mode needs.

## `quick-value-score`

Score each dimension from 0 to 3. Use total score only as a research shorthand, not as a mechanical buy signal.

| Dimension | 3 points | 2 points | 1 point | 0 points |
|---|---|---|---|---|
| ROIC durability; ROE versus cost of equity for financials | ROIC at or above WACC + 5pp in each of the last 3 years | ROIC at or above WACC in at least 4 of the last 5 years | ROIC at or above WACC in 2-3 of the last 5 years | ROIC below WACC in at least 4 of the last 5 years |
| Balance sheet safety | Net cash, or net debt/EBITDA at or below 1.0 with no maturity inside 24 months | Net debt/EBITDA at or below 2.0 | Net debt/EBITDA at or below 3.5 | Net debt/EBITDA above 3.5, or a maturity or covenant test inside 12 months |
| Free cash flow quality | FCF/NI at or above 0.9 in each of the last 3 years | 3-year average FCF/NI at or above 0.7 | 3-year average FCF/NI 0.4-0.7, or volatile | 3-year average FCF/NI below 0.4, or negative |
| Earnings quality | 0-1 breaches, all explained | 2-3 breaches, each with a named verification task | 4-6 breaches, or a deteriorating trend | 7 or more breaches |
| Capital allocation | `disciplined`: ROIIC above WACC, no net dilution, promises kept | `adequate`: 2-3 breaches, each disclosed and explained | `value-leaking`: 4-6 breaches, or ROIIC trending toward WACC | `destructive`: 7 or more breaches, or ROIIC below WACC while spending expands |
| Moat | Judgement: multiple strong moats | Judgement: one clear moat | Judgement: weak advantage | Judgement: no durable advantage |

Rating: `A` = 15-18, `B` = 10-14, `C` = 5-9, `D` = 0-4. The numeric anchors are lens defaults, not sourced facts: they are judged against the company record and changed only through the rule-change proposals in the quarterly calibration report, per `../references/calibration.md`. A dimension with no numeric anchor is a judgement, and its evidence cell is mandatory: the moat score names the mechanism and at least three years of pricing-power or stable-share evidence. The count decides the score. Score the earnings quality dimension from the aggregate read table in `../references/earnings-quality-screens.md`, and the capital allocation dimension from the aggregate read table in `../references/capital-allocation-record.md`. Do not count a screen twice when it appears in both files. For sector-specific replacements, use `references/sector-adjustments.md`. A dimension whose inputs are unavailable is not scored and is never 0: an unrun scorecard yields no rating, and a missing rating is a company-layer `gap`, never rating `D`.

A high quality score does not create an action conclusion by itself. Compare company quality with valuation, catalyst timing, market regime, and portfolio role before using an action stance.

## `earnings-deepdive`

Lead with the conclusion. Cover these modules only to the depth needed by the Key Forces:

- Revenue scale and quality: segment growth, recurring mix, geography, customer concentration.
- Profitability: gross/operating/net margin, GAAP vs adjusted gap, SBC or one-off items.
- Cash flow and capital allocation: OCF, FCF, capex, buybacks, dividends, M&A, dilution.
- Guidance and management signals: guidance vs consensus, tone shift, execution history.
- Competitive position: market share, product strength, pricing power, new business validation.
- Governance and ownership: insider behavior, major holders, related-party issues, pledges or placements.
- Earnings quality: cash conversion, accrual ratio, working capital versus revenue growth, capitalization and one-off dependence, with the breach count.
- Valuation: what the price implies, then at least two relevant methods, scenario range, sensitivity, margin of safety.

For tech or growth companies, explicitly test whether the market narrative is backed by revenue, users, contracts, or verifiable product adoption. For any company, check `references/red-flags.md` before forming the final view.

## `valuation-read`

Use when the user asks whether the current valuation is high or low, expensive or cheap, or whether this is a good price, without naming a method. This is the default valuation read; `valuation-band` supplies its own-history test and `decision-framework` consumes the result.

- Load `references/valuation-read.md` and follow `Four-Test Valuation Read`; T1's band construction is in `references/valuation-band.md`.
- Build the denominator first: `references/earnings-normalization.md` for the reported-to-normalized bridge and the `Clean` / `Watch` / `Unverified` grade, and `../references/cost-of-capital.md` for the low/base/high discount rate. Neither is optional; a guessed WACC makes T3 `Missing` and the aggregate read `not solvable`.
- Run the tests in order: own history (T1), rate-adjusted earnings yield (T2), implied requirement (T3), and cross-section against a named peer set (T4). T2's required spread uses the same ERP family as the WACC. The arithmetic is in `scripts/lens_calc.py`: `ttm_bridge` for the bridge and its grade, `wacc_build` for the three-point WACC, `rolling_band` for T1, `required_spread` and `breakeven_g` for T2, `g_bounds` for the growth cap, `reverse_dcf` and `value_driver_pe` for T3, and `t2_t3_consistency` for the T2/T3 cross-check. Rates are decimals: 0.09 is 9 percent.
- Mark each test `Full`, `Partial`, `Substitute` (T2 only, where no real-rate curve exists), or `Missing`, and report a level and a percentile separately. A level alone cannot answer high or low.
- Apply the earnings-quality gate and the denominator grade before the word cheap appears. On peak-cycle or unverified earnings, the permitted description is a low multiple on unverified or peak-cycle earnings. The gate is symmetric: on trough-cycle or unverified earnings, the word expensive is withheld and the permitted description is a high multiple on unverified or trough-cycle earnings.
- Aggregate without averaging: name the binding test, the number of full tests, and the conviction bound. Two or fewer full tests means the valuation may not justify an action stance.
- When T2 is partial, substitute, or missing, the read is history-relative only, and the output says so in the same sentence as the low-multiple claim.
- Continue into `decision-framework` only if the user asks what to do; the read is a valuation-layer input, not a label.

## `valuation-band`

Use when the user asks where the current multiple sits against the company's own history, or asks for a PE/PB percentile or historical band. This is test T1 of `valuation-read`, and the mode `SKILL.md` selects when the question is the band itself or when `valuation-read`'s own minimum input is unavailable.

- Load `references/valuation-band.md` and follow `Historical Valuation Band`.
- Require positive, comparable TTM earnings and at least 750 daily observations of history (about three years of trading days); prefer 1,250 or one full cycle.
- Use a trailing point-in-time window at each date. A full-sample band is descriptive only and cannot be used as a signal or in a backtest.
- Report position, percentile, slope, the EPS/PE decomposition of the price move, and the failure checks: structural break, denominator collapse or peak, one-offs, negative earnings, corporate actions, and rates.
- Report the window diagnostics with the band: effective sample, pinned segment with its dates, band width and its percentile. When the denominator grade is `Watch`, run the band a second time on normalized earnings and show the gap.
- When the user asks for a visual, produce the Valuation Band figure defined in `references/valuation-band.md`; if the host cannot render, use the table fallback.
- Map the result to the five valuation reads in `../references/implied-expectations.md`, then to a label through `../references/scoring-standard.md`. The band alone cannot support `add-candidate` or `trim-review`.
- If the user asks what to do, continue into `decision-framework`; do not turn the band into a buy/sell instruction.

## `decision-framework`

When asked what to do, translate the request into a research framework:

- Research classification: the multi-dimension label defined in `../references/scoring-standard.md`, with horizon, review date, and binding constraint.
- Implied expectations: what the current price requires, and whether the company record supports it.
- Fair value range and trigger levels: derive from valuation first, then compare with current price.
- Review cadence: staged review language only; avoid all-in or transaction-prescriptive language.
- `add-candidate`, `trim-review`, or `exit-review` triggers: concrete metrics, dates, prices, or business events.
- Kill conditions: what would invalidate the thesis.

Do not provide personalized allocation across the user's total assets unless the user gives risk tolerance, horizon, portfolio context, and constraints.

