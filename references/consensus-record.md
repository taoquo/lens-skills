# Consensus Record

Load this file when a consensus estimate, a forward multiple, an implied growth rate, or a
beat/miss comparison enters the analysis. It is the consensus-estimate record that
`data-discipline.md` requires; the evidence tiers, timestamps, freshness grades, and
provenance values stay there.

## Consensus Estimates

A consensus number is a statistic about analysts, not a fact about the company. It enters the
pool as a Tier 3 dataset with its own date, its own contributor count, and its own revision
history, and it never replaces a filed figure.

Record for every consensus value used:

| Field | Meaning |
|---|---|
| `as_of` | The forecast period the estimate describes |
| `consensus_date` | The date the vendor snapshot was taken. A forward multiple without this date is undated |
| `contributors` | Number of analysts in the snapshot |
| `revision_30d` / `revision_90d` | Direction and size of the change in the estimate over the last 30 and 90 days |
| `dispersion` | Standard deviation or high-low spread of the estimates, as a share of the mean |

Rules:

- A forward multiple, an implied growth rate, or a beat/miss comparison must state the
  `consensus_date` and the contributor count. Two vendors' forward PE for the same company on
  the same day can differ by a full turn because their snapshots and contributor sets differ.
- Use one vendor's series for a revision read. Mixing vendors turns a snapshot difference into
  an apparent revision.
- **Revision direction is evidence; the level is not.** A consensus that has been cut for two
  quarters carries different information from one that has been raised, even at the same
  level. Report the 90-day revision with the level.
- **Dispersion is the conviction limit.** A wide dispersion (roughly, high-low spread above
  half the mean) means there is no meaningful consensus; the estimate is one cluster's view.
  Bound conviction at `medium` and say so.
- An estimate with fewer than three contributors is not a consensus. Report it as a named
  broker estimate, or a two-name estimate when there are two, not as market expectation.
- When the company has guided and the consensus ignores the guidance, state both and use the
  guidance for the base case unless the filing is stale.
- Never present a consensus as a forecast the team endorses. It is the starting point that a
  thesis must beat or refute, per `implied-expectations.md`.
- In a point-in-time rebuild, use the snapshot as of that date, not the current restated
  series. A consensus history reconstructed after the fact is a contaminated sample.

## When No Consensus Feed Exists

A consensus record needs a dated snapshot with three or more contributors. Where no feed
supplies one:

- Do not run a beat/miss comparison. There is no dated reference to beat or miss.
- A forward multiple does not carry a conclusion. Report the trailing figure instead and
  say that the forward multiple is unavailable.
- A single dated broker estimate may be quoted as context, named, with its date, and
  bounds conviction at `medium`.
- A vendor forward multiple with no `consensus_date` is `Undated` under
  `data-discipline.md` and cannot support a verdict.
