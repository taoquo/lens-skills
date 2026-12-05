# Scoring Standard

Use this standard across lens skills whenever a score, scorecard, rating, domain read, or research label is used. Timestamps, freshness grades, provenance, evidence tiers, and user-input handling live in `data-discipline.md`; load it alongside this file.

Any probability, likelihood word, or scenario weight must satisfy `base-rates.md` first. Any valuation that carries a conclusion must state what the price implies, per `implied-expectations.md`. Any conclusion resting on reported earnings must pass `earnings-quality-screens.md`; any conclusion that credits reinvestment or management plans must pass `capital-allocation-record.md`.

## Purpose

Scores are research heuristics, not a trading system, a buy/sell signal, a target weight, or a substitute for evidence. They decide which item deserves more research, which risk overrides the average, which gap limits conviction, and which label the data can carry. Never use them for position size, personal allocation, or mechanical execution.

## Score Direction

On a 0 to 3 scorecard, 3 is strong, attractive, safer, or clearly supportive; 2 is usable or moderately supportive; 1 is weak, mixed, or needs monitoring; 0 is unproven, unavailable, or high risk. For risk dimensions a high score always means lower pressure or better controlled risk. The market-regime `+1 / 0 / -1 / -2` model is an environment-pressure score, separate from 0 to 3 scorecards, and is never added to company, catalyst, industry, or portfolio totals.

## Research Label

A label has four dimensions and one optional flag, each with its own ordered values. There is no single ladder.

| Dimension | Values, strongest first |
|---|---|
| stance | `add-candidate` > `hold` > `trim-review` > `exit-review` > `avoid` |
| conviction | `high` > `medium` > `low` |
| evidence | `complete` > `partial` > `gap` |
| contingency | `standing` / `event-dated` |
| short (optional) | `short-candidate` |

Stance is the position taken toward holding the name. Conviction is how strongly the evidence supports it. Evidence is how complete the layers and decisive figures behind it are. Contingency says whether it waits on a dated event. The short flag is present only when the short-feasibility record is complete.

`stance ≤ X` means X and every value to its right: `stance ≤ hold` is `hold`, `trim-review`, `exit-review`, or `avoid`.

Write the label on one line with its three companions:

```text
<stance> · conviction <high|medium|low> · evidence <complete|partial|gap> · <standing|event-dated>[ · event <name> on <YYYY-MM-DD>][ · short-candidate]
  | horizon <N>d | review <YYYY-MM-DD> | binding constraint: <rule ID or test>
```

`horizon` is calendar days. The binding constraint is the chain row, red flag, or evidence gap that set the tightest bound. Example:

```text
hold · conviction medium · evidence partial · standing | horizon 180d | review 2027-02-23 | binding constraint: CC-13
```

An **action stance** is `add-candidate`, `trim-review`, `exit-review`, or `avoid`, or the `short-candidate` flag. `hold` is the only non-action stance. A label never prescribes buying, selling, or allocation.

### Label Grammar

These are hard constraints, and the output validator checks each one.

| ID | Rule |
|---|---|
| G1 | `add-candidate` requires conviction `medium` or `high` and evidence other than `gap` |
| G2 | Evidence `gap` requires conviction `low` and a stance other than `add-candidate`. A negative stance is allowed only when the gap is not in what that stance rests on; otherwise the stance is `hold` |
| G3 | `short-candidate` requires conviction `medium` or `high`, evidence other than `gap`, a short-feasibility record (borrow, float, crowding, dated catalyst), and stance `avoid` or `exit-review` |
| G4 | Moving from `hold` to `trim-review`, `exit-review`, or `avoid` is a reclassification, not a step. It needs a named kill condition or a confirmed red flag |
| G5 | "One step" means one adjacent position on one named dimension. Steps on different dimensions are not comparable |
| G6 | Contingency `event-dated` requires the event and its date on the label line, `review` on the event date or the first trading day after it, and the stance before the event treated as provisional |
| G7 | One output carries one label. A multi-skill run still ends with one |

### Bounds

- A bound is a ceiling on one dimension: `stance ≤ X`, `conviction ≤ Y`, `evidence ≤ Z`, `stance ≠ add-candidate`, or `contingency = event-dated`.
- An upstream layer can only add a bound, never remove one. Each dimension takes its tightest bound. Bounds are never averaged, traded off, or cancelled.
- A bound on stance does not change conviction, and the reverse.
- A missing upstream layer is `Unavailable`, not neutral: it contributes `evidence = gap`, and G2 then sets conviction to `low`. A skipped layer is not evidence.
- State where an upstream input came from: a prior lens output with its date, a user-provided view, or an assumption made in this run. An assumed layer is CC-21.

### Domain Reads And Their Effects

A domain read describes one layer. It is not a label: it produces bounds, and the label is the result of all bounds together.

| Layer | Domain read | Effect |
|---|---|---|
| Market regime | `risk-on recovery`, `balanced`, `volatile bottoming`, `late-cycle melt-up risk`, `supportive`, `neutral`, `fragile`, `de-risking` | `fragile`, `de-risking`: CC-01. Easy but crowded: CC-02. Others: no bound |
| Sector / industry | `improving`, `resilient`, `cyclical recovery`, `late-cycle`, `crowded`, `pressured`, `structurally challenged` | First three: no bound, and none can raise stance above `hold` by itself. `late-cycle`: `conviction ≤ medium` for cycle-sensitive names. `crowded`: `stance ≠ add-candidate` without a price gate. `pressured`: `stance ≤ hold`. `structurally challenged`: CC-03 |
| Company | Rating `A`, `B`, `C`, `D`; `attractive`, `reasonable`, `rich` | `A` or `B` with `attractive`: may support `add-candidate`, subject to every other bound. `reasonable`: no bound. `rich`: CC-04. `C`: `stance ≤ hold`. `D`: `stance = avoid` |
| Valuation | `undemanding`, `reasonable`, `demanding`, `priced for perfection`, `not solvable` | `undemanding`: may support `add-candidate` only if the quality and evidence gates also pass. `reasonable`: no bound. `demanding`: cannot raise stance. `priced for perfection`: CC-11. `not solvable`: valuation evidence `gap`; not a reason for any action stance |
| Earnings quality | `Clean`, `Watch`, `Suspected quality problem`, `Quality failure` | `Clean`: no bound. `Watch`: `conviction ≤ medium`, and `stance ≠ add-candidate` when expectations are demanding. `Suspected quality problem`: `stance ≤ hold`. `Quality failure`: `stance = avoid`, or `hold` with evidence `gap` |
| Capital allocation | `disciplined`, `adequate`, `value-leaking`, `destructive` | `disciplined`: no bound. `adequate`: reinvestment credited at WACC, and `conviction ≤ medium` for a forecast built on management plans. `value-leaking`: CC-17. `destructive`: CC-18 |
| Catalyst | `priority catalyst`, `watchlist only`, `likely noise`; type `hard catalyst`, `soft catalyst`, `narrative catalyst`, `noise` | A `priority catalyst` must be a `hard catalyst` and may support `add-candidate`. `soft catalyst`: `contingency = event-dated`. `narrative catalyst`: `conviction ≤ low`. `noise`, `likely noise`: no basis for a stance. `watchlist only`: cannot support an action stance |
| Post-event | `strengthened`, `neutral`, `delayed`, `impaired`, `broken`, `crowded unwind`, `inconclusive` | `strengthened`: conviction up one step, inside every bound. `neutral`: unchanged. `delayed`: unchanged, `contingency = event-dated`. `impaired`, `crowded unwind`: `stance ≤ trim-review`. `broken`: `stance ≤ exit-review`. `inconclusive`: `evidence = partial` |
| Portfolio | `risk-concentrated`, `balanced` | Not a name-level label. `risk-concentrated`: at least one name `stance ≤ trim-review` (or `exit-review`), driver named. `balanced`: no bound |
| Trade plan | `tradable setup`, `conditional setup`, `risk too high` | `tradable setup` requires the upstream stance to be `add-candidate`; otherwise `conditional setup`. `risk too high`: `stance = avoid` |
| Short / relative value | `short candidate`, `short watch`, `crowded short`, `not shortable`, `avoid only` | `short candidate`: stance `avoid` or `exit-review` plus `short-candidate` (G3). Others: `stance = avoid`, no flag |

### Chain Constraints

These constraints are binding. Each names the upstream evidence that bounds the downstream label.

| ID | Upstream condition | Bound |
|---|---|---|
| CC-01 | Regime is `fragile` or `de-risking`, or shows acute funding or FX stress | High-beta, long-duration, leveraged, low-liquidity, or crowded names: `stance ≤ hold` and `conviction ≤ low`, unless a name-specific offsetting catalyst is dated and sourced |
| CC-02 | Regime is easy but crowded | `add-candidate` requires a valuation or price gate, not momentum |
| CC-03 | The industry is structurally challenged or oversupplied | `stance ≤ hold` on industry exposure. A stronger stance must rest on company evidence independent of the industry trend |
| CC-04 | Company valuation is rich against the fair value range | `stance ≠ add-candidate`; use `hold` or `trim-review` |
| CC-05 | The catalyst is fully priced, crowded, or has a demanding implied move | That catalyst cannot support `add-candidate`; `contingency = event-dated` |
| CC-06 | The portfolio already holds the same risk driver at high concentration | A new name in the same cluster: `stance ≠ add-candidate`, overlap stated, and `conviction ≤ low` or `evidence = gap` |
| CC-07 | Any required layer is `gap` | `evidence = gap`; a constructive stance has `conviction = low`; name the missing evidence |
| CC-08 | A maturity, covenant test, or cash-runway limit falls inside the horizon | `conviction ≤ low` until the funding path is sourced. See `credit-and-cross-asset.md` |
| CC-09 | Credit is weakening while the equity holds | Red flag; `conviction ≤ medium`; name the divergence |
| CC-10 | A probability is stated without a reference class | Replace the number with directional language; `conviction ≤ medium` |
| CC-11 | Implied expectations are demanding or priced for perfection | Valuation cannot support `add-candidate`; state the assumption the price requires. See `implied-expectations.md` |
| CC-12 | Two or fewer of the four valuation tests are Full | Valuation evidence `partial`; valuation cannot raise stance; name the tests that did not run |
| CC-13 | The rate-adjusted test (T2) is `Partial` or `Missing` | Valuation evidence `partial`; every low-multiple statement is `history-relative only`; the valuation level cannot be the reason for `add-candidate` or `trim-review` |
| CC-14 | A multiple sits on unverified, peak-cycle, or trough-cycle earnings | The word cheap is not used on unverified or peak-cycle earnings, and the word expensive is not used on unverified or trough-cycle earnings; valuation cannot raise stance |
| CC-15 | Earnings quality shows four or more screen breaches | `stance ≤ hold` on fundamentals until the quality question is resolved. See `earnings-quality-screens.md` |
| CC-16 | Earnings quality is suspect and implied expectations are demanding | `stance = avoid` |
| CC-17 | Capital allocation reads `value-leaking` | `stance ≠ add-candidate`; apply a stated quality discount in valuation and name the screens that produced the read. See `capital-allocation-record.md` |
| CC-18 | Capital allocation reads `destructive` | `stance ≤ hold`; the valuation anchor switches to a no-growth or replacement basis; no reinvestment premium |
| CC-19 | Guidance hit rate is below the threshold in `capital-allocation-record.md` | Any forecast that uses guidance is rebuilt on the company's own historical hit rate per `base-rates.md`; `conviction ≤ medium` |
| CC-20 | Reinvestment rate is high, ROIIC is below WACC, and implied expectations are demanding | `stance = avoid` |
| CC-21 | The label depends on an assumed upstream layer | `conviction ≤ low`; cite the provenance |

### Adjudication

- The label names its binding constraint: the chain row, red flag, or evidence gap that set the tightest bound. A label without one is incomplete.
- When layers point in different directions, take the tighter bound on each dimension. Do not average scores, split the difference, or default to the middle.
- `hold` is a substantive read: state what remains intact, what is missing, and the single dated evidence that would move the label.
- If the strongest support and the binding constraint cannot be reconciled on the available evidence, set evidence to `gap` and name the missing input.
- Do not raise a stance because the downside is believed to be in the price unless the implied-expectations read supports that claim.

### Red-Team Trigger

A label runs the `Red-Team Pass` in `review-and-calibration.md` when the stance is anything other than `hold`, when contingency is `event-dated`, or when `short-candidate` is present. The pass names the strongest opposing case, the evidence for it, and why it fails, is already priced, or is covered by a trigger. A negative stance runs the symmetric bull case. If the opposing case cannot be answered, tighten the label or set evidence to `gap`. Thesis decay and calibration outcome are defined in `calibration.md`.

## Conviction And Data Quality

| Conviction | Requirements |
|---|---|
| `high` | Fresh, dated evidence from primary or reputable sources; no unresolved conflict; conclusion gates passed |
| `medium` | Evidence is usable but partly stale, proxy-based, secondary, or incomplete |
| `low` | Evidence is stale, unavailable, mostly secondary, internally conflicting, or missing a key gate |

`Fresh` Tier 1 or Tier 2 data carries full weight. `Fresh` Tier 3 data is usable but never the sole basis for a decisive conclusion. `Lagged` data carries full weight for a structural read and none for a current-condition read. `Stale` data carries half weight, bounds conviction at `medium`, and rules out precise level language. `Undated` data is not scored. `Unavailable` data, a wrong unit, or a quantity-scale anomaly is excluded or marked proxy only. Missing data is never bullish or bearish by itself; it is a limit on conviction and evidence.

## Red Flag Overrides

Red flags cannot be averaged away by a high total score. State each one in `Red Flags` with a status (confirmed, suspected, or watch), tighten the label if needed, and name the evidence that would clear it. The families are: funding or liquidity stress; an unverified price, market cap, filing, event date, or core metric behind a price-sensitive conclusion; governance, accounting, dilution, related-party, pledge, or disclosure risk; balance-sheet survival or refinancing inside the horizon; timing or impact uncertainty on a catalyst that carries conviction; crowding or an implied move that already prices the event; concentration or hidden factor overlap that dominates the name; industry data with the wrong unit, period, or scale; earnings that do not reconcile to cash flow across several periods; an implied valuation assumption with no precedent in the company or industry record; and incremental return on invested capital below WACC while reinvestment spending expands.

## Cross-Module Decision Chain

```text
Market Regime -> Sector / Industry -> Company Quality And Valuation -> Catalyst / Timing -> Portfolio Role And Risk -> Research Label
```

The chain keeps one attractive score from overpowering the decision context. The research desk modes in `skill-routing.md` select how much of it to run; they do not change the constraints.

## Standard Output Blocks

The required blocks, their order, and the exact disclaimer are defined in `skill-contract.md`. Any output whose read rests on a 0-3 scorecard also carries `## Score Summary` with the columns `Dimension | Score | Evidence | Conviction | Comment`. A skill that judges quality without a numeric scorecard may replace it with a named read table, such as `Setup Quality` in `trade-plan-risk-manager`. A second 0-3 table that records process, not the read, does not require a second `## Score Summary`.

`## What Would Change The View` carries 2-4 triggers. Each states the metric or dated event, the threshold, the window or date, the direction (`upgrade`, `downgrade`, or `exit-review`), and the layer or constraint it tests; at least one tests the binding constraint. Wording such as `if fundamentals deteriorate` is rejected unless it is tied to a measurable condition. If nothing can be measured with the available data, set evidence to `gap` and name the data that would make it measurable.
