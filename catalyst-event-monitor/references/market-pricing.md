# Market Pricing

Use this file to rank catalysts and judge whether the market already prices the event. Apply `../../references/scoring-standard.md` for conviction, red flags, and bounds. Use `trade-setup.md` when an event may create a trading window. The inputs behind each dimension, and what to do when one cannot be sourced, are in `data-sources.md`.

## Catalyst Scorecard

Score each of the five dimensions from 0 to 3. Use the score to prioritize attention, not as a mechanical trading signal.

For every dimension, 3 means more favorable or better controlled for the setup, and 0 means the dimension is measured at its worst state: rumor or unknown timing, immaterial impact, fully priced or no identifiable gap, no edge, or extreme crowding. 0 is never a stand-in for missing data.

| Dimension | 3 | 2 | 1 | 0 |
|---|---|---|---|---|
| Timing certainty | Confirmed date/time | Confirmed window | Expected but not confirmed | Rumor or unknown |
| Financial impact | Can change core revenue, margin, cash flow, balance sheet, or legal liability | Can change one important metric | Mostly sentiment or second-order impact | Immaterial |
| Expectation gap | Clear variant view versus consensus/market | Some uncertainty remains | Mostly expected | Fully priced or no identifiable gap |
| Market pricing | Setup not fully reflected or risk/reward asymmetric | Partly reflected | Mostly reflected | Crowded, expensive, or no edge |
| Crowding | Low crowding or contrarian setup | Balanced positioning | Crowded but manageable | Extreme crowding or high unwind risk |

An input that was searched and not found is `Unavailable`, never 0. The dimension it feeds is `Unavailable` as well, is left out of the total, and is recorded in `Data Freshness` with its effect on evidence and conviction. The availability matrix in `data-sources.md` states which input feeds which dimension and when that input is required.

Total score, from the scored dimensions only:

- 12-15, with all five dimensions scored: `priority catalyst`.
- 8-11: `watchlist only`.
- 4-7: `watchlist only`.
- 0-3: `likely noise` unless new evidence appears.

Apply these caps after reading the band:

- Timing certainty or financial impact scored 0 or `Unavailable`: the tier cannot be `priority catalyst`.
- Market pricing `Unavailable`: the tier caps at `watchlist only`.
- Any dimension `Unavailable`: the total is partial, is stated as partial, and caps at `watchlist only`.

The tier is a domain read, not a label: it produces bounds, and the label is the result of every bound together. Only a `hard catalyst` can be a `priority catalyst`. A `soft catalyst` sets `contingency = event-dated`. A `narrative catalyst` sets `conviction ≤ low`. `noise` and `likely noise` are no basis for a stance. `watchlist only` cannot support an action stance. Apply the catalyst row of `Domain Reads And Their Effects` in `../../references/scoring-standard.md`; the type test is in `event-taxonomy.md`.

Do not call an event attractive to trade solely because it scores high on materiality. If expectation gap is unclear, implied move is demanding, crowding is extreme, or downside is hard to bound, the read is `watchlist only`, or `likely noise` when the event is not material.

## Market Pricing Checklist

For material events, check what the market appears to price:

- Price action: 1-week, 1-month, and 3-month absolute and relative return.
- Volume and liquidity: unusual volume, turnover, float constraints, block trades.
- Valuation: multiple expansion/compression versus peers and history.
- Implied assumption: what the current price already requires, solved through `../../references/implied-expectations.md`. If the event delivers exactly what the price implies, the expectation gap is zero regardless of how material the event is.
- Options: implied move, IV rank/percentile, skew, event premium where available.
- Short pressure: short interest, days to cover, borrow cost, utilization where available.
- Revisions: consensus revenue, EPS, EBITDA, margin, target price, or guidance revisions.
- Flows and positioning: ETF/sector flows, fund positioning, retail flows where relevant and dated.

If an input in the availability matrix in `data-sources.md` cannot be sourced, record it `Unavailable`, leave the dimension it feeds unscored, and state the effect on evidence instead of guessing. Do not lower a score to 0 because the data is missing.

## Interpretation Rules

- Strong fundamentals after a large pre-event run-up may still produce sell-the-news.
- High implied move means the event needs a larger surprise to create favorable price reaction.
- High short interest can create upside convexity only if the event directly challenges the short thesis.
- Low valuation alone is not a catalyst.
- Estimate revisions matter more when the event can start or stop a revision cycle.
- If valuation expands while revisions flatten, treat the setup as fragile.
- An earnings beat driven by accruals, capitalization, one-off gains, or a tax item is not a thesis confirmation. Run the screens in `../../references/earnings-quality-screens.md` on the released period before scoring the surprise, and state which line produced the beat.
- The cleanest expectation gap exists when the price implies an assumption the event can directly falsify. Name that assumption before the event, not after.
