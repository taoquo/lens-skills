# Exposure Framework

Use this file to diagnose concentration and shared risk drivers. Use `quant-risk-framework.md` for the lightweight quantitative snapshot and `../../references/scoring-standard.md` for red-flag overrides.

## Exposure Dimensions

The dashboard has one dimension set of fourteen. The core eight are always attempted; when the input behind one is missing, record that dimension as unmeasured rather than as diversified. The conditional six are built when their trigger applies, and a dimension that was not run is recorded as not run.

| Dimension | What To Check | Build |
|---|---|---|
| Name concentration | Largest positions, top 3/top 5 share, single-name dependence | Core |
| Sector / industry | Industry clusters, upstream/downstream overlap, same profit pool | Core |
| Geography / listing venue | US, Hong Kong, A-share, ADR, offshore China, emerging markets | Core |
| Currency | USD, HKD, CNH/CNY, JPY, EUR revenue/cost/debt exposure | Core |
| Factor / style | Growth, value, quality, momentum, high beta, small cap, duration, cyclicality | Core |
| Macro | Rates, USD liquidity, credit, commodities, inflation, China policy, global risk appetite | Core |
| Liquidity / crowding | Low float, high short interest, crowded long, ETF/index flow, borrow cost | Core |
| Thesis overlap | Multiple names depending on the same customer, product cycle, policy, or narrative | Core |
| Earnings | Shared reporting season, guidance sensitivity, margin assumptions | Conditional: a reporting season or guidance event falls inside the horizon |
| Policy / regulation | Same regulator, subsidy, antitrust, export control, reimbursement, data rules | Conditional: one named policy or rule affects more than one holding |
| Credit / funding | Shared refinancing windows, covenant sensitivity, cash-runway limits, and dependence on the same issuance market. See `../../references/credit-and-cross-asset.md` | Conditional: leverage, a refinancing window, or a funding-dependent thesis is present |
| Direction | Whether apparent long and short exposures actually offset, or express the same driver twice | Conditional: a short leg, hedge, or pair is present |
| Implied assumption | How many holdings require a demanding or priced-for-perfection assumption. Names in different sectors that all need above-historical growth are one valuation bet. See `../../references/implied-expectations.md` | Conditional: a valuation-driven conclusion is being drawn |
| Earnings quality | How many holdings share the same quality weakness, such as poor cash conversion, heavy capitalization, or dependence on one-off gains. See `../../references/earnings-quality-screens.md` | Conditional: a conclusion rests on reported earnings |

## Concentration Thresholds

These thresholds are lens defaults, `estimated`, and pending review. They are not sourced facts, and they are not personal constraints.

| Measure | Threshold (`estimated`) | Read when breached |
|---|---|---|
| Top-three combined weight | Above 50 percent of the portfolio | At least one of the three names takes `stance ≤ trim-review` |
| Largest single name | Above 20 percent of the portfolio | That name takes `stance ≤ trim-review` |
| Largest correlated cluster share | Above 30 percent of the portfolio | At least one name in the cluster takes `stance ≤ trim-review` |

The portfolio read is `risk-concentrated` or `balanced`. It is a portfolio-level read and never a name-level label:

- `risk-concentrated` requires at least one name bounded at `stance ≤ trim-review`, or at `stance ≤ exit-review` when the driver is a thesis break or an unacceptable evidence gap, with the driver named. The bound is a reclassification under G4, so the concentration red flag is stated as confirmed.
- `balanced` is the read when no threshold is breached. It adds no bound.
- A breached threshold that cannot yet be tied to a name and a driver is not `balanced`: record the breach, name the missing evidence, and leave the read open in the research state card.

A weight that breaches a threshold because price moved rather than because the thesis improved is a rebalance watch signal, not a reason to change a stance by itself.

## Concentration Flags

Use these as research flags, not hard rules:

- One name dominates portfolio impact.
- Top 3 names drive most downside scenario.
- Multiple names rely on the same valuation multiple expansion.
- Different tickers are actually the same factor bet.
- Currency or listing venue risk is hidden by company labels.
- "Diversified" watchlist is mostly one industry chain or one macro regime.
- Stress-period correlation is likely to rise across names that look unrelated in normal markets.
- Top 3/top 5 exposure, equal-weight watchlist impact, or shared catalyst exposure dominates the conclusion.
- Several names depend on the same refinancing window or the same issuance market.
- A hedge or short leg is assumed to offset a long but shares its driver, so the pair is one directional bet rather than two.
- Gross exposure is treated as diversified because net exposure looks small.
- Several holdings require an above-historical growth or margin assumption, so the portfolio is one duration bet regardless of sector labels.
- Two or more holdings breach the same earnings-quality screens, which usually means one accounting practice or one industry convention rather than two independent situations.

## Correlated Risk Cluster

For each cluster, state:

- Names affected.
- Shared driver.
- Evidence and date.
- Transmission channel.
- What data would reduce or increase the risk.

Do not assume low correlation from different sectors if the same macro or liquidity driver dominates.

A name that would join a cluster the portfolio already holds above the cluster-share threshold takes `stance ≠ add-candidate`, the overlap is stated, and `conviction ≤ low` or `evidence = gap` applies. That is CC-06 in `../../references/scoring-standard.md`, and the bound holds even when the new name is the better business.
