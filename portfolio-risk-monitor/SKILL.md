---
name: portfolio-risk-monitor
description: Use when reviewing a public-market portfolio or watchlist for risk concentration, factor exposure, sector/geography/currency overlap, style crowding, drawdown risk, watchlist priority, add/trim/exit candidates, rebalance watch signals, correlated theses, or questions like which names matter most, which holdings share the same risk driver, or whether risk is concentrated in valuation, earnings, policy, FX, rates, liquidity, or market regime.
license: MIT
metadata:
  version: 0.19
---

# Portfolio Risk Monitor

## Core Rule

Shared operating rules are in `../references/skill-contract.md`: public-market research only, no personalized investment advice or asset allocation, dated and sourced evidence, confidence and limits, and the exact disclaimer. Apply them to every output.

This skill does not decide the user's total asset allocation, risk tolerance, or exact position size. It diagnoses concentration, correlated exposures, priority, drawdown risk, trigger conditions, and rebalance watch signals.

Reuse conclusions from upstream skills when they are available instead of repeating full company, industry, or catalyst deep dives. See `../references/skill-routing.md` for which skill owns which input.

## Skill Boundary

Use this skill for portfolio or watchlist concentration, correlated exposures, risk clusters, quantitative risk snapshots, priority ranking, drawdown scenarios, and rebalance-watch signals. For anything outside that scope, route through `../references/skill-routing.md`.

## Mode Selection

Choose the lightest mode that answers the user:

| User intent | Mode | Minimum input | Output depth | Skips |
|---|---|---|---|---|
| "Review my watchlist" / "who matters most?" | `watchlist-priority` | The name list with tickers | Priority ranking, thesis status, evidence gaps | Weights-based concentration, the quant snapshot, drawdown scenarios |
| "Where is my portfolio risk?" | `risk-dashboard` | The name list plus weights, or an explicit equal-weight assumption | Concentration, factor/geography/sector/currency exposure | `company`, `valuation`, `catalyst`; the label is read from the state card, not produced |
| "Which names should I add/trim/exit?" | `candidate-review` | The name list, weights, and a dated current price for every name | Bounds on the upstream labels and trigger-based candidates, not personal allocation | No upstream layer is re-run; each name's label is read from the state card |
| "What could hurt this portfolio?" | `drawdown-scenario` | The name list plus weights and sector or factor tags; dated return history when available | Scenario shocks, correlated losses, monitoring variables | Priority ranking and candidate review |
| Broad or ambiguous portfolio request | Hybrid | The name list | Start with risk dashboard, then rank the highest-impact names | Every block the chosen modes do not build; record each as `skipped` |

`candidate-review` needs a dated current price for every name. When a price is missing or `Stale`, degrade to `watchlist-priority` and describe direction only.

If weights, cost basis, risk constraints, or current prices are missing, use equal-weight or user-provided watchlist analysis and label the limitation clearly.

## Reference Loading

Read only the references needed:

- For input schema, data quality, and freshness, read `references/data-inputs.md`.
- For the vendor endpoints behind holding prices and flow series, their known traps, and the absent-empty-unrecognized distinction, read `../references/market-data-feeds.md`.
- For the fourteen exposure dimensions, the concentration thresholds, and the correlated-cluster rules, read `references/exposure-framework.md`.
- For lightweight quantitative concentration, factor, liquidity, stress correlation, and drawdown-contribution checks, read `references/quant-risk-framework.md`.
- For the priority scorecard and the three priority tiers, read `references/priority-framework.md`.
- For drawdown scenarios, risk drivers, and monitoring triggers, read `references/risk-triggers.md`.
- For rebalance watch signals, the bounds this skill adds, and research follow-up workflow, read `references/rebalance-watch.md`.
- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For the research log, review cadence, and calibration, read `../references/calibration.md`.
- For an output, log entry, or example written before v0.15, read `../references/label-migration.md`.
- For a consensus estimate or forward multiple, read `../references/consensus-record.md`.
- For shared refinancing windows, covenant sensitivity, and funding-driven correlation, read `../references/credit-and-cross-asset.md`.
- For whether a hedge or short leg actually offsets a long, and for gross versus net exposure, read `../references/short-and-relative-value.md`.
- For the reference class behind any drawdown or stress probability, read `../references/base-rates.md`.
- For whether multiple holdings share the same demanding implied assumption, which is a valuation-driven risk cluster, read `../references/implied-expectations.md`.
- For whether several holdings share the same earnings-quality weakness, read `../references/earnings-quality-screens.md`.
- For whether several holdings share the same reinvestment-dependent thesis, which is a capital-allocation risk cluster rather than a stock-specific one, read `../references/capital-allocation-record.md`.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md` and `../references/skill-contract.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Company filings, official announcements, exchange disclosures, index-provider classifications | Company-specific risks, sector and currency classification, disclosed exposures |
| Tier 2 | Exchange data, company IR, official macro/rates/FX data, sector index data | Prices, sector/geography/currency, market regime context |
| Tier 3 | Financial platforms, broker notes, media, consensus datasets, ETF/flow summaries | Context and proxy data only |

Holdings, weights, cost basis, and constraints are user-provided plan parameters, not evidence. Accept them as given, label them `user-provided`, and classify and check them using the User-Provided Input rules in `../references/data-discipline.md`. Any factual claim inside the user input still needs a Tier 1 or Tier 2 source.

Do not infer missing personal constraints.

## Conclusion Gates

Turn the portfolio read into bounds with the `Domain Reads And Their Effects` table in `../references/scoring-standard.md`, and apply the shared gate rules in `../references/skill-contract.md`. Do not present personalized buy/sell/allocation advice, target weights, exact position sizes, or transaction instructions.

Domain-specific gates. Do not give a strong portfolio-risk conclusion unless these are satisfied:

- Portfolio/watchlist constituents are explicit.
- Weights are provided or equal-weight/watchlist assumption is stated.
- Current price or valuation-sensitive data is dated, or the limitation is explicit.
- The main risk driver is mapped to evidence, using the ten risk-driver names in `references/risk-triggers.md`: valuation, earnings, policy, FX / rates, liquidity, crowding, balance sheet, governance, correlation, stress correlation.
- The concentration thresholds in `references/exposure-framework.md` were run, so the portfolio read is `risk-concentrated` or `balanced`, or is recorded as open when a breach cannot yet be tied to a name and a driver. A `risk-concentrated` read names at least one name bounded at `stance ≤ trim-review` or `stance ≤ exit-review`, and the driver.
- The bounds this skill adds are tied to triggers and evidence gaps, not personal asset-allocation advice.

If any gate fails, downgrade to a watchlist-style risk review, state what data is missing, and apply the downgrade rule in `../references/skill-contract.md`.

## Data Freshness Protocol

Apply the timestamp, freshness, and user-input rules in `../references/data-discipline.md` and `../references/skill-contract.md`. Domain additions:

Portfolio-specific additions:

- Record the `portfolio_date` of the holdings and weights separately from the market `as_of` of the prices. A portfolio snapshot and its prices can be dated differently.
- Run the user-input consistency checks before any exposure math: weights summing correctly, plausible prices, and no conflicting statements.
- State the currency of every weight and value, and record `fx_rate` and `fx_date` whenever positions span currencies. When no dated rate can be sourced, record `Unavailable` and do not convert silently.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Weights are missing | Use equal weight, state the assumption, and call it a watchlist review rather than an allocation review |
| Weights do not sum to the stated total | Report the discrepancy before any exposure math, and do not normalize silently |
| Dated current prices are missing or `Stale` | Do not run `candidate-review`; degrade to `watchlist-priority`. No price-sensitive `trim-review` or `exit-review` bound; describe direction only |
| Cost basis is unavailable | No gain/loss or tax-related framing |
| Sector, factor, or currency tags are unavailable | Mark the exposure as unmeasured, not as diversified |
| Direction is not stated | The direction check is not run; record it as not run rather than assuming every position is long |
| Dated return history is unavailable | Give the qualitative cluster table only, omit the `## Quant Risk Snapshot` block, and record `evidence = gap` for the portfolio layer in the research state card |
| Risk constraints were never stated | Do not infer them; frame everything as research triggers |

## Workflow

1. Identify holdings/watchlist names, tickers, market, user intent, time horizon, weights, and current date.
2. Normalize inputs: ticker, region, sector, currency, direction, weight, `portfolio_date`, `fx_rate` and `fx_date` when positions span currencies, thesis tag, catalyst tag, and source/date.
3. If weights are missing, use equal-weight watchlist analysis and state that it is not a portfolio allocation review.
4. Build the concentration and exposure dashboard on the fourteen dimensions in `references/exposure-framework.md`: the core eight always, the conditional six when their trigger applies.
5. If dated return history is available, build the quant risk snapshot covering single-name, top 3/top 5, sector/theme, factor, macro, catalyst overlap, liquidity, stress correlation, and drawdown contribution. If it is not, give the qualitative cluster table only, omit the quantitative block, and record `evidence = gap` for the portfolio layer in the research state card.
6. Identify correlated risk clusters and the top 3-5 portfolio-level risk drivers. A name that would join a cluster the portfolio already holds at high concentration takes `stance ≠ add-candidate`, with the overlap stated (CC-06).
7. Run the concentration thresholds in `references/exposure-framework.md` for top-three combined weight, largest single name, and largest cluster share, and state the portfolio read as `risk-concentrated` or `balanced`, or as open when a breach cannot yet be tied to a name and a driver. A `risk-concentrated` read names at least one name bounded at `stance ≤ trim-review` or `stance ≤ exit-review`, and the driver.
8. Rank names by priority on the six scorecard dimensions: thesis quality, valuation setup, catalyst / timing, risk control, portfolio role, and data quality, and place each name in the `high`, `medium`, or `low` tier. The tier is a research-priority order, not a label.
9. Read each name's upstream label from the state card. Where there is none, the label is `Unavailable`; this skill adds bounds and never assigns a label of its own.
10. Define rebalance watch signals, trigger conditions, and what would change the view.
11. Keep the research state card current from the start of the run and write it before presenting the output, per `../references/state-card.schema.json`.
12. Run the `Red-Team Pass` in `../references/review-and-calibration.md` when the `Red-Team Trigger` in `../references/scoring-standard.md` applies, and record the opposing case and the answer in the card.

## Output Template

```markdown
# Portfolio / Watchlist Risk Monitor

Profile: `full` by default; `condensed` in the research desk's `quick` mode or on request; layer read, core figure check, and source pool tables are in `../references/skill-contract.md`.

## Conclusion
[Label line first, then 3–6 sentences: the top risk, the portfolio read (`risk-concentrated` or `balanced`), the bounds it adds, the key limitation, and the review date.]

## Portfolio Snapshot
| Name | Ticker | Market | Sector | Currency | Direction | Weight / Assumption | Portfolio Date | FX Rate | FX Date | Thesis Tag | Data Date |
|---|---|---|---|---|---|---:|---|---:|---|---|---|

## Concentration And Exposure Dashboard
[The fourteen dimensions in `references/exposure-framework.md`: the core eight always, the conditional six when their trigger applies. A dimension whose input is missing is unmeasured, not diversified.]

## Concentration Read
| Measure | Measured | Threshold (`estimated`) | Status |
|---|---:|---:|---|
| Top-three combined weight | | | |
| Largest single name | | | |
| Largest cluster share | | | |
[Portfolio read, the driver, and the name that carries `stance ≤ trim-review` or `stance ≤ exit-review`; or the missing evidence that leaves the read open.]

## Quant Risk Snapshot
[Only when dated return history is available. Otherwise omit this block and record `evidence = gap` for the portfolio layer in the research state card.]
| Risk Lens | Finding | Evidence / Proxy | Conviction | Portfolio Read-Through |
|---|---|---|---|---|

## Correlated Risk Clusters
| Cluster | Names | Shared Risk Driver | Evidence | Portfolio Read-Through |
|---|---|---|---|---|

## Score Summary
[The six priority-scorecard dimensions in `references/priority-framework.md`: thesis quality, valuation setup, catalyst / timing, risk control, portfolio role, data quality.]
| Dimension | Score | Evidence | Conviction | Comment |
|---|---:|---|---|---|

## Red Flags
[Concentration, hidden factor overlap, liquidity, stale data, correlated thesis, or stress-period correlation risks that cannot be offset by total score.]

## Priority Ranking
| Name | Role | Priority Tier | Key Upside Driver | Main Risk | Next Trigger | Evidence Gap |
|---|---|---|---|---|---|---|
[The tier is `high`, `medium`, or `low`: a research-priority order, not a research label.]

## Candidate Review
[For each name: the upstream label if there is one, the bounds this portfolio adds, and the trigger-based reasoning. This skill assigns no label of its own.]

## Drawdown Scenarios
| Scenario | Affected Names | Transmission Channel | Leading Indicator | Severity | Conviction |
|---|---|---|---|---|---|

## Rebalance Watch Signals
[Signals that would justify review, not personal allocation instructions.]

## Decision Impact
[How priority score, quant risk, correlated clusters, and market regime bound the upstream labels or set the risk-response language.]

## What Would Change The View
[2-4 triggers in the falsifiable format of `../references/scoring-standard.md`: the metric or dated event, the threshold, the window, the direction, and the layer or constraint it tests. Each tightens or clears a bound, and at least one tests the binding constraint.]

## Confidence And Limits
[What bounds conviction: missing weights, stale prices, unknown constraints, proxy data, unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---:|---|---|---|---|---|---|

## Evidence Sources
| ID | Source | Date | Tier | Locator | Used in |
|---|---|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
