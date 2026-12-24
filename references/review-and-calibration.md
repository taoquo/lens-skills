# Review And Calibration

Use this file to review a draft before publication. Review turns a research framework into
a learning loop: it should identify whether the original conclusion was right for the right
reason, right for the wrong reason, early, late, or wrong.

This process is for research calibration only. It does not create a mechanical trading
system.

## Purpose

The pre-publication gate below is the content check that `scripts/validate_skills.py`
cannot make. It runs before an output is presented as complete, and it is separate from the
calibration loop that follows publication.

## Separation Of Duties

The review gate is only independent if the role that judges is not the role that wrote the
draft. Run the following as distinct passes, even when one model performs all of them.

| Pass | May do | Must not do | Output |
|---|---|---|---|
| Author | Build the analysis, select the label, write the draft | Approve its own draft | Draft with source-pool IDs |
| Reviewer | Apply the seven dimensions and the red-team pass | Rewrite, add facts, or change the label | `PASS` or `REVISE`, with blocking items |
| Reviser | Fix blocking items, apply the label the reviewer requires, and add cited evidence | Change the thesis or relabel on its own authority, or introduce unsourced facts | Revised draft plus a response to every item |
| Publisher | Format, check links, units, periods, block order, and the disclaimer | Change content or conclusions | Final output |

Rules:

- The reviewer receives the draft, the rubric, the source pool, and the required blocks. It
  does not receive the author's rationale or defence. If the host supports subagents, run the
  reviewer in a fresh context.
- A `PASS` still states the strongest remaining objection and the residual risk.
- The reviser answers every blocking item as fixed or not fixed with a reason. It applies a
  required bound, but does not relabel on its own authority. An unresolved item is
  capped and recorded under `## Confidence And Limits` or `## What Would Change The View`.
- The publisher does not repair a substantive defect by editing prose. A content defect goes
  back to the reviewer and reviser.
- Do not merge review and revision into one step. The separation is what stops a draft from
  passing because its author can explain it.

## Pre-Publication Review

Run this gate before a research output is presented as complete. It checks content, not
structure; `scripts/validate_skills.py` already checks frontmatter, routing, output blocks,
versions, and example coverage. Structure is still a gate: run `scripts/validate_output.py`
on the card and the draft; a failed structure check (STR-1 to STR-8) is `REVISE`.

Review the draft against seven dimensions:

| Dimension | Required check |
|---|---|
| Source sufficiency | Every decisive claim has at least one Tier 1 or Tier 2 source, or is explicitly labelled as an estimate or opinion |
| Factual accuracy | The core figure check was run; number, unit, period, currency, and accounting basis agree with the source |
| Balance | The main counter-case, alternative explanation, and failure boundary are stated; a label that meets the `Red-Team Trigger` in `scoring-standard.md` has passed the red-team pass below |
| Depth | The conclusion rests on a mechanism, dated evidence, and a falsifiable condition; `## What Would Change The View` uses measurable triggers |
| Structure | The output uses the relevant layer of the decision chain and does not let a downstream read outrun its inputs |
| Format | The six required output blocks are present in the contract order, with the three timestamps, freshness grades, and exact disclaimer |
| Comprehension | A reader new to this method can restate the conclusion, its strongest reasons, and the review date from the opening summary; every closed-vocabulary term is explained on first use, and the audit tables carry the decisive rows only |

Return one of two verdicts:

- `PASS`: no blocking issue. Non-blocking suggestions may be listed separately.
- `REVISE`: at least one blocking issue. Each item names the location, the defect, and the
  required fix.

Blocking conditions are limited to:

- A decisive claim has no Tier 1 or Tier 2 source and is not labelled as an estimate or opinion.
- The core figure check is missing, or a unit, period, currency, or accounting basis conflicts
  with the source.
- A conclusion gate or chain constraint failed, but the label was not capped.
- The label conflicts with `scoring-standard.md`, including an averaged or ungrounded
  `hold`.
- The exact disclaimer is missing or rewritten.
- A label that meets the `Red-Team Trigger` does not name the strongest opposing case, or that
  case defeats the binding constraint but the label was not changed.
- `## What Would Change The View` has no measurable trigger, or no trigger tests the binding
  constraint.
- The opening summary does not let a reader new to this method restate the conclusion, or a
  closed-vocabulary term is used without an explanation, or any structure check (STR-1 to
  STR-8) fails.

Allow at most one revision round for a single-skill output and two for a multi-skill report.
If blocking issues remain after the limit, publish only with evidence `gap` and conviction `low`
when a research label is used; otherwise mark the
conclusion provisional and name the missing evidence. Record the residual issues under
`## Confidence And Limits` or `## What Would Change The View`. Do not add a new mandatory
output block for this gate.

This gate is about the baseline, not the reviewer's taste. Do not return `REVISE` for a
stylistic preference when the evidence and structure hold.

## Red-Team Pass

Run this pass as part of the pre-publication review when the `Red-Team Trigger` in
`scoring-standard.md` applies. A constructive stance runs the bear case, a negative stance
the symmetric bull case; a capped `hold` runs the strongest case for a different stance.

1. Write 3-5 numbered objections to the conclusion. Each names the mechanism, the layer it
   attacks (regime, sector, company, valuation, catalyst, or portfolio), and the source-pool
   ID or locator that supports it.
2. Rank them. Name the single strongest objection and state whether it defeats the binding
   constraint named in the label.
3. If it does, record the tighter bound `scoring-standard.md` requires, or evidence `gap`, as
   a blocking item for the reviser to apply; do not keep the label because the
   rest of the evidence is supportive. If it does not, state why it fails, is already priced,
   or is covered by a named trigger.
4. Require the strongest surviving objection to appear in `## What Would Change The View`
   or `## Red Flags`; the reviser adds it.
5. Keep the result to a short paragraph. Do not add a new mandatory output block.

The pass is deliberately adversarial. It is not a request for a balanced summary, and it is
not satisfied by restating the existing red flags.

## Calibration

Everything after publication lives in `calibration.md`: the review cadence, the review
record, the research log, the calibration log and its schema, the quarterly report, thesis
decay, error attribution, the calibration rules, and the calibration output template.

The research log is on by default. A run that produces a research label writes its state
card to `research-log/runs/<run_id>.json` before the output is presented, and
`scripts/lens_log.py` maintains the log, the derived calibration rows, the review queue, and
the quarterly report.
