# Regional Market Guide

Use this file when analyzing non-US stocks or when market-specific rules affect the thesis.

A run that cannot ask records the region and the currency as not stated, carries the question in
the card's `open_questions`, and applies no regional rule.

## US Equities

- Primary filings: 10-K, 10-Q, 8-K, DEF 14A, S-3/S-8, Form 4, 13F.
- Earnings evidence: company IR release, earnings call transcript, guidance, segment table, backlog/RPO where relevant.
- Common adjustments: SBC, GAAP vs non-GAAP gap, buyback net of dilution, tax normalization, restructuring charges.
- Market structure checks: short interest, insider selling plans, index/ETF ownership, rates sensitivity.

## Hong Kong Equities

- Primary filings: annual reports, interim reports, quarterly updates if provided, HKEXnews announcements, circulars, company IR.
- Mandatory checks:
  - Southbound Stock Connect flows and ownership changes when available.
  - Buybacks, cancellation rate, placements, rights issues, convertible bonds, warrants, and share pledges.
  - AH premium/discount for dual-listed names, including whether the gap reflects liquidity, dividend tax, governance, or capital-control constraints.
  - Related-party transactions, VIE/control structure for platform companies, and auditor changes.
  - HKD/HIBOR and USD liquidity for rate-sensitive sectors.
  - Southbound concentration in a few large names; do not treat southbound inflow as broad-market support without breadth evidence.
- Sector notes:
  - Internet/platform: regulation, take rate, buyback execution, shareholder return.
  - Property/financials: refinancing risk, asset impairment, dividend sustainability.
  - Biotech/pre-profit: cash runway, pipeline catalysts, dilution risk.

## A-Share Equities

- Primary filings: annual report, semiannual report, quarterly report, exchange announcements, CNINFO disclosures, inquiry letters and replies.
- Mandatory checks:
  - Northbound flows, margin financing/securities lending, major shareholder pledges, unlock schedule.
  - Government policy cycle, procurement/pricing policy, industry capacity cycle.
  - Non-recurring gains/losses, capitalized R&D, receivables, inventory, related-party transactions.
  - Dividend policy, buyback plan, employee stock ownership or incentive plan.
  - Government subsidies, goodwill impairment, inquiry letters, regulatory penalties, and accounting-estimate changes.
  - Valuation percentile versus the company's own history, local peer group, and industry cycle.
- Sector notes:
  - Consumer staples: channel inventory, price discipline, distributor health.
  - Manufacturing/exporters: FX, tariff, overseas revenue quality, capacity expansion.
  - SOEs: policy mandate, dividend yield, asset injection/restructuring potential.
  - Cyclicals: normalized margin and replacement cost matter more than latest-year PE.

## Frictions And Net Return

A cross-market comparison stated in gross terms is not a comparison. Dividend
withholding, stamp duty, access-channel rules, and hedging cost differ enough
across these venues to change the ranking of two otherwise similar names,
especially for income-driven theses. Note the applicable frictions whenever two
listing venues are compared or a dividend yield carries the thesis.

| Friction | Where it bites |
|---|---|
| Dividend withholding | Materially different by venue, by investor domicile, and for mainland investors accessing Hong Kong through Stock Connect, where the rate also differs between H shares and red chips. A gross yield comparison across venues is not comparable |
| Transaction taxes and levies | Hong Kong stamp duty and exchange levies, A-share stamp duty on sales, and US regulatory fees. Highest impact on high-turnover expressions |
| Access channel constraints | Stock Connect eligibility lists, daily and aggregate quotas, holiday-calendar mismatches, and the absence of certain order types. A name outside the eligible list is not accessible to that investor base regardless of the thesis |
| Short-side rules | Hong Kong designated securities list, A-share securities-lending scope and cost, US locate requirements. See `../../references/short-and-relative-value.md` |
| FX and hedging cost | Translation exposure plus the carry cost of hedging it. For a CNH or HKD asset held against USD, the hedge cost can consume a mid-single-digit yield advantage |
| Settlement and corporate-action mechanics | Settlement cycle differences, ADR depositary fees, and trading suspensions around A-share corporate actions |

Rules:

- State whether a quoted yield is gross or net, and name the withholding assumption. Never compare a gross yield in one venue with a net yield in another.
- Do not treat an AH or ADR gap as mispricing before checking whether tax, access rules, or fungibility explain it.
- Never present these frictions as tax advice or planning. They are return drags to be named, per `../../references/skill-routing.md`.
- Rates and eligibility rules change. Cite the rate as of a date, or state it as directional rather than numeric.

## Region-Aware Output

Always add a "Regional And Market-Specific Checks" section for Hong Kong and A-share names. For US names, include it only when ownership, regulation, macro, or listing structure materially affects the thesis.
