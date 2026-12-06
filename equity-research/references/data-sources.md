# Equity Research Data Sources

Use primary sources first. Use secondary platforms only to cross-check or fill gaps, and label them as secondary.

A feed a script can fetch carries a `feed_id` from the registry in `../../references/market-data-feeds.md`. A feed that is `candidate`, `manual`, or `disabled` there is not a source until a health check or a person has confirmed it.

## US

- SEC EDGAR: 10-K, 10-Q, 8-K, DEF 14A, S-1/S-3/S-8, Form 4.
- Company IR: earnings releases, presentations, transcripts, supplemental metrics.
- Exchanges and market data: NASDAQ, NYSE, Cboe (`cboe-vix-history` for the VIX history file), FINRA short interest.
- Macro and rates: FRED (`fred-series`), Federal Reserve, New York Fed, US Treasury (`treasury-real-yield`, `treasury-nominal-yield`).
- Capital allocation: DEF 14A for incentive-plan metrics and insider holdings, Form 4 for insider net activity, and the Issuer Purchases of Equity Securities table in 10-Q and 10-K for monthly repurchase price and volume.
- Secondary checks: Yahoo Finance, Koyfin, TIKR, Macrotrends, Finviz, analyst consensus sources.

## Hong Kong

- HKEXnews / Disclosure of Interests: announcements, annual/interim reports, circulars, shareholding disclosures.
- Company IR: presentations, results announcements, conference calls.
- Stock Connect: southbound flows and eligible-stock data from HKEX or exchange data vendors.
- Market/rates: HKMA (`hkma-api`), HIBOR fixings, USDHKD, sector index data.
- Capital allocation: HKEX daily Report on Share Buy-backs for repurchase price and volume, Disclosure of Interests for holder and pledge changes, and the annual report remuneration note, which is the coarsest of the three markets.
- Secondary checks: AAStocks, ETNet, TradingView, company filings mirrored by financial platforms.

## A-Share

- CNINFO: listed company announcements, annual/semiannual/quarterly reports.
- Exchanges: Shanghai Stock Exchange, Shenzhen Stock Exchange, Beijing Stock Exchange, inquiry letters and replies.
- Company IR: investor relations activity records, presentations, performance briefings.
- Market structure: northbound flows, margin financing/securities lending, unlock calendars.
- Policy and macro: PBOC, NBS, CSRC, ministry/regulator policy releases.
- Capital allocation: repurchase progress announcements, share-pledge announcements, and the annual report sections on performance of undertakings and on use of raised funds with project benefit realization.
- Secondary checks: Eastmoney, iFinD/同花顺, Wind/Choice if available, exchange or broker summaries.

## Source-To-Field Playbook

The four-test read and the normalization bridge need specific fields, not "the financials".
This table maps each decisive figure to a primary endpoint and the tag or section that carries
it. Start here, then open the filing to confirm the tag means what its name suggests.

### US Filings

| Field | Primary source | Tag or form |
|---|---|---|
| Revenue | SEC XBRL `sec-companyfacts` | `RevenueFromContractWithCustomerExcludingAssessedTax`, or `Revenues` for older filers |
| Net income (total) | SEC XBRL `sec-companyfacts` | `ProfitLoss`. Includes minorities; not the PE denominator |
| Net income attributable to parent | SEC XBRL `sec-companyfacts` | `NetIncomeLoss`, the PE denominator. A filer that tags the total and the minority share without `NetIncomeLoss` leaves the parent figure as `ProfitLoss` minus `NetIncomeLossAttributableToNoncontrollingInterest`. `NetIncomeLossAvailableToCommonStockholdersBasic` is after preferred dividends, so it is not the same line |
| Diluted EPS | SEC XBRL `sec-companyfacts` | `EarningsPerShareDiluted` |
| Diluted shares | SEC XBRL `sec-companyfacts` | `WeightedAverageNumberOfDilutedSharesOutstanding`. A period weighted average: the EPS denominator, never the market-cap share count |
| Shares outstanding | SEC XBRL `sec-companyfacts` | `dei:EntityCommonStockSharesOutstanding`. The cover-page count of each filing, a point-in-time number: the market-cap share count |
| Operating cash flow | SEC XBRL `sec-companyfacts` | `NetCashProvidedByUsedInOperatingActivities` |
| Capex | SEC XBRL `sec-companyfacts` | `PaymentsToAcquirePropertyPlantAndEquipment` |
| Stock-based compensation | SEC XBRL `sec-companyfacts` | `ShareBasedCompensation`. Check the cash-flow statement when the tag is absent |
| D&A | SEC XBRL `sec-companyfacts` | `DepreciationDepletionAndAmortization` |
| R&D expense | SEC XBRL `sec-companyfacts` | `ResearchAndDevelopmentExpense` |
| Goodwill and intangibles | SEC XBRL `sec-companyfacts` | `Goodwill`, `FiniteLivedIntangibleAssetsNet`, `IndefiniteLivedIntangibleAssetsExcludingGoodwill` |
| Debt and leases | SEC XBRL `sec-companyfacts` | `LongTermDebtNoncurrent`, `LongTermDebtCurrent`, `OperatingLeaseLiability`, `FinanceLeaseLiability` |
| Cash | SEC XBRL `sec-companyfacts` | `CashAndCashEquivalentsAtCarryingValue`, `ShortTermInvestments` |
| Equity | SEC XBRL `sec-companyfacts` | `StockholdersEquity` |
| Latest quarter before the 10-Q | Form 8-K, Item 2.02, Exhibit 99.1, located through `sec-submissions` | Earnings release. Tier 1 issuer record, but not yet XBRL-tagged |
| Segment data | 10-K/10-Q notes, or the XBRL segment axis in `sec-companyfacts` | The segment note is the record; segment tags are inconsistent across filers |

Endpoints (all need a descriptive `User-Agent` header, and stay inside the published rate
limits):

```text
sec-companyfacts    https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json
sec-companyconcept  https://data.sec.gov/api/xbrl/companyconcept/CIK##########/us-gaap/<Tag>.json
sec-frames          https://data.sec.gov/api/xbrl/frames/us-gaap/<Tag>/USD/CY2025Q3.json
```

Rules for using them:

- `companyfacts` returns every historical fact with its own `filed` date. For a point-in-time
  rebuild, take the fact with the largest `filed` date at or before the `as_of` date, not the
  latest fact in the file. Using the latest value is a look-ahead error even when the period
  matches.
- A missing tag is a filing-reading task, not a zero. Filers rename tags, use extension tags,
  and report some items only in the notes. Search the filing text before concluding the item
  does not exist.
- `NetIncomeLoss` is attributable to parent and `ProfitLoss` includes minorities. A filer with
  minority interests usually reports both; the PE denominator is the parent figure, and one
  series must not mix the two tags.
- `frames` gives one period across companies and is the right tool for a peer set. It is also
  restated in place: a frame pulled today reflects later filings, so it is not a point-in-time
  series.
- The `10-Q`/`10-K` filing arrives after the earnings release; the XBRL figure and the release
  figure can differ on adjusted items. State which one the multiple uses.

### Hong Kong And A-Share

| Field | Primary source | Where in the record |
|---|---|---|
| Revenue, net profit, EPS | HKEXnews annual/interim report; CNINFO annual/semiannual/quarterly report | Consolidated income statement; HK reports use "profit attributable to owners of the Company" |
| TTM figures | Both markets | Current cumulative + prior full year − prior-year same cumulative, computed from the reports |
| Cash flow, capex, SBC | Same report | Consolidated cash-flow statement; SBC may appear only in the equity or remuneration notes |
| Adjusted versus reported profit | A-share | The 扣非归母净利 line in the report; compute both series |
| Share count | HK: annual report share-capital note; A-share: 股本 section | Includes H/A split and any new issue inside the period |
| Repurchases | HKEX daily buy-back report; A-share repurchase progress announcement | Price and volume per day |
| Pledges and related-party | A-share announcements | Pledge ratio, pledgee, and related-party transactions |

- CNINFO and HKEXnews publish PDFs, not a stable structured API. Extract the figures, record
  the page or note number, and do not present a vendor's normalized figure as the filing's.
- The registry carries `hkex-buyback` for the HKEX daily report. Every other field in this
  table is read from the filing itself, and `cninfo-announcements` stays `disabled` until its
  licence for automated access is established.
- Chinese filings state the accounting standard (CAS) and any CAS–IFRS difference. Do not
  compare a CAS net profit with an IFRS peer without saying so.

### Rates And The Market Input

| Field | Primary source | Registry feed |
|---|---|---|
| US real 10-year yield | US Treasury real yield curve (daily par real yields) | `treasury-real-yield` |
| US nominal 10-year and breakeven | US Treasury nominal curve and the TIPS breakeven series | `treasury-nominal-yield`; `fred-series` candidate `T10YIE` |
| UK real yield | Bank of England real yield curve (index-linked gilts) | none |
| Euro real yield | Bundesbank / ECB real-yield series for the relevant maturity | none |
| Japan real yield | Ministry of Finance JGBi real yield | none |
| Index PE and earnings yield | Index provider factsheet or the index owner's published methodology; a vendor screen is Tier 3 | none |

A `candidate` feed is unchecked. Until its registry row is `verified`, read the figure from
the named publisher and record the locator.

## Source Discipline

- Record source date and reporting period separately.
- Prefer original currency and accounting standard, then convert only when needed.
- Do not mix trailing, forecast, and adjusted metrics without labeling them.
- If exact data cannot be found, write "not found from primary sources" and use a labeled estimate or omit the metric.

## Freshness TTL

Use these maximum ages unless the user explicitly asks for historical analysis:

| Data type | Freshness target | If stale |
|---|---|---|
| Stock price, market cap, FX | Latest trading day; intraday when making price-sensitive calls | Mark non-real-time and avoid precise action-price language |
| Company filings and reports | Latest official filing for the reporting period | Use the latest official filing and state the period clearly |
| Earnings call and guidance | Latest reported quarter or annual period | Lower conviction if a newer release is pending or already announced |
| Consensus estimates and valuation multiples | Latest available snapshot, ideally within 7 trading days | Label as estimate and avoid over-precise valuation |
| Ownership, 13F, insider, pledges | Latest disclosure period | State lag explicitly; do not treat as real-time positioning |
| HK/A-share capital flows | Latest trading day when discussing current sentiment | Mark lag and avoid short-term timing calls |
| Policy, inquiry letters, major announcements | Latest official notice | Search for follow-up announcements before concluding |

## Cross-Check Rules

- Price-sensitive decisions: verify price and market cap from two sources.
- Reported financials: prefer company filing or exchange disclosure over data platforms.
- HK/A-share announcements: check exchange/CNINFO/HKEXnews before relying on media summaries.
- Forecast metrics: label provider and date; do not combine multiple providers without noting the mismatch.
- Conflicts: state both values, choose the primary source, and explain why.
