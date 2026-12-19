#!/usr/bin/env python3
"""Shared helpers for the lens example builders.

The builders read the installed Folio templates from `~/.claude/skills/folio/assets/templates`,
drop the local `@font-face` lines so the examples render with system Charter, fill the head and
the body, and call the Folio CLI for the chart pipeline (`validate-drawing`, `embed-drawing`,
`verify-drawing-host`). The helper module itself is standard library only; the Folio CLI runs
under `python3.12` (override with `FOLIO_PYTHON`).
"""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLIO = Path.home() / ".claude/skills/folio/assets/templates"
FOLIO_CLI = Path.home() / ".claude/skills/folio/scripts/folio.py"
FOLIO_PYTHON = os.environ.get("FOLIO_PYTHON", "python3.12")

DISCLAIMER = (
    "This is public-market research for reference only and does not constitute "
    "investment advice."
)

# Inline code is marked with two sentinels the data never contains, so one content model can
# be rendered as Markdown backticks or as an HTML `<code>` element without a second markup.
CODE_OPEN = "\x01"
CODE_CLOSE = "\x02"
CODE_RE = re.compile(CODE_OPEN + "(.*?)" + CODE_CLOSE, re.S)
# A third sentinel marks a break opportunity inside a long token; it becomes `<wbr>`.
BREAK = "\x03"

URL_RE = re.compile(r"https?://\S+")
# A cell that is one number, one number with its unit, or an ISO date is right-aligned and
# tabular, so a column of figures lines up whatever the column before it holds.
NUMERIC_CELL_RE = re.compile(
    r"[−+-]?[\d,]+(?:\.\d+)?(?:\s+(?:%|percent|percentage points|times|x|index points|days|"
    r"sessions|observations|filers|names|quarter ends|filings|points|dimensions|score|screens))?"
    r"|\d{4}-\d{2}-\d{2}"
    r"|Tier \d"
)
# A table with at most this many rows is kept on one page; a longer one may break between rows.
KEEP_ROWS = 12
# the manifest a figure embeds, and the figure that carries one slot
MANIFEST_RE = re.compile(
    r'(<script\s+type="application/json"\s+class="folio-diagram-manifest">)(.*?)(</script>)', re.S
)
FIGURE_RE = r'<figure\b(?=[^>]*data-folio-diagram-slot="{slot}")[^>]*>(.*?)</figure>'


def version_label() -> str:
    """The release label an example carries, read from `VERSION` so it cannot drift."""
    return "v" + (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def load(name: str) -> str:
    """A Folio template with its `@font-face` rules removed.

    The rules name fonts that ship beside the templates or live on a CDN, so an example keeps
    none of them and renders with the system fonts the template's own stack falls back to:
    Charter for English, a system CJK serif for Chinese.
    """
    text = (FOLIO / name).read_text(encoding="utf-8")
    return re.sub(r"[ \t]*@font-face\s*\{[^}]*\}[ \t]*\n?", "", text)


def fill_head(text: str, title: str, description: str, keywords: str, author: str = "lens") -> str:
    """Fill the template's head placeholders: the English set or the Chinese one."""
    return (
        text.replace("{{DOC_TITLE}}", html.escape(title))
        .replace("{{文档标题}}", html.escape(title))
        .replace("{{COMPANY_NAME}}", "NVIDIA")
        .replace("{{AUTHOR}}", html.escape(author))
        .replace("{{作者}}", html.escape(author))
        .replace("{{DESCRIPTION}}", html.escape(description))
        .replace("{{摘要}}", html.escape(description))
        .replace("{{KEYWORDS}}", html.escape(keywords))
        .replace("{{关键词}}", html.escape(keywords))
    )


def body_of(text: str) -> str:
    """The template's body markup."""
    match = re.search(r"<body>(.*)</body>", text, re.S)
    if not match:
        raise ValueError("template has no body")
    return match.group(1)


def with_body(text: str, body: str, extra_css: str = "") -> str:
    """The template with `extra_css` appended to its stylesheet and `body` as its body."""
    if extra_css:
        text = text.replace("</style>", extra_css + "\n</style>", 1)
    return re.sub(r"<body>.*</body>", lambda _: "<body>\n" + body + "\n</body>", text, flags=re.S)


def inline(text: str) -> str:
    """HTML for one run of text: escaped, with the code sentinels turned into `<code>`."""
    parts = []
    position = 0
    for match in CODE_RE.finditer(text):
        parts.append(html.escape(text[position : match.start()]).replace(BREAK, "<wbr>"))
        parts.append("<code>" + html.escape(match.group(1)) + "</code>")
        position = match.end()
    parts.append(html.escape(text[position:]).replace(BREAK, "<wbr>"))
    return "".join(parts)


def breakable(text: str) -> str:
    """Mark the dots and underscores of a long identifier as break opportunities.

    A narrow column then wraps `sector.peer_median_operating_margin` at its parts instead of
    in the middle of one, which is what a browser's arbitrary break does to it.
    """
    return text.replace(".", "." + BREAK).replace("_", "_" + BREAK)


def cell(text: str, tag: str, numeric: bool | None = None) -> str:
    """One table cell: a link when the whole cell is a URL, `num` when it is a figure.

    `numeric` overrides the figure test, which a header cell uses to follow its column.
    """
    if URL_RE.fullmatch(text):
        escaped = html.escape(text)
        return f'<{tag} class="url"><a href="{escaped}">{escaped}</a></{tag}>'
    markup = inline(text)
    if NUMERIC_CELL_RE.fullmatch(text) if numeric is None else numeric:
        return f'<{tag} class="num">{markup}</{tag}>'
    return f"<{tag}>{markup}</{tag}>"


def table(
    headers: list[str],
    rows: list[list[str]],
    css: str = "compact",
    widths: list[int] | None = None,
    keep: bool | None = None,
) -> str:
    """A Folio table. `css` names the size class; a short table also carries `keep`.

    A column whose every cell is a figure is right-aligned, header included. `widths` fixes the
    column widths in millimetres: the table is then laid out from those widths and not from its
    content, which is what a table of long locators and cross-check notes needs. `keep` forces
    the keep-together class on or off; left alone, a table of at most `KEEP_ROWS` rows carries it.
    """
    together = len(rows) <= KEEP_ROWS if keep is None else keep
    classes = css + (" keep" if together else "")
    cols = ""
    if widths:
        if len(widths) != len(headers):
            raise ValueError("widths must name every column")
        classes += " fixed"
        cols = "<colgroup>" + "".join(f'<col style="width:{width}mm">' for width in widths) + "</colgroup>"
    numeric = [
        bool(rows) and all(NUMERIC_CELL_RE.fullmatch(row[index]) for row in rows)
        for index in range(len(headers))
    ]
    head = "".join(cell(item, "th", numeric[index]) for index, item in enumerate(headers))
    body = "".join("<tr>" + "".join(cell(item, "td") for item in row) + "</tr>" for row in rows)
    return f'<table class="{classes}">{cols}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def ul(items: list[str]) -> str:
    """A list whose every item is one line, so a line-based check can read it."""
    return "<ul>\n" + "\n".join(f"<li>{inline(item)}</li>" for item in items) + "\n</ul>"


def heading(level: int, text: str) -> str:
    return f"<h{level}>{inline(text)}</h{level}>"


def para(text: str, css: str = "") -> str:
    return f'<p class="{css}">{inline(text)}</p>' if css else f"<p>{inline(text)}</p>"


def figure_slot(slot_id: str) -> str:
    """An explicit Folio diagram slot; `embed-drawing` fills it and writes the caption."""
    return f'<figure data-folio-diagram-slot="{slot_id}"></figure>'


def folio(*args: str) -> None:
    """Run the Folio CLI; a non-zero exit stops the build."""
    subprocess.run([FOLIO_PYTHON, str(FOLIO_CLI), *args], check=True)


def embed_drawing(fixture: Path, host: Path, slot: str, caption: str, artifact_dir: Path) -> None:
    """Fill the figure slot `slot` of `host` with the rendered `fixture`, in place.

    The traced SVG artifact is written beside the example and the host is then verified, so
    the figure in the document and the artifact on disk carry the same hash.
    """
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for stale in artifact_dir.glob(f"*-{slot}-*.svg"):
        stale.unlink()
    filled = host.with_suffix(".filled.html")
    folio(
        "embed-drawing",
        str(fixture),
        "--host-contract",
        "a4-portrait",
        "--host-file",
        str(host),
        "--output-host",
        str(filled),
        "--artifact-dir",
        str(artifact_dir),
        "--slot",
        slot,
        "--caption",
        caption,
        "--profile",
        "embed",
    )
    os.replace(filled, host)
    folio("verify-drawing-host", str(host), "--format", "json")


def localize_data_table(host: Path, slot: str, translate) -> None:
    """Write the accessible data table of the chart in `slot` in the host's language.

    The compiler writes the table's summary sentence and its first column header in English
    and repeats both in the figure's manifest, which the host check reads back. The manifest
    is therefore where they change: it is rewritten, the visible table is rewritten from it,
    and the caller verifies the host again.
    """
    text = host.read_text(encoding="utf-8")
    figure = re.search(FIGURE_RE.format(slot=re.escape(slot)), text, re.S)
    if not figure:
        raise ValueError(f"{host.name} has no figure slot {slot}")
    block = figure.group(1)
    found = MANIFEST_RE.search(block)
    if not found:
        raise ValueError(f"the figure in slot {slot} has no manifest")
    manifest = json.loads(html.unescape(found.group(2)))
    data = manifest.get("data")
    if not data:
        return
    summary, first = data["summary"], data["headers"][0]
    data["summary"] = translate(summary)
    data["headers"][0] = translate(first)
    encoded = html.escape(json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    block = block[: found.start(2)] + encoded + block[found.end(2) :]
    block = block.replace(
        f'<p class="folio-data-summary">{html.escape(summary)}</p>',
        f'<p class="folio-data-summary">{html.escape(data["summary"])}</p>',
        1,
    )
    block = block.replace(
        f'<th scope="col">{html.escape(first)}</th>',
        f'<th scope="col">{html.escape(data["headers"][0])}</th>',
        1,
    )
    host.write_text(text[: figure.start(1)] + block + text[figure.end(1) :], encoding="utf-8")
