# Rebalance Watch

Use this file to convert risk diagnosis into research follow-up signals, not personalized allocation instructions. Use `../../references/scoring-standard.md` for shared labels and boundaries.

## Rebalance Watch Signals

Use these as review triggers:

- Single-name or cluster concentration rises because price moved, not because thesis improved.
- Multiple holdings depend on the same catalyst or policy outcome.
- Valuation expands but earnings revisions stop improving.
- A lower-quality name now carries more downside than a higher-quality alternative.
- Currency, rates, or liquidity exposure becomes the dominant portfolio risk.
- A thesis moves from confirmed to delayed, impaired, or broken.
- Evidence gap remains unresolved after the expected disclosure window.

## Candidate Buckets

This skill does not assign a label to a name. It reads the upstream label from the state card and adds the tightest bound below.

| Bound | When it applies | Research Follow-Up |
|---|---|---|
| `stance ≠ add-candidate` | The name joins a cluster the portfolio already holds at high concentration (CC-06) | Define the price, valuation, or evidence trigger that would justify the overlap |
| `conviction ≤ low` or `evidence = gap` | The overlap is not quantified, or the upstream label is `Unavailable` | Name the missing input |
| `stance ≤ trim-review` | Risk, valuation, or concentration deterioration warrants review; G4 requires a named kill condition or a confirmed red flag | Identify what would reduce the risk; compare drivers and valuation |
| `stance ≤ exit-review` | Thesis break or an unacceptable evidence gap | Verify the kill condition and the alternatives |
| No bound | The name's risk is balanced | Monitor the next data release |

## Compliance Boundary

Do not tell the user exact allocation changes. Say:

- "This name carries a `stance ≤ trim-review` bound because..."
- "The `add-candidate` stance would need this price or evidence gate because..."
- "This cluster is the largest shared risk driver..."

Do not say:

- "Buy 5%."
- "Sell half."
- "Move from this stock to that stock."

## Review Cadence

Suggest cadence by risk type:

- Event/catalyst risk: around event date and post-event review window.
- Earnings risk: before results, after guidance, and after revisions settle.
- Macro/liquidity risk: weekly or when regime indicators change.
- Policy risk: after official notices and implementation details.
- Valuation/crowding risk: when price moves faster than revisions.
