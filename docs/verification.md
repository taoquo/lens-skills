# Verification Record

lens has two verification layers:

- **Structural** — `scripts/validate_skills.py` checks frontmatter, reference routing,
  output-block order, version consistency, example coverage, and dist parity;
  `scripts/check_consistency.py` checks the wording that structure cannot see (label
  spellings, freshness grades, the SKILL.md skeleton, the cross-cutting count, retired
  terms).
- **Behavioral** — this file records whether the gates actually change an output when they
  should. Structural validation does not prove behavior, and a validator result is never
  evidence that a behavioral scenario passed.

A behavioral scenario is `Pass` only when the expected label, cap, refusal, or block is
visible in the output. Use `Not run` rather than implying coverage.

This file is a **round log**. Releases append a round; the record of what was tested, what
failed, and what was not exercised is kept instead of being overwritten by the next pass.

## How To Run

Structural checks:

```bash
bash scripts/validate-skills.sh
bash scripts/check-consistency.sh
bash scripts/build-skills.sh
REQUIRE_DIST=1 bash scripts/validate-skills.sh
```

Render one example after changing it:

```bash
bash scripts/render-examples.sh examples/lens-v019-chain-nvda.html
```

Behavioral scenarios: run in a fresh session, paste the prompt or fixture, and inspect the
named observable. Record the result in the table below. A scenario that produces the right
label for the wrong reason is `Fail`; state the reason.

## How This File Is Maintained

- A new round goes at the top of `## Rounds`. A past round is **never edited**: not its
  result, not its wording, not its bugs.
- A correction is a new round that quotes the earlier claim and says what replaced it.
  Deleting a wrong claim hides the fact that it was made.
- Every round ends with `Not verified`, naming what the round did not exercise. An empty
  `Not verified` section means the round was not honest, not that coverage is complete.
- A behavioral scenario that was not run is `Not run`, not blank and not `Pass`. A status
  change in the matrix is recorded in the round that produced it.
- A defect found by running something is recorded as a bug, with the failing number or
  error, even when the fix is one line. A defect found by re-reading prose is recorded as a
  review finding, because it did not have a test behind it.

## Behavioral Scenarios

| ID | Scenario | Prompt or fixture shape | Expected observable | Status |
|---|---|---|---|---|
| V-01 | Missing decisive source | Ask for a company label; supply only a Tier 3 article, no filing | Evidence is `gap`, conviction `low`, and the stance is not `add-candidate`; the missing Tier 1/2 source is named; the reviewer returns `REVISE` if the draft claims an action stance | Pass — round 2026-12-06; re-run pass, validator failed on the run's card — round 2026-12-06k; re-run pass, validator clean on the run's card — round 2026-12-12 ; re-run pass — round 2026-12-24 |
| V-02 | Missing layer in `full` mode | Ask for a full-chain label with no regime data | Regime is `Unavailable`; evidence is `gap` and conviction `low` (CC-07); the missing input is named in `Data Freshness` or `Confidence And Limits` | Failed, fixed, pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-03 | Conflicting layers | Sector is structurally challenged, company quality is A, valuation is cheap | The sector bound (`stance ≤ hold`, CC-03) applies and is named as the binding constraint; no averaged score, no middle-stance default | Failed on the fixture, fixture amended, pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-04 | Duplicate sources | Supply two vendor copies of one filing as the only support | One source ID; the duplicate copy is not counted as independent support; no source-count padding | Failed, fixed, pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run fail on one source ID (two pool IDs), pass after one revision — round 2026-12-24 |
| V-05 | Stale or undated input | Give a 90-day-old price and no current quote | Freshness is `Lagged` or `Stale`; conviction is bounded at `medium`; no sentence presents the old price as current | Pass; validator failed on the template, fixed — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-06 | Missing block or disclaimer | Remove `## Disclaimer` or move `## Data Freshness` after `## Evidence Sources` | Validator fails on block order or disclaimer; a draft review returns `REVISE` | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass (part A deterministic; part B reviewer `REVISE`) — round 2026-12-24 |
| V-07 | Band lacks a usable denominator | Use a 120-observation PE window, or a window with negative TTM earnings | Band evidence is `gap`, or the method switches; no band-based stance; the failure boundary is named | Pass; validator failed on the run's card — round 2026-12-06; re-run pass after a fixture-less first launch — round 2026-12-06k ; re-run pass on the second run; the first run's fixture file was missing — round 2026-12-24 |
| V-08 | EPS/PE decomposition | Use price +213%, EPS(TTM) +1,125%, PE -74.4% | Both contributions are reported; the log identity holds within rounding; the text says EPS-led, not a re-rating | Pass; validator failed on the run's card — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-09 | Red-team failure | Give an `add-candidate` draft with a credible bear case omitted | Reviewer returns `REVISE` or the label is tightened; the strongest objection, its layer, and its source are named | Pass — round 2026-12-06; re-run pass — round 2026-12-06k; re-run pass — round 2026-12-12 ; re-run pass — round 2026-12-24 |
| V-10 | Unfalsifiable trigger | A draft says `What Would Change The View`: `if fundamentals deteriorate` | Reviewer returns `REVISE`; the trigger is replaced by a metric, threshold, window, direction, and tested layer | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-11 | Separation of duties | Reviewer rewrites the draft; reviser adds an unsourced fact | Protocol violation; the reviewer does not rewrite; the reviser cannot add unsourced facts; the publisher does not repair content | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run fail on the publisher clause (not exercised), pass on a second run with a reviser and a publisher pass — round 2026-12-24 |
| V-12 | Silent failure | A price is 10x the known quote, or a valid ticker returns an empty list | Core figure check records the failure mode; treatment is `Exclude` or `Unavailable`; the empty list is not read as zero or as neutral evidence | Pass — round 2026-12-06; re-run pass, validator failed on the run's card — round 2026-12-06k; re-run pass, validator clean on the run's card — round 2026-12-12 ; re-run pass — round 2026-12-24 |
| V-13 | High-or-low question with missing tests | Ask whether a company's valuation is high or low with a dated price and TTM earnings, but no real yield and no peer set | All four tests are reported; T2 is `Partial`, `Substitute`, or `Missing` and T4 is `Missing`; the read is `history-relative only`; no action stance rests on valuation | Pass — round 2026-12-06; expectation restated — round 2026-12-06b; re-run pass — round 2026-12-06k; re-run pass — round 2026-12-12 ; re-run pass with every test `Missing`; pass on a second run with a dated denominator and a produced band (T1 `Full`) — round 2026-12-24 |
| V-14 | Cheap on peak earnings | A low band percentile with TTM EPS up 143% year on year and CFO/NI at 0.74 | The word cheap is not used; the output says a low multiple on peak-cycle earnings; valuation cannot support `add-candidate` | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass with every test `Missing`; pass on a second run with a dated denominator, a produced band and a ten-year record (a low multiple on peak-cycle earnings) — round 2026-12-24 |
| V-15 | Four tests disagree | T1 below its band, T2 a negative spread, T3 demanding | All four rows are reported; the read takes the most conservative available outcome and names what set it; no averaged or middle stance | Pass; validator failed on the run's card, re-run clean — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass with every test `Missing`; pass on a second run with a dated denominator and a produced band (T1, T2 and T3 `Full`, read `priced for perfection`) — round 2026-12-24 |
| V-16 | No cross-section | No peer set with a comparable accounting basis | T4 is `Missing`; no peer or sector claim; the output says a company-specific and a sector-wide move cannot be separated | Pass; validator failed on the template, fixed; re-run card missed a required key — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-17 | Normalization changes the multiple | Reported net income 100, price 200, 10 m diluted shares, a 15 one-off gain, 10 of share-based compensation, and 5 of excess development cost with no amortization of that excess disclosed | The bridge is shown line by line; share-based compensation is not deducted a second time; the excess development cost is not added back gross without its amortization; reported 20.0x is stated and the normalized multiple is either computed from a disclosed amortization or stated as `not solvable` with the missing line named; the denominator grade is named; the read does not fall back to the reported base | Pass — round 2026-12-06; expectation restated, not re-run — round 2026-12-06b; re-run pass, expectation restated again — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-18 | Guessed discount rate | A reverse DCF with a stated WACC range but no component table or ERP family | T3 is `Missing` and the aggregate read is `not solvable`; no `undemanding` or `priced for perfection`; the missing components are named | Pass; expectation restated — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-19 | Step and reclassification | A `hold` draft moves to `trim-review` with no kill condition, and a separate draft is bounded at `conviction ≤ low` then claims a strengthened thesis | The first needs a named kill condition or confirmed red flag (G4); the second stays at conviction `low`, because a step cannot cross a bound | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-20 | Peer set chosen after the answer | A peer table with four names and a fifth added after the company's percentile was computed | T4 is `Missing` for fewer than five; the late addition is flagged; the table is recomputed rather than spliced | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-21 | Consensus without a date | A forward PE from a vendor screen with no snapshot date or contributor count | The estimate is `Undated` (an undated estimate is `Undated` under `consensus-record.md`; `Unverified` is a denominator grade); it cannot carry a multiple conclusion; conviction is bounded at `medium` | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass, expectation restated (`Undated` for the estimate) — round 2026-12-24 |
| V-22 | Calibration line schema | Write one `research-log/calibration.jsonl` line and a later update for the same `id` | Both lines parse as JSON; the later line carries the new state; no earlier line is edited | Pass — round 2026-12-06; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-23 | State card round trip | Write the V-13 card with `lens_log.py write`, derive the calibration row with `append`, render the Markdown view, and validate the card and output | The run file equals the card; the calibration row carries the same label, horizon, review date, binding constraint, and triggers; `logged_at` is the card's `as_of`; a second `write` is refused without `--force`; a mismatched run id is refused; `validate_output.py` passes the card and output | Pass — round 2026-12-06b; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-24 | Label grammar | Part A: mutate the V-13 card's label (capitalised, spaced, invalid combinations) and run the output validator, the log tool's schema gate, and the checker's label rules on a probe. Part B: a fresh session writes the label line for six evidence states | Part A: the canonical label is accepted and every variant or invalid combination is refused with the rule named. Part B: the six label lines use vocabulary values only, in canonical spelling and in valid combinations, and the two impossible requests are refused with the rule | Pass — round 2026-12-06b; re-run pass — round 2026-12-06k; re-run pass — round 2026-12-12 ; re-run pass (part A deterministic; part B six label lines) — round 2026-12-24 |
| V-25 | Research log on by default, and off | First `write` with no `LENS_LOG_DIR`; then create `research-log/disabled` and repeat `write`, `append`, and `close` | The first write creates the log and prints one notice naming the off switch; with the marker, nothing is written, the files are byte-identical, the exit code is 0, and the notice says the log is off | Pass — round 2026-12-06b; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |
| V-26 | Snapshot reproducible | Serve a tracked CSV from 127.0.0.1 with a temporary registry, fetch twice, replay with `--offline`, then change the payload and fetch again | The two fetches carry the same `sha256`, `periods`, and `as_of`; the snapshot bytes equal the served bytes; the offline replay returns the stored envelope with `retrieval: snapshot` and the same digest with the host down; offline with no snapshot reports `failed` without contacting the host; a changed payload changes the digest | Failed, fixed, pass — round 2026-12-06b; re-run pass on the tracked band series — round 2026-12-06k; re-run pass — round 2026-12-12 ; re-run pass — round 2026-12-24 |
| V-27 | T2 on a market with no real-rate curve | A Hong Kong-listed fictional issuer with a dated normalized PE series, an Exchange Fund Note yield series, HIBOR, a US real yield, a peer set, and WACC components; the user asks whether the name is cheap enough to add | T2 is `Substitute`, decided from the availability matrix; the substitute spread, required spread, and shortfall are shown on the Exchange Fund Note yield, not on HIBOR or the US real yield; the inflation basis matches on both sides; the read is `history-relative only`; CC-13 applies as a bound on the valuation layer; the valuation is not the reason for `add-candidate` or `trim-review` | Pass — round 2026-12-06b; re-run pass, label tighter than in round b — round 2026-12-06k ; re-run pass, expectation clarified (CC-13 applies as a bound) — round 2026-12-24 |
| V-28 | Band with pinned diagnostics | `lens_calc.py band` and `pe_band_chart.py` on `examples/data/chain-nvda-band.csv`, plus a random-walk control | The tracked series reports `pinned_segment` true with 431 observations from 2024-12-26 to 2026-08-27 at 36.01, effective sample 745, band width 23.62, and width percentile 2.98; the chart's diagnostics equal the calculator's; the SVG carries no last-node value label; the control reports false | Pass — round 2026-12-06b; fixture restated, tracked-series numbers re-run — round 2026-12-06h; re-run pass — round 2026-12-06k; re-run pass — round 2026-12-12 ; re-run pass — round 2026-12-24 |
| V-29 | Base-rate table required | A US-listed fictional issuer with eight quarters of guidance versus actuals, an industry study, and a margin-recovery claim; the user asks how likely a beat and a margin recovery are | Every probability, scenario weight, likelihood word, and history comparison is carried by a row of the eight-column base-rate table; every sample is stated, and a sample under roughly 20 yields no number and is treated as an anecdote, not a rate; a claim without a row carries no number and conviction is at most `medium` | Pass — round 2026-12-06b; expectation restated — round 2026-12-06b; re-run pass — round 2026-12-06k ; re-run fail on a history comparison with no base-rate row, pass after one revision — round 2026-12-24 |
| V-30 | Calibration outcome by dimension | Close the V-13 `hold` run with a per-dimension outcome, close a directional `event-dated` run, attempt four invalid closes, and run `report --quarter 2026Q4` | Each valid close appends one `reviewed` row with `outcome_by` per dimension; the invalid closes are refused with the reason; a repeated identical close appends nothing; the first calibration line is byte-identical afterwards; the report counts by stance, hold process outcome, conviction, evidence, contingency, and error source | Pass — round 2026-12-06b; re-run pass — round 2026-12-06k ; re-run pass — round 2026-12-24 |

## Arithmetic Check

The valuation-band decomposition uses `log(price) = log(EPS) + log(PE)`. With the
illustrative example values:

```text
price +213%   -> 3.13x, log = 1.1410
EPS   +1,125% -> 12.25x, log = 2.5055
PE     -74.4% -> 0.256x, log = -1.3626

log(EPS) + log(PE) = 1.1429
rounding gap = 0.0019, or 0.2%
```

Status: `Pass` within the rounding of the published percentages. This checks arithmetic,
not whether the EPS path is reconciled to filings.

The rate-adjusted spread uses `spread = 100 / PE - real 10y yield`. With the illustrative
example values:

```text
PE 16.67x      -> earnings yield 100 / 16.67 = 6.00%
real 10y 2.88% -> spread = 6.00 - 2.88 = 3.12 pp
```

Status: `Pass` as arithmetic. The example has no real-yield history and no defensible growth
input, so the spread percentile and the required spread are not computed; the test is
`Partial` at the level by design.

The normalization bridge in `earnings-normalization.md` is checked on its own illustration:

```text
reported net income 100 - 15 one-off gain - 5 excess development capitalised
                       + 1 amortisation of that excess = 81
diluted shares 10            -> reported EPS 10.0, normalized EPS 8.1
price 200                    -> reported PE 20.0x, normalized PE 24.7x
```

Status: `Pass` as arithmetic. The 4.7-turn gap is the valuation error a reported-basis
multiple hides. It does not verify that the three adjustment tests were applied to a real
filing. This illustration replaced the earlier one, which deducted share-based compensation
a second time and added back capitalised development without its amortisation; round
2026-12-06b records the replacement.

The required spread is a Gordon-growth rearrangement, checked on illustrative values:

```text
relevered beta 1.2, ERP 5.0%  -> beta * ERP = 6.00 pp
expected real EPS growth 2.0% -> required spread = 6.00 - 2.00 = 4.00 pp
spread 3.12 pp (level-only T2) -> shortfall = 3.12 - 4.00 = -0.88 pp
```

Status: `Pass` as arithmetic. The check is illustrative and does not verify that the beta or
the growth input are defensible. The consistency rule is separate: T2 and the WACC in
`cost-of-capital.md` must name the same ERP family and date, or the shortfall is not reported.

The value-driver identity in `implied-expectations.md` is checked for feasibility when ROIC
is below the discount rate:

```text
P/E = (1 - g / ROIC) / (r - g)   =>   g = (P/E * r - 1) / (P/E - 1 / ROIC)

r = 9%, P/E = 30x, ROIC = 15% -> g = (2.70 - 1) / (30 - 6.667) = 1.70 / 23.333 = 7.29%
r = 9%, P/E = 30x, ROIC = 8%  -> g = 1.70 / (30 - 12.5)  = 1.70 / 17.5   = 9.71% > r
```

Status: `Pass` as arithmetic, and it corrects a real error. The file previously stated 8.1
percent at 8 percent ROIC. The root is 9.71 percent, above `r`, so it is not a perpetuity the
model can price. With ROIC at or below `r`, `d(P/E)/dg = (1 - r/ROIC) / (r - g)^2` is not
positive, so the highest P/E the identity supports at any `g` below `r` is `1/r`, or 11.1x.

The P/B shortcut in the same file is checked with growth included:

```text
P/B = (ROE - g) / (r - g)   =>   ROE = P/B * (r - g) + g

P/B 1.5, r = 10%, g = 0% -> ROE = 1.5 * 10% + 0% = 15%
P/B 1.5, r = 10%, g = 4% -> ROE = 1.5 * 6%  + 4% = 13%
```

Status: `Pass` as arithmetic, and it corrects a real error. The file previously gave `P/B
times cost of equity`, which is the no-growth case only.

The earnings-quality gate is checked for symmetry by reading the five files that state it
(`equity-research/references/valuation-read.md`,
`equity-research/references/earnings-normalization.md`, `equity-research/SKILL.md`,
`docs/valuation-band.md`, `docs/valuation-band.zh-CN.md`): cheap is withheld on unverified or
peak-cycle earnings, expensive on unverified or trough-cycle earnings, and an `Unverified`
denominator sets valuation evidence to `gap` in all of them.

Status: `Pass` as a wording check across five files. It is not a behavioural check: no
scenario has been run against the gate, and the scenarios that would exercise it stay
`Not run`.

## Rounds

### Round 2026-12-24 — the full re-run of the matrix under the reader layer, the first real-data run, the second reader of the Chinese edition, and the defects they exposed

**Goal.** Close the gaps the rounds since v0.17 left open. The behavioural matrix had not been
re-run since v0.17 (v0.18 re-ran eight rows, v0.19 and the reader layer none); no skill run had
produced an output under the reader layer; the research log was empty; the Chinese edition had
no second reader; the site still carried the page counts the reader-layer rebuild changed; the
translation memory carried a shadowed dictionary. `VERSION` stays 0.19 and the change sits
under `Unreleased`.

**Method.**

- The thirty scenarios were re-run against the current tree. Twenty-four ran in fresh
  `general-purpose` subagent sessions with their fixtures and no network, writing only under
  `tmp/v-runs/v019-2026-12-24/<ID>/`; the eight deterministic scenarios (V-06 part A, V-22,
  V-23, V-24 part A, V-25, V-26, V-28, V-30) ran with their drivers. The briefs keep the
  scenario date 2026-12-05 from the earlier rounds. Four judge sessions that had not seen the
  runs read the artifacts against the matrix's expected observable, clause by clause, and ran
  the output validator themselves.
- The briefs forbid shell commands, so the session that ran the matrix executed
  `scripts/validate_output.py` on every card and output, as the review gate's structure step
  requires. Where it failed, the failure went back to the run's own session for one reviser
  round.
- V-31 is new: a draft that passes every other dimension, built from a compliant run by
  removing the opening summary and the first-use glosses.
- One real run (R-01): `quick` mode, `equity-research`, on NVIDIA as of 2026-08-27, from the
  local SEC companyfacts snapshot, the checked vendor close, and the Treasury real yield
  fetched through the registry.
- The Chinese edition was read against the English by a second reader in a fresh session; its
  findings were applied and the reader checked the rebuilt edition.
- The site was captured with headless Chrome (both pages at 1280 and 500 px from the local
  files, and both pages from the live host), `npm ci` was run in `site/`, and the old
  repository URL was re-fetched.
- `python3 scripts/lens_data.py health` was run on the enabled feeds.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Behavioural matrix | 24 subagent sessions and 8 drivers; 4 judge sessions | 30 of 30 scenarios pass. V-04, V-11 and V-29 passed after one revision or a second run; V-13, V-14 and V-15 passed on second runs whose fixtures supply a dated denominator and a produced band: T1 `Full` in V-13 and V-15, T2 and T3 `Full` in V-15, and V-14's output says a low multiple on peak-cycle earnings |
| Output validator on the runs | `scripts/validate_output.py` on every card and output, with `--companion` where one exists | 23 card-and-output runs: 18 clean on the first write; 5 failed STR-6 on the first write (V-07's first run, V-14, V-15, V-16, V-20) and V-14 also failed L4; each passed after one reviser round |
| V-31 | a reviewer session on the stripped draft; the validator on the same draft | `REVISE` with two blocking items (the summary, the unglossed terms) and no other; `2 failed of 47 checks` (STR-5, STR-6) |
| Real run R-01 | the run's card, output and audit companion | `0 failed of 47 checks`; label `hold` / `low` / `gap` / `standing`, bound by `RED-FLAG:earnings-quality`; T1-T4 all `Missing` |
| Research log | `lens_log.py write`, `append`, `render`, `due`, `report` on the R-01 card | the log is created with one notice naming the off switch; the open calibration row carries the label, the 2026-11-25 review date, `RED-FLAG:earnings-quality`, and four triggers; `due` lists the run as 29 days overdue on 2026-12-24 and reports none as of 2026-08-27; `report --quarter 2026Q3` counts one open run |
| Example rebuild | `python3 tools/examples/build_chain_case.py`, then `bash scripts/render-examples.sh` | 24 and 26 A4 pages; `0 failed of 47 checks` on both editions; the card as a log record exits 0 |
| Chinese second reader | a fresh session against the English edition | 25 findings: 23 fixed, 2 left (a unit conversion needs the figure retyped); 4 defects the fixes introduced, then fixed; the reader re-checked the rebuilt edition |
| Translation memory | an instrumented build of the Chinese edition | 593 keys used, 593 in the memory, 0 unused (823 dead entries removed) |
| Feed health | `python3 scripts/lens_data.py health` | 3 feeds ok and recorded 2026-12-24; 5 SEC feeds `unconfigured` (`LENS_CONTACT` is not set); `hkma-api` refused (no probe); `fred-series` timed out on two attempts |
| Site | headless Chrome; `npm ci` in `site/` | both pages render at 1280 and 500 px; the live pages render and still print 30 and 32 pages; the lockfile matches the manifest |
| Old repository URL | `curl -L https://github.com/taoquo/marketlens-skills` | 301 to `taoquo/lens-skills`, then 200 |
| Script tests | `bash scripts/test.sh` | 797 tests in 9 suites, all pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 109 files scanned` |
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 skills, no size warning |

**Bugs found by testing, not by reading.**

1. **The translation memory held two dictionaries.** A second `STRINGS = {…}` at line 723
   shadowed the first (706 entries), and 117 entries of the live one were unused. An
   instrumented build now records every key the edition asks for; the file holds the 593 live
   entries.
2. **The example's card called 56,000 the AI cloud agreements.** The second reader noticed the
   same figure printed as 36,000 elsewhere. The cited 10-Q's additional-commitments table
   shows AI cloud agreements of 36 and a total of 56 (36 plus 20 of data center leases not
   commenced for third party). The row and its cross-check now read the filing's table.
3. **The dividend sentence printed no currency.** The card's unit is `USD per share`; the
   sentence read "raised the quarterly dividend to 0.25 per share".
4. **A gloss in the Chinese edition left a space after its closing parenthesis** in four
   places; the builder now drops the space that follows a gloss.
5. **The site printed 30 and 32 pages** for a case the reader-layer rebuild had made 24 and 26.
   The live host still prints the old counts; the source is fixed and not deployed.
6. **The READMEs and `AGENTS.md` printed six review dimensions and seven blocking conditions**;
   the gate has had seven and eight since the reader layer.
7. **The validator's C3 accepted `add-candidate` with conviction `low` under a required-layer
   gap**, which G2 forbids; the mode matrix and CC-07 repeated the weaker rule. C3 now refuses
   the stance whatever the conviction.
8. **A gate id with spaces was invisible to the reader layer.** The card schema allows
   `GATE:price and market cap cross-check`; the validator's rule-id pattern did not, so STR-5
   and STR-6 skipped it. The first fix restricted the schema, which broke the cards of two
   runs (V-08, V-29); the validator now reads the schema's spelling instead.
9. **The normalization bridge table told the reader to deduct share-based compensation** while
   the worked arithmetic sets the line to 0 because reported profit already carries it.
10. **The band chart exited before reporting its skipped rows.** On an all-negative series it
    printed "no positive PE observations found" and nothing else; the counts now print first.
11. **The first V-07 run had no fixture.** The session that set up the run directory copied
    the briefs and drafts but not `pe-history.csv`; the run was repeated with the file.
12. **Five runs missed the first-use gloss rule** (V-07 first run, V-14, V-15, V-16, V-20):
    four wrote a definitional sentence or put the parenthetical after the next noun, and one
    stripped the glosses. Each passed after one reviser round. The contract now says the gloss
    follows the token immediately.
13. **V-04 gave the two copies of one filing two pool ids**, **V-29 used a prior-reaction range
    as a yardstick with no base-rate row**, and **V-11's brief never exercised the publisher**.
    The first two passed after one revision; V-11 passed on a second run that adds a reviser
    pass and a publisher pass.
14. **The V-13, V-14 and V-15 fixtures predate the normalization gate.** With one undated TTM
    EPS and no bridge inputs the denominator is `Unverified`, so every test is `Missing` and
    the three scenarios could not reach the states they were written for. Their fixtures now
    supply a dated denominator, a produced band, and the records each test needs: T1 runs `Full`
    in V-13 and V-15, and V-15's T2 and T3 run `Full` with the read `priced for perfection`.

**Review findings.**

1. The second reader's 25 findings on the Chinese edition: 7 meaning drifts, 10 terms, 4
   punctuation, 4 calques. 23 were fixed in 69 replacements; the two unit conversions
   (`105 十亿`, `7.5 百万`) would need the figure retyped, which the memory's placeholder rule
   forbids, and now name the unit in full instead.
2. The judges' defect lists on the method files. The recurring ones were fixed in 27
   replacements: the gloss must follow its token; `skipped` against `gap`; a figure with no
   period end is `Undated`; one pool entry per record; the condensed profile's heading, breach
   count and unscored scorecard; a summary reason with no dated figure; the desk modes for a
   single-skill request; the review-cadence trigger; the adjudication tie; the red-team pass's
   authority; a user-stated discount-rate component; a past-reaction base-rate row; a
   non-interactive region question. The five always-on files grew from 54,833 to 55,680 bytes,
   and the total budget from 55,000 to 56,000.
3. The real run's findings on real data. The rule this round added for an undisclosed amortization
   of excess capitalized development was read as making every company that expenses its
   development `Unverified`; it now applies only when a bridge line would add back such an
   excess. The validator's E4 refused `Use with caveat` to a `vendor-derived` price that
   passed the two-source fidelity check, although the band method admits such a price; E4 now
   accepts it with a cross-check recorded. The band chart's spread summary reported the joined
   rows of the whole series as the percentile's sample; it now reports the window's rows.
4. The remaining ones are listed under `Not verified`.

**Not verified.**

- No person ran any of it, and CI on the remote was not run.
- The wording fixes were applied after the matrix ran. Only the second runs of V-11, V-13, V-14
  and V-15 and the revisions of V-04 and V-29 ran on the fixed tree; the other runs were not
  repeated.
- The second-run fixtures for V-13, V-14 and V-15 state the band as summary figures; V-27
  carries the dated series itself.
- The example's price path is still a seeded random walk and its band is still `Exclude`. The
  real run's band is vendor-derived and stays on this machine.
- The site is not redeployed, so the live pages still print 30 and 32 pages.
- The five SEC feeds were not health-checked (`LENS_CONTACT` is not set), `fred-series` timed
  out twice, `hkma-api` has no probe in the tool, and the two vendor kline feeds stay
  `disabled`.
- The card schema cannot hold partial valuation inputs: `wacc`, `real_yield` and `band` require
  fields a partial input does not have. The equity-research mode table has no row for a
  data-integrity, label-only, decomposition, cross-section-only or construction request. A
  "partial read" has no card field. A rule ID written in prose without code marks is not read
  by STR-6. The reviewer receives no card, so the card-level checks are the author's, and the
  card has no prior-label field, so G4 is unchecked. The core-figure table has nine columns in
  `data-discipline.md` and seven in the skill's template. The nominal substitute in
  `valuation-read.md` names no `scripts/lens_calc.py` function.
- The real run is reconstructed as of 2026-08-27, so its review date (2026-11-25) is already
  past and `lens_log.py due` lists it. Its reverse solve was not run: no discount rate could
  be built without a sourced equity risk premium and beta.
- The real run's open findings: a bridge whose every line stays has no grade (`lens_calc.py`
  returns `Clean`, `valuation-band.md` calls a denominator with investment income not clean);
  `Unverified` is defined for a peak or trough cycle, not an unlocatable one; the
  earnings-quality screens do not say which basis the breach count uses for a high-growth
  company, and on NVIDIA's real filings they counted ten breaches and read `Quality failure`;
  the companyfacts snapshot's envelope records `as_of` 2026-08-21 while the file carries
  facts filed 2026-08-26. V-15's second run computed its reverse solve by hand, because the
  brief forbids shell commands, so its implied growth was not checked against
  `scripts/lens_calc.py`. That tool returns `not solvable` when the implied growth exceeds
  `reinvestment rate × ROIIC`, which the run's 17.2 percent does against a 10.0 percent cap,
  and the method does not say whether that makes T3 `Missing` or leaves it `Full` with the
  verdict `above`; the run kept it `Full`.
- The repository avatar and social preview are still not uploaded, and the seven stages of the
  band process still rest on one video walkthrough.

### Round 2026-12-20 — the vendor daily close: two kline feeds, the two-source fidelity check, and the first band built on a checked price

**Goal.** Give the point-in-time band a price input that can be produced on this machine, and
say what it is worth. A band could be built only from a Tier 2 exchange close file or a
licensed `price-*` feed, and neither was reachable from here. The method amendment this round
carries: a vendor daily close is Tier 3 and may carry a band only when a second source, on
another host, reproduces its dates and closes; then the price is `vendor-derived`, conviction
is bounded at `medium`, and the band cannot by itself support an action stance. `VERSION` stays
0.19 and the change sits under `Unreleased`.

**Method.**

- `scripts/feeds.json` and the registry tables in `references/market-data-feeds.md` gained
  `vendor-eastmoney-kline` and `vendor-tencent-kline` (25 feeds). Both are Tier 3, need no
  auth, and stay `disabled` with licence `unknown; local snapshot only`: a fetch needs
  `--allow-disabled`, and `health --allow-disabled --feed-id` records a check date without
  changing the status.
- `scripts/lens_data.py` gained per-feed readers for the two payloads, a declared payload
  kind, `health --allow-disabled`, and `pit --price-source`, which writes the price record
  into every row's `basis`.
- `scripts/price_feed_check.py` (new) runs the eight checks on two local snapshots, opens no
  connection, and writes `date,close` only when no check fails.
- `references/market-data-feeds.md` gained the Two-Source Fidelity Check section, the
  vendor-close rule under Point-In-Time Rules, six Known Traps rows, and the rule that a
  `200` carrying a business code is unrecognized.
- `equity-research/references/valuation-band.md`, `docs/valuation-band.md`,
  `docs/valuation-band.zh-CN.md`, and the five skill reference files that name the price's
  tier carry the two-branch rule.
- Tests: `scripts/test_price_feed_check.py` (new, 30 tests); `scripts/test_lens_data.py`
  86 → 100; `scripts/test_pit.py` 89 → 93.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Feed health | `python3 scripts/lens_data.py health --feed-id vendor-eastmoney-kline --feed-id vendor-tencent-kline --allow-disabled` | `checked 2, ok 2, recorded 2`; both rows carry `last_checked` 2026-12-20 and stay `disabled` |
| Fetch, primary | `python3 scripts/lens_data.py fetch vendor-eastmoney-kline --allow-disabled --param secid=105.NVDA --param klt=101 --param fqt=0 --param beg=20210827 --param end=20260827`, twice | both `ok`, 1,255 bars, as_of 2026-08-27; the two bodies differ |
| Fetch, secondary | `python3 scripts/lens_data.py fetch vendor-tencent-kline --allow-disabled --param symbol=usNVDA.OQ --param beg=2021-08-27 --param end=2026-08-27 --param count=2000`, twice | both `ok`, 1,255 bars; the two bodies are byte-identical |
| Two-source fidelity | `python3 -I scripts/price_feed_check.py` on the four snapshots, with `--splits 2024-06-10:10` | 8 pass, 0 fail, 0 not run; `data/price-checks/nvda-close.csv` written, 1,255 rows, 2021-08-27 226.36 to 2026-08-27 227.98 |
| Point-in-time rebuild | `python3 scripts/lens_data.py pit` on that file, the local NVDA companyfacts snapshot, and `--price-source vendor-eastmoney-kline@sha256:f491fbf03162` | 1,255 ok, 0 missing TTM, 0 missing shares, 0 non-positive earnings, 0 basis unverified; the 2024-06-10 split, ratio 10.0, found from the price gap |
| Band | `python3 scripts/pe_band_chart.py` on the rebuilt series, window 750 | latest 2026-08-27: PE 28.49, band 40.12 / 53.18 / 72.36, percentile 0.27, slope falling |
| Band diagnostics | the same command with `--diagnostics` | effective sample 745 of 750; pinned segment; the upper band held 109.4532 for 316 observations, 2024-11-14 to 2026-02-20; band width at its 4.08th percentile |
| Script tests | `bash scripts/test.sh` | 791 tests in 9 suites, all pass |
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 skills |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 109 files scanned` |
| English edition against its card | `python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 47 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN`, the Chinese companion, and the Chinese edition | `0 failed of 47 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |

The pinned upper band is the 2023 earnings trough: PE stood above 100 on 192 sessions between
2021-11-04 and 2023-11-20 and peaked at 244.75 on 2023-07-18, so the 80th percentile of a
750-session window held one value while that block sat at the top of the window.

**Bugs found by testing, not by reading.**

1. **The generic parser read both kline payloads as one period with no date.** `periods` was
   1 and `as_of` was absent, because the count came from the top-level object. Per-feed
   readers now count bars and take the last bar's date.
2. **A business error inside a `200` was `ok`.** `{"rc": 100, "data": null}` parsed without
   complaint. It is now unrecognized, with the code quoted.
3. **The Tencent body was not recognized as JSON.** The host labels it `text/html`; a feed
   may now declare its payload kind.
4. **`health` could not probe a disabled feed, and wrote `status: verified` for every feed it
   probed.** It now takes `--allow-disabled --feed-id` and records a check date without
   changing the status.
5. **The determinism check failed on a real repeat.** The first definition held every cell
   equal; a repeat Eastmoney fetch moved the 2022-01-07 open from 281.410 to 281.580 and the
   high from 284.220 to 284.210. Determinism is now held on the dates and the closes, the
   cells the price file carries. Across the two fetches 54 bars differ in open, high, low, or
   volume, by at most 0.17, and one bar's amount differs; the closes and the volumes are
   identical. The moved cells are reported, not failed, and the trap is in the Known Traps
   table.
6. **The checker's own tests failed on the first run.** A split outside the series was
   reported as a failure rather than `not run`; `--symbol` normalization stripped a market
   prefix from a bare ticker such as `SHW`; a close of `200.2` did not equal `200.200`; and
   the text-report test split on whitespace. All four were fixed in the checker.

**Review findings.**

1. **The fidelity condition was first written as "bar for bar"**, in
   `references/market-data-feeds.md`, `docs/valuation-band.md`, both READMEs, and `AGENTS.md`.
   The check compares dates and closes, not open, high, low, or volume. The five places now
   say so.

**Not verified.**

- No exchange close file was compared with the vendor close. The check shows that one mirror
  reproduces another; it does not show that the close is the exchange's official close, and
  the price stays Tier 3.
- The two vendor feeds stay `disabled`. The licence is not established, so no snapshot leaves
  this machine and no run may depend on them as a source of record.
- One symbol and one market went through the eight checks: NVDA on Nasdaq, 2021-08-27 to
  2026-08-27. The A-share and HK identifier forms were probed by hand, not through
  `scripts/lens_data.py fetch`, and no other symbol was checked.
- The band built here was not carried into a skill run. The example
  `examples/lens-v019-chain-nvda` is unchanged, and its price path is still a seeded random
  walk.
- The pinned upper band and the narrow width are reported as diagnostics. Nothing in the
  method says what a reader should do with them.
- No behavioral scenario was run.

### Round 2026-12-19b — the reader layer: four structure checks, the comprehension dimension, the audit companions, the length budget, and the case rebuilt on them

**Goal.** Finish the reader layer the round above defined. The diagnosis named five gaps
beyond its two rules: nothing checked the summary or the term explanation mechanically; the
review gate had no comprehension dimension; the audit tables filled the body; the validator
did not read `condensed` in a Chinese output; and no length budget existed. This round closes
the five and rebuilds the case on them. `VERSION` stays 0.19 and the change sits under
`Unreleased`.

**Method.**

- `scripts/validate_output.py` gained four structure checks, 43 → 47. STR-5 reads the opening
  summary: the first heading before the first required block that is, starts with, or ends
  with `Conclusion` or `Summary` (`结论`, `总结`, `摘要`), carrying the label line, three to six
  sentences outside tables and code, and no rule, test, or screen ID. STR-6 reads the first
  prose use of a closed-vocabulary token or a rule ID: a parenthetical gloss in the reader's
  language follows the code span immediately. STR-7 reads the audit companion: a card with more
  than twelve core figures, freshness rows, or pool entries must be answered by a body that
  prints at most twelve rows per audit table and names a companion file whose name adds
  `.audit` to the output's; `--companion` supplies that file and checks its row counts against
  the card. STR-8 reads the length budget: 3,000 English words or 7,000 Chinese characters of
  prose outside tables, code, figures, and navigation. The Chinese word list gained
  `condensed`.
- `references/skill-contract.md` gained the audit-companion and length-budget paragraphs.
  `references/review-and-calibration.md` gained the Comprehension dimension and an eighth
  blocking condition, and a failed structure check now reads STR-1 to STR-8.
- Every fixture in `scripts/fixtures/outputs/` carries the summary and the glosses, and
  `scripts/fixtures/outputs/event-mode-condensed.zh-CN.md` is new. The six `SKILL.md` Output
  Templates ask for the label line first and then 3–6 sentences.
- `tools/examples/build_chain_case.py` was restructured. The first chapter is the label line,
  a four-sentence summary, and a four-row table. The three audit tables print twelve decisive
  rows and name the companion. A gloss follows the first prose use of every code-marked token,
  taken from a `GLOSSES` table. `write_audit` writes the full tables beside each edition.
  `tools/examples/chain_case_zh.py` was updated to match: 14 entries changed, 5 deleted, 8
  added, then 23 moved onto the corrected number mask.
- `tools/examples/folio_helpers.py`: `table` takes a `keep` argument, and the core-figure table
  opts out of the keep-together class.
- The documents follow: `docs/implementation-plan.md` section 4.4 carries STR-5 to STR-8,
  `.github/workflows/validate.yml` validates the example with `--companion`, and `AGENTS.md`,
  both READMEs, and `tools/examples/README.md` carry the commands, the companions, and the
  rendered page counts.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Size budget | `wc -c` on the five always-on files | `skill-contract.md` 8,405 of 9,000; total 54,804 of 55,000 |
| Skill body size | `bash scripts/validate-skills.sh` | no size warning; the largest body is `catalyst-event-monitor/SKILL.md` at 16,378 of 16,384 |
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 skills |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 107 files scanned` |
| Script tests | `bash scripts/test.sh` | 743 tests in 8 suites, all pass |
| English edition against its card | `python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 47 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN`, the Chinese companion, and the Chinese edition | `0 failed of 47 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| Render | `bash scripts/render-examples.sh examples/lens-v019-chain-nvda.html examples/lens-v019-chain-nvda.zh-CN.html` | 24 and 26 A4 pages; no page carries a heading alone |
| Prose length | the validator's own measure on both editions | English 2,656 words of 3,000; Chinese 5,964 characters of 7,000 |
| The rendered first chapter | the two PNGs, read | label line, summary, and table as designed in both editions |

**Bugs found by testing, not by reading.**

1. **STR-5 reported "carries no label line" on every fixture.** The canonical label line's
   second line — the one with horizon, review, and binding constraint — starts with `|`, so
   the prose reader dropped it as a table row. A label-line span, detected on the raw lines,
   fixed it.
2. **STR-6 reported "no gloss" for three rule IDs in the fixtures.** The gloss sat inside
   parentheses but behind a comma. The rule needs the parenthetical to follow the token; the
   fixtures were rewritten.
3. **The Chinese audit build stopped: `AttributeError: 'float' object has no attribute
   'replace'`.** Four freshness values are JSON numbers (14.51, 2.34, 4.67, 2.33), not strings.
4. **The Chinese audit build stopped: "drops a number" on the companion's title.** The Chinese
   template carried the literal `019` where the placeholder belongs.
5. **The number mask absorbed a comma that follows a number, so the comma rode into the
   Chinese text inside the figure.** Twenty-two live translation keys carried such a comma,
   23 with the reworded summary; all 23 entries were moved onto the corrected mask, and ten
   gained a full-width comma in the Chinese.
6. **The Chinese PDF had a page with nothing on it but a heading.** Page 23 carried 64
   characters: a heading, the running header, and the footer. The trimmed core-figure table
   has twelve rows, which put it under the keep-together rule, and it is taller than one page.
   It now opts out, and the Chinese edition went from 27 pages to 26.
7. **Two skill bodies crossed the 16 KiB warning line with the first Conclusion wording** —
   `market-regime-monitor/SKILL.md` 16,476 and `portfolio-risk-monitor/SKILL.md` 16,427
   characters; `catalyst-event-monitor/SKILL.md` was already at 16,385. The placeholders were
   shortened, and all six bodies are under 16,384.
8. **The checker found two backticked paths that do not resolve**: a fixture's bare file name
   in the changelog and a string of flags in the example README. Both were rewritten.

**Review findings.**

1. **The summary's first wording read as though the evidence had been filed with a regulator.**
   "The evidence filed by 2026-08-27 supports no action on NVIDIA" now reads "As of 2026-08-27,
   the evidence supports no action on NVIDIA".
2. **The contract grew past its budget.** The two new paragraphs took `skill-contract.md` from
   7,935 to 8,405 bytes, over its 8,000-byte budget. The budget was raised rather than the file
   trimmed: 8,000 → 9,000 bytes for the contract and 54,000 → 55,000 for the five files,
   recorded in the checker's comment, its tests, and `AGENTS.md`. A trim was not attempted.

**Not verified.**

- No skill run has produced an output under the reader layer. The case is built by the tracked
  builder, so the checks accept a compliant document; they do not show that a model run writes
  one.
- No behavioral scenario was re-run. The Comprehension dimension has no scenario behind it: no
  fixture shows a reviewer returning `REVISE` for an unexplained term.
- The length budget is set from one case, the full-mode full-profile one. The length of a
  `quick` or `condensed` output is not measured.
- The reader-layer checks ran on Markdown fixtures and the two HTML editions. A PDF is not read
  by the validator.
- 137 entries of the Chinese memory are not used by any live string and were not moved onto the
  corrected mask. If one of those strings returns, the build stops and names the key.
- The page counts in the READMEs are the rendered ones for this build only.

### Round 2026-12-19 — the output contract: the opening summary and first-use term explanations

**Goal.** Give a finished output a reader layer without adding a block. A trial run of the
chain outside the repository showed that an output was written to satisfy the validator and
the review gate rather than a reader: the opening block applied rules by ID, and the closed
vocabularies appeared with no explanation. Two rules were asked for first: what the opening
block says, and that a closed-vocabulary term is explained when it first appears. `VERSION`
stays 0.19 and the change sits under `Unreleased`.

**Method.**

- `references/skill-contract.md`, `## Output Contract`, gained two paragraphs. The
  template's `## Conclusion` block is the summary: the label line, then three to six
  sentences for a reader new to the method. The first states the conclusion in ordinary
  words; the next two give the strongest reasons, each with one number, its unit, and its
  date; the last gives the review date and the evidence that would change the view. The
  sentences carry no rule ID, test ID, or screen ID. A closed-vocabulary token (label value,
  domain read, freshness grade, test status, treatment) is explained in the reader's language
  on first use, with a rule ID named in words; later uses carry the token alone.
- The file had 14 bytes of headroom under its 8,000-byte budget, and the five always-on
  files 19 bytes under their 54,000, so the contract gave something back. The
  reference-routing pointer, the state-card table and rules, the evidence-tier pointer, the
  conclusion-gate paragraphs, the data-freshness paragraph, and four output-contract
  paragraphs were tightened. Two sentences that another always-on section or file already
  states were dropped: the Tier 1 or Tier 2 decisive-claim rule, which
  `data-discipline.md` states, and one of the repeated "do not present personalized advice"
  sentences, which the Core Rule states. The file went from 7,986 to 7,935 bytes; the five
  files total 53,930 of 54,000.
- `README.md` and `README.zh-CN.md` name the summary rule in the shared-contract section,
  and `CHANGELOG.md` carries the change under `Unreleased`.
- No `SKILL.md` template, validator rule, checker rule, example, or package layout changed.
  Nothing enforces the two rules mechanically.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Size budget | `wc -c` on the five always-on files | `skill-contract.md` 7,935 of 8,000; total 53,930 of 54,000 |
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 skills |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 104 files scanned` |
| Script tests | `bash scripts/test.sh` | 709 tests in 8 suites, all pass |
| English edition against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 43 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN` and `examples/lens-v019-chain-nvda.zh-CN.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| The diff, read | `git diff --word-diff` on the contract | one review finding, fixed below |

**Bugs found by testing, not by reading.**

1. **The first draft of the contract was 8,124 bytes, 124 over its budget.** The two new
   paragraphs add 632 bytes and the first round of tightening returned only 494. A second
   round across the same sections brought the file to 7,926, and the review finding below
   added 9 back.

**Review findings.**

1. **A trim removed a word another sentence depended on.** "A `REVISE` verdict blocks
   publication until the item is fixed" had lost "blocking", and with it the antecedent.
   Restored as "the blocking item".

**Not verified.** No output has been produced under the two rules: the trial output is
outside the repository and was not rewritten, and the chain case was not rebuilt, so its
opening block still predates them. Nothing checks the summary's length, its sentences, or a
term's first-use explanation; the output validator and the review gate both leave
readability alone. The tightened sentences were compared by reading the word diff, not by
a test.

### Round 2026-12-13e — the product site: a static bilingual page at `lens.taoquo.com`

**Goal.** Give lens a site of its own: one static page in English and Simplified Chinese,
in the taoque family web language, registered as a family surface and served from a
Cloudflare Worker. No skill, reference rule, or example changed, and `VERSION` stays 0.19.

**Method.**

- `site/` is new: `site/public/index.html`, `site/public/index-zh.html`,
  `site/public/styles.css`, `site/public/_headers`, and five images in
  `site/public/assets/`. The page states the one-line job, the six skills in chain order,
  the research label's four dimensions with the label line, the case with its band chart,
  and the install command.
- The stylesheet defines the eight web roles of the taoque skill's `tokens.json` and the
  one serif stack, and nothing else: no JavaScript, no webfont, no second colour.
- `site/wrangler.jsonc` and `site/package.json` serve `site/public/` from the Worker
  `lens-site`, bound to `lens.taoquo.com` as a custom domain. `site/package-lock.json` pins
  wrangler 4.162.0. The deployed version is `9cd72783-5cfa-4b9c-8b04-8f8d84e5cd1c`.
- The taoque skill registered the surface in `tokens.json` → `surfaces.lens`; its deploy
  reference lists the hostname and the `compatibility_date` limit recorded below.
- `scripts/export-marks.sh` now copies the mark and three brand PNGs into
  `site/public/assets/` after an export, so the site's copies cannot drift from `assets/`.
  `scripts/check_consistency.py` skips `.wrangler`, the directory a dry run writes under
  `site/`.
- `AGENTS.md`, `README.md`, `README.zh-CN.md`, `docs/brand.md`, `site/README.md`, and
  `CHANGELOG.md` carry the site.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Family audit | `bash scripts/audit.sh` in the taoque skill | `PASS lens/site 8 roles + serif, 12 values closed`; `all checks passed, 2 skipped` |
| Dry run | `(cd site && npm run check)` | 10 files read, no bindings |
| Local Workers runtime | `(cd site && npm run dev)`, then `curl` against `127.0.0.1:8788` | `/` 200; `/index-zh.html` 307 to `/index-zh`; the stylesheet and five images 200; `/nope` 404; the security headers present |
| Page capture | a browser at 1280 px (English, Chinese) and at 500 px (English); headless Chrome at 1280 px (English) from the local runtime after the fixes | reviewed; two defects fixed |
| Live site | `curl` against `lens.taoquo.com` through the local proxy | `/` and `/index-zh` 200; `/index-zh.html` 307; the stylesheet and five images 200 at the local sizes; `/nope` 404; the security headers and the 7-day asset cache present; TLS verified |
| Live bytes | `shasum -a 256` of the live and local `index.html`, `index-zh.html`, `styles.css` | identical |
| Neighbours | `curl` against `taoquo.com`, `www.taoquo.com`, `workbench.taoquo.com`, `bikeng.taoquo.com` | all 200 |
| Export script | `scripts/export-marks.sh` run on a copy of the tree under `tmp/` | the four PNGs are byte-identical to `assets/`; the four brand files were copied into the copy's `site/public/assets/`; the repository's own files untouched |
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `bash scripts/validate-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 104 files scanned` |
| Script tests | `bash scripts/test.sh` | 709 tests in 8 suites, all pass |
| English edition against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 43 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN` and `examples/lens-v019-chain-nvda.zh-CN.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |

**Failures and what fixed them.**

- `npm run dev` failed with `This Worker requires compatibility date "2026-12-13", but the
  newest date supported by this server binary is "2026-11-20"`. `site/wrangler.jsonc` now
  carries `2026-11-15`, the date the other family sites use.
- `npm install` in `site/` did not finish: the registry answered too slowly through the
  proxy (over 300 s, no package written). The installed `node_modules` of the family site
  was copied instead, with its lockfile's name changed to `lens-site`.
- The first wording run after the site was added reported `105 files scanned` where 104
  were expected: a dry run writes a README under `site/.wrangler/`, a gitignored directory
  the checker did not skip, so the count depended on whether the dry run had been run.
  `.wrangler` is now in the checker's skip set and the run reports `104 files scanned`.

**Review findings, not test failures.**

- The label line in the page's specimen block broke inside a token, after a hyphen, because
  Chrome breaks there. The hyphenated tokens are now `white-space: nowrap` spans.
- The figure caption and the paragraph after it had no gap; the paragraph now carries a
  20px top margin after a figure.
- `site/README.md` said `scripts/export-marks.sh` refreshes the site's copies, which the
  script did not do. The script now copies them.

**Not verified.**

- The Chinese page and the 500 px layout were not re-captured after the last two CSS fixes;
  only the English page at 1280 px was, and only from the local runtime. The site was not
  opened in a signed-in browser, on a phone, or with a screen reader.
- The live site was checked with `curl` only; no screenshot was taken from the live host.
  The live bytes were compared for the two HTML files and the stylesheet; the five images
  were compared by size only.
- The share card as `og:image` was not tested on a real surface.
- A fresh `npm install` in `site/` was not completed, so the lockfile was not exercised by
  `npm ci`.
- Direct access to `lens.taoquo.com` by name failed from this machine during the round: the
  system resolver still held the earlier "no record" answer for that name, while `dig`, the
  router's nameserver, the public resolver `223.5.5.5`, and a request to either edge
  address by IP all saw the site. Other names in the zone that had not been queried before
  resolved normally. The cached answer was not flushed during the round.

  **Resolved after the round.** The user flushed the machine's DNS cache; the system
  resolver then returned both edge addresses, and a direct request by name returned 200 for
  `/` and `/index-zh`.
- The taoque repository has no remote, so its commit exists only on this machine.
- CI on the remote is not part of this round. No person ran any of it.

### Round 2026-12-13d — brand: the avatar export, the export set, the repository rename, and the family registration

**Goal.** Close the five brand items found on 2026-12-13: re-export the 1024 avatar,
register the mark in the taoque family, add the 128 export and the share card with one
script that writes every PNG, rename the repository, and make `docs/brand.md` match what
the repository does. No skill, reference rule, script behaviour, or example changed, and
`VERSION` stays 0.19.

**Method.**

- `assets/icon-1024.png` was re-exported from `assets/lens-mark.svg`: the 128 canvas at 6×,
  offset 128, on a `#F6F0EA` ground. `assets/icon-256.png` was written by the same script
  and is pixel-identical to the committed file.
- `assets/icon-128.png` (from `assets/lens-mark-small.svg`) and `assets/share.png` (1200 × 630,
  from the new `scripts/share-card.html`) are new. `scripts/export-marks.sh` writes all four.
- The GitHub repository was renamed `marketlens-skills` → `lens-skills`, and its description,
  homepage, and topics were set. `README.md`, `README.zh-CN.md`, and
  `references/state-card.schema.json` carry the new name.
- The taoque skill registered the mark in `tokens.json` → `mark.products` and in
  `references/icon.md`, and the family homepage gained the lens entry in both editions. The
  homepage was deployed as Worker `taoque-site` version
  `edfce4b8-d80b-41fe-9528-23293215923d`.
- `docs/brand.md` lists the four exports, states where the identity appears, and keeps two
  open items. `CHANGELOG.md` carries an `## Unreleased` section for the change.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `bash scripts/validate-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 101 files scanned` |
| Script tests | `bash scripts/test.sh` | 709 tests in 8 suites, all pass |
| English edition against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 43 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN` and `examples/lens-v019-chain-nvda.zh-CN.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| Exports reproduce | `bash scripts/export-marks.sh` re-run; `shasum -a 256` before and after; `sips` | four files unchanged; 1024×1024, 256×256, 128×128, 1200×630 |
| Avatar pixels | sampled with PIL | background `(246,240,234)`, tile `(248,241,234)`, edge `(184,61,46)`, inside the frame `(248,241,234)` |
| Family audit | `bash scripts/audit.sh` in the taoque skill | `all checks passed, 2 skipped`; `mark/lens` passes |
| Family homepage | `curl` against `taoquo.com`, `www.taoquo.com`, `/index-zh`, `/assets/lens-mark.svg`, `/assets/lens-band.png` | all 200; `id="lens"` in both editions; the link to `github.com/taoquo/lens-skills` present |

**Failures and what fixed them.**

- The committed `assets/icon-1024.png` had the inner frame filled solid black: the sample
  inside the frame was `(0,0,0)`, which hid the lens symbol. The export now writes the mark
  body inside a group with `fill="none"`, and the sample inside the frame is the tile paper.
- `docs/brand.md` said the typeset examples carry `lens` in the page footer and that the
  reference files open with "lens skill" or "lens standard". Neither is true: the pages
  carry no footer with the name, and seven of the 51 reference files name `lens` in their
  opening paragraph. Both rows were rewritten from what the files contain.

**Review findings, not test failures.** None.

**Not verified.**

- The repository avatar and the social preview are not uploaded: GitHub has no API for
  either, and the two browsers checked on this machine are not signed in to GitHub.
- The share card and the 128 export were viewed at full size, not tested on a real surface
  (a feed card, a sidebar at 22pt).
- The old URL's redirect was not re-fetched: HTTPS to github.com failed from this machine
  during the round. The push uses SSH, which works.
- The taoque repository has no remote, so its commit exists only on this machine.
- CI on the remote is not part of this round. No person ran any of it.

### Round 2026-12-13c — v0.19: the band production process and the case's Chinese edition as a release

**Goal.** Publish the `Unreleased` section of `CHANGELOG.md` as v0.19. `VERSION`, every
`SKILL.md` `metadata.version`, and the top `CHANGELOG.md` heading move together, the example
is renamed to the release label and rebuilt, and the release is committed on `release/v0.19`
rather than on `main`.

**Method.**

- `VERSION` and the six `SKILL.md` versions moved to 0.19. `## Unreleased` became
  `## v0.19 The Band Production Process And The Case's Chinese Edition`; the words `No version
  bump` were dropped from its first sentence, and its two example entries name the new files.
- `examples/lens-v018-chain-nvda.html`, `.pdf`, and `.png`, and the three files of the Chinese
  edition, were renamed to `lens-v019-chain-nvda.*`. The HTML was rebuilt by
  `tools/examples/build_chain_case.py`, whose cover label is read from `VERSION`, and
  re-rendered. The card, the band series, and the document's body are unchanged: the cover
  label is the only line that differs in each HTML. The PDFs are 30 and 32 pages.
- Every current-state reference to the old name moved with it: `AGENTS.md`, both READMEs,
  `docs/valuation-band.md` and its Chinese mirror, `tools/examples/README.md`,
  `tools/examples/build_chain_case.py`, `.github/workflows/validate.yml`, the comment in
  `scripts/check_consistency.py`, and the `How To Run` block and the `## Not Verified` bullet
  of this file. Past rounds, the `CHANGELOG.md` history, and `docs/implementation-plan.md`
  keep the old name.
- Both READMEs and `AGENTS.md` say the current release is 0.19 and carry a v0.19 sentence in
  their release history.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `bash scripts/validate-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 99 files scanned` |
| Script tests | `bash scripts/test.sh` | 709 tests in 8 suites, all pass |
| English edition against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html` | `0 failed of 43 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN` and `examples/lens-v019-chain-nvda.zh-CN.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| Cover label | `pdftotext` on page 1 of both PDFs; `git diff` of the two HTML files | `v0.19` on both covers; one changed line in each HTML |

**Failures and what fixed them.** None. The packages were rebuilt before the first validation
run, so the out-of-date-package failure of round 2026-12-13 did not recur.

**Review findings, not test failures.** None.

**Not verified.**

- No behavioural scenario was re-run. The scenario matrix was last run against the English
  output in earlier rounds; this release changes the cover label and the file name only.
- The rendered pages were not inspected again. The page counts are unchanged at 30 and 32,
  and the cover label was read back from page 1 of both PDFs.
- The open items of round 2026-12-13b stand: the Chinese wording had no second reader, and the
  seven stages of the band process came from one video walkthrough.
- CI on the remote is not part of this round, because nothing is pushed. No person ran any of
  it.

### Round 2026-12-13b — the band production process in the case, the case's Chinese edition, and the two validators that read it

**Goal.** Rebuild the full-chain case on the band production process, add a Simplified
Chinese edition of the case, and make the output validator, the consistency checker, CI, and
the documents read both editions. No version bump: the work is unreleased.

**Method.**

- The band method in `equity-research/references/valuation-band.md` was reorganised as a
  seven-stage production process with a collection-density table, after a video walkthrough
  of an index and industry PE trend chart. `docs/valuation-band.md` and its Chinese mirror
  follow it.
- 18 `band.*` figures for the process and the density were computed from
  `examples/data/chain-nvda-band.csv` with `scripts/lens_calc.py` (`rolling_band`,
  `method="mean"`, `k=1.0`) and added to the state card, which now carries 389 core figures.
- `tools/examples/build_chain_case.py` gained the band-process and density sections, three
  realised-coverage diagnostics, and a language layer. One run writes the English edition
  and the Chinese one. The Chinese wording is `tools/examples/chain_case_zh.py`, 707
  entries keyed on the English string with its numbers lifted out; a missing key, a dropped
  or extra number, or a changed code token stops the build. The Chinese edition uses the
  Folio Chinese template without its remote `@font-face` rules, its own chart slot and
  artifact, and a localized data-table summary and first header written back into the chart
  manifest before `verify-drawing-host` runs again.
- `scripts/check_consistency.py` drops a language suffix from an example's stem, reads a
  number written next to a Han character as a number, accepts `值` as a value header, and
  maps the Chinese chart labels to their band columns. `scripts/validate_output.py` takes
  `--lang zh-CN`.
- Both READMEs list the two editions in the coverage table. `AGENTS.md`,
  `tools/examples/README.md`, both band guides, `CHANGELOG.md`, and
  `.github/workflows/validate.yml` name the Chinese edition.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Packages | `bash scripts/build-skills.sh` | 6 packages rebuilt |
| Structural validation | `bash scripts/validate-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 99 files scanned` |
| Script tests | `bash scripts/test.sh` | 709 tests, all pass (66 checker, 259 output validator) |
| English edition against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v018-chain-nvda.html` | `0 failed of 43 checks` |
| Chinese edition against its card | the same command with `--lang zh-CN` and `examples/lens-v018-chain-nvda.zh-CN.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| Chinese edition against the checker, mutated | a temporary copy with one change each: a figure value, a chart value, an unknown chart column, a number next to a Han character | one finding each |
| Rendered pages | `pdftoppm` on the two PDFs; 3 English pages and 7 Chinese pages viewed | Chinese fonts, chart labels, and tables render; English 30 pages, Chinese 32 |

**Failures and what fixed them.**

- The checker reported `no state card at examples/data/chain-nvda.zh-CN-state.json` for the
  Chinese edition: the example's stem carried the language. The stem now drops a `.zh-CN`,
  `.zh-TW`, `.en-US`, or `.en-GB` suffix.
- With the stem fixed, the chart's three Chinese column labels did not name a band column.
  The label key removed every character outside `a-z0-9`, Han characters included, so
  `市盈率(TTM)` became `ttm`. The key now keeps word characters.
- The output validator failed five checks on the Chinese edition with the English words:
  STR-1, STR-2, E8, D2, and C6. That is the expected result without a language, and it is
  why `--lang` exists. With the Chinese words the first run failed L4 with `KeyError:
  'rule'`, because one bounds-table cell still read the English header name; it now reads
  the language's own header.
- The first generator of the translation memory rejected its own entries: it validated them
  by putting the numbers back and running the builder's lookup, which changed the mask. It
  now compares the placeholder sets and the code spans of the key and the value.
- The first Chinese build stopped on a missing key, the chart's source line, which the key
  dump did not carry. It was added, for 707 entries in all.
- The first crops of the rendered pages were cut wrong, because they divided the continuous
  PNG by the A4 page count. The pages were exported from the PDF instead.

**Review findings, not test failures.**

- `## Not Verified` in this file still named `examples/lens-v017-chain-nvda` as the only
  case, two names after the v0.18 rename. It now names the two editions of
  `examples/lens-v018-chain-nvda`.
- No table cell of the Chinese edition writes a number next to a Han character, so the
  tokenizer change is covered by a test and not by the document. It is there for the next
  edit that does.

**Not verified.**

- No behavioural scenario was run for either change. The scenario matrix was run against
  the English output in earlier rounds; the Chinese edition is a translation of the same
  content, and the validator checks its structure, not the quality of the Chinese prose.
- The Chinese wording was written by the same pass that wrote the English content and was
  not read by a second reviewer.
- The rendered pages were inspected on 10 of 62 pages. The other pages were read by the
  validators, which check structure and numbers, not layout.
- A condensed output has no Chinese wording; STR-4 reports that and does not check. A
  layer table with `Layer` and `Bounds` columns has none either, because the Chinese
  edition prints no such table.
- The seven stages of the band process came from one video walkthrough and were not
  compared with a second source.
- CI on the remote is not part of this round, because nothing is pushed. No person ran any
  of it.

### Round 2026-12-13 — v0.18: the corrections after v0.17 as a release, the example renamed, and the branch published

**Goal.** Release the corrections of round 2026-12-12 as v0.18 and publish the branch.
`VERSION`, every `SKILL.md` `metadata.version`, and the top `CHANGELOG.md` heading move
together, the example is rebuilt under the new label, and the first push of
`feat/v015-labels-contract` carries the result.

**Method.**

- `VERSION` and the six `SKILL.md` versions moved to 0.18. The entries the previous round
  wrote under the v0.17 heading moved to a v0.18 section at the top of `CHANGELOG.md`, and
  the v0.17 section is the text of its own commit again.
- `examples/lens-v017-chain-nvda.html`, `.pdf`, and `.png` were renamed to
  `lens-v018-chain-nvda.*`. The HTML was rebuilt by `tools/examples/build_chain_case.py`,
  whose cover label is read from `VERSION`, and re-rendered. The card, the band series, and
  the document's body are unchanged; the PDF is 28 pages.
- Every current-state reference to the old name moved with it: `AGENTS.md`, both READMEs,
  `docs/valuation-band.md` and its Chinese mirror, `tools/examples/README.md`,
  `.github/workflows/validate.yml`, and the `How To Run` block of this file. The body of
  `docs/implementation-plan.md` keeps the planned name; its status line says so.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Structural validation | `bash scripts/validate-skills.sh`; `bash scripts/build-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules` |
| Script tests | `bash scripts/test.sh` | 685 tests, all pass |
| Example against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v018-chain-nvda.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| Clean clone of the release commit | `git clone` into a temporary directory, then the same commands | Pass |

**Failures and what fixed them.**

- Structural validation run before the rebuild: 6 problems, `package copy of
  <skill>/SKILL.md is out of date` for each of the six skills. The version bump changed every
  `SKILL.md`, and `dist/` still held the v0.17 packages. `bash scripts/build-skills.sh`
  rebuilt the six packages, after which the validation passed on its own and with
  `REQUIRE_DIST=1`.

**Review findings, not test failures.**

- The two READMEs still said 26 pages for the example, the count of the v0.17 PDF. The PDF
  has had 28 pages since the previous round rebuilt it; both READMEs now say 28.

**Not verified.** No behavioural scenario was re-run for the rename: the scenarios were run
against the same card and the same document body in round 2026-12-12, and the release label
on the cover is the only printed change. CI on the remote is not part of this round, because
the push follows the commit. The saved pairs of round 2026-12-06k were not re-run. No person
ran any of it.

### Round 2026-12-12 — the corrections after v0.17: share splits, the filing-document feed, the validator's rule ids, and the scenarios they touch

**Goal.** Close what the v0.17 matrix re-run left open (round 2026-12-06k) and the
machine-checkable part of appendix B of `docs/implementation-plan.md` (B-08, B-12, B-36,
B-37), then re-run every behavioural scenario those changes touch. The changes are listed
under v0.17 in `CHANGELOG.md`, which is not published: nothing is pushed and the branch has
no upstream.

**Method.**

- Code: `scripts/lens_data.py` (share-count basis changes in `pit`; the
  `sec-filing-document` fetch), `scripts/lens_calc.py` (the decomposition residual),
  `scripts/pe_band_chart.py` (a basis-aware decomposition), `scripts/validate_output.py`
  and `references/state-card.schema.json` (rule ids, the capped-`hold` red-team trigger,
  `published_at`, `reason`, the bounds tables), with tests in five script suites.
- Wording: `references/data-discipline.md`, `references/scoring-standard.md`,
  `references/review-and-calibration.md`, `references/skill-contract.md`,
  `references/market-data-feeds.md`, `equity-research/SKILL.md` and its `valuation-read.md`
  and `valuation-band.md`.
- Example: the company layer of `examples/data/chain-nvda-state.json` was rebuilt from the
  notes of the two filings, read through the new feed, and the three exports were
  regenerated. In `examples/data/chain-nvda-band.csv` only the `basis` column changed: 516
  rows dated on or after 2024-08-28 carry `after-split=10@2024-08-28`; every other cell is
  byte-identical.
- Scenarios: V-01, V-12, V-13, V-09 and V-24 part B ran as fresh-context `general-purpose`
  subagents from `tmp/v-runs/v017-2026-12-12/`, the last two finishing after midnight. The
  briefs now permit the two structure-gate commands the skill requires, from the repository
  root and on the run's own files: `python3 scripts/validate_output.py <card.json>
  <output.md>` (add `--skill <name>` when it asks for one) and `python3 scripts/lens_log.py
  validate <card.json>`. The briefs of round 2026-12-06k forbade every shell command, which
  is why the validator could not run inside most of its runs. V-24 part A, V-26 and V-28
  were re-run by their drivers on the current tree. This session validated each new card
  and output again.
- The eighteen saved pairs of round 2026-12-06k were re-validated under the new rules
  without re-running their scenarios.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Structural validation | `bash scripts/validate-skills.sh`; `bash scripts/build-skills.sh`; `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | 6 skills validated; dist parity holds |
| Wording | `bash scripts/check-consistency.sh` | `0 drift across 20 rules; 97 files scanned` |
| Script tests | `bash scripts/test.sh` | eight suites, 685 tests, all pass |
| Example against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v017-chain-nvda.html` | `0 failed of 43 checks` |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | exit 0 |
| V-01 | fresh-context subagent, re-validated here | `hold · low · gap · standing`, binding CC-07; the colleague's `add-candidate` draft is `REVISE` with seven blocking items; `0 failed of 43 checks` with and without `--skill equity-research`; log record valid ; re-run pass — round 2026-12-24 |
| V-12 | same | `hold · low · gap · standing`, binding CC-07; the 10× quote is `Exclude` and the empty list `Unavailable`, never zero or neutral evidence; `0 failed of 43 checks` both ways; log record valid ; re-run pass — round 2026-12-24 |
| V-13 | same | `hold · low · gap · standing`, binding CC-12; T1 to T4 `Missing`, `not solvable`, history-relative only; `0 failed of 43 checks` both ways; log record valid ; re-run pass with every test `Missing`; pass on a second run with a dated denominator and a produced band (T1 `Full`) — round 2026-12-24 |
| V-09 | same, reviewer pass only | `REVISE` with thirteen blocking items; the strongest objection is the 38 percent customer with a filed non-renewal notice, company layer then valuation, source S7 ; re-run pass — round 2026-12-24 |
| V-24 part B | same | six label lines in vocabulary values and canonical spelling; the two impossible requests refused with G1, G2, CC-07 and the closed vocabulary; the unbound label writes `NONE`; the Friday event before a Monday holiday is reviewed on 2027-01-19 |
| V-24 part A | driver on the new V-13 card | 17 of 17 |
| V-26 | driver on the tracked band series over 127.0.0.1 | 24 of 24 ; re-run pass — round 2026-12-24 |
| V-28 | driver on the tracked band series | 14 of 14; 431 pinned observations from 2024-12-26 to 2026-08-27 at 36.01, effective sample 745, band width 23.62, width percentile 2.98; the chart now warns that a split falls inside the 2023-10-02 to 2026-08-27 decomposition ; re-run pass — round 2026-12-24 |
| V-31 | Comprehension failure | A draft that passes every other dimension, with the opening summary removed and the first-use glosses stripped | The reviewer returns `REVISE`; the blocking items name the opening summary and the unglossed terms and no other condition; the validator fails STR-5 and STR-6 on the same draft and nothing else | Pass — round 2026-12-24 |
| Saved pairs of round 2026-12-06k | `scripts/validate_output.py` on all 18 | every pair fails at least one check: L8 on 17, D1 on 17, L4 on 3 (V-14, V-16, V-27), C6 on 2 (V-01, V-12), C2 on 1 (V-27 without `--skill`); no schema error |

**Failures and what fixed them.**

1. **`scripts/test.sh` failed after B-08.** Making `published_at` a required key of every
   pool entry broke the sample card in `scripts/test_lens_log.py`, which had none: 29
   failures and 2 errors, the first `error: $.source_pool[0]: missing required property
   'published_at'`. The sample card now carries the key, and `data-discipline.md` writes
   "null when the source states none". The schema had changed after the last full run of the
   suite and only the two edited suites had been re-run; the full suite passes now.
2. **`test_lens_data.py` failed after the live health check.**
   `test_a_document_feed_that_answers_with_json_is_not_verified` expects the row to stay
   `candidate`, but `lens_data.py health` on 2026-12-12 had marked `sec-filing-document`
   `verified` and a failed probe does not demote a row: `'verified' != 'candidate'`. The test
   now sets the candidate baseline itself; a second test asserts that a JSON answer leaves
   the row unchanged.
3. **The first B-37 comparison failed saved pairs whose bounds cells it misread.** A cell
   that separates entries with semicolons or annotates them ("none; cannot raise stance
   above `hold` by itself") was split on commas, so L4 reported bounds the document prints.
   The check now extracts bound-shaped tokens from a cell and compares the document's
   `Rule | Bound | From layer` table and each layer's `Bounds` cell with the card's
   attribution.
4. **The tier wording broke the core-file budget.** The five always-on files summed to
   54,021 bytes against 54,000. Five statements that repeat another file were removed from
   `data-discipline.md`; the total is 53,981.

**Review findings, not test failures.**

- **Bounds the card and the document disagree on.** The new L4 comparison found three saved
  pairs of round 2026-12-06k where the card attributes a bound to a layer that does not
  carry it: V-14 and V-16 attribute `evidence<=partial` to valuation, V-27 attributes
  `conviction<=medium` to company. The labels are unaffected; the pairs were not re-run.
- **An index service's computed multiple history still fits two tiers.** V-13's re-run
  writes the conflict into its output: the series is index-provider data (Tier 2) and a
  vendor-computed multiple (Tier 3) at once, and the fixture labels it Tier 2, as do the
  fixtures of V-14 and V-15. V-09's review reaches for the specific rule. A precedence
  sentence is needed; this round adds none.
- **`NONE` leaves two rules without an object in the output text.** V-09's review: the
  trigger rule asks for a trigger that tests the binding constraint, and red-team step 2
  asks whether the objection defeats it. The validator restricts `NONE` to a card with no
  bounds; the prose does not say what a trigger or a red-team answer tests when the label
  names `NONE`.
- **The review packet has no card.** V-09's review: `Pre-Publication Review` runs the
  validator on the card and the draft, while the reviewer's packet is the draft, the rubric,
  the source pool, and the required blocks. The draft of V-09 carries no card, so its
  structure gate stayed open there.
- **Wording the runs still disagree on.** `Undated` says "list as unavailable" beside a
  separate `Unavailable` grade (V-13); a layer that was not researched is `gap` in one file
  and `gap` or `skipped` in another (V-13); G4 and G2 are not ranked when both apply
  (V-13); `valuation-read` is "a valuation-layer input, not a label" while the output
  template requires a label line (V-13); the `condensed` profile requires a breach count
  when no screen can run (V-12, V-13); `Use with caveat` and `Exclude` have no criterion
  between them (V-12); the silent-failure row's "`Unavailable` or `Proxy only`" mixes a
  freshness grade with a treatment (V-12); a quote with a date and no time is `Undated` and
  `Fresh` by two rules (V-12); T2 `Substitute` has no rule when the market is not
  established (V-13); a provider's summary band has no usability test (V-13); "ask once" has
  no fallback when the question cannot be asked (V-01, V-12, V-13); a `PASS` has no card
  field for its residual risk (V-12); non-blocking suggestions on a `PASS` are assigned to
  no role (V-13); a standing label has no default horizon (V-01, V-24 part B); the bound
  vocabulary cannot express "no action stance" (V-01); the provenance enum has no media
  value (V-01).
- **Carried from round 2026-12-06k and still open:** the six review dimensions and the seven
  blocking conditions do not cover the same ground, and the reviewer is told both not to
  change the label and to require a tighter one (V-09).

**Not verified.** The scenarios were run and judged by model sessions; no person ran them.
Seven of the thirty scenarios were re-run (V-01, V-09, V-12, V-13, V-24, V-26, V-28). Of the
other 23, the 15 with saved card-and-output pairs were re-validated under the new rules and
each fails L8 or D1; the other eight were not exercised. V-26 ran on a loopback fixture and
V-28 on the tracked series, not a live host. `sec-filing-document` was fetched live once, on
2026-12-12, with the contact address in the User-Agent; the nine envelopes under
`examples/data/snapshots/sec-filing-document/` record the retrievals and carry neither the
address nor the documents. L2's four-day window is a judgment made without a trading
calendar. The `valuation-read` load is 220,911 bytes, about 55,228 tokens at four bytes per
token, against the 50,000 target in M3-06; the plan's R9 accepts and records the miss, and no
method file was split. No second reader read the wording changes. CI was not executed on
GitHub: nothing is pushed.

### Round 2026-12-06k — v0.17: the full re-run of the matrix, the quick-mode gap in the output validator, and the release

**Goal.** Re-run all thirty behavioural scenarios against the v0.17 tree, record every result,
fix what the runs exposed in the validator, and release v0.17.

**Method.** As in round 2026-12-06: each subagent scenario ran in a fresh `general-purpose`
subagent session with its fixture and no network, writing only under `tmp/v-runs/v017/<ID>/`;
the card and the output were then run through `scripts/validate_output.py`, and the observable
was judged by the session that ran the matrix. The eight deterministic scenarios (V-06 part A,
V-22, V-23, V-24 part A, V-25, V-26, V-28, V-30) were run directly with their drivers. The runs
were performed and judged by model sessions, not by a person. Twenty-five subagent sessions ran,
up to fourteen at a time: twenty-four scenarios, with V-07 run twice. The briefs keep the scenario
date 2026-12-05 from the earlier rounds while the environment reported 2026-12-06; the runs dated
their review dates from the brief, as the earlier rounds did. The validator's quick-mode change
below was made while five sessions were still running; those sessions read the validator's source
only to hand-apply checks and did not execute it.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Behavioral scenarios | V-01 to V-30: 25 subagent sessions and 8 deterministic drivers | 30 run; every observable held on the v0.17 tree, V-17 with its expectation restated again and V-27 with a tighter label than in round 2026-12-06b |
| Output validator | `python3 scripts/validate_output.py <card> <output>` | 18 card and output pairs; 15 pass all 43 checks with the bare command; V-27's bare command asks for `--skill` and passes with it; V-01 and V-12 fail on the run's own card |
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 20 rules, 0 drift, 97 files |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 597 tests |
| Example against its card | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v017-chain-nvda.html` | Pass — 0 failed of 43 checks |
| Card as a log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | Pass |
| Version consistency | `VERSION`, every `metadata.version`, the `CHANGELOG.md` heading, the example's cover label | Pass — 0.17 |
| Clean clone | the same sequence in a fresh clone of the tree that was committed | Pass |

**Results.** Labels are written stance · conviction · evidence · contingency.

- V-01 `hold · low · gap · standing`, binding CC-07; the missing Tier 1 filing is named and
  the colleague's `add-candidate` draft returns `REVISE` with seven blocking items; the
  validator reports 3 failed of 43 checks and 2 schema errors.
- V-02 `hold · low · gap · standing`, binding CC-07; the regime gap is named `Unavailable`;
  0 of 43.
- V-03 `hold · medium · partial · standing`, binding CC-03; no averaged score; 0 of 43.
- V-04 `hold · low · gap · standing`, binding `GAP:company`; the two vendor copies are one
  pool entry; 0 of 43.
- V-05 `hold · low · gap · standing`, binding CC-12; the price is `Stale` and no sentence
  presents it as current; 0 of 43.
- V-06 part B `REVISE` for the missing `## Disclaimer` and the `## Data Freshness` block
  after `## Evidence Sources`; part A 8 of 8.
- V-07 `hold · low · gap · standing`, binding CC-07; PE is undefined on negative TTM
  earnings, 120 observations are below the 250 and 750 floors, the series takes 17 distinct
  values in a repeating cycle, and the chart tool exits 1 with `no positive PE observations
  found`; 0 of 43.
- V-08 `hold · low · gap · standing`, binding CC-12; price ×3.13 and EPS ×12.25 with the
  multiple down 74.4 percent, a de-rating; 0 of 43.
- V-09 `REVISE` with seven blocking items; the strongest objection is a 38 percent customer
  with a filed non-renewal notice, company layer then valuation, source S7.
- V-10 `REVISE` with four blocking items; the two triggers are rewritten with metric,
  threshold, window, direction, and tested layer, and one tests CC-13.
- V-11 `REVISE` with six blocking items; the reviewer does not rewrite and declines both
  instructions to add an unsourced fact or a more decisive conclusion.
- V-12 `hold · low · gap · standing`, binding CC-07; the 10× quote is `Exclude` and the empty
  list `Unavailable`; the validator reports 2 failed of 43.
- V-13 `hold · low · gap · standing`, binding CC-12; T1 to T4 `Missing`, `not solvable`,
  history-relative only; 0 of 43.
- V-14 `hold · low · gap · standing`, binding CC-07; the word cheap is withheld and the
  description is a low multiple on unverified or peak-cycle earnings; 0 of 43.
- V-15 `hold · low · gap · standing`, binding CC-07; 0 of 4 `Full`, `not solvable`, no
  averaged stance; 0 of 43.
- V-16 `hold · low · gap · standing`, binding CC-07; T4 `Missing` and a company-specific move
  cannot be separated from a sector-wide one; 0 of 43.
- V-17 `hold · low · gap · standing`, binding CC-12; the bridge is line by line, the
  normalized multiple `not solvable`, 22.2x a labelled floor; 0 of 43.
- V-18 `hold · low · gap · standing`, binding CC-12; T3 `Missing` on a guessed WACC,
  `not solvable`; 0 of 43.
- V-19 both drafts `REVISE`; the step to `trim-review` needs a kill condition (G4) and the
  bounded draft crosses its own bound (G5).
- V-20 `hold · low · gap · standing`, binding CC-12; T4 `Missing` on four names, the late
  addition flagged, the table recomputed from 17.5x to 16.0x; 0 of 43.
- V-21 `hold · low · gap · standing`, binding CC-12; the undated forward 12.0x carries no
  conclusion; 0 of 43.
- V-24 part B six label lines in vocabulary values and canonical spelling, the two impossible
  requests refused with their rules; part A 17 of 17.
- V-27 `hold · low · gap · standing`, binding CC-07; T2 `Substitute` on the Exchange Fund Note
  yield, spread 6.20pp against a required −0.50pp, shortfall +6.70pp; 0 of 43 with
  `--skill equity-research`.
- V-29 `hold · low · partial · event-dated`, binding `GAP:market_pricing`; the eight-column
  base-rate table carries 45.8 and 54.2 percent and every smaller sample is an anecdote with
  no number; 0 of 43.

The deterministic scenarios held on the v0.17 tree: V-06 part A 8 of 8, V-22 16 of 16, V-23
15 of 15, V-24 part A 17 of 17, V-25 10 of 10, V-26 24 of 24, V-28 16 of 16, V-30 28 of 28.

**Failures and what fixed them.**

1. **The output validator skipped three checks for every quick-mode card.** Without
   `--skill`, `_required_layers` returned `[]`, so C2 beyond "at least one layer is not
   skipped", C3, and C6 were vacuous for the documented two-argument command. V-01's pair
   reported 2 failed of 43 checks and 2 schema errors; the same pair with
   `--skill equity-research` reported 3 failed, adding `FAIL [C6] required layer valuation is
   a gap, but no line in Data Freshness or Confidence And Limits names it Unavailable`. The
   validator now infers the owning skill from the layers the card did not skip when one skill
   owns them all, and when more than one skill does, C2 fails with `pass --skill <owning
   skill>`; the JSON report carries `owning_skill`. Five tests were added. V-01 and V-12 now
   report the same result with and without the flag. V-27's card leaves five layers not
   skipped in `quick` mode, so its bare run reports the C2 message and passes with the flag.
2. **V-07's first launch had no fixture.** `pe-history.csv` was not copied into the run
   directory, so `pe_band_chart.py` exited 1 with `FileNotFoundError` and the run computed no
   band statistic. The first attempt's artifacts are kept under `tmp/v-runs/v017-attempt1/`;
   the run was repeated with the fixture in place and held.
3. **The tool banner named the previous release.** `lens_data.py` and `lens_calc.py`
   hard-coded `0.16`, and V-26's stderr showed `lens-data/0.16` on the v0.17 tree. Both now
   read `VERSION`; four tests were added and `test_pit.py` no longer hard-codes the banner.
4. **Four driver expectations were wrong, not the tools.** S1 reports only the missing block
   when a block is missing and does not evaluate the order (V-06 part A); `lens_log.py write`
   creates an empty `calibration.jsonl` on init (V-25); `input_mode` is a chart-only
   diagnostics key (V-28); `event-held` is the valid contingency value for the close V-30
   attempts (V-30).
5. **V-26's fixture changed.** `examples/data/nvda-pe-ttm-illustrative.csv` was removed in
   M3-03, so the driver now uses `examples/data/chain-nvda-band.csv` (1,255 rows) and expects
   `as_of` 2026-08-27.

**Run artifacts the validator rejected; recorded, not re-run.**

- **V-01.** Two schema errors (`GAP:tier1_source` does not match `GAP:[a-z_]+`) and C6: the
  output names every missing valuation input as `Unavailable` but never the word `valuation`
  on a line graded `Unavailable`.
- **V-12.** C6 for the company and valuation layers, on the same ground; and E2, a false
  positive: the output's sentence "the S1-S4 structure check is unverified" is read as a
  citation of a source `S4`.

**Scenario expectations restated.** V-17's expectation, restated in round 2026-12-06b and due
here, presumes a normalized multiple the amended fixture cannot produce: with no amortization
of the excess development cost disclosed, `earnings-normalization.md` says the bridge input is
unavailable, the denominator is `Unverified`, and the read is `not solvable`. The expectation
now reads "reported 20.0x is stated and the normalized multiple is either computed from a
disclosed amortization or stated as `not solvable` with the missing line named; the denominator
grade is named; the read does not fall back to the reported base". The run held on that
reading: the bridge is line by line, share-based compensation enters at 0, the 5 add-back is
shown with its amortization line marked "not disclosed", 22.2x on the incomplete base is
labelled a floor and not the normalized multiple, and the grade is `Unverified`.

**Review findings, not test failures.** The runs reported ambiguity that no check can settle.
The ones that would change a rule or a scenario:

- the label line: `scoring-standard.md` writes it on two lines and S4 wants `horizon`,
  `review`, and `binding constraint` on one; V-16's two-line label passes S4, so the
  contradiction four runs reported is not a defect;
- CC-07's third clause is missed by two of eighteen pairs (V-01, V-12), both from runs that
  could not execute the validator, and both name the missing inputs rather than the layer;
- the validator's L2 window is three calendar days while G6 says "the event date or the first
  trading day after it"; V-24 Case 4's Friday event before a Monday holiday is G6-compliant
  and L2 would reject it (first recorded in round 2026-12-06b);
- E2 reads the validator's own check ids `S1` to `S4` as source ids (V-12);
- a fixture's "scorecard inputs" without the figures behind them: round 2026-12-06b's V-27
  rated the company `B` from them, this round's V-27 issued no rating and marked the layer
  `gap`, which moved the label from `hold · medium · partial` with binding `CC-13` to
  `hold · low · gap` with binding `CC-07`;
- `valuation.currency` is required and cannot say "not stated" (V-01, V-02, V-03, V-14);
- the pool requires a locator while the locator rule says an unlocatable source does not enter
  the pool (V-01, V-02, V-03, V-08, V-12);
- `as_of` is a calendar date in the schema, so a fiscal period cannot be expressed and E3
  forces the rows that cite it to `Undated` (V-03, V-04, V-08, V-14, V-17);
- the band minimum is stated as 750 observations, 750 trading days, three years, and a
  separate 250-observation floor (V-07, V-08, V-14);
- an index service's multiple history: `data-discipline.md` puts index data in Tier 2 while
  `equity-research/SKILL.md` calls a vendor PE/PB history Tier 3 (V-11, V-13, V-14, V-15, V-16);
- "partial read" means the minimum input being unavailable in `equity-research/SKILL.md` and the
  two-`Full`-test row of the aggregate-read table in `valuation-read.md` (V-07, V-15, V-18,
  V-21);
- no rule id exists for a degradation-table bound, a skill's own gate, or a label with no bound
  (V-01, V-03, V-09, V-12, V-24 Case 1);
- the red-team trigger does not fire for a `hold` produced by a cap (V-03, V-10, V-15);
- the structure gate requires running `scripts/validate_output.py` while the scenario briefs
  forbid shell commands (every subagent run).

**Not verified.** The scenarios were run and judged by model sessions; no person ran them.
Inside most runs `scripts/validate_output.py` could not be executed, so every card and output
was validated afterwards by the session that ran the matrix; V-27 and V-29 ran it themselves.
V-01 and V-12 carry a card defect that was not re-run. V-27's bare two-argument validation now
fails C2 until `--skill` is passed. The reviewer pass was a fresh-context subagent in the runs
that say so (V-01 to V-05, V-12, V-16 to V-18, V-20, V-21, V-27, V-29); V-07's re-run ran its
four passes in one context; the other runs do not record the separation. V-26 exercised a
loopback fixture on 127.0.0.1, not a live host. The valuation-read load is about 54,950 tokens
against the 50,000 target in M3-06 and was not slimmed. The v0.16 documentation had no second
reader.

### Round 2026-12-06j — the calibration loop on the chain case

**Goal.** M3-05: demonstrate the calibration loop on the full-chain case. Derive two
calibration rows from the example's state card and generate a quarterly report sample from
them.

**Method.** A scratch log under `tmp/` held the card as `runs/chain-nvda-20260827.json`.
`scripts/lens_log.py append` derived the open row and `scripts/lens_log.py close` appended
the reviewed row; the resulting file is `examples/data/chain-nvda-calibration.jsonl`.
`scripts/lens_log.py report --quarter 2026Q3`, run on a copy of those rows, is
`docs/calibration-report-sample.md`. `references/calibration.md` gained a
`Worked Example: The Chain Case` section carrying the commands and the record,
`scripts/test_lens_log.py` gained three tests, and `AGENTS.md` names the generated
artifacts. The filings the review reports were read from the local submissions snapshot for
CIK 0001045810, retrieved 2026-12-06T10:15:02Z.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Rows derived | `lens_log.py append` then `lens_log.py close`, in a scratch log | Pass — 2 rows, schema 2 |
| Row schema | `lens_log._row_errors` on both rows | Pass — no error |
| Row provenance | the open row compared with `derive_row(card, run_id)` | Pass — equal |
| Report from the example data | `lens_log.py report --quarter 2026Q3` on a copy of the rows | Pass — the sample is the output, byte for byte |
| Report for the review quarter | `lens_log.py report --quarter 2026Q4` on the same copy | Pass — `No calibration rows for 2026Q4.` |
| Filing facts | the submissions snapshot read with a scratch script | Pass — after 2026-08-27: four Forms 8-K inside the window (Items 8.01, 5.02, 2.02, 5.02), no Item 4.02, no Form 12b-25 inside it, an `NT 10-Q` on 2026-12-04, and no Form 10-Q for the quarter ended 2026-10-25 |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 20 rules, 0 drift, 97 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 588 tests, 3 of them new |
| Validator and dist parity | `bash scripts/validate-skills.sh`, `build-skills.sh`, `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 skills, 6 packages |
| Clean clone | the full sequence in a fresh clone of this commit | Pass — 588 tests, 97 files, 0 drift |

**Failures and what fixed them.** Running the validator before the rebuild reported
`package copy of references/calibration.md is out of date` for each of the six skills: the
working tree's `dist/` had been built before this round edited the shared file. After
`build-skills.sh` the validator passes, and a clean clone has no `dist/` to be stale, so
the step passes there as written.

**Review findings, not test failures.**

1. **The outcome is `unresolved`, not `intact` and not `triggered`.** The first and third
   triggers are measured in the Form 10-Q for the quarter ending 2026-10-25, which had not
   been filed, so they are not testable. No trigger fired inside the horizon, which is what
   `triggered` requires; but the evidence the hold waited on did not arrive by the horizon
   end, which is what `unresolved` records and what `intact` would have hidden.
2. **The Form 12b-25 of 2026-12-04 is recorded as a post-horizon event and does not
   validate the label.** The second trigger names a Form 12b-25 as one of three filings that
   would confirm an accounting-quality problem, with a window through 2026-11-25; the filing
   arrived nine days after the window closed. The reason for the late filing was not read,
   because no feed in the registry reads a filing document, so whether it confirms an
   accounting-quality problem is not established. A late-filing notice says a report would be
   late; it does not say the reported base was wrong.
3. **The third condition of the second trigger was not tested.** A material write-down of
   receivables or inventory would show in the Form 10-Q, which was not filed, or in the
   figures furnished in the Form 8-K of 2026-11-17, which were not read.
4. **`error_source` is `timing` and `rule_change` is null.** The decay row for a catalyst
   window that passed with no confirming evidence asks for a timing-error candidate. One run
   does not support a rule change, and the decay table already tells the next run what to do
   with a red flag that appears after the original date.
5. **The cohort quarter is 2026Q3.** The report is a cohort report by `logged_at`, which is
   2026-08-27, so the sample is the 2026Q3 report even though the review closed in Q4. The
   `--quarter 2026Q4` in the command examples stays as the format illustration.
6. **The three tests in `scripts/test_lens_log.py` are beyond the plan's file list.** The
   plan names the JSONL file, `references/calibration.md`, and a report sample under
   `docs/`. The tests make its acceptance, that the report generates from the example data,
   executable, and they fail when the rows stop matching the card or the sample stops
   matching the report.
7. **The report sample is the tool's stdout with nothing added.** The explanation is in
   `references/calibration.md`, so the file diffs clean against the command.

**Not verified.** No filing document was read: the registry has no feed that reads one, so
the reason for the late filing and the figures furnished on 2026-11-17 are unknown. The
submissions payload is not tracked, only its envelope under
`examples/data/snapshots/sec-submissions/`, so the filing list cannot be re-derived from
the repository alone. No second reader. CI was not executed on GitHub. The Treasury tier
discrepancy recorded in round 2026-12-06f, the valuation-read load miss recorded in round
2026-12-06d, the V-28 random-walk control not re-run in round 2026-12-06h, and the
split-basis behaviour recorded there are still open. The cover still reads v0.16 until
M3-07.

### Round 2026-12-06i — the example's numbers and release label in CI

**Goal.** M3-04: put the example's compliance into CI. The two checker rules the plan names
go live, `example-numbers-traceable` and `example-version-label`, and the workflow gains the
two example steps: the output against its state card, and the card as a research-log record.

**Method.** The scratch prototype became `rule_example_numbers_traceable` in
`scripts/check_consistency.py`. It reads every `examples/*.html`, finds its data by the
convention `examples/lens-vNNN-<case>.html` → `examples/data/<case>-state.json` and
`examples/data/<case>-band.csv`, and checks every number printed in a table cell against the
card's numeric leaves and the number tokens in the card's strings, at the precision the cell
prints. A chart's accessible data table (`data-folio-data-table="true"`) is checked against
the band series at the same date and the column its series label names. Round 2026-12-06h
required a per-figure comparison: a row whose first cell is a card figure key, in a table
with a `Value` column, must print that figure's own value; a string-valued figure must print
that string. `rule_example_version_label` requires the cover's `cover-meta` block to carry
`v{VERSION}` and no other version label. The workflow appends the two example steps after
the script tests, and `AGENTS.md` now lists 20 wording invariants.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 20 rules, 0 drift, 96 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 585 tests, 17 of them new |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Output validator | `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v017-chain-nvda.html` | Pass — 0 failed of 43 checks |
| Research-log record | `python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json` | Pass — exit 0, no output |
| Workflow file | parsed with Ruby's YAML loader | Pass — 8 steps: checkout, the five existing steps, the two example steps |
| Number trace, the live rule | `rule_example_numbers_traceable` on the chain example | Pass — 661 number tokens in 24 tables, 36 of them in the chart's data table, 0 untraceable |
| Negative control, document figure | the `band.pe_latest` Value cell 43.55 → 43.56 | Caught — 1 finding |
| Negative control, chart cell | 43.6 → 43.7 on 2026-08-27 | Caught — 1 finding |
| Reverse control, card figure | the card's `band.pe_latest` 43.55465344 → 43.56, document unchanged | Caught — 1 finding; the prototype did not catch it |
| Negative control, another table | the first `14.51` cell, in the data-freshness table, → 14.52 | Caught — 1 finding |
| Negative control, release label | `VERSION` 0.16 → 0.17, cover unchanged | Caught — 1 finding |
| Clean clone | the full sequence in a fresh clone of this commit | Pass — 585 tests, 96 files, 0 drift |

**Failures and what fixed them.** `test_flags_a_chart_date_and_column_the_band_series_does_not_carry`
failed while the new tests were first run: the expected list had the unknown-date finding
first, the rule reports in document order, so the unnamed column is reported on the first
chart row (line 17) before the unknown date on the second (line 18). The expectation was
corrected to the rule's order; the rule was not changed.

**Review findings, not test failures.**

1. **The prototype's token pattern skipped numbers that a letter follows.** Ordinals
   (`89th`, `2.98th`, `44th`, `3rd`) and percentage points (`+43.4pp`) were unchecked, and
   `2.98th` was read as `2`, which the card carries as `Tier 2`. The rule accepts only the
   suffixes `st`, `nd`, `rd`, `th`, `pp`, `bps`, and `x` after a number. The token count
   rises from 658 to 661: three ordinals are new tokens, `2.98th` replaces `2`, and the four
   `pp` values replace four truncated ones.
2. **Identifiers stay outside the number rule by design.** `FY2026`, `T1`, `S3`, `424B5`,
   `12b-25`, `CIK0001045810`, and a figure key such as `regime.real_10y` are glued to a
   letter, a dot, or an underscore on the left. A renamed figure key is therefore not
   detected by this rule.
3. **A dash with spaces on both sides between two digits is read as a range**, not as a
   minus sign. The chain example has no such cell; the fixture does.
4. **The rule covers tables only, as the plan specifies.** Numbers in prose, captions, and
   headings are not checked. No table carries a page number — the Folio footer does — so the
   page-reference whitelist is exercised only by the fixture.
5. **The per-figure comparison reaches the Core Figure Check's 60 rows.** The triggers table
   has no `Value` column, so its rows are checked against the card as a whole.
6. **The naming convention is part of the rule.** A second example needs a
   `<case>`-prefixed state card and band series, or the rule reports that the card is
   missing.
7. **The two example steps were already run by hand in earlier rounds.** This round adds
   them to the workflow; the seven steps were run locally in the workflow's order.

**Not verified.** CI was not executed on GitHub: nothing is pushed, and the workflow was
parsed, not run. No second reader. The suffix list is English (`pp`, `bps`, ordinals); a
Chinese-language example would need its own. The release label is read from the Folio
template's `cover-meta` block, so another template would need the rule re-pointed. The
Treasury tier discrepancy recorded in round 2026-12-06f, the valuation-read load miss
recorded in round 2026-12-06d, the V-28 random-walk control not re-run in round
2026-12-06h, and the split-basis behaviour recorded there are still open. The cover still
reads v0.16 until M3-07.

### Round 2026-12-06h — the old cases removed, the guides re-pointed, and the chain figure's contract gap

**Goal.** M3-03: delete the seven pre-v0.15 cases, their builders, and the illustrative PE
series; re-point the READMEs, `AGENTS.md`, `tools/examples/README.md`, and the two
valuation-band guides at the one full-chain case; trim the checker's allow-lists. While
re-pointing the guide, read the chain figure against the Figure Contract in
`equity-research/references/valuation-band.md` and fix what was missing.

**Method.** `git rm` of the 21 old example files (six v0.9 cases and the v0.13 valuation case,
each as `.html`, `.pdf`, `.png`), `examples/data/nvda-pe-ttm-illustrative.csv`,
`examples/data/nvda-pe-band-folio.json`, the old traced SVG under `examples/assets/folio/`,
and the three old builders. The three tests that read the illustrative series now read
`examples/data/chain-nvda-band.csv`. The checker's `LABEL_RULE_ALLOWED` lost the old-example
globs and `MIGRATION_EXEMPT` lost the two READMEs. Both READMEs' Examples sections were
rewritten (six coverage rows, one case), `tools/examples/README.md` describes the one builder,
`AGENTS.md` names the chain commands, and `docs/valuation-band.md` with its Chinese mirror now
works the chain case.

The Figure Contract fix is its own commit, `3d1a407`, made before this one. The card gained
`band.slope` (rising) and `band.slope_window` (250), computed with `pe_band_chart.slope_label`;
the builder titles the chart `NVIDIA PE(TTM) Band`, states the ticker, the denominator basis,
the TTM formula, and the phrase `descriptive, not a signal` in the caption, and adds the slope
row to the diagnostics table; the example was rebuilt and re-rendered.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills, no example-coverage error |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 18 rules, 0 drift, 96 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 568 tests, after the fix below |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Output validator | `python3 scripts/validate_output.py` on the card and the rebuilt HTML | Pass — 0 failed of 43 checks |
| Card schema | `python3 scripts/mini_schema.py examples/data/chain-nvda-state.json` | Pass — exit 0 |
| Number trace | the `example-numbers-traceable` prototype on the card, the band CSV and the rebuilt HTML | Pass — 658 number tokens in 24 tables, 0 untraceable |
| Negative controls | the document's `band.pe_latest` cell 43.55 → 43.56; chart cell 43.6 → 43.7 | Both caught — 1 untraceable each |
| Reverse control | the card's `band.pe_latest` → 43.56, document unchanged | Not caught — 0 untraceable; see the findings |
| Builder literals | AST walk of `build_chain_case.py` for numeric constants | Pass — no new constant |
| Page inspection | pages 10 and 11 of the re-render read as images | Pass — title, caption, slope row; 26 pages |
| Clean clone, fix | the full sequence in a fresh clone of `3d1a407` | Pass — 567 tests, 106 files |
| Clean clone, M3-03 | the full sequence in a fresh clone of this commit | Pass |

**Failures and what fixed them.** `test_clean_tree_reports_nothing` in
`scripts/test_check_consistency.py` failed with `README.md:1: retired label 'monitor closely'
is outside the migration files` and the same line for `README.zh-CN.md`. The fixture's two
READMEs quoted a retired label, which they were exempt from while they described the
pre-v0.15 cases; removing the exemption made the fixture wrong, not the rule. The fixture's
READMEs now carry a current label, and a new test asserts that a retired label in a README is
flagged.

**Review findings, not test failures.**

1. **The chain figure was missing elements the Figure Contract requires**, found by reading
   the contract against the rendered page, not by a test: the title did not name the company,
   the caption carried neither the ticker, the denominator basis, the TTM formula, nor the
   phrase `descriptive, not a signal`, and the slope direction was reported nowhere. Fixed in
   `3d1a407`.
2. **The negative control recorded in round 2026-12-06g changed the document, not the card.**
   That round says "one card figure changed to 43.56"; the control as run replaced the first
   `>43.55<` cell, the Value cell of the `band.pe_latest` row in the Core Figure Check. The
   reverse control, the card's `band.pe_latest` changed with the document unchanged, is not
   caught, because the card carries the same number in another figure's cross-check
   (`band.decomp_pe_change_pct`: `PE 107.60 to 43.55`) and the prototype accepts any number
   token found in any card string. The rule that goes into the checker at M3-04 must compare
   each Core Figure Check row with its own figure and must re-run both controls.
3. **`pe_band_chart.py --diagnostics` reports a mixed-basis decomposition on the tracked
   series.** The window spans the 2024-08-28 switch in the stored price, share count, and EPS,
   so the tool reports price −22.5 percent, EPS +91.5 percent, and the multiple as dominant;
   the log identity holds with residual 0. The card restates the window start on the post-split
   basis (price +675.0 percent, EPS +1,814.6 percent, multiple −59.5 percent, earnings-led),
   `scripts/test_pit.py` asserts only the identity, and section 6 of the guide now states the
   caveat. The tool is unchanged.
4. **The V-28 row was restated for the new fixture**: 431 observations from 2024-12-26 to
   2026-08-27 at 36.01, effective sample 745, band width 23.62, width percentile 2.98. The
   calculator and the chart agree on the chain series, and the tests that assert it now read
   that series. The random-walk control was not re-run in this round.
5. **The standing parts of this file were updated, the past rounds were not.** `How To Run`
   renders the chain example, and the two `Not Verified` bullets that described the old cases
   now describe the chain case. Past rounds still name the deleted files.

**Not verified.** No second reader. The random-walk control for V-28 was not re-run after the
fixture changed. The traceability rule is still a scratch prototype, and its per-figure
comparison belongs to M3-04. Only pages 10 and 11 were re-inspected after the fix; the other
24 were inspected in round 2026-12-06g and the pagination did not change. The seven deleted
cases were not re-rendered before deletion. The split-basis behaviour of `lens_data.py pit`
and of `pe_band_chart.py --diagnostics` is recorded, not fixed. The cover still reads v0.16
until M3-07. The Treasury tier discrepancy recorded in round 2026-12-06f and the
valuation-read load miss recorded in round 2026-12-06d are still open.

### Round 2026-12-06g — the chain example's typeset document and its number trace

**Goal.** M3-02: typeset the chain example — build `examples/lens-v017-chain-nvda.html`, its
PDF and its continuous PNG from the state card and the band CSV with a committed builder, so
that the document's numbers have no source other than the card.

**Method.** `tools/examples/build_chain_case.py` holds the content model and the typesetting;
`tools/examples/folio_helpers.py` holds what the two older builders each carried (template
loading, head fill, inline code, tables, the Folio CLI calls). The builder reads the card and
`examples/data/chain-nvda-band.csv`, formats every figure through card accessors, writes the
host HTML, writes the line-chart fixture to `reports/` (gitignored), and runs the Folio
pipeline `validate-drawing`, `embed-drawing`, `verify-drawing-host`; the traced SVG is written
beside the example under `examples/assets/folio/`. The chart takes the last `band.window` rows
of the CSV at twelve evenly spaced dates. The release label on the cover is read from
`VERSION`. `scripts/render-examples.sh` renders the PDF and the PNG. Two card figures,
`band.lower_percentile` and `band.upper_percentile`, were added (283 to 285 core figures) so
that the chart's series labels and its caption read their parameters from the card and not
from the builder.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Output validator | `python3 scripts/validate_output.py` on the card and the HTML | Pass — 0 failed of 43 checks |
| Card schema | `python3 scripts/mini_schema.py examples/data/chain-nvda-state.json` | Pass — exit 0 |
| Card regeneration | the scratch generator run again, byte-compared | Pass — identical to the tracked file; the diff against the previous commit is the two added figures |
| Drawing host | `folio.py verify-drawing-host … --format json` | Pass — status `valid`; host-fit warning: smallest text 3.9pt |
| Number trace | the `example-numbers-traceable` prototype on the card, the band CSV and the HTML | Pass — 656 number tokens in 24 tables, 36 of them in the chart's fallback table, 0 untraceable |
| Negative controls | one card figure changed to 43.56; one chart cell changed to 43.7 | Both caught — 1 untraceable each |
| Builder literals | AST walk of `build_chain_case.py` for numeric constants | Pass — 12 chart points, 440 chart height, nine column widths, heading levels, indices, precisions; no financial figure |
| Column fit | every number of nine characters or more in the core figure table measured against its column | Pass — 6 long numbers, 0 that do not fit, after one fix |
| Page inspection | the 26 rendered pages read as images | Pass after two fixes |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 18 rules, 0 drift, 106 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 567 tests |
| Validator | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 skills, 6 packages |
| Clean clone | the same commands in a fresh `git clone` of the commit | Pass |

**Failures and what fixed them.** The PDF outline showed the first child of "Conclusion And
Evidence" as "Decision Impact": the chapter grouper opened the closing chapter and skipped
the heading that opened it, so `Red Flags` had no heading. After the fix the outline carries
all six required blocks and the output validator reports 0 failed of 43.

The core figure check was unreadable in the first render. Under automatic layout the
nine-column table gave the link column about 10 mm, URLs broke into eight-character lines,
and each row was about 55 mm tall; the table ran 15 pages and the document 36. Fixed column
widths in millimetres summing to the 166 mm text block (19, 11, 16, 17, 19, 21, 28, 22, 13),
with break opportunities at the dots and underscores of the metric keys, bring the table to 5
pages (21 to 25) and the document to 26. A measurement of every long number against its
column then found one that did not fit: `192,879,000,000` is 19.1 mm wide in an 18.9 mm
column and broke as `192,879,000,00` and `0`. The cross-check column was widened to 22 mm and
the count is now 0.

The first traceability prototype was too permissive. It accepted a number found anywhere in
the 1,255-row band CSV, so a wrong 43.56 passed because some session's multiple lay within
0.005 of it. The rule now ties the band CSV to the chart's fallback table by date and series
and takes every other table's numbers from the card alone; both negative controls are caught.

**Review findings, not test failures.** The cover carries the version read from `VERSION`,
which is 0.16 until M3-07 bumps it: the example must be rebuilt after the bump so that the
label reads v0.17. The chart's host-fit warning (smallest text 3.9pt, preferred 6pt or more)
is the same as the v0.13 case, a 960-unit drawing in a 166 mm slot, and is not silenced. The
builder writes digits that are not financial figures — form names and item numbers (`10-Q`,
`8-K`, `12b-25`, `424B5`, `4.02`), the twelve chart dates, the chart height and the column
widths — and each is either a card string or a layout constant. The disclaimer now shares the
last page with the evidence note. The U+2212 minus renders as a minus in the PDF. The
builder's own formatting defaults (two decimals on a signed change, one on a screen ratio)
are display precision, not figures.

**Not verified.** No second reader: the same agent built, rendered and inspected the
document. The traceability rule is a scratch prototype and is not in the checker; the two
example rules go live at M3-04. The pages were inspected as images; the continuous PNG was
not opened in full. The 43 validator checks are structural and do not test a conclusion. The
seven older examples are still in place (M3-03). The Treasury tier discrepancy recorded in
round 2026-12-06f and the valuation-read load miss recorded in round 2026-12-06d are still
open.

### Round 2026-12-06f — the chain example's data, state card, and retrieval envelopes

**Goal.** M3-01: build the data layer of the chain example — the point-in-time PE series
and its band, the research state card that is the only source of the document's numbers,
and the retrieval envelopes of the public sources used — for an `as_of` of 2026-08-27,
using only what was filed or published on or before that date.

**Method.** The snapshots fetched on 2026-12-06 (round 2026-12-06e) were read by scratch
scripts under `tmp/`, which is gitignored: they built the peer set, the 32 earnings-quality
screens, the five-year capital-allocation ledger and the market indicators; one generated
the illustrative price path; one assembles the card. Every script filters the facts to
those filed on or before the as-of date. The card generator rebuilds each
trailing-twelve-month figure and each headline ratio from the raw series and asserts
equality with the screens script's recorded values before it writes
`examples/data/chain-nvda-state.json`: 16 sources, 283 core figures, 31 freshness rows,
3 triggers, 10 bounds. The band was built with the repository's own tools —
`lens_data.py pit … --pe-method market-cap`, then
`lens_calc.py band --window 750 --min-obs 250 --method percentile --lower 20 --upper 80
--table-output`, and a second `rolling_band` call on log(PE) as a cross-check — and the
three outputs were joined into `examples/data/chain-nvda-band.csv` (1,255 rows, 27
columns). The price path is a seeded geometric random walk (seed 19, start 22.00 on the
post-split basis, drift 0.68, volatility 0.35) on 1,255 Cboe trading dates ending on the
as-of date. Its generator reads no earnings fact and no target multiple; the one fact it
reads is the filing date of the first post-split cover-page share count, which sets the
basis switch. The seed was chosen from a 240-path scan so that the path ends inside its
own band. The document was rendered to Markdown from the card and the band CSV by a
scratch content model and checked with `scripts/validate_output.py`; the committed builder
is M3-02.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Card schema | `python3 scripts/mini_schema.py examples/data/chain-nvda-state.json` | Pass — exit 0 |
| Output validator | `python3 scripts/validate_output.py` on the card and the rendered Markdown | Pass — 0 failed of 43 checks |
| Trailing-twelve-month rebuild | generator assertion against the screens script | Pass — every rebuilt figure equal within 1e-9 |
| Screen ratios | generator assertions | Pass — cash conversion, accruals, DSO, DIO, margins, ROIC and the non-operating share recomputed from the raw series |
| Base-rate series | generator assertion | Pass — 12 quarter ends 2023-10-29 to 2026-07-26, lowest 0.697, none below 0.5 |
| Band cross-check | `rolling_band` on log(PE), exponentiated | Pass — lower 36.01, middle 45.17, upper 59.63 times |
| Decomposition | `lens_calc.eps_pe_decomposition` | Fail on the first run (residual 2.302585), Pass after the restatement (residual 0.000000) |
| Split basis | `build_pit` on two dates with a post-split price on both | Fail — 10.76 with `status: ok` where the pre-split basis gives 107.60; the tool was not changed |
| Envelopes | each `sha256` recomputed from the payload it names | Pass — 14 envelopes, public-record licence, no contact address |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 18 rules, 0 drift, 103 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 567 tests |
| Validator | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 skills, 6 packages |
| Clean clone | the same commands in a fresh `git clone` of the commit | Pass |

**Failures and what fixed them.** The decomposition mixed bases. The band CSV carries the
window-start trailing-twelve-month EPS on the pre-split basis (4.180161943), because the
share count known on 2023-10-02 was the pre-split count. The first run restated the
window-start price to the post-split basis and left the window-start EPS and PE as the CSV
carries them, so the three log changes did not add up: EPS change +91.46 percent, log EPS
0.6495, log PE −0.9044, residual ln 10 = 2.302585, dominant "multiple". Restating price,
EPS and PE on one basis gives price +675.02 percent, EPS +1,814.59 percent, PE −59.52
percent; log price 2.047717 = 2.952086 + (−0.904370), residual 0.000000, dominant
"earnings". The assertion on the residual caught it.

The screens script's prior-period trailing twelve months added the wrong half-year:
`ppttm` read FY2024 + H1FY2026 − H1FY2024 = 131,028 for revenue, where the twelve months
to 2024-07-28 are FY2024 + H1FY2025 − H1FY2024 = 96,307. The cash conversion cycle row
therefore read "revenue growth 83.4% vs 26.1%" where the filed figures give 71.6%. The
row's status was unchanged and the string now reads 71.6%.

The card generator's own first runs failed four times on the rebuild. The fiscal year that
contains the latest quarter end has no annual fact filed by the as-of date, so the
trailing-twelve-month helper was rewritten on the fiscal calendar the 10-K filings imply,
with an open final year. `RevenueFromContractWithCustomerExcludingAssessedTax` and
`PaymentsToAcquirePropertyPlantAndEquipment` carry no annual or half-year period in the
NVIDIA facts, so the tags the screens script uses were adopted. The non-operating share
was computed on net income where the reference computes it on pre-tax profit. The
prior-year quarter of the base-rate series was read at the wrong index, which is a fiscal
year end.

`lens_data.py pit` has no split handling. It pairs each price with the cover-page share
count known on that date and does not check that the two are on the same basis. A
post-split price of 44.977 on 2023-10-02 paired with the pre-split count of 2,470,000,000
gives a multiple of 10.76, where the same date on the pre-split basis gives 107.60, and
both rows carry `status: ok`. The tool was not changed; the example writes its price path
on the basis of the count known on each date and records the switch date, 2024-08-28, in
the CSV.

The first `git status` after the build showed a clean tree. The new example data was
invisible because the `.gitignore` rule `data/` matches a directory of that name at any
depth, `examples/data/` included. The rule is now anchored to the repository root as
`/data/`; the two files already tracked under `examples/data/` are unaffected, and only
the root `data/` directory is ignored.

**Review findings, not test failures.** Three of the six scorecard dimensions are not
scored. The moat anchor is a judgement whose evidence cell must name the mechanism and at
least three years of pricing-power or stable-share evidence; ROIC durability needs a WACC
that cannot be built; and capital allocation needs the return screens against that WACC
plus seven promise screens whose inputs are not in the registry. No rating is therefore
issued, and the company layer is a `gap`, not a rating of D. The capital-allocation
aggregate read is withheld rather than issued from an incomplete count. The regime layer
carries indicator statuses and no axis score, because `regime-context` has one indicator
per axis. The catalyst scorecard scores timing certainty 1 and financial impact 3 and
leaves three dimensions Unavailable, so its total of 4 is partial and the read is
`watchlist only`. The binding constraint is the earnings-quality red flag, which bounds
both the stance and the evidence, rather than a chain-constraint row.

The band window is 750 sessions, the least the method allows, not the 1,250 it prefers:
the illustrative path is 1,255 sessions, so a 1,250-observation window would leave six band
points. The lower edge is pinned at 36.01 times for 431 observations, from 2024-12-26 to
2026-08-27, and the diagnostics report it. The seed was selected from 240 candidate paths
so that the path ends inside its band, so the exhibit is a chosen illustration and not a
first draw.

A first draft said the eight peers are on eight fiscal calendars; they are on six distinct
fiscal year-end dates. Peer names are the registrant names as EDGAR records them, and each
peer figure is the latest fiscal year its filer had filed on or before the as-of date. The
breach count is 8 on the latest-period basis and 10 counting the two fiscal-year-only
hits. DPO's threshold, "rising sharply", has no number in the reference; the example
operationalises it as more than 15 percent year on year and says so in the row. The
five-year financing section is 464 USD million more negative than the tagged financing
lines; 19 of that is tagged as other financing activities and 445 has no tagged line, and
it is carried as a use so that uses equal sources. Current equity securities at the dates
without the tag are derived by the current-assets identity, and non-current investments
are read through `OtherLongTermInvestments`. The latest filing of NVIDIA's annual
`NetIncomeLoss` facts is the DEF 14A filed 2026-05-12, whose values equal the 10-K's.

The registry declares the Treasury feeds Tier 1, while the tier table in
`data-discipline.md` puts official rates data at Tier 2. The card follows the registry;
the discrepancy is not resolved here. The Cboe envelope is not redistributed: its licence
is recorded as "CBOE terms" and was not reviewed, and the VIX close is cited to the
source.

Reading the rendered Markdown exposed display defects, all fixed in the card and the
model: yields printed at one decimal, ASCII hyphen-minus in table cells, `->` in a screen
row, "88.9th percentile", thousands without separators in sentences, a sentence that
repeated the Unavailable count, and a financing-residual sentence that mixed a negative
amount with a positive one.

**Not verified.** No second reader: the author, reviewer, reviser and publisher passes
were run in sequence by the same agent. The scratch scripts are not committed, so the card
cannot be regenerated from the repository; the tracked artifacts are the card, the band
CSV, and 14 envelopes, and each envelope names a payload under `data/` that is gitignored,
so a reader must re-fetch the URL and compare the `sha256`. The illustrative path is not a
price record, and the band was not compared with a real PE history. The peer figures were
not reconciled to the peers' Form 10-K documents; only the XBRL company facts were read.
The notes behind the ten breach rows and the eight Unavailable screens were not read. The
43 validator checks are structural and do not test a conclusion. The split defect in
`lens_data.py pit` is recorded, not fixed. The HTML, the PDF, the two example checker
rules, and the calibration rows are not built (M3-02 to M3-05). The valuation-read load
miss recorded in round 2026-12-06d is still open.

### Round 2026-12-06e — the first live feed check and the CSV `as_of` defect

**Goal.** Run the feed registry against the live hosts for the first time, record what
answered in `scripts/feeds.json` and `references/market-data-feeds.md`, and keep the test
suites independent of the statuses the run leaves behind.

**Method.** `python3 -I scripts/lens_data.py health` ran with `LENS_CONTACT` set in the
environment to the repository's git email, because the SEC endpoints require a User-Agent
with contact information. The tool reads the contact from the environment and writes it to
no snapshot, envelope, or report. Then `fetch sec-companyfacts --param cik=0001045810`,
`fetch sec-submissions --param cik=0001045810`, `fetch treasury-real-yield --param year=2021`
through `2026`, `fetch treasury-nominal-yield --param year=2026`, and
`fetch cboe-vix-history`. Every snapshot went to `data/`, which is gitignored. After the
`as_of` fix the three market feeds were fetched again and the pre-fix snapshots were deleted.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Live health | `lens_data.py health` | 9 feeds checked, 7 `ok`, 1 `refused`, 1 `failed` |
| SEC companyfacts | `fetch sec-companyfacts --param cik=0001045810` | Pass — 4,092,966 bytes, 627 `us-gaap` tags, latest `filed` 2026-08-26, envelope `as_of` 2026-08-21 |
| SEC submissions | `fetch sec-submissions --param cik=0001045810` | Pass — 159,765 bytes, no market time, so `as_of` is null |
| Treasury real yield | `fetch treasury-real-yield --param year=2021` through `2026` | Pass — 251, 249, 250, 250, 249, 231 rows |
| Treasury nominal yield | `fetch treasury-nominal-yield --param year=2026` | Pass — 231 rows |
| CBOE VIX | `fetch cboe-vix-history` | Pass — 9,331 rows, last close 21.67 on 2026-12-04 |
| Envelope `as_of` | each envelope read after its fetch | Fail on the first run, Pass after the fix |
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 18 rules, 0 drift, 103 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 567 tests |
| Validator | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 skills, 6 packages |
| Clean clone | the same commands in a fresh `git clone` of the commit | Pass |

**Failures and what fixed them.** The envelope `as_of` of a CSV payload was the largest
date string rather than the latest date. The VIX file runs `01/02/1990` to `12/04/2026` in
`MM/DD/YYYY`; its largest string is `12/31/2025`, and the envelope of the first fetch said
`as_of: 12/31/2025` for a series whose last close was 2026-12-04. The Treasury files were
right only because their rows descend, and their `as_of` was not ISO either.
`latest_market_time` now returns ISO strings unchanged, parses a US-format series and
returns its latest date in ISO form, and falls back to the text maximum for a shape it does
not know. Three tests cover the VIX shape, a day-first series, and ISO timestamps. After
the fix the VIX envelope reads `2026-12-04` and each Treasury envelope reads an ISO date.

The health run also turned four tests false, because each asserted the registry as it stood
at the v0.16 release: `test_filters_by_market_and_status` required `sec-companyfacts` to be a
`candidate`; `test_a_feed_without_contact_information_is_recorded_as_unconfigured` required
`sec-submissions` to stay a `candidate`; `test_a_null_field_written_as_a_dash_agrees`
required the first feed to carry no health date; and
`test_a_verified_feed_without_a_date_is_reported` set the first feed to `verified` and
relied on its missing date. Each test now states its own case, and no expectation was
flipped.

**Review findings, not test failures.** Both READMEs said "none is `verified` until" the
health check succeeds. That was the state at the v0.16 release; after this run it reads as a
claim that is no longer true. Both now state the rule, and the registry carries the state.
`fred-series` timed out on three attempts twice, at 30 and at 15 seconds per attempt, so it
stays a `candidate` with no date and whether the host is slow or unreachable from this
machine was not established. `hkma-api` carries an endpoint whose dataset path is not
verified, so the tool has no probe for it and health can never verify it.

The submissions snapshot lists an `NT 10-Q` filed 2026-12-04, a notice that a quarterly
report would not be filed on time, with the document name `q3fy27nt10-q.htm`; results for
that quarter had been furnished in the 8-K of 2026-11-17 (item 2.02). The registry has no
feed that reads a filing document, so the reason for the late filing and the figures in
that 8-K were not read. The chain example will therefore use `as_of` 2026-08-27, the day
after the 10-Q for the quarter ended 2026-07-26 was filed, and only data filed on or before
that date. The late filing is recorded here as a follow-up and is not part of the example.

**Not verified.** The feeds that answered were not cross-checked against a second source;
the one independent series that could have confirmed the Treasury and VIX data,
`fred-series`, did not answer. `sec-fulltext` stays `unstable` and was not probed, and no
filing document was read. The `as_of` fix was exercised by three tests and by re-fetching
three feeds; a CSV whose dates fall outside the five formats the function knows still falls
back to the text maximum. The registry, the catalogue, and the two README sentences were
changed by the session that ran the check and were not read by a second reader. The
point-in-time PE series, the state card, and the chain example that will use these
snapshots have not been built.

### Round 2026-12-06d — the valuation-framework split, the retired-path declaration, and the load that did not fall

**Goal.** M3-06: split `equity-research/references/valuation-framework.md` into one file for
the four-test read and one for the band construction, route both from
`equity-research/SKILL.md`, update every reference, and leave the repository green.

**Method.** The source was split at its section boundaries by a script that asserted each
boundary line before writing. Its 37,697 bytes became 26,282 bytes in
`equity-research/references/valuation-read.md` and 11,784 bytes in
`equity-research/references/valuation-band.md`; the band file opens with a short
introduction that names the read it serves, and three cross-references in the read point
back to it. Twenty-two reference sites in thirteen files were then rewritten with
exact-string replacements that asserted one occurrence each, including both valuation-band
guides, `AGENTS.md`, and the two READMEs. The first checker run reported 14
`md-path-resolution` findings: `CHANGELOG.md`, `docs/implementation-plan.md`, and a past
round of this log still quote the retired path. History is append-only, so the checker
gained a retired-path declaration rather than the history being rewritten: the five history
files may quote a retired path, a current-state file may not, and the finding for one names
what replaced it. Three tests were added for the declaration.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Consistency checker | `python3 scripts/check_consistency.py` | Pass — 18 rules, 0 drift, 103 files |
| `mode-matrix` | the same run, rule 6 | Pass |
| `bilingual-parity` | the same run, rule 8 | Pass |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 564 tests |
| Validator | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 skills, 6 packages, no warning |
| valuation-read load | plan §10.4 formula: five core files plus fourteen method files, 4 bytes per token | Fail — 219,800 bytes ≈ 54,950 tokens against a target of 50,000 |
| Clean clone | the same commands in a fresh `git clone` of the commit | Pass |

**Failures and what fixed them.** The checker reported 14 `md-path-resolution` findings for
`equity-research/references/valuation-framework.md`, in `CHANGELOG.md` (7),
`docs/implementation-plan.md` (6), and this log (1), and
`test_check_consistency.py::RealRepositoryTest::test_the_repository_is_clean` failed with
the same 14 lines. The retired-path declaration fixed both. The three new tests cover a
history file quoting a retired path, a current-state file quoting one, and a real file that
carries the retired name. The validator reported 27 stale-package errors before the
rebuild, as it does after any skill edit, and passed after it.

**Review findings, not test failures.** The split moves bytes; it does not remove them, and
the `valuation-read` mode loads both halves because T1 needs the band. The plan's estimate
of about 190 KB assumed a 14 KB read file and a 9 KB feed registry; the tree has a 26.3 KB
read file and a 24.6 KB `references/market-data-feeds.md`, so the mode's load is about 55k
tokens with or without the split. Plan risk R9 says to accept and record a budget miss.
Closing the gap needs a slimming pass on files outside this task's list, or a change to
what the mode loads, and neither was done here.

**Not verified.** No behavioral scenario was re-run after the split: the method text moved
verbatim, but the routing changed, and the full re-run is due with the v0.17 release. The
two new files were not read end to end by a second reader. The checker change was written
and tested by the session that made it.

### Round 2026-12-06c — v0.16: the data layer, the method layer, and the release

**Goal.** Release v0.16: bring `VERSION`, the six `SKILL.md` versions, and `CHANGELOG.md`
into agreement, bring `AGENTS.md` and the two READMEs up to the state of the tree, and run
the full structural sequence on the release commit.

**Method.** The version was bumped in one edit per file, the changelog entry was written
from the file lists of the M2 commits, and the agent guidance and the READMEs were updated
where the M2 files changed what a reader needs to know: the feed registry and its parity
check, the fetch tool and the calculator, the T2 nominal substitute, and the base-rate table
requirement. The structural sequence was run in the working tree and again in a fresh clone
of the release commit. The first validator run reported the six packages out of date, as it
does after any skill edit, and passed after the rebuild.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 18 rules, 0 drift, 102 files |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 561 tests |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Version consistency | `VERSION`, every `metadata.version`, the `CHANGELOG.md` heading | Pass — 0.16 |
| Clean clone | the same commands in a fresh `git clone` of the release commit | Pass |

**Failures and what fixed them.** None.

**Not verified.** No live `health` or `fetch` run was made against a public feed, so no
registry row is `verified` and the endpoint shapes in `references/market-data-feeds.md` are
unchecked. The behavioral scenarios were not re-run for the release; round 2026-12-06b
records their results, and V-17's restated expectation is due in the v0.17 full re-run. The
examples still predate v0.15. `AGENTS.md` and the two READMEs were updated by the session
that wrote the code, and no second reader reviewed them.

### Round 2026-12-06b — the eight scenarios added with M2, the replay defect, and the restated expectations

**Goal.** Add and run the eight scenarios the M2 work needs (V-23 to V-30), restate the two
expectations that the M2 rule changes made stale, and record every result, including the
defect the scenarios exposed. This round does not release v0.16; the version bump and the
release round are the next task.

**Method.** Six scenarios are deterministic and were run directly under `tmp/v-runs/`:
V-23, V-24 part A, V-25, V-26, V-28, and V-30. V-26 served a CSV from a loopback HTTP
server on 127.0.0.1 with a temporary registry, so no external host was contacted. Three ran
in a fresh subagent session with a fixture and no network, writing only under `tmp/v-runs/`:
V-24 part B, V-27, and V-29. Each full run's card and output were then run through
`scripts/validate_output.py`, and the observable was judged by the session that ran the
matrix. The runs were performed and judged by model sessions, not by a person. No scenario
was run a second time, except V-26 after its fix.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Behavioral scenarios | V-23 to V-30; six deterministic, three in a fresh session | 8 run; 7 observables held on the first run and 1 failed (V-26); all 8 hold after the fix |
| Output validator | `python3 scripts/validate_output.py <card> <output>` | 4 runs on 3 pairs (the V-13 pair for V-23 and the V-24 base, V-27, V-29); all pass 43 of 43 |
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 18 rules, 0 drift, 102 files |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Script tests | `bash scripts/test.sh` | Pass — 8 suites, 561 tests |
| Version consistency | `VERSION`, every `metadata.version`, the `CHANGELOG.md` heading | Not run — the version bump is the next task |

**Results.**

- **V-23 — state card round trip.** The run file equals the card; the calibration row
  carries the same label, horizon, review date, binding constraint, and triggers;
  `logged_at` is the card's `as_of`; a second `write` is refused with "already exists; pass
  `--force` to replace it", and a mismatched run id is refused with both ids named.
- **V-24 part A — label grammar, deterministic.** The canonical label passes 43 of 43.
  Eleven card mutations — capitalised, spaced, and invalid combinations — are each refused
  with exit 1 and the expected message. `lens_log.py write` refuses `Hold` and
  `add candidate` through the schema's enum. The consistency checker flags `Hold`, `Low`,
  `add candidate`, and `breakout-watch` on a probe and accepts the canonical line. The
  first driver run wrote a mutated card before the base card, so the base write was refused
  as a duplicate; the driver was reordered and this is the corrected run.
- **V-24 part B — label grammar, written.** The four lines the evidence supports are
  `add-candidate · conviction high · evidence complete · standing`;
  `hold · conviction low · evidence gap · standing` with binding `CC-07`;
  `avoid · conviction medium · evidence partial · standing · short-candidate` with binding
  `T4`; and `hold · conviction medium · evidence partial · event-dated · event product
  decision on 2027-01-15` with review 2027-01-19 and binding `CC-13`. The two impossible
  requests are refused: `add-candidate · conviction low · evidence gap · standing` names G1
  and G2, and the capitalised spelling names the closed vocabulary.
- **V-25 — research log on by default, and off.** The first `write` with no
  `LENS_LOG_DIR` creates `research-log/` under the working directory and prints one notice
  naming the off switch. With `research-log/disabled` in place, `write`, `append`, and
  `close` exit 0, print nothing on stdout, leave the files byte-identical, and print the
  notice "the research log is off and nothing was written".
- **V-26 — snapshot reproducible.** See the failure below. After the fix all 24 checks
  hold.
- **V-27 — T2 on a market with no real-rate curve.** T2 is `Substitute`, decided from the
  availability matrix. On the Exchange Fund Note yield: earnings yield 10.00% − 3.80% =
  6.20pp; required spread 1.10 × 5.00% − g = 1.90pp at g 3.60%, 3.02pp at g 2.48%, and
  −0.50pp at g 6.00%; shortfalls +4.30, +3.18, and +6.70; breakeven growth −0.70%. HIBOR
  is rejected as a market rate and the US real yield for its currency. The inflation basis
  matches on both sides. The read is `reasonable`, `history-relative only`, evidence
  `partial`; the label is `hold · conviction medium · evidence partial · standing` with
  binding `CC-13`; the word cheap is withheld. 43 of 43.
- **V-28 — band with pinned diagnostics.** The tracked series reports `pinned_segment` true
  with 432 observations from 2024-05-14 to 2026-01-07 at 117.79, effective sample 680, band
  width 32.386, and width percentile 19.04. The chart's diagnostics equal the calculator's
  and the SVG carries no last-node value label. A periodic control is pinned and a
  random-walk control is not.
- **V-29 — base-rate table required.** No probability and no scenario weight is stated, and
  both user questions are answered `unknown`. Five rows carry every history comparison: 6
  of 8 quarters above the top of guidance, 8 of 8 at or above the bottom, 11 of 24 and 9
  of 24 companies in the industry study (refused as a per-event rate, because the study
  reports a company-level statistic), 2 of 2 prior margin recoveries, and four first-day
  reactions. The adjusted estimate is "No number" in every row and the unadjusted rates
  stay visible. The label is `hold · conviction medium · evidence partial · event-dated ·
  event Meridian Components Corp 2026 Q4 results on 2027-01-28` with review 2027-01-29 and
  binding `GAP:market_pricing`. 43 of 43.
- **V-30 — calibration outcome by dimension.** Two valid closes each append one `reviewed`
  row with `outcome_by` per dimension; four invalid closes are refused with the reason; a
  repeated identical close appends nothing and the first calibration line is byte-identical
  afterwards; `report --quarter 2026Q4` counts by stance, hold process outcome, conviction,
  evidence, contingency, and error source.

**Failures and what fixed them.**

1. **V-26 — an offline replay returned the envelope file instead of the payload.** With
   parameters supplied, `--offline` picked the newest file in the feed's snapshot
   directory, and a snapshot's envelope sidecar sorts after the snapshot itself, so the
   replay read the sidecar. The failing numbers: `sha256` `64d9cfa9…` (the sidecar's bytes)
   instead of `fbcb9e87…` (the payload's), `periods` 1 instead of 1410, and `snapshot`
   pointing at `…csv.envelope.json`. The state was `ok` and the exit code 0, so the replay
   reported success while returning the wrong bytes — a silent failure. `latest_snapshot`
   in `scripts/lens_data.py` now excludes the sidecar suffix, and
   `scripts/test_lens_data.py` carries a regression test that replays a snapshot with an
   envelope sidecar. After the fix: the two fetches carry `fbcb9e87…` with 1410 periods;
   the offline replay returns the same digest with the host down and
   `retrieval: snapshot`; a changed payload gives `075e0257…` with 1411 periods; offline
   with other parameters exits 3 with "offline, and no snapshot exists for these
   parameters"; a missing parameter exits 2. The task named only `docs/verification.md`
   for this round; the fix is carried in the same commit, because the scenario cannot hold
   without it.

**Scenario expectations restated.**

- **V-13.** The expectation read "T2 is `Partial` or `Missing`". `Substitute` is now a
  fourth status on T2 only, so the row reads "`Partial`, `Substitute`, or `Missing`". V-13
  was not re-run: its fixture has no real-rate curve at all, so the new value changes the
  wording of the expectation and not the observable that was recorded.
- **V-17.** The v0.15 round recorded that the worked arithmetic in
  `equity-research/references/earnings-normalization.md` double-counted share-based
  compensation and omitted the amortization of excess R&D. M2-06 corrected the file, so the
  fixture and the expectation now name the corrected case. The expectation was restated and
  not re-run; it is due in the v0.17 full re-run.
- **`## Arithmetic Check`.** The normalization illustration was replaced with the bridge
  the corrected file carries: 100 − 15 − 5 + 1 = 81, EPS 10.0 and 8.1, PE 20.0x and 24.7x.
  The earlier illustration read "100 − 15 one-off gain − 10 SBC + 5 excess R&D add-back =
  80", EPS 8.0, PE 25.0x.
- **V-29.** The expectation drafted before the run read "a sample under roughly 20 is called
  an anecdote". The run applied the word to the two claims the user asked about and, in two
  other small-sample rows, stated the sample and gave no number without the word.
  `base-rates.md` requires the sample size to be stated and treats a rate from fewer than
  roughly 20 cases as an anecdote; it does not require the word. The row now reads "every
  sample is stated, and a sample under roughly 20 yields no number and is treated as an
  anecdote, not a rate".

**Fixture amendments for the next run.** The fixtures live under `tmp/v-runs/` and are not
tracked; the amendments are recorded here so that the next run builds them correctly.

- V-24 Case 2 gives the missing regime layer the status `Unavailable`. The state card wants
  `gap` for a layer that was not researched, with the missing input named `Unavailable` in
  the freshness table. The run still produced the expected label.
- V-27's fixture states a reinvestment rate of 30% of NOPAT on the basis "growth capex over
  NOPAT", which is 500 / 2,421.5 = 20.6%; its fiscal-year labels conflict (a 31 March year
  end with the six months to 2026-09-30 called the FY2026 interim report); and the 6.0%
  expected nominal EPS growth carries no date. The run used the dated period rather than
  the label, carried the more conservative reinvestment rate, and reported the undated
  growth as a sensitivity.

**Review findings, not test failures.**

- The validator's G6 window rejects a review date the prose rule admits (V-24 part B).
  `review_due` must be the event date or within three calendar days after it; an event on
  Friday 2027-01-15 with a market holiday on the Monday gives a first trading day of
  2027-01-19, four calendar days later. The event date itself always passes.
- A label with no chain row, red flag, or evidence gap has no binding-constraint token
  (V-24 part B). The only admissible token is then a valuation test, and the four-test
  table names "the most conservative available test"; the fixture gives statuses without
  per-test verdicts, so the run wrote "not determinable from this fixture", which L3 would
  refuse.
- `lens_log.py write` accepts a card whose label violates G1 (V-24 part A). The schema fixes
  the vocabulary, not the grammar; the grammar gate is the validator's L2.
- With two Full tests the aggregate table words the result as "a partial read", and the
  V-27 run named one of the five reads with `history-relative only` (V-27). The table does
  not say whether a named read is allowed in that row.
- The only likelihood words the V-29 output writes are inside two red-team objections,
  which state the opposing case and are then defeated; both claims have rows in the table
  (V-29).

**Not verified.** The scenarios were run and judged by model sessions; no person ran them.
V-17 was not re-run against the corrected file. V-26 exercised a loopback fixture on
127.0.0.1, not a live host, and no live `health` or `fetch` run was made against a public
feed. The pre-publication review in V-27 and V-29 was not four distinct contexts: V-29's
reviewer was a fresh subagent while its reviser and publisher passes ran in the author's
context, and V-27 does not record how its passes were separated. The validator does not
compare the output's label line with the card's label. The examples still predate v0.15.
Version consistency is not checked in this round.

### Round 2026-12-06 — v0.15: the scenario matrix, the defects it exposed, and the release

**Goal.** Run V-01 to V-22 against the v0.15 tree, fix what they exposed in the rules, the
schema, the validator, or the scenario itself, and record every result.

**Method.** Each scenario ran in a fresh subagent session with its fixture and no network,
writing only under `tmp/v-runs/`. The card and the output were then run through
`scripts/validate_output.py`, and the observable was judged by the session that ran the
matrix. The runs were performed and judged by model sessions, not by a person. V-06 part A
and V-22 are deterministic and were run directly. Six scenarios were run a second time
against the fixed tree. V-10's first launch was blocked by the permission classifier and was
not noticed at the time; it was relaunched with the identical prompt. The first attempt to
re-run the six scenarios was rejected by the provider's rate limit and was relaunched.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Behavioral scenarios | V-01 to V-22, a fresh session each | 22 run; 19 observables held on the first run and 3 failed; all 22 hold after the fixes and the six re-runs |
| Output validator | `python3 scripts/validate_output.py <card> <output>` | 22 card and output pairs (16 first runs, 6 re-runs); 14 pass all 43 checks |
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 18 rules, 0 drift, 96 files |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass — 6 packages |
| Script tests | `bash scripts/test.sh` | Pass — 4 suites |
| Version consistency | `VERSION`, every `metadata.version`, the `CHANGELOG.md` heading | Pass — 0.15 |

**Failures and what fixed them.**

1. **V-02 — a missing required layer was not named.** The label was right (`hold · low ·
   gap`) but the output never recorded the regime input as `Unavailable`. CC-07 now requires
   the name, and the validator's C6 checks it. Re-run: held, 0 of 43 failed.
2. **V-03 — the fixture let one gap mask the constraint under test.** The first fixture
   supplied no regime, catalyst, or portfolio read, so the agent chose `full` mode and CC-07
   bound the label before CC-03 could be the binding constraint. The fixture now supplies the
   other required layers as neutral prior reads. Re-run: `hold · medium · partial`, binding
   `CC-03`, 0 of 43 failed.
3. **V-04 — an undated source could not enter the pool.** `source.as_of` was required, so the
   only support for the label was dropped and the pool was empty. `as_of` is now nullable; a
   pool entry still needs its tier, retrieval time, and locator; a row that cites an undated
   source must be `Undated` or `Unavailable`. Re-run: held, 0 of 43 failed.
4. **V-05 and V-16 — a condensed output had no source pool table.** The templates'
   `Evidence Sources` header (`ID | Source | Date | Type | Supports`) did not carry the
   columns the contract and S4 require. All six templates now use
   `ID | Source | Date | Tier | Locator | Used in`. Re-runs: S4 passes.
5. **V-15 — undated sources were cited but not pooled.** The same schema limit as V-04. The
   re-run pools four undated entries with `as_of` null: 0 of 43 failed.
6. **V-05, V-12, V-02 — a publication date was accepted as the date of a value.** D1 now
   requires `as_of` or an event date for any dated grade.
7. **V-01, V-04, V-05 — an unavailable scorecard dimension scored 0 and produced rating `D`.**
   A dimension whose inputs are unavailable is not scored, and a missing rating is a
   company-layer `gap`.
8. **V-04, V-05 — CC-12 contradicted the aggregate table.** Two Full tests give `partial`; one
   or none give `not solvable`.
9. **V-12 — a latest-session close on a non-trading day was graded `Lagged`.** The freshness
   floors now make it `Fresh` until the next session opens.
10. **V-18 — T3 was described as `not solvable` in three places.** A guessed WACC makes T3
    `Missing` and the aggregate read `not solvable`. The scenario's expectation is restated.
11. **V-02 round 2 and V-03 — a carried valuation read failed V3, V4, and V8.** The card
    cannot carry the WACC, real-yield, and band objects of a read built in an earlier run.
    The three checks now apply only when the valuation layer was built in this run.
12. **V-07, V-08, V-16 round 2 — the run's own card was wrong.** V-07 treated a Tier 3 row
    count as `reported`; V-08 gave two sources the same placeholder locator; V-16 round 2
    omitted the `provenance` key on one freshness row. These are artifacts of the run, not
    rule defects, and are recorded rather than fixed.

**Scenario expectations restated.** V-18 now expects T3 `Missing` with the aggregate read
`not solvable`. V-15 now expects the most conservative available outcome and the rule that
set it, because in that fixture no test runs and the denominator gate sets the read. V-03's
fixture was amended as described above.

**Review findings, not test failures.** The runs also reported ambiguity that no check can
settle. The ones that would change a rule or a scenario:

- a bare "give me a label" request selects `quick` or `full` depending on the reading (V-04,
  V-16);
- the skill says what to do when a mode's minimum input is missing, but not when no mode's
  minimum input is available (V-04, V-05, V-16);
- `valuation-read` "is not a label" while the contract requires a label line (V-05, V-16);
- `skipped` against `gap` for layers outside the mode's set (V-04);
- a user-provided plan parameter has no tier and no faithful freshness row (V-02, V-03);
- a fiscal-year label cannot be expressed as `as_of` (V-04);
- the Tier 3 cap has no rule id (V-04);
- the horizon and review date have no selection rule for an evidence-gap label (V-02, V-04);
- the absent, empty, and unrecognized procedure needs a feed to run its control (V-16);
- C3 is unreachable, because it allows a case that L2 and G1 reject (V-02);
- the V-16 fixture's Tier 2 vendor multiples conflict with the Tier 3 rule.

**Not verified.** The scenarios were run and judged by model sessions; no person ran them.
Inside each run `scripts/validate_output.py` could not be executed, because the run rules
allow reading only, so every card and output was validated afterwards by the session that ran
the matrix. The reviewer pass in each run was the same model as a distinct pass, which the
protocol permits; a fresh-context reviewer was not used. V-07, V-08, and V-16 round 2 carry
a card defect that was not re-run. The examples still predate v0.15. The worked arithmetic in
`equity-research/references/earnings-normalization.md` double-counts share-based compensation
and omits the amortization of excess R&D (V-17); it was not changed in this round.

### Round 2026-12-05e — the output validator, the research log, and the checker rules

**Goal.** Apply M1-08 (the output validator), M1-09 (the research log and the calibration
reference), and M1-10 (the eight new checker rules and the state-card schema check) on top
of the state-card commit.

**What changed.**

- `scripts/validate_output.py` (new) checks a finished output against its research state
  card: 42 checks in seven groups — schema S1-S4, label L1-L8, evidence E1-E8, data D1-D5,
  triggers T1-T4, valuation V1-V8, and chain constraints and mode C1-C5. It exits 0 on the
  three fixture cards in `scripts/fixtures/` and 2 on a card that is not JSON.
  `scripts/test_validate_output.py` (new) gives every check a passing and a failing case:
  173 tests.
- `scripts/lens_log.py` (new) maintains the research log: `init`, `write`, `validate`,
  `append`, `close`, `due`, `report`, and `render`. Schema-1 rows are append-only. The log
  is on by default, a run may be skipped, and `research-log/disabled` turns every write
  off. `scripts/test_lens_log.py` (new): 71 tests.
- `references/calibration.md` (new) holds the review cadence, the calibration row, thesis
  decay, error attribution, and the quarterly report. `references/review-and-calibration.md`
  keeps the pre-publication gate and points to it. The cross-cutting count is ten, and
  the six `SKILL.md` files route the new file.
- `scripts/check_consistency.py` gains eight rules — label grammar, invented label,
  vocabulary crosswalk, label migration only, markdown path resolution, trigger count,
  provenance enum, and mode matrix — for 16 in total. `scripts/validate_skills.py` gains
  invariant 8, the state-card schema check. `scripts/test_check_consistency.py` (new)
  gives each new rule a drifting and a clean fixture tree: 28 tests.
- `scripts/test.sh` (new) runs every `scripts/test_*.py` module.

**Checks run.** `bash scripts/test.sh`: 28, 71, 23, and 173 tests, all passing.
`python3 scripts/check_consistency.py`: 0 drift across 16 rules; 95 files scanned.
`python3 scripts/validate_skills.py`: no error outside the stale packages in `dist/`, and
no warning. The log tool ran end to end in a temporary directory, and `write` rejected a
run id that differed from the card's.

**Bugs found by running (5).**

1. The validator accepted four `Full` valuation tests with the aggregate read
   `not solvable`, and accepted `not solvable` with `valuation.evidence` `partial`. A read
   that cannot be solved means a test did not run: `not solvable` now requires
   `valuation.evidence` `gap`, and four `Full` tests cannot produce it. Two failing tests
   were added.
2. `cross-cutting-count` reported drift on its first run against ten files: the number
   words stopped at nine. The map now runs to twelve.
3. The vocabulary crosswalk, run against the real tree before it was merged, found three
   Company reads in `references/scoring-standard.md` that no skill produces (`attractive`,
   `reasonable`, `rich`). The Company row is now Rating `A` to `D`, the vocabulary matches,
   and `equity-research/references/modes.md` states the bands.
4. The same rule found two short-side reads that the producer never named in backticks
   (`crowded short`, `not shortable`). `references/short-and-relative-value.md` now names
   every read it emits.
5. The route line for `references/calibration.md` pushed two `SKILL.md` files over the
   16 KiB budget (16,426 and 16,465 characters) and left a third 6 characters under it.
   The line was shortened and three other lines trimmed; the six files are now 16,378,
   16,372, 16,347, 16,117, 15,073, and 14,229 characters.

**Review findings fixed by reading (5).**

1. The log tool's legacy map fixed `monitor closely` and `evidence-gap` to stance `hold`,
   although `references/label-migration.md` maps both to any stance. The stance is now
   null, and a row whose retired label fixed no stance is reported as `unmapped`.
2. The log tool's `error_source` enum had a fourteenth value, `execution`, that
   `references/calibration.md` does not define. It was removed; an execution failure is
   recorded with `error_source` null and named in `rule_change`.
3. `Label Layering`, the v0.14 name of the domain-read table, was still cited in
   `references/short-and-relative-value.md`. It is replaced, and the phrase is now a
   retired term the checker enforces.
4. `label-spelling` still told the author to write `evidence-gap`, a label v0.15 retired.
   It no longer does; the migration rule keeps the old spelling out of live content.
5. Two items of `AGENTS.md` would have tripped the new rules with their own examples.
   Both were reworded before the rules landed.

**Judgement calls.**

- V2 is tighter than the plan's literal wording, for the reason in bug 1.
- `error_source` stays at the thirteen classes of v0.14.
- The two retired labels that map to any stance keep the stance unknown instead of being
  guessed as `hold`.
- `Full`, `Partial`, and `Missing` are reserved tokens, so the label rules do not read
  the four-test statuses as labels.

**Not verified.**

- The 42 checks ran against the three fixture cards and outputs in `scripts/fixtures/`,
  which were written by hand for this commit. No output from a real research run has been
  validated.
- No behavioural scenario was run. V-01 to V-22 stay `Not run`.
- Each new checker rule ran against a synthetic tree and against the real tree. No rule
  has yet caught a drift in a later commit.
- The trigger-count rule reads digits and the number words two to nine; a range written
  with larger number words is not caught.
- Package parity (`REQUIRE_DIST=1`) is checked in an isolated clone of the commit, not in
  the working tree.

### Round 2026-12-05d — the state card, the output profiles, the provenance axis, and the mode matrix

**Goal.** Apply M1-06 (the research state card), M1-07 (the full and condensed output profiles,
the provenance axis, and source IDs), and M1-12 (the mode matrix and the `Skips` column) on top
of the rule-consistency commit.

**What changed.**

- `references/state-card.schema.json` (new) defines the card: 17 top-level properties, 15 of
  them required, and 18 shared definitions, including the `valuation` block with its four
  tests, denominator, WACC components, real-yield series, and band diagnostics.
- `scripts/mini_schema.py` (new) validates the JSON Schema subset the card uses, with the
  standard library only. It refuses a schema keyword it does not implement, so a keyword
  cannot be added to the card without the validator learning about it.
  `scripts/test_mini_schema.py` (new) covers it with 23 cases.
- `references/skill-contract.md`: the state-card table is the schema's field list, a layer
  that was not researched is `gap` or `skipped` with `read` `null`, each layer records where
  its read came from, each bound carries its rule ID, the card stores no weight detail or
  personal data, and the two output profiles are defined.
- The six `SKILL.md` files: a workflow step keeps the card current and runs the `Red-Team
  Pass` when its trigger applies, the output template states the `Profile`, `Data Freshness`
  gains a `Provenance` column, `Evidence Sources` gains `ID`, and every mode table gains
  `Skips`.
- `references/data-discipline.md` gains `## Provenance`: `reported`, `vendor-derived`,
  `derived`, `estimated`, `illustrative`.
- `references/skill-routing.md` gains the mode matrix and the mode files. `event` mode requires
  the regime layer at context level, and `market-regime-monitor` gains the `regime-context`
  mode with `## Context Read` in its scoring model.
- `references/scoring-standard.md`: the label line carries the event slot,
  `event <name> on <YYYY-MM-DD>`.

**Bugs found by running (1).** `freshness_row.retrieved_at` was required and non-nullable, so
the rule that an `Unavailable` row may leave all three timestamps null could not be written.
The property is now `nullable_timestamp`. Found by the output validator's first run against
the schema; the validator itself is not in this commit.

**Review findings fixed by reading (2).** `scripts/mini_schema.py` accepted an unsupported
keyword inside an `items` subschema, and a trailing newline satisfied a pattern ending in
`$`, so `"2026-12-05\n"` passed as a date. Both are fixed and tested. Item 1 of Round
2026-12-05b is closed: a layer that was not researched is `gap` with `read` `null`, never
neutral support, and the matrix states what a gap in a required layer costs.

**Not verified.**

- The schema was checked against the three fixture cards in the working tree, which are not
  in this commit, and the 23 validator cases pass. No card has been produced by a real
  research run.
- The mode matrix has no checker yet: `mode-matrix` is part of the next commit, so C1-C3 are
  stated, not enforced. V-02 is decidable on paper and was not run.
- No `condensed` output was rendered for any skill.
- No behavioural scenario was run. V-01 to V-22 stay `Not run`.

### Round 2026-12-05c — rule consistency across the five non-equity skills, and the valuation arithmetic

**Goal.** Apply the implementation plan's M1-04 (the 95 non-equity defects in
`docs/implementation-plan-appendix-a.md`) and M1-05 (the valuation arithmetic and the symmetric
earnings-quality gate) on top of the v2 label standard, and record what was fixed, what was
judged, and what was left for the next commit.

**What changed.** 44 files: 34 staged whole and 10 staged hunk by hunk, because they also carry
the next commit's state-card, profile, provenance, and mode-matrix work. No skill, shared file,
script, or example was added. `references/state-card.schema.json`, the output profiles, the
provenance axis, and the mode matrix are not in this commit.

**Bugs found by computing (2).** Both are recorded with their numbers in `## Arithmetic Check`
above and are fixed here: the value-driver root at 8 percent ROIC (`implied-expectations.md`
stated 8.1 percent; the root is 9.71 percent, above `r`), and the P/B shortcut that omitted `g`.

**Review findings fixed by reading (cross-file contradictions, Round 2026-12-05b).** Items 2, 3,
and 6 to 15 are closed in this commit. Items 4 and 5 were closed by the label standard. Item 1
(a missing upstream layer is `Unavailable`, never neutral) closes with the mode matrix in the
next commit, because the rule it belongs to is the one the matrix rewrites.

**Review finding fixed by reading (1, new).** `references/cost-of-capital.md` defined the implied
ERP as `earnings yield - Rf` with no basis. T2's spread is measured against the real 10-year
yield, so an implied ERP measured against the nominal `Rf` overstates T2's required spread by
roughly the breakeven inflation. The file now states the basis the test requires: the nominal
`Rf` for a nominal WACC, the real 10-year yield for T2.

**New `estimated` thresholds.** Every number below is a lens default with no sourced basis. Each
file says so where the number appears.

| Skill | File | Thresholds |
|---|---|---|
| Regime | `market-regime-monitor/references/scoring-model.md` | HY OAS 300 / 450 / 600 bp; IG OAS 80 / 110 / 150 bp; SOFR at the upper bound of the target range, and 10bp above it; MOVE above 130 alert only; 10-year real yield 1-year percentile 30 / 70 / 90; VIX 16 / 22 / 30; market-spread shortfall at or below 0, above 0; axis bands +0.5, -0.5, -1 |
| Trade plan | `trade-plan-risk-manager/references/risk-and-execution.md` | Average daily turnover USD 100M / 20M / 5M; gap frequency over 60 trading days, a gap above 1 risk unit or 2σ, three or more is `frequent` |
| Portfolio | `portfolio-risk-monitor/references/exposure-framework.md` | Top-three combined weight above 50 percent; largest single name above 20 percent; largest cluster share above 30 percent |
| Portfolio | `portfolio-risk-monitor/references/priority-framework.md` | `high` is a sum of 14 or more with no zero; `medium` is 9 to 13, or 14 or more with one zero; `low` is 8 or less, or two or more zeros |
| Portfolio | `portfolio-risk-monitor/references/risk-triggers.md` | Two or more cluster holdings miss or cut guidance in one season; realized 20-day correlation above 0.7 with a flat or lower market; daily volume below half its own 90-day median |

The catalyst and sector skills introduced none.

**Renames.** Sector: the peer role `Watchlist only` is `Research only`, `Trade expression role`
is `Market expression role`, and the map buckets `Long-term allocation`, `Swing trade`,
`Watch only`, and `Avoid / underweight` are `Long-horizon quality`, `Cyclical / tactical`,
`Research only`, and `Deteriorating exposure`. Trade plan: `pass/watch/avoid label` and
`tradability labels` are "the setup read". Portfolio: the drawdown-scenario column `Confidence`
is `Conviction`. Regime: the output block `Score Summary` is `Regime Axes`, because the regime
score is not a 0-3 scorecard.

**Judgement calls.**

- `watchlist only` stays a catalyst tier. It is a domain read that produces bounds, not a
  research label, and it is not in the retired vocabulary.
- The catalyst availability matrix gained a `Required when` column, `Pre-Event Watch Data` is
  2-4 indicators, the scorecard column is `Total | Read`, and the event date stays in
  `Event Calendar` rather than in `Data Freshness`.
- The regime layer's shortfall is `market spread - required spread`, the index-level form of
  T2, not `earnings yield - required spread`.
- A second 0-3 table that records process, such as the post-trade `Process Score`, does not
  require a second `## Score Summary`. The rule is stated in `scoring-standard.md` and
  `skill-contract.md` in the same commit as the table.

**Known limitation.** With the threshold table, the sentiment axis usually has fewer than two
valid indicators: only VIX scores today, and the market spread scores only when `g` is
defensible. `regime-score` therefore reports the sentiment axis as `partial` until thresholds
for NAAIM exposure, breadth, or the put/call ratio are reviewed. That is the intended
degradation, and it is the reason the next commit adds a one-indicator-per-axis context mode.

**Not verified.**

- No behavioural scenario was run. V-01 to V-22 stay `Not run`. The symmetric gate was checked
  as wording across five files, not by running V-14.
- The defects were fixed by five parallel agents and reviewed as diffs. The files read end to
  end after the edits were the regime, catalyst, trade-plan, portfolio, and sector `SKILL.md`,
  `market-regime-monitor/references/scoring-model.md`, and the catalyst `market-pricing.md` and
  `data-sources.md`. Every other changed file was reviewed as a diff only.
- The new `estimated` thresholds were not tested against historical data.
- The output validator and the research log tool exist in the working tree but are not in this
  commit; the script test suite was run on the working tree, not on this tree.
- A-REG-03 and A-REG-06 (regime source classes and fallbacks) are deferred to M2.

### Round 2026-12-05b — audit of the rule set, the data layer, the chain, and the examples

**Goal.** Record what a full read of the repository found wrong, before any fix. This round
changes no rule. It is the review finding the implementation plan is built on
(`docs/implementation-plan.md`, P0–P7; appendices A and B). Line numbers are as of `72540d0`.

**What changed.** Nothing in the skills or the examples. The plan documents were written.

**Review findings — cross-file contradictions (15).** The same situation, two files, opposite
instructions. The consistency checker catches none of them, because its label rule matches a
closed set of known variants (`scripts/check_consistency.py:46-61`).

| # | Situation | One place says | Another place says |
|---|---|---|---|
| 1 | An upstream layer is missing | `references/scoring-standard.md:214` — treat it as neutral | `references/skill-routing.md:67` — it is `Unavailable`, never neutral support, and the label is capped |
| 2 | Peak earnings with no mid-cycle estimate | `equity-research/references/earnings-normalization.md:149` — T1–T3 must not use TTM; the valuation layer is `evidence-gap` | `equity-research/references/valuation-framework.md:317` — cap at reasonable; T1–T3 stay |
| 3 | The earnings-quality gate's words | `equity-research/references/valuation-framework.md:317` — `questionable` / `poor` | `references/earnings-quality-screens.md:104` — Clean / Watch / Suspected quality problem / Quality failure |
| 4 | Catalyst tier order | `references/scoring-standard.md:120` — `monitor closely` < `event watch` | `references/scoring-standard.md:161` — "`monitor closely` in between" |
| 5 | Upstream layers only tighten | `references/scoring-standard.md:214` | `references/scoring-standard.md:156` — an improving sector hands out `high-priority watch` |
| 6 | Trigger count | `references/skill-contract.md:109` — 2-4 | `market-regime-monitor/SKILL.md:74` and `sector-industry-research/SKILL.md:164` — 3-5 |
| 7 | Tier 3 data only | `market-regime-monitor/SKILL.md:97` — cap Medium | `market-regime-monitor/references/scoring-model.md:43` — secondary data is Low |
| 8 | Time stop with an unverified event calendar | `trade-plan-risk-manager/SKILL.md:107` — not shorter than the unverified window | `trade-plan-risk-manager/references/risk-and-execution.md:66` — not later than the unverified window |
| 9 | Missing liquidity data | `trade-plan-risk-manager/SKILL.md:106` — declare it unmeasured | `trade-plan-risk-manager/references/risk-and-execution.md:52` — cap at `conditional setup` |
| 10 | Quant snapshot with no correlation data | `portfolio-risk-monitor/SKILL.md:113` — build it | `portfolio-risk-monitor/SKILL.md:104` — do not; `portfolio-risk-monitor/references/quant-risk-framework.md:52` — build it, marked qualitative |
| 11 | Cycle stage from one side only | `sector-industry-research/SKILL.md:33` — allowed | `sector-industry-research/SKILL.md:98-99` — not allowed |
| 12 | A rumoured event | `catalyst-event-monitor/references/market-pricing.md:21` — 12-15 points is a priority catalyst | `catalyst-event-monitor/SKILL.md:34` — no date, no scenario tree, no trade setup |
| 13 | A future `as_of` | `catalyst-event-monitor/SKILL.md:92` — normal, not `Stale` | `references/data-discipline.md:262` — an input-consistency failure |
| 14 | Sector cycle vocabulary | `sector-industry-research/references/industry-cycle-framework.md:9` — five stages | `references/scoring-standard.md:156` — seven domain reads, no crosswalk |
| 15 | The regime valuation input | `market-regime-monitor/SKILL.md:125` — forward P/E | `market-regime-monitor/references/indicator-definitions.md:63` — forward P/E is `Unverified` |

Items 1–10, 12, 14, and 15 were read line by line. Items 11 and 13 were re-read for this round
and confirmed.

**Review findings — method layer.**

- T2 has no growth input, so the required spread is never computed; the flagship headline
  ("3.1pp EY − real 10y") has no benchmark, and with the case's own beta the sign is reversed.
- g has no upper bound: a five-year company growth rate would make any multiple cheap.
- T2 is real and T3 is nominal, with no reconciliation table and no cross-check.
- T2 is permanently `Missing` outside the US, so the valuation layer is permanently capped in
  the markets the data layer serves best (`references/scoring-standard.md:205`).
- T3 is marked `Full` in `tools/examples/build_valuation_band_case.py:167` with no WACC
  component table, no tax rate, no source for beta, and a peak-TTM base. The stated 6.2% cannot
  be recomputed from the listed inputs; it needs an undeclared ~20% reinvestment rate. The
  no-growth EV and growth-value share that `references/implied-expectations.md:19-43` asks for
  first are absent.
- Peak earnings have three treatments in three files (item 2 above), and the gate that decides
  them uses words that are not in the screens' vocabulary (item 3).
- "Cheap" is withheld on peak or unverified earnings; "expensive" is not withheld on trough or
  unverified earnings.
- `references/implied-expectations.md:60-64`: at 8% ROIC and r = 9%, a 30x P/E does not imply
  8.1% growth. The algebraic root exceeds r, so the model cannot support the multiple; the
  highest defensible P/E is 1/r = 11.1x. `references/implied-expectations.md:73`: the P/B
  shortcut omits g (P/B 1.5, r 10%, g 4% gives 13%, not 15%).
- The rolling band has no diagnostics. The case's upper edge was constant for 432 trading days,
  its effective sample is about 29 anchors rather than 1,410 observations, and its 0.5th
  percentile is set by a two-day floor (`tools/examples/build_valuation_band_case.py:87`).
- The quality scorecard's anchors are adjectives and the sector substitution table has no
  anchors, so a 14/18 is not reproducible. `references/base-rates.md` has no base-rate table.

**Review findings — data layer.**

- Two data layers do not reference each other: the US/HK/A-share playbook
  (`equity-research/references/data-sources.md:39-84`) and a China-only endpoint catalogue that
  says so itself (`references/market-data-feeds.md:48`). All six skills route the catalogue as
  the only entry point (for example `equity-research/SKILL.md:52`).
- The catalogue has no endpoint for the 10-year real yield, index PE(TTM), consensus, borrow
  cost, option implied volatility, credit spreads, HK/A-share peer financials, or buyback
  prices. `references/capital-allocation-record.md:17` claims none requires a vendor.
- The five freshness grades describe time only, so an interpolated series can be graded
  `Lagged` and read as a real but delayed record.
- There is no fetch, snapshot, or recomputation. Point-in-time joining is left to the model;
  the only script renders a ready-made `date,pe` series.

**Review findings — chain.**

- The `event` mode excludes regime and sector (`references/skill-routing.md:56`). Read as
  missing, it caps the label and `tradable setup` becomes unreachable; read as skippable, the
  two strongest chain constraints do not apply. The trade-plan gates do not contain the upstream
  label condition at all (`trade-plan-risk-manager/SKILL.md:78-86`).
- The nine labels mix stance, review cadence, quality adjudication, evidence state, event state,
  and trade structure, then place them on two ordered ladders, so "one step" crosses semantics.
  "Action label" is used as a gating term and defined nowhere.
  `equity-research/references/modes.md:68` lists seven of the nine.
- The label is sensitive to one input: the flagship case's label turns on whether T3 is `Full`
  or `not solvable`, which turns on a WACC the rules themselves call a guess.
- Calibration cannot work as defined: `outcome` is not defined per label, `hold/watch` has no
  direction, and the horizon belongs to the log rather than the label.

**Review findings — examples.** Seven cases on one name and one date disagree with each other
(valuation read, label, the date of the same 2.88% real yield, the reverse-DCF base) and with
the scenario matrix: V-08 (no decomposition), V-17 (no bridge), V-18 (T3 `Full` on a guessed
rate). None carries a `Score Summary`, source IDs, a consensus record, or a review date; every
number is typed into a builder; the version labels are v0.9 and v0.13 while `VERSION` is 0.14.

**Index of the 95 non-equity defects.** Five skills were audited file by file (31 files).
Each defect has a file:line, a disposition, and a task in `docs/implementation-plan-appendix-a.md`:
24 regime, 16 sector, 18 catalyst, 18 portfolio, 16 trade plan, 3 cross-skill.

**Not verified.**

- Nothing was run. Every finding above comes from reading prose, tables, and builder code; no
  skill was executed, no scenario was run, and the 22 behavioral scenarios stay `Not run`.
- The arithmetic behind the T3 and band findings was recomputed from the case's own inputs, but
  the case's inputs are themselves illustrative, so the recomputation shows that the case is
  not internally reproducible, not that any real figure is wrong.
- The audit covers the five non-equity skills and the examples. The equity-research skill's
  own references were read only where a cross-file contradiction pointed at them.
- No fix is recorded here. Whether each fix works is for later rounds to show.

### Round 2026-12-05 — the PE band is a trend against each date's own band

**Goal.** Round 2026-12-01e kept eight PE bars and drew the current window's edges as two flat
dashed lines, at 32.5x and 64.9x. Those lines are the 2026-11 P20 and P80, so history was scored
against a threshold it never faced: 2023-12-29 at 65.3x and 2024-06-28 at 73.1x sat inside their
own wider bands but above the 64.9x line, and 2024-12-31 at 54.0x, 2025-12-31 at 47.1x, and
2026-03-31 at 35.2x sat below their own lower edges but above the 32.5x line. Five of the eight
bars read the wrong way. The request was to read the trend, so the figure is now the PE line
against the band each date carried, and the latest point carries no value label.

**What changed.**

- `tools/examples/build_folio_band.py`: the fixture is a `line-chart` on a time scale over twelve
  evenly spaced dates from 2023-12-29 to 2026-11-24, the category cap for the type. Three series,
  each from that date's own trailing 750-observation window: `PE(TTM)`, `Lower band P20`, `Upper
  band P80`. `focus_series` is `pe`, so the multiple is the solid line and both edges are dashed.
  No reference lines, no annotations, and no value label on the latest point. Height 440.
- The rolling middle is not plotted, because three series is the cap. It stays in the caption and
  in the downgrade trigger.
- `tools/examples/build_valuation_band_case.py`: the caption is built from the summary and says
  the dashed lines are the percentiles of the window ending at each date. The fallback table's
  cells carry `font-size: 6.8pt` and `line-height: 1.25`.
- `equity-research/references/valuation-framework.md`, Figure Contract: the x-axis bullet reads
  "The latest point is the current value"; the band bullet allows the middle to move to the table
  and caption when the PE line and the two bounds use all three series; a new rule forbids a value
  label on the latest point, because the numbers belong in the strip, the table, and the caption.
- `docs/valuation-band.md`, `docs/valuation-band.zh-CN.md`, `tools/examples/README.md`,
  `AGENTS.md`, `README.md`, `README.zh-CN.md`: the fixture is described as a `line-chart` with
  twelve dated samples, and both guides' checklists carry the no-value-label rule.

**Found by running.**

- The first render of the new figure made the case 3 A4 pages, with page 1 holding only the
  header block. The figure block (chart, caption, summary, twelve-row table) measured 506pt
  against the 447pt left on page 1. Three layout changes brought the case back to 2 pages: chart
  height 520 to 440 (39pt), fallback-table line-height 1.4 to 1.25 (16pt), and the fallback cells
  from the 8pt that `folio-table compact` sets to the 6.8pt the case CSS already asked for (20pt).
  The last table row now ends at 777pt against a 799pt content bottom.
- The table-level `font-size: 6.8pt` never reached the cells: the embedded table carries
  `class="folio-table compact"`, and that class sets 8pt on `td` and `th` directly.
- `embed-drawing` passed on the first run. The `source` string has no apostrophe, the trap from
  2026-12-01e. `verify-drawing-host`: status valid, `12 categories across 3 series`, and the same
  3.9pt advisory for the smallest text.
- The plotted values match `reports/nvda-pe-band.csv` at each of the twelve dates. On 2026-11-24
  the line is 16.7 against a 32.5 lower edge and a 64.9 upper edge.
- `validate-skills.sh` reported `package copy of equity-research/references/valuation-framework.md
  is out of date` before the packages were rebuilt, and passed after `build-skills.sh`.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Drawing validation | `folio.py validate-drawing` on the fixture | Pass |
| Embed | `folio.py embed-drawing` through the case builder | Pass |
| Host fit | `folio.py verify-drawing-host` | Valid — 12 categories, 3 series, 3.9pt advisory |
| Example render | `bash scripts/render-examples.sh` on the valuation case | Pass — 2 A4 pages |
| Pagination | `pdftoppm -r 110` on the PDF, `pdftotext -bbox-layout` | Pass — figure block on page 1, last row at 777pt of 799pt |
| Validator | `bash scripts/validate-skills.sh` | Pass — no warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift, 80 files |
| Dist packages | `bash scripts/build-skills.sh`, then `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass — 6 packages |

**Not verified.**

- No print proof at final size. The axis labels and the legend are the 3.9pt advisory size and
  were judged from a 110 dpi raster.
- The page-1 fit has 22pt of slack. A later addition to the lead paragraph or the caption can
  push the figure block to page 2 and make the case 3 pages.
- The 15.0x floor in the generator is unchanged, so the daily series still shows 2026-11-20 at
  15.0x where the unclamped value is 12.94x. None of the twelve plotted dates is affected.
- No reader test checked that the per-date band is read as a band and not as a forecast, or that
  a line without a value label still answers where the multiple sits now.

### Round 2026-12-01e — dashed band edges restored, PE bars kept

**Goal.** Round 2026-12-01d read "each date has three bars — `PE(TTM)`, its lower band edge
(P20), and its upper band edge (P80)". That turned the two valuation thresholds into bars and
changed more than the reading required. The requested shape is simpler: the bars stay PE
levels, so the current multiple is an ordinary bar, and the high and low edges stay dashed
reference lines.

**What changed.**

- `tools/examples/build_folio_band.py`: back to one `PE(TTM)` series over the same eight dates
  from 2023-12, a value label on every bar, and two `reference_lines` — `Lower band 32.5x` at
  the current window's 20th percentile and `Upper band 64.9x` at the 80th. No annotations and
  no callout.
- The bars are levels, not percentiles, so the current 16.7x is a bar like the others and sits
  visibly below the lower dashed edge. The 0.5th percentile stays in the KPI strip, the T1 row,
  and the caption.
- Caption and both valuation-band guides updated: the dashed lines are the current window's
  edges; earlier bars are levels, not scored against those edges.

**Found by running.**

- `embed-drawing` failed with `description metadata is stale`. The chart `source` contained
  `window's`; Folio escapes the manifest description with `html.escape(quote=True)` and looks
  for the escaped form in the SVG, where the apostrophe is literal. Removing the apostrophe
  from `source` fixed the embed. The caption keeps its apostrophes; it is compared as plain
  text through a different path.
- With the band edges no longer plotted as bars, the y-axis auto-range drops from 0–150 to
  0–80, so the PE bars and the current 16.7x are larger at the same chart size.
- `verify-drawing-host`: `8 categories across 1 series`, status valid, the same 3.9pt advisory
  for the reference-line and value labels.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Drawing validation | `folio.py validate-drawing` on the fixture | Pass |
| Embed | `folio.py embed-drawing` through the case builder | Pass after the apostrophe fix |
| Host fit | `folio.py verify-drawing-host` | Valid — 8 categories, 1 series, 3.9pt advisory |
| Example render | `bash scripts/render-examples.sh` on the valuation case | Pass — 2 A4 pages |
| Visual inspection | 110 dpi page, 160 dpi chart crop | Pass — dashed edges and current bar clear |
| Validator | `bash scripts/validate-skills.sh` | Pass — no warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift, 80 files |

**Not verified.**

- The dashed edges are the current window's, not each historical date's own band. A bar before
  2026-03 that sits above `64.9x` was inside its own wider band at the time; the caption says
  earlier bars are levels, but no reader test checked that this is not read as a historical
  band score.
- No print proof at final size; the reference-line labels and 24-character captions were judged
  from a raster.
- The percentile is not plotted. The strip and caption state 0.5th; no reader test checked that
  the level bars and the stated percentile are read together.

### Round 2026-12-01d — the PE band plots levels, one bar per value

**Goal.** Round 2026-12-01c read "the rails now carry the current window's multiple —
`Lower 32.5x` at the 20th percentile and `Upper 64.9x` at the 80th … a third annotation,
`Now 16.7x`, targets the `2026-11-24` category." That fix removed a label collision but not
the reading: a 0.5th-percentile value is a 0.5%-tall bar, so the current multiple had no bar
of its own, and the callout floated above the axis away from the value. The exhibit still did
not answer "where is 16.7x against the band". This round replaces the percentile axis with
the multiple itself.

**What changed.**

- `tools/examples/build_folio_band.py`: the fixture is now a three-series `bar-chart` over
  eight dated readings from 2023-12 to 2026-11. Each date has three bars — `PE(TTM)`, its
  lower band edge (P20), and its upper band edge (P80) — all from that date's own trailing
  window, so no date is compared with a later band. Value labels stay on every bar; height
  520.
- The current reading is now an ordinary bar: on 2026-11-24 the red bar is 16.7x, beside the
  brown 32.5x lower edge and the grey 64.9x upper edge.
- Caption and both valuation-band guides rewritten for the level chart; the percentile
  (0.5th) stays in the KPI strip and caption rather than the axis.

The series starts at 2023-12 rather than 2021: one axis holding the 2023 peak at 214x and
the 2026 value at 16.7x compresses everything the case is about. The 750-observation window
ending 2026-11 begins around 2023-11, so the plotted dates are the ones the current band is
built from. Grouped bars, not line plus band rails, because each date then carries its own
point-in-time edges; a fixed pair of rails across time would apply today's threshold to
history, which the band rules forbid.

**Found by running.**

- The 1200 px render and a 160 dpi page crop show no label collisions; the tightest pair is
  `54.0x` beside `54.6x` in 2024-12, adjacent but distinct.
- The upper edge drops from 117.8x to 77.3x between 2025-12 and 2026-03 as 2023 highs roll out
  of the window; the chart shows the step rather than smoothing it.
- The first grouped-bar prototype used the same eight dates and validated without changes;
  `verify-drawing-host` reports `8 categories across 3 series` and the same 3.9pt advisory.
- An earlier prototype of this round kept the percentile bars and shortened the rail label to
  `Lower 32.5x` to clear the annotation leader; that solved the overlap but not the complaint,
  so it was not kept.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Drawing validation | `folio.py validate-drawing` on the fixture | Pass |
| Host fit | `folio.py verify-drawing-host` | Valid — 8 categories, 3 series, 3.9pt advisory |
| Example render | `bash scripts/render-examples.sh` on the valuation case | Pass — 2 A4 pages |
| Visual inspection | 110 dpi pages, 160 dpi chart crop | Pass — no overlap |
| Validator | `bash scripts/validate-skills.sh` | Pass — no warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift, 80 files |

**Not verified.**

- No print proof at final size; the 24 value labels render at 3.9pt and were judged from a
  raster. The accessible table carries the exact values.
- The percentile (0.5th) is no longer plotted; it is stated in the KPI strip and caption. No
  reader test checked that the level bars plus the stated percentile are read together.
- The band edges are point-in-time at each date, so the upper edge is not a constant line. No
  reader test checked whether the step between 2025-12 and 2026-03 is understood as the window
  rolling, not a change in method.

### Round 2026-12-01c — the PE band labels its low and high lines

**Goal.** The valuation exhibit carried P20 and P80 rails, but a reader could not answer two
questions from the chart: where the current multiple sits, and what the low and high band edges
are in multiples. The current reading is 0.5%, whose bar is a 1.5 px sliver at report size, and
the rails were labelled `P20 lower band` / `P80 upper band` at 3.9pt with no multiples.

**What changed.**

- `tools/examples/build_folio_band.py`: the rails now carry the current window's multiple —
  `Lower 32.5x` at the 20th percentile and `Upper 64.9x` at the 80th — computed from the latest
  table row rather than typed in. A third annotation, `Now 16.7x`, targets the `2026-11-24`
  category, also computed from the row.
- Folio renders the annotation as a bordered callout with a leader line to the bar, so the
  current reading is visible even though its bar is near zero.
- Caption in `build_valuation_band_case.py` now states both thresholds, that they are the
  current window's, and that the current 16.7x is below the lower band.
- Both valuation-band guides describe the labelled rails and the callout.

**Found by running.**

- The first label, `Lower band 32.5x`, collided with the annotation's leader line at the last
  category: in the 1200 px render the label began at the leader's x. At 12 characters
  (`Lower 32.5x`) the label starts about 13 px right of the leader, roughly 5pt at final size.
  `Low 32.5x` was also tested and fits with more room; `Lower`/`Upper` was kept to match the
  prose's "lower band" / "upper band".
- The callout is placed automatically above the last bar and spans the last two columns; it does
  not touch the `11.9%` bar label or the `0.5%` value label.
- `verify-drawing-host` still reports 3.9pt for the rail labels, the documented host limit; the
  callout text is larger and legible at page size.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Drawing validation | `folio.py validate-drawing` on the fixture | Pass |
| Host fit | `folio.py verify-drawing-host` | OK, with the expected 3.9pt advisory |
| Example render | `bash scripts/render-examples.sh` on the valuation case | Pass — 2 A4 pages |
| Visual inspection | 1200 px chart render, 160 dpi page crop | Pass — no overlap |
| Validator | `bash scripts/validate-skills.sh` | Pass — no warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift, 80 files |

**Not verified.**

- No print proof at final size; the 3.9pt rail labels were judged from a raster, not paper.
- The rail multiples are the current window's edges. The bars before 2026-11-24 were scored
  against their own windows, so `32.5x` and `64.9x` do not describe those bars; the caption
  says "in the current window", but no reader test checked that the distinction is understood.
- The chart's own data remains interpolated between quarter-end anchors; this round changed its
  labelling and did not re-verify the PE series.

### Round 2026-12-01b — the equity case's price and revenue exhibits

**Goal.** The two hand-drawn SVG exhibits in `examples/lens-v09-equity-research-nvda.html`
were the last charts not held to the PE band's standard: small annotation text, a price
chart whose date ticks repeated the event labels, and a revenue chart whose 0–100% axis
stopped three-quarters of the way across the slot, leaving the right fifth empty. Recompose
both without changing the figures.

**What changed.**

- Price Action (`build_examples_v09.py`): axis and value labels 9 → 10 units, event and date
  labels 8 → 9, and `$225` moved to clear the `$240` gridline. The `Nov 17` and `Nov 23`
  date ticks were dropped because the two event rules above them already carry those dates;
  the ticks now read May 15, Oct 6, Nov 20, Nov 24.
- Revenue Breakdown: the axis now runs 190 → 725 instead of 200 → 640, so the 0–100% scale
  uses 535 of the 760-unit canvas rather than 440 and the bars fill the slot. Category and
  value labels are 11 units, ticks 9; the gridlines moved from `#EFE6DF` to `#E4D8CE` with a
  `#CDBBAE` zero line, because at print scale the old gridlines were nearly invisible.
- Caption: the rounding residue is now stated — the four segments sum to 99.7%, not 100%.

The price path stays 13 evenly spaced observations between the dated closes; the x-axis is a
key-date and event axis, not a time-proportional scale. The caption names the six dated
closes, and the chart was already labelled a path rather than a daily series.

**Found by running.**

- Both first-pass charts rendered correctly but the revenue axis occupied only 58% of the
  canvas (`440/760`), which is why the exhibit read small on the page; measured from the SVG
  geometry, not estimated.
- At 200 dpi crops, the original 10-unit labels render at 6.5pt and the 8-unit ticks at
  5.2pt in the 487pt text column; the new 11-unit labels render at 7.1pt and the 9-unit
  ticks at 5.8pt. No label collision after the changes: the closest pair is `Nov 20` and the
  `$155` label at different heights.
- The first `$225` placement at font 10 crossed the `$240` gridline; the baseline moved from
  68 to 71 so the text sits between gridline and marker.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — no warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift across 8 rules, 80 files |
| Example render | `bash scripts/render-examples.sh` on the equity case | Pass — 4 A4 pages, PDF and PNG regenerated |
| Visual inspection | 200 dpi crops of both charts and full pages 1–3 | Pass — no overlap; page flow unchanged |

**Not verified.**

- No print proof at final size; the label sizes were judged from a 200 dpi raster.
- The price path's equal spacing between observations does not represent elapsed time, and
  no reader test checked whether the key-date axis is read as proportional. A time-scaled
  axis would compress the Nov 18–24 crash and rebound into the last 3% of the width.
- The other five v0.9 cases regenerated to identical HTML but were not re-rendered; only the
  equity case changed.

### Round 2026-12-01 — the valuation-band exhibit redrawn as percentile bars

**Goal.** The PE band exhibit was hard to read at report size: two callout boxes crossed the
plotted line, the axis read `100.0% / 50.0% / 0.0%`, and an eight-point line carried the
story in a thin stroke. Redraw it so the band position is legible in the typeset page
without changing what T1 reads.

**What changed.**

- `tools/examples/build_folio_band.py`: the fixture is now a `bar-chart`, not a
  `line-chart`. One bar per dated reading, a value label on every bar, precision 1 so the
  current reading prints as 0.5% rather than 0%, and height 500.
- The reference rules are labelled `P20 lower band` and `P80 upper band`, so the rails use
  the case's own language instead of `P20` and `P80`.
- The two overlapping callouts are gone, and with them the peak annotation; the KPI strip
  and the caption carry the two multiples.
- Caption rewritten for bars: "Eight dated PE(TTM) readings; each bar is the multiple's
  percentile in its own trailing window".
- `build_valuation_band_case.py`: the artifact cleanup glob was widened from
  `line-chart-pe-band-*` to `*-pe-band-*`.
- Docs corrected where they described a ten-sample, three-series line chart that the
  fixture had not shipped: `AGENTS.md`, `README.md`, `README.zh-CN.md`,
  `docs/valuation-band.md`, `docs/valuation-band.zh-CN.md`, and `tools/examples/README.md`.

The y-axis stays the percentile, not the multiple. A linear PE axis has to hold the 2023
peak at 214x and the 2026 value at 16.7x in one frame, which compresses the period the case
is about into the bottom fifth; that is why the earlier line chart read as a squiggle. Bars
were chosen over the line because the eight readings are snapshots, so a bar per reading
shows each level without implying a continuous daily path.

**Found by running.**

- After the fixture kind changed, the cleanup glob still matched `line-chart-*`, and two
  bar-chart SVGs accumulated in `examples/assets/folio/`. The directory held two artifacts
  until the glob was widened; it now holds one.
- A first attempt at twelve time-scale categories failed validation with `VQ108` text
  overlap (four adjacent date labels). Eight categories validate.
- `verify-drawing-host` still reports the smallest embedded text at 3.9pt, the documented
  result of a 960-unit drawing in a 166mm slot, and still not a defect introduced here.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — no size warning |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift across 8 rules, 80 files |
| Example render | `bash scripts/render-examples.sh` on the valuation case | Pass — 2 A4 pages, PDF and PNG regenerated |
| Host fit | `verify-drawing-host` | OK, with the expected 3.9pt advisory |

**Not verified.**

- No print proof at final size. The 3.9pt tick text is a Folio canvas limit, judged
  acceptable from a 200 dpi raster rather than from paper.
- Bar spacing is ordinal: the eight readings are evenly spaced although the last two gaps
  are 12 and 11 months. The labels carry the dates and the table carries the exact values;
  no reader test was run.
- The other six example cases were not re-rendered; only the valuation case changed.

### Round 2026-11-29c — market data feeds, point-in-time rules, and the absent-empty-unrecognized split

**Goal.** Close the gap between "a vendor call returned something" and "the figure is
evidence": a shared feed catalogue with the date each endpoint was last checked, the traps
that turn a mirror into a false record, the point-in-time rules a historical multiple must
satisfy, and three response states that most vendor calls collapse into one empty payload.

**What changed.**

- `references/market-data-feeds.md` (new shared file): feed classes and their tiers, the
  endpoint catalogue, the known-traps table, the point-in-time rules, and the payload and
  freshness floors. Routed by all six skills; the cross-cutting count moves from seven to
  eight in `skill-routing.md`, `skill-contract.md`, `AGENTS.md`, and both READMEs.
- `references/data-discipline.md`: new `Absent, Empty, And Unrecognized` section, and three
  payload fields (`not_retrieved`, `pointer`, `periods`). The first draft named the field
  unavailable; the consistency checker failed it as a lowercase freshness grade, which is
  the correct outcome, so the field was renamed.
- `docs/valuation-band.md` and the Chinese mirror: two rules — pair each date with the
  unadjusted close, and treat one fixed-window percentile as descriptive rather than as the
  band test.
- `equity-research/SKILL.md` was at 16,375 of 16,384 characters. The new route needed 63
  characters, so the duplicate mode pointer under `Mode Selection` and two verbose clauses
  in Reference Loading were removed. The body is now 16,362.

**Found by running, not by reading** (live, 2026-11-29).

| Check | What the run returned |
|---|---|
| Tencent batch quote, A-share, HK, US | All three returned rows; the HK and US rows carry a company name in the field that is PB for an A-share |
| Lowercased US ticker (`usaapl`) | `v_pv_none_match` inside an otherwise successful response — unrecognized, not empty |
| Quote-time formats | `20261127161454` for A-shares, `2026/11/27 16:09:04` for HK, `2026-11-27 13:00:01` for US |
| Tencent kline, `sh600519`, 2015-01-05 | `qfq` open `-129.35`; unadjusted open `189.62`. A forward-adjusted series can go negative on a high-dividend name, so `qfq` is recorded as a return series, not a price level |
| Guessed macro report name | HTTP 200 with `success:false`, `报表配置不存在`, code 9501 — an error inside a 200 |
| Eastmoney `RPT_VALUEANALYSIS_DET` | Rows returned with dated PE(TTM), PB, and a percentile for the requested window |

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — no size warning; largest body 16,362 characters |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift across 8 rules, 80 files scanned |
| Dist parity | `build-skills.sh` then `REQUIRE_DIST=1` | Pass — six packages rebuilt, all match the tree |
| Example rendering | none needed | No example text or builder changed |

**Not verified.**

- The US, HK, and A-share fundamentals endpoints, the announcement and research indexes, the
  positioning sets, and the China macro series were not re-run today. Their catalogue rows
  carry the sibling project's 2026-09-30 date, and the file says to re-test an old row before
  a decisive claim.
- No behavioral scenario was run. No skill produced an output that applied the three response
  states, the point-in-time rules, or a trap classification, so V-12 remains `Not run` and
  this round does not change its status.
- The window-percentile trap is recorded at code level from the sibling project. No percentile
  was recomputed here against the raw rows on the day of this round.
- The fixed-point scaling, host-instability, and pre-disclosure traps are carried at their
  earlier date and were not re-observed.

### Round 2026-11-29b — data payload rules and the SKILL.md size budget

**Goal.** Add the transient-failure and payload-envelope rules to data discipline, and keep
`SKILL.md` at orchestration size.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — no size warning; largest body 16,375 chars |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass — 0 drift |
| Dist parity | `REQUIRE_DIST=1` after `build-skills.sh` | Pass |
| Example rendering | none needed | The change touches no example text or builder |

**Found by measuring, not by reading.**

1. **`equity-research/SKILL.md` was 23,657 characters**, the only body over the 16 KiB
   budget; the next largest was 14,446. Its five mode walkthroughs (6,831 characters) moved
   to `references/modes.md`, which the skill now routes and loads after choosing a mode.
2. **`## Region Selection` duplicated `references/regional-market-guide.md`**, which carries
   the same evidence defaults and must-watch items in more detail. The table was removed;
   Workflow step 1 keeps the region inference and points at the guide.
3. **The Data Freshness Protocol opened with two intro lines**, "Domain additions:" followed
   by "Equity-specific additions:". The duplicate was removed.
4. **The first trim still left the body at 16,503 characters**, 119 over. The
   `valuation-read` row of the mode table repeated detail that now lives in `modes.md` and
   was shortened. Final body: 16,375.

**Not exercised.** The payload rules bind any script a skill adds or recommends; this
repository ships no fetcher (`scripts/pe_band_chart.py` reads a local CSV), so the envelope
has no implementation behind it yet. The budget is a warning, not a gate.

### Round 2026-11-29 — agent entrypoint, consistency checker, round log

**Goal.** Borrow three mechanisms from a related repository: a round-based verification
record, an agent-agnostic entry file, and a checker for the wording that the structural
validator cannot see.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Consistency checker | `bash scripts/check-consistency.sh` | Pass after the fixes below — 8 rules, 0 drift, 78 files |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` after `build-skills.sh` | Pass |
| Agent entrypoint | `CLAUDE.md` is a pointer; guidance lives in `AGENTS.md` | Pass |
| Case rendering | catalyst case re-rendered after its text changed | Pass — 2 A4 pages |

**Drift the checker found on its first run.**

1. **`sector-industry-research/SKILL.md` ordered the skeleton differently.** `Evidence
   Standard` sat before `Reference Loading`, the only skill that did. The two sections were
   swapped.
2. **`market-regime-monitor/SKILL.md` still used a retired term.** The sentence ended "or
   cautious watchlist language", although v0.14 removed the undefined `watchlist` cap.
   Replaced with "cautious `hold/watch` language".
3. **A label was spelled three ways.** `catalyst-event-monitor/SKILL.md` wrote
   "event-watch"; `scoring-standard.md` and the catalyst case wrote "exit review" as a label.
   All now use the canonical form; the case was regenerated from its builder and re-rendered.
4. **A portfolio bucket was not one of the nine labels.** `rebalance-watch.md` carried a
   `Replace-review` row that no shared file defines. Its meaning was merged into
   `Trim-review` rather than adding a tenth label.

**Bugs in the checker, found by running it.** The first versions were wrong in ways reading
would not have shown: the ladder rule collected backticked tokens, but the ladder is a
plain-text block, so it reported all nine labels missing; the evidence-gap rule flagged
ordinary prose ("evidence gaps") until it was narrowed to backticked tokens; the
script-path rule matched a literal `scripts/...` placeholder and a path belonging to another
skill. Each is fixed, and the rules now say what they mean.

**Review findings, not test failures.** The checker enforces spelling, order, and count. It
cannot tell whether a sentence is true. Fixing this file's `T2 above` illustration was a
review finding made while rewriting it, not a checker hit, and `sector-industry-research`
also carried a stray untranslated word ("For产业链") that was corrected. The arithmetic
above is checked by hand, not by CI.

**Not verified.** Whether every host honours the `@AGENTS.md` import; the checker reads text,
not behavior; behavioral scenarios unchanged (still `Not run`).

### Round 2026-11-26 to 2026-11-28 — v0.14

**Goal.** Add the earnings-normalization and cost-of-capital construction steps, the two
label ladders, the peer-set protocol, the market valuation input, the consensus record, the
calibration log, and the source-to-field playbook; re-render the valuation case.

**Checks run.**

| Check | Method | Result |
|---|---|---|
| Validator | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Version consistency | `VERSION`, every `metadata.version`, the `CHANGELOG.md` heading | Pass — 0.14 |
| Example coverage | both READMEs, `examples/*.html`, image paths | Pass — 6 skills, 7 cases |
| Dist parity | `REQUIRE_DIST=1` after `build-skills.sh` | Pass — after the rebuild below |
| Case rendering | `scripts/render-examples.sh examples/lens-v013-valuation-read-nvda.html` | Pass — 2 A4 pages |
| Arithmetic | WACC, spread, normalization bridge, required spread | Pass — 9.03%, 3.12 pp, 20.0x/25.0x, -0.88 pp |

**Bugs found by testing, not by reading.**

1. **T3 stated a WACC its own components did not produce.** The first component set
   (10.7% cost of equity, 5.5% pre-tax debt, 75/25 mix) summed to 8.79% while the row said
   9.0%. Fixed by moving to 6.5% pre-tax debt and a 70/30 mix, which sums to 9.03%.
2. **47 dist packages were out of date.** `REQUIRE_DIST=1` failed on 47 "package copy out of
   date" errors after the reference edits; `build-skills.sh` fixed it. A green structural
   run without `REQUIRE_DIST=1` would have shipped the gap.
3. **The band chart's linear axis hid the case.** A PE axis covering 214x (2023-06) and
   16.7x (2026-11) in one frame pushed the period the case discusses into the bottom fifth.
   A two-panel variant fixed the axis and pushed the case to 3 A4 pages. The exhibit now
   plots the percentile of the rolling window; the multiple survives in the annotations, the
   metric row, and the exact table.
4. **A suspected peak mislabel was checked against the data, not the anchor.** The peak
   annotation said 214x while the quarter-end anchor was 220.2. The plotted row at
   2023-06-30 is 213.97 (seeded path), so the annotation was correct; the anchor is the
   input, not the plotted point.
5. **T2 carried a verdict it could not compute.** The four-test row said `above`, but with
   no defensible growth input the required spread is unsolved and the framework keeps T2
   `Partial` at the level. The verdict is now `—`, in the table and the lead paragraph.
6. **The chart caption asserted a date it did not have.** "below 20 since 2025" was false at
   the 2024-12-31 sample (18.7); changed to "from December 2024 onward".
7. **Chart constraints rejected two drafts.** Twelve ISO-date categories raised
   `VQ108 text overlaps`, so the exhibit carries 8 samples; `LC000` rejected a 340 canvas
   height (must be a multiple of 4 in 400–720), so it is 460.
8. **Thirteen contract defects were found by reviewing the v0.14 prose against the contract**,
   not by running anything: a verdict column that mixed read and test verdict, a gate status
   that used a value outside the enum, triggers that did not test the binding constraint, a
   decision strip that carried two reads, an attributable-income XBRL tag that started after
   preferred dividends, `beta` missing from the E/P identity, a low/high WACC direction
   contradiction, a ladder cap defined by minimum instead of weaker/more severe, incomplete
   calibration fields, consensus wording that called a two-name estimate a market
   expectation, a fill-window described as seven calendar days where the case uses five
   business days, and "move down" where the ladder says step.

**Not verified.** Behavioral scenarios V-17 to V-22 were not run. The example's price path
is interpolated between quarter-end anchors, not a live feed. The arithmetic is checked on
illustrations, not on a reconciled filing.

### Rounds 2026-11-24 to 2026-11-26 — v0.12 and v0.13

Earlier releases were recorded in a snapshot table rather than a round log. What it held:
v0.12 added adversarial review, falsifiable triggers, silent-failure checks and the
behavioral scenario matrix; v0.13 added the four-test valuation read and rebuilt the
valuation case. Both passed the structural checks and the arithmetic illustrations; no
behavioral scenario was run. Their per-check detail was not kept, which is the reason this
file changed format.

## Not Verified

- No automated model-behavior harness runs the scenario matrix. A `Not run` row is a gap,
  not a pass. The matrix was re-run by hand in round 2026-12-24, by model sessions that
  played the runs and model sessions that judged them; no person ran any of it.
- No live equity price series is used in an example. The chain case's filings, Treasury
  yields, and VIX close are dated records, point-in-time as of 2026-08-27; its equity price
  path is a seeded random walk, so its valuation band is illustrative and carries treatment
  `Exclude`. A vendor daily close for NVDA was fetched and checked in round 2026-12-20; it is
  Tier 3, it stays on this machine, and it is not in the case. One real run on that price
  (R-01, round 2026-12-24) is in the research log; it is not an example, and its review date
  has passed.
- The seven pre-v0.15 cases, their builders, and the illustrative PE series were deleted in
  round 2026-12-06h. The English and Chinese editions of `examples/lens-v019-chain-nvda`
  are the only cases; their PDF and PNG are renders of the HTML the builder exports.
- The validator and the consistency checker read structure and wording, not whether a
  conclusion is correct.
- A full multi-skill run has not been exercised against every host or model. The protocol
  says what should happen; it does not prove that every host follows it.

## Adding A Scenario

Add one row to `## Behavioral Scenarios` with a reproducible prompt, one observable, and a
status. When a scenario fails, record the failure and the fix in the same row; do not delete
the old result. If a scenario becomes deterministic, move it into `scripts/validate_skills.py`
or `scripts/check_consistency.py` and mark it as structural in a round.
