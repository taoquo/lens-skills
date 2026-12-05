# Market Data Feeds

A feed is a record of what a vendor saw, not the market itself. This file catalogues the
public endpoints lens agents reach for, the traps that turn a mirror into a false record,
and the point-in-time rules a historical series must satisfy before it carries a
valuation conclusion.

It adds no new tier. The tier definitions, silent-failure checks, and payload envelope stay
in `data-discipline.md`.

## Feed Classes

| Class | Examples | Tier | Use |
|---|---|---|---|
| Official record | Exchange close file, SEC EDGAR, HKEXnews, CNINFO, SSE and SZSE announcements, central-bank and statistics-bureau releases | Tier 1 or Tier 2 | A decisive claim, when dated |
| Official market data | Exchange index series, official rate and FX fixing | Tier 2 | Prices, market structure, rate inputs |
| Vendor mirror | Tencent, Eastmoney, Sina, Yahoo, AAStocks, broker portals | Tier 3 | Discovery, context, a second-source check on an official record |
| Aggregator render | A finance site or app that re-renders a vendor or official file | Tier 3 | Never sole support; count it as the same source as its upstream |

Rules:

- A quote is a timestamped record at a host. It is not the official close until it matches
  the exchange record.
- Two vendors serving one upstream are one source, not two.
- A vendor feed can locate a decisive record; the citation goes to the record itself, not to
  the vendor page that displayed it.
- An endpoint listed here is a set of observations. None of these hosts publishes a stable
  contract, and any field can move without notice.

## Endpoint Catalogue

Public, keyless, and undocumented. The hosts are the ones a sibling project's data tooling
already exercises; each row records what was seen, not what the provider promises.

| Endpoint | Coverage | Carries | Use in lens | Last checked |
|---|---|---|---|---|
| Tencent `qt.gtimg.cn/q=` | A-share, HK, US, batched | Last price, change, volume, turnover, market cap, PE, a per-market field tail, quote time | Price context and a second-source check | 2026-11-29 |
| Tencent `web.ifzq.gtimg.cn` kline | A-share, HK, US; daily, weekly, monthly | OHLCV; `qfq` unless an adjustment is requested | Volatility, drawdown; unadjusted close for point-in-time work | 2026-11-29 |
| Eastmoney `RPT_VALUEANALYSIS_DET` | A-share | PE(TTM), PB, PS, dividend yield by date, plus a percentile the vendor computes over the requested window | Raw series for a band; the percentile is a convenience, not the band test | 2026-11-29 (rows) |
| Eastmoney `RPT_F10_FINANCE_MAINFINADATA` | A-share | Reported revenue, net profit, ROE, margins, leverage, EPS, BPS, about 12 periods | Discovery index; cite the filing | 2026-09-30 |
| Eastmoney announcement index | A-share | Announcement title, date, vendor link | Discovery; cite the exchange or CNINFO original | 2026-09-30 |
| Eastmoney `reportapi` research list | A-share | Broker reports, ratings, forecast EPS and PE | Consensus lead; record the snapshot date and contributor count | 2026-09-30 |
| Sina `MoneyFlow.ssi_ssfx_flzjtj` | A-share | Order-size inflow and outflow buckets | Short-horizon sentiment context only | 2026-09-30 |
| Eastmoney positioning sets: `kamt`, `RPTA_WEB_RZRQ_GGMX`, limit pools, `RPT_DAILYBILLBOARD_DETAILSNEW`; Tencent sector rank | China | Stock Connect flow, margin balance, limit-up and limit-down sets, billboard entries, sector rotation | Regime and positioning proxy; always report the window | 2026-09-30 |
| Eastmoney macro reports | China | GDP, CPI, PPI, PMI, money and credit, retail, investment, trade | Regime inputs | 2026-11-29 (error path), 2026-09-30 (series) |

Coverage limits: fundamentals, filings, and flows in this set are A-share only, and macro is
China only. US and Hong Kong filings stay on SEC EDGAR, HKEXnews, and issuer IR; the
catalogue does not replace them.

A row dated earlier than the current run describes the shape seen then. Re-test an old row
before a decisive claim, and record the date of the re-test.

## Known Traps

| Trap | What it looks like | Check | Treatment |
|---|---|---|---|
| Per-market field tail | The field that is PB for an A-share carries a company name for HK and US rows | Index the shared prefix once, then read a per-market tail | Parse per market; never reuse one offset table |
| Symbol case | A lowercased US ticker answers `v_pv_none_match` | Test one known identifier per market | Record it under `missing`, not as an empty market |
| Error inside HTTP 200 | A guessed macro report answers `200` with `success:false` and a `报表配置不存在` message | Read the business status, not the transport status | `Unavailable`, with the provider message quoted |
| Guessed endpoint or report name | Unregistered names fail, and the empty result reads as "nothing published" | Register only names observed to return rows | `Unavailable`; name where the series lives instead |
| Forward-adjusted history | `qfq` on `sh600519` for 2015-01-05 returns an open of `-129.35`; the unadjusted row is `189.62` | Read the series kind, and compare one old row against an unadjusted source | Use unadjusted prices for levels; `qfq` rewrites the past |
| Quote-time spelling | `20261127161454` for A-shares, `2026/11/27 16:09:04` for HK, `2026-11-27 13:00:01` for US | Parse per market and keep the raw string | A parse failure is `Undated`, not "now" |
| Window percentile read as a rolling series | One number describes the whole fetched window and does not move with the window | Rebuild the percentile date by date from the raw rows | Not a rolling percentile and not a band test |
| Fixed-point scaling | Limit-pool prices are scaled by 1,000 rather than 100 | Cross-check one name against a live quote | `Use with caveat` or `Exclude` |
| Host instability | A host drops connections after a burst and stays down for minutes | Bounded retry, then a second host, then `Unavailable` | Say the failure was transient |
| Pre-disclosure nulls | The newest dividend row has a null amount because the plan is `预披露` | Read the status or progress field | `Use with caveat`; a null is not zero |

Two traps above were seen in this repository's own runs; the rest were seen in the sibling
project's runs on the dates shown. A trap that changes a conclusion is recorded in the
round log in `docs/verification.md`.

## Point-In-Time Rules

A historical multiple pairs the price of a date with the earnings known on that date.
Re-basing either side to the present answers a different question.

- Use the unadjusted close and the TTM earnings in force at that date: the figure from a
  filing published on or before it. A filed series restated after the fact is a different
  record.
- `qfq` and `hqfq` are return series. They are valid for volatility, drawdown, and
  total-return work, and unusable as price levels.
- A vendor PE history is an index of the vendor's own restatements. When a decision rests
  on it, rebuild the denominator from filings at each date, or mark the series `Proxy only`
  and bound conviction at `medium`.
- A band is rolling: each date is compared with the window that ended on that date. A single
  percentile for one fixed window is descriptive, and cannot stand in for the own-history
  test.
- A current-constituent index, a currently listed ticker set, or a peer group chosen today
  is not the historical cross-section. State the survivorship when a comparison uses one.
- When the point-in-time input cannot be reconstructed, say so and report the band as
  current-basis only. Do not present a full-sample band as if it were the price history a
  holder would have seen.

## Absent, Empty, And Unrecognized

These three outcomes are defined in `data-discipline.md`. In feed work they are usually the
same empty payload, so separate them before recording anything:

- An unregistered report or endpoint name is absent. The series may exist under another
  name, or not at all.
- A registered endpoint that returns zero rows for a period is empty for that period. That
  is a fact about the period, not about the company.
- An identifier the upstream cannot resolve is unrecognized. It is a wrong symbol, suffix,
  or case, not an empty market.

## Payload And Freshness

- Every fetch writes the envelope in `data-discipline.md`: `fetched_at`, the market's own
  time, `error`, `missing`, and `source`. A payload without them is not usable evidence.
- The provider quirks in this file belong beside the code that calls the endpoint, so the
  parser and the documented trap cannot drift apart.
- Freshness floors: a quote from the latest completed session is `Fresh` as a price
  cross-check until the next session opens; the last daily close is `Lagged` by one
  session; a monthly macro series is `Lagged` by design; a payload with no market time is
  `Undated`.
- Skill-specific TTLs stay in each skill's data references. These floors are the minimum,
  not a replacement.
