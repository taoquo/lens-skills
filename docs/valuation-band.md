# Valuation Band Guide

[中文](valuation-band.zh-CN.md)

A historical valuation band answers one question: **where does the current multiple sit in the
company's own trailing history?** It is a context exhibit and a cross-check on the valuation
layer. It is not a forecast, a target price, a probability of reversion, or a buy/sell signal.

The method is defined in
[`equity-research/references/valuation-framework.md`](../equity-research/references/valuation-framework.md).
This guide covers the data contract, the dependency-free chart utility in this repository, and
how to read the result. The NVIDIA worked case is
[`examples/lens-v013-valuation-read-nvda.html`](../examples/lens-v013-valuation-read-nvda.html).

## 1. When to use it

Use a PE(TTM) band when all of the following hold:

- TTM net profit attributable to parent is positive and comparable across the window.
- The company has at least three years of trading history; prefer five years or one full cycle.
- The business mix, accounting policy, and share count have not structurally changed inside the
  window. If they have, use only the post-break period and say so.
- You have a dated price or market-cap series and can state the TTM denominator convention.

Do not use a PE band for pre-profit companies, negative earnings, banks and insurers (use P/B
versus ROE, or P/EV), cyclicals at a peak without normalized earnings, or a company whose
denominator is not comparable across the window. Route to the appropriate method instead of
forcing a band.

A band is also not a standalone label. It can support `undemanding`, `reasonable`, or
`demanding` as a cross-check. It cannot produce `priced for perfection` or `not solvable`
without the implied-variable solve and the earnings-quality screens, and it cannot support
`add-candidate`, `trim-review`, or any action stance on its own.

## 2. Data contract

### 2.1 CSV formats

The utility accepts a ready-made PE series:

```csv
date,pe
2026-11-20,13.37
2026-11-23,17.73
2026-11-24,16.67
```

or market cap and TTM net profit, from which it computes `PE = market_cap / ttm_net_profit`:

```csv
date,market_cap,ttm_net_profit
2026-11-20,2990000000000,224000000000
2026-11-23,3966000000000,224000000000
2026-11-24,3740000000000,224000000000
```

or a price with the earnings known on that date, from which it computes `PE = price / ttm_eps`
and checks the knowledge date (the figures are illustrative):

```csv
date,price,ttm_eps,published_at
2026-11-20,133.70,10.00,2026-11-19
2026-11-23,177.30,10.00,2026-11-19
2026-11-24,166.70,10.00,2026-11-19
```

`ttm_ni` with `shares` is accepted in place of `ttm_eps`, and `known_at` in place of
`published_at`. A file that carries `pe` as well as price, earnings, and a knowledge date, as
the output of `scripts/lens_data.py pit` does, is plotted from its `pe` column and is still
checked against the knowledge date.

Rules:

- `PE(TTM) = total market capitalisation / TTM net profit attributable to parent`.
- Use **total** market cap and total shares, not free float. For A+H or B-share structures,
  include all share classes.
- Build TTM as `current-year cumulative + prior full year - prior-year same cumulative`.
  Switch the denominator on the **announcement date**, not the period end. For a backtest, use
  the figures as originally reported at that date, not later restatements.
- Pair each date with the unadjusted close of that date. A forward-adjusted or re-based price
  series restates the past on today's basis and is not point-in-time; the rules are in
  `references/market-data-feeds.md`.
- One percentile for a single fixed window is descriptive only. The band test compares each
  date with the window that ended on that date.
- Label reported versus adjusted earnings. For A-shares, compute a second series on
  扣非归母净利 and report the gap.
- Do not mix reported and adjusted PE in one band.
- A vendor PE series is Tier 3 evidence. Reconcile the denominator to filings when possible;
  otherwise bound conviction at `medium`.
- Record `as_of`, `published_at`, and `retrieved_at` separately.
- The knowledge date is `published_at` or `known_at`. A row whose earnings were published
  after its price date is a look-ahead error: the utility drops it and counts it on stderr
  and in the diagnostics. A row whose `status` column is present and is not `ok` is dropped
  and counted the same way.

The dates may be ISO `YYYY-MM-DD`, `YYYY/MM/DD`, or `YYYYMMDD`. Rows with missing, non-numeric,
zero, or negative PE are skipped and counted on stderr.

### 2.2 Building the series with the fetch tool

`scripts/lens_data.py pit` rebuilds a point-in-time PE series from a `sec-companyfacts` snapshot
and a price file, so that each price date is paired with the earnings and the share count that
were public on that date.

```bash
LENS_CONTACT=research@example.org python3 -I scripts/lens_data.py fetch sec-companyfacts --param cik=0001045810
python3 -I scripts/lens_data.py pit \
  --facts data/snapshots/sec-companyfacts/<snapshot>.json \
  --prices nvda-close.csv \
  --ni-tag us-gaap:NetIncomeLoss \
  --output nvda-pit.csv
python3 scripts/pe_band_chart.py --input nvda-pit.csv --output nvda-pe-band.svg \
  --diagnostics nvda-pe-band.diagnostics.json
```

Replace `LENS_CONTACT` with a real contact address: the SEC requires a User-Agent that carries
one, and the tool refuses the fetch without it. The snapshot path is the `snapshot` field of the
envelope that `fetch` prints. The envelope, the exit codes, and the snapshot rules are in
`references/market-data-feeds.md`.

How it computes:

1. **Quarters.** A duration fact of 80-100 days is one quarter. A longer year-to-date fact
   yields its quarter as the difference from the previous year-to-date fact with the same
   start, when that one ends 80-100 days earlier. A gap in the chain leaves the quarter
   missing. A quarter longer than 100 days, as in a 16-week retail calendar, is not
   recognized; the row reports missing rather than guessing.
2. **What was known.** A fact counts only when its `filed` date is on or before the price
   date. A restatement is a second fact for the same period; before it was filed the earlier
   figure is used, so rebuilding today gives the same row as rebuilding then.
3. **TTM.** The latest four consecutive quarters known on the price date. Fewer than four
   leaves the row `missing:ttm`.
4. **Share count.** `dei:EntityCommonStockSharesOutstanding`, the cover-page count of the
   latest filing known on that date, is the market-cap share count. When the filer has never
   tagged it, the tool falls back to `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`
   and writes `shares=weighted-average-diluted-fallback` in `basis`; that is a period average
   and belongs to the EPS denominator, so a row built on it is not a market-cap multiple.
5. **PE.** `--pe-method market-cap` (default): `PE = price x shares / TTM net income`.
   `--pe-method eps`: `PE = price / TTM diluted EPS`, where TTM EPS is the sum of the four
   reported quarterly `us-gaap:EarningsPerShareDiluted` figures, each on its own weighted
   average. The two differ when the share count moves inside the window.

The output columns are `date,price,ttm_ni,shares,ttm_eps,pe,known_at,status,basis,fact_ids`.

- `known_at` is the latest `filed` date among the facts used: the day the row became
  computable.
- `status` is `ok`, `missing:ttm`, `missing:shares`, `missing:eps`, or
  `non-positive-earnings`. Only `ok` rows carry a multiple; the chart drops the others and
  counts them.
- `basis` names the tags and the method. `fact_ids` lists
  `concept|start|end|filed|accession` for every fact used.
- In market-cap mode `ttm_eps` is `ttm_ni / shares`, a derived helper and not a reported EPS.

The price file is `date,close`, the unadjusted close. `--as-of` caps the rebuild and `--cik`
asserts the filer. A missing series is never estimated; the row says why.

`--ni-tag` takes the tag that carries net income attributable to parent, which for a US filer
is `us-gaap:NetIncomeLoss`. `us-gaap:ProfitLoss` includes noncontrolling interests; when the
filer reports `us-gaap:NetIncomeLossAttributableToNoncontrollingInterest` and the tag is
`ProfitLoss`, the tool warns that the denominator is not attributable to parent.

## 3. Quick start

The utility is Python 3.9+ standard library only. From the repository root:

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/nvda-pe-ttm-illustrative.csv \
  --output nvda-pe-band.svg \
  --table-output nvda-pe-band.csv \
  --summary-json nvda-pe-band.json \
  --diagnostics nvda-pe-band.diagnostics.json
```

It writes:

- `nvda-pe-band.svg` — self-contained chart with the PE line, the rolling band, the
  latest-point marker, and the footer.
- `nvda-pe-band.csv` — optional `date,pe,lower,middle,upper,percentile` table; this is also the
  table fallback when a host cannot render SVG.
- `nvda-pe-band.json` — optional latest-observation summary, including the current PE, band,
  percentile, slope, window, and observation count.
- `nvda-pe-band.diagnostics.json` — optional window diagnostics: the window's effective
  sample, the longest run on which a band edge did not move, the band-width percentile, and
  the EPS/PE decomposition.

The command also prints a one-line summary:

```text
Latest: 2026-11-24 PE 16.67 | lower 32.496 | mid 49.14 | upper 64.882 | percentile 0.53 | slope falling | window 750 | observations 1410
```

Open the SVG in a browser, or embed it in an HTML or PDF deliverable. The Figure Contract in
`valuation-framework.md` describes the required chart elements.

The repository's worked case is typeset through Folio rather than this utility. Its HTML holds a
`<figure data-folio-diagram-slot="pe-band">` slot, and Folio's `embed-drawing` fills it from the
tracked `line-chart` fixture `examples/data/nvda-pe-band-folio.json`. That path adds the visible
accessible data table, the host-fit record, and the final-size text check. The dependency-free
utility remains the standalone fallback and the source of the daily band table.

## 4. Options

| Option | Default | Meaning |
|---|---|---|
| `--input` | required | CSV path: `date,pe`; `date,market_cap,ttm_net_profit`; or `date,price,ttm_eps,published_at` |
| `--normalized-input` | none | Optional second CSV, same dates as `--input`, with the multiple on normalized earnings |
| `--diagnostics` | none | Optional JSON with the window's effective sample, the longest pinned run, the band-width percentile, and the EPS/PE decomposition |
| `--output` | `pe-band.svg` | SVG output path |
| `--table-output` | none | Optional CSV with the band at every date |
| `--summary-json` | none | Optional JSON summary of the latest observation |
| `--real-yield-input` | none | Optional `date,real_yield` CSV for the rate-adjusted earnings-yield spread |
| `--yield-col` | `real_yield` | Real-yield column name |
| `--spread-table-output` | none | Optional `date,earnings_yield,real_yield,spread` CSV |
| `--date-col` | `date` | Date column name |
| `--pe-col` | `pe` | PE column name |
| `--market-cap-col` | `market_cap` | Market-cap column, used when `pe` is absent |
| `--profit-col` | `ttm_net_profit` | TTM profit column, used when `pe` is absent |
| `--price-col` | `price` | Price column, used with earnings and a knowledge date |
| `--eps-col` | `ttm_eps` | TTM EPS column; `ttm_ni` with `shares` is accepted in its place |
| `--published-col` | `published_at` | Knowledge-date column; `known_at` is accepted too |
| `--window` | `750` | Trailing observations in the rolling band |
| `--min-obs` | `250` | Minimum observations before the band is drawn |
| `--method` | `percentile` | `percentile` or `mean` |
| `--lower` / `--upper` | `20` / `80` | Percentiles for the percentile method; P20/P80 is a 60% central band |
| `--k` | `1.0` | Standard-deviation multiplier for the mean method |
| `--slope-window` | `250` | Observations in each half of the slope comparison |
| `--width` / `--height` | `960` / `520` | SVG viewBox dimensions; both have minimums |
| `--title` | `PE(TTM) Band` | Chart title |
| `--subtitle` | empty | Ticker, window, data date, denominator convention |
| `--source` | empty | Source line in the footer |
| `--note` | rolling band caveat | Second footer line |

Use P16/P84 for a 68% central band, or state the realized coverage explicitly. P20/P80 is not a
68% band. For the mean method, remember that raw PE is right-skewed; state `k` and the empirical
coverage, and treat the raw μ ± kσ band as a visual cross-check only. A log-PE band is the
preferred cross-check.

These flags apply to `scripts/pe_band_chart.py`. A Folio chart fixture fixes the canvas width at
960 and accepts a height of 400–720 in steps of 4; both the line and bar types also cap categories
at 12 and series at 3. Section 9 explains how the case fits the band into that budget.

## 5. How the band is computed

For each date `t`, with a trailing window `W`:

1. Take the observations in `[t-W, t]` only. No future data enters the calculation.
2. Sort the sample.
3. Percentile method: lower = P20, middle = P50, upper = P80. The current percentile is the
   share of the sample at or below the current PE.
4. Mean method: middle = mean, lower = `max(0, mean - k * stdev)`, upper = `mean + k * stdev`.
5. Slope: compare the median of the last `slope-window` observations with the median of the
   preceding `slope-window`; call the result `rising`, `falling`, or `flat` at a 2% threshold.

The band starts after `min-obs` observations. During the warm-up it uses the observations
available since the start of the file; after `window` observations it is a true trailing window.
The footer says `window ≤ N obs` for that reason. If you need a full-window band from the first
drawn point, set `--min-obs` equal to `--window`. The footer also says `latest window M obs`,
the number of observations the band at the latest date actually used.

A full-sample band drawn across the whole history uses future information. It may be shown as
an all-history descriptive reference, clearly labelled, but it cannot be used for the percentile
or as a signal.

## 6. How to read it

Report five reads, not one:

| Read | What to report | Why it matters |
|---|---|---|
| Position | Current PE versus the current lower, middle, and upper band | Where the price sits, but not whether the centre is stable |
| Percentile | Share of the window at or below the current PE | Distribution-free, but still window-dependent |
| Slope | Direction and size of the rolling median over the last 1–2 years | A falling centre can make the same absolute multiple look cheaper than it is |
| Regime | Earnings trend, rates/ERP, and any structural break | A low multiple on falling earnings, or in a higher-rate regime, is not automatically cheap |
| Decomposition | Split the price move into the EPS(TTM) and multiple contributions | A rising price on flat EPS is a re-rating; a falling multiple on rising EPS is a de-rating |
| Sample quality | The window's effective sample, and the longest run on which a band edge did not move | A band whose edge is pinned by one historical cluster, or a window with far fewer distinct values than rows, is thinner than its observation count suggests |

The decomposition is exact on a log basis: `log(price) = log(EPS) + log(PE)`. Report which
contribution dominated over the same window as the band. If the multiple dominated, the move
is about the discount rate, positioning, or sentiment; if EPS dominated, run the earnings-quality
screens before crediting it. With price and earnings in the input, `--diagnostics` carries the
split over the latest window as `eps_pe_decomposition`.

`--diagnostics` also carries the sample-quality read. `effective_sample` is the number of
distinct PE values in the latest window; a series with long unchanged stretches has far fewer
distinct values than rows. `pinned_segment` is true when one band edge stayed at the same value
for at least `max(20, window / 10)` observations, and `longest_constant_run` gives that run's
start, end, and value. A pinned edge is set by a cluster that is still inside the window, not by
current information: on the tracked illustrative series the upper edge sat at 117.79x from
2024-05-14 to 2026-01-07 because the 2023 cluster stayed in the window, while the multiple itself
traded between 35.9x and 78.4x. Report a pinned edge beside the position read. It does not change
the band, and it is not a signal.

Map the result to one of the five valuation reads: `undemanding`, `reasonable`, `demanding`,
`priced for perfection`, or `not solvable`. The band can support the first three as a
cross-check. It cannot produce the last two without the implied-variable solve and the
earnings-quality screens.

Before calling a low band position cheap, or a high band position expensive, run the denominator
checks:

- TTM earnings quality: OCF/NI, accrual ratio, receivables and inventory versus revenue,
  capitalised R&D, and recurring one-offs.
- A-shares: non-recurring gains and losses, government subsidies, asset disposals, and
  investment income.
- Cyclicals: use mid-cycle earnings, not peak TTM earnings. A low PE at a cyclical peak is a
  warning, not a bargain.
- The check is symmetric: a high PE at a cyclical trough is a warning, not a verdict. The
  gate in the framework withholds cheap on unverified or peak-cycle earnings and expensive
  on unverified or trough-cycle earnings.
- Negative or zero TTM earnings: PE is undefined. Switch method and mark the PE band unavailable.

Pair the band with the earnings trend and the 10-year yield or equity risk premium. A PE band
is not rate-adjusted.

## 7. A Band Is One Test Of Four

The band answers test T1 of the four-test valuation read: where the multiple sits in the
company's own history. It cannot answer "is the valuation high or low" on its own, because it
holds the rate regime and the earnings cycle fixed. The other three tests are defined in
[`equity-research/references/valuation-framework.md`](../equity-research/references/valuation-framework.md):

| Test | Question | Support in this repository |
|---|---|---|
| T1 Own history | Where does the multiple sit in its own trailing distribution? | The band above, and `scripts/pe_band_chart.py` |
| T2 Rate-adjusted | Does the earnings yield clear the real 10-year yield, and does the spread cover the risk premium? | `--real-yield-input`; the script computes the level and, with enough matched dates, the spread percentile. The required spread is the relevered beta times the ERP in `references/cost-of-capital.md`, less expected real growth |
| T3 Implied requirement | How much growth does the price require? | The reverse DCF in `references/implied-expectations.md`, with the WACC built in `references/cost-of-capital.md` |
| T4 Cross-section | Is it low against a named peer set and the market? | No utility; the peer table follows the `Peer-Set Protocol` in `sector-industry-research/references/peer-comparison.md` |

The rate-adjusted spread is:

```text
earnings yield (%) = 100 / PE(TTM), on normalized earnings
spread (pp)        = earnings yield - 10-year real government yield
shortfall (pp)     = spread - (relevered beta x ERP - expected real growth)
```

A positive spread is not yet a margin: the question is whether it covers the risk premium the
earnings base does not already cover. For a mature business the growth term is zero; for a
growth company it must be stated, or the shortfall is not computed and T2 stays a level only. The
earnings side uses the normalized base from
[`equity-research/references/earnings-normalization.md`](../equity-research/references/earnings-normalization.md),
not raw TTM, whenever the denominator grade is `Watch` or worse.

Plot that base as a second line: `--normalized-input` takes a CSV with the same dates as
`--input` and the multiple on normalized earnings, draws it in the muted colour, and reports the
gap in the summary JSON as `normalized.gap_vs_reported` and `normalized.percentile_gap`. Both
series must come from the same price series; the tool refuses a normalized file whose dates
differ.

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/nvda-pe-ttm-illustrative.csv \
  --output nvda-pe-band.svg \
  --real-yield-input real10y.csv \
  --spread-table-output spread.csv \
  --summary-json summary.json
```

The yield CSV is `date,real_yield` in percent, positive or negative. A PE date borrows the most
recent yield within seven calendar days; a longer gap makes that date missing. The summary JSON
carries a `spread` object with a `status`:

- `Full`: at least `--min-obs` matched dates in the window, so the level, the P20/P80 band, and
  the percentile are reported.
- `Partial`: too few matched dates. Only the level is reported, and the valuation read is
  `history-relative only`.

The aggregate rule is in the framework: four full tests for a full read; three bound conviction
at `medium`; two mean the valuation cannot justify an action stance; one or none is
`not solvable`. No test result is called cheap or expensive until the earnings-quality gate
passes and the denominator grade is at least `Watch`; an `Unverified` denominator withdraws
both words, sets valuation evidence to `gap`, and blocks any action stance resting on
valuation.

## 8. Using it through the skill

Ask the equity-research skill a question such as:

```text
Use $equity-research to show NVIDIA's PE(TTM) band and tell me where 16.7x sits in its own history.
Use $equity-research to put Microsoft's current multiple in a rolling five-year percentile band.
```

The skill enters `valuation-band` mode and returns:

- The multiple and denominator convention.
- The window, observation count, and whether it covers a full cycle.
- The band method and coverage (P20/P80, P16/P84, or log-PE μ ± kσ).
- Current position, percentile, and slope.
- The EPS(TTM) and multiple contribution to the price move.
- The failure checks and any that are unavailable.
- The valuation read and the conviction bound.

If the question is whether the valuation is high or low, the skill enters `valuation-read` and
reports all four tests with a status for each, rather than answering from the band alone.

If you ask what to do next, the skill continues into `decision-framework`; the band on its own
does not produce an action stance. If the host cannot render a chart, the skill outputs the
compact table fallback instead of describing a chart that was not produced.

## 9. Figure Contract

A `Valuation Band` figure must include:

- Title: `[Company] PE(TTM) Band`.
- Subtitle: ticker, window, observation count, last update, and reported versus adjusted
  denominator.
- x-axis: date. y-axis: PE(TTM). The latest point is the current value.
- One line: the point-in-time PE series.
- Three lines or a shaded band: lower, middle, and upper values from the rolling window at each
  date. A Folio `line-chart` is limited to three series; when the PE line and two bounds use all
  three, carry the rolling middle in the table and caption instead of dropping a bound.
- Reads: current PE, current percentile, slope direction, and the current lower, middle, and
  upper band values, carried in the metrics strip and the band-read table.
- Footer: source, TTM formula, band method, coverage, and `descriptive, not a signal`.

Rules:

- The band at date `t` uses only observations up to `t`.
- Do not label the latest point with its value. The figure carries the trend and the position
  against the band; the numbers belong in the strip, the table, and the caption.
- The line and the band use the same denominator convention.
- Do not truncate the y-axis to make the current value look extreme; show zero or state the
  truncation in the caption.
- If the host cannot render a chart, output the table fallback with the same fields.
- Never present the figure as a buy/sell signal, target price, or probability of reversion.

The utility implements these elements for a standalone SVG and marks the latest point without
a value label. The NVIDIA case plots the same
elements through Folio: one linear PE axis that holds the 2023 peak at 214x and the 2026 value
at 16.7x flattens the period the case is about, so the exhibit starts at 2023-12, where the
current 750-observation band begins. The tracked `line-chart` fixture carries twelve evenly
spaced dates from 2023-12 to 2026-11 on a time scale: the PE(TTM) line, its lower band edge
(P20), and its upper band edge (P80) at each date. The latest point is the current multiple
and carries no value label; the current PE, percentile, slope, and the rolling middle are in
the metrics strip, the band-read table, and the caption.
`embed-drawing` generates the visible twelve-row data table and the host-fit trace;
`scripts/pe_band_chart.py` remains the dependency-free fallback and writes the daily
`date,pe,lower,middle,upper,percentile` table.

## 10. Worked NVIDIA example

The case is illustrative, not live market data. It uses a 750-observation rolling window and a
P20/P80 band:

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/nvda-pe-ttm-illustrative.csv \
  --output nvda-pe-band.svg \
  --window 750 --min-obs 250 \
  --method percentile --lower 20 --upper 80 \
  --title "NVIDIA PE(TTM) Band" \
  --subtitle "NVDA · 1,410 observations · rolling 750-observation window · reported-basis TTM · through 2026-11-24" \
  --source "Source: quarter-end PE anchors from a vendor series, daily path interpolated; not a live feed" \
  --note "Point-in-time rolling band. Descriptive, not a signal, forecast, or target price."
```

Result: current PE 16.7x, lower 32.5x, middle 49.1x, upper 64.9x, percentile 0.5, slope
falling. That is test T1, and it is `below` its own band. Test T2 has a level and no
distribution: the 6.0% earnings yield sits 3.1pp above the 2.88% real 10-year, and there is no
real-yield history to place the spread in a percentile. Test T3 requires only a 6.2% ten-year
NOPAT CAGR. Test T4 is `Missing` because there is no peer set on a common accounting basis. Two
full tests cannot justify an action stance, and the earnings-quality gate decides the rest: TTM
EPS of $9.31 is up 143% year on year and Q3 CFO/NI is 0.74, so the low multiple sits on peak,
weakly converting earnings. Cheap is withdrawn and the read is capped at `reasonable`. The move
from 2023-Q4 to 2026-Q4 is EPS-led: price +213%, EPS(TTM) +1,125%, multiple -74.4%, so the price
gain is not a re-rating. The label remains `hold` because cash conversion and governance, not
price, are the constraint.

Run with `--diagnostics` on the same illustrative series, the window holds 750 observations with
680 distinct values and `pinned_segment` is true: the upper edge sat at 117.79x for 432
observations, from 2024-05-14 to 2026-01-07, because the 2023 cluster stayed inside the trailing
window. The band is descriptive either way; the diagnostic says how much of the window is moving.

The case itself takes the Folio path. `examples/data/nvda-pe-band-folio.json` is the tracked
`line-chart` fixture: the PE(TTM) line over twelve evenly spaced dates from 2023-12, with the
lower (P20) and upper (P80) band edges each date carried, on a time scale. The DSL cap is 12
categories and 3 series, which is why the case samples dates rather than plotting 1,410 daily
points and carries the rolling middle in the caption and table. The host slot is filled with:

```bash
python3.12 ~/.claude/skills/folio/scripts/folio.py embed-drawing \
  examples/data/nvda-pe-band-folio.json \
  --host-contract a4-portrait \
  --host-file path/to/host-with-pe-band-slot.html \
  --output-host path/to/filled.html \
  --artifact-dir examples/assets/folio \
  --slot pe-band \
  --caption "Reported-basis TTM; 12 dated samples from 1,410 daily observations; the y-axis starts at 0x. Descriptive, not a signal." \
  --profile embed
```

The command writes the artifact, the visible accessible table, and the host-fit record. Run
`python3.12 .../folio.py verify-drawing-host path/to/filled.html` before rendering. The case is
already filled; use this sequence when rebuilding it or adapting the fixture to another host.

## 11. Table fallback

If a chart cannot be rendered, use the `--table-output` CSV or this compact table:

| Date | PE | Lower | Middle | Upper | Percentile |
|---|---:|---:|---:|---:|---:|
| 2026-11-24 | 16.67 | 32.50 | 49.14 | 64.88 | 0.53 |

Add a text summary: `PE 16.7x, P20/P80 band 32.5x–64.9x, middle 49.1x, percentile 0.5, slope
falling, 750-observation window, 1,410 observations.` Do not describe a chart that was not
produced.

The Folio `embed-drawing` path emits the visible table automatically from the fixture's series,
so the chart and the fallback cannot disagree on the plotted values. The utility's
`--table-output` CSV adds the rolling middle and percentile at every date; use it when the host
needs the full daily series rather than the chart's twelve dated samples.

## 12. Checklist before publishing

- [ ] Positive, comparable TTM earnings for the whole window.
- [ ] At least 750 trading days; prefer 1,250 or a full cycle.
- [ ] At least 250 observations in the band.
- [ ] TTM denominator reconciled to filings, or conviction bounded at `medium`.
- [ ] Reported versus adjusted convention stated and not mixed.
- [ ] Total market cap and all share classes; share count changes handled.
- [ ] Rolling, point-in-time band; no full-sample signal.
- [ ] Knowledge date checked: no row uses earnings published after its price date.
- [ ] Diagnostics read: effective sample and any pinned interval reported beside the position.
- [ ] Normalized line plotted when the denominator grade is `Watch` or worse.
- [ ] Window, observations, method, and coverage stated.
- [ ] Position, percentile, slope, regime, and EPS/PE decomposition reported.
- [ ] Failure checks run; missing checks marked unavailable.
- [ ] Figure or table fallback produced; no invented chart.
- [ ] Folio line chart: at most 12 categories and 3 series; the rolling middle is in the table and
      caption; no value label on the latest point; any y-axis truncation is stated.
- [ ] Caption says `descriptive, not a signal`.
