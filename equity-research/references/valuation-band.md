# Valuation Band

This file is the construction step behind T1 of the four-test read in
`references/valuation-read.md`. Load it when the user asks where the current multiple sits
against the company's own history, when the `valuation-read` mode runs T1, or when an
industry or index band is built as context for the layer that owns that subject.

## What The Band Answers

A historical valuation band answers one question: where does the current multiple sit in the subject's own history? It does not forecast the multiple, produce a target price, or replace the implied-expectations read. Treat it as a cross-check on the valuation layer, not as a standalone signal. A percentile is a rank in one window, not a probability of reversion.

One construction serves three subjects.

| Subject | The series | Who reads it |
|---|---|---|
| One company | Its own PE(TTM) on total market cap | `equity-research`, as T1 of the four-test read |
| An industry basket | Sum of member market caps over sum of member TTM profit | `sector-industry-research`, as industry context |
| An index | The same ratio of sums over the index members | `market-regime-monitor`, as valuation-crowding context |

An industry or index band is not a company's T1, and it is not the T4 cross-section: T4 compares a company with a named peer set, and a sector ETF or index multiple never stands in for it.

## Production Process

The band is built in seven stages. Each stage has one input, one rule, and one thing to record. The density of the collection is in `Data Collection Density`.

| Stage | Input | Produces |
|---|---|---|
| 1. Subject and comparability | The question and the subject | A statement of what the multiple is and why it is comparable |
| 2. Earnings | Quarterly filings | One single-quarter profit per quarter, with its disclosure date |
| 3. Market cap | Daily closes and share counts | One total market cap per trading day |
| 4. Pairing | Stages 2 and 3 | The point-in-time PE series |
| 5. Window and lines | The PE series | The rolling band, the reference lines, and the window diagnostics |
| 6. Aggregation | Member series | The industry or index series, for a basket only |
| 7. Reading | The band and the series | The reads, the denominator checks, and the valuation read |

### Stage 1 — Subject And Comparability

Use a band when the subject has positive, comparable TTM earnings and at least 750 daily observations of history (about three years of trading days). Prefer 1,250 (about five years) or one full business cycle. Do not use it for pre-profit companies, negative earnings, banks and insurers (use P/B versus ROE, or P/EV), cyclicals without normalized earnings, or a company whose business, accounting, or share count has structurally changed inside the window. If the user asks for a band in one of those cases, say why the multiple is not comparable and route to the appropriate method.

For a basket, the members must be comparable as a set: one accounting standard, one reporting calendar, and the same members in both sums on every date.

### Stage 2 — Earnings, One Value Per Quarter

- The denominator is TTM net profit attributable to parent: the sum of the latest four consecutive single quarters. A single quarter is either disclosed or the difference between two cumulative figures with the same start. `TTM = current-year cumulative + prior full year - prior-year same cumulative` is the same sum in bridge form.
- Under cumulative reporting, the first quarter is the first-quarter cumulative figure, the second is half-year minus first quarter, the third is nine-month minus half-year, and the fourth is full year minus nine-month.
- Record for every quarter: the period start and end, `published_at` (the announcement date), the filing identifier, the figure as reported, and any later restatement with its own date.
- Label reported versus adjusted earnings. For A-shares, compute a second series on 扣非归母净利 and report the gap. A PE on reported profit that includes recurring subsidies, asset disposals, or investment income is not a clean denominator.
- The denominator is Tier 1 when taken from filings.

### Stage 3 — Market Cap, One Value Per Trading Day

- The numerator is total market capitalisation: the unadjusted close of the trading day times total shares of all classes. Use total market cap and total shares, not free-float, so splits and bonus issues do not break the series. For A+H or B-share structures, include all share classes.
- The close is the unadjusted close of that day; a forward-adjusted or re-based series restates the past on today's basis and is not point-in-time. It is Tier 2 from an exchange close file or a licensed `price-*` feed. A vendor daily close is Tier 3 and may be used only when the two-source fidelity check in `../../references/market-data-feeds.md` passes on its snapshots; then the price carries provenance `vendor-derived`, conviction is bounded at `medium`, and the band cannot by itself support an action stance.
- The share count is the count known on that date. `scripts/lens_data.py pit` reads the cover-page count of the latest filing known on each date and restates the count and EPS for the splits it confirms.
- Collect one value per trading day. A weekly sample, the last trading day of each week, is a lighter collection for long histories; it changes the window arithmetic, so see `Data Collection Density`. Never interpolate a missing day and never mix two frequencies in one series.

### Stage 4 — Pairing, As Known On Each Date

- `PE(t) = market_cap(t) / TTM known on t`. A quarter enters the TTM on its `published_at`, not on its period end. Between a quarter's end and its disclosure the multiple still runs on the previous TTM, and the step to the new TTM falls on the disclosure date. For A-shares the disclosure deadlines are 30 April for the annual report and the first quarter, 31 August for the half-year, and 31 October for the third quarter, so the provisional tail after a period end is up to four months.
- A restatement is a second fact for the same period: before its `published_at` the earlier figure is used, so rebuilding today gives the same row as rebuilding then. For a backtest, use the figures as originally reported at that date.
- Record `as_of`, `published_at`, and `retrieved_at`, and the price record: the feed id and snapshot digest, which `scripts/lens_data.py pit --price-source` writes into each row's `basis`. Price and market cap are Tier 2 from an exchange close file or a licensed `price-*` feed, and Tier 3 from a vendor close that passed the fidelity check, with the bound Stage 3 states. A vendor PE series is Tier 3: use it as a cross-check, and bound conviction at `medium` if the denominator is not reconciled to filings.
- **Period-aligned view.** Some practitioners divide every date in a quarter by the TTM that ends with that quarter, and recompute the quarter once its report arrives. That view shows the multiple against the earnings of its own quarter and removes the disclosure-date step, but it uses figures that were not public on those dates. Label it `restated, not point-in-time`, keep it beside the as-known series, and never read a percentile, a band position, or a backtest from it.

### Stage 5 — Window, Distribution Check, And Reference Lines

- Choose a trailing window `W` of at least 750 observations on a daily series (about three years); prefer 1,250 (about five years) or one full cycle. State the window, the sampling frequency, and the number of valid observations inside it. If a structural break falls inside the window, use only the post-break period and say so.
- At each date `t`, compute the band from observations in `[t-W, t]` only. A full-sample mean and standard deviation drawn across history uses future information and cannot be used as a signal or in a backtest. A full-sample band may be shown as a descriptive all-history reference, clearly labelled and not used for the percentile or signal.
- Distribution check: tabulate the window's multiples into equal-width bins and compare the counts with the normal curve of the same mean and standard deviation. A long right tail, a second hump, or a long flat stretch says the sample is not normal. The check is descriptive; it decides how much weight the mean lines may carry.
- Primary band: percentile channel. Use P20/P80 for a 60 percent central band, or P16/P84 for a 68 percent band. State the coverage. Percentiles do not assume normality and are less distorted by a long right tail.
- Reference lines: the mean, `mean + k·σ`, and `mean - k·σ` of the same trailing window, with `k = 1` as the usual choice; `scripts/pe_band_chart.py --method mean --k 1` draws them. Raw PE mean ± `k` standard deviations are a visual cross-check on the percentile band, not the band of record: state `k`, the realised share of the window inside the lines, and the fact that PE is right-skewed. The normal-distribution figures 68.27 percent (one standard deviation) and 95.45 percent (two) describe a normal sample, not a PE sample: do not describe a raw ±1σ band as a 68 percent band unless the realised coverage is 68 percent. The realised coverage is the share of the window's rows whose `pe` lies between the `lower` and `upper` of the last row in the `--table-output` CSV.
- Cross-check: compute the band on log-PE with the same window.
- Draw a band at a date only when its window holds at least 250 valid observations. With fewer in the latest window, set band evidence to `gap` or extend the window; do not draw a band from a handful of points.
- Use the same denominator convention for the current multiple and the historical series. Do not mix reported and adjusted PE in one band.

### Stage 6 — Aggregation, For An Industry Or An Index Only

- `PE(t) = Σ market_cap_i(t) / Σ TTM_i(t)` over the members `i`, each member paired with its own as-known TTM. The two sums are computed member by member and then divided; member P/Es are never averaged.
- Members: a point-in-time list, the index as it was on each date, or a fixed list, today's members carried back. State which. A fixed list carries survivorship bias and is descriptive.
- A member is in both sums on a date or in neither. A member whose TTM is not yet known on that date is out of both sums. If the summed profit is at or below zero, the multiple is unavailable.
- Weights: none. The ratio of sums is not the cap-weighted average of member P/Es that an index provider publishes, which is what `market-regime-monitor` means by `Index PE(TTM)`. The two are different numbers; keep one construction per series.
- Evidence: member earnings are Tier 1 from filings, and member market caps carry the tier of their closes under the Stage 3 rule. A vendor's ready-made industry or index P/E is Tier 3 and usually a different construction; use it as a cross-check only.
- The aggregate band is context for the layer that owns the subject. It is not a company T1 and cannot support a company label.

### Stage 7 — Reading

Read the band as `Reading The Signal` describes, run the denominator checks before calling a low position cheap, and state the read the band can support.

## Data Collection Density

The density of the collection decides what a window means. Each row is one series.

| Item | Density | Rule | Record |
|---|---|---|---|
| Single-quarter net profit attributable to parent | One value per quarter per company | A disclosed single quarter, or the difference between two cumulative figures with the same start; a quarter is 80-100 days | Period start and end, `published_at`, filing identifier, figure as reported |
| Restatement of a quarter | One value per restatement | Replaces the earlier figure from its own `published_at` | Both figures and both dates |
| Preliminary results (a flash report, or a pre-announcement that states a figure) | One value per announcement | Not part of the TTM; a provisional series that uses one is labelled `estimated` until the report is filed | The figure, its date, and the later reported figure |
| TTM net profit | Recomputed at every market-cap date | The latest four consecutive quarters with `published_at` on or before that date | `known_at`, the latest `published_at` among the four |
| Adjusted (扣非) profit | One value per quarter | The same derivation on the adjusted series | The same fields |
| Closing price | One value per trading day | The unadjusted close; no forward adjustment | Date, close, source |
| Total shares | One value per disclosure | The cover-page or period-end count of all classes, known on that date | Count, its as-of date, its `published_at` |
| Total market cap | One value per trading day | Close times total shares on that date, on one share basis | Date, market cap |
| Trading calendar | Every trading day | The exchange calendar; no interpolation | The calendar used |
| Basket members | At every index rebalance, or fixed | A point-in-time list or a fixed list, stated | Effective date, source |
| Member sums | One value per trading day | The same members in both sums | Members included, members missing |

A window is counted in observations, so the sampling frequency decides how long it is in calendar terms. About 245 trading days and about 52 weeks make a year.

| Window in calendar terms | Daily observations | Weekly observations | Drawable with the 250-observation floor |
|---|---:|---:|---|
| One year | about 250 | about 52 | Daily at the floor; weekly no |
| Three years | about 750 | about 156 | Daily yes; weekly no |
| Five years | about 1,250 | about 260 | Daily yes; weekly at the floor |
| Eight years | about 2,000 | about 416 | Daily yes; weekly yes |

The 750-observation standard is a daily count. A weekly series cannot carry a three-year band: about 156 observations are below the floor, so a weekly band needs at least five years and must say so. A longer window is not automatically better: a window that reaches back across a different earnings or rate regime compares the multiple with a different subject, so state what the window covers.

## Window Diagnostics

A band drawn from an autocorrelated series can sit on a pinned edge: when the multiple stays
at one level for a long stretch, a percentile line stops moving and the band looks more
informative than it is. `rolling_band` in `scripts/lens_calc.py` builds the band and returns
the diagnostics with it:

- **Effective sample:** the number of distinct values in the latest window. A 750-observation
  window with 200 distinct values is not 750 independent readings.
- **Pinned segment:** the longest run over which the lower, middle, or upper line did not
  move. A run of `max(20, window / 10)` observations or more is reported as pinned, with its
  start and end dates, and the read says that the line was flat over that stretch.
- **Band width:** upper minus lower at the latest date, and its percentile against the width
  of the band across the series. An unusually narrow or wide band is a regime statement, not
  a valuation read.

`eps_pe_decomposition` returns the log decomposition of the price move over the same window.
When the input carries the `basis` column of `lens_data.py pit` and a split falls between the
two ends, `consistent` is `false` and `restated` carries the decomposition on one basis.
When the denominator grade is `Watch`, run `rolling_band` a second time on the normalized
series and show the gap between the two bands.

## Reading The Signal

Report five reads, not one:

| Read | What to report | Why it matters |
|---|---|---|
| Position | Current multiple versus the current lower, middle, and upper band | Shows where the price sits, but not whether the centre is stable |
| Percentile | Share of the window at or below the current multiple, with the window stated | Distribution-free, but still window-dependent |
| Slope | Direction and size of the rolling median multiple over the last 1-2 years | A falling centre can make the same absolute multiple look cheaper than it is |
| Regime | Earnings trend, rates/ERP, and any structural break | A low multiple on falling earnings, or in a higher-rate regime, is not automatically cheap |
| Decomposition | Change in price over the window split into the EPS(TTM) contribution and the multiple contribution, and which dominated | A rising price on flat or falling EPS is a re-rating, not fundamental improvement; a falling multiple on rising EPS is a de-rating despite improving earnings |

Decompose on a log basis, where the identity is exact: `log(price) = log(EPS) + log(PE)`,
so `change in log price = change in log EPS + change in log PE`. Use the same window and
denominator convention as the band. If the multiple dominates, the move is about the
discount rate, positioning, or sentiment; if EPS dominates, run the earnings-quality
screens before crediting it. Report both contributions in the output.

Three rules keep the position read honest:

- Inside the band is in line with the subject's own window. Above the upper line or below the lower line says how rare that position is in the window; it is a statement about the sample, not a forecast and not a probability of reversion.
- A position can persist. A multiple can sit at its lower line for years while the window turns over, so the band does not time the turn.
- The multiple has two variables. A low multiple on falling profit can be a falling price at a constant multiple, so check the denominator before reading a low position as cheap.

Map the result to the five valuation reads in `../../references/implied-expectations.md`: undemanding, reasonable, demanding, priced for perfection, or not solvable. The band can support the first three as a cross-check; it cannot produce `priced for perfection` or `not solvable` without the implied-variable solve and the earnings-quality screens. A band position alone cannot support `add-candidate`, `trim-review`, or any action stance.

Before calling a low band position cheap, run the denominator checks:

- TTM earnings quality: OCF/NI, accrual ratio, receivables and inventory versus revenue, capitalised R&D, and recurring one-offs, per `../../references/earnings-quality-screens.md`.
- For A-shares, non-recurring gains and losses, government subsidies, asset disposals, and investment income, per the skill's `regional-market-guide.md` and `data-sources.md`.
- Cyclicals: use mid-cycle earnings, not peak TTM earnings. A low PE at a cyclical peak is a warning, not a bargain.
- Negative or zero TTM earnings: PE is undefined. Use EV/EBITDA, P/B versus ROE, or another business-model method; mark the PE band unavailable.

## Failure Boundaries

| Assumption | What breaks it | Required handling |
|---|---|---|
| Mean reversion | Structural change in growth, profitability, regulation, or business mix | Use a post-break window; report the rolling centre; do not extrapolate the old band |
| Denominator comparability | Profit collapse, profit peak, accounting-policy change, merger, or divestiture | Normalise earnings; use a clean series; set band evidence to `gap` if the series is not comparable |
| Clean earnings | Asset disposals, subsidies, investment income, or other one-offs | Compute the 扣非 series; compare reported and recurring PE |
| Positive earnings | TTM net profit at or below zero | PE is unavailable; switch method |
| Stable share count | Large issuance, buyback, or conversion | Use total market cap and the share count on each date; restate the series if needed |
| Stable discount rate | A material change in the risk-free rate or equity risk premium | Pair the band with the 10-year yield or ERP; a PE band is not rate-adjusted |
| Normal distribution | A right-skewed or two-humped sample | Keep the percentile band primary; state the realised coverage of the mean lines |

## Output

When a historical band is used, state:

- The subject: one company, an industry basket, or an index, and for a basket the member rule and the weighting.
- The multiple and denominator convention: PE TTM, reported or 扣非, total market cap, and the TTM formula.
- The sampling frequency, the window, the number of observations, and whether the window covers a full cycle.
- Whether the series is as known on each date or period-aligned.
- The band method and coverage: P20/P80, P16/P84, log-PE μ ± kσ, or raw mean ± kσ, with `k` and realised coverage.
- The current position, percentile, and slope.
- The window diagnostics: effective sample, pinned segment with its dates, band width and its percentile.
- The EPS(TTM) and multiple contribution to the price move over the same window.
- The failure checks and any that are unavailable.
- The resulting valuation read and the conviction bound. If the denominator is not reconciled to filings, bound conviction at `medium`; if the history is shorter than 750 observations, set evidence to `gap` rather than give a strong read. A band built on a vendor close says that the price is `vendor-derived` and carries the `medium` bound.

A worked arithmetic check:

```text
TTM = current cumulative + prior full year - prior-year same cumulative
    = 644.67 + 823.20 - 646.27
    = 821.60
PE  = total market cap / TTM
```

The numbers above are an arithmetic illustration, not a live data point. Verify the share count, market cap, and announcement dates before using them.

## Figure Contract

When the user asks for a visual, or when the band is the main deliverable, produce a `Valuation Band` figure, not only a table. The figure must use the same point-in-time series as the calculation.

Required elements:

- Title: `[Company] PE(TTM) Band`. For a basket, `[Basket] PE(TTM) Band`.
- Subtitle: ticker, window, the number of observations in the latest window, last update, and whether the denominator is reported or 扣非.
- x-axis: date. y-axis: PE(TTM). The latest point is the current value.
- One line: the point-in-time PE series.
- Three lines or a shaded band: lower, middle, and upper values from the rolling window used at each date. A Folio line chart takes at most three series; when the PE line and the two bounds use all three, carry the rolling middle in the table and caption instead of dropping a bound.
- Reads: current PE, current percentile, slope direction, and the current lower, middle, and upper band values, carried in the metrics strip and the band-read table.
- Footer: source, TTM formula, band method (P20/P80, P16/P84, log-PE μ ± kσ, or raw mean ± kσ), coverage, the window diagnostics, and `descriptive, not a signal`.

Rules:

- Do not label the latest point with its value. The figure carries the trend and the position against the band; the numbers belong in the strip, the table, and the caption.
- The band at date `t` must use only observations up to `t`. Do not draw a full-sample band over the historical line and call it a signal. If an all-history band is shown, label it `all-history descriptive` and keep it visually separate from the rolling band.
- Use the same denominator convention for the line and the band. Do not mix reported and 扣非.
- Do not truncate the y-axis to make the current value look extreme; show zero or state the truncation in the caption.
- If the host cannot render a chart, output a compact table with the same fields (date, PE, lower, middle, upper, percentile) and a text summary. Do not describe a chart that was not produced.
- The figure is a valuation context exhibit. It must not be presented as a buy/sell signal, a target price, or a probability of reversion.
