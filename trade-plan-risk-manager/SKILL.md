---
name: trade-plan-risk-manager
description: Use when converting market regime, sector, equity, catalyst, or portfolio research into a non-personalized public-market trade plan framework, including setup quality, entry triggers, invalidation conditions, risk unit, stop/review triggers, time stop, event-risk window, liquidity checks, execution checklist, and post-trade review.
license: MIT
metadata:
  version: 0.19
---

# Trade Plan Risk Manager

## Core Rule

Shared operating rules are in `../references/skill-contract.md`: public-market research only, no personalized investment advice, dated and sourced evidence, confidence and limits, and the exact disclaimer. Apply them to every output.

This skill does not tell the user to buy, sell, short, use leverage, use options, allocate a percentage of total assets, or place exact orders. It defines conditional triggers, risk limits, review points, and invalidation evidence.

## Skill Boundary

Use this skill for trade setup conversion, pre-trade checklist, risk unit framing, execution-risk review, and post-trade review. This skill consumes the other lens skills; route research questions through `../references/skill-routing.md`.

This skill should synthesize prior skill outputs when available. It should not redo full company, industry, market, event, or portfolio research unless the missing input directly blocks the trade plan.

## Mode Selection

Choose the lightest mode that answers the user:

| User intent | Mode | Minimum input | Output depth | Skips |
|---|---|---|---|---|
| "Turn this thesis into a plan" / "How would you structure the trade?" | `trade-plan` | Instrument, thesis direction, horizon, and a dated reference price | Setup, triggers, risk unit, review plan, invalidation | No upstream layer is re-run; a layer the state card does not carry is `gap` |
| "Is this setup tradable?" / "Do I have an edge?" | `setup-quality-check` | Instrument, the stated edge, and at least one sourced research input | Edge test, red flags, and the setup read | The plan itself: entry, invalidation, time stop, and review plan |
| "What must be true before entry?" | `pre-trade-checklist` | Instrument and thesis direction | Required evidence, timing, liquidity, event and regime checks | Trigger levels and the post-trade review |
| "Where is the stop or exit logic?" | `risk-trigger-map` | Instrument, thesis direction, and the invalidation condition | Stop-error, time stop, thesis stop, event stop, review triggers | Setup scoring and the pre-trade checklist |
| "Review my trade after the fact" | `post-trade-review` | The original plan, the execution record, and the outcome | Plan adherence, the seven error categories, process score, rule update | New research; it reads the original plan and the outcome only |
| Broad or ambiguous trading request | Hybrid | Instrument and thesis direction | Start with setup quality, then build the minimal plan | Every block the chosen modes do not build; record each as `skipped` |

If no dated price is available, build the plan from conditional evidence triggers and state that no price level is specified.

## Reference Loading

Read only the references needed:

- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For the research log, review cadence, and calibration, read `../references/calibration.md`.
- For an output, log entry, or example written before v0.15, read `../references/label-migration.md`.
- For a consensus estimate or forward multiple, read `../references/consensus-record.md`.
- For setup quality, edge tests, and the setup read, read `references/setup-quality.md`.
- For entry, stop, review, and invalidation triggers, read `references/trigger-framework.md`.
- For risk unit, liquidity, event, volatility, and execution checks, read `references/risk-and-execution.md`.
- For quote freshness, market time, and the feed traps behind an entry or invalidation level, read `../references/market-data-feeds.md`.
- For post-trade review and rule updates, read `references/post-trade-review.md`.
- For short-side feasibility, squeeze conditions, pairs, and how the same view differs by expression, read `../references/short-and-relative-value.md`.
- For maturity, covenant, or cash-runway limits inside the plan horizon, read `../references/credit-and-cross-asset.md`.
- For the reference class behind any probability in the plan, read `../references/base-rates.md`.
- For whether the upside case requires an assumption the price already contains, read `../references/implied-expectations.md`.
- For whether the thesis rests on reported earnings that have not been reconciled to cash, read `../references/earnings-quality-screens.md`.
- For whether the upside case depends on management delivering a stated plan, in which case the guidance hit rate sets the haircut, read `../references/capital-allocation-record.md`.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md` and `../references/skill-contract.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Official filings, company announcements, exchange disclosures, regulator notices, official event calendars | Event timing, company facts, terms, legal status |
| Tier 2 | Exchange data, official macro/rates/FX data, company IR, options/volatility data when sourced, prior lens outputs with their dates | Price, liquidity, volatility, regime, event-risk context |
| Tier 3 | Financial platforms, media, broker notes, consensus datasets, technical summaries | Context and proxy data only |

A user-provided thesis or plan is not evidence. It is the object being tested. Classify it using the User-Provided Input rules in `../references/data-discipline.md`:

- Plan parameters such as instrument, direction, horizon, and stated constraints are accepted as given and labelled `user-provided`.
- Fact claims inside the thesis are claims to verify. Source them at Tier 1 or Tier 2 before the plan leans on them.
- Preferences shape scope only and never become an inferred number.

A plan built entirely on unverified user claims cannot be read as `tradable setup`. Use `conditional setup`, set evidence to `gap`, and name the claim that needs sourcing.

Do not infer personal constraints.

## Conclusion Gates

The `Domain Reads And Their Effects` and `Chain Constraints` tables in `../references/scoring-standard.md` govern which upstream stance allows a `tradable setup`; apply the shared gate rules in `../references/skill-contract.md`. Do not present personalized buy/sell advice or exact position sizes.

Domain-specific gates. The setup read is decided by these gates and by the overrides in `references/setup-quality.md`, never by a score total. Do not read `tradable setup` unless all of these are satisfied:

- The upstream research label is present and its stance is `add-candidate`. Any other upstream stance, or an upstream label that is `Unavailable`, caps the read at `conditional setup`.
- The instrument, direction of thesis, time horizon, and current or reference price/date are explicit.
- The research basis is tied to at least one market, sector, company, catalyst, or portfolio input.
- Entry trigger, invalidation condition, and review window are defined.
- The time stop is bound to a dated review point: a filing date, an event date, or a review date.
- Event, liquidity, volatility, and market-regime risks are checked or explicitly marked unavailable. Unmeasured liquidity caps the read at `conditional setup`.
- Risk is expressed in risk units only: no position size, share count, percentage allocation, or leverage ratio.

If any gate fails, downgrade to `conditional setup` or `risk too high`, state the missing evidence, and apply the downgrade rule in `../references/skill-contract.md`.

## Data Freshness Protocol

Apply the timestamp, freshness, and user-input rules in `../references/data-discipline.md` and `../references/skill-contract.md`. Domain additions:

Plan-specific additions:

- Price, key levels, volatility, and event dates must be dated before any precise trigger language.
- Every upstream research input needs provenance: a prior lens output with its date, a user-provided view, or an assumption made in this run. An assumed input is CC-21 and cannot support a `tradable setup`.
- Re-check the freshness of the research basis, not only the price. A plan resting on a three-month-old regime read is stale even with a live quote.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Current price is stale or undated | No precise trigger levels; use conditional evidence triggers |
| Volatility or implied-move data is unavailable | No volatility-scaled stop distance or R arithmetic; mark the input `Unavailable` |
| Liquidity data such as ADV, spread, or free float is unavailable | State that liquidity is unmeasured and cap the read at `conditional setup` |
| Event calendar for the horizon is unchecked or not verifiable | No time stop can be set: state that no time stop can be set until the calendar is verified, and cap the read at `conditional setup` |
| Market regime input is missing | Regime is `Unavailable`, not neutral (CC-07); cap at `conditional setup` |
| Market regime read is past the shelf life in `references/risk-and-execution.md` | The read is `Stale` for a current-condition question: no precise level language, bound conviction at `medium`, and cap at `conditional setup` |
| The research basis is a user claim with no source | Cap at `conditional setup`; set evidence to `gap` and name the claim to verify |
| Execution record is incomplete in a post-trade review | Separate what is known from what is inferred; do not assign an error type by guess |

## Workflow

1. Identify instrument, ticker, market, thesis direction, time horizon, current date, and whether the user provided portfolio constraints.
2. Summarize the research basis without redoing full research: regime, sector, company, catalyst, portfolio role, and evidence gaps.
3. Classify setup quality using edge, asymmetry, timing, liquidity, regime alignment, event risk, and invalidation clarity. Read each dimension in `references/setup-quality.md`; there is no total, and the gates and overrides decide the read.
4. Define the plan only as conditional triggers: entry trigger, confirmation evidence, invalidation evidence, review triggers, time stop bound to a dated review point, and post-event review window.
5. Frame risk using risk units, scenario loss, volatility, liquidity, and event gap risk. Never set a position size, share count, percentage of assets, or leverage ratio; express risk in risk units only.
6. Build the pre-trade checklist: evidence, price/volume/liquidity, catalyst calendar, earnings blackout, regime, sector, portfolio overlap, and data freshness.
7. Define what would upgrade, downgrade, pause, or retire the setup.
8. For post-trade review, compare plan vs execution and separate thesis, timing, risk framing, execution, data-quality, regime, and catalyst error.
9. Keep the research state card current from the start of the run and write it before presenting the output, per `../references/state-card.schema.json`.
10. Run the `Red-Team Pass` in `../references/review-and-calibration.md` when the `Red-Team Trigger` in `../references/scoring-standard.md` applies, and record the opposing case and the answer in the card.

## Output Template

```markdown
# [Instrument / Thesis] Trade Plan Risk Manager

Profile: `full` by default; `condensed` in the research desk's `quick` mode or on request; layer read, core figure check, and source pool tables are in `../references/skill-contract.md`.

## Conclusion
[Label line first, then 3–6 sentences: the setup read, the upstream label it rests on, the bounds, the main reason, and the review date.]

## Research Basis
[Market regime, sector, company, catalyst, and portfolio inputs used. State missing inputs.]

## Setup Quality
| Dimension | Read | Score | Evidence | Conviction | Comment |
|---|---|---:|---|---|---|

[Read table, no total. The setup read comes from the gates and overrides, not from the sum.]

## Trade Plan Framework
| Component | Conditional Plan |
|---|---|
| Thesis |  |
| Time Horizon |  |
| Entry Trigger |  |
| Confirmation Evidence |  |
| Review Trigger |  |
| Invalidation / Stop-Error |  |
| Time Stop (dated review point) |  |
| Event-Risk Window |  |
| Post-Event Review |  |

## Risk Unit And Execution Checks
[Risk unit framing, volatility, liquidity, and event gap risk. Borrow, option liquidity, implied move, and slippage are conditional rows: include each only when it is sourced, otherwise omit it or mark it `Unavailable`. No position size, share count, percentage allocation, or leverage ratio.]

## Pre-Trade Checklist
| Check | Status | Required Evidence / Action |
|---|---|---|

## Red Flags
[Risks that can pause or invalidate the setup.]

## Decision Impact
[How setup quality, regime, catalyst timing, valuation, and portfolio overlap affect the setup read and its bounds.]

## What Would Change The View
[2-4 triggers in the falsifiable format of `../references/scoring-standard.md`: the metric or dated event, the threshold, the window or date, the direction (`upgrade`, `downgrade`, or `exit-review`), and the layer or constraint it tests. At least one tests the binding constraint.]

## Post-Trade Review
[Include only in `post-trade-review` mode. Attribution uses the seven error categories in `references/post-trade-review.md`.]
| Item | Planned | Actual | Difference | Attribution |
|---|---|---|---|---|

## Process Score
| Dimension | Score | Evidence | Rule Update |
|---|---:|---|---|

## Rule Updates
[1-3 concrete rules to improve the next plan.]

## Confidence And Limits
[What bounds conviction: missing data, stale data, personal constraints not inferred, unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---:|---|---|---|---|---|---|

## Evidence Sources
| ID | Source | Date | Tier | Locator | Used in |
|---|---|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
