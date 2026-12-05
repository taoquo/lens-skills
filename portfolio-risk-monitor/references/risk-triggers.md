# Risk Triggers

Use this file to identify drawdown scenarios and monitoring variables. Apply `../../references/scoring-standard.md` for red-flag and conviction discipline.

## Risk Driver Types

| Risk Driver | Typical Evidence |
|---|---|
| Valuation | Multiple expansion, low earnings yield, rate sensitivity, high expectations |
| Earnings | Margin pressure, guidance cuts, negative revisions, customer weakness |
| Policy | Regulation, export control, antitrust, reimbursement, subsidy rollback |
| FX / rates | USD strength, CNH pressure, funding cost, duration sensitivity |
| Liquidity | Market regime stress, widening spreads, low float, forced selling |
| Crowding | High ownership overlap, momentum unwind, short squeeze risk, retail chase |
| Balance sheet | Refinancing wall, leverage, working capital stress, dilution |
| Governance | Related-party issues, pledges, insider selling, disclosure quality |
| Correlation | Same customer, supplier, commodity, geography, or factor exposure |
| Stress correlation | Funding, policy, or risk-off shocks that make normally separate holdings move together |

These ten names are the risk-driver vocabulary for this skill: the gate in `SKILL.md` and the shock driver of a scenario use the same list.

## Drawdown Scenario Table

This is the only drawdown / stress table in the skill; `SKILL.md` repeats it verbatim.

| Scenario | Affected Names | Transmission Channel | Leading Indicator | Severity | Conviction |
|---|---|---|---|---|---|

Severity is qualitative: low, medium, high. Conviction depends on data quality and freshness.

State the expected correlation behavior in `Transmission Channel` or `Leading Indicator` when stress could make hidden overlap dominate stock-specific drivers.

## Trigger Examples

- Valuation: multiple expands while revisions flatten.
- Earnings: revenue beats but margins or cash conversion deteriorate.
- Policy: official rule changes eligible market, pricing, or compliance cost.
- FX / rates: currency move pressures revenue translation or funding cost.
- Liquidity: risk regime shifts from supportive to fragile.
- Crowding: high-beta names fall together despite company-specific news being unchanged.
- Balance sheet: refinancing terms worsen or dilution risk rises.

## Conditions That Strengthen Or Weaken The Risk Thesis

The counts and levels here are lens defaults, `estimated`, and pending review.

The portfolio-level risk thesis is strengthened when any of these holds:

- Two or more holdings in one cluster miss or cut guidance in the same reporting season.
- Where dated return history exists, the realized 20-day correlation between two holdings in one cluster rises above 0.7 while the market is flat or lower.
- The cluster's share of the portfolio rises above the cluster-share threshold in `exposure-framework.md` because price moved, not because the thesis improved.
- A cluster name's daily traded volume falls below half its own 90-day median while its price falls.

It is weakened when any of these holds:

- The measured cluster share falls below the threshold after a documented change in holdings, not a price move.
- Deeper review shows the names' drivers differ, with a dated source for each driver.
- An offsetting catalyst or hedge is dated, sourced, and does not share the cluster's driver.
- Dated return history shows the stress-period correlation between the names stays below the level the qualitative read assumed.

A strengthened condition is a reason to tighten a bound and name the driver. It is not a transaction instruction.
