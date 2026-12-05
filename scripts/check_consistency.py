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

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {
    ".git",
    ".codex",
    "__pycache__",
    "dist",
    "node_modules",
    "reports",
    "research-log",
    "tmp",
}
SCAN_SUFFIXES = {".md", ".py", ".html", ".sh"}
SKIP_FILES = {Path("scripts/check_consistency.py")}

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
# `evidence-gap` is checked only when backticked: "evidence gap" and "evidence gaps"
# are ordinary English and appear in prose that does not name the label.
LABEL_PATTERNS = {
    "monitor closely": r"monitor[\s-]+closely",
    "event watch": r"event[\s-]+watch",
    "hold/watch": r"hold\s*/\s*watch",
    "add-candidate watch": r"add[\s-]+candidate[\s-]+watch",
    "high-priority watch": r"high[\s-]+priority[\s-]+watch",
    "trim-review": r"trim[\s-]+review",
    "exit-review": r"exit[\s-]+review",
}
BACKTICK_ONLY_LABELS = {
    "evidence-gap": r"evidence[\s-]+gap",
}
LABELS = set(LABEL_PATTERNS) | set(BACKTICK_ONLY_LABELS) | {"avoid"}

GRADES = {"Fresh", "Lagged", "Stale", "Undated", "Unavailable"}

RETIRED = [
    r"watchlist language",
    r"move down one step",
]
# a historical record is allowed to quote what it removed
RETIRED_ALLOWED = {Path("CHANGELOG.md"), Path("AGENTS.md"), Path("docs/verification.md")}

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


def section(text: str, heading: str) -> str:
    """Return the body of a ## or ### section up to the next heading of any level."""
    lines = text.splitlines()
    start = None
    level = None
    for index, line in enumerate(lines):
        if line.strip() == heading:
            start = index + 1
            level = len(line) - len(line.lstrip("#"))
            break
    if start is None:
        return ""
    body = []
    for line in lines[start:]:
        stripped = line.lstrip("#")
        depth = len(line) - len(stripped)
        if line.startswith("#") and depth <= level:
            break
        body.append(line)
    return "\n".join(body)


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


RULES = [
    ("agent-entrypoint", rule_agent_entrypoint),
    ("skill-skeleton", rule_skeleton),
    ("cross-cutting-count", rule_cross_cutting_count),
    ("label-vocabulary", rule_label_vocabulary),
]


def main() -> int:
    files = scanned_files()
    findings: list[tuple[str, str]] = []
    for name, rule in RULES:
        for item in rule():
            findings.append((name, item))
    for name, rule in (
        ("label-spelling", rule_label_spelling),
        ("freshness-enum", rule_freshness_enum),
        ("retired-terms", rule_retired_terms),
        ("script-paths", rule_script_paths),
    ):
        for item in rule(files):
            findings.append((name, item))

    for name, item in findings:
        print(f"DRIFT [{name}] {item}")
    if findings:
        print(f"{len(findings)} drift item(s) across {len(RULES) + 4} rules")
        return 1
    print(f"0 drift across {len(RULES) + 4} rules; {len(files)} files scanned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
