<p><img src="assets/lens-mark.svg" width="44" height="44" alt="lens mark"></p>

# lens

[中文文档](README.zh-CN.md)

lens turns public filings and market prices into a research label an agent can defend: what the price implies, whether the earnings are real, and what the evidence allows.

Six skills share one reference layer — market regime, sector, company, catalyst, portfolio, and trade planning. Every answer ends with one label, the single constraint that binds it, and the date it must be reviewed.

Repository: https://github.com/taoquo/lens-skills

Site: https://lens.taoquo.com

## Contents

- [Skills](#skills)
- [Installation](#installation)
- [Usage](#usage)
- [Shared Contract](#shared-contract)
- [Data Discipline](#data-discipline)
- [Cross-Cutting Coverage](#cross-cutting-coverage)
- [Decision Chain](#decision-chain)
- [Examples](#examples)
- [Site](#site)
- [Validation](#validation)
- [Disclaimer](#disclaimer)

## Skills

| Skill | Purpose |
|---|---|
| `equity-research` | Equity research for US, Hong Kong, and A-share listed companies, covering quality scoring, earnings-quality screens, fundamentals, implied-expectation valuation, four-test valuation reads, historical valuation bands, moat, regional disclosures, red flags, and data freshness. |
| `market-regime-monitor` | Market regime monitoring across liquidity, sentiment, positioning, valuation crowding, scoring conviction, risk-budget impact, and cross-market risk transmission. |
| `sector-industry-research` | Sector and industry research across cycle stage, supply-demand, value chains, policy/technology shifts, peer structure, trade expression, and listed-company read-through. |
| `catalyst-event-monitor` | Event-driven research for upcoming catalysts, expectation gaps, market pricing, trade setup, scenario paths, pre-event watch data, and post-event thesis updates. |
| `portfolio-risk-monitor` | Portfolio and watchlist risk review across concentration, quantitative risk snapshots, exposures, priority ranking, drawdown scenarios, and rebalance watch signals. |
| `trade-plan-risk-manager` | Converts market, sector, stock, catalyst, and portfolio research into non-personalized conditional trade plans with setup quality, risk triggers, execution checks, and post-trade review. |

## Installation

Install from the open-source repository:

```bash
npx skills add https://github.com/taoquo/lens-skills --all
```

Or clone and link/copy the skill directories into a Codex project. Every skill loads shared rules through `../references/...`, so the top-level `references/` directory must sit next to the skill directories:

```bash
git clone https://github.com/taoquo/lens-skills.git
cd lens-skills

mkdir -p your-project/.codex/skills

# Option A: symlink for local development
for skill in */SKILL.md; do
  ln -s "$PWD/${skill%/SKILL.md}" "your-project/.codex/skills/${skill%/SKILL.md}"
done
ln -s "$PWD/references" your-project/.codex/skills/references

# Option B: copy for a standalone project
for skill in */SKILL.md; do
  cp -R "${skill%/SKILL.md}" your-project/.codex/skills/
done
cp -R references your-project/.codex/skills/
```

Build distributable `.skill` packages from a clone:

```bash
bash scripts/build-skills.sh
ls dist/*.skill
```

## Usage

Example prompts:

```text
Use $equity-research to analyze NVIDIA's latest annual results and valuation.
Use $equity-research to review Tencent's long-term quality and key risks.
Use $market-regime-monitor to assess whether the US equity market is crowded.
Use $market-regime-monitor to assess how current liquidity affects Hong Kong and A-share markets.
Use $sector-industry-research to analyze an industry cycle and key listed-company beneficiaries.
Use $sector-industry-research to compare an export manufacturing value chain across China and global peers.
Use $catalyst-event-monitor to map the next 12 weeks of events that could change a company's thesis.
Use $catalyst-event-monitor to review whether a product launch strengthened or weakened the thesis.
Use $portfolio-risk-monitor to review a watchlist for concentration, shared risk drivers, and priority names.
Use $portfolio-risk-monitor to identify which holdings carry a `stance ≠ add-candidate`, `stance ≤ trim-review`, or `stance ≤ exit-review` bound.
Use $trade-plan-risk-manager to convert a stock thesis into a conditional trade plan with entry, invalidation, risk unit, and review triggers.
Use $trade-plan-risk-manager to review whether a completed trade was a thesis error, timing error, risk framing error, or execution error.
```

## Shared Contract

`references/skill-contract.md` holds the operating rules every skill inherits: public-market research only, no personalized advice, the mandatory shared routes (the contract plus four references), evidence-tier discipline, conclusion-gate behavior, the three timestamps and five freshness grades, and the six mandatory output blocks in order. It sets the summary rule for the opening `## Conclusion` block — three to six sentences for a reader new to the method, with no rule, test, or screen ID — and requires a closed-vocabulary term to be explained in the reader's language on first use. The review gate separates author, reviewer, reviser, and publisher, runs a red-team pass for a label whose stance is anything other than `hold`, and requires measurable `What Would Change The View` triggers. It also defines the research state card that carries one question, date, mode, layer reads, label, binding constraint, freshness, and source-pool IDs across a multi-skill run. Each `SKILL.md` keeps only its domain-specific Core Rule, evidence sources, gates, degradation table, workflow, and output template.

`VERSION` is the single release source. `scripts/validate-skills.sh` checks that every `SKILL.md`, `VERSION`, and the latest `CHANGELOG.md` heading agree, and that README example coverage and image paths match `examples/`. It also checks that `scripts/feeds.json` and the registry tables in `references/market-data-feeds.md` agree.

## Data Discipline

`references/data-discipline.md` holds the rules every skill inherits. Each `SKILL.md` adds only what is specific to its domain:

- official and primary sources first, under one shared three-tier evidence model;
- a source pool with stable IDs and a claim-to-source map; duplicate vendor copies of one filing are not counted as independent sources;
- fact, estimate, and opinion separated at the sentence level, with the source next to the claim;
- `as_of`, `published_at`, and `retrieved_at` recorded separately, never collapsed;
- a closed set of freshness grades: `Fresh`, `Lagged`, `Stale`, `Undated`, `Unavailable`;
- a core figure check with original wording, unit, period, cross-check, and one of four treatments;
- silent-failure checks for successful-looking but wrong data: error payloads, empty-list ambiguity, unit scaling, identifier drift, field drift, placeholder rows, and stale endpoints;
- unit, currency, accounting-standard, and fiscal-calendar labelling before any cross-market comparison;
- user input classified as plan parameter, fact claim, or preference, with consistency checks before use;
- missing data marked unavailable and treated as a limit on conviction and evidence, never as a directional signal.

Every skill also carries a degradation table mapping each missing or stale input to the required handling, so a data gap changes the output in a defined way instead of being noted and ignored.

`references/market-data-feeds.md` is the registry of the public feeds a run may reach, and `scripts/feeds.json` is its machine-readable twin. Twenty-five feeds are listed across the US, Hong Kong, A-share, and global macro, each with its tier, auth, rate limit, licence, traps, the date a health check last succeeded, and a status; a feed is `verified` only after `python3 scripts/lens_data.py health` succeeds and records the date. An availability matrix states before a run what each method can reach in each market — Hong Kong and A-share have no real-rate curve, so T2 runs on a nominal substitute — and the fallback when it cannot. `scripts/lens_data.py` fetches one feed into a snapshot with its envelope, replays a snapshot with `--offline` without opening a connection, and rebuilds a point-in-time PE series from a companyfacts snapshot and an unadjusted price series, restating the share count and EPS for the splits the price series confirms. `scripts/price_feed_check.py` compares two vendor kline snapshots' dates and closes and writes the price file only when no check fails; a band built on such a price is Tier 3, carries provenance `vendor-derived`, and bounds conviction at `medium`. `scripts/lens_calc.py` holds the valuation arithmetic as pure functions with known-answer tests, and the method files name the function each step calls. All three tools are standard library only, and no test reaches a host.

A skill has no memory between sessions, so `references/calibration.md` defines a `research-log/` that is on by default: every run that produces a research label writes its state card to `research-log/runs/<run_id>.json` before the output is presented, which is what lets the 1-week, 1-month, and 3-month review cadence actually close. The card is the single source of truth — there are no per-company narrative files, and `scripts/lens_log.py render <run_id>` produces a Markdown view when a human needs one. The directory is gitignored, the first creation is announced in one sentence, a user can skip a single run, and a file named `research-log/disabled` turns the whole log off. The log stores the ticker, dates, question, mode, layer reads, label, bounds, triggers, source pool, core figures, and aggregate portfolio exposure only; it never stores weight detail, cost basis, account information, or personal data. `scripts/lens_log.py` maintains it with `init`, `write`, `validate`, `append`, `close`, `due`, `report`, and `render`: the derived calibration rows live in `research-log/calibration.jsonl`, and the quarterly report reads hit rate by stance, conviction monotonicity, evidence gap closure, contingency outcomes, error attribution, decay actions, and rule-change proposals. The same file defines `Thesis Decay`: a label that has not been reconfirmed is not intact by default, and price moving toward the thesis without fundamental follow-through reduces conviction rather than raising it. `references/review-and-calibration.md` keeps the pre-publication review gate: seven content dimensions, `PASS` or `REVISE`, eight blocking conditions, separated author/reviewer/reviser/publisher passes, a red-team pass when the red-team trigger applies, and bounded revision rounds before an output is presented as complete.

## Cross-Cutting Coverage

Ten shared references are not owned by any one skill, because they change the conclusion in more than one layer. `references/skill-routing.md` lists the trigger for each:

- `references/implied-expectations.md` inverts the valuation question from what a company is worth to what its price requires. It splits enterprise value into the no-growth and growth components, runs a reverse DCF that solves for exactly one variable and translates it into an absolute quantity, reads each common multiple as an implied statement, and names what to solve for when a DCF does not fit the business model. Margin of safety is expressed as the distance between the implied assumption and the historical record, not as a discount to a computed fair value.
- `references/cost-of-capital.md` builds the discount rate instead of choosing one. The risk-free rate, the equity risk premium family, a bottom-up beta that is relevered at a target structure, country risk, cost of debt, leases, and market-value weights produce a low/base/high WACC with every component sourced and dated. It states the business-model substitutions (cost of equity for banks and insurers, cap rates for REITs, allowed returns for utilities, no beta-based WACC for pre-profit companies), the sanity checks that reject an indefensible rate, and the rule that ties T2's required spread to the same ERP the WACC uses.
- `references/earnings-quality-screens.md` converts the qualitative red-flag list into computed ratios with thresholds. Cash conversion, accrual ratios, working-capital versus revenue growth, cost capitalization, and balance-sheet integrity are all computable from one filing plus the prior-year comparative. The breach count maps to a bound on conviction and a bound on stance, and a sector table states which screens do not apply and what replaces them.
- `references/credit-and-cross-asset.md` treats equity as the junior claim. Market-level credit spreads, real yields, breakevens, term premium, and funding basis feed the regime read; maturity ladders, covenant headroom, and rating trajectory feed single-name work. For property, financials, capital-intensive, and pre-profit sectors, an equity conclusion without a credit read is capped rather than merely flagged.
- `references/base-rates.md` requires a reference class and its historical rate before any probability, likelihood word, scenario weight, or history comparison. The eight-column table keeps the unadjusted rate visible next to the adjusted estimate, a rate from fewer than roughly 20 cases is an anecdote, and a claim that needs the table and appears without it carries no number and bounds conviction at `medium`.
- `references/short-and-relative-value.md` adds the short side and the relative-value pair as first-class reads, so a confirmed red flag becomes a research object rather than only a conviction deduction. Short-side language requires verified borrow, float, and crowding data; without them the read stays `avoid only`.
- `references/capital-allocation-record.md` measures what management did with the cash. A five-year sources-and-uses ledger has to reconcile before any judgement is made, then twelve return screens measure what each destination earned, including ROIIC on both a with-goodwill and an ex-goodwill basis over two windows, cumulative impairment against cumulative acquisition consideration, post-deal ROIC change, buyback timing as a percentile of the company's own trading range, buyback spend against SBC, and net dilution. Seven further screens measure whether stated intentions were met, starting from the guidance hit rate and whether the incentive plan pays for capital efficiency at all. The aggregate read sets the reinvestment credit the valuation is allowed to take: historical ROIIC when `disciplined`, WACC when `adequate`, below WACC when `value-leaking`, and a no-growth anchor when `destructive`.
- `references/market-data-feeds.md` keeps a feed from being mistaken for the market. It sorts each source into a documented public API, an official record, official market data, an undocumented vendor endpoint, or an aggregator render; is the registry of the endpoints a run may reach, with `scripts/feeds.json` as its machine-readable twin; states in an availability matrix what each method can reach in each market before a run starts; and records the traps that turn a mirror into a false record. Its point-in-time rules require the unadjusted close and the earnings known at that date, and treat a single fixed-window percentile as descriptive rather than the own-history test.
- `references/consensus-record.md` dates a consensus estimate. A forward multiple, an implied growth rate, an estimate revision, or a beat/miss comparison records its `consensus_date`, contributor count, 30/90-day revision, and dispersion; an undated snapshot is `Undated` and cannot carry a multiple conclusion.
- `references/label-migration.md` maps an output, log entry, or example written before v0.15 onto the multi-dimension label. A retired label may appear only in that file, `CHANGELOG.md`, and `docs/verification.md`.

`references/skill-routing.md` also carries an `Out Of Scope` table. Crypto, standalone FX, commodity futures, bond selection, options strategy, convertibles, private companies, fund selection, portfolio optimization, tax and legal advice, ESG scoring, intraday execution, and personal financial planning are outside coverage. Each row names the in-scope adjacent read.

## Decision Chain

Each skill owns one layer of the research process. `references/skill-routing.md` holds the ownership table, and `references/scoring-standard.md` holds the shared scoring and research-label rules, the mapping from each layer to the shared labels, and the binding chain constraints. When multiple skills apply, use the full chain:

```text
Market Regime -> Sector / Industry Setup -> Company Quality And Valuation -> Catalyst / Timing -> Portfolio Role And Risk -> Research Label -> Conditional Trade Plan And Risk Review
```

### Research Desk Modes

`references/skill-routing.md` defines four modes for multi-skill requests:

| Mode | Use when | Layer order |
|---|---|---|
| `quick` | One layer owns the question | The owning skill only |
| `full` | The question needs a research label across the chain | Regime -> sector -> company -> valuation -> catalyst -> portfolio -> label |
| `event` | A dated event is the decision point | Regime (context) -> company -> valuation -> catalyst, then the trade plan if asked |
| `portfolio` | The question is exposure, concentration, or priority | Portfolio -> regime -> company |

Each mode names its skip rule and missing-layer cap; the run still ends with one label, one binding constraint, and one review date. The modes are a routing aid, not a new skill or runtime.

Release-by-release changes are tracked in [CHANGELOG.md](CHANGELOG.md).

## Examples

The `examples/` folder contains one Folio-typeset case in two editions: the v0.19 full-chain run on NVIDIA, reconstructed as of 2026-08-27, in English and in Simplified Chinese. The Chinese edition translates the wording around the figures, keeps the closed vocabularies in English, and reads the same state card and band series. The case replaces the seven pre-v0.15 cases.

The preview is collapsed because the continuous PNG is tall. Open the PDF for A4 pagination or the HTML for the source.

### Case Index

Coverage is at least one case per skill: six skills, one case in two editions, twelve rows.

| Skill | Case | Pages | Files |
|---|---|---:|---|
| `equity-research` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `equity-research` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `market-regime-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `market-regime-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `sector-industry-research` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `sector-industry-research` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `catalyst-event-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `catalyst-event-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `portfolio-risk-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `portfolio-risk-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `trade-plan-risk-manager` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `trade-plan-risk-manager` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |

### Case Preview

<details>
<summary><strong>full chain · NVIDIA full-chain research case</strong> — 24 pages</summary>

One full-mode run on NVIDIA reconstructed as of 2026-08-27: regime, sector, company and valuation, catalyst, portfolio, trade plan, and the research label `hold` / `low` conviction / `gap` evidence / `standing` contingency, bound by the earnings-quality red flag. The valuation band runs on an illustrative price path and supports no conclusion. Every figure traces to the research state card in `examples/data/chain-nvda-state.json`.

![Full-chain case](examples/lens-v019-chain-nvda.png)

</details>

<details>
<summary><strong>full chain · NVIDIA full-chain research case, Chinese edition</strong> — 26 pages</summary>

The same run in Simplified Chinese. The chapters, the tables, and the chart's series labels are translated; the label values, freshness grades, test statuses, rule ids, and source ids stay in English, and every figure is the one the state card carries.

![Full-chain case, Chinese edition](examples/lens-v019-chain-nvda.zh-CN.png)

</details>

### Output And Coverage

The case carries the six mandatory blocks as the sections of its closing chapter: `Red Flags`, `Decision Impact`, `What Would Change The View`, `Data Freshness`, `Evidence Sources`, and `Disclaimer`. Its three audit tables print the twelve decisive rows and name the companion file beside the output that carries all of them, `examples/lens-v019-chain-nvda.audit.md` and `examples/lens-v019-chain-nvda.zh-CN.audit.md`; the opening summary states the conclusion, its strongest reasons, and the review date before the first table, and every closed-vocabulary term is explained the first time it appears. Its `Data Freshness` table records the three timestamps from `references/data-discipline.md` and grades every input with one of the five closed grades `Fresh` / `Lagged` / `Stale` / `Undated` / `Unavailable`, so the conviction bound is traceable to a named missing or lagged input. The core figure check lists the decisive figures with their publisher, locator, cross-check, and treatment. Scored layers add a `Score Summary` table; `trade-plan-risk-manager` uses `Setup Quality` instead, as allowed by `references/scoring-standard.md`. The Chinese edition prints the same six blocks as 风险信号 / 决策影响 / 什么会改变观点 / 数据时效性 / 证据来源 / 免责声明, with the disclaimer 本报告为公开市场研究，仅供参考，不构成投资建议。 `scripts/validate_output.py --lang zh-CN` reads that wording; without the flag it looks for the English blocks and fails. The case is an output-format preview and does not constitute investment advice.

v0.9 rebuilt the examples in English; v0.10 added the historical valuation band method and a seventh case; v0.11 added the research quality layer; v0.12 added adversarial review, falsifiable triggers, silent-failure checks, and a behavioral verification record; v0.13 added the four-test valuation read and rebuilt the valuation case around it; v0.14 added the earnings-normalization and cost-of-capital construction steps, the label ladder, the peer-set protocol, the consensus record, the calibration log, and the source-to-field playbook; v0.15 replaced the label ladder with the four-dimension research label and added the research state card, the output validator, and the research log; v0.16 added the feed registry, the fetching tool, the point-in-time stitch, the valuation calculator, the T2 nominal substitute, and the base-rate table requirement; v0.17 replaced the seven earlier cases with the full-chain case, which is generated from a research state card, put the example's numbers and release label in CI, and demonstrated the calibration loop on the case's card; v0.18 closed the corrections the v0.17 matrix re-run left open and renamed the case. v0.19 organised the valuation band as a seven-stage production process, rebuilt the case on it, and added its Chinese edition.

### Rebuilding The Example

The case is generated, not hand-edited. `tools/examples/` holds the builder; `examples/` holds the exports and their rendered PDF and PNG. One run of the builder writes both editions: the English one and, through the translation memory in `tools/examples/chain_case_zh.py`, the Chinese one. The builder reads `examples/data/chain-nvda-state.json` and `examples/data/chain-nvda-band.csv`, so the document's numbers have no source other than the card. The consistency checker fails when a number the document prints is not in the card or the band series, or when the cover's release label is not `VERSION`, so the case is rebuilt after a version bump. Rebuilding the HTML needs the Folio templates and CLI under `~/.claude/skills/folio`, plus the render toolchain listed in [tools/examples/README.md](tools/examples/README.md).

```bash
python3 tools/examples/build_chain_case.py
bash scripts/render-examples.sh examples/lens-*.html
```

### Valuation Band Guide

The method, data format, command-line utility, and interpretation are documented in the [Valuation Band Guide](docs/valuation-band.md). The band method itself is `equity-research/references/valuation-band.md`, and the four-test read that consumes it as T1 is `equity-research/references/valuation-read.md`. The series can be built from a companyfacts snapshot and an unadjusted price series with `python3 scripts/lens_data.py pit`, and the chart takes the window diagnostics — effective sample, pinned segment, band-width percentile — through `--diagnostics`. The case is a Folio `line-chart` drawing of the multiple against its own rolling band; the local chart utility remains the dependency-free standalone fallback:

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output pe-band.svg \
  --table-output pe-band.csv \
  --summary-json summary.json
```

## Site

`site/` holds the product site published at https://lens.taoquo.com: a static page in English and Simplified Chinese, in the taoque family web language, with no JavaScript and no build step. It states the one-line job, the six skills in chain order, the research label's four dimensions, the case, and the install command. [site/README.md](site/README.md) records its roles, components, states, and assets.

```bash
python3 -m http.server 4175 --directory site/public   # preview
(cd site && npm run deploy)                           # publish (Worker lens-site)
```

## Validation

```bash
# structure, frontmatter, reference routing, shared contract, output block order,
# version consistency, and example coverage
bash scripts/validate-skills.sh

# wording invariants: labels, enums, paths, counts, the mode matrix, the README pair
bash scripts/check-consistency.sh

# script test suites
bash scripts/test.sh

# rebuild packages, then require dist/*.skill to match the working tree byte for byte
bash scripts/build-skills.sh
REQUIRE_DIST=1 bash scripts/validate-skills.sh

# check a finished output against its research state card
python3 scripts/validate_output.py research-log/runs/<run_id>.json output.md

# the example as CI checks it: the output against its state card, and the card as a
# research-log record
python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html
python3 scripts/validate_output.py --lang zh-CN --companion examples/lens-v019-chain-nvda.zh-CN.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.zh-CN.html
python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json

# list the feed registry, check the enabled feeds, fetch one feed, replay a snapshot
python3 scripts/lens_data.py feeds
python3 scripts/lens_data.py health
python3 scripts/lens_data.py fetch <feed_id> --param <key>=<value> --as-of <YYYY-MM-DD>
python3 scripts/lens_data.py --offline fetch <feed_id> --param <key>=<value> --as-of <YYYY-MM-DD>

# compare two vendor kline snapshots; the price file is written only when no check fails
python3 scripts/price_feed_check.py --primary <snapshot>.json --secondary <snapshot>.json --symbol <ticker> --start <YYYY-MM-DD> --end <YYYY-MM-DD> --output close.csv

# valuation arithmetic; rates are decimals
python3 scripts/lens_calc.py spread --beta 1.2 --erp 0.05 --g 0.02
python3 scripts/lens_calc.py band --input examples/data/chain-nvda-band.csv
```

Skills are discovered from the directory layout, so a new skill needs no script or CI edit. GitHub Actions runs the same commands on every push and pull request. Structural validation does not test behavior. [docs/verification.md](docs/verification.md) records the behavioral scenarios for label caps, source-pool handling, red-team review, falsifiable triggers, silent-failure checks, and the data layer, including what has not been run.

## Disclaimer

These skills are for research and educational use only. They do not provide personalized investment, legal, tax, or financial advice. Public-market investing involves risk, including loss of principal.
