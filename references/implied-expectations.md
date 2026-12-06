# Implied Expectations

Forward valuation answers "what is it worth" and produces a number whose precision
far exceeds the precision of its inputs. Reverse valuation answers "what does this
price require" and produces a claim that can be checked against history. The second
question is the one a research process can actually resolve, because the market
price is the one input that is never wrong about itself.

Use this file whenever a valuation carries a conclusion. Grade every input with
`data-discipline.md`, and test every solved number against `base-rates.md`.

The arithmetic is in `scripts/lens_calc.py`: `reverse_dcf` for the NOPAT solve and the
growth value share, `value_driver_pe` for the identity and its feasibility, `g_bounds`
for the growth cap, and `t2_t3_consistency` for the cross-check against the rate-adjusted
test. The functions take rates as decimals: 0.09 is 9 percent.

## Why Reverse The Question

- A forward DCF hides its conclusion inside WACC and terminal growth, where a 100bp change moves fair value more than any operating assumption. That makes it unfalsifiable.
- A reverse DCF fixes what is observable, accepts the market price, and solves for the operating assumption. The output is a statement about the world, not about the model.
- A solved assumption can be compared with the company own record and with the industry distribution. A fair value cannot.
- The same discipline works on multiples. A multiple is already an implied statement; it just has not been read out loud.

## Growth Value Share

Run this first. It needs no iteration, no forecast period, and no terminal
assumption, so it is the hardest step to manipulate.

```text
No-growth EV   = current NOPAT / WACC
Growth value   = current EV - no-growth EV
Growth share   = growth value / current EV
```

Build the EV bridge explicitly: market cap, plus net debt, plus lease liabilities,
plus minorities and preferred, less investments carried at equity and other
non-operating assets. State each line, because an EV assembled silently is the most
common source of a wrong implied number. `reverse_dcf` returns the no-growth EV, the
growth value, and the growth share with the solve, so the three rows come from one run
at each WACC point.

| Growth share of EV | What the price requires |
|---:|---|
| Below 30 percent | Most of the value is in cash flow that already exists |
| 30 to 60 percent | A normal growth company; the forecast matters but does not carry everything |
| 60 to 80 percent | The thesis is the growth path, not the current business |
| Above 80 percent | Current earnings are almost irrelevant to the price. Treat the valuation itself as a risk factor |

Report the WACC used and re-run at the ends of a defensible WACC range. A growth
share quoted without its discount rate is not a finding.

## Reverse DCF Procedure

1. Fix the observables: current revenue, current NOPAT margin, tax rate, diluted share count, and the EV bridge above.
2. Fix a WACC range rather than a point. State how the range was built and never present a single WACC as known.
3. Fix the terminal assumption to something defensible: terminal growth at or below long-run nominal GDP, or an exit multiple justified by a mature peer, with terminal reinvestment `g / ROIC` at or below 100 percent of NOPAT.
4. Solve for one variable and one only: implied revenue CAGR over the forecast period, implied steady-state operating margin, or implied ROIC on incremental capital. Solving for two at once produces a curve, not a finding. `reverse_dcf` solves the NOPAT CAGR for a fixed reinvestment rate, WACC, and terminal assumption, on normalized NOPAT per `../equity-research/references/earnings-normalization.md`.
5. Translate the solved variable into an absolute quantity: revenue in currency units in the terminal year, unit volume, subscriber count, capacity, or implied market share. Absolutes are falsifiable; percentages hide impossibility.
6. Test the absolute against `base-rates.md`: how often has this company, or any company in this industry, achieved it. Record it in the base-rate table; a history comparison without that table carries no number and bounds conviction at `medium`.

### The Implied Read Block

T3 reports six rows and no fewer.

| Row | What it states | When it is missing |
|---|---|---|
| Growth value share | Growth value / EV at the base WACC, and at the low and high points | The read is `not solvable` |
| EV bridge | Market cap, net debt, lease liabilities, minorities and preferred, less equity-method investments and other non-operating assets | The read is `not solvable` |
| Terminal assumption | Terminal growth, terminal ROIC, and why they are defensible | The read is `not solvable` |
| Reinvestment rate | The forecast reinvestment rate, terminal `g / ROIC`, and whether `g` is at or below `reinvestment rate * ROIIC` | Conviction is bounded at `medium` |
| Absolute quantity | Terminal-year revenue, NOPAT, units, subscribers, capacity, or implied market share | The read is `not solvable` |
| Base-rate check | The `base-rates.md` table row for the absolute quantity or the growth rate | Conviction is bounded at `medium` |

The base is normalized NOPAT. A solve on reported earnings is not a T3 result, and a WACC
without its component table makes the read `not solvable`, per `cost-of-capital.md`.

The value-driver identity keeps the solved numbers internally consistent:

```text
P/E = (1 - g / ROIC) / (r - g)
g   = (P/E * r - 1) / (P/E - 1 / ROIC)
```

Two companies on the same P/E imply very different growth when their ROIC differs.
At r = 9 percent, a 30x P/E implies roughly 7.3 percent perpetual growth at 15
percent ROIC. At 8 percent ROIC the identity cannot support 30x at all: its root is
9.7 percent, above r, and when ROIC is at or below r the highest P/E it supports at
any non-negative growth below r is 1/r, or 11.1x. A business that earns less than its
cost of capital cannot grow its way to a 30x multiple. Say that the model does not fit
rather than quoting the root.

The identity is feasible only when `g < r` and `g` is at or below
`reinvestment rate * ROIIC`. `value_driver_pe` returns `not solvable` when either
fails, and reports the highest defensible multiple `1 / r` when ROIC is at or below `r`.

## Multiples As Implied Statements

| Multiple | Solve for | Sanity check |
|---|---|---|
| P/E | Implied perpetual growth at a stated r and ROIC | The company own multi-year growth record, and the industry distribution |
| EV/Sales | Implied steady-state EBIT margin, as EV/Sales divided by a mature EV/EBIT | The best margin any company in this industry has sustained |
| EV/EBITDA | Implied maintenance capex and reinvestment burden | Historical capex to sales, and whether EBITDA converts to FCF |
| P/B | Implied sustainable ROE from `P/B = (ROE - g) / (r - g)`, so `ROE = P/B * (r - g) + g` | The ROE range through a full cycle, and the capital constraint |
| FCF yield | Implied growth needed to match the cost of equity | Whether current FCF is depressed or inflated by working capital or capex timing |

An EV/Sales of 12x checked against a mature EV/EBIT of 15x implies an 80 percent
steady-state EBIT margin. No commentary about growth is needed once that number is
on the page. This is the fastest way to turn a relative-valuation argument into a
testable one.

A P/B of 1.5 at a 10 percent cost of equity implies a 15 percent sustainable ROE only
with no growth. At 4 percent perpetual growth it implies 13 percent. `P/B times cost of
equity` is the no-growth case, not a general shortcut.

## Implied Variable By Business Type

A reverse DCF is not always the right instrument. Solve for what the business model
actually prices.

| Business type | Solve for | Check against |
|---|---|---|
| Bank or broker | Implied sustainable ROE from P/B, cost of equity, and growth | Through-cycle ROE, capital requirement, credit cost normalization |
| Insurer | Implied new business value growth from P/EV | Prior NBV growth, distribution capacity, product mix shift |
| REIT or property | Implied cap rate from price versus NOI | Transaction cap rates, the spread over financing cost |
| Regulated utility | Implied premium or discount to regulated asset base | Allowed return, next tariff reset, capex funding path |
| Cyclical or commodity | Implied mid-cycle EBITDA or long-run commodity price | Prior cycle range, marginal cost of the industry, forward curve |
| Pre-profit platform | Implied steady-state margin at scale | Best-in-class peer margin, and whether the cost base is structurally different |
| Pre-revenue biotech | Implied probability of approval times peak sales | Phase-specific approval base rates, analogue launch curves |

## Margin Of Safety Restated

A margin of safety expressed as a discount to a computed fair value inherits every
weakness of that computation. Express it as the distance between the implied
assumption and the historical record instead.

| Read | Condition | Effect on the label |
|---|---|---|
| Undemanding expectations | The implied assumption sits below the company own historical rate and below the industry median | Can support `add-candidate` if the quality and evidence gates also pass |
| Reasonable expectations | The implied assumption sits inside the historical distribution | Supports `hold`; not sufficient for `add-candidate` on valuation alone |
| Demanding expectations | The implied assumption requires close to the best outcome the company or industry has achieved | No `add-candidate` on valuation. State what must be true |
| Priced for perfection | The implied assumption exceeds any comparable precedent, or implies share above the industry ceiling | Red flag under `scoring-standard.md`; CC-11: valuation cannot support `add-candidate` |
| Not solvable | Inputs are missing, cash flow is structurally negative, or the model does not fit the business | Directional language only. Do not present a range as a valuation |

## One Test Of Four

The implied read is one test, not the answer to whether a valuation is high or low. It holds
the discount rate fixed, so it cannot see that the whole market re-rated or that the real
yield moved. When the question is high or low, pair it with the own-history band, the
rate-adjusted earnings yield, and the cross-sectional test in the equity-research valuation
framework, report the four rows separately, and let the most conservative test bind. A single
implied read with no rate or peer test is a statement about required growth, not about the
valuation level.

## Reconciling T2 And T3

The rate-adjusted test (T2) and the implied requirement (T3) solve for growth on
different bases. Put them on one basis before comparing them.

| Item | T2 | T3 | Reconciliation |
|---|---|---|---|
| Inflation basis | Real: the real 10-year yield against real growth in EPS | Nominal: a nominal WACC against nominal NOPAT growth | Convert the nominal rate to real with a stated expected inflation: `real = (1 + nominal) / (1 + inflation) - 1` |
| Earnings base | EPS, an equity measure | NOPAT, an enterprise measure | Comparable only when leverage and the tax rate are stable; otherwise state the bridge and do not compare the two rates |
| Tax rate | Embedded in EPS | The marginal rate used in NOPAT | State the rate; a one-off effective rate makes the two bases inconsistent |
| Currency | The cash-flow currency's real curve | The cash-flow currency's WACC | The same currency in both, or state the FX rate and its date |

`t2_t3_consistency` runs the cross-check. It converts both growth rates to a real basis
when the inflation is given, requires the same named ERP family in both tests, and raises
an alert when the two differ by more than one percentage point. A difference that large
is a finding: the earnings base, the leverage, or the reinvestment assumption is
inconsistent between the two tests. The two numbers are not comparable when the ERP
families differ, when one is real and the other nominal with no inflation stated, or when
EPS growth is compared with NOPAT growth without stable leverage and tax.

## Boundaries

- Never present the solved variable as a forecast. It is what the price requires, not what is expected.
- Never state an implied growth without its upper bound: `g` at or below `reinvestment rate * ROIIC`, and for a perpetuity at or below long-run real GDP growth.
- Never quote an implied number without its WACC or discount-rate range and its terminal assumption. Change either and the implied number changes.
- Do not output a single point target price. A reverse DCF produces a threshold for belief, not a target.
- If the implied share of an end market exceeds the plausible ceiling, say the valuation is internally inconsistent rather than adjusting the market size to fit.
- This is valuation testing for research. It is not a price target service, a position size, or a transaction instruction.

