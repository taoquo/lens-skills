#!/usr/bin/env python3
"""Build the v0.9 English Folio-style lens cases.

Local generator: the six HTML files it writes are the deliverables. It reads the
installed Folio templates, drops the local @font-face lines so the examples render
with system Charter, and fills the body with the case content.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLIO = Path.home() / ".claude/skills/folio/assets/templates"
OUT = ROOT / "examples"

DISCLAIMER = (
    "This is public-market research for reference only and does not constitute "
    "investment advice."
)


def load(name: str) -> str:
    text = (FOLIO / name).read_text(encoding="utf-8")
    return re.sub(r"^\s*@font-face .*\n", "", text, flags=re.M)


def fill_head(text: str, title: str, description: str, keywords: str, author: str = "lens") -> str:
    return (
        text.replace("{{DOC_TITLE}}", title)
        .replace("{{COMPANY_NAME}}", "NVIDIA")
        .replace("{{AUTHOR}}", author)
        .replace("{{DESCRIPTION}}", description)
        .replace("{{KEYWORDS}}", keywords)
    )


def body_of(text: str) -> str:
    match = re.search(r"<body>(.*)</body>", text, re.S)
    if not match:
        raise ValueError("template has no body")
    return match.group(1)


def with_body(text: str, body: str) -> str:
    return re.sub(r"<body>.*</body>", "<body>\n" + body + "\n</body>", text, flags=re.S)


def ul(items: list[str]) -> str:
    return "".join(f"<li>{item}</li>" for item in items)


def table(headers: list[str], rows: list[list[str]], css: str = "compact financial") -> str:
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table class="{css}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def freshness(rows: list[list[str]]) -> str:
    return table(
        ["Data", "Value", "As of", "Published", "Retrieved", "Source", "Freshness"],
        rows,
        "compact financial",
    )


def one_pager(
    *,
    filename: str,
    title: str,
    eyebrow: str,
    subtitle: str,
    date: str,
    metrics: list[tuple[str, str]],
    lead: str,
    decision_label: str,
    decision_text: str,
    decision_owner: str,
    domain_table: str,
    red_flags: list[str],
    decision_impact: list[str],
    roadmap: list[tuple[str, str, str]],
    callout: str,
    freshness_rows: list[list[str]],
    sources: str,
    description: str,
    keywords: str,
    figure_html: str = "",
    extra_css: str = "",
    version_label: str = "v0.9 case",
    break_before_triggers: bool = False,
) -> None:
    metric_html = "".join(
        f'<div class="metric"><div class="metric-value">{value}</div>'
        f'<div class="metric-label">{label}</div></div>'
        for value, label in metrics
    )
    roadmap_html = "".join(
        f'<div class="tl-step"><div class="tl-year">{year}</div>'
        f'<div class="tl-head">{head}</div><div class="tl-body">{body}</div></div>'
        for year, head, body in roadmap
    )
    body = f"""
<div class="header">
  <div class="title-block">
    <div class="eyebrow">{eyebrow}</div>
    <h1>{title}</h1>
    <div class="subtitle">{subtitle}</div>
  </div>
  <div class="meta">
    lens<br>
    {date}<br>
    {version_label}
  </div>
</div>

<div class="metrics">{metric_html}</div>

<p class="lead">{lead}</p>

{figure_html}

<div class="decision-strip">
  <div class="decision-label">{decision_label}</div>
  <div class="decision-text">{decision_text}</div>
  <div class="decision-owner">{decision_owner}</div>
</div>

{domain_table}

<div class="two-col">
  <section>
    <h2>Red Flags</h2>
    <ul class="dash">{ul(red_flags)}</ul>
  </section>
  <section>
    <h2>Decision Impact</h2>
    <ul class="dash">{ul(decision_impact)}</ul>
  </section>
</div>

<section{f' class="page-break"' if break_before_triggers else ''}>
  <h2>What Would Change The View <span class="sub">Upgrade / downgrade / review</span></h2>
  <div class="timeline">{roadmap_html}</div>
</section>

<div class="callout">{callout}</div>

<section>
  <h2>Data Freshness</h2>
  {freshness(freshness_rows)}
</section>

<div class="footer">
  <span><strong>Sources:</strong> {sources}</span>
  <span>{DISCLAIMER}</span>
</div>
"""
    text = fill_head(load("one-pager-en.html"), title, description, keywords).replace(
        "grid-template-columns: 44pt 1fr 78pt;",
        "grid-template-columns: 66pt 1fr 82pt;",
    ).replace(
        "</style>",
        ".footer { gap: 18pt; margin-top: 6pt; padding-top: 3pt; font-size: 7.4pt; line-height: 1.3; }\n"
        ".footer span:last-child { flex: 0 1 46%; text-align: right; }\n"
        ".header { margin-bottom: 8pt; }\n"
        ".metrics { margin-bottom: 9pt; padding: 4pt 0; }\n"
        ".lead { font-size: 11.5pt; line-height: 1.42; margin-bottom: 8pt; }\n"
        ".decision-strip { padding: 5pt 0; margin-bottom: 9pt; }\n"
        "section { margin-bottom: 10pt; }\n"
        "h2 { margin-bottom: 4pt; }\n"
        "table, .folio-table { margin: 4pt 0; }\n"
        "ul.dash li { line-height: 1.38; margin-bottom: 3pt; }\n"
        ".two-col ul.dash li { font-size: 9.4pt; }\n"
        "section.page-break { break-before: page; margin-top: 0; }\n"
        + extra_css
        + "\n</style>",
    )
    text = with_body(text, body)
    (OUT / filename).write_text(text, encoding="utf-8")
    print("wrote", filename)


def equity_report() -> None:
    template = load("equity-report-en.html").replace(
        "</style>",
        ".risk-grid, .research-grid, .callout, .analyst-box { break-inside: avoid; }\n"
        "h2 { break-after: avoid; margin: 10pt 0 4pt 0; }\n"
        "table.compact th, table.compact td { padding: 1pt 5pt; }\n"
        ".report-footer { margin-top: 8pt; padding-top: 3pt; font-size: 7.5pt; }\n"
        ".analyst-box { margin: 8pt 0; }\n</style>",
    )
    price_chart = """
<svg viewBox="0 0 760 240" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="NVDA price path from May to November 2026">
  <rect width="100%" height="100%" fill="#F6F0EA"/>
  <g stroke="#E4D8CE" stroke-width="1">
    <line x1="60" y1="62.5" x2="700" y2="62.5"/>
    <line x1="60" y1="93.8" x2="700" y2="93.8"/>
    <line x1="60" y1="125.2" x2="700" y2="125.2"/>
    <line x1="60" y1="156.6" x2="700" y2="156.6"/>
    <line x1="60" y1="188" x2="700" y2="188"/>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="10" fill="#85776F" text-anchor="end">
    <text x="50" y="66">$240</text>
    <text x="50" y="97.3">$210</text>
    <text x="50" y="128.7">$180</text>
    <text x="50" y="160.1">$150</text>
    <text x="50" y="191.5">$120</text>
  </g>
  <path d="M60,188 L60,77.9 113.3,104.2 166.7,103.5 220,86 273.3,74.7 326.7,58.9 380,90 433.3,104.1 486.7,150.1 540,155.6 593.3,183.2 646.7,140.8 700,151.1 L700,188 Z"
    fill="#B83D2E" fill-opacity="0.05" stroke="none"/>
  <g stroke="#CDBBAE" stroke-width="1" stroke-dasharray="3 3">
    <line x1="513.3" y1="52" x2="513.3" y2="188"/>
    <line x1="646.7" y1="52" x2="646.7" y2="188"/>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="9" fill="#85776F" text-anchor="middle">
    <text x="513.3" y="42">Q3 print · Nov 17</text>
    <text x="646.7" y="42">CEO return · Nov 23</text>
  </g>
  <polyline fill="none" stroke="#B83D2E" stroke-width="2.2"
    points="60,77.9 113.3,104.2 166.7,103.5 220,86 273.3,74.7 326.7,58.9 380,90 433.3,104.1 486.7,150.1 540,155.6 593.3,183.2 646.7,140.8 700,151.1"/>
  <g fill="#F6F0EA" stroke="#B83D2E" stroke-width="1.6">
    <circle cx="60" cy="77.9" r="3"/>
    <circle cx="326.7" cy="58.9" r="3"/>
    <circle cx="540" cy="155.6" r="3"/>
    <circle cx="593.3" cy="183.2" r="3"/>
    <circle cx="646.7" cy="140.8" r="3"/>
    <circle cx="700" cy="151.1" r="3"/>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="10" fill="#5A4A43">
    <text x="62" y="71">$225</text>
    <text x="326.7" y="48" text-anchor="middle">$243</text>
    <text x="700" y="141" text-anchor="end">$155</text>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="9" fill="#85776F" text-anchor="middle">
    <text x="60" y="206" text-anchor="start">May 15</text>
    <text x="326.7" y="206">Oct 6</text>
    <text x="593.3" y="206">Nov 20</text>
    <text x="700" y="206" text-anchor="end">Nov 24</text>
  </g>
</svg>
"""
    revenue_chart = """
<svg viewBox="0 0 760 210" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="FY26 revenue by segment">
  <rect width="100%" height="100%" fill="#F6F0EA"/>
  <g stroke="#E4D8CE" stroke-width="1">
    <line x1="190" y1="20" x2="190" y2="176"/>
    <line x1="323.8" y1="20" x2="323.8" y2="176"/>
    <line x1="457.5" y1="20" x2="457.5" y2="176"/>
    <line x1="591.3" y1="20" x2="591.3" y2="176"/>
    <line x1="725" y1="20" x2="725" y2="176"/>
  </g>
  <line x1="190" y1="20" x2="190" y2="176" stroke="#CDBBAE" stroke-width="1"/>
  <g font-family="Charter, Georgia, serif" font-size="9" fill="#85776F" text-anchor="middle">
    <text x="190" y="197">0%</text>
    <text x="323.8" y="197">25%</text>
    <text x="457.5" y="197">50%</text>
    <text x="591.3" y="197">75%</text>
    <text x="725" y="197">100%</text>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="11" fill="#5A4A43" text-anchor="end">
    <text x="175" y="42.5">Data Center</text>
    <text x="175" y="80.5">Gaming</text>
    <text x="175" y="118.5">Professional Visualization</text>
    <text x="175" y="156.5">Automotive / Robotics</text>
  </g>
  <g>
    <rect x="190" y="29" width="479.9" height="20" fill="#B83D2E" rx="2"/>
    <rect x="190" y="67" width="39.6" height="20" fill="#C4685A" rx="2"/>
    <rect x="190" y="105" width="8" height="20" fill="#D89A8C" rx="2"/>
    <rect x="190" y="143" width="5.9" height="20" fill="#EBC9BF" rx="2"/>
  </g>
  <g font-family="Charter, Georgia, serif" font-size="11" fill="#5A4A43">
    <text x="676.9" y="42.5">89.7%</text>
    <text x="236.6" y="80.5">7.4%</text>
    <text x="205" y="118.5">1.5%</text>
    <text x="202.9" y="156.5">1.1%</text>
  </g>
</svg>
"""
    financials = table(
        ["Metric", "FY2024A", "FY2025A", "FY2026A"],
        [
            ["Revenue", "$60.9B", "$130.5B", "$215.9B"],
            ["Net income", "$29.8B", "$72.9B", "$120.1B"],
            ["EPS", "$1.20", "$2.94", "$4.90"],
            ["Gross margin", "72.7%", "75.0%", "71.1%"],
            ["Operating margin", "54%", "62%", "60%"],
        ],
        "financial striped",
    )
    comps = table(
        ["Company", "Mkt cap", "P/E", "Revenue growth", "Gross margin"],
        [
            ["<strong>NVIDIA</strong>", "~$3.7T", "17x", "+103%", "74.8%"],
            ["AMD", "~$0.8T", "~120x", "+30%", "53%"],
            ["Broadcom", "~$1.6T", "~45x", "+30%", "76%"],
            ["TSMC", "~$1.8T", "~27x", "+41%", "66.4%"],
        ],
        "financial compact striped",
    )
    data_freshness = table(
        ["Data", "Value", "As of", "Published", "Retrieved", "Source", "Freshness"],
        [
            ["NVDA price / market cap", "$155.20 / ~$3.74T", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
            ["Q3 FY27 revenue / EPS / GM", "$115.8B / $2.70 / 74.8%", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Q4 FY27 guidance", "$130.0B ±3%; GM 71-72%", "2026-11-17", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["FY2026 revenue / EPS / FCF", "$215.9B / $4.90 / $96.6B", "2026-01-25", "2026-02-25", "2026-11-24", "NVIDIA FY26 results", "Lagged"],
            ["TTM EPS / PE(TTM)", "$9.31 / 16.7x", "2026-10-25", "2026-11-17", "2026-11-24", "Filings + quote", "Fresh"],
            ["Q3 operating cash flow / net income", "$48.3B / $65.3B (0.74)", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 cash flow", "Fresh"],
            ["Accounts receivable / DSO", "$81.0B / 64 days", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 balance sheet", "Fresh"],
            ["CEO transition / reinstatement", "Nov 12 resignation; Nov 23 return", "2026-11-23", "2026-11-23", "2026-11-24", "NVIDIA press releases", "Fresh"],
            ["Buyback average price", "~$220 (derived, not disclosed)", "2026-10-25", "2026-11-17", "2026-11-24", "Cash flow + share count", "Use with caveat"],
            ["Customer concentration", "~50% from largest hyperscalers", "2026-01-25", "2026-02-25", "2026-11-24", "NVIDIA FY26 commentary", "Lagged"],
            ["Forward consensus EPS", "FY27 ~$10.4E; FY28 ~$16E", "2026-11-23", "2026-11-23", "2026-11-24", "Third-party consensus", "Lagged"],
        ],
        "compact financial",
    )
    evidence = table(
        ["Source", "Date", "Type", "Supports"],
        [
            ["NVIDIA Q3 FY2027 results", "2026-11-17", "Primary", "Revenue $115.8B, EPS $2.70, GM 74.8%, Q4 guide $130B"],
            ["NVIDIA FY2026 results", "2026-02-25", "Primary", "Revenue $215.9B, net income $120.1B, EPS $4.90, FCF $96.6B"],
            ["NVIDIA CEO transition and reinstatement", "2026-11-12 / 2026-11-23", "Primary", "CEO resignation, interim CEO, board investigation, reinstatement"],
            ["NVIDIA Hugging Face 8-K", "2026-09-02", "Primary", "$12.93B acquisition agreement"],
            ["Market quote snapshot", "2026-11-24", "Tier 2", "NVDA $155.20, market cap ~$3.74T, PE 16.7x"],
            ["lens reverse DCF", "2026-11-24", "Model", "NOPAT base $198B, ROIC 30%, WACC 9%, terminal growth 3%, 10-year window"],
        ],
        "compact",
    )
    body = f"""
<div class="report-header">
  <div class="ticker-block">
    <div class="ticker-eyebrow">$equity-research · v0.9 case</div>
    <div class="ticker-name">NVIDIA Corporation <span style="font-size: 14pt; color: var(--color-text-muted);">NVDA</span></div>
    <div class="ticker-sub">Semiconductors · NASDAQ · Quality 14/18; the multiple reset, the evidence did not.</div>
  </div>
  <div class="price-block">
    <div class="price-current">$155.20</div>
    <div class="price-change down">-5.97%</div>
    <div class="price-date">2026-11-24 snapshot</div>
  </div>
</div>

<div class="metrics">
  <div class="metric"><div class="metric-value">$3.74T</div><div class="metric-label">Market cap</div></div>
  <div class="metric"><div class="metric-value">16.7x</div><div class="metric-label">P/E TTM</div></div>
  <div class="metric"><div class="metric-value">$115.8B</div><div class="metric-label">Q3 FY27 rev</div></div>
  <div class="metric"><div class="metric-value">74.8%</div><div class="metric-label">Gross margin</div></div>
</div>

<h2>Investment Thesis</h2>
<div class="research-grid">
  <p>NVIDIA still earns a <span class="hl">14/18 quality score</span>: the CUDA and Vera Rubin platform, $96.6B of FY26 free cash flow, and net cash. The score is two points lower than a year ago because cash conversion has weakened and the CEO transition exposed a governance gap. The price has reset hard: at $155.20 the market cap is about $3.74T, or <span class="hl">16.7x TTM EPS of $9.31</span>, down from 34x a year ago. A reverse DCF at a 9% WACC now requires only a <span class="hl">6.2% ten-year NOPAT CAGR</span>, and growth accounts for about <span class="hl">41% of enterprise value</span> rather than 80%. That removes the valuation block. It does not remove the evidence block: Q3 operating cash flow covered only 0.74x net income, receivables grew 143% year on year, and the board has just reversed an 11-day CEO resignation. The label is hold/watch — the company is strong and the price is no longer demanding, but the earnings base and governance need proof.</p>
  <div class="data-strip">
    <div><div class="label">Rating</div><div class="value">HOLD</div></div>
    <div><div class="label">Implied CAGR</div><div class="value">6.2%</div></div>
    <div><div class="label">Horizon</div><div class="value">12-18 mo</div></div>
  </div>
</div>

<div class="callout">
  The valuation block has cleared. The remaining risk is whether this earnings base converts to cash and whether the governance event is closed.
</div>

<h2>Price Action</h2>
<figure>
  {price_chart}
  <figcaption>Key closes: $225 on May 15, $243 on Oct 6, $151 on Nov 18 after Q3, $125 on Nov 20, $165 on Nov 23 after the CEO reinstatement, $155 on Nov 24. Not a live feed.</figcaption>
</figure>

<h2>Financial Overview</h2>
{financials}
<p><em>FY2026 audited results; Q3 FY2027 is the latest reported quarter. Source: NVIDIA results releases.</em></p>

<h2>Revenue Breakdown</h2>
<figure>
  {revenue_chart}
  <figcaption>FY26 revenue mix: data center is 89.7% of the company, and the four segments sum to 99.7% after rounding. Q3 FY27 data center was $107.6B, or 92.9% of revenue.</figcaption>
</figure>

<h2>Competitive Landscape</h2>
<p>The AI accelerator profit pool is concentrated, but the comparison set is not like-for-like: NVIDIA sells a platform, TSMC sells capacity, Broadcom sells custom silicon and networking, and AMD sells a competing GPU stack. After the November de-rating, NVIDIA is the cheapest of the group on trailing earnings while still growing fastest.</p>
{comps}
<p><em>Indicative vendor-screen values, rounded; not a live screen. NVDA growth is Q3 FY27 year on year.</em></p>

<h2>Red Flags</h2>
<div class="risk-grid">
  <div class="risk-item"><div class="risk-label">Cash conversion</div><div class="risk-desc">Q3 operating cash flow was $48.3B against $65.3B of net income, or 0.74x. Receivables rose to $81.0B from $33.4B a year earlier, a 143% increase against 103% revenue growth. DSO is 64 days versus 53 a year ago. The earnings base is growing faster than the cash.</div></div>
  <div class="risk-item"><div class="risk-label">Governance / key person</div><div class="risk-desc">The CEO resigned on Nov 12 and was reinstated on Nov 23 after a board investigation and government consultation. The reversal removed the immediate uncertainty, but the disclosure record and the board's process remain a governance discount until the investigation closes.</div></div>
  <div class="risk-item"><div class="risk-label">AI capex concentration</div><div class="risk-desc">About half of data center revenue comes from the largest hyperscalers, and the Q4 guide assumes zero China data center compute revenue. A cloud capex revision or a China export change hits revenue and multiple together.</div></div>
  <div class="risk-item"><div class="risk-label">Capital allocation</div><div class="risk-desc">Q3 buybacks of $22.1B against a ~99M sequential diluted-share reduction imply roughly $220 per share, near the 52-week high; the stock is now $155. The company also deployed $58.1B into equity securities in the first nine months and agreed to buy Hugging Face for $12.9B. The read is adequate, not disciplined.</div></div>
</div>

<h2>Decision Impact</h2>
<p>Company layer 14/18 supports a long-term watch but no longer an unambiguous quality upgrade: moat and balance sheet remain strong, while earnings quality is <span class="hl">watch</span> (three screen breaches) and governance is the swing factor. The valuation layer has moved from <span class="hl">priced for perfection</span> to <span class="hl">undemanding</span>: 16.7x TTM, a 6.2% implied ten-year NOPAT CAGR, and 41% of EV in growth. That clears the old valuation block but does not create an add-candidate label, because capital allocation is only adequate and the evidence on cash conversion is unresolved. The label is <span class="hl">hold/watch</span>. An add-candidate watch needs two consecutive quarters of CFO/NI at or above 0.8 and a closed governance investigation, not a lower multiple.</p>

<h2>What Would Change The View</h2>
<div class="risk-grid">
  <div class="risk-item"><div class="risk-label">Upgrade</div><div class="risk-desc">Q4 FY27 gross margin at or above 72% and CFO/NI at or above 0.8 for two consecutive quarters; the board investigation closes without a new disclosure; FY28 EPS revisions stay positive while the multiple remains below 15x.</div></div>
  <div class="risk-item"><div class="risk-label">Downgrade</div><div class="risk-desc">Q4 gross margin below 71%, data center growth below 60% year on year, CFO/NI below 0.6, or DSO above 70 days. A new CEO or board disclosure, or a China export change that removes more of the serviceable market, also downgrades.</div></div>
  <div class="risk-item"><div class="risk-label">Exit review</div><div class="risk-desc">FCF/NI below 0.5 for two periods, a customer concentration above 60% from the top three, goodwill plus intangibles above 30% of invested capital after the Hugging Face deal, or a governance finding that changes control.</div></div>
  <div class="risk-item"><div class="risk-label">Evidence needed</div><div class="risk-desc">A dated buyback price series, a customer-concentration table from the 10-Q, a maintenance-versus-growth capex split, and a normalized cash-conversion series. Without them, the allocation read stays adequate and confidence stays Medium.</div></div>
</div>

<h2>Data Freshness</h2>
{data_freshness}

<h2>Evidence Sources</h2>
{evidence}

<h2>Disclaimer</h2>
<p>{DISCLAIMER}</p>

<div class="analyst-box">
  <div class="analyst-label">Analyst Summary</div>
  <p>NVIDIA is still a high-quality franchise, but the case has flipped. A year ago the price required a 22.5% ten-year NOPAT CAGR and 80% of EV in growth; at $155.20 the same model requires 6.2% and 41%. The multiple is no longer the problem. The problem is the quality of the earnings base: cash conversion is below 0.8, receivables are growing faster than revenue, and the CEO transition exposed a governance gap that the reinstatement does not fully close. The result is hold/watch, not add-candidate, until the cash evidence and the governance record improve. This is an illustrative case using public filings and a dated quote, not investment advice.</p>
</div>

<div class="report-footer">
  <span>lens · Illustrative case, not investment advice</span>
  <span>2026-11-24 · v0.9</span>
</div>
"""
    text = with_body(
        fill_head(
            template,
            "NVIDIA Corporation · Equity Report",
            "NVIDIA quality is 14/18 and the multiple has reset to 16.7x, but weak cash conversion and a governance event keep the label at hold/watch.",
            "NVIDIA,NVDA,equity research,reverse DCF,cash conversion,governance",
        ),
        body,
    )
    text = "\n".join(line.rstrip() for line in text.splitlines()) + "\n"
    (OUT / "lens-v09-equity-research-nvda.html").write_text(text, encoding="utf-8")
    print("wrote lens-v09-equity-research-nvda.html")


def main() -> None:
    OUT.mkdir(exist_ok=True)

    one_pager(
        filename="lens-v09-market-regime-nvda.html",
        title="US tech: the market is de-risking while AI earnings still compound",
        eyebrow="$market-regime-monitor · v0.9 case",
        subtitle="NVIDIA is the cleanest expression of the AI earnings boom and the most exposed to a credit and real-rate repricing.",
        date="2026.11.24",
        metrics=[
            ("-5", "Axis total"),
            ("352bp", "HY OAS"),
            ("2.88%", "TIPS 10y"),
            ("35.9", "VIX"),
        ],
        lead="The regime is <span class=\"hl\">fragile / de-risking</span>, not supportive. HY OAS has widened to 352bp, the 10-year real yield is 2.88%, VIX is 35.9, and only 289 of 999 stocks are above their 50-day average. AI earnings are still compounding — NVIDIA's Q3 revenue rose 103% — but the market is repricing the duration and financing risk around those earnings. NVIDIA's quality does not neutralize a negative credit and rates axis; it only changes which label is capped.",
        decision_label="Regime",
        decision_text="Cap high-beta AI at monitor closely; no add-candidate until credit and volatility stabilize. The offset must be company-specific, not a narrative.",
        decision_owner="Confidence: Medium",
        domain_table=table(
            ["Axis", "Score", "Evidence", "Confidence"],
            [
                ["Liquidity / funding", "-1", "RRP drained; TGA $914B; NFCI still negative but the buffer is thin", "Medium"],
                ["Credit / rates", "-2", "HY OAS 352bp, +32bp w/w; IG 93bp; 10y TIPS 2.88%", "Medium"],
                ["Sentiment / positioning", "-2", "VIX 35.9; SPY below its 200-day; breadth 289/999 above the 50-day", "Medium"],
                ["Total", "-5", "Fragile / de-risking (-4 to -5 band)", "Medium"],
            ],
        ),
        red_flags=[
            "Credit and equity are diverging: HY OAS is widening while AI earnings rise. Name the divergence and cap confidence at Medium.",
            "The 31% single-day NVDA rally on the CEO reinstatement is event-driven, not regime repair. Do not read it as a risk-on turn.",
            "AI capex is increasingly debt-financed, and neocloud and sovereign projects are sensitive to funding costs. A credit repricing hits the customer before it hits NVIDIA's income statement.",
            "Do not average a severe funding alert with slower sentiment data. A single extreme indicator is a red flag, not a regime.",
        ],
        decision_impact=[
            "Industry: keep the structural AI growth read, but cap cyclical and high-beta reads at mixed.</li><li>Single stock: quality scores stand, but the valuation section must state the real-rate compression.",
            "Catalyst: event watch only; a ±22.2% implied move is too large for a directional setup without a hedge.</li><li>Portfolio: shorten review cycles; no new same-direction duration.",
            "Trade plan: conditional setup at most; no actionable label while the axis total is -5.",
        ],
        roadmap=[
            ("Upgrade", "Credit turns", "HY OAS falls below 300bp and VIX below 22 while breadth improves; the risk-on recovery language becomes available."),
            ("Downgrade", "Funding breaks", "HY OAS above 400bp, 10y real yield above 3.2%, or VIX above 45; cap high-beta AI at trim-review or evidence-gap."),
            ("Review", "Cross-market", "XCCY basis widens, HKD HIBOR rises, or the yen carry trade unwinds; Hong Kong and EM feel it before US tech does."),
        ],
        callout="Earnings can compound while the discount rate rises. The divergence is the conclusion, not a detail.",
        freshness_rows=[
            ["HY OAS / IG OAS", "352bp / 93bp", "2026-11-19", "2026-11-19", "2026-11-24", "Fed H.15 / ICE BofA", "Fresh"],
            ["10y TIPS real yield", "2.88%", "2026-11-19", "2026-11-19", "2026-11-24", "Official rates", "Fresh"],
            ["VIX / breadth", "35.9 / 289 of 999 above 50-day", "2026-11-20", "2026-11-20", "2026-11-24", "CBOE / market breadth", "Lagged"],
            ["NVDA price / multiple", "$155.20 / 16.7x", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
            ["Options-implied move", "±22.2% for Feb 23, 2027", "2026-11-24", "2026-11-24", "2026-11-24", "Options market", "Fresh"],
        ],
        sources="Federal Reserve H.15 and ICE BofA credit data; CBOE VIX; market breadth; NVIDIA filings; options-implied move.",
        description="The US tech regime is fragile and de-risking: credit spreads and real yields are pressuring high-beta AI even as NVIDIA's earnings compound.",
        keywords="market regime,NVIDIA,credit spreads,real yields,VIX,de-risking",
        break_before_triggers=True,
    )

    one_pager(
        filename="lens-v09-sector-ai-server.html",
        title="AI server supply chain: the bottleneck still wins, but the multiple no longer pays for it",
        eyebrow="$sector-industry-research · v0.9 case",
        subtitle="NVIDIA's de-rating changes the ranking: the GPU is no longer priced for perfection, while foundry and packaging still own the scarce step.",
        date="2026.11.24",
        metrics=[
            ("$107.6B", "NVDA DC Q3"),
            ("66.4%", "TSMC GM"),
            ("€11.7B", "ASML Q3"),
            ("$60-64B", "TSMC capex 2026"),
        ],
        lead="The AI server chain is still in <span class=\"hl\">structural expansion</span>: NVIDIA data center revenue rose 110% year on year, TSMC's Q3 revenue rose 41% in US dollars at a 66.4% gross margin, and ASML posted a record €11.7B quarter. The profit pool is not evenly distributed, and the market is de-risking. The same conditions produce different rankings by multiple, implied assumption, and ROIIC. The overlap is still the bottleneck — foundry and advanced packaging. What changed since May is that the GPU has de-rated from 55x to 17x, so it no longer fails the valuation test; it fails the cash-conversion test.",
        decision_label="Expression",
        decision_text="Own the bottleneck, not the theme. Foundry and packaging pass all three rankings; the GPU is now reasonable but evidence-capped; networking still fails allocation.",
        decision_owner="Cycle: structural expansion, market de-risking",
        domain_table=table(
            ["Segment", "Demand", "Supply", "Pricing", "Implied read", "Allocation read"],
            [
                ["GPU / accelerator", "3", "3", "2", "Reasonable (17x)", "Adequate"],
                ["Foundry / advanced packaging", "3", "3", "3", "Demanding (27x)", "Disciplined"],
                ["Lithography", "3", "3", "2", "Demanding (40-60x)", "Disciplined"],
                ["Networking / custom silicon", "2", "2", "2", "Demanding (45x)", "Value-leaking"],
            ],
        ),
        red_flags=[
            "NVIDIA's Q4 gross margin guide is 71-72%, down from 74.8% in Q3. The 14-week quarter flatters sequential revenue growth; the margin line is the first crack.",
            "TSMC is spending $60-64B in 2026 while 2nm ramps and overseas fabs dilute margin. Capacity build is not value creation until ROIIC clears WACC.",
            "NVIDIA deployed $58.1B into equity securities in the first nine months and agreed to buy Hugging Face for $12.9B. The ecosystem financing cuts both ways if AI demand slows.",
            "ASML's record quarter still carries China and export-control exposure, and high-NA adoption is early. Do not annualize the record.",
        ],
        decision_impact=[
            "The best expression is not 'all AI stocks'. Rank by implied assumption first, then overlay allocation and cash conversion.",
            "GPU is no longer priced for perfection, but CFO/NI of 0.74 and receivables up 143% cap it at hold/watch. A lower multiple does not fix the earnings base.",
            "Foundry is the cleanest bottleneck: 66.4% gross margin, 44% full-year revenue growth guidance, and visible capex. It remains the core expression.",
            "Networking and custom silicon stay demanding on multiple and weak on allocation. Do not add them to the same cluster.",
        ],
        roadmap=[
            ("Upgrade", "Demand confirms", "Cloud capex is raised, packaging stays tight, and NVIDIA's CFO/NI returns above 0.8; the GPU can move to add-candidate."),
            ("Cooldown", "Cycle matures", "Lead times shorten, inventory builds, and gross margin guides fall below 70%; cap the chain at hold/watch."),
            ("Stop-error", "Thesis breaks", "Revisions flatten while multiples expand, policy changes the serviceable market, or ROIIC stays below WACC for two years while reinvestment remains high."),
        ],
        callout="A multiple is not a valuation until the assumption behind it is named. A capacity build is not value creation until ROIIC clears WACC.",
        freshness_rows=[
            ["NVIDIA data center revenue", "$107.6B, +110% y/y", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["NVIDIA CFO / net income", "$48.3B / $65.3B (0.74)", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 cash flow", "Fresh"],
            ["TSMC Q3 revenue / gross margin", "$46.72B / 66.4%", "2026-09-30", "2026-10-15", "2026-11-24", "TSMC Q3 2026 results", "Lagged"],
            ["TSMC 2026 capex", "$60-64B", "2026-10-15", "2026-10-15", "2026-11-24", "TSMC Q3 call", "Lagged"],
            ["ASML Q3 net sales / gross margin", "€11.7B / 57.5%", "2026-09-30", "2026-10-14", "2026-11-24", "ASML Q3 2026 results", "Lagged"],
            ["Peer multiples", "Indicative vendor screen", "2026-11-24", "2026-11-24", "2026-11-24", "Third-party platform", "Lagged"],
        ],
        sources="NVIDIA, TSMC, and ASML filings and earnings releases; vendor multiples; lens capital-allocation screens.",
        description="The AI server chain still favors the foundry and packaging bottleneck; NVIDIA's de-rating removes the valuation block but not the cash-conversion cap.",
        keywords="AI server,supply chain,NVIDIA,TSMC,ASML,ROIIC,implied expectations",
        break_before_triggers=True,
    )

    one_pager(
        filename="lens-v09-catalyst-nvda-earnings.html",
        title="NVIDIA after Q3: the operation beat, the price did not",
        eyebrow="$catalyst-event-monitor · v0.9 case",
        subtitle="The quarter delivered a real gap; the stock fell on margins and governance, then rallied 31% on the CEO's return. The next event is Feb 23.",
        date="2026.11.24",
        metrics=[
            ("Nov 17", "Q3 event"),
            ("$115.8B", "Revenue"),
            ("$130B", "Q4 guide"),
            ("±22.2%", "Implied move"),
        ],
        lead="The Q3 event is over, and it cuts both ways. Revenue of $115.8B beat the $108B guide and the $109.3B consensus; EPS of $2.70 beat $2.47; the Q4 guide of $130B beat the $127.7B consensus. The stock still closed down 2.9% the next day, fell to $124.50 by Nov 20, then jumped 31% on Nov 23 when the board reinstated the CEO. Operationally the thesis strengthened; the price was driven by margin compression and governance, not by the revenue gap. The next event is Q4 FY27 on Feb 23, 2027, with a <span class=\"hl\">±22.2% implied move</span>.",
        decision_label="Event",
        decision_text="Event watch. The next test is Q4 gross margin and cash conversion, not another revenue beat. A ±22.2% implied move is too large for a directional setup without a hedge.",
        decision_owner="Confidence: Medium",
        domain_table=table(
            ["Dimension", "Read", "Evidence", "Confidence"],
            [
                ["Timing certainty", "3", "Q4 report scheduled for Feb 23, 2027", "High"],
                ["Financial impact", "3", "Revenue, margin, and Q1 FY28 guide transmission", "High"],
                ["Expectation gap", "2", "Q4 guide above consensus, but gross margin below Q3", "Medium"],
                ["Market pricing", "1", "±22.2% implied move; event premium is high", "Medium"],
                ["Crowding", "3", "Large-cap core; 31% single-day rally on Nov 23", "High"],
                ["Priority", "2", "Important, but not yet an attractive setup", "Medium"],
            ],
        ),
        red_flags=[
            "Red team: AI capex is increasingly debt-financed, and the 14-week Q4 flatters sequential growth. If Q4 gross margin falls below 71%, the revenue beat is a peak-margin print, not a positive gap.",
            "Q3 operating cash flow covered only 0.74x net income, and receivables rose 143% year on year. The revenue gap is not yet a cash gap.",
            "The CEO resigned on Nov 12 and was reinstated on Nov 23 after a board investigation. A new disclosure is a binary risk that no revenue model captures.",
            "The 31% rally on the CEO return is a governance event, not an earnings signal. Do not chase it as thesis confirmation.",
            "A ±22.2% implied move means a directional position needs a hedge or a smaller size. This is event risk, not edge.",
        ],
        decision_impact=[
            "Q3 operational read: strengthened. Revenue, EPS, and the Q4 guide all cleared the bar, and data center grew 110% year on year.",
            "Post-event label: event watch, not an upgrade. The margin guide and the governance record are unresolved, and the next event carries a ±22.2% implied move.",
            "The next event is Q4 on Feb 23. The key data are gross margin, CFO/NI, and the Q1 FY28 guide; a revenue beat alone is already in the price.",
            "The event score is not a trade instruction. The setup still needs a bounded downside and a dated review window.",
        ],
        roadmap=[
            ("Pre-event", "Set the gap", "By Feb 23: if FY28 EPS consensus moves by more than 5%, or the price moves by more than 15% without a revision, recompute the implied growth and the gap. If HY OAS exceeds 400bp or VIX exceeds 45, cap at monitor closely."),
            ("Event", "Test margin and cash", "Downgrade if Q4 gross margin is below 71% or data center growth is below 60% y/y. Upgrade only if gross margin is at least 72% and CFO/NI is at least 0.8. A revenue guide above $130B alone is not enough."),
            ("Post-event", "Classify", "If the move is larger than the ±22.2% implied move without a guidance change, classify it as a crowded unwind. If governance news recurs, move to exit-review. Strengthened, neutral, delayed, impaired, broken, or inconclusive are the only post-event reads."),
        ],
        callout="A beat is not a catalyst if the price is set by something else.",
        freshness_rows=[
            ["Event date", "2027-02-23 (after close)", "2027-02-23", "2026-11-24", "2026-11-24", "Company calendar / options", "Fresh"],
            ["Q3 FY27 revenue / EPS / GM", "$115.8B / $2.70 / 74.8%", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Q4 FY27 guide", "$130.0B ±3%; GM 71-72%", "2026-11-17", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Q4 consensus", "$127.7B / $2.81 EPS", "2026-11-23", "2026-11-23", "2026-11-24", "Third-party consensus", "Lagged"],
            ["Implied move", "±22.2%", "2026-11-24", "2026-11-24", "2026-11-24", "Options market", "Fresh"],
            ["NVDA price / multiple", "$155.20 / 16.7x", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
        ],
        sources="NVIDIA Q3 FY27 and FY26 results; NVIDIA CEO transition and reinstatement releases; consensus and options data; lens event methodology.",
        description="NVIDIA's Q3 beat was real, but margins and governance drove the price; the next event is Q4 on Feb 23 with a ±22.2% implied move.",
        keywords="NVIDIA,earnings,catalyst,expectation gap,event watch,implied move",
        break_before_triggers=True,
    )

    one_pager(
        filename="lens-v09-portfolio-ai-nvda.html",
        title="AI watchlist: the de-rating helped, the concentration did not",
        eyebrow="$portfolio-risk-monitor · v0.9 case",
        subtitle="The November selloff cut the cluster's multiples; it did not turn nine AI-linked names into nine independent bets.",
        date="2026.11.24",
        metrics=[
            ("9", "Names"),
            ("33%", "Top-3 weight"),
            ("17x", "NVDA P/E"),
            ("4/9", "Unmeasured"),
        ],
        lead="Nine tickers still look like diversification; the exposure does not. Five of nine require perpetual growth above the long-run nominal global rate, six reinvest more than 40% of operating cash flow, and the same AI capex, accounting conventions, and financing chain run across the group. The November de-rating helped the valuation leg — NVIDIA is now 16.7x, GOOGL 14-20x, META 19x — but it did not create independence. The portfolio is still <span class=\"hl\">risk-concentrated</span>; the difference is that the risk now sits in cash conversion and governance, not only in the multiple.",
        decision_label="Label",
        decision_text="Risk-concentrated. NVDA moves to hold/watch on the valuation reset; TSM and MSFT are hold/watch; AVGO and AMD are monitor closely; do not add another name in the same cluster.",
        decision_owner="Confidence: Medium (4/9 unmeasured)",
        domain_table=table(
            ["Lens", "Finding", "Confidence"],
            [
                ["Name concentration", "11.1% single name; 33% top-3; 56% top-5", "High"],
                ["Sector / industry", "7/9 share the AI compute and cloud profit pool", "High"],
                ["Factor / style", "Growth, momentum, long duration, high beta", "Medium"],
                ["Macro", "Real rates 2.88%, HY OAS 352bp, AI capex budgets", "Medium"],
                ["Implied assumption", "5/9 require >6% perpetual growth", "Medium"],
                ["Reinvestment", "6/9 reinvest >40% of operating cash flow", "Medium"],
            ],
        ),
        red_flags=[
            "The de-rating is not diversification: NVDA, TSM, AVGO, and AMD still share the same AI capex driver and the same customer budgets.",
            "AI capex is increasingly debt-financed. A credit repricing hits the neocloud and sovereign customers before it hits the suppliers' income statements.",
            "NVIDIA deployed $58.1B into equity securities in the first nine months and agreed to buy Hugging Face for $12.9B. Part of the ecosystem is financing its own demand.",
            "Receivables and inventory are rising across the chain. If two or more holdings breach the same screen, treat it as one accounting practice, not two independent problems.",
            "TSLA at 316-380x trailing earnings is a separate valuation risk, not an AI-capex hedge.",
        ],
        decision_impact=[
            "Portfolio label: risk-concentrated. The de-rating lowers the valuation risk but not the shared-cash-flow risk.",
            "NVDA moves from trim-review to hold/watch; TSM and MSFT are hold/watch; AVGO and AMD are monitor closely; GOOGL and META are hold/watch; TSLA is avoid or evidence-gap.",
            "If the real portfolio's top 5 is above 50%, run a concentration review instead of adding another name.",
            "Data confidence is capped at Medium because 4/9 implied assumptions are unmeasured; no weight changes are given.",
        ],
        roadmap=[
            ("Upgrade", "Assumptions ease", "Implied growth falls below 5% with earnings revisions intact; the four unmeasured names get normalized reads; AI capex returns become measurable."),
            ("Downgrade", "Correlation shows", "Multiple names fall on the same day without company-specific news; HY OAS above 400bp; two names breach the same screen with inconsistent explanations."),
            ("Review", "Quarterly", "Track incremental capital return and reinvestment for the six names. If they diverge, the portfolio risk is rising, not the opportunity."),
        ],
        callout="Nine tickers, one AI capex bet. A lower multiple is not diversification.",
        freshness_rows=[
            ["Watchlist holdings", "9 names, equal weight", "2026-11-24", "n/a", "2026-11-24", "User-provided assumption", "Fresh"],
            ["NVDA price / multiple", "$155.20 / 16.7x", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
            ["Peer multiples", "Indicative vendor screen", "2026-11-24", "2026-11-24", "2026-11-24", "Third-party platform", "Lagged"],
            ["Implied assumptions", "5/9 measured; 4/9 unmeasured", "2026-11-24", "n/a", "2026-11-24", "lens reverse DCF", "Unavailable"],
            ["Real weights / cost basis", "Not provided", "n/a", "n/a", "2026-11-24", "User did not supply", "Unavailable"],
        ],
        sources="NVIDIA, TSM, ASML, AVGO, MSFT, GOOGL, AMD, META, and TSLA filings; vendor multiples; lens concentration and implied-expectations screens.",
        description="An equal-weight AI watchlist remains risk-concentrated after the de-rating; the risk has shifted from multiples to cash conversion and governance.",
        keywords="portfolio risk,AI watchlist,NVIDIA,concentration,de-rating",
        break_before_triggers=True,
    )

    one_pager(
        filename="lens-v09-trade-plan-nvda.html",
        title="NVIDIA: the valuation block cleared, the evidence block did not",
        eyebrow="$trade-plan-risk-manager · v0.9 case",
        subtitle="At 16.7x the reverse DCF requires 6.2%, not 22.5%. The setup is still not tradable because the regime, cash conversion, and governance are unresolved.",
        date="2026.11.24",
        metrics=[
            ("14/18", "Quality"),
            ("16.7x", "P/E TTM"),
            ("6.2%", "Implied CAGR"),
            ("±22.2%", "Implied move"),
        ],
        lead="The research is still strong, but the constraint has moved. At $155.20 the market cap is about $3.74T; a reverse DCF at a 9% WACC requires a <span class=\"hl\">6.2% ten-year NOPAT CAGR</span> and puts 41% of EV in growth, down from 22.5% and 80% in May. The valuation block is gone. The setup is not: the regime is fragile, Q3 CFO/NI is 0.74, receivables are up 143%, the governance event is unresolved, and the next event carries a ±22.2% implied move. The label is <span class=\"hl\">monitor closely</span> — the price is no longer rich; the evidence and regime are not yet supportive.",
        decision_label="Setup",
        decision_text="No entry until Q4 gross margin is at least 72%, CFO/NI at least 0.8 for two quarters, the governance probe closes, and HY OAS is below 330bp. Conditional review only.",
        decision_owner="Risk: 1 unit intent, one notch down",
        domain_table=table(
            ["Dimension", "Read", "Confidence"],
            [
                ["Thesis clarity", "3", "High"],
                ["Edge / expectation gap", "2", "Medium"],
                ["Timing", "1", "Medium"],
                ["Asymmetry", "2", "Medium"],
                ["Regime alignment", "0", "Medium"],
                ["Liquidity / execution", "3", "High"],
                ["Invalidation clarity", "2", "Medium"],
                ["Delivery dependence", "2", "Medium"],
            ],
        ),
        red_flags=[
            "The valuation no longer blocks; the evidence does. A lower multiple is not edge without a cash-conversion read.",
            "Q3 CFO/NI is 0.74, DSO is 64 days, and receivables are up 143% year on year. The earnings base is growing faster than the cash.",
            "The 31% rally on the CEO reinstatement is event-driven, and the next earnings event carries a ±22.2% implied move. Entry timing is poor.",
            "Q3 buybacks of $22.1B imply roughly $220 per share, near the 52-week high; the stock is now $155. Capital allocation is adequate, not disciplined.",
            "The regime is fragile: HY OAS 352bp, real 10y 2.88%, VIX 35.9. High-beta AI is not aligned with the regime.",
        ],
        decision_impact=[
            "Research quality and Deep liquidity cannot pull the label back to tradable. Two overrides hold it at monitor closely: regime and evidence.",
            "The delivery-dependence discount cuts position intent one notch. It does not change the label.",
            "The upgrade path is now evidence-based, not price-based: cash conversion, governance clearance, and regime stabilization.",
            "A louder narrative without stronger evidence is not an upgrade. If the user holds a real position with high AI exposure, this becomes a portfolio-concentration question.",
        ],
        roadmap=[
            ("Entry", "Evidence clears", "Q4 gross margin at least 72%, CFO/NI at least 0.8 for two quarters, HY OAS below 330bp, and VIX below 25. Then a conditional setup, not a full-size position."),
            ("Confirmation", "Guide holds", "Q1 FY28 guidance with gross margin held and data center growth above 60%; the governance investigation closes without a new disclosure."),
            ("Invalidation", "Evidence breaks", "Q4 gross margin below 71%, CFO/NI below 0.6, a new governance disclosure, FCF/NI below 0.5, or the multiple expands above 25x while revisions flatten."),
        ],
        callout="A lower multiple is not edge. Edge is a lower multiple plus evidence that the earnings base is real.",
        freshness_rows=[
            ["NVDA price / multiple", "$155.20 / 16.7x", "2026-11-24", "2026-11-24", "2026-11-24", "Quote snapshot", "Fresh"],
            ["Reverse DCF inputs", "NOPAT $198B, WACC 9%, ROIC 30%, terminal 3%", "2026-11-24", "n/a", "2026-11-24", "lens model", "Fresh"],
            ["Q3 CFO / net income", "$48.3B / $65.3B (0.74)", "2026-10-25", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 cash flow", "Fresh"],
            ["Q4 gross margin guide", "71-72%", "2026-11-17", "2026-11-17", "2026-11-24", "NVIDIA Q3 FY27 results", "Fresh"],
            ["Implied move", "±22.2% for Feb 23, 2027", "2026-11-24", "2026-11-24", "2026-11-24", "Options market", "Fresh"],
            ["Liquidity / ADV / spread", "Deep (illustrative)", "2026-11-24", "2026-11-24", "2026-11-24", "Market data", "Fresh"],
            ["Governance status", "CEO reinstated Nov 23; investigation ongoing", "2026-11-23", "2026-11-23", "2026-11-24", "NVIDIA press releases", "Fresh"],
        ],
        sources="NVIDIA Q3 FY27 and FY26 results; CEO transition and reinstatement releases; options-implied move; lens setup-quality and implied-expectations methodology.",
        description="NVIDIA is monitor closely: the valuation reset removes the price block, but weak cash conversion, governance, and a fragile regime keep the setup conditional.",
        keywords="NVIDIA,trade plan,setup quality,implied expectations,monitor closely",
        break_before_triggers=True,
    )

    equity_report()


if __name__ == "__main__":
    main()
