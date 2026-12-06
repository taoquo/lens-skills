---
name: catalyst-event-monitor
description: Use when a user asks which upcoming public-market events matter, how to rank catalysts, what expectations are priced in, how an event could move a stock/sector, what data to watch before/after earnings, guidance, approvals, policy decisions, buybacks, unlocks, litigation, M&A, investor days, or whether a completed event strengthened, delayed, impaired, broke, or left neutral an investment thesis.
license: MIT
metadata:
  version: 0.16
---

# Catalyst Event Monitor

## Core Rule

Shared operating rules are in `../references/skill-contract.md`: public-market research only, no personalized investment advice, dated and sourced evidence, confidence and limits, and the exact disclaimer. Apply them to every output.

Separate event importance from whether the event is tradable. An event can be material to the thesis and still offer no usable setup.

## Skill Boundary

Use this skill for dated catalysts, event materiality, expectation gaps, market-implied pricing, scenario paths, and post-event thesis updates. For anything outside that scope, route through `../references/skill-routing.md`.

## Mode Selection

Choose the lightest mode that answers the user:

| User intent | Mode | Minimum input | Output depth | Skips |
|---|---|---|---|---|
| "What events matter in the next 1-12 weeks?" | `event-calendar` | Ticker or scope, plus a stated current date | Dated event list, catalyst score, source, expected impact | Scenario tree, trade setup, post-event review, other layers |
| "Which event is worth tracking?" | `catalyst-priority` | Two or more candidate events with sourced dates | Scorecard using certainty, impact, expectation gap, pricing, crowding | Scenario tree, trade setup, post-event review |
| "Will this event change the thesis?" | `catalyst-analysis` | The event, its source and date, and the thesis it is tested against | Event mechanism, market pricing, expectation gap, valuation-anchor impact | Trade setup, post-event review |
| "What are the scenarios before/after the event?" | `scenario-tree` | The event date plus one dated pricing or expectation input | Base/upside/downside paths, price reaction path, evidence to watch | Trade setup, post-event review |
| "What changed after the event?" | `post-event-review` | The actual outcome, its source, and the pre-event expectation | Actual vs expected, thesis status, next watch items | Pre-event scenario tree, trade setup |
| Broad or ambiguous event request | Hybrid | Ticker or scope | Start with event calendar, then analyze the highest-impact events | Nothing by default |

This skill owns the catalyst layer only: a regime, sector, company, or portfolio read comes from the research state card, and where there is none it is `Unavailable` (CC-07). Record a skipped block as `skipped` in the card.

If no event date can be sourced, do not build a scenario tree or trade setup. Timing certainty is `Unavailable`, so the tier cannot be `priority catalyst`. Report the calendar gap and what disclosure would fill it.

## Reference Loading

Read only the references needed:

- For event categories and materiality tests, read `references/event-taxonomy.md`.
- For source priority, freshness TTL, cross-check rules, and the input availability matrix, read `references/data-sources.md`.
- For quotes and event-window price series from vendor endpoints, and the payload traps that affect a pre-event or post-event price read, read `../references/market-data-feeds.md`.
- For catalyst priority scoring, market pricing, pre-event price action, and crowding, read `references/market-pricing.md`.
- For consensus view, variant view, implied move, risk/reward read, invalidating evidence, and post-event trading window, read `references/trade-setup.md` and `../references/consensus-record.md`.
- For expectation gaps, scenario trees, event reaction paths, and valuation-anchor impact, read `references/scenario-framework.md`.
- For post-event review and thesis status updates, read `references/post-event-review.md`.
- For industry-specific event checklists, read `references/sector-event-checklists.md`.
- For the shared operating, evidence, gate, freshness, and output contract, read `../references/skill-contract.md`.
- Required shared files: `../references/scoring-standard.md`, `../references/data-discipline.md`, `../references/skill-routing.md`, and `../references/review-and-calibration.md`.
- For the research log, review cadence, and calibration, read `../references/calibration.md`.
- For an output, log entry, or example written before v0.15, read `../references/label-migration.md`.
- For the reference class behind any scenario probability, approval rate, deal-completion rate, or post-event drift claim, read `../references/base-rates.md`.
- For crowded shorts, squeeze conditions, and how an event can support a negative thesis, read `../references/short-and-relative-value.md`.
- For refinancing, covenant, placement, or rating-action events, read `../references/credit-and-cross-asset.md`.
- For whether the pre-event price already implies the outcome the event would deliver, read `../references/implied-expectations.md`.
- For earnings events where the beat or miss may be accrual-driven rather than operational, read `../references/earnings-quality-screens.md`.
- For buyback, dividend, equity-raise, or M&A events, read `../references/capital-allocation-record.md` and price it against the company's own allocation record, not its headline size.

## Evidence Standard

Tier definitions and the decisive-claim rule are in `../references/data-discipline.md`. Domain sources:

| Tier | Sources | Use |
|---|---|---|
| Tier 1 | Company filings, official announcements, exchange disclosures, regulator notices, court filings, official event pages | Confirmed event date, terms, guidance, approvals, litigation, lockups |
| Tier 2 | Company IR calendars, earnings call transcripts, official industry/regulator data, exchange calendars | Event context, watch data, historical cadence |
| Tier 3 | Financial platforms, media, broker notes, event databases, consensus datasets | Context only; never sole basis for a decisive event conclusion |

## Conclusion Gates

Turn the catalyst and post-event reads into bounds with the `Domain Reads And Their Effects` table in `../references/scoring-standard.md`, and apply the shared gate rules in `../references/skill-contract.md`. Do not present personalized buy/sell advice, exact allocation instructions, or transaction-prescriptive event trades.

Domain-specific gates. Do not give a strong event conclusion unless these are satisfied:

- Event date or expected timing is stated, or the uncertainty is explicit.
- Event source is cited and classified as confirmed, expected, rumored, or conditional.
- Pre-event expectation is separated into consensus expectation, market-implied expectation, and variant perception where data allows.
- Market pricing is checked: pre-event price action, valuation move, implied move or volatility context when available, short interest/borrow cost where relevant, and estimate revisions.
- The mechanism is explicit: revenue, margin, cash flow, valuation multiple, discount rate, balance sheet, policy access, legal liability, or sentiment.
- The event type and the scorecard tier agree: only a `hard catalyst` can be a `priority catalyst`; a `soft catalyst` sets `contingency = event-dated`; a `narrative catalyst` sets `conviction ≤ low`; `noise` and `likely noise` are no basis for a stance; `watchlist only` cannot support an action stance.
- At least one post-event data point is defined in advance for judging the post-event read: `strengthened`, `neutral`, `delayed`, `impaired`, `broken`, `crowded unwind`, or `inconclusive`.

If any gate fails, downgrade the read to `watchlist only`, state what evidence is missing, and apply the downgrade rule in `../references/skill-contract.md`.

An important event is not automatically an attractive setup. If the expectation gap is unclear, the implied move is already demanding, crowding is extreme, or downside is hard to bound, the read is `watchlist only`, or `likely noise` when the event is not material.

## Data Freshness Protocol

Apply the timestamp, freshness, and core-figure rules in `../references/data-discipline.md`. Domain additions:

Catalyst-specific additions:

- Classify every event date as confirmed, expected, rumored, or conditional, and keep that status next to the date.
- For every material event, record time zone and release window when available: pre-market, regular session, post-market, exact clock time, regulatory deadline, exchange effective date, or data-release time.
- An event that has not happened yet is dated by `event_date`, which may be in the future; `as_of` never is.

Degrade conclusions as follows:

| Missing or stale item | Required handling |
|---|---|
| Event date is unconfirmed or media-only | Use `watchlist only`; no scenario tree with dated price paths |
| Timing certainty or financial impact scores 0 or is `Unavailable` | The tier cannot be `priority catalyst`; name the dimension |
| Market pricing is `Unavailable` | The tier caps at `watchlist only`; name the missing input |
| Release window or time zone is unknown | Mark it unknown, no pre-market or post-market reaction language |
| Consensus expectation is unavailable or stale | Expectation gap is `Unavailable`; state the gap as unknown, no variant-perception claim |
| Implied move, options, or volatility data is unavailable | Market pricing is `Unavailable`; describe pricing qualitatively, no implied-move arithmetic |
| Crowding, short interest, or borrow data is unavailable | Crowding is `Unavailable`; do not rule out a crowded unwind; state it as unmeasured |
| Post-event data point was not defined in advance | Do not declare the thesis `strengthened` or `broken`; reopen the review |
| Event calendar coverage is incomplete | Add a pending-disclosure caveat and state the window searched |

## Workflow

1. Identify the company, ticker, sector, market, time window, user intent, and current date.
2. Build a 1-12 week event calendar with source, date confidence, time zone/window, and event type.
3. Score each event on the five scorecard dimensions: timing certainty, financial impact, expectation gap, market pricing, and crowding. A dimension whose input cannot be sourced is `Unavailable`, never 0.
4. Classify each event as `hard catalyst`, `soft catalyst`, `narrative catalyst`, or `noise`.
5. Identify the expectation gap: consensus expectation, market-implied expectation, and variant perception.
6. Analyze market pricing and pre-event price behavior before judging risk/reward.
7. Build the trade setup when relevant: consensus view, variant view, market-implied expectation, implied move, upside, downside, risk/reward read, invalidating evidence, and review window.
8. Map the event mechanism to valuation anchor, financial metric, risk premium, or thesis variable.
9. Build a scenario tree for material events: upside, base, downside, watch data, thesis read-through, and price reaction path.
10. Define pre-event data to monitor and post-event review criteria before forming a conclusion.
11. After the event, compare actual data against pre-event expectations and state the post-event read: `strengthened`, `neutral`, `delayed`, `impaired`, `broken`, `crowded unwind`, or `inconclusive`.
12. Turn the total score into the catalyst read with the caps in `references/market-pricing.md`, then turn that read and the event type into bounds with the catalyst row of `Domain Reads And Their Effects` in `../references/scoring-standard.md`. A read produces bounds, never a label.
13. After a post-event review, apply the post-event row's bound to the label, and record the read, the bound, and the review date in the research state card.
14. Keep the research state card current from the start of the run and write it before presenting the output, per `../references/state-card.schema.json`.
15. Run the `Red-Team Pass` in `../references/review-and-calibration.md` when the `Red-Team Trigger` in `../references/scoring-standard.md` applies, and record the opposing case and the answer in the card.

## Output Template

```markdown
# [Company / Sector] Catalyst Event Monitor

Profile: `full` by default; `condensed` in the research desk's `quick` mode or on request; layer read, core figure check, and source pool tables are in `../references/skill-contract.md`.

## Conclusion
[Most important upcoming event, its catalyst read and type, the bounds it sets, conviction, and why.]

## Event Calendar
| Event | Date / Window | Time Zone | Status | Type | Source | Watch Data |
|---|---|---|---|---|---|---|

## Catalyst Scorecard
| Event | Timing Certainty | Financial Impact | Expectation Gap | Market Pricing | Crowding | Total | Read |
|---|---:|---:|---:|---:|---:|---:|---|

## Score Summary
| Dimension | Score | Evidence | Conviction | Comment |
|---|---:|---|---|---|
| Timing Certainty |  |  |  |  |
| Financial Impact |  |  |  |  |
| Expectation Gap |  |  |  |  |
| Market Pricing |  |  |  |  |
| Crowding |  |  |  |  |

## Red Flags
[Timing uncertainty, weak financial impact, unclear expectation gap, extreme crowding, demanding implied move, or missing data that cannot be offset by total score.]

## Event Materiality
[Which events can change revenue, margin, cash flow, valuation anchor, policy access, legal liability, or sentiment.]

## Expectation Gap
[Consensus expectation, market-implied expectation, variant perception, and what would surprise the market.]

## Market Pricing
[Pre-event relative performance, valuation move, implied move/volatility context if available, short interest/borrow cost where relevant, and estimate revisions.]

## Trade Setup
[Conditional: build only when the event date is sourced and a dated review window exists; otherwise omit it and record `skipped` in the research state card.]
| Item | Read |
|---|---|
| Consensus View |  |
| Variant View |  |
| Market-Implied Expectation |  |
| Implied Move / Volatility |  |
| Upside Scenario |  |
| Downside Scenario |  |
| Risk/Reward Read |  |
| Invalidating Evidence |  |
| Post-Event Review Window |  |

## Scenario Tree
[Conditional: build only for a material event with a sourced date. Omit the block when the event date is unconfirmed or media-only.]
| Scenario | What Happens | Evidence To Watch | Thesis Read-Through | Price Reaction Path | Post-Event Decision Framework |
|---|---|---|---|---|---|

## Base Rates
[Conditional: when the output states a probability, a scenario weight, a likelihood word, or a history comparison. Claim, reference class, window, observed rate, sample, regime note, source, adjusted estimate, per `../references/base-rates.md`. No table: `conviction ≤ medium`.]

## Event Reaction Framework
[The price reaction as one of the seven post-event reads: `strengthened`, `neutral`, `delayed`, `impaired`, `broken`, `crowded unwind`, or `inconclusive`, with the pattern that produced it.]

## Pre-Event Watch Data
[2-4 indicators to monitor before the event, each with a source and a date.]

## Post-Event Review Plan
[How the result will be classified as one of the seven post-event reads, and the data point that decides it.]

## Post-Event Review
[Conditional: write only in `post-event-review` mode or once the event has happened: what happened with date and source, what was expected, what surprised, which thesis variable changed, the price reaction read, the bound it sets, and what to watch next and by when, per `references/post-event-review.md`.]

## Decision Impact
[How the event score and trade setup bound the label, and the post-event read.]

## What Would Change The View
[2-4 falsifiable triggers with metric or dated event, threshold, window, direction, and the constraint tested; at least one tests the binding constraint, per `../references/scoring-standard.md`.]

## Confidence And Limits
[What bounds conviction: missing dates, stale data, rumor risk, unsupported claims avoided.]

## Data Freshness
| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---:|---|---|---|---|---|---|

## Evidence Sources
| ID | Source | Date | Tier | Locator | Used in |
|---|---|---|---|---|---|

## Disclaimer
This is public-market research for reference only and does not constitute investment advice.
```
