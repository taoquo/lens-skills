# lens — the skills' site

A static, buildless page: two files of HTML, one stylesheet, no JavaScript. It
presents lens in English and Chinese, in the family language — parchment, the
one serif, one cinnabar accent. The skills themselves are Markdown and run
inside an agent; the brand lives here, on the mark and the site.

## Preview

```bash
python3 -m http.server 4175 --directory public
# open http://localhost:4175
```

## Roles

`public/styles.css` defines the eight web roles of the taoque skill's
`tokens.json` → `roles[*].web`, and nothing else. The family audit reads this
directory as the `lens` surface, so an unregistered value fails instead of
drifting.

| variable | role | value |
|---|---|---|
| `--page` | page | `#F6F0EA` |
| `--card` | card | `#FBF7F3` |
| `--rule` | line | `#E6DACD` |
| `--ink` | ink | `#191514` |
| `--ink-warm` | ink-warm | `#3A312D` |
| `--muted` | ink-tertiary | `#756A63` |
| `--accent` | accent | `#B83D2E` |
| `--on-accent` | on-accent | `#FFFFFF` |

Type: the one family serif stack, with no second voice.

## Components

| component | what it is |
|---|---|
| top bar | family link, repository, language switch |
| hero | mark, eyebrow, wordmark, one-liner, lede, one primary action, status line |
| skill cards | the six skills in chain order, each with its directory name |
| dimensions | the research label's four dimensions, on hairlines |
| specimen | the label line, wrapped at its own spaces |
| figure | the band chart from the case, in a paper frame, with a caption |
| code block | the install command, set in the serif |
| colophon | GitHub, README, MIT, and the disclaimer |

## States

| state | how it looks |
|---|---|
| link hover | border or underline turns accent, text turns ink |
| keyboard focus | 2px accent outline, 3px offset, on every link |
| current language | accent fill, on-accent text |
| narrow (≤ 860px, ≤ 760px, ≤ 560px) | cards go to two columns, then one; dimension rows stack; code scrolls sideways |
| reduced motion | transitions off |

## Assets

| file | source |
|---|---|
| `lens-mark.svg` | `assets/lens-mark.svg`, the single source of the mark |
| `icon-256.png`, `icon-128.png`, `share.png` | `scripts/export-marks.sh` |
| `lens-band.png` | the band chart on page 11 of `examples/lens-v019-chain-nvda.pdf`, the same crop the family homepage uses |

`scripts/export-marks.sh` refreshes the mark and the three PNGs in this directory. Re-crop
the band chart when the case is rebuilt, and bump `?v=` in both HTML files.

## Deploy

A Cloudflare Worker (`lens-site`) serves `public/` as static assets, bound to
`lens.taoquo.com` by `wrangler.jsonc` — the same shape as the family homepage. Live at
https://lens.taoquo.com.

```bash
npm install     # once
npm run check   # dry run, no upload
npm run dev     # local Workers runtime
npm run deploy  # upload and attach the custom domain
```

`site/package.json` exists for this deploy alone; nothing in the skills
depends on it.
