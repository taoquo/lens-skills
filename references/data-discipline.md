# Data Discipline

Shared data rules for lens skills. Load this file before scoring,
labelling, or writing a `Data Freshness` table. Each skill keeps only the rules
that are specific to its domain and inherits everything here.

## Timestamps

Record three timestamps for every data point. Never collapse them into one date.

| Field | Meaning |
|---|---|
| `as_of` | The period, market date, or portfolio date the value describes; never in the future |
| `event_date` | The scheduled date of an event that has not happened yet; may be in the future |
| `published_at` | When the source published it, if available |
| `retrieved_at` | When you fetched or viewed it |

A data point with no `as_of` is undated. Do not score it.

An upcoming event is dated by `event_date`, not by `as_of`. Grade the freshness of the
source that establishes the `event_date`, not the date itself.

## Freshness Grades

The `Freshness` column of every `Data Freshness` table must use one of these
five values. Do not invent alternative wording.

| Grade | Meaning | Required handling |
|---|---|---|
| `Fresh` | Within the TTL the skill defines for that data type | Full weight |
| `Lagged` | Published on schedule but delayed by design, such as a weekly survey, monthly release, quarterly filing, or prime-broker report | Usable; state the lag; never present it as current positioning |
| `Stale` | Past the TTL, and a newer value should already exist | Half weight; bound conviction at `medium`; avoid precise level language |
| `Undated` | No `as_of` can be established | Do not score; list as unavailable |
| `Unavailable` | Searched and not found, paywalled, or not disclosed | Do not score; state the effect on conviction and evidence |

Missing data is never bullish or bearish. It is a limit on conviction and evidence.

## Provenance

Freshness says how old a value is. Provenance says where it came from. The two are
orthogonal: a series can be recent and still not be a record. Record one provenance
value for every row of a `Data Freshness` table and for every core figure.

| Provenance | Meaning | Required handling |
|---|---|---|
| `reported` | The figure as the primary source states it | None beyond tier and freshness |
| `vendor-derived` | A vendor's own computation or restatement from primary data | Name the vendor; reconcile a decisive figure to the primary source |
| `derived` | Computed in this run from stated inputs | State the inputs and the formula |
| `estimated` | A number this run chose because no source states it | State the method and the inputs; never present it as sourced |
| `illustrative` | A placeholder that is not about a real observation | The row's freshness is `Unavailable` or `Undated`, never `Fresh` or `Lagged`; the output carries an illustrative banner at the top |

A threshold or anchor that lens supplies as a default is `estimated`, not a fact. A series
interpolated between two dated anchors is `derived`: its freshness is the grade of the
anchors, the row says it is interpolated, and it is never presented as a vendor record.

TTLs are per skill. Most skills define them in `references/data-sources.md`;
`portfolio-risk-monitor` uses `references/data-inputs.md`, and
`trade-plan-risk-manager` uses `references/risk-and-execution.md`. When a skill
defines no TTL for a data type, use the shortest defensible one for that class of
data and state it in the output.

## Evidence Tiers

All skills use the same three tiers. A skill's own `Evidence Standard` section
only names which concrete sources fill each tier for its domain.

| Tier | Definition | Use |
|---|---|---|
| Tier 1 | The original record from the issuer, exchange, regulator, court, or official publisher | Core facts, dated events, financials, terms, legal status |
| Tier 2 | Official market, macro, rates, FX, or index data, plus issuer IR material | Prices, flows, market structure, context |
| Tier 3 | Financial platforms, media, broker notes, consensus datasets, vendor estimates | Context and proxy only |

A decisive claim needs at least one Tier 1 or Tier 2 source. Tier 3 alone bounds
conviction at `medium` and cannot support an action stance.

Do not fabricate citations or quote text you cannot verify.

## Source Pool And Claim Citation

Build a source pool before the first conclusion and reuse it across every layer of the
same research run. The pool is the audit trail from a claim back to a dated record; it is
not a bibliography padded to a target count.

| Field | Required content |
|---|---|
| ID | Stable short id, such as `S1` |
| Tier | `Tier 1`, `Tier 2`, or `Tier 3` |
| Publisher | Issuer, exchange, regulator, data vendor, or publication |
| Title | Document, page, or dataset title |
| `as_of` | Period or market date the source describes; for an upcoming event, its `event_date` |
| `published_at` | Publication date, if available |
| `retrieved_at` | Date the source was viewed or fetched |
| Locator | URL, filing number, accession number, or other stable locator |
| Used in | The layer, table, or output block that uses it |

Rules:

- Every decisive claim maps to at least one pool ID. A claim without a pool entry is an
  estimate or an opinion, and must be labelled as one.
- Entries that describe the same underlying record are one source. The same filing
  republished by three vendors is not three independent sources.
- Judge independence by origin and incentive, not by count. A Tier 3 article quoting the
  same Tier 1 filing adds no independent support.
- A source that cannot be located does not enter the pool. List it as `Unavailable` in
  `Data Freshness` and state the effect on conviction and evidence.
- Carry the pool forward across skills in the research state card defined in
  `skill-contract.md`. Do not rebuild it at each layer.
- Report only the entries that carry a conclusion. Do not pad the pool to reach a source
  count.

### Claim Citation

- Separate fact, estimate, and opinion in the sentence itself. Use wording such as
  `the filing reports`, `the model estimates`, and `the view argues`.
- Put the source next to the claim it supports, not only in a closing list. A reader must
  be able to tell which source supports which number.
- Quote only text that was opened and can be located. Do not reconstruct a quotation, a
  date, or a figure from memory.
- When two sources conflict, cite both, state the conflict, and name the source the
  analysis uses and why. Do not silently choose the convenient one.
- A source's tier and its `as_of` date travel with the claim. A precise number from an
  undated page is still undated.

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

## Core Figure Check

Run every figure that carries a conclusion through this table before making a
strong claim. Use it for financials, industry data, event terms, prices, and
portfolio weights alike.

| Metric | Original Wording | Value | Unit | Period | Publisher | Link | Cross-check | Treatment |
|---|---|---:|---|---|---|---|---|---|

Allowed `Treatment` values:

- `Use`: source, unit, period, and cross-check are consistent.
- `Use with caveat`: usable, but stale, estimated, survey-based, or partly inconsistent.
- `Proxy only`: good for direction, not enough for a precise or strong conclusion.
- `Exclude`: undated, unverifiable, wrong unit or period, or a quantity-scale anomaly.

A quantity-scale anomaly is a figure that is off by roughly a factor of 10 or
more versus the source, peer data, or the historical range. Mark it
`Use with caveat` or `Exclude`; never smooth it into the narrative.

### Silent Failure Checks

A source can return a successful-looking response that is wrong. Run the applicable checks
before assigning `Use`:

| Failure mode | Example | Required check | If unresolved |
|---|---|---|---|
| Success status, error payload | HTTP 200 with an error code in the body | Read the business status, not only the transport status | `Unavailable` |
| Empty list versus no data | A valid ticker returns an empty list; a mistyped ticker returns the same empty list | Re-run with a known-positive control and a second identifier; check the source count | `Unavailable` or `Proxy only` |
| Transient failure read as absence | A connection drops or a request is rate-limited mid-burst; the same call returns rows a minute later | Retry a bounded number of times before concluding, and read the error text rather than the transport status | `Unavailable`, and say the failure was transient |
| Unit or scale mismatch | A price scaled by 1,000 instead of 100; millions versus billions; percent versus decimal | Compare with a second source or a known quantity; check the order of magnitude | `Use with caveat` or `Exclude` |
| Identifier normalization | Ticker case, exchange suffix, share class, ADR or A/H structure | Preserve the source's required form; test one known identifier | `Unavailable` |
| Field drift | A vendor changes a field position or renames a column | Parse by named field; check the schema or version; compare two responses | `Use with caveat` |
| Placeholder or pre-disclosure row | A newest row has null cash or a `预披露` status | Read the status or progress field; do not treat null as zero | `Use with caveat` |
| Stale endpoint | A quote endpoint returns 200 with an old `quote_time` | Compare `as_of` with the market date; test a second endpoint | `Stale` or `Unavailable` |
| Duplicate sources | Two vendors carry the same filing | Trace to the origin; count it as one source | One source |
| Calendar, currency, or accounting mismatch | FY versus CY, HKD versus USD, GAAP versus IFRS | Label and reconcile before comparing | `Use with caveat` or `Exclude` |

Rules:

- Record the silent-failure check in the core figure check `Cross-check` column for every
  decisive figure.
- A second vendor copy is not an independent cross-check.
- If the check cannot distinguish valid data from a failure, mark it `Unavailable` or
  `Use with caveat`; never treat it as zero or as neutral evidence.
- A quantity-scale anomaly of roughly 10 times or more is a failure until proven otherwise.

### Data Payloads From Scripts

When a skill ships or recommends a script that fetches data, the payload is part of the
evidence chain. A call that succeeds at the transport level and writes a zero is a data
failure, not a value.

| Field | Required content |
|---|---|
| `fetched_at` | When the script retrieved the payload, with its timezone |
| `as_of` or the market's own time | The period or market timestamp the values describe. A price without a market time is not usable for a decision |
| `error` | A failed request writes an error field carrying the upstream's message. A failure is never written as a zero, an empty list, or a null that reads as "none" |
| `missing` | Identifiers the upstream could not resolve, listed separately. A case-sensitive symbol or a wrongly normalised suffix returns "no match", which is not "no data" |
| `not_retrieved` | A value the payload does not carry, with its reason: not published by this source, paywalled, expired, or a host still down after bounded retries. A bare null is not a statement about the value |
| `pointer` | Where the figure lives when this upstream does not publish it: the filing, the exchange page, or the issuer IR record. Report the pointer instead of an estimate |
| `periods` | The number of periods the payload actually carries, so an empty series is distinguishable from a short one |
| `source` | The upstream host or dataset the payload came from |

Rules:

- Retry a transient failure a bounded number of times before recording `Unavailable`. One
  dropped connection is not evidence that the data does not exist.
- Put JSON on stdout and diagnostics on stderr, so a redirect never corrupts the payload.
- Never fill a failed field by estimate. Report it as unavailable, and name where the figure
  lives when the upstream does not publish it.
- A payload with no retrieval time is `Undated`, however precise its numbers.
- Document the provider quirks beside the script: which field position means what per market,
  where a provider returns an error inside a `200`, and which sources are unusable as routine
  calls. The table above describes these generically; the script is where they are encoded.

### Absent, Empty, And Unrecognized

An empty result has three meanings, and they carry different conclusions. Most vendor calls
return the same empty payload for all three, so the distinction has to be established, not
assumed.

| State | What happened | Required wording | Payload |
|---|---|---|---|
| Absent | The source does not publish the series, or the requested report is not registered | "Not published by this source", and name the record that carries it | `not_retrieved` with the reason, plus `pointer` |
| Empty | The source publishes the series and this period has no value | "No value reported for [period]" | `periods` for the period, plus `source` |
| Unrecognized | The identifier could not be resolved | "Identifier not resolved by this source", with the form that failed | the identifier listed under `missing` |

Rules:

- Never render an empty result as zero, as "none", or as neutral evidence.
- Absent and unrecognized are not evidence about the company. An empty period is evidence,
  but only about that period.
- Before concluding absent, send one known-positive control through the same call. If the
  control also returns nothing, the fault is in the call, not in the data.
- When a series is absent from the working source, name the record that carries it and
  whether the run reached it. "Not in the vendor feed" is not "not disclosed".
- A generic provider error message is not a finding. Quote it, and classify the state
  before drawing any conclusion from the call.

## Units, Currency, And Calendar

- Print the unit and currency next to every number. A bare number is not a data point.
- Do not convert currency or scale silently. State the rate, its date, and the direction of the conversion.
- Chinese-language filings often report in units of 100 million; US filings in thousands or millions. Restate the figure in the unit you print, and keep the original wording in the core figure check.
- Label the accounting standard when comparing across markets: US GAAP, IFRS, HKFRS, or China ASBE. Do not compare adjusted figures across standards without saying so.
- Label the calendar. `FY2025` is the issuer's fiscal year; `CY2025` is the calendar year. State the fiscal year-end whenever it is not December.
- Do not mix trailing, forward, reported, and adjusted metrics in the same comparison without labels.

## User-Provided Input

Classify user input before using it. User input is not automatically Tier 1.

| Input type | Example | Handling |
|---|---|---|
| Plan parameter | Holdings, weights, horizon, cost basis, thesis tag, stated constraint | Accept as given, label it `user-provided`, and do not infer anything beyond it |
| Fact claim | Revenue grew 40 percent, approval is on March 3, a quoted price or multiple | Treat as a claim to verify, not as evidence. Source it before building a conclusion on it |
| Preference | Risk tolerance, style, target return, horizon preference | Use to shape scope only. Never infer a value the user did not state |

Run these consistency checks and report any failure before the analysis:

- Weights do not sum to the stated total, or exceed 100 percent.
- An `as_of` date is in the future, inconsistent with the stated period, or precedes a prerequisite event. A future `event_date` is not a failure.
- A price, market cap, or metric sits far outside the range the sources support.
- A cited source cannot be located.
- Two user statements conflict, or a user figure conflicts with the primary source.

When a check fails, state the conflict, use the sourced value for the analysis,
and mark the user value as unverified. Do not silently overwrite user input,
and do not build a conclusion on an unverified user figure.
