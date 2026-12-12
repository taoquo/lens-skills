# Example builder

The typeset case in `examples/` is generated, not hand-edited. `build_chain_case.py` is the
source of record; the HTML in `examples/` is the export, and the PDF/PNG beside it are renders
of that HTML.

## Pipeline

```bash
# 1. Rebuild the full-chain case (writes the HTML and the traced SVG)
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

`folio_helpers.py` holds what the builder shares with the Folio pipeline: template loading,
head fill, inline code and break markers, tables, and the CLI calls. It is standard library
only; the Folio CLI runs under `python3.12` (override with `FOLIO_PYTHON`).

## Dependencies

- **Folio templates** at `~/.claude/skills/folio/assets/templates` — the builder reads
  `long-doc-en.html` from there and fills the body. A fresh clone without the Folio skill
  cannot rebuild the HTML.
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
  `python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v018-chain-nvda.html`
  and `bash scripts/validate-skills.sh`. The first checks the output against its state card;
  the second checks that the example has a README coverage row and that the `.html`, `.pdf`,
  and `.png` all exist.
- The chart carries a Folio host-fit warning at 3.9pt. It is the expected result of a 960-unit
  drawing in a 166mm slot; do not silence it by editing the SVG after `embed-drawing` — the
  host trace checks the artifact hash.
