# Calibration

Use this file to keep a research label honest after it is published: where the call is
recorded, when it is reviewed, how its outcome is judged, and what changes as a result.
The pre-publication gate and the red-team pass are in `review-and-calibration.md`; the
label itself is defined in `scoring-standard.md`.

The log is on by default. A run that produces a research label writes its state card
before the output is presented, and `scripts/lens_log.py` maintains the log. Every rule
below is executable: the tool enforces the closed vocabularies, the append-only file, and
the report arithmetic.

## Review Cadence

Use the shortest cadence that matches the thesis:

| Setup | Review window |
|---|---|
| Event catalyst | Pre-event, immediately post-event, and after the first revision window |
| Earnings or guidance | After results, after call transcript, and after estimate revisions settle |
| Market regime | Weekly or when liquidity, FX, rates, or positioning indicators move materially |
| Industry cycle | Monthly, quarterly, or after key demand/supply data |
| Portfolio risk | After major price moves, new disclosures, or regime changes |
| A standing label with no dated event | Quarterly, or when the named missing input arrives |

The label carries its own `horizon` in calendar days and its own `review` date. The
horizon is when the outcome is measured; the review date is when the call is re-examined.
For standardized calibration, record 1-week, 1-month, and 3-month outcomes when market data
is available, and keep the label's own horizon as the outcome window.

## Review Record

The state card is the record of the call. A review reads the card for what was decided,
the output for what was argued, and the calibration row for what happened.

| Field | Required content |
|---|---|
| Original date | `as_of` on the card |
| Scope | The question, the ticker, and the mode |
| Original label | Stance, conviction, evidence, contingency, and the short flag, as written on the label line |
| Original score | Scorecard total or axis score from the output, if the mode scored |
| Key evidence | Source-pool IDs, sources, and dates that drove the conclusion |
| Key assumption | The assumption the output named as the one that mattered most |
| Red flags | Red flags known at the time, from the output's `## Red Flags` |
| Triggers | The card's falsifiable triggers, unchanged |
| 1-week result | Price, event, data, or thesis result, recorded at review |
| 1-month result | Price, event, data, or thesis result, recorded at review |
| 3-month result | Price, event, data, or thesis result, recorded at review |
| Error source | One of the `Error Attribution` classes, written to `error_source` on the calibration row |
| Calibration action | Keep, tighten, loosen, add red flag, or revise scoring language, written to `decay_action` or `rule_change` |

## Research Log

A skill has no memory between sessions, so persistence is part of the workflow rather than
an optional extra. The log is **on by default**.

| Item | Rule |
|---|---|
| Directory | `research-log/`, gitignored. `runs/<run_id>.json` is the state card, `calibration.jsonl` holds the derived rows, `README.md` explains the layout, and a file named `disabled` turns everything off |
| Write timing | Every run that produces a label writes its state card before the output is presented |
| First creation | When the directory is created for the first time, say so in one sentence in the output |
| Skip one run | A user who says not to log this run skips that run only |
| Off switch | While `research-log/disabled` exists, every write is skipped |
| Source of truth | The card is the single source of truth. There are no per-company narrative files; `scripts/lens_log.py render <run_id>` produces a Markdown view when a human needs one |
| Privacy | The log stores the ticker, dates, question, mode, layer reads, label, bounds, triggers, source pool, core figures, and aggregate portfolio exposure (top-three weight, cluster count, largest cluster). It never stores weight detail, cost basis, account information, or personal data |
| Review trigger | After `review_due` passes, the next run on the same ticker first reads the open entries and applies `Thesis Decay` |
| Clearing | `scripts/lens_log.py init` generates `research-log/README.md`, which states that `rm -rf research-log/` clears everything |

Rules:

- Never write outside the working directory. The log root is `research-log/` under the
  working directory, or `$LENS_LOG_DIR` when it is set.
- The card is written before the output is presented, so a run that fails to write its
  card has not produced a logged call. Say so rather than presenting a logged conclusion.
- A correction that changes the label is a new run with its own card and its own
  calibration row. Do not edit an earlier card.
- When a review is requested and no card exists, say so plainly. Do not reconstruct a prior
  call from memory or from the current price. Offer to record the present call as the first
  entry instead, and state that calibration starts from this date.
- If the user does not want files written, ask them to paste the earlier output and label
  the review as unverified history.

## Calibration Log

The card is the record; calibration needs counts, and counts need one record per line.
`research-log/calibration.jsonl` holds one JSON object per line. JSONL because it appends
without rewriting and can be counted with `jq` or a few lines of Python.

`scripts/lens_log.py append <run_id>` derives the open row from the card.
`scripts/lens_log.py close <run_id> --outcome ...` appends the status change. Both are
idempotent for the same row, and neither rewrites a line that is already in the file.

### Schema 2

```json
{"schema":2,"id":"2026-12-05-NVDA-01","logged_at":"2026-12-05","ticker":"NVDA","mode":"full","label":{"stance":"hold","conviction":"medium","evidence":"partial","contingency":"standing","short":null},"horizon_days":180,"review_due":"2027-05-04","binding_constraint":"CC-13","triggers":[],"status":"open","outcome":null,"outcome_by":{"stance":null,"conviction":null,"evidence":null,"contingency":null},"error_source":null,"decay_action":null,"rule_change":null,"closed_at":null,"excess_return_pct":null,"threshold_pct":null,"benchmark":null}
```

| Field | Type | Rule |
|---|---|---|
| `schema` | int | `2`. Bump only when a field is removed or its meaning changes |
| `id` | string | The `run_id`; unique per run |
| `logged_at` | date | The card's `as_of`: the market date the call describes, not the day the run happened |
| `ticker` | string or null | Null for a regime or portfolio run |
| `mode` | enum | `quick`, `full`, `event`, `portfolio` |
| `label` | object | `stance`, `conviction`, `evidence`, `contingency`, `short`, exactly as spelled in `scoring-standard.md` |
| `horizon_days` | int | Required. Days from `logged_at` to the outcome measurement |
| `review_due` | date | The next review date from the label |
| `binding_constraint` | string | The chain row, red flag, or evidence gap that set the tightest bound |
| `triggers` | array | The card's falsifiable triggers, unchanged |
| `status` | enum | `open`, `reviewed` |
| `outcome` | enum or null | The stance result. See `Outcome` below |
| `outcome_by` | object | `stance`, `conviction`, `evidence`, `contingency`: the per-dimension result at review. See `Outcome` below |
| `error_source` | enum or null | One of the `Error Attribution` classes, kebab-case |
| `decay_action` | string or null | The `Thesis Decay` row applied, if any |
| `rule_change` | string or null | The rule, threshold, or red flag changed as a result; null if none |
| `closed_at` | date or null | The date the review closed the run |
| `excess_return_pct` | number or null | Benchmark-relative return over the horizon |
| `threshold_pct` | number or null | The threshold declared before the horizon elapsed |
| `benchmark` | string or null | The benchmark the excess return is measured against |

### What changed from schema 1

| Schema 1 | Schema 2 | Why |
|---|---|---|
| `label` as a string | `label` as an object | The four-dimension label replaced the single ladder. See `label-migration.md` |
| `horizon_days` optional | required | The stance outcome is judged inside the label's own horizon |
| no `outcome_by` | `outcome_by` added | Conviction, evidence, and contingency are calibrated per dimension |
| `outcome` | `outcome`, unchanged | It stays the stance result |
| `error_source`, `decay_action`, `rule_change` | unchanged | Same meaning |
| `score`, `score_max`, `confidence` | removed | The card carries no scorecard total, and `confidence` as an output field was retired in favour of `conviction` |
| `scope`, `skill` | replaced by `mode` and `ticker` | The card carries a mode and a ticker, not one producing skill or a narrative-file scope |
| `key_assumption`, `invalidation` | replaced by `triggers` | The card carries 2-4 falsifiable triggers rather than one assumption and one invalidation |
| `red_flags` | removed | Red flags live in the output, not in the card |
| `realized_return_pct`, `benchmark_return_pct` | replaced by `excess_return_pct`, `threshold_pct`, `benchmark` | The stance outcome is judged on benchmark-relative return against a declared threshold |
| no close date | `closed_at` added | The evidence gap-closure rate reports how long a gap took to close |

Schema-1 rows stay readable. When the log is read, a row whose `label` is a string is mapped
through the retired-label table in `label-migration.md` and the original string is kept in
`label_raw`. A string that the table does not cover leaves `label` null and is still kept in
`label_raw`; the report lists such a row as `unmapped` instead of guessing a stance. Every
other field of a schema-1 row is read as written, including the fields schema 2 no longer
writes.

### Outcome

The stance outcome depends on whether the stance has a direction.

A **directional stance** is `add-candidate`, `trim-review`, `exit-review`, `avoid`, or any
label carrying `short-candidate`. Its outcome is judged on benchmark-relative return `E`
over the label's own `horizon_days`, against a threshold `T` in percentage points that was
declared before the horizon elapsed. Both are recorded on the close row.

| Outcome | Meaning |
|---|---|
| `right` | `E` reached the stance's direction by at least `T`: `E >= +T` for `add-candidate`, `E <= -T` for a negative stance |
| `wrong` | `E` reached the opposite direction by at least `T` |
| `no_move` | `|E| < T`: neither direction reached the threshold |
| `mixed` | The call split: the direction was reached inside the horizon but not at the horizon date, or the mechanism was confirmed while the return stayed inside `T`. The review names which |
| `not_observable` | The reference class could not be measured: no benchmark, no usable price series, the horizon has not elapsed, or the name stopped trading |

`hold` has no direction, so its outcome is a process result:

| Outcome | Meaning |
|---|---|
| `intact` | Process pass. No falsifiable trigger fired inside the horizon, the binding constraint was not lifted, and no evidence gap widened |
| `triggered` | Process failure. At least one falsifiable trigger fired inside the horizon, so the label was stale and should have been reclassified. The review names the trigger and its direction |
| `unresolved` | The horizon elapsed with the evidence the hold was waiting on still missing: the gap did not close, the dated event did not arrive, or the outcome could not be measured. It counts against the evidence dimension and the review cadence, not against the stance |

`outcome_by` carries the per-dimension results at review:

| Key | Values | Meaning |
|---|---|---|
| `stance` | the same value as `outcome` | Kept so the four dimensions read uniformly |
| `conviction` | `high`, `medium`, `low` | Conviction at review. A single row stores only what the review saw; the cross-period hit rate is computed across rows |
| `evidence` | `complete`, `partial`, `gap` | Evidence at review. The gap-closure rate reads this |
| `contingency` | `event-held`, `event-moved`, `event-missed`, `event-pending` | Only on a label with contingency `event-dated`: `event-held` means the awaited event arrived and the stance held, `event-moved` that it arrived and moved the stance, `event-missed` that it did not arrive inside the horizon, and `event-pending` that the event date is still ahead |

Rules:

- One line per state change, not per review session. The latest line for an `id` is the
  current state; earlier lines are the history.
- Append only. Never edit or delete a line; a correction is a new line with the same `id`.
- `outcome` and `error_source` are set only when the horizon has elapsed and the reference
  class is measurable. `not_observable` is a legitimate outcome, not a gap to fill in later.
- A label change is recorded by the `label` field on the new line, with `rule_change` or
  `decay_action` naming why.
- `decay_action` and `rule_change` are free text and are counted by their exact string, so
  write the same wording when the same action repeats.
- If the file does not exist and the log is off, do not create it; output the JSON lines in
  the response instead and say they were not persisted.

## Quarterly Calibration Report

Once a quarter, aggregate the log instead of re-reading it:

```bash
python3 scripts/lens_log.py report --quarter 2026Q4
```

The report is a cohort report: it covers runs whose `logged_at` falls in the quarter, using
the latest row per run. A quarter with no rows prints one line and exits 0. The report has
these sections and no more:

1. **Hit rate by stance.** For each stance, the count with an outcome, the counts of
   `right`, `wrong`, `mixed`, `no_move`, `not_observable`, and any outcome value that does
   not belong to that stance's vocabulary, and the hit rate. The hit rate is `right` over
   `right + wrong + mixed + no_move`; `not_observable` is outside the denominator. A rate is
   printed only for a group with at least five measurable outcomes; below that the report
   shows counts.
2. **Hold process outcomes.** The distribution of `intact`, `triggered`, and `unresolved`.
3. **Conviction monotonicity.** Hit rate by conviction at call, and whether it is monotone
   (`high >= medium >= low`). The check runs only when every level has at least five
   measurable outcomes; otherwise it reports `not testable`.
4. **Evidence.** Hit rate by evidence at call, and the gap-closure rate: the share of
   reviewed runs logged with evidence `gap` that reached `complete`, with the median days
   from the call to the close.
5. **Contingency outcomes.** For runs with contingency `event-dated`, the distribution of
   `outcome_by.contingency`.
6. **Error attribution.** Counts by `error_source`, and the number of runs with an outcome
   that carry none. A single error type dominating one mode is a rule problem in that
   skill, not bad luck.
7. **Decay actions.** Counts by `decay_action`.
8. **Rule-change proposals.** Each `rule_change` with the number of runs that carry it. A
   change backed by fewer than three comparable runs is recorded as a watch item, not a
   change.

Gate performance is read from the report rather than printed as its own section: a label
capped by a gate that turned out right is a gate working, and an uncapped label that turned
out wrong is a gate that should have fired. List both with the binding constraint named,
and track false negatives beside false positives.

Then apply the `Calibration Rules` below to the proposals. The report itself is a research
artifact: it is not persisted outside `research-log/` unless the user asks.

## Worked Example: The Chain Case

`examples/data/chain-nvda-calibration.jsonl` holds the two rows the full-chain case
produces, so the loop can be read end to end without a private log. The rows are the
tool's output, not a hand-written file:

```bash
# a scratch log: the card as a run, then the open row and the review
mkdir -p tmp/calibration/runs
cp examples/data/chain-nvda-state.json tmp/calibration/runs/chain-nvda-20260827.json
LENS_LOG_DIR=tmp/calibration python3 scripts/lens_log.py append chain-nvda-20260827
LENS_LOG_DIR=tmp/calibration python3 scripts/lens_log.py close chain-nvda-20260827 \
  --outcome unresolved --outcome-by stance=unresolved,conviction=low,evidence=gap \
  --error-source timing \
  --decay-action "The expected catalyst window passed with no confirming evidence" \
  --closed-at 2026-12-06
cp tmp/calibration/calibration.jsonl examples/data/chain-nvda-calibration.jsonl

# the quarterly report from those rows
mkdir -p tmp/calibration-report
cp examples/data/chain-nvda-calibration.jsonl tmp/calibration-report/calibration.jsonl
LENS_LOG_DIR=tmp/calibration-report python3 scripts/lens_log.py report --quarter 2026Q3 \
  > docs/calibration-report-sample.md
```

The open row is derived from the card: `logged_at` 2026-08-27, stance `hold`, conviction
`low`, evidence `gap`, contingency `standing`, a 90-day horizon, review due 2026-11-25, the
binding constraint `RED-FLAG:earnings-quality`, and the card's three triggers unchanged.

The reviewed row records the review of 2026-12-06, after the horizon ended on 2026-11-25.
The filings it reports were read from the submissions index retrieved that morning:

- The first and third triggers are not testable. Both are measured in the Form 10-Q for
  the quarter ending 2026-10-25, and that 10-Q had not been filed.
- The second trigger's window ran through 2026-11-25. The index shows four Forms 8-K inside
  it, carrying Items 8.01, 5.02, 2.02, and 5.02, with 9.01 exhibits on the last three; none
  carries Item 4.02, and no Form 12b-25 was filed inside the window. A Form 12b-25, an
  `NT 10-Q`, was filed on 2026-12-04, after the window and after the horizon. No feed in the
  registry reads a filing document, so the reason for the late filing was not read and
  whether it confirms an accounting-quality problem is not established. The figures
  furnished in the Form 8-K of 2026-11-17 were not read either, so the third condition, a
  material write-down, was not tested.
- The outcome is `unresolved`: the horizon elapsed with the evidence the hold waited on
  still missing, and no trigger fired inside the horizon. It is not `intact`, which would
  claim a process pass, and not `triggered`, which requires a trigger inside the horizon.
- The late filing does not validate the label. It says a report would be late, not that
  the reported base was wrong. The horizon elapsed with no update, so the label is not an
  input to a new call until the name is re-run; the next call reads the notice and the
  furnished results, re-runs the red-flag overrides, and re-runs the quality screens.
- `outcome_by` records conviction `low` and evidence `gap`. The decay row asks for one
  step down and `low` is the floor; the gap did not close. Contingency stays null because
  the label is `standing`.
- `error_source` is `timing`: the card expected the 10-Q on or about 2026-11-18, and it
  did not arrive by the horizon end. `rule_change` is null: one run is an anecdote, and
  the decay table already tells the next run what to do with a red flag that appears
  after the original date.
- The case's price path is illustrative, so there is no return-based outcome;
  `excess_return_pct`, `threshold_pct`, and `benchmark` are null, as they are on any
  `hold`.

`docs/calibration-report-sample.md` is the report for 2026Q3, the quarter of `logged_at`.
A report for 2026Q4 prints one line, because the run was logged in Q3 and reviewed in Q4.
One run is not a calibration: the report prints counts and no rates.

## Thesis Decay

A thesis has a shelf life. Conviction recorded at the original date is not conviction
today, because the evidence behind it aged while the unverified assumptions stayed
unverified. Without an explicit decay rule, a stale call keeps its original label
indefinitely, which is the most common way a research framework quietly stops working.

Apply this at every review, and whenever an open log entry is reused as an input. After
`review_due` passes, the next run on the same ticker reads its open entries and applies this
table before it writes anything.

| Condition at review | Effect on the earlier label |
|---|---|
| `review_due` passed with no review | Conviction down one step (G5: one adjacent position on one named dimension) |
| A downgrade trigger fired | Follow the trigger's direction: the stance moves one step in that direction, and a move out of `hold` needs a named kill condition or a confirmed red flag (G4); otherwise conviction down one step |
| An evidence gap did not close | Evidence is not upgraded, and the gap is named again |
| The horizon elapsed with no update | The run is `expired`: the log reports it, and the label may not be reused as an input until it is re-run |
| The expected catalyst window passed with no confirming evidence | Conviction down one step, and record a timing error candidate |
| Two consecutive review windows with no new primary evidence | Conviction `≤ low`; G1 then makes the stance something other than `add-candidate` |
| The key assumption is still unverified after the period in which it should have been observable | Evidence `gap`, conviction `low`, and a stance other than `add-candidate` (G2) |
| Price moved materially toward the thesis while fundamental evidence did not follow | Reduce, do not raise, conviction. Price is not confirmation |
| The price now implies a more demanding assumption than at the original date | Re-solve the implied variable. A thesis that was undemanding at entry can become demanding without any news |
| A new reporting period is available and the quality screens were not re-run | Treat the earnings-quality read as expired and re-compute before reusing the label |
| Price moved materially against the thesis with no new information | Hold the label but re-check the invalidation condition; do not widen it |
| A new red flag appeared after the original date | Re-run the red-flag overrides in `scoring-standard.md` before reusing the label |
| The regime layer behind the call is more than one review window old | Treat regime as neutral rather than supportive |

Rules:

- Decay is automatic. A label that has not been reconfirmed is not intact by default.
- Never re-derive conviction from the current price. Confirmation must come from the
  evidence the original thesis named.
- An open log entry older than its own review window cannot serve as a Tier 1 input to a
  new call. Cite it as a dated prior view and refresh the inputs that matter.
- Record the decay action on the close row so the review history shows when conviction was
  reduced and why.

## Error Attribution

`error_source` is a closed enum of thirteen values:

- `fundamental`: revenue, margin, cash flow, balance sheet, or competitive thesis was wrong.
- `valuation`: the business view was right, but the expected multiple or margin of safety
  was wrong.
- `implied-expectation`: the thesis was correct but the price already contained it, so
  being right produced no return. See `implied-expectations.md`.
- `earnings-quality`: the reported base was overstated, so the multiple was measured
  against a number that did not repeat. See `earnings-quality-screens.md`.
- `capital-allocation`: the operating thesis held, but reinvestment, acquisitions, buyback
  timing, or issuance moved value away from shareholders. See
  `capital-allocation-record.md`.
- `timing`: direction was right, but the catalyst or market window was too early or too
  late.
- `market-regime`: liquidity, rates, FX, volatility, or positioning dominated the thesis.
- `data-quality`: the source was stale, incomplete, secondary, or misread.
- `event-pricing`: the event mattered but was already priced, crowded, or had a poor
  implied-move setup.
- `portfolio-correlation`: names were more correlated in stress than the research assumed.
- `base-rate`: the reference class was wrong, too small, or overridden by case detail. See
  `base-rates.md`.
- `credit-funding`: the equity thesis was reasonable but a maturity, covenant, or
  issuance-window constraint decided the outcome.
- `decay`: the conclusion was correct at the original date but was reused after its
  evidence had aged.

The post-trade review in `trade-plan-risk-manager/references/post-trade-review.md` uses
seven coarser categories. They map onto the thirteen as follows; the finer class is the one
the evidence names, and nothing is dropped:

| Post-trade category | Calibration `error_source` |
|---|---|
| Thesis error | `fundamental`, `valuation`, `implied-expectation`, `earnings-quality`, `capital-allocation`, `base-rate`, or `credit-funding`. Use `fundamental` when the operating thesis itself was wrong and no finer class applies |
| Timing error | `timing` |
| Risk framing error | `portfolio-correlation` when concentration or hidden overlap exceeded the plan; `market-regime` when gap, volatility, or liquidity in the environment exceeded it |
| Execution error | None of the thirteen. Record `error_source` null and name the deviation in `rule_change` |
| Data-quality error | `data-quality` |
| Regime error | `market-regime` |
| Catalyst error | `event-pricing` |

`decay` has no post-trade counterpart: it comes from the `Thesis Decay` pass, not from a
trade review. A result that fits none of the thirteen is recorded with `error_source` null
and the missing record named; do not force it into the nearest class.

## Calibration Rules

- Do not change a scorecard because of one noisy outcome.
- Tighten a rule when the same failure repeats across comparable cases.
- Add a red flag when a risk repeatedly overrides high total scores.
- Lower conviction standards when evidence gaps were visible at the original date.
- Keep useful false negatives visible; missed opportunities can reveal overly strict gates.
- A rule change is recorded on the row that produced it and proposed in the quarterly
  report. A change backed by fewer than three comparable runs stays a watch item.

## Output Template

```markdown
## Review Summary
[Original label, result, and whether the thesis was right for the right reason.]

## Outcome Table
| Horizon | Result | Evidence | Read-Through |
|---|---|---|---|

## Error Attribution
[Primary and secondary error source.]

## Calibration Action
[Keep, tighten, loosen, add red flag, or revise scoring language.]
```
