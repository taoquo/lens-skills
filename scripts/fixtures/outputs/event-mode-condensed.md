# Fictitious Industries (FICT) — event fixture output

Illustrative fixture, not a real observation: the issuer, every source, and every figure below are invented for scripts/validate_output.py. Nothing here is research.

## Conclusion

hold · conviction medium · evidence complete · event-dated · event Fictitious Industries Q4 FY26 results (fictional) on 2026-12-10
  | horizon 30d | review 2026-12-11 | binding constraint: CC-05

The evidence filed by 2026-11-19 supports no action on Fictitious Industries ahead of its 2026-12-10 results: the label is hold, with medium conviction, complete evidence, and a contingency tied to that event. The first reason is valuation: all four valuation tests ran in full, so the level read is reasonable. The second reason is the event itself: the implied move is not published by any fixture source, so the event premium cannot be measured. The review is due 2026-12-11; the view would downgrade if the implied move were above 8 percent by the 2026-12-10 close. The stance before the event is provisional.

## Layer Reads

| Layer | Read | Status | Provenance | Bounds |
|---|---|---|---|---|
| Market regime | neutral | complete | this-run | none |
| Sector / industry | not run | skipped | — | none |
| Company | B | complete | this-run | none |
| Valuation | reasonable | complete | this-run | none |
| Catalyst | soft catalyst | complete | this-run | contingency = event-dated |
| Portfolio | not run | skipped | — | none |
| Trade plan | not run | skipped | — | none |

## Valuation Four Tests

| Test | Verdict | Status |
|---|---|---|
| T1 own history | Inside the fixture band | Full |
| T2 rate-adjusted earnings yield | Spread clears the fixture requirement | Full |
| T3 implied requirement | Above the fixture WACC base | Full |
| T4 cross-section | Two fictional peers | Full |

All four tests are `Full` (the test ran on every input), so the aggregate read is `reasonable` (the level is neither demanding nor undemanding) and the valuation layer carries evidence complete.

WACC components: risk-free rate 4.2 percent at 2026-11-19; ERP family fixture implied equity risk premium at 2026-11-19; beta 1.05 from a fixture regression on 60 monthly observations; cost of debt 5.5 percent; tax rate 21 percent; weights 60 percent equity and 40 percent debt. The low, base, and high WACC are 7.5, 8.3, and 9.1 percent.

Denominator grade: Watch. The bridge summary: reported TTM diluted EPS of 4.10 against a normalized base of 4.55, the difference being the fictional one-off in Q2 FY26, which puts the normalized multiple at 18.5 times.

Earnings quality breach count: 2 breaches, both in the fictional accrual screens, below the four-breach threshold in CC-15.

## Core Figure Check

| Metric | Value | Unit | Period | Source | Cross-check | Treatment |
|---|---:|---|---|---|---|---|
| Q3 FY26 diluted EPS | 1.05 | USD/share | Quarter to 2026-10-25 | S2 | Last of the four quarters that sum to the trailing figure | Use with caveat |

## Source Pool

| ID | Tier | Publisher | Locator | Used in |
|---|---|---|---|---|
| S1 | Tier 2 | Fictional Exchange Data | fixture://exchange/FICT/daily/2026-11-19 | regime, valuation.T2 |
| S2 | Tier 1 | Fictitious Industries | fixture://fict/ir/2026Q3-results | company.quality, core figures |
| S3 | Tier 2 | Fictional Index Service | fixture://index/FICT/multiples | valuation.T1, T3, T4 |
| S4 | Tier 3 | Fictional Broker Research | fixture://broker/FICT/event-preview | catalyst |

## Red Flags

- The implied move on the event is not published by any fixture source, so the event premium cannot be measured. Status: watch. The evidence that would clear it is a dated implied-move print from the exchange file.
- The denominator grade is Watch, so the level language stays history-relative and the normalized multiple carries the read.

## Decision Impact

The label is `hold` (no action) with the contingency `event-dated` (tied to a dated event). The catalyst is a `soft catalyst` (an expectation event, not a filed commitment), which sets the contingency, and the implied move is unmeasurable, so the event cannot support a constructive stance: `CC-05` (the event's own bound). The review date is the day after the event.

## What Would Change The View

- An implied move above 8 percent by the 2026-12-10 close would downgrade. It tests catalyst and CC-05.
- Q4 FY26 diluted EPS below USD 0.95 within five days of the release would downgrade. It tests company.quality.
- A rate-adjusted earnings yield spread above 3 percentage points by 2026-12-24 would upgrade. It tests valuation.T2.

## Data Freshness

| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---|---|---|---|---|---|---|
| FICT closing price | USD 62.40 | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| Q3 FY26 diluted EPS | USD 1.05 | 2026-10-25 | 2026-11-17 | 2026-11-24 | S2 | Lagged | estimated |
| Real-yield series | 260 observations | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| Implied move on the event | not available | — | event 2026-12-10 | 2026-11-24 | S4 | Undated | illustrative |

## Evidence Sources

- S1 — Fictional Exchange Data, FICT daily price and real-yield file, fixture://exchange/FICT/daily/2026-11-19
- S2 — Fictitious Industries, Q3 FY26 results release, fixture://fict/ir/2026Q3-results
- S3 — Fictional Index Service, FICT trailing multiple history and peer file, fixture://index/FICT/multiples
- S4 — Fictional Broker Research, FICT event preview note, fixture://broker/FICT/event-preview

## Disclaimer

This is public-market research for reference only and does not constitute investment advice.
