# Example builder

The typeset case in `examples/` is generated, not hand-edited. `build_chain_case.py` is the
source of record; the HTML in `examples/` is the export, and the PDF/PNG beside it are renders
of that HTML. One run writes both editions of the case: the English one and the Simplified
Chinese one, `lens-v019-chain-nvda.zh-CN.html`.

## Pipeline

```bash
# 1. Rebuild both editions of the full-chain case and their audit companions (writes the HTML,
#    the companions, and the traced SVGs)
python3 tools/examples/build_chain_case.py

# 2. Render the case to PDF + continuous PNG
bash scripts/render-examples.sh examples/lens-*.html
```

The builder reads `examples/data/chain-nvda-state.json` and `examples/data/chain-nvda-band.csv`
and takes every figure from them, so the document's numbers have no source other than the
card. It writes the line-chart fixture to `reports/` (gitignored), runs the Folio pipeline
`validate-drawing`, `embed-drawing`, `verify-drawing-host`, and leaves the traced SVG beside
the example under `examples/assets/folio/`. The cover's release label is read from `VERSION`,
so the case is rebuilt after a version bump.

Each edition writes an audit companion beside it, `examples/lens-v019-chain-nvda.audit.md` and
`examples/lens-v019-chain-nvda.zh-CN.audit.md`: the card's full core-figure, freshness, and
source-pool tables, with the cells quoted as the card writes them. The body prints the twelve
decisive rows of each and names the companion. The reader layer is built the same way: the label
line is one block both editions share, the opening summary is a paragraph with no closed token
in it, and a gloss follows the first prose use of every code-marked token, taken from the
`GLOSSES` table in the builder, so the Chinese edition cannot lose one.

The two editions share one content model. The English blocks are written once; the Chinese
edition looks every heading, paragraph, list item, table cell, and chart label up in
`chain_case_zh.py`, a translation memory keyed on the English string with its numbers lifted
out as `{0}`, `{1}`, ... and its code spans kept. Numbers are carried over, never retyped; a
comma that follows a number stays in the text and is not carried into a figure. A
string with no entry, a dropped or extra number, or a changed code token stops the build, so
the editions cannot drift apart. Record columns (a figure key, its value, a publisher, a
locator) are quoted, not translated, and the closed vocabularies stay in English: label
values, freshness grades, valuation test statuses, rule ids, and source ids. The Chinese
edition has its own chart slot and artifact, because its series labels are Chinese.

`folio_helpers.py` holds what the builder shares with the Folio pipeline: template loading,
head fill, inline code and break markers, tables, and the CLI calls. It is standard library
only; the Folio CLI runs under `python3.12` (override with `FOLIO_PYTHON`).

## Dependencies

- **Folio templates** at `~/.claude/skills/folio/assets/templates` — the builder reads
  `long-doc-en.html` for the English edition and `long-doc.html` for the Chinese one from
  there and fills the body. A fresh clone without the Folio skill cannot rebuild the HTML.
- **Folio CLI** at `~/.claude/skills/folio/scripts/folio.py` (run with `python3.12`) — the
  case embeds its PE line and rolling band edges with `embed-drawing` and verifies them with
  `verify-drawing-host`.
- **Render toolchain** — `pdftoppm`, and a WeasyPrint Python with `PIL` and `pypdf` (default
  `~/.codex/skills/folio/.venv-weasy/bin/python`, override with `FOLIO_WEASY_PYTHON`).

## Rules

- Do not edit `examples/*.html` by hand. Change the builder and regenerate, so the source and
  the export cannot disagree.
- The builder writes into `reports/` for intermediates; `reports/` stays gitignored.
- After regenerating, run
  `python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html`,
  `python3 scripts/validate_output.py --lang zh-CN --companion examples/lens-v019-chain-nvda.zh-CN.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.zh-CN.html`,
  and `bash scripts/validate-skills.sh`. The first two check each edition and its companion against
  the state card; the last checks that both editions have a README coverage row and that the
  `.html`, `.pdf`, and `.png` all exist.
- Add a Chinese string to `chain_case_zh.py` when the English content changes; the build
  names the missing key. Do not edit the Chinese HTML by hand.
- The chart carries a Folio host-fit warning at 3.9pt. It is the expected result of a 960-unit
  drawing in a 166mm slot; do not silence it by editing the SVG after `embed-drawing` — the
  host trace checks the artifact hash.
