# Example builders

The seven typeset cases in `examples/` are generated, not hand-edited. These scripts are
the source of record; the HTML in `examples/` is the export, and the PDF/PNG beside it are
renders of that HTML.

## Pipeline

```bash
# 1. Rebuild the six v0.9 cases and the v0.13 valuation-read case (writes HTML)
python3 tools/examples/build_examples_v09.py
python3 tools/examples/build_valuation_band_case.py

# 2. Render every case to PDF + continuous PNG
bash scripts/render-examples.sh examples/lens-*.html
```

`build_valuation_band_case.py` also regenerates the daily PE dataset
(`examples/data/nvda-pe-ttm-illustrative.csv`), the Folio line-chart fixture
(`examples/data/nvda-pe-band-folio.json`), and the intermediate band table under
`reports/` (gitignored).

## Dependencies

- **Folio templates** at `~/.claude/skills/folio/assets/templates` — the builders read
  `one-pager-en.html` and `equity-report-en.html` from there and fill the body. A fresh
  clone without the Folio skill cannot rebuild the HTML.
- **Folio CLI** at `~/.claude/skills/folio/scripts/folio.py` (run with `python3.12`) — the
  valuation case embeds its PE line and rolling band edges with `embed-drawing` and verifies
  them with `verify-drawing-host`.
- **Render toolchain** — `pdftoppm`, a WeasyPrint Python with `PIL` and `pypdf` (default
  `~/.codex/skills/folio/.venv-weasy/bin/python`, override with `FOLIO_WEASY_PYTHON`), and
  `rsvg-convert` for the chart PNG.

## Rules

- Do not edit `examples/*.html` by hand. Change the builder and regenerate, so the source
  and the export cannot disagree.
- The builders write into `reports/` for intermediates; `reports/` stays gitignored.
- After regenerating, run `bash scripts/validate-skills.sh` — it checks that every example
  has a README coverage row and that the `.html`, `.pdf`, and `.png` all exist.
- The valuation case's chart carries a Folio host-fit warning at 3.9pt. It is the expected
  result of a 960-unit drawing in a 166mm slot; do not silence it by editing the SVG after
  `embed-drawing` — the host trace checks the artifact hash.
