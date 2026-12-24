# Skill Contract

Shared, non-negotiable rules for every lens skill. Each `SKILL.md` loads this
file and states only its domain-specific additions.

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

Route the eleven cross-cutting files by trigger; `skill-routing.md` defines them.

## Research State Card

When a request spans more than one skill, keep one state card, the only shared context
between layers, and pass it forward. It is a JSON object that follows
`state-card.schema.json`.

| Field | Content |
|---|---|
| `question`, `as_of`, `mode`, `profile` | The question, the market date, the desk mode from `skill-routing.md`, the output profile |
| `layers` | `regime`, `sector`, `company`, `valuation`, `catalyst`, `portfolio`, `trade_plan`: status, read, conviction, date, provenance, source IDs, bounds |
| `label` | Stance, conviction, evidence, contingency, short flag, horizon, review date, binding constraint |
| `valuation` | When the run makes a valuation read: the four tests and their status, the aggregate read, the currency, the denominator grade and bridge, the WACC components, the real-yield series, the band diagnostics |
| `bounds` | Every bound with its rule ID and `from_layer` |
| `source_pool` | Source IDs from `data-discipline.md`: tier, dates, locator, what it supports |
| `core_figures` | The core figure check: value, unit, period, cross-check, treatment, provenance |
| `freshness` | Per input: the three timestamps, the grade, provenance, why a row is `Unavailable` |
| `triggers` | The 2-4 falsifiable triggers |
| `open_questions` | Evidence that would change the view |
| `review` | Pre-publication verdict, blocking items, red-team record |

Rules:

- Create the card before the first layer and update it after each layer. A layer the mode
  does not name is `skipped`; a layer the mode names and the run could not complete is `gap`.
  Either has `read` `null`, never filled by assumption. An assumed layer has `provenance` `assumed`, and CC-21 applies.
- Each layer records where its read came from: `this-run`, `prior-lens-output`,
  `user-provided`, or `assumed`.
- Each bound a layer contributes appears in that layer's `bounds` and in the top-level
  `bounds` with its rule ID and `from_layer`.
- Downstream layers read the card and may tighten a bound, never loosen one. If a required
  layer is missing, follow the degradation rule in `skill-routing.md`.
- Keep source pool IDs stable: a layer that adds evidence appends to the pool rather than
  renumbering it.
- The card stores the fields above, the ticker, and aggregate portfolio exposure only,
  never weight detail, cost basis, account information, or personal data.
- The card is a working artifact, not a seventh output block: carry what matters into the
  output, do not paste the whole card unless asked. It is written to
  `research-log/runs/<run_id>.json` before the output is presented; the log is on by default,
  a user may skip one run, and the file `research-log/disabled` turns every write off; see
  `calibration.md`.

## Evidence Tiers

Tier definitions, evidence weighting, and the decisive-claim rule live in
`data-discipline.md`; a skill's `Evidence Standard` names only the sources that fill each
tier.

## Conclusion Gates

Turn every domain read into bounds with `Domain Reads And Their Effects` in
`scoring-standard.md`, and apply `Chain Constraints` as binding bounds.

If a gate in the skill's own `Conclusion Gates` fails, take the tighter bound on each
dimension in `scoring-standard.md`: the strongest label the evidence supports, with the
missing data and the evidence that would strengthen the view stated.

Before presenting the output, run the `Pre-Publication Review` in
`review-and-calibration.md`, with the `Red-Team Pass` when the `Red-Team Trigger` in
`scoring-standard.md` applies. A `REVISE` verdict blocks publication until the blocking
item is fixed or the conclusion capped and the residual issue recorded.

## Data Freshness

Record `as_of`, `published_at`, and `retrieved_at` separately for every data point, and use
only the five grades `Fresh`, `Lagged`, `Stale`, `Undated`, `Unavailable`. Missing data
limits conviction and evidence and is never a directional signal. Run the core figure and
silent-failure checks in `data-discipline.md` before any claim that carries a conclusion.

## Output Contract

Every output uses one of two profiles, recorded in the state card.

| Profile | When | Must contain |
|---|---|---|
| `full` | Default in `full`, `event`, and `portfolio` modes | The skill's own output template, with the six required blocks |
| `condensed` | Default in `quick` mode; on request in any mode | The label line; a `## Layer Reads` table (read, status, provenance, bounds); the four-test table when valuation is involved (verdict and status per test); the WACC component line when T3 is not `Missing` (risk-free rate and date, ERP family and date, beta and source, cost of debt, tax rate, weights); the denominator grade and bridge summary when the grade is not `Clean`; the breach count and its detail, or the statement that none is computable and why; the core figure check with `Cross-check` and `Treatment`; the source pool (ID, tier, locator, used in); 2-4 triggers; the six required blocks |

A condensed output is shorter, not looser: every gate, bound, and required block still applies.

Every output opens with its template's `## Conclusion` block, the summary: the label line,
then three to six sentences for a reader new to this method. The first states the
conclusion in ordinary words; the next two give the strongest reasons, each with one
number, its unit, and its date, or the statement that no dated figure exists and what is
missing; the last gives the review date and the evidence that would
change the view. The sentences carry no rule ID, test ID, or screen ID.

A closed-vocabulary token (label value, domain read, freshness grade, test status,
treatment) is written in code marks. The first time it appears in prose, outside the label
line, a gloss in the reader's language follows it immediately in parentheses, with no word
between; a rule ID is glossed the same way, in words. Later uses carry the token alone.

When the card holds more than twelve core figures, freshness rows, or pool entries, the body
prints at most twelve decisive rows of each and names a companion file beside the output
that carries the full tables; its name adds `.audit` to the output's name.

Prose outside tables, code, and figures stays within 3,000 English words or 7,000 Chinese
characters.

Every output must end with these blocks, in this order:

1. `## Red Flags`
2. `## Decision Impact`
3. `## What Would Change The View`
4. `## Data Freshness`
5. `## Evidence Sources`
6. `## Disclaimer`

Include `## Score Summary` before `## Red Flags` with a 0-3 scorecard. A skill that
judges quality without a numeric scorecard may substitute a named read table, such as
`## Setup Quality`. When no dimension could be scored, the block says so in one line and
carries no rating. A second 0-3 table that records process rather than the read, such as
a post-trade `Process Score`, is not a second `## Score Summary`.

`## Evidence Sources` lists the source-pool IDs and locators that carry the conclusion,
not a padded bibliography: an entry that does not support a stated claim is omitted.

`## What Would Change The View` uses the falsifiable trigger format in
`scoring-standard.md`: 2-4 measurable triggers, at least one testing the binding constraint.
A label that meets the `Red-Team Trigger` names the strongest opposing case and why it
fails, under `## Red Flags` or `## What Would Change The View`; this is not a new block.

The disclaimer block must use this exact sentence:

```text
This is public-market research for reference only and does not constitute investment advice.
```

Domain-specific blocks may sit before `## Red Flags` or between `## What Would Change The
View` and `## Data Freshness`.
