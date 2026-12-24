# AGENTS.md

This file provides guidance to AI agents working in this repository. It is the single
agent-facing entry file: `CLAUDE.md` holds only a pointer and an `@AGENTS.md` import so
Claude Code loads the same text. Do not add guidance to `CLAUDE.md`.

## What this repository is

lens is a **skill repository**, not an application. It ships six Markdown-defined
research skills for AI agents (equity, market regime, sector/industry, catalyst events,
portfolio risk, trade planning) plus a shared `references/` layer. The skills have no
package manifest, runtime, or application build. The "code" that matters is the prose, its
cross-references, and the structural contract enforced by `scripts/validate_skills.py`.
`site/` is a static page with a deploy manifest of its own; nothing in the skills depends
on it.

Identity is family-governed: the product name is lowercase `lens`, and `docs/brand.md`
records the name, mark, and voice. `assets/lens-mark.svg` uses the taoque mark geometry and
the single `#B83D2E` accent; do not introduce a second colour, serif stack, or mark shape.

A skill is any top-level directory containing `SKILL.md`. Discovery is dynamic, so
adding or removing a skill directory requires no script or CI edit.

## The site

`site/` holds the product site at `lens.taoquo.com`: two static pages (English and
Simplified Chinese), one stylesheet, no JavaScript, and no build step. `site/README.md`
records its roles, components, states, and assets.

The family rules apply to it as to every web surface. `site/public/styles.css` defines the
eight web roles of the taoque skill's `tokens.json` and the one serif stack, and nothing
else; the family audit reads the stylesheet as the `lens` surface, so an unregistered
colour fails. `scripts/check_consistency.py` scans the two HTML files like any other HTML
in the tree, so the page text uses the canonical label spellings.
`scripts/export-marks.sh` copies the mark and the brand PNGs into `site/public/assets/`
after an export. The band chart is re-cropped from the case by hand when the case is
rebuilt, and `?v=` is bumped in both pages when an image changes.

Publishing is `npm run deploy` in `site/`, after `npm install` once and `npm run dev` to
read the page in the local Workers runtime. `site/node_modules/` and `site/.wrangler/` are
gitignored.

## Commands

```bash
# Structural validation: frontmatter, reference routing, output blocks, agent metadata
bash scripts/validate-skills.sh

# Wording invariants: labels and vocabulary, enums, paths, counts, the mode matrix, size, READMEs, examples (20 rules)
bash scripts/check-consistency.sh

# Script test suites: mini_schema, output validator, research log, checker rules,
# feed tool, point-in-time stitch, calculator, structural validator
bash scripts/test.sh

# Validate a finished output against its research state card (Markdown or HTML)
python3 scripts/validate_output.py <card.json> <output.md>

# The example as CI checks it: the output against its state card, and the card as a
# research-log record
python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html
python3 scripts/validate_output.py --lang zh-CN --companion examples/lens-v019-chain-nvda.zh-CN.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.zh-CN.html
python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json

# Research log: write a state card, derive its calibration row, list reviews due, report
python3 scripts/lens_log.py write <run_id> --card <card.json>
python3 scripts/lens_log.py append <run_id>
python3 scripts/lens_log.py due
python3 scripts/lens_log.py report --quarter 2026Q4

# Feed registry: list the feeds, check the enabled ones, fetch one feed, replay a snapshot
python3 scripts/lens_data.py feeds
python3 scripts/lens_data.py health
LENS_CONTACT=<contact address> python3 scripts/lens_data.py fetch sec-companyfacts --param cik=0001045810
python3 scripts/lens_data.py --offline fetch sec-companyfacts --param cik=0001045810

# Rebuild a point-in-time PE series from a companyfacts snapshot and an unadjusted close
python3 scripts/lens_data.py pit \
  --facts data/snapshots/sec-companyfacts/<snapshot>.json \
  --prices close.csv \
  --ni-tag us-gaap:NetIncomeLoss \
  --output pe-pit.csv

# A vendor daily close for that rebuild: two local snapshots, compared on dates and closes
python3 scripts/lens_data.py fetch vendor-eastmoney-kline --allow-disabled \
  --param secid=105.NVDA --param klt=101 --param fqt=0 --param beg=20210827 --param end=20260827
python3 scripts/lens_data.py fetch vendor-tencent-kline --allow-disabled \
  --param symbol=usNVDA.OQ --param beg=2021-08-27 --param end=2026-08-27 --param count=2000
python3 scripts/price_feed_check.py \
  --primary data/snapshots/vendor-eastmoney-kline/<snapshot>.json \
  --secondary data/snapshots/vendor-tencent-kline/<snapshot>.json \
  --symbol NVDA --start 2021-08-27 --end 2026-08-27 \
  --output close.csv

# Valuation arithmetic (rates are decimals)
python3 scripts/lens_calc.py spread --beta 1.2 --erp 0.05 --g 0.02
python3 scripts/lens_calc.py wacc --input wacc-input.json
python3 scripts/lens_calc.py band --input examples/data/chain-nvda-band.csv

# Rebuild the distributable zip packages in dist/ (gitignored)
bash scripts/build-skills.sh

# CI order: validate, check consistency, build, require dist/*.skill to match the tree,
# run the script tests, then check the example against its state card and its log record
REQUIRE_DIST=1 bash scripts/validate-skills.sh

# Rebuild the example HTML and its audit companions from the tracked builder in tools/examples/
python3 tools/examples/build_chain_case.py

# Re-render one example (writes .pdf and .png beside the .html)
bash scripts/render-examples.sh examples/lens-v019-chain-nvda.html

# Render a point-in-time PE band from a CSV (standard library only)
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output pe-band.svg

# The site in site/: preview without a runtime, dry run, local Workers runtime, deploy
python3 -m http.server 4175 --directory site/public
(cd site && npm run check)
(cd site && npm run dev)
(cd site && npm run deploy)
```

`scripts/validate-skills.sh` and `scripts/check-consistency.sh` are thin wrappers around
Python scripts. `bash scripts/test.sh` runs every `scripts/test_*.py` module; there is no
other test suite. The validator always scans every discovered
skill, so read its per-skill `ERROR:` lines rather than trying to check one skill.

The script tools are standard library only. `scripts/lens_data.py` is the only one that
opens a connection, and the tests exercise it with a fake opener and a dead proxy, so no
test reaches a host. `scripts/price_feed_check.py` reads two snapshots and opens no
connection.

The validator and the checker cover structure and wording, not behavior. The behavioral
scenario matrix and the append-only round log are in `docs/verification.md`; a `Not run` row
is a gap, not a pass.

Rendering requires `pdftoppm` plus a WeasyPrint Python with `PIL` and `pypdf`
(default path `~/.codex/skills/folio/.venv-weasy/bin/python`, override with
`FOLIO_WEASY_PYTHON`). `scripts/stack_pages.py` stitches paginated renders into the
single continuous `.png`.

## Architecture: layered content model

Each `SKILL.md` follows the same section skeleton (`Core Rule`, `Skill Boundary`,
`Mode Selection`, `Reference Loading`, `Evidence Standard`, `Conclusion Gates`,
`Data Freshness Protocol`, `Workflow`, `Output Template`). Domain knowledge lives in
the skill's own `references/`; cross-cutting rules live in the top-level `references/`
and are loaded through `../references/...`.

The shared layer is not optional prose — it is the product's consistency mechanism:

- `references/skill-contract.md` — the operating contract every skill routes: core rule,
  mandatory shared routes, evidence tiers, conclusion-gate behavior, the three timestamps
  and five freshness grades, the six mandatory output blocks in order, and the research
  state card that carries one multi-skill run across layers. Conclusion gates require the
  red-team pass for strong labels; the output contract requires falsifiable triggers.
  `SKILL.md` keeps only domain-specific deltas.
- `references/skill-routing.md` — ownership table (which skill owns what), trigger table
  for the eleven cross-cutting files, research desk modes (`quick`, `full`, `event`,
  `portfolio`), and the out-of-scope list. A new skill needs one routing entry, not edits
  across every other skill.
- `references/scoring-standard.md` — 0–3 scorecard direction, conviction, data-quality
  weighting, red-flag overrides, the four-dimension **research label** (stance, conviction,
  evidence, contingency, plus the optional `short-candidate` flag), the grammar G1–G7, the
  bounds each skill's domain read produces, the binding cross-module **chain constraints**
  CC-01…CC-21, adjudication (name the binding constraint; never average conflicting layers),
  and the red-team trigger.
- `references/data-discipline.md` — the three timestamps, the closed freshness enum
  (`Fresh` / `Lagged` / `Stale` / `Undated` / `Unavailable`), evidence tiers, source pool
  and claim-citation rules, core-figure check, silent-failure checks (including
  the transient-failure rule), unit/currency/calendar rules, and user-input classification.
- `references/market-data-feeds.md` — the feed registry, whose machine-readable twin is
  `scripts/feeds.json`: feed classes and their tiers, the registry columns and the status
  rules, the availability matrix that states before a run what each method can reach in
  each market, the known-traps table, the point-in-time rules a historical multiple must
  satisfy, the payload envelope a fetching script writes, the freshness floors, and the
  absent, empty, and unrecognized response states.
- `references/review-and-calibration.md` — the pre-publication content review gate (`PASS` /
  `REVISE`, eight blocking conditions, separated author/reviewer/reviser/publisher passes,
  the red-team pass, and bounded revision rounds).
- `references/calibration.md` — review cadence, the `research-log/` convention (gitignored,
  on by default, with a `disabled` switch), the `calibration.jsonl` schema, the quarterly
  calibration report, thesis decay, and error attribution. `scripts/lens_log.py` maintains
  the log.
- `references/consensus-record.md` — the consensus-estimate record (consensus date,
  contributors, 30/90-day revision, dispersion), loaded when a consensus estimate, a
  forward multiple, or a beat/miss comparison enters the analysis.
- `implied-expectations.md`, `earnings-quality-screens.md`, `capital-allocation-record.md`,
  `credit-and-cross-asset.md`, `base-rates.md`, `short-and-relative-value.md`,
  `cost-of-capital.md` — cross-cutting analytical methods loaded by trigger, not by skill.

The decision chain is `Market Regime -> Sector/Industry -> Company Quality & Valuation ->
Catalyst/Timing -> Portfolio Role & Risk -> Research Label`. Upstream layers only tighten
a downstream label, never loosen it. `skill-routing.md` maps the chain to four research desk
modes (`quick`, `full`, `event`, `portfolio`) with a layer order, skip rule, and missing-layer
cap; a multi-skill run still ends with one label, one binding constraint, and one review date.

## Invariants enforced by the validator

Editing content without these breaks CI:

1. **Frontmatter** — `name` must equal the directory name and be hyphen-case; `description`
   is required, ≤1024 chars, and cannot contain `<` or `>`; `license` and
   `metadata.version` are required, and the version must equal `VERSION`. The parser is
   hand-rolled flat YAML: use only flat keys plus the nested `metadata.version`. No lists,
   multiline strings, or nested maps.
2. **Reference routing** — references are detected only when written as backticked paths
   like `` `../references/foo.md` `` or `` `references/foo.md` ``. Every file a skill ships
   must be routed in its `SKILL.md`; every shared file in `references/` must be routed by
   at least one skill; every skill must route `../references/skill-contract.md` plus the
   four mandatory shared files (`scoring-standard`, `review-and-calibration`,
   `data-discipline`, `skill-routing`).
3. **Output blocks** — the validator extracts the fenced `## Output Template` and requires
   `## Red Flags`, `## Decision Impact`, `## What Would Change The View`,
   `## Data Freshness`, `## Evidence Sources`, and `## Disclaimer` to appear there in that
   relative order, plus the exact disclaimer sentence
   `This is public-market research for reference only and does not constitute investment advice.`
   Other domain blocks may sit between them.
4. **Agent metadata** — `agents/openai.yaml` must contain `display_name:`,
   `short_description:`, and `default_prompt:`.
5. **Version consistency** — `VERSION`, every `SKILL.md` `metadata.version`, and the latest
   `## vX.Y` heading in `CHANGELOG.md` must agree.
6. **Example coverage** — both READMEs must map every skill to a case in the coverage
   table; `examples/<case>.html`, `.pdf`, and `.png` must exist; every `examples/*.html`
   must have a coverage row; every README image path must resolve.
7. **Dist packages** — with `REQUIRE_DIST=1`, each `dist/<skill>.skill` must exist and its
   extracted contents must match the working tree byte for byte, including the shared
   `references/` copy. Always rebuild after editing skill or shared reference files.
8. **State-card schema** — `references/state-card.schema.json` must be valid JSON whose
   every node carries `type`, `$ref`, `enum`, or `const`, whose `required` names existing
   properties, and whose keywords stay inside the subset `scripts/mini_schema.py`
   implements.
9. **Feed registry parity** — every row in the registry tables of
   `references/market-data-feeds.md` must exist in `scripts/feeds.json` with the same cell
   values, and every feed in the JSON must exist in the tables. A feed's market, tier,
   auth, and status must be declared values, and a `verified` feed must carry a
   `last_checked` date. Add a feed to both forms or to neither.

The validator also warns, without failing, when a `SKILL.md` body exceeds 16 KiB. A skill
body is orchestration: mode table, gates, workflow, output template. Step-by-step checks
belong in the skill's `references/` and are loaded after the mode is chosen.

## Wording invariants enforced by the consistency checker

`scripts/check_consistency.py` covers drift the validator cannot see. It scans Markdown,
Python, and HTML outside `dist/`, `reports/`, and `tmp/`, and exits non-zero with
`file:line` for each finding:

1. **Agent entrypoint** — `CLAUDE.md` exists, references `AGENTS.md`, and stays a pointer
   (bounded length). Guidance belongs in `AGENTS.md`.
2. **Section skeleton** — every `SKILL.md` contains the nine skeleton headings, in the
   canonical relative order. Domain sections may sit between them.
3. **Cross-cutting count** — the number of files in the `## Cross-Cutting References`
   table matches the written number in `skill-routing.md` and `skill-contract.md`; every
   listed file exists and is routed by at least one `SKILL.md`.
4. **Label spelling** — a token that names a research label must use the canonical form;
   spaced or hyphenated variants of the stance values are drift. The round log may quote a
   past spelling it corrected.
5. **Label grammar** — a backticked token that is a case or separator variant of a current
   label value is drift. The four-test statuses `Full` / `Partial` / `Substitute` / `Missing` are reserved
   tokens, not labels.
6. **Invented label** — a backticked hyphenated token that ends in `review`, `watch`,
   `candidate`, `gap`, or `setup` must be a label value, a domain read, a retired label, or
   a reserved token in `references/label-vocabulary.json`.
7. **Vocabulary crosswalk** — every domain read in the vocabulary has a row in the
   domain-read table in `scoring-standard.md`, every read in that table is in the
   vocabulary, and each read is named in backticks by the producer that emits it.
8. **Label migration only** — a retired label may appear only in `CHANGELOG.md`,
   `docs/verification.md`, `references/label-migration.md`, the pre-v0.15 examples and their
   builders, the implementation plan, the two READMEs, and the log tool's legacy map.
9. **Freshness enum** — a backticked freshness grade must use the exact five values,
   capitalized as in `data-discipline.md`.
10. **Retired terms** — formulations that a release removed, such as `watchlist language`,
    `move down one step`, and `Label Layering`, may appear only in `CHANGELOG.md`, this
    file's history, the round log, and the implementation plan.
11. **Label vocabulary** — the label table in `scoring-standard.md` lists exactly the values
    in `references/label-vocabulary.json`, strongest first.
12. **Script paths** — every backticked `scripts/*` path mentioned in the docs exists.
    A path that belongs to another skill or repository is declared in the checker.
13. **Markdown paths** — every backticked `*.md` path resolves to a file in the tree, from
    the referring file's directory, its skill directory, or the repository root. A path that
    belongs to another repository is declared in the checker. A path this repository retired
    may be quoted only by the history files the checker names (`CHANGELOG.md`, the round log,
    and the plan); a current-state file that quotes it is drift.
14. **Trigger count** — a trigger count is 2-4; any other range written before the word
    trigger is drift.
15. **Provenance enum** — a backticked provenance value must be one of the five in
    `data-discipline.md`, and the state-card schema's enum must equal them.
16. **Mode matrix** — the layers in the mode matrix exist in the state-card schema, the
    modes are the same in the three mode tables and the schema, the files in the mode-files
    table exist, and every on-demand shared reference has a trigger row.
17. **Core size budget** — the five always-on shared files stay inside their budgets:
    `skill-contract.md` 9 KB, `scoring-standard.md` 16 KB, `data-discipline.md` 12 KB,
    `skill-routing.md` 12 KB, `review-and-calibration.md` 8 KB, and 56 KB in total. A file
    that grows past its budget gives something back.
18. **Bilingual parity** — `README.md` and `README.zh-CN.md` carry the same coverage rows,
    the same `examples/` links, and the same `scripts/` and `tools/` commands. The English
    README is the source of truth.
19. **Example numbers traceable** — every number an example prints in an HTML table must
    be in that example's state card, or, in a chart's accessible data table, in the band
    series at the same date and series; a row keyed by a card figure must print that
    figure's own value. `examples/lens-vNNN-<case>.html` is checked against
    `examples/data/<case>-state.json` and `examples/data/<case>-band.csv`, and so is a
    language edition, `examples/lens-vNNN-<case>.<lang>.html`. ISO dates, version labels,
    section numbers, and page references are whitelisted.
20. **Example release label** — the release label an example prints in its cover's meta
    block equals `VERSION`, so a version bump without a rebuild is drift.

The implementation plan is on the allow-list of the three label rules and of the trigger
count. The pre-v0.15 examples and their builders were on it until they were replaced, and
the two READMEs were on the allow-list of `label-migration-only` until then.

A rule is added when a real drift was found, not to pad the list. The checker reports
`0 drift` when clean; a rule change is a content change and needs a round in
`docs/verification.md`.

## Content conventions that validation does not catch

- **Version is repo-wide and single-sourced.** Bump `VERSION`, every `SKILL.md`
  `metadata.version`, and the top `CHANGELOG.md` heading together. The current release is
  0.19; the example is the full-chain case `examples/lens-v019-chain-nvda`, with NVIDIA as
  the core case.
  v0.11 added the research quality layer; v0.12 added adversarial review, falsifiable
  triggers, silent-failure checks, and a behavioral verification record; v0.13 added the
  four-test valuation read; v0.14 added the earnings-normalization and cost-of-capital
  construction steps, the two label ladders, the peer-set protocol, the consensus record,
  the calibration log, and the source-to-field playbook; v0.15 replaced the label ladder
  with the four-dimension research label and added the research state card, the output
  validator, and the research log; v0.16 added the feed registry, the fetching tool, the
  point-in-time stitch, the valuation calculator, the T2 nominal substitute, and the
  base-rate table requirement; v0.17 replaced the seven earlier cases with the full-chain
  case, put the example's numbers and release label in CI, demonstrated the calibration loop
  on the case's card, and split the valuation framework into the four-test read and the band;
  v0.18 closed the corrections the v0.17 matrix re-run left open and renamed the example;
  v0.19 organised the valuation band as a seven-stage production process, rebuilt the case on
  it, and added the case's Chinese edition.
  The full-chain case carries the four-test table, the core
  figure check, and the six mandatory blocks as sections of its closing chapter; its release
  label is read from `VERSION`, so it is rebuilt after the bump.
- **Shared rules live in `skill-contract.md`.** Do not re-add the core-rule, evidence-tier,
  gate, freshness, routing, or output-block boilerplate to individual `SKILL.md` files.
  Keep only the domain-specific Core Rule, evidence sources, gates, degradation table,
  workflow, and output template.
- **Source quality is not source count.** The source pool maps each decisive claim to a
  dated record. Duplicate vendor copies of one filing are one source, and a Tier 3 article
  quoting a Tier 1 filing adds no independent support. Do not pad the pool to reach a number.
- **Validation checks structure, not conclusions.** Before presenting an output as complete,
  run the `Pre-Publication Review` in `review-and-calibration.md`. It is a content gate with
  `PASS` / `REVISE`, bounded revision rounds, and residual issues recorded in the existing
  conviction blocks; it does not add a mandatory output block.
- **Verification is a round log.** `docs/verification.md` appends a round per release and
  never edits a past round. A defect found by running something is recorded with the
  failing number; a defect found by reading prose is recorded as a review finding. Every
  round ends with `Not verified`.
- **Adversarial review is role-separated.** The author, reviewer, reviser, and publisher are
  distinct passes. A label whose stance is anything other than `hold`, whose contingency is
  `event-dated`, or that carries `short-candidate`, runs the `Red-Team Pass` and names its
  strongest opposing case. The
  reviewer does not rewrite; the reviser applies the required label but does not relabel on
  its own authority, add facts, or rewrite the thesis; the publisher does not repair content.
- **`What Would Change The View` is falsifiable.** It carries 2-4 triggers, each with a
  metric or event, threshold, window, direction, and tested layer. At least one trigger tests
  the binding constraint. Reject `if fundamentals deteriorate` without a measurable condition.
- **Silent failures are data failures.** A success status, a non-empty payload, or a second
  vendor copy does not prove the figure is valid. Run the silent-failure checks in
  `data-discipline.md` for every decisive figure, and record the result in the core figure
  check `Cross-check` column.
- **Data comes from the registry, and the registry is checked.** `scripts/feeds.json` and
  the tables in `references/market-data-feeds.md` are one registry in two forms, and the
  validator fails when they disagree. No feed is `verified` until
  `scripts/lens_data.py health` succeeds and records the date. A fetch writes a snapshot
  and its envelope; `--offline` replays a snapshot and never opens a connection. A
  `user-agent-contact` feed needs `LENS_CONTACT` in the environment: never invent a contact
  address. No API key is written into the repository or into a snapshot. The two vendor
  kline feeds are `disabled`: `health --allow-disabled --feed-id` records a check date and
  leaves the status as it is, and a fetch needs `--allow-disabled`. A vendor close becomes
  a band's price only through `scripts/price_feed_check.py`, which writes `date,close` when
  no check fails; `pit --price-source` records the feed and the snapshot digest in every
  row's `basis`.
- **The arithmetic lives in `scripts/lens_calc.py`.** A method file names the function it
  calls, and rates are decimals everywhere. `scripts/pe_band_chart.py` delegates its band
  math to the calculator, so the chart and the CLI cannot drift.
- **A number needs a base rate.** Any probability, scenario weight, likelihood word, or
  history comparison needs the eight-column table in `references/base-rates.md`. Without
  it the claim carries no number and conviction is bounded at `medium`; a rate from fewer
  than roughly 20 cases is an anecdote.
- **Valuation level is a four-test read, and a band is only its first test.** A high-or-low
  question runs T1 own history, T2 rate-adjusted earnings yield, T3 implied requirement, and
  T4 cross-section; each test is `Full`, `Partial`, `Substitute` (T2 only), or `Missing`, and the aggregate takes the
  most conservative available test rather than an average. The method lives in
  `equity-research/references/valuation-read.md` (the four tests) and
  `equity-research/references/valuation-band.md` (the band), not in a new skill or a top-level
  shared file. A partial, substitute, or missing T2 makes the read history-relative only,
  `Substitute` cannot by itself raise the stance, and the earnings-quality
  gate withholds the word cheap on unverified or peak-cycle earnings. Two construction steps sit
  under the tests: `equity-research/references/earnings-normalization.md` rebuilds the earnings
  base (three tests for any adjustment, a reported-to-normalized bridge, mid-cycle earnings for
  cyclicals, `Clean` / `Watch` / `Unverified` denominator grades), and `references/cost-of-capital.md`
  builds the low/base/high WACC from sourced components with business-model substitutions, so
  a guessed rate makes T3 `not solvable`. T2's required spread uses the same ERP family as the
  WACC. The band itself uses
  rolling, point-in-time windows; a full-sample band is descriptive only and cannot support a
  standalone action stance. Its price is Tier 2 from an exchange close file or a licensed
  `price-*` feed; a vendor daily close is Tier 3 and carries the band only when the
  two-source fidelity check in `references/market-data-feeds.md` passes, and then the price
  is `vendor-derived`, conviction is bounded at `medium`, and the band cannot by itself
  support an action stance. The repo utility is `scripts/pe_band_chart.py` (dependency-free, not
  packaged into `dist/`), including the `--real-yield-input` spread; the user guide is
  `docs/valuation-band.md` with a Chinese mirror at `docs/valuation-band.zh-CN.md`. The typeset
  case builds its Folio `line-chart` fixture from `examples/data/chain-nvda-band.csv` and fills
  it through `embed-drawing`; the utility remains the standalone fallback.
- **The calibration demo is generated.** `examples/data/chain-nvda-calibration.jsonl` is
  the tool's output for the chain card: the open row from `lens_log.py append` and the
  reviewed row from `lens_log.py close`. `docs/calibration-report-sample.md` is
  `lens_log.py report --quarter 2026Q3` run on those rows, and `references/calibration.md`
  carries the commands and what the reviewed row records. A test in
  `scripts/test_lens_log.py` fails when the rows stop matching the card or the sample stops
  matching the report.
- **No duplicated screening.** A screen computed in one file is carried into another, not
  recomputed or counted twice (e.g. share count, SBC intensity, goodwill share are counted
  once between earnings quality and capital allocation). Breach counts feed aggregate reads
  and label caps; changing a threshold means updating every table that references it.
- **Cross-file consistency.** Thresholds, label names, freshness grades, and chain
  constraints appear in multiple files. The checker enforces the mechanical cases; for the
  rest, change one place and grep the repo for the old wording before finishing.
- **Docs parity.** `README.md` and `README.zh-CN.md` are maintained in parallel; the English
  README is the source of truth for skill tables and example coverage.
- **Examples are generated deliverables.** The source of record is `tools/examples/`
  (`build_chain_case.py`, with the shared helpers in `folio_helpers.py`); the HTML, PDF, and
  PNG in `examples/` are exports. Do not hand-edit `examples/*.html` — change the builder,
  regenerate, then re-render with `scripts/render-examples.sh`. Output is inline-CSS HTML
  in the Folio visual language (parchment ground, cinnabar accent, Charter for the English
  edition and LXGW WenKai for the Chinese one), and the case must still exercise the
  current release's gates and carry the six mandatory blocks. One run of the builder writes
  both editions: the English one and the Chinese one, which translates the wording through
  the memory in `tools/examples/chain_case_zh.py` and keeps the closed vocabularies in
  English. The output validator reads the Chinese edition with `--lang zh-CN`. The same run writes
  each edition's audit companion, the file beside the output whose name adds `.audit` to the
  output's: the card's full core-figure, freshness, and source-pool tables, while the body prints
  the twelve decisive rows of each and names the file. The example is validated with `--companion`.
  The builder takes every figure from `examples/data/chain-nvda-state.json` and
  `examples/data/chain-nvda-band.csv`: a financial number typed into the builder is drift.
  The checker enforces that, and enforces that the cover's release label equals `VERSION`.
  Rebuilding the HTML needs the Folio templates and CLI under `~/.claude/skills/folio`;
  `tools/examples/README.md` lists the full toolchain. The card itself is generated by
  scratch scripts that are not committed; the tracked artifacts are the card, the band CSV,
  and the retrieval envelopes under `examples/data/snapshots/`.

## Adding or renaming a skill

Create `<name>/SKILL.md` with valid frontmatter, add `<name>/agents/openai.yaml`, add
`<name>/references/*.md` and route each from `SKILL.md`, route
`../references/skill-contract.md` plus the four mandatory shared files, include the six
output blocks in order and the exact disclaimer, add one ownership row to
`references/skill-routing.md`, add a case to both README coverage tables, build packages,
run the full validate / check-consistency / build / REQUIRE_DIST sequence, and record the
release in `docs/verification.md`. `dist/`, `reports/`, `tmp/`, `research-log/`, `data/`,
`.codex/`, `site/node_modules/`, and `site/.wrangler/` are gitignored.
