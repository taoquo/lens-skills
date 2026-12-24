#!/usr/bin/env python3
"""Check wording invariants that scripts/validate_skills.py cannot see.

The validator proves that a skill *has* the required routes, blocks, and version.
It cannot tell that a label was spelled two ways, that a grade drifted out of the
closed enum, or that a retired formulation came back. This script checks those.

Each rule exists because a real drift was found once. A rule that never fires is
still worth its runtime; add one only with a round in docs/verification.md.

Exit code 0 when clean, 1 on any drift.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from fnmatch import fnmatch
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {
    ".git",
    ".codex",
    ".wrangler",
    "__pycache__",
    "dist",
    "node_modules",
    "reports",
    "research-log",
    "tmp",
}
SCAN_SUFFIXES = {".md", ".py", ".html", ".sh"}
SKIP_FILES = {
    Path("scripts/check_consistency.py"),
    # the checker's own tests carry drift strings on purpose
    Path("scripts/test_check_consistency.py"),
}

SKELETON = [
    "Core Rule",
    "Skill Boundary",
    "Mode Selection",
    "Reference Loading",
    "Evidence Standard",
    "Conclusion Gates",
    "Data Freshness Protocol",
    "Workflow",
    "Output Template",
]

# canonical label -> a pattern that also catches the spaced or hyphenated variants.
# `evidence-gap` left this map in v0.15: it is a retired label, so telling anyone to
# write it is wrong. The label-migration-only rule keeps it out of live content.
LABEL_PATTERNS = {
    "monitor closely": r"monitor[\s-]+closely",
    "event watch": r"event[\s-]+watch",
    "hold/watch": r"hold\s*/\s*watch",
    "add-candidate watch": r"add[\s-]+candidate[\s-]+watch",
    "high-priority watch": r"high[\s-]+priority[\s-]+watch",
    "trim-review": r"trim[\s-]+review",
    "exit-review": r"exit[\s-]+review",
}
# labels whose spaced form is ordinary English, so only a backticked token is checked.
# Empty since v0.15; the structure stays for the next such label.
BACKTICK_ONLY_LABELS: dict[str, str] = {}
LABELS = set(LABEL_PATTERNS) | set(BACKTICK_ONLY_LABELS) | {"avoid"}

GRADES = {"Fresh", "Lagged", "Stale", "Undated", "Unavailable"}

RETIRED = [
    r"watchlist language",
    r"move down one step",
    # the v0.14 name of the table that is now "Domain Reads And Their Effects"
    r"(?i)label\s+layering",
]
# a historical record is allowed to quote what it removed; the implementation plan
# quotes the old table name while it describes this release
RETIRED_ALLOWED = {
    Path("CHANGELOG.md"),
    Path("AGENTS.md"),
    Path("docs/verification.md"),
    Path("docs/implementation-plan.md"),
    Path("docs/implementation-plan-appendix-a.md"),
    Path("docs/implementation-plan-appendix-b.md"),
}

# the round log must be able to quote the spelling it corrected
LABEL_QUOTE_ALLOWED = {Path("docs/verification.md")}

# backticked script paths that belong to another skill or repository
EXTERNAL_SCRIPTS = {"scripts/audit.sh"}

NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
    11: "eleven",
    12: "twelve",
}
NUMBER_WORD_VALUES = {word: value for value, word in NUMBER_WORDS.items()}

# ---------------------------------------------------------------- v0.15 rules

# Files that may quote an old label, an invented label, or a past spelling: the
# migration record, the round log, and the plan that describes this release. The
# pre-v0.15 examples and their builders were on this list until M3-03 replaced them.
LABEL_RULE_ALLOWED = {
    Path("CHANGELOG.md"),
    Path("docs/verification.md"),
    Path("references/label-migration.md"),
    Path("docs/implementation-plan.md"),
    Path("docs/implementation-plan-appendix-a.md"),
    Path("docs/implementation-plan-appendix-b.md"),
}

# label-migration-only also exempts the two scripts that carry the legacy-label map
# for schema-1 log rows. The two READMEs were exempt while they described the
# pre-v0.15 examples.
MIGRATION_EXEMPT = {
    Path("scripts/lens_log.py"),
    Path("scripts/test_lens_log.py"),
}

# retired label -> a pattern that also matches its spaced, hyphenated, and recased
# variants. The labels themselves come from references/label-vocabulary.json; a label
# that is no longer retired-only is skipped.
RETIRED_ONLY_PATTERNS = {
    "high-priority watch": r"(?<![\w-])high[\s-]+priority[\s-]+watch",
    "add-candidate watch": r"(?<![\w-])add[\s-]+candidate[\s-]+watch",
    "hold/watch": r"(?<![\w-])hold\s*/\s*watch",
    "monitor closely": r"(?<![\w-])monitor[\s-]+closely",
    "event watch": r"(?<![\w-])event[\s-]+watch",
}
# "evidence gap" is ordinary English in prose, so only a whole backticked token counts
BACKTICK_ONLY_RETIRED = {"evidence-gap": r"evidence[\s-]+gap"}

INVENTED_LABEL_RE = re.compile(r"(?:[a-z]+-)+(?:watch|review|candidate|gap|setup)")
FILE_EXTENSION_RE = re.compile(r"\.[A-Za-z0-9]+$")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")

# backticked markdown paths that belong to another skill or repository
EXTERNAL_MD = {"references/icon.md"}

# backticked markdown paths this repository once shipped and has since replaced, keyed by
# file name so a skill-relative, parent-relative, or bare token names the same retired
# file: (what replaced it, the history files that may keep quoting it). A current-state
# file may not quote a retired path; the history is append-only and is not rewritten to
# keep a rule green.
RETIRED_MD = {
    "valuation-framework.md": (
        "split into equity-research/references/valuation-read.md and "
        "equity-research/references/valuation-band.md",
        {
            Path("CHANGELOG.md"),
            Path("docs/verification.md"),
            Path("docs/implementation-plan.md"),
            Path("docs/implementation-plan-appendix-a.md"),
            Path("docs/implementation-plan-appendix-b.md"),
        },
    ),
}

TRIGGER_NUMBER = r"(?:\d+|two|three|four|five|six|seven|eight|nine)"
TRIGGER_COUNT_RE = re.compile(
    r"(?<![\w-])(" + TRIGGER_NUMBER + r")\s*(?:-|–|—|to|and)\s*("
    + TRIGGER_NUMBER + r")\s+(?:[A-Za-z-]+\s+){0,3}triggers?\b",
    re.IGNORECASE,
)
# the plan quotes the banned range while it defines this rule
TRIGGER_COUNT_SKIP = "docs/implementation-plan*.md"

PROVENANCE_VALUES = ["reported", "vendor-derived", "derived", "estimated", "illustrative"]

# The five always-on shared files, in bytes. The plan's 10.1 budgets are decimal KB.
# scoring-standard.md is 16 KB rather than the plan's 12 KB: the label rewrite and the
# v0.15 diet took it from 19.1 KB to 15.0 KB, and reaching 12 KB would mean deleting
# chain constraints or domain reads. The total is 54 KB rather than 52 KB for the same
# reason. Both numbers are recorded in docs/verification.md.
# skill-contract.md is 9 KB rather than 8 KB: the reader layer (the opening summary, the
# first-use gloss, the audit companion, the length budget) added 0.5 KB to a file that was
# already at 7.9 KB, and the total is 56 KB for the same reason: the wording fixes the
# 2026-12-24 matrix re-run required added about 0.7 KB to the five files. Both numbers are
# recorded in docs/verification.md.
CORE_FILE_BUDGETS = {
    "skill-contract.md": 9_000,
    "scoring-standard.md": 16_000,
    "data-discipline.md": 12_000,
    "skill-routing.md": 12_000,
    "review-and-calibration.md": 8_000,
}
CORE_TOTAL_BUDGET = 56_000

# the shared files every skill loads; every other references/*.md is loaded by trigger
ALWAYS_LOADED_REFERENCES = {
    "skill-contract.md",
    "scoring-standard.md",
    "review-and-calibration.md",
    "data-discipline.md",
    "skill-routing.md",
}


def scanned_files() -> list[Path]:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
            continue
        rel = path.relative_to(ROOT)
        if rel in SKIP_FILES or SKIP_PARTS & set(rel.parts):
            continue
        files.append(path)
    return files


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def h2_outside_fences(text: str) -> list[tuple[int, str]]:
    headings = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and line.startswith("## "):
            headings.append((number, line[3:].strip()))
    return headings


def section_with_lines(text: str, heading: str) -> tuple[list[str], int, int]:
    """Return (body lines, first body line number, heading line number).

    ([], 0, 0) when the heading is absent. The body stops at the next heading of the
    same or a higher level, exactly as section() does.
    """
    lines = text.splitlines()
    start = None
    level = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            level = len(line) - len(line.lstrip("#"))
            break
    if start is None:
        return [], 0, 0
    body = []
    for line in lines[start:]:
        stripped = line.lstrip("#")
        depth = len(line) - len(stripped)
        if line.startswith("#") and depth <= level:
            break
        body.append(line)
    return body, start + 1, start


def section(text: str, heading: str) -> str:
    """Return the body of a ## or ### section up to the next heading of any level."""
    body, _, _ = section_with_lines(text, heading)
    return "\n".join(body)


def table_rows(lines: list[str], start: int) -> list[tuple[int, list[str]]]:
    """Return (line number, cells) for every pipe row of a section body.

    A row runs to the next line that starts with `|` or `#`, so a cell that wraps onto
    the following line keeps its own tokens.
    """
    rows = []
    index = 0
    while index < len(lines):
        if not lines[index].startswith("|"):
            index += 1
            continue
        number = start + index
        block = [lines[index]]
        index += 1
        while (
            index < len(lines)
            and not lines[index].startswith("|")
            and not lines[index].startswith("#")
        ):
            block.append(lines[index])
            index += 1
        cells = [cell.strip() for cell in "\n".join(block).strip().strip("|").split("|")]
        rows.append((number, cells))
    return rows


def own_table_rows(body: list[str], start: int) -> list[tuple[int, list[str]]]:
    """Rows of the table a section owns itself, ignoring the tables of its subsections."""
    own = []
    for line in body:
        if line.startswith("#"):
            break
        own.append(line)
    return table_rows(own, start)


def norm(token: str) -> str:
    """Fold case, whitespace, and underscores so `Trim review` and `trim-review` match."""
    return re.sub(r"[\s_]+", "-", token.strip().lower())


def backticked_tokens(text: str) -> list[tuple[int, str]]:
    """Return (1-based line number, token) for every backticked token."""
    return [
        (text.count("\n", 0, match.start()) + 1, match.group(1))
        for match in BACKTICK_RE.finditer(text)
    ]


def label_rule_allowed(rel: Path) -> bool:
    """True for a file that may quote old labels, invented labels, or past spellings."""
    return rel in LABEL_RULE_ALLOWED


def load_vocabulary() -> tuple[dict, list[str]]:
    """Read references/label-vocabulary.json; returns ({}, findings) when unreadable."""
    path = ROOT / "references" / "label-vocabulary.json"
    if not path.is_file():
        return {}, ["references/label-vocabulary.json is missing"]
    try:
        vocabulary = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, [f"references/label-vocabulary.json is not valid JSON: {exc}"]
    if not isinstance(vocabulary, dict):
        return {}, ["references/label-vocabulary.json must be a JSON object"]
    return vocabulary, []


def vocabulary_parts(vocabulary: dict) -> tuple[list[str], list[str], list[str], list[str], set]:
    """Return (current labels, retired labels, domain reads, reserved tokens, known)."""
    label = vocabulary.get("label") or {}
    current = [value for values in label.values() for value in values]
    retired = list(vocabulary.get("retired_labels") or [])
    reads = [
        read
        for entry in (vocabulary.get("layers") or [])
        for read in (entry.get("reads") or [])
    ]
    reserved = list(vocabulary.get("reserved_tokens") or [])
    known = set(current) | set(retired) | set(reads) | set(reserved)
    return current, retired, reads, reserved, known


def vocabulary_layer_line(raw: str, layer: str) -> int:
    """The 1-based line of a layer entry in the raw vocabulary text."""
    index = raw.find('"layer": ' + json.dumps(layer))
    return 1 if index < 0 else raw.count("\n", 0, index) + 1


def rule_agent_entrypoint() -> list[str]:
    findings = []
    agents = ROOT / "AGENTS.md"
    claude = ROOT / "CLAUDE.md"
    if not agents.exists():
        findings.append("AGENTS.md is missing")
    if not claude.exists():
        findings.append("CLAUDE.md is missing")
        return findings
    text = read(claude)
    if "AGENTS.md" not in text:
        findings.append("CLAUDE.md does not name AGENTS.md")
    if "@AGENTS.md" not in text:
        findings.append("CLAUDE.md does not import AGENTS.md with @AGENTS.md")
    line_count = len(text.splitlines())
    if line_count > 30:
        findings.append(f"CLAUDE.md is {line_count} lines; it must stay a pointer (limit 30)")
    return findings


def rule_skeleton() -> list[str]:
    findings = []
    for skill in sorted(ROOT.glob("*/SKILL.md")):
        headings = h2_outside_fences(read(skill))
        positions = {}
        for number, title in headings:
            positions.setdefault(title, number)
        last = 0
        for canonical in SKELETON:
            line = positions.get(canonical)
            if line is None:
                findings.append(f"{skill.parent.name}/SKILL.md: missing section ## {canonical}")
                continue
            if line < last:
                findings.append(
                    f"{skill.parent.name}/SKILL.md:{line}: ## {canonical} is out of skeleton order"
                )
            last = max(last, line)
    return findings


def rule_cross_cutting_count() -> list[str]:
    findings = []
    routing = read(ROOT / "references" / "skill-routing.md")
    body = section(routing, "## Cross-Cutting References")
    rows = re.findall(r"^\|\s*`(references/[a-z0-9-]+\.md)`", body, re.MULTILINE)
    count = len(rows)
    if count == 0:
        return ["references/skill-routing.md: no cross-cutting table rows found"]
    for row in rows:
        if not (ROOT / row).exists():
            findings.append(f"references/skill-routing.md: routed file {row} does not exist")
    match = re.search(r"(\w+) shared files", body)
    if not match:
        findings.append("references/skill-routing.md: the cross-cutting intro has no count")
    else:
        word = match.group(1).lower()
        if word != NUMBER_WORDS.get(count):
            findings.append(
                f"references/skill-routing.md: says '{word}' but the table has {count} rows"
            )
    for other in ("references/skill-contract.md", "AGENTS.md"):
        text = read(ROOT / other)
        match = re.search(r"the (\w+) cross-cutting files", text)
        if not match:
            findings.append(f"{other}: does not state the cross-cutting file count")
        elif match.group(1).lower() != NUMBER_WORDS.get(count):
            findings.append(
                f"{other}: says '{match.group(1)}' cross-cutting files; the table has {count}"
            )
    return findings


def rule_label_spelling(files: list[Path]) -> list[str]:
    findings = []
    for path in files:
        if path.relative_to(ROOT) in LABEL_QUOTE_ALLOWED:
            continue
        text = read(path)
        tokens = re.findall(r"`([^`\n]+)`", text)
        for canonical, pattern in LABEL_PATTERNS.items():
            for match in re.finditer(pattern, text):
                if match.group(0) != canonical:
                    findings.append(
                        f"{path.relative_to(ROOT)}: '{match.group(0)}' should be '{canonical}'"
                    )
        for canonical, pattern in BACKTICK_ONLY_LABELS.items():
            for token in tokens:
                if token != canonical and re.fullmatch(pattern, token):
                    findings.append(
                        f"{path.relative_to(ROOT)}: `{token}` should be `{canonical}`"
                    )
    return findings


def rule_freshness_enum(files: list[Path]) -> list[str]:
    findings = []
    lowered = {grade.lower(): grade for grade in GRADES}
    for path in files:
        for match in re.finditer(r"`([A-Za-z]+)`", read(path)):
            token = match.group(1)
            if token in GRADES:
                continue
            if token.lower() in lowered:
                findings.append(
                    f"{path.relative_to(ROOT)}: `{token}` should be `{lowered[token.lower()]}`"
                )
    return findings


def rule_retired_terms(files: list[Path]) -> list[str]:
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        if rel in RETIRED_ALLOWED:
            continue
        text = read(path)
        for pattern in RETIRED:
            for match in re.finditer(pattern, text):
                findings.append(
                    f"{rel}: retired formulation '{match.group(0)}' is still in use"
                )
    return findings


def rule_label_vocabulary() -> list[str]:
    """The label values in scoring-standard.md must be the ones in label-vocabulary.json.

    v0.14 checked that the Label Ladder listed the nine retired labels. The ladder is
    gone, so the check is now that every dimension lists exactly the vocabulary's
    values, strongest first.
    """
    findings = []
    vocab_path = ROOT / "references" / "label-vocabulary.json"
    if not vocab_path.is_file():
        return ["references/label-vocabulary.json is missing"]
    try:
        vocab = json.loads(vocab_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"references/label-vocabulary.json is not valid JSON: {exc}"]

    body = section(read(ROOT / "references" / "scoring-standard.md"), "## Research Label")
    if not body:
        return ["references/scoring-standard.md: no ## Research Label section"]

    for dimension, values in vocab.get("label", {}).items():
        row = re.search(rf"^\|\s*{re.escape(dimension)}\b[^|]*\|(.+)$", body, re.M)
        if not row:
            findings.append(
                f"references/scoring-standard.md: the label table has no {dimension} row"
            )
            continue
        cells = row.group(1)
        positions = []
        for value in values:
            token = f"`{value}`"
            if token not in cells:
                findings.append(
                    f"references/scoring-standard.md: the {dimension} row is missing {token}"
                )
            else:
                positions.append(cells.index(token))
        if positions != sorted(positions):
            findings.append(
                f"references/scoring-standard.md: the {dimension} row is not strongest first"
            )
    return findings


def rule_script_paths(files: list[Path]) -> list[str]:
    findings = []
    for path in files:
        for match in re.finditer(r"`(scripts/[A-Za-z0-9_./-]+)`", read(path)):
            target = match.group(1)
            if "..." in target or target in EXTERNAL_SCRIPTS:
                continue
            if not (ROOT / target).exists():
                findings.append(
                    f"{path.relative_to(ROOT)}: referenced path {target} does not exist"
                )
    return findings


def rule_label_grammar(files: list[Path]) -> list[str]:
    """A backticked token that names a current label must use the canonical spelling."""
    vocabulary, problems = load_vocabulary()
    if problems:
        return problems
    current, retired, reads, reserved, _ = vocabulary_parts(vocabulary)
    exempt = set(reads) | set(reserved) | set(retired)
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        if label_rule_allowed(rel):
            continue
        for line, token in backticked_tokens(read(path)):
            if token in exempt:
                continue
            for value in current:
                if token != value and norm(token) == norm(value):
                    findings.append(f"{rel}:{line}: `{token}` should be `{value}`")
                    break
    return findings


def rule_invented_label(files: list[Path]) -> list[str]:
    """A backticked token shaped like a label must be in the vocabulary."""
    vocabulary, problems = load_vocabulary()
    if problems:
        return problems
    _, _, _, _, known = vocabulary_parts(vocabulary)
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        if label_rule_allowed(rel):
            continue
        for line, token in backticked_tokens(read(path)):
            if "/" in token or FILE_EXTENSION_RE.search(token):
                continue
            if not INVENTED_LABEL_RE.fullmatch(token) or token in known:
                continue
            findings.append(
                f"{rel}:{line}: `{token}` looks like a label but is not in "
                "references/label-vocabulary.json"
            )
    return findings


def rule_vocabulary_crosswalk() -> list[str]:
    """Every domain read is in the domain-read table and is produced by its layer."""
    vocabulary, problems = load_vocabulary()
    if problems:
        return problems
    findings = []
    vocabulary_path = ROOT / "references" / "label-vocabulary.json"
    raw_vocabulary = vocabulary_path.read_text(encoding="utf-8")
    standard_path = ROOT / "references" / "scoring-standard.md"
    if not standard_path.is_file():
        return ["references/scoring-standard.md is missing"]
    body, start, heading_line = section_with_lines(
        read(standard_path), "### Domain Reads And Their Effects"
    )
    if not body:
        return [
            f"references/scoring-standard.md:{heading_line or 1}: "
            "no ### Domain Reads And Their Effects section"
        ]

    rows: dict[str, tuple[int, list[str]]] = {}
    for number, cells in table_rows(body, start):
        if len(cells) >= 2:
            rows.setdefault(cells[0].lower(), (number, cells))

    for entry in vocabulary.get("layers") or []:
        layer = entry.get("layer", "")
        reads = list(entry.get("reads") or [])
        producer = entry.get("producer", "")
        row = rows.get(layer.lower())
        if row is None:
            findings.append(
                f"references/scoring-standard.md:{heading_line}: "
                f"the domain-read table has no row for layer '{layer}'"
            )
        else:
            number, cells = row
            tokens = set(re.findall(r"`([^`\n]+)`", cells[1]))
            for name in reads:
                if name not in tokens:
                    findings.append(
                        f"references/scoring-standard.md:{number}: "
                        f"the '{layer}' row is missing `{name}`"
                    )
            for token in sorted(tokens - set(reads)):
                findings.append(
                    f"references/scoring-standard.md:{number}: the '{layer}' row lists "
                    f"`{token}`, which is not a read of that layer in "
                    "references/label-vocabulary.json"
                )

        producer_path = ROOT / producer
        if producer_path.is_dir():
            candidates = [producer_path / "SKILL.md"]
            candidates.extend(sorted((producer_path / "references").glob("*.md")))
        elif producer_path.suffix == ".md":
            candidates = [producer_path]
        else:
            candidates = []
        produced = set()
        for candidate in candidates:
            if candidate.is_file():
                produced.update(token for _, token in backticked_tokens(read(candidate)))
        for name in reads:
            if name not in produced:
                findings.append(
                    f"references/label-vocabulary.json:"
                    f"{vocabulary_layer_line(raw_vocabulary, layer)}: "
                    f"`{name}` is not produced by `{producer}`"
                )
    return findings


def rule_label_migration_only(files: list[Path]) -> list[str]:
    """A retired label may appear only in the migration record and the historical files."""
    vocabulary, problems = load_vocabulary()
    if problems:
        return problems
    current, retired, _, _, _ = vocabulary_parts(vocabulary)
    retired_only = [name for name in retired if name not in set(current)]
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        if label_rule_allowed(rel) or rel in MIGRATION_EXEMPT:
            continue
        text = read(path)
        for name, pattern in RETIRED_ONLY_PATTERNS.items():
            if name not in retired_only:
                continue
            for match in re.finditer(pattern, text, re.IGNORECASE):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(
                    f"{rel}:{line}: retired label '{match.group(0)}' "
                    "is outside the migration files"
                )
        for name, pattern in BACKTICK_ONLY_RETIRED.items():
            if name not in retired_only:
                continue
            for line, token in backticked_tokens(text):
                if re.fullmatch(pattern, token, re.IGNORECASE):
                    findings.append(
                        f"{rel}:{line}: retired label '{token}' is outside the migration files"
                    )
    return findings


def rule_md_path_resolution(files: list[Path]) -> list[str]:
    """A backticked markdown path must resolve to a file in this repository."""
    skills = sorted(path.parent for path in ROOT.glob("*/SKILL.md"))
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        parts = rel.parts
        owner = ROOT / parts[0] if parts else None
        in_skill = owner is not None and (owner / "SKILL.md").is_file()
        for line, raw_token in backticked_tokens(read(path)):
            if not raw_token.endswith(".md"):
                continue
            if any(mark in raw_token for mark in ("...", "*", "<", ">")):
                continue
            if raw_token.startswith("research-log/"):
                continue
            # a leading dot is a hidden path or a filename fragment, unless the token is
            # a real relative path into a parent directory
            if raw_token.startswith(".") and not raw_token.startswith("../"):
                continue
            token = raw_token[1:] if raw_token.startswith("@") else raw_token
            if token in EXTERNAL_MD:
                continue
            candidates = [path.parent / token, ROOT / token]
            if in_skill:
                candidates.append(owner / token)
            if token.startswith("../"):
                candidates.append(ROOT / token[3:])
            if "/" not in token:
                candidates.append(ROOT / "references" / token)
            for skill in skills:
                candidates.append(skill / token)
                candidates.append(skill / "references" / token)
            if any(candidate.exists() for candidate in candidates):
                continue
            retired = RETIRED_MD.get(token.rsplit("/", 1)[-1])
            if retired is None:
                findings.append(f"{rel}:{line}: referenced path {token} does not exist")
            elif rel not in retired[1]:
                findings.append(
                    f"{rel}:{line}: referenced path {token} was retired ({retired[0]})"
                )
    return findings


def rule_trigger_count(files: list[Path]) -> list[str]:
    """The shared trigger count is 2-4; no file may state another range."""
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        if fnmatch(rel.as_posix(), TRIGGER_COUNT_SKIP):
            continue
        text = read(path)
        for match in TRIGGER_COUNT_RE.finditer(text):
            low = match.group(1).lower()
            high = match.group(2).lower()
            pair = (
                int(low) if low.isdigit() else NUMBER_WORD_VALUES[low],
                int(high) if high.isdigit() else NUMBER_WORD_VALUES[high],
            )
            if pair != (2, 4):
                line = text.count("\n", 0, match.start()) + 1
                findings.append(
                    f"{rel}:{line}: trigger count '{match.group(0)}' is not 2-4"
                )
    return findings


def rule_provenance_enum(files: list[Path]) -> list[str]:
    """A backticked provenance value must be one of the five, spelled as the enum is."""
    findings = []
    for path in files:
        rel = path.relative_to(ROOT)
        for line, token in backticked_tokens(read(path)):
            for value in PROVENANCE_VALUES:
                if token != value and norm(token) == norm(value):
                    findings.append(f"{rel}:{line}: `{token}` should be `{value}`")
                    break

    discipline_path = ROOT / "references" / "data-discipline.md"
    if not discipline_path.is_file():
        findings.append("references/data-discipline.md is missing")
    else:
        body, _, heading_line = section_with_lines(read(discipline_path), "## Provenance")
        if not body:
            findings.append(
                f"references/data-discipline.md:{heading_line or 1}: no ## Provenance section"
            )
        else:
            text = "\n".join(body)
            for value in PROVENANCE_VALUES:
                if f"`{value}`" not in text:
                    findings.append(
                        f"references/data-discipline.md:{heading_line}: "
                        f"## Provenance does not list `{value}`"
                    )

    schema_path = ROOT / "references" / "state-card.schema.json"
    if not schema_path.is_file():
        findings.append("references/state-card.schema.json is missing")
    else:
        raw = schema_path.read_text(encoding="utf-8")
        try:
            schema = json.loads(raw)
        except json.JSONDecodeError as exc:
            findings.append(f"references/state-card.schema.json:1: is not valid JSON: {exc}")
        else:
            index = raw.find('"provenance"')
            line = 1 if index < 0 else raw.count("\n", 0, index) + 1
            enum = (schema.get("$defs") or {}).get("provenance", {}).get("enum")
            if enum != PROVENANCE_VALUES:
                findings.append(
                    f"references/state-card.schema.json:{line}: $defs.provenance.enum is "
                    f"{enum!r}, expected {PROVENANCE_VALUES!r}"
                )
    return findings


def rule_mode_matrix() -> list[str]:
    """The mode tables must agree with the state card schema and with the file tree."""
    routing_path = ROOT / "references" / "skill-routing.md"
    if not routing_path.is_file():
        return ["references/skill-routing.md is missing"]
    text = read(routing_path)
    findings = []

    schema_path = ROOT / "references" / "state-card.schema.json"
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"references/state-card.schema.json:1: is not readable: {exc}"]
    properties = schema.get("properties") or {}
    layer_names = set((properties.get("layers") or {}).get("properties") or {})
    mode_enum = (properties.get("mode") or {}).get("enum")
    if mode_enum is None:
        return ["references/state-card.schema.json:1: properties.mode has no enum"]

    sections = {
        "Research Desk Modes": "## Research Desk Modes",
        "Mode Matrix": "### Mode Matrix",
        "Mode Files": "### Mode Files",
    }
    bodies: dict[str, tuple[list[str], int, int]] = {}
    for name, heading in sections.items():
        body, start, heading_line = section_with_lines(text, heading)
        if not body:
            findings.append(
                f"references/skill-routing.md:{heading_line or 1}: no {heading} section"
            )
        bodies[name] = (body, start, heading_line)

    matrix_body, matrix_start, _ = bodies["Mode Matrix"]
    for number, cells in own_table_rows(matrix_body, matrix_start):
        if len(cells) < 3:
            continue
        mode = re.findall(r"`([^`\n]+)`", cells[0])
        owner = mode[0] if mode else "?"
        for index in (1, 2):
            for token in re.findall(r"`([^`\n]+)`", cells[index]):
                if token not in layer_names:
                    findings.append(
                        f"references/skill-routing.md:{number}: mode `{owner}` names layer "
                        f"`{token}`, which is not a property of the schema layers object"
                    )

    for name, (body, start, heading_line) in bodies.items():
        modes = set()
        for _, cells in own_table_rows(body, start):
            if cells:
                modes.update(re.findall(r"`([^`\n]+)`", cells[0]))
        if modes != set(mode_enum):
            findings.append(
                f"references/skill-routing.md:{heading_line}: the {name} table lists modes "
                f"{sorted(modes)}, but the schema mode enum is {sorted(mode_enum)}"
            )

    files_body, files_start, _ = bodies["Mode Files"]
    for number, cells in own_table_rows(files_body, files_start):
        for cell in cells:
            for token in re.findall(r"`([^`\n]+)`", cell):
                if "/" in token and token.endswith(".md") and not (ROOT / token).exists():
                    findings.append(
                        f"references/skill-routing.md:{number}: mode file {token} does not exist"
                    )

    cross_body, _, cross_line = section_with_lines(text, "## Cross-Cutting References")
    routed = set(re.findall(r"^\|\s*`(references/[a-z0-9-]+\.md)`", "\n".join(cross_body), re.M))
    for path in sorted((ROOT / "references").glob("*.md")):
        if path.name in ALWAYS_LOADED_REFERENCES:
            continue
        if f"references/{path.name}" not in routed:
            findings.append(
                f"references/skill-routing.md:{cross_line or 1}: references/{path.name} is "
                "not in the Cross-Cutting References table, so no mode or trigger loads it"
            )
    return findings


def rule_core_size_budget() -> list[str]:
    """The five always-on shared files stay inside their budgets.

    Every skill loads these five files, so their total is the fixed cost of any run. A
    file that grows past its budget has to give something back before it takes more.
    """
    findings = []
    total = 0
    for name, budget in CORE_FILE_BUDGETS.items():
        path = ROOT / "references" / name
        if not path.is_file():
            findings.append(f"references/{name} is missing")
            continue
        size = len(path.read_bytes())
        total += size
        if size > budget:
            findings.append(
                f"references/{name}: {size} bytes exceeds its budget of {budget}"
            )
    if total > CORE_TOTAL_BUDGET:
        findings.append(
            f"references: the five always-on files total {total} bytes, "
            f"over the budget of {CORE_TOTAL_BUDGET}"
        )
    return findings


# The two READMEs are maintained in parallel and the English one is the source of truth
# for the skill table and the example coverage. These three patterns read the lists that
# have to match in both.
README_COVERAGE_ROW_RE = re.compile(r"^\|\s*`([a-z0-9-]+)`\s*\|\s*`([^`]+)`\s*\|", re.M)
README_EXAMPLE_LINK_RE = re.compile(r"\((examples/[^)]+\.(?:html|pdf|png))\)")
README_COMMAND_RE = re.compile(
    r"^\s*(?:bash|python3)\s+((?:scripts|tools)/[\w./-]+\.(?:sh|py))", re.M
)


def _parity_item(item) -> str:
    return item if isinstance(item, str) else f"{item[0]} -> {item[1]}"


def rule_bilingual_parity() -> list[str]:
    """The two READMEs carry the same coverage rows, cases, and commands.

    The validator proves that each README maps every skill to a case that exists. It
    cannot tell that the Chinese README dropped a case link or still shows a command the
    English one replaced.
    """
    findings = []
    texts = {}
    for name in ("README.md", "README.zh-CN.md"):
        path = ROOT / name
        if not path.is_file():
            findings.append(f"{name} is missing")
            continue
        texts[name] = path.read_text(encoding="utf-8")
    if len(texts) < 2:
        return findings

    for label, pattern in (
        ("coverage row", README_COVERAGE_ROW_RE),
        ("example link", README_EXAMPLE_LINK_RE),
        ("command", README_COMMAND_RE),
    ):
        en_items = set(pattern.findall(texts["README.md"]))
        zh_items = set(pattern.findall(texts["README.zh-CN.md"]))
        for item in sorted(en_items - zh_items):
            findings.append(
                f"README.zh-CN.md: {label} {_parity_item(item)} is in README.md only"
            )
        for item in sorted(zh_items - en_items):
            findings.append(
                f"README.md: {label} {_parity_item(item)} is in README.zh-CN.md only"
            )
    return findings


# ---------------------------------------------------------------- v0.17 example rules

# The typeset examples are generated: the builder takes every figure from the state card
# and the band series, so a number in an example's table that neither carries is a hand
# edit or a literal in the builder. `examples/lens-vNNN-<case>.html` is built from
# `examples/data/<case>-state.json` and, when the case has a band, from
# `examples/data/<case>-band.csv`.
EXAMPLE_STEM_RE = re.compile(r"^lens-v\d+-(?P<case>.+)$")
# a language edition of a case carries the language after the case name and reads the same
# state card and band series: `lens-v019-chain-nvda.zh-CN.html` is `chain-nvda` in Chinese
EXAMPLE_LANGUAGE_RE = re.compile(r"\.(?:zh-CN|zh-TW|en-US|en-GB)$")

# A printed number is not glued to a letter, a dot, or an underscore on the left, and on
# the right only an ordinal or a unit suffix may follow. `FY2026`, `T1`, `S3`, `424B5`,
# `12b-25`, `CIK0001045810`, and `regime.real_10y` are identifiers the card carries too.
# A Han character does not count as a letter: a Chinese edition writes a number next to
# the word it counts (`18 个单季度`, `第89百分位`), so the classes below are word characters
# that are not Han ideographs, `[^\W一-鿿]`, with a dot on the left.
NUMBER_TOKEN_RE = re.compile(
    r"(?<![^\W一-鿿.])[−+-]?\d[\d,]*(?:\.\d+)?(?:st|nd|rd|th|pp|bps|x)?(?![^\W一-鿿])"
)
# the header of a value column, and the series labels a Chinese edition prints for the same
# band columns as the English ones
VALUE_HEADERS = ("Value", "值")
BAND_COLUMN_ALIASES = {"市盈率ttm": "pe", "下轨p20": "lower", "上轨p80": "upper"}
NUMBER_SUFFIX_RE = re.compile(r"(?:st|nd|rd|th|pp|bps|x)$")
# the whitelisted forms: an ISO date, a version label, a section number, a page reference
ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
VERSION_LABEL_RE = re.compile(r"\bv\d+(?:\.\d+)+\b")
SECTION_NUMBER_RE = re.compile(r"(?:\bSection\s+|§\s*)\d+(?:\.\d+)*", re.IGNORECASE)
PAGE_REFERENCE_RE = re.compile(r"\b(?:p\.|pp\.|pages?)\s*\d+(?:\s*[-–]\s*\d+)?", re.IGNORECASE)
# a dash with spaces on both sides between two digits is a range, not a minus sign
RANGE_DASH_RE = re.compile(r"(?<=\d)\s+[-–—]\s+(?=\d)")
# the release label an example prints lives in the cover's meta block
COVER_META_RE = re.compile(r'<div class="cover-meta">(.*?)</div>', re.DOTALL)


def example_number_tokens(text: str) -> list[str]:
    """The numbers a cell prints, once the whitelisted forms are removed."""
    for pattern in (ISO_DATE_RE, VERSION_LABEL_RE, SECTION_NUMBER_RE, PAGE_REFERENCE_RE):
        text = pattern.sub(" ", text)
    return NUMBER_TOKEN_RE.findall(RANGE_DASH_RE.sub(" to ", text))


def number_value(token: str) -> float:
    """The value of a printed token: `1,814.6`, `−59.5`, `89th`, and `+43.4pp` all parse."""
    digits = NUMBER_SUFFIX_RE.sub("", token.replace(",", "").replace("−", "-"))
    return float(digits)


def number_decimals(token: str) -> int:
    digits = NUMBER_SUFFIX_RE.sub("", token.replace(",", ""))
    return len(digits.split(".")[1]) if "." in digits else 0


def number_matches(token: str, candidates) -> bool:
    """True when `token` is one of `candidates` rounded to the precision it prints."""
    printed = number_value(token)
    tolerance = 0.5 * 10 ** (-number_decimals(token)) + 1e-9
    return any(abs(printed - candidate) <= tolerance for candidate in candidates)


def card_number_candidates(card) -> list[float]:
    """Every number the card carries: its numeric leaves and the numbers in its strings."""
    candidates: list[float] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            for item in node.values():
                walk(item)
        elif isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, bool):
            return
        elif isinstance(node, (int, float)):
            candidates.append(float(node))
        elif isinstance(node, str):
            candidates.extend(number_value(token) for token in example_number_tokens(node))

    walk(card)
    return candidates


def band_series(path: Path) -> tuple[dict[str, dict[str, str]], list[str]]:
    """The band CSV as ({date: row}, column names)."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        names = list(reader.fieldnames or [])
        if "date" not in names:
            raise ValueError("the band series has no date column")
        return {row["date"]: row for row in reader if row.get("date")}, names


def band_column(label: str, names: list[str]) -> str | None:
    """The band column a chart series label reads: `PE(TTM)` -> `pe`, `Lower band P20` -> `lower`,
    `市盈率(TTM)` -> `pe`, `下轨 P20` -> `lower`."""
    key = re.sub(r"[\W_]+", "", label.lower())
    alias = BAND_COLUMN_ALIASES.get(key)
    if alias is not None and alias in names:
        return alias
    exact = [name for name in names if name.replace("_", "") == key]
    if exact:
        return exact[0]
    prefixes = sorted((name for name in names if key.startswith(name.replace("_", ""))), key=len)
    return prefixes[0] if prefixes else None


class ExampleTables(HTMLParser):
    """Collect every table of an example as (is_chart_data_table, rows of (line, text))."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[tuple[bool, list[list]]] = []
        self.rows: list[list] | None = None
        self.chart = False
        self.cell: list[str] | None = None
        self.cell_line = 0

    def close_cell(self) -> None:
        if self.cell is not None and self.rows:
            self.rows[-1][-1] = (self.cell_line, " ".join("".join(self.cell).split()))
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag in ("table", "tr", "td", "th"):
            self.close_cell()
        attributes = dict(attrs)
        if tag == "table":
            self.rows = []
            self.chart = attributes.get("data-folio-data-table") == "true"
        elif tag == "tr" and self.rows is not None:
            self.rows.append([])
        elif tag in ("td", "th") and self.rows:
            self.cell = []
            self.cell_line = self.getpos()[0]
            self.rows[-1].append(self.cell)
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("td", "th", "table"):
            self.close_cell()
        if tag == "table" and self.rows is not None:
            self.tables.append((self.chart, self.rows))
            self.rows = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def rule_example_numbers_traceable() -> list[str]:
    """Every number an example prints in a table comes from its state card or band series.

    A chart's accessible data table is checked against the band series at the same date and
    series. A row keyed by a card figure must print that figure's own value, not merely a
    number the card happens to carry somewhere else, so that changing the card without
    rebuilding the example is caught. A language edition of a case is checked against the
    same card and band series as the case it translates.
    """
    findings = []
    for path in sorted((ROOT / "examples").glob("*.html")):
        rel = path.relative_to(ROOT)
        stem = EXAMPLE_STEM_RE.match(path.stem)
        case = EXAMPLE_LANGUAGE_RE.sub("", stem.group("case") if stem else path.stem)
        card_rel = Path("examples") / "data" / f"{case}-state.json"
        card_path = ROOT / card_rel
        if not card_path.is_file():
            findings.append(f"{rel}:1: no state card at {card_rel.as_posix()}")
            continue
        try:
            card = json.loads(card_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            findings.append(f"{card_rel.as_posix()}:1: is not readable: {exc}")
            continue
        figures = {
            item.get("figure"): item
            for item in card.get("core_figures") or []
            if isinstance(item, dict)
        }
        candidates = card_number_candidates(card)

        band_rel = Path("examples") / "data" / f"{case}-band.csv"
        band_path = ROOT / band_rel
        band: dict[str, dict[str, str]] | None = None
        band_names: list[str] = []
        if band_path.is_file():
            try:
                band, band_names = band_series(band_path)
            except (OSError, csv.Error, ValueError) as exc:
                findings.append(f"{band_rel.as_posix()}:1: is not readable: {exc}")

        parser = ExampleTables()
        parser.feed(read(path))
        for index, (chart, rows) in enumerate(parser.tables, start=1):
            if not rows:
                continue
            header = [text for _, text in rows[0]]
            label = " | ".join(header)[:60]
            value_column = next(
                (header.index(name) for name in VALUE_HEADERS if name in header), None
            )
            unnamed: set[int] = set()
            for row in rows[1:]:
                if not row:
                    continue
                source: dict[str, str] = {}
                if chart:
                    line, date = row[0]
                    if band is None:
                        findings.append(
                            f"{rel}:{line}: the chart data table in table {index} has no "
                            f"band series at {band_rel.as_posix()}"
                        )
                        break
                    source = band.get(date) or {}
                    if not source:
                        findings.append(
                            f"{rel}:{line}: chart row {date!r} is not a date in "
                            f"{band_rel.as_posix()}"
                        )
                        continue
                for column, (line, text) in enumerate(row):
                    tokens = example_number_tokens(text)
                    if chart:
                        if column == 0:
                            continue
                        series = band_column(header[column], band_names)
                        if series is None:
                            if column not in unnamed:
                                unnamed.add(column)
                                findings.append(
                                    f"{rel}:{line}: chart column {header[column]!r} does not "
                                    f"name a column of {band_rel.as_posix()}"
                                )
                            continue
                        try:
                            expected_band = float(source[series])
                        except (KeyError, TypeError, ValueError):
                            expected_band = None
                        for token in tokens:
                            if expected_band is None or not number_matches(token, [expected_band]):
                                findings.append(
                                    f"{rel}:{line}: chart value {token} for {header[column]!r} "
                                    f"on {date} is not {source.get(series)!r} in "
                                    f"{band_rel.as_posix()}"
                                )
                        continue

                    figure = None
                    if value_column is not None and column == value_column:
                        figure = figures.get(row[0][1])
                    if figure is not None:
                        key = row[0][1]
                        expected = figure.get("value")
                        if isinstance(expected, str):
                            if expected not in text:
                                findings.append(
                                    f"{rel}:{line}: {key} prints {text!r} but the card's "
                                    f"figure is {expected!r}"
                                )
                            continue
                        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
                            if not tokens:
                                findings.append(
                                    f"{rel}:{line}: {key} prints no number but the card's "
                                    f"figure is {expected!r}"
                                )
                            for token in tokens:
                                if not number_matches(token, [float(expected)]):
                                    findings.append(
                                        f"{rel}:{line}: {key} prints {token} but the card's "
                                        f"figure is {expected!r}"
                                    )
                            continue

                    for token in tokens:
                        if not number_matches(token, candidates):
                            findings.append(
                                f"{rel}:{line}: {token} in table {index} ({label}) is not in "
                                f"{card_rel.as_posix()}"
                            )
    return findings


def rule_example_version_label() -> list[str]:
    """The release label an example prints on its cover is the one in `VERSION`."""
    version_path = ROOT / "VERSION"
    if not version_path.is_file():
        return ["VERSION is missing"]
    release = "v" + version_path.read_text(encoding="utf-8").strip()
    findings = []
    for path in sorted((ROOT / "examples").glob("*.html")):
        rel = path.relative_to(ROOT)
        text = read(path)
        match = COVER_META_RE.search(text)
        if not match:
            findings.append(f"{rel}:1: no cover-meta block carries the release label")
            continue
        labels = sorted(set(VERSION_LABEL_RE.findall(match.group(1))))
        if labels != [release]:
            line = text.count("\n", 0, match.start()) + 1
            findings.append(f"{rel}:{line}: the cover's release label is {labels}, not {release}")
    return findings


RULES = [
    ("agent-entrypoint", rule_agent_entrypoint),
    ("skill-skeleton", rule_skeleton),
    ("cross-cutting-count", rule_cross_cutting_count),
    ("label-vocabulary", rule_label_vocabulary),
    ("vocabulary-crosswalk", rule_vocabulary_crosswalk),
    ("mode-matrix", rule_mode_matrix),
    ("core-size-budget", rule_core_size_budget),
    ("bilingual-parity", rule_bilingual_parity),
    ("example-numbers-traceable", rule_example_numbers_traceable),
    ("example-version-label", rule_example_version_label),
]

FILE_RULES = [
    ("label-spelling", rule_label_spelling),
    ("freshness-enum", rule_freshness_enum),
    ("retired-terms", rule_retired_terms),
    ("script-paths", rule_script_paths),
    ("label-grammar", rule_label_grammar),
    ("invented-label", rule_invented_label),
    ("label-migration-only", rule_label_migration_only),
    ("md-path-resolution", rule_md_path_resolution),
    ("trigger-count", rule_trigger_count),
    ("provenance-enum", rule_provenance_enum),
]


def main() -> int:
    files = scanned_files()
    findings: list[tuple[str, str]] = []
    for name, rule in RULES:
        for item in rule():
            findings.append((name, item))
    for name, rule in FILE_RULES:
        for item in rule(files):
            findings.append((name, item))

    total = len(RULES) + len(FILE_RULES)
    for name, item in findings:
        print(f"DRIFT [{name}] {item}")
    if findings:
        print(f"{len(findings)} drift item(s) across {total} rules")
        return 1
    print(f"0 drift across {total} rules; {len(files)} files scanned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
