# Skill Routing

Use this file to decide which lens skill owns a question. Each SKILL.md
states what it owns and points here for everything else, so a new skill only
needs one routing entry instead of an edit in every other SKILL.md.

## Ownership Table

| Skill | Owns | Does not own |
|---|---|---|
| `market-regime-monitor` | Liquidity, sentiment, positioning, valuation crowding, cross-market transmission, risk-budget language | Single-company analysis, industry structure, dated events, portfolio holdings, trade plans |
| `sector-industry-research` | Industry cycle, supply and demand, value chain, profit pools, policy and technology shifts, peer maps, industry-to-stock read-through | Market-wide regime, company-specific valuation, event timing, portfolio construction, trade plans |
| `equity-research` | Company quality, fundamentals, earnings, valuation, moat, regional disclosure checks, single-stock research labels | Market regime, industry structure, event timing, portfolio-level exposure, trade plans |
| `catalyst-event-monitor` | Dated catalysts, event materiality, expectation gaps, market-implied pricing, scenario trees, post-event thesis updates | Baseline company quality, industry cycle, market regime, portfolio exposure, full trade plans |
| `portfolio-risk-monitor` | Concentration, correlated exposures, risk clusters, quantitative risk snapshot, priority ranking, drawdown scenarios, rebalance watch | Company fundamentals, industry structure, market regime, event timing, per-trade execution |
| `trade-plan-risk-manager` | Setup quality, entry and invalidation triggers, risk-unit framing, execution checks, post-trade review | Original company, industry, market, event, or portfolio research |

## Cross-Cutting References

Eleven shared files are not owned by any single skill because they change the
conclusion in more than one layer. Load them by trigger rather than by skill.

| File | Load when |
|---|---|
| `references/credit-and-cross-asset.md` | Leverage, refinancing, covenants, cash runway, or capital intensity is part of the thesis; the sector is property, financials, utilities, shipping, airlines, or pre-profit growth; or a market-wide risk-appetite read is being made |
| `references/base-rates.md` | Any probability, likelihood word, scenario weight, turnaround, approval, deal-completion, or margin-recovery claim appears |
| `references/short-and-relative-value.md` | The conclusion is negative and the user asks about the other side, a pair or hedge is discussed, red flags are confirmed rather than suspected, or a relative-value gap such as AH, ADR, or holdco discount is the subject |
| `references/implied-expectations.md` | Any multiple, fair value range, target level, cheap-or-expensive judgement, or margin-of-safety claim carries the conclusion; or a growth narrative needs to be tested against what the price already requires. A high-or-low valuation question runs the four-test read in the equity-research valuation framework and loads this file for the implied-requirement test |
| `references/cost-of-capital.md` | Any DCF, reverse DCF, fair value range, implied-expectation solve, or rate-adjusted spread carries the conclusion; a required return is needed for a bank, insurer, REIT, utility, or pre-profit company; or a market-level implied ERP is being used in the regime layer |
| `references/earnings-quality-screens.md` | A conclusion rests on reported profit, margin, or growth; cash conversion or working capital looks inconsistent with the income statement; or a red flag in the financial-quality family needs to be measured rather than described |
| `references/capital-allocation-record.md` | The question is long-term holding quality or management assessment; an acquisition, buyback, dividend policy, or equity issuance is part of the thesis; the valuation credits future reinvestment and needs an ROIIC input; or a capital-allocation red flag needs to be measured. Not needed for a quick multiple check or a pure event-timing question |
| `references/market-data-feeds.md` | Any price, quote, OHLCV series, valuation percentile, flow, or macro series comes from a vendor endpoint; a historical multiple is rebuilt from a series; a payload written by a fetching script is read as evidence; or an empty, failed, or unrecognized response has to be classified before it is reported |
| `references/consensus-record.md` | A consensus estimate, forward multiple, implied growth rate, estimate revision, or beat/miss comparison enters the analysis |
| `references/label-migration.md` | An output, log entry, or example written before v0.15 is being read, or a retired label has to be interpreted |
| `references/calibration.md` | A run produces a research label (the review cadence sets its review date), a review is due, a thesis is being decayed, or a calibration entry or quarterly report is written |

## Routing Rules

- Answer from the owning skill first. Pull other skills in only when their input
  changes the conclusion.
- When a question spans skills, follow the decision chain in
  `references/scoring-standard.md` rather than merging scores.
- `trade-plan-risk-manager` consumes the other skills. It should synthesize their
  outputs and must not redo full research unless a missing input blocks the plan.
- If no skill owns the question, say so and answer with the general research
  discipline in `references/scoring-standard.md`.
- Never route a question into personalized advice. Every skill stays at research
  labels, conditional triggers, and monitoring language.

## Research Desk Modes

Use these modes for every request: `quick` when one skill owns the question, the others
when it spans more than one. The mode selects the layers; it
does not add a new owner, a new skill, or a new output contract.

| Mode | Use when | Layer order |
|---|---|---|
| `quick` | One layer owns the question | The owning skill only |
| `full` | The question needs a research label across the chain | `market-regime-monitor` -> `sector-industry-research` -> `equity-research` -> `catalyst-event-monitor` -> `portfolio-risk-monitor` -> label |
| `event` | A dated event is the decision point | `market-regime-monitor` (`regime-context`) -> `catalyst-event-monitor` -> `equity-research` -> `trade-plan-risk-manager` |
| `portfolio` | The question is exposure, concentration, or priority | `portfolio-risk-monitor` -> `market-regime-monitor` -> `equity-research` |

### Mode Matrix

The matrix names the layers each mode requires, the layers it may skip, and what a gap in
a required layer costs. `scripts/validate_output.py` checks C1-C3 against it.

| Mode | Required layers | Optional layers | When a required layer is `gap` |
|---|---|---|---|
| `quick` | The layer the question is about: `company` or `valuation` for equity-research | — | That layer's evidence is `gap` |
| `full` | `regime`, `sector`, `company`, `valuation`, `catalyst`, `portfolio` | `trade_plan` | `evidence = gap`; `add-candidate` is not available and conviction is `low` |
| `event` | `regime` (context level), `company`, `valuation`, `catalyst` | `sector`, `portfolio`, `trade_plan` | Same |
| `portfolio` | `portfolio`, `regime`, `company` | `sector`, `catalyst` | Same |

`event` mode requires the regime layer at context level: one dated indicator per axis and a
`supportive` / `neutral` / `fragile` read from the `regime-context` mode of
`market-regime-monitor`. It is not a full regime score, but it is enough for CC-01 and
CC-02 in `scoring-standard.md` to apply.

### Mode Files

The files each mode loads. `skill-contract.md` and the four mandatory shared files are
always loaded and are not repeated here.

| Mode | Files |
|---|---|
| `quick` | The owning skill's `SKILL.md` and the references its own mode table names |
| `full` | `market-regime-monitor/SKILL.md`, `sector-industry-research/SKILL.md`, `equity-research/SKILL.md`, `catalyst-event-monitor/SKILL.md`, `portfolio-risk-monitor/SKILL.md`, and `equity-research/references/valuation-read.md` plus `equity-research/references/valuation-band.md` for the `valuation` layer |
| `event` | `market-regime-monitor/SKILL.md` in `regime-context` mode, `catalyst-event-monitor/SKILL.md`, `equity-research/SKILL.md`, `trade-plan-risk-manager/SKILL.md` |
| `portfolio` | `portfolio-risk-monitor/SKILL.md`, `market-regime-monitor/SKILL.md`, `equity-research/SKILL.md` |

Rules:

- State the selected mode at the start, or say why the request does not need a multi-skill
  run.
- Skip a layer only when it cannot change the answer. Record the skip and its reason under
  the state card `open_questions`; a skipped layer is not evidence.
- Carry the research state card from `skill-contract.md` through the run. Each layer updates
  only its own fields and the source pool.
- A layer that was not researched has `status` `gap` and `read` `null` in the state card,
  never neutral support. Apply CC-07 in `scoring-standard.md`.
- Do not run the full chain when a single skill answers the question. The modes are a
  routing aid, not a completeness contest.
- In `full` mode, add `trade-plan-risk-manager` only when the user asks for conditional
  triggers, a plan, or execution risk. The research label itself does not require it.
- A multi-skill run must end with one label, one binding constraint, and one review date.
  Do not emit one label per skill as the final answer.

## Out Of Scope

lens covers listed equity research and the risk framing around it. The
topics below are outside that coverage. Say so plainly, name the closest thing the
toolkit can do, and stop there rather than improvising a framework.

| Topic | Handling |
|---|---|
| Crypto and digital assets | Usable only as a risk-appetite and liquidity proxy in `market-regime-monitor`. No token, protocol, or valuation analysis |
| FX as a standalone view | Currencies are inputs to equity theses: translation, funding, carry unwind. No directional currency calls or hedging programmes |
| Commodity futures and physical trading | Prices are inputs to industry and margin analysis. No curve, roll-yield, basis, or futures positioning advice |
| Rates and bond selection | Rates and credit are inputs under `credit-and-cross-asset.md`. No duration positioning, bond picking, or credit relative value |
| Options pricing and volatility strategy | Implied move and IV context are inputs to event pricing. No structure selection, greeks management, or volatility strategy |
| Convertibles, warrants, structured products | Dilution and terms are inputs to equity analysis. No instrument-level pricing or arbitrage |
| Private companies, pre-IPO, venture | Out of scope. Public comparables are the closest available read |
| Fund, ETF, or manager selection | Out of scope, including allocation across funds |
| Portfolio optimization and position sizing | Deliberately excluded. `portfolio-risk-monitor` diagnoses exposure; it does not optimize weights. `trade-plan-risk-manager` frames relative risk in R units only |
| Tax, legal, and regulatory advice | Tax and transaction frictions are noted as return drags in `../equity-research/references/regional-market-guide.md`, not as planning advice |
| ESG ratings and sustainability scoring | Not covered as a scoring system. Environmental, social, and governance facts enter only where they are financially material: regulatory cost, licence risk, stranded assets, litigation, or governance red flags |
| Intraday and high-frequency execution | Out of scope. The shortest horizon supported is a dated catalyst window |
| Personal financial planning | Out of scope in every skill and every mode |

Degradation language for an out-of-scope request: name the boundary, offer the
in-scope adjacent read, and do not produce a scorecard for the out-of-scope part.
