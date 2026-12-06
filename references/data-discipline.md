# Data Discipline

Shared data rules for every lens skill. Each skill inherits these and adds
only the rules specific to its domain.

## Timestamps

Record three timestamps for every data point. Never collapse them into one date.

| Field | Meaning |
|---|---|
| `as_of` | The period, market date, or portfolio date the value describes; never in the future |
| `event_date` | The scheduled date of an event that has not happened yet; may be in the future |
| `published_at` | When the source published it, if available |
| `retrieved_at` | When you fetched or viewed it |

A data point with no `as_of` is undated. Do not score it. Its pool entry has `as_of` null and its row is `Undated`.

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

Freshness says how old a value is; provenance says where it came from. The two are
orthogonal: a series can be recent and still not be a record. Record one provenance
value for every `Data Freshness` row and every core figure.

| Provenance | Meaning | Required handling |
|---|---|---|
| `reported` | The figure as a Tier 1 or Tier 2 primary source states it | None beyond tier and freshness |
| `vendor-derived` | A vendor's republication, restatement, or own computation from primary data | Name the vendor; reconcile a decisive figure to the primary source |
| `derived` | Computed in this run from stated inputs | State the inputs and the formula |
| `estimated` | A number this run chose because no source states it | State the method and the inputs; never present it as sourced |
| `illustrative` | A placeholder that is not about a real observation | The row's freshness is `Unavailable` or `Undated`, never `Fresh` or `Lagged`; the output carries an illustrative banner at the top |

A threshold or anchor that lens supplies as a default is `estimated`, not a fact. A series
interpolated between two dated anchors is `derived`: its freshness is the grade of the
anchors, the row says it is interpolated, and it is never presented as a vendor record.

TTLs are per skill, set in that skill's own data reference. When a skill defines no
TTL for a data type, use the shortest defensible one for that class of data and
state it in the output.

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

A consensus estimate is a Tier 3 dataset with its own record: read `consensus-record.md`
before using one.

## Source Pool And Claim Citation

Build a source pool before the first conclusion and reuse it across every layer of the run. The pool is the audit trail from a claim back to a dated record; it is
not a bibliography padded to a target count.

| Field | Required content |
|---|---|
| ID | Stable short id, such as `S1` |
| Tier | `Tier 1`, `Tier 2`, or `Tier 3` |
| Publisher | Issuer, exchange, regulator, data vendor, or publication |
| Title | Document, page, or dataset title |
| `as_of` | Period or market date the source describes; for an upcoming event, its `event_date`; null when the source states neither |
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
- Report only the entries that carry a conclusion.

### Claim Citation

- Separate fact, estimate, and opinion in the sentence: `the filing reports`, `the model
  estimates`, `the view argues`.
- Put the source next to the claim it supports, not only in a closing list.
- Quote only text that was opened and can be located. Never reconstruct a quotation, a
  date, or a figure from memory.
- When two sources conflict, cite both, state the conflict, and name the source used and
  why. Do not silently choose the convenient one.
- The source's tier and `as_of` travel with the claim. A precise number from an undated
  page is still undated.

## Core Figure Check

Run every figure that carries a conclusion through this table before making a
strong claim: financials, industry data, event terms, prices, and portfolio
weights alike.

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
| Empty list versus no data | A valid ticker and a mistyped one both return an empty list | Re-run with a known-positive control and a second identifier; check the source count | `Unavailable` or `Proxy only` |
| Transient failure read as absence | A connection drops mid-burst; the same call returns rows a minute later | Retry a bounded number of times before concluding, and read the error text rather than the transport status | `Unavailable`, and say the failure was transient |
| Unit or scale mismatch | 1,000 instead of 100; millions versus billions; percent versus decimal | Compare with a second source or a known quantity; check the order of magnitude | `Use with caveat` or `Exclude` |
| Identifier normalization | Ticker case, exchange suffix, share class, ADR or A/H structure | Preserve the source's required form; test one known identifier | `Unavailable` |
| Field drift | A vendor changes a field position or renames a column | Parse by named field; check the schema or version; compare two responses | `Use with caveat` |
| Placeholder or pre-disclosure row | A newest row has null cash or a `预披露` status | Read the status or progress field; do not treat null as zero | `Use with caveat` |
| Stale endpoint | A quote endpoint returns 200 with an old `quote_time` | Compare `as_of` with the market date; test a second endpoint | `Stale` or `Unavailable` |
| Duplicate sources | Two vendors carry the same filing | Trace to the origin; count it as one source | One source |
| Calendar, currency, or accounting mismatch | FY versus CY, HKD versus USD, GAAP versus IFRS | Label and reconcile before comparing | `Use with caveat` or `Exclude` |

Rules:

- Record the silent-failure check in the core figure check `Cross-check` column for every
  decisive figure.
- If the check cannot distinguish valid data from a failure, mark it `Unavailable` or
  `Use with caveat`; never treat it as zero or as neutral evidence.
- A quantity-scale anomaly of roughly 10 times or more is a failure until proven otherwise.

The payload envelope a fetching script writes, and the absent, empty, and unrecognized
response states, are defined in `market-data-feeds.md`.

## Units, Currency, And Calendar

- Print the unit and currency next to every number. A bare number is not a data point.
- Do not convert currency or scale silently. State the rate, its date, and the direction.
- Chinese-language filings often report in units of 100 million, US filings in thousands or millions: restate the figure in the unit you print and keep the original wording in the core figure check.
- Label the accounting standard when comparing across markets (US GAAP, IFRS, HKFRS, China ASBE), and label the calendar: `FY2025` is the issuer's fiscal year, `CY2025` the calendar year. State the fiscal year-end whenever it is not December.
- Do not mix trailing, forward, reported, and adjusted metrics in one comparison without labels.

## User-Provided Input

Classify user input before using it. User input is not automatically Tier 1.

| Input type | Example | Handling |
|---|---|---|
| Plan parameter | Holdings, weights, horizon, cost basis, thesis tag, stated constraint | Accept as given, label it `user-provided` (a figure's provenance is `estimated`), and do not infer anything beyond it |
| Fact claim | Revenue grew 40 percent, approval is on March 3, a quoted price or multiple | Treat as a claim to verify, not as evidence. Source it before building a conclusion on it |
| Preference | Risk tolerance, style, target return, horizon preference | Use to shape scope only. Never infer a value the user did not state |

Run these consistency checks and report any failure before the analysis:

- Weights do not sum to the stated total, or exceed 100 percent.
- An `as_of` date is in the future, inconsistent with the stated period, or precedes a prerequisite event. A future `event_date` is not a failure.
- A price, market cap, or metric sits far outside the range the sources support.
- A cited source cannot be located.
- Two user statements conflict, or a user figure conflicts with the primary source.

When a check fails, state the conflict, use the sourced value for the analysis,
and mark the user value unverified. Never build a conclusion on an unverified
user figure.
