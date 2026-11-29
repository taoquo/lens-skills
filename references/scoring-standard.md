# Scoring Standard

Use this standard across lens skills whenever a score, scorecard, rating, or research label is used.

Timestamps, freshness grades, evidence tiers, unit and calendar rules, and
user-input handling live in `data-discipline.md`. Load it alongside this file: a
score is only as good as the grade of the data behind it.

Any probability, likelihood word, or scenario weight in an output must satisfy
`base-rates.md` first. A number without a reference class is not a score, it is a
guess with a decimal point.

Any valuation that carries a conclusion must state what the current price implies,
per `implied-expectations.md`, and any conclusion resting on reported earnings must
pass the screens in `earnings-quality-screens.md`. A multiple is not a valuation
read until the assumption behind it is named, and reported profit is not evidence
until it has been reconciled to cash.

Any conclusion that credits future reinvestment, or that relies on management plans
and guidance, must first pass the ledger and return screens in
`capital-allocation-record.md`. Growth spending is only a value driver when the
incremental return on it has been measured.

## Purpose

Scores are research heuristics. They make comparisons explicit, but they are not a trading system, a buy/sell signal, a target weight, or a substitute for evidence.

Use scores to answer:

- Which item deserves more research attention?
- Which risk is severe enough to override the average?
- Which evidence gap limits confidence?
- Which label is defensible given the data?

Do not use scores to answer exact position size, personal allocation, or mechanical trade execution.

## Score Direction

For 0 to 3 scorecards:

| Score | Meaning |
|---:|---|
| 3 | Strong, attractive, safer, or clearly supportive |
| 2 | Usable or moderately supportive |
| 1 | Weak, mixed, or needs monitoring |
| 0 | Unproven, unavailable, high risk, or not investable as stated |

For risk dimensions, high score always means lower pressure or better controlled risk. If a dimension uses the opposite direction, rewrite it before scoring.

The market-regime `+1 / 0 / -1 / -2` model is an environment-pressure score. It is separate from 0 to 3 scorecards and must not be added to company, catalyst, industry, or portfolio totals.

## Confidence

| Confidence | Requirements |
|---|---|
| High | Fresh, dated evidence from primary or reputable sources; no unresolved conflict; conclusion gates passed |
| Medium | Evidence is usable but partly stale, proxy-based, secondary, or incomplete |
| Low | Evidence is stale, unavailable, mostly secondary, internally conflicting, or missing a key gate |

Low confidence caps the conclusion at `monitor closely`, `event watch`, or `hold/watch` on the constructive ladder; it cannot support `add-candidate watch` or `high-priority watch`. It also cannot support strong action-style language.

## Data Quality

Freshness grades, evidence tiers, and the core figure check are defined in
`data-discipline.md`. This table only states how those grades affect a score.

| Data status | Treatment |
|---|---|
| `Fresh`, Tier 1 or Tier 2 | Full weight |
| `Fresh`, Tier 3 | Usable, but not the sole basis for a decisive conclusion |
| `Lagged` | Full weight for structural reads; not usable as a current-condition read |
| `Stale` | Half weight, cap confidence at Medium, avoid precise level language |
| `Undated` | Do not score; mark unavailable |
| `Unavailable`, wrong unit, or a quantity-scale anomaly | Exclude or mark proxy only |

Missing data is never bullish or bearish by itself. It is a confidence limit.

## Red Flag Overrides

Red flags cannot be averaged away by a high total score:

- Severe funding stress, Treasury liquidity stress, HKD/CNH funding pressure, or forced-flow risk.
- Unverified current price, market cap, filing, event date, or core financial metric for a price-sensitive conclusion.
- Material governance, accounting, dilution, related-party, pledge, or disclosure risk.
- Balance-sheet survival, refinancing, or liquidity risk before the thesis can play out.
- Event timing uncertainty or financial impact uncertainty for a high-conviction catalyst.
- Extreme crowding, high unwind risk, or implied move that already prices the event.
- Portfolio concentration, hidden factor overlap, or stress-period correlation that dominates stock-specific theses.
- Industry data with wrong unit, wrong period, or quantity-scale anomaly.
- Reported earnings that do not reconcile to cash flow across multiple periods.
- A valuation whose implied assumption has no precedent in the company or industry record.
- Incremental return on invested capital persistently below WACC while capex or acquisition spending continues to expand.

When a red flag is present, state it in `Red Flags`, downgrade the research label if needed, and name the evidence required to remove it.

## Research Labels

Use these labels consistently:

- `high-priority watch`: strong evidence, clear catalyst or risk/reward, and manageable risks.
- `add-candidate watch`: attractive if a price, valuation, catalyst, or evidence gate improves.
- `hold/watch`: thesis intact, but no clear new action signal.
- `trim-review`: valuation, crowding, concentration, or thesis deterioration warrants review.
- `exit-review`: kill condition, thesis break, governance issue, or unacceptable concentration warrants review.
- `avoid`: risk/reward, evidence quality, governance, balance sheet, or structural pressure is not acceptable.
- `evidence-gap`: data is insufficient for reliable classification.
- `event watch`: event exists, but timing, impact, pricing, or evidence is not strong enough.
- `monitor closely`: important setup with credible evidence but not enough edge for a stronger label.

Do not use labels to prescribe exact buying, selling, or allocation.

### Label Ladder

The nine labels are not a flat list. They sit on two ladders, and "one step" only means
something once the ladder is stated.

```text
Constructive (weakest to strongest)
  evidence-gap  <  monitor closely  <  event watch  <  hold/watch
                <  add-candidate watch  <  high-priority watch

Negative (mildest to most severe)
  trim-review  <  exit-review  <  avoid
```

Rules:

- Each output carries one label. A multi-skill run still ends with one label.
- **A cap is a ceiling.** When a chain constraint caps the label, the output takes the binding
  one: the weaker position on the constructive ladder, and the more severe position on the
  negative ladder. Caps never average and never cancel each other. Taking a plain minimum is
  right on the constructive ladder and wrong on the negative one, where the minimum would
  release a name from `exit-review` back to `trim-review`.
- **"Up one step" or "down one step"** means one adjacent position on the named ladder. State
  the ladder. A step up cannot cross a cap: if the cap is `monitor closely`, a strengthened
  thesis still lands at `monitor closely`.
- **Steps are not comparable across the ladders.** A move from `hold/watch` to `trim-review`
  is a reclassification, not a one-step downgrade, and it needs a named kill condition or a
  named red flag as its reason. Treating the two ladders as one continuous scale is how a
  mild deterioration gets written up as an exit.
- `hold/watch` is the neutral position, not a weak one. A name with an intact thesis and no
  action signal belongs there; using `monitor closely` for the same facts understates the
  evidence already collected.
- `evidence-gap` and `avoid` are outputs, not refusals. Both still name what is missing or
  what is broken, and what evidence would change the label.

## Label Layering

The nine labels above are the shared vocabulary. Skills also use domain reads
that describe a specific layer of the chain. A domain read is not a research
label on its own; it must map to one before the output states a stance.

| Layer | Domain read produced by the skill | Maps to |
|---|---|---|
| Market regime | Risk-on recovery, balanced, volatile bottoming, late-cycle melt-up risk, fragile / de-risking | A risk-budget modifier, not a label. It caps or releases the labels below |
| Sector / industry | Improving, resilient, cyclical recovery, late-cycle, crowded, pressured, structurally challenged | `high-priority watch` when improving or resilient; `hold/watch` when late-cycle; `trim-review` or `avoid` when crowded, pressured, or structurally challenged |
| Company | Rating A/B/C/D, attractive, reasonable, rich | `high-priority watch` or `add-candidate watch` when attractive; `hold/watch` when reasonable; `trim-review` when rich; `avoid` when the balance sheet, governance, or structure fails |
| Valuation | Undemanding, reasonable, demanding, priced for perfection, not solvable | Defined in `implied-expectations.md`. Undemanding can support `add-candidate watch` only if quality and evidence gates also pass; demanding caps valuation-driven upgrades; priced for perfection maps to `trim-review`; not solvable maps to `evidence-gap` on valuation |
| Earnings quality | Clean, watch, suspected, failed | Defined in `earnings-quality-screens.md`. `watch` caps confidence at Medium; `suspected` caps the label at `hold/watch`; `failed` maps to `avoid` or `evidence-gap` |
| Capital allocation | Disciplined, adequate, value-leaking, destructive | Defined in `capital-allocation-record.md`. `disciplined` allows reinvestment to be credited at historical ROIIC; `adequate` caps that credit at WACC; `value-leaking` blocks `add-candidate watch`; `destructive` caps the label at `hold/watch` and forces a no-growth valuation anchor |
| Catalyst | Hard catalyst, soft catalyst, narrative catalyst, noise, priority catalyst | `high-priority watch` for a priority hard catalyst; `event watch` when timing, pricing, or gap is weak; `monitor closely` in between |
| Post-event | Thesis strengthened, neutral, delayed, impaired, broken, crowded unwind | Strengthened raises the prior label by one step on the constructive ladder and cannot cross a binding cap; delayed holds it; impaired or crowded unwind moves to `trim-review`; broken moves to `exit-review` |
| Portfolio | Risk-concentrated, balanced watchlist | Not a name-level label. `risk-concentrated` forces at least one name into `trim-review` or `exit-review` |
| Trade plan | Tradable setup, conditional setup, risk too high, plan violated, thesis intact, thesis impaired, thesis broken | `tradable setup` requires the upstream label to be `high-priority watch` or `add-candidate watch`; otherwise use `conditional setup` or `monitor closely`. `risk too high` maps to `avoid` |
| Short / relative value | Short candidate, short watch, crowded short, not shortable, avoid only | Defined in `short-and-relative-value.md`. All five map to `avoid` at the name level. `short candidate` additionally requires verified borrow, float, and crowding data plus a dated catalyst; without them the read is `avoid only` |

When a domain read has no defensible mapping because evidence is missing, use
`evidence-gap` rather than the nearest optimistic label.

## Cross-Module Decision Chain

Use this sequence when multiple skills are relevant:

```text
Market Regime
  -> Sector / Industry Setup
    -> Company Quality And Valuation
      -> Catalyst / Timing
        -> Portfolio Role And Risk
          -> Research Label
```

The chain prevents one attractive score from overpowering the full decision context. A high-quality company can still be a `hold/watch` or `trim-review` if valuation, regime, event pricing, or portfolio concentration is unfavorable. The research desk modes in `skill-routing.md` select how much of this chain to run; they do not change the constraints.

### Chain Constraints

These constraints are binding. They are what makes the chain a mechanism rather
than a diagram. Each one names the upstream evidence that caps the downstream
label.

| Upstream condition | Downstream constraint |
|---|---|
| Regime is fragile, de-risking, or shows acute funding/FX stress | No `high-priority watch` on high-beta, long-duration, leveraged, low-liquidity, or crowded names. Cap at `monitor closely` unless a name-specific offsetting catalyst is dated and sourced |
| Regime is easy but crowded | Add-candidate language requires a valuation or price gate, not momentum |
| Industry is structurally challenged or oversupplied | A company inside it cannot exceed `hold/watch` on industry exposure alone. Any stronger label must rest on company-specific evidence that is independent of the industry trend |
| Company valuation is rich versus the fair value range | No `add-candidate watch`. Use `hold/watch` or `trim-review` |
| Catalyst is fully priced, crowded, or has a demanding implied move | No `high-priority watch` driven by that catalyst. Use `event watch` |
| Portfolio already holds the same risk driver at high concentration | A new name in the same cluster cannot be `add-candidate watch`. State the overlap and use `monitor closely` or `evidence-gap` |
| Any layer is `evidence-gap` | The final label cannot be stronger than `monitor closely`, and the output must name the missing evidence |
| A maturity, covenant test, or cash-runway limit falls inside the thesis horizon | No label stronger than `monitor closely` until the funding path is stated with a source. See `credit-and-cross-asset.md` |
| Credit is weakening while equity is holding | Treat as a red flag, cap confidence at Medium, and name the divergence explicitly |
| A probability is stated without a reference class | Replace the number with directional language and cap confidence at Medium |
| Implied expectations are demanding or priced for perfection | No `add-candidate watch` on valuation. State the specific assumption the price requires. See `implied-expectations.md` |
| A valuation read has two or fewer full tests among own history, rate-adjusted spread, implied requirement, and cross-section | The valuation cannot be the reason for an action label. Name the tests that did not run and state the read as partial |
| The rate-adjusted test is `Partial` or `Missing` | Every low-multiple statement is qualified as `history-relative only`. No `add-candidate watch` or `trim-review` may cite the valuation level as its reason |
| A low multiple sits on unverified or peak-cycle earnings | It cannot be described as cheap. No `add-candidate watch` on valuation until the denominator is verified or normalised |
| Earnings quality shows four or more screen breaches | No label above `hold/watch` on fundamentals until the quality question is resolved. See `earnings-quality-screens.md` |
| Earnings quality is suspect and implied expectations are demanding | Cap at `avoid`. A low multiple is not support when the earnings base is in question |
| Capital allocation reads `value-leaking` | No `add-candidate watch`. Apply a stated quality discount in valuation and name the screens that produced the read. See `capital-allocation-record.md` |
| Capital allocation reads `destructive` | Cap at `hold/watch` or lower, and switch the valuation anchor to a no-growth or replacement basis. The reinvestment premium cannot be assumed |
| Guidance hit rate is below the threshold in `capital-allocation-record.md` | Any forecast that uses management guidance must be rebuilt on the company own historical rate per `base-rates.md`, and confidence capped at Medium |
| Reinvestment rate is high while ROIIC is below WACC and implied expectations are demanding | Cap at `avoid`. The price pays for growth that the company funding is destroying |

Upstream layers can only tighten a label, never loosen one. If an upstream
input is unavailable, say so and treat the layer as neutral rather than
supportive.

### Chain Provenance

When a conclusion depends on an upstream layer, state where that input came
from: a prior lens output with its date, a user-provided view, or an
assumption made in this run. An assumed layer cannot support a strong label.

### Label Adjudication

Chain constraints decide conflicts; they are not averaged.

- The final label names the binding constraint: the chain row, red flag, or
  evidence gap that set its ceiling. A label without a named constraint is
  incomplete.
- When layers point in different directions, apply the tighter constraint. Do
  not average scores, split the difference, or default to the middle label.
- `hold/watch` is a substantive read, not a fallback. State what remains intact,
  what is missing, and the single dated evidence that would move the label.
  `No clear signal` without those three is not a completed read.
- If the strongest support and the binding constraint cannot be reconciled on
  the available evidence, use `evidence-gap` and name the missing input.
- A label that depends on an assumed upstream layer cannot be stronger than
  `monitor closely`. Cite the provenance under `Chain Provenance`.
- Do not upgrade a label because the downside is believed to be in the price
  unless the implied-expectations read supports that claim.

### Adversarial Check

A label stronger than `hold/watch` must survive the strongest case against it. Name the
opposing case, the evidence that supports it, and why it fails, is already priced, or is
covered by a trigger. A bearish label runs the symmetric bull case. If the opposing case
cannot be answered, use `evidence-gap` or the tighter label; do not leave the strong label
in place. The process is the `Red-Team Pass` in `review-and-calibration.md`.

## Standard Output Blocks

The required blocks, their relative order, and the exact disclaimer are defined in
`skill-contract.md`. Any output with a 0-3 scorecard must additionally include:

```markdown
## Score Summary
| Dimension | Score | Evidence | Confidence | Comment |
|---|---:|---|---|---|

## Red Flags
[Risks that cannot be offset by the total score.]

## Decision Impact
[How the score changes the research label, event watch, or risk response.]

## What Would Change The View
[2-4 measurable triggers: metric, threshold, window, direction, and the layer or constraint tested.]
```

### Falsifiable Triggers

`## What Would Change The View` carries 2-4 triggers. Each trigger states:

- the metric or dated event;
- the threshold or observable condition;
- the window or date by which it can be observed;
- the direction: upgrade, downgrade, or `exit-review`;
- the layer or chain constraint it tests.

At least one trigger must test the binding constraint named in the label. Reject wording such
as `if fundamentals deteriorate` or `if the thesis changes` unless it is tied to a measurable
condition. If no trigger can be measured with the available data, use `evidence-gap` and name
the data that would make it measurable. A red-team objection can become a trigger. Do not
present a monitoring threshold as a sourced level; say which it is.

Skills that judge quality without a numeric scorecard may replace `Score Summary` with a
named read table, such as the `Setup Quality` table in `trade-plan-risk-manager`. The
other blocks stay mandatory.
