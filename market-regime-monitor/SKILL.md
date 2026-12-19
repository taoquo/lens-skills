---
name: market-regime-monitor
description: Use when assessing market environment, liquidity, sentiment, positioning, greed/fear, overheating, de-risking, hedging, Fed liquidity, SOFR, MOVE, yen carry trade, NAAIM, institutional allocation, retail flows, valuation crowding, hedge fund leverage, or how macro and sentiment conditions affect US stocks, Hong Kong stocks, A-shares, technology shares, or crypto risk assets.
license: MIT
metadata:
  version: 0.19
---

# Market Regime Monitor

## Core Rule

Shared operating rules are in `../references/skill-contract.md`: public-market research only, no personalized investment advice, dated and sourced evidence, confidence and limits, and the exact disclaimer. Apply them to every output.

Assess the market regime using two axes: liquidity conditions and sentiment/positioning crowding. Translate risk-on, de-risking, hedge, or exposure questions into regime reads, risk-budget language, and monitoring triggers.

## Skill Boundary

Use this skill for market environment, liquidity, sentiment, positioning, valuation crowding, cross-market transmission, and risk-budget language. For anything outside that scope, route through `../references/skill-routing.md`.

## Mode Selection

Choose the lightest mode that answers the user:

| User intent | Mode | Minimum input | Output depth | Skips |
|---|---|---|---|---|
| "How is liquidity?" / Fed, SOFR, MOVE, FX stress | `liquidity-scan` | At least 2 valid indicators on the liquidity axis | Liquidity dashboard, red flags, causal channel | The sentiment axis and the matrix |
| "Is sentiment crowded or washed out?" | `sentiment-scan` | At least 2 valid indicators on the sentiment axis | Positioning dashboard, valuation crowding, conviction | The liquidity axis and the matrix |
| "What is the market regime?" | `regime-score` | At least 2 valid indicators per axis | Two-axis score, matrix read, asset impact | Cross-market transmission |
| Regime backdrop for an event or a name | `regime-context` | At least 1 valid dated indicator per axis | `supportive` / `neutral` / `fragile` read, two indicator names, data dates | The two-axis score, the matrix, asset impact |
| Hong Kong, A-share, China, yen carry, cross-asset spillover | `cross-market-transmission` | Market scope plus one dated indicator per transmission leg | Transmission table, proxies, regional limits | The two-axis score and the matrix |
| Review a prior market call | `prior-call-review` | The prior call, its date, and the regime read it stated | Error category (thesis, timing, risk framing, execution, data-quality, regime, catalyst) and the correction | New indicator collection |
| Broad or ambiguous market request | Hybrid | Market scope | Start with regime score, then analyze the binding axis | Every block the chosen modes do not build; record each as `skipped` |

No regime mode runs `sector`, `company`, `valuation`, `catalyst`, `portfolio`, or `trade_plan`; it sets bounds on them.

`regime-context` is the regime layer of `event` mode, not a full regime score; CC-01 and CC-02 still apply. The mapping is in `references/scoring-model.md`.

## Reference Loading

Read only the references needed:

- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For the research log, review cadence, and calibration, read `../references/calibration.md`.
- For an output, log entry, or example written before v0.15, read `../references/label-migration.md`.
- For a consensus estimate or forward multiple, read `../references/consensus-record.md`.
- For credit spreads, real yields, breakevens, and cross-currency basis as risk-appetite inputs, read `../references/credit-and-cross-asset.md`.
- For the ERP family behind a market-level required spread, read `../references/cost-of-capital.md`.
- For historical analogues before assigning a probability to a regime path, read `../references/base-rates.md`.
- For what an index multiple implies about aggregate growth or margin, read `../references/implied-expectations.md`.
- For source priority, freshness TTL, regional proxies, and fallback rules, read `references/data-sources.md`.
- For public endpoints, payload traps, and point-in-time rules, read `../references/market-data-feeds.md`.
- For formulas and interpretation boundaries, read `references/indicator-definitions.md`.
- For status thresholds, axis scoring, and conviction bounds, read `references/scoring-model.md`.
- For Hong Kong, A-share, China, or cross-market transmission, read `references/regional-transmission.md`.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Central bank and Treasury releases, official RRP/reserve/balance-sheet data, exchange and regulator statistics, official policy statements | Liquidity levels, policy settings, official flow and funding data |
| Tier 2 | Exchange and index data, official rates/FX series, index-provider valuation data, published survey series such as NAAIM or AAII, exchange positioning reports | Prices, volatility, valuation, positioning, cross-market proxies |
| Tier 3 | Financial platforms, media commentary, broker notes, prime-broker positioning summaries, aggregator dashboards, derived sentiment composites | Context and proxy only; never the sole basis for a de-risking or risk-on call |

## Conclusion Gates

The regime read is a risk-budget modifier that caps or releases the labels below it; see `Domain Reads And Their Effects` and `Chain Constraints` in `../references/scoring-standard.md` and the shared gate rules in `../references/skill-contract.md`. Do not prescribe personal allocation, cash levels, hedge ratios, or position sizes.

Domain-specific gates. Do not give a strong regime conclusion unless these are satisfied:

- At least 2 valid indicators per axis are dated and sourced, and the liquidity axis includes at least one dated credit spread (HY OAS or IG OAS).
- The binding axis is named, and the conflict between axes is stated when they disagree.
- The causal channel is explicit: funding, discount rates, risk appetite, flows, or forced selling.
- At least one alternative explanation for current market behavior is considered and weighed.
- Indicator readings are compared against a stated historical reference range, not judged in isolation.
- 2-4 concrete data triggers that would invalidate or upgrade the call are defined in advance.

If any gate fails, report a single-axis or directional read, bound conviction, state the missing indicator, and apply the downgrade rule in `../references/skill-contract.md`.

A single extreme indicator is not a regime. Do not label a regime from one data point, and do not average away a severe funding-stress alert.

## Data Freshness Protocol

Apply the timestamp, freshness, and core-figure rules in `../references/data-discipline.md`. Domain additions:

Regime-specific additions:

- Many regime indicators are delayed by design. Grade them `Lagged`, not `Fresh`, and print the reference date next to the value.
- For strong de-risking, hedging, or risk-on conclusions, cross-check at least one liquidity indicator and one sentiment/positioning indicator from primary or reputable secondary sources.
- Bound conviction according to `references/scoring-model.md` when data is stale, paywalled, `Unavailable`, or from a secondary summary.
- A regime read has a shelf life: 5 trading days for a tactical read and 20 trading days for a multi-month read. Past it the read is `Stale` for a current-condition question; cite it as a prior read with its date, or re-run it.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Only one axis has valid data | Report a single-axis read, no matrix regime read, evidence `gap`, conviction `low` |
| A liquidity indicator is past its TTL | Drop the precise level language and describe direction only |
| Positioning data is a weekly or monthly survey | Grade it `Lagged`, state the reference date, do not call it current positioning |
| Only Tier 3 or aggregator data supports the read | Bound conviction at `medium`; no risk-on or de-risking call |
| No historical reference range is available | Describe the change, not the extreme |
| Indicators conflict and no resolving data exists | Label the regime as unresolved and name the data point that would settle it |

## Regime Axes

### 1. Liquidity Dashboard

| Indicator | Primary question | Signal |
|---|---|---|
| Fed Net Liquidity | Is the Fed/Treasury/RRP complex adding or draining liquidity? | Rising = supportive; sharp weekly drop = restrictive |
| SOFR vs Fed Funds | Is overnight funding stressed? | Above upper bound by 10bp+ = stress |
| MOVE Index | Is Treasury volatility forcing deleveraging? | Above 130 = severe bond volatility |
| HY OAS | Is credit pricing risk appetite? | Widening from a low base = early warning; equity strength with HY widening = divergence, not confirmation |
| IG OAS | Is investment-grade credit repricing? | Widening = early risk-appetite warning; direction matters more than the level |
| Yen Carry Trade | Is hidden global leverage unwinding? | Sharp JPY strength or narrowing US-JP spread = risk-off |

For Hong Kong and A-share questions, add the regional indicators in `references/indicator-definitions.md`.

### 2. Sentiment Dashboard

| Indicator | Primary question | Signal |
|---|---|---|
| NAAIM Exposure | Are active managers already fully exposed? | High exposure = crowded |
| Institutional Allocation | Are institutions near historical equity extremes? | High allocation = limited marginal buyer |
| Retail Net Buying | Is retail chasing or capitulating? | Extreme buying = overheated; heavy selling = washed out |
| Index PE(TTM) | Is the trailing, cap-weighted index multiple stretched versus history and the real bond? | High multiple = lower margin of safety; forward P/E is not an input |
| Hedge Fund Leverage | Could forced deleveraging amplify volatility? | High leverage = fragility |

An overheating warning is a sentiment-axis indicator whose status is `alert`; the count is the number of such indicators. A count of 0 is not panic: panic and a washed-out read both require evidence of fear, capitulation, or forced selling that has already occurred.

## Scoring And Conviction

Classify each indicator as supportive, neutral, watch, or alert against the status thresholds in `references/scoring-model.md`, then score it there. An indicator with no threshold in that table is `Unavailable` and is not scored; its level and direction are context. Keep liquidity and sentiment as separate axes before combining them.

Conviction follows the shared definition and the bounds in `references/scoring-model.md`. `Lagged` data carries full weight for a structural regime read and none for a current-condition read.

## Risk Regime Matrix

Combine the two axes before assigning the regime read and its bounds. The binding axis is the axis with the lower normalised score; when the two scores tie, it is the axis with the weaker data quality.

| Liquidity | Sentiment / Positioning | Regime read | Bounds |
|---|---|---|---|
| Easy | Washed out | `risk-on recovery` | No bound from the regime; an `add-candidate` stance still needs its own gates |
| Easy | Crowded | `late-cycle melt-up risk` | CC-02: `add-candidate` requires a valuation or price gate, not momentum |
| Tight | Washed out | `volatile bottoming` | Leverage-sensitive names: `conviction ≤ medium` |
| Tight | Crowded | `fragile` or `de-risking` | CC-01: `stance ≤ hold` and `conviction ≤ low` for high-beta, long-duration, leveraged, low-liquidity, and crowded names |
| Neutral | Neutral | `balanced` | No bound |

## Regime Impact Discipline

When the regime is tight, crowded, fragile, or de-risking, apply CC-01: high-beta, long-duration, leveraged, low-liquidity, and crowded names take `stance ≤ hold` and `conviction ≤ low` unless a name-specific offsetting catalyst is dated and sourced.

Severe funding, Treasury-liquidity, HKD, CNH/FX, or forced-flow stress is a red-flag override. Do not neutralize it with slower sentiment data.

## Workflow

1. Identify market scope: US, Hong Kong, A-share, global, technology, crypto, or cross-asset.
2. Collect latest available liquidity and sentiment indicators, recording dates and data lag.
3. Classify and score each indicator with `references/scoring-model.md`; in `regime-context`, give the context read there and stop.
4. Score liquidity and sentiment separately, then map the two axes into the risk regime matrix.
5. Explain the causal channel and asset impact for the user's scope: US equities, HK equities, A-shares, growth/tech, defensives, rates, USD, or crypto.
6. Identify red-flag overrides, asset groups that require downgraded risk-budget language, and monitoring triggers for the next 1-4 weeks.
7. In `cross-market-transmission`, build the transmission table in `references/regional-transmission.md`: one row per leg, with channel, direction, lag window, and a dated source.
8. In `prior-call-review`, use `../references/calibration.md` to classify the prior call's error under `Error Attribution`, and record the correction with `scripts/lens_log.py close`.
9. Keep the research state card current from the start of the run and write it before presenting the output, per `../references/state-card.schema.json`.
10. Run the `Red-Team Pass` in `../references/review-and-calibration.md` when the `Red-Team Trigger` in `../references/scoring-standard.md` applies, and record the opposing case and the answer in the card.

## Output Template

```markdown
# Market Regime Monitor

Profile: `full` by default; `condensed` in the research desk's `quick` mode or on request; layer read, core figure check, and source pool tables are in `../references/skill-contract.md`.

## Conclusion
[Label line first, then 3–6 sentences: the regime read, the bounds it sets, the main reason, and the review date. In `regime-context`: the three-tier read, the two indicator names, and their dates.]

## Liquidity Dashboard
| Indicator | Latest | Date | Status | Read-through |
|---|---:|---|---|---|

## Sentiment Dashboard
| Indicator | Latest | Date | Status | Read-through |
|---|---:|---|---|---|

## Risk Regime Score
[Omit in `regime-context`. Liquidity axis score / conviction] → [sentiment axis score / conviction] → [regime read, overall conviction, binding axis].

## Regime Axes
[Omit in `regime-context`.]
| Axis | Score | Valid indicators | Read | Comment |
|---|---:|---:|---|---|

## Red Flags
[Funding, Treasury liquidity, HKD/CNH/FX, forced-flow, crowding, or data-quality risks that cannot be averaged away.]

## Causal Channel
[How funding, rates, FX, flows, valuation, leverage, or positioning transmit into the user's market scope.]

## Alternative Explanation
[Other plausible explanation for current asset behavior and why it is weaker/stronger.]

## Asset Impact
[Impact on the user's market scope, with emphasis on beta, duration, leverage, and crowded trades.]

## Positioning Bias And Triggers
[The bounds this regime sets on downstream stances, and the monitoring triggers.]

## Prior Call Review
[Only in `prior-call-review`: the prior call and its date, its error category (thesis, timing, risk framing, execution, data-quality, regime, catalyst), what it got right, and the correction.]

## Decision Impact
[How the regime affects risk-budget language, high beta, duration, crowded trades, liquidity risk, and cross-market exposure.]

## What Would Change The View
[2-4 data releases or market levels that would invalidate, soften, or strengthen the regime call.]

## Confidence And Limits
[What bounds conviction: missing indicators, stale data, conflicts, and unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---:|---|---|---|---|---|---|

## Evidence Sources
| ID | Source | Date | Tier | Locator | Used in |
|---|---|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
