#!/usr/bin/env python3
"""Tests for scripts/validate_output.py.

One passing case and one failing case for every check id in the section 4.4
checklist, the schema validator's own cases, the fixtures (three in English, one
in Chinese), and the command line contract. Standard library only, no network,
no files written outside a temporary directory.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import mini_schema  # noqa: E402
import validate_output as vo  # noqa: E402

CARDS = SCRIPTS / "fixtures" / "state_cards"
OUTPUTS = SCRIPTS / "fixtures" / "outputs"
FULL = "full-mode-full-profile"
EVENT = "event-mode-condensed"
GAP = "full-mode-gap-layer"
REPO = vo.load_repo_inputs()


def load_card(name):
    return json.loads((CARDS / (name + ".json")).read_text(encoding="utf-8"))


def load_output(name):
    return (OUTPUTS / (name + ".md")).read_text(encoding="utf-8")


class CheckCase(unittest.TestCase):
    """Helpers shared by the per-check test classes."""

    def results(self, card, text, skill=None, lang="en"):
        return vo.run_checks(card, text, skill=skill, repo=REPO, lang=lang)

    def result_for(self, check_id, card, text, skill=None, lang="en"):
        for result in self.results(card, text, skill=skill, lang=lang):
            if result.id == check_id:
                return result
        self.fail("the run produced no result for " + check_id)

    def assertPasses(self, check_id, card, text, skill=None, lang="en"):
        result = self.result_for(check_id, card, text, skill=skill, lang=lang)
        self.assertTrue(result.ok, check_id + " failed: " + result.message)

    def assertFails(self, check_id, card, text, skill=None, lang="en"):
        result = self.result_for(check_id, card, text, skill=skill, lang=lang)
        self.assertFalse(result.ok, check_id + " passed when it should have failed")
        self.assertTrue(result.message, check_id + " failed without a message")

    def full(self):
        return load_card(FULL), load_output(FULL)

    def event(self):
        return load_card(EVENT), load_output(EVENT)

    def gap(self):
        return load_card(GAP), load_output(GAP)


class FixtureTests(CheckCase):
    def test_every_check_id_is_registered_once(self):
        self.assertEqual(len(vo.CHECK_IDS), 47)
        self.assertEqual(len(set(vo.CHECK_IDS)), 47)

    def test_full_mode_fixture_passes_every_check(self):
        card, text = self.full()
        failures = [result.line() for result in self.results(card, text) if not result.ok]
        self.assertEqual(failures, [])

    def test_event_mode_fixture_passes_every_check(self):
        card, text = self.event()
        failures = [result.line() for result in self.results(card, text) if not result.ok]
        self.assertEqual(failures, [])

    def test_gap_fixture_passes_every_check(self):
        card, text = self.gap()
        failures = [result.line() for result in self.results(card, text) if not result.ok]
        self.assertEqual(failures, [])

    def test_every_check_reports_exactly_one_result(self):
        card, text = self.full()
        ids = [result.id for result in self.results(card, text)]
        self.assertEqual(ids.count("STR-1"), 1)
        self.assertEqual(sorted(set(ids) - {"SCHEMA"}), sorted(vo.CHECK_IDS))

    def test_a_broken_card_never_crashes_a_check(self):
        results = vo.run_checks("not a card", "no output", repo=REPO)
        self.assertTrue(any(result.id == "SCHEMA" and not result.ok for result in results))
        self.assertEqual(len([r for r in results if r.id != "SCHEMA"]), 47)


class SchemaValidatorTests(unittest.TestCase):
    """The shared subset validator, exercised keyword by keyword."""

    def validate(self, schema, instance):
        return mini_schema.validate(instance, mini_schema.load_schema_from_dict(schema))

    def test_type_passes(self):
        self.assertEqual(self.validate({"type": "string"}, "abc"), [])

    def test_type_fails(self):
        self.assertTrue(self.validate({"type": "string"}, 3))

    def test_type_array_passes(self):
        self.assertEqual(self.validate({"type": ["string", "null"]}, None), [])

    def test_type_array_fails(self):
        self.assertTrue(self.validate({"type": ["string", "null"]}, 3))

    def test_integer_rejects_a_boolean(self):
        self.assertTrue(self.validate({"type": "integer"}, True))

    def test_enum_passes(self):
        self.assertEqual(self.validate({"enum": ["a", "b"]}, "b"), [])

    def test_enum_fails(self):
        self.assertTrue(self.validate({"enum": ["a", "b"]}, "c"))

    def test_const_passes(self):
        self.assertEqual(self.validate({"const": 1}, 1), [])

    def test_const_fails(self):
        self.assertTrue(self.validate({"const": 1}, 2))

    def test_const_keeps_true_and_one_apart(self):
        self.assertTrue(self.validate({"const": 1}, True))

    def test_required_passes(self):
        self.assertEqual(self.validate({"required": ["a"]}, {"a": 1}), [])

    def test_required_fails(self):
        self.assertTrue(self.validate({"required": ["a"]}, {"b": 1}))

    def test_properties_pass(self):
        schema = {"properties": {"a": {"type": "string"}}}
        self.assertEqual(self.validate(schema, {"a": "x"}), [])

    def test_properties_fail(self):
        schema = {"properties": {"a": {"type": "string"}}}
        self.assertTrue(self.validate(schema, {"a": 1}))

    def test_additional_properties_false_passes(self):
        schema = {"properties": {"a": {}}, "additionalProperties": False}
        self.assertEqual(self.validate(schema, {"a": 1}), [])

    def test_additional_properties_false_fails(self):
        schema = {"properties": {"a": {}}, "additionalProperties": False}
        self.assertTrue(self.validate(schema, {"a": 1, "b": 2}))

    def test_items_pass(self):
        schema = {"type": "array", "items": {"type": "string"}}
        self.assertEqual(self.validate(schema, ["a", "b"]), [])

    def test_items_fail(self):
        schema = {"type": "array", "items": {"type": "string"}}
        self.assertTrue(self.validate(schema, ["a", 2]))

    def test_min_items_pass(self):
        self.assertEqual(self.validate({"type": "array", "minItems": 2}, [1, 2]), [])

    def test_min_items_fail(self):
        self.assertTrue(self.validate({"type": "array", "minItems": 2}, [1]))

    def test_max_items_pass(self):
        self.assertEqual(self.validate({"type": "array", "maxItems": 2}, [1, 2]), [])

    def test_max_items_fail(self):
        self.assertTrue(self.validate({"type": "array", "maxItems": 2}, [1, 2, 3]))

    def test_pattern_passes(self):
        self.assertEqual(self.validate({"pattern": "^S\\d+$"}, "S12"), [])

    def test_pattern_fails(self):
        self.assertTrue(self.validate({"pattern": "^S\\d+$"}, "S12x"))

    def test_minimum_passes(self):
        self.assertEqual(self.validate({"type": "integer", "minimum": 1}, 1), [])

    def test_minimum_fails(self):
        self.assertTrue(self.validate({"type": "integer", "minimum": 1}, 0))

    def test_min_length_passes(self):
        self.assertEqual(self.validate({"type": "string", "minLength": 1}, "x"), [])

    def test_min_length_fails(self):
        self.assertTrue(self.validate({"type": "string", "minLength": 1}, ""))

    def test_local_ref_passes(self):
        schema = {
            "$defs": {"date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"}},
            "properties": {"as_of": {"$ref": "#/$defs/date"}},
        }
        self.assertEqual(self.validate(schema, {"as_of": "2026-11-24"}), [])

    def test_local_ref_fails(self):
        schema = {
            "$defs": {"date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"}},
            "properties": {"as_of": {"$ref": "#/$defs/date"}},
        }
        self.assertTrue(self.validate(schema, {"as_of": "24 November"}))

    def test_unsupported_keyword_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.load_schema_from_dict({"type": "string", "allOf": []})

    def test_the_shipped_schema_loads(self):
        self.assertIsInstance(REPO.schema, dict)
        self.assertIn("$defs", REPO.schema)

    def test_the_shipped_schema_accepts_a_fixture(self):
        self.assertEqual(mini_schema.validate(load_card(FULL), REPO.schema), [])

    def test_the_shipped_schema_rejects_a_missing_label(self):
        card = load_card(FULL)
        del card["label"]
        errors = mini_schema.validate(card, REPO.schema)
        self.assertTrue(any("label" in message for message in errors))

    def test_the_shipped_schema_accepts_a_gap_id_with_a_digit(self):
        card = load_card(FULL)
        card["bounds"][0]["rule"] = "GAP:tier1_source"
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_the_shipped_schema_rejects_an_uppercase_gap_id(self):
        card = load_card(FULL)
        card["bounds"][0]["rule"] = "GAP:Tier1"
        self.assertTrue(mini_schema.validate(card, REPO.schema))

    def test_the_shipped_schema_does_not_require_a_valuation_currency(self):
        card = load_card(FULL)
        del card["valuation"]["currency"]
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_the_shipped_schema_accepts_a_gate_id(self):
        card = load_card(FULL)
        card["bounds"][0]["rule"] = "GATE:two-method"
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_the_shipped_schema_accepts_a_gate_id_with_spaces(self):
        card = load_card(FULL)
        card["bounds"][0]["rule"] = "GATE:price and market cap cross-check"
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_the_shipped_schema_rejects_a_bare_none_rule_id(self):
        card = load_card(FULL)
        card["bounds"][0]["rule"] = "NONE"
        self.assertTrue(mini_schema.validate(card, REPO.schema))

    def test_the_shipped_schema_accepts_none_as_a_binding_id(self):
        card = load_card(FULL)
        card["label"]["binding_constraint"] = "NONE"
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_the_shipped_schema_requires_a_published_at(self):
        card = load_card(FULL)
        del card["source_pool"][0]["published_at"]
        self.assertTrue(mini_schema.validate(card, REPO.schema))

    def test_the_shipped_schema_accepts_a_freshness_reason(self):
        card = load_card(GAP)
        card["freshness"][0]["reason"] = "not published by the fixture source"
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])


class SchemaResultTests(CheckCase):
    """How the tool reports schema errors."""

    def test_a_schema_error_becomes_a_fail_line(self):
        card, text = self.full()
        del card["label"]
        failures = [result for result in self.results(card, text) if not result.ok]
        schema_failures = [result for result in failures if result.id == "SCHEMA"]
        self.assertTrue(schema_failures)
        self.assertTrue(schema_failures[0].line().startswith("FAIL [SCHEMA] "))

    def test_a_valid_card_reports_no_schema_error(self):
        card, text = self.full()
        self.assertEqual([r for r in self.results(card, text) if r.id == "SCHEMA"], [])


class StructureTests(CheckCase):
    def test_s1_passes(self):
        card, text = self.full()
        self.assertPasses("STR-1", card, text)

    def test_s1_fails_when_a_block_is_missing(self):
        card, text = self.full()
        self.assertFails("STR-1", card, text.replace("## Decision Impact", "## Impact"))

    def test_s1_fails_when_the_blocks_are_out_of_order(self):
        card, text = self.full()
        self.assertFails("STR-1", card, "## Evidence Sources\n\nduplicate\n\n" + text)

    def test_s1_fails_when_a_domain_block_follows_data_freshness(self):
        card, text = self.full()
        self.assertFails(
            "STR-1", card, text.replace("## Evidence Sources", "## Core Figure Check\n\nmoved\n\n## Evidence Sources")
        )

    def test_s1_accepts_an_html_output_with_a_footer(self):
        card, _ = self.full()
        blocks = [
            ("Red Flags", "none confirmed"),
            ("Decision Impact", "hold"),
            ("What Would Change The View", "two triggers"),
            ("Data Freshness", "four rows"),
        ]
        body = "".join("<h2>" + title + "</h2><p>" + text + "</p>" for title, text in blocks)
        html = (
            "<html><body>"
            + body
            + "<footer><p>Evidence Sources: S1</p><p>Disclaimer "
            + vo.DISCLAIMER
            + "</p></footer></body></html>"
        )
        self.assertPasses("STR-1", card, html)

    def test_s2_passes(self):
        card, text = self.full()
        self.assertPasses("STR-2", card, text)

    def test_s2_fails(self):
        card, text = self.full()
        self.assertFails("STR-2", card, text.replace(vo.DISCLAIMER, "Not investment advice."))

    def test_s3_passes_with_a_score_summary(self):
        card, text = self.full()
        self.assertPasses("STR-3", card, text)

    def test_s3_passes_without_any_score_column(self):
        card, text = self.gap()
        self.assertPasses("STR-3", card, text)

    def test_s3_fails_when_the_heading_is_renamed(self):
        card, text = self.full()
        self.assertFails("STR-3", card, text.replace("## Score Summary", "## Score Table"))

    def test_s4_passes_for_a_condensed_output(self):
        card, text = self.event()
        self.assertPasses("STR-4", card, text)

    def test_s4_fails_when_the_wacc_line_is_missing(self):
        card, text = self.event()
        lines = [line for line in text.splitlines() if not line.startswith("WACC components:")]
        self.assertFails("STR-4", card, "\n".join(lines))

    def test_s4_fails_when_the_source_pool_table_is_missing(self):
        card, text = self.event()
        self.assertFails("STR-4", card, text.replace("| ID | Tier | Publisher | Locator | Used in |", "| Source |"))

    def test_s4_is_not_applied_to_a_full_profile(self):
        card, text = self.full()
        self.assertPasses("STR-4", card, text.replace("## Core Figure Check", "## Figures"))

    # ---- the reader layer: STR-5 to STR-8 ----

    def summary_paragraph(self, text):
        block = text.split("## Conclusion\n\n", 1)[1].split("\n\n## Layer Reads", 1)[0]
        return block.split("\n\n", 1)[1]

    def html_summary(self, paragraph, label_break=""):
        """The fixture's summary as inline HTML, followed by the six required blocks."""
        return (
            "<html><body><h1>Fictitious Industries</h1>"
            "<h2>Conclusion</h2>"
            "<p><code>hold</code> · conviction <code>medium</code> · evidence <code>partial</code>"
            " · <code>standing</code>" + label_break + " | horizon 180d | review 2027-02-23"
            " | binding constraint: <code>CC-13</code></p>"
            "<p>" + paragraph + "</p>"
            "<h2>Red Flags</h2><p>None.</p>"
            "<h2>Decision Impact</h2><p>Hold.</p>"
            "<h2>What Would Change The View</h2><p>Two triggers.</p>"
            "<h2>Data Freshness</h2><p>Four rows.</p>"
            "<h2>Evidence Sources</h2><p>S1.</p>"
            "<h2>Disclaimer</h2><p>" + vo.DISCLAIMER + "</p>"
            "</body></html>"
        )

    def test_s5_passes(self):
        card, text = self.full()
        self.assertPasses("STR-5", card, text)

    def test_s5_accepts_a_heading_that_ends_with_the_word(self):
        card, text = self.full()
        self.assertPasses("STR-5", card, text.replace("## Conclusion", "## Question And Summary"))

    def test_s5_fails_without_an_opening_summary(self):
        card, text = self.full()
        result = self.result_for("STR-5", card, text.replace("## Conclusion", "## Overview"))
        self.assertFalse(result.ok)
        self.assertIn("no opening summary block", result.message)

    def test_s5_does_not_read_the_score_heading_as_the_summary(self):
        card, text = self.full()
        result = self.result_for("STR-5", card, text.replace("## Conclusion", "## Overview"))
        self.assertNotIn("score summary", result.message)

    def test_s5_fails_when_the_label_line_is_outside_the_summary(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        label = text.split("## Conclusion\n\n", 1)[1].split("\n\n", 1)[0]
        moved = text.replace(
            "## Conclusion\n\n" + label + "\n\n" + paragraph, "## Conclusion\n\n" + paragraph
        )
        moved = moved.replace("## Layer Reads\n\n", "## Layer Reads\n\n" + label + "\n\n", 1)
        self.assertFails("STR-5", card, moved)

    def test_s5_fails_when_the_summary_has_too_few_sentences(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        first = paragraph.split(". ", 1)[0] + "."
        result = self.result_for("STR-5", card, text.replace(paragraph, first))
        self.assertFalse(result.ok)
        self.assertIn("1 sentences", result.message)

    def test_s5_fails_when_the_summary_has_too_many_sentences(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        longer = paragraph + " A fifth sentence. A sixth sentence. A seventh sentence."
        result = self.result_for("STR-5", card, text.replace(paragraph, longer))
        self.assertFalse(result.ok)
        self.assertIn("7 sentences", result.message)

    def test_s5_fails_when_a_sentence_names_a_rule_id(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        named = paragraph.replace(
            "The review is due", "The binding constraint is CC-13. The review is due"
        )
        result = self.result_for("STR-5", card, text.replace(paragraph, named))
        self.assertFalse(result.ok)
        self.assertIn("CC-13", result.message)

    def test_s5_fails_when_a_sentence_names_a_gate_id_in_code_marks(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        named = paragraph.replace(
            "The review is due",
            "The gate is `GATE:price and market cap cross-check`. The review is due",
        )
        result = self.result_for("STR-5", card, text.replace(paragraph, named))
        self.assertFalse(result.ok)
        self.assertIn("GATE:price and market cap cross-check", result.message)

    def test_s5_allows_the_binding_constraint_on_the_label_line(self):
        card, text = self.full()
        self.assertPasses(
            "STR-5", card, text.replace("binding constraint: CC-13", "binding constraint: GAP:sector_read")
        )

    def test_s5_reads_an_html_summary(self):
        card, text = self.full()
        paragraph = self.summary_paragraph(text)
        self.assertPasses("STR-5", card, self.html_summary(paragraph))
        self.assertPasses("STR-5", card, self.html_summary(paragraph, "<br>\n"))

    def test_s6_passes(self):
        card, text = self.full()
        self.assertPasses("STR-6", card, text)

    def test_s6_fails_when_a_token_has_no_gloss(self):
        card, text = self.full()
        result = self.result_for("STR-6", card, text.replace("`hold` (no action)", "`hold`"))
        self.assertFalse(result.ok)
        self.assertIn("`hold`", result.message)

    def test_s6_needs_the_gloss_only_on_the_first_use(self):
        card, text = self.full()
        later = text + "\n\nA later paragraph repeats `hold` and `CC-12` with no gloss.\n"
        self.assertPasses("STR-6", card, later)

    def test_s6_does_not_read_an_unmarked_token(self):
        card, text = self.full()
        self.assertPasses("STR-6", card, text.replace("`hold` (no action)", "hold"))

    def test_s6_does_not_read_a_table_cell(self):
        card, text = self.full()
        table = "| Item | Read | Note |\n|---|---|---|\n| Later | `trim-review` | a token in a cell |\n"
        self.assertPasses(
            "STR-6", card, text.replace("## Layer Reads\n\n", "## Layer Reads\n\n" + table + "\n", 1)
        )

    def test_s6_does_not_read_either_line_of_the_label_line(self):
        card, text = self.full()
        marked = text.replace(
            "hold · conviction medium · evidence partial · standing",
            "`hold` · conviction `medium` · evidence `partial` · `standing`",
        )
        self.assertPasses("STR-6", card, marked)
        self.assertPasses("STR-6", card, self.html_summary(self.summary_paragraph(text), "<br>\n"))

    def test_s6_reads_a_rule_id_in_prose(self):
        card, text = self.full()
        bare = text.replace("## Layer Reads\n\n", "## Layer Reads\n\nThe bound is `CC-07` here.\n\n", 1)
        result = self.result_for("STR-6", card, bare)
        self.assertFalse(result.ok)
        self.assertIn("`CC-07`", result.message)
        glossed = text.replace(
            "## Layer Reads\n\n",
            "## Layer Reads\n\nThe bound is `CC-07` (a missing required layer caps the evidence at gap) here.\n\n",
            1,
        )
        self.assertPasses("STR-6", card, glossed)

    def test_s6_reads_a_gate_id_with_spaces_in_prose(self):
        card, text = self.full()
        bare = text.replace(
            "## Layer Reads\n\n",
            "## Layer Reads\n\nThe gate is `GATE:price and market cap cross-check` here.\n\n",
            1,
        )
        result = self.result_for("STR-6", card, bare)
        self.assertFalse(result.ok)
        self.assertIn("`GATE:price and market cap cross-check`", result.message)
        glossed = text.replace(
            "## Layer Reads\n\n",
            "## Layer Reads\n\nThe gate is `GATE:price and market cap cross-check` (the price and the market cap each need a second source) here.\n\n",
            1,
        )
        self.assertPasses("STR-6", card, glossed)

    def test_s6_rejects_a_gloss_that_only_repeats_a_token(self):
        card, text = self.full()
        result = self.result_for(
            "STR-6",
            card,
            text.replace("`CC-12` (two or fewer full tests cannot raise the stance)", "`CC-12` (`CC-12`)"),
        )
        self.assertFalse(result.ok)

    AUDIT_HEADER = "| Metric | Value | Unit | Period | Source | Cross-check | Treatment |"
    AUDIT_RULE = "|---|---:|---|---|---|---|---|"

    def audit_rows(self, count):
        return [
            "| Figure " + str(index) + " | 1 | USD | 2026 | S1 | checked | Use |"
            for index in range(count)
        ]

    def audit_case(self):
        """A card with more than twelve core figures, and an output that names a companion file."""
        card, text = self.full()
        card["core_figures"] = [copy.deepcopy(card["core_figures"][0]) for _ in range(13)]
        text = text.replace(
            "## Layer Reads\n\n",
            "## Layer Reads\n\nThe full core figure check is in full-mode-full-profile.audit.md.\n\n",
            1,
        )
        return card, text

    def companion_result(self, card, text, companion, name):
        for result in vo.run_checks(card, text, repo=REPO, companion=companion, companion_name=name):
            if result.id == "STR-7":
                return result
        self.fail("the run produced no result for STR-7")

    def test_s7_is_not_applied_to_a_small_card(self):
        card, text = self.full()
        self.assertPasses("STR-7", card, text)

    def test_s7_fails_when_the_output_names_no_companion(self):
        card, text = self.full()
        card["core_figures"] = [copy.deepcopy(card["core_figures"][0]) for _ in range(13)]
        result = self.result_for("STR-7", card, text)
        self.assertFalse(result.ok)
        self.assertIn("13 core figure check rows", result.message)

    def test_s7_passes_when_the_companion_is_named(self):
        card, text = self.audit_case()
        self.assertPasses("STR-7", card, text)

    def test_s7_fails_when_the_body_prints_more_than_twelve_rows(self):
        card, text = self.audit_case()
        table = "\n".join([self.AUDIT_HEADER, self.AUDIT_RULE] + self.audit_rows(13))
        result = self.result_for(
            "STR-7", card, text.replace("## Layer Reads\n\n", "## Layer Reads\n\n" + table + "\n\n", 1)
        )
        self.assertFalse(result.ok)
        self.assertIn("13 rows in the core figure check table", result.message)

    def test_s7_reads_the_companion_that_was_supplied(self):
        card, text = self.audit_case()
        full_companion = "\n".join([self.AUDIT_HEADER, self.AUDIT_RULE] + self.audit_rows(13))
        result = self.companion_result(card, text, full_companion, "full-mode-full-profile.audit.md")
        self.assertTrue(result.ok, result.message)
        short = self.companion_result(
            card, text, "\n".join([self.AUDIT_HEADER, self.AUDIT_RULE] + self.audit_rows(12)), "full-mode-full-profile.audit.md"
        )
        self.assertFalse(short.ok)
        self.assertIn("12 rows of the core figure check table; the card has 13", short.message)
        other = self.companion_result(card, text, full_companion, "another-output.audit.md")
        self.assertFalse(other.ok)
        self.assertIn("was supplied", other.message)

    def test_s8_passes(self):
        card, text = self.full()
        self.assertPasses("STR-8", card, text)

    def test_s8_fails_over_the_budget(self):
        card, text = self.full()
        result = self.result_for("STR-8", card, text + "\n\n" + ("filler " * 3_000) + "\n")
        self.assertFalse(result.ok)
        self.assertIn("the budget is 3000", result.message)

    def test_s8_does_not_count_a_table(self):
        card, text = self.full()
        table = "\n".join(["| A |", "|---|"] + ["| " + ("word " * 100) + "|" for _ in range(50)])
        self.assertPasses("STR-8", card, text + "\n\n" + table + "\n")


class LabelTests(CheckCase):
    def test_l1_passes(self):
        card, text = self.full()
        self.assertPasses("L1", card, text)

    def test_l1_fails_on_a_stance_outside_the_vocabulary(self):
        card, text = self.full()
        card["label"]["stance"] = "buy"
        self.assertFails("L1", card, text)

    def test_l1_fails_on_a_short_flag_outside_the_vocabulary(self):
        card, text = self.full()
        card["label"]["short"] = "short watch"
        self.assertFails("L1", card, text)

    def test_l2_passes(self):
        card, text = self.full()
        self.assertPasses("L2", card, text)

    def test_l2_fails_on_g1(self):
        card, text = self.full()
        card["label"]["stance"] = "add-candidate"
        card["label"]["conviction"] = "low"
        self.assertFails("L2", card, text)

    def test_l2_fails_on_g2(self):
        card, text = self.full()
        card["label"]["evidence"] = "gap"
        self.assertFails("L2", card, text)

    def test_l2_fails_on_g3(self):
        card, text = self.full()
        card["label"]["short"] = "short-candidate"
        self.assertFails("L2", card, text)

    def test_e2_does_not_read_a_validator_check_id_as_a_source_id(self):
        card, text = self.full()
        self.assertPasses("E2", card, text + "\n\nThe structure check STR-2 failed, so the draft returns as REVISE.\n")

    def test_l2_fails_on_g6(self):
        card, text = self.event()
        card["label"]["review_due"] = "2026-12-24"
        self.assertFails("L2", card, text)

    def test_l2_passes_for_an_event_dated_label(self):
        card, text = self.event()
        self.assertPasses("L2", card, text)

    def test_l2_passes_when_a_monday_holiday_pushes_the_first_trading_day_to_four_days(self):
        # G6 admits the first trading day after the event. A Friday event whose Monday is a
        # holiday is reviewed on the Tuesday, four calendar days later.
        card, text = self.event()
        card["label"]["event_date"] = "2026-12-11"
        card["label"]["review_due"] = "2026-12-15"
        self.assertPasses("L2", card, text)

    def test_l2_fails_when_the_review_is_five_days_after_the_event(self):
        card, text = self.event()
        card["label"]["event_date"] = "2026-12-11"
        card["label"]["review_due"] = "2026-12-16"
        self.assertFails("L2", card, text)

    def test_l3_passes(self):
        card, text = self.full()
        self.assertPasses("L3", card, text)

    def test_l3_fails_on_an_unknown_chain_row(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "CC-99"
        self.assertFails("L3", card, text)

    def test_l3_fails_when_a_test_id_has_no_valuation_object(self):
        card, text = self.gap()
        card["label"]["binding_constraint"] = "T2"
        self.assertFails("L3", card, text)

    def test_l3_fails_when_a_red_flag_is_not_in_the_output(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "RED-FLAG:funding stress"
        self.assertFails("L3", card, text)

    def test_l3_passes_for_a_gap_binding_constraint(self):
        card, text = self.gap()
        self.assertPasses("L3", card, text)

    def test_l3_rejects_a_grammar_id(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "G2"
        self.assertFails("L3", card, text)

    def test_l3_passes_for_a_gate_id_named_in_the_output(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "GATE:two-method"
        self.assertPasses("L3", card, text + "\nThe two-method gate (GATE:two-method) is not satisfied.\n")

    def test_l3_fails_when_a_gate_id_is_not_in_the_output(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "GATE:two-method"
        self.assertFails("L3", card, text)

    def test_l3_accepts_none_when_the_card_has_no_bounds(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "NONE"
        card["bounds"] = []
        self.assertPasses("L3", card, text)

    def test_l3_rejects_none_when_the_card_has_bounds(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "NONE"
        self.assertFails("L3", card, text)

    def test_l4_passes(self):
        card, text = self.full()
        self.assertPasses("L4", card, text)

    def test_l4_fails_on_a_violated_bound(self):
        card, text = self.full()
        card["bounds"].append({"rule": "CC-01", "bound": "stance<=avoid", "from_layer": "regime"})
        self.assertFails("L4", card, text)

    def test_l4_fails_when_a_layer_bound_is_not_in_the_top_level(self):
        card, text = self.full()
        card["layers"]["valuation"]["bounds"] = ["conviction<=low"]
        self.assertFails("L4", card, text)

    def test_l4_fails_on_an_unenforceable_contingency_bound(self):
        card, text = self.event()
        card["bounds"].append(
            {"rule": "CC-05", "bound": "contingency<=event-dated", "from_layer": "catalyst"}
        )
        self.assertFails("L4", card, text)

    def test_l4_accepts_the_symbol_operators(self):
        card, text = self.gap()
        card["bounds"][0]["bound"] = "evidence≤gap"
        card["layers"]["sector"]["bounds"][0] = "evidence≤gap"
        card["bounds"].append(
            {"rule": "CC-01", "bound": "stance≠add-candidate", "from_layer": "regime"}
        )
        card["layers"]["regime"]["bounds"] = ["stance≠add-candidate"]
        text = text.replace(
            "| Market regime | balanced | complete | this-run | none |",
            "| Market regime | balanced | complete | this-run | stance ≠ add-candidate |",
        )
        self.assertPasses("L4", card, text)

    def bounds_table(self, card, rows):
        body = "\n".join(
            "| {} | {} | {} |".format(row["rule"], row["bound"], row["from_layer"]) for row in rows
        )
        return "\n| Rule | Bound | From layer |\n|---|---|---|\n" + body + "\n"

    def test_l4_accepts_a_bounds_table_that_matches_the_card(self):
        card, text = self.full()
        self.assertPasses("L4", card, text + self.bounds_table(card, card["bounds"]))

    def test_l4_fails_when_the_bounds_table_omits_a_bound(self):
        card, text = self.full()
        self.assertFails("L4", card, text + self.bounds_table(card, card["bounds"][:-1]))

    def test_l4_fails_when_the_bounds_table_adds_a_bound(self):
        card, text = self.full()
        extra = {"rule": "CC-01", "bound": "stance <= hold", "from_layer": "regime"}
        self.assertFails("L4", card, text + self.bounds_table(card, card["bounds"] + [extra]))

    def test_l4_accepts_a_layer_bounds_column_that_matches_the_card(self):
        card, text = self.gap()
        self.assertPasses("L4", card, text)

    def test_l4_fails_when_a_layer_bounds_column_omits_a_bound(self):
        card, text = self.gap()
        self.assertFails("L4", card, text.replace("evidence ≤ gap, conviction ≤ low", "evidence ≤ gap"))

    def test_l4_fails_when_a_layer_bounds_column_adds_a_bound(self):
        card, text = self.gap()
        self.assertFails("L4", card, text.replace("| none |", "| stance ≤ hold |"))

    def test_l4_reads_annotated_backticked_and_prose_layer_bounds(self):
        card, text = self.gap()
        annotated = text.replace(
            "evidence ≤ gap, conviction ≤ low",
            "`evidence ≤ gap` (GAP:sector_read); `conviction ≤ low` (CC-07)",
        )
        self.assertPasses("L4", card, annotated.replace("| none |", "| none; cannot raise stance above `hold` by itself |"))

    def test_l4_fails_when_the_card_attributes_a_bound_the_layer_does_not_carry(self):
        card, text = self.gap()
        card["bounds"].append({"rule": "CC-15", "bound": "stance<=hold", "from_layer": "company"})
        self.assertFails("L4", card, text)

    def test_l5_passes(self):
        card, text = self.full()
        self.assertPasses("L5", card, text)

    def test_l5_fails_when_the_label_is_stronger_than_the_weakest_layer(self):
        card, text = self.full()
        card["label"]["evidence"] = "complete"
        self.assertFails("L5", card, text)

    def test_l5_passes_when_a_bound_tightens_the_label(self):
        card, text = self.full()
        card["label"]["evidence"] = "gap"
        self.assertPasses("L5", card, text)

    def test_l5_fails_when_every_layer_is_skipped(self):
        card, text = self.full()
        for layer in card["layers"].values():
            layer["status"] = "skipped"
        self.assertFails("L5", card, text)

    def test_l6_passes(self):
        card, text = self.full()
        self.assertPasses("L6", card, text)

    def test_l6_fails(self):
        card, text = self.full()
        card["label"]["review_due"] = "2026-01-01"
        self.assertFails("L6", card, text)

    def test_l7_passes(self):
        card, text = self.full()
        self.assertPasses("L7", card, text)

    def test_l7_fails(self):
        card, text = self.full()
        card["label"]["horizon_days"] = 0
        self.assertFails("L7", card, text)

    def test_l8_passes_for_a_capped_hold(self):
        card, text = self.full()
        self.assertPasses("L8", card, text)

    def test_l8_fails_when_a_capped_hold_has_no_red_team_record(self):
        card, text = self.full()
        card["review"]["red_team"] = {"ran": False, "opposing_case": None, "answer": None}
        self.assertFails("L8", card, text)

    def test_l8_does_not_require_the_pass_for_an_unbound_hold(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "NONE"
        card["bounds"] = []
        card["review"]["red_team"] = {"ran": False, "opposing_case": None, "answer": None}
        self.assertPasses("L8", card, text)

    def test_l8_passes_for_an_event_dated_label(self):
        card, text = self.event()
        self.assertPasses("L8", card, text)

    def test_l8_fails_when_the_red_team_did_not_run(self):
        card, text = self.full()
        card["label"]["stance"] = "trim-review"
        card["review"]["red_team"]["ran"] = False
        self.assertFails("L8", card, text)

    def test_l8_fails_when_the_answer_is_empty(self):
        card, text = self.event()
        card["review"]["red_team"]["answer"] = "  "
        self.assertFails("L8", card, text)


class EvidenceTests(CheckCase):
    def test_e1_passes(self):
        card, text = self.full()
        self.assertPasses("E1", card, text)

    def test_e1_fails(self):
        card, text = self.full()
        card["core_figures"][0]["source_ids"] = []
        self.assertFails("E1", card, text)

    def test_e1_fails_when_a_dated_row_has_no_source(self):
        card, text = self.full()
        card["freshness"][0]["source_id"] = None
        self.assertFails("E1", card, text)

    def test_e1_allows_an_unavailable_row_without_a_source(self):
        card, text = self.full()
        row = card["freshness"][0]
        row["source_id"] = None
        row["freshness"] = "Unavailable"
        row["provenance"] = None
        self.assertPasses("E1", card, text)

    def test_e2_passes(self):
        card, text = self.full()
        self.assertPasses("E2", card, text)

    def test_e2_fails_on_an_unresolved_card_reference(self):
        card, text = self.full()
        card["layers"]["regime"]["source_ids"] = ["S9"]
        self.assertFails("E2", card, text)

    def test_e2_fails_on_an_unresolved_output_citation(self):
        card, text = self.full()
        self.assertFails("E2", card, text + "\nThe claim rests on S9.\n")

    def test_e2_ignores_a_range_of_ids_outside_the_evidence_block(self):
        card, text = self.gap()
        self.assertPasses("E2", card, text + "\nThe S1-S4 structure check is unverified.\n")

    def test_e2_reads_a_range_inside_the_evidence_block(self):
        card, text = self.gap()
        text = text.replace("## Evidence Sources\n\n", "## Evidence Sources\n\nSources S1-S9.\n\n", 1)
        self.assertFails("E2", card, text)

    def test_e3_passes(self):
        card, text = self.full()
        self.assertPasses("E3", card, text)

    def test_e3_fails(self):
        card, text = self.full()
        card["source_pool"][0]["locator"] = ""
        self.assertFails("E3", card, text)

    def test_e3_allows_an_undated_pool_entry(self):
        card, text = self.full()
        card["source_pool"][0]["as_of"] = None
        row = card["freshness"][0]
        row["as_of"] = None
        row["published_at"] = None
        row["freshness"] = "Undated"
        self.assertPasses("E3", card, text)

    def test_e3_fails_when_a_row_from_an_undated_source_is_dated(self):
        card, text = self.full()
        card["source_pool"][0]["as_of"] = None
        self.assertFails("E3", card, text)

    def test_e3_fails_when_a_pool_entry_has_no_published_at(self):
        card, text = self.full()
        del card["source_pool"][0]["published_at"]
        self.assertFails("E3", card, text)

    def test_e4_passes(self):
        card, text = self.full()
        self.assertPasses("E4", card, text)

    def test_e4_fails_without_a_tier_one_or_two_source(self):
        card, text = self.full()
        figure = card["core_figures"][0]
        figure["treatment"] = "Use"
        figure["provenance"] = "reported"
        figure["source_ids"] = ["S2"]
        self.assertFails("E4", card, text)

    def test_e4_passes_for_an_estimated_figure_with_a_method(self):
        card, text = self.full()
        figure = card["core_figures"][0]
        figure["treatment"] = "Use"
        figure["provenance"] = "estimated"
        figure["source_ids"] = ["S2"]
        self.assertPasses("E4", card, text)

    def test_e4_passes_for_a_vendor_derived_figure_with_a_cross_check(self):
        card, text = self.full()
        figure = card["core_figures"][0]
        figure["treatment"] = "Use with caveat"
        figure["provenance"] = "vendor-derived"
        figure["source_ids"] = ["S2"]
        self.assertPasses("E4", card, text)

    def test_e4_fails_for_a_vendor_derived_figure_treated_as_use(self):
        card, text = self.full()
        figure = card["core_figures"][0]
        figure["treatment"] = "Use"
        figure["provenance"] = "vendor-derived"
        figure["source_ids"] = ["S2"]
        self.assertFails("E4", card, text)

    def test_e5_passes(self):
        card, text = self.full()
        self.assertPasses("E5", card, text)

    def test_e5_fails_on_a_duplicate_locator(self):
        card, text = self.full()
        duplicate = copy.deepcopy(card["source_pool"][0])
        duplicate["id"] = "S7"
        card["source_pool"].append(duplicate)
        self.assertFails("E5", card, text)

    def test_e6_passes(self):
        card, text = self.full()
        self.assertPasses("E6", card, text)

    def test_e6_fails(self):
        card, text = self.full()
        card["freshness"][0]["freshness"] = "fresh"
        self.assertFails("E6", card, text)

    def test_e7_passes(self):
        card, text = self.full()
        self.assertPasses("E7", card, text)

    def test_e7_fails(self):
        card, text = self.full()
        card["freshness"][0]["provenance"] = "guessed"
        self.assertFails("E7", card, text)

    def test_e7_fails_on_a_null_provenance_on_a_dated_row(self):
        card, text = self.full()
        card["freshness"][0]["provenance"] = None
        self.assertFails("E7", card, text)

    def test_e7_allows_a_null_provenance_on_an_unavailable_row(self):
        card, text = self.full()
        row = card["freshness"][0]
        row["freshness"] = "Unavailable"
        row["provenance"] = None
        self.assertPasses("E7", card, text)

    def test_e8_passes(self):
        card, text = self.full()
        self.assertPasses("E8", card, text)

    def test_e8_fails_on_an_illustrative_row_graded_fresh(self):
        card, text = self.full()
        card["freshness"][3]["freshness"] = "Fresh"
        self.assertFails("E8", card, text)

    def test_e8_fails_without_the_banner(self):
        card, text = self.full()
        self.assertFails("E8", card, text.replace("Illustrative fixture", "Fixture"))


class DataTests(CheckCase):
    def test_d1_passes(self):
        card, text = self.full()
        self.assertPasses("D1", card, text)

    def test_d1_passes_without_a_publication_date(self):
        card, text = self.full()
        card["freshness"][0]["published_at"] = None
        self.assertPasses("D1", card, text)

    def test_d1_fails_for_a_dated_grade_without_any_date(self):
        card, text = self.full()
        row = card["freshness"][0]
        row["as_of"] = None
        row["published_at"] = None
        self.assertFails("D1", card, text)

    def test_d1_fails_when_a_publication_date_stands_in_for_as_of(self):
        card, text = self.full()
        card["freshness"][0]["as_of"] = None
        self.assertFails("D1", card, text)

    def test_d1_passes_for_an_event_row_dated_by_its_event(self):
        card, text = self.full()
        row = card["freshness"][0]
        row["as_of"] = None
        row["published_at"] = None
        row["event_date"] = "2026-11-19"
        self.assertPasses("D1", card, text)

    def test_d1_fails_without_a_retrieved_at(self):
        card, text = self.full()
        card["freshness"][0]["retrieved_at"] = None
        self.assertFails("D1", card, text)

    def test_d1_allows_an_undated_row_without_a_date(self):
        card, text = self.full()
        row = card["freshness"][0]
        row["as_of"] = None
        row["published_at"] = None
        row["freshness"] = "Undated"
        self.assertPasses("D1", card, text)

    def test_d1_passes_for_an_unavailable_row_with_a_reason(self):
        card, text = self.gap()
        self.assertPasses("D1", card, text)

    def test_d1_fails_for_an_unavailable_row_without_a_reason(self):
        card, text = self.gap()
        row = next(item for item in card["freshness"] if item["freshness"] == "Unavailable")
        del row["reason"]
        self.assertFails("D1", card, text)

    def test_d2_passes(self):
        card, text = self.full()
        self.assertPasses("D2", card, text)

    def test_d2_fails_when_the_treatment_column_is_renamed(self):
        card, text = self.full()
        self.assertFails(
            "D2", card, text.replace("| Cross-check | Treatment |", "| Cross-check | Note |")
        )

    def test_d2_reads_an_html_table(self):
        card, _ = self.full()
        html = (
            "<html><body><table>"
            "<tr><th>Metric</th><th>Cross-check</th><th>Treatment</th></tr>"
            "<tr><td>TTM diluted EPS</td><td>four quarters sum to 4.10</td><td>Use with caveat</td></tr>"
            "</table></body></html>"
        )
        self.assertPasses("D2", card, html)

    def test_d2_fails_on_an_html_table_without_the_columns(self):
        card, _ = self.full()
        html = (
            "<html><body><table>"
            "<tr><th>Metric</th><th>Cross-check</th></tr>"
            "<tr><td>TTM diluted EPS</td><td>four quarters sum to 4.10</td></tr>"
            "</table></body></html>"
        )
        self.assertFails("D2", card, html)

    def test_d3_passes(self):
        card, text = self.full()
        self.assertPasses("D3", card, text)

    def test_d3_fails(self):
        card, text = self.full()
        card["core_figures"][0]["treatment"] = "Maybe"
        self.assertFails("D3", card, text)

    def test_d4_passes(self):
        card, text = self.full()
        self.assertPasses("D4", card, text)

    def test_d4_fails_when_the_output_does_not_state_the_consensus_date(self):
        card, text = self.full()
        self.assertFails("D4", card, text.replace("2026-11-18", "2026-11-17"))

    def test_d4_fails_without_contributors(self):
        card, text = self.full()
        del card["core_figures"][0]["consensus"]["contributors"]
        self.assertFails("D4", card, text)

    def test_d5_passes(self):
        card, text = self.full()
        self.assertPasses("D5", card, text)

    def test_d5_fails_on_a_scale_anomaly(self):
        card, text = self.full()
        figure = card["core_figures"][0]
        figure["treatment"] = "Use"
        figure["cross_check_value"] = 41.0
        self.assertFails("D5", card, text)

    def test_d5_passes_when_the_treatment_caveats_the_anomaly(self):
        card, text = self.full()
        card["core_figures"][0]["cross_check_value"] = 41.0
        self.assertPasses("D5", card, text)


class TriggerTests(CheckCase):
    def test_t1_passes(self):
        card, text = self.full()
        self.assertPasses("T1", card, text)

    def test_t1_fails_with_one_trigger(self):
        card, text = self.full()
        card["triggers"] = card["triggers"][:1]
        self.assertFails("T1", card, text)

    def test_t2_passes(self):
        card, text = self.full()
        self.assertPasses("T2", card, text)

    def test_t2_fails(self):
        card, text = self.full()
        card["triggers"][0]["window"] = ""
        self.assertFails("T2", card, text)

    def test_t3_passes(self):
        card, text = self.full()
        self.assertPasses("T3", card, text)

    def test_t3_fails_when_no_trigger_tests_the_binding_constraint(self):
        card, text = self.full()
        for trigger in card["triggers"]:
            trigger["tests"] = trigger["tests"].replace("CC-13", "CC-12")
        self.assertFails("T3", card, text)

    def test_t3_passes_when_the_binding_constraint_is_none(self):
        card, text = self.full()
        card["label"]["binding_constraint"] = "NONE"
        self.assertPasses("T3", card, text)

    def test_t4_passes(self):
        card, text = self.full()
        self.assertPasses("T4", card, text)

    def test_t4_fails(self):
        card, text = self.full()
        card["triggers"][0]["direction"] = "sideways"
        self.assertFails("T4", card, text)


class ValuationTests(CheckCase):
    def test_v1_passes(self):
        card, text = self.full()
        self.assertPasses("V1", card, text)

    def test_v1_fails(self):
        card, text = self.full()
        card["valuation"]["tests"]["T1"]["status"] = "full"
        self.assertFails("V1", card, text)

    def test_v1_fails_when_a_test_ran_without_a_currency(self):
        card, text = self.full()
        del card["valuation"]["currency"]
        self.assertFails("V1", card, text)

    def test_v1_allows_no_currency_when_every_test_is_missing(self):
        card, text = self.full()
        for test in card["valuation"]["tests"].values():
            test["status"] = "Missing"
        del card["valuation"]["currency"]
        self.assertPasses("V1", card, text)

    def test_v1_allows_no_currency_for_a_carried_read(self):
        card, text = self.full()
        card["layers"]["valuation"]["provenance"] = "prior-lens-output"
        del card["valuation"]["currency"]
        self.assertPasses("V1", card, text)

    def test_v2_passes(self):
        card, text = self.full()
        self.assertPasses("V2", card, text)

    def test_v2_fails_for_two_full_tests_that_support_an_action_stance(self):
        card, text = self.full()
        card["valuation"]["supports_action_stance"] = True
        self.assertFails("V2", card, text)

    def test_v2_fails_for_three_full_tests_with_high_conviction(self):
        card, text = self.full()
        card["valuation"]["tests"]["T2"]["status"] = "Full"
        card["label"]["conviction"] = "high"
        self.assertFails("V2", card, text)

    def test_v2_fails_for_one_full_test_that_is_not_not_solvable(self):
        card, text = self.full()
        for name in ("T1", "T3"):
            card["valuation"]["tests"][name]["status"] = "Partial"
        self.assertFails("V2", card, text)

    def test_v2_fails_for_four_full_tests_that_are_not_solvable(self):
        card, text = self.full()
        card["valuation"]["aggregate_read"] = "not solvable"
        card["valuation"]["evidence"] = "gap"
        self.assertFails("V2", card, text)

    def test_v2_fails_for_a_not_solvable_read_without_gap_evidence(self):
        card, text = self.full()
        card["valuation"]["aggregate_read"] = "not solvable"
        self.assertFails("V2", card, text)

    def test_v3_passes(self):
        card, text = self.full()
        self.assertPasses("V3", card, text)

    def test_v3_fails(self):
        card, text = self.full()
        card["valuation"]["wacc"] = None
        self.assertFails("V3", card, text)

    def test_v4_passes(self):
        card, text = self.event()
        self.assertPasses("V4", card, text)

    def test_v4_fails_without_a_real_yield_series(self):
        card, text = self.full()
        card["valuation"]["tests"]["T2"]["status"] = "Full"
        self.assertFails("V4", card, text)

    def test_v4_fails_on_a_short_series(self):
        card, text = self.event()
        card["valuation"]["real_yield"]["observations"] = 120
        self.assertFails("V4", card, text)

    def test_v4_fails_on_a_currency_mismatch(self):
        card, text = self.event()
        card["valuation"]["real_yield"]["currency"] = "EUR"
        self.assertFails("V4", card, text)

    def test_v4_leaves_a_missing_valuation_currency_to_v1(self):
        card, text = self.event()
        del card["valuation"]["currency"]
        self.assertPasses("V4", card, text)
        self.assertFails("V1", card, text)

    def substitute(self):
        """The event fixture with T2 run on the nominal substitute."""
        card, text = self.event()
        card["valuation"]["tests"]["T2"]["status"] = "Substitute"
        card["valuation"]["supports_action_stance"] = False
        card["valuation"]["real_yield"]["basis"] = "nominal-substitute"
        card["valuation"]["real_yield"]["inflation_basis"] = (
            "Fixture basis: the same fictional expected-inflation measure in the yield and in the growth."
        )
        return card, text

    def test_a_substitute_card_validates_against_the_state_card_schema(self):
        card, _ = self.substitute()
        self.assertEqual(mini_schema.validate(card, REPO.schema), [])

    def test_v1_passes_for_a_substitute_t2(self):
        card, text = self.substitute()
        self.assertPasses("V1", card, text)

    def test_v1_fails_for_a_substitute_status_outside_t2(self):
        card, text = self.substitute()
        card["valuation"]["tests"]["T1"]["status"] = "Substitute"
        self.assertFails("V1", card, text)

    def test_v2_passes_for_a_substitute_t2_that_supports_no_action_stance(self):
        card, text = self.substitute()
        self.assertPasses("V2", card, text)

    def test_v2_fails_for_a_substitute_t2_that_supports_an_action_stance(self):
        card, text = self.substitute()
        card["valuation"]["supports_action_stance"] = True
        self.assertFails("V2", card, text)

    def test_v2_counts_a_substitute_t2_as_partial(self):
        card, text = self.substitute()
        card["label"]["conviction"] = "high"
        self.assertFails("V2", card, text)

    def test_v4_passes_for_a_substitute_t2(self):
        card, text = self.substitute()
        self.assertPasses("V4", card, text)

    def test_v4_fails_for_a_substitute_t2_without_the_nominal_basis(self):
        card, text = self.substitute()
        del card["valuation"]["real_yield"]["basis"]
        self.assertFails("V4", card, text)

    def test_v4_fails_for_a_substitute_t2_without_an_inflation_basis(self):
        card, text = self.substitute()
        card["valuation"]["real_yield"]["inflation_basis"] = ""
        self.assertFails("V4", card, text)

    def test_v4_fails_for_a_full_t2_on_the_nominal_basis(self):
        card, text = self.event()
        card["valuation"]["real_yield"]["basis"] = "nominal-substitute"
        self.assertFails("V4", card, text)

    def test_v5_passes_for_a_clean_cheap_read(self):
        card, text = self.full()
        card["valuation"]["level_wording"] = "cheap"
        self.assertPasses("V5", card, text)

    def test_v5_fails_for_cheap_on_an_unverified_denominator(self):
        card, text = self.full()
        card["valuation"]["level_wording"] = "cheap"
        card["valuation"]["denominator"]["grade"] = "Unverified"
        self.assertFails("V5", card, text)

    def test_v5_fails_for_cheap_on_peak_cycle_earnings(self):
        card, text = self.full()
        card["valuation"]["level_wording"] = "cheap"
        card["valuation"]["denominator"]["cycle_position"] = "peak"
        self.assertFails("V5", card, text)

    def test_v5_fails_for_expensive_on_trough_cycle_earnings(self):
        card, text = self.full()
        card["valuation"]["level_wording"] = "expensive"
        card["valuation"]["denominator"]["cycle_position"] = "trough"
        self.assertFails("V5", card, text)

    def test_v6_passes(self):
        card, text = self.full()
        self.assertPasses("V6", card, text)

    def test_v6_fails(self):
        card, text = self.full()
        card["valuation"]["denominator"]["grade"] = "clean"
        self.assertFails("V6", card, text)

    def test_v7_passes(self):
        card, text = self.event()
        self.assertPasses("V7", card, text)

    def test_v7_fails_without_a_bridge_summary(self):
        card, text = self.full()
        card["valuation"]["denominator"]["grade"] = "Watch"
        self.assertFails("V7", card, text)

    def test_v8_passes(self):
        card, text = self.full()
        self.assertPasses("V8", card, text)

    def test_v8_fails(self):
        card, text = self.full()
        card["valuation"]["band"] = None
        self.assertFails("V8", card, text)

    def test_v3_v4_v8_pass_for_a_dated_carried_valuation_read(self):
        card, text = self.full()
        card["layers"]["valuation"]["provenance"] = "prior-lens-output"
        card["layers"]["valuation"]["as_of"] = "2026-11-20"
        card["valuation"]["wacc"] = None
        card["valuation"]["real_yield"] = None
        card["valuation"]["band"] = None
        for check_id in ("V3", "V4", "V8"):
            self.assertPasses(check_id, card, text)

    def test_v3_fails_for_an_undated_carried_valuation_read(self):
        card, text = self.full()
        card["layers"]["valuation"]["provenance"] = "prior-lens-output"
        card["layers"]["valuation"]["as_of"] = None
        card["valuation"]["wacc"] = None
        self.assertFails("V3", card, text)

    def test_the_v_group_passes_without_a_valuation_object(self):
        card, text = self.gap()
        for check_id in ("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8"):
            self.assertPasses(check_id, card, text)


class ChainTests(CheckCase):
    def test_c1_passes(self):
        card, text = self.full()
        self.assertPasses("C1", card, text)

    def test_c1_fails(self):
        card, text = self.full()
        card["mode"] = "swing"
        self.assertFails("C1", card, text)

    def test_c2_passes(self):
        card, text = self.full()
        self.assertPasses("C2", card, text)

    def test_c2_fails_when_a_required_layer_is_skipped(self):
        card, text = self.full()
        card["layers"]["catalyst"]["status"] = "skipped"
        self.assertFails("C2", card, text)

    def test_c2_passes_for_quick_mode_with_the_owning_skill(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "company" else "complete"
        self.assertPasses("C2", card, text, skill="equity-research")

    def test_c2_passes_for_a_quick_valuation_question(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "valuation" else "partial"
        self.assertPasses("C2", card, text, skill="equity-research")

    def test_c2_fails_for_quick_mode_with_the_wrong_skill(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "company" else "complete"
        self.assertFails("C2", card, text, skill="market-regime-monitor")

    def test_c2_passes_for_quick_mode_without_a_skill(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "company" else "complete"
        self.assertPasses("C2", card, text)

    def test_c2_fails_for_quick_mode_when_every_layer_is_skipped(self):
        card, text = self.full()
        card["mode"] = "quick"
        for layer in card["layers"].values():
            layer["status"] = "skipped"
        self.assertFails("C2", card, text)

    def test_c2_fails_for_quick_mode_without_a_skill_when_two_skills_own_the_layers(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name not in ("company", "catalyst") else "complete"
        self.assertFails("C2", card, text)
        self.assertIn("pass --skill", self.result_for("C2", card, text).message)
        self.assertPasses("C2", card, text, skill="equity-research")

    def test_c2_reports_a_missing_layer_of_the_inferred_skill(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "valuation" else "complete"
        del card["layers"]["company"]
        self.assertFails("C2", card, text)
        self.assertIn("company", self.result_for("C2", card, text).message)

    def test_c3_applies_to_a_quick_card_without_the_flag(self):
        card, text = self.full()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "valuation" else "gap"
        self.assertFails("C3", card, text)

    def test_c6_applies_to_a_quick_card_without_the_flag(self):
        card, text = self.gap()
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "sector" else "gap"
        self.assertPasses("C6", card, text)
        unnamed = text.replace("Sector capacity utilisation", "Capacity utilisation").replace(
            "no sector read to rest on", "no upstream read to rest on"
        )
        self.assertFails("C6", card, unnamed)

    def test_c3_passes_for_a_gap_layer(self):
        card, text = self.gap()
        self.assertPasses("C3", card, text)

    def test_c3_fails_when_the_label_is_stronger_than_the_gap(self):
        card, text = self.full()
        card["layers"]["sector"]["status"] = "gap"
        self.assertFails("C3", card, text)

    def test_c3_fails_for_add_candidate_with_low_conviction_under_a_gap(self):
        card, text = self.full()
        card["layers"]["sector"]["status"] = "gap"
        card["label"]["evidence"] = "gap"
        card["label"]["stance"] = "add-candidate"
        card["label"]["conviction"] = "low"
        self.assertFails("C3", card, text)
        self.assertIn("cannot be add-candidate", self.result_for("C3", card, text).message)

    def test_c6_passes_for_the_gap_fixture(self):
        card, text = self.gap()
        self.assertPasses("C6", card, text)

    def test_c6_fails_when_the_gap_is_not_named_unavailable(self):
        card, text = self.gap()
        self.assertFails(
            "C6",
            card,
            text.replace("Sector capacity utilisation", "Capacity utilisation").replace(
                "no sector read to rest on", "no upstream read to rest on"
            ),
        )

    def test_c6_accepts_the_name_in_confidence_and_limits(self):
        card, text = self.gap()
        text = text.replace("Sector capacity utilisation", "Capacity utilisation").replace(
            "## Red Flags",
            "## Confidence And Limits\n\nThe sector read is Unavailable.\n\n## Red Flags",
        )
        self.assertPasses("C6", card, text)

    def test_c4_passes(self):
        card, text = self.full()
        self.assertPasses("C4", card, text)

    def test_c4_fails(self):
        card, text = self.full()
        card["layers"]["portfolio"]["read"] = "risk-concentrated"
        self.assertFails("C4", card, text)

    def test_c5_passes(self):
        card, text = self.full()
        self.assertPasses("C5", card, text)

    def test_c5_fails(self):
        card, text = self.full()
        card["layers"]["trade_plan"]["read"] = "tradable setup"
        self.assertFails("C5", card, text)


# The Chinese wording of a fixture output: the document-facing words are translated and the
# closed vocabularies (label values, freshness grades, test statuses, rule ids, source ids)
# stay in English, the way the Chinese edition of the full-chain case is produced.
ZH_WORDS = (
    ("## Conclusion", "## 结论"),
    ("## Red Flags", "## 风险信号"),
    ("## Decision Impact", "## 决策影响"),
    ("## What Would Change The View", "## 什么会改变观点"),
    ("## Data Freshness", "## 数据时效性"),
    ("## Evidence Sources", "## 证据来源"),
    ("## Disclaimer", "## 免责声明"),
    ("## Score Summary", "## 评分汇总"),
    ("| Cross-check |", "| 交叉核对 |"),
    ("| Treatment |", "| 处理 |"),
    ("| Score |", "| 评分 |"),
    ("Illustrative fixture, not a real observation", "说明性夹具，不是真实观测"),
    (vo.DISCLAIMER, vo.WORDS["zh-CN"].disclaimer),
)
ZH_BOUNDS_TABLE = """## 上限

| 规则 | 上限 | 来源层 |
|---|---|---|
| CC-12 | evidence<=partial | 估值 |
| CC-13 | evidence<=partial | 估值 |

"""


def zh(text: str, *extra) -> str:
    """A fixture output in the Chinese wording; a word only some fixtures print is left alone."""
    for old, new in ZH_WORDS:
        text = text.replace(old, new)
    for old, new in extra:
        assert old in text, old
        text = text.replace(old, new)
    return text


class ChineseOutputTests(CheckCase):
    """`--lang zh-CN` reads the output with the Chinese words, check by check."""

    def zh_full(self):
        card, text = self.full()
        return card, zh(text).replace("## 风险信号", ZH_BOUNDS_TABLE + "## 风险信号", 1)

    def zh_gap(self):
        card, text = self.gap()
        return card, zh(
            text,
            ("| Sector capacity utilisation |", "| 行业产能利用率 |"),
            ("| Valuation read |", "| 估值判读 |"),
        )

    def failures(self, card, text, lang="zh-CN"):
        return [result.line() for result in self.results(card, text, lang=lang) if not result.ok]

    def test_the_chinese_wording_of_the_full_fixture_passes_every_check(self):
        card, text = self.zh_full()
        self.assertEqual(self.failures(card, text), [])

    def test_the_chinese_wording_of_the_gap_fixture_passes_every_check(self):
        card, text = self.zh_gap()
        self.assertEqual(self.failures(card, text), [])

    def test_the_chinese_output_is_not_read_with_the_english_words(self):
        card, text = self.zh_full()
        failed = {result.id for result in self.results(card, text) if not result.ok}
        self.assertLessEqual({"STR-1", "STR-2", "D2", "E8"}, failed)

    def test_an_unknown_language_is_refused(self):
        card, text = self.full()
        with self.assertRaises(vo.InputError):
            self.results(card, text, lang="fr")

    def test_a_missing_block_fails(self):
        card, text = self.zh_full()
        self.assertFails("STR-1", card, text.replace("## 决策影响", "## 影响"), lang="zh-CN")

    def test_blocks_out_of_order_fail(self):
        card, text = self.zh_full()
        self.assertFails("STR-1", card, "## 证据来源\n\n重复\n\n" + text, lang="zh-CN")

    def test_the_disclaimer_must_be_verbatim(self):
        card, text = self.zh_full()
        self.assertFails("STR-2", card, text.replace(vo.WORDS["zh-CN"].disclaimer, "不构成投资建议。"), lang="zh-CN")

    def test_a_score_header_needs_a_score_heading(self):
        card, text = self.zh_full()
        self.assertFails("STR-3", card, text.replace("## 评分汇总", "## 评分表"), lang="zh-CN")

    def test_the_bounds_table_must_carry_the_card_bounds(self):
        card, text = self.zh_full()
        self.assertPasses("L4", card, text, lang="zh-CN")
        self.assertFails("L4", card, text.replace("| CC-13 | evidence<=partial | 估值 |", "| CC-13 | evidence<=partial | 行业 |"), lang="zh-CN")
        self.assertFails("L4", card, text.replace("| CC-13 | evidence<=partial | 估值 |\n", ""), lang="zh-CN")
        self.assertFails("L4", card, text.replace("| CC-13 | evidence<=partial | 估值 |", "| CC-13 | evidence<=gap | 估值 |"), lang="zh-CN")

    def test_a_cited_source_outside_the_pool_fails(self):
        card, text = self.zh_full()
        self.assertFails("E2", card, text.replace("- S6 —", "- S99 —"), lang="zh-CN")

    def test_an_illustrative_card_needs_the_banner(self):
        card, text = self.zh_full()
        self.assertFails("E8", card, text.replace("说明性夹具，不是真实观测", "夹具，不是真实观测"), lang="zh-CN")

    def test_the_core_figure_table_needs_its_headers(self):
        card, text = self.zh_full()
        self.assertFails("D2", card, text.replace("| 交叉核对 |", "| 核对 |"), lang="zh-CN")

    def test_a_gap_layer_must_be_named_unavailable(self):
        card, text = self.zh_gap()
        self.assertPasses("C6", card, text, lang="zh-CN")
        result = self.result_for("C6", card, text.replace("| 行业产能利用率 |", "| 产能利用率 |"), lang="zh-CN")
        self.assertFalse(result.ok)
        self.assertIn("required layer sector is a gap", result.message)
        self.assertIn("数据时效性", result.message)
        self.assertNotIn("valuation is a gap", result.message)

    def zh_event(self):
        return load_card(EVENT), load_output(EVENT + ".zh-CN")

    def test_the_chinese_condensed_fixture_passes_every_check(self):
        card, text = self.zh_event()
        self.assertEqual(self.failures(card, text), [])

    def test_a_condensed_output_is_read_with_the_chinese_words(self):
        card, text = self.zh_event()
        self.assertPasses("STR-4", card, text, lang="zh-CN")
        self.assertFails(
            "STR-4", card, text.replace("| 状态 | 来源性质 | 上限 |", "| Status | Provenance | Bounds |"), lang="zh-CN"
        )
        self.assertFails("STR-4", card, text.replace("桥接摘要", "摘要"), lang="zh-CN")
        self.assertFails("STR-4", card, text.replace("无风险利率", "利率"), lang="zh-CN")
        self.assertFails(
            "STR-4",
            card,
            text.replace(
                "盈利质量触发计数：触发 2 项，均在虚构应计筛子中，低于 CC-15 的四项触发门槛。",
                "盈利质量计数：2 项，均在虚构应计筛子中。",
            ),
            lang="zh-CN",
        )

    def test_the_english_condensed_output_is_not_read_as_chinese(self):
        card, text = self.event()
        result = self.result_for("STR-4", card, text, lang="zh-CN")
        self.assertFalse(result.ok)
        self.assertIn("no layer table whose header has 状态", result.message)

    def test_the_summary_is_read_in_chinese(self):
        card, text = self.zh_event()
        self.assertPasses("STR-5", card, text, lang="zh-CN")
        self.assertFails("STR-5", card, text.replace("## 结论", "## 概述"), lang="zh-CN")

    def test_a_chinese_gloss_is_read(self):
        card, text = self.zh_event()
        self.assertPasses("STR-6", card, text, lang="zh-CN")
        result = self.result_for("STR-6", card, text.replace("`CC-05`（该事件自身的上限）", "`CC-05`"), lang="zh-CN")
        self.assertFalse(result.ok)
        self.assertIn("`CC-05`", result.message)

    def test_the_length_budget_counts_chinese_characters(self):
        card, text = self.zh_event()
        self.assertPasses("STR-8", card, text, lang="zh-CN")
        result = self.result_for("STR-8", card, text + "\n\n" + ("字" * 7_000) + "\n", lang="zh-CN")
        self.assertFalse(result.ok)
        self.assertIn("characters; the budget is 7000", result.message)


class CommandLineTests(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_output.py"), *args],
            capture_output=True,
            text=True,
        )

    def test_a_fixture_exits_zero(self):
        result = self.run_tool(
            str(CARDS / (FULL + ".json")), str(OUTPUTS / (FULL + ".md"))
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 failed of 47 checks", result.stdout)

    def test_a_failing_card_exits_one_with_one_line_per_check(self):
        card = load_card(FULL)
        card["label"]["stance"] = "buy"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.json"
            path.write_text(json.dumps(card), encoding="utf-8")
            result = self.run_tool(str(path), str(OUTPUTS / (FULL + ".md")))
        self.assertEqual(result.returncode, 1)
        failures = [line for line in result.stdout.splitlines() if line.startswith("FAIL [")]
        self.assertTrue(any(line.startswith("FAIL [L1] ") for line in failures))
        identifiers = [line.split("]")[0] for line in failures]
        self.assertEqual(len(identifiers), len(set(identifiers)), "one line per failed check")

    def test_an_unreadable_card_exits_two(self):
        result = self.run_tool(str(CARDS / "missing.json"), str(OUTPUTS / (FULL + ".md")))
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR", result.stderr)

    def test_an_unparseable_card_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.json"
            path.write_text("{not json", encoding="utf-8")
            result = self.run_tool(str(path), str(OUTPUTS / (FULL + ".md")))
        self.assertEqual(result.returncode, 2)

    def test_an_unreadable_output_exits_two(self):
        result = self.run_tool(str(CARDS / (FULL + ".json")), str(OUTPUTS / "missing.md"))
        self.assertEqual(result.returncode, 2)

    def test_the_json_report_carries_every_result(self):
        result = self.run_tool(
            "--json", str(CARDS / (EVENT + ".json")), str(OUTPUTS / (EVENT + ".md"))
        )
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["checks"], 47)
        self.assertEqual(report["failed"], [])
        self.assertEqual(len(report["results"]), 47)
        self.assertIsNone(report["owning_skill"])

    def test_the_json_report_names_the_inferred_owning_skill(self):
        card = load_card(FULL)
        card["mode"] = "quick"
        for name, layer in card["layers"].items():
            layer["status"] = "skipped" if name != "company" else "complete"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "card.json"
            path.write_text(json.dumps(card), encoding="utf-8")
            result = self.run_tool("--json", str(path), str(OUTPUTS / (FULL + ".md")))
        report = json.loads(result.stdout)
        self.assertIsNone(report["skill"])
        self.assertEqual(report["owning_skill"], "equity-research")

    def test_the_language_flag_selects_the_words(self):
        card, text = load_card(FULL), zh(load_output(FULL)).replace(
            "## 风险信号", ZH_BOUNDS_TABLE + "## 风险信号", 1
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.md"
            path.write_text(text, encoding="utf-8")
            result = self.run_tool("--lang", "zh-CN", str(CARDS / (FULL + ".json")), str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = self.run_tool(
                "--json", "--lang", "zh-CN", str(CARDS / (FULL + ".json")), str(path)
            )
        self.assertEqual(json.loads(report.stdout)["lang"], "zh-CN")
        self.assertEqual(report.returncode, 0, report.stdout + report.stderr)

    def test_the_chinese_output_fails_without_the_language_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.md"
            path.write_text(zh(load_output(FULL)), encoding="utf-8")
            result = self.run_tool(str(CARDS / (FULL + ".json")), str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL [STR-1]", result.stdout)

    def test_an_unknown_language_exits_two(self):
        result = self.run_tool(
            "--lang",
            "fr",
            str(CARDS / (FULL + ".json")),
            str(OUTPUTS / (FULL + ".md")),
        )
        self.assertEqual(result.returncode, 2)

    def test_the_chinese_condensed_fixture_exits_zero(self):
        result = self.run_tool(
            "--lang", "zh-CN", str(CARDS / (EVENT + ".json")), str(OUTPUTS / (EVENT + ".zh-CN.md"))
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 failed of 47 checks", result.stdout)

    def test_an_unreadable_companion_exits_two(self):
        result = self.run_tool(
            "--companion",
            str(OUTPUTS / "missing.audit.md"),
            str(CARDS / (FULL + ".json")),
            str(OUTPUTS / (FULL + ".md")),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR", result.stderr)

    def test_a_supplied_companion_is_read(self):
        card = load_card(FULL)
        card["core_figures"] = [copy.deepcopy(card["core_figures"][0]) for _ in range(13)]
        text = load_output(FULL).replace(
            "## Layer Reads\n\n",
            "## Layer Reads\n\nThe full core figure check is in output.audit.md.\n\n",
            1,
        )
        companion = "\n".join(
            [
                "| Metric | Value | Unit | Period | Source | Cross-check | Treatment |",
                "|---|---:|---|---|---|---|---|",
            ]
            + ["| Figure " + str(index) + " | 1 | USD | 2026 | S1 | checked | Use |" for index in range(13)]
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "card.json").write_text(json.dumps(card), encoding="utf-8")
            (Path(tmp) / "output.md").write_text(text, encoding="utf-8")
            (Path(tmp) / "output.audit.md").write_text(companion, encoding="utf-8")
            result = self.run_tool(
                "--json",
                "--companion",
                str(Path(tmp) / "output.audit.md"),
                str(Path(tmp) / "card.json"),
                str(Path(tmp) / "output.md"),
            )
        report = json.loads(result.stdout)
        str7 = next(item for item in report["results"] if item["id"] == "STR-7")
        self.assertTrue(str7["ok"], str7["message"])

    def test_an_unknown_skill_exits_two(self):
        result = self.run_tool(
            "--skill",
            "not-a-skill",
            str(CARDS / (FULL + ".json")),
            str(OUTPUTS / (FULL + ".md")),
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
