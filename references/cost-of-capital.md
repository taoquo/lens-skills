# Cost Of Capital

A discount rate is built, not chosen. Every reverse-DCF answer is a statement of the form
"the price requires X percent growth at a WACC of Y" and is only as good as Y. Requiring a
"WACC range" without a construction method lets any range pass, so this file defines the
components, the range, the business-model substitutions, and the checks that catch a rate that
cannot be defended.

Load this file whenever a DCF, reverse DCF, fair value range, implied-expectation solve, or
required-spread test carries a conclusion.

## Components

| Component | Input | Notes |
|---|---|---|
| Risk-free rate `Rf` | Government yield in the cash-flow currency, duration matched to the forecast | Use the local curve, not US Treasuries translated into another currency |
| Equity risk premium `ERP` | Implied ERP from the index earnings yield less `Rf`, or a published historical series | State the series, the date, and whether it is implied or historical. Do not mix the two inside one valuation |
| Beta `β` | Bottom-up: peer unlevered betas, 2-5 years, relevered at the target capital structure | A single regression beta is a cross-check, not the primary input |
| Country risk premium `CRP` | Sovereign spread or CDS less the base-country spread | Only for cash flows exposed to that country; do not double count with a local `Rf` |
| Size premium | Optional, small caps only | State the source; do not add it twice through beta and a size factor |
| Cost of debt `Rd` | Yield on the company's traded debt, or a peer yield adjusted for rating and tenor | Not the coupon on old debt, and not the bank prime rate |
| Tax rate `t` | Marginal rate for the interest shield; effective rate for the cash-flow build | Do not use a one-off effective rate |
| Capital structure | Market-value weights, at a target rather than today's spot if the company is deleveraging or releveraging | Book weights distort WACC |
| Leases and minorities | Add capitalized leases and minority interests to debt and to EV | Keeps WACC, EV, and EBITDA on one basis |

```text
Re   = Rf + β * ERP + CRP
WACC = E/V * Re + D/V * Rd * (1 - t)
```

`scripts/lens_calc.py` builds the three points. `wacc_build` takes the components with
their sources and the ERP family, and returns the low, base, and high WACC, the component
table, and the two rate sanity checks below. A component without a source, or an ERP
without a family, returns `not solvable` with no numbers; a component the user states is
`user-provided`, which is not a source, so a rate built only from user-stated components is
`not solvable` too. The functions take rates as
decimals: 0.09 is 9 percent.

## Building A Range

Produce three points, not one:

- **Low:** low beta, low ERP, and the bottom of the `Rf` range.
- **Base:** the central beta and ERP with `Rf` at the current level.
- **High:** high beta, high ERP, and the top of the `Rf` range.

The range is over the discount rate itself, so a higher WACC produces the lower, more
conservative valuation. Do not mix the two directions: a high `Rf` belongs to the high-WACC
point, not the low one.

State each component's source and date. A WACC without a component table is a guess and makes
the implied read `not solvable` under `implied-expectations.md`. Report how the solved variable
moves across the three points; if the conclusion flips, the conclusion is about the discount
rate, not the business.

## The Equity Risk Premium

Three families are in use, and they disagree:

- **Implied ERP:** index earnings yield minus the risk-free rate on the same basis as the test
  that uses it: the nominal `Rf` for a nominal WACC, the real 10-year yield for T2's
  rate-adjusted spread. Optionally adjusted for growth and payout. It moves with the market
  and is the natural link to the valuation layer.
- **Historical ERP:** a long-run realized excess return. Stable, but backward-looking.
- **Survey ERP:** practitioner expectations. Useful as a cross-check, weak as a primary input.

Use one family per valuation, name it, and state why. When the four-test read's rate-adjusted
test (T2) is used, its required spread should be anchored to the same ERP: for a no-growth
perpetuity, `earnings yield - Rf` approximates `beta * ERP`, the risk premium this equity is
paid, not the market ERP alone. If T2 uses one ERP and WACC another, the two tests are
answering different questions. The basis has to match as well as the family: T2's spread is
measured against the real 10-year yield, so its implied ERP is `earnings yield - real 10-year
yield`; an implied ERP measured against the nominal `Rf` overstates the required spread there
by roughly the breakeven inflation. `required_spread` computes `beta * ERP - g`, and
`breakeven_g` solves the growth at which the current earnings yield exactly covers it; both
take the same ERP as the WACC.

## Beta

- Build from a peer set that shares the business model, not from the ticker's own regression
  alone. A two-year weekly regression on a name that re-rated is a measure of the re-rating.
- Unlever peer betas at each peer's debt/equity, take the median, and relever at the target
  debt/equity.
- For a conglomerate, weight segment betas by segment value or profit, not by revenue alone.
- For a company with no traded history, use the peer set; do not default to 1.0 without saying
  so.

## Business Models

| Model | Discount rate |
|---|---|
| Stable compounder | WACC with a low beta and a terminal growth at or below long-run nominal GDP |
| Growth or platform | WACC, but test the terminal assumption against the growth share of EV; if terminal value exceeds 70 percent, the terminal assumption is the valuation |
| Cyclical | WACC applied to mid-cycle earnings, not to a peak or trough year |
| Bank or broker | Cost of equity only. WACC is not meaningful for a deposit-funded balance sheet. `Re = Rf + β * ERP + CRP`, applied to sustainable ROE |
| Insurer | Cost of equity, applied to embedded value or a dividend-discount build |
| REIT or property | Property cap rate plus a spread for leverage and quality; cross-check with cost of equity |
| Regulated utility | Allowed return on the regulated asset base; WACC as a cross-check on the allowed return |
| Pre-profit | Venture-style required return by stage. A WACC built on a beta is not meaningful |

## Sanity Checks

Run these before using the rate:

- Terminal growth does not exceed the risk-free rate in the same currency.
- Terminal reinvestment is consistent: `reinvestment rate = g / ROIC`, with terminal ROIC at or
  above WACC and no perpetual excess return without a moat.
- WACC exceeds the after-tax cost of debt and sits below the cost of equity. `wacc_build`
  reports both as checks; a failed check is a warning, not a rate to use.
- A forward DCF and a reverse DCF on the same inputs reconcile. If they do not, one assumption
  is unstated.
- The implied ROIC in the base case is achievable against the company's own history and the
  industry distribution.
- A ±100bp WACC change does not turn a `priced for perfection` read into an `undemanding` one
  without an explanation.

## Failure Boundaries

| Condition | Required handling |
|---|---|
| ERP is guessed or unstated | The implied read is `not solvable`; directional language only |
| Beta comes from an unrelated business or a single noisy regression | Rebuild bottom-up; if impossible, widen the range and bound conviction at `medium` |
| Book-value or spot capital structure | Use market values and a stated target; note the change |
| Leases or minorities omitted | The EV bridge and WACC are inconsistent; rebuild |
| Country risk double counted | Use either a local `Rf` plus `CRP`, or a base `Rf` plus the full country spread, never both |
| Global WACC applied to emerging-market cash flows | Build in the cash-flow currency, or convert the cash flows and say so |
| Terminal growth above nominal GDP | Reject the assumption; it implies the company becomes the economy |

## Output

When a discount rate is used, state:

- The three-point WACC with every component, its source, and its date.
- The ERP family used, and whether T2's required spread uses the same one.
- The beta construction: peer set, window, unlever/relever.
- The terminal assumption and the reinvestment consistency check.
- The sensitivity of the solved variable or fair value to a ±100bp WACC change.
- The conviction bound: a partly estimated component bounds conviction at `medium`; a guessed
  one makes the read `not solvable`.
