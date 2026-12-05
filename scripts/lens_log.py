#!/usr/bin/env python3
"""Research log and calibration layer for lens.

Standard library only, Python 3.9+, no network. The log is on by default: every run
that produces a research label writes its state card to `research-log/runs/<run_id>.json`
before the output is presented. The card is the single source of truth; the calibration
rows in `research-log/calibration.jsonl` are derived from it and are append-only.

    python3 scripts/lens_log.py init
    python3 scripts/lens_log.py write <run_id> --card card.json
    python3 scripts/lens_log.py validate card.json
    python3 scripts/lens_log.py append <run_id>
    python3 scripts/lens_log.py close <run_id> --outcome right
    python3 scripts/lens_log.py due [--as-of YYYY-MM-DD] [--ticker T]
    python3 scripts/lens_log.py report --quarter 2026Q4
    python3 scripts/lens_log.py render <run_id>

Requested data goes to stdout; notices and errors go to stderr. Exit 0 on success, 1 on a
validation or logic failure, 2 on usage or unreadable input. While
`research-log/disabled` exists, `write`, `append`, and `close` do nothing, print one line
on stderr, and exit 0.

The log root defaults to `research-log/` in the current working directory. `--root DIR`
(before or after the subcommand) or the `LENS_LOG_DIR` environment variable overrides it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mini_schema import UnsupportedSchema, load_schema, validate, validate_card  # noqa: E402

RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
QUARTER_RE = re.compile(r"^(\d{4})Q([1-4])$")

# The label vocabulary, strongest first. Mirrors references/label-vocabulary.json.
STANCES = ("add-candidate", "hold", "trim-review", "exit-review", "avoid")
CONVICTIONS = ("high", "medium", "low")
EVIDENCE = ("complete", "partial", "gap")
CONTINGENCIES = ("standing", "event-dated")
SHORT_FLAG = "short-candidate"
LABEL_KEYS = ("stance", "conviction", "evidence", "contingency", "short")

# Stance outcome. A directional stance is judged on benchmark-relative return inside the
# label's own horizon; `hold` has no direction, so it carries a process result.
DIRECTIONAL_OUTCOMES = ("right", "wrong", "mixed", "no_move", "not_observable")
HOLD_OUTCOMES = ("intact", "triggered", "unresolved")
ALL_OUTCOMES = DIRECTIONAL_OUTCOMES + HOLD_OUTCOMES

# outcome_by.contingency: did the awaited event arrive, and did it move the stance.
CONTINGENCY_OUTCOMES = ("event-held", "event-moved", "event-missed", "event-pending")

# error_source. The thirteen research-error classes of the v0.14 file, unchanged. See
# references/calibration.md, `Error Attribution`, for the mapping from the seven coarser
# post-trade categories. An execution failure fits none of the thirteen and is recorded
# with `error_source` null and named in `rule_change`.
ERROR_SOURCES = (
    "fundamental",
    "valuation",
    "implied-expectation",
    "earnings-quality",
    "capital-allocation",
    "timing",
    "market-regime",
    "data-quality",
    "event-pricing",
    "portfolio-correlation",
    "base-rate",
    "credit-funding",
    "decay",
)

# Schema-1 label string -> (stance, conviction, evidence, contingency, short). Mirrors
# the Retired Labels table in references/label-migration.md. A dimension the retired
# label did not fix stays null; a string that is not in the table is kept in `label_raw`
# and the row's label becomes null. `monitor closely` and `evidence-gap` read as "any
# stance", so their stance stays null rather than being guessed as `hold`.
LABEL_MIGRATION = {
    "high-priority watch": ("add-candidate", "high", None, None, None),
    "add-candidate watch": ("add-candidate", "medium", None, None, None),
    "hold/watch": ("hold", None, None, None, None),
    "monitor closely": (None, "low", None, None, None),
    "event watch": ("hold", None, None, "event-dated", None),
    "trim-review": ("trim-review", None, None, None, None),
    "exit-review": ("exit-review", None, None, None, None),
    "avoid": ("avoid", None, None, None, None),
    "evidence-gap": (None, "low", "gap", None, None),
}

# A share is printed only for a group with at least this many measurable outcomes.
MIN_RATE_SAMPLE = 5

LOG_README = """# research-log

This directory is the lens research log. It is gitignored and stays on this machine.

- `runs/<run_id>.json` — one research state card per run, written before the output is
  presented. The card is the single source of truth; there are no per-company narrative
  files. `scripts/lens_log.py render <run_id>` produces a Markdown view when a human
  needs one.
- `calibration.jsonl` — derived calibration rows, one JSON object per line, append-only.
  `scripts/lens_log.py append <run_id>` writes the open row from the card;
  `scripts/lens_log.py close <run_id> --outcome ...` appends the status change.
- `disabled` — create this file to turn the log off. While it exists, `write`, `append`,
  and `close` do nothing.

The log stores the ticker, dates, question, mode, layer reads, label, bounds, triggers,
source pool, core figures, and aggregate portfolio exposure only. It never stores weight
detail, cost basis, account information, or personal data.

    python3 scripts/lens_log.py due
    python3 scripts/lens_log.py render <run_id>
    python3 scripts/lens_log.py report --quarter 2026Q4

To clear everything: `rm -rf research-log/`
"""

ROW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema", "id", "logged_at", "ticker", "mode", "label", "horizon_days",
        "review_due", "binding_constraint", "triggers", "status", "outcome",
        "outcome_by", "error_source", "decay_action", "rule_change", "closed_at",
        "excess_return_pct", "threshold_pct", "benchmark",
    ],
    "properties": {
        "schema": {"const": 2},
        "id": {"type": "string", "minLength": 1},
        "logged_at": {"$ref": "#/$defs/date"},
        "ticker": {"type": ["string", "null"]},
        "mode": {"enum": ["quick", "full", "event", "portfolio"]},
        "label": {
            "type": "object",
            "additionalProperties": False,
            "required": list(LABEL_KEYS),
            "properties": {
                "stance": {"enum": list(STANCES)},
                "conviction": {"enum": list(CONVICTIONS)},
                "evidence": {"enum": list(EVIDENCE)},
                "contingency": {"enum": list(CONTINGENCIES)},
                "short": {"enum": [SHORT_FLAG, None]},
            },
        },
        "horizon_days": {"type": "integer", "minimum": 1},
        "review_due": {"$ref": "#/$defs/date"},
        "binding_constraint": {"type": "string", "minLength": 1},
        "triggers": {"type": "array", "items": {"$ref": "#/$defs/trigger"}},
        "status": {"enum": ["open", "reviewed"]},
        "outcome": {"enum": list(ALL_OUTCOMES) + [None]},
        "outcome_by": {
            "type": "object",
            "additionalProperties": False,
            "required": ["stance", "conviction", "evidence", "contingency"],
            "properties": {
                "stance": {"enum": list(ALL_OUTCOMES) + [None]},
                "conviction": {"enum": list(CONVICTIONS) + [None]},
                "evidence": {"enum": list(EVIDENCE) + [None]},
                "contingency": {"enum": list(CONTINGENCY_OUTCOMES) + [None]},
            },
        },
        "error_source": {"enum": list(ERROR_SOURCES) + [None]},
        "decay_action": {"type": ["string", "null"], "minLength": 1},
        "rule_change": {"type": ["string", "null"], "minLength": 1},
        "closed_at": {"type": ["string", "null"], "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
        "excess_return_pct": {"type": ["number", "null"]},
        "threshold_pct": {"type": ["number", "null"]},
        "benchmark": {"type": ["string", "null"], "minLength": 1},
    },
    "$defs": {
        "date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
        "trigger": {
            "type": "object",
            "additionalProperties": False,
            "required": ["metric", "threshold", "window", "direction", "tests"],
            "properties": {
                "metric": {"type": "string", "minLength": 1},
                "threshold": {"type": "string", "minLength": 1},
                "window": {"type": "string", "minLength": 1},
                "direction": {"enum": ["upgrade", "downgrade", "exit-review"]},
                "tests": {"type": "string", "minLength": 1},
            },
        },
    },
}


class UsageError(Exception):
    """The command line is wrong; exit 2."""


class InputError(Exception):
    """An input cannot be read or parsed; exit 2."""


class LogicError(Exception):
    """The request is well formed but must be refused; exit 1."""


# --------------------------------------------------------------------------------------
# small helpers


def _display(path: Path) -> str:
    return path.as_posix()


def _notice(message: str) -> None:
    print(f"notice: {message}", file=sys.stderr)


def _error(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)


def _cell(value) -> str:
    """Format a value for one Markdown table cell."""
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple)):
        text = ", ".join(str(item) for item in value)
    elif isinstance(value, dict):
        text = ", ".join(f"{key}={item}" for key, item in value.items())
    else:
        text = str(value)
    text = " ".join(text.split())
    return text.replace("|", "\\|") or "—"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _parse_date(text, where: str = "date") -> date:
    if not isinstance(text, str) or not DATE_RE.match(text):
        raise InputError(f"{where} {text!r} is not a YYYY-MM-DD date")
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise InputError(f"{where} {text!r} is not a real date: {exc}") from exc


def _check_run_id(run_id: str) -> None:
    if not RUN_ID_RE.match(run_id):
        raise UsageError(f"run_id {run_id!r} must match {RUN_ID_RE.pattern}")


def _read_json(path: Path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {_display(Path(path))}: {exc}") from exc
    try:
        return json.loads(text)
    except ValueError as exc:
        raise InputError(f"{_display(Path(path))} is not valid JSON: {exc}") from exc


def _card_errors(card) -> list[str]:
    """Validate a card against references/state-card.schema.json."""
    try:
        schema = load_schema()
    except (OSError, ValueError, UnsupportedSchema) as exc:
        raise InputError(f"cannot read references/state-card.schema.json: {exc}") from exc
    return validate(card, schema)


def _row_errors(row) -> list[str]:
    return validate(row, ROW_SCHEMA)


def default_root() -> Path:
    env = os.environ.get("LENS_LOG_DIR")
    if env:
        return Path(env)
    return Path.cwd() / "research-log"


def _disabled(root: Path) -> bool:
    marker = root / "disabled"
    if marker.exists():
        _notice(f"{_display(marker)} exists; the research log is off and nothing was written")
        return True
    return False


def ensure_layout(root: Path) -> list[Path]:
    """Create the parts of the log layout that are missing; return what was created."""
    created: list[Path] = []
    if not root.exists():
        root.mkdir(parents=True)
        created.append(root)
    runs = root / "runs"
    if not runs.is_dir():
        runs.mkdir(parents=True, exist_ok=True)
        created.append(runs)
    log = root / "calibration.jsonl"
    if not log.exists():
        log.write_text("", encoding="utf-8")
        created.append(log)
    readme = root / "README.md"
    if not readme.exists():
        readme.write_text(LOG_README, encoding="utf-8")
        created.append(readme)
    return created


# --------------------------------------------------------------------------------------
# calibration rows


def derive_row(card: dict, run_id: str) -> dict:
    """Derive the open calibration row of a validated state card."""
    label = card["label"]
    return {
        "schema": 2,
        "id": run_id,
        "logged_at": card["as_of"],
        "ticker": card.get("ticker"),
        "mode": card["mode"],
        "label": {key: label[key] for key in LABEL_KEYS},
        "horizon_days": label["horizon_days"],
        "review_due": label["review_due"],
        "binding_constraint": label["binding_constraint"],
        "triggers": card["triggers"],
        "status": "open",
        "outcome": None,
        "outcome_by": {"stance": None, "conviction": None, "evidence": None, "contingency": None},
        "error_source": None,
        "decay_action": None,
        "rule_change": None,
        "closed_at": None,
        "excess_return_pct": None,
        "threshold_pct": None,
        "benchmark": None,
    }


def read_raw_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"cannot read {_display(path)}: {exc}") from exc
    rows = []
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise InputError(f"{_display(path)}:{number}: not valid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise InputError(f"{_display(path)}:{number}: a calibration row must be an object")
        rows.append(row)
    return rows


def normalize_row(row: dict) -> dict:
    """Return a schema-2 shaped view of a row, keeping every field it already had.

    A schema-1 row carries `label` as a string; it is mapped through the retired-label
    table and the original string is kept in `label_raw`. A string that cannot be mapped
    leaves `label` null and is still kept in `label_raw`.
    """
    out = dict(row)
    out.setdefault("schema", 1)
    label = out.get("label")
    if isinstance(label, str):
        out["label_raw"] = label
        mapped = LABEL_MIGRATION.get(label)
        out["label"] = dict(zip(LABEL_KEYS, mapped)) if mapped else None
    elif isinstance(label, dict):
        out["label"] = {key: label.get(key) for key in LABEL_KEYS}
    else:
        out["label"] = None
    outcome_by = out.get("outcome_by")
    out["outcome_by"] = outcome_by if isinstance(outcome_by, dict) else {}
    return out


def read_rows(path: Path) -> list[dict]:
    return [normalize_row(row) for row in read_raw_rows(path)]


def latest_rows(rows: list[dict]) -> dict:
    """The latest row per id; earlier rows are history."""
    latest: dict = {}
    for row in rows:
        key = row.get("id")
        if isinstance(key, str):
            latest[key] = row
    return latest


def append_row(root: Path, row: dict) -> None:
    ensure_layout(root)
    with open(root / "calibration.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _label_value(row: dict, key: str):
    label = row.get("label")
    return label.get(key) if isinstance(label, dict) else None


def _is_directional(label) -> bool:
    """A directional stance, or a label that carries the short flag."""
    if not isinstance(label, dict):
        return False
    return label.get("stance") != "hold" or label.get("short") == SHORT_FLAG


def _allowed_outcomes(label) -> tuple:
    return DIRECTIONAL_OUTCOMES if _is_directional(label) else HOLD_OUTCOMES


# --------------------------------------------------------------------------------------
# init


def cmd_init(args, root: Path) -> int:
    created = ensure_layout(root)
    for path in (root, root / "runs", root / "calibration.jsonl", root / "README.md"):
        print(_display(path))
    if root in created:
        _notice(
            f"created {_display(root)}; the research log is on by default "
            f"(create {_display(root / 'disabled')} to turn it off)"
        )
    elif created:
        _notice("created " + ", ".join(_display(path) for path in created))
    return 0


# --------------------------------------------------------------------------------------
# write


def _read_card_argument(path):
    if path:
        return _read_json(Path(path))
    if sys.stdin.isatty():
        raise UsageError("pass --card PATH or pipe the card on stdin")
    text = sys.stdin.read()
    if not text.strip():
        raise InputError("no card on stdin")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise InputError(f"stdin is not valid JSON: {exc}") from exc


def cmd_write(args, root: Path) -> int:
    if _disabled(root):
        return 0
    _check_run_id(args.run_id)
    card = _read_card_argument(args.card)
    errors = _card_errors(card)
    if errors:
        for message in errors:
            _error(message)
        return 1
    if card.get("run_id") != args.run_id:
        raise LogicError(
            f"the card's run_id is {card.get('run_id')!r} but {args.run_id!r} was requested"
        )
    target = root / "runs" / f"{args.run_id}.json"
    if target.exists() and not args.force:
        raise LogicError(f"{_display(target)} already exists; pass --force to replace it")
    created = ensure_layout(root)
    target.write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(_display(target))
    if root in created:
        _notice(
            f"created {_display(root)} and wrote {_display(target)}; this run is now in the "
            f"research log (create {_display(root / 'disabled')} to turn it off)"
        )
    elif created:
        _notice("created " + ", ".join(_display(path) for path in created))
    return 0


# --------------------------------------------------------------------------------------
# validate


def cmd_validate(args, root: Path) -> int:
    card = _read_json(Path(args.card))
    try:
        errors = validate_card(card)
    except (OSError, ValueError, UnsupportedSchema) as exc:
        raise InputError(f"cannot read references/state-card.schema.json: {exc}") from exc
    for message in errors:
        print(message)
    return 1 if errors else 0


# --------------------------------------------------------------------------------------
# append


def _load_card(root: Path, run_id: str):
    path = root / "runs" / f"{run_id}.json"
    if not path.exists():
        raise InputError(f"{_display(path)} does not exist; write the state card first")
    card = _read_json(path)
    errors = _card_errors(card)
    if errors:
        for message in errors:
            _error(f"{_display(path)}: {message}")
        raise LogicError(f"{_display(path)} does not satisfy the state card schema")
    return card


def cmd_append(args, root: Path) -> int:
    if _disabled(root):
        return 0
    _check_run_id(args.run_id)
    card = _load_card(root, args.run_id)
    row = derive_row(card, args.run_id)
    errors = _row_errors(row)
    if errors:
        for message in errors:
            _error(message)
        return 1
    if any(row.get("id") == args.run_id for row in read_raw_rows(root / "calibration.jsonl")):
        _notice(f"{args.run_id} already has a calibration row; nothing appended")
        return 0
    append_row(root, row)
    print(json.dumps(row, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------------------
# close


def _parse_outcome_by(text):
    allowed = {
        "stance": ALL_OUTCOMES,
        "conviction": CONVICTIONS,
        "evidence": EVIDENCE,
        "contingency": CONTINGENCY_OUTCOMES,
    }
    out: dict = {}
    if not text:
        return out
    for item in text.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise UsageError(f"--outcome-by expects key=value pairs, got {item!r}")
        key, value = (part.strip() for part in item.split("=", 1))
        if key not in allowed:
            raise UsageError(
                f"--outcome-by key {key!r} must be one of {', '.join(sorted(allowed))}"
            )
        if value not in allowed[key]:
            raise UsageError(
                f"--outcome-by {key}={value!r} must be one of {', '.join(allowed[key])}"
            )
        out[key] = value
    return out


def cmd_close(args, root: Path) -> int:
    if _disabled(root):
        return 0
    _check_run_id(args.run_id)
    card = _load_card(root, args.run_id)
    label = card["label"]
    allowed = _allowed_outcomes(label)
    if args.outcome not in allowed:
        raise LogicError(
            f"{args.run_id} has stance {label['stance']!r}; its outcome must be one of "
            f"{', '.join(allowed)}"
        )
    outcome_by = _parse_outcome_by(args.outcome_by)
    if "stance" in outcome_by and outcome_by["stance"] != args.outcome:
        raise LogicError("--outcome-by stance=... must match --outcome")
    if "contingency" in outcome_by and label["contingency"] != "event-dated":
        raise LogicError(
            "outcome_by.contingency applies only to a label with contingency event-dated"
        )
    closed_at = args.closed_at or date.today().isoformat()
    _parse_date(closed_at, "--closed-at")

    row = derive_row(card, args.run_id)
    row["status"] = "reviewed"
    row["outcome"] = args.outcome
    row["outcome_by"]["stance"] = args.outcome
    for key in ("conviction", "evidence", "contingency"):
        if key in outcome_by:
            row["outcome_by"][key] = outcome_by[key]
    row["error_source"] = args.error_source
    row["decay_action"] = args.decay_action
    row["rule_change"] = args.rule_change
    row["closed_at"] = closed_at
    row["excess_return_pct"] = args.excess_return
    row["threshold_pct"] = args.threshold
    row["benchmark"] = args.benchmark
    errors = _row_errors(row)
    if errors:
        for message in errors:
            _error(message)
        return 1

    previous = [item for item in read_raw_rows(root / "calibration.jsonl")
                if item.get("id") == args.run_id]
    if previous and previous[-1] == row:
        _notice(f"{args.run_id} is already closed with this row; nothing appended")
        return 0
    append_row(root, row)
    print(json.dumps(row, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------------------
# due


def cmd_due(args, root: Path) -> int:
    as_of = _parse_date(args.as_of, "--as-of") if args.as_of else date.today()
    closed = {
        row.get("id")
        for row in read_rows(root / "calibration.jsonl")
        if row.get("status") == "reviewed"
    }
    runs = root / "runs"
    entries = []
    if runs.is_dir():
        for path in sorted(runs.glob("*.json")):
            run_id = path.stem
            if run_id in closed:
                continue
            card = _read_json(path)
            label = card.get("label") if isinstance(card, dict) else None
            review_due = label.get("review_due") if isinstance(label, dict) else None
            if not isinstance(review_due, str) or not DATE_RE.match(review_due):
                _notice(f"{_display(path)} has no label.review_due; skipped")
                continue
            due = _parse_date(review_due, f"{_display(path)} label.review_due")
            if due > as_of:
                continue
            ticker = card.get("ticker")
            if args.ticker and (ticker or "").upper() != args.ticker.upper():
                continue
            entries.append((due, run_id, ticker, card, path))
    if not entries:
        print(f"No runs are due for review as of {as_of.isoformat()}.")
        return 0
    entries.sort(key=lambda item: (item[0], item[1]))
    print(f"Runs due for review as of {as_of.isoformat()}:")
    rows = []
    for due, run_id, ticker, card, path in entries:
        rows.append([
            _cell(run_id),
            _cell(ticker),
            _cell(due.isoformat()),
            str((as_of - due).days),
            _cell(_horizon_state(card, as_of)),
        ])
    for line in _table(["Run", "Ticker", "Review due", "Overdue (days)", "Horizon"], rows):
        print(line)
    return 0


def _horizon_state(card: dict, as_of: date) -> str:
    """`expired` once the label's own horizon has elapsed without a close row."""
    label = card.get("label") if isinstance(card, dict) else None
    horizon = label.get("horizon_days") if isinstance(label, dict) else None
    logged_at = card.get("as_of") if isinstance(card, dict) else None
    if not isinstance(horizon, int) or isinstance(horizon, bool):
        return "unknown"
    if not isinstance(logged_at, str) or not DATE_RE.match(logged_at):
        return "unknown"
    try:
        end = date.fromisoformat(logged_at) + timedelta(days=horizon)
    except ValueError:
        return "unknown"
    return "expired" if as_of > end else "open"


# --------------------------------------------------------------------------------------
# report


def _quarter_bounds(year: int, quarter: int):
    start_month = 3 * (quarter - 1) + 1
    start = date(year, start_month, 1)
    if start_month + 3 > 12:
        end = date(year, 12, 31)
    else:
        end = date(year, start_month + 3, 1) - timedelta(days=1)
    return start, end


def _measurable(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row.get("outcome") is not None]


def _directional(rows: list[dict]) -> list[dict]:
    return [row for row in _measurable(rows) if _is_directional(row.get("label"))]


def _outcome_counts(rows: list[dict]) -> dict:
    counts = {value: 0 for value in DIRECTIONAL_OUTCOMES}
    counts["other"] = 0
    for row in rows:
        outcome = row.get("outcome")
        key = outcome if outcome in DIRECTIONAL_OUTCOMES else "other"
        counts[key] += 1
    return counts


def _hit_numbers(rows: list[dict]):
    """(right, measurable) for a group of directional rows with an outcome."""
    counts = _outcome_counts(rows)
    measurable = counts["right"] + counts["wrong"] + counts["mixed"] + counts["no_move"]
    return counts["right"], measurable


def _rate_text(right: int, measurable: int) -> str:
    if measurable < MIN_RATE_SAMPLE:
        return "—"
    return f"{100.0 * right / measurable:.1f}%"


def _count_values(values, order=()):
    counts: dict = {}
    for value in values:
        key = value if isinstance(value, str) and value else "not recorded"
        counts[key] = counts.get(key, 0) + 1
    ordered = [key for key in order if key in counts]
    extra = sorted(key for key in counts if key not in order)
    return [(key, counts[key]) for key in ordered + extra]


def _median(values: list[int]):
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def cmd_report(args, root: Path) -> int:
    match = QUARTER_RE.match(args.quarter)
    if not match:
        raise UsageError(f"--quarter {args.quarter!r} must look like 2026Q4")
    year, quarter = int(match.group(1)), int(match.group(2))
    start, end = _quarter_bounds(year, quarter)

    rows = read_rows(root / "calibration.jsonl")
    cohort = []
    unplaced = 0
    for row in latest_rows(rows).values():
        logged_at = row.get("logged_at")
        if not isinstance(logged_at, str) or not DATE_RE.match(logged_at):
            unplaced += 1
            continue
        try:
            logged = date.fromisoformat(logged_at)
        except ValueError:
            unplaced += 1
            continue
        if start <= logged <= end:
            cohort.append(row)

    if not cohort:
        print(f"No calibration rows for {args.quarter}.")
        return 0

    closed = _measurable(cohort)
    schema1 = [row for row in cohort if row.get("schema") != 2]
    lines = [f"# Calibration Report {args.quarter}", ""]
    summary = (
        f"Cohort: runs logged {start.isoformat()} to {end.isoformat()}, latest row per run. "
        f"{len(cohort)} run(s): {len(closed)} with an outcome, "
        f"{len(cohort) - len(closed)} still open."
    )
    if schema1:
        summary += f" {len(schema1)} row(s) read from schema 1."
    if unplaced:
        summary += f" {unplaced} row(s) carry no usable logged_at and are outside every quarter."
    lines += [summary, ""]

    lines += _stance_section(cohort)
    lines += _hold_section(cohort)
    lines += _conviction_section(cohort)
    lines += _evidence_section(cohort)
    lines += _contingency_section(cohort)
    lines += _error_section(cohort)
    lines += _decay_section(cohort)
    lines += _rule_change_section(cohort)
    sys.stdout.write("\n".join(lines).rstrip() + "\n")
    return 0


def _stance_section(cohort: list[dict]) -> list[str]:
    closed = _measurable(cohort)
    stances = list(STANCES) + sorted(
        {
            _label_value(row, "stance")
            for row in closed
            if _label_value(row, "stance") not in STANCES
        },
        key=lambda value: (value is None, str(value)),
    )
    rows = []
    for stance in stances:
        group = [row for row in closed if _label_value(row, "stance") == stance]
        counts = _outcome_counts(group)
        right, measurable = _hit_numbers(group)
        rows.append([
            _cell(stance if stance is not None else "unmapped"),
            str(len(group)),
            str(counts["right"]),
            str(counts["wrong"]),
            str(counts["mixed"]),
            str(counts["no_move"]),
            str(counts["not_observable"]),
            str(counts["other"]),
            _rate_text(right, measurable),
        ])
    lines = ["## Hit Rate By Stance", ""]
    lines += _table(
        ["Stance", "Closed", "right", "wrong", "mixed", "no_move", "not_observable", "other",
         "Hit rate"],
        rows,
    )
    lines += [
        "",
        "The hit rate is `right` over `right + wrong + mixed + no_move`; `not_observable` is "
        "outside the denominator, and `other` holds an outcome value that does not belong "
        "to the stance's vocabulary, such as a process outcome on a `hold` row or a "
        "directional outcome on a row read from schema 1. A rate is printed only for a "
        f"group with at least {MIN_RATE_SAMPLE} measurable outcomes. A row whose retired "
        "label fixed no stance, or could not be mapped at all, is listed as `unmapped`.",
        "",
    ]
    return lines


def _hold_section(cohort: list[dict]) -> list[str]:
    hold = [
        row for row in _measurable(cohort)
        if isinstance(row.get("label"), dict) and not _is_directional(row["label"])
    ]
    lines = ["## Hold Process Outcomes", ""]
    if not hold:
        lines += ["No closed `hold` run in this cohort.", ""]
        return lines
    counts = _count_values([row.get("outcome") for row in hold], HOLD_OUTCOMES)
    lines += _table(["Outcome", "Count"], [[_cell(key), str(count)] for key, count in counts])
    lines += [
        "",
        "`intact` is a process pass: no trigger fired and the binding constraint still "
        "holds. `triggered` is a process failure: a falsifiable trigger fired inside the "
        "horizon. `unresolved` means the horizon elapsed with the evidence the hold waited "
        "on still missing.",
        "",
    ]
    return lines


def _conviction_section(cohort: list[dict]) -> list[str]:
    directional = _directional(cohort)
    rows = []
    rates = {}
    for level in CONVICTIONS:
        group = [row for row in directional if _label_value(row, "conviction") == level]
        right, measurable = _hit_numbers(group)
        rates[level] = (right, measurable)
        rows.append([_cell(level), str(len(group)), str(right), str(measurable),
                     _rate_text(right, measurable)])
    lines = ["## Conviction Monotonicity", ""]
    lines += _table(["Conviction at call", "Closed", "right", "Measurable", "Hit rate"], rows)
    if any(measurable < MIN_RATE_SAMPLE for _, measurable in rates.values()):
        verdict = "not testable"
    else:
        values = [rates[level][0] / rates[level][1] for level in CONVICTIONS]
        verdict = "yes" if values[0] >= values[1] >= values[2] else "no"
    lines += [
        "",
        f"Monotone (high >= medium >= low): **{verdict}**. Each level needs at least "
        f"{MIN_RATE_SAMPLE} measurable outcomes before the check runs.",
        "",
    ]
    return lines


def _evidence_section(cohort: list[dict]) -> list[str]:
    directional = _directional(cohort)
    rows = []
    for level in EVIDENCE:
        group = [row for row in directional if _label_value(row, "evidence") == level]
        right, measurable = _hit_numbers(group)
        rows.append([_cell(level), str(len(group)), str(right), str(measurable),
                     _rate_text(right, measurable)])
    lines = ["## Evidence", ""]
    lines += _table(["Evidence at call", "Closed", "right", "Measurable", "Hit rate"], rows)

    gap_rows = [row for row in cohort if _label_value(row, "evidence") == "gap"]
    reviewed_gap = [row for row in gap_rows if row.get("status") == "reviewed"]
    closed_gap = [
        row for row in reviewed_gap
        if (row.get("outcome_by") or {}).get("evidence") == "complete"
    ]
    lines.append("")
    if not reviewed_gap:
        lines.append(
            f"Gap closure: no reviewed run in this cohort was logged with evidence `gap` "
            f"({len(gap_rows)} still open)."
        )
    else:
        elapsed = []
        for row in closed_gap:
            logged_at, closed_at = row.get("logged_at"), row.get("closed_at")
            if isinstance(logged_at, str) and isinstance(closed_at, str):
                try:
                    elapsed.append((date.fromisoformat(closed_at) - date.fromisoformat(logged_at)).days)
                except ValueError:
                    pass
        text = (
            f"Gap closure: {len(closed_gap)} of {len(reviewed_gap)} reviewed run(s) logged "
            f"with evidence `gap` reached `complete`"
        )
        if len(reviewed_gap) >= MIN_RATE_SAMPLE:
            text += f" ({100.0 * len(closed_gap) / len(reviewed_gap):.1f}%)"
        text += "."
        if elapsed:
            text += f" Median {int(_median(elapsed))} day(s) from the call to the close."
        lines.append(text)
    lines.append("")
    return lines


def _contingency_section(cohort: list[dict]) -> list[str]:
    dated = [row for row in cohort if _label_value(row, "contingency") == "event-dated"]
    lines = ["## Contingency Outcomes", ""]
    if not dated:
        lines += ["No run in this cohort waited on a dated event.", ""]
        return lines
    counts = _count_values(
        [(row.get("outcome_by") or {}).get("contingency") for row in dated],
        CONTINGENCY_OUTCOMES,
    )
    lines += _table(["Outcome", "Count"], [[_cell(key), str(count)] for key, count in counts])
    lines += [
        "",
        "`event-held`: the event arrived and the stance held. `event-moved`: it arrived and "
        "moved the stance. `event-missed`: it did not arrive inside the horizon. "
        "`event-pending`: the event date is still ahead.",
        "",
    ]
    return lines


def _error_section(cohort: list[dict]) -> list[str]:
    attributed = [row for row in cohort if row.get("error_source")]
    counts = _count_values([row.get("error_source") for row in attributed], ERROR_SOURCES)
    lines = ["## Error Attribution", ""]
    if not counts:
        lines += ["No error source recorded in this cohort.", ""]
    else:
        lines += _table(["Error source", "Count"], [[_cell(key), str(count)] for key, count in counts])
        lines.append("")
    unattributed = [row for row in _measurable(cohort) if not row.get("error_source")]
    if unattributed:
        lines += [f"{len(unattributed)} run(s) with an outcome carry no error source.", ""]
    return lines


def _decay_section(cohort: list[dict]) -> list[str]:
    actions = [row.get("decay_action") for row in cohort if row.get("decay_action")]
    lines = ["## Decay Actions", ""]
    if not actions:
        lines += ["None recorded.", ""]
        return lines
    counts = sorted(_count_values(actions), key=lambda item: (-item[1], item[0]))
    lines += _table(["Decay action", "Count"], [[_cell(key), str(count)] for key, count in counts])
    lines += ["", "Grouped by the exact string written on the row.", ""]
    return lines


def _rule_change_section(cohort: list[dict]) -> list[str]:
    proposals: dict = {}
    for row in cohort:
        change = row.get("rule_change")
        if isinstance(change, str) and change:
            proposals.setdefault(change, set()).add(row.get("id"))
    lines = ["## Rule-Change Proposals", ""]
    if not proposals:
        lines += ["None recorded.", ""]
        return lines
    rows = []
    for change, ids in sorted(proposals.items(), key=lambda item: (-len(item[1]), item[0])):
        status = "proposal" if len(ids) >= 3 else "watch item"
        rows.append([_cell(change), str(len(ids)), status])
    lines += _table(["Rule change", "Runs", "Status"], rows)
    lines += [
        "",
        "Grouped by the exact string written on the row. A change backed by fewer than "
        "three comparable runs stays a watch item.",
        "",
    ]
    return lines


# --------------------------------------------------------------------------------------
# render


def _label_lines(label: dict) -> list[str]:
    parts = [
        str(label.get("stance")),
        f"conviction {label.get('conviction')}",
        f"evidence {label.get('evidence')}",
        str(label.get("contingency")),
    ]
    if label.get("event"):
        parts.append(f"event {label['event']} on {label.get('event_date')}")
    if label.get("short"):
        parts.append(str(label["short"]))
    tail = (
        f"| horizon {label.get('horizon_days')}d | review {label.get('review_due')} "
        f"| binding constraint: {label.get('binding_constraint')}"
    )
    return ["```text", " · ".join(parts), "  " + tail, "```"]


def render_card(card: dict) -> str:
    lines = [f"# {card.get('run_id')}", "", str(card.get("question")), ""]
    lines += _table(
        ["Field", "Value"],
        [
            ["As of", _cell(card.get("as_of"))],
            ["Ticker", _cell(card.get("ticker"))],
            ["Mode", _cell(card.get("mode"))],
            ["Profile", _cell(card.get("profile"))],
        ],
    )
    lines += ["", "## Label", ""]
    lines += _label_lines(card.get("label") or {})

    layers = card.get("layers") or {}
    lines += ["", "## Layers", ""]
    rows = []
    for name in ("regime", "sector", "company", "valuation", "catalyst", "portfolio",
                 "trade_plan"):
        layer = layers.get(name) or {}
        rows.append([
            name,
            _cell(layer.get("status")),
            _cell(layer.get("read")),
            _cell(layer.get("conviction")),
            _cell(layer.get("as_of") or layer.get("event_date")),
            _cell(layer.get("provenance")),
            _cell(layer.get("bounds")),
            _cell(layer.get("source_ids")),
        ])
    lines += _table(
        ["Layer", "Status", "Read", "Conviction", "Date", "Provenance", "Bounds", "Sources"],
        rows,
    )

    exposure = (layers.get("portfolio") or {}).get("exposure")
    if isinstance(exposure, dict):
        lines += ["", "## Portfolio Exposure", ""]
        lines += _table(
            ["Measure", "Value"],
            [
                ["Top-three weight (%)", _cell(exposure.get("top3_weight_pct"))],
                ["Cluster count", _cell(exposure.get("cluster_count"))],
                ["Largest cluster", _cell(exposure.get("largest_cluster"))],
            ],
        )

    valuation = card.get("valuation")
    if isinstance(valuation, dict):
        lines += ["", "## Valuation", ""]
        lines += _table(
            ["Field", "Value"],
            [
                ["Currency", _cell(valuation.get("currency"))],
                ["Aggregate read", _cell(valuation.get("aggregate_read"))],
                ["Evidence", _cell(valuation.get("evidence"))],
                ["Level wording", _cell(valuation.get("level_wording"))],
                ["Supports an action stance", _cell(valuation.get("supports_action_stance"))],
                ["Denominator grade", _cell((valuation.get("denominator") or {}).get("grade"))],
                ["Cycle position", _cell((valuation.get("denominator") or {}).get("cycle_position"))],
                ["Bridge", _cell((valuation.get("denominator") or {}).get("bridge_summary"))],
                ["Quality read", _cell(valuation.get("quality_read"))],
                ["Quality breaches", _cell(valuation.get("quality_breaches"))],
            ],
        )
        tests = valuation.get("tests") or {}
        rows = []
        for name in ("T1", "T2", "T3", "T4"):
            test = tests.get(name) or {}
            rows.append([
                name,
                _cell(test.get("status")),
                _cell(test.get("verdict")),
                _cell(test.get("reason")),
                _cell(test.get("source_ids")),
            ])
        lines += ["", "### Four Tests", ""]
        lines += _table(["Test", "Status", "Verdict", "Reason", "Sources"], rows)
        wacc = valuation.get("wacc")
        if isinstance(wacc, dict):
            lines += ["", "### WACC", ""]
            lines += _table(
                ["Component", "Value"],
                [
                    ["Risk-free rate", _cell(wacc.get("risk_free_rate"))],
                    ["Risk-free date", _cell(wacc.get("risk_free_date"))],
                    ["ERP family", _cell(wacc.get("erp_family"))],
                    ["ERP date", _cell(wacc.get("erp_date"))],
                    ["Beta", _cell(wacc.get("beta"))],
                    ["Beta source", _cell(wacc.get("beta_source"))],
                    ["Cost of debt", _cell(wacc.get("cost_of_debt"))],
                    ["Tax rate", _cell(wacc.get("tax_rate"))],
                    ["Weights", _cell(wacc.get("weights"))],
                    ["Low / base / high", _cell([wacc.get("low"), wacc.get("base"), wacc.get("high")])],
                ],
            )

    lines += ["", "## Bounds", ""]
    bounds = card.get("bounds") or []
    if bounds:
        lines += _table(
            ["Rule", "Bound", "From layer"],
            [[_cell(item.get("rule")), _cell(item.get("bound")), _cell(item.get("from_layer"))]
             for item in bounds],
        )
    else:
        lines += ["None recorded."]

    lines += ["", "## What Would Change The View", ""]
    triggers = card.get("triggers") or []
    lines += _table(
        ["Metric", "Threshold", "Window", "Direction", "Tests"],
        [[_cell(item.get("metric")), _cell(item.get("threshold")), _cell(item.get("window")),
          _cell(item.get("direction")), _cell(item.get("tests"))] for item in triggers],
    )

    lines += ["", "## Evidence Sources", ""]
    sources = card.get("source_pool") or []
    if sources:
        lines += _table(
            ["ID", "Tier", "Publisher", "Title", "As of", "Locator", "Used in"],
            [[_cell(item.get("id")), _cell(item.get("tier")), _cell(item.get("publisher")),
              _cell(item.get("title")), _cell(item.get("as_of")), _cell(item.get("locator")),
              _cell(item.get("used_in"))] for item in sources],
        )
    else:
        lines += ["None recorded."]

    lines += ["", "## Core Figures", ""]
    figures = card.get("core_figures") or []
    if figures:
        lines += _table(
            ["Figure", "Value", "Unit", "Period", "Cross-check", "Treatment", "Provenance",
             "Sources"],
            [[_cell(item.get("figure")), _cell(item.get("value")), _cell(item.get("unit")),
              _cell(item.get("period")), _cell(item.get("cross_check")),
              _cell(item.get("treatment")), _cell(item.get("provenance")),
              _cell(item.get("source_ids"))] for item in figures],
        )
    else:
        lines += ["None recorded."]

    lines += ["", "## Data Freshness", ""]
    freshness = card.get("freshness") or []
    if freshness:
        lines += _table(
            ["Data", "Value", "As of", "Retrieved", "Source", "Freshness", "Provenance"],
            [[_cell(item.get("data")), _cell(item.get("value")), _cell(item.get("as_of")),
              _cell(item.get("retrieved_at")), _cell(item.get("source_id")),
              _cell(item.get("freshness")), _cell(item.get("provenance"))]
             for item in freshness],
        )
    else:
        lines += ["None recorded."]

    lines += ["", "## Open Questions", ""]
    questions = card.get("open_questions") or []
    lines += [f"- {_cell(item)}" for item in questions] or ["None recorded."]

    review = card.get("review") or {}
    red_team = review.get("red_team") or {}
    lines += ["", "## Review", ""]
    lines += _table(
        ["Field", "Value"],
        [
            ["Verdict", _cell(review.get("verdict"))],
            ["Blocking items", _cell(review.get("blocking"))],
            ["Red-team pass ran", _cell(red_team.get("ran"))],
            ["Opposing case", _cell(red_team.get("opposing_case"))],
            ["Answer", _cell(red_team.get("answer"))],
        ],
    )
    return "\n".join(lines) + "\n"


def cmd_render(args, root: Path) -> int:
    _check_run_id(args.run_id)
    path = root / "runs" / f"{args.run_id}.json"
    if not path.exists():
        raise InputError(f"{_display(path)} does not exist")
    card = _read_json(path)
    if not isinstance(card, dict):
        raise InputError(f"{_display(path)} is not a state card object")
    sys.stdout.write(render_card(card))
    return 0


# --------------------------------------------------------------------------------------
# command line


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--root",
        default=argparse.SUPPRESS,
        help="log directory (default: $LENS_LOG_DIR or ./research-log)",
    )
    parser = argparse.ArgumentParser(
        prog="lens_log.py",
        description="Research log and calibration layer for lens.",
    )
    parser.add_argument("--root", default=None, help=argparse.SUPPRESS)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", parents=[common], help="create the log layout")
    init.set_defaults(handler=cmd_init)

    write = subparsers.add_parser("write", parents=[common], help="write a state card")
    write.add_argument("run_id")
    write.add_argument("--card", help="card file; stdin when omitted")
    write.add_argument("--force", action="store_true", help="replace an existing run")
    write.set_defaults(handler=cmd_write)

    validate_parser = subparsers.add_parser("validate", parents=[common], help="validate a card")
    validate_parser.add_argument("card")
    validate_parser.set_defaults(handler=cmd_validate)

    append = subparsers.add_parser("append", parents=[common], help="derive a calibration row")
    append.add_argument("run_id")
    append.set_defaults(handler=cmd_append)

    close = subparsers.add_parser("close", parents=[common], help="append a status-change row")
    close.add_argument("run_id")
    close.add_argument("--outcome", required=True, choices=list(ALL_OUTCOMES))
    close.add_argument("--outcome-by", help="stance=…,conviction=…,evidence=…,contingency=…")
    close.add_argument("--error-source", choices=list(ERROR_SOURCES))
    close.add_argument("--decay-action")
    close.add_argument("--rule-change")
    close.add_argument("--closed-at", help="review date (default: today)")
    close.add_argument("--excess-return", type=float, help="benchmark-relative return, percent")
    close.add_argument("--threshold", type=float, help="the pre-declared threshold, percent")
    close.add_argument("--benchmark")
    close.set_defaults(handler=cmd_close)

    due = subparsers.add_parser("due", parents=[common], help="list runs due for review")
    due.add_argument("--as-of", help="YYYY-MM-DD (default: today)")
    due.add_argument("--ticker")
    due.set_defaults(handler=cmd_due)

    report = subparsers.add_parser("report", parents=[common], help="quarterly report")
    report.add_argument("--quarter", required=True, help="YYYYQ#, for example 2026Q4")
    report.set_defaults(handler=cmd_report)

    render = subparsers.add_parser("render", parents=[common], help="Markdown view of a card")
    render.add_argument("run_id")
    render.set_defaults(handler=cmd_render)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root) if getattr(args, "root", None) else default_root()
    try:
        return args.handler(args, root)
    except UsageError as exc:
        _error(str(exc))
        return 2
    except InputError as exc:
        _error(str(exc))
        return 2
    except LogicError as exc:
        _error(str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
