# Market Regime Data Sources

Use this file to choose sources and proxies. Prefer official or primary publisher data. Note data dates and lag.

## Indicator Sources

One row per indicator in `indicator-definitions.md`. A `feed_id` is a registry row in
`../../references/market-data-feeds.md`; a `candidate`, `manual`, or `disabled` feed does not
make an indicator available, it only says whether a script can fetch it. An indicator with no
registry feed is read from the named publisher, with its locator and date. An indicator that
is not reached in the run is `Unavailable`: it is not scored, it is never read as a bullish or
bearish signal, and the axis is judged on the indicators that are. An axis with fewer than two
valid indicators has no read.

### Liquidity

| Indicator | Source | Registry | Default when not reached |
|---|---|---|---|
| Fed Net Liquidity | Fed H.4.1 for the balance sheet, the Treasury Daily Treasury Statement for the TGA, the New York Fed for ON RRP | `fred-series` (`WALCL`, `RRPONTSYD`); the TGA has no registry feed | `Unavailable` |
| SOFR vs Fed Funds | New York Fed SOFR; the FOMC statement for the target range | `fred-series` (`SOFR`); the target range is a record a person reads | `Unavailable` |
| MOVE Index | ICE BofA MOVE | none | `Unavailable` |
| Yen Carry Trade | USDJPY spot, the US 2-year Treasury yield, the Japan 2-year government bond yield, BOJ releases | `treasury-nominal-yield` for the US leg; the other legs have no registry feed | `Unavailable` |
| USD/CNH | The offshore rate from its publisher | none; `DEXCHUS` is the onshore CNY rate and is not a substitute | `Unavailable` |
| HIBOR / HKD Liquidity | HKMA | `hkma-api` for HIBOR, the base rate, and Exchange Fund Note yields; the aggregate balance and USDHKD have no registry feed | `Unavailable` |
| China Policy Liquidity | PBOC and NBS releases | `vendor-eastmoney-macro` for the macro series (Tier 3, disabled); the policy releases are records a person reads | `Unavailable` |
| IG Credit Spread | ICE BofA US corporate OAS | `fred-series` (`BAMLC0A0CM`) | `Unavailable` |
| HY Credit Spread | ICE BofA US high-yield OAS | `fred-series` (`BAMLH0A0HYM2`); the CCC minus BB gap has no registry feed | `Unavailable` |
| Real Yield | The US Treasury real par yield curve | `treasury-real-yield`, `fred-series` (`DFII10`) | `Unavailable`; a nominal yield minus a spot CPI print is not a real rate |
| Breakeven Inflation | Nominal minus real yield at the same maturity | `fred-series` (`T10YIE`) for the 10-year; 5-year and 5y5y have no registry feed | `Unavailable` |
| Cross-Currency Basis | The publisher's basis index | none | `Unavailable` |
| Term premium | None: outside the indicator set, with no decomposition method or series registered | none | Not scored |

### Sentiment And Positioning

| Indicator | Source | Registry | Default when not reached |
|---|---|---|---|
| NAAIM Exposure | NAAIM weekly release | none | `Unavailable` |
| Institutional Allocation | State Street investor confidence, BofA fund manager survey | none | `Unavailable` |
| Retail Net Buying | JPMorgan or Vanda Research (Tier 3); media summaries (Tier 3) | none | `Unavailable` |
| Index PE(TTM) | Index-provider factsheets and data pages, or a vendor terminal that carries a cap-weighted trailing PE with a date | none | `Unavailable`; not scored |
| Hedge Fund Leverage | Goldman Sachs or Morgan Stanley prime-brokerage summaries (Tier 3) | none | `Unavailable` |
| Market Breadth | Exchange or index-provider advance/decline and percent-above-moving-average series | none | `Unavailable` |
| Put/Call And Volatility Curve | CBOE | `cboe-vix-history`, `fred-series` (`VIXCLS`) for the VIX level; the term structure and put/call ratios have no registry feed | `Unavailable` |

Index PE(TTM) has no registry feed. The candidates are the six index providers' own
factsheets and data pages (S&P Dow Jones Indices, STOXX, JPX, MSCI, China Securities Index,
Hang Seng Indexes) and a vendor terminal that carries a cap-weighted trailing PE with a date.
Until a dated series is registered the indicator is `Unavailable` and is not scored. A
vendor-computed index PE is Tier 3: it is context, never the sole basis for a regime call, and
a vendor's single window percentile is descriptive only. The 10-year percentile is rebuilt
date by date from the raw series, per the `Window percentile read as a rolling series` trap in
`../../references/market-data-feeds.md`.

## Global / US Liquidity

- Fed total assets: Federal Reserve H.4.1 release or FRED series.
- Treasury General Account: US Treasury Daily Treasury Statement.
- ON RRP: New York Fed overnight reverse repo operation data.
- SOFR: New York Fed SOFR publication.
- Fed Funds range: Federal Reserve FOMC target range.
- MOVE Index: ICE/BofA MOVE data where available; otherwise TradingView or reputable market data/news.
- US-Japan carry: USDJPY spot, US 2Y Treasury yield, Japan 2Y government bond yield, BOJ policy releases.

## US Sentiment / Positioning

- NAAIM Exposure Index: NAAIM official publication.
- Institutional allocation: State Street investor confidence/allocation data, BofA fund manager survey, or other clearly labeled survey sources.
- Retail flows: JPMorgan or Vanda Research reports if available (Tier 3); otherwise labeled media summaries (Tier 3).
- Index PE(TTM), trailing and cap-weighted: no dated source is registered yet, so the indicator is `Unavailable` until one is; see `Indicator Sources` for the candidates and the cap.
- Hedge fund leverage: Goldman Sachs or Morgan Stanley prime brokerage summaries (Tier 3); if unavailable, label as stale or unavailable.

## Hong Kong And China Proxies

- Southbound and northbound Stock Connect flows: HKEX, SSE, SZSE, or financial data platforms that mirror exchange data.
- HKD liquidity: HKMA aggregate balance, HIBOR, USDHKD, Exchange Fund data.
- China liquidity/policy: PBOC open market operations, MLF/LPR, RRR changes, credit aggregates, NBS macro releases.
- A-share sentiment: margin financing balance, turnover, new account activity where available, valuation percentile, ETF flows.
- HK sentiment: Hang Seng / Hang Seng Tech valuation, short-selling turnover, southbound concentration, buyback activity.

## Crypto Risk Proxy

- BTC/ETH prices and volume: CoinGecko, CoinMarketCap, TradingView.
- Funding and leverage: CoinGlass, Binance/OKX data.
- ETF flows: Farside, SoSoValue, issuer reports, Bloomberg summaries.

## Fallback Rules

- If a real-time value is unavailable, use the most recent known value and date it clearly.
- If a private survey is paywalled, use a reputable public summary and mark it as secondary.
- Do not interpolate missing values unless the method is stated.
- Do not convert a missing indicator into a bullish or bearish signal; mark it unavailable and lower conviction.

## Freshness TTL

Use these maximum ages for current-regime analysis:

| Data type | Freshness target | If stale |
|---|---|---|
| SOFR, ON RRP, TGA, USDJPY, major FX | Latest published business day | Mark lag; avoid intraday stress claims |
| Fed balance sheet | Latest weekly H.4.1 release | State release date and weekly nature |
| MOVE, VIX, index price, rates | Latest trading day | Mark non-real-time if older |
| NAAIM | Latest weekly release | Do not call it "today's positioning" |
| Institutional allocation / fund manager surveys | Latest survey period | Label survey lag and lower conviction |
| Retail flows | Latest available report, ideally within 1 week | Mark if based on media summary |
| Hedge fund leverage | Latest prime brokerage report | Treat as unavailable if no date is found |
| HK/A-share flows, margin financing, HIBOR | Latest trading day or official release day | Mark stale before making tactical calls |
| China policy liquidity and macro releases | Latest official release | State reporting period and next release risk |

## Cross-Check Rules

- Regime conclusion: at least 2 valid indicators per axis, dated and sourced. A single-axis scan needs the same minimum on its own axis.
- Regional market conclusion: include at least one global liquidity signal and one local proxy.
- If indicators conflict, keep the regime read at lower conviction and name the tie-breaker to monitor.
