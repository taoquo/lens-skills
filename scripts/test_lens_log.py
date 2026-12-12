#!/usr/bin/env python3
"""Tests for scripts/lens_log.py. Standard library only, no network.

Every test runs against a temporary log root passed with `--root`; nothing is written
into the repository's `research-log/`, and `tearDown` fails a test that creates it.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import lens_log  # noqa: E402

LAYER_NAMES = ("regime", "sector", "company", "valuation", "catalyst", "portfolio", "trade_plan")


def make_card(run_id="2026-12-05-NVDA-01", **overrides):
    """A state card that satisfies references/state-card.schema.json."""
    layers = {
        name: {"status": "complete", "read": "neutral", "provenance": "this-run", "bounds": []}
        for name in LAYER_NAMES
    }
    layers["portfolio"]["exposure"] = {
        "top3_weight_pct": 31.5,
        "cluster_count": 4,
        "largest_cluster": "AI compute",
    }
    card = {
        "schema": 1,
        "run_id": run_id,
        "ticker": "NVDA",
        "question": "Is NVDA still a hold at this price?",
        "as_of": "2026-12-05",
        "mode": "full",
        "profile": "condensed",
        "layers": layers,
        "label": {
            "stance": "hold",
            "conviction": "medium",
            "evidence": "partial",
            "contingency": "standing",
            "short": None,
            "horizon_days": 180,
            "review_due": "2026-11-01",
            "binding_constraint": "CC-13",
        },
        "bounds": [
            {"rule": "CC-13", "bound": "evidence<=partial", "from_layer": "valuation"}
        ],
        "source_pool": [
            {
                "id": "S1",
                "tier": "Tier 1",
                "publisher": "SEC",
                "title": "Form 10-Q",
                "as_of": "2026-10-30",
                "published_at": "2026-11-25",
                "retrieved_at": "2026-12-05T09:00:00Z",
                "locator": "p. 12",
                "used_in": ["revenue"],
            }
        ],
        "core_figures": [
            {
                "figure": "Revenue",
                "value": 35000,
                "unit": "USD m",
                "period": "FY26Q3",
                "source_ids": ["S1"],
                "cross_check": "matches the filing",
                "treatment": "Use",
                "provenance": "reported",
            }
        ],
        "freshness": [
            {
                "data": "Revenue",
                "value": 35000,
                "as_of": "2026-10-30",
                "retrieved_at": "2026-12-05T09:00:00Z",
                "source_id": "S1",
                "freshness": "Lagged",
                "provenance": "reported",
            }
        ],
        "triggers": [
            {
                "metric": "data-center revenue growth",
                "threshold": "below 20% for two quarters",
                "window": "FY26Q4-FY27Q1",
                "direction": "downgrade",
                "tests": "CC-13",
            },
            {
                "metric": "real yield",
                "threshold": "above 2.5%",
                "window": "30 days",
                "direction": "downgrade",
                "tests": "T2",
            },
        ],
        "open_questions": ["Does the FY27 guide hold?"],
        "review": {
            "verdict": "PASS",
            "blocking": [],
            "red_team": {
                "ran": True,
                "opposing_case": "the multiple already prices the guide",
                "answer": "covered by the first trigger",
            },
        },
    }
    card.update(overrides)
    return card


def make_row(run_id, **overrides):
    """A closed schema-2 calibration row, for report fixtures."""
    row = {
        "schema": 2,
        "id": run_id,
        "logged_at": "2026-11-02",
        "ticker": "NVDA",
        "mode": "full",
        "label": {
            "stance": "add-candidate",
            "conviction": "high",
            "evidence": "complete",
            "contingency": "standing",
            "short": None,
        },
        "horizon_days": 90,
        "review_due": "2027-01-30",
        "binding_constraint": "CC-13",
        "triggers": [],
        "status": "reviewed",
        "outcome": "right",
        "outcome_by": {
            "stance": "right",
            "conviction": "high",
            "evidence": "complete",
            "contingency": None,
        },
        "error_source": None,
        "decay_action": None,
        "rule_change": None,
        "closed_at": "2026-12-01",
        "excess_return_pct": None,
        "threshold_pct": None,
        "benchmark": None,
    }
    row.update(overrides)
    return row


class LogTestCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.base = Path(holder.name)
        self.root = self.base / "research-log"
        self.repo_log_existed = (ROOT / "research-log").exists()

    def tearDown(self):
        self.assertEqual(
            (ROOT / "research-log").exists(),
            self.repo_log_existed,
            "a test wrote into the repository's research-log/",
        )

    def run_cli(self, *args, stdin=None):
        out, err = io.StringIO(), io.StringIO()
        original = sys.stdin
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    code = lens_log.main(["--root", str(self.root), *args])
                except SystemExit as exc:  # argparse usage errors
                    code = exc.code
        finally:
            sys.stdin = original
        return code, out.getvalue(), err.getvalue()

    def card_file(self, card, name="card.json"):
        path = self.base / name
        path.write_text(json.dumps(card), encoding="utf-8")
        return path

    def write_card(self, run_id, card=None, **kwargs):
        card = make_card(run_id=run_id) if card is None else card
        path = self.card_file(card, f"{run_id}-card.json")
        return self.run_cli("write", run_id, "--card", str(path), **kwargs)

    def seed_rows(self, rows):
        self.root.mkdir(parents=True, exist_ok=True)
        path = self.root / "calibration.jsonl"
        with open(path, "a", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row) + "\n")

    def stored_rows(self):
        path = self.root / "calibration.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()]


class InitTest(LogTestCase):
    def test_init_creates_the_whole_layout(self):
        code, out, err = self.run_cli("init")
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "runs").is_dir())
        self.assertTrue((self.root / "calibration.jsonl").is_file())
        self.assertEqual((self.root / "calibration.jsonl").read_text(encoding="utf-8"), "")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("rm -rf research-log/", readme)
        self.assertIn("disabled", readme)
        self.assertIn("research-log/runs", out)
        self.assertIn("created", err)

    def test_init_is_idempotent(self):
        self.run_cli("init")
        readme = self.root / "README.md"
        readme.write_text("edited by the user\n", encoding="utf-8")
        code, out, err = self.run_cli("init")
        self.assertEqual(code, 0)
        self.assertEqual(readme.read_text(encoding="utf-8"), "edited by the user\n")
        self.assertNotIn("created", err)

    def test_init_does_not_remove_the_disabled_switch(self):
        self.run_cli("init")
        (self.root / "disabled").write_text("", encoding="utf-8")
        self.assertEqual(self.run_cli("init")[0], 0)
        self.assertTrue((self.root / "disabled").exists())


class WriteTest(LogTestCase):
    def test_write_stores_the_card_under_the_run_id(self):
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01",
                                      "--card", str(self.card_file(make_card())))
        self.assertEqual(code, 0)
        target = self.root / "runs" / "2026-12-05-NVDA-01.json"
        self.assertEqual(out.strip(), target.as_posix())
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), make_card())

    def test_write_refuses_an_invalid_card(self):
        card = make_card()
        card["label"]["conviction"] = "very high"
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01",
                                      "--card", str(self.card_file(card)))
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("$.label.conviction", err)
        self.assertFalse((self.root / "runs" / "2026-12-05-NVDA-01.json").exists())

    def test_write_refuses_an_unknown_property(self):
        card = make_card()
        card["cost_basis"] = 100.0
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01",
                                      "--card", str(self.card_file(card)))
        self.assertEqual(code, 1)
        self.assertIn("unexpected property 'cost_basis'", err)

    def test_write_refuses_to_overwrite_without_force(self):
        self.assertEqual(self.write_card("2026-12-05-NVDA-01")[0], 0)
        code, out, err = self.write_card("2026-12-05-NVDA-01")
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)
        self.assertIn("--force", err)

    def test_write_force_replaces_the_card(self):
        self.write_card("2026-12-05-NVDA-01")
        card = make_card(question="A second look at NVDA")
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01", "--force",
                                      "--card", str(self.card_file(card, "second.json")))
        self.assertEqual(code, 0)
        stored = json.loads((self.root / "runs" / "2026-12-05-NVDA-01.json").read_text())
        self.assertEqual(stored["question"], "A second look at NVDA")

    def test_write_notices_only_when_it_creates_the_directory(self):
        code, out, err = self.write_card("2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        self.assertIn("created", err)
        self.assertIn("disabled", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        code, out, err = self.write_card("2026-12-06-NVDA-02")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")

    def test_write_reads_the_card_from_stdin(self):
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01",
                                      stdin=json.dumps(make_card()))
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "runs" / "2026-12-05-NVDA-01.json").is_file())

    def test_write_refuses_a_run_id_mismatch(self):
        code, out, err = self.run_cli("write", "2026-12-06-NVDA-02",
                                      "--card", str(self.card_file(make_card())))
        self.assertEqual(code, 1)
        self.assertIn("run_id", err)

    def test_write_refuses_a_malformed_run_id(self):
        code, out, err = self.run_cli("write", "../escape",
                                      "--card", str(self.card_file(make_card())))
        self.assertEqual(code, 2)
        self.assertFalse(self.root.exists())

    def test_write_reports_unreadable_input_as_exit_2(self):
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01", "--card", "missing.json")
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err)

    def test_write_reports_malformed_json_as_exit_2(self):
        path = self.base / "broken.json"
        path.write_text("{not json", encoding="utf-8")
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01", "--card", str(path))
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)


class ValidateTest(LogTestCase):
    def test_validate_accepts_a_valid_card(self):
        code, out, err = self.run_cli("validate", str(self.card_file(make_card())))
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_validate_prints_one_error_per_line(self):
        card = make_card()
        card["mode"] = "swing"
        del card["triggers"]
        code, out, err = self.run_cli("validate", str(self.card_file(card)))
        self.assertEqual(code, 1)
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(any("$.mode" in line for line in lines))
        self.assertTrue(any("triggers" in line for line in lines))

    def test_validate_reports_a_missing_file_as_exit_2(self):
        code, out, err = self.run_cli("validate", str(self.base / "missing.json"))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")

    def test_validate_does_not_create_the_log(self):
        self.run_cli("validate", str(self.card_file(make_card())))
        self.assertFalse(self.root.exists())


class AppendTest(LogTestCase):
    def test_append_derives_a_schema_2_row(self):
        self.write_card("2026-12-05-NVDA-01")
        code, out, err = self.run_cli("append", "2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        rows = self.stored_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(json.loads(out), row)
        self.assertEqual(row["schema"], 2)
        self.assertEqual(row["id"], "2026-12-05-NVDA-01")
        self.assertEqual(row["logged_at"], "2026-12-05")
        self.assertEqual(row["ticker"], "NVDA")
        self.assertEqual(row["mode"], "full")
        self.assertEqual(row["horizon_days"], 180)
        self.assertEqual(row["review_due"], "2026-11-01")
        self.assertEqual(row["binding_constraint"], "CC-13")
        self.assertEqual(row["status"], "open")
        self.assertIsNone(row["outcome"])
        self.assertEqual(
            row["label"],
            {"stance": "hold", "conviction": "medium", "evidence": "partial",
             "contingency": "standing", "short": None},
        )
        self.assertEqual(row["outcome_by"],
                         {"stance": None, "conviction": None, "evidence": None,
                          "contingency": None})
        self.assertEqual(len(row["triggers"]), 2)

    def test_append_is_idempotent_per_run_id(self):
        self.write_card("2026-12-05-NVDA-01")
        self.assertEqual(self.run_cli("append", "2026-12-05-NVDA-01")[0], 0)
        code, out, err = self.run_cli("append", "2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        self.assertIn("already has a calibration row", err)
        self.assertEqual(len(self.stored_rows()), 1)

    def test_append_requires_a_written_card(self):
        code, out, err = self.run_cli("append", "2026-12-05-NVDA-01")
        self.assertEqual(code, 2)
        self.assertIn("does not exist", err)
        self.assertEqual(self.stored_rows(), [])

    def test_append_refuses_a_card_that_no_longer_matches_the_schema(self):
        self.write_card("2026-12-05-NVDA-01")
        path = self.root / "runs" / "2026-12-05-NVDA-01.json"
        stored = json.loads(path.read_text(encoding="utf-8"))
        del stored["label"]["review_due"]
        path.write_text(json.dumps(stored), encoding="utf-8")
        code, out, err = self.run_cli("append", "2026-12-05-NVDA-01")
        self.assertEqual(code, 1)
        self.assertIn("review_due", err)
        self.assertEqual(self.stored_rows(), [])


class CloseTest(LogTestCase):
    def setUp(self):
        super().setUp()
        self.write_card("2026-12-05-NVDA-01")
        self.run_cli("append", "2026-12-05-NVDA-01")

    def close(self, *args):
        return self.run_cli("close", "2026-12-05-NVDA-01", *args)

    def test_close_appends_a_reviewed_row(self):
        code, out, err = self.close("--outcome", "intact", "--closed-at", "2026-12-20")
        self.assertEqual(code, 0)
        rows = self.stored_rows()
        self.assertEqual(len(rows), 2)
        row = rows[1]
        self.assertEqual(row["status"], "reviewed")
        self.assertEqual(row["outcome"], "intact")
        self.assertEqual(row["outcome_by"]["stance"], "intact")
        self.assertEqual(row["closed_at"], "2026-12-20")
        self.assertEqual(row["label"], rows[0]["label"])

    def test_close_never_rewrites_an_earlier_row(self):
        before = (self.root / "calibration.jsonl").read_text(encoding="utf-8")
        self.close("--outcome", "triggered", "--closed-at", "2026-12-20")
        after = (self.root / "calibration.jsonl").read_text(encoding="utf-8")
        self.assertTrue(after.startswith(before))
        self.assertEqual(len(self.stored_rows()), 2)

    def test_close_records_the_outcome_by_dimensions(self):
        code, out, err = self.close(
            "--outcome", "intact",
            "--outcome-by", "evidence=complete,conviction=low",
            "--closed-at", "2026-12-20",
        )
        self.assertEqual(code, 0)
        row = self.stored_rows()[1]
        self.assertEqual(row["outcome_by"]["evidence"], "complete")
        self.assertEqual(row["outcome_by"]["conviction"], "low")

    def test_close_records_the_error_source_and_the_threshold(self):
        code, out, err = self.close(
            "--outcome", "intact",
            "--error-source", "timing",
            "--decay-action", "review overdue: conviction down one step",
            "--rule-change", "bind the time stop to a dated review point",
            "--excess-return", "4.5",
            "--threshold", "3.0",
            "--benchmark", "S&P 500",
            "--closed-at", "2026-12-20",
        )
        self.assertEqual(code, 0)
        row = self.stored_rows()[1]
        self.assertEqual(row["error_source"], "timing")
        self.assertEqual(row["decay_action"], "review overdue: conviction down one step")
        self.assertEqual(row["rule_change"], "bind the time stop to a dated review point")
        self.assertEqual(row["excess_return_pct"], 4.5)
        self.assertEqual(row["threshold_pct"], 3.0)
        self.assertEqual(row["benchmark"], "S&P 500")

    def test_close_rejects_an_outcome_the_stance_cannot_take(self):
        code, out, err = self.close("--outcome", "right")
        self.assertEqual(code, 1)
        self.assertIn("intact, triggered, unresolved", err)
        self.assertEqual(len(self.stored_rows()), 1)

    def test_close_rejects_an_unknown_error_source(self):
        code, out, err = self.close("--outcome", "intact", "--error-source", "vibes")
        self.assertEqual(code, 2)
        self.assertEqual(len(self.stored_rows()), 1)

    def test_there_are_thirteen_error_sources_and_execution_is_not_one(self):
        self.assertEqual(len(lens_log.ERROR_SOURCES), 13)
        self.assertNotIn("execution", lens_log.ERROR_SOURCES)
        code, out, err = self.close("--outcome", "intact", "--error-source", "execution")
        self.assertEqual(code, 2)
        self.assertEqual(len(self.stored_rows()), 1)

    def test_close_rejects_a_contingency_outcome_on_a_standing_label(self):
        code, out, err = self.close("--outcome", "intact", "--outcome-by", "contingency=event-held")
        self.assertEqual(code, 1)
        self.assertIn("event-dated", err)

    def test_close_rejects_an_outcome_by_stance_that_disagrees(self):
        code, out, err = self.close("--outcome", "intact", "--outcome-by", "stance=triggered")
        self.assertEqual(code, 1)
        self.assertIn("must match --outcome", err)

    def test_close_rejects_an_unknown_outcome_by_key(self):
        code, out, err = self.close("--outcome", "intact", "--outcome-by", "mood=good")
        self.assertEqual(code, 2)
        self.assertIn("--outcome-by key", err)

    def test_close_is_idempotent_for_an_identical_row(self):
        self.close("--outcome", "intact", "--closed-at", "2026-12-20")
        code, out, err = self.close("--outcome", "intact", "--closed-at", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertIn("already closed", err)
        self.assertEqual(len(self.stored_rows()), 2)

    def test_close_accepts_a_correction_as_a_new_row(self):
        self.close("--outcome", "intact", "--closed-at", "2026-12-20")
        code, out, err = self.close("--outcome", "triggered", "--closed-at", "2026-12-21")
        self.assertEqual(code, 0)
        self.assertEqual(len(self.stored_rows()), 3)
        self.assertEqual(self.stored_rows()[-1]["outcome"], "triggered")

    def test_close_requires_a_written_card(self):
        code, out, err = self.run_cli("close", "2026-12-06-NVDA-02", "--outcome", "intact")
        self.assertEqual(code, 2)


class DueTest(LogTestCase):
    def test_due_lists_an_open_run_past_its_review_date(self):
        self.write_card("2026-12-05-NVDA-01")
        code, out, err = self.run_cli("due", "--as-of", "2026-12-05")
        self.assertEqual(code, 0)
        self.assertIn("2026-12-05-NVDA-01", out)
        self.assertIn("2026-11-01", out)
        self.assertIn("| 34 |", out)

    def test_due_excludes_a_run_that_is_not_due_yet(self):
        self.write_card("2026-12-05-NVDA-01")
        code, out, err = self.run_cli("due", "--as-of", "2026-10-01")
        self.assertEqual(code, 0)
        self.assertIn("No runs are due for review as of 2026-10-01.", out)

    def test_due_excludes_a_closed_run(self):
        self.write_card("2026-12-05-NVDA-01")
        self.run_cli("close", "2026-12-05-NVDA-01", "--outcome", "intact")
        code, out, err = self.run_cli("due", "--as-of", "2026-12-05")
        self.assertEqual(code, 0)
        self.assertIn("No runs are due", out)

    def test_due_filters_by_ticker(self):
        self.write_card("2026-12-05-NVDA-01")
        other = make_card(run_id="2026-12-05-AAPL-01", ticker="AAPL")
        self.run_cli("write", "2026-12-05-AAPL-01", "--card", str(self.card_file(other, "aapl.json")))
        code, out, err = self.run_cli("due", "--as-of", "2026-12-05", "--ticker", "aapl")
        self.assertEqual(code, 0)
        self.assertIn("2026-12-05-AAPL-01", out)
        self.assertNotIn("NVDA", out)

    def test_due_marks_a_run_past_its_horizon_as_expired(self):
        card = make_card()
        card["label"]["horizon_days"] = 30
        self.run_cli("write", "2026-12-05-NVDA-01", "--card", str(self.card_file(card)))
        code, out, err = self.run_cli("due", "--as-of", "2027-01-31")
        self.assertEqual(code, 0)
        self.assertIn("expired", out)

    def test_due_reports_nothing_when_the_log_is_absent(self):
        code, out, err = self.run_cli("due", "--as-of", "2026-12-05")
        self.assertEqual(code, 0)
        self.assertIn("No runs are due for review as of 2026-12-05.", out)

    def test_due_defaults_to_today(self):
        card = make_card()
        card["label"]["review_due"] = "2000-01-01"
        self.run_cli("write", "2026-12-05-NVDA-01", "--card", str(self.card_file(card)))
        code, out, err = self.run_cli("due")
        self.assertEqual(code, 0)
        self.assertIn("2000-01-01", out)


class ReportTest(LogTestCase):
    def test_empty_quarter_prints_one_line(self):
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertEqual(out, "No calibration rows for 2026Q4.\n")

    def test_empty_quarter_after_other_quarters(self):
        self.seed_rows([make_row("2026-11-02-NVDA-01")])
        code, out, err = self.run_cli("report", "--quarter", "2026Q1")
        self.assertEqual(code, 0)
        self.assertEqual(out, "No calibration rows for 2026Q1.\n")

    def test_a_malformed_quarter_is_a_usage_error(self):
        code, out, err = self.run_cli("report", "--quarter", "2026-Q4")
        self.assertEqual(code, 2)
        self.assertIn("2026Q4", err)

    def test_hit_rate_by_stance(self):
        rows = [
            make_row("r1", outcome="right"),
            make_row("r2", outcome="right"),
            make_row("r3", outcome="right"),
            make_row("r4", outcome="right"),
            make_row("r5", outcome="wrong"),
            make_row("r6", outcome="no_move"),
            make_row("r7", outcome="not_observable"),
        ]
        self.seed_rows(rows)
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| add-candidate | 7 | 4 | 1 | 0 | 1 | 1 | 0 | 66.7% |", out)

    def test_a_small_group_reports_counts_not_a_rate(self):
        self.seed_rows([make_row("r1", outcome="right"), make_row("r2", outcome="wrong")])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| add-candidate | 2 | 1 | 1 | 0 | 0 | 0 | 0 | — |", out)

    def test_hold_is_reported_as_a_process_outcome(self):
        hold = make_row(
            "h1",
            label={"stance": "hold", "conviction": "medium", "evidence": "partial",
                   "contingency": "standing", "short": None},
            outcome="intact",
            outcome_by={"stance": "intact", "conviction": "medium", "evidence": "partial",
                        "contingency": None},
        )
        self.seed_rows([hold])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("## Hold Process Outcomes", out)
        self.assertIn("| intact | 1 |", out)
        self.assertIn("| hold | 1 | 0 | 0 | 0 | 0 | 0 | 1 | — |", out)

    def _ladder(self, rights):
        rows = []
        for level, count in zip(("high", "medium", "low"), rights):
            for index in range(5):
                outcome = "right" if index < count else "wrong"
                rows.append(make_row(
                    f"{level}-{index}",
                    label={"stance": "add-candidate", "conviction": level,
                           "evidence": "complete", "contingency": "standing", "short": None},
                    outcome=outcome,
                    outcome_by={"stance": outcome, "conviction": level,
                                "evidence": "complete", "contingency": None},
                ))
        return rows

    def test_a_monotone_conviction_ladder_is_reported(self):
        self.seed_rows(self._ladder((5, 3, 1)))
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("Monotone (high >= medium >= low): **yes**", out)

    def test_a_non_monotone_conviction_ladder_is_reported(self):
        self.seed_rows(self._ladder((1, 3, 5)))
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("Monotone (high >= medium >= low): **no**", out)

    def test_the_conviction_check_is_not_testable_on_small_counts(self):
        self.seed_rows([make_row("r1", outcome="right")])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("not testable", out)

    def test_gap_closure_rate(self):
        gap = {
            "stance": "hold", "conviction": "low", "evidence": "gap",
            "contingency": "standing", "short": None,
        }
        rows = [
            make_row("g1", label=gap, outcome="intact", closed_at="2026-12-01",
                     outcome_by={"stance": "intact", "conviction": "low",
                                 "evidence": "complete", "contingency": None}),
            make_row("g2", label=gap, outcome="intact", closed_at="2026-12-11",
                     outcome_by={"stance": "intact", "conviction": "low",
                                 "evidence": "complete", "contingency": None}),
            make_row("g3", label=gap, outcome="unresolved", closed_at="2026-12-21",
                     outcome_by={"stance": "unresolved", "conviction": "low",
                                 "evidence": "gap", "contingency": None}),
        ]
        self.seed_rows(rows)
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("Gap closure: 2 of 3 reviewed run(s) logged with evidence `gap` "
                      "reached `complete`.", out)
        self.assertIn("Median 34 day(s)", out)

    def test_contingency_outcomes(self):
        dated = {
            "stance": "hold", "conviction": "medium", "evidence": "partial",
            "contingency": "event-dated", "short": None,
        }
        rows = [
            make_row("e1", label=dated, outcome="intact",
                     outcome_by={"stance": "intact", "conviction": "medium",
                                 "evidence": "partial", "contingency": "event-held"}),
            make_row("e2", label=dated, outcome="triggered",
                     outcome_by={"stance": "triggered", "conviction": "medium",
                                 "evidence": "partial", "contingency": "event-moved"}),
            make_row("e3", label=dated, outcome="unresolved",
                     outcome_by={"stance": "unresolved", "conviction": "low",
                                 "evidence": "gap", "contingency": "event-missed"}),
        ]
        self.seed_rows(rows)
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| event-held | 1 |", out)
        self.assertIn("| event-moved | 1 |", out)
        self.assertIn("| event-missed | 1 |", out)

    def test_error_attribution_and_decay_counts(self):
        rows = [
            make_row("r1", error_source="timing", decay_action="review overdue"),
            make_row("r2", error_source="timing", decay_action="review overdue"),
            make_row("r3", error_source="data-quality", decay_action="gap not closed"),
            make_row("r4"),
        ]
        self.seed_rows(rows)
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| timing | 2 |", out)
        self.assertIn("| data-quality | 1 |", out)
        self.assertIn("| review overdue | 2 |", out)
        self.assertIn("1 run(s) with an outcome carry no error source.", out)

    def test_a_rule_change_needs_three_runs_to_become_a_proposal(self):
        change = "cap conviction when T2 is Partial"
        rows = [make_row(f"r{index}", rule_change=change) for index in range(3)]
        rows.append(make_row("r9", rule_change="add a red flag for refinancing"))
        self.seed_rows(rows)
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn(f"| {change} | 3 | proposal |", out)
        self.assertIn("| add a red flag for refinancing | 1 | watch item |", out)

    def test_the_latest_row_per_run_is_the_state(self):
        self.seed_rows([
            make_row("r1", status="open", outcome=None),
            make_row("r1", outcome="wrong"),
        ])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("1 run(s): 1 with an outcome, 0 still open.", out)
        self.assertIn("| add-candidate | 1 | 0 | 1 | 0 | 0 | 0 | 0 | — |", out)

    def test_a_malformed_row_is_unreadable_input(self):
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "calibration.jsonl").write_text("{oops\n", encoding="utf-8")
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 2)
        self.assertIn("calibration.jsonl:1", err)


class Schema1Test(LogTestCase):
    def test_a_schema_1_row_is_read_through_the_migration(self):
        row = {
            "schema": 1,
            "id": "2026-08-16-NVDA",
            "logged_at": "2026-10-16",
            "scope": "company",
            "ticker": "NVDA",
            "skill": "equity-research",
            "label": "high-priority watch",
            "score": 14,
            "score_max": 18,
            "confidence": "Medium",
            "binding_constraint": "earnings quality",
            "key_assumption": "data-center growth above 30% through FY27",
            "invalidation": "two quarters of declining data-center revenue",
            "red_flags": ["governance"],
            "review_due": "2026-11-16",
            "status": "reviewed",
            "outcome": "right",
            "error_source": "timing",
            "horizon_days": 90,
            "realized_return_pct": 12.0,
            "benchmark_return_pct": 4.0,
            "decay_action": None,
            "rule_change": None,
        }
        normalized = lens_log.normalize_row(row)
        self.assertEqual(normalized["label"]["stance"], "add-candidate")
        self.assertEqual(normalized["label"]["conviction"], "high")
        self.assertEqual(normalized["label_raw"], "high-priority watch")
        self.assertEqual(normalized["outcome_by"], {})
        self.assertEqual(normalized["score"], 14)

        self.seed_rows([row])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("1 row(s) read from schema 1.", out)
        self.assertIn("| add-candidate | 1 | 1 | 0 | 0 | 0 | 0 | 0 | — |", out)
        self.assertIn("| timing | 1 |", out)

    def test_every_retired_label_maps(self):
        vocabulary = json.loads(
            (ROOT / "references" / "label-vocabulary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sorted(lens_log.LABEL_MIGRATION), sorted(vocabulary["retired_labels"]))
        for retired, mapped in lens_log.LABEL_MIGRATION.items():
            self.assertEqual(len(mapped), len(lens_log.LABEL_KEYS), retired)
            for value in mapped:
                self.assertTrue(value is None or isinstance(value, str), retired)

    def test_an_any_stance_label_keeps_the_stance_unknown(self):
        for retired in ("monitor closely", "evidence-gap"):
            normalized = lens_log.normalize_row({"label": retired})
            self.assertIsNone(normalized["label"]["stance"], retired)
            self.assertEqual(normalized["label"]["conviction"], "low", retired)
        self.assertEqual(
            lens_log.normalize_row({"label": "evidence-gap"})["label"]["evidence"], "gap"
        )

    def test_a_row_whose_retired_label_fixed_no_stance_is_unmapped_in_the_report(self):
        row = {"schema": 1, "id": "2026-10-01-NVDA", "logged_at": "2026-10-16",
               "label": "monitor closely", "status": "reviewed", "outcome": "right"}
        self.seed_rows([row])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| unmapped | 1 | 1 | 0 | 0 | 0 | 0 | 0 | — |", out)

    def test_an_unmappable_label_is_kept_as_the_raw_string(self):
        row = {"schema": 1, "id": "x", "logged_at": "2026-11-02", "label": "watch closely",
               "status": "reviewed", "outcome": "right"}
        normalized = lens_log.normalize_row(row)
        self.assertIsNone(normalized["label"])
        self.assertEqual(normalized["label_raw"], "watch closely")
        self.seed_rows([row])
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0)
        self.assertIn("| unmapped | 1 |", out)


class RenderTest(LogTestCase):
    def test_render_prints_the_label_line_and_the_layers(self):
        self.write_card("2026-12-05-NVDA-01")
        code, out, err = self.run_cli("render", "2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        self.assertIn("# 2026-12-05-NVDA-01", out)
        self.assertIn("Is NVDA still a hold at this price?", out)
        self.assertIn("hold · conviction medium · evidence partial · standing", out)
        self.assertIn("| horizon 180d | review 2026-11-01 | binding constraint: CC-13", out)
        self.assertIn("| regime | complete | neutral |", out)
        self.assertIn("| Top-three weight (%) | 31.5 |", out)
        self.assertIn("## What Would Change The View", out)
        self.assertIn("## Evidence Sources", out)
        self.assertIn("## Data Freshness", out)
        self.assertIn("| Revenue | 35000 | USD m | FY26Q3 |", out)

    def test_render_escapes_a_pipe_in_a_cell(self):
        card = make_card()
        card["triggers"][0]["metric"] = "revenue | margin"
        self.write_card("2026-12-05-NVDA-01", card=card)
        code, out, err = self.run_cli("render", "2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        self.assertIn("| revenue \\| margin |", out)

    def test_render_reports_a_missing_card_as_exit_2(self):
        code, out, err = self.run_cli("render", "2026-12-05-NVDA-01")
        self.assertEqual(code, 2)
        self.assertIn("does not exist", err)


class DisabledTest(LogTestCase):
    def setUp(self):
        super().setUp()
        self.root.mkdir(parents=True)
        (self.root / "disabled").write_text("", encoding="utf-8")
        self.card = self.card_file(make_card())

    def test_the_disabled_switch_skips_write_append_and_close(self):
        code, out, err = self.run_cli("write", "2026-12-05-NVDA-01", "--card", str(self.card))
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertIn("disabled", err)
        self.assertFalse((self.root / "runs").exists())

        code, out, err = self.run_cli("append", "2026-12-05-NVDA-01")
        self.assertEqual(code, 0)
        self.assertEqual(len(err.strip().splitlines()), 1)

        code, out, err = self.run_cli("close", "2026-12-05-NVDA-01", "--outcome", "intact")
        self.assertEqual(code, 0)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertFalse((self.root / "calibration.jsonl").exists())

    def test_read_only_subcommands_still_work_while_disabled(self):
        self.assertEqual(self.run_cli("validate", str(self.card))[0], 0)
        self.assertEqual(self.run_cli("due")[0], 0)
        self.assertEqual(self.run_cli("report", "--quarter", "2026Q4")[0], 0)


class CommandLineTest(LogTestCase):
    def run_process(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "lens_log.py"), "--root", str(self.root), *args],
            capture_output=True,
            text=True,
        )

    def test_exit_codes_from_the_command_line(self):
        card = self.card_file(make_card())
        broken = self.card_file(make_card(mode="swing"), "broken.json")
        self.assertEqual(self.run_process("validate", str(card)).returncode, 0)
        result = self.run_process("validate", str(broken))
        self.assertEqual(result.returncode, 1)
        self.assertIn("$.mode", result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.run_process("validate", "missing.json").returncode, 2)
        self.assertEqual(self.run_process("report").returncode, 2)

    def test_the_root_option_keeps_the_repository_untouched(self):
        result = self.run_process("init")
        self.assertEqual(result.returncode, 0)
        self.assertTrue((self.root / "README.md").is_file())
        self.assertFalse((ROOT / "research-log").exists() and not self.repo_log_existed)

    def test_the_default_root_is_the_working_directory(self):
        self.assertEqual(lens_log.default_root(), Path.cwd() / "research-log")

    def test_the_environment_overrides_the_default_root(self):
        with mock.patch.dict(os.environ, {"LENS_LOG_DIR": str(self.base / "elsewhere")}):
            self.assertEqual(lens_log.default_root(), self.base / "elsewhere")


class ExampleCalibrationTest(LogTestCase):
    """The chain case's two rows and its report sample are the tool's output."""

    ROWS = ROOT / "examples" / "data" / "chain-nvda-calibration.jsonl"
    CARD = ROOT / "examples" / "data" / "chain-nvda-state.json"
    SAMPLE = ROOT / "docs" / "calibration-report-sample.md"

    def test_the_open_row_is_derived_from_the_tracked_card(self):
        rows = lens_log.read_raw_rows(self.ROWS)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(lens_log._row_errors(row), [])
        card = json.loads(self.CARD.read_text(encoding="utf-8"))
        self.assertEqual(rows[0], lens_log.derive_row(card, card["run_id"]))
        self.assertEqual(rows[1]["id"], card["run_id"])
        self.assertEqual(rows[1]["status"], "reviewed")
        self.assertIn(rows[1]["outcome"], lens_log.HOLD_OUTCOMES)

    def test_the_report_sample_is_the_report_for_the_logged_quarter(self):
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "calibration.jsonl").write_text(
            self.ROWS.read_text(encoding="utf-8"), encoding="utf-8"
        )
        code, out, err = self.run_cli("report", "--quarter", "2026Q3")
        self.assertEqual(code, 0, err)
        self.assertEqual(out, self.SAMPLE.read_text(encoding="utf-8"))

    def test_the_review_quarter_has_no_rows(self):
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "calibration.jsonl").write_text(
            self.ROWS.read_text(encoding="utf-8"), encoding="utf-8"
        )
        code, out, err = self.run_cli("report", "--quarter", "2026Q4")
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "No calibration rows for 2026Q4.\n")


if __name__ == "__main__":
    unittest.main()
