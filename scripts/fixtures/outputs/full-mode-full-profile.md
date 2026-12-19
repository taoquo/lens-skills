# Fictitious Industries (FICT) — fixture output

Illustrative fixture, not a real observation: the issuer, every source, and every figure below are invented for scripts/validate_output.py. Nothing here is research.

## Conclusion

hold · conviction medium · evidence partial · standing
  | horizon 180d | review 2027-02-23 | binding constraint: CC-13

The evidence filed by 2026-11-19 supports no action on Fictitious Industries: the label is hold, with medium conviction and partial evidence. The first reason is valuation: two of the four valuation tests ran in full and two ran in part, so the level read is history-relative only. The second reason is the rate-adjusted test, which could not be completed because the fixture real-yield series is shorter than 250 observations. The review is due 2027-02-23; the view would downgrade if the rate-adjusted earnings yield spread against the real yield fell below 1.5 percentage points by 2027-01-31.

## Layer Reads

| Layer | Read | Status | Provenance | Bounds |
|---|---|---|---|---|
| Market regime | balanced | complete | this-run | none |
| Sector / industry | resilient | complete | this-run | none |
| Company | B | complete | this-run | none |
| Valuation | reasonable | partial | this-run | evidence ≤ partial |
| Catalyst | watchlist only | complete | this-run | none |
| Portfolio | balanced | complete | user-provided | none |
| Trade plan | not run | skipped | — | none |

## Score Summary

| Dimension | Score | Evidence | Conviction | Comment |
|---|---:|---|---|---|
| Business quality | 2 | S3, S4 | medium | Fixture score for a fictional issuer. |
| Balance sheet | 2 | S4 | medium | Fixture score. |
| Valuation | 1 | S5 | low | T2 is Partial, so the level read is history-relative only. |

## Valuation Four Tests

| Test | Verdict | Status |
|---|---|---|
| T1 own history | The trailing multiple sits inside the fixture band | Full |
| T2 rate-adjusted earnings yield | History-relative only | Partial |
| T3 implied requirement | Above the fixture WACC base | Full |
| T4 cross-section | One fictional peer only | Partial |

Two of the four tests are `Full` (the test ran on every input), so the valuation layer carries evidence partial and cannot raise the stance: `CC-12` (two or fewer full tests cannot raise the stance). T2 is `Partial` (the test ran on a substitute input), so every level statement here is history-relative only: `CC-13` (a partial rate-adjusted test caps the valuation evidence).

## Core Figure Check

| Metric | Value | Unit | Period | Source | Cross-check | Treatment |
|---|---:|---|---|---|---|---|
| TTM diluted EPS | 4.10 | USD/share | TTM to 2026-10-25 | S3 | Four fixture quarters sum to 4.10 against a 4.05 cross-check value | Use with caveat |

The consensus snapshot behind the forward read is dated 2026-11-18 with 12 contributors (S6); it is a Tier 3 dataset and never replaces the filed figure.

## Red Flags

- The rate-adjusted test could not be completed: the fixture real-yield series is shorter than 250 observations. Status: watch. The evidence that would clear it is a same-currency series with at least 250 observations.
- No red flag is confirmed. The earnings quality screens returned one breach, which is below the four-breach threshold in CC-15.
- Red-team pass. The strongest opposing case is that the company and regime layers support the name and the valuation cap limits valuation evidence rather than the stance, so a constructive stance is still open. It does not defeat the binding constraint: with two Full tests the valuation layer cannot raise the stance (CC-12), and with a Partial rate-adjusted test the valuation level cannot be the reason for add-candidate (CC-13).

## Decision Impact

The label is `hold` (no action). The valuation layer is the binding constraint: two Full tests cap valuation evidence at partial (CC-12) and the Partial rate-adjusted test makes every level statement history-relative only (CC-13). The company and regime layers support the name; neither can raise the stance while that constraint stands.

## What Would Change The View

- Rate-adjusted earnings yield spread against the real yield below 1.5 percentage points by 2027-01-31 would downgrade. It tests valuation.T2 and CC-13.
- Q4 FY26 reported diluted EPS below USD 3.60 within ten days of the 2026-12-10 release would downgrade. It tests company.quality.
- Sector capacity utilisation above 82 percent for two consecutive quarters through 2027-02-23 would upgrade. It tests sector.

## Data Freshness

| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---|---|---|---|---|---|---|
| FICT closing price | USD 62.40 | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| TTM diluted EPS | USD 4.10 | 2026-10-25 | 2026-11-17 | 2026-11-24 | S3 | Lagged | estimated |
| Sector capacity utilisation | 77 percent | 2026-09-30 | 2026-10-20 | 2026-11-24 | S2 | Stale | estimated |
| Q4 FY26 guidance range | not available | — | event 2026-12-10 | 2026-11-24 | S6 | Undated | illustrative |

## Evidence Sources

- S1 — Fictional Exchange Data, FICT daily price and turnover file, fixture://exchange/FICT/daily/2026-11-19
- S2 — Fictional Sector Association, quarterly capacity survey, fixture://sector/capacity/2026Q3
- S3 — Fictitious Industries, Q3 FY26 results release, fixture://fict/ir/2026Q3-results
- S4 — Fictitious Industries, Q3 FY26 cash flow statement, fixture://fict/ir/2026Q3-cashflow
- S5 — Fictional Index Service, FICT trailing multiple history, fixture://index/FICT/multiples
- S6 — Fictional Broker Research, FICT event preview note, fixture://broker/FICT/event-preview

## Disclaimer

This is public-market research for reference only and does not constitute investment advice.
