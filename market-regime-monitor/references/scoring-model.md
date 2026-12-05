# Scoring Model

Use this model to make regime calls consistent. It is a research heuristic, not a trading system. Apply the shared rules in `../../references/scoring-standard.md` for conviction, red flags, and labels.

## Indicator Scores

| Status | Score | Meaning |
|---|---:|---|
| Supportive | +1 | Helps risk appetite, liquidity, or market resilience |
| Neutral | 0 | No clear directional pressure |
| Watch | -1 | Creates fragility or requires monitoring |
| Alert | -2 | Active stress, crowding, or forced-flow risk |

Score liquidity indicators and sentiment indicators separately. Do not combine the two axes until each axis has its own read.

This `+1 / 0 / -1 / -2` regime score is an environment-pressure score. It must not be added to 0 to 3 company quality, catalyst, industry, or portfolio scorecards.

## Status Thresholds

Every number in this section is a lens default, `estimated`, and pending review. None is a sourced fact, and none is a standalone reason for a regime read: a threshold only sorts one indicator into a status, and the axis score, the gates, and the evidence still decide the read.

A valid indicator is one that has a status here and therefore a score. An indicator with no defensible threshold is `Unavailable` by default and is not scored: report its level, date, and direction as context, and leave it out of the axis score. `Undated` data is not valid either.

| Indicator | Axis | Supportive (+1) | Neutral (0) | Watch (-1) | Alert (-2) |
|---|---|---|---|---|---|
| HY OAS (bp) | Liquidity | under 300 | 300 to under 450 | 450 to under 600 | 600 and above |
| IG OAS (bp) | Liquidity | under 80 | 80 to under 110 | 110 to under 150 | 150 and above |
| SOFR vs Fed Funds | Liquidity | none | at or below the upper bound of the target range | above the upper bound by under 10bp | 10bp or more above the upper bound |
| MOVE Index | Liquidity | none | none | none | above 130 |
| 10-year real yield | Liquidity | 1-year percentile under 30 | 30 to under 70 | 70 to under 90 | 90 and above |
| VIX | Sentiment | under 16 | 16 to under 22 | 22 to under 30 | 30 and above |
| Market spread (index earnings yield less the real 10-year yield, same currency) | Sentiment | none | shortfall at or below 0 | shortfall above 0, or a market spread below 0 | none |

Row notes:

- SOFR and MOVE carry only the stress boundary the skill already used. Below 130, MOVE has no defensible band, so it is `Unavailable` and is not scored. A single-day SOFR spike stays `watch` until it persists.
- The real-yield row has no absolute level threshold: it uses the 1-year percentile of the same series. A real rate counts only with a same-currency breakeven or an index-linked yield; otherwise it is `Unavailable`.
- The market-spread row is the company layer's rate-adjusted test at index level, where the shortfall is `market spread - required spread`. `g` is required: without a defensible `g` there is no shortfall, so the indicator is `Unavailable` and is not scored, and the level and the 10-year percentile are reported as context. Valuation never scores `supportive`; it caps how much of a rally the regime can call healthy.

No defensible threshold exists for the remaining indicators, so each is `Unavailable` by default and is not scored: Fed Net Liquidity, Yen Carry Trade, USD/CNH, HIBOR / HKD Liquidity, China Policy Liquidity, Breakeven Inflation, and Cross-Currency Basis on the liquidity axis; NAAIM Exposure, Institutional Allocation, Retail Net Buying, Hedge Fund Leverage, Market Breadth, and the put/call ratio and VIX term structure on the sentiment axis. Term premium is outside the indicator set.

## Axis Score

```text
axis score = (sum of the valid indicator scores) / (number of valid indicators)
```

The result is a mean on `[-2, +1]`, so an axis with four indicators and an axis with thirteen are comparable. `regime-score` needs at least 2 valid indicators per axis. With fewer, the axis is `partial`: report the direction it shows, keep it out of the regime matrix, and name the indicator that would complete it. With none, do not score the axis.

## Axis Classification

The band boundaries are lens defaults, `estimated`, and pending review.

| Axis score | Liquidity axis | Sentiment axis |
|---|---|---|
| `+0.5` to `+1` | Easy / supportive | Washed out (supportive), and only with evidence of fear, capitulation, or forced selling that has already occurred. Without that evidence a positive score is complacency, not a washed-out read, and the axis stays `neutral` |
| Above `-0.5` and below `+0.5` | Neutral / mixed | Neutral / mixed |
| `-1` to just under `-0.5` | Tight | Crowded |
| Below `-1`, down to `-2` | Stress | Euphoric / fragile |

For sentiment, negative scores mean crowded, euphoric, leveraged, or fragile.

## Context Read

`regime-context` is the light mode: at least 1 valid dated indicator per axis, no axis score, no matrix. Classify each of the two indicators with the status table, then read:

| Condition | Read |
|---|---|
| Either indicator is `alert` | `fragile` |
| Neither is `alert` or `watch`, and at least one is supportive | `supportive` |
| Anything else | `neutral` |

The output states the read, the two indicator names, and their dates, and names the second indicator each axis would need for a full `regime-score`. A supportive liquidity indicator beside a `watch` or `alert` sentiment indicator is easy but crowded: the read stays what the table says, and CC-02 applies. `fragile` carries CC-01.

## Data Weighting

- `Fresh` primary source: full weight.
- `Fresh` reputable secondary source: full weight for context, not as the sole basis for a strong call.
- `Lagged` source: full weight for a structural read and none for a current-condition read; print the reference date.
- `Stale` source: half weight; bound conviction at `medium`; no precise level language.
- `Undated` source: do not score; list as `Unavailable`.
- Paywalled survey summary: use only as secondary context unless the date and value are clear.

## Conviction

| Conviction | Requirements |
|---|---|
| `high` | At least 2 valid indicators per axis, all `Fresh`, from primary or reputable sources, no unresolved conflict |
| `medium` | One axis is `Fresh` and strong and the other is thin, partly `Stale`, or proxy-based; or the read rests on Tier 3 data only |
| `low` | Data is mostly `Stale` or `Unavailable`, internally conflicting, or missing a key gate |

`Lagged` data does not by itself lower conviction: it carries full weight for a structural regime read and none for a current-condition read.

Severe funding stress overrides a benign average. If SOFR, Treasury liquidity, HKD funding, CNH/FX pressure, or forced-flow risk shows acute stress, do not neutralize it with slower sentiment indicators.

## Asset Risk-Budget Impact

| Regime pressure | Research impact |
|---|---|
| Easy and washed out | Risk-budget language can be more constructive if data is fresh |
| Easy but crowded | Prefer quality, avoid chasing crowded beta, tighten trim triggers |
| Tight but washed out | Use staged and confirmation-based language; avoid leverage |
| Tight and crowded | Downgrade high beta, long duration, low liquidity, and crowded trades |
| Acute funding or FX stress | Red-flag override; state the stress as a red flag, apply CC-01 to the names it covers, and avoid benign average language |

Use this impact table to inform other skills, but do not mechanically adjust their numeric scores.

## Conflict Handling

- State the conflict explicitly.
- Prefer fresher, more direct market prices over delayed surveys for tactical calls.
- Prefer primary official data over media summaries for liquidity and flows.
- Name the tie-breaker: the next release, market level, or flow data that would resolve the conflict.
