# Portfolio Data Inputs

Use this file to normalize a portfolio or watchlist before risk review.

## Minimum Inputs

Required:

- Names or tickers.
- Market or listing venue when ambiguous.
- Current date and requested time horizon.

Useful but optional:

- Weights or position sizes.
- The `portfolio_date` the holdings and weights describe.
- Direction of each position: long, short, or a hedge leg.
- Cost basis and holding period.
- User's thesis tag for each name.
- Currency, sector, geography, and account-level constraints.
- For positions in more than one currency, the `fx_rate` and `fx_date` used to state every weight and value in one currency.
- Dated return history for each name: a daily or weekly total-return series over a stated window, with its source and `as_of`. The stress-correlation and drawdown-contribution checks need it.
- The upstream research label for each name, when the research state card carries one. Where there is none, the label is `Unavailable`.

Do not infer personal risk tolerance, net worth, liquidity needs, tax situation, or exact position sizing unless the user provides it.

## Normalized Table

Use this table when inputs are messy:

| Name | Ticker | Market | Sector | Currency | Direction | Weight | Portfolio Date | FX Rate | FX Date | Source | Data Date | Notes |
|---|---|---|---|---|---|---:|---|---:|---|---|---|---|

`Portfolio Date` is the date the holdings and weights describe, recorded separately from the market `as_of` of the prices in `Data Date`. `Direction` is long, short, or a hedge leg, and it is what the direction check in `exposure-framework.md` reads. `FX Rate` and `FX Date` are `Unavailable` when no dated rate can be sourced; never convert silently.

If weights are missing, state: "Equal-weight watchlist assumption; this is not a true portfolio allocation review."

## Data Freshness

| Data type | Freshness target | If stale |
|---|---|---|
| Position weights | The `portfolio_date` the user states | Mark `Stale` when the weights are older than the `portfolio_date` |
| Prices and market cap | Latest trading day for price-sensitive conclusions | Degrade `candidate-review` to `watchlist-priority`; avoid precise levels |
| Sector/geography/currency | Latest company profile or filing | Use as structural data with date |
| Valuation multiples | Latest available snapshot, ideally within 7 trading days | Label as estimate |
| Earnings/filings | Latest official reporting period | State period clearly |
| Flows, short interest, liquidity | Latest official or reputable release | Mark lag and lower tactical conviction |
| Return history | A dated series with its own `as_of` | Qualitative stress correlation only; omit the quant snapshot |
| FX rates | A dated rate from an official source | Record `Unavailable` and do not convert |

## Source Rules

- User-provided weights override inferred weights.
- Official company and exchange data override financial platforms.
- For an issuer listed in more than one venue, such as an ADR, an H-share, and an A-share of the same issuer, merge the rows into one economic exposure: use the primary listing's price and the issuer's total shares outstanding, sum the user's weights across the venues, and flag the duplicate rows in the `Notes` column. State the conversion ratio when the ADR does not represent one ordinary share. Never count the same economic exposure twice, and never net one venue against another.
- An FX rate needs a dated source: a `DEX*` series from `fred-series` in `../../references/market-data-feeds.md`, or the central bank's own reference rate, recorded with its date. A cross rate is built from two series on the same date. A user-supplied rate is a claim to verify, not evidence. When no dated rate can be sourced in this run, record `fx_rate` and `fx_date` as `Unavailable`, do not convert, and state the effect on the read.
- Dated return history comes from `price-*`, from `vendor-eastmoney-kline` or `vendor-tencent-kline` (Tier 3, disabled; the registered endpoints return the unadjusted series, so a return computed across a split is restated for it), or from a user-supplied file that carries its source and `as_of`. A vendor series supports the stress-correlation and drawdown-contribution checks and no decisive claim on its own. With no dated series, those checks are qualitative.
- For ETFs or funds, use holdings if available; otherwise classify as fund exposure and mark lower granularity.
- For private or unlisted assets, include only if the user provides enough information and label as out-of-scope for market data.
