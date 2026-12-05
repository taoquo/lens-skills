# Industry Cycle Framework

Use this framework to read where an industry sits in its cycle and to turn that evidence into one of the seven sector domain reads. It is a research heuristic, not a trading system.

## Cycle Stages And Domain Reads

The five stages are an evidence pattern, not a vocabulary of reads. The crosswalk below maps each
stage, plus a mixed-by-segment industry, to the domain reads in
`../../references/scoring-standard.md`. The output states the read, not the stage name, and the
read produces the bounds that table lists. A domain read is not a research label.

| Cycle stage | Evidence pattern | Domain read |
|---|---|---|
| Early recovery | Demand stabilizes, inventory falls, pricing stops worsening, margins bottom | `cyclical recovery` |
| Expansion | Demand grows, utilization rises, pricing/mix improves, earnings revisions turn up | `improving` |
| Late-cycle / crowded | Capacity additions accelerate, margins peak, valuations expand, narratives broaden | `late-cycle`; add `crowded` when positioning, flow, or valuation evidence shows the trade is crowded |
| Downturn / destocking | Orders weaken, inventory builds, pricing falls, utilization drops | `pressured` |
| Structural decline | End demand erodes, substitutes gain share, regulation or technology impairs economics | `structurally challenged` |
| Mixed by segment | Segments sit in different stages and no single pattern covers the industry | No single read: state the read for each segment |
| Any stage, held through a shock | Demand and pricing hold through a downturn, funding stress, or a policy shock that would normally break them | `resilient` |

Rules:

- A read needs at least one dated demand-side indicator and at least one dated supply-side or
  price-side indicator. With only one side dated, give no read: describe that side's direction
  and name the data required.
- When two reads apply, state both and take the tighter bound on each dimension, per the
  adjudication rule in `../../references/scoring-standard.md`.
- A read sets bounds only. It never assigns a stance, conviction, evidence value, or
  contingency on its own, and it never raises a stance above `hold` by itself.

## Key Forces

Name 1-3 forces that will drive the industry over the next 1-3 years. Each force states four
things, and a force missing any of them is not written:

| Element | What it requires |
|---|---|
| Mechanism | The causal channel: demand, capacity, cost, price, policy, technology, funding, or substitution |
| Dated evidence | At least one dated indicator or dated record that shows the mechanism operating |
| Affected profit pool | The value-chain segment whose revenue, margin, or cash flow it moves |
| Direction | Whether it expands or compresses that profit pool, and over what window |

## Core Indicators

- Demand: shipment volume, sales volume, order intake, backlog, usage, traffic, utilization by end customers.
- Pricing: ASP, contract prices, spot prices, take rate, monetization rate, discounting intensity.
- Supply: capacity, production, utilization, capex, new entrants, imports, project pipeline.
- Inventory: channel inventory, days inventory, finished-goods inventory, distributor checks, customer stocking.
- Margin: gross margin, EBITDA margin, spread, unit economics, cost pass-through.
- Balance sheet: working capital, leverage, refinancing, capex commitments.

## Indicator Adjustments By Industry Archetype

- Physical capacity industries: track capacity, utilization, order/backlog, inventory, capex, lead time, and replacement cost.
- Digital/platform industries: use revenue growth, retention, usage, ARPU/take rate, customer acquisition efficiency, regulation, and margin scale rather than physical inventory.
- Consumer/channel industries: track volume versus price/mix, channel inventory, discounting, income sensitivity, penetration, brand strength, and distributor behavior.
- Commodity-like industries: use cost curve, inventory, utilization, spot/contract spread, capacity additions, and marginal producer economics.
- Asset-heavy regulated industries: use occupancy/utilization, regulated returns, tariff/pricing resets, capex cycle, refinancing cost, and policy constraints.
- Science/technology-risk industries: use product validation, adoption milestones, R&D pipeline, approval/qualification status, cash runway, and competitive alternatives.
- Balance-sheet-driven industries: use credit cycle, funding cost, capital adequacy, asset quality, liquidity, leverage, and regulatory capital.
- Capital-intensive industries: use the capex cycle and lead time, announced versus funded capacity, utilization and fixed-cost absorption, replacement cost, project pipeline, and the cost of debt on new capacity. See `../../references/credit-and-cross-asset.md`.
- Export-driven industries: use export volume and destination mix, customs data, FX and hedging cost, tariff and export-control changes, overseas channel inventory, and end demand in the customer markets.
- Policy-heavy industries: use the official policy document and its date, the mechanism (subsidy, tax credit, procurement, price control, quota, licensing, tariff, export control), who captures the benefit, its duration and funding, and the compliance or margin constraint it imposes. Run the checks in `policy-and-technology.md`.

## Cycle Mistakes To Avoid

- Do not call an industry bottom only because valuation is low.
- Do not call strong shipment growth healthy if it is inventory restocking without end demand.
- Do not treat revenue growth as pricing power without checking volume, mix, and cost.
- Do not use one company's management tone as proof of the whole industry cycle.
- Do not average away severe excess capacity or funding stress.
