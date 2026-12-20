# Valuation Band Guide

[中文](valuation-band.zh-CN.md)

A historical valuation band answers one question: **where does the current multiple sit in the
company's own trailing history?** It is a context exhibit and a cross-check on the valuation
layer. It is not a forecast, a target price, a probability of reversion, or a buy/sell signal.

The method is defined in
[`equity-research/references/valuation-band.md`](../equity-research/references/valuation-band.md)
as a seven-stage production process: subject and comparability, earnings, market cap, pairing,
window and lines, aggregation, reading. This guide covers the data contract, the collection
density, the dependency-free chart utility in this repository, and how to read the result. The NVIDIA worked case is
[`examples/lens-v019-chain-nvda.html`](../examples/lens-v019-chain-nvda.html) (Chinese edition:
[`examples/lens-v019-chain-nvda.zh-CN.html`](../examples/lens-v019-chain-nvda.zh-CN.html)), and its series is
`examples/data/chain-nvda-band.csv`.

## 1. When to use it

Use a PE(TTM) band when all of the following hold:

- TTM net profit attributable to parent is positive and comparable across the window.
- The company has at least 750 daily observations of history (about three years); prefer 1,250 (about five years) or one full cycle.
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

The same construction serves three subjects. A company's own PE(TTM) on total market cap is T1
of the four-test read, owned by `equity-research`. An industry basket (sum of member market caps
over sum of member TTM profit) is context for `sector-industry-research`, and an index built the
same way is valuation-crowding context for `market-regime-monitor`. An industry or index band is
not a company's T1 and is not the T4 cross-section: T4 compares a company with a named peer set,
and a sector ETF or index multiple never stands in for it. Section 2.5 covers the aggregation.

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
6. **Share-count basis.** When the cover-page count changes by at least 1.5x between two
   filings, the tool looks for a single-day price move of about the inverse factor between
   the earlier count's cover date and the later count's filing date. A match is a split: its
   ratio is the count jump snapped to a split-like fraction (2:1, 3:2, 10:1 and the like),
   and a count or EPS figure filed before the split is restated on the rows dated from the
   price gap onward, so the price and the count are on one basis. `basis` names the split.
   A jump that no price move confirms, which is what a share issuance or an already adjusted
   price series looks like, leaves every row that uses a figure filed before the later count
   `basis_unverified` with no multiple; so does a price that at least halves on one day when
   the snapshot has no share count filed after that day. `--splits DATE:RATIO` states a split
   and `--splits none` states there is none; `--price-basis adjusted` says the prices are
   already restated for every split in the snapshot.

The output columns are `date,price,ttm_ni,shares,ttm_eps,pe,known_at,status,basis,fact_ids`.

- `known_at` is the latest `filed` date among the facts used: the day the row became
  computable.
- `status` is `ok`, `missing:ttm`, `missing:shares`, `missing:eps`,
  `non-positive-earnings`, or `basis_unverified`. Only `ok` rows carry a multiple; the chart
  drops the others and counts them.
- `basis` names the tags, the method, any split a figure was restated for, and the price record when `--price-source` is given. `fact_ids`
  lists `concept|start|end|filed|accession` for every fact used.
- The JSON summary lists the splits in `splits` and the rows left without a multiple by an
  unconfirmed basis in `basis_unverified`.
- In market-cap mode `ttm_eps` is `ttm_ni / shares`, a derived helper and not a reported EPS.

The price file is `date,close`, the unadjusted close. `--as-of` caps the rebuild and `--cik`
asserts the filer. A missing series is never estimated; the row says why.

A vendor daily close is Tier 3 and may stand in for the exchange close only when the two-source
fidelity check passes. The two vendor kline feeds are disabled by default, so each fetch is a
local snapshot run with `--allow-disabled`, and the payloads stay on the machine.

```bash
python3 -I scripts/lens_data.py fetch vendor-eastmoney-kline --allow-disabled \
  --param secid=105.NVDA --param klt=101 --param fqt=0 --param beg=20210827 --param end=20260827
python3 -I scripts/lens_data.py fetch vendor-tencent-kline --allow-disabled \
  --param symbol=usNVDA.OQ --param beg=2021-08-27 --param end=2026-08-27 --param count=2000
python3 -I scripts/price_feed_check.py \
  --primary data/snapshots/vendor-eastmoney-kline/<snapshot>.json \
  --secondary data/snapshots/vendor-tencent-kline/<snapshot>.json \
  --symbol NVDA --start 2021-08-27 --end 2026-08-27 \
  --splits 2024-06-10:10 --output nvda-close.csv
```

`scripts/price_feed_check.py` compares the two snapshots' dates and closes and writes the price
file only when no check failed. It prints the `price-source` value to pass to `pit --price-source`,
which records the feed and the snapshot digest in every row's `basis`. The checks, and what
they do not prove, are the `Two-Source Fidelity Check` in `references/market-data-feeds.md`.

A band built on this price is Tier 3: the price carries provenance `vendor-derived`, conviction
is bounded at `medium`, and the band cannot by itself support an action stance.

`--ni-tag` takes the tag that carries net income attributable to parent, which for a US filer
is `us-gaap:NetIncomeLoss`. `us-gaap:ProfitLoss` includes noncontrolling interests; when the
filer reports `us-gaap:NetIncomeLossAttributableToNoncontrollingInterest` and the tag is
`ProfitLoss`, the tool warns that the denominator is not attributable to parent.

### 2.3 Collection density

The density of the collection decides what a window means. Each row is one series.

| Item | Density | Rule | Record |
|---|---|---|---|
| Single-quarter net profit attributable to parent | One value per quarter per company | A disclosed single quarter, or the difference between two cumulative figures with the same start: Q1 is the first-quarter cumulative, Q2 = half-year − Q1, Q3 = nine-month − half-year, Q4 = full year − nine-month | Period start and end, `published_at`, filing identifier, figure as reported |
| Restatement of a quarter | One value per restatement | Replaces the earlier figure from its own `published_at` | Both figures and both dates |
| Preliminary results (a flash report, or a pre-announcement that states a figure) | One value per announcement | Not part of the TTM; a provisional series that uses one is labelled `estimated` until the report is filed | The figure, its date, and the later reported figure |
| TTM net profit | Recomputed at every market-cap date | The latest four consecutive quarters with `published_at` on or before that date | `known_at`, the latest `published_at` among the four |
| Adjusted (扣非) profit | One value per quarter | The same derivation on the adjusted series | The same fields |
| Closing price | One value per trading day | The unadjusted close; no forward adjustment | Date, close, source, and its tier |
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

The 750-observation standard is a daily count. A weekly series cannot carry a three-year band: about 156 observations are below the floor, so a weekly band needs at least five years (`--window 260`) and must say so. The `--window 750` and `--slope-window 250` defaults are daily counts too; on a weekly series set the slope window to about 52, one year in each half. A longer window is not automatically better: a window that reaches back across a different earnings or rate regime compares the multiple with a different subject, so state what the window covers.

### 2.4 Pairing: as known on each date, and the period-aligned view

The signal-grade series pairs each date with the TTM that was public on that date. A quarter enters the TTM on its `published_at`, not on its period end. Between a quarter's end and its disclosure the multiple still runs on the previous TTM, and the step to the new TTM falls on the disclosure date. For A-shares the disclosure deadlines are 30 April for the annual report and the first quarter, 31 August for the half-year, and 31 October for the third quarter, so the provisional tail after a period end is up to four months.

Some practitioners divide every date in a quarter by the TTM that ends with that quarter, and recompute the quarter once its report arrives. That period-aligned view shows the multiple against the earnings of its own quarter and removes the disclosure-date step, but it uses figures that were not public on those dates. Label it `restated, not point-in-time`, keep it beside the as-known series, and never read a percentile, a band position, or a backtest from it.

The utility checks the knowledge date only in the price-with-earnings format of section 2.1. A period-aligned file in `date,pe` or `date,market_cap,ttm_net_profit` form has no knowledge date to check, so the label has to be carried by you; a period-aligned file in the price-with-earnings format has its restated rows dropped as look-ahead errors, which is the correct outcome.

### 2.5 Aggregating an industry or an index

`PE(t) = Σ market_cap_i(t) / Σ TTM_i(t)` over the members `i`, each member paired with its own as-known TTM. The two sums are computed member by member and then divided; member P/Es are never averaged. Feed the sums to the utility as a `date,market_cap,ttm_net_profit` file.

- Members: a point-in-time list, the index as it was on each date, or a fixed list, today's members carried back. State which. A fixed list carries survivorship bias and is descriptive.
- A member is in both sums on a date or in neither. A member whose TTM is not yet known on that date is out of both sums. If the summed profit is at or below zero, the multiple is unavailable.
- Weights: none. The ratio of sums is not the cap-weighted average of member P/Es that an index provider publishes, which is what `market-regime-monitor` means by `Index PE(TTM)`. The two are different numbers; keep one construction per series.
- Evidence: member earnings are Tier 1 from filings, and member market caps carry the tier of their closes under the Stage 3 rule. A vendor's ready-made industry or index P/E is Tier 3 and usually a different construction; use it as a cross-check only.
- The aggregate band is context for the layer that owns the subject. It is not a company T1 and cannot support a company label.

## 3. Quick start

The utility is Python 3.9+ standard library only. From the repository root:

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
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
Latest: 2026-08-27 PE 43.55 | lower 36.0062 | mid 45.1696 | upper 59.6292 | percentile 44.27 | slope rising | window 750 | observations 1255
```

Open the SVG in a browser, or embed it in an HTML or PDF deliverable. The Figure Contract in
`valuation-band.md` describes the required chart elements.

The repository's worked case is typeset through Folio rather than this utility. Its HTML holds a
`<figure data-folio-diagram-slot="chain-band">` slot, and Folio's `embed-drawing` fills it from a
`line-chart` fixture that `tools/examples/build_chain_case.py` builds from the tracked series and
writes to `reports/chain-nvda-band-folio.json` (gitignored). That path adds the visible accessible
data table, the host-fit record, and the final-size text check. The dependency-free utility remains
the standalone fallback and the source of the daily band table.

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

`--method mean --k 1` draws the three reference lines many practitioners use: the mean, the mean
plus one standard deviation, and the mean minus one standard deviation of the trailing window.
They are the rolling form of the fixed lines in a full-sample chart; a fixed full-sample version
is `all-history descriptive` (section 5). State `k` and the realised coverage; the
normal-distribution figures 68.27 percent (one standard deviation) and 95.45 percent (two)
describe a normal sample, not a PE sample.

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

Two checks decide how much weight the mean lines can carry. The distribution check tabulates the
window's multiples into equal-width bins and compares the counts with the normal curve of the
same mean and standard deviation; a long right tail, a second hump, or a long flat stretch says
the sample is not normal. The realised coverage is the share of the latest window's rows whose
`pe` lies between the `lower` and `upper` of the last row in the `--table-output` CSV. It is
about 60 percent for P20/P80 by construction, and it is whatever the sample gives for the mean
method.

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

Three rules keep the position read honest:

- Inside the band is in line with the subject's own window. Above the upper line or below the lower line says how rare that position is in the window; it is a statement about the sample, not a forecast and not a probability of reversion.
- A position can persist. A multiple can sit at its lower line for years while the window turns over, so the band does not time the turn.
- The multiple has two variables. A low multiple on falling profit can be a falling price at a constant multiple, so check the denominator before reading a low position as cheap.

The decomposition is exact on a log basis:
 `log(price) = log(EPS) + log(PE)`. Report which
contribution dominated over the same window as the band. If the multiple dominated, the move
is about the discount rate, positioning, or sentiment; if EPS dominated, run the earnings-quality
screens before crediting it. With price and earnings in the input, `--diagnostics` carries the
split over the latest window as `eps_pe_decomposition`.

The split compares the first and last rows of the latest window as they are stored. When the
input carries the `basis` column of `lens_data.py pit` and a split falls between the two ends,
the ends are on different share bases: the result then carries `consistent: false`,
`basis_ratio`, and `dominant: inconsistent`, the utility says so on stderr, and `restated`
carries the same decomposition with the start row put on the end row's basis. On the tracked
series, whose stored price, share count, and EPS change basis together on 2024-08-28, the
stored legs read price −22.5 percent and EPS +91.5 percent; `restated` gives price +675.0
percent and EPS +1,814.6 percent, which is what the case reports. The multiple change, −59.5
percent, is the same either way. An input without the `basis` column cannot be checked, so
restate the window start yourself before reporting the price and EPS legs.

`--diagnostics` also carries the sample-quality read. `effective_sample` is the number of
distinct PE values in the latest window; a series with long unchanged stretches has far fewer
distinct values than rows. `pinned_segment` is true when one band edge stayed at the same value
for at least `max(20, window / 10)` observations, and `longest_constant_run` gives that run's
start, end, and value. A pinned edge is set by a cluster that is still inside the window, not by
current information: on the tracked series the lower edge sat at 36.01x for 431 observations,
from 2024-12-26 to 2026-08-27, because the same two observations, 2024-04-12 and 2024-11-18,
occupied the P20 rank for the whole run while every value entering or leaving the window was above
them; the multiple itself traded between 34.8x and 76.6x. Report a pinned edge beside the position
read. It does not change the band, and it is not a signal.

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
[`equity-research/references/valuation-read.md`](../equity-research/references/valuation-read.md):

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
  --input examples/data/chain-nvda-band.csv \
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
Use $equity-research to show NVIDIA's PE(TTM) band and tell me where 43.6x sits in its own history.
Use $equity-research to put Microsoft's current multiple in a rolling five-year percentile band.
```

The skill enters `valuation-band` mode and returns:

- The multiple and denominator convention.
- The sampling frequency, the window, the observation count, and whether it covers a full cycle.
- Whether the series is as known on each date or period-aligned.
- The band method and coverage (P20/P80, P16/P84, log-PE μ ± kσ, or raw mean ± kσ).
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

- Title: `[Company] PE(TTM) Band`. For a basket, `[Basket] PE(TTM) Band`.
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
a value label. The NVIDIA case plots the same elements through Folio. The exhibit covers the
latest 750-observation window only, from 2023-10-02 to 2026-08-27, so that every plotted date
carries a band; the fixture the builder writes carries twelve evenly spaced dates from that window
on a time scale: the PE(TTM) line, its lower band edge (P20), and its upper band edge (P80) at each
date. The latest point is the current multiple and carries no value label. The caption carries what
the contract's subtitle and footer ask for — ticker, reported-basis TTM and its formula, window,
last update, band method, coverage, and `descriptive, not a signal` — and the table under the
figure carries the reads and the window diagnostics: current PE, percentile, slope, the lower,
middle, and upper band values, the effective sample, the pinned interval, and the band width.
`embed-drawing` generates the visible twelve-row data table and the host-fit trace;
`scripts/pe_band_chart.py` remains the dependency-free fallback and writes the daily
`date,pe,lower,middle,upper,percentile` table.

## 10. Worked NVIDIA example

The tracked case is `examples/lens-v019-chain-nvda.html` (Chinese edition `examples/lens-v019-chain-nvda.zh-CN.html`) and its series is
`examples/data/chain-nvda-band.csv`. The earnings side of the series is filed data:
trailing-twelve-month net income and the cover-page share count come from the EDGAR company facts
that were public on each date, through `scripts/lens_data.py pit`. The price side is not: it is a
seeded geometric random walk (seed 19, start 22.00 on the post-split basis, drift 0.68, volatility
0.35, 1,255 sessions on the Cboe trading calendar). The band is therefore illustrative, and the
case carries it with treatment `Exclude`: it exercises the method and supports no conclusion, no
level, and no probability of reversion.

The band uses a 750-observation rolling window and P20/P80:

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output nvda-pe-band.svg \
  --window 750 --min-obs 250 \
  --method percentile --lower 20 --upper 80 \
  --title "NVIDIA PE(TTM) Band" \
  --subtitle "NVDA · 1,255 observations · rolling 750-observation window · reported-basis TTM · through 2026-08-27" \
  --source "Source: EDGAR company facts for TTM net income and shares; seeded price path, not a price record" \
  --note "Point-in-time rolling band. Descriptive, not a signal, forecast, or target price."
```

Result: current PE 43.55x, lower 36.01x, middle 45.17x, upper 59.63x, percentile 44.27, slope
rising. The multiple sits inside its own band, a little below the rolling middle.

In the case this is not test T1. T1 is `Missing`: the only dated price series is illustrative, so
there is no unadjusted close from a record, Tier 2 or vendor, to build a point-in-time PE band,
and the exhibit's pinned
lower edge and 2.98th-percentile band width would not support a read even if the prices were real.
T2 is `Missing` (the real 10-year yield is 2.34 percent on 2026-08-27, but the earnings yield needs
a real price and the denominator is `Unverified`), T3 is `Missing` (no WACC can be built: no equity
risk premium family, no bottom-up beta, no market-value weights), and T4 is `Missing` (an 8-name
peer set on 6 fiscal year-end dates, no market median, and no peer multiple without prices). The
aggregate read is `not solvable`, the valuation layer is a gap, and neither the word cheap nor the
word expensive is used. The case's label is `hold` with conviction `low`, evidence `gap`, and
contingency `standing`; the binding constraint is the earnings-quality red flag, not the valuation.

The decomposition over the same window is earnings-led: from 2023-10-02 to 2026-08-27, price
+675.0 percent, EPS(TTM) +1,814.6 percent, and the multiple −59.5 percent, so the price gain is
not a re-rating. Read the caveat in section 6 before quoting the price and EPS legs: the window
spans the split-basis switch of 2024-08-28, and the utility's own diagnostics compare the two ends
as they are stored.

Run with `--diagnostics` on the same series, the latest window holds 750 observations with 745
distinct values and `pinned_segment` is true: the lower edge sat at 36.01x for 431 observations,
from 2024-12-26 to 2026-08-27, because the same two observations (2024-04-12 and 2024-11-18)
occupied the P20 rank for the whole run. The band is descriptive either way; the diagnostic says
how much of the window is moving.

The case itself takes the Folio path. `tools/examples/build_chain_case.py` builds the `line-chart`
fixture from the tracked series and writes it to `reports/chain-nvda-band-folio.json`
(`reports/chain-nvda-band-folio.zh-CN.json` for the Chinese edition, both gitignored):
the PE(TTM) line over twelve evenly spaced dates from 2023-10-02, with the lower (P20) and upper
(P80) band edges at each date, on a time scale. The DSL cap is 12 categories and 3 series, which is
why the case samples dates rather than plotting 1,255 daily points and carries the rolling middle
in the caption and the table under the figure. The host slot is filled with:

```bash
python3.12 ~/.claude/skills/folio/scripts/folio.py embed-drawing \
  reports/chain-nvda-band-folio.json \
  --host-contract a4-portrait \
  --host-file path/to/host-with-chain-band-slot.html \
  --output-host path/to/filled.html \
  --artifact-dir examples/assets/folio \
  --slot chain-band \
  --caption "<composed by the builder from the card>" \
  --profile embed
```

The command writes the artifact, the visible accessible table, and the host-fit record, and
`verify-drawing-host` checks the result. The builder runs the whole sequence; use it when
rebuilding the case or adapting the fixture to another host.

## 11. Table fallback

If a chart cannot be rendered, use the `--table-output` CSV or this compact table:

| Date | PE | Lower | Middle | Upper | Percentile |
|---|---:|---:|---:|---:|---:|
| 2026-08-27 | 43.55 | 36.01 | 45.17 | 59.63 | 44.27 |

Add a text summary: `PE 43.6x, P20/P80 band 36.0x–59.6x, middle 45.2x, percentile 44.3, slope
rising, 750-observation window, 1,255 observations.` Do not describe a chart that was not
produced.

The Folio `embed-drawing` path emits the visible table automatically from the fixture's series,
so the chart and the fallback cannot disagree on the plotted values. The utility's
`--table-output` CSV adds the rolling middle and percentile at every date; use it when the host
needs the full daily series rather than the chart's twelve dated samples.

## 12. Checklist before publishing

- [ ] Positive, comparable TTM earnings for the whole window.
- [ ] At least 750 observations in the window; prefer 1,250 or a full cycle.
- [ ] At least 250 valid observations in the latest window.
- [ ] Collection density stated: earnings per quarter with disclosure dates, market cap per trading day, or weekly with the window consequence.
- [ ] Series labelled as known on each date, or period-aligned and descriptive.
- [ ] TTM denominator reconciled to filings, or conviction bounded at `medium`.
- [ ] Price record stated: a Tier 2 source, or a vendor close that passed the two-source fidelity
      check, labelled `vendor-derived` with conviction bounded at `medium`.
- [ ] Reported versus adjusted convention stated and not mixed.
- [ ] Total market cap and all share classes; share count changes handled.
- [ ] For a basket: member rule, the same members in both sums, and no weights.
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
