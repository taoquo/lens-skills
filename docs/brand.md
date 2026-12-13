# Brand

How `lens` presents itself inside the taoque family. This is a decision record, not a
style guide for research content; the research rules live in `references/`.

## Name

`lens`, lowercase, one word. It follows the family pattern of a single lowercase noun
(`trove`, `folio`, `muster`): the product is a thing you pick up, not a category you
describe. Write it lowercase even at the start of a sentence, as the family site does.

Do not reintroduce `MarketLens`, `Market Lens`, `MarketLens Skills`, or a camel-case
variant in prose, page titles, report headers, or package text. The GitHub repository was
renamed from `marketlens-skills` to `lens-skills` on 2026-12-13; the old name survives
only in `CHANGELOG.md` and `docs/verification.md`, and the old URL redirects to the
new one.

## One-line job

Turns public filings and market prices into a research label an agent can defend: what the
price implies, whether the earnings are real, and what the evidence allows.

Non-goals, so the identity does not drift:

- Not a data terminal, screener, or live quote feed.
- Not personalized advice or a trade recommendation service.
- Not a replacement for the six skills' evidence rules.

## Mark

`assets/lens-mark.svg` is the source; `assets/lens-mark-small.svg` is the ≤32pt variant.
Both use the family geometry and colors exactly as registered in the taoque skill
(`references/icon.md`, `tokens.json` → `mark`):

| Part | Value |
|---|---|
| Canvas | 128 × 128 |
| Outer tile | `11,11` `106 × 106`, radius 24, stroke 2, paper `#F8F1EA`, edge `#B83D2E` |
| Inner frame | `26,26` `76 × 76`, radius 15, stroke 1.5, `#D6C2B5` |
| Symbol | hand lens, ink `#191514`, stroke 2.5, round caps |
| Accent dot | `(64,102)`, radius 3.5, `#B83D2E` |

The symbol is the product's object: a hand lens, with a three-segment market line inside
the glass. Only the family mark uses a letterform; product marks stay objects.

Small variant: tile plus the lens, symbol stroke 6, no inner frame, no dot.

Exports, all written by `scripts/export-marks.sh`:

| File | Use | Built from |
|---|---|---|
| `assets/icon-1024.png` | GitHub avatar: the 128 canvas at 6×, centred on a `#F6F0EA` ground | `assets/lens-mark.svg` |
| `assets/icon-256.png` | favicon and touch icon on the site, transparent | `assets/lens-mark.svg` |
| `assets/icon-128.png` | 32pt and below, the simplified mark | `assets/lens-mark-small.svg` |
| `assets/share.png` | 1200 × 630 share card: GitHub social preview, the site's `og:image` | `scripts/share-card.html` |

SVG is the only source for the marks. Regenerate every PNG after any geometry change and
keep the query-string version in step where a surface caches them.
`scripts/export-marks.sh` copies the mark and the three PNGs into `site/public/assets/`;
the site serves its own copies.

## Voice

- Lead with a verb and a concrete object. No adjective stacks, no "empowers" or
  "one-stop".
- One sentence for the job, then what the six skills share. Repository mechanics
  (runtime, packaging, build) belong below the fold, not in the first paragraph.
- Lowercase wordmark; sentence case for headings.
- Keep the family's single accent. A second colour, a second serif stack, or a second
  mark geometry is out of scope by rule, not by taste.

## Where the identity appears

| Surface | Treatment |
|---|---|
| README (EN / zh-CN) | mark above the wordmark, then the one-line job |
| Typeset examples | `lens` in the document metadata, the cover eyebrow, and the cover meta; the page footer does not carry it; no image mark |
| Reference files | seven of the 51 open by naming `lens` (`references/data-discipline.md`, `references/label-migration.md`, `references/market-data-feeds.md`, `references/scoring-standard.md`, `references/short-and-relative-value.md`, `references/skill-contract.md`, `references/skill-routing.md`); the other 44 open with their own subject |
| GitHub repository | `taoquo/lens-skills`: the one-line job as the description, `https://taoquo.com/` as the website |
| Family homepage | one product entry on `taoquo.com`, with the mark |
| Site | `lens.taoquo.com`: the mark above the wordmark, the one-line job, the share card as `og:image`; the family web roles and the one serif stack, and nothing else |

## Open items

1. The family registration paths in the taoque skill
   (`"lens": "marketlens/assets/lens-mark.svg"` and the `lens` surface's
   `"site": "marketlens/site"`) assume the checkout keeps the `marketlens` directory name;
   update them together if the directory is renamed.
2. Upload `assets/icon-1024.png` as the repository avatar and `assets/share.png` as the
   social preview on GitHub. Neither has an API; both need a signed-in browser.
