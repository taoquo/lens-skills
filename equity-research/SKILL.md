---
name: equity-research
description: Use when analyzing listed companies or stocks across US, Hong Kong, or A-share markets, including earnings reports, long-term holding quality, fundamentals, valuation, whether a valuation is high or low, four-test valuation reads, historical valuation bands, moat, cash flow, management, valuation-derived trigger levels, position review triggers, market-specific disclosure rules, or user questions phrased as whether a stock is worth buying, holding, adding, trimming, or exiting.
license: MIT
metadata:
  version: 0.14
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
| "Is it cheap versus its own history?" / PE or PB band | `valuation-band` | Ticker, dated price, TTM earnings, and at least 3 years of trading history | Band position, percentile, slope, failure checks, and a valuation-band figure or table fallback; test T1 of `valuation-read`, not a label |
| "Can I buy/sell/add/trim now?" | `decision-framework` | Ticker, dated current price, share count, net debt, and the latest cash flow statement | Research label, implied expectations, margin of safety, triggers |
| Broad or ambiguous stock analysis | Hybrid | Ticker or company name | Start with conclusion, then combine the needed modes |

If the minimum input cannot be obtained, drop to a lighter mode, name the missing input, and label the output as a partial read rather than filling the gap with an assumption.

If the company is a bank, insurer, broker, REIT, utility, highly cyclical commodity business, platform internet company, exporter, or pre-profit biotech, adjust the scoring and valuation criteria before rating and explain the adjustment.

Mode step-by-step checks: `references/modes.md`.

## Reference Loading

Read only the references needed:

- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For leverage, maturity walls, covenants, cash runway, bond-implied stress, or credit-equity divergence, read `../references/credit-and-cross-asset.md`.
- For any probability, turnaround, margin-recovery, or guidance-reliability claim, read `../references/base-rates.md`.
- For confirmed red flags that support a negative thesis, or for a relative-value read against a peer, read `../references/short-and-relative-value.md`.
- For any multiple, fair value range, cheap-or-expensive judgement, or margin-of-safety claim, read `../references/implied-expectations.md` and solve for what the price requires before valuing the company.
- For any conclusion resting on reported profit, margin, growth, or cash conversion, read `../references/earnings-quality-screens.md` and compute the screens rather than describing the concern.
- For long-term holding quality, management assessment, M&A or issuance history, or any conclusion that credits future reinvestment, read `../references/capital-allocation-record.md` and build the sources-and-uses ledger before judging the record.
- For the step-by-step of each mode (`quick-value-score`, `earnings-deepdive`, `valuation-read`, `valuation-band`, `decision-framework`), read `references/modes.md`.
- For regional details, read `references/regional-market-guide.md`.
- For source priority, freshness TTL, and query patterns, read `references/data-sources.md`.
- For valuation methods, including a high-or-low question, a four-test read, a historical PE or PB band, or a percentile read, read `references/valuation-framework.md`; for a band, follow the Historical Valuation Band section, and for a high-or-low question, follow the Four-Test Valuation Read.
- Before applying a multiple or running any test that carries a valuation conclusion, read `references/earnings-normalization.md` and build the reported-to-normalized bridge and the denominator grade.
- For any DCF, reverse DCF, fair value range, implied-expectation solve, or rate-adjusted read, read `../references/cost-of-capital.md` and build the low/base/high discount rate from its components.
- For sector-specific scoring, read `references/sector-adjustments.md`.
- For accounting, governance, dilution, and disclosure risks, read `references/red-flags.md`.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md` and `../references/skill-contract.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Company filings, official announcements, earnings call transcripts, exchange disclosures | Core financials, guidance, governance, transactions |
| Tier 2 | Exchange data, regulator data, official macro data, company IR decks | Market structure, ownership, rates, liquidity |
| Tier 3 | Financial platforms, broker notes, media, consensus datasets | Context only; never sole basis for a decisive claim |

## Conclusion Gates

Map the company read to a shared label using the `Label Layering` table in `../references/scoring-standard.md`, and apply the shared gate rules in `../references/skill-contract.md`. Do not present personalized buy/sell advice or exact allocation instructions.

Domain-specific gates. Do not give a strong action-style research label or precise valuation-derived trigger level unless these are satisfied:

- Latest price and market cap are dated and cross-checked from two sources.
- Latest relevant filing/report is identified by period and publication date.
- At least one primary source supports the core financial claim.
- Valuation uses at least two relevant methods or explains why only one method is defensible.
- A historical valuation band is a cross-check, not a standalone valuation method. It does not satisfy the two-method gate and cannot support a strong action label by itself.
- A valuation read with two or fewer full tests cannot be the reason for an action label. When the rate-adjusted test is partial or missing, any low-multiple statement is qualified as history-relative only.
- The word cheap is allowed only after the earnings-quality gate passes. On unverified or peak-cycle earnings, the permitted description is a low multiple on unverified or peak-cycle earnings, and the aggregate read is capped at `reasonable`.
- The implied assumption behind the current price is stated with its discount-rate range, converted to an absolute quantity, and compared with the company own record.
- The cash-conversion screens have been computed for any conclusion that rests on reported earnings, with the breach count stated.
- For a long-term holding or reinvestment-driven conclusion, the capital-allocation ledger reconciles, ROIIC is reported on both bases over two windows, and the aggregate allocation read is stated.

If any gate fails, apply the downgrade rule in `../references/skill-contract.md` and name the evidence that would strengthen the view.

## Data Freshness Protocol

Apply the timestamp, freshness, and core-figure rules in `../references/data-discipline.md` and `../references/skill-contract.md`. Equity-specific additions:

- For trigger-price, add-candidate, trim-review, exit-review, or valuation-sensitive conclusions, verify the current price and at least one core valuation input from two sources.
- Price data older than the latest completed trading session is `Stale` for any price-sensitive conclusion, even if it sits inside a generic TTL.
- Run every figure that carries the valuation or rating through the core figure check in `../references/data-discipline.md` before stating a strong label.
- A vendor PE/PB history is Tier 3. Reconcile the TTM denominator to filings and the price to a second source before using the band for a valuation-sensitive conclusion; otherwise cap confidence at Medium.
- Build the TTM denominator from filed reports, not from a vendor series, and run the reported-to-normalized bridge in `references/earnings-normalization.md` when a one-off, SBC, or a cycle extreme is material.
- A forward multiple, an implied growth rate, or a beat/miss comparison states its `consensus_date`, contributor count, and 90-day revision per the `Consensus Estimates` rule in `../references/data-discipline.md`. A snapshot with no date is `Unverified`.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Current price is not latest trading day | Avoid precise trigger-price language |
| Latest filing/report cannot be verified | Do not call the analysis a latest-earnings review |
| Only secondary financial data is available | Cap confidence at Medium |
| Only one valuation input is available | Give directional valuation only |
| The 10-year real yield is unavailable, nominal, or in another currency | No rate-adjusted test; state the valuation read as history-relative only and cap confidence at Medium |
| No peer set shares the company accounting basis or calendar | No cross-sectional claim; state that a company-specific and a sector-wide move cannot be separated |
| The TTM denominator is at a cycle peak or is unverified | Do not use the word cheap; describe a low multiple as a warning and name the normalisation needed |
| The implied assumption cannot be solved, or WACC is a pure guess | Use the `not solvable` read, give directional language, and do not state a fair value range |
| The consensus snapshot has no date, or fewer than three contributors | Treat as a single broker estimate or `Unverified`; no forward-multiple conclusion |
| The consensus dispersion is wider than half the mean | No meaningful consensus; report the range and cap confidence at Medium |
| Cash flow statement for the period is unavailable | Do not state an earnings quality read; treat reported profit as unverified and cap confidence at Medium |
| Fewer than three years of cash flow and invested capital data | Do not state an ROIIC or allocation read; mark the capital-allocation dimension unavailable |
| Remuneration or insider-holding disclosure is unavailable or aggregated only | Mark the incentive-alignment screens unavailable rather than inferring alignment from the total pay figure |
| Material announcement search is incomplete | Add a pending-disclosure caveat |
| Fiscal calendar or accounting standard is unclear | Do not compare the multiple against peers in another market |
| A user-provided figure conflicts with the filing | Use the filing, state the conflict, mark the user figure unverified |

## Workflow

1. Identify company, ticker, region, reporting period, user intent, and current date. Infer the region from ticker, exchange, company name, or wording; if unclear, ask once and use `references/regional-market-guide.md` for its evidence defaults.
2. Collect the latest price, market cap, recent filing/report, and 3-5 years of key financials when available, with freshness timestamps.
3. Identify 1-3 Key Forces that determine future value over the next 3-5 years.
4. Run only the needed mode(s), loading the relevant reference files for valuation, sector adjustments, and red flags.
5. Cross-check valuation against current price before offering any decision framework. If the user asks whether the valuation is high or low, run the four-test read in `references/valuation-framework.md` and report each test status. If the user asks for a historical valuation band, use the rolling point-in-time method; a full-sample band is descriptive only.
6. Keep company quality, valuation, catalyst/timing, market regime, and portfolio role separate before assigning the final research label.
7. Output score summary, red flags, decision impact, review triggers, kill conditions, monitoring variables, and confidence limits.

## Output Template

```markdown
# [Company] ([Ticker]) Equity Research

## Conclusion
[Research stance first: attractive/reasonable/rich/watch/avoid style language, confidence, and why.]

## Key Forces
[1-3 decisive forces, each tied to evidence.]

## Fundamentals And Earnings
[Focused findings from the selected mode.]

## Earnings Quality
[Computed screens with inputs and period, breach count and direction, aggregate read, and the specific disclosure that would resolve each breach. State which screens were skipped or substituted for the business model.]

## Capital Allocation And Management Record
[Sources-and-uses ledger over the stated window with the two sides reconciled, the three ledger ratios, ROIIC on both bases over three and five years, buyback timing and net dilution, guidance hit rate and milestone slippage, incentive alignment facts, and the aggregate read: disciplined, adequate, value-leaking, or destructive. State the reinvestment credit this read permits in the valuation below.]

## Implied Expectations
[Growth value share of EV, the solved implied variable with its WACC range and terminal assumption, the absolute quantity it requires, the company own historical rate, and the resulting read: undemanding, reasonable, demanding, priced for perfection, or not solvable.]

## Valuation And Decision Framework
[Fair value range as a cross-check on the implied read, current price/date, trigger levels if conclusion gates pass, review triggers, kill conditions. For a high-or-low question, include the four-test table (own history, rate-adjusted spread, implied requirement, cross-section) with each test status, the earnings base with its denominator grade, the low/base/high WACC and ERP source, and the aggregate read. If a historical band is used, state the multiple and denominator convention, window and observations, band method and coverage, current position/percentile/slope, the EPS/PE decomposition of the price move, failure checks, and that it is a cross-check rather than a standalone label. If the user wants a visual, include the Valuation Band figure; otherwise include the same fields as a table.]

## Score Summary
| Dimension | Score | Evidence | Confidence | Comment |
|---|---:|---|---|---|

## Regional And Market-Specific Checks
[US/HK/A-share disclosure, ownership, capital flow, policy, or accounting issues.]

## Red Flags
[Material accounting, governance, dilution, policy, financing, or disclosure risks.]

## Decision Impact
[How quality, valuation, catalyst/timing, market regime, and portfolio role affect the research label.]

## What Would Change The View
[Concrete business, valuation, event, regime, or disclosure triggers that would upgrade or downgrade the view.]

## Confidence And Limits
[Confidence level, missing data, stale data, and unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness |
|---|---:|---|---|---|---|---|

## Evidence Sources
| Source | Date | Type | Supports |
|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
