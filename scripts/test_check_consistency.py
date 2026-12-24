#!/usr/bin/env python3
"""Tests for scripts/check_consistency.py. Standard library only, no network.

Every rule runs against a minimal temporary tree built from a dict of relative path ->
text, with the checker's module-level ROOT patched to it, so nothing is written into the
repository. Each new rule has one fixture that makes it fire and one clean fixture, the
three changes to the existing rules have their own cases, the two example rules run against
a generated example with its state card and band series, and one test asserts that the
real repository is clean.

`validate_skills.check_state_card_schema` is covered at the end.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_consistency as cc  # noqa: E402
import validate_skills as vs  # noqa: E402

VOCABULARY = {
    "version": 1,
    "label": {
        "stance": ["add-candidate", "hold", "trim-review", "exit-review", "avoid"],
        "evidence": ["complete", "partial", "gap"],
    },
    "retired_labels": [
        "high-priority watch",
        "add-candidate watch",
        "hold/watch",
        "monitor closely",
        "event watch",
        "evidence-gap",
    ],
    "layers": [
        {"layer": "Company", "producer": "equity-research", "reads": ["A", "B"]},
        {
            "layer": "Catalyst",
            "producer": "catalyst-event-monitor",
            "reads": ["priority catalyst"],
        },
        {
            "layer": "Trade plan",
            "producer": "trade-plan-risk-manager",
            "reads": ["tradable setup"],
        },
    ],
    "reserved_tokens": ["rebalance-watch", "post-event-review", "Full", "Partial", "Missing"],
}
VOCABULARY_TEXT = json.dumps(VOCABULARY, indent=2)

CROSSWALK_TABLE = """# Scoring standard

### Domain Reads And Their Effects

A domain read produces bounds.

| Layer | Domain read | Effect |
|---|---|---|
| Company | Rating `A`, `B`, `C` | `C`: `stance ≤ hold` |
| Trade plan | `tradable setup` | needs `add-candidate` |

### Chain Constraints
"""

CROSSWALK_TABLE_CLEAN = """# Scoring standard

### Domain Reads And Their Effects

| Layer | Domain read | Effect |
|---|---|---|
| Company | Rating `A`, `B` | `A` or `B`: no bound |
| Catalyst | `priority catalyst` | may support `add-candidate` |
| Trade plan | `tradable setup` | needs `add-candidate` |

### Chain Constraints
"""

PROVENANCE_SECTION = """# Data discipline

## Provenance

| Provenance | Meaning |
|---|---|
| `reported` | as the primary source states it |
| `vendor-derived` | a vendor computation |
| `derived` | computed in this run |
| `estimated` | chosen by this run |
| `illustrative` | a placeholder |

## Evidence Tiers
"""

MODE_SCHEMA = json.dumps(
    {
        "type": "object",
        "properties": {
            "mode": {"enum": ["quick", "full", "event", "portfolio"]},
            "layers": {
                "type": "object",
                "properties": {
                    "regime": {"$ref": "#/$defs/layer"},
                    "sector": {"$ref": "#/$defs/layer"},
                    "company": {"$ref": "#/$defs/layer"},
                    "valuation": {"$ref": "#/$defs/layer"},
                    "catalyst": {"$ref": "#/$defs/layer"},
                    "portfolio": {"$ref": "#/$defs/layer"},
                    "trade_plan": {"$ref": "#/$defs/layer"},
                },
            },
        },
        "$defs": {"layer": {"type": "object"}},
    },
    indent=2,
)

ROUTING = """# Routing

## Cross-Cutting References

| File | Load when |
|---|---|
| `references/base-rates.md` | A probability claim appears |
| `references/calibration.md` | A run writes its state card |

## Research Desk Modes

| Mode | Use when |
|---|---|
| `quick` | One layer owns the question |
| `full` | The chain is needed |
| `event` | A dated event is the decision point |
| `portfolio` | The question is exposure |

### Mode Matrix

| Mode | Required layers | Optional layers | When a required layer is `gap` |
|---|---|---|---|
| `quick` | The owning skill's own layer | — | That layer's evidence is `gap` |
| `full` | `regime`, `company` | `trade_plan` | Same |
| `event` | `regime`, `company`, `catalyst` | `sector` | Same |
| `portfolio` | `portfolio`, `regime` | `sector` | Same |

### Mode Files

| Mode | Files |
|---|---|
| `quick` | The owning skill's `SKILL.md` |
| `full` | `market-regime-monitor/SKILL.md`, `equity-research/SKILL.md` |
| `event` | `catalyst-event-monitor/SKILL.md` |
| `portfolio` | `portfolio-risk-monitor/SKILL.md` |

## Out Of Scope
"""

ROUTING_DRIFT = """# Routing

## Cross-Cutting References

| File | Load when |
|---|---|
| `references/base-rates.md` | A probability claim appears |
| `references/calibration.md` | A run writes its state card |

## Research Desk Modes

| Mode | Use when |
|---|---|
| `quick` | One layer owns the question |
| `full` | The chain is needed |

### Mode Matrix

| Mode | Required layers | Optional layers | When a required layer is `gap` |
|---|---|---|---|
| `quick` | The owning skill's own layer | — | That layer's evidence is `gap` |
| `full` | `regime`, `bogus` | `trade_plan` | Same |

### Mode Files

| Mode | Files |
|---|---|
| `quick` | The owning skill's `SKILL.md` |
| `full` | `market-regime-monitor/SKILL.md`, `equity-research/references/missing.md` |

## Out Of Scope
"""


def line_of(text: str, needle: str) -> int:
    """The 1-based line of an exact line in a fixture."""
    return text.splitlines().index(needle) + 1


class TreeCase(unittest.TestCase):
    """Runs one rule against a temporary tree."""

    def build(self, files: dict) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    def run_file_rule(self, rule, files: dict) -> list:
        root = self.build(files)
        with mock.patch.object(cc, "ROOT", root):
            return rule(cc.scanned_files())

    def run_rule(self, rule, files: dict) -> list:
        root = self.build(files)
        with mock.patch.object(cc, "ROOT", root):
            return rule()


class LabelGrammarTest(TreeCase):
    def test_flags_a_recased_or_spaced_label(self):
        findings = self.run_file_rule(
            cc.rule_label_grammar,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": "Stance `Trim-review`, then `trim review`, then `Add-Candidate`.\n",
            },
        )
        self.assertEqual(
            findings,
            [
                "notes.md:1: `Trim-review` should be `trim-review`",
                "notes.md:1: `trim review` should be `trim-review`",
                "notes.md:1: `Add-Candidate` should be `add-candidate`",
            ],
        )

    def test_clean_tree_reports_nothing(self):
        findings = self.run_file_rule(
            cc.rule_label_grammar,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": "Stance `trim-review`, evidence `partial`, four-test `Partial`.\n",
                "docs/verification.md": "The old spelling `Trim-review` was corrected.\n",
            },
        )
        self.assertEqual(findings, [])


class InventedLabelTest(TreeCase):
    def test_flags_a_label_shaped_token_outside_the_vocabulary(self):
        findings = self.run_file_rule(
            cc.rule_invented_label,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": (
                    "A `hedge-review` follows `stance ≤ trim-review` in "
                    "`references/rebalance-watch.md`.\n"
                ),
            },
        )
        self.assertEqual(
            findings,
            [
                "notes.md:1: `hedge-review` looks like a label but is not in "
                "references/label-vocabulary.json"
            ],
        )

    def test_clean_tree_reports_nothing(self):
        findings = self.run_file_rule(
            cc.rule_invented_label,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": (
                    "A `rebalance-watch` is a `post-event-review`, not a `trim-review`; "
                    "see `references/rebalance-watch.md` and `notes.md`.\n"
                ),
                "docs/implementation-plan.md": "删除 `hedge-review` 等非标签词\n",
            },
        )
        self.assertEqual(findings, [])


class VocabularyCrosswalkTest(TreeCase):
    def producers(self, trade_plan_read: str) -> dict:
        return {
            "equity-research/SKILL.md": "Ratings `A` and `B`.\n",
            "equity-research/references/modes.md": "Rating `A` is the top grade.\n",
            "catalyst-event-monitor/SKILL.md": "A `priority catalyst` may be a hard catalyst.\n",
            "trade-plan-risk-manager/SKILL.md": trade_plan_read,
        }

    def test_flags_a_table_read_a_missing_row_and_an_unproduced_read(self):
        files = {
            "references/label-vocabulary.json": VOCABULARY_TEXT,
            "references/scoring-standard.md": CROSSWALK_TABLE,
        }
        files.update(self.producers("A `conditional setup` needs a trigger.\n"))
        findings = self.run_rule(cc.rule_vocabulary_crosswalk, files)

        heading = line_of(CROSSWALK_TABLE, "### Domain Reads And Their Effects")
        company = line_of(CROSSWALK_TABLE, "| Company | Rating `A`, `B`, `C` | `C`: `stance ≤ hold` |")
        vocabulary_line = (
            VOCABULARY_TEXT[: VOCABULARY_TEXT.index('"layer": "Trade plan"')].count("\n") + 1
        )
        self.assertEqual(
            findings,
            [
                f"references/scoring-standard.md:{company}: the 'Company' row lists `C`, "
                "which is not a read of that layer in references/label-vocabulary.json",
                f"references/scoring-standard.md:{heading}: the domain-read table has no row "
                "for layer 'Catalyst'",
                f"references/label-vocabulary.json:{vocabulary_line}: `tradable setup` is not "
                "produced by `trade-plan-risk-manager`",
            ],
        )

    def test_clean_tree_reports_nothing(self):
        files = {
            "references/label-vocabulary.json": VOCABULARY_TEXT,
            "references/scoring-standard.md": CROSSWALK_TABLE_CLEAN,
        }
        files.update(self.producers("A `tradable setup` requires `add-candidate`.\n"))
        self.assertEqual(self.run_rule(cc.rule_vocabulary_crosswalk, files), [])


class LabelMigrationOnlyTest(TreeCase):
    def test_flags_a_retired_label_outside_the_migration_files(self):
        findings = self.run_file_rule(
            cc.rule_label_migration_only,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": (
                    "The old label was monitor closely; the pre-event watch data is fine.\n"
                    "Also `evidence gap`, evidence gaps, and `evidence-gap`.\n"
                    "A hold/watch stance and a high-priority watch.\n"
                    "A current `trim-review` is not retired.\n"
                ),
            },
        )
        self.assertEqual(len(findings), 5, findings)
        self.assertIn(
            "notes.md:1: retired label 'monitor closely' is outside the migration files",
            findings,
        )
        self.assertIn(
            "notes.md:2: retired label 'evidence gap' is outside the migration files", findings
        )
        self.assertIn(
            "notes.md:2: retired label 'evidence-gap' is outside the migration files", findings
        )
        self.assertIn(
            "notes.md:3: retired label 'hold/watch' is outside the migration files", findings
        )
        self.assertIn(
            "notes.md:3: retired label 'high-priority watch' is outside the migration files",
            findings,
        )

    def test_flags_a_retired_label_in_a_readme(self):
        findings = self.run_file_rule(
            cc.rule_label_migration_only,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "README.md": "The pre-v0.15 example used monitor closely.\n",
                "README.zh-CN.md": "旧示例使用 monitor closely。\n",
            },
        )
        self.assertEqual(
            findings,
            [
                "README.md:1: retired label 'monitor closely' is outside the migration files",
                "README.zh-CN.md:1: retired label 'monitor closely' is outside the migration "
                "files",
            ],
        )

    def test_clean_tree_reports_nothing(self):
        findings = self.run_file_rule(
            cc.rule_label_migration_only,
            {
                "references/label-vocabulary.json": VOCABULARY_TEXT,
                "notes.md": "A pre-event watch window, evidence gaps in prose, `trim-review`.\n",
                "README.md": "The case carries the label `hold`.\n",
                "README.zh-CN.md": "案例的标签是 `hold`。\n",
                "scripts/lens_log.py": "LEGACY = {'monitor closely': 'hold'}\n",
                "scripts/test_lens_log.py": "LEGACY = {'event watch': 'hold'}\n",
                "docs/verification.md": "Round 3 corrected event watch.\n",
                "docs/implementation-plan.md": "`high-priority watch` 迁移到 `add-candidate`\n",
                "references/label-migration.md": "`evidence-gap` maps to evidence `gap`.\n",
                "CHANGELOG.md": "The `hold/watch` label is retired.\n",
            },
        )
        self.assertEqual(findings, [])


class MdPathResolutionTest(TreeCase):
    def test_flags_a_path_that_does_not_resolve(self):
        findings = self.run_file_rule(
            cc.rule_md_path_resolution,
            {
                "docs/guide.md": (
                    "Read `references/missing.md` and `nowhere.md`.\n"
                    "Skipped: `*.md`, `<name>/SKILL.md`, `a...b.md`, `research-log/README.md`, "
                    "`.zh-CN.md`, `references/icon.md`.\n"
                ),
            },
        )
        self.assertEqual(
            findings,
            [
                "docs/guide.md:1: referenced path references/missing.md does not exist",
                "docs/guide.md:1: referenced path nowhere.md does not exist",
            ],
        )

    def test_clean_tree_reports_nothing(self):
        findings = self.run_file_rule(
            cc.rule_md_path_resolution,
            {
                "AGENTS.md": "agents\n",
                "references/skill-contract.md": "contract\n",
                "references/skill-routing.md": "routing\n",
                "equity-research/SKILL.md": (
                    "Load `references/valuation-framework.md` and "
                    "`../references/skill-contract.md`.\n"
                ),
                "equity-research/references/valuation-framework.md": "framework\n",
                "docs/guide.md": (
                    "Read `references/skill-contract.md`, `../references/skill-routing.md`, "
                    "`@AGENTS.md`, and `valuation-framework.md`.\n"
                ),
            },
        )
        self.assertEqual(findings, [])

    def test_a_retired_path_may_be_quoted_only_by_a_history_file(self):
        findings = self.run_file_rule(
            cc.rule_md_path_resolution,
            {
                "AGENTS.md": "Read `equity-research/references/valuation-framework.md`.\n",
                "CHANGELOG.md": "v0.14: `equity-research/references/valuation-framework.md`.\n",
                "docs/implementation-plan.md": "Split `valuation-framework.md`.\n",
                "docs/implementation-plan-appendix-a.md": (
                    "`../../equity-research/references/valuation-framework.md`\n"
                ),
                "docs/implementation-plan-appendix-b.md": "`valuation-framework.md`\n",
                "docs/verification.md": "Round: `references/valuation-framework.md`.\n",
                "equity-research/SKILL.md": "Load `references/valuation-framework.md`.\n",
            },
        )
        self.assertEqual(
            findings,
            [
                "AGENTS.md:1: referenced path equity-research/references/valuation-framework.md "
                "was retired (split into equity-research/references/valuation-read.md and "
                "equity-research/references/valuation-band.md)",
                "equity-research/SKILL.md:1: referenced path references/valuation-framework.md "
                "was retired (split into equity-research/references/valuation-read.md and "
                "equity-research/references/valuation-band.md)",
            ],
        )

    def test_a_real_file_with_the_retired_name_still_resolves(self):
        findings = self.run_file_rule(
            cc.rule_md_path_resolution,
            {
                "other/references/valuation-framework.md": "framework\n",
                "docs/guide.md": "Read `../other/references/valuation-framework.md`.\n",
            },
        )
        self.assertEqual(findings, [])

    def test_a_history_file_may_not_quote_a_path_that_was_never_retired(self):
        findings = self.run_file_rule(
            cc.rule_md_path_resolution,
            {"CHANGELOG.md": "v0.1: `references/missing.md`.\n"},
        )
        self.assertEqual(
            findings,
            ["CHANGELOG.md:1: referenced path references/missing.md does not exist"],
        )


class TriggerCountTest(TreeCase):
    def test_flags_a_range_that_is_not_two_to_four(self):
        findings = self.run_file_rule(
            cc.rule_trigger_count,
            {
                "notes.md": "Carry 3-5 triggers, or three to five triggers.\n",
                "docs/implementation-plan.md": "规则文件中不得出现 3-5 triggers\n",
            },
        )
        self.assertEqual(
            findings,
            [
                "notes.md:1: trigger count '3-5 triggers' is not 2-4",
                "notes.md:1: trigger count 'three to five triggers' is not 2-4",
            ],
        )

    def test_clean_tree_reports_nothing(self):
        findings = self.run_file_rule(
            cc.rule_trigger_count,
            {
                "notes.md": "Carry 2-4 triggers, or two to four measurable triggers.\n",
                "docs/implementation-plan-appendix-a.md": "The banned range is 3-5 triggers.\n",
            },
        )
        self.assertEqual(findings, [])


class ProvenanceEnumTest(TreeCase):
    def parity_files(self) -> dict:
        return {
            "references/data-discipline.md": PROVENANCE_SECTION,
            "references/state-card.schema.json": json.dumps(
                {"$defs": {"provenance": {"enum": list(cc.PROVENANCE_VALUES)}}}, indent=2
            ),
        }

    def test_flags_a_misspelled_provenance_value(self):
        files = self.parity_files()
        files["notes.md"] = "The figure is `Vendor-Derived` and the other is `vendor derived`.\n"
        self.assertEqual(
            self.run_file_rule(cc.rule_provenance_enum, files),
            [
                "notes.md:1: `Vendor-Derived` should be `vendor-derived`",
                "notes.md:1: `vendor derived` should be `vendor-derived`",
            ],
        )

    def test_flags_a_schema_or_section_that_lost_a_value(self):
        files = self.parity_files()
        files["notes.md"] = "The figure is `vendor-derived`.\n"
        files["references/state-card.schema.json"] = json.dumps(
            {"$defs": {"provenance": {"enum": ["reported", "derived"]}}}, indent=2
        )
        findings = self.run_file_rule(cc.rule_provenance_enum, files)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("references/state-card.schema.json:", findings[0])
        self.assertIn("$defs.provenance.enum is ['reported', 'derived']", findings[0])

        files = self.parity_files()
        files["notes.md"] = "The figure is `vendor-derived`.\n"
        files["references/data-discipline.md"] = PROVENANCE_SECTION.replace(
            "| `estimated` | chosen by this run |\n", ""
        )
        findings = self.run_file_rule(cc.rule_provenance_enum, files)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("references/data-discipline.md:", findings[0])
        self.assertIn("## Provenance does not list `estimated`", findings[0])

    def test_clean_tree_reports_nothing(self):
        files = self.parity_files()
        files["notes.md"] = "The figure is `vendor-derived`, the rest `derived` and `reported`.\n"
        self.assertEqual(self.run_file_rule(cc.rule_provenance_enum, files), [])


class ModeMatrixTest(TreeCase):
    def tree(self, routing: str) -> dict:
        return {
            "references/skill-routing.md": routing,
            "references/state-card.schema.json": MODE_SCHEMA,
            "references/base-rates.md": "base rates\n",
            "references/calibration.md": "calibration\n",
            "market-regime-monitor/SKILL.md": "regime\n",
            "equity-research/SKILL.md": "equity\n",
            "catalyst-event-monitor/SKILL.md": "catalyst\n",
            "portfolio-risk-monitor/SKILL.md": "portfolio\n",
        }

    def test_flags_an_unknown_layer_a_missing_file_a_mode_gap_and_an_unrouted_file(self):
        files = self.tree(ROUTING_DRIFT)
        files["references/extra.md"] = "an on-demand file nobody loads\n"
        findings = self.run_rule(cc.rule_mode_matrix, files)

        matrix_line = line_of(ROUTING_DRIFT, "| `full` | `regime`, `bogus` | `trade_plan` | Same |")
        files_line = line_of(
            ROUTING_DRIFT,
            "| `full` | `market-regime-monitor/SKILL.md`, "
            "`equity-research/references/missing.md` |",
        )
        self.assertEqual(len(findings), 6, findings)
        self.assertIn(
            f"references/skill-routing.md:{matrix_line}: mode `full` names layer `bogus`, "
            "which is not a property of the schema layers object",
            findings,
        )
        self.assertIn(
            f"references/skill-routing.md:{files_line}: mode file "
            "equity-research/references/missing.md does not exist",
            findings,
        )
        for name in ("Research Desk Modes", "Mode Matrix", "Mode Files"):
            self.assertTrue(
                any(f"the {name} table lists modes ['full', 'quick']" in item for item in findings),
                findings,
            )
        self.assertTrue(
            any("references/extra.md is not in the Cross-Cutting References table" in item
                for item in findings),
            findings,
        )

    def test_clean_tree_reports_nothing(self):
        self.assertEqual(self.run_rule(cc.rule_mode_matrix, self.tree(ROUTING)), [])


class ExistingRuleChangeTest(TreeCase):
    def test_backticked_evidence_gap_is_no_longer_a_label_spelling_finding(self):
        findings = self.run_file_rule(
            cc.rule_label_spelling,
            {"notes.md": "The `evidence gap` case, `evidence-gap`, and evidence gaps.\n"},
        )
        self.assertEqual(findings, [])

    def test_label_layering_is_a_retired_formulation(self):
        findings = self.run_file_rule(
            cc.rule_retired_terms,
            {"notes.md": "The Label Layering table is gone.\n"},
        )
        self.assertEqual(
            findings,
            ["notes.md: retired formulation 'Label Layering' is still in use"],
        )

    def test_the_history_and_the_plan_may_quote_the_old_name(self):
        findings = self.run_file_rule(
            cc.rule_retired_terms,
            {
                "CHANGELOG.md": "`Label Layering` gains the valuation read.\n",
                "AGENTS.md": "`Label Layering` may appear only in `CHANGELOG.md`.\n",
                "docs/verification.md": "Label Layering was renamed.\n",
                "docs/implementation-plan.md": "原 Label Layering 表重写\n",
                "docs/implementation-plan-appendix-a.md": "Label Layering\n",
                "docs/implementation-plan-appendix-b.md": "Label Layering\n",
            },
        )
        self.assertEqual(findings, [])


class CoreSizeBudgetTest(TreeCase):
    def core_files(self, **sizes) -> dict:
        return {
            f"references/{name}": "x" * sizes.get(name, 100)
            for name in cc.CORE_FILE_BUDGETS
        }

    def test_flags_a_file_over_its_budget(self):
        findings = self.run_rule(
            cc.rule_core_size_budget, self.core_files(**{"skill-contract.md": 9_001})
        )
        self.assertEqual(
            findings,
            ["references/skill-contract.md: 9001 bytes exceeds its budget of 9000"],
        )

    def test_flags_a_total_over_the_budget(self):
        findings = self.run_rule(
            cc.rule_core_size_budget,
            self.core_files(**cc.CORE_FILE_BUDGETS),
        )
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("total 57000 bytes, over the budget of 56000", findings[0])

    def test_flags_a_missing_core_file(self):
        files = self.core_files()
        del files["references/skill-routing.md"]
        findings = self.run_rule(cc.rule_core_size_budget, files)
        self.assertEqual(findings, ["references/skill-routing.md is missing"])

    def test_clean_tree_reports_nothing(self):
        findings = self.run_rule(
            cc.rule_core_size_budget,
            self.core_files(
                **{
                    "skill-contract.md": 7_900,
                    "scoring-standard.md": 14_900,
                    "data-discipline.md": 11_800,
                    "skill-routing.md": 11_600,
                    "review-and-calibration.md": 6_800,
                }
            ),
        )
        self.assertEqual(findings, [])


class BilingualParityTest(TreeCase):
    ROWS = (
        "| `equity-research` | `lens-v09-equity-research-nvda` |\n"
        "| `market-regime-monitor` | `lens-v09-market-regime-nvda` |\n"
    )
    LINKS = (
        "![case](examples/lens-v09-equity-research-nvda.png)\n"
        "[PDF](examples/lens-v09-market-regime-nvda.pdf)\n"
    )
    COMMANDS = "```bash\nbash scripts/validate-skills.sh\npython3 scripts/pe_band_chart.py\n```\n"

    def readmes(self, en: str, zh: str) -> dict:
        return {"README.md": en, "README.zh-CN.md": zh}

    def test_flags_a_coverage_row_only_in_one_readme(self):
        findings = self.run_rule(
            cc.rule_bilingual_parity,
            self.readmes(self.ROWS + self.LINKS, self.ROWS.splitlines(True)[0] + self.LINKS),
        )
        self.assertEqual(
            findings,
            [
                "README.zh-CN.md: coverage row market-regime-monitor -> "
                "lens-v09-market-regime-nvda is in README.md only"
            ],
        )

    def test_flags_an_example_link_only_in_one_readme(self):
        findings = self.run_rule(
            cc.rule_bilingual_parity,
            self.readmes(
                self.ROWS + self.LINKS,
                self.ROWS + self.LINKS.splitlines(True)[0],
            ),
        )
        self.assertEqual(
            findings,
            [
                "README.zh-CN.md: example link "
                "examples/lens-v09-market-regime-nvda.pdf is in README.md only"
            ],
        )

    def test_flags_a_command_only_in_one_readme(self):
        findings = self.run_rule(
            cc.rule_bilingual_parity,
            self.readmes(
                self.ROWS + self.COMMANDS,
                self.ROWS + "```bash\nbash scripts/validate-skills.sh\n```\n",
            ),
        )
        self.assertEqual(
            findings,
            [
                "README.zh-CN.md: command scripts/pe_band_chart.py is in README.md only"
            ],
        )

    def test_flags_a_command_only_in_the_chinese_readme(self):
        findings = self.run_rule(
            cc.rule_bilingual_parity,
            self.readmes(
                self.ROWS,
                self.ROWS + "```bash\nbash scripts/test.sh\n```\n",
            ),
        )
        self.assertEqual(
            findings,
            ["README.md: command scripts/test.sh is in README.zh-CN.md only"],
        )

    def test_flags_a_missing_readme(self):
        findings = self.run_rule(cc.rule_bilingual_parity, {"README.md": self.ROWS})
        self.assertEqual(findings, ["README.zh-CN.md is missing"])

    def test_clean_pair_reports_nothing(self):
        findings = self.run_rule(
            cc.rule_bilingual_parity,
            self.readmes(
                self.ROWS + self.LINKS + self.COMMANDS,
                self.ROWS + self.LINKS + self.COMMANDS,
            ),
        )
        self.assertEqual(findings, [])


EXAMPLE_REL = "examples/lens-v017-demo.html"
EXAMPLE_CARD_REL = "examples/data/demo-state.json"
EXAMPLE_BAND_REL = "examples/data/demo-band.csv"

EXAMPLE_COVER_META = (
    '<div class="cover-meta"><strong>lens</strong><br>v0.16 case<br>As of 2026-08-27</div>'
)
EXAMPLE_VIX_ROW = (
    "<tr><td>regime.vix_close</td><td>14.51</td><td>index points</td>"
    "<td>2026-08-27</td><td>prior close 15.21 on 2026-08-26</td></tr>"
)
EXAMPLE_PE_ROW = (
    "<tr><td>band.pe_latest</td><td>43.55</td><td>times</td>"
    "<td>2026-08-27</td><td>price 348.58 over TTM net income 192,879,000,000</td></tr>"
)
EXAMPLE_DECOMP_ROW = (
    "<tr><td>band.decomp_pe_change_pct</td><td>−59.5</td><td>%</td>"
    "<td>2023-10-02 to 2026-08-27</td><td>PE 107.60 to 43.55</td></tr>"
)
EXAMPLE_SLOPE_ROW = (
    "<tr><td>band.slope</td><td>rising</td><td>direction</td>"
    "<td>2026-08-27</td><td>the 89th percentile of the window; revenue 83.4% = +43.4pp</td></tr>"
)
EXAMPLE_CHART_FIRST_ROW = "<tr><td>2026-08-26</td><td>43.1</td><td>36</td></tr>"
EXAMPLE_CHART_LAST_ROW = "<tr><td>2026-08-27</td><td>43.6</td><td>36</td></tr>"
EXAMPLE_DATA_ROW = "<tr><td>Cboe VIX close</td><td>14.51</td><td>2026-08-27</td></tr>"
EXAMPLE_REFERENCE_ROW = "<tr><td>Section 4.2, p. 12, v0.16</td><td>1 - 2</td></tr>"

EXAMPLE_HTML = "\n".join(
    [
        "<!doctype html>",
        "<html><body>",
        '<section class="cover">',
        EXAMPLE_COVER_META,
        "</section>",
        '<section class="chapter">',
        "<h2>Core Figure Check</h2>",
        "<table><thead><tr><th>Metric</th><th>Value</th><th>Unit</th><th>Period</th>"
        "<th>Cross-check</th></tr></thead>",
        "<tbody>",
        EXAMPLE_VIX_ROW,
        EXAMPLE_PE_ROW,
        EXAMPLE_DECOMP_ROW,
        EXAMPLE_SLOPE_ROW,
        "</tbody></table>",
        '<table class="folio-table compact" data-folio-data-table="true"><thead><tr>'
        "<th>Category</th><th>PE(TTM)</th><th>Lower band P20</th></tr></thead>",
        "<tbody>",
        EXAMPLE_CHART_FIRST_ROW,
        EXAMPLE_CHART_LAST_ROW,
        "</tbody></table>",
        "<table><thead><tr><th>Data</th><th>Value</th><th>As of</th></tr></thead>",
        "<tbody>",
        EXAMPLE_DATA_ROW,
        "</tbody></table>",
        "<table><thead><tr><th>Reference</th><th>Value</th></tr></thead>",
        "<tbody>",
        EXAMPLE_REFERENCE_ROW,
        "</tbody></table>",
        "</section>",
        "</body></html>",
        "",
    ]
)

EXAMPLE_BAND = (
    "date,price,ttm_eps,pe,lower,middle,upper\n"
    "2026-08-26,344.11,7.9861,43.09,36.00624827,45.16958866,59.6291582\n"
    "2026-08-27,348.58,8.0033,43.55465344,36.00624827,45.16958866,59.6291582\n"
)


def example_card(pe_latest: float = 43.55465344) -> dict:
    return {
        "schema": 2,
        "run_id": "demo-20260827",
        "as_of": "2026-08-27",
        "core_figures": [
            {
                "figure": "regime.vix_close",
                "value": 14.51,
                "unit": "index points",
                "period": "2026-08-27",
                "cross_check": "prior close 15.21 on 2026-08-26",
            },
            {
                "figure": "band.pe_latest",
                "value": pe_latest,
                "unit": "times",
                "period": "2026-08-27",
                "cross_check": "price 348.58 over TTM net income 192,879,000,000",
            },
            {
                "figure": "band.decomp_pe_change_pct",
                "value": -59.52,
                "unit": "%",
                "period": "2023-10-02 to 2026-08-27",
                "cross_check": "PE 107.60 to 43.55",
            },
            {
                "figure": "band.slope",
                "value": "rising",
                "unit": "direction",
                "period": "2026-08-27",
                "cross_check": "the 89th percentile of the window; revenue 83.4% = +43.4pp",
            },
        ],
        "source_pool": [
            {
                "id": "S1",
                "tier": "Tier 1",
                "publisher": "Cboe",
                "locator": "https://example.org/series/vix",
            }
        ],
    }


def example_files(card=example_card(), band=EXAMPLE_BAND, html=EXAMPLE_HTML) -> dict:
    """The fixture tree: an example, its state card (None leaves it out), and its band series."""
    files = {"VERSION": "0.16\n", EXAMPLE_REL: html}
    if card is not None:
        files[EXAMPLE_CARD_REL] = card if isinstance(card, str) else json.dumps(card, indent=2)
    if band is not None:
        files[EXAMPLE_BAND_REL] = band
    return files


class ExampleNumbersTraceableTest(TreeCase):
    def test_clean_tree_reports_nothing(self):
        self.assertEqual(self.run_rule(cc.rule_example_numbers_traceable, example_files()), [])

    def test_flags_a_number_the_card_does_not_carry(self):
        html = EXAMPLE_HTML.replace(
            EXAMPLE_DATA_ROW, EXAMPLE_DATA_ROW.replace(">14.51<", ">14.52<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_DATA_ROW)}: 14.52 in table 3 "
                f"(Data | Value | As of) is not in {EXAMPLE_CARD_REL}"
            ],
        )

    def test_flags_a_row_that_prints_a_value_the_card_carries_elsewhere(self):
        # the card still carries 43.55 in a cross-check string, so only a comparison
        # against the figure's own value can see that the card moved
        self.assertEqual(
            self.run_rule(
                cc.rule_example_numbers_traceable, example_files(card=example_card(pe_latest=43.56))
            ),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_PE_ROW)}: band.pe_latest prints "
                "43.55 but the card's figure is 43.56"
            ],
        )

    def test_flags_a_row_that_prints_a_number_the_figure_does_not_carry(self):
        html = EXAMPLE_HTML.replace(
            EXAMPLE_PE_ROW, EXAMPLE_PE_ROW.replace(">43.55<", ">43.56<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_PE_ROW)}: band.pe_latest prints "
                "43.56 but the card's figure is 43.55465344"
            ],
        )

    def test_flags_a_row_that_prints_a_string_the_figure_does_not_carry(self):
        html = EXAMPLE_HTML.replace(
            EXAMPLE_SLOPE_ROW, EXAMPLE_SLOPE_ROW.replace(">rising<", ">falling<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_SLOPE_ROW)}: band.slope prints "
                "'falling' but the card's figure is 'rising'"
            ],
        )

    def test_flags_a_row_that_prints_no_number_for_a_numeric_figure(self):
        html = EXAMPLE_HTML.replace(EXAMPLE_PE_ROW, EXAMPLE_PE_ROW.replace(">43.55<", ">n/a<"))
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_PE_ROW)}: band.pe_latest prints "
                "no number but the card's figure is 43.55465344"
            ],
        )

    def test_flags_a_chart_value_the_band_series_does_not_carry(self):
        html = EXAMPLE_HTML.replace(
            EXAMPLE_CHART_LAST_ROW, EXAMPLE_CHART_LAST_ROW.replace(">43.6<", ">43.7<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_CHART_LAST_ROW)}: chart value "
                f"43.7 for 'PE(TTM)' on 2026-08-27 is not '43.55465344' in {EXAMPLE_BAND_REL}"
            ],
        )

    def test_flags_a_chart_date_and_column_the_band_series_does_not_carry(self):
        html = EXAMPLE_HTML.replace(
            EXAMPLE_CHART_LAST_ROW, EXAMPLE_CHART_LAST_ROW.replace("2026-08-27", "2026-08-28")
        ).replace("<th>Lower band P20</th>", "<th>Median band</th>")
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_CHART_FIRST_ROW)}: chart column "
                f"'Median band' does not name a column of {EXAMPLE_BAND_REL}",
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_CHART_LAST_ROW)}: chart row "
                f"'2026-08-28' is not a date in {EXAMPLE_BAND_REL}",
            ],
        )

    def test_flags_an_example_without_a_state_card(self):
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(card=None)),
            [f"{EXAMPLE_REL}:1: no state card at {EXAMPLE_CARD_REL}"],
        )

    def test_flags_a_chart_table_without_a_band_series(self):
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, example_files(band=None)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_CHART_FIRST_ROW)}: the chart data "
                f"table in table 2 has no band series at {EXAMPLE_BAND_REL}"
            ],
        )

    def test_flags_a_band_series_without_a_date_column(self):
        self.assertEqual(
            self.run_rule(
                cc.rule_example_numbers_traceable, example_files(band="price,pe\n348.58,43.55\n")
            ),
            [
                f"{EXAMPLE_BAND_REL}:1: is not readable: the band series has no date column",
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_CHART_FIRST_ROW)}: the chart data "
                f"table in table 2 has no band series at {EXAMPLE_BAND_REL}",
            ],
        )

    def test_flags_a_state_card_that_is_not_json(self):
        findings = self.run_rule(
            cc.rule_example_numbers_traceable, example_files(card="{ not json")
        )
        self.assertEqual(len(findings), 1, findings)
        self.assertTrue(findings[0].startswith(f"{EXAMPLE_CARD_REL}:1: is not readable:"), findings)


# The Chinese edition of the same case. It reads the same state card and band series: the
# record columns (the figure key, its value, the cross-check) are quoted, the headers and
# the wording around them are translated, and the closed vocabularies stay in English.
EXAMPLE_ZH_REL = "examples/lens-v017-demo.zh-CN.html"
EXAMPLE_ZH_COVER_META = (
    '<div class="cover-meta"><strong>lens</strong><br>v0.16 案例<br>基准日 2026-08-27</div>'
)
EXAMPLE_ZH_VIX_ROW = (
    "<tr><td>regime.vix_close</td><td>—</td><td>14.51</td><td>点</td>"
    "<td>2026-08-27</td><td>2026-08-26 前收盘 15.21</td></tr>"
)
EXAMPLE_ZH_PE_ROW = (
    "<tr><td>band.pe_latest</td><td>—</td><td>43.55</td><td>倍</td>"
    "<td>2026-08-27</td><td>价格 348.58，滚动十二个月净利润 192,879,000,000</td></tr>"
)
EXAMPLE_ZH_DECOMP_ROW = (
    "<tr><td>band.decomp_pe_change_pct</td><td>—</td><td>−59.5</td><td>%</td>"
    "<td>2023-10-02 至 2026-08-27</td><td>市盈率 107.60 至 43.55</td></tr>"
)
EXAMPLE_ZH_SLOPE_ROW = (
    "<tr><td>band.slope</td><td>—</td><td>rising</td><td>方向</td>"
    "<td>2026-08-27</td><td>窗口的第89百分位</td></tr>"
)
EXAMPLE_ZH_CHART_LAST_ROW = EXAMPLE_CHART_LAST_ROW
EXAMPLE_ZH_DATA_ROW = "<tr><td>Cboe VIX 收盘价</td><td>14.51</td><td>2026-08-27</td></tr>"

EXAMPLE_ZH_HTML = "\n".join(
    [
        "<!doctype html>",
        '<html lang="zh-CN"><body>',
        '<section class="cover">',
        EXAMPLE_ZH_COVER_META,
        "</section>",
        '<section class="chapter">',
        "<h2>核心数字校验</h2>",
        "<table><thead><tr><th>指标</th><th>原文措词</th><th>值</th><th>单位</th>"
        "<th>期间</th><th>交叉核对</th></tr></thead>",
        "<tbody>",
        EXAMPLE_ZH_VIX_ROW,
        EXAMPLE_ZH_PE_ROW,
        EXAMPLE_ZH_DECOMP_ROW,
        EXAMPLE_ZH_SLOPE_ROW,
        "</tbody></table>",
        '<table class="folio-table compact" data-folio-data-table="true"><thead><tr>'
        '<th scope="col">日期</th><th scope="col">市盈率(TTM)</th><th scope="col">下轨 P20</th></tr></thead>',
        "<tbody>",
        EXAMPLE_CHART_FIRST_ROW,
        EXAMPLE_ZH_CHART_LAST_ROW,
        "</tbody></table>",
        "<table><thead><tr><th>数据</th><th>值</th><th>基准日</th></tr></thead>",
        "<tbody>",
        EXAMPLE_ZH_DATA_ROW,
        "</tbody></table>",
        "<table><thead><tr><th>参照</th><th>值</th></tr></thead>",
        "<tbody>",
        EXAMPLE_REFERENCE_ROW,
        "</tbody></table>",
        "</section>",
        "</body></html>",
        "",
    ]
)


def zh_example_files(card=example_card(), band=EXAMPLE_BAND, html=EXAMPLE_ZH_HTML) -> dict:
    """The fixture tree with the Chinese edition in place of the English one."""
    files = example_files(card=card, band=band)
    del files[EXAMPLE_REL]
    files[EXAMPLE_ZH_REL] = html
    return files


class ExampleLanguageEditionTest(TreeCase):
    def test_a_language_edition_reads_the_case_card_and_band(self):
        self.assertEqual(self.run_rule(cc.rule_example_numbers_traceable, zh_example_files()), [])

    def test_flags_a_number_glued_to_han_characters(self):
        html = EXAMPLE_ZH_HTML.replace("第89百分位", "第45百分位")
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, zh_example_files(html=html)),
            [
                f"{EXAMPLE_ZH_REL}:{line_of(EXAMPLE_ZH_HTML, EXAMPLE_ZH_SLOPE_ROW)}: 45 in table 1 "
                f"(指标 | 原文措词 | 值 | 单位 | 期间 | 交叉核对) is not in {EXAMPLE_CARD_REL}"
            ],
        )

    def test_flags_a_chinese_edition_value_the_figure_does_not_carry(self):
        html = EXAMPLE_ZH_HTML.replace(
            EXAMPLE_ZH_VIX_ROW, EXAMPLE_ZH_VIX_ROW.replace(">14.51<", ">14.52<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, zh_example_files(html=html)),
            [
                f"{EXAMPLE_ZH_REL}:{line_of(EXAMPLE_ZH_HTML, EXAMPLE_ZH_VIX_ROW)}: regime.vix_close "
                "prints 14.52 but the card's figure is 14.51"
            ],
        )

    def test_flags_a_chinese_chart_value_the_band_series_does_not_carry(self):
        html = EXAMPLE_ZH_HTML.replace(
            EXAMPLE_ZH_CHART_LAST_ROW, EXAMPLE_ZH_CHART_LAST_ROW.replace(">43.6<", ">43.7<")
        )
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, zh_example_files(html=html)),
            [
                f"{EXAMPLE_ZH_REL}:{line_of(EXAMPLE_ZH_HTML, EXAMPLE_ZH_CHART_LAST_ROW)}: chart value "
                f"43.7 for '市盈率(TTM)' on 2026-08-27 is not '43.55465344' in {EXAMPLE_BAND_REL}"
            ],
        )

    def test_flags_a_chinese_chart_column_the_band_series_does_not_carry(self):
        html = EXAMPLE_ZH_HTML.replace("下轨 P20", "中轨 P50")
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, zh_example_files(html=html)),
            [
                f"{EXAMPLE_ZH_REL}:{line_of(EXAMPLE_ZH_HTML, EXAMPLE_CHART_FIRST_ROW)}: chart column "
                f"'中轨 P50' does not name a column of {EXAMPLE_BAND_REL}"
            ],
        )

    def test_flags_a_language_edition_without_the_case_card(self):
        self.assertEqual(
            self.run_rule(cc.rule_example_numbers_traceable, zh_example_files(card=None)),
            [f"{EXAMPLE_ZH_REL}:1: no state card at {EXAMPLE_CARD_REL}"],
        )

    def test_the_language_edition_carries_the_release_label(self):
        self.assertEqual(self.run_rule(cc.rule_example_version_label, zh_example_files()), [])
        html = EXAMPLE_ZH_HTML.replace("v0.16 案例", "v0.15 案例")
        self.assertEqual(
            self.run_rule(cc.rule_example_version_label, zh_example_files(html=html)),
            [
                f"{EXAMPLE_ZH_REL}:{line_of(EXAMPLE_ZH_HTML, EXAMPLE_ZH_COVER_META)}: the cover's "
                "release label is ['v0.15'], not v0.16"
            ],
        )


class ExampleVersionLabelTest(TreeCase):
    def test_clean_tree_reports_nothing(self):
        self.assertEqual(self.run_rule(cc.rule_example_version_label, example_files()), [])

    def test_flags_a_cover_label_that_is_not_the_release(self):
        html = EXAMPLE_HTML.replace("v0.16 case", "v0.15 case")
        self.assertEqual(
            self.run_rule(cc.rule_example_version_label, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_COVER_META)}: the cover's release "
                "label is ['v0.15'], not v0.16"
            ],
        )

    def test_flags_a_cover_without_a_release_label(self):
        html = EXAMPLE_HTML.replace("v0.16 case", "case")
        self.assertEqual(
            self.run_rule(cc.rule_example_version_label, example_files(html=html)),
            [
                f"{EXAMPLE_REL}:{line_of(EXAMPLE_HTML, EXAMPLE_COVER_META)}: the cover's release "
                "label is [], not v0.16"
            ],
        )

    def test_flags_an_example_without_a_cover_meta_block(self):
        html = EXAMPLE_HTML.replace(EXAMPLE_COVER_META, '<div class="cover-title">Demo</div>')
        self.assertEqual(
            self.run_rule(cc.rule_example_version_label, example_files(html=html)),
            [f"{EXAMPLE_REL}:1: no cover-meta block carries the release label"],
        )

    def test_flags_a_missing_version_file(self):
        files = example_files()
        del files["VERSION"]
        self.assertEqual(self.run_rule(cc.rule_example_version_label, files), ["VERSION is missing"])


class RealRepositoryTest(unittest.TestCase):
    def test_the_repository_is_clean(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            status = cc.main()
        output = buffer.getvalue()
        self.assertEqual(status, 0, output)
        self.assertNotIn("DRIFT", output)
        self.assertIn("0 drift across 20 rules", output)


BASE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["mode"],
    "properties": {
        "mode": {"enum": ["quick", "full"]},
        "as_of": {"$ref": "#/$defs/date"},
    },
    "$defs": {"date": {"type": "string"}},
}


class StateCardSchemaTest(unittest.TestCase):
    def errors_for(self, schema) -> list:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        path = Path(holder.name) / "state-card.schema.json"
        text = schema if isinstance(schema, str) else json.dumps(schema)
        path.write_text(text, encoding="utf-8")
        errors: list = []
        vs.check_state_card_schema(errors, path=path)
        return errors

    def test_the_real_schema_passes(self):
        errors: list = []
        vs.check_state_card_schema(errors)
        self.assertEqual(errors, [])

    def test_a_schema_that_is_not_json_fails(self):
        errors = self.errors_for("{ not json")
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("is not valid JSON", errors[0])

    def test_a_schema_without_required_fails(self):
        schema = json.loads(json.dumps(BASE_SCHEMA))
        del schema["required"]
        errors = self.errors_for(schema)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("required must be a non-empty list", errors[0])

    def test_required_naming_a_missing_property_fails(self):
        schema = json.loads(json.dumps(BASE_SCHEMA))
        schema["required"] = ["mode", "missing"]
        errors = self.errors_for(schema)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("required names 'missing', which is not a property", errors[0])

    def test_a_schema_with_no_enum_anywhere_fails(self):
        schema = json.loads(json.dumps(BASE_SCHEMA))
        schema["properties"]["mode"] = {"type": "string"}
        errors = self.errors_for(schema)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("no schema node declares an enum", errors[0])

    def test_a_schema_with_a_bad_type_fails(self):
        schema = json.loads(json.dumps(BASE_SCHEMA))
        schema["$defs"]["date"] = {"type": "date"}
        errors = self.errors_for(schema)
        self.assertEqual(len(errors), 2, errors)
        self.assertIn("$.$defs.date: unsupported type 'date'", errors[0])
        self.assertIn("mini_schema rejects the schema", errors[1])

    def test_a_schema_with_a_dangling_ref_fails(self):
        schema = json.loads(json.dumps(BASE_SCHEMA))
        schema["properties"]["as_of"] = {"$ref": "#/$defs/missing"}
        errors = self.errors_for(schema)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("$ref #/$defs/missing has no definition in $defs", errors[0])


if __name__ == "__main__":
    unittest.main()
