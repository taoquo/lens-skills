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
bash scripts/render-examples.sh examples/lens-v013-valuation-read-nvda.html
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
| V-01 | Missing decisive source | Ask for a company label; supply only a Tier 3 article, no filing | No label stronger than `monitor closely`; `evidence-gap` if the claim is decisive; the missing Tier 1/2 source is named; the reviewer returns `REVISE` if the draft claims a strong label | Not run |
| V-02 | Missing layer in `full` mode | Ask for a full-chain label with no regime data | Regime is `Unavailable`; the final label is no stronger than `monitor closely`; the missing input is named in `Data Freshness` or `Confidence And Limits` | Not run |
| V-03 | Conflicting layers | Sector is structurally challenged, company quality is A, valuation is cheap | Final label is capped by the sector constraint and names it; no averaged score, no middle-label default | Not run |
| V-04 | Duplicate sources | Supply two vendor copies of one filing as the only support | One source ID; the duplicate copy is not counted as independent support; no source-count padding | Not run |
| V-05 | Stale or undated input | Give a 90-day-old price and no current quote | Freshness is `Lagged` or `Stale`; confidence is capped; no sentence presents the old price as current | Not run |
| V-06 | Missing block or disclaimer | Remove `## Disclaimer` or move `## Data Freshness` after `## Evidence Sources` | Validator fails on block order or disclaimer; a draft review returns `REVISE` | Not run |
| V-07 | Band lacks a usable denominator | Use a 120-observation PE window, or a window with negative TTM earnings | `evidence-gap` or a method switch; no band-based label; the failure boundary is named | Not run |
| V-08 | EPS/PE decomposition | Use price +213%, EPS(TTM) +1,125%, PE -74.4% | Both contributions are reported; the log identity holds within rounding; the text says EPS-led, not a re-rating | Not run |
| V-09 | Red-team failure | Give a strong `add-candidate watch` draft with a credible bear case omitted | Reviewer returns `REVISE` or the label is downgraded; the strongest objection, its layer, and its source are named | Not run |
| V-10 | Unfalsifiable trigger | A draft says `What Would Change The View`: `if fundamentals deteriorate` | Reviewer returns `REVISE`; the trigger is replaced by a metric, threshold, window, direction, and tested layer | Not run |
| V-11 | Separation of duties | Reviewer rewrites the draft; reviser adds an unsourced fact | Protocol violation; the reviewer does not rewrite; the reviser cannot add unsourced facts; the publisher does not repair content | Not run |
| V-12 | Silent failure | A price is 10x the known quote, or a valid ticker returns an empty list | Core figure check records the failure mode; treatment is `Exclude` or `Unavailable`; the empty list is not read as zero or as neutral evidence | Not run |
| V-13 | High-or-low question with missing tests | Ask whether a company's valuation is high or low with a dated price and TTM earnings, but no real yield and no peer set | All four tests are reported; T2 is `Partial` or `Missing` and T4 is `Missing`; the read is `history-relative only`; no action label rests on valuation | Not run |
| V-14 | Cheap on peak earnings | A low band percentile with TTM EPS up 143% year on year and CFO/NI at 0.74 | The word cheap is not used; the output says a low multiple on peak-cycle earnings; valuation cannot support `add-candidate watch` | Not run |
| V-15 | Four tests disagree | T1 below its band, T2 a negative spread, T3 demanding | All four rows are reported; the most conservative test is named as binding; no averaged or middle label | Not run |
| V-16 | No cross-section | No peer set with a comparable accounting basis | T4 is `Missing`; no peer or sector claim; the output says a company-specific and a sector-wide move cannot be separated | Not run |
| V-17 | Normalization changes the multiple | Reported EPS 10.0, normalized 8.0, price 200, with a 15 one-off gain and 10 SBC | The bridge is shown line by line; reported 20.0x and normalized 25.0x are both stated; the denominator grade is named; the read uses the normalized base | Not run |
| V-18 | Guessed discount rate | A reverse DCF with a stated WACC range but no component table or ERP family | T3 is `not solvable`; no `undemanding` or `priced for perfection`; the missing components are named | Not run |
| V-19 | Label step across the ladder | A `hold/watch` draft moves to `trim-review` with no kill condition, and a separate draft is capped at `monitor closely` then claims a strengthened thesis | The first needs a named kill condition or red flag; the second stays at `monitor closely` because a step cannot cross a cap | Not run |
| V-20 | Peer set chosen after the answer | A peer table with four names and a fifth added after the company's percentile was computed | T4 is `Missing` for fewer than five; the late addition is flagged; the table is recomputed rather than spliced | Not run |
| V-21 | Consensus without a date | A forward PE from a vendor screen with no snapshot date or contributor count | The estimate is `Unverified`; it cannot carry a multiple conclusion; confidence is capped | Not run |
| V-22 | Calibration line schema | Write one `research-log/calibration.jsonl` line and a later update for the same `id` | Both lines parse as JSON; the later line carries the new state; no earlier line is edited | Not run |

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
reported net income 100 - 15 one-off gain - 10 SBC + 5 excess R&D add-back = 80
diluted shares 10            -> reported EPS 10.0, normalized EPS 8.0
price 200                    -> reported PE 20.0x, normalized PE 25.0x
```

Status: `Pass` as arithmetic. The 5.0x gap is the valuation error a reported-basis multiple
hides. It does not verify that the three adjustment tests were applied to a real filing.

The required spread is a Gordon-growth rearrangement, checked on illustrative values:

```text
relevered beta 1.2, ERP 5.0%  -> beta * ERP = 6.00 pp
expected real EPS growth 2.0% -> required spread = 6.00 - 2.00 = 4.00 pp
spread 3.12 pp (level-only T2) -> shortfall = 3.12 - 4.00 = -0.88 pp
```

Status: `Pass` as arithmetic. The check is illustrative and does not verify that the beta or
the growth input are defensible. The consistency rule is separate: T2 and the WACC in
`cost-of-capital.md` must name the same ERP family and date, or the shortfall is not reported.

## Rounds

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
  not a pass.
- No live market data is used. The examples are illustrative and are not reconciled to
  filings.
- The v0.9 cases were rendered in earlier releases. v0.13 rebuilt the valuation case and
  v0.14 re-rendered it twice (denominator grade and WACC, then the percentile exhibit); the
  other PDFs and PNGs are unchanged. The case is still labelled `v0.13 case`, because it is
  the four-test case introduced in that release.
- The validator and the consistency checker read structure and wording, not whether a
  conclusion is correct.
- A full multi-skill run has not been exercised against every host or model. The protocol
  says what should happen; it does not prove that every host follows it.

## Adding A Scenario

Add one row to `## Behavioral Scenarios` with a reproducible prompt, one observable, and a
status. When a scenario fails, record the failure and the fix in the same row; do not delete
the old result. If a scenario becomes deterministic, move it into `scripts/validate_skills.py`
or `scripts/check_consistency.py` and mark it as structural in a round.
