# Post-Event Review

Use this file after an event happens. Judge the result against the pre-event expectation and thesis variables, not against the headline alone.

## Review Steps

1. Identify the pre-event thesis variable and expected outcome.
2. Record the actual event result with source, timestamp, and data period.
3. Compare actual versus expectation: beat, in line, miss, delayed, ambiguous, or not disclosed.
4. Decompose the result into its source before judging it: volume, price, mix, cost, accrual, capitalization, one-off item, or tax. Use `../../references/earnings-quality-screens.md` for the earnings case. A beat and a quality beat are different outcomes.
5. Identify the valuation-anchor change: revenue, margin, cash flow, multiple, balance sheet, policy/legal, or sentiment.
6. Separate thesis impact from price reaction, and state the reaction as one of the seven post-event reads: `strengthened`, `neutral`, `delayed`, `impaired`, `broken`, `crowded unwind`, `inconclusive`. The patterns in `scenario-framework.md` explain a read; they never replace it.
7. Classify the post-event read and the next monitoring data.
8. Apply the bound in the post-event row of `Domain Reads And Their Effects` in `../../references/scoring-standard.md` to the label, and record the read, the bound, and the dated review point in the research state card. A read produces bounds; it is never a label.

## Post-Event Reads

The seven reads and the bound each one sets on the label:

| Read | Meaning | Required Evidence | Bound it sets |
|---|---|---|---|
| `strengthened` | Event confirms or improves a key thesis variable | Actual data exceeds expectation, connects to a financial or risk anchor, and the improvement is visible in cash rather than only in accruals | Conviction up one step, inside every other bound |
| `neutral` | Event matches expectation or lacks new information | No material change to key assumptions | Label unchanged |
| `delayed` | Core thesis may still be intact, but timing moved out | Delay with unchanged long-term evidence | Label unchanged, `contingency = event-dated` |
| `impaired` | Event weakens a core assumption but does not fully break it | Miss, margin pressure, weaker adoption, higher risk, or worse terms | `stance ≤ trim-review` |
| `broken` | Event breaks a kill condition or key assumption | Evidence contradicts the core thesis variable | `stance ≤ exit-review` |
| `crowded unwind` | Thesis is not clearly broken, but positioning, valuation, or leverage forces de-risking | Price reaction mainly reflects crowding or expectation reset | `stance ≤ trim-review` |
| `inconclusive` | Data is missing, stale, or ambiguous | Need follow-up disclosure or next event | `evidence = partial` |

## Post-Event Output

These are the contents of the `## Post-Event Review` block in the Output Template. That block is conditional: write it in `post-event-review` mode or once the event has happened, and omit it before the event.

Include:

- What happened, with date and source.
- What was expected before the event.
- What surprised, if anything.
- Which thesis variable changed.
- Whether the valuation anchor should change.
- The price reaction as one of the seven post-event reads, with the pattern that produced it.
- The bound that read sets on the label.
- What to watch next and by when.

## Common Mistakes

- Calling a headline beat positive while guidance or cash flow deteriorates.
- Treating a beat as confirmation without checking whether it came from working capital, capitalization, a one-off gain, or a tax rate change.
- Failing to ask whether the result cleared the assumption the price implied, rather than the consensus estimate.
- Ignoring that the stock may have moved because expectations were higher or lower.
- Treating management optimism as confirmation without data.
- Forgetting to update kill conditions after a failed catalyst.
- Failing to distinguish `delayed`, `impaired`, `broken`, and `crowded unwind`.
- Reporting a post-event read without applying its bound to the label.
