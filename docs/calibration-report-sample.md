# Calibration Report 2026Q3

Cohort: runs logged 2026-07-01 to 2026-09-30, latest row per run. 1 run(s): 1 with an outcome, 0 still open.

## Hit Rate By Stance

| Stance | Closed | right | wrong | mixed | no_move | not_observable | other | Hit rate |
|---|---|---|---|---|---|---|---|---|
| add-candidate | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| hold | 1 | 0 | 0 | 0 | 0 | 0 | 1 | — |
| trim-review | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| exit-review | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| avoid | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |

The hit rate is `right` over `right + wrong + mixed + no_move`; `not_observable` is outside the denominator, and `other` holds an outcome value that does not belong to the stance's vocabulary, such as a process outcome on a `hold` row or a directional outcome on a row read from schema 1. A rate is printed only for a group with at least 5 measurable outcomes. A row whose retired label fixed no stance, or could not be mapped at all, is listed as `unmapped`.

## Hold Process Outcomes

| Outcome | Count |
|---|---|
| unresolved | 1 |

`intact` is a process pass: no trigger fired and the binding constraint still holds. `triggered` is a process failure: a falsifiable trigger fired inside the horizon. `unresolved` means the horizon elapsed with the evidence the hold waited on still missing.

## Conviction Monotonicity

| Conviction at call | Closed | right | Measurable | Hit rate |
|---|---|---|---|---|
| high | 0 | 0 | 0 | — |
| medium | 0 | 0 | 0 | — |
| low | 0 | 0 | 0 | — |

Monotone (high >= medium >= low): **not testable**. Each level needs at least 5 measurable outcomes before the check runs.

## Evidence

| Evidence at call | Closed | right | Measurable | Hit rate |
|---|---|---|---|---|
| complete | 0 | 0 | 0 | — |
| partial | 0 | 0 | 0 | — |
| gap | 0 | 0 | 0 | — |

Gap closure: 0 of 1 reviewed run(s) logged with evidence `gap` reached `complete`.

## Contingency Outcomes

No run in this cohort waited on a dated event.

## Error Attribution

| Error source | Count |
|---|---|
| timing | 1 |

## Decay Actions

| Decay action | Count |
|---|---|
| The expected catalyst window passed with no confirming evidence | 1 |

Grouped by the exact string written on the row.

## Rule-Change Proposals

None recorded.
