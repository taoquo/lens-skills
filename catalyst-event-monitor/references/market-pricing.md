# Market Pricing

Use this file to rank catalysts and judge whether the market already prices the event. Apply `../../references/scoring-standard.md` for conviction, red flags, and labels. Use `trade-setup.md` when an event may create a trading window.

## Catalyst Scorecard

Score each dimension from 0 to 3. Use the score to prioritize attention, not as a mechanical trading signal.

For all dimensions, 3 means more favorable or better controlled for the setup, and 0 means unavailable, fully priced, high risk, or not actionable as stated.

| Dimension | 3 | 2 | 1 | 0 |
|---|---|---|---|---|
| Timing certainty | Confirmed date/time | Confirmed window | Expected but not confirmed | Rumor or unknown |
| Financial impact | Can change core revenue, margin, cash flow, balance sheet, or legal liability | Can change one important metric | Mostly sentiment or second-order impact | Immaterial |
| Expectation gap | Clear variant view versus consensus/market | Some uncertainty remains | Mostly expected | Fully priced or no identifiable gap |
| Market pricing | Setup not fully reflected or risk/reward asymmetric | Partly reflected | Mostly reflected | Crowded, expensive, or no edge |
| Crowding | Low crowding or contrarian setup | Balanced positioning | Crowded but manageable | Extreme crowding or high unwind risk |

Total score:

- 12-15: `priority catalyst`.
- 8-11: `watchlist only`.
- 4-7: `watchlist only`.
- 0-3: `likely noise` unless new evidence appears.

Do not average away a 0 in timing certainty or financial impact when the request needs a high-conviction catalyst.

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

If options, borrow, or flow data is unavailable, mark it unavailable and lower conviction instead of guessing.

## Interpretation Rules

- Strong fundamentals after a large pre-event run-up may still produce sell-the-news.
- High implied move means the event needs a larger surprise to create favorable price reaction.
- High short interest can create upside convexity only if the event directly challenges the short thesis.
- Low valuation alone is not a catalyst.
- Estimate revisions matter more when the event can start or stop a revision cycle.
- If valuation expands while revisions flatten, treat the setup as fragile.
- An earnings beat driven by accruals, capitalization, one-off gains, or a tax item is not a thesis confirmation. Run the screens in `../../references/earnings-quality-screens.md` on the released period before scoring the surprise, and state which line produced the beat.
- The cleanest expectation gap exists when the price implies an assumption the event can directly falsify. Name that assumption before the event, not after.
