#!/usr/bin/env python3
"""Tests for scripts/lens_data.py. Standard library only, no network.

Every in-process test passes a fake opener, so no request leaves the machine. The
command-line tests run the script as a subprocess on paths that refuse before any
request, or with `--offline`, and carry a dead proxy so a stray connection fails.
"""

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import lens_data as ld  # noqa: E402

MOMENT = datetime(2026, 12, 6, 9, 30, 0, tzinfo=timezone.utc)
CONTACT = "research-desk@example.org"


def response(status, body=b"", content_type="application/json", headers=None):
    merged = {"content-type": content_type}
    merged.update(headers or {})
    return ld.Response(status, merged, body, False)


class FakeOpener:
    """Answers from a list of replies; the last reply repeats once the list runs out."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, url, headers, timeout, max_bytes):
        self.calls.append({"url": url, "headers": dict(headers), "timeout": timeout, "max_bytes": max_bytes})
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class LensDataCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.snapshots = self.root / "snapshots"
        self.registry = ld.load_registry(ld.REGISTRY_PATH)
        self.clock = FakeClock()
        self.limiter = ld.RateLimiter(clock=self.clock, sleeper=self.clock.sleep)
        self.environ = {ld.CONTACT_ENV: CONTACT}

    def fetch(self, feed_id, opener, **options):
        args = ld.build_parser().parse_args(
            ["fetch", feed_id] + [f"--param={key}={value}" for key, value in options.pop("params", {}).items()]
            + (["--as-of", options.pop("as_of")] if "as_of" in options else [])
            + (["--allow-disabled"] if options.pop("allow_disabled", False) else [])
        )
        self.assertEqual(options, {})
        with contextlib.redirect_stderr(io.StringIO()):
            return ld.command_fetch(
                args,
                registry=self.registry,
                snapshot_root=self.snapshots,
                environ=self.environ,
                opener=opener,
                limiter=self.limiter,
                sleeper=self.clock.sleep,
                now=lambda: MOMENT,
            )

    def health(self, opener, *extra):
        args = ld.build_parser().parse_args(["health", *extra])
        with contextlib.redirect_stderr(io.StringIO()):
            return ld.command_health(
                args,
                registry=self.registry,
                registry_path=self.root / "feeds.json",
                catalogue_path=self.root / "market-data-feeds.md",
                health_path=self.root / "data" / "feeds-health.json",
                environ=self.environ,
                opener=opener,
                limiter=self.limiter,
                sleeper=self.clock.sleep,
                now=lambda: MOMENT,
            )


class FeedsTests(LensDataCase):
    def test_lists_every_feed(self):
        args = ld.build_parser().parse_args(["feeds"])
        payload, code = ld.command_feeds(args, registry=self.registry)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(payload["count"], len(self.registry["feeds"]))

    def test_filters_by_market_and_status(self):
        # The filter is exercised on stated rows, not on whatever status the registry carries today.
        ld.feeds_by_id(self.registry)["sec-companyfacts"]["status"] = "candidate"
        args = ld.build_parser().parse_args(["feeds", "--market", "us", "--status", "candidate"])
        payload, _ = ld.command_feeds(args, registry=self.registry)
        ids = {feed["feed_id"] for feed in payload["feeds"]}
        self.assertIn("sec-companyfacts", ids)
        self.assertNotIn("hkma-api", ids)
        self.assertTrue(all(feed["market"] == "us" and feed["status"] == "candidate" for feed in payload["feeds"]))

    def test_an_unknown_filter_is_a_usage_error(self):
        args = ld.build_parser().parse_args(["feeds", "--market", "eu"])
        with self.assertRaises(ld.UsageError):
            ld.command_feeds(args, registry=self.registry)


class EnvelopeTests(LensDataCase):
    def test_a_successful_fetch_writes_the_snapshot_and_the_envelope(self):
        body = json.dumps({"data": [{"date": "2026-12-04", "close": 1.0}, {"date": "2026-12-05", "close": 2.0}]}).encode()
        opener = FakeOpener(response(200, body))
        envelope, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "ok")
        self.assertEqual(envelope["feed_id"], "cboe-vix-history")
        self.assertEqual(envelope["fetched_at"], "2026-12-06T09:30:00+00:00")
        self.assertEqual(envelope["as_of"], "2026-12-05")
        self.assertEqual(envelope["periods"], 2)
        self.assertEqual(envelope["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(envelope["licence"], "CBOE terms")
        self.assertEqual(envelope["source"]["host"], "cdn.cboe.com")
        self.assertEqual(envelope["source"]["tier"], "Tier 2")
        self.assertEqual(envelope["error"], None)
        self.assertEqual(envelope["missing"], [])
        self.assertEqual(envelope["not_retrieved"], [])
        self.assertEqual(envelope["retrieval"], "network")
        self.assertIsNone(envelope["freshness"])
        snapshot = Path(envelope["snapshot"])
        self.assertEqual(snapshot.read_bytes(), body)
        self.assertTrue(ld.sidecar_path(snapshot).is_file())
        self.assertEqual(len(opener.calls), 1)

    def test_the_as_of_argument_overrides_the_payload_time(self):
        opener = FakeOpener(response(200, b'{"data": [{"date": "2026-12-05"}]}'))
        envelope, _ = self.fetch("cboe-vix-history", opener, as_of="2026-12-04")
        self.assertEqual(envelope["as_of"], "2026-12-04")

    def test_a_csv_payload_counts_rows_and_reads_the_market_time(self):
        body = b"observation_date,DGS10\n2026-12-03,4.10\n2026-12-04,4.12\n2026-12-05,4.15\n"
        envelope, code = self.fetch("fred-series", FakeOpener(response(200, body, "text/csv")), params={"series": "DGS10"})
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["periods"], 3)
        self.assertEqual(envelope["as_of"], "2026-12-05")

    def test_a_us_date_csv_reads_the_latest_date_and_not_the_largest_string(self):
        body = b"DATE,OPEN,HIGH,LOW,CLOSE\n12/31/2025,1,1,1,1\n01/02/2026,1,1,1,1\n12/04/2026,1,1,1,1\n"
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, body, "text/csv")))
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["periods"], 3)
        self.assertEqual(envelope["as_of"], "2026-12-04")

    def test_a_day_first_csv_is_read_when_the_month_first_reading_fails(self):
        body = b"date,value\n31/12/2025,1\n04/12/2026,2\n"
        envelope, code = self.fetch("fred-series", FakeOpener(response(200, body, "text/csv")), params={"series": "DGS10"})
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["as_of"], "2026-12-04")

    def test_an_iso_timestamp_is_returned_unchanged(self):
        self.assertEqual(ld.latest_market_time(["2026-12-05T16:00:00Z", "2026-12-04T16:00:00Z"]), "2026-12-05T16:00:00Z")
        self.assertEqual(ld.latest_market_time(["2026-12-04", "2026-12-05"]), "2026-12-05")
        self.assertIsNone(ld.latest_market_time([]))
        self.assertEqual(ld.latest_market_time(["Q4 2026", "Q1 2026"]), "Q4 2026")

    def test_an_xbrl_fact_set_counts_distinct_period_ends(self):
        body = json.dumps(
            {
                "units": {
                    "USD": [
                        {"end": "2026-09-30", "val": 1, "filed": "2026-10-30"},
                        {"end": "2026-09-30", "val": 2, "filed": "2026-11-10"},
                        {"end": "2026-06-30", "val": 3, "filed": "2026-07-30"},
                    ]
                }
            }
        ).encode()
        envelope, code = self.fetch(
            "sec-companyconcept",
            FakeOpener(response(200, body)),
            params={"cik": "320193", "taxonomy": "us-gaap", "tag": "Assets"},
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["periods"], 2)
        self.assertEqual(envelope["as_of"], "2026-09-30")
        self.assertIn("CIK0000320193", envelope["url"])

    def test_an_empty_payload_is_empty_and_not_zero(self):
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, b"[]")))
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "empty")
        self.assertEqual(envelope["periods"], 0)
        self.assertEqual(envelope["freshness"], "Unavailable")
        self.assertIsNone(envelope["error"])

    def test_a_204_is_empty(self):
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(204, b"", "")))
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "empty")

    def test_an_error_inside_a_200_is_unrecognized(self):
        body = json.dumps({"success": False, "message": "报表配置不存在"}).encode()
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, body)))
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertIn("报表配置不存在", envelope["error"])
        self.assertEqual(envelope["freshness"], "Unavailable")

    def test_an_error_inside_a_header_is_unrecognized(self):
        body = json.dumps({"header": {"success": False, "err_code": "1001", "err_msg": "bad request"}, "result": {}}).encode()
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, body)))
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertIn("bad request", envelope["error"])

    def test_an_html_response_is_unrecognized(self):
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, b"<html>error</html>", "text/html")))
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertIn("text/html", envelope["error"])

    def test_a_ragged_csv_is_unrecognized(self):
        body = b"date,value\n2026-12-04,1.0\n2026-12-05\n"
        envelope, code = self.fetch("fred-series", FakeOpener(response(200, body, "text/csv")), params={"series": "DGS10"})
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertIn("row 3", envelope["error"])

    def test_a_payload_without_a_market_time_is_undated(self):
        envelope, code = self.fetch("cboe-vix-history", FakeOpener(response(200, b'{"value": 1}')))
        self.assertEqual(code, ld.EXIT_OK)
        self.assertIsNone(envelope["as_of"])
        self.assertEqual(envelope["freshness"], "Undated")

    def test_a_failed_fetch_writes_an_envelope_with_the_error(self):
        opener = FakeOpener(ld.TransportError("ConnectionResetError: connection reset"))
        envelope, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_FETCH_FAILED)
        self.assertEqual(envelope["state"], "failed")
        self.assertIn("after 3 attempts", envelope["error"])
        self.assertEqual(envelope["not_retrieved"][0]["reason"], "host still down after bounded retries")
        self.assertEqual(envelope["freshness"], "Unavailable")
        self.assertEqual(len(opener.calls), 3)
        self.assertEqual(self.clock.sleeps, [0.5, 1.0])
        self.assertFalse(self.snapshots.exists())

    def test_a_non_transient_status_is_not_retried(self):
        opener = FakeOpener(response(403, b"forbidden", "text/plain"))
        envelope, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_FETCH_FAILED)
        self.assertIn("HTTP 403", envelope["error"])
        self.assertEqual(len(opener.calls), 1)
        self.assertEqual(self.clock.sleeps, [])

    def test_an_oversized_payload_fails_without_writing(self):
        opener = FakeOpener(ld.Response(200, {"content-type": "application/json"}, b"{}", True))
        args = ld.build_parser().parse_args(["fetch", "cboe-vix-history", "--max-bytes", "10"])
        envelope, code = ld.command_fetch(
            args,
            registry=self.registry,
            snapshot_root=self.snapshots,
            environ=self.environ,
            opener=opener,
            limiter=self.limiter,
            sleeper=self.clock.sleep,
            now=lambda: MOMENT,
        )
        self.assertEqual(code, ld.EXIT_FETCH_FAILED)
        self.assertIn("max-bytes", envelope["error"])
        self.assertFalse(self.snapshots.exists())


class RetryTests(LensDataCase):
    def test_a_transient_status_is_retried_then_succeeds(self):
        opener = FakeOpener(response(429, b"slow down", "text/plain"), response(200, b"[]"))
        envelope, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(len(opener.calls), 2)
        self.assertEqual(self.clock.sleeps, [0.5])
        self.assertEqual(envelope["state"], "empty")

    def test_retry_after_is_honoured(self):
        opener = FakeOpener(
            response(503, b"", "text/plain", {"retry-after": "2"}),
            response(200, b"[]"),
        )
        _, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(self.clock.sleeps, [2.0])

    def test_a_transient_status_is_retried_at_most_three_times(self):
        opener = FakeOpener(response(500, b"server error", "text/plain"))
        envelope, code = self.fetch("cboe-vix-history", opener)
        self.assertEqual(code, ld.EXIT_FETCH_FAILED)
        self.assertEqual(len(opener.calls), 3)
        self.assertEqual(envelope["error"], "HTTP 500 after 3 attempts")


class NotFoundTests(LensDataCase):
    def test_a_404_on_an_identifier_is_unrecognized(self):
        envelope, code = self.fetch("fred-series", FakeOpener(response(404, b"not found", "text/plain")), params={"series": "ZZZ"})
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertEqual(envelope["missing"], ["series=ZZZ"])
        self.assertIsNone(envelope["snapshot"])

    def test_a_404_on_a_tag_runs_the_control_and_is_absent(self):
        opener = FakeOpener(response(404, b"{}", "text/plain"), response(200, b'{"cik": "320193"}'))
        envelope, code = self.fetch(
            "sec-companyconcept", opener, params={"cik": "320193", "taxonomy": "us-gaap", "tag": "MadeUpTag"}
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "absent")
        self.assertEqual(envelope["not_retrieved"][0]["field"], "us-gaap:MadeUpTag")
        self.assertIn("filing text", envelope["pointer"])
        self.assertEqual(len(opener.calls), 2)
        self.assertIn("/submissions/CIK0000320193.json", opener.calls[1]["url"])

    def test_a_404_on_a_tag_whose_filer_does_not_resolve_is_unrecognized(self):
        opener = FakeOpener(response(404, b"{}", "text/plain"), response(404, b"{}", "text/plain"))
        envelope, code = self.fetch(
            "sec-companyconcept", opener, params={"cik": "9999999999", "taxonomy": "us-gaap", "tag": "Assets"}
        )
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["missing"], ["cik=9999999999"])

    def test_a_404_on_a_record_is_absent(self):
        envelope, code = self.fetch(
            "sec-frames",
            FakeOpener(response(404, b"{}", "text/plain")),
            params={"taxonomy": "us-gaap", "tag": "Assets", "unit": "USD", "period": "CY2099Q4I"},
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "absent")
        self.assertIn("not published by this source", envelope["not_retrieved"][0]["reason"])


class PolicyTests(LensDataCase):
    def setUp(self):
        super().setUp()
        # The registry keeps vendor endpoints as a host and path; a local run registers the
        # full URL before enabling one.
        ld.feeds_by_id(self.registry)["vendor-tencent-quote"]["endpoint"] = "https://qt.gtimg.cn/q={symbols}"

    def test_a_disabled_feed_is_refused_before_any_request(self):
        opener = FakeOpener(response(200, b"[]"))
        with self.assertRaises(ld.RefusedError) as caught:
            self.fetch("vendor-tencent-quote", opener, params={"symbols": "sh600519"})
        self.assertEqual(caught.exception.exit_code, ld.EXIT_REFUSED)
        self.assertEqual(opener.calls, [])

    def test_a_disabled_feed_with_an_unknown_licence_stays_off(self):
        opener = FakeOpener(response(200, b"[]"))
        with self.assertRaises(ld.RefusedError):
            self.fetch("cninfo-announcements", opener, allow_disabled=True)
        self.assertEqual(opener.calls, [])

    def test_a_disabled_vendor_feed_can_be_enabled_for_a_local_snapshot(self):
        opener = FakeOpener(response(200, b"[]"))
        envelope, code = self.fetch("vendor-tencent-quote", opener, params={"symbols": "sh600519"}, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(len(opener.calls), 1)
        self.assertEqual(envelope["state"], "empty")

    def test_a_manual_feed_is_refused(self):
        opener = FakeOpener(response(200, b"[]"))
        with self.assertRaises(ld.RefusedError):
            self.fetch("hkex-buyback", opener)
        self.assertEqual(opener.calls, [])

    def test_an_endpoint_that_is_not_a_url_is_refused(self):
        opener = FakeOpener(response(200, b"[]"))
        with self.assertRaises(ld.RefusedError):
            self.fetch("sec-fulltext", opener)
        self.assertEqual(opener.calls, [])

    def test_a_missing_contact_refuses_a_sec_request(self):
        self.environ = {}
        opener = FakeOpener(response(200, b"{}"))
        with self.assertRaises(ld.UsageError) as caught:
            self.fetch("sec-companyfacts", opener, params={"cik": "320193"})
        self.assertEqual(caught.exception.exit_code, ld.EXIT_USAGE)
        self.assertIn(ld.CONTACT_ENV, str(caught.exception))
        self.assertEqual(opener.calls, [])

    def test_the_contact_goes_in_the_user_agent_and_into_no_file(self):
        body = b'{"facts": {}}'
        opener = FakeOpener(response(200, body))
        envelope, _ = self.fetch("sec-companyfacts", opener, params={"cik": "320193"})
        self.assertIn(CONTACT, opener.calls[0]["headers"]["User-Agent"])
        snapshot = Path(envelope["snapshot"])
        self.assertNotIn(CONTACT, json.dumps(envelope))
        self.assertNotIn(CONTACT, ld.sidecar_path(snapshot).read_text(encoding="utf-8"))
        self.assertNotIn(CONTACT, snapshot.read_text(encoding="utf-8"))

    def test_a_feed_that_needs_a_key_is_refused_without_one(self):
        feed = dict(ld.feeds_by_id(self.registry)["price-*"])
        feed["feed_id"] = "price-example"
        feed["endpoint"] = "https://example.test/prices/{symbol}"
        feed["status"] = "candidate"
        self.registry["feeds"].append(feed)
        opener = FakeOpener(response(200, b"[]"))
        with self.assertRaises(ld.UsageError) as caught:
            self.fetch("price-example", opener, params={"symbol": "XYZ"})
        self.assertIn("LENS_API_KEY_PRICE_EXAMPLE", str(caught.exception))
        self.assertEqual(opener.calls, [])
        self.environ["LENS_API_KEY_PRICE_EXAMPLE"] = "secret-value"
        envelope, code = self.fetch("price-example", opener, params={"symbol": "XYZ"})
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(opener.calls[0]["headers"]["Authorization"], "Bearer secret-value")
        self.assertNotIn("secret-value", json.dumps(envelope))

    def test_an_unknown_feed_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.fetch("no-such-feed", FakeOpener(response(200, b"[]")))

    def test_a_missing_param_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.fetch("sec-companyfacts", FakeOpener(response(200, b"{}")))

    def test_a_malformed_param_is_a_usage_error(self):
        args = ld.build_parser().parse_args(["fetch", "sec-companyfacts", "--param", "cik"])
        with self.assertRaises(ld.UsageError):
            ld.command_fetch(args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener())

    def test_a_bad_as_of_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.fetch("cboe-vix-history", FakeOpener(response(200, b"[]")), as_of="06/12/2026")


class RateLimitTests(LensDataCase):
    def test_the_registry_rate_limit_becomes_an_interval(self):
        self.assertAlmostEqual(ld.min_interval("10 req/s"), 0.1)
        self.assertAlmostEqual(ld.min_interval("60 req/min"), 1.0)
        self.assertEqual(ld.min_interval("unknown"), ld.DEFAULT_INTERVAL)
        self.assertEqual(ld.min_interval("unknown; one file per year"), ld.DEFAULT_INTERVAL)
        self.assertEqual(ld.min_interval(None), ld.DEFAULT_INTERVAL)

    def test_requests_to_one_host_wait_for_the_interval(self):
        limiter = ld.RateLimiter(clock=self.clock, sleeper=self.clock.sleep)
        self.assertEqual(limiter.wait("data.sec.gov", 0.1), 0.0)
        self.assertEqual(limiter.wait("data.sec.gov", 0.1), 0.1)
        self.assertEqual(limiter.wait("data.sec.gov", 0.1), 0.1)
        self.assertEqual(limiter.wait("other.example", 0.1), 0.0)
        self.assertEqual(self.clock.sleeps, [0.1, 0.1])

    def test_a_fetch_waits_before_its_request(self):
        opener = FakeOpener(response(200, b"[]"))
        self.fetch("sec-submissions", opener, params={"cik": "320193"})
        self.fetch("sec-submissions", opener, params={"cik": "320193"})
        self.assertEqual(self.clock.sleeps, [0.1])


class UrlTests(unittest.TestCase):
    def test_user_information_and_key_like_values_are_redacted(self):
        redacted = ld.redact_url("https://user:pass@host.example/x?api_key=abc123&series=DGS10&page=")
        self.assertNotIn("abc123", redacted)
        self.assertNotIn("user", redacted)
        self.assertNotIn("pass", redacted)
        self.assertIn("series=DGS10", redacted)
        self.assertIn("[redacted]", redacted)

    def test_snapshot_names_are_stable_for_the_same_params(self):
        first = ld.snapshot_name({"cik": "0000320193"}, MOMENT, "json")
        second = ld.snapshot_name({"cik": "0000320193"}, MOMENT, "json")
        other = ld.snapshot_name({"cik": "0000789019"}, MOMENT, "json")
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)
        self.assertTrue(first.startswith("20261206T093000Z-"))
        self.assertTrue(first.endswith(".json"))
        self.assertEqual(ld.snapshot_name({}, MOMENT, "csv"), "20261206T093000Z.csv")

    def test_param_values_cannot_escape_the_path(self):
        url = ld.build_url("https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", {"cik": "../../etc"})
        self.assertEqual(url, "https://data.sec.gov/api/xbrl/companyfacts/CIK..%2F..%2Fetc.json")


class OfflineTests(LensDataCase):
    def test_offline_replays_the_stored_envelope(self):
        body = b'{"data": [{"date": "2026-12-05"}]}'
        online, online_code = self.fetch("cboe-vix-history", FakeOpener(response(200, body)))
        args = ld.build_parser().parse_args(["--offline", "fetch", "cboe-vix-history"])
        offline, offline_code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(offline_code, online_code)
        self.assertEqual(offline["retrieval"], "snapshot")
        self.assertEqual(online["retrieval"], "network")
        self.assertEqual({k: v for k, v in offline.items() if k != "retrieval"}, {k: v for k, v in online.items() if k != "retrieval"})

    def test_offline_replays_a_snapshot_that_has_an_envelope_sidecar(self):
        body = b"date,v\n2026-12-04,4.1\n2026-12-05,4.2\n"
        online, online_code = self.fetch("fred-series", FakeOpener(response(200, body, "text/csv")), params={"series": "DGS10"})
        self.assertTrue(ld.sidecar_path(Path(online["snapshot"])).is_file())
        args = ld.build_parser().parse_args(["--offline", "fetch", "fred-series", "--param", "series=DGS10"])
        offline, offline_code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(offline_code, online_code)
        self.assertEqual(offline["retrieval"], "snapshot")
        self.assertEqual(offline["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual(offline["periods"], 2)
        self.assertEqual(offline["snapshot"], online["snapshot"])
        self.assertEqual({k: v for k, v in offline.items() if k != "retrieval"}, {k: v for k, v in online.items() if k != "retrieval"})

    def test_offline_keeps_the_original_exit_code(self):
        self.fetch("cboe-vix-history", FakeOpener(response(200, b"<html>", "text/html")))
        args = ld.build_parser().parse_args(["--offline", "fetch", "cboe-vix-history"])
        _, code = ld.command_fetch(args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener())
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)

    def test_offline_without_a_snapshot_is_a_failure(self):
        args = ld.build_parser().parse_args(["--offline", "fetch", "cboe-vix-history"])
        envelope, code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(code, ld.EXIT_FETCH_FAILED)
        self.assertIn("no snapshot", envelope["error"])
        self.assertEqual(envelope["not_retrieved"][0]["reason"], "host not contacted (--offline)")

    def test_offline_uses_the_latest_snapshot_for_the_parameters(self):
        older = datetime(2026, 12, 5, 9, 0, 0, tzinfo=timezone.utc)
        ld.write_snapshot(self.snapshots, "fred-series", {"series": "DGS10"}, older, "csv", b"date,v\n2026-12-04,4.1\n")
        ld.write_snapshot(self.snapshots, "fred-series", {"series": "DGS10"}, MOMENT, "csv", b"date,v\n2026-12-05,4.2\n")
        ld.write_snapshot(self.snapshots, "fred-series", {"series": "DFF"}, MOMENT, "csv", b"date,v\n2026-12-05,3.6\n")
        args = ld.build_parser().parse_args(["--offline", "fetch", "fred-series", "--param", "series=DGS10"])
        envelope, code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["as_of"], "2026-12-05")
        self.assertEqual(envelope["periods"], 1)

    def test_a_snapshot_without_a_retrieval_time_is_undated(self):
        path = ld.write_snapshot(self.snapshots, "cboe-vix-history", {}, MOMENT, "json", b'{"data": [{"date": "2026-12-05"}]}')
        self.assertFalse(ld.sidecar_path(path).exists())
        args = ld.build_parser().parse_args(["--offline", "fetch", "cboe-vix-history"])
        envelope, code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertIsNone(envelope["fetched_at"])
        self.assertEqual(envelope["freshness"], "Undated")
        self.assertEqual(envelope["as_of"], "2026-12-05")

    def test_offline_does_not_apply_the_network_gates(self):
        path = ld.write_snapshot(self.snapshots, "vendor-tencent-quote", {"symbols": "sh600519"}, MOMENT, "json", b"[]")
        self.assertTrue(path.is_file())
        args = ld.build_parser().parse_args(["--offline", "fetch", "vendor-tencent-quote", "--param", "symbols=sh600519"])
        envelope, code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "empty")


class HealthTests(LensDataCase):
    def setUp(self):
        super().setUp()
        self.registry_path = self.root / "feeds.json"
        self.registry_path.write_text(ld.REGISTRY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        self.catalogue_path = self.root / "market-data-feeds.md"
        self.catalogue_path.write_text(ld.CATALOGUE_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    def test_a_feed_that_answers_is_marked_verified_in_both_files(self):
        report, code = self.health(FakeOpener(response(200, b"[]")), "--feed-id", "cboe-vix-history")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["ok"], 1)
        self.assertEqual(report["verified"], ["cboe-vix-history"])
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        row = ld.feeds_by_id(registry)["cboe-vix-history"]
        self.assertEqual(row["status"], "verified")
        self.assertEqual(row["last_checked"], "2026-12-06")
        self.assertIn("| `cboe-vix-history` |", self.catalogue_path.read_text(encoding="utf-8"))
        for line in self.catalogue_path.read_text(encoding="utf-8").split("\n"):
            if line.startswith("| `cboe-vix-history` |"):
                self.assertTrue(line.rstrip().endswith("| 2026-12-06 | verified |"), line)
        errors = []
        import validate_skills

        validate_skills.check_feed_registry_parity(errors, self.registry_path, self.catalogue_path)
        self.assertEqual(errors, [])
        stored = json.loads((self.root / "data" / "feeds-health.json").read_text(encoding="utf-8"))
        self.assertEqual(stored["feeds"][0]["state"], "ok")

    def test_a_feed_that_fails_is_recorded_and_not_demoted(self):
        self.health(FakeOpener(response(200, b"[]")), "--feed-id", "cboe-vix-history")
        report, _ = self.health(FakeOpener(ld.TransportError("timed out")), "--feed-id", "cboe-vix-history")
        self.assertEqual(report["ok"], 0)
        self.assertEqual(report["feeds"][0]["state"], "failed")
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        self.assertEqual(ld.feeds_by_id(registry)["cboe-vix-history"]["status"], "verified")
        self.assertEqual(ld.feeds_by_id(registry)["cboe-vix-history"]["last_checked"], "2026-12-06")

    def test_a_feed_without_contact_information_is_recorded_as_unconfigured(self):
        before = ld.feeds_by_id(json.loads(self.registry_path.read_text(encoding="utf-8")))["sec-submissions"]
        self.environ = {}
        report, code = self.health(FakeOpener(response(200, b"{}")), "--feed-id", "sec-submissions")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["feeds"][0]["state"], "unconfigured")
        self.assertEqual(report["verified"], [])
        self.assertIn(ld.CONTACT_ENV, report["feeds"][0]["error"])
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        after = ld.feeds_by_id(registry)["sec-submissions"]
        self.assertEqual((after["status"], after["last_checked"]), (before["status"], before["last_checked"]))

    def test_only_enabled_feeds_are_checked_by_default(self):
        opener = FakeOpener(response(200, b"[]"))
        report, _ = self.health(opener)
        checked = {entry["feed_id"] for entry in report["feeds"]}
        self.assertEqual(checked, {feed["feed_id"] for feed in self.registry["feeds"] if feed["status"] in ("candidate", "verified")})
        self.assertNotIn("vendor-tencent-quote", checked)
        self.assertNotIn("hkex-buyback", checked)
        self.assertNotIn("sec-fulltext", checked)

    def test_a_feed_without_a_fetchable_endpoint_is_refused(self):
        report, _ = self.health(FakeOpener(response(200, b"[]")), "--feed-id", "sec-fulltext")
        self.assertEqual(report["feeds"][0]["state"], "refused")

    def test_a_404_probe_is_absent_and_not_verified(self):
        report, _ = self.health(FakeOpener(response(404, b"", "text/plain")), "--feed-id", "fred-series")
        self.assertEqual(report["feeds"][0]["state"], "absent")
        self.assertEqual(report["verified"], [])

    def test_health_refuses_to_run_offline(self):
        args = ld.build_parser().parse_args(["--offline", "health"])
        with self.assertRaises(ld.UsageError):
            ld.command_health(
                args,
                registry=self.registry,
                registry_path=self.registry_path,
                catalogue_path=self.catalogue_path,
                health_path=self.root / "health.json",
                environ=self.environ,
                opener=FakeOpener(),
            )


EASTMONEY_PARAMS = {"secid": "105.NVDA", "klt": "101", "fqt": "0", "beg": "20240101", "end": "20240131"}
TENCENT_PARAMS = {"symbol": "usNVDA.OQ", "beg": "2024-01-01", "end": "2024-01-31", "count": "300"}


def eastmoney_body(*klines):
    return json.dumps({"rc": 0, "rt": 17, "data": {"code": "NVDA", "market": 105, "klines": list(klines)}}).encode()


def tencent_body(*bars, symbol="usNVDA.OQ", message="", day=True):
    series = {"day": [list(bar) for bar in bars], "qt": {symbol: ["1", "2"]}} if day else {"qt": {}}
    return json.dumps({"code": 0, "msg": message, "data": {symbol: series}}).encode()


class VendorKlineTests(LensDataCase):
    """The two vendor kline feeds, read by the readers this tool declares for them."""

    def test_an_eastmoney_kline_counts_its_bars_and_reads_the_latest_date(self):
        body = eastmoney_body(
            "2024-01-02,492.440,481.680,492.950,475.950,41125422",
            "2024-01-03,480.000,485.000,490.000,479.000,30000000",
            "2024-01-04,485.000,488.000,489.000,484.000,25000000",
        )
        opener = FakeOpener(response(200, body))
        envelope, code = self.fetch("vendor-eastmoney-kline", opener, params=EASTMONEY_PARAMS, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "ok")
        self.assertEqual(envelope["periods"], 3)
        self.assertEqual(envelope["as_of"], "2024-01-04")
        self.assertIsNone(envelope["freshness"])
        self.assertEqual(envelope["error"], None)
        self.assertIn("secid=105.NVDA", opener.calls[0]["url"])
        self.assertIn("fqt=0", opener.calls[0]["url"])
        self.assertEqual(Path(envelope["snapshot"]).read_bytes(), body)
        self.assertTrue(ld.sidecar_path(Path(envelope["snapshot"])).is_file())

    def test_an_eastmoney_business_code_is_unrecognized_and_not_an_empty_market(self):
        body = json.dumps({"rc": 100, "rt": 1, "data": None}).encode()
        envelope, code = self.fetch("vendor-eastmoney-kline", FakeOpener(response(200, body)), params=EASTMONEY_PARAMS, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertIn("business code 100", envelope["error"])
        self.assertEqual(envelope["periods"], 0)

    def test_a_tencent_kline_is_json_although_the_host_calls_it_html(self):
        body = tencent_body(
            ["2024-01-02", "492.440", "481.680", "492.950", "475.950", "41125422.000"],
            ["2024-01-03", "480.000", "485.000", "490.000", "479.000", "30000000.000"],
        )
        opener = FakeOpener(response(200, body, "text/html; charset=UTF-8"))
        envelope, code = self.fetch("vendor-tencent-kline", opener, params=TENCENT_PARAMS, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "ok")
        self.assertEqual(envelope["periods"], 2)
        self.assertEqual(envelope["as_of"], "2024-01-03")
        self.assertTrue(opener.calls[0]["url"].endswith("param=usNVDA.OQ,day,2024-01-01,2024-01-31,300,"))

    def test_a_tencent_series_with_no_bars_is_empty(self):
        envelope, code = self.fetch("vendor-tencent-kline", FakeOpener(response(200, tencent_body(day=False), "text/html")), params=TENCENT_PARAMS, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "empty")
        self.assertEqual(envelope["periods"], 0)
        self.assertEqual(envelope["freshness"], "Unavailable")

    def test_a_tencent_param_error_is_unrecognized(self):
        body = json.dumps({"code": 0, "msg": "param error", "data": []}).encode()
        envelope, code = self.fetch("vendor-tencent-kline", FakeOpener(response(200, body, "text/html")), params=TENCENT_PARAMS, allow_disabled=True)
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertIn("param error", envelope["error"])

    def test_the_generic_parser_would_misread_what_the_reader_reads(self):
        # The reader exists because the generic parser counts these rows as one record with
        # no market time, and reads a vendor's error payload as a success.
        body = eastmoney_body("2024-01-02,492.440,481.680,492.950,475.950,41125422")
        self.assertEqual(ld.parse_json(body), ld.Parsed("json", 1, None, None))
        self.assertEqual(ld.parse_feed_json("vendor-eastmoney-kline", body), ld.Parsed("json", 1, "2024-01-02", None))
        error = json.dumps({"rc": 100, "data": None}).encode()
        self.assertEqual(ld.parse_json(error), ld.Parsed("json", 1, None, None))
        self.assertIsNotNone(ld.parse_feed_json("vendor-eastmoney-kline", error).problem)

    def test_offline_replays_a_vendor_kline(self):
        body = eastmoney_body("2024-01-02,492.440,481.680,492.950,475.950,41125422")
        online, online_code = self.fetch("vendor-eastmoney-kline", FakeOpener(response(200, body)), params=EASTMONEY_PARAMS, allow_disabled=True)
        args = ld.build_parser().parse_args(["--offline", "fetch", "vendor-eastmoney-kline"] + [f"--param={key}={value}" for key, value in EASTMONEY_PARAMS.items()])
        offline, offline_code = ld.command_fetch(args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener())
        self.assertEqual(offline_code, online_code)
        self.assertEqual(offline["retrieval"], "snapshot")
        self.assertEqual(offline["periods"], 1)
        self.assertEqual({k: v for k, v in offline.items() if k != "retrieval"}, {k: v for k, v in online.items() if k != "retrieval"})

    def test_a_vendor_kline_is_refused_without_the_flag(self):
        with self.assertRaises(ld.RefusedError):
            self.fetch("vendor-eastmoney-kline", FakeOpener(response(200, eastmoney_body())), params=EASTMONEY_PARAMS)


class VendorKlineHealthTests(LensDataCase):
    """A disabled vendor feed is checked only when it is named and the flag is passed."""

    def setUp(self):
        super().setUp()
        self.registry_path = self.root / "feeds.json"
        self.registry_path.write_text(ld.REGISTRY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        self.catalogue_path = self.root / "market-data-feeds.md"
        self.catalogue_path.write_text(ld.CATALOGUE_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    def row(self):
        return ld.feeds_by_id(json.loads(self.registry_path.read_text(encoding="utf-8")))["vendor-eastmoney-kline"]

    def test_a_disabled_feed_is_refused_without_the_flag(self):
        report, code = self.health(FakeOpener(response(200, eastmoney_body())), "--feed-id", "vendor-eastmoney-kline")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["feeds"][0]["state"], "refused")
        self.assertIn("--allow-disabled", report["feeds"][0]["error"])
        self.assertEqual(report["recorded"], [])
        self.assertEqual(report["verified"], [])

    def test_a_disabled_feed_that_answers_records_its_date_and_keeps_its_status(self):
        before = self.row()
        opener = FakeOpener(response(200, eastmoney_body("2024-01-02,492.440,481.680,492.950,475.950,41125422")))
        report, code = self.health(opener, "--feed-id", "vendor-eastmoney-kline", "--allow-disabled")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["ok"], 1)
        self.assertEqual(report["verified"], [])
        self.assertEqual(report["recorded"], ["vendor-eastmoney-kline"])
        after = self.row()
        self.assertEqual(after["status"], "disabled")
        self.assertEqual(after["last_checked"], "2026-12-06")
        self.assertEqual(before["status"], "disabled")
        lines = [line for line in self.catalogue_path.read_text(encoding="utf-8").split("\n") if line.startswith("| `vendor-eastmoney-kline` |")]
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].rstrip().endswith("| 2026-12-06 | disabled |"), lines[0])
        errors = []
        import validate_skills

        validate_skills.check_feed_registry_parity(errors, self.registry_path, self.catalogue_path)
        self.assertEqual(errors, [])

    def test_a_tencent_probe_is_json_although_the_host_calls_it_html(self):
        body = tencent_body(["2024-01-02", "492.440", "481.680", "492.950", "475.950", "41125422.000"])
        opener = FakeOpener(response(200, body, "text/html; charset=UTF-8"))
        report, _ = self.health(opener, "--feed-id", "vendor-tencent-kline", "--allow-disabled")
        self.assertEqual(report["feeds"][0]["state"], "ok")
        self.assertEqual(report["recorded"], ["vendor-tencent-kline"])
        self.assertTrue(opener.calls[0]["url"].endswith("param=usNVDA.OQ,day,2024-01-01,2024-12-31,300,"))

    def test_a_probe_that_carries_a_business_code_is_not_recorded(self):
        before = self.row()
        report, _ = self.health(
            FakeOpener(response(200, json.dumps({"rc": 100, "data": None}).encode())),
            "--feed-id",
            "vendor-eastmoney-kline",
            "--allow-disabled",
        )
        self.assertEqual(report["feeds"][0]["state"], "unrecognized")
        self.assertIn("business code 100", report["feeds"][0]["error"])
        self.assertEqual(report["recorded"], [])
        self.assertEqual(self.row()["last_checked"], before["last_checked"])

    def test_an_empty_probe_is_not_recorded(self):
        report, _ = self.health(
            FakeOpener(response(200, tencent_body(day=False), "text/html")),
            "--feed-id",
            "vendor-tencent-kline",
            "--allow-disabled",
        )
        self.assertEqual(report["feeds"][0]["state"], "empty")
        self.assertEqual(report["recorded"], [])

    def test_allow_disabled_without_a_feed_id_is_a_usage_error(self):
        with self.assertRaises(ld.UsageError):
            self.health(FakeOpener(response(200, b"[]")), "--allow-disabled")


class FilingDocumentTests(LensDataCase):
    """A filing document is fetched by its archive path and written as bytes."""

    PARAMS = {"cik": "0001045810", "accession": "0001045810-26-000013", "document": "nvda-20260726.htm"}
    BODY = b"<html><body><p>Item 1. Business.</p></body></html>"

    def test_the_archive_path_is_built_from_the_filing_index_fields(self):
        opener = FakeOpener(response(200, self.BODY, "text/html; charset=utf-8"))
        envelope, code = self.fetch("sec-filing-document", opener, params=self.PARAMS, as_of="2026-08-28")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(
            opener.calls[0]["url"],
            "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000013/nvda-20260726.htm",
        )
        self.assertIn(CONTACT, opener.calls[0]["headers"]["User-Agent"])
        self.assertEqual(envelope["state"], "ok")
        self.assertEqual(envelope["periods"], 1)
        self.assertEqual(envelope["as_of"], "2026-08-28")
        self.assertEqual(envelope["error"], None)
        self.assertEqual(envelope["sha256"], hashlib.sha256(self.BODY).hexdigest())
        self.assertEqual(envelope["source"]["tier"], "Tier 1")
        snapshot = Path(envelope["snapshot"])
        self.assertTrue(snapshot.name.endswith(".htm"), snapshot.name)
        self.assertEqual(snapshot.read_bytes(), self.BODY)
        self.assertTrue(ld.sidecar_path(snapshot).is_file())
        self.assertEqual(len(opener.calls), 1)

    def test_a_document_without_an_as_of_is_undated(self):
        envelope, code = self.fetch("sec-filing-document", FakeOpener(response(200, self.BODY, "text/html")), params=self.PARAMS)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertIsNone(envelope["as_of"])
        self.assertEqual(envelope["freshness"], "Undated")

    def test_a_plain_text_submission_document_is_accepted(self):
        body = b"<SEC-DOCUMENT>0001045810-26-000013.txt\n<TYPE>10-Q\n"
        envelope, code = self.fetch("sec-filing-document", FakeOpener(response(200, body, "text/plain")), params=self.PARAMS)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "ok")
        self.assertEqual(envelope["periods"], 1)

    def test_an_empty_document_is_empty_and_not_zero(self):
        envelope, code = self.fetch("sec-filing-document", FakeOpener(response(200, b"", "text/html")), params=self.PARAMS)
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(envelope["state"], "empty")
        self.assertEqual(envelope["periods"], 0)

    def test_a_response_that_is_not_a_document_is_unrecognized(self):
        envelope, code = self.fetch("sec-filing-document", FakeOpener(response(200, b'{"error": "nope"}')), params=self.PARAMS)
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertIn("is not an HTML document", envelope["error"])

    def test_a_404_is_an_unresolved_identifier(self):
        envelope, code = self.fetch("sec-filing-document", FakeOpener(response(404, b"not found", "text/html")), params=self.PARAMS)
        self.assertEqual(code, ld.EXIT_UNRECOGNIZED)
        self.assertEqual(envelope["state"], "unrecognized")
        self.assertEqual(
            envelope["missing"],
            ["accession=000104581026000013", "cik=1045810", "document=nvda-20260726.htm"],
        )
        self.assertIsNone(envelope["snapshot"])

    def test_a_malformed_accession_or_document_is_a_usage_error(self):
        opener = FakeOpener(response(200, self.BODY, "text/html"))
        for bad in (
            {"accession": "10-13"},
            {"accession": "0001045810-26-000013x"},
            {"document": "../0001045810-26-000013/nvda.htm"},
            {"document": "nvda.htm/../../x"},
            {"document": "nvda.pdf"},
            {"document": "nvda"},
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ld.UsageError):
                    self.fetch("sec-filing-document", opener, params={**self.PARAMS, **bad})
        self.assertEqual(opener.calls, [])

    def test_offline_replays_the_document(self):
        online, online_code = self.fetch("sec-filing-document", FakeOpener(response(200, self.BODY, "text/html")), params=self.PARAMS)
        args = ld.build_parser().parse_args(
            ["--offline", "fetch", "sec-filing-document"]
            + [f"--param={key}={value}" for key, value in self.PARAMS.items()]
        )
        offline, offline_code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(offline_code, online_code)
        self.assertEqual(offline["retrieval"], "snapshot")
        self.assertEqual(offline["periods"], 1)
        self.assertEqual(offline["snapshot"], online["snapshot"])
        self.assertEqual({k: v for k, v in offline.items() if k != "retrieval"}, {k: v for k, v in online.items() if k != "retrieval"})

    def test_offline_re_reads_a_document_snapshot_that_has_no_envelope(self):
        online, _ = self.fetch("sec-filing-document", FakeOpener(response(200, self.BODY, "text/html")), params=self.PARAMS)
        ld.sidecar_path(Path(online["snapshot"])).unlink()
        args = ld.build_parser().parse_args(
            ["--offline", "fetch", "sec-filing-document"]
            + [f"--param={key}={value}" for key, value in self.PARAMS.items()]
        )
        offline, code = ld.command_fetch(
            args, registry=self.registry, snapshot_root=self.snapshots, environ=self.environ, opener=FakeOpener()
        )
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(offline["state"], "ok")
        self.assertEqual(offline["periods"], 1)
        self.assertEqual(offline["sha256"], online["sha256"])


class FilingDocumentHealthTests(HealthTests):
    """The health probe of the document feed, on a copy of the registry and the catalogue."""

    def setUp(self):
        super().setUp()
        self.registry = ld.load_registry(self.registry_path)

    def test_the_probe_answers_and_the_feed_is_marked_verified_in_both_files(self):
        opener = FakeOpener(response(200, b"<html><body>Apple Inc.</body></html>", "text/html"))
        report, code = self.health(opener, "--feed-id", "sec-filing-document")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["verified"], ["sec-filing-document"])
        self.assertEqual(
            opener.calls[0]["url"],
            "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm",
        )
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        row = ld.feeds_by_id(registry)["sec-filing-document"]
        self.assertEqual(row["status"], "verified")
        self.assertEqual(row["last_checked"], "2026-12-06")
        lines = [line for line in self.catalogue_path.read_text(encoding="utf-8").split("\n") if line.startswith("| `sec-filing-document` |")]
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].rstrip().endswith("| 2026-12-06 | verified |"), lines[0])
        errors = []
        import validate_skills

        validate_skills.check_feed_registry_parity(errors, self.registry_path, self.catalogue_path)
        self.assertEqual(errors, [])

    def test_a_document_feed_that_answers_with_json_is_not_verified(self):
        # the registry's own status is whatever the last health run left, so start from a candidate
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        row = ld.feeds_by_id(registry)["sec-filing-document"]
        row["status"] = "candidate"
        row["last_checked"] = None
        self.registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        report, code = self.health(FakeOpener(response(200, b'{"data": []}')), "--feed-id", "sec-filing-document")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["verified"], [])
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        self.assertEqual(ld.feeds_by_id(registry)["sec-filing-document"]["status"], "candidate")

    def test_a_json_answer_leaves_the_document_feed_row_unchanged(self):
        before = ld.feeds_by_id(json.loads(self.registry_path.read_text(encoding="utf-8")))["sec-filing-document"]
        report, code = self.health(FakeOpener(response(200, b'{"data": []}')), "--feed-id", "sec-filing-document")
        self.assertEqual(code, ld.EXIT_OK)
        self.assertEqual(report["verified"], [])
        after = ld.feeds_by_id(json.loads(self.registry_path.read_text(encoding="utf-8")))["sec-filing-document"]
        self.assertEqual((after["status"], after["last_checked"]), (before["status"], before["last_checked"]))


class ReleaseTests(unittest.TestCase):
    """The banner and the User-Agent name the release in `VERSION`."""

    def test_the_banner_is_the_release_in_VERSION(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(ld.release(), version)
        self.assertEqual(ld.TOOL, f"lens-data/{version}")

    def test_a_missing_VERSION_file_does_not_stop_the_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(ld, "ROOT", Path(tmp)):
                self.assertEqual(ld.release(), "unknown")


class CommandLineTests(unittest.TestCase):
    """The script as a subprocess. No test here can open a connection."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.root),
            "http_proxy": "http://127.0.0.1:9",
            "https_proxy": "http://127.0.0.1:9",
            "no_proxy": "",
        }

    def write_registry(self, *feeds):
        columns = ["feed_id", "market", "endpoint", "carries", "tier", "auth", "rate_limit", "licence", "traps", "last_checked", "status"]
        registry = {
            "schema": 1,
            "columns": columns,
            "markets": ["us", "hk", "a-share", "global-macro", "all"],
            "auth_values": ["none", "user-agent-contact", "api-key-env"],
            "status_values": ["candidate", "verified", "unstable", "manual", "disabled"],
            "feeds": list(feeds),
        }
        path = self.root / "feeds.json"
        path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
        return path

    @staticmethod
    def feed_row(feed_id, endpoint, status="candidate", auth="none"):
        return {
            "feed_id": feed_id,
            "market": "us",
            "endpoint": endpoint,
            "carries": "x",
            "tier": "Tier 3",
            "auth": auth,
            "rate_limit": "unknown",
            "licence": "unknown; local snapshot only",
            "traps": "x",
            "last_checked": None,
            "status": status,
        }

    def run_cli(self, *argv, isolated=True, env=None):
        command = [sys.executable] + (["-I"] if isolated else []) + [str(SCRIPTS / "lens_data.py"), *argv]
        return subprocess.run(command, capture_output=True, text=True, env={**self.env, **(env or {})}, timeout=60)

    def test_feeds_prints_json_on_stdout(self):
        done = self.run_cli("feeds", "--market", "hk")
        self.assertEqual(done.returncode, ld.EXIT_OK, done.stderr)
        payload = json.loads(done.stdout)
        self.assertEqual({feed["feed_id"] for feed in payload["feeds"]}, {"hkma-api", "hkex-buyback", "hkex-short-turnover"})

    def test_an_unknown_feed_exits_2(self):
        done = self.run_cli("fetch", "no-such-feed")
        self.assertEqual(done.returncode, ld.EXIT_USAGE)
        self.assertEqual(done.stdout, "")
        self.assertIn("unknown feed id", done.stderr)

    def test_a_disabled_feed_exits_5_without_a_request(self):
        registry = self.write_registry(self.feed_row("vendor-local", "https://vendor.example/q={symbols}", status="disabled"))
        done = self.run_cli("--registry", str(registry), "fetch", "vendor-local", "--param", "symbols=sh600519")
        self.assertEqual(done.returncode, ld.EXIT_REFUSED, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertIn("disabled by default", done.stderr)

    def test_a_sec_feed_without_contact_exits_2(self):
        registry = self.write_registry(
            self.feed_row("sec-companyfacts", "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", auth="user-agent-contact")
        )
        done = self.run_cli("--registry", str(registry), "fetch", "sec-companyfacts", "--param", "cik=320193")
        self.assertEqual(done.returncode, ld.EXIT_USAGE, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertIn(ld.CONTACT_ENV, done.stderr)

    def test_offline_without_a_snapshot_exits_3_and_prints_the_envelope(self):
        done = self.run_cli("--offline", "--snapshot-dir", str(self.root / "snapshots"), "fetch", "cboe-vix-history")
        self.assertEqual(done.returncode, ld.EXIT_FETCH_FAILED, done.stderr)
        envelope = json.loads(done.stdout)
        self.assertEqual(envelope["state"], "failed")
        self.assertEqual(envelope["retrieval"], "snapshot")

    def test_a_snapshot_written_by_hand_is_read_in_isolated_mode(self):
        directory = self.root / "snapshots" / "cboe-vix-history"
        directory.mkdir(parents=True)
        (directory / "20261206T093000Z.json").write_text('{"data": [{"date": "2026-12-05"}]}', encoding="utf-8")
        for isolated in (True, False):
            done = self.run_cli("--offline", "--snapshot-dir", str(self.root / "snapshots"), "fetch", "cboe-vix-history", isolated=isolated)
            self.assertEqual(done.returncode, ld.EXIT_OK, done.stderr)
            envelope = json.loads(done.stdout)
            self.assertEqual(envelope["freshness"], "Undated")
            self.assertEqual(envelope["as_of"], "2026-12-05")


if __name__ == "__main__":
    unittest.main()
