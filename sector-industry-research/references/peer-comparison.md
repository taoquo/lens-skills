# Peer Comparison

Use peer comparison to turn industry conclusions into listed-company read-through without overclaiming stock conclusions.

## Peer-Set Protocol

A peer percentile is only an argument if the set could have been chosen before the answer was
known. Freeze the set, its criteria, and its exclusions at the start of the run; the valuation
layer's cross-sectional test (T4) draws on this section and inherits its rules.

### Selection

- Define geography, listing venue, business segment, customer/end-market exposure, and size threshold **before** reading the multiples. Write at least five names down, then compute.
- Require at least five names. A set of three is a comparison; five is the minimum for a distribution.
- Require the same business-model exposure, accounting basis (GAAP/adjusted/扣非), fiscal calendar, and trailing convention. A peer on a different fiscal year or a different earnings definition is not a peer for multiple work.
- Separate pure plays from conglomerates and suppliers/customers. A conglomerate belongs in the set only if the segment you are comparing is the majority of its value, and then only through the SOTP route below.
- Separate global leaders from local substitutes when market structure differs.
- Use local-market peers for valuation when listing venue, liquidity, governance, or policy risk materially changes multiples.

### Exclusions

- Exclude a name only with a stated reason, recorded in the peer table: different business model, loss-making on a distorted base, an accounting change inside the window, a pending merger, or a governance event that makes the multiple incomparable.
- State the exclusions before computing the median. Removing the highest multiple after seeing the result is the failure mode this rule exists to prevent.
- If exclusions leave fewer than five names, T4 is `Missing` rather than a smaller peer set. See `T4 Status` below.

### T4 Status

The valuation layer's cross-sectional test (T4) draws on this protocol and inherits its rules; T4
itself is defined in `../../equity-research/references/valuation-read.md`. T4 is `Missing`,
with the failed condition stated, when any of these holds:

- Fewer than five comparable names remain after exclusions.
- The set mixes accounting bases, fiscal calendars, or trailing conventions.
- A name was added after the result was known.
- The interquartile range is wider than half the median.

A `Missing` T4 means no cross-sectional claim at all: no peer percentile, no statement that a
name is cheap or expensive against its peers, and no substitution of a sector ETF, an index
multiple, or a basket the user did not name.

### Aggregation

| Statistic | Use | Do not use when |
|---|---|---|
| Median | Default for multiples and margins; robust to one outlier | The set is at the five-name minimum and the outlier is the point (state both) |
| Trimmed mean (drop high and low) | Five to eight names with one suspected data error | The set has fewer than five names |
| Mean | Never as the primary statistic for multiples; right-skewed | — |
| Percentile rank | Where the company sits inside the set | The set has fewer than five names |

Report the statistic used, alongside the number of names in the computation. A median with no
`n` is not evidence.

### Dispersion

- Report the interquartile range or the min-max spread with the median. A tight set makes a
  company's gap meaningful; a wide set makes every gap look significant and none of them
  informative.
- If the interquartile range is wider than half the median, the set is not a comparable group at
  the current level: T4 is `Missing`. Split it by business model and rebuild the set rather than
  ranking inside it.
- A company inside its peer range is `in line`, whatever the gap to the single closest peer.

### SOTP And Conglomerates

- Value segments separately with the peer multiple for each segment's own business, then sum.
- Use segment revenue, profit, or invested capital as the weight, and state which. Revenue
  weights overstate commodity or low-margin segments.
- Include net debt and minority interests in the bridge, and state the discount applied for
  overhead or complexity, if any, with its reason.

### Provenance

Record for every peer: name, ticker, listing venue, share class, the multiple and its
denominator convention, the date of the price, and the filing date of the denominator. A peer
table without dates is a spreadsheet of opinions.

- The price carries the tier of its source: Tier 2 from an exchange close file or a licensed `price-*` feed, Tier 3 from a vendor close that passed the two-source fidelity check in `../../references/market-data-feeds.md`, and that bound is `medium` conviction. The denominator is Tier 1 when taken from filings.
- A vendor peer-multiple screen is Tier 3 and must be reconciled by hand to at least the three
  largest names by market cap inside the peer set before it can carry a conclusion.

### Change Log

The peer set is part of the record, not a fresh choice each time:

- Record the set, the date it was frozen, and every later change with the date and the reason.
- A name added after a result was known makes T4 `Missing`. Recompute the whole table when the set
  changes; do not splice a new name into an old median.
- Carry the same set across quarters unless a stated event (delisting, merger, model change)
  forces a change. Silent set drift is how a peer percentile becomes a moving target.

## Comparison Dimensions

| Dimension | Use |
|---|---|
| Exposure | Segment revenue/profit share, customer mix, geography, end market |
| Quality | ROIC/ROE, gross margin, FCF conversion, R&D/product strength |
| Cycle sensitivity | Operating leverage, pricing beta, inventory risk, capex cycle |
| Balance sheet | Net cash/debt, refinancing, working capital, dilution risk |
| Execution | Delivery history, product validation, market share, customer wins |
| Valuation | P/E, EV/EBITDA, EV/sales, P/B, NAV, FCF yield, sector-appropriate metrics |
| Implied assumption | What each peer multiple requires in growth, terminal margin, or sustainable ROE. See `../../references/implied-expectations.md` |
| Earnings quality | Cash conversion, accrual ratio, and working capital versus revenue growth, computed on the same basis across the set. See `../../references/earnings-quality-screens.md` |
| Capital allocation | Reinvestment rate, ROIIC on the reported basis and the normalized basis (each including and excluding goodwill, as `../../references/capital-allocation-record.md` requires), net dilution, and cumulative impairment rate, over the same window for every peer. The reported basis uses filed NOPAT; the normalized basis uses the normalized earnings base in `../../equity-research/references/earnings-normalization.md`. Ranks who converted the same industry conditions into return. See `../../references/capital-allocation-record.md` |

## Classification

Use these roles as research shorthand, not buy/sell recommendations:

- Core profit pool: captures the largest or highest-quality industry profit pool with verified revenue, margin, and cash-flow linkage.
- Structural leader: high quality, durable share, pricing power, and strong balance sheet.
- Bottleneck supplier: benefits from scarce capacity, IP, equipment, license, infrastructure, data, distribution, or critical materials.
- Cyclical beneficiary: high earnings beta to an improving cycle, but weaker durability.
- Local substitute: benefits from localization or import substitution if adoption is verified.
- High-beta challenger: upside if execution works, but higher balance-sheet or dilution risk.
- Theme beta: mainly expresses narrative, policy, or risk appetite; require higher evidence before treating it as fundamental exposure.
- Value trap: low multiple but weak cycle position, governance, cash flow, or structural demand.
- Structural loser: the named other side of an industry shift, where share, pricing, or profit pool is transferring away. Route to `../../references/short-and-relative-value.md` before using any short-side language.
- Research only: exposure is plausible, but data or valuation evidence is insufficient.

Most industry shifts have two sides. Naming only the beneficiary leaves half the
analysis unused, and the displaced peer is often the higher-conviction read because
the evidence is already visible in its numbers.

## Valuation Context

- Rank the peer set by implied assumption, not by multiple. Two names on the same P/E imply different growth when their ROIC differs, and the cheaper-looking name is often the more demanding one.
- Compare valuation to normalized earnings, not only peak or trough earnings.
- Label trailing versus forward multiples and GAAP versus adjusted metrics.
- For cyclicals, avoid calling a low P/E cheap at peak earnings. Solve for the mid-cycle EBITDA or long-run price the multiple implies and compare it with the prior cycle range.
- Compute the cash-conversion screens across the whole set before ranking on quality. A peer set where one name converts earnings to cash and another does not is not comparable on earnings multiples at all.
- For growth industries, bridge revenue growth to margin and cash flow before using sales multiples.
- For China/Hong Kong sectors, check policy, liquidity, shareholder return, and governance discounts.

## Relative Value Within The Peer Set

A peer table is the natural place to find a spread, because the legs already share
a driver by construction. When two peers share the demand driver but differ in
execution, balance sheet, or valuation, the more defensible read is often the
difference between them rather than a directional call on either.

State these before treating a peer gap as an opportunity:

- The shared driver, and evidence that both names actually move on it.
- Whether the valuation gap is at a historical extreme, and what has explained it historically.
- Whether a structural reason keeps the gap open: index membership, ownership structure, listing venue, liquidity, or governance.
- What would close the gap, with a date or an observable trigger.
- What breaks the spread rather than either leg.

Pair types, dual-listed share-class constraints, and holdco discounts are covered
in `../../references/short-and-relative-value.md`. A gap with no closing mechanism
is a description of the market, not a trade.

## Output Discipline

When ranking companies, separate:

- Industry exposure ranking.
- Business quality ranking, including the earnings-quality breach count per name.
- Valuation attractiveness, stated as the implied assumption rather than the multiple.
- Risk level and evidence gaps.
- Market expression role: core profit pool, bottleneck supplier, cyclical beneficiary, theme beta, or research only.

Do not collapse these into a single "best stock" unless company-level research gates are met.
