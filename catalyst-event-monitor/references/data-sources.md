# Catalyst Event Data Sources

Use original sources first. Use secondary sources only to cross-check, fill gaps, or understand expectations, and label them as secondary.

## Company Events

- Filings and disclosures: SEC EDGAR, HKEXnews, CNINFO, SSE/SZSE/BSE announcements, annual/interim/quarterly reports.
- Company IR: earnings calendar, press releases, presentations, transcripts, investor day materials, product launch pages.
- Capital allocation: buyback authorizations, dividend announcements, equity/debt issuance filings, M&A agreements.
- Ownership and supply: prospectus lockup terms, Form 4, 13D/13G, HK disclosure of interests, exchange unlock calendars, index provider announcements.

## Regulatory, Legal, And Policy

- Regulators: FDA/NMPA/EMA, CSRC, SEC, HK SFC, antitrust regulators, telecom/energy/financial regulators where relevant.
- Courts and legal: official court dockets, settlement filings, regulator enforcement releases.
- Policy: central bank, finance ministry, industry regulator, customs/tariff authorities, official government notices.

## Market Expectations

- Company guidance and prior management language.
- Consensus estimates where provider and date are clear.
- Options-implied move, IV rank/percentile where available, short interest, borrow cost, valuation multiples, and earnings revisions.
- Pre-event price action: absolute return, sector-relative return, index-relative return, volume, and factor/peer move over 1 week, 1 month, and 3 months when useful.
- Broker or media summaries as secondary context only.

## Availability Matrix

Every scorecard dimension in `market-pricing.md` rests on inputs that may not exist for a given event or market. Search each required input before scoring it. An input that was searched and not found is `Unavailable`: it is never scored as 0, the dimension it feeds is left unscored, its `Data Freshness` row carries the grade `Unavailable`, and the tier caps in `market-pricing.md` apply. An input that the event or market does not have is not required, and the row says so.

| Input | Feeds | Source class | Registry | Tier | Required when | If not found |
|---|---|---|---|---|---|---|
| Event date, release window, and time zone | Timing certainty | Company, exchange, or regulator calendar and filings | none for the calendars; `sec-submissions` for US filings | Tier 1 | Always | Timing certainty `Unavailable`; no scenario tree, no trade setup, and the tier cannot be `priority catalyst` |
| Financial mechanism and its size | Financial impact | Filings, guidance, deal or approval terms | `sec-companyfacts`, `sec-submissions` for US filings; issuer IR and exchange sites elsewhere | Tier 1 | Always | Financial impact `Unavailable`; the tier cannot be `priority catalyst` |
| Guidance and prior management language | Expectation gap | Company filings and IR material | `sec-submissions`, `sec-companyfacts` for US filings; issuer IR elsewhere | Tier 1 | The company has guided | Expectation gap `Unavailable`; no variant-perception claim |
| Consensus estimates with `consensus_date`, contributors, 30/90-day revision, and dispersion | Expectation gap | Vendor consensus dataset, recorded per `../../references/data-discipline.md` | none; `vendor-eastmoney-research` is a lead list, not a consensus record | Tier 3 | Always | Expectation gap `Unavailable`; no beat/miss comparison and no forward-multiple conclusion |
| Pre-event price action: 1-week, 1-month, and 3-month absolute and relative return | Market pricing | Exchange close or vendor price series, per `../../references/market-data-feeds.md` | `price-*`, `vendor-eastmoney-kline`, `vendor-tencent-kline` (Tier 3, disabled); the exchange close is a record a person reads | Tier 2; a vendor close that passed the two-source fidelity check is Tier 3 | Always | Market pricing `Unavailable`; the tier caps at `watchlist only` |
| Implied move, IV rank/percentile, and skew | Market pricing | Listed options chain or vendor volatility dataset | none | Tier 3 | The name has listed options | Market pricing `Unavailable`; describe pricing qualitatively and use no implied-move arithmetic |
| Short interest and days to cover | Crowding | Exchange or regulator publication | none; `hkex-short-turnover` is turnover, not short interest | Tier 2 | A short or unwind argument is part of the read | Crowding `Unavailable`; do not rule out a crowded unwind |
| Borrow cost and utilization | Crowding | Broker or prime-broker data | none | Tier 3 | A short or unwind argument is part of the read | Crowding `Unavailable`; state crowding as unmeasured |
| Volume, turnover, float, and block trades | Crowding | Exchange or vendor price and volume series | `vendor-tencent-quote`, `vendor-eastmoney-kline`, `vendor-tencent-kline` (Tier 3, disabled); float is a filing or exchange record | Tier 2; a vendor series that passed the two-source fidelity check is Tier 3 | Always | Crowding `Unavailable` |

A row with no registry feed is not a row with no source: the record may exist at the named
publisher. The run states which record it reached, and an input it did not reach is
`Unavailable`.

A dimension that is `Unavailable` is not neutral evidence and not a zero. Missing data is never bullish or bearish; it is a limit on conviction and evidence, per `../../references/data-discipline.md`.

## Freshness TTL

| Data type | Freshness target | If stale |
|---|---|---|
| Event date/calendar | Latest company, exchange, or regulator update | Mark date confidence as low |
| Earnings/guidance expectations | Latest available snapshot, ideally within 7 trading days | Avoid precise surprise claims |
| Market price, options-implied move, IV rank, short interest | Latest trading day or latest official release | Mark lag and avoid intraday claims |
| Regulatory/legal status | Latest official docket, filing, or notice | Search for follow-up before concluding |
| Lockup/unlock/index event | Latest prospectus, exchange, or index provider notice | Mark as conditional if source is secondary |
| Product/customer claims | Latest company/customer announcement | Require adoption evidence before hard-catalyst label |

## Cross-Check Rules

- Confirmed event: cite primary company, exchange, regulator, court, or official calendar source.
- Expected event: cite the source and date; state that timing is expected, not confirmed.
- Rumored event: label as rumor and do not build a strong conclusion from it.
- Expectation gap: use at least one expectation source and one market-pricing or fundamentals source where possible.
- Market pricing conclusion: do not call a catalyst attractive without checking whether price, valuation, volatility, short interest, or revisions already reflect the setup.
- An unavailable input is not evidence that the setup is unpriced. It is a limit on evidence, and the read caps in `market-pricing.md` apply.
- Post-event review: compare actual result to pre-event expectation, not to a vague narrative.
