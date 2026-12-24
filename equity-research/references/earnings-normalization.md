# Earnings Normalization

A multiple is only as good as the earnings under it, and reported TTM earnings are an input,
not a valuation base. Peak-cycle profit, a one-off gain, or an add-back that never reverses
turns the same price into a different multiple. Normalize the denominator before any test that
carries a conclusion.

This file is the construction step behind `valuation-read.md`. The quality screens in
`../../references/earnings-quality-screens.md` say whether the reported figures can be relied
on; this file rebuilds a sustainable base from them.

The arithmetic is in `scripts/lens_calc.py`: `ttm_bridge` applies a line only when all three
tests pass, enforces the materiality threshold, and returns the bridge with the denominator
grade.

## When To Normalize

Always, before T1-T3 of the four-test read, any DCF, or any cheap-or-expensive statement.
Normalization is mandatory, not optional, when:

- The company is cyclical, commodity-linked, or at a margin peak or trough.
- Reported profit contains a material one-off gain or loss, or an add-back that recurs.
- SBC, capitalized development, or acquisition amortization is large relative to earnings.
- The company has made a material acquisition, divestiture, or accounting change inside the
  comparison window.
- The share count or capital structure changed materially.

If the inputs for a bridge are unavailable, do not fall back silently to reported TTM. Mark the
denominator `Unverified` and apply the caps in `valuation-read.md`.

## The Three Tests For Any Adjustment

An item may be removed from, or added back to, reported earnings only when all three hold:

1. **Non-recurring.** It will not repeat at a similar scale in the next cycle.
2. **Non-cash, or cash that is not a cost of the business.** A charge that consumed cash to
   maintain the business is a cost, whatever its label.
3. **Not a maintenance cost.** Capitalized development, replacement capex, and routine
   restructuring fail this test even when they are non-cash in the period.

An item that fails any test stays in normalized earnings. A company that "adjusts" SBC,
restructuring, or capitalized development every year is not reporting one-offs; it is reporting
its cost base in instalments. Name that pattern in the bridge.

## Reported-To-Normalized Bridge

Build the bridge line by line and show every item that moves normalized earnings by more than a
stated materiality threshold, usually 5 percent of reported net income.

| Line | Treatment | Reason |
|---|---|---|
| Net income attributable to parent | Starting point, reported basis | The PE denominator is attributable profit, not total net income |
| SBC | Leave it in reported profit; do not add it back and do not deduct it again | It is compensation, paid in dilution, and reported profit already carries it as an expense. A reported-basis figure that adds it back is a sensitivity beside the bridge, never a line in it |
| Acquired-intangible amortization | Show both with and without; use the without figure only when the acquired asset still earns its cost of capital | The charge is non-cash, but the capital it amortizes was real. Do not remove it by default |
| Restructuring and impairment | Remove only the non-recurring portion; keep a routine run-rate | Serial restructuring is an operating cost |
| Capitalized development or software | Treat only the excess over a maintenance level as an investment and amortize it: where the company expenses development, add back the excess and deduct its amortization; where it capitalizes, deduct the excess capitalized in the period and add back the amortization of that excess | Capitalization raises current profit and lowers future profit; the add-back is never permanent |
| Lease expense | Capitalize the lease; move rent into depreciation and interest, and add the liability to debt | Keeps EV/EBITDA and WACC consistent with the balance sheet |
| Equity-method income | Exclude from operating earnings; value the investment separately or include it in the EV bridge | It is a return on an asset, not operating profit |
| One-off tax items, settlements, insurance recoveries | Remove; normalize the tax rate on normalized pretax profit | Otherwise the effective rate is not repeatable |
| Minority interests | Use attributable profit for PE; add minorities to EV for EV-based multiples | Mixing the two misstates both |
| Share count | Diluted, treasury-stock method; treat SBC as a cost, not as free dilution | Options and RSUs are a claim on the same earnings |

Rules:

- Use one convention for the current multiple and the comparison series. Do not compare a
  normalized current PE with a reported historical band without saying so.
- State the materiality threshold and every item above it.
- Never net an add-back against a cost without showing both lines.
- When a bridge line would add back an excess whose matching amortization the filing does not
  disclose, the line cannot be built: do not add back the excess gross. The denominator is then
  `Unverified`, the read is `not solvable`, and the missing line is named. A company that
  expenses its development proposes no such line, so this does not make its denominator
  `Unverified`.

## Cyclicals: Normalized Earnings From The Cycle

For a cyclical, TTM earnings are a point on the cycle, not a base. Build a range instead of a
single number:

1. Take 7-10 years of revenue, operating margin, and capacity utilization, covering at least one
   full cycle.
2. Identify mid-cycle margin: the median through the window, or the margin at mid-cycle
   utilization if utilization data is available. Do not use the average of a window that starts
   or ends at an extreme.
3. Normalize volume to mid-cycle capacity, not the current run-rate.
4. Normalize price to a mid-cycle spread over the marginal cost of the industry, not the spot
   price.
5. Recompute D&A and maintenance capex at the normalized asset base; working capital at the
   normalized revenue.
6. Output normalized EPS and EBITDA as low / base / high, and mark whether the current point is
   above or below mid-cycle.

For a commodity producer, the same logic runs through the long-run price the market implies.
Compare it with the cost curve and the prior cycle range, not with the current spot.

## Business Models That Do Not Normalize EPS

| Model | Normalize instead |
|---|---|
| Bank or broker | Sustainable ROE and normalized credit cost; P/B against that ROE. EPS is an output, not a base |
| Insurer | Normalized combined ratio, normalized investment yield, and new business value |
| REIT or property | AFFO or FFO, normalizing occupancy, rent reversion, and capex |
| Regulated utility | Regulated asset base and allowed return; normalize weather and one-off tariff items |
| Pre-profit growth | Unit economics and steady-state margin; there is no EPS to normalize |
| Explorers and pre-revenue biotech | Cash runway and probability-adjusted asset value |

## Denominator Quality

Assign one grade and carry it into the output:

| Grade | Meaning | Effect |
|---|---|---|
| `Clean` | Normalized base is built from filings, the bridge is complete, and no item above the threshold is unexplained | None beyond input tiers |
| `Watch` | The bridge is built but a material add-back is judgmental, or one input is estimated | Bound conviction at `medium`; the valuation read is at best `reasonable`; state the bridge summary and the normalized multiple |
| `Unverified` | The bridge cannot be built, an input is unavailable, a test was not assessed, a material item has no source, or the denominator is at a cycle peak or trough with no mid-cycle estimate | T1-T3 do not use TTM; valuation evidence is `gap`; the read is `not solvable`; neither cheap nor expensive is used |

## Using It In The Four-Test Read

- **T1 own history.** If the historical series is reported and the current base is normalized,
  compute both bands and show the gap. Do not mix the two series silently. If the gap is large,
  the reported band is a description of accounting history, not a valuation signal.
- **T2 rate-adjusted.** Use normalized earnings for the earnings yield. State which base was
  used; a spread on peak earnings is as misleading as the PE.
- **T3 implied requirement.** Solve on normalized NOPAT or normalized earnings, and say which.
  A reverse DCF on peak earnings understates the growth the price requires; on trough
  earnings it overstates it.
- **Gate.** The word cheap requires a `Clean` or `Watch` denominator whose base is not at a
  cycle peak; the word expensive requires one whose base is not at a cycle trough. With
  `Unverified`, the permitted descriptions are a low multiple on unverified or peak-cycle
  earnings and a high multiple on unverified or trough-cycle earnings, and T1-T3 do not use
  TTM.

## Worked Arithmetic

An illustration, not a live data point:

```text
Reported net income attributable      100
Less one-off asset gain               -15
Less excess development capitalised    -5
Add back amortisation of that excess   +1
Stock-based compensation                0
Normalized net income                  81
Shares (diluted)                       10
Reported EPS                         10.0
Normalized EPS                        8.1
Price                                 200
Reported PE                          20.0x
Normalized PE                        24.7x
```

Reported profit carries the one-off gain, the 5 of development capitalised above the
maintenance level, and 1 of amortisation of the excess capitalised in earlier periods.
Stock-based compensation is already an expense in reported profit: it is a recurring cost of
the business, so it is neither deducted again nor added back. A reported-basis sensitivity
that adds back SBC is shown beside the bridge, never inside it.

The 4.7-turn difference in the multiple is the size of the valuation error hidden in a
reported-basis PE. Verify each line against the filing before using the method.

## Failure Boundaries

| Condition | Required handling |
|---|---|
| Normalized earnings at or below zero | PE is undefined. Use EV/EBITDA, FCF yield, or the business-model method; do not report a negative PE |
| Bridge inputs unavailable | Denominator `Unverified`; no cheap or expensive read; valuation evidence `gap` |
| Business model changed inside the window | Build the base from segment economics or a post-change period; do not carry the old margin |
| Serial add-backs | Treat the run-rate as a cost, state the pattern, and cap the quality read |
| Peak-cycle or trough-cycle earnings without a mid-cycle estimate | Denominator `Unverified`; do not use TTM for T1-T3; set valuation evidence to `gap`; the read is `not solvable` |
| Normalization and the reported series disagree materially | Show both, explain the gap, and use the conservative base for the read |

## Output

When normalization is used, state:

- The bridge table, with every item above the materiality threshold and its three tests.
- Normalized EPS or EBITDA as a range, and the period and cycle position it represents.
- The denominator grade: `Clean`, `Watch`, or `Unverified`.
- For a cyclical, the mid-cycle assumptions: window, margin, utilization, and price spread.
- Which test used which base, and the conviction bound the grade imposes.
