#!/usr/bin/env python3
"""Tests for scripts/mini_schema.py. Standard library only, no network."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mini_schema  # noqa: E402

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "mode", "count", "tags", "when"],
    "properties": {
        "id": {"type": "string", "pattern": "^S\\d+$"},
        "mode": {"enum": ["quick", "full"]},
        "flag": {"const": 1},
        "count": {"type": "integer", "minimum": 1},
        "ratio": {"type": ["number", "null"]},
        "note": {"type": ["string", "null"], "minLength": 3},
        "tags": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "string"}},
        "when": {"$ref": "#/$defs/date"},
        "owner": {"$ref": "#/$defs/owner"},
    },
    "$defs": {
        "date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
        "owner": {
            "type": "object",
            "additionalProperties": False,
            "required": ["name"],
            "properties": {"name": {"type": "string"}, "active": {"type": "boolean"}},
        },
    },
}


def card(**overrides):
    value = {
        "id": "S1",
        "mode": "full",
        "count": 2,
        "tags": ["a"],
        "when": "2026-12-05",
        "owner": {"name": "lens"},
    }
    value.update(overrides)
    return value


class ValidateTest(unittest.TestCase):
    def assertAnyContains(self, text, errors):
        self.assertTrue(any(text in error for error in errors), f"{text!r} not in {errors!r}")

    def test_valid_instance_has_no_errors(self):
        self.assertEqual(mini_schema.validate(card(), SCHEMA), [])

    def test_optional_and_nullable_fields_are_accepted(self):
        value = card(flag=1, ratio=None, note=None)
        self.assertEqual(mini_schema.validate(value, SCHEMA), [])

    def test_wrong_type_is_reported_with_path(self):
        errors = mini_schema.validate(card(count="2"), SCHEMA)
        self.assertEqual(len(errors), 1)
        self.assertIn("$.count", errors[0])
        self.assertIn("expected integer, got string", errors[0])

    def test_boolean_is_not_an_integer(self):
        errors = mini_schema.validate(card(count=True), SCHEMA)
        self.assertIn("expected integer, got boolean", errors[0])

    def test_number_is_not_an_integer(self):
        errors = mini_schema.validate(card(count=2.0), SCHEMA)
        self.assertIn("expected integer, got number", errors[0])

    def test_integer_is_not_a_boolean(self):
        errors = mini_schema.validate(card(owner={"name": "x", "active": 1}), SCHEMA)
        self.assertIn("$.owner.active", errors[0])

    def test_missing_required_property(self):
        value = card()
        del value["mode"]
        self.assertAnyContains("missing required property 'mode'", mini_schema.validate(value, SCHEMA))

    def test_unexpected_property(self):
        errors = mini_schema.validate(card(extra=1), SCHEMA)
        self.assertIn("unexpected property 'extra'", errors[0])

    def test_enum_and_const(self):
        self.assertIn("is not one of", mini_schema.validate(card(mode="event"), SCHEMA)[0])
        self.assertIn("must be 1", mini_schema.validate(card(flag=2), SCHEMA)[0])

    def test_true_is_not_the_const_one(self):
        self.assertIn("must be 1", mini_schema.validate(card(flag=True), SCHEMA)[0])

    def test_pattern_and_min_length(self):
        self.assertIn("does not match", mini_schema.validate(card(id="S-1"), SCHEMA)[0])
        self.assertIn("minLength", mini_schema.validate(card(note="ab"), SCHEMA)[0])

    def test_trailing_newline_does_not_satisfy_an_anchored_pattern(self):
        self.assertIn("does not match", mini_schema.validate(card(when="2026-12-05\n"), SCHEMA)[0])

    def test_minimum(self):
        self.assertIn("below minimum", mini_schema.validate(card(count=0), SCHEMA)[0])

    def test_item_count_and_item_type(self):
        self.assertIn("minItems", mini_schema.validate(card(tags=[]), SCHEMA)[0])
        self.assertIn("maxItems", mini_schema.validate(card(tags=["a", "b", "c"]), SCHEMA)[0])
        errors = mini_schema.validate(card(tags=["a", 2]), SCHEMA)
        self.assertIn("$.tags[1]", errors[0])

    def test_ref_is_resolved(self):
        errors = mini_schema.validate(card(when="05-12-2026"), SCHEMA)
        self.assertIn("$.when", errors[0])

    def test_nested_object_rules(self):
        errors = mini_schema.validate(card(owner={"active": True}), SCHEMA)
        self.assertAnyContains("$.owner: missing required property 'name'", errors)
        errors = mini_schema.validate(card(owner={"name": "x", "other": 1}), SCHEMA)
        self.assertAnyContains("$.owner: unexpected property 'other'", errors)

    def test_null_satisfies_a_nullable_type(self):
        self.assertEqual(mini_schema.validate(card(ratio=None, note=None), SCHEMA), [])
        self.assertIn("expected number or null", mini_schema.validate(card(ratio="x"), SCHEMA)[0])


class SupportedSchemaTest(unittest.TestCase):
    def test_real_state_card_schema_is_supported(self):
        schema = mini_schema.load_schema()
        self.assertIn("layers", schema["properties"])

    def test_unsupported_keyword_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.load_schema_from_dict({"type": "object", "oneOf": []})

    def test_unsupported_keyword_inside_items_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.load_schema_from_dict({"type": "array", "items": {"oneOf": []}})

    def test_additional_properties_true_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.load_schema_from_dict({"type": "object", "additionalProperties": True})

    def test_remote_ref_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.load_schema_from_dict({"$ref": "https://example.com/x.json"})

    def test_unknown_ref_target_is_refused(self):
        with self.assertRaises(mini_schema.UnsupportedSchema):
            mini_schema.validate(1, {"$ref": "#/$defs/missing"}, root={"$defs": {}})


if __name__ == "__main__":
    unittest.main()
