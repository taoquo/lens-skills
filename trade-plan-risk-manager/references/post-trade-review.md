# Post-Trade Review

Use this file to review completed or active trades against the original plan. The goal is process calibration, not blame or hindsight storytelling.

## Required Inputs

Ask for or reconstruct only what is available:

- Original thesis and date.
- Planned entry, invalidation, review triggers, and time horizon.
- Actual entry, exit or current status, and major decision timestamps.
- Market regime, sector move, catalyst outcome, and company news during the holding window.
- User notes or stated reason for deviations, if provided.

## Error Attribution

Use exactly these seven categories. A result that fits none of them is recorded as
unattributed, with the missing record named; do not force it into the nearest one.

| Error type | Meaning |
|---|---|
| Thesis error | The core research driver was wrong or unsupported |
| Timing error | The thesis may be right, but entry/review window was poor |
| Risk framing error | Gap, volatility, liquidity, or concentration risk exceeded plan assumptions |
| Execution error | Actual behavior deviated from the plan without new evidence |
| Data-quality error | The decision used stale, missing, or wrong data |
| Regime error | Market environment changed or was misread |
| Catalyst error | Event probability, timing, or expectation gap was misjudged |

## Process Score

`Process Score` measures process, not outcome. It uses the 0 to 3 direction in
`../../references/scoring-standard.md`, where 3 is strong and 0 is unproven or
unavailable. The anchors below are lens defaults and are pending review:

| Score | Anchor |
|---:|---|
| 3 | Followed as written, with dated evidence in the record |
| 2 | Followed, with a minor deviation that the record names |
| 1 | Followed loosely, or the record is incomplete |
| 0 | Not followed, or the record cannot show what happened |

| Dimension | What it measures |
|---|---|
| Plan adherence | Entry, invalidation, review, and time-stop rules were followed as written |
| Evidence discipline | Each decision used dated evidence at the tier the plan required |
| Risk framing | Risk units, gap risk, and liquidity were stated before entry and stayed inside the plan |
| Trigger discipline | Entry and exit decisions followed the written triggers rather than discretion |
| Review cadence | The review points and the time stop were reached on the stated dates |
| Attribution honesty | The result was attributed to the evidence rather than to hindsight |

The `Process Score` has no total, produces no read, and produces no label: the
attribution comes from the error table above. A losing trade with a high process
score is a good process, and a winning trade with a low one is not. It is a process
record inside the post-trade block, so `## Setup Quality` stays this skill's named
substitute for `## Score Summary`.

## Review Output

Include this block only in `post-trade-review` mode.

```markdown
## Post-Trade Review
| Item | Planned | Actual | Difference | Attribution |
|---|---|---|---|---|

## Process Score
| Dimension | Score | Evidence | Rule Update |
|---|---:|---|---|

## Rule Updates
[1-3 concrete rules to improve the next plan.]
```

## Rule Update Discipline

Good rule updates are specific and testable:

- "Do not hold the same risk unit through earnings unless implied move and downside scenario are reviewed."
- "Downgrade to conditional setup when current price is stale."
- "Bind the time stop to a dated review point; when the event calendar is not verified, cap at `conditional setup` and state that no time stop can be set yet."

Avoid vague updates such as "be more careful" or "trust conviction."
