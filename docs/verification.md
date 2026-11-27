# Verification Record

lens has two verification layers:

- **Structural** — `scripts/validate_skills.py` checks frontmatter, reference routing,
  output-block order, version consistency, example coverage, and dist parity.
- **Behavioral** — this file records whether the gates actually change an output when they
  should. Structural validation does not prove behavior, and a validator result is never
  evidence that a behavioral scenario passed.

A behavioral scenario is `Pass` only when the expected label, cap, refusal, or block is
visible in the output. Use `Not run` rather than implying coverage.

## How To Run

Structural checks:

```bash
bash scripts/validate-skills.sh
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

## Structural Checks

| Check | Method | Result |
|---|---|---|
| Skill validation | `bash scripts/validate-skills.sh` | Pass — 6 skills |
| Dist parity | `REQUIRE_DIST=1 bash scripts/validate-skills.sh` | Pass |
| Version consistency | validator compares `VERSION`, every `metadata.version`, and the latest `CHANGELOG.md` heading | Pass — 0.14 |
| Example coverage | validator checks both READMEs and `examples/*.html` | Pass — 6 skills, 7 cases |
| README image paths | validator checks every README image reference | Pass |
| Example rendering | `scripts/render-examples.sh` on the changed case | Pass — valuation case re-rendered in v0.14, 2 pages; PE exhibit plots the percentile of the rolling window on a time axis from 2022-06, 8 samples, P20/P80 lines, peak and current annotated |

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

Status: `Pass` as arithmetic. The example has no real-yield history, so the spread percentile
is not computed; the test is `Partial` by design.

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
spread 3.12 pp (T2 above)     -> shortfall = 3.12 - 4.00 = -0.88 pp
```

Status: `Pass` as arithmetic. The check is illustrative and does not verify that the beta or
the growth input are defensible. The consistency rule is separate: T2 and the WACC in
`cost-of-capital.md` must name the same ERP family and date, or the shortfall is not reported.

## Current Results

| Date | Release | Scope | Result |
|---|---|---|---|
| 2026-11-24 | 0.12 | Structural checks, arithmetic check, P0/P1 protocol, 2026-11-24 example refresh | Structural and arithmetic pass; behavioral scenarios not run |
| 2026-11-25 | 0.13 | Four-test valuation read, spread utility, valuation case rebuild | Structural and arithmetic pass; behavioral scenarios not run |
| 2026-11-26 | 0.14 | Earnings normalization, cost of capital, label ladders, peer-set protocol, consensus rule, calibration schema, source-to-field playbook | Structural and arithmetic pass; behavioral scenarios V-17 to V-22 not run |

The behavioral scenarios require a model session and a human or harness judgment. They are
not part of CI, and the validator cannot substitute for them.

## Not Verified

- No automated model-behavior harness runs the scenario matrix. A `Not run` row is a gap,
  not a pass.
- No live market data is used. The examples are illustrative and are not reconciled to
  filings.
- The v0.9 cases were rendered in earlier releases. v0.12 re-rendered the catalyst case, v0.13
  rebuilt the valuation case, and v0.14 re-rendered it again with the denominator grade and the
  9.0% WACC in the T3 row; the other PDFs and PNGs are unchanged. The case is still labelled
  `v0.13 case`, because it is the four-test case introduced in that release.
- The validator checks structure, not whether a conclusion is correct.
- A full multi-skill run has not been exercised against every host or model. The protocol
  says what should happen; it does not prove that every host follows it.

## Adding A Scenario

Add one row to `## Behavioral Scenarios` with a reproducible prompt, one observable, and a
status. When a scenario fails, record the failure and the fix in the same row; do not delete
the old result. If a scenario becomes deterministic, move it into `scripts/validate_skills.py`
and mark it as structural here.
