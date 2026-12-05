# Scenario Framework

Use this file to analyze expectation gaps and event paths.

## Expectation Gap

Before an event, identify:

- What is confirmed: date, agenda, reporting period, legal/regulatory status.
- Consensus expectation: guidance, consensus estimate, published target, official target, or management language.
- Market-implied expectation: price run-up/drawdown, valuation change, implied move, IV rank, short interest, borrow cost, flows, or positioning.
- Variant perception: what a differentiated view expects that is not yet in consensus or market pricing.
- What is uncertain: metric, timing, approval, order size, pricing, margin, adoption, legal exposure.
- What would surprise: upside and downside facts that are not already priced or broadly expected.

Do not call an event bullish only because it is important. A positive event can be negative if expectations are higher.

## Valuation Anchor Impact

Map the event to one or more anchors:

| Anchor | Event Can Change |
|---|---|
| Revenue | TAM, market share, order/backlog, pricing, usage, customer adoption |
| Margin | Mix, utilization, cost, pass-through, scale, reimbursement, pricing power |
| Cash flow | Working capital, capex, collections, buyback capacity, debt service |
| Multiple | Growth durability, risk premium, governance, policy visibility, quality perception |
| Balance sheet | Dilution, refinancing, leverage, solvency, liquidity |
| Legal/regulatory | Market access, liability, compliance cost, operating constraints |

## Scenario Tree

Before assigning any probability or likelihood word to a scenario, establish the
reference class and its historical rate using `../../references/base-rates.md`.
Approval rates, deal-completion rates, guidance-hit rates, and post-event drift all
have observable histories, and a scenario weight that ignores them is an opinion
formatted as a number.

Use two or three scenarios. A binary event has exactly two scenarios; every other event has two or three. This is the only scenario table: the Output Template carries the same six columns, and a second version is not built.

| Scenario | What Happens | Evidence To Watch | Thesis Read-Through | Price Reaction Path | Post-Event Decision Framework |
|---|---|---|---|---|---|
| Upside | Better than expected in a thesis-relevant way | Specific data that confirms it | `strengthened` | Re-rating, squeeze, or sustained revision if not priced | Conviction up one step, inside every bound; review on the first dated disclosure after the event |
| Base | Largely matches expectations | Data that confirms expectations | `neutral` | Muted, sell-the-news if crowded, or drift with revisions | Label unchanged; review on the next dated event |
| Downside | Worse than expected or delays confirmation | Specific data that breaks the assumption | `delayed`, `impaired`, or `broken` | De-risking, multiple compression, or one-day reset | `delayed` sets `contingency = event-dated`; `impaired` sets `stance ≤ trim-review`; `broken` sets `stance ≤ exit-review` |

For a binary event, such as approved or rejected, closed or terminated, win or loss, the tree has exactly two rows, one per outcome, and no base row. A third row is not added to hedge timing: a date that slips before the event is a new `event_date` with its own timing-certainty score, and a slip after the event is the `delayed` post-event read. Every other event has two or three scenarios, and three when the base case is distinct from both tails.

## Probability Discipline

Only assign probabilities when:

- A reference class and its historical rate have been stated, per `../../references/base-rates.md`.
- There is enough historical, regulatory, legal, or company-specific evidence.
- The probabilities add to 100%.
- The output explains why the probability is research judgment, not certainty.

If evidence is thin, use qualitative labels: higher likelihood, balanced, lower likelihood, unknown.

When probabilities appear, include the base-rate table from
`../../references/base-rates.md`: the claim, the reference class, the unadjusted
base rate, the sample size, the adjustment with its evidence, and the adjusted
estimate. Keeping the unadjusted rate visible is what lets a later review separate
a wrong reference class from a wrong adjustment. The table goes in the `## Base Rates`
block of the Output Template, and the block is omitted when no probability appears.

## Event Reaction Framework

The price reaction is read with the seven post-event reads in
`../../references/scoring-standard.md`: `strengthened`, `neutral`, `delayed`,
`impaired`, `broken`, `crowded unwind`, `inconclusive`. No other word is used for it,
and the patterns below are the mechanisms that produce a read, not a second vocabulary.

| Pattern | Read it as |
|---|---|
| Beat and raise | `strengthened` when the beat was not already priced and the cash confirms it; `neutral` when expectations were already full |
| Beat but no raise | `neutral`, or `crowded unwind` when valuation and expectations were elevated |
| Miss but guide up | `delayed` when the near-term miss is transitory and the long-term evidence is unchanged; `strengthened` only when forward data improves |
| Sell-the-news | `crowded unwind` when the run-up, the implied move, or the positioning drove it; `neutral` when nothing in the thesis changed |
| Squeeze | `strengthened` only when the event challenged the short thesis; otherwise `crowded unwind` |
| De-risking | `impaired` or `broken` when the event confirmed downside; `crowded unwind` when it only removed a crowded narrative |
| No real thesis change | `neutral` |
| Data missing, stale, or ambiguous | `inconclusive`, which sets `evidence = partial` |

## Pre-Event Watch Data

Define data before the event:

- Market pricing: stock move, implied move, valuation, short interest, flows.
- Event setup: 1-week, 1-month, and 3-month relative performance, volume change, IV rank, borrow cost, estimate revisions.
- Fundamentals: orders, sales, traffic, usage, pricing, inventory, utilization.
- Management: tone, guidance changes, event agenda, disclosure scope.
- External checks: customer data, regulator docket, industry data, policy timetable.
- Peer read-through: competitor results, supplier/customer commentary, sector revisions.
