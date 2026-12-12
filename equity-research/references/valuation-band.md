# Valuation Band

This file is the construction step behind T1 of the four-test read in
`references/valuation-read.md`. Load it when the user asks where the current multiple sits
against the company's own history, or when the `valuation-read` mode runs T1.

## Historical Valuation Band

A historical valuation band answers one question: where does the current multiple sit in the company's own history? It does not forecast the multiple, produce a target price, or replace the implied-expectations read. Treat it as a cross-check on the valuation layer, not as a standalone signal.

Use it when the company has positive, comparable TTM earnings and at least 750 daily observations of history (about three years of trading days). Prefer 1,250 (about five years) or one full business cycle. Do not use it for pre-profit companies, negative earnings, banks and insurers (use P/B versus ROE, or P/EV), cyclicals without normalized earnings, or a company whose business, accounting, or share count has structurally changed inside the window. If the user asks for a band in one of those cases, say why the multiple is not comparable and route to the appropriate method.

### Data Contract

- `PE(TTM) = total market capitalisation / TTM net profit attributable to parent`. Use total market cap and total shares, not free-float, so splits and bonus issues do not break the series. For A+H or B-share structures, include all share classes.
- Build TTM from the latest disclosed reports: current-year cumulative + prior full year - prior-year same cumulative. Switch the denominator on the announcement date, not the period end. For a backtest, use the figures as originally reported at that date, not later restatements.
- Label reported versus adjusted earnings. For A-shares, compute a second series on 扣非归母净利 and report the gap. A PE on reported profit that includes recurring subsidies, asset disposals, or investment income is not a clean denominator.
- Record `as_of`, `published_at`, and `retrieved_at`. Price and market cap are Tier 2; the TTM denominator is Tier 1 when taken from filings. A vendor PE series is Tier 3: use it as a cross-check, and bound conviction at `medium` if the denominator is not reconciled to filings.

### Rolling, Point-In-Time Construction

- Choose a trailing window `W` of at least 750 observations (about three years of trading days on a daily series); prefer 1,250 (about five years) or one full cycle. State the window and the number of valid observations inside it. If a structural break falls inside the window, use only the post-break period and say so.
- At each date `t`, compute the band from observations in `[t-W, t]` only. A full-sample mean and standard deviation drawn across history uses future information and cannot be used as a signal or in a backtest. A full-sample band may be shown as a descriptive all-history reference, clearly labelled and not used for the percentile or signal.
- Primary band: percentile channel. Use P20/P80 for a 60 percent central band, or P16/P84 for a 68 percent band. State the coverage. Percentiles do not assume normality and are less distorted by a long right tail.
- Cross-check: compute the band on log-PE with the same window. Raw PE mean ± `k` standard deviations may be shown as a visual cross-check only; state `k`, the empirical coverage, and the fact that PE is right-skewed. Do not describe a raw ±1σ band as a 68 percent band unless the realised coverage is 68 percent.
- Draw a band at a date only when its window holds at least 250 valid observations. With fewer in the latest window, set band evidence to `gap` or extend the window; do not draw a band from a handful of points.
- Use the same denominator convention for the current multiple and the historical series. Do not mix reported and adjusted PE in one band.

### Window Diagnostics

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

### Reading The Signal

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

Map the result to the five valuation reads in `../../references/implied-expectations.md`: undemanding, reasonable, demanding, priced for perfection, or not solvable. The band can support the first three as a cross-check; it cannot produce `priced for perfection` or `not solvable` without the implied-variable solve and the earnings-quality screens. A band position alone cannot support `add-candidate`, `trim-review`, or any action stance.

Before calling a low band position cheap, run the denominator checks:

- TTM earnings quality: OCF/NI, accrual ratio, receivables and inventory versus revenue, capitalised R&D, and recurring one-offs, per `../../references/earnings-quality-screens.md`.
- For A-shares, non-recurring gains and losses, government subsidies, asset disposals, and investment income, per the skill's `regional-market-guide.md` and `data-sources.md`.
- Cyclicals: use mid-cycle earnings, not peak TTM earnings. A low PE at a cyclical peak is a warning, not a bargain.
- Negative or zero TTM earnings: PE is undefined. Use EV/EBITDA, P/B versus ROE, or another business-model method; mark the PE band unavailable.

### Failure Boundaries

| Assumption | What breaks it | Required handling |
|---|---|---|
| Mean reversion | Structural change in growth, profitability, regulation, or business mix | Use a post-break window; report the rolling centre; do not extrapolate the old band |
| Denominator comparability | Profit collapse, profit peak, accounting-policy change, merger, or divestiture | Normalise earnings; use a clean series; set band evidence to `gap` if the series is not comparable |
| Clean earnings | Asset disposals, subsidies, investment income, or other one-offs | Compute the 扣非 series; compare reported and recurring PE |
| Positive earnings | TTM net profit at or below zero | PE is unavailable; switch method |
| Stable share count | Large issuance, buyback, or conversion | Use total market cap and the share count on each date; restate the series if needed |
| Stable discount rate | A material change in the risk-free rate or equity risk premium | Pair the band with the 10-year yield or ERP; a PE band is not rate-adjusted |

### Output

When a historical band is used, state:

- The multiple and denominator convention: PE TTM, reported or 扣非, total market cap, and the TTM formula.
- The window, number of observations, and whether it covers a full cycle.
- The band method and coverage: P20/P80, P16/P84, or log-PE μ ± kσ, with `k` and realised coverage.
- The current position, percentile, and slope.
- The window diagnostics: effective sample, pinned segment with its dates, band width and its percentile.
- The EPS(TTM) and multiple contribution to the price move over the same window.
- The failure checks and any that are unavailable.
- The resulting valuation read and the conviction bound. If the denominator is not reconciled to filings, bound conviction at `medium`; if the history is shorter than 750 observations, set evidence to `gap` rather than give a strong read.

A worked arithmetic check:

```text
TTM = current cumulative + prior full year - prior-year same cumulative
    = 644.67 + 823.20 - 646.27
    = 821.60
PE  = total market cap / TTM
```

The numbers above are an arithmetic illustration, not a live data point. Verify the share count, market cap, and announcement dates before using them.

### Figure Contract

When the user asks for a visual, or when the band is the main deliverable, produce a `Valuation Band` figure, not only a table. The figure must use the same point-in-time series as the calculation.

Required elements:

- Title: `[Company] PE(TTM) Band`.
- Subtitle: ticker, window, the number of observations in the latest window, last update, and whether the denominator is reported or 扣非.
- x-axis: date. y-axis: PE(TTM). The latest point is the current value.
- One line: the point-in-time PE series.
- Three lines or a shaded band: lower, middle, and upper values from the rolling window used at each date. A Folio line chart takes at most three series; when the PE line and the two bounds use all three, carry the rolling middle in the table and caption instead of dropping a bound.
- Reads: current PE, current percentile, slope direction, and the current lower, middle, and upper band values, carried in the metrics strip and the band-read table.
- Footer: source, TTM formula, band method (P20/P80, P16/P84, or log-PE μ ± kσ), coverage, the window diagnostics, and `descriptive, not a signal`.

Rules:

- Do not label the latest point with its value. The figure carries the trend and the position against the band; the numbers belong in the strip, the table, and the caption.
- The band at date `t` must use only observations up to `t`. Do not draw a full-sample band over the historical line and call it a signal. If an all-history band is shown, label it `all-history descriptive` and keep it visually separate from the rolling band.
- Use the same denominator convention for the line and the band. Do not mix reported and 扣非.
- Do not truncate the y-axis to make the current value look extreme; show zero or state the truncation in the caption.
- If the host cannot render a chart, output a compact table with the same fields (date, PE, lower, middle, upper, percentile) and a text summary. Do not describe a chart that was not produced.
- The figure is a valuation context exhibit. It must not be presented as a buy/sell signal, a target price, or a probability of reversion.
