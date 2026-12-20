# Quant Risk Framework

Use this file to add lightweight quantitative discipline to portfolio and watchlist risk reviews.

## Purpose

This framework identifies concentration, shared exposures, and stress-period correlation. It is not an optimizer and does not produce personal allocation targets.

The `## Quant Risk Snapshot` block needs dated return history for the names. Without it, give the qualitative cluster table only, omit the quantitative block, and record `evidence = gap` for the portfolio layer in the research state card. The return history is a dated series from `price-*`, `vendor-eastmoney-kline`, `vendor-tencent-kline`, or a user-supplied file, per `data-inputs.md`.

## Required Checks

| Check | What to measure or estimate | Required caveat |
|---|---|---|
| Single-name concentration | Largest position or equal-weight assumption | If weights are missing, label as watchlist only |
| Top 3 / Top 5 concentration | Share of portfolio or assumed watchlist impact | Do not infer personal constraints |
| Sector / theme exposure | Clustered industry, theme, value chain, or profit pool | Different tickers can be the same risk |
| Factor exposure | Growth, value, quality, momentum, high beta, duration, small cap, cyclicality | Use proxy labels if factor data is unavailable |
| Macro exposure | Rates, USD liquidity, credit, commodities, inflation, China policy, FX | State the transmission channel |
| Catalyst overlap | Multiple names depending on the same event, customer, policy, or revision cycle | Shared catalyst can reduce diversification |
| Liquidity risk | Low float, thin trading, high borrow cost, ETF/index flow, forced selling risk | Mark unavailable if no dated data |
| Stress correlation | Correlations likely to rise under funding, policy, or risk-off stress | Qualitative only when no dated return history is supplied |
| Drawdown contribution | Names or clusters likely to drive the largest downside scenario | Use scenario logic, not exact loss forecasts, when data is thin |

## Quant Risk Snapshot

Use this structure:

```markdown
## Quant Risk Snapshot
| Risk Lens | Finding | Evidence / Proxy | Conviction | Portfolio Read-Through |
|---|---|---|---|---|
```

## Stress Scenario Discipline

The drawdown / stress table is defined once, in `risk-triggers.md`, and `SKILL.md` repeats it verbatim. Do not define a second scenario table here. The shock driver uses the risk-driver names in that file.

State the bound each scenario adds to the upstream label in `## Decision Impact`, not as an extra column: `conviction ≤ low`, `stance ≠ add-candidate`, `stance ≤ trim-review`, `stance ≤ exit-review`, or `evidence = gap`.

Do not output exact hedge size or rebalance percentage.

## Missing Data Handling

- Missing weights: use equal-weight watchlist assumption and state it is not a portfolio allocation review.
- Missing prices: degrade `candidate-review` to `watchlist-priority`; avoid price-sensitive stances.
- Missing factor data: use transparent proxy labels.
- Missing liquidity data: mark liquidity risk unavailable and lower conviction.
- Missing return history: qualitative cluster table only, omit the `## Quant Risk Snapshot` block, and record `evidence = gap` for the portfolio layer in the research state card.
