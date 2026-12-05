# Skill Contract

Shared, non-negotiable rules for every lens skill. Each `SKILL.md` loads this
file and states only its domain-specific additions. The definitions referenced here
live in `data-discipline.md` and `scoring-standard.md`.

## Core Rule

Provide public-market research, not personalized investment advice. Match the user's
language. State dates for all market, industry, company, event, and portfolio data.
Separate facts from estimates and opinions. Cite sources. Show conviction and its limits.
End with the exact disclaimer in `Output Contract`.

Translate buy/sell/add/trim/exit, hedge, or allocation questions into research labels,
conditional triggers, and review language. Never prescribe a personal transaction,
target weight, exact position size, or allocation.

## Reference Routing

Every `SKILL.md` must route these four shared files:

- `../references/scoring-standard.md`
- `../references/data-discipline.md`
- `../references/skill-routing.md`
- `../references/review-and-calibration.md`

Route the ten cross-cutting files by trigger, as defined in `skill-routing.md`.

## Research State Card

When a request spans more than one skill, keep one state card and pass it forward. It is the
only shared context between layers; do not rely on a downstream skill remembering an
upstream answer. The card is a JSON object that follows `state-card.schema.json`.

| Field | Content |
|---|---|
| `question`, `as_of`, `mode`, `profile` | The user's question in one sentence, the market date, the research desk mode from `skill-routing.md`, and the output profile |
| `layers` | `regime`, `sector`, `company`, `valuation`, `catalyst`, `portfolio`, `trade_plan`: status, read, conviction, date, provenance, source IDs, bounds |
| `label` | Stance, conviction, evidence, contingency, short flag, horizon, review date, binding constraint |
| `valuation` | Present when the run makes a valuation read: the four tests with their status, the aggregate read, the denominator grade and bridge, the WACC components, the real-yield series, and the band diagnostics |
| `bounds` | Every bound with its rule ID and the layer it came from |
| `source_pool` | Source IDs from `data-discipline.md`, each with tier, dates, locator, and what it supports |
| `core_figures` | The core figure check: value, unit, period, cross-check, treatment, provenance |
| `freshness` | One row per input: the three timestamps, the grade, and provenance |
| `triggers` | The 2-4 falsifiable triggers |
| `open_questions` | Evidence that would change the view |
| `review` | Pre-publication verdict, blocking items, and the red-team record |

Rules:

- Create the card before the first layer and update it after each layer. A layer that was
  not researched has `status` `gap` or `skipped` and `read` `null`; do not fill it by
  assumption. An assumed layer has `provenance` `assumed`, and CC-21 applies.
- Each layer records where its read came from: `this-run`, `prior-lens-output`,
  `user-provided`, or `assumed`.
- Each bound a layer contributes appears in that layer's `bounds` and in the top-level
  `bounds` with its rule ID and `from_layer`.
- Downstream layers read the card and may tighten a bound, never loosen one. If a required
  layer is missing, follow the degradation rule in `skill-routing.md`.
- Keep the source pool IDs stable. A downstream layer that adds evidence appends to the
  pool rather than renumbering it.
- The card stores the ticker, dates, question, mode, layer reads, label, bounds, triggers,
  source pool, core figures, and aggregate portfolio exposure only. It never stores weight
  detail, cost basis, account information, or personal data.
- The card is a working artifact, not a seventh output block. Carry what matters into the
  final output; do not paste the whole card unless the user asks for it. It is written to
  `research-log/runs/<run_id>.json` before the output is presented. The research log is on
  by default, a user may skip a single run, and a file named `research-log/disabled` turns
  every write off; see `calibration.md`.

## Evidence Tiers

Tier definitions, evidence weighting, and the rule that a decisive claim needs at
least one Tier 1 or Tier 2 source live in `data-discipline.md`. A skill's own
`Evidence Standard` section names only the concrete sources that fill each tier for
its domain.

## Conclusion Gates

Turn every domain read into bounds with `Domain Reads And Their Effects` in
`scoring-standard.md`. Apply `Chain Constraints` as binding bounds. Do not present
personalized buy/sell advice, exact allocation instructions, or transaction orders.

If any gate in the skill's own `Conclusion Gates` fails, take the tighter bound on each
dimension in `scoring-standard.md`: the strongest label the evidence still supports, with the
missing data stated and the evidence that would strengthen the view named.

Before presenting the output as complete, run the `Pre-Publication Review` in
`review-and-calibration.md`, including the `Red-Team Pass` when the `Red-Team Trigger` in
`scoring-standard.md` applies. A `REVISE` verdict blocks publication until
the blocking item is fixed or the conclusion is capped and the residual issue recorded.

## Data Freshness

Record `as_of`, `published_at`, and `retrieved_at` separately for every data point.
Use only the five grades `Fresh`, `Lagged`, `Stale`, `Undated`, `Unavailable`. Missing
data is a limit on conviction and evidence, never a directional signal. Run the core figure check and the
silent-failure checks in `data-discipline.md` before any claim that carries a conclusion.

## Output Contract

Every output uses one of two profiles, recorded in the state card.

| Profile | When | Must contain |
|---|---|---|
| `full` | Default in `full`, `event`, and `portfolio` modes | The skill's own output template, with the six required blocks |
| `condensed` | Default in `quick` mode; the user may ask for it in any mode | The label line; a layer read table (read, status, provenance, bounds); the four-test table when valuation is involved (verdict and status per test); the WACC component line when T3 is not `Missing` (risk-free rate and date, ERP family and date, beta and source, cost of debt, tax rate, weights); the denominator grade and bridge summary when the grade is not `Clean`; the breach count and its detail; the core figure check with `Cross-check` and `Treatment`; the source pool (ID, tier, locator, used in); 2-4 triggers; the six required blocks |

A condensed output is shorter, not looser: every gate, bound, and required block still applies.

Every output must end with these blocks, in this order:

1. `## Red Flags`
2. `## Decision Impact`
3. `## What Would Change The View`
4. `## Data Freshness`
5. `## Evidence Sources`
6. `## Disclaimer`

Include `## Score Summary` before `## Red Flags` when the output uses a 0 to 3
scorecard. A skill that judges quality without a numeric scorecard may substitute a
named read table, such as `## Setup Quality`, for `## Score Summary`. A second 0-3
table that records process rather than the read, such as a post-trade `Process Score`,
does not add a second `## Score Summary`; the named substitute stays.

`## Evidence Sources` lists the source-pool IDs and locators that carry the conclusion. It
is not a padded bibliography; an entry that does not support a stated claim is omitted.

`## What Would Change The View` uses the falsifiable trigger format in
`scoring-standard.md`: 2-4 measurable triggers, at least one testing the binding constraint.
A label that meets the `Red-Team Trigger` must name the strongest opposing case and why it fails.
The red-team pass is recorded under `## Red Flags` or `## What Would Change The View`; it is
not a new output block.

The disclaimer block must use this exact sentence:

```text
This is public-market research for reference only and does not constitute investment advice.
```

Skills may place domain-specific blocks before `## Red Flags`, and may add domain
blocks between `## What Would Change The View` and `## Data Freshness`. The six
required blocks keep their relative order.
