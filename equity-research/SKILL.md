---
name: equity-research
description: Use when analyzing listed companies or stocks across US, Hong Kong, or A-share markets, including earnings reports, long-term holding quality, fundamentals, valuation, whether a valuation is high or low, four-test valuation reads, historical valuation bands, moat, cash flow, management, valuation-derived trigger levels, position review triggers, market-specific disclosure rules, or user questions phrased as whether a stock is worth buying, holding, adding, trimming, or exiting.
license: MIT
metadata:
  version: 0.15
---

# Equity Research

## Core Rule

Shared operating rules are in `../references/skill-contract.md`: public-market research only, no personalized investment advice, dated and sourced evidence, confidence and limits, and the exact disclaimer. Apply them to every output.

When the user asks in buy/sell/add/trim/exit terms, translate the answer into research labels, valuation ranges, staged review triggers, and thesis invalidation conditions. Do not prescribe a personal transaction, allocation, or exact position size.

## Skill Boundary

Use this skill for company quality, fundamentals, earnings, valuation, moat, regional disclosure checks, and single-stock research labels. For anything outside that scope, route through `../references/skill-routing.md`.

## Mode Selection

Choose the lightest mode that answers the user:

| User intent | Mode | Minimum input | Output depth |
|---|---|---|---|
| Long-term quality, Buffett-style, "worth holding" | `quick-value-score` | Ticker or company name, plus the latest annual or interim report | Six-dimension score plus key risks |
| Latest earnings, quarterly/annual report, guidance | `earnings-deepdive` | Ticker, reporting period, and the filing or release for that period | Key forces plus focused module analysis |
| "Is the valuation high or low?" / "Is it expensive now?" | `valuation-read` | Ticker, dated price, normalized earnings, a real 10-year yield, an ERP, and a named peer set | Four-test read, each test Full, Partial, or Missing, with the denominator grade, WACC range, binding test, and caps |
| "Is it cheap versus its own history?" / PE or PB band | `valuation-band` | Ticker, dated price, TTM earnings, and at least 3 years of trading history | Band position, percentile, slope, failure checks, and a valuation-band figure or table fallback; test T1 of `valuation-read`; it only bounds the label |
| "Can I buy/sell/add/trim now?" | `decision-framework` | Ticker, dated current price, share count, net debt, and the latest cash flow statement | Research label, implied expectations, margin of safety, triggers |
| Broad or ambiguous stock analysis | Hybrid | Ticker or company name | Start with conclusion, then combine the needed modes |

If the minimum input cannot be obtained, name the missing input and label the output a partial read rather than filling the gap with an assumption. Drop to a lighter mode only when that mode's own minimum input is available.

For a bank, insurer, broker, REIT, utility, cyclical commodity, platform, exporter, or pre-profit biotech company, adjust the scoring and valuation criteria before rating and explain the adjustment.

## Reference Loading

Read only the references needed:

- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For the research log, review cadence, and calibration, read `../references/calibration.md`.
- For an output, log entry, or example written before v0.15, read `../references/label-migration.md`.
- For a consensus estimate or forward multiple, read `../references/consensus-record.md`.
- For leverage, maturity walls, covenants, cash runway, bond-implied stress, or credit-equity divergence, read `../references/credit-and-cross-asset.md`.
- For any probability, turnaround, margin-recovery, or guidance-reliability claim, read `../references/base-rates.md`.
- For confirmed red flags that support a negative thesis, or for a relative-value read against a peer, read `../references/short-and-relative-value.md`.
- For any multiple, fair value range, cheap-or-expensive judgement, or margin-of-safety claim, read `../references/implied-expectations.md` and solve for what the price requires.
- For any conclusion resting on reported profit, margin, growth, or cash conversion, read `../references/earnings-quality-screens.md` and compute the screens.
- For long-term holding quality, management assessment, M&A or issuance history, or any conclusion that credits future reinvestment, read `../references/capital-allocation-record.md` and build the sources-and-uses ledger before judging the record.
- For the step-by-step of each mode (`quick-value-score`, `earnings-deepdive`, `valuation-read`, `valuation-band`, `decision-framework`), read `references/modes.md`.
- For regional details, read `references/regional-market-guide.md`.
- For source priority, freshness TTL, and query patterns, read `references/data-sources.md`; for public endpoints, their traps, and the point-in-time rule behind a historical multiple, read `../references/market-data-feeds.md`.
- For valuation methods, a high-or-low question, a four-test read, a historical PE or PB band, or a percentile read, read `references/valuation-framework.md` and follow the matching section.
- Before applying a multiple or running a valuation test, read `references/earnings-normalization.md` and build the reported-to-normalized bridge and the denominator grade.
- For any DCF, reverse DCF, fair value range, implied-expectation solve, or rate-adjusted read, read `../references/cost-of-capital.md` and build the low/base/high discount rate from its components.
- For sector-specific scoring, read `references/sector-adjustments.md`.
- For accounting, governance, dilution, and disclosure risks, read `references/red-flags.md`.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Company filings, official announcements, earnings call transcripts, exchange disclosures | Core financials, guidance, governance, transactions |
| Tier 2 | Exchange data, regulator data, official macro data, company IR decks | Market structure, ownership, rates, liquidity |
| Tier 3 | Financial platforms, broker notes, media, consensus datasets | Context only; never sole basis for a decisive claim |

## Conclusion Gates

Turn the company read into bounds with `Domain Reads And Their Effects` in `../references/scoring-standard.md`, then apply the shared gate rules in `../references/skill-contract.md`. Do not present personalized buy/sell advice or exact allocation.

Domain-specific gates. Do not give an action stance or a precise valuation-derived trigger level unless these are satisfied:

- Latest price and market cap are dated and cross-checked from two sources.
- Latest relevant filing/report is identified by period and publication date.
- At least one primary source supports the core financial claim.
- Valuation uses at least two relevant methods or explains why only one method is defensible.
- A historical valuation band is a cross-check, not a standalone method: it does not satisfy the two-method gate and cannot support an action stance.
- A valuation read with two or fewer full tests cannot be the reason for an action stance. When the rate-adjusted test is partial or missing, any low-multiple statement is qualified as history-relative only.
- The earnings-quality gate is symmetric: cheap is withheld on unverified or peak-cycle earnings, expensive on unverified or trough-cycle earnings; the permitted descriptions are a low multiple on unverified or peak-cycle earnings and a high multiple on unverified or trough-cycle earnings. A peak-cycle or trough-cycle read is bounded at `reasonable` on that side; an unverified one is `not solvable`.
- The implied assumption behind the current price is stated with its discount-rate range, converted to an absolute quantity, and compared with the company own record.
- The cash-conversion screens have been computed for any conclusion that rests on reported earnings, with the breach count stated.
- For a long-term holding or reinvestment-driven conclusion, the capital-allocation ledger reconciles, ROIIC is reported on both bases over two windows, and the aggregate allocation read is stated.

If any gate fails, apply the downgrade rule in `../references/skill-contract.md` and name the evidence that would strengthen the view.

## Data Freshness Protocol

Apply the timestamp, freshness, and core-figure rules in `../references/data-discipline.md`. Equity-specific additions:

- For trigger-price, add-candidate, trim-review, exit-review, or valuation-sensitive conclusions, verify the current price and at least one core valuation input from two sources.
- Price data older than the latest completed trading session is `Stale` for any price-sensitive conclusion, even if it sits inside a generic TTL.
- Run every figure that carries the valuation or rating through the core figure check in `../references/data-discipline.md` before stating a strong label.
- Build the TTM denominator from filed reports, not a vendor series; a vendor PE/PB history is Tier 3, so reconcile the price to a second source or bound conviction at `medium`. Run the bridge in `references/earnings-normalization.md` when a one-off, SBC, or cycle extreme is material.
- A forward multiple, implied growth rate, or beat/miss comparison states its `consensus_date`, contributor count, and 90-day revision per `Consensus Estimates` in `../references/consensus-record.md`. A snapshot with no date is `Unverified`.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Current price is not latest trading day | Avoid precise trigger-price language |
| Latest filing/report cannot be verified | Do not call the analysis a latest-earnings review |
| Only secondary financial data is available | Bound conviction at `medium` |
| Only one valuation input is available | Give directional valuation only |
| The 10-year real yield is unavailable, nominal, or in another currency | No rate-adjusted test; state the valuation read as history-relative only and bound conviction at `medium` |
| No peer set shares the company accounting basis or calendar | No cross-sectional claim; a company-specific and a sector-wide move cannot be separated |
| The denominator is unverified, or at a cycle peak or trough with no mid-cycle estimate | Grade it `Unverified`; no TTM for T1-T3; valuation evidence `gap`; neither cheap nor expensive |
| The implied assumption cannot be solved, or WACC is a pure guess | Use the `not solvable` read, give directional language, and do not state a fair value range |
| The consensus snapshot has no date, or fewer than three contributors | Treat as a single broker estimate or `Unverified`; no forward-multiple conclusion |
| The consensus dispersion is wider than half the mean | No meaningful consensus; report the range and bound conviction at `medium` |
| Cash flow statement for the period is unavailable | Do not state an earnings quality read; treat reported profit as unverified and bound conviction at `medium` |
| Fewer than three years of cash flow and invested capital data | Do not state an ROIIC or allocation read; mark the capital-allocation dimension unavailable |
| Remuneration or insider-holding disclosure is unavailable or aggregated only | Mark the incentive-alignment screens unavailable rather than inferring alignment from the total pay figure |
| Material announcement search is incomplete | Add a pending-disclosure caveat |
| Fiscal calendar or accounting standard is unclear | Do not compare the multiple against peers in another market |
| A user-provided figure conflicts with the filing | Use the filing, state the conflict, mark the user figure unverified |

## Workflow

1. Identify company, ticker, region, reporting period, user intent, and current date. Infer the region from ticker, exchange, name, or wording; if unclear, ask once and use `references/regional-market-guide.md`.
2. Collect the latest price, market cap, recent filing/report, and 3-5 years of key financials when available, with freshness timestamps.
3. Identify 1-3 Key Forces that determine future value over the next 3-5 years.
4. Run only the needed mode(s), loading the relevant reference files for valuation, sector adjustments, and red flags.
5. Cross-check valuation against current price before offering any decision framework. If the user asks whether the valuation is high or low, run the four-test read in `references/valuation-framework.md` and report each status. If the user asks for a band, use the rolling point-in-time method.
6. Keep company quality, valuation, catalyst/timing, market regime, and portfolio role separate before assigning the final research label.
7. Output score summary, red flags, decision impact, review triggers with kill conditions, and the limits on conviction.
8. Keep the research state card current from the start of the run and write it before presenting the output, per `../references/state-card.schema.json`.
9. Run the `Red-Team Pass` in `../references/review-and-calibration.md` when the `Red-Team Trigger` in `../references/scoring-standard.md` applies, and record the opposing case and the answer in the card.

## Output Template

```markdown
# [Company] ([Ticker]) Equity Research

Profile: `full` by default; `condensed` in the research desk's `quick` mode or on request; layer read, core figure check, and source pool tables are in `../references/skill-contract.md`.

## Conclusion
[The label line first: stance, conviction, evidence, contingency, horizon, review, binding constraint. Then the company read and why.]

## Key Forces
[1-3 decisive forces, each tied to evidence.]

## Fundamentals And Earnings
[Focused findings from the selected mode.]

## Earnings Quality
[Computed screens with inputs and period, breach count and direction, aggregate read, and the specific disclosure that would resolve each breach. State which screens were skipped or substituted.]

## Capital Allocation And Management Record
[The sources-and-uses ledger, the three ledger ratios, ROIIC on both bases over three and five years, buyback timing and net dilution, guidance hit rate, incentive alignment, the aggregate read, and the reinvestment credit it permits.]

## Implied Expectations
[Growth value share of EV, the solved implied variable with its WACC range and terminal assumption, the absolute quantity it requires, the company own historical rate, and the resulting read.]

## Valuation And Decision Framework
[Fair value range as a cross-check, current price and date, trigger levels if the gates pass, review triggers, kill conditions. For a high-or-low question, the four-test table with each test status, the denominator grade, the WACC and ERP source, and the aggregate read. For a band, the fields in `references/valuation-framework.md`.]

## Score Summary
| Dimension | Score | Evidence | Conviction | Comment |
|---|---:|---|---|---|

## Regional And Market-Specific Checks
[US/HK/A-share disclosure, ownership, capital flow, policy, or accounting issues.]

## Core Figure Check
| Metric | Value | Unit | Period | Source | Cross-check | Treatment |
|---|---:|---|---|---|---|---|

## Red Flags
[Material accounting, governance, dilution, policy, financing, or disclosure risks.]

## Decision Impact
[How quality, valuation, catalyst/timing, market regime, and portfolio role bound the label.]

## What Would Change The View
[Concrete business, valuation, event, regime, or disclosure triggers that would upgrade or downgrade the view.]

## Confidence And Limits
[What bounds conviction: missing data, stale data, and unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---:|---|---|---|---|---|---|

## Evidence Sources
| ID | Source | Date | Tier | Locator | Used in |
|---|---|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
