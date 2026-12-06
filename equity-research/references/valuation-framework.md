# Valuation Framework

Use valuation to bound the research view, not to create false precision. Prefer original reporting currency, label trailing versus forward inputs, and state the valuation date.

Start from what the price implies, not from what the company is worth. The
procedures for reverse DCF, growth value share, multiples read as implied
statements, and the restated margin of safety are in
`../../references/implied-expectations.md`. Load it before any valuation that
carries a conclusion. Forward valuation below is a cross-check on that reverse
read, not a substitute for it.

When the question is whether the valuation is high or low, run the
`Four-Test Valuation Read` below. A historical band is one of its four tests,
not the answer to the question.

Valuation also assumes the earnings base is real. Before applying any multiple to
reported profit, run the cash-conversion and accrual screens in
`../../references/earnings-quality-screens.md`. A multiple on overstated earnings
is precise and wrong. Then rebuild a sustainable base with `references/earnings-normalization.md`;
the screens say whether the figures can be relied on, and the normalization says what the
multiple should be computed on.

Every test that carries a conclusion also carries a discount rate. Build it with
`../../references/cost-of-capital.md` rather than choosing a range. A guessed WACC makes T3
`Missing` and the aggregate read `not solvable`, and the four-test read inherits that cap.

## Method Selection

| Company type | Primary methods | Cross-checks |
|---|---|---|
| Stable compounder | DCF, normalized P/E, FCF yield | ROIC spread, reinvestment runway, dividend/buyback yield |
| Growth or platform internet | Scenario DCF, EV/sales to margin bridge, SOTP | Unit economics, user/GMV/ad load take-rate evidence |
| Cyclical industrial or commodity | Mid-cycle earnings, EV/EBITDA, replacement cost | Inventory cycle, capacity additions, cost curve position |
| Bank or broker | P/B versus sustainable ROE/COE | CET1 or capital ratio, NIM, credit cost, asset quality |
| Insurer | P/EV, new business value, solvency | Investment yield, duration mismatch, policyholder mix |
| REIT or property | NAV, cap-rate spread, AFFO/FFO yield | Debt maturity wall, occupancy, rent reversion, refinancing cost |
| Utility or infrastructure | Regulated asset base, dividend yield, DCF | Allowed return, tariff reset, leverage and capex cycle |
| Pre-profit biotech | Cash runway, probability-adjusted pipeline value | Trial catalysts, dilution risk, partner validation |

## DCF Discipline

- Use explicit assumptions for revenue growth, margin, reinvestment, tax, WACC, terminal growth, and share count.
- Build the WACC per `../../references/cost-of-capital.md`: a low/base/high range with every component, its source, and its date. Do not state a range without the component table.
- Run the DCF on normalized earnings or normalized NOPAT, per `references/earnings-normalization.md`. A DCF on peak-cycle cash flow discounts a number that will not recur.
- Sensitize at least one growth input and one discount-rate or terminal-value input.
- Do not use DCF for precision if free cash flow is structurally negative, cyclically distorted, or dependent on a binary catalyst; use scenarios instead.
- If WACC or terminal growth is guessed, label the range as illustrative.
- Report the share of enterprise value that sits beyond the explicit forecast period. When it exceeds roughly 70 percent, the terminal assumption is the valuation, and the forward DCF should not be the primary method.
- State the reinvestment needed for the growth assumed. Growth without reinvestment, or growth at an incremental ROIC above the company own history, is an arithmetic error rather than an optimistic view.
- A forward DCF and a reverse DCF using the same inputs must reconcile. If they do not, the forward version contains an assumption that was never stated.

## Relative Valuation

- Translate every multiple into the assumption it implies before comparing it, using the multiples table in `../../references/implied-expectations.md`. A peer trading at half the multiple may imply the same growth at a lower ROIC.
- Compare against local-market peers when listing venue materially affects multiples.
- Do not mix GAAP, adjusted, trailing, and forward multiples without labels.
- For China and Hong Kong names, check whether discount reflects governance, liquidity, policy, or shareholder-return differences before calling it cheap.
- For ADR/H-share/A-share structures, consider share class, liquidity, FX, convertibility, and AH premium or discount.

## Historical Valuation Band

A historical valuation band answers one question: where does the current multiple sit in the company's own history? It does not forecast the multiple, produce a target price, or replace the implied-expectations read. Treat it as a cross-check on the valuation layer, not as a standalone signal.

Use it when the company has positive, comparable TTM earnings and at least three years of trading history. Prefer five years or one full business cycle. Do not use it for pre-profit companies, negative earnings, banks and insurers (use P/B versus ROE, or P/EV), cyclicals without normalized earnings, or a company whose business, accounting, or share count has structurally changed inside the window. If the user asks for a band in one of those cases, say why the multiple is not comparable and route to the appropriate method.

### Data Contract

- `PE(TTM) = total market capitalisation / TTM net profit attributable to parent`. Use total market cap and total shares, not free-float, so splits and bonus issues do not break the series. For A+H or B-share structures, include all share classes.
- Build TTM from the latest disclosed reports: current-year cumulative + prior full year - prior-year same cumulative. Switch the denominator on the announcement date, not the period end. For a backtest, use the figures as originally reported at that date, not later restatements.
- Label reported versus adjusted earnings. For A-shares, compute a second series on 扣非归母净利 and report the gap. A PE on reported profit that includes recurring subsidies, asset disposals, or investment income is not a clean denominator.
- Record `as_of`, `published_at`, and `retrieved_at`. Price and market cap are Tier 2; the TTM denominator is Tier 1 when taken from filings. A vendor PE series is Tier 3: use it as a cross-check, and bound conviction at `medium` if the denominator is not reconciled to filings.

### Rolling, Point-In-Time Construction

- Choose a trailing window `W` of at least 750 trading days (about three years); prefer 1,250 days (about five years) or one full cycle. State the window and the number of observations. If a structural break falls inside the window, use only the post-break period and say so.
- At each date `t`, compute the band from observations in `[t-W, t]` only. A full-sample mean and standard deviation drawn across history uses future information and cannot be used as a signal or in a backtest. A full-sample band may be shown as a descriptive all-history reference, clearly labelled and not used for the percentile or signal.
- Primary band: percentile channel. Use P20/P80 for a 60 percent central band, or P16/P84 for a 68 percent band. State the coverage. Percentiles do not assume normality and are less distorted by a long right tail.
- Cross-check: compute the band on log-PE with the same window. Raw PE mean ± `k` standard deviations may be shown as a visual cross-check only; state `k`, the empirical coverage, and the fact that PE is right-skewed. Do not describe a raw ±1σ band as a 68 percent band unless the realised coverage is 68 percent.
- Require at least 250 observations. With fewer, set band evidence to `gap` or extend the window; do not draw a band from a handful of points.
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
- The resulting valuation read and the conviction bound. If the denominator is not reconciled to filings, bound conviction at `medium`; if the history is shorter than 750 days, set evidence to `gap` rather than give a strong read.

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

## Four-Test Valuation Read

A single multiple, or a single percentile, cannot answer "is the valuation high or low". A
band sits inside one rate and earnings regime, and a multiple that is low against its own
history can still be high against the return available on a real bond. When the user asks
whether a company is expensive or cheap, run four independent tests, report them as four
rows, and only then state one read. The tests are never averaged.

| Test | Question | Inputs | If the input is missing |
|---|---|---|---|
| T1 Own history | Where does the multiple sit in the company own trailing distribution? | Dated PE or EV/EBITDA series, 750+ observations, prefer 1,250 or a full cycle | Run `Historical Valuation Band`; if the band is not usable, mark T1 `Missing` |
| T2 Rate-adjusted | Does the earnings yield clear the real risk-free alternative? | Earnings yield series and a real 10-year government yield in the same currency | Compute the level if possible and mark T2 `Partial`, unless the denominator is `Unverified`; the read becomes history-relative only. Where no real curve exists, the nominal substitute below gives `Substitute` |
| T3 Implied requirement | How much growth or return does the price require, against the company own record? | Reverse DCF or the business-type implied variable, a WACC range, a terminal assumption | No `undemanding` or `priced for perfection`; the test is `Missing` |
| T4 Cross-sectional | Is the multiple low against comparable companies and the market? | Peer set of five or more names on the same accounting basis and calendar; market median | No cross-sectional claim; never substitute a sector ETF or index multiple |

Status words are fixed: `Full` when the test runs on a complete series, `Partial` when the
test runs on a level without its distribution (for T2, when the growth input for the required
spread is missing), and `Missing` when the test cannot run. A current multiple with no usable
band is T1 `Missing`, not `Partial`.
`Substitute` is a fourth word, on T2 only, for a market with no real-rate curve: the test ran
on the nominal substitute defined below. It counts as `Partial` in every rule that names a
status, and a valuation read that carries it may not justify an action stance.
A verdict is `below`, `in line`, or `above` that test's own reference. Do not use cheap or
expensive as a test verdict; those are aggregate reads, and they come last. A `Missing` test
has no verdict: write `not run`.

### T1 Own History

Use the `Historical Valuation Band` above. Report position, percentile, slope, and the
EPS/multiple decomposition. Three additions apply to a read:

- State which rate and earnings regimes the window covers. A 750-observation window covers
  roughly one regime; a 1,250-observation window is the minimum for a read that claims to
  span more than the current one.
- A percentile is a rank in one window, not a probability of reversion. Do not translate it
  into an expected return.
- Outside a usable band, such as two dated observations, the EPS/multiple decomposition is a
  `derived` description on the reported basis, not a T1 result.
- Run the band twice when the denominator grade is `Watch`: once on the reported series and
  once on normalized earnings, and show the gap. A reported series compared with a normalized
  current multiple is two different measurements on one axis.

### T2 Rate-Adjusted Earnings Yield

The band compares the multiple with itself. This test compares the equity's earnings yield
with the real alternative an investor can hold instead.

```text
earnings yield (%) = 100 * TTM net profit attributable to parent / total market capitalisation
                   = 100 / PE(TTM)
spread (pp)        = earnings yield - 10-year real government bond yield
```

Rules:

- Use a real yield from the same currency: TIPS, index-linked gilt, real Bund/OAT, or JGBi.
  If only a nominal yield is available, subtract a breakeven inflation rate of the same
  maturity and state both inputs. A nominal yield minus a spot CPI print is not a real yield;
  mark T2 `Missing` rather than compute it. Where the market has no real curve and no
  breakeven series, use the nominal substitute below instead of `Missing`.
- Use normalized earnings for the earnings yield, per `references/earnings-normalization.md`.
  State which base was used; a spread on peak earnings is as misleading as the PE.
- Compute the spread percentile over the same trailing window as T1, with at least 250 joined
  observations, joining the rate series to the price dates. Forward-fill a rate for at most seven calendar days, about five business
  days; a longer gap makes that date missing, and the missing dates are excluded and counted.
- Report the level and the percentile as separate lines. The level alone is `Partial`: it
  says how much the equity yields over the real bond now, not where that spread sits.
- A negative spread means the earnings yield is below the real risk-free yield. That is an
  expensive cash-flow read regardless of the PE percentile, and the output says so plainly.
- The spread inherits the earnings-quality gate below. On peak-cycle, trough-cycle, or
  unverified earnings it is as misleading as the PE.
- Do not compare spreads across currencies, and do not compare a spread computed on one
  earnings basis with a spread computed on another.

#### The Required Spread

A positive spread is not by itself a margin. The relevant comparison is the risk premium the
equity must pay for its risk, which is the equity risk premium (ERP) used in
`../../references/cost-of-capital.md`:

```text
required spread (pp) = relevered beta * ERP - expected real growth in earnings per share
shortfall (pp)       = spread - required spread
```

- The beta is the bottom-up, relevered beta used in `../../references/cost-of-capital.md`. This
  is the Gordon-growth identity `earnings yield = risk-free + beta * ERP - g`, rearranged: the
  spread over the real bond has to cover the risk premium the equity carries, less the growth
  the earnings base already provides.
- **`g` is required.** For a mature, no-growth business it is zero and the required spread is
  `beta * ERP`. For a growth company it must be stated with its basis (own five-year rate,
  industry distribution, or `../../references/base-rates.md`). Without a defensible `g`, the
  shortfall is not computed and T2 stays `Partial` at the level.
- **Breakeven growth.** `breakeven_g` in `scripts/lens_calc.py` rearranges the same identity:
  `g* = beta * ERP - (earnings yield - real yield)`. The current earnings yield is enough only
  if real EPS grows in perpetuity at `g*` or more. State `g*` beside the shortfall and bound it
  with `g_bounds`: `g` at or below `reinvestment rate * ROIIC`, and for a perpetuity at or
  below long-run real GDP growth. A `g*` above that bound says the price requires more growth
  than the business can fund.
- Name the ERP family (implied, historical, or survey) and its date. An implied ERP from the
  same market is the natural anchor because it moves with T2's own inputs.
- Comparing a growth company's earnings yield with `beta * ERP` and no `g` is the Fed-model
  error in reverse: it penalises growth for being growth. That is why `g` cannot be omitted
  when the shortfall is reported.
- A spread below the required spread means the equity is being paid less than the price of its
  risk plus its own growth, even though the spread is positive. Report the shortfall; do not
  call a positive spread a margin of safety without it.
- A **free-cash-flow yield** variant (`FCF yield - real 10y`) tests the same question on cash.
  It is required when cash conversion is weak or the earnings base is `Unverified`; report
  both spreads when they disagree and take the lower one as binding.
- The Fed-model shortcut (earnings yield versus nominal 10-year) is a directional cross-check,
  not a test. It ignores inflation and risk; label it as such if shown.
- The market-level version of this test — index earnings yield minus the real 10-year, or the
  implied ERP — is defined in
  `../../market-regime-monitor/references/indicator-definitions.md`. Use the same series for
  T2 and for the regime layer, or the two layers will disagree about the price of risk.

#### The Nominal Substitute

Hong Kong and the A-share market publish no real-rate government curve and no breakeven
series from which one could be built. There T2 runs on nominal inputs and its status is
`Substitute`. The availability matrix in `../../references/market-data-feeds.md` fixes
which markets these are, before the run.

```text
substitute spread (pp) = nominal earnings yield - nominal 10-year government yield
required spread (pp)   = relevered beta * ERP - expected nominal growth in earnings per share
shortfall (pp)         = substitute spread - required spread
```

- The yield is the same-currency nominal government yield: the Exchange Fund Note yield for
  HKD, the China government bond yield for CNY. HIBOR is a market rate, not a government
  curve, and does not stand in for one.
- The inflation basis must match on both sides. The expected inflation inside the nominal
  yield and the expected inflation inside the nominal growth are the same measure over the
  same horizon. A nominal yield against real growth, or two inflation expectations from
  different sources, makes the subtraction meaningless and the status `Missing`.
- `Substitute` counts as `Partial` in every rule that names a status: the aggregate read,
  CC-13, and the output. The read is `history-relative only`. It can support `hold`, but it
  cannot by itself raise the stance; a stance above `hold` that rests on valuation names
  the other layer that carries it.
- Everything else is unchanged: the earnings base is normalized, the percentile needs 250
  joined observations, the level and the percentile are separate lines, and the
  earnings-quality gate applies.
- The substitute is not the Fed-model shortcut. The shortcut compares the earnings yield
  with the nominal yield and stops. The substitute also subtracts the nominal growth the
  earnings base already provides and compares the result with the risk premium.

### T3 Implied Requirement

Solve the implied variable with `../../references/implied-expectations.md` and compare it
with three references, in this order: the company own historical rate, the industry
distribution, and the base rate for that class of outcome in `../../references/base-rates.md`.

Report the solved variable as an absolute quantity, its WACC range, and its terminal
assumption. The five reads are the only vocabulary: `undemanding`, `reasonable`, `demanding`,
`priced for perfection`, `not solvable`. The solved value is what the price requires, not
what the company is expected to deliver. If the business model does not fit a reverse DCF,
solve the business-type variable in the implied-expectations table; if neither fits, T3 is
`Missing`.

T3 reports the six-row `Implied Read Block` in `../../references/implied-expectations.md`:
growth value share, EV bridge, terminal assumption, reinvestment rate, absolute quantity, and
base-rate check. The solve runs on normalized NOPAT; a solve on reported earnings is not a T3
result. `reverse_dcf` and `value_driver_pe` in `scripts/lens_calc.py` do the arithmetic and
return `not solvable` when terminal growth is at or above the WACC, when terminal reinvestment
exceeds NOPAT, or when the implied growth is above `reinvestment rate * ROIIC`.

- Build the WACC per `../../references/cost-of-capital.md` and solve on normalized NOPAT or
  normalized earnings, per `references/earnings-normalization.md`. A reverse DCF on peak
  earnings understates the growth the price requires, which is the error that matters most.
- Report the solved value across the low/base/high WACC range. If the read changes across the
  range, the read is about the discount rate; state that instead of picking a point.
- Business-type substitution is not optional decoration. A bank, insurer, REIT, utility, or
  pre-profit company uses its own required return and its own variable; a WACC-plus-growth
  reverse DCF is `Missing` for those models, not an approximate answer.

**Cross-check with T2.** The growth T2 needs and the growth T3 solves for are on different
bases. Reconcile them with the `Reconciling T2 And T3` table in
`../../references/implied-expectations.md` and run `t2_t3_consistency` in
`scripts/lens_calc.py`: one named ERP family, both rates on a real basis with the inflation
stated, and comparable earnings bases. A difference above one percentage point is an alert
and a finding, not rounding.

### T4 Cross-Sectional

A company can cheapen without becoming cheap, because the whole peer group cheapened first.

- Use five or more peers with the same business-model exposure, accounting basis, fiscal
  calendar, and trailing convention. Name the set and why each name is in it. A peer set
  chosen after seeing the answer is a red flag, not evidence. Build and record the set with
  the `Peer-Set Protocol` in
  `../../sector-industry-research/references/peer-comparison.md`: selection, exclusions,
  aggregation, dispersion, and the change log.
- Report the peer percentile and the market percentile separately. If the company and its
  peers moved together, the move is sector-wide; if the company is an outlier inside a stable
  peer set, it is company-specific. State which one the data supports.
- For A/H, ADR, and B-share structures, compare on the same share-class basis and state the
  structural discount instead of reading it as a valuation gap.
- Fewer than five comparable names, a mixed accounting basis, a mixed calendar, a name added
  after the result was known, or an interquartile range wider than half the median means T4
  is `Missing`; state which condition failed. Do not substitute a sector ETF, an index
  multiple, or a basket of names the user did not name.

### Earnings-Quality Gate

The gate is symmetric and has two conditions: the grade of the denominator, and where the
base sits in the cycle. Both are judged on the base the test actually uses. Reported
earnings must first pass the screens in `../../references/earnings-quality-screens.md`: cash
conversion, accrual ratio, working capital versus revenue growth, cost capitalisation, and
recurring one-offs, with the breach count stated.

- The word cheap requires a `Clean` or `Watch` denominator whose base is not at a cycle
  peak, and an aggregate quality read that is not `Suspected quality problem` or
  `Quality failure`. Otherwise the only permitted description is "a low multiple on
  unverified or peak-cycle earnings".
- The word expensive requires a `Clean` or `Watch` denominator whose base is not at a cycle
  trough. Otherwise the only permitted description is "a high multiple on unverified or
  trough-cycle earnings".
- A base at a cycle peak bounds the read at `reasonable` on the constructive side
  (`undemanding` is not available). A base at a cycle trough bounds it at `reasonable` on
  the severe side (`demanding` and `priced for perfection` are not available). Either way
  the cycle position is named in the same sentence as the multiple.
- Carry the denominator grade from `references/earnings-normalization.md` into every row:
  - `Clean` imposes nothing beyond the input tiers.
  - `Watch` bounds conviction at `medium`, bounds the read at `reasonable` on the
    constructive side, and requires the bridge summary and the normalized multiple next to
    any reported multiple.
  - `Unverified` means T1-T3 do not use TTM, valuation evidence is `gap`, and the read is
    `not solvable`. T3 may be stated only on a normalized base with the bridge shown; a base
    that can be built is `Clean` or `Watch`, not `Unverified`. Without one, T3 is `Missing`.
- For cyclicals, recompute T1 through T3 on mid-cycle earnings before the gate can pass.
- The gate applies to T2 as well: a wide spread on earnings that do not convert to cash is
  not a margin of safety.
- Any action stance resting on valuation is withdrawn while the denominator is `Unverified`.

### Aggregate Read

Count the tests marked `Full`. `Partial`, `Substitute`, and `Missing` all reduce what the output
may claim; `Substitute` counts as `Partial`.

| Full tests | What the output may state | Conviction bound |
|---:|---|---|
| 4 | One of the five reads, with the binding test named | None beyond the input tiers |
| 3 | One of the five reads, with the missing test named | `conviction ≤ medium` |
| 2 | A partial read: name the tests that ran and the tests that did not | `conviction ≤ medium`; the valuation may not justify an action stance |
| 1 or 0 | `not solvable` for the valuation layer; directional language only | Valuation evidence is `gap` |

- When the tests disagree, report all four rows and take the most conservative available
  test as the binding one. Do not average them and do not pick the middle.
- When T2 is `Partial`, `Substitute`, or `Missing`, the read is `history-relative only`. The
  output may say the multiple is below its own history; it may not say the valuation is cheap
  without that qualification.
- When the gate withholds a word, the read is bounded at `reasonable` on that side, and the
  gate is named as the binding constraint. With an `Unverified` denominator the read is
  `not solvable` and valuation evidence is `gap`.

### Failure Boundaries

| Test or gate | Breaks when | Required handling |
|---|---|---|
| T1 | Structural break, peak or collapsed denominator, or history shorter than 750 observations | Use the post-break window, or mark T1 `Missing` and state why |
| T2 | Negative earnings; a nominal-only yield where a real curve exists; currency mismatch; a rate regime shift inside the window | `Partial` level only, `Substitute` where the nominal substitute applies, or `Missing`; state the regime shift so the distribution is not read across it |
| T2 | ERP unstated, or T2 and WACC use different ERP families | Name one ERP family and use it in both; otherwise the test is a level only and the shortfall is not reported |
| T3 | WACC is a guess; two variables are solved at once; the business model does not fit the method | Build the rate per `../../references/cost-of-capital.md`; switch to the business-type variable; otherwise T3 is `Missing` and the aggregate read is `not solvable` |
| Denominator | Bridge cannot be built, or the base is at a cycle peak or trough with no mid-cycle estimate | Grade `Unverified`; no cheap or expensive read; T1-T3 do not use TTM; valuation evidence `gap`; the read is `not solvable` |
| T4 | Fewer than five comparable names; mixed accounting or calendar; peer set chosen after the answer, or a name added after the result was known; an interquartile range wider than half the median | `Missing`; no cross-sectional claim; state which condition failed |
| Gate | Peak-cycle or unverified earnings | No cheap read; the low multiple is a warning |
| Gate | Trough-cycle or unverified earnings | No expensive read; the high multiple is a warning |

### Output

When a user asks whether the valuation is high or low, state:

- The four-row table: test, reference, current value, verdict (`below` / `in line` / `above`),
  and status (`Full` / `Partial` / `Substitute` / `Missing`).
- The aggregate read from the five, the binding test, the number of full tests, and the
  conviction bound.
- The earnings base: the reported-to-normalized bridge in summary, the denominator grade, and
  which tests used which base.
- The discount rate: the low/base/high WACC, the ERP family and date, and the solved value
  across the range. If the rate was guessed, T3 is `Missing` and the read is `not solvable`.
- For T3, the six-row implied read block, and the base-rate table from
  `../../references/base-rates.md` whenever a comparison with history carries the conclusion.
- The earnings-quality gate result with the breach count.
- The named inputs that would move a `Partial`, `Substitute`, or `Missing` test to `Full`: the exact series
  and window, not "more data".

A worked arithmetic check for T2:

```text
PE 25.0x        -> earnings yield 100 / 25.0 = 4.00%
real 10y 2.00%  -> spread = 4.00 - 2.00 = 2.00 pp
```

The numbers above are an arithmetic illustration, not a live data point.

## Margin Of Safety

Give precise action-price ranges only when current price, share count, valuation inputs, and primary filings are dated and cross-checked. Otherwise use directional ranges such as materially below fair value, near fair value, or above fair value.

Express the margin of safety as the distance between the implied assumption and
the historical record, not as a discount to a computed fair value. A 40 percent
discount to a fair value built on a guessed WACC is not a margin of safety. Use the
five reads in `../../references/implied-expectations.md`: undemanding, reasonable,
demanding, priced for perfection, or not solvable. Map the read to bounds
through the `Domain Reads And Their Effects` table in `../../references/scoring-standard.md`.

Required in any output that states a valuation conclusion:

- The solved implied variable, its WACC range, and its terminal assumption.
- The absolute quantity it translates to, such as terminal-year revenue, volume, or implied market share.
- The company own historical rate for that variable, and the industry distribution where available.
- The earnings quality read, because a multiple is only as good as the earnings under it.
