#!/usr/bin/env python3
"""Validate a lens research state card and the output it produced.

Usage:

    python3 scripts/validate_output.py <state-card.json> <output.md|output.html> [--skill NAME] [--lang LANG] [--companion PATH] [--json]

Exit codes: 0 when every check passes, 1 when any check fails (one
`FAIL [ID] message` line per failed check on stdout), 2 when an input cannot be read
or parsed. Nothing printed by this tool carries a timestamp or a path that varies
between runs of the same inputs, so the output is comparable in CI.

The checklist in `docs/implementation-plan.md` section 4.4 is the contract. Semantic
checks run on the card; the output text is checked for the presence of required
blocks, tables, and strings, and, for the reader layer, for the shape of its prose.
Where the checklist is underspecified, this module applies the operational rules
below, and each rule is stated here so a reader of a failure knows which reading
produced it.

Inputs
------
* The card is validated against `references/state-card.schema.json` with the shared
  `scripts/mini_schema.py`; every violation is its own `FAIL [SCHEMA] <message>` line.
  A schema failure does not stop the semantic checks: each one is defensive and
  reports what it can from the parts of the card that are present. A schema this
  module cannot use is exit 2, not a failed check.
* The label vocabulary is read from `references/label-vocabulary.json` and the chain
  constraint rows from `references/scoring-standard.md`. A missing or unreadable
  repository file, an unparseable card, or an unreadable output is exit 2.
* The output is read as text. Markdown ATX headings, HTML `<h1>`-`<h6>` headings, and
  the text segments of an HTML `<footer>` are all heading candidates; Markdown pipe
  tables and HTML `<table>` elements are both tables. A footer candidate also matches
  when it starts with the required heading text, so a footer may read
  `Evidence Sources: S1, S2`.
* String checks run on a plain-text rendering: HTML tags removed, block-level tags
  turned into line breaks, `<br>` turned into a space, entities unescaped. Headings
  and header cells are compared case-insensitively after whitespace is collapsed and
  emphasis markers are stripped.
* `--lang` names the language the output is written in: `en` (the default) or `zh-CN`.
  The closed vocabularies stay in English in every language (a label value, a freshness
  grade, a valuation test status, a rule id, a source id), so a translation carries them
  unchanged and only the words around them differ. A check that reads the output looks
  for that language's words; what a language has no wording for yet is reported, not
  skipped.

Structure
---------
* STR-1: the six required blocks must appear in the contract order. The first occurrence
  of each heading text decides the position; the six must be strictly increasing.
  The contract lets a skill place domain blocks before `## Red Flags` and between
  `## What Would Change The View` and `## Data Freshness` only, so a level-1 or
  level-2 heading between `## Data Freshness` and `## Disclaimer` other than
  `## Evidence Sources` fails.
* STR-2: the disclaimer sentence must appear verbatim. It is also accepted when it is
  broken across lines, because whitespace inside a sentence is a rendering artifact.
* STR-3: a table whose header cell is exactly `Score` requires a `Score Summary`,
  `Setup Quality`, or `Regime Axes` heading. An output with no `Score` header cell
  needs none of them.
* STR-4: only for `profile: condensed`. The must-contain list of section 4.2 is read as:
  a label line carrying one word from each of `horizon` or `期限`, `review` or
  `复盘`/`复核`, and `binding constraint` or `约束条件`; a table whose header has
  `Status`, `Provenance`, and `Bounds` (`状态`, `来源性质`, `上限` in Chinese); a table
  carrying `T1` to `T4` when the card has a `valuation` object; the WACC component words
  when `valuation.tests.T3.status` is not `Missing`; the denominator grade and the word
  `bridge` (`桥接`) when the grade is not `Clean`; a breach count (`breach` or `breaches`,
  `触发` or `突破` in Chinese); a table whose header has `Cross-check` and `Treatment`; a
  table whose header has `ID`, `Tier`, `Locator`, and `Used in` (`证据等级`, `定位链接`,
  `用于` in Chinese); and 2-4 triggers counted on the card. The canonical English label
  line satisfies the first item in every language.

Reader layer
------------
* STR-5: the opening summary. Its block is the first heading before the first required
  block that is, starts with, or ends with `Conclusion` or `Summary` (`结论`, `总结`, or
  `摘要` in Chinese). The block carries the label line and three to six sentences outside
  its tables and code, and the sentences name no rule, test, or screen ID. A sentence ends
  at a full stop that is neither a decimal point nor an abbreviation.
* STR-6: the first-use gloss. A code span in prose — outside tables, code blocks, figures,
  headings, and the label line — whose text is a closed-vocabulary value (a label value, a
  domain read, a reserved token, a freshness grade, a test status, a treatment) or a rule,
  test, or screen ID must be followed, on its first such use, by a parenthetical gloss in
  the reader's language. A token that appears only in a table is not read.
* STR-7: the audit companion. A card with more than twelve core figures, freshness rows,
  or pool entries requires a body that prints at most twelve rows of each audit table and
  names the companion file that carries the full tables. `--companion` supplies that file,
  and the check then verifies the name and that the file carries every row of each table
  the card holds more than twelve of.
* STR-8: the length budget. Prose outside tables, code, figures, and navigation is at most
  3,000 English words or 7,000 Chinese non-whitespace characters.

Label
-----
* L1: `label.stance`, `conviction`, `evidence`, and `contingency` must be values of
  `references/label-vocabulary.json`; `label.short` must be `short-candidate` or null.
* L2: the grammar G1-G7 of `references/scoring-standard.md`, read as:
  G1, G2, and G3 are checked in full for the parts a card can carry. G3's
  short-feasibility record (borrow, float, crowding, dated catalyst) has no field in
  the schema and is not checked. G4 and G5 constrain a move from a prior label and a
  prior card carries no prior label, so they are not checked. G6 requires the event
  name and `event_date` on the label, `review_due` on the event date or within four
  calendar days after it, and an event date not before `as_of`. G6 says the event date
  or the first trading day after it; with no trading calendar available offline, four
  calendar days is the longest gap that rule can produce (a Friday event whose Monday
  is a holiday). The "provisional before the event" wording is prose and is not checked. G7 is a card-level property and passes whenever the card carries exactly
  one `label` object.
* L3: `binding_constraint` must resolve. `CC-nn` must be a row of the chain constraint
  table; `T1`-`T4` require a `valuation` object; `RED-FLAG:<name>` and `GATE:<name>`
  must appear in the output text; `GAP:<name>` must appear in `open_questions` or in
  the output text; `NONE` is accepted only when the card carries no bounds. A grammar
  id (`G1`-`G7`) is rejected: the standard defines the binding constraint as a chain
  row, a valuation test, a red flag, an evidence gap, or a skill gate.
* L4: every entry of `bounds` must be satisfied by the label, dimension by dimension.
  The orders are the vocabulary orders, strongest first, so `stance <= hold` is
  satisfied by `hold`, `trim-review`, `exit-review`, and `avoid`. Contingency has no
  order, so only `=` and `!=` are meaningful there and a `contingency <=` bound fails
  as unenforceable. Every string in a layer's `bounds` must also appear in the
  top-level `bounds` with that layer as `from_layer`, and a top-level bound a layer's
  own list does not carry fails on its own. A table the output prints must carry the
  card's bounds and nothing else: a `Rule | Bound | From layer` table (`规则 | 上限 |
  来源层` in Chinese) is compared with `bounds`, and the `Bounds` cell of a layer row
  with the bounds the card attributes to that layer. An output that prints no such
  table is not compared.
* L5: `label.evidence` is not stronger than the weakest status among the layers that
  are not `skipped`. A bound may tighten it further, because a bound never loosens a
  layer, so a label weaker than every layer passes. A card whose every layer is
  skipped has no evidence to derive and fails.
* L6: `review_due` is not before `as_of`.
* L7: `horizon_days` is a positive integer. The schema enforces it; the check is
  repeated so the id has its own result.
* L8: the red-team pass is required when the stance is not `hold`, or the contingency
  is `event-dated`, or `short` is set, or a `hold` names a binding constraint other
  than `NONE` (a hold produced by a cap); then `review.red_team.ran` must be true and
  `opposing_case` and `answer` must be non-empty.

Evidence
--------
* E1: every core figure carries at least one `source_id`. A freshness row may leave
  `source_id` null only when it is graded `Unavailable`.
* E2: every `source_ids` entry in the card (core figures, layers, valuation tests, and
  the valuation real-yield series), every `freshness[].source_id`, and every `S<n>`
  token cited in the output text must resolve against `source_pool`. A range of ids in
  running text (`S1-S4`, as in `the S1-S4 structure check`) is not read as a citation;
  inside the `Evidence Sources` block every token is.
* E3: every pool entry carries `tier`, `retrieved_at`, `locator`, and the key
  `published_at` (null when the source states no publication date). `as_of` may be
  null, because a record whose period is not stated is undated rather than dated by
  its publication date; a freshness row that cites such a source is graded `Undated`
  or `Unavailable` unless it carries an `event_date` of its own.
* E4: a core figure treated as `Use` or `Use with caveat` must resolve to at least one
  Tier 1 or Tier 2 source, or carry provenance `estimated` or `derived` with a
  non-empty `estimate_method`.
* E5: no two pool entries share a `locator`, or the same `publisher` + `title` + `as_of`.
* E6 and E7: the freshness grade and the provenance value are in their closed enums.
  The schema enforces both; the checks are repeated so the ids have their own results.
  Provenance may be null on a freshness row graded `Unavailable`, which is the only
  row that has no source to carry a provenance.
* E8: a freshness row with provenance `illustrative` may not be graded `Fresh` or
  `Lagged`, and an output whose card carries any `illustrative` freshness row or core
  figure must show the word `illustrative` (`说明性` in Chinese) within its first 400
  characters.

Data
----
* D1: every freshness row carries `retrieved_at`, and every row that is not graded
  `Unavailable` carries at least one of `as_of`, `published_at`, and `event_date`. A
  row graded `Fresh`, `Lagged`, or `Stale` carries `as_of`, or an `event_date` for an
  event; `published_at` is never a substitute for `as_of`. A row graded `Undated` may
  leave all three null, and a row graded `Unavailable` may leave every date null but
  must carry a `reason`: the grade is for a search that found nothing.
* D2: a card with core figures requires a table whose header has `Cross-check` and
  `Treatment` (`交叉核对` and `处理` in Chinese).
* D3: `treatment` is in its closed enum.
* D4: a core figure that carries a `consensus` object must have `consensus_date` and
  `contributors`, and the output must state the consensus date.
* D5: a core figure with a numeric `value` and a numeric `cross_check_value` whose
  magnitudes differ by a factor of five or more fails unless the treatment is
  `Use with caveat`, `Proxy only`, or `Exclude`. The comparison uses magnitudes, so a
  sign difference is not read as a scale anomaly, and a zero against a non-zero value
  is an anomaly.

Triggers
--------
* T1: 2-4 triggers. T2: each carries `metric`, `threshold`, `window`, `direction`, and
  `tests`. T3: at least one trigger's `tests` contains the `binding_constraint` string.
  T4: `direction` is in its closed enum.

Valuation
---------
* The V group runs only when the card carries a `valuation` object; a card without one
  passes V1-V8 because there is nothing to read.
* V1: each test status is `Full`, `Partial`, or `Missing`. `Substitute` is a fourth status
  on T2 only, for a market with no real-rate curve; it counts as `Partial` in every rule.
  `valuation.currency` is required once a test has run: a read whose four tests are all
  `Missing` has no currency to state, and a carried read does not carry one. The schema
  leaves the field optional so that those two cards are valid.
* V2: four Full tests allow any aggregate read except `not solvable`; three allow any read
  and bound conviction at `medium`; two require `valuation.evidence` `partial` and
  `supports_action_stance` false; one or none require `aggregate_read` `not solvable`
  and `valuation.evidence` `gap`. At any count `not solvable` requires
  `valuation.evidence` `gap`, which is the effect the domain-read table gives that read.
  The four-Full exclusion follows the failure boundaries of the valuation framework: a
  read is `not solvable` when T3 cannot be built or the denominator is `Unverified`, and
  in both cases the test that failed is not `Full`. A T2 `Substitute` requires
  `supports_action_stance` false, whatever the Full count: a substitute can support `hold`
  but cannot raise the stance on its own.
* V3: T3 not `Missing` requires a `valuation.wacc` object.
* V4: T2 `Full` requires `valuation.real_yield` with the same `currency` as
  `valuation.currency`, a `basis` of `real`, at least 250 observations, and a non-empty
  `g_basis`. T2 `Substitute` requires the same object with `basis`
  `nominal-substitute` and a non-empty `inflation_basis`.
* V5: `level_wording` `cheap` requires a denominator grade of `Clean` or `Watch`, a
  `cycle_position` other than `peak`, and a `quality_read` other than
  `Suspected quality problem` or `Quality failure`; `expensive` requires a grade of
  `Clean` or `Watch` and a `cycle_position` other than `trough`.
* V6: the denominator grade exists and is in its closed enum.
* V7: a `Watch` grade requires a non-empty `bridge_summary` and a `normalized_multiple`.
* V8: T1 `Full` requires a `valuation.band` object.
  V3, V4, and V8 do not apply when `layers.valuation` is a dated `prior-lens-output`:
  the construction objects were built in the earlier run, and this card carries the test
  statuses and the aggregate read only.

Chain
-----
* C1: `mode` is declared and in its closed enum.
* C2: the required layers of the mode must not be `skipped`. `full` requires regime,
  sector, company, valuation, catalyst, and portfolio; `event` requires regime,
  company, valuation, and catalyst; `portfolio` requires portfolio, regime, and
  company; `quick` requires the layer of the owning skill. The owning skill is the one
  named with `--skill`; without the flag it is inferred from the layers the card did
  not skip when one skill owns them all, and when more than one skill does, C2 fails
  and asks for the flag, so the required-layer checks are never skipped silently.
  `equity-research` owns both `company` and `valuation`, so in `quick` mode at least
  one of the two must not be `skipped`, and whichever of the two was run is a required
  layer.
* C3: a required layer with status `gap` requires `label.evidence` `gap`, and an
  `add-candidate` stance with `conviction` `low`.
* C6: a required layer with status `gap` is named `Unavailable` on a line of the
  output's `## Data Freshness` or `## Confidence And Limits` block (`## 数据时效性` in
  Chinese, the only one of the two that language defines). The layer name is matched on
  the words a layer is written with (`trade_plan` as `trade plan`, `交易计划` in
  Chinese); a line that names only the layer's missing inputs does not satisfy the
  clause.
* C4: a portfolio read of `risk-concentrated` requires a stance of `trim-review`,
  `exit-review`, or `avoid`.
* C5: a trade plan read of `tradable setup` requires the stance `add-candidate`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:  # so the helper imports when this file is imported
    sys.path.insert(0, str(SCRIPT_DIR))

import mini_schema  # noqa: E402  (shared helper, standard library only)

ROOT = SCRIPT_DIR.parent
SCHEMA_PATH = ROOT / "references" / "state-card.schema.json"
VOCABULARY_PATH = ROOT / "references" / "label-vocabulary.json"
SCORING_PATH = ROOT / "references" / "scoring-standard.md"

REQUIRED_BLOCKS = (
    "Red Flags",
    "Decision Impact",
    "What Would Change The View",
    "Data Freshness",
    "Evidence Sources",
    "Disclaimer",
)
DISCLAIMER = (
    "This is public-market research for reference only and does not constitute investment advice."
)
SCORE_SUBSTITUTES = ("Score Summary", "Setup Quality", "Regime Axes")

FRESHNESS_GRADES = ("Fresh", "Lagged", "Stale", "Undated", "Unavailable")
PROVENANCE_VALUES = ("reported", "vendor-derived", "derived", "estimated", "illustrative")
TREATMENTS = ("Use", "Use with caveat", "Proxy only", "Exclude")
DIRECTIONS = ("upgrade", "downgrade", "exit-review")
TEST_STATUSES = ("Full", "Partial", "Missing")
AGGREGATE_READS = (
    "undemanding",
    "reasonable",
    "demanding",
    "priced for perfection",
    "not solvable",
)
DENOMINATOR_GRADES = ("Clean", "Watch", "Unverified")
MODES = ("quick", "full", "event", "portfolio")
LAYER_NAMES = (
    "regime",
    "sector",
    "company",
    "valuation",
    "catalyst",
    "portfolio",
    "trade_plan",
)
MODE_LAYERS = {
    "full": ("regime", "sector", "company", "valuation", "catalyst", "portfolio"),
    "event": ("regime", "company", "valuation", "catalyst"),
    "portfolio": ("portfolio", "regime", "company"),
}
SKILL_LAYER = {
    "equity-research": "company",
    "market-regime-monitor": "regime",
    "sector-industry-research": "sector",
    "catalyst-event-monitor": "catalyst",
    "portfolio-risk-monitor": "portfolio",
    "trade-plan-risk-manager": "trade_plan",
}
# the layers a skill owns in quick mode, when it owns more than one
QUICK_LAYERS = {"equity-research": ("company", "valuation")}
# the skill that owns each layer, so a quick-mode card can name its owning skill
LAYER_OWNER = {layer: skill for skill, layer in SKILL_LAYER.items()}
LAYER_OWNER["valuation"] = "equity-research"
# the words a layer is named with in an output
LAYER_WORDS = {
    "regime": ("regime",),
    "sector": ("sector", "industry"),
    "company": ("company",),
    "valuation": ("valuation",),
    "catalyst": ("catalyst",),
    "portfolio": ("portfolio",),
    "trade_plan": ("trade plan",),
}
# the row names a layer table prints, as the layer key the card uses
LAYER_ROW_NAMES = {
    "regime": "regime",
    "marketregime": "regime",
    "sector": "sector",
    "sector/industry": "sector",
    "company": "company",
    "valuation": "valuation",
    "catalyst": "catalyst",
    "portfolio": "portfolio",
    "tradeplan": "trade_plan",
}
# the words a condensed output must carry for the WACC component line
WACC_COMPONENTS = (
    ("the risk-free rate", ("risk free rate", "risk free")),
    ("the ERP family", ("erp",)),
    ("beta", ("beta", "β")),
    ("the cost of debt", ("cost of debt",)),
    ("the tax rate", ("tax rate",)),
    ("the weights", ("weights", "weight")),
)
# the same line in Chinese, where the components are named in Chinese and the ERP may be either
ZH_WACC_COMPONENTS = (
    ("the risk-free rate", ("risk free rate", "risk free", "无风险利率")),
    ("the ERP family", ("erp", "股权风险溢价")),
    ("beta", ("beta", "β", "贝塔")),
    ("the cost of debt", ("cost of debt", "债务成本")),
    ("the tax rate", ("tax rate", "税率")),
    ("the weights", ("weights", "weight", "权重")),
)

# The reader layer. The opening summary is the first heading that is, starts with, or ends
# with one of these words, in its language, before the first required block.
SUMMARY_HEADINGS = {
    "en": ("conclusion", "summary"),
    "zh-CN": ("结论", "总结", "摘要"),
}
SUMMARY_SENTENCES = (3, 6)
# An audit table prints at most this many rows in the body; a companion file carries the
# full tables when the card holds more.
AUDIT_ROW_CAP = 12
COMPANION_NAME_RE = re.compile(r"[\w.\-]+\.audit\.(?:md|html)")
# Prose outside tables, code, and figures: words in English, non-whitespace characters in
# Chinese. The full-chain case is the longest output a run produces, so it sets the scale.
LENGTH_BUDGET = {"en": 3_000, "zh-CN": 7_000}
# A rule, test, or screen id: a red flag, gate, or gap id; a hyphenated id such as CC-15 or
# F1-5; a grammar id; a valuation test id. A red-flag or gate name may be a phrase, as the
# state-card schema allows.
RULE_ID_RE = re.compile(
    r"^(?:(?:RED-FLAG|GATE):[A-Za-z0-9 _.-]+|GAP:[A-Za-z0-9_-]+|[A-Z]{1,4}-\d{1,3}|G[1-7]|T[1-4])$"
)
RULE_ID_IN_TEXT_RE = re.compile(
    r"(?<![A-Za-z0-9-])(?:(?:RED-FLAG|GATE|GAP):[A-Za-z0-9_-]+|[A-Z]{1,4}-\d{1,3}|G[1-7]|T[1-4])(?![A-Za-z0-9-])"
)
# A sentence ends at a full stop that is not a decimal point and not an abbreviation.
ABBREVIATION_RE = re.compile(
    r"(?i)(?<![A-Za-z])(?:vs|approx|est|corp|inc|ltd|co|no|fig|eq|etc|al|dr|mr|ms|st|jr|sr)\."
    r"|(?:\b[A-Za-z]\.){2,}"
)
SENTENCE_END_RE = re.compile(r"\.+(?![.\d])|[!?]+(?!\d)|[。！？]+")
# The blocks that are not prose: a table, code, a figure, or navigation.
NON_PROSE_HTML_RE = re.compile(
    r"(?is)<(table|pre|svg|figure|script|style|head|nav)\b.*?</\1\s*>"
)
CODE_SPAN_RES = (
    re.compile(r"`([^`\n]+)`"),
    re.compile(r"(?is)<code\b[^>]*>(.*?)</code\s*>"),
)
# A gloss is a parenthetical right after the token; it carries no brackets of its own.
GLOSS_RE = re.compile(r"\s*([（(])([^（）()]{1,200}?)([）)])")
READER_LANGUAGE_RE = re.compile(r"[A-Za-z]{2,}|[一-鿿]")
EN_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[,'’-][A-Za-z0-9]+)*")

# a bound is written with ASCII operators or with the symbols the prose uses
BOUND_RE = re.compile(r"^(stance|conviction|evidence|contingency)(<=|!=|=|≤|≠)([a-z-]+)$")
BOUND_OPERATORS = {"≤": "<=", "≠": "!="}
CC_RE = re.compile(r"^CC-\d{2}$")
TEST_ID_RE = re.compile(r"^T[1-4]$")
GRAMMAR_ID_RE = re.compile(r"^G[1-7]$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SOURCE_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])S\d+(?![A-Za-z0-9])")
# a range of ids in running text, such as "the S1-S4 structure check", is not a citation
SOURCE_RANGE_RE = re.compile(r"(?<![A-Za-z0-9])S\d+\s*[-–—]\s*S?\d+(?![A-Za-z0-9])")

HTML_LIKE_RE = re.compile(
    r"(?i)<(?:h[1-6]|table|div|p|html|body|footer|section|article|tr|td|th|br|ul|ol|li)\b"
)
TAG_RE = re.compile(r"<[^>]*>")
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
ATX_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
HTML_HEADING_RE = re.compile(r"(?is)<h([1-6])\b[^>]*>(.*?)</h\1\s*>")
FOOTER_RE = re.compile(r"(?is)<footer\b[^>]*>(.*?)</footer\s*>")
FOOTER_BREAK_RE = re.compile(
    r"(?i)<br\s*/?>|</(?:p|div|h[1-6]|li|tr|section|article)\s*>|\n"
)
BLOCK_TAG_RE = re.compile(
    r"(?i)</?(?:p|div|tr|li|h[1-6]|table|section|article|footer|thead|tbody|td|th|blockquote|ul|ol)\b[^>]*>"
)


class InputError(Exception):
    """An input file could not be read or parsed."""


class Result:
    """One check outcome."""

    __slots__ = ("id", "ok", "message")

    def __init__(self, check_id: str, ok: bool, message: str = "") -> None:
        self.id = check_id
        self.ok = ok
        self.message = message

    def line(self) -> str:
        return "FAIL [" + self.id + "] " + self.message

    def as_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "ok": self.ok, "message": self.message}


class RepoInputs:
    """The repository files the validator reads, loaded once."""

    def __init__(self, root: Path = ROOT) -> None:
        schema_path = root / "references" / "state-card.schema.json"
        try:
            self.schema = mini_schema.load_schema(schema_path)
        except (OSError, ValueError) as exc:
            raise InputError("cannot use " + str(schema_path) + ": " + str(exc)) from exc
        self.vocabulary = _read_json(root / "references" / "label-vocabulary.json")
        scoring_path = root / "references" / "scoring-standard.md"
        try:
            scoring_text = scoring_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise InputError("cannot read " + str(scoring_path) + ": " + str(exc)) from exc
        self.chain_ids = _parse_chain_ids(scoring_text)
        label = self.vocabulary.get("label")
        if not isinstance(label, dict):
            raise InputError("references/label-vocabulary.json has no label object")
        for dimension in ("stance", "conviction", "evidence", "contingency", "short"):
            if not isinstance(label.get(dimension), list):
                raise InputError(
                    "references/label-vocabulary.json has no list for label." + dimension
                )
        self.label_values = {key: list(value) for key, value in label.items()}
        self.orders = {
            "stance": self.label_values["stance"],
            "conviction": self.label_values["conviction"],
            "evidence": self.label_values["evidence"],
        }


def _read_json(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError("cannot read " + str(path) + ": " + str(exc)) from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(str(path) + " is not valid JSON: " + str(exc)) from exc


def _parse_chain_ids(text: str) -> List[str]:
    """The `CC-nn` ids of the chain constraint table, in file order."""
    body = text
    start = text.find("## Chain Constraints")
    if start != -1:
        rest = text[start + len("## Chain Constraints") :]
        end = rest.find("\n## ")
        body = rest if end == -1 else rest[:end]
    ids = re.findall(r"^\|\s*(CC-\d{2})\s*\|", body, re.M)
    if not ids:
        raise InputError("references/scoring-standard.md has no chain constraint rows")
    return ids


def load_repo_inputs(root: Path = ROOT) -> RepoInputs:
    return RepoInputs(root)


# --------------------------------------------------------------------------------------
# output text parsing
# --------------------------------------------------------------------------------------


def normalize_heading(text: str) -> str:
    cleaned = TAG_RE.sub(" ", text)
    cleaned = unescape(cleaned)
    cleaned = " ".join(cleaned.split())
    cleaned = cleaned.strip("#*`_ ").rstrip(":")
    return cleaned.lower()


def normalize_cell(cell: Any) -> str:
    text = " ".join(str(cell).split())
    text = text.strip("*`_ ")
    text = text.replace("–", "-").replace("—", "-")
    return text.lower()


def to_plain_text(text: str) -> str:
    """A tag-free rendering of the output; Markdown is returned unchanged."""
    if not HTML_LIKE_RE.search(text):
        return text
    out = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>", " ", text)
    out = re.sub(r"(?i)<br\s*/?>", " ", out)
    out = BLOCK_TAG_RE.sub("\n", out)
    out = TAG_RE.sub("", out)
    return unescape(out)


def search_text(text: str) -> str:
    """Lowercase text with dashes turned into spaces, for phrase search."""
    lowered = text.lower()
    for dash in ("–", "—", "−"):
        lowered = lowered.replace(dash, "-")
    lowered = lowered.replace("-", " ")
    return " ".join(lowered.split())


def has_word(haystack: str, *words: str) -> bool:
    for word in words:
        pattern = r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])"
        if re.search(pattern, haystack):
            return True
    return False


def heading_candidates(text: str) -> List[Tuple[int, str, bool]]:
    """(offset, normalized text, from a footer) for every heading-like span."""
    candidates: List[Tuple[int, str, bool]] = []

    offset = 0
    in_fence = False
    for line in text.splitlines(keepends=True):
        if FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            match = ATX_RE.match(line)
            if match:
                candidates.append((offset, normalize_heading(match.group(2)), False))
        offset += len(line)

    for match in HTML_HEADING_RE.finditer(text):
        candidates.append((match.start(), normalize_heading(match.group(2)), False))

    for match in FOOTER_RE.finditer(text):
        inner = match.group(1)
        base = match.start(1)
        boundaries = [0]
        boundaries.extend(item.end() for item in FOOTER_BREAK_RE.finditer(inner))
        boundaries.append(len(inner))
        for index in range(len(boundaries) - 1):
            start, end = boundaries[index], boundaries[index + 1]
            candidate = normalize_heading(inner[start:end])
            if candidate:
                candidates.append((base + start, candidate, True))

    candidates.sort(key=lambda item: item[0])
    return candidates


def _top_level_headings(text: str) -> List[Tuple[int, str]]:
    """(offset, normalized text) for level-1 and level-2 headings outside fenced code."""
    found: List[Tuple[int, str]] = []
    offset = 0
    in_fence = False
    for line in text.splitlines(keepends=True):
        if FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            match = ATX_RE.match(line)
            if match and len(match.group(1)) <= 2:
                found.append((offset, normalize_heading(match.group(2))))
        offset += len(line)
    for match in HTML_HEADING_RE.finditer(text):
        if int(match.group(1)) <= 2:
            found.append((match.start(), normalize_heading(match.group(2))))
    found.sort(key=lambda item: item[0])
    return found


def first_heading_position(
    headings: Sequence[Tuple[int, str, bool]], wanted: str
) -> Optional[int]:
    target = normalize_heading(wanted)
    for offset, text, from_footer in headings:
        if text == target or (from_footer and text.startswith(target)):
            return offset
    return None


def split_markdown_row(line: str) -> List[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    parts = body.replace("\\|", "\u0000").split("|")
    return [part.replace("\u0000", "|").strip() for part in parts]


def _is_separator_row(cells: Sequence[str]) -> bool:
    return bool(cells) and all(cell and set(cell) <= set("-: ") for cell in cells)


def markdown_tables(text: str) -> List[Dict[str, Any]]:
    tables: List[Dict[str, Any]] = []
    lines = text.splitlines()
    index = 0
    in_fence = False
    while index < len(lines):
        line = lines[index]
        if FENCE_RE.match(line):
            in_fence = not in_fence
            index += 1
            continue
        if not in_fence and line.strip().startswith("|"):
            block: List[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                block.append(lines[index])
                index += 1
            rows = [split_markdown_row(item) for item in block]
            rows = [row for row in rows if not _is_separator_row(row)]
            if rows:
                tables.append({"header": rows[0], "rows": rows[1:]})
            continue
        index += 1
    return tables


class _TableParser(HTMLParser):
    """Collect `<table>` rows as (text, is_header_cell) pairs."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: List[List[List[Tuple[str, bool]]]] = []
        self._stack: List[Dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag == "table":
            self._stack.append({"rows": [], "row": None, "cell": None})
        elif not self._stack:
            return
        elif tag == "tr":
            self._stack[-1]["row"] = []
        elif tag in ("td", "th"):
            self._stack[-1]["cell"] = {"text": [], "header": tag == "th"}

    def handle_endtag(self, tag: str) -> None:
        if not self._stack:
            return
        table = self._stack[-1]
        if tag in ("td", "th"):
            cell = table["cell"]
            if cell is not None:
                if table["row"] is None:
                    table["row"] = []
                table["row"].append((" ".join("".join(cell["text"]).split()), cell["header"]))
                table["cell"] = None
        elif tag == "tr":
            if table["row"] is not None:
                table["rows"].append(table["row"])
                table["row"] = None
        elif tag == "table":
            self.tables.append(self._stack.pop()["rows"])

    def handle_data(self, data: str) -> None:
        if self._stack and self._stack[-1]["cell"] is not None:
            self._stack[-1]["cell"]["text"].append(data)


def html_tables(text: str) -> List[Dict[str, Any]]:
    if not HTML_LIKE_RE.search(text):
        return []
    parser = _TableParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception:  # a malformed document yields no HTML tables, not a crash
        return []
    tables: List[Dict[str, Any]] = []
    for rows in parser.tables:
        if not rows:
            continue
        header_row = rows[0]
        for row in rows:
            if any(is_header for _, is_header in row):
                header_row = row
                break
        tables.append(
            {
                "header": [cell for cell, _ in header_row],
                "rows": [[cell for cell, _ in row] for row in rows if row is not header_row],
            }
        )
    return tables


def table_has_headers(table: Dict[str, Any], wanted: Sequence[str]) -> bool:
    header = {normalize_cell(cell) for cell in table["header"]}
    return all(normalize_cell(token) in header for token in wanted)


def any_table_has_headers(tables: Sequence[Dict[str, Any]], wanted: Sequence[str]) -> bool:
    return any(table_has_headers(table, wanted) for table in tables)


def cell_mentions(cell: Any, token: str) -> bool:
    text = normalize_cell(cell)
    lowered = token.lower()
    if text == lowered:
        return True
    return re.match(r"^" + re.escape(lowered) + r"[\s:.\-—]", text) is not None


def table_carries_tests(table: Dict[str, Any]) -> bool:
    cells = list(table["header"])
    for row in table["rows"]:
        cells.extend(row)
    return all(any(cell_mentions(cell, "T" + str(index)) for cell in cells) for index in range(1, 5))


# --------------------------------------------------------------------------------------
# card access helpers
# --------------------------------------------------------------------------------------


def _layers(card: Dict[str, Any]) -> Dict[str, Any]:
    layers = card.get("layers")
    return layers if isinstance(layers, dict) else {}


def _label(card: Dict[str, Any]) -> Dict[str, Any]:
    label = card.get("label")
    return label if isinstance(label, dict) else {}


def _list(card: Dict[str, Any], key: str) -> List[Any]:
    value = card.get(key)
    return value if isinstance(value, list) else []


def _dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _valuation(card: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    valuation = card.get("valuation")
    return valuation if isinstance(valuation, dict) else None


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _non_empty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _test_status(valuation: Dict[str, Any], name: str) -> Optional[str]:
    tests = _dict(valuation.get("tests"))
    test = _dict(tests.get(name))
    status = test.get("status")
    return status if isinstance(status, str) else None


def _carried_valuation(card: Dict[str, Any]) -> bool:
    """True when the valuation read is a dated prior lens output.

    A carried read was built in an earlier run: this card records its test statuses and
    aggregate read, not the WACC, real-yield, or band objects that produced them. An
    undated carried read does not qualify, because an undated input cannot be scored.
    """
    layer = _dict(_layers(card).get("valuation"))
    return layer.get("provenance") == "prior-lens-output" and bool(layer.get("as_of"))


def _full_test_count(valuation: Dict[str, Any]) -> int:
    tests = _dict(valuation.get("tests"))
    count = 0
    for name in ("T1", "T2", "T3", "T4"):
        if _test_status(valuation, name) == "Full":
            count += 1
    return count


def _collect_source_refs(card: Dict[str, Any]) -> List[Tuple[str, str]]:
    refs: List[Tuple[str, str]] = []
    for index, figure in enumerate(_list(card, "core_figures")):
        for source_id in _dict(figure).get("source_ids", []) or []:
            refs.append(("core_figures[" + str(index) + "]", source_id))
    for name, layer in sorted(_layers(card).items()):
        for source_id in _dict(layer).get("source_ids", []) or []:
            refs.append(("layers." + name, source_id))
    valuation = _valuation(card)
    if valuation is not None:
        tests = _dict(valuation.get("tests"))
        for name in sorted(tests):
            for source_id in _dict(tests[name]).get("source_ids", []) or []:
                refs.append(("valuation.tests." + name, source_id))
        real_yield = _dict(valuation.get("real_yield"))
        for source_id in real_yield.get("source_ids", []) or []:
            refs.append(("valuation.real_yield", source_id))
    for index, row in enumerate(_list(card, "freshness")):
        source_id = _dict(row).get("source_id")
        if source_id is not None:
            refs.append(("freshness[" + str(index) + "]", source_id))
    return refs


def _quick_skill(ctx: "Context") -> Optional[str]:
    """The skill that owns a quick-mode card's layers.

    `--skill` names it. Without the flag it is inferred from the layers the card did
    not skip when a single skill owns them all, so C2, C3, and C6 are not skipped for
    the plain two-argument invocation. When more than one skill owns them the owner
    is unknown and C2 reports it.
    """
    if ctx.skill:
        return ctx.skill
    owners = {
        LAYER_OWNER[name]
        for name, layer in _layers(ctx.card).items()
        if name in LAYER_OWNER and _dict(layer).get("status") != "skipped"
    }
    return next(iter(owners)) if len(owners) == 1 else None


def _required_layers(ctx: "Context") -> List[str]:
    mode = ctx.card.get("mode")
    if mode == "quick":
        skill = _quick_skill(ctx)
        if not skill:
            return []
        names = QUICK_LAYERS.get(skill, (SKILL_LAYER[skill],))
        layers = _layers(ctx.card)
        run = [name for name in names if _dict(layers.get(name)).get("status") != "skipped"]
        return run if run else list(names)
    return list(MODE_LAYERS.get(mode, ())) if isinstance(mode, str) else []


def _block_lines(ctx: "Context", block: str) -> List[str]:
    """The lines of one output block, from its heading to the next heading."""
    start = first_heading_position(ctx.headings, block)
    if start is None:
        return []
    later = [offset for offset, _, _ in ctx.headings if offset > start]
    end = min(later) if later else len(ctx.text)
    return ctx.text[start:end].splitlines()


class Context:
    """Everything a check needs, parsed once."""

    def __init__(
        self,
        card: Any,
        text: str,
        skill: Optional[str] = None,
        repo: Optional[RepoInputs] = None,
        lang: str = "en",
        companion: Optional[str] = None,
        companion_name: Optional[str] = None,
    ) -> None:
        if lang not in WORDS:
            raise InputError("lang " + repr(lang) + " is not one of " + ", ".join(sorted(WORDS)))
        self.lang = lang
        self.words = WORDS[lang]
        self.raw_card = card
        self.card: Dict[str, Any] = card if isinstance(card, dict) else {}
        self.text = text
        self.plain = to_plain_text(text)
        self.search = search_text(self.plain)
        self.headings = heading_candidates(text)
        self.tables = markdown_tables(text) + html_tables(text)
        self.skill = skill
        self.repo = repo if repo is not None else load_repo_inputs()
        # the audit companion's own text and file name, when one is supplied
        self.companion = companion
        self.companion_name = companion_name


# --------------------------------------------------------------------------------------
# structure
# --------------------------------------------------------------------------------------


def check_str1(ctx: Context) -> List[str]:
    words = ctx.words
    problems: List[str] = []
    found: List[Tuple[int, str]] = []
    for block in words.blocks:
        position = first_heading_position(ctx.headings, block)
        if position is None:
            problems.append("missing required block heading " + repr(block))
        else:
            found.append((position, block))
    if len(found) == len(words.blocks):
        order = [block for _, block in sorted(found, key=lambda item: item[0])]
        if order != list(words.blocks):
            problems.append("required blocks are out of order: " + " -> ".join(order))
        else:
            positions = {block: position for position, block in found}
            start, end = positions[words.blocks[3]], positions[words.blocks[5]]
            allowed = {normalize_heading(name) for name in (words.blocks[3], words.blocks[4])}
            for offset, heading in _top_level_headings(ctx.text):
                if start < offset < end and heading not in allowed:
                    problems.append(
                        "block "
                        + repr(heading)
                        + " sits between "
                        + words.blocks[3]
                        + " and "
                        + words.blocks[5]
                        + "; a domain block belongs before "
                        + words.blocks[0]
                        + " or between "
                        + words.blocks[2]
                        + " and "
                        + words.blocks[3]
                    )
    return problems


def check_str2(ctx: Context) -> List[str]:
    if ctx.words.disclaimer in ctx.text:
        return []
    squeezed = " ".join(ctx.plain.split())
    if " ".join(ctx.words.disclaimer.split()) in squeezed:
        return []
    return ["the exact disclaimer sentence is missing"]


def check_str3(ctx: Context) -> List[str]:
    scored = any(
        normalize_cell(cell) == ctx.words.score_header
        for table in ctx.tables
        for cell in table["header"]
    )
    if not scored:
        return []
    for name in ctx.words.score_headings:
        if first_heading_position(ctx.headings, name) is not None:
            return []
    return [
        "a table has a "
        + ctx.words.score_header
        + " header cell but no "
        + ", ".join(ctx.words.score_headings)
        + " heading"
    ]


def _is_label_line(line: str, words: Words) -> bool:
    """True when the line carries the label line's three fields, in either language."""
    haystack = search_text(line)
    return all(has_word(haystack, *group) for group in words.label_line)


def _label_line_offsets(text: str, words: Words) -> set:
    """The offsets of every line that belongs to a label line, in its one-line or two-line form."""
    lines = _line_offsets(text)
    starts: set = set()
    for index, (offset, line) in enumerate(lines):
        if not _is_label_line(line, words):
            continue
        starts.add(offset)
        # the canonical form carries the stance on the line above the three fields
        above = index - 1
        while above >= 0 and not lines[above][1].strip():
            above -= 1
        if above < 0:
            continue
        previous = lines[above][1].strip()
        if previous.startswith(("#", "|")) or HTML_HEADING_RE.match(previous):
            continue
        # a finished sentence above the fields is prose, not the label line's first half
        if re.search(r"[.。!?！？]$", re.sub(r"(?i)</[a-z0-9]+>$", "", previous)):
            continue
        starts.add(lines[above][0])
    return starts


def check_str4(ctx: Context) -> List[str]:
    if ctx.card.get("profile") != "condensed":
        return []
    words = ctx.words
    if not words.condensed:
        return [
            "a condensed output is not validated in "
            + ctx.lang
            + "; the condensed wording is defined for en only"
        ]
    problems: List[str] = []

    if not any(_is_label_line(line, words) for line in ctx.plain.splitlines()):
        problems.append("no label line carrying " + _join(words.label_line))

    if not any_table_has_headers(ctx.tables, words.layer_table_headers):
        problems.append(
            "no layer table whose header has " + " and ".join(words.layer_table_headers)
        )

    valuation = _valuation(ctx.card)
    if valuation is not None:
        if not any(table_carries_tests(table) for table in ctx.tables):
            problems.append("no four-test table carrying T1, T2, T3, and T4")
        if _test_status(valuation, "T3") != "Missing":
            missing = [
                name
                for name, alternatives in words.wacc_components
                if not has_word(ctx.search, *alternatives)
            ]
            if missing:
                problems.append("the WACC component line is missing " + ", ".join(missing))
        grade = _dict(valuation.get("denominator")).get("grade")
        if isinstance(grade, str) and grade != "Clean":
            if not has_word(ctx.search, grade.lower()):
                problems.append("the denominator grade " + grade + " is not stated")
            if not has_word(ctx.search, *words.bridge_words):
                problems.append("no bridge summary for a denominator graded " + grade)

    if not has_word(ctx.search, *words.breach_words):
        problems.append("no breach count")

    if not any_table_has_headers(ctx.tables, words.core_figure_headers):
        problems.append(
            "no core figure table whose header has " + " and ".join(words.core_figure_headers)
        )

    if not any_table_has_headers(ctx.tables, words.pool_headers):
        problems.append(
            "no source pool table whose header has " + " and ".join(words.pool_headers)
        )

    triggers = _list(ctx.card, "triggers")
    if not 2 <= len(triggers) <= 4:
        problems.append("a condensed output needs 2-4 triggers, the card has " + str(len(triggers)))

    return problems


# --------------------------------------------------------------------------------------
# the reader layer: the opening summary, first-use glosses, the audit companion, the budget
# --------------------------------------------------------------------------------------


def _join(groups: Sequence[Sequence[str]]) -> str:
    """`a or b`, `c`, and `d` for the alternatives a check accepts."""
    parts = [" or ".join(group) for group in groups]
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + ", and " + parts[-1]


def _line_offsets(text: str) -> List[Tuple[int, str]]:
    """(offset, line) for every line of the text, line endings kept."""
    lines: List[Tuple[int, str]] = []
    offset = 0
    for line in text.splitlines(keepends=True):
        lines.append((offset, line))
        offset += len(line)
    return lines


def _prose_line_offsets(raw: str) -> List[Tuple[int, str]]:
    """(offset, line) for the output's prose lines: no table, code block, figure, or navigation."""
    plain = to_plain_text(NON_PROSE_HTML_RE.sub(" ", raw))
    lines: List[Tuple[int, str]] = []
    in_fence = False
    for offset, line in _line_offsets(plain):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or line.lstrip().startswith("|"):
            continue
        lines.append((offset, line))
    return lines


def _prose_lines(raw: str) -> List[str]:
    return [line for _, line in _prose_line_offsets(raw)]


def _count_sentences(text: str) -> int:
    return len(SENTENCE_END_RE.findall(ABBREVIATION_RE.sub(" ", text)))


def _is_summary_heading(text: str, words: Words) -> bool:
    for name in words.summary_headings:
        if text == name or text.startswith(name) or text.endswith(name):
            return True
        if text.startswith(name + " ") or text.endswith(" " + name):
            return True
    return False


def _opening_summary(ctx: Context) -> Optional[Tuple[str, str]]:
    """(heading, raw text) of the opening summary block, or None when there is none."""
    first_required: Optional[int] = None
    for block in ctx.words.blocks:
        position = first_heading_position(ctx.headings, block)
        if position is not None and (first_required is None or position < first_required):
            first_required = position
    score_headings = {normalize_heading(name) for name in ctx.words.score_headings}
    for offset, text, _ in ctx.headings:
        if first_required is not None and offset >= first_required:
            break
        # a scorecard heading is not the opening summary, even though it ends with the word
        if text in score_headings:
            continue
        if _is_summary_heading(text, ctx.words):
            later = [item for item, _, _ in ctx.headings if item > offset]
            return text, ctx.text[offset : min(later) if later else len(ctx.text)]
    return None


def check_str5(ctx: Context) -> List[str]:
    """The opening summary: the label line, three to six sentences, and no rule, test, or screen ID."""
    found = _opening_summary(ctx)
    if found is None:
        return [
            "no opening summary block: the output starts with a Conclusion or Summary block "
            "carrying the label line and three to six sentences"
        ]
    heading, raw = found
    problems: List[str] = []
    plain = to_plain_text(NON_PROSE_HTML_RE.sub(" ", raw))
    label_offsets = _label_line_offsets(plain, ctx.words)
    sentences = [
        line for offset, line in _prose_line_offsets(raw) if offset not in label_offsets
    ]
    if not label_offsets:
        problems.append(
            "the summary block "
            + repr(heading)
            + " carries no label line ("
            + _join(ctx.words.label_line)
            + ")"
        )
    body = "\n".join(sentences)
    count = _count_sentences(body)
    if not SUMMARY_SENTENCES[0] <= count <= SUMMARY_SENTENCES[1]:
        problems.append(
            "the summary has "
            + str(count)
            + " sentences; it needs three to six"
        )
    ids = set(RULE_ID_IN_TEXT_RE.findall(body))
    ids.update(token for _, _, token in _code_spans(body) if RULE_ID_RE.match(token))
    ids = sorted(ids)
    if ids:
        problems.append(
            "the summary sentences name "
            + ", ".join(ids)
            + "; a rule, test, or screen ID does not belong in the summary"
        )
    return problems


def _closed_tokens(ctx: Context) -> set:
    """Every closed-vocabulary value an output may print as a token."""
    vocabulary = ctx.repo.vocabulary
    tokens: set = set()
    for values in ctx.repo.label_values.values():
        tokens.update(values)
    layers = vocabulary.get("layers")
    if isinstance(layers, list):
        for layer in layers:
            if isinstance(layer, dict) and isinstance(layer.get("reads"), list):
                tokens.update(layer["reads"])
    reserved = vocabulary.get("reserved_tokens")
    if isinstance(reserved, list):
        tokens.update(reserved)
    tokens.update(FRESHNESS_GRADES)
    tokens.update(TREATMENTS)
    tokens.update(TEST_STATUSES)
    tokens.add("Substitute")
    return tokens


def _code_spans(text: str) -> List[Tuple[int, int, str]]:
    """(start, end, token) for every code span, Markdown or HTML, in document order."""
    spans: List[Tuple[int, int, str]] = []
    for pattern in CODE_SPAN_RES:
        for match in pattern.finditer(text):
            token = unescape(TAG_RE.sub("", match.group(1))).strip()
            spans.append((match.start(), match.end(), token))
    spans.sort()
    return spans


def _non_prose_ranges(text: str) -> List[Tuple[int, int]]:
    """The spans of the raw text that are not prose: tables, code, figures, headings, navigation."""
    ranges = [(match.start(), match.end()) for match in NON_PROSE_HTML_RE.finditer(text)]
    ranges.extend((match.start(), match.end()) for match in HTML_HEADING_RE.finditer(text))
    offset = 0
    in_fence = False
    for line in text.splitlines(keepends=True):
        start, end = offset, offset + len(line)
        offset = end
        if FENCE_RE.match(line):
            in_fence = not in_fence
            ranges.append((start, end))
        elif in_fence or line.lstrip().startswith("|"):
            ranges.append((start, end))
    return ranges


def _gloss_after(text: str, end: int) -> Optional[str]:
    """The reader-language gloss that follows a code span, or None when there is none."""
    match = GLOSS_RE.match(text, end)
    if match is None:
        return None
    inner = re.sub(r"`[^`]*`", "", match.group(2))
    inner = re.sub(r"(?is)<code\b.*?</code\s*>", "", inner)
    return inner if READER_LANGUAGE_RE.search(inner) else None


def check_str6(ctx: Context) -> List[str]:
    """A closed-vocabulary token or a rule ID is glossed the first time prose uses it."""
    tokens = _closed_tokens(ctx)
    ranges = _non_prose_ranges(ctx.text)
    label_starts = _label_line_offsets(ctx.text, ctx.words)
    seen: set = set()
    problems: List[str] = []
    for start, end, token in _code_spans(ctx.text):
        if token in seen or (token not in tokens and not RULE_ID_RE.match(token)):
            continue
        if any(low <= start < high for low, high in ranges):
            continue
        if ctx.text.rfind("\n", 0, start) + 1 in label_starts:
            continue
        seen.add(token)
        if _gloss_after(ctx.text, end) is None:
            problems.append(
                "the first use of `"
                + token
                + "` in prose carries no gloss; a closed-vocabulary token or a rule ID is "
                "followed, on first use, by a plain-language gloss in parentheses"
            )
    return problems


def _audit_tables(words: Words) -> Tuple[Tuple[str, Tuple[str, ...]], ...]:
    """(name, headers) of the three audit tables a companion file carries in full."""
    return (
        ("core figure check", words.core_figure_headers),
        ("data freshness", words.freshness_headers),
        ("source pool", words.pool_headers),
    )


def check_str7(ctx: Context) -> List[str]:
    """A card with more than twelve rows of an audit list keeps the full table in a companion file."""
    counts = {
        "core figure check": len(_list(ctx.card, "core_figures")),
        "data freshness": len(_list(ctx.card, "freshness")),
        "source pool": len(_list(ctx.card, "source_pool")),
    }
    over = {kind: count for kind, count in counts.items() if count > AUDIT_ROW_CAP}
    if not over:
        return []
    problems: List[str] = []
    named = COMPANION_NAME_RE.search(ctx.plain)
    if named is None:
        problems.append(
            "the card carries "
            + ", ".join(str(count) + " " + kind + " rows" for kind, count in over.items())
            + "; the body prints at most "
            + str(AUDIT_ROW_CAP)
            + " rows of each and names the companion file that carries the full tables"
        )
    for kind, headers in _audit_tables(ctx.words):
        for table in ctx.tables:
            if table_has_headers(table, headers) and len(table["rows"]) > AUDIT_ROW_CAP:
                problems.append(
                    "the body prints "
                    + str(len(table["rows"]))
                    + " rows in the "
                    + kind
                    + " table; at most "
                    + str(AUDIT_ROW_CAP)
                    + " belong in the body"
                )
    if ctx.companion is not None:
        if named is not None and named.group(0) != ctx.companion_name:
            problems.append(
                "the output names "
                + named.group(0)
                + " as its companion, but "
                + str(ctx.companion_name)
                + " was supplied"
            )
        tables = markdown_tables(ctx.companion) + html_tables(ctx.companion)
        for kind, headers in _audit_tables(ctx.words):
            if kind not in over:
                continue
            rows = sum(len(table["rows"]) for table in tables if table_has_headers(table, headers))
            if rows < over[kind]:
                problems.append(
                    "the companion file carries "
                    + str(rows)
                    + " rows of the "
                    + kind
                    + " table; the card has "
                    + str(over[kind])
                )
    return problems


def check_str8(ctx: Context) -> List[str]:
    """Prose outside tables, code, and figures stays inside the length budget."""
    prose = "\n".join(_prose_lines(ctx.text))
    if ctx.lang == "zh-CN":
        length = len(re.sub(r"\s+", "", prose))
    else:
        length = len(EN_WORD_RE.findall(prose))
    budget = LENGTH_BUDGET[ctx.lang]
    if length > budget:
        return [
            "prose outside tables, code, and figures runs to "
            + str(length)
            + " "
            + ctx.words.length_unit
            + "; the budget is "
            + str(budget)
        ]
    return []


# --------------------------------------------------------------------------------------
# label
# --------------------------------------------------------------------------------------


def check_l1(ctx: Context) -> List[str]:
    label = _label(ctx.card)
    if not label:
        return ["the card has no label object"]
    problems: List[str] = []
    for dimension in ("stance", "conviction", "evidence", "contingency", "short"):
        allowed = ctx.repo.label_values.get(dimension, [])
        value = label.get(dimension)
        if dimension == "short" and value is None:
            continue
        if value not in allowed:
            problems.append(
                "label." + dimension + " " + repr(value) + " is not in the vocabulary " + repr(allowed)
            )
    return problems


def check_l2(ctx: Context) -> List[str]:
    label = _label(ctx.card)
    if not label:
        return ["the card has no label object"]
    problems: List[str] = []
    stance = label.get("stance")
    conviction = label.get("conviction")
    evidence = label.get("evidence")
    contingency = label.get("contingency")
    short = label.get("short")

    if stance == "add-candidate":
        if conviction not in ("medium", "high"):
            problems.append("G1: add-candidate requires conviction medium or high")
        if evidence == "gap":
            problems.append("G1: add-candidate requires evidence other than gap")

    if evidence == "gap":
        if conviction != "low":
            problems.append("G2: evidence gap requires conviction low")
        if stance == "add-candidate":
            problems.append("G2: evidence gap cannot carry add-candidate")

    if short == "short-candidate":
        if conviction not in ("medium", "high"):
            problems.append("G3: short-candidate requires conviction medium or high")
        if evidence == "gap":
            problems.append("G3: short-candidate requires evidence other than gap")
        if stance not in ("avoid", "exit-review"):
            problems.append("G3: short-candidate requires the stance avoid or exit-review")

    if contingency == "event-dated":
        event = label.get("event")
        if not _non_empty_text(event):
            problems.append("G6: an event-dated label must name the event")
        event_date = _parse_date(label.get("event_date"))
        if event_date is None:
            problems.append("G6: an event-dated label must carry event_date")
        else:
            review_due = _parse_date(label.get("review_due"))
            if review_due is None:
                problems.append("G6: review_due is missing or not a date")
            else:
                delta = (review_due - event_date).days
                if delta < 0 or delta > 4:
                    problems.append(
                        "G6: review_due "
                        + label.get("review_due", "")
                        + " must be the event date "
                        + label.get("event_date", "")
                        + " or within four calendar days after it"
                    )
            as_of = _parse_date(ctx.card.get("as_of"))
            if as_of is not None and event_date < as_of:
                problems.append("G6: the event date is before as_of")

    if not isinstance(ctx.raw_card, dict) or not isinstance(ctx.raw_card.get("label"), dict):
        problems.append("G7: the card must carry exactly one label object")

    return problems


def check_l3(ctx: Context) -> List[str]:
    label = _label(ctx.card)
    token = label.get("binding_constraint")
    if not _non_empty_text(token):
        return ["binding_constraint is empty"]
    token = token.strip()

    if token == "NONE":
        if _list(ctx.card, "bounds"):
            return ["binding_constraint NONE is only valid when the card carries no bounds"]
        return []
    if token.startswith("GATE:"):
        if token.lower() in ctx.plain.lower():
            return []
        return ["binding_constraint " + token + " does not appear in the output text"]
    if CC_RE.match(token):
        if token not in ctx.repo.chain_ids:
            return [
                "binding_constraint "
                + token
                + " is not a chain constraint row in references/scoring-standard.md"
            ]
        return []
    if TEST_ID_RE.match(token):
        if _valuation(ctx.card) is None:
            return [
                "binding_constraint "
                + token
                + " names a valuation test but the card has no valuation object"
            ]
        return []
    if token.startswith("RED-FLAG:"):
        if token.lower() in ctx.plain.lower():
            return []
        return ["binding_constraint " + token + " does not appear in the output text"]
    if token.startswith("GAP:"):
        questions = [item for item in _list(ctx.card, "open_questions") if isinstance(item, str)]
        if any(token.lower() in item.lower() for item in questions):
            return []
        if token.lower() in ctx.plain.lower():
            return []
        return ["binding_constraint " + token + " appears in neither open_questions nor the output"]
    if GRAMMAR_ID_RE.match(token):
        return [
            "binding_constraint "
            + token
            + " is a grammar rule; the binding constraint must be a chain row, a valuation test, a red flag, an evidence gap, a skill gate, or NONE"
        ]
    return ["binding_constraint " + token + " is not a recognised rule id"]


class Words(NamedTuple):
    """The words one language prints in an output.

    A label value, a freshness grade, a valuation test status, a rule id, and a source id
    are closed vocabularies that stay in English in every language, so only the words
    around them are translated. A field is None, or False for `condensed`, when the
    language has no wording for it yet; the check that needs it then says so instead of
    passing without looking.
    """

    blocks: Tuple[str, ...]
    disclaimer: str
    score_header: str
    score_headings: Tuple[str, ...]
    core_figure_headers: Tuple[str, ...]
    bounds_headers: Tuple[str, ...]
    layer_bounds_headers: Optional[Tuple[str, ...]]
    layer_names: Dict[str, str]
    layer_words: Dict[str, Tuple[str, ...]]
    freshness_blocks: Tuple[str, ...]
    gap_word: str
    illustrative: str
    condensed: bool
    summary_headings: Tuple[str, ...]
    # a label line carries one word from each group; the canonical English words always count
    label_line: Tuple[Tuple[str, ...], ...]
    layer_table_headers: Tuple[str, ...]
    pool_headers: Tuple[str, ...]
    freshness_headers: Tuple[str, ...]
    wacc_components: Tuple[Tuple[str, Tuple[str, ...]], ...]
    bridge_words: Tuple[str, ...]
    breach_words: Tuple[str, ...]
    length_unit: str


# The Chinese wording is the one the Chinese edition of the full-chain case prints.
ZH_LAYER_NAMES = {
    "市场环境": "regime",
    "行业": "sector",
    "公司": "company",
    "估值": "valuation",
    "催化剂": "catalyst",
    "组合": "portfolio",
    "交易计划": "trade_plan",
    "标签": "label",
}

WORDS: Dict[str, Words] = {
    "en": Words(
        blocks=REQUIRED_BLOCKS,
        disclaimer=DISCLAIMER,
        score_header="score",
        score_headings=SCORE_SUBSTITUTES,
        core_figure_headers=("Cross-check", "Treatment"),
        bounds_headers=("rule", "bound", "from layer"),
        layer_bounds_headers=("layer", "bounds"),
        layer_names=LAYER_ROW_NAMES,
        layer_words=LAYER_WORDS,
        freshness_blocks=("Data Freshness", "Confidence And Limits"),
        gap_word="unavailable",
        illustrative="illustrative",
        condensed=True,
        summary_headings=SUMMARY_HEADINGS["en"],
        label_line=(("horizon",), ("review",), ("binding constraint",)),
        layer_table_headers=("Status", "Provenance", "Bounds"),
        pool_headers=("ID", "Tier", "Locator", "Used in"),
        freshness_headers=("Freshness",),
        wacc_components=WACC_COMPONENTS,
        bridge_words=("bridge",),
        breach_words=("breach", "breaches"),
        length_unit="words",
    ),
    "zh-CN": Words(
        blocks=("风险信号", "决策影响", "什么会改变观点", "数据时效性", "证据来源", "免责声明"),
        disclaimer="本报告为公开市场研究，仅供参考，不构成投资建议。",
        score_header="评分",
        score_headings=("评分汇总", "设定质量", "市场环境轴"),
        core_figure_headers=("交叉核对", "处理"),
        bounds_headers=("规则", "上限", "来源层"),
        layer_bounds_headers=None,
        layer_names=ZH_LAYER_NAMES,
        layer_words={
            key: (name,) for name, key in ZH_LAYER_NAMES.items() if key != "label"
        },
        freshness_blocks=("数据时效性",),
        gap_word="unavailable",
        illustrative="说明性",
        condensed=True,
        summary_headings=SUMMARY_HEADINGS["zh-CN"],
        label_line=(
            ("horizon", "期限"),
            ("review", "复盘", "复核"),
            ("binding constraint", "约束条件"),
        ),
        layer_table_headers=("状态", "来源性质", "上限"),
        pool_headers=("ID", "证据等级", "定位链接", "用于"),
        freshness_headers=("时效等级",),
        wacc_components=ZH_WACC_COMPONENTS,
        bridge_words=("bridge", "桥接"),
        breach_words=("breach", "breaches", "触发", "突破"),
        length_unit="characters",
    ),
}


def _bound_key(text: Any) -> str:
    """A bound as the card writes it: no spaces, ASCII operators, no code marks."""
    if not isinstance(text, str):
        return ""
    return "".join(text.split()).strip("`*_").replace("≤", "<=").replace("≠", "!=")


def _layer_key(text: Any, words: Optional[Words] = None) -> str:
    """A layer as the card names it, whatever the output calls it."""
    key = str(text).strip().strip("`*_").lower().replace(" ", "_").replace("-", "_")
    return words.layer_names.get(key, key) if words is not None else key


PRINTED_BOUND_RE = re.compile(r"(stance|conviction|evidence|contingency)\s*(<=|!=|=|≤|≠)\s*([a-z-]+)")


def _printed_bounds(cell: Any) -> set:
    """The bound strings a table cell lists, whatever separates or annotates them."""
    return {_bound_key("".join(match)) for match in PRINTED_BOUND_RE.findall(str(cell))}


def _document_bounds_problems(ctx: Context, bounds: List[Any]) -> List[str]:
    """The bounds a document prints are the card's, table by table."""
    problems: List[str] = []
    card_rows = {
        (
            str(_dict(entry).get("rule", "")).strip().strip("`*_"),
            _bound_key(_dict(entry).get("bound")),
            _layer_key(_dict(entry).get("from_layer"), ctx.words),
        )
        for entry in bounds
    }
    layers = _layers(ctx.card)
    by_layer: Dict[str, set] = {}
    for entry in bounds:
        key = _bound_key(_dict(entry).get("bound"))
        if key:
            by_layer.setdefault(_layer_key(_dict(entry).get("from_layer"), ctx.words), set()).add(key)
    for name, layer in sorted(layers.items()):
        own = {
            _bound_key(text)
            for text in (_dict(layer).get("bounds") or [])
            if _bound_key(text)
        }
        for key in sorted(by_layer.get(name, set()) - own):
            problems.append(
                "the card's bounds attribute " + key + " to " + name + ", which the layer's own bounds do not carry"
            )
    for table in ctx.tables:
        header = [normalize_cell(cell) for cell in table["header"]]
        names = ctx.words.bounds_headers
        if set(names) <= set(header):
            at = {name: header.index(name) for name in names}
            printed = set()
            for row in table["rows"]:
                if len(row) <= max(at.values()):
                    continue
                printed.add(
                    (
                        row[at[names[0]]].strip().strip("`*_"),
                        _bound_key(row[at[names[1]]]),
                        _layer_key(row[at[names[2]]], ctx.words),
                    )
                )
            for key in sorted(printed - card_rows):
                problems.append(
                    "the document's bounds table lists " + " | ".join(key) + ", which the card's bounds do not carry"
                )
            for key in sorted(card_rows - printed):
                problems.append(
                    "the card's bounds carry " + " | ".join(key) + ", which the document's bounds table does not list"
                )
        elif ctx.words.layer_bounds_headers and set(ctx.words.layer_bounds_headers) <= set(header):
            layer_name, bounds_name = ctx.words.layer_bounds_headers
            layer_at, bounds_at = header.index(layer_name), header.index(bounds_name)
            for row in table["rows"]:
                if len(row) <= max(layer_at, bounds_at):
                    continue
                name = ctx.words.layer_names.get(normalize_cell(row[layer_at]).replace(" ", ""))
                if name is None:
                    continue
                printed = _printed_bounds(row[bounds_at])
                attributed = by_layer.get(name, set())
                for key in sorted(printed - attributed):
                    problems.append(
                        "the document's " + name + " row lists the bound " + key + ", which the card does not attribute to " + name
                    )
                for key in sorted(attributed - printed):
                    problems.append(
                        "the card attributes the bound " + key + " to " + name + ", which the document's " + name + " row does not list"
                    )
    return problems


def check_l4(ctx: Context) -> List[str]:
    label = _label(ctx.card)
    bounds = _list(ctx.card, "bounds")
    problems: List[str] = []

    for index, entry in enumerate(bounds):
        entry = _dict(entry)
        text = entry.get("bound")
        match = BOUND_RE.match(text) if isinstance(text, str) else None
        if match is None:
            problems.append("bounds[" + str(index) + "] " + repr(text) + " is not a bound string")
            continue
        dimension, operator, value = match.groups()
        operator = BOUND_OPERATORS.get(operator, operator)
        actual = label.get(dimension)
        origin = str(entry.get("from_layer")) + " via " + str(entry.get("rule"))

        if dimension == "contingency":
            if operator == "<=":
                problems.append(
                    "bound " + repr(text) + " from " + origin + " is unenforceable: contingency has no order"
                )
            elif operator == "=" and actual != value:
                problems.append(
                    "bound " + repr(text) + " from " + origin + " is not satisfied by label.contingency " + repr(actual)
                )
            elif operator == "!=" and actual == value:
                problems.append(
                    "bound " + repr(text) + " from " + origin + " is not satisfied by label.contingency " + repr(actual)
                )
            continue

        order = ctx.repo.orders.get(dimension, [])
        if value not in order:
            problems.append("bound " + repr(text) + " names a value outside the " + dimension + " vocabulary")
            continue
        if actual not in order:
            problems.append("label." + dimension + " " + repr(actual) + " is not in the vocabulary")
            continue
        satisfied = True
        if operator == "<=":
            satisfied = order.index(actual) >= order.index(value)
        elif operator == "=":
            satisfied = actual == value
        elif operator == "!=":
            satisfied = actual != value
        if not satisfied:
            problems.append(
                "bound "
                + repr(text)
                + " from "
                + origin
                + " is not satisfied by label."
                + dimension
                + " "
                + repr(actual)
            )

    top_level = {
        (entry.get("bound"), entry.get("from_layer"))
        for entry in bounds
        if isinstance(entry, dict)
    }
    for name, layer in sorted(_layers(ctx.card).items()):
        for text in _dict(layer).get("bounds", []) or []:
            if (text, name) not in top_level:
                problems.append(
                    "layers."
                    + name
                    + " bound "
                    + repr(text)
                    + " has no top-level bounds entry with from_layer "
                    + repr(name)
                )
    problems.extend(_document_bounds_problems(ctx, bounds))
    return problems


def check_l5(ctx: Context) -> List[str]:
    order = ctx.repo.orders["evidence"]
    statuses: List[Tuple[str, str]] = []
    problems: List[str] = []
    for name, layer in sorted(_layers(ctx.card).items()):
        status = _dict(layer).get("status")
        if status == "skipped":
            continue
        if status not in order:
            problems.append("layers." + name + ".status " + repr(status) + " is not a layer status")
            continue
        statuses.append((name, status))
    if not statuses:
        problems.append("no layer that is not skipped, so label evidence cannot be derived")
        return problems
    weakest = max(statuses, key=lambda item: order.index(item[1]))
    actual = _label(ctx.card).get("evidence")
    if actual not in order:
        problems.append("label.evidence " + repr(actual) + " is not in the vocabulary")
    elif order.index(actual) < order.index(weakest[1]):
        problems.append(
            "label.evidence "
            + repr(actual)
            + " is stronger than the weakest layer status "
            + repr(weakest[1])
            + " (layers."
            + weakest[0]
            + ")"
        )
    return problems


def check_l6(ctx: Context) -> List[str]:
    as_of = _parse_date(ctx.card.get("as_of"))
    review_due = _parse_date(_label(ctx.card).get("review_due"))
    if as_of is None or review_due is None:
        return ["as_of or review_due is missing or not a date"]
    if review_due < as_of:
        return ["review_due " + _label(ctx.card).get("review_due", "") + " is before as_of " + ctx.card.get("as_of", "")]
    return []


def check_l7(ctx: Context) -> List[str]:
    horizon = _label(ctx.card).get("horizon_days")
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 1:
        return ["label.horizon_days " + repr(horizon) + " is not a positive integer"]
    return []


def check_l8(ctx: Context) -> List[str]:
    label = _label(ctx.card)
    triggers = []
    if label.get("stance") != "hold":
        triggers.append("a stance other than hold")
    if label.get("contingency") == "event-dated":
        triggers.append("an event-dated contingency")
    if label.get("short") is not None:
        triggers.append("the short-candidate flag")
    binding = label.get("binding_constraint")
    if (
        label.get("stance") == "hold"
        and isinstance(binding, str)
        and binding.strip()
        and binding.strip() != "NONE"
    ):
        triggers.append("a hold produced by a cap")
    if not triggers:
        return []
    red_team = _dict(_dict(ctx.card.get("review")).get("red_team"))
    problems: List[str] = []
    if red_team.get("ran") is not True:
        problems.append(
            "review.red_team.ran must be true because the label carries " + ", ".join(triggers)
        )
    if not _non_empty_text(red_team.get("opposing_case")):
        problems.append("review.red_team.opposing_case is empty")
    if not _non_empty_text(red_team.get("answer")):
        problems.append("review.red_team.answer is empty")
    return problems


# --------------------------------------------------------------------------------------
# evidence
# --------------------------------------------------------------------------------------


def check_e1(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        source_ids = _dict(figure).get("source_ids")
        if not isinstance(source_ids, list) or not source_ids:
            problems.append("core_figures[" + str(index) + "] has no source_id")
    for index, row in enumerate(_list(ctx.card, "freshness")):
        row = _dict(row)
        if row.get("source_id") is None and row.get("freshness") != "Unavailable":
            problems.append(
                "freshness[" + str(index) + "] has no source_id; only an Unavailable row may have none"
            )
    return problems


def check_e2(ctx: Context) -> List[str]:
    pool_ids = {
        _dict(entry).get("id")
        for entry in _list(ctx.card, "source_pool")
        if _dict(entry).get("id") is not None
    }
    problems: List[str] = []
    for where, source_id in _collect_source_refs(ctx.card):
        if source_id not in pool_ids:
            problems.append(where + " cites " + repr(source_id) + ", which is not in source_pool")
    # inside the Evidence Sources block every token is a citation; elsewhere a range is not
    block = "\n".join(_block_lines(ctx, ctx.words.blocks[4]))
    cited = set(SOURCE_TOKEN_RE.findall(block))
    cited.update(SOURCE_TOKEN_RE.findall(SOURCE_RANGE_RE.sub(" ", ctx.plain)))
    for token in sorted(cited):
        if token not in pool_ids:
            problems.append("the output cites " + token + ", which is not in source_pool")
    return problems


def check_e3(ctx: Context) -> List[str]:
    problems: List[str] = []
    undated: set = set()
    for index, entry in enumerate(_list(ctx.card, "source_pool")):
        entry = _dict(entry)
        for field in ("tier", "retrieved_at", "locator"):
            if not _non_empty_text(entry.get(field)):
                problems.append("source_pool[" + str(index) + "] has no " + field)
        if "published_at" not in entry:
            problems.append(
                "source_pool[" + str(index) + "] has no published_at; write null when the source states no publication date"
            )
        if not _non_empty_text(entry.get("as_of")):
            undated.add(entry.get("id"))
    for index, row in enumerate(_list(ctx.card, "freshness")):
        row = _dict(row)
        if row.get("source_id") not in undated or row.get("freshness") in ("Undated", "Unavailable"):
            continue
        if _non_empty_text(row.get("event_date")):
            continue
        problems.append(
            "freshness["
            + str(index)
            + "] is graded "
            + str(row.get("freshness"))
            + " from source "
            + str(row.get("source_id"))
            + ", which has no as_of; a row from an undated source is Undated unless it carries an event_date"
        )
    return problems


def check_e4(ctx: Context) -> List[str]:
    tiers = {
        _dict(entry).get("id"): _dict(entry).get("tier")
        for entry in _list(ctx.card, "source_pool")
    }
    problems: List[str] = []
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        figure = _dict(figure)
        if figure.get("treatment") not in ("Use", "Use with caveat"):
            continue
        source_ids = figure.get("source_ids")
        source_ids = source_ids if isinstance(source_ids, list) else []
        supported = any(tiers.get(source_id) in ("Tier 1", "Tier 2") for source_id in source_ids)
        estimated = figure.get("provenance") in ("estimated", "derived") and _non_empty_text(
            figure.get("estimate_method")
        )
        vendor = (
            figure.get("treatment") == "Use with caveat"
            and figure.get("provenance") == "vendor-derived"
            and _non_empty_text(figure.get("cross_check"))
        )
        if not (supported or estimated or vendor):
            problems.append(
                "core_figures["
                + str(index)
                + "] is treated as "
                + str(figure.get("treatment"))
                + " but has no Tier 1 or Tier 2 source, no estimated or derived provenance with an estimate_method, and no vendor-derived provenance with a cross-check, which is accepted for Use with caveat only"
            )
    return problems


def check_e5(ctx: Context) -> List[str]:
    problems: List[str] = []
    by_locator: Dict[str, str] = {}
    by_record: Dict[Tuple[str, str, str], str] = {}
    for entry in _list(ctx.card, "source_pool"):
        entry = _dict(entry)
        identifier = str(entry.get("id"))
        locator = entry.get("locator")
        if isinstance(locator, str):
            if locator in by_locator:
                problems.append(
                    "source_pool entries " + by_locator[locator] + " and " + identifier + " share the locator " + repr(locator)
                )
            else:
                by_locator[locator] = identifier
        record = (
            str(entry.get("publisher")),
            str(entry.get("title")),
            str(entry.get("as_of")),
        )
        if record in by_record:
            problems.append(
                "source_pool entries "
                + by_record[record]
                + " and "
                + identifier
                + " share publisher, title, and as_of"
            )
        else:
            by_record[record] = identifier
    return problems


def check_e6(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, row in enumerate(_list(ctx.card, "freshness")):
        grade = _dict(row).get("freshness")
        if grade not in FRESHNESS_GRADES:
            problems.append("freshness[" + str(index) + "].freshness " + repr(grade) + " is not one of the five grades")
    return problems


def check_e7(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, row in enumerate(_list(ctx.card, "freshness")):
        row = _dict(row)
        value = row.get("provenance")
        if value is None and row.get("freshness") == "Unavailable":
            continue
        if value not in PROVENANCE_VALUES:
            problems.append("freshness[" + str(index) + "].provenance " + repr(value) + " is not a provenance value")
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        value = _dict(figure).get("provenance")
        if value not in PROVENANCE_VALUES:
            problems.append("core_figures[" + str(index) + "].provenance " + repr(value) + " is not a provenance value")
    return problems


def check_e8(ctx: Context) -> List[str]:
    problems: List[str] = []
    illustrative = False
    for index, row in enumerate(_list(ctx.card, "freshness")):
        row = _dict(row)
        if row.get("provenance") != "illustrative":
            continue
        illustrative = True
        if row.get("freshness") in ("Fresh", "Lagged"):
            problems.append(
                "freshness["
                + str(index)
                + "] is illustrative but graded "
                + str(row.get("freshness"))
                + "; an illustrative row may only be Undated or Unavailable"
            )
    for figure in _list(ctx.card, "core_figures"):
        if _dict(figure).get("provenance") == "illustrative":
            illustrative = True
    if illustrative and ctx.words.illustrative not in ctx.plain[:400].lower():
        problems.append("the card carries illustrative data but the output has no illustrative banner in its first 400 characters")
    return problems


# --------------------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------------------


def check_d1(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, row in enumerate(_list(ctx.card, "freshness")):
        row = _dict(row)
        grade = row.get("freshness")
        prefix = "freshness[" + str(index) + "]"
        if grade == "Unavailable":
            if not _non_empty_text(row.get("reason")):
                problems.append(
                    prefix + " is graded Unavailable but carries no reason; the grade is for a search that found nothing, so state what was searched"
                )
            continue
        if not _non_empty_text(row.get("retrieved_at")):
            problems.append(prefix + " has no retrieved_at")
        if grade == "Undated":
            continue
        as_of = _non_empty_text(row.get("as_of"))
        event_date = _non_empty_text(row.get("event_date"))
        if not (as_of or event_date or _non_empty_text(row.get("published_at"))):
            problems.append(prefix + " is graded " + str(grade) + " but carries no as_of, published_at, or event_date")
        elif not (as_of or event_date):
            problems.append(prefix + " is graded " + str(grade) + " but has no as_of; a publication date does not date the value")
    return problems


def check_d2(ctx: Context) -> List[str]:
    if not _list(ctx.card, "core_figures"):
        return []
    if any_table_has_headers(ctx.tables, ctx.words.core_figure_headers):
        return []
    return [
        "core_figures is not empty but no table header carries "
        + " and ".join(ctx.words.core_figure_headers)
    ]


def check_d3(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        treatment = _dict(figure).get("treatment")
        if treatment not in TREATMENTS:
            problems.append("core_figures[" + str(index) + "].treatment " + repr(treatment) + " is not a treatment")
    return problems


def check_d4(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        consensus = _dict(figure).get("consensus")
        if not isinstance(consensus, dict):
            continue
        prefix = "core_figures[" + str(index) + "].consensus"
        consensus_date = consensus.get("consensus_date")
        if not _non_empty_text(consensus_date):
            problems.append(prefix + " has no consensus_date")
        contributors = consensus.get("contributors")
        if isinstance(contributors, bool) or not isinstance(contributors, int) or contributors < 1:
            problems.append(prefix + " has no contributors")
        if _non_empty_text(consensus_date) and consensus_date not in ctx.plain:
            problems.append(prefix + " date " + consensus_date + " is not stated in the output")
    return problems


def _scale_anomaly(left: float, right: float) -> bool:
    big = max(abs(left), abs(right))
    small = min(abs(left), abs(right))
    if small == 0:
        return big != 0
    return big >= 5 * small


def check_d5(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, figure in enumerate(_list(ctx.card, "core_figures")):
        figure = _dict(figure)
        value = figure.get("value")
        cross = figure.get("cross_check_value")
        if not (_is_number(value) and _is_number(cross)):
            continue
        if not _scale_anomaly(value, cross):
            continue
        if figure.get("treatment") in ("Use with caveat", "Proxy only", "Exclude"):
            continue
        problems.append(
            "core_figures["
            + str(index)
            + "] value "
            + repr(value)
            + " and cross_check_value "
            + repr(cross)
            + " differ by a factor of five or more but the treatment is "
            + str(figure.get("treatment"))
        )
    return problems


# --------------------------------------------------------------------------------------
# triggers
# --------------------------------------------------------------------------------------


def check_t1(ctx: Context) -> List[str]:
    count = len(_list(ctx.card, "triggers"))
    if not 2 <= count <= 4:
        return ["the card carries " + str(count) + " triggers, the contract requires 2-4"]
    return []


def check_t2(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, trigger in enumerate(_list(ctx.card, "triggers")):
        trigger = _dict(trigger)
        for field in ("metric", "threshold", "window", "direction", "tests"):
            if not _non_empty_text(trigger.get(field)):
                problems.append("triggers[" + str(index) + "] has no " + field)
    return problems


def check_t3(ctx: Context) -> List[str]:
    binding = _label(ctx.card).get("binding_constraint")
    if not _non_empty_text(binding):
        return ["binding_constraint is empty, so no trigger can test it"]
    if binding.strip() == "NONE":
        return []
    needle = binding.strip().lower()
    for trigger in _list(ctx.card, "triggers"):
        tests = _dict(trigger).get("tests")
        if isinstance(tests, str) and needle in tests.lower():
            return []
    return ["no trigger tests the binding constraint " + binding.strip()]


def check_t4(ctx: Context) -> List[str]:
    problems: List[str] = []
    for index, trigger in enumerate(_list(ctx.card, "triggers")):
        direction = _dict(trigger).get("direction")
        if direction not in DIRECTIONS:
            problems.append("triggers[" + str(index) + "].direction " + repr(direction) + " is not a direction")
    return problems


# --------------------------------------------------------------------------------------
# valuation
# --------------------------------------------------------------------------------------


def check_v1(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    problems: List[str] = []
    tests = _dict(valuation.get("tests"))
    for name in sorted(tests):
        status = _dict(tests[name]).get("status")
        allowed = TEST_STATUSES + ("Substitute",) if name == "T2" else TEST_STATUSES
        if status not in allowed:
            problems.append("valuation.tests." + name + ".status " + repr(status) + " is not a test status")
    ran = any(
        _test_status(valuation, name) not in (None, "Missing")
        for name in ("T1", "T2", "T3", "T4")
    )
    if ran and not _carried_valuation(ctx.card) and not _non_empty_text(valuation.get("currency")):
        problems.append(
            "valuation.currency is required once a test runs; omit it only when all four tests are Missing or the read is carried from a prior output"
        )
    return problems


def check_v2(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    full = _full_test_count(valuation)
    aggregate = valuation.get("aggregate_read")
    evidence = valuation.get("evidence")
    conviction = _label(ctx.card).get("conviction")
    problems: List[str] = []

    if aggregate not in AGGREGATE_READS:
        problems.append("valuation.aggregate_read " + repr(aggregate) + " is not one of the five reads")

    if _test_status(valuation, "T2") == "Substitute" and valuation.get("supports_action_stance") is not False:
        problems.append("a Substitute T2 cannot justify an action stance, so supports_action_stance must be false")

    if aggregate == "not solvable" and evidence != "gap":
        problems.append(
            "aggregate read not solvable requires valuation.evidence gap, the card has " + repr(evidence)
        )

    if full >= 4:
        if aggregate == "not solvable":
            problems.append(
                "four Full tests cannot produce the aggregate read not solvable; a read that "
                "cannot be solved means at least one test did not run"
            )
    elif full == 3:
        order = ctx.repo.orders["conviction"]
        if conviction not in order or order.index(conviction) < order.index("medium"):
            problems.append("three Full tests bound conviction at medium, the label carries " + repr(conviction))
    elif full == 2:
        if evidence != "partial":
            problems.append("two Full tests require valuation.evidence partial, the card has " + repr(evidence))
        if valuation.get("supports_action_stance") is not False:
            problems.append("two Full tests require supports_action_stance false")
    else:
        if aggregate != "not solvable":
            problems.append(
                str(full) + " Full test(s) require the aggregate read not solvable, the card has " + repr(aggregate)
            )
        if evidence != "gap":
            problems.append(str(full) + " Full test(s) require valuation.evidence gap, the card has " + repr(evidence))
    return problems


def check_v3(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    if _test_status(valuation, "T3") == "Missing":
        return []
    if _carried_valuation(ctx.card):
        return []
    if not isinstance(valuation.get("wacc"), dict):
        return ["T3 is not Missing, so valuation.wacc must be an object"]
    return []


def check_v4(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    status = _test_status(valuation, "T2")
    if status not in ("Full", "Substitute"):
        return []
    if _carried_valuation(ctx.card):
        return []
    real_yield = valuation.get("real_yield")
    if not isinstance(real_yield, dict):
        return ["T2 is " + status + ", so valuation.real_yield must be an object"]
    problems: List[str] = []
    if _non_empty_text(valuation.get("currency")) and real_yield.get("currency") != valuation.get("currency"):
        problems.append(
            "the real-yield currency "
            + repr(real_yield.get("currency"))
            + " is not the valuation currency "
            + repr(valuation.get("currency"))
        )
    basis = real_yield.get("basis", "real")
    if status == "Substitute":
        if basis != "nominal-substitute":
            problems.append("T2 is Substitute, so valuation.real_yield.basis must be nominal-substitute")
        if not _non_empty_text(real_yield.get("inflation_basis")):
            problems.append("a Substitute T2 needs inflation_basis, the expected inflation shared by the yield and the growth")
        return problems
    if basis != "real":
        problems.append("T2 is Full, so valuation.real_yield.basis must be real")
    observations = real_yield.get("observations")
    if isinstance(observations, bool) or not isinstance(observations, int) or observations < 250:
        problems.append("the real-yield series has " + repr(observations) + " observations, T2 Full needs at least 250")
    if not _non_empty_text(real_yield.get("g_basis")):
        problems.append("the real-yield series has no g_basis")
    return problems


def check_v5(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    wording = valuation.get("level_wording")
    if wording not in ("cheap", "expensive"):
        return []
    denominator = _dict(valuation.get("denominator"))
    grade = denominator.get("grade")
    cycle = denominator.get("cycle_position")
    quality = valuation.get("quality_read")
    problems: List[str] = []
    if grade not in ("Clean", "Watch"):
        problems.append("level_wording " + wording + " requires a denominator grade of Clean or Watch, the card has " + repr(grade))
    if wording == "cheap":
        if cycle == "peak":
            problems.append("the word cheap cannot rest on peak-cycle earnings")
        if quality in ("Suspected quality problem", "Quality failure"):
            problems.append("the word cheap cannot rest on a " + str(quality) + " earnings quality read")
    else:
        if cycle == "trough":
            problems.append("the word expensive cannot rest on trough-cycle earnings")
    return problems


def check_v6(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    grade = _dict(valuation.get("denominator")).get("grade")
    if grade not in DENOMINATOR_GRADES:
        return ["valuation.denominator.grade " + repr(grade) + " is not a denominator grade"]
    return []


def check_v7(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    denominator = _dict(valuation.get("denominator"))
    if denominator.get("grade") != "Watch":
        return []
    problems: List[str] = []
    if not _non_empty_text(denominator.get("bridge_summary")):
        problems.append("a Watch denominator needs a bridge_summary")
    if denominator.get("normalized_multiple") is None:
        problems.append("a Watch denominator needs a normalized_multiple")
    return problems


def check_v8(ctx: Context) -> List[str]:
    valuation = _valuation(ctx.card)
    if valuation is None:
        return []
    if _test_status(valuation, "T1") != "Full":
        return []
    if _carried_valuation(ctx.card):
        return []
    if not isinstance(valuation.get("band"), dict):
        return ["T1 is Full, so valuation.band must be an object"]
    return []


# --------------------------------------------------------------------------------------
# chain
# --------------------------------------------------------------------------------------


def check_c1(ctx: Context) -> List[str]:
    mode = ctx.card.get("mode")
    if mode not in MODES:
        return ["mode " + repr(mode) + " is not declared as one of " + ", ".join(MODES)]
    return []


def check_c2(ctx: Context) -> List[str]:
    mode = ctx.card.get("mode")
    layers = _layers(ctx.card)
    problems: List[str] = []
    required = _required_layers(ctx)
    if mode == "quick" and not required:
        active = [name for name, layer in layers.items() if _dict(layer).get("status") != "skipped"]
        if not active:
            problems.append("quick mode without --skill needs at least one layer that is not skipped")
        elif not ctx.skill:
            owners = sorted({LAYER_OWNER[name] for name in active if name in LAYER_OWNER})
            problems.append(
                "quick mode without --skill: the layers that are not skipped ("
                + ", ".join(active)
                + ") belong to more than one skill ("
                + ", ".join(owners)
                + "), so the required layers cannot be checked; pass --skill <owning skill>"
            )
        return problems
    for name in required:
        layer = layers.get(name)
        if not isinstance(layer, dict):
            problems.append("mode " + str(mode) + " requires the " + name + " layer, which is missing")
        elif _dict(layer).get("status") == "skipped":
            problems.append("mode " + str(mode) + " requires the " + name + " layer, which is skipped")
    return problems


def check_c3(ctx: Context) -> List[str]:
    layers = _layers(ctx.card)
    label = _label(ctx.card)
    problems: List[str] = []
    gapped = [
        name
        for name in _required_layers(ctx)
        if isinstance(layers.get(name), dict) and _dict(layers[name]).get("status") == "gap"
    ]
    if not gapped:
        return []
    if label.get("evidence") != "gap":
        problems.append(
            "required layer " + ", ".join(gapped) + " is a gap, so label.evidence must be gap, not " + repr(label.get("evidence"))
        )
    if label.get("stance") == "add-candidate":
        problems.append(
            "required layer " + ", ".join(gapped) + " is a gap, so the stance cannot be add-candidate (G2)"
        )
    return problems


def check_c4(ctx: Context) -> List[str]:
    read = _dict(_layers(ctx.card).get("portfolio")).get("read")
    if read != "risk-concentrated":
        return []
    stance = _label(ctx.card).get("stance")
    if stance not in ("trim-review", "exit-review", "avoid"):
        return [
            "the portfolio read is risk-concentrated, so the stance must be trim-review, exit-review, or avoid, not "
            + repr(stance)
        ]
    return []


def check_c5(ctx: Context) -> List[str]:
    read = _dict(_layers(ctx.card).get("trade_plan")).get("read")
    if read != "tradable setup":
        return []
    stance = _label(ctx.card).get("stance")
    if stance != "add-candidate":
        return ["the trade plan read is tradable setup, so the stance must be add-candidate, not " + repr(stance)]
    return []


def check_c6(ctx: Context) -> List[str]:
    layers = _layers(ctx.card)
    gapped = [
        name
        for name in _required_layers(ctx)
        if isinstance(layers.get(name), dict) and _dict(layers[name]).get("status") == "gap"
    ]
    if not gapped:
        return []
    lines = [
        search_text(line)
        for block in ctx.words.freshness_blocks
        for line in _block_lines(ctx, block)
    ]
    problems: List[str] = []
    for name in gapped:
        if not any(
            has_word(line, *ctx.words.layer_words[name]) and has_word(line, ctx.words.gap_word)
            for line in lines
        ):
            problems.append(
                "required layer "
                + name
                + " is a gap, but no line in "
                + " or ".join(ctx.words.freshness_blocks)
                + " names it Unavailable; "
                + "the line must carry the layer's name, so naming only its missing inputs does not count"
            )
    return problems


CHECKS: List[Tuple[str, Callable[[Context], List[str]]]] = [
    ("STR-1", check_str1),
    ("STR-2", check_str2),
    ("STR-3", check_str3),
    ("STR-4", check_str4),
    ("STR-5", check_str5),
    ("STR-6", check_str6),
    ("STR-7", check_str7),
    ("STR-8", check_str8),
    ("L1", check_l1),
    ("L2", check_l2),
    ("L3", check_l3),
    ("L4", check_l4),
    ("L5", check_l5),
    ("L6", check_l6),
    ("L7", check_l7),
    ("L8", check_l8),
    ("E1", check_e1),
    ("E2", check_e2),
    ("E3", check_e3),
    ("E4", check_e4),
    ("E5", check_e5),
    ("E6", check_e6),
    ("E7", check_e7),
    ("E8", check_e8),
    ("D1", check_d1),
    ("D2", check_d2),
    ("D3", check_d3),
    ("D4", check_d4),
    ("D5", check_d5),
    ("T1", check_t1),
    ("T2", check_t2),
    ("T3", check_t3),
    ("T4", check_t4),
    ("V1", check_v1),
    ("V2", check_v2),
    ("V3", check_v3),
    ("V4", check_v4),
    ("V5", check_v5),
    ("V6", check_v6),
    ("V7", check_v7),
    ("V8", check_v8),
    ("C1", check_c1),
    ("C2", check_c2),
    ("C3", check_c3),
    ("C4", check_c4),
    ("C5", check_c5),
    ("C6", check_c6),
]

CHECK_IDS = tuple(check_id for check_id, _ in CHECKS)


def run_checks(
    card: Any,
    text: str,
    skill: Optional[str] = None,
    repo: Optional[RepoInputs] = None,
    lang: str = "en",
    companion: Optional[str] = None,
    companion_name: Optional[str] = None,
) -> List[Result]:
    """Run the schema check and every semantic check; one result per check id."""
    repo = repo if repo is not None else load_repo_inputs()
    results: List[Result] = []
    for message in mini_schema.validate(card, repo.schema):
        results.append(Result("SCHEMA", False, message))
    ctx = Context(
        card,
        text,
        skill=skill,
        repo=repo,
        lang=lang,
        companion=companion,
        companion_name=companion_name,
    )
    for check_id, function in CHECKS:
        try:
            problems = function(ctx)
        except Exception as exc:  # a check must never take the run down
            problems = ["could not be evaluated: " + exc.__class__.__name__ + ": " + str(exc)]
        results.append(Result(check_id, not problems, "; ".join(problems)))
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="validate_output.py",
        description="Validate a lens research state card and the output it produced.",
    )
    parser.add_argument("card", help="path to the state card JSON")
    parser.add_argument("output", help="path to the output Markdown or HTML")
    parser.add_argument(
        "--skill",
        choices=sorted(SKILL_LAYER),
        help=(
            "the owning skill, used by C2 in quick mode; without it the owning skill is "
            "inferred from the layers the card did not skip"
        ),
    )
    parser.add_argument(
        "--lang",
        choices=sorted(WORDS),
        default="en",
        help=(
            "the language the output is written in; the closed vocabularies (label values, "
            "freshness grades, test statuses, rule ids, source ids) stay in English in every language"
        ),
    )
    parser.add_argument(
        "--companion",
        help=(
            "path to the audit companion file the output names, whose full tables STR-7 "
            "then verifies; without it STR-7 checks the body only"
        ),
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="print one JSON report instead of text lines",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        repo = load_repo_inputs()
        card = _read_json(Path(args.card))
        text = Path(args.output).read_text(encoding="utf-8")
        companion = Path(args.companion).read_text(encoding="utf-8") if args.companion else None
    except (InputError, OSError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2

    try:
        results = run_checks(
            card,
            text,
            skill=args.skill,
            repo=repo,
            lang=args.lang,
            companion=companion,
            companion_name=Path(args.companion).name if args.companion else None,
        )
    except mini_schema.UnsupportedSchema as exc:
        print("ERROR: the state card schema cannot be used: " + str(exc), file=sys.stderr)
        return 2

    failures = [result for result in results if not result.ok]
    exit_code = 1 if failures else 0

    owning = args.skill
    if isinstance(card, dict) and card.get("mode") == "quick":
        owning = _quick_skill(Context(card, text, skill=args.skill, repo=repo))

    if args.as_json:
        report = {
            "card": args.card,
            "output": args.output,
            "skill": args.skill,
            "lang": args.lang,
            "owning_skill": owning,
            "ok": not failures,
            "exit_code": exit_code,
            "checks": len(CHECKS),
            "failed": [result.id for result in failures],
            "results": [result.as_dict() for result in results],
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return exit_code

    for result in failures:
        print(result.line())
    print(
        "SUMMARY: "
        + str(len(failures))
        + " failed of "
        + str(len(CHECKS))
        + " checks"
        + (" and " + str(sum(1 for r in results if r.id == "SCHEMA")) + " schema errors" if any(r.id == "SCHEMA" for r in results) else "")
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
