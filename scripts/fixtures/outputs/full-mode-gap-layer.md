# Fictitious Industries (FICT) — gap fixture output

Illustrative fixture, not a real observation: the issuer, every source, and every figure below are invented for scripts/validate_output.py. Nothing here is research.

## Conclusion

hold · conviction low · evidence gap · standing
  | horizon 90d | review 2027-01-22 | binding constraint: GAP:sector_read

The evidence filed by 2026-11-19 supports no action on Fictitious Industries: the label is hold, with low conviction and a gap in the evidence. The first reason is the sector layer, which could not be researched because the fictional sector capacity series is not published by the fixture sources. The second reason is the valuation layer, which carries no read because it has no sector read to rest on. The review is due 2027-01-22; the view would upgrade if a dated sector capacity print above 75 percent were published by then.

## Layer Reads

| Layer | Read | Status | Provenance | Bounds |
|---|---|---|---|---|
| Market regime | balanced | complete | this-run | none |
| Sector / industry | not researched | gap | — | evidence ≤ gap, conviction ≤ low |
| Company | C | complete | this-run | none |
| Valuation | not researched | gap | — | none |
| Catalyst | likely noise | complete | this-run | none |
| Portfolio | balanced | complete | user-provided | none |
| Trade plan | not run | skipped | — | none |

The sector layer is a required layer in full mode and it is a gap: the fictional sector capacity series is not published by the fixture sources. A missing layer is `Unavailable` (no dated source could be reached), never neutral, so it contributes evidence gap, and `CC-07` (a missing required layer caps the evidence at gap) sets conviction to low. The valuation layer is a gap for the same reason: no test could rest on a sector read that does not exist.

## Domain Read Table

| Layer | Read | Comment |
|---|---|---|
| Market regime | balanced | Fixture context read. |
| Company | C | Fixture rating; the balance sheet screens are thin. |
| Catalyst | likely noise | Fixture note; no dated event carries conviction. |
| Portfolio | balanced | User-provided aggregate exposure only. |

## Core Figure Check

| Metric | Value | Unit | Period | Source | Cross-check | Treatment |
|---|---:|---|---|---|---|---|
| FICT closing price | 62.40 | USD/share | 2026-11-19 | S1 | No second record and the sector layer is a gap | Proxy only |

## Red Flags

- GAP:sector_read. The sector capacity series is not published by the fixture sources, so the sector layer could not be researched. Status: watch. The evidence that would clear it is a dated sector capacity print.
- The valuation layer carries no read, so no level language is available in this run.
- Red-team pass. The strongest opposing case is that the sector layer is not required for a company-specific read, so a missing sector print should not cap the evidence. It does not defeat the binding constraint: the sector layer is required in full mode, a missing required layer contributes evidence gap (CC-07), and G1 and G2 bar add-candidate on gap evidence.

## Decision Impact

The label is `hold` (no action) with conviction `low` (little confidence in the read) and evidence `gap` (decisive evidence is missing). A required layer is a gap, so evidence is gap and a constructive stance would carry conviction low (CC-07). The gap is named in the binding constraint, and the single dated evidence that would move the label is the sector capacity print in the trigger list.

## What Would Change The View

- A dated sector capacity print above 75 percent by 2027-01-22 would upgrade. It tests GAP:sector_read.
- A FICT close below USD 52.00 through 2027-01-22 would downgrade. It tests company.quality.

## Data Freshness

| Data | Value | As of | Published | Retrieved | Source | Freshness | Provenance |
|---|---|---|---|---|---|---|---|
| FICT closing price | USD 62.40 | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| Q3 FY26 diluted EPS | USD 1.05 | 2026-10-25 | 2026-11-17 | 2026-11-24 | S2 | Lagged | estimated |
| Sector capacity utilisation | not published by this source | — | — | 2026-11-24 | S1 | Unavailable | illustrative |
| Valuation read | not run: no sector read to rest on | — | — | 2026-11-24 | none | Unavailable | — |

## Evidence Sources

- S1 — Fictional Exchange Data, FICT daily price and turnover file, fixture://exchange/FICT/daily/2026-11-19
- S2 — Fictitious Industries, Q3 FY26 results release, fixture://fict/ir/2026Q3-results
- S3 — Fictional Broker Research, FICT catalyst note, fixture://broker/FICT/catalyst-note

## Disclaimer

This is public-market research for reference only and does not constitute investment advice.
