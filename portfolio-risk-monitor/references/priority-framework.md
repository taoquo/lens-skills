# Priority Framework

Use this file to rank watchlist and portfolio names without giving personalized allocation advice. Apply `../../references/scoring-standard.md` for shared score direction, bounds, red flags, and conviction.

## Priority Scorecard

Score each dimension 0 to 3. Use the score to prioritize research attention, not as a mechanical buy/sell signal.

For every dimension, 3 means more attractive or better controlled, and 0 means weak, unavailable, redundant, or high risk.

| Dimension | 3 | 2 | 1 | 0 |
|---|---|---|---|---|
| Thesis quality | Strong evidence and clear key forces | Plausible but needs monitoring | Thin or narrative-heavy | Unclear |
| Valuation setup | Margin of safety or reset | Reasonable | Rich | Very crowded or unsupported |
| Catalyst / timing | Clear dated catalyst or revision path | Medium-term trigger | Weak timing | No identifiable trigger |
| Risk control | Clear kill conditions and manageable downside | Some defined risks | Risks hard to bound | Unknown or asymmetric downside |
| Portfolio role | Distinct exposure or diversifier | Useful but overlaps | Redundant exposure | Adds same risk without better quality |
| Data quality | Fresh primary evidence | Mixed but usable | Mostly secondary/stale | Insufficient |

## Priority Tiers

These six dimensions are the whole scorecard: the ranking criteria in the `SKILL.md` workflow and the rows of `## Score Summary` are the same six. Sum the six scores, 0 to 18, and read the tier. The cut-offs are lens defaults, `estimated`, and pending review.

| Priority tier | Rule |
|---|---|
| `high` | Sum of 14 or more, and no dimension at 0 |
| `medium` | Every other case: a sum of 9 to 13, or a sum of 14 or more with exactly one dimension at 0 |
| `low` | Sum of 8 or less, or two or more dimensions at 0. This rule is checked first, so a sum of 9 to 13 with two dimensions at 0 is `low` |

A confirmed red flag in `../../references/scoring-standard.md` sets the tier to at most `medium`, and the red flag is named.

The tier is a research-priority order: it says which name gets research attention first. It is not a research label, not a stance, and not a conviction value. The sum orders names inside this skill only; it is never added to another skill's score, never averaged with a label dimension, and never read as an action.

## Labels And Bounds

This skill assigns no research label to a name. It reads the upstream label from the research state card, or `Unavailable` when there is none, and adds only the bounds in `rebalance-watch.md`.

Avoid language that tells the user exactly how much to buy, sell, or allocate.

## Ranking Discipline

Separate:

- Best business quality.
- Best valuation setup.
- Best catalyst timing.
- Biggest portfolio risk reducer.
- Most dangerous concentration risk.

Do not collapse these into a single "best stock" unless the user's question is explicitly watchlist priority and evidence supports the ranking.
