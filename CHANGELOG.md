# Changelog

Release history for lens. Versions match `metadata.version` in each `SKILL.md` and the
top-level `VERSION` file.

## Unreleased

The brand exports completed, the repository renamed, the mark registered in the taoque
family, and the product site published at `lens.taoquo.com`. An output now opens with a
summary a reader new to the method can restate, explains every closed-vocabulary term on
first use, keeps its audit tables in a companion file, and stays inside a length budget. The
validator, the review gate, the skill templates, and the example enforce it. No skill was
added or removed and the version is unchanged.

A point-in-time band can now be built from a vendor daily close, under a condition. Two
vendor kline feeds are registered, a second source on another host must reproduce the
first's dates and closes, and a price that passes is `vendor-derived`: Tier 3, conviction
bounded at `medium`, and the band cannot by itself support an action stance. An exchange
close file or a licensed `price-*` feed stays Tier 2 and carries no such bound. No skill
was added or removed and the version is unchanged.

Every behavioural scenario was re-run against the reader layer, one real-data run was written
to the research log, and the Chinese edition was read by a second reader. The runs exposed
defects in the method files, the validator, the example's data, and the translation memory;
this section fixes them. No skill was added or removed and the version is unchanged.

- `references/skill-contract.md`: the template's `## Conclusion` block is the output's
  summary — the label line, then three to six sentences for a reader new to the method: the
  conclusion in ordinary words, the two strongest reasons each with one number, its unit,
  and its date, the review date and the evidence that would change the view, and no rule,
  test, or screen ID. A closed-vocabulary token (label value, domain read, freshness grade,
  test status, treatment) is explained in the reader's language on first use, with a rule ID
  named in words; later uses carry the token alone. The audit tables leave the body: when the
  card holds more than twelve core figures, freshness rows, or pool entries, the body prints at
  most twelve decisive rows of each and names a companion file beside the output that carries
  the full tables. Prose outside tables, code, and figures stays within 3,000 English words or
  7,000 Chinese characters. The contract's budget moved from 8 KB to 9 KB and the five always-on
  files' total from 54 KB to 55 KB, so the reader-layer rules fit.
- `references/review-and-calibration.md`: the review table gains a Comprehension dimension — a
  reader new to the method can restate the conclusion, its strongest reasons, and the review
  date from the opening summary, and every closed-vocabulary term is explained on first use —
  and an eighth blocking condition. A failed structure check now reads STR-1 to STR-8.
- `scripts/validate_output.py`: four structure checks. STR-5 reads the opening summary (the
  label line, three to six sentences, no rule, test, or screen ID); STR-6 the first-use gloss;
  STR-7 the audit companion, which `--companion` supplies; STR-8 the length budget. A Chinese
  output is read with `condensed` as a profile value, so a Chinese condensed output is
  validated like the English one.
- `scripts/fixtures/outputs/`: every fixture carries the opening summary and the glosses;
  `scripts/fixtures/outputs/event-mode-condensed.zh-CN.md` is new.
- `*/SKILL.md`: each Output Template's `## Conclusion` block asks for the label line first and
  then three to six sentences.
- `examples/lens-v019-chain-nvda.*`: rebuilt on the reader layer — the opening summary, the
  glosses, and twelve decisive rows per audit table — with the new
  `examples/lens-v019-chain-nvda.audit.md` and `examples/lens-v019-chain-nvda.zh-CN.audit.md`.
  The English edition is 24 pages and the Chinese 26.
- `tools/examples/build_chain_case.py`, `tools/examples/chain_case_zh.py`,
  `tools/examples/folio_helpers.py`: the audit companions, the gloss table, a number mask that
  no longer carries a comma into a translated figure, and the core-figure table's opt-out of
  the keep-together class, which left a near-empty page in the Chinese edition.
- `scripts/check_consistency.py`, `scripts/test_check_consistency.py`, `AGENTS.md`: the
  `skill-contract.md` budget of 9,000 bytes and the core total of 55,000.
- `.github/workflows/validate.yml`, `README.md`, `README.zh-CN.md`,
  `docs/implementation-plan.md`, `tools/examples/README.md`: the example is validated with its
  companion, the checklist carries STR-5 to STR-8, and the page counts are the rendered ones.
- `README.md`, `README.zh-CN.md`: the shared-contract section names the summary rule.
- `assets/icon-1024.png`: re-exported. The inner frame was filled solid black in the export
  the rebrand added, which hid the lens symbol; the avatar now shows the mark on its
  `#F6F0EA` ground.
- `assets/icon-128.png` and `assets/share.png` (new): the simplified mark for 32pt and
  below, and the 1200 × 630 share card.
- `scripts/export-marks.sh` and `scripts/share-card.html` (new): every brand PNG is
  exported from the two SVGs and the card's HTML by one command.
- `docs/brand.md`: the export list, the "where the identity appears" table, and the open
  items now match what the repository does.
- `README.md`, `README.zh-CN.md`, and `references/state-card.schema.json`: the repository
  is `taoquo/lens-skills`.
- `site/` (new): the product site at `lens.taoquo.com`, a static page in English and
  Simplified Chinese with no JavaScript and no build step. `site/public/styles.css` defines
  the eight web roles of the taoque family and the one serif stack, and nothing else;
  `site/wrangler.jsonc` and `site/package.json` serve it from the Cloudflare Worker
  `lens-site`.
- `scripts/export-marks.sh`: an export now also refreshes the mark and the brand PNGs under
  `site/public/assets/`, so the site's copies cannot drift from `assets/`.
- `scripts/check_consistency.py`: `.wrangler` is skipped, so the file a dry run writes
  under `site/` is not scanned and the scanned-file count no longer depends on whether the
  dry run was run.
- `AGENTS.md`, `README.md`, `README.zh-CN.md`, and `docs/brand.md`: the site is documented
  as a place the identity appears, with its preview and deploy commands.
- `scripts/feeds.json`, `references/market-data-feeds.md`: two feeds, `vendor-eastmoney-kline`
  and `vendor-tencent-kline` (25 feeds). Both are Tier 3, need no auth, and stay `disabled`:
  the licence is not established, so a fetch needs `--allow-disabled` and the payload stays
  on the machine.
- `scripts/lens_data.py`: per-feed readers for the two kline payloads, so a business code
  inside a `200` is unrecognized rather than an empty market, and a JSON body labelled
  `text/html` is parsed as JSON. `health --allow-disabled --feed-id` records a check date
  without changing a disabled feed's status. `pit --price-source` writes the price record
  into every row's `basis`.
- `scripts/price_feed_check.py` (new): the eight-check fidelity check on two local snapshots.
  It opens no connection and writes `date,close` only when no check fails.
  `scripts/test_price_feed_check.py` (new) covers it.
- `references/market-data-feeds.md`: the Two-Source Fidelity Check section, the vendor-close
  rule under Point-In-Time Rules, six Known Traps rows (business code inside HTTP 200, US
  identifier form, row-count cap, JSON served as `text/html`, damaged bar segment, unstable
  intraday cells), and the rule that a `200` carrying a business code is unrecognized.
- `equity-research/references/valuation-band.md`, `docs/valuation-band.md`,
  `docs/valuation-band.zh-CN.md`: the price stages carry the two-branch rule, and the guide
  gains the fetch, check, and `pit` commands.
- `sector-industry-research/references/peer-comparison.md`,
  `catalyst-event-monitor/references/data-sources.md`,
  `portfolio-risk-monitor/references/data-inputs.md`,
  `portfolio-risk-monitor/references/quant-risk-framework.md`,
  `trade-plan-risk-manager/references/risk-and-execution.md`: the price's tier and the feed
  lists follow the same rule.
- `AGENTS.md`, `README.md`, `README.zh-CN.md`: the commands, the feed count, and the
  checker.
- `docs/verification.md`: round 2026-12-24 re-runs the thirty scenarios, adds V-31 for the
  Comprehension dimension, records the first real-data run, and lists what the runs exposed.
  V-21's expectation is restated (`Undated` for an undated estimate; `Unverified` is a
  denominator grade) and V-27's clarified (CC-13 applies as a bound).
- `references/skill-contract.md`: a first-use gloss follows its token immediately; a layer the
  mode does not name is `skipped` and a layer it names and the run could not complete is `gap`;
  the `condensed` profile names the `## Layer Reads` heading, accepts the statement that no
  screen is computable, and prints an unscored `## Score Summary` in one line; a summary reason
  may state that no dated figure exists.
- `references/data-discipline.md`: one underlying record is one pool entry, with a second copy
  named in its locator; a figure whose period end is not stated is `Undated` even when its
  filing date is known; a user-provided plan parameter enters the pool as `Tier 3`;
  `vendor-derived` covers a publisher's own claim; an index provider's computed multiple is
  Tier 3.
- `references/skill-routing.md`: the research desk modes apply to every request, `quick` being
  the single-skill case; `calibration.md` is triggered by any run that produces a label, since
  the review cadence sets the review date.
- `references/scoring-standard.md`: CC-07 and the mode matrix state G2's rule (`add-candidate`
  is not available under a gap); adjudication names the upstream rule when two rules set the
  same bound.
- `references/review-and-calibration.md`: the eighth blocking condition covers any failed
  structure check; the red-team pass records the tighter bound for the reviser to apply
  instead of taking it as the reviewer; a constructive stance runs the bear case.
- `references/cost-of-capital.md`, `references/base-rates.md`, `equity-research/SKILL.md`,
  `equity-research/references/earnings-normalization.md`: a user-stated component is not a
  source; a record of past reactions is a history comparison that needs a base-rate row; a
  run that cannot ask records the region and currency as not stated; share-based compensation
  stays in reported profit and is not deducted again; an undisclosed amortization of excess
  capitalized development makes the denominator `Unverified`.
- `scripts/validate_output.py`, `scripts/test_validate_output.py`: C3 refuses `add-candidate`
  under a required-layer gap whatever the conviction; a red-flag or gate id may be a phrase,
  as the state-card schema allows, and STR-5 and STR-6 read it; three tests added.
- `scripts/pe_band_chart.py`: the skipped-row counts print before the tool exits on a series
  with no positive PE.
- `scripts/check_consistency.py`, `scripts/test_check_consistency.py`, `AGENTS.md`: the five
  always-on files' total budget is 56 KB (55,680 bytes in use), and the review gate's blocking
  conditions are eight.
- `examples/data/chain-nvda-state.json`: the off-balance-sheet screen row reads the filing's
  additional-commitments table correctly — AI cloud agreements 36,000 and data center leases
  not commenced for third party 20,000, 56,000 in total, where the row previously called
  56,000 the AI cloud agreements.
- `tools/examples/build_chain_case.py`: the dividend sentence carries its currency, and a
  gloss in the Chinese edition no longer leaves a space after its closing parenthesis.
- `tools/examples/chain_case_zh.py`: the memory holds one entry per string the builder prints
  (593). A second `STRINGS` dictionary shadowed the first, which left 706 dead entries, and 117
  more were unused; all were removed. The second reader's findings were applied in 69
  replacements and checked against the rebuilt edition.
- `examples/lens-v019-chain-nvda.*`: rebuilt and re-rendered from the corrected card and
  memory; 24 pages in English and 26 in Chinese.
- `README.md`, `README.zh-CN.md`: the review gate's seven dimensions and eight blocking
  conditions; the Chinese README follows the edition's 基础概率 and 复核.
- `site/public/index.html`, `site/public/index-zh.html`: the case's page counts are 24 and 26.
  The live site is not redeployed in this round.
- `scripts/feeds.json`, `references/market-data-feeds.md`: `treasury-real-yield`,
  `treasury-nominal-yield`, and `cboe-vix-history` were checked on 2026-12-24.

## v0.19 The Band Production Process And The Case's Chinese Edition

The band production process, the case rebuilt on it, and the case's Chinese edition. No
new skill, no runtime, no third-party dependency, and no new mandatory output block.

- `equity-research/references/valuation-band.md`, `docs/valuation-band.md`, and
  `docs/valuation-band.zh-CN.md`: the band method is organised as a seven-stage production
  process (subject and comparability, earnings, market cap, pairing, window and lines,
  aggregation, reading), each stage with one input, one rule, and one thing to record, and a
  collection-density table states how often each series is collected. One construction serves
  three subjects: a company's own PE(TTM) as T1, an industry basket, and an index. Stage 5
  adds the distribution check and states the realised coverage of the mean lines; the
  reading states that a position is a rank in one window, can persist, and has two
  variables.
- `examples/data/chain-nvda-state.json`: 18 `band.*` figures for the production process and
  the collection density, each with its cross-check and estimate method. The card carries
  389 core figures.
- `examples/lens-v019-chain-nvda.html`, `.pdf`, and `.png`: rebuilt under this release
  label and renamed from `lens-v018-chain-nvda`. The valuation band section carries the
  realised coverage of the mean lines and of the percentile band, the Band Production
  Process table, and the Collection Density table. The PDF is 30 pages.
- `examples/lens-v019-chain-nvda.zh-CN.html`, `.pdf`, and `.png` (new): the Simplified
  Chinese edition of the same case, 32 pages, with its own chart artifact
  `examples/assets/folio/line-chart-chain-band-zh-edbcc6e96d-7df42bf18ec8.svg`. It reads the
  same state card and band series as the English edition.
- `tools/examples/build_chain_case.py`, `tools/examples/folio_helpers.py`, and
  `tools/examples/chain_case_zh.py` (new): one run of the builder writes both editions. The
  Chinese wording lives in a translation memory keyed on the English string with its numbers
  lifted out and its code spans kept; a string with no entry, a dropped or extra number, or a
  changed code token stops the build. Record columns are quoted, and the closed vocabularies
  stay in English.
- `scripts/validate_output.py`: `--lang zh-CN` reads a Chinese output with the Chinese words
  for the six blocks, the disclaimer, the score headings, the core-figure and bounds table
  headers, and the layer names. The closed vocabularies stay in English in every language. A
  condensed output has no Chinese wording yet, and STR-4 says so instead of passing without
  looking. The check count stays 43.
- `scripts/check_consistency.py`: a language edition of an example,
  `examples/lens-vNNN-<case>.<lang>.html`, is checked against the case's own state card and
  band series; a number written next to a Han character is read as a number; `值` is a value
  header; and the Chinese chart labels name their band columns.
- `scripts/test.sh`: eight suites, 709 tests.
- Both READMEs carry the two editions in the coverage table; `AGENTS.md`,
  `tools/examples/README.md`, both band guides, and CI name the Chinese edition.

## v0.18 The Corrections After The Matrix: Share Splits, The Filing-Document Feed, And The Rule Ids The Runs Asked For

v0.17 put the example's numbers in CI. This release closes what its matrix re-run left open:
a point-in-time series that survives a share split, a feed that reads a filing's own document,
the rule ids and fields the runs could not write, and the wording the matrix runs disagreed
on. No new skill, no runtime, no third-party dependency, and no new mandatory output block.

- `scripts/lens_data.py pit` and `scripts/pe_band_chart.py`: the point-in-time stitch now
  reads the whole snapshot's cover-page share count and pairs each jump in it with a
  single-day price move of about the inverse factor. It restates the share count and EPS for
  the splits it confirms, writes `after-split=<ratio>@<date>` in the `basis` column of the
  rows on the new basis, and marks the rows a jump nothing confirms puts in doubt, which the
  caller resolves with `--splits DATE:RATIO`, `--price-basis adjusted`, or `--splits none`.
  The chart reads that column: when a split falls between the two ends of its decomposition
  it reports no dominant side and carries a `restated` decomposition on one basis.
  `scripts/lens_calc.py decompose` reports a residual it cannot explain as `implied_ratio`
  and calls the move `inconsistent`.
- `scripts/lens_data.py`: the `sec-filing-document` feed fetches one document of one filing
  by its archive path, as bytes. A health check verifies it only when the answer is a
  document; a JSON answer leaves the row unchanged. `scripts/feeds.json` and
  `references/market-data-feeds.md` hold 24 feeds, eight of them `verified`.
- `scripts/validate_output.py`, `references/state-card.schema.json`,
  `references/scoring-standard.md`, `references/review-and-calibration.md`: a bound from a
  domain-read effect, a degradation table, or a skill's own gate takes the id `GATE:<name>`
  and must appear in the output; a label no rule bound writes `NONE`. The red-team trigger
  fires for a `hold` that names a binding constraint. Every pool entry carries
  `published_at` (null when the source states none) and every `Unavailable` freshness row a
  `reason`; the document's bounds table and each layer's bounds must carry what the card
  attributes to them. L2 accepts the event date or the first trading day after it as the
  review date, `valuation.currency` is required only once a test has run, `GAP:<name>` may
  carry digits, and a range of ids in running text is not read as a citation. The check
  count stays 43.
- Wording the matrix runs disagreed on: index-provider data is Tier 2 and a vendor's
  computed multiple is Tier 3; the band needs 750 daily observations, with 250 valid
  observations in the window before a band is drawn at a date; the aggregate read with two
  `Full` tests is `Two tests only`; `as_of` is the calendar date a period ends on; a source
  with a description but no stable locator may enter the pool. `Margin Of Safety` in
  `equity-research/references/valuation-read.md` no longer repeats
  `references/implied-expectations.md`.
- `examples/lens-v018-chain-nvda.html`, `.pdf`, and `.png`: the full-chain case, rebuilt
  under this release label and renamed from `lens-v017-chain-nvda`. Its company layer was
  rebuilt from the notes of the two filings, read through the new feed; the card carries 371
  core figures, a 22-source pool, and four falsifiable triggers. In
  `examples/data/chain-nvda-band.csv` only the `basis` column changed: 516 rows dated on or
  after 2024-08-28 carry `after-split=10@2024-08-28`.
- `docs/verification.md`: round 2026-12-12 records these corrections and re-runs the seven
  scenarios they touch; round 2026-12-13 releases them.
- `scripts/test.sh`: eight suites, 685 tests.

## v0.17 The Worked Case: The Full-Chain Example, Its Numbers In CI, And The Calibration Loop

v0.16 made the inputs auditable. This release makes the method demonstrable: one full-mode
run on a real issuer, reconstructed as of a past date from filed data and a point-in-time
price series and typeset from its research state card; the example's numbers and release
label are checked on every commit; and the calibration loop is demonstrated on the same
card. No new skill, no runtime, no third-party dependency, and no new mandatory output
block.

- `examples/lens-v017-chain-nvda.html`, `.pdf`, and `.png` (new), built by
  `tools/examples/build_chain_case.py` and `tools/examples/folio_helpers.py` (new): the
  full-chain case on NVIDIA, reconstructed as of 2026-08-27. The builder takes every figure
  from the state card and the band series, so a number typed into the builder is drift; the
  HTML is an export and is never hand-edited. The seven pre-v0.15 cases, their builders, and
  their data were removed.
- `examples/data/chain-nvda-state.json` (new): the run's research state card — 287 core
  figures, a 16-source pool, the label `hold` / `low` conviction / `gap` evidence /
  `standing` contingency bound by the earnings-quality red flag, three falsifiable triggers,
  and a review date of 2026-11-25. `examples/data/chain-nvda-band.csv` (new): 1,255
  point-in-time PE observations with their rolling P20 / P50 / P80 bands. The retrieval
  envelopes of the snapshots the card was built from are under `examples/data/snapshots/`.
- `scripts/check_consistency.py`: two rules, 20 in total. `example-numbers-traceable`
  requires every number an example prints in an HTML table to be in that example's state
  card, or, in a chart's accessible data table, in the band series at the same date and
  series; a row keyed by a card figure must print that figure's own value.
  `example-version-label` requires the release label in the example's cover to equal
  `VERSION`, so a version bump without a rebuild is drift.
- `.github/workflows/validate.yml`: two steps check the example against its state card with
  `scripts/validate_output.py` and the card as a research-log record with
  `scripts/lens_log.py validate`.
- `examples/data/chain-nvda-calibration.jsonl` and `docs/calibration-report-sample.md` (new),
  `references/calibration.md`: the calibration loop on the chain card. The open row is
  `lens_log.py append`'s output and the reviewed row is `lens_log.py close`'s; the reviewed
  row records outcome `unresolved`, because the 10-Q the triggers name was not filed inside
  the horizon, with `error_source` `timing` and no rule change. The report sample is
  `lens_log.py report --quarter 2026Q3` run on those rows. A test in
  `scripts/test_lens_log.py` fails when the rows stop matching the card or the sample stops
  matching the report.
- `equity-research/references/valuation-read.md` and
  `equity-research/references/valuation-band.md`: `valuation-framework.md` was split into
  the four-test read and the band construction. The method text moved verbatim, both files
  are routed from `equity-research/SKILL.md`, and the checker's `md-path-resolution` rule
  gained a retired-path declaration so that the history files may still quote the retired
  path.
- `scripts/lens_data.py`: a CSV payload's latest date is read as a date. A `MM/DD/YYYY`
  series previously produced its largest string as the envelope `as_of` — `12/31/2025` for a
  VIX file whose last close was 2026-12-04.
- `scripts/feeds.json` and `references/market-data-feeds.md`: the first live health check.
  Nine feeds were checked, seven answered and are `verified` with the date 2026-12-06, one
  was refused, and one failed. `sec-fulltext` stays `unstable` and `fred-series` stays a
  `candidate`; no filing document was read.
- `scripts/validate_output.py`: in `quick` mode the owning skill is inferred from the layers
  the card did not skip when one skill owns them all, so C2, C3, and C6 run for the
  two-argument command; when more than one skill owns them, C2 asks for `--skill`. The JSON
  report carries `owning_skill`. Before, the three checks were skipped silently without the
  flag.
- `scripts/lens_data.py` and `scripts/lens_calc.py`: the tool banner and the User-Agent read
  the release from `VERSION` instead of a hard-coded number.
- `docs/verification.md`: round 2026-12-06k re-runs all thirty behavioural scenarios against
  this tree. Every observable held; the output validator rejects the cards of V-01 and V-12
  on the runs' own artifacts, and V-17's expectation is restated to the case the amended
  fixture produces.
- `scripts/test.sh`: eight suites, 597 tests.

## v0.16 The Data Layer And The Method Layer: The Feed Registry, The Fetch Tool, And The Calculator

v0.15 made the label auditable. This release makes the inputs auditable: one registry of the
public feeds a run may reach, a fetching tool that writes a snapshot and an envelope, a
point-in-time stitch for a historical multiple, a calculator whose every function has a
known-answer test, and the method files that now name the function each step calls. No new
skill, no runtime, no third-party dependency, and no new mandatory output block.

- `references/market-data-feeds.md` (rewritten) and `scripts/feeds.json` (new): one registry
  of 23 feeds across the US, Hong Kong, A-share, and global macro. A row carries the market,
  the endpoint, what the payload holds, the tier, the auth (`none` / `user-agent-contact` /
  `api-key-env`), the rate limit, the licence, the traps, the date a health check last
  succeeded, and the status (`candidate` / `verified` / `unstable` / `manual` / `disabled`).
  No row is `verified` yet: a status changes only when `scripts/lens_data.py health`
  succeeds and records the date. An availability matrix states before a run what each method
  can reach in each market and the fallback when it cannot, so a gap is reported instead of
  a substitute source being found after the fact.
- `equity-research/references/valuation-framework.md`: T2 gains a fourth status,
  `Substitute`, for a market with no real-rate curve and no breakeven series (Hong Kong and
  A-share). The substitute spread is the nominal earnings yield less the same-currency
  nominal 10-year government yield — the Exchange Fund Note yield for HKD, the China
  government bond yield for CNY — and HIBOR does not stand in for it. The inflation basis
  must match on both sides or the status is `Missing`. `Substitute` counts as `Partial` in
  every rule, the read is `history-relative only`, it cannot by itself raise the stance,
  and CC-13 binds.
- `scripts/lens_data.py` (new): `feeds` lists the registry, `health` checks the enabled
  feeds, `fetch` retrieves one feed, and `pit` rebuilds a point-in-time PE series from a
  companyfacts snapshot and an unadjusted price series. A fetch writes the payload as a
  snapshot and its envelope beside it; `--offline` replays the latest snapshot for the same
  parameters and never opens a connection. A `manual` feed is refused, a `disabled` feed
  needs `--allow-disabled` and a known licence, a `user-agent-contact` feed needs
  `LENS_CONTACT`, and an `api-key-env` feed reads `LENS_API_KEY_<FEED_ID>`; no key is
  written into the repository or a snapshot. Exit codes are 0, 2, 3, 4, and 5 for ok,
  usage, fetch failure, an unrecognized response, and a refusal.
- `scripts/lens_calc.py` (new): `bridge`, `wacc`, `spread`, `breakeven`, `g-bounds`,
  `reverse-dcf`, `value-driver`, `band`, `decompose`, and `t2-t3`, as pure functions and a
  CLI. Rates are decimals. `scripts/test_lens_calc.py` holds the known answers, including
  8% ROIC at 30x as `not solvable` and the highest defensible P/E as `1/r`.
- `scripts/pe_band_chart.py`: the band arithmetic is `lens_calc.py`'s, with byte-identical
  output; the window diagnostics (effective sample, pinned segment, band-width percentile)
  are written through `--diagnostics`; the last-node value label is gone; the knowledge date
  is checked in every input mode.
- Method files: `references/implied-expectations.md`, `references/cost-of-capital.md`,
  `references/base-rates.md`, `references/earnings-quality-screens.md`,
  `references/capital-allocation-record.md`, `references/consensus-record.md`, and the
  equity `valuation-framework.md`, `earnings-normalization.md`, `modes.md`, and
  `sector-adjustments.md` now name the calculator function each step calls. The base-rate
  table is required by the catalyst and equity output templates; an undated consensus
  snapshot is `Undated`; the worked normalization bridge no longer deducts share-based
  compensation twice or adds back capitalised development without its amortisation.
- Five non-equity skills: every indicator in their data-input files carries a registry
  `feed_id` or defaults to `Unavailable`.
- `scripts/validate_skills.py`: `check_feed_registry_parity` fails when
  `scripts/feeds.json` and the registry tables disagree, when a row's market, tier, auth,
  or status is not a declared value, or when a `verified` feed carries no date.
- `scripts/test.sh`: eight suites, 561 tests. The feed tool is exercised with a fake opener
  and a dead proxy, so no test reaches a host.
- `docs/valuation-band.md` and `docs/valuation-band.zh-CN.md`: the guide documents building
  the series with `lens_data.py pit` and reading the window diagnostics.
- `docs/verification.md`: V-23 to V-30 were added and run. Seven held on the first run;
  V-26 exposed an offline replay that returned a snapshot's envelope instead of its
  payload, which is fixed with a regression test.

The examples in `examples/` still predate v0.15 and are being replaced.

## v0.15 One Label, Four Dimensions: The State Card, The Validator, And The Research Log

v0.14 said how to build a valuation read. This release makes the label itself auditable. A
label is no longer one rung on a ladder but four dimensions that are bounded separately; one
research state card carries a run across layers; a validator checks a finished output against
that card; and a research log records what the label was and what it became. No new skill, no
runtime, no third-party dependency, and no new mandatory output block.

- `references/scoring-standard.md` (rewritten): the research label is `stance` (`add-candidate` > `hold` > `trim-review` > `exit-review` > `avoid`), `conviction` (`high` > `medium` > `low`), `evidence` (`complete` > `partial` > `gap`), `contingency` (`standing` / `event-dated`), and the optional `short-candidate` flag. Grammar G1-G7, bounds that only tighten, a domain-read table in which a read produces bounds rather than a label, chain constraints CC-01 to CC-21, and adjudication that names one binding constraint instead of averaging conflicting layers. A scorecard dimension whose inputs are unavailable is not scored, so a missing rating is a company-layer `gap`, never `D`.
- `references/label-vocabulary.json` and `references/label-migration.md` (new): the closed vocabulary the consistency checker enforces, and the mapping from the v0.14 ladder for outputs, log entries, and examples written before this release.
- `references/state-card.schema.json` (new): one card per run, created before the first layer and tightened by every layer after it. It carries the mode, the profile, the seven layers, the label, the bounds, the source pool, core figures, freshness rows, triggers, open questions, and the review verdict.
- `references/skill-contract.md`: two output profiles, `full` and `condensed`, each with stated minimum content; the `Evidence Sources` table is the source pool (ID, source, date, tier, locator, used in).
- `references/skill-routing.md`: the mode matrix `quick` / `full` / `event` / `portfolio`, with required layers, optional layers, the skip rule, and the missing-layer cap.
- `references/data-discipline.md`: the provenance axis `reported` / `vendor-derived` / `derived` / `estimated` / `illustrative`, orthogonal to the five freshness grades; a publication date no longer stands in for `as_of`; an undated source can be pooled.
- `references/consensus-record.md` (new): the consensus-estimate record moves out of `data-discipline.md` into its own file, routed when a consensus estimate, a forward multiple, an implied growth rate, or a beat/miss comparison enters the analysis.
- `references/calibration.md` (new): review cadence, the `research-log/` convention (on by default, gitignored, with a `disabled` switch), the `calibration.jsonl` schema, the quarterly report, thesis decay, and error attribution.
- `references/review-and-calibration.md`: structure is a gate. A failed `scripts/validate_output.py` check in S1-S4 sends the draft back as `REVISE`.
- `scripts/validate_output.py` and `scripts/mini_schema.py` (new): 43 checks over a card and a finished output, in seven groups — structure, label, evidence, dates, triggers, valuation, and chain.
- `scripts/lens_log.py` (new): write a card, append its calibration row, list reviews due, and print the quarterly report.
- `scripts/check_consistency.py`: 18 rules, including the mode matrix, the provenance enum, the core size budget, and bilingual parity.
- `scripts/test.sh` and `scripts/test_*.py` (new): four suites, run in CI after the package parity check.
- `docs/verification.md`: the 22 behavioral scenarios were run and recorded with their failures and fixes.
- Six `SKILL.md` files, `README.md`, `README.zh-CN.md`, `AGENTS.md`: the profile line, the source pool table, the equity core figure check, the routing entries, and the release number.

The examples in `examples/` predate this release and still carry the pre-v0.15 label ladder.

## v0.14 Financial Construction: The Denominator, The Discount Rate, And The Ladder

v0.13 said which tests to run. This release supplies the construction those tests silently
assumed: what earnings the multiple is computed on, what discount rate the implied read uses,
what "one step" means between labels, how a peer set is built, how consensus is dated, and how
the framework learns from its own record. No new skill, runtime, or mandatory output block.

- `references/cost-of-capital.md` (new shared file): the discount rate is built, not chosen.
  Components table (`Rf`, ERP family, bottom-up relevered beta, country risk, size, cost of
  debt, tax, market-value weights, leases and minorities), the low/base/high range, the ERP
  families and the rule that T2's required spread uses the same one, business-model
  substitutions (cost of equity for banks and insurers, cap rates for REITs, allowed return
  for utilities, no beta-based WACC for pre-profit), sanity checks (terminal growth, `g/ROIC`
  reinvestment, forward-reverse reconciliation, ±100bp sensitivity), and failure boundaries.
- `equity-research/references/earnings-normalization.md` (new): the three tests for any
  adjustment, the reported-to-normalized bridge line by line, mid-cycle earnings for cyclicals,
  business models that do not normalize EPS, the `Clean` / `Watch` / `Unverified` denominator
  grades and their caps, and a worked arithmetic illustration.
- `equity-research/references/valuation-framework.md`: T1 runs a second band on normalized
  earnings when the denominator grade is `Watch`; T2 gains a `Required Spread` subsection
  (the Gordon-growth shortfall `spread - (beta * ERP - g)`, the required growth input, the
  FCF-yield variant, the Fed-model caveat as a cross-check only, and the market-level series
  it shares with the regime layer); T3 builds the WACC from
  `cost-of-capital.md` and solves on normalized NOPAT; the gate carries the denominator grade;
  T4 points at the peer-set protocol; the output asks for the earnings base and the rate.
- `references/scoring-standard.md`: new `Label Ladder`. The nine labels sit on a constructive
  ladder (`evidence-gap` < `monitor closely` < `event watch` < `hold/watch` <
  `add-candidate watch` < `high-priority watch`) and a negative ladder (`trim-review` <
  `exit-review` < `avoid`). A cap is a ceiling taken by minimum; "one step" means one adjacent
  position on a named ladder and cannot cross a cap; a cross-ladder move is a
  reclassification that needs a named kill condition or red flag. The Confidence table no
  longer caps at the undefined term `watchlist`, and the post-event row states the ladder.
- `sector-industry-research/references/peer-comparison.md`: new `Peer-Set Protocol` —
  selection frozen before the multiples are read, stated exclusions, aggregation (median,
  trimmed mean, when not to use each), dispersion (interquartile range, the "not a comparable
  group" threshold), SOTP weighting, provenance per name, and a change log that forbids silent
  set drift.
- `market-regime-monitor/references/indicator-definitions.md`: new `Market Valuation And The
  Price Of Risk` — index earnings yield, market spread, implied and growth-adjusted ERP, the
  spread's own percentile, the negative-spread read, and the requirement that the regime layer
  and the valuation layer use one ERP series.
- `references/data-discipline.md`: new `Consensus Estimates`. Every consensus value records
  its `consensus_date`, contributor count, 30/90-day revision, and dispersion. Revision
  direction is evidence; dispersion is the confidence limit; fewer than three contributors is
  a single broker estimate; point-in-time use takes the snapshot of that date.
- `references/review-and-calibration.md`: new `Calibration Log` (`research-log/calibration.jsonl`,
  one JSON object per state change, field-by-field schema, append-only) and a four-section
  `Quarterly Calibration Report` (hit rate by label, error attribution, gate performance
  including false negatives, rule changes proposed). A proposal backed by fewer than three
  comparable cases is a watch item, not a change.
- `equity-research/references/data-sources.md`: new `Source-To-Field Playbook`. Every decisive
  field mapped to an SEC XBRL tag and the `companyfacts` / `companyconcept` / `frames`
  endpoints, with the point-in-time rule (take the fact whose `filed` date is at or before
  `as_of`), the attributable-profit trap in `NetIncomeLoss`, and the HKEX/CNINFO and real-yield
  sources.
- `equity-research/SKILL.md`, `references/skill-routing.md`, `references/skill-contract.md`,
  `README.md`, `README.zh-CN.md`, `CLAUDE.md`: route the two new files, add the
  `cost-of-capital` trigger, and move the cross-cutting count from six to seven.

## v0.13 Four-Test Valuation Read: Answering High Or Low Without One Percentile

This release makes the valuation-layer question answerable. The v0.10 band answered where a
multiple sits in the company own history; it could not answer whether the valuation is high or
low, because it holds the rate regime and the earnings cycle fixed. A four-test read replaces
the single number, and a missing test now caps what the output may claim. No new skill,
runtime, or mandatory output block is added.

- `equity-research/references/valuation-framework.md`: new `Four-Test Valuation Read`. T1 own
  history is the existing band; T2 rate-adjusted earnings yield against the 10-year real
  government yield; T3 implied requirement from the reverse DCF; T4 cross-section against a
  named peer set of five or more on one accounting basis. Each test is `Full`, `Partial`, or
  `Missing`, with a verdict of `below`, `in line`, or `above`. The aggregate is never an
  average: the most conservative available test binds, four full tests give a full read, three
  cap confidence at Medium, two remove the valuation as a reason for an action label, and one
  or none is `not solvable`. A partial or missing T2 makes the read `history-relative only`. An
  `Earnings-Quality Gate` withholds the word cheap on unverified or peak-cycle earnings and
  caps the read at `reasonable`.
- `equity-research/SKILL.md`: new `valuation-read` mode for any high-or-low question, with the
  four tests as its method; `valuation-band` is recast as its T1. Three conclusion gates and
  two degradation rows carry the caps, and the output template asks for the four-test table.
- `references/implied-expectations.md`: new `One Test Of Four`. An implied read holds the
  discount rate fixed, so it states what growth the price requires, not whether the level is
  high.
- `references/scoring-standard.md`: three binding chain constraints. Two or fewer full tests
  cannot justify an action label; a partial or missing rate test makes every low-multiple
  statement history-relative; a low multiple on unverified or peak-cycle earnings cannot be
  called cheap.
- `references/skill-routing.md`: the implied-expectations trigger now covers the high-or-low
  question and points at the four-test read.
- `scripts/pe_band_chart.py`: `--real-yield-input`, `--yield-col`, and `--spread-table-output`
  compute the earnings-yield spread, its P20/P80 band, and its percentile, and mark the test
  `Full` or `Partial` in the summary JSON. A rate is borrowed for at most seven calendar days.
- `docs/valuation-band.md` and `docs/valuation-band.zh-CN.md`: new section on the four tests,
  the spread command line, and the Full/Partial status. The worked NVIDIA result is restated as
  a two-full-test read capped at `reasonable`.
- The seventh case is rebuilt and renamed to `examples/lens-v013-valuation-read-nvda` (from
  `lens-v010-valuation-band-nvda`): a four-row test table, a 3.1pp spread level, a missing peer
  set, and an earnings-quality gate that withdraws cheap. Both READMEs, the examples guide, and
  the case preview text follow the new name.
- `docs/verification.md`: four new behavioral scenarios (V-13 to V-16), a spread arithmetic
  check, and a 0.13 result row.
- `VERSION` and all `metadata.version` fields move to 0.13.

## v0.12 Adversarial Review, Falsifiable Triggers, And A Verification Record

This release closes the independence and behavior gaps left by v0.11. The quality layer
becomes enforceable rather than descriptive; no new skill, runtime, example, or mandatory
output block is added.

- `references/review-and-calibration.md`: new `Separation Of Duties` for the author,
  reviewer, reviser, and publisher passes, and a new `Red-Team Pass` for labels stronger
  than `hold/watch` or conclusions that depend on one dated catalyst. The pre-publication
  gate now requires measurable `What Would Change The View` triggers and adds two blocking
  conditions, for seven in total.
- `references/scoring-standard.md`: new `Adversarial Check` in `Label Adjudication`, and a
  `Falsifiable Triggers` format for `## What Would Change The View`: 2-4 triggers, each with
  a metric or event, threshold, window, direction, and tested layer, with at least one
  testing the binding constraint.
- `references/skill-contract.md`: conclusion gates require the red-team pass for strong
  labels; the output contract requires falsifiable triggers; data freshness requires the
  silent-failure checks.
- `references/data-discipline.md`: new `Silent Failure Checks` covering success-shaped error
  payloads, empty-list ambiguity, unit and scale errors, identifier normalization, field
  drift, placeholder rows, stale endpoints, duplicate sources, and calendar, currency, or
  accounting mismatches.
- New `docs/verification.md`: structural checks, twelve behavioral scenarios, an arithmetic
  check for the EPS/PE identity, current results, and a `Not Verified` section. Behavioral
  rows stay `Not run` until a model session exercises them; the validator is not presented
  as behavioral coverage.
- All seven examples are rebuilt on the 2026-11-24 snapshot and re-rendered. The equity,
  catalyst, portfolio, and trade cases now read the NVIDIA de-rating to 16.7x with earnings
  quality on watch, a fragile / de-risking regime at -5, weak cash conversion, and an
  unresolved governance event. The catalyst case carries measurable event checkpoints and a
  red-team objection; the v0.10 valuation-band case now ends at 16.7x, below its 32.5x lower
  band, with the EPS/PE decomposition restated as price +213%, EPS +1,125%, PE -74.4%.
- The example builders move from the gitignored `reports/` into `tools/examples/`, so the
  seven typeset cases are reproducible from the repository. `tools/examples/README.md`, the
  READMEs, and `CLAUDE.md` document the rebuild and render commands and the Folio
  dependency.
- The product is renamed to `lens` and adopts the taoque family identity: a family mark in
  `assets/lens-mark.svg`, a one-line README lede in place of the repository description,
  and example files renamed from `marketlens-*` to `lens-*`. `docs/brand.md` records the
  name, mark, and voice rules. The GitHub repository and install command keep the
  `marketlens-skills` name until the repository itself is renamed.
- `VERSION` and all `metadata.version` fields move to 0.12.

## v0.11 Research Quality Layer: Source Pools, Adjudication, And A Pre-Publication Gate

This release adds the operating discipline between a single skill's analysis and a finished
research answer. It does not add a skill; the v0.10 valuation-band case now carries the new
decomposition read.

- `references/data-discipline.md`: new `Source Pool And Claim Citation` sections. A source
  pool with stable IDs, three timestamps, locator, tier, and use; every decisive claim maps
  to a pool ID; duplicate vendor copies of one filing count once; independence is judged by
  origin, not count; fact, estimate, and opinion are separated at the sentence level;
  conflicting sources are cited together. No source-count target is imposed.
- `references/scoring-standard.md`: new `Label Adjudication` rules. The final label names the
  binding chain constraint; conflicting layers apply the tighter constraint rather than an
  average; `hold/watch` states what remains intact, what is missing, and the dated evidence
  that would move it; a label built on an assumed upstream layer is capped.
- `equity-research/references/valuation-framework.md`: the valuation-band read adds a
  `Decomposition` row and an output field. On a log basis, the price move splits exactly into
  the EPS(TTM) and multiple contributions, so a re-rating is not mistaken for earnings
  improvement. The skill mode, output template, and both valuation-band guides carry the
  same requirement.
- `references/review-and-calibration.md`: new `Pre-Publication Review` gate. Six content
  dimensions, two verdicts (`PASS` / `REVISE`), five blocking conditions, one revision round
  for a single-skill output and two for a multi-skill report, and residual issues recorded in
  the existing confidence blocks rather than a new mandatory block. The review record now
  cites source-pool IDs.
- `references/skill-contract.md`: new `Research State Card` for multi-skill runs. One compact
  card carries the question, date, mode, layer reads, label, binding constraint, freshness,
  source-pool IDs, and open questions. Downstream layers may tighten but not loosen. The
  output contract now ties `Evidence Sources` to the pool.
- `references/skill-routing.md`: new `Research Desk Modes` (`quick`, `full`, `event`,
  `portfolio`) with layer order, skip rules, missing-layer handling, and the one-label
  requirement. No orchestration runtime or new skill is introduced.
- READMEs and `CLAUDE.md` updated for the new quality layer. The v0.9 examples remain
  current; the v0.10 valuation-band case now shows the EPS/PE decomposition alongside the
  band, with re-rendered `.pdf` and `.png`.
- `VERSION` and all `metadata.version` fields move to 0.11.

## v0.10 Historical Valuation Band: A Rolling, Point-In-Time Cross-Check

This release adds one valuation-layer method, not a new skill. It answers whether the current
multiple is cheap or expensive against the company's own history, without turning that answer
into a forecast or a standalone signal.

- `equity-research/references/valuation-framework.md`: new `Historical Valuation Band` section.
  It defines the TTM denominator from point-in-time filings, total market cap, rolling windows
  of at least 750 trading days (prefer 1,250 days or a full cycle), percentile-first bands
  (P20/P80 or P16/P84), a log-PE cross-check, and the failure boundaries: structural break,
  denominator collapse or peak, one-offs, negative earnings, corporate actions, and rates.
- The same section includes a `Figure Contract` for a `Valuation Band` chart: the point-in-time
  PE line, rolling lower/middle/upper bands, current-value annotations, and a compact table
  fallback when the host cannot render a chart.
- `equity-research/SKILL.md`: new `valuation-band` mode and trigger, a reference-loading pointer,
  a conclusion-gate guardrail, a data-freshness rule, a workflow note, and an output-template
  line. The mode is explicitly a valuation-layer cross-check; it cannot satisfy the two-method
  gate or support a strong action label by itself.
- `equity-research/agents/openai.yaml`: metadata mentions historical valuation bands.
- New `scripts/pe_band_chart.py`: a dependency-free CSV-to-SVG utility that computes the
  rolling point-in-time band, emits the Figure Contract elements, and optionally writes the
  per-date band table and a latest-observation JSON summary. It remains the standalone
  fallback; the typeset case uses Folio's `line-chart` drawing instead.
- New `docs/valuation-band.md` and `docs/valuation-band.zh-CN.md`: the data contract, CLI
  options, point-in-time construction, reading guide, skill-mode usage, Figure Contract, and
  table fallback.
- New illustrative case `examples/marketlens-v010-valuation-band-nvda` in `.html`, `.pdf`, and
  `.png`, using `examples/data/nvda-pe-ttm-illustrative.csv`. It embeds a Folio `line-chart`
  fixture (`examples/data/nvda-pe-band-folio.json`) with eight quarterly samples, PE plus P20/P80
  series, a current-median rule, and the visible accessible table. NVIDIA at 55x sits at the 51st
  percentile of a 750-observation window, with a falling rolling median; the case keeps the
  band as a cross-check and leaves the label at hold/watch.
- READMEs updated for the new release, the seventh case, the chart utility, and the tutorial.
  The six v0.9 English examples remain current.
- `VERSION` and all `metadata.version` fields move to 0.10.

## v0.9 Shared Contract: One Copy Of The Rules, Enforced

This release changes structure, not methodology. It removes the duplicated operating rules
that every skill carried and makes the output contract executable.

- New `references/skill-contract.md` holds the rules every skill inherits: public-market
  research only, no personalized advice, the four mandatory shared routes, evidence-tier
  discipline, conclusion-gate behavior, the three timestamps and five freshness grades, and
  the six mandatory output blocks in order.
- Every `SKILL.md` now loads the contract and keeps only its domain-specific Core Rule,
  evidence sources, gates, degradation table, workflow, and output template. Shared
  boilerplate drops from six copies to one.
- `VERSION` is the single release source. The validator now checks that every
  `metadata.version`, `VERSION`, and the latest `CHANGELOG.md` heading agree.
- Validator hardening: output blocks are checked inside the fenced `Output Template` and
  must keep their relative order; the substring loophole that let
  `## Data Freshness Protocol` satisfy `## Data Freshness` is closed; the exact disclaimer
  is required inside the template; README coverage rows, example files, and README image
  paths are checked in both languages.
- Output templates aligned with the contract: `market-regime-monitor` moves
  `Data Freshness` to the end and adds `Confidence And Limits`; `sector-industry-research`
  adds a `Data Freshness` block and a `Freshness` column to its `Data Check` audit table.
- Examples rebuilt as six English Folio cases with NVIDIA as the core case, shipped as
  `examples/marketlens-v09-*` in `.html`, `.pdf`, and `.png`. The README coverage tables and
  image paths in both languages now point at the v0.9 files. The underlying case data stays
  illustrative and is not a live feed.

## v0.8 Capital Allocation: Where The Cash Went, And Whether The Promises Held

v0.7 made the reported numbers and the valuation method testable. Both still stopped
at the income statement. This release adds the one question a long-term holder
actually needs answered: over five years, where did every dollar the company
produced go, what did each destination earn, and how many times did management do
what it said it would do. A company can pass every earnings-quality screen and still
destroy value by reinvesting below its cost of capital.

- New `references/capital-allocation-record.md`. The capital-allocation red flags previously
  said M&A should have a clear strategic fit and buybacks should not merely offset
  compensation, which no threshold decides. The file starts with a five-year sources-and-uses
  ledger whose two sides must reconcile, with depreciation as the declared maintenance-capex
  proxy, and derives three framing ratios: reinvestment rate against cumulative NOPAT,
  shareholder return rate against cumulative FCF, and external funding dependence. Twelve
  return screens then measure what the spending earned: ROIIC over the window, the gap between
  the with-goodwill and ex-goodwill bases, incremental capital productivity, goodwill and
  acquired intangibles as a share of invested capital, cumulative impairment against cumulative
  acquisition consideration, post-acquisition ROIC change, buyback timing as a percentile of the
  company own trading range, buyback spend against SBC, net dilution, the implied-expectations
  read at the time of the largest repurchases, dividend coverage and its funding source, and
  idle cash. ROIIC carries three mandatory rules: both bases, both a three-year and a five-year
  window, and no single-year figure. Seven further screens measure stated intentions against
  outcomes: guidance hit rate, milestone slippage, strategic priority drift, whether the
  incentive plan contains any capital-efficiency metric, insider ownership depth excluding
  unvested options, insider net activity against company repurchases, and controlling-shareholder
  pledge. A sector table replaces the return screens for banks, insurers, REITs, utilities,
  pre-revenue biotech, commodity producers, and serial acquirers. An A-share section treats the
  performance-of-undertakings and use-of-raised-funds disclosures as primary evidence, because
  they are the only place any market publishes a project-level allocation audit, and a shortfall
  stated there is `Confirmed` rather than suspected. `Aggregate Read` maps the breach count to
  `disciplined`, `adequate`, `value-leaking`, and `destructive`, and an interaction table converts
  each read into the reinvestment credit the valuation may take.
- Overlap with `earnings-quality-screens.md` is declared rather than duplicated. Six screens
  already live there: share count trend, SBC intensity, ROIC versus WACC, goodwill share,
  impairment absence, and related-party share. They are computed once and carried over, and a
  breach is never counted in both aggregate reads. The division is by purpose: earnings quality
  asks whether the reported figures can be relied on, this file asks whether the decisions
  behind them were competent.
- `references/scoring-standard.md` adds capital allocation as a label layer and four binding
  chain constraints: `value-leaking` blocks `add-candidate watch`; `destructive` caps the label
  at `hold/watch` and forces a no-growth or replacement valuation anchor; a guidance hit rate
  below threshold forces any management-guidance forecast to be rebuilt on the company own
  historical rate; and a high reinvestment rate with ROIIC below WACC and demanding implied
  expectations caps the label at `avoid`. A new red-flag override covers reinvestment that keeps
  expanding while its incremental return sits below WACC.
- `equity-research`: `quick-value-score` goes from five dimensions to six, with the new
  Capital allocation dimension scored from the aggregate read. Rating bands are rebased to
  A = 15-18, B = 10-14, C = 5-9, D = 0-4. The output template adds
  `Capital Allocation And Management Record` before `Implied Expectations`, because ROIIC is an
  input to the reverse valuation rather than a comment on it. A conclusion gate requires the
  ledger to reconcile and ROIIC to be reported on both bases over two windows; two degradation
  rows mark the dimension unavailable when history is under three years or remuneration
  disclosure is aggregated only.
- `red-flags.md`: the Capital Allocation And Dilution section now routes to the computed
  screens, gains two items for below-WACC reinvestment and repeated unmet commitments, and the
  confirmation table maps the four allocation reads to `Watch`, `Suspected`, and failure, with
  the two A-share disclosures named as `Confirmed` without further work.
- The other five skills load the file by trigger: acquisition, buyback, dividend, and
  equity-raise events in `catalyst-event-monitor`; shared reinvestment-dependent theses as a risk
  cluster in `portfolio-risk-monitor`; peer ranking on return-on-incremental-capital in
  `sector-industry-research`, which also adds a capital-allocation comparison dimension; and the
  guidance-hit-rate haircut on plans that depend on management delivery in
  `trade-plan-risk-manager`. `review-and-calibration.md` adds capital-allocation error as a
  fourteenth attribution category, and `equity-research/references/data-sources.md` adds the
  market-specific primary sources for each screen.
- All six skills move to `metadata.version: 0.8`. Examples rebuilt as `marketlens-v08-*`.
- Example completeness pass. Every case now carries a `Data Freshness` section, which none of
  them had before, with the three timestamps from `references/data-discipline.md` and one of the
  five closed grades per input, so each stated confidence cap traces back to a named lagged or
  missing input rather than to prose. The market-regime case also gained the `Decision Impact`
  block it was missing, mapping the -3 axis total into what each downstream layer is and is not
  allowed to conclude. Both READMEs add a Coverage table recording the one-case-per-skill mapping
  and stating that `Evidence Sources` and `Disclaimer` are carried by the typeset footer.

## v0.7 Valuation: What The Price Requires, And Whether The Earnings Are Real

v0.6 widened what the toolkit could look at. This release fixes the two places where
a conclusion was still allowed to rest on an unexamined number: the valuation method
itself, and the reported earnings a multiple is applied to. Two cross-cutting
references are added, loaded by trigger.

- New `references/implied-expectations.md`. Valuation was previously stated as a set of
  methods with a caveat about ranges, which lets a forward DCF hide its conclusion inside
  WACC and terminal growth. The file inverts the question. `Growth Value Share` splits EV
  into the no-growth component at `NOPAT / WACC` and the growth component, with four bands
  and a mandatory explicit EV bridge. A six-step reverse DCF procedure fixes the observables,
  requires a WACC range instead of a point, solves for exactly one variable, and forces the
  solved variable into an absolute quantity such as terminal-year revenue, unit volume, or
  implied market share, because percentages hide impossibility. The value-driver identity
  `P/E = (1 - g / ROIC) / (r - g)` keeps growth and returns internally consistent: at r = 9
  percent, 30x implies about 7.3 percent perpetual growth at 15 percent ROIC and about 8.1
  percent at 8 percent ROIC. A table reads each common multiple as an implied statement,
  including the check that 12x EV/Sales against a mature 15x EV/EBIT implies an 80 percent
  steady-state EBIT margin. A business-type table names what to solve for when a reverse DCF
  does not fit: banks, insurers, REITs, regulated utilities, cyclicals, pre-profit platforms,
  and pre-revenue biotech. Margin of safety is restated as the distance between the implied
  assumption and the historical record, with five reads from `undemanding` to `not solvable`
  and the label effect of each.
- New `references/earnings-quality-screens.md`. The red-flag list said receivables should not
  outgrow sales, which is correct and unusable because two analysts will disagree on
  materiality. This file supplies computed ratios, thresholds, and the rule that converts a
  breach into a named verification task. Every screen is computable from one filing plus the
  prior-year comparative, with no data vendor. Cash conversion covers OCF and FCF to net
  income, the three-year direction, and both the balance-sheet and cash-flow accrual ratios.
  Working capital covers DSO, DIO, DPO, the conversion cycle, receivables and inventory growth
  gaps, contract assets, deferred-revenue direction, the allowance ratio, and other receivables
  and prepayments as the common related-party route in A-share and HK filings. Cost
  capitalization covers the capitalization rate, depreciation adequacy, the adjusted-to-reported
  gap, recurring one-offs, non-operating profit share, and tax-rate jumps. Balance-sheet
  integrity covers goodwill to equity, absent impairment, asset turns, ROIC against WACC, share
  count, SBC intensity, off-balance-sheet obligations, and related-party share. A sector table
  states which screens do not apply to banks, insurers, REITs, utilities, pre-profit biotech,
  and commodity producers, and what replaces them. `Aggregate Read` maps the breach count to
  four bands, capping confidence at Medium from two breaches and capping the fundamental label
  at `hold/watch` from four.
- The two files are joined by a matrix in `earnings-quality-screens.md`. Quality read crossed
  with implied expectations makes the dangerous cell explicit: weak quality plus demanding
  expectations, where the accrual reversal arrives exactly when the growth assumption is being
  tested. Questionable quality plus low expectations is named as a value trap rather than a
  cheap stock.
- `references/scoring-standard.md` adds two prerequisites ahead of the scoring rules: a
  valuation must state what the price implies before it states a view, and a conclusion resting
  on reported profit must pass the screens first. `Label Layering` gains the valuation and
  earnings-quality reads, `Red Flag Overrides` gains two entries, and `Chain Constraints` gains
  three: demanding implied expectations block `add-candidate watch`, four or more screen breaches
  cap the fundamental label at `hold/watch`, and questionable quality with demanding expectations
  caps at `avoid`.
- `equity-research/SKILL.md` moves from four scoring dimensions to five, adding earnings quality
  with the rating bands rescaled to A = 12-15, B = 8-11, C = 4-7, D = 0-3. `decision-framework`
  now requires share count, net debt, and the latest cash flow statement as minimum input. The
  output template gains `## Earnings Quality` and `## Implied Expectations` ahead of the existing
  valuation block, which is restated as a cross-check on the implied read. Two conclusion gates
  and two degradation rows are added: an unsolvable implied assumption returns `not solvable`,
  and an unavailable cash flow statement means no quality read and confidence capped at Medium.
- `equity-research/references/valuation-framework.md` requires the reverse pass before the forward
  pass and the cash-conversion screens before any multiple. `DCF Discipline` adds three rules,
  including that a forward DCF cannot be the primary method when terminal value exceeds 70 percent
  of EV. `Relative Valuation` now translates a multiple into its implied assumption before
  comparing it. `Margin Of Safety` is rewritten around the implied-assumption distance with four
  required outputs.
- `equity-research/references/red-flags.md` ties `Suspected` status to a computed screen breach
  rather than a narrative concern, and states that financial-quality flag status follows the breach
  count. `sector-adjustments.md` now points at the sector substitution tables in both new files and
  requires the output to say which screens were skipped and which implied variable replaced the
  default.
- The other five skills route to the new files by trigger. `sector-industry-research` adds implied
  assumption and earnings quality as peer-comparison dimensions. `catalyst-event-monitor` adds the
  check for whether an event only delivers what the price already implies, and a post-event step
  that decomposes the result into volume, price, mix, cost, accrual, capitalization, one-off, and
  tax before judging the thesis. `portfolio-risk-monitor` adds two concentration flags: several
  holdings needing above-history growth is one duration bet, and two holdings breaching the same
  screen is usually one accounting practice. `trade-plan-risk-manager` rewrites the edge dimension
  around whether the price already contains the thesis, since the most common false edge is
  research that arrives at the consensus embedded in the price.
- `references/review-and-calibration.md` adds implied-expectation and earnings-quality error types,
  and two decay conditions: the price now implying a more demanding assumption than at the original
  date forces a re-solve, and a new reporting period expires the earnings-quality read.
- The six `examples/` cases are rebuilt against v0.7 and renamed from `marketlens-v03-*` to
  `marketlens-v07-*`. Each case now carries the new blocks rather than only the new wording: the
  equity case adds `Earnings Quality` and `Implied Expectations` with a three-WACC reverse DCF, the
  regime case adds the credit and rates axis and moves to the four-point axis scale, the sector case
  ranks peers by implied assumption and reads each multiple as an implied statement, the catalyst case
  adds the already-priced gate and the eight-source post-event decomposition, the portfolio case adds
  the credit, direction, implied-assumption, and earnings-quality exposure dimensions with the two new
  concentration flags, and the trade-plan case is downgraded to `monitor closely` because its upside
  case restates the price-implied assumption, with liquidity graded on the four-band scale.
- New `scripts/render-examples.sh` and `scripts/stack_pages.py` build both artefacts from each
  example HTML: an A4-paginated `.pdf` for reading, and a single continuous `.png` for preview, so
  two-column sections are no longer split by page breaks.

## v0.6 Coverage: Credit, Base Rates, And The Short Side

v0.5 made the shared rules executable. This release closes gaps in what the toolkit
can analyse at all. Three cross-cutting references are added, loaded by trigger
rather than by skill.

- New `references/credit-and-cross-asset.md`. Equity is the junior claim, but no skill
  read credit. The market-level table adds IG and HY spreads, real yields, breakevens,
  term premium, cross-currency basis, bank lending conditions, and the issuance window.
  The single-name table adds the maturity ladder, cost of new debt, covenant headroom,
  liquidity sources, rating trajectory, structural seniority, and contingent claims. A
  credit-equity divergence table states what each pattern means, and a sector table names
  where an equity conclusion without a credit read is incomplete rather than merely less
  precise.
- New `references/base-rates.md`. `Probability Discipline` previously required evidence
  before assigning a probability but never said where the historical rate comes from.
  This file defines reference-class construction, a table of common classes for approvals,
  deal completion, guidance reliability, cycle duration, margin recovery, turnarounds,
  capacity cycles, and post-event drift, a company-self-history-first rule, a recording
  table that keeps the unadjusted rate visible next to the adjusted estimate, and six
  named failure modes including reference-class shopping.
- New `references/short-and-relative-value.md`. Every framework read one direction, so a
  confirmed accounting problem could only lower confidence in a long. This file adds seven
  short thesis types with their evidence bars and typical failures, nine feasibility checks
  covering borrow, recall, crowding, carry, corporate action, and venue rules, asymmetry
  rules reflecting unbounded loss and time decay, squeeze conditions, five short-side reads
  where `avoid only` is the default, six relative-value pair types with the constraints
  that make a spread structurally persistent, and an expression comparison table.
- `references/scoring-standard.md` adds the short and relative-value reads to `Label
  Layering`, and three new `Chain Constraints`: a maturity, covenant, or runway limit inside
  the thesis horizon caps the label at `monitor closely`; credit weakening while equity holds
  is a red flag; and a probability without a reference class is replaced by directional
  language.
- `references/review-and-calibration.md` adds `Thesis Decay`. A label that has not been
  reconfirmed is no longer intact by default: a passed catalyst window downgrades one step,
  two review windows without new primary evidence cap at `monitor closely`, price moving
  toward the thesis without fundamental follow-through reduces rather than raises confidence,
  and an open log entry past its own review window cannot be a Tier 1 input. Error
  attribution adds base-rate, credit or funding, and decay errors.
- `references/skill-routing.md` adds `Cross-Cutting References` with the trigger for each new
  file, and `Out Of Scope`: crypto, standalone FX, commodity futures, bond selection, options
  strategy, convertibles, private companies, fund selection, portfolio optimization, tax and
  legal advice, ESG scoring, intraday execution, and personal financial planning. Each row
  names the in-scope adjacent read instead of leaving the model to improvise.
- `market-regime-monitor/references/indicator-definitions.md` gains seven credit and rates
  indicators. The liquidity axis previously had no credit-spread input at all, which is the
  clearest single risk-appetite signal.
- `equity-research/references/red-flags.md` gains `Confirmation Status`. A confirmed flag is
  information about the company, not about the analysis, so it now routes to a specific next
  step instead of only deducting confidence.
- `equity-research/references/regional-market-guide.md` gains `Frictions And Net Return`:
  dividend withholding, transaction taxes, Stock Connect access constraints, short-side rules,
  FX hedging cost, and settlement mechanics. Cross-venue comparison was previously stated gross.
- `trade-plan-risk-manager/references/risk-and-execution.md` gains `Tradability Thresholds`,
  replacing "liquid enough for the horizon" with four bands and a highest-allowed label for
  each, judged on free float rather than market cap, with spread measured against the stop
  distance. Unmeasured liquidity caps at `conditional setup`.
- `sector-industry-research/references/peer-comparison.md` adds the `Structural loser`
  classification and `Relative Value Within The Peer Set`. Most industry shifts have two sides.
- `portfolio-risk-monitor/references/exposure-framework.md` adds credit-funding and direction
  exposure dimensions, plus flags for shared refinancing windows, hedges that share the driver
  they claim to offset, and gross exposure treated as diversified because net looks small.
- `catalyst-event-monitor/references/scenario-framework.md` requires the base-rate table
  whenever scenario probabilities appear.
- The validator now fails when a file in the top-level `references/` directory is not routed
  by any `SKILL.md`, so a cross-cutting file cannot sit in the repo drifting out of date.

## v0.5 Data Discipline And Chain Constraints

This release closes methodology gaps rather than repo tooling. The previous version
stated shared rules; this one makes them executable.

- New `references/data-discipline.md` holds the rules every skill inherits: the three
  timestamps, a closed set of freshness grades (`Fresh`, `Lagged`, `Stale`, `Undated`,
  `Unavailable`), the shared three-tier evidence model, the core figure check, unit and
  fiscal-calendar rules, and how to classify user input. The `Freshness` column of the
  `Data Freshness` table previously had no defined vocabulary at all.
- `references/scoring-standard.md` gains `Label Layering`, which maps each skill's domain
  read to the nine shared research labels. Regime, sector, catalyst, portfolio, and trade
  vocabularies were previously disconnected from the shared label set.
- The cross-module decision chain gains `Chain Constraints`: seven binding rules for how
  an upstream layer caps a downstream label, plus `Chain Provenance` requiring each
  upstream input to be attributed to a dated prior output, a user view, or an assumption.
  An assumed layer cannot support a strong label, and any `evidence-gap` layer caps the
  final label at `monitor closely`.
- Every skill now carries a degradation table mapping each missing or stale input to the
  required handling. Only `equity-research` had one before.
- `market-regime-monitor` gains the `Evidence Standard` and `Conclusion Gates` sections it
  was missing, so all six skills share the same structure.
- `portfolio-risk-monitor` and `trade-plan-risk-manager` no longer treat user-provided
  holdings or a user thesis as Tier 1 evidence. User input is a plan parameter, a fact
  claim to verify, or a preference, and a plan resting on unverified user claims cannot be
  labelled `tradable setup`.
- Every `Mode Selection` table gains a `Minimum input` column, so a mode is chosen against
  what is actually available instead of being run with silent gaps.
- `references/review-and-calibration.md` gains `Research Log`, defining where a call is
  written so the 1-week, 1-month, and 3-month review cadence can close. A skill has no
  memory between sessions, so the calibration loop was previously unable to complete.
- The validator now requires all four shared references to be routed from every
  `SKILL.md`.

## v0.4 Toolchain And Shared Routing

- CI now actually runs. `.github/` is no longer git-ignored, and the workflow
  validates, builds packages, then re-validates with `REQUIRE_DIST=1`.
- Validation moved into `scripts/validate_skills.py`, which checks frontmatter
  (`name`, `description`, `license`, `metadata.version`), reference routing in both
  directions, the standard output blocks, exact disclaimer wording, and a
  byte-for-byte comparison between each `dist/*.skill` package and the working tree.
- `scripts/build-skills.sh` and the validator discover skills from the directory
  layout, so adding a skill no longer requires editing a hardcoded list.
- New `references/skill-routing.md` holds the ownership table and routing rules.
  Each `SKILL.md` now states only what it owns and points here, replacing the
  cross-referenced boundary blocks that had to be updated in every skill.
- `references/scoring-standard.md` states which output blocks are mandatory for all
  skills and which apply only to outputs that carry a 0-3 scorecard.
- Disclaimer wording is identical across all six skills, and every `SKILL.md`
  carries `license` and `metadata.version`.
- Install instructions now cover the shared `references/` directory, which the
  skills load through `../references/...` and which earlier docs omitted.

## v0.3 Scoring And Trading Discipline

Unified the scoring and research-label system across all skills:

- shared scoring rules define 0-3 score direction, confidence, data quality,
  red-flag overrides, and allowed research labels;
- market-regime scores remain separate environment-pressure scores and are used to
  adjust risk-budget language, not to mechanically change company or portfolio
  totals;
- catalyst work separates event importance from trade setup through consensus view,
  variant view, market-implied expectation, implied move, risk/reward read,
  invalidating evidence, and post-event review window;
- portfolio work adds a lightweight quantitative risk snapshot covering
  concentration, top 3/top 5 exposure, factor/theme overlap, liquidity, stress
  correlation, and drawdown contribution;
- trade plan work converts research labels into conditional setup quality,
  entry/review triggers, risk-unit framing, execution checks, and post-trade review;
- all score-based outputs include `Score Summary`, `Red Flags`, `Decision Impact`,
  and `What Would Change The View`;
- research can be reviewed through a calibration loop covering original score,
  evidence, 1-week/1-month/3-month outcomes, error attribution, and rule updates.

## v0.2 Research Discipline

Added stricter conclusion gates:

- equity research must downgrade conclusions when price, filings, valuation inputs,
  or primary sources are missing;
- sector research must downgrade conclusions when industry scope, dated
  demand/supply evidence, peer set, or primary sources are missing;
- catalyst research must downgrade conclusions when event timing, source quality,
  expectation baseline, or post-event review criteria are missing;
- portfolio research must downgrade conclusions when holdings, weights/assumptions,
  price dates, or risk-driver evidence are missing;
- valuation work includes sector-specific methods for financials, REITs, cyclicals,
  platforms, exporters, and pre-profit biotech;
- market regime calls use indicator scoring, confidence levels, conflict handling,
  causal channels, and explicit view-change triggers.
