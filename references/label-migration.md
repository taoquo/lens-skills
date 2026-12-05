# Label Migration

lens v0.15 replaced the nine-label ladder with a four-dimension label. This file, `CHANGELOG.md`, and `docs/verification.md` are the only places where a retired label may be written. Use this table to read an output, a log entry, or an example written before v0.15. New output never uses a retired label.

## Retired Labels

| Retired label | Read it as |
|---|---|
| `high-priority watch` | `add-candidate` with conviction `high` |
| `add-candidate watch` | `add-candidate` with conviction `medium` |
| `hold/watch` | `hold` |
| `monitor closely` | Any stance with conviction `low`. "Capped at `monitor closely`" is `conviction ≤ low`, which G1 turns into `stance ≠ add-candidate` |
| `event watch` | `hold` with contingency `event-dated` |
| `trim-review` | `trim-review`, unchanged |
| `exit-review` | `exit-review`, unchanged |
| `avoid` | `avoid`, unchanged |
| `evidence-gap` | Any stance with conviction `low` and evidence `gap` |
| `short candidate` as a domain read | Stance `avoid` or `exit-review` with the `short-candidate` flag |

A retired label carries no horizon, no review date, and no binding constraint. When one is read into a v0.15 run, the run supplies those three from its own evidence; it does not treat the old label as evidence of anything else.

## Retired Terms

| Retired term | Replacement |
|---|---|
| action label, action-style label | action stance |
| Label Ladder, the two ladders | The stance scale, plus the ordered values of conviction and evidence |
| Confidence as an output field | conviction. The `Confidence And Limits` block stays, and explains what bounds conviction |
| "one step" on a ladder | One adjacent position on one named dimension, per G5 |

## Reading Old Material

- A calibration line written under schema 1 keeps its `label` string. The log tool maps it through this table when it reads the line.
- The v0.9 and v0.13 examples are replaced in v0.17. Until then they are read through this table, and their version labels do not match `VERSION`.
- A chain constraint quoted from v0.14 by its wording keeps its meaning. The wording is the same in the CC table of `scoring-standard.md`; only the numbering is new.
- A domain read quoted from v0.14 keeps its name unless `scoring-standard.md` lists a replacement. The trade-plan reads `plan violated`, `thesis intact`, `thesis impaired`, and `thesis broken` moved: the first to the post-trade review, the other three to the catalyst post-event read.
