#!/usr/bin/env python3
"""Tests for the checks in scripts/validate_skills.py. Standard library only, no network."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import validate_skills  # noqa: E402

# A row the catalogue could carry for a feed the JSON twin does not know.
UNKNOWN_ROW = "| `made-up-feed` | us | x | x | Tier 1 | none | x | x | x | — | candidate |"


class FeedRegistryParity(unittest.TestCase):
    """The JSON twin and the catalogue tables list the same feeds with the same fields."""

    def setUp(self):
        self.registry = json.loads(validate_skills.FEEDS_REGISTRY.read_text(encoding="utf-8"))
        self.catalogue = validate_skills.FEEDS_CATALOGUE.read_text(encoding="utf-8")

    def run_check(self, registry, catalogue):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "feeds.json").write_text(json.dumps(registry), encoding="utf-8")
            (root / "market-data-feeds.md").write_text(catalogue, encoding="utf-8")
            errors: list[str] = []
            validate_skills.check_feed_registry_parity(
                errors, root / "feeds.json", root / "market-data-feeds.md"
            )
            return errors

    def test_the_repository_registry_agrees_with_the_catalogue(self):
        errors: list[str] = []
        validate_skills.check_feed_registry_parity(errors)
        self.assertEqual(errors, [])

    def test_a_feed_missing_from_the_json_twin_is_reported(self):
        self.registry["feeds"].pop()
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is in the registry tables but not in scripts/feeds.json" in e for e in errors))

    def test_a_feed_missing_from_the_catalogue_is_reported(self):
        errors = self.run_check(self.registry, self.catalogue + "\n" + UNKNOWN_ROW + "\n")
        self.assertTrue(any("feed made-up-feed is in the registry tables" in e for e in errors))

    def test_a_field_that_differs_between_the_two_is_reported(self):
        self.registry["feeds"][0]["rate_limit"] = "5 req/s"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("rate_limit" in e and "sec-companyfacts" in e for e in errors))

    def test_a_null_field_written_as_a_dash_agrees(self):
        # The case is stated here: a feed with no health date, written as a dash in the table.
        feed = self.registry["feeds"][0]
        feed["last_checked"] = None
        feed["status"] = "candidate"
        lines = self.catalogue.split("\n")
        index = next(i for i, line in enumerate(lines) if line.startswith("| `" + feed["feed_id"] + "` |"))
        cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
        cells[-2:] = ["—", "candidate"]
        lines[index] = "| " + " | ".join(cells) + " |"
        self.assertEqual(self.run_check(self.registry, "\n".join(lines)), [])

    def test_an_undeclared_tier_is_reported(self):
        self.registry["feeds"][0]["tier"] = "Tier 4"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is not Tier 1, Tier 2, or Tier 3" in e for e in errors))

    def test_an_undeclared_market_is_reported(self):
        self.registry["feeds"][0]["market"] = "eu"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is not a declared market" in e for e in errors))

    def test_an_undeclared_auth_value_is_reported(self):
        self.registry["feeds"][0]["auth"] = "oauth"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is not a declared auth value" in e for e in errors))

    def test_an_undeclared_status_is_reported(self):
        self.registry["feeds"][0]["status"] = "live"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is not a declared status" in e for e in errors))

    def test_a_last_checked_value_that_is_not_a_date_is_reported(self):
        self.registry["feeds"][0]["last_checked"] = "2026-12-06T00:00:00Z"
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is not a date or null" in e for e in errors))

    def test_a_verified_feed_without_a_date_is_reported(self):
        self.registry["feeds"][0]["status"] = "verified"
        self.registry["feeds"][0]["last_checked"] = None
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is verified but carries no last_checked date" in e for e in errors))

    def test_a_duplicate_feed_id_is_reported(self):
        self.registry["feeds"].append(dict(self.registry["feeds"][0]))
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is listed twice" in e for e in errors))

    def test_a_feed_without_a_required_field_is_reported(self):
        del self.registry["feeds"][0]["licence"]
        errors = self.run_check(self.registry, self.catalogue)
        self.assertTrue(any("is missing licence" in e for e in errors))

    def test_a_missing_registry_file_is_reported(self):
        errors: list[str] = []
        validate_skills.check_feed_registry_parity(errors, Path("no-such-feeds.json"))
        self.assertEqual(errors, ["scripts/feeds.json is missing"])

    def test_a_registry_that_is_not_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "feeds.json").write_text("{", encoding="utf-8")
            (root / "market-data-feeds.md").write_text(self.catalogue, encoding="utf-8")
            errors: list[str] = []
            validate_skills.check_feed_registry_parity(
                errors, root / "feeds.json", root / "market-data-feeds.md"
            )
        self.assertTrue(any("is not valid JSON" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
