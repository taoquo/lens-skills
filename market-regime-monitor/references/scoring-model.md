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

## Axis Classification

| Axis score | Classification |
|---:|---|
| +2 or higher | Easy / supportive |
| -1 to +1 | Neutral / mixed |
| -2 to -3 | Tight or crowded |
| -4 or lower | Stress or euphoric/fragile |

For sentiment, negative scores mean crowded, euphoric, leveraged, or fragile. Washed-out sentiment can be supportive only when there is evidence of fear, capitulation, or forced selling that has already occurred.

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
| `high` | At least two `Fresh` indicators per axis, primary or reputable sources, no unresolved conflict |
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
