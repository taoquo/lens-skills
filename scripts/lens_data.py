#!/usr/bin/env python3
"""lens_data.py: the fetch side of the feed registry.

    feeds   list the registry, filtered by market or status
    health  check the enabled feeds, record what answered, and mark the ones that did
    fetch   retrieve one feed, write a snapshot, and return the payload envelope
    pit     pair a price series with the earnings and share count known on each date,
            restating both for the splits the price series confirms

The registry is `scripts/feeds.json`; its human-readable twin is
`references/market-data-feeds.md`. Every payload is written under `data/snapshots/` and
is never executed: the parsers read JSON and CSV, and a filing document is written as
bytes and checked for emptiness, nothing more.

Contract
--------
* JSON on stdout, diagnostics on stderr.
* Exit codes: 0 success; 2 usage error, including a missing `LENS_CONTACT` for a feed
  that needs a User-Agent with contact information; 3 fetch failure, which still writes
  an envelope carrying `error`; 4 the response or the identifier was not recognized;
  5 the feed is disabled, is manual, or has no fetchable endpoint.
* A failed field is never filled by estimate. A payload with no retrieval time is
  `Undated`; a value that could not be obtained is `Unavailable`.
* `periods` counts the periods the payload carries: data rows for a list or a CSV,
  distinct period ends for an XBRL fact set, bars for a vendor kline that declares a
  reader, one for a single record, zero for an empty payload.
* A feed whose payload nests its rows in a shape of its own, or whose host labels its
  JSON `text/html`, declares a reader and a kind in this file. The generic parser counts
  such a payload as one record and reads a vendor's error payload as a success, so the
  declared reader is what makes the envelope tell the truth.
* Downloading and parsing are separate: the fetcher writes bytes, the parser reads the
  file. A command that reads a snapshot runs Python in isolated mode (`-I`), which this
  script starts for itself.
* The tool carries no name, address, or key. `LENS_CONTACT` is read from the environment
  for the SEC User-Agent and is never written to an envelope or a snapshot. A key for a
  feed that needs one is read from `LENS_API_KEY_<FEED_ID>` and sent as a header only.

Standard library only. The tests in `scripts/test_lens_data.py` never touch the network.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import io
import json
import math
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, NamedTuple, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "scripts" / "feeds.json"
CATALOGUE_PATH = ROOT / "references" / "market-data-feeds.md"
SNAPSHOT_ROOT = ROOT / "data" / "snapshots"
HEALTH_PATH = ROOT / "data" / "feeds-health.json"

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_FETCH_FAILED = 3
EXIT_UNRECOGNIZED = 4
EXIT_REFUSED = 5


def release() -> str:
    """The release in `VERSION`, so the banner and the User-Agent cannot drift from it."""
    try:
        return (ROOT / "VERSION").read_text(encoding="utf-8").strip() or "unknown"
    except OSError:
        return "unknown"


TOOL = f"lens-data/{release()}"
CONTACT_ENV = "LENS_CONTACT"
ISOLATED_ENV = "LENS_DATA_ISOLATED"
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 0.5
MAX_BACKOFF_SECONDS = 60.0
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_BYTES = 256 * 1024 * 1024
DEFAULT_PROBE_BYTES = 1024 * 1024
DEFAULT_INTERVAL = 1.0
TRANSIENT_STATUS = frozenset({408, 429, 500, 502, 503, 504})
SECRET_QUERY_KEYS = frozenset(
    {
        "key",
        "apikey",
        "api_key",
        "token",
        "access_token",
        "secret",
        "password",
        "passwd",
        "auth",
        "signature",
        "sig",
    }
)
URL_RE = re.compile(r"^https?://[^\s()]+$")
PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
RATE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*req(?:uests?)?\s*/\s*(s|sec|second|min|minute)$", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ACCESSION_RE = re.compile(r"^\d{10}-?\d{2}-?\d{6}$")
DOCUMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(?:htm|html|txt|xml)$", re.IGNORECASE)
STAMP_RE = re.compile(r"^\d{8}T\d{6}Z")
# The record a price series came from, as written into a row's basis: a feed id and a
# snapshot digest, with nothing that could break the `;`-separated column or the CSV.
PRICE_SOURCE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/+-]*$")
SIDECAR_SUFFIX = ".envelope.json"
FEED_ROW_RE = re.compile(r"^\|\s*`([a-z0-9][a-z0-9.*-]*)`\s*\|(.+)\|\s*$")
JSON_TYPES = frozenset({"application/json", "text/json", "application/x-json", "application/vnd.api+json"})
CSV_TYPES = frozenset({"text/csv", "application/csv", "application/x-csv", "text/plain"})
HTML_TYPES = frozenset({"text/html", "application/xhtml+xml"})
TIME_FIELDS = (
    "as_of",
    "date",
    "observation_date",
    "timestamp",
    "time",
    "quote_time",
    "updated",
    "last_updated",
)
ROW_KEYS = ("data", "rows", "results", "items", "records", "observations", "values", "result")

# What a 404 means per feed: the resource is the identifier itself, a tag on a known
# filer, or a record the source may simply not publish.
RESOURCE_KIND = {
    "sec-companyfacts": "identifier",
    "sec-submissions": "identifier",
    "sec-companyconcept": "tag",
    "sec-filing-document": "identifier",
    "fred-series": "identifier",
    "treasury-real-yield": "identifier",
    "treasury-nominal-yield": "identifier",
}
# A tag the filer never used and an identifier the source cannot resolve both answer 404.
# The control call tells them apart.
CONTROL_FEED = {"sec-companyconcept": ("sec-submissions", ("cik",))}
PARAM_NORMALIZERS = {"cik": lambda value: value.zfill(10) if value.isdigit() else value}
# Feeds whose parameters take a form of their own. A filing document lives on the EDGAR
# archive path: the CIK without leading zeros, the accession number without dashes, and
# the primary document's file name.
DOCUMENT_FEEDS = frozenset({"sec-filing-document"})


def document_params(params: Dict[str, str]) -> Dict[str, str]:
    out = dict(params)
    cik = out.get("cik", "")
    if cik.isdigit():
        out["cik"] = cik.lstrip("0") or "0"
    accession = out.get("accession", "")
    if not ACCESSION_RE.match(accession):
        raise UsageError(f"accession expects 10-2-6 digits, with or without dashes, got {accession!r}")
    out["accession"] = accession.replace("-", "")
    document = out.get("document", "")
    if not DOCUMENT_RE.match(document):
        raise UsageError(f"document expects a file name ending in .htm, .html, .txt, or .xml, got {document!r}")
    return out


FEED_PARAM_NORMALIZERS = {"sec-filing-document": document_params}
# Known-positive probes. They are public identifiers, not credentials.
PROBES = {
    "sec-companyfacts": {"cik": "0000320193"},
    "sec-companyconcept": {"cik": "0000320193", "taxonomy": "us-gaap", "tag": "Assets"},
    "sec-frames": {"taxonomy": "us-gaap", "tag": "Assets", "unit": "USD", "period": "CY2024Q4I"},
    "sec-submissions": {"cik": "0000320193"},
    "sec-filing-document": {"cik": "0001045810", "accession": "0001045810-26-000021", "document": "nvda-20260125.htm"},
    "treasury-real-yield": {"year": "{year}"},
    "treasury-nominal-yield": {"year": "{year}"},
    "cboe-vix-history": {},
    "fred-series": {"series": "DGS10"},
    # Vendor klines: a fixed past window, so the probe is small and answers the same way twice.
    "vendor-eastmoney-kline": {"secid": "105.NVDA", "klt": "101", "fqt": "0", "beg": "20240101", "end": "20241231"},
    "vendor-tencent-kline": {"symbol": "usNVDA.OQ", "beg": "2024-01-01", "end": "2024-12-31", "count": "300"},
}
ENABLED_STATUSES = ("candidate", "verified")
# Feeds whose host labels the payload as something it is not. The declared kind wins for
# that feed only; every other feed is sniffed.
FEED_KINDS = {"vendor-tencent-kline": "json"}

# Point-in-time stitching.
QUARTER_MIN_DAYS = 80
QUARTER_MAX_DAYS = 100
SHARES_TAG = "dei:EntityCommonStockSharesOutstanding"
DILUTED_SHARES_TAG = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
EPS_TAG = "us-gaap:EarningsPerShareDiluted"
NCI_TAG = "us-gaap:NetIncomeLossAttributableToNoncontrollingInterest"
PIT_COLUMNS = ["date", "price", "ttm_ni", "shares", "ttm_eps", "pe", "known_at", "status", "basis", "fact_ids"]

# Share-count basis changes.
SPLIT_JUMP_FACTOR = 1.5  # a cover-page count that changes by at least this factor is a split candidate
SPLIT_GAP_FACTOR = 1.25  # a single-day price move at least this large can be a split's gap
SPLIT_MATCH_TOLERANCE = 0.10  # the gap's implied ratio must be within this distance of the count jump
SPLIT_SNAP_TOLERANCE = 0.03  # a count jump within this distance of a simple fraction is that fraction
SPLIT_UNEXPLAINED_FACTOR = 2.0  # a single-day move at least this large that no count jump explains is reported


class LensDataError(Exception):
    """An error that ends the command with its own exit code."""

    exit_code = EXIT_USAGE


class UsageError(LensDataError):
    exit_code = EXIT_USAGE


class RefusedError(LensDataError):
    exit_code = EXIT_REFUSED


class TransportError(Exception):
    """The request did not reach a status line: a timeout, a reset, a DNS failure."""


class FetchError(Exception):
    """The request failed after the bounded retries, or the payload was unusable."""


class Response(NamedTuple):
    status: int
    headers: Dict[str, str]
    body: bytes
    truncated: bool = False


class Parsed(NamedTuple):
    kind: str
    periods: int
    market_time: Optional[str]
    problem: Optional[str]


class RateLimiter:
    """One minimum interval per host, enforced with an injectable clock and sleeper."""

    def __init__(self, clock: Callable[[], float] = time.monotonic, sleeper: Callable[[float], None] = time.sleep):
        self.clock = clock
        self.sleeper = sleeper
        self.last: Dict[str, float] = {}

    def wait(self, host: str, interval: float) -> float:
        now = self.clock()
        delay = max(0.0, self.last.get(host, float("-inf")) + interval - now)
        if delay > 0:
            self.sleeper(delay)
            now = self.clock()
        self.last[host] = now
        return delay


# --------------------------------------------------------------------------------------
# registry
# --------------------------------------------------------------------------------------


def load_registry(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def feeds_by_id(registry: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {feed["feed_id"]: feed for feed in registry.get("feeds", []) if isinstance(feed, dict)}


def update_registry_rows(path: Path, updates: Dict[str, Dict[str, Any]]) -> None:
    """Set fields on named feed rows in place, keeping the file's own formatting."""
    lines = path.read_text(encoding="utf-8").split("\n")
    current: Optional[str] = None
    seen = set()
    for index, line in enumerate(lines):
        match = re.match(r'^\s*"feed_id":\s*"([^"]+)",\s*$', line)
        if match:
            current = match.group(1)
            continue
        if current is None or current not in updates:
            continue
        if re.match(r"^\s*\},?\s*$", line):
            current = None
            continue
        for name, value in updates[current].items():
            if re.match(r'^\s*"' + re.escape(name) + r'":', line):
                comma = "," if line.rstrip().endswith(",") else ""
                lines[index] = f'      "{name}": {json.dumps(value)}{comma}'
                seen.add((current, name))
    missing = sorted((feed, name) for feed, fields in updates.items() for name in fields if (feed, name) not in seen)
    if missing:
        raise RuntimeError("the registry has no field for " + ", ".join(f"{feed}.{name}" for feed, name in missing))
    path.write_text("\n".join(lines), encoding="utf-8")


def update_catalogue_rows(path: Path, updates: Dict[str, Dict[str, Any]], columns: List[str]) -> None:
    """Set fields on named registry rows of the catalogue in place."""
    lines = path.read_text(encoding="utf-8").split("\n")
    index_of = {name: position for position, name in enumerate(columns[1:])}
    seen = set()
    for index, line in enumerate(lines):
        match = FEED_ROW_RE.match(line)
        if not match or match.group(1) not in updates:
            continue
        cells = [cell.strip() for cell in match.group(2).split("|")]
        if len(cells) != len(columns) - 1:
            continue
        for name, value in updates[match.group(1)].items():
            cells[index_of[name]] = "—" if value is None else str(value)
        lines[index] = "| `" + match.group(1) + "` | " + " | ".join(cells) + " |"
        seen.add(match.group(1))
    missing = sorted(set(updates) - seen)
    if missing:
        raise RuntimeError("the catalogue has no row for " + ", ".join(missing))
    path.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------------------
# request building
# --------------------------------------------------------------------------------------


def feed_params(feed_id: Optional[str], params: Dict[str, str]) -> Dict[str, str]:
    """Apply the feed's own parameter rules, when it has any."""
    normalizer = FEED_PARAM_NORMALIZERS.get(feed_id or "")
    return normalizer(params) if normalizer else params


def parse_params(pairs: List[str], feed_id: Optional[str] = None) -> Dict[str, str]:
    params: Dict[str, str] = {}
    for pair in pairs or []:
        key, separator, value = pair.partition("=")
        key = key.strip()
        if not separator or not key or not value:
            raise UsageError(f"--param expects key=value, got {pair!r}")
        params[key] = PARAM_NORMALIZERS.get(key, lambda text: text)(value.strip())
    return feed_params(feed_id, params)


def build_url(endpoint: str, params: Dict[str, str]) -> str:
    placeholders = set(PLACEHOLDER_RE.findall(endpoint))
    missing = sorted(placeholders - set(params))
    if missing:
        raise UsageError("missing --param for " + ", ".join(missing))
    unused = sorted(set(params) - placeholders)
    if unused:
        raise UsageError("this endpoint takes no " + ", ".join(unused))
    url = endpoint
    for key in sorted(placeholders):
        url = url.replace("{" + key + "}", urllib.parse.quote(params[key], safe=""))
    if not URL_RE.match(url):
        raise RefusedError(f"the registry endpoint is not a fetchable URL: {endpoint}")
    return url


def redact_url(url: str) -> str:
    """Drop user information and replace the values of key-like query parameters."""
    parts = urllib.parse.urlsplit(url)
    netloc = parts.netloc.rsplit("@", 1)[-1]
    query = [
        (key, "[redacted]" if key.lower() in SECRET_QUERY_KEYS else value)
        for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    ]
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, urllib.parse.urlencode(query, safe="[]"), ""))


def min_interval(rate_limit: Optional[str]) -> float:
    """Seconds between requests on one host, from the registry's rate-limit text."""
    if rate_limit:
        match = RATE_RE.match(rate_limit.strip())
        if match and float(match.group(1)) > 0:
            per_second = match.group(2).lower().startswith("s")
            return (1.0 if per_second else 60.0) / float(match.group(1))
    return DEFAULT_INTERVAL


def api_key_env(feed_id: str) -> str:
    return "LENS_API_KEY_" + re.sub(r"[^A-Z0-9]", "_", feed_id.upper())


def check_policy(feed: Dict[str, Any], environ: Dict[str, str], allow_disabled: bool = False) -> Dict[str, str]:
    """Return the request headers for a feed, or refuse before any request is made."""
    feed_id = feed.get("feed_id", "?")
    status = feed.get("status")
    if status == "manual":
        raise RefusedError(f"{feed_id} is a record a person downloads; a script does not fetch it")
    if status == "disabled":
        if not allow_disabled:
            raise RefusedError(f"{feed_id} is disabled by default; pass --allow-disabled for a local snapshot run")
        if str(feed.get("licence", "")).strip().lower() in ("", "unknown"):
            raise RefusedError(f"{feed_id} stays off until its licence for automated access is established")
    headers = {"User-Agent": TOOL, "Accept": "application/json, text/csv, */*"}
    auth = feed.get("auth")
    if auth == "user-agent-contact":
        contact = environ.get(CONTACT_ENV, "").strip()
        if not contact:
            raise UsageError(
                f"{feed_id} needs a User-Agent with contact information; set {CONTACT_ENV} yourself "
                "before requesting this host"
            )
        headers["User-Agent"] = f"{TOOL} (contact: {contact})"
    elif auth == "api-key-env":
        name = api_key_env(feed_id)
        key = environ.get(name, "").strip()
        if not key:
            raise UsageError(f"{feed_id} needs an API key; set {name} yourself")
        headers["Authorization"] = "Bearer " + key
    elif auth != "none":
        raise RefusedError(f"{feed_id} declares an auth method this tool does not implement: {auth!r}")
    return headers


# --------------------------------------------------------------------------------------
# transport
# --------------------------------------------------------------------------------------


def http_get(url: str, headers: Dict[str, str], timeout: float, max_bytes: int) -> Response:
    """One GET. An HTTP error status is a response; a network fault raises TransportError."""
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            body = reply.read(max_bytes + 1)
            status = reply.status
            raw_headers = list(reply.headers.items())
    except urllib.error.HTTPError as exc:
        body = exc.read(max_bytes)
        status = exc.code
        raw_headers = list(exc.headers.items())
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, http.client.HTTPException, OSError) as exc:
        raise TransportError(f"{type(exc).__name__}: {exc}") from exc
    return Response(status, {key.lower(): value for key, value in raw_headers}, body[:max_bytes], len(body) > max_bytes)


def retry_delay(response: Response, attempt: int) -> float:
    header = response.headers.get("retry-after", "")
    if header.strip().isdigit():
        return min(float(header.strip()), MAX_BACKOFF_SECONDS)
    return min(BACKOFF_SECONDS * (2 ** (attempt - 1)), MAX_BACKOFF_SECONDS)


def get_with_retry(
    url: str,
    headers: Dict[str, str],
    *,
    timeout: float,
    max_bytes: int,
    opener: Callable[..., Response] = http_get,
    sleeper: Callable[[float], None] = time.sleep,
    max_attempts: int = MAX_ATTEMPTS,
) -> Tuple[Response, int]:
    """Bounded retry with exponential backoff. Returns the response and the attempt count."""
    last_error = "no attempt was made"
    for attempt in range(1, max_attempts + 1):
        delay = 0.0
        try:
            response = opener(url, headers, timeout, max_bytes)
        except TransportError as exc:
            last_error = str(exc)
        else:
            if response.status not in TRANSIENT_STATUS:
                return response, attempt
            last_error = "HTTP " + str(response.status)
            delay = retry_delay(response, attempt)
        if attempt < max_attempts:
            sleeper(delay if delay else min(BACKOFF_SECONDS * (2 ** (attempt - 1)), MAX_BACKOFF_SECONDS))
    raise FetchError(f"{last_error} after {max_attempts} attempts")


# --------------------------------------------------------------------------------------
# parsing: JSON and CSV only
# --------------------------------------------------------------------------------------


def sniff_kind(body: bytes, content_type: str, allow_html: bool = False) -> Optional[str]:
    """json, csv, html, or None when the payload is none of them.

    A feed that declares a document accepts an HTML or plain-text body that starts with
    a tag, and nothing else; every other feed treats HTML as an error page.
    """
    ctype = (content_type or "").split(";")[0].strip().lower()
    head = body.lstrip()[:1]
    if allow_html:
        if (ctype in HTML_TYPES or ctype in ("text/plain", "")) and (head == b"<" or not body.strip()):
            return "html"
        return None
    if head in (b"{", b"[") and ctype not in HTML_TYPES:
        return "json"
    if ctype in CSV_TYPES:
        return "csv"
    if ctype in JSON_TYPES:
        return "json"
    if not ctype or ctype == "application/octet-stream":
        lines = body[:4096].decode("latin-1").splitlines()
        if len(lines) >= 2 and lines[0].count(",") > 0 and lines[0].count(",") == lines[1].count(","):
            return "csv"
    return None


def quote_message(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)[:300]


def json_problem(data: Any) -> Optional[str]:
    """An error carried inside a 200 response, which the transport status does not show."""
    if not isinstance(data, dict):
        return None
    if data.get("success") is False:
        return "the payload reports success false: " + quote_message(data)
    header = data.get("header")
    if isinstance(header, dict):
        code = str(header.get("err_code", "0000"))
        if header.get("success") is False or code not in ("0000", "0", ""):
            return "the payload header reports an error: " + quote_message(header)
    for key in ("error", "errors", "error_message", "err_msg"):
        if data.get(key):
            return f"the payload carries {key}: " + quote_message({key: data[key]})
    return None


def iter_facts(data: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
    """Every XBRL fact in a companyfacts or companyconcept payload."""
    units = data.get("units")
    if isinstance(units, dict):
        for entries in units.values():
            if isinstance(entries, list):
                for fact in entries:
                    if isinstance(fact, dict):
                        yield fact
    facts = data.get("facts")
    if isinstance(facts, dict):
        for taxonomy in facts.values():
            if not isinstance(taxonomy, dict):
                continue
            for concept in taxonomy.values():
                if not isinstance(concept, dict):
                    continue
                concept_units = concept.get("units")
                if not isinstance(concept_units, dict):
                    continue
                for entries in concept_units.values():
                    if isinstance(entries, list):
                        for fact in entries:
                            if isinstance(fact, dict):
                                yield fact


def rows_of(data: Dict[str, Any]) -> Optional[List[Any]]:
    for key in ROW_KEYS:
        value = data.get(key)
        if isinstance(value, list):
            return value
    return None


ISO_DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
# Date shapes a row may carry in a time field. A US feed writes MM/DD/YYYY; the day-first
# reading is tried only when the month-first one fails for some value.
MARKET_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y", "%Y%m%d")


def latest_market_time(values: List[str]) -> Optional[str]:
    """The latest time among raw strings, as an ISO date when every value parses as one.

    ISO strings order correctly as text and are returned unchanged. A US-format series does
    not: the text maximum of 01/02/1990 ... 12/04/2026 is 12/31/2025, the last day of the
    earlier year. Those values are parsed and the latest is returned in ISO form. A shape
    this function does not know falls back to the text maximum.
    """
    times = [value.strip() for value in values if value.strip()]
    if not times:
        return None
    if all(ISO_DATE_PREFIX_RE.match(value) for value in times):
        return max(times)
    for fmt in MARKET_DATE_FORMATS:
        try:
            parsed = [datetime.strptime(value, fmt) for value in times]
        except ValueError:
            continue
        return max(parsed).date().isoformat()
    return max(times)


def market_time_of(rows: List[Any]) -> Optional[str]:
    times = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        for field in TIME_FIELDS:
            value = row.get(field)
            if isinstance(value, str) and value.strip():
                times.append(value.strip())
                break
    return latest_market_time(times)


def parse_json(raw: bytes) -> Parsed:
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return Parsed("json", 0, None, f"not valid JSON: {exc}")
    problem = json_problem(data)
    if problem:
        return Parsed("json", 0, None, problem)
    if isinstance(data, list):
        return Parsed("json", len(data), market_time_of(data), None)
    if not isinstance(data, dict):
        return Parsed("json", 0, None, "the top-level JSON value is neither an object nor a list")
    rows = rows_of(data)
    if rows is not None:
        return Parsed("json", len(rows), market_time_of(rows) or market_time_of([data]), None)
    ends = sorted({fact["end"] for fact in iter_facts(data) if isinstance(fact.get("end"), str)})
    if ends:
        return Parsed("json", len(ends), ends[-1], None)
    return Parsed("json", 1 if data else 0, market_time_of([data]), None)


class VendorBars(NamedTuple):
    """What a vendor kline reader returns: the symbol the payload echoes, its bars as
    lists of string cells (date, open, close, high, low, volume, then the vendor's own),
    and the problem that makes the payload unusable, when there is one."""

    symbol: Optional[str]
    bars: List[List[str]]
    problem: Optional[str]


def eastmoney_kline(data: Any) -> VendorBars:
    """push2his: `{"rc": 0, "data": {"code": "NVDA", "klines": ["2024-01-02,492.44,...", ...]}}`.

    An identifier the host does not resolve answers `rc: 100` with `data: null` inside an
    HTTP 200, and a request with no date range answers `rc: 102`.
    """
    if not isinstance(data, dict):
        return VendorBars(None, [], "the top-level JSON value is not an object")
    code = data.get("rc")
    if code is not None and str(code) != "0":
        return VendorBars(None, [], f"the payload carries business code {code!r} and no series")
    payload = data.get("data")
    if not isinstance(payload, dict):
        return VendorBars(None, [], "the payload carries no data object; the identifier was not resolved by this source")
    symbol = payload.get("code") if isinstance(payload.get("code"), str) else None
    klines = payload.get("klines")
    if not isinstance(klines, list):
        return VendorBars(symbol, [], "the data object carries no klines list")
    return VendorBars(symbol, [row.split(",") for row in klines if isinstance(row, str)], None)


def tencent_kline(data: Any) -> VendorBars:
    """ifzq: `{"code": 0, "msg": "", "data": {"usNVDA.OQ": {"day": [["2024-01-02", ...], ...]}}}`.

    The host answers `code: 0` with an empty `day` list for an identifier it does not
    resolve, and says why a request was malformed in `msg`. The adjustment decides which
    array holds the bars; this registry's endpoint asks for the unadjusted `day`.
    """
    if not isinstance(data, dict):
        return VendorBars(None, [], "the top-level JSON value is not an object")
    message = data.get("msg")
    if message:
        return VendorBars(None, [], "the payload carries msg: " + quote_message(message))
    payload = data.get("data")
    if not isinstance(payload, dict):
        return VendorBars(None, [], "the payload carries no data object; a malformed request answers an empty list")
    bars: List[List[str]] = []
    symbol: Optional[str] = None
    for key, series in payload.items():
        if not isinstance(series, dict):
            continue
        for name in ("day", "qfqday", "hfqday"):
            rows = series.get(name)
            if isinstance(rows, list):
                symbol = symbol or key
                bars.extend(row for row in rows if isinstance(row, list))
    return VendorBars(symbol, bars, None)


# Feeds whose payload nests its rows in a shape the generic parser cannot see. Without a
# reader such a payload counts as one record with no market time, and an error payload
# counts as a success.
FEED_PARSERS: Dict[str, Callable[[Any], VendorBars]] = {
    "vendor-eastmoney-kline": eastmoney_kline,
    "vendor-tencent-kline": tencent_kline,
}


def parse_feed_json(feed_id: Optional[str], raw: bytes) -> Parsed:
    """Parse a JSON snapshot, by the feed's own reader when it declares one."""
    reader = FEED_PARSERS.get(feed_id or "")
    if reader is None:
        return parse_json(raw)
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return Parsed("json", 0, None, f"not valid JSON: {exc}")
    problem = json_problem(data)
    if problem:
        return Parsed("json", 0, None, problem)
    result = reader(data)
    if result.problem:
        return Parsed("json", 0, None, result.problem)
    dates = [bar[0].strip() for bar in result.bars if bar and isinstance(bar[0], str)]
    return Parsed("json", len(result.bars), latest_market_time(dates), None)


def payload_kind(feed: Dict[str, Any], body: bytes, content_type: str) -> Optional[str]:
    """The kind of a payload. A feed whose host mislabels its body declares the kind itself."""
    feed_id = feed.get("feed_id", "")
    if feed_id in DOCUMENT_FEEDS:
        return sniff_kind(body, content_type, allow_html=True)
    declared = FEED_KINDS.get(feed_id)
    return declared if declared else sniff_kind(body, content_type)


def decode_text(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def parse_csv(raw: bytes) -> Parsed:
    text = decode_text(raw)
    if not text.strip():
        return Parsed("csv", 0, None, None)
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        return Parsed("csv", 0, None, None)
    header = rows[0]
    width = len(header)
    data_rows = [row for row in rows[1:] if any(cell.strip() for cell in row)]
    for number, row in enumerate(data_rows, start=2):
        if len(row) != width:
            return Parsed("csv", 0, None, f"row {number} has {len(row)} cells and the header has {width}")
    column = next((i for i, name in enumerate(header) if name.strip().lower() in TIME_FIELDS), None)
    times = [row[column].strip() for row in data_rows if column is not None and row[column].strip()]
    return Parsed("csv", len(data_rows), latest_market_time(times), None)


def parse_payload(path: Path, kind: str, feed_id: Optional[str] = None) -> Parsed:
    """Read a snapshot file. The file is data: it is parsed, never executed.

    A document is not parsed here. Its bytes are counted, and reading its text is a
    separate step that treats what it says as data.
    """
    raw = path.read_bytes()
    if kind == "html":
        return Parsed("html", 1 if raw.strip() else 0, None, None)
    return parse_feed_json(feed_id, raw) if kind == "json" else parse_csv(raw)


# --------------------------------------------------------------------------------------
# snapshots and envelopes
# --------------------------------------------------------------------------------------


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat()


def params_digest(params: Dict[str, str]) -> str:
    canonical = "&".join(f"{key}={params[key]}" for key in sorted(params))
    return hashlib.sha1(canonical.encode("utf-8")).hexdigest()[:8]


def snapshot_name(params: Dict[str, str], moment: datetime, kind: Optional[str]) -> str:
    stamp = moment.strftime("%Y%m%dT%H%M%SZ")
    extension = {"json": "json", "csv": "csv", "html": "htm"}.get(kind or "", "bin")
    if not params:
        return f"{stamp}.{extension}"
    slug = "-".join(f"{key}-{params[key]}" for key in sorted(params))
    slug = re.sub(r"[^A-Za-z0-9._-]", "_", slug)[:60]
    return f"{stamp}-{slug}-{params_digest(params)}.{extension}"


def snapshot_dir(snapshot_root: Path, feed_id: str) -> Path:
    return snapshot_root / feed_id.replace("*", "_")


def write_snapshot(snapshot_root: Path, feed_id: str, params: Dict[str, str], moment: datetime, kind: Optional[str], body: bytes) -> Path:
    directory = snapshot_dir(snapshot_root, feed_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / snapshot_name(params, moment, kind)
    path.write_bytes(body)
    return path


def latest_snapshot(snapshot_root: Path, feed_id: str, params: Dict[str, str]) -> Optional[Path]:
    directory = snapshot_dir(snapshot_root, feed_id)
    if not directory.is_dir():
        return None
    # A sidecar carries its snapshot's stamp and digest and sorts after it, so `max`
    # would return the envelope file unless it is excluded by name.
    candidates = [
        p.name for p in directory.iterdir()
        if p.is_file() and STAMP_RE.match(p.name) and not p.name.endswith(SIDECAR_SUFFIX)
    ]
    if params:
        suffix = "-" + params_digest(params) + "."
        names = [name for name in candidates if suffix in name]
    else:
        names = [name for name in candidates if re.match(r"^\d{8}T\d{6}Z\.(json|csv|htm|bin)$", name)]
    return directory / max(names) if names else None


def sidecar_path(snapshot: Path) -> Path:
    return snapshot.with_name(snapshot.name + SIDECAR_SUFFIX)


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def base_envelope(feed: Dict[str, Any], url: Optional[str], as_of: Optional[str]) -> Dict[str, Any]:
    return {
        "feed_id": feed.get("feed_id"),
        "url": redact_url(url) if url else None,
        "fetched_at": None,
        "as_of": as_of,
        "error": None,
        "missing": [],
        "not_retrieved": [],
        "pointer": None,
        "periods": 0,
        "source": None,
        "sha256": None,
        "licence": feed.get("licence"),
        "snapshot": None,
        "state": "failed",
        "freshness": "Unavailable",
        "retrieval": None,
    }


def finish(envelope: Dict[str, Any], state: str, exit_code: int) -> Tuple[Dict[str, Any], int]:
    """Set the state and the freshness grade the state implies."""
    envelope["state"] = state
    if state == "ok":
        envelope["freshness"] = None if envelope["fetched_at"] and envelope["as_of"] else "Undated"
    else:
        envelope["freshness"] = "Unavailable"
    return envelope, exit_code


def body_snippet(body: bytes) -> str:
    text = decode_text(body).strip().replace("\n", " ")
    return text[:200]


# --------------------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------------------


def command_feeds(args: argparse.Namespace, *, registry: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
    feeds = [feed for feed in registry.get("feeds", []) if isinstance(feed, dict)]
    if args.market:
        if args.market not in registry.get("markets", []):
            raise UsageError(f"unknown market {args.market!r}; the registry declares {', '.join(registry.get('markets', []))}")
        feeds = [feed for feed in feeds if feed.get("market") == args.market]
    if args.status:
        if args.status not in registry.get("status_values", []):
            raise UsageError(f"unknown status {args.status!r}; the registry declares {', '.join(registry.get('status_values', []))}")
        feeds = [feed for feed in feeds if feed.get("status") == args.status]
    return {"count": len(feeds), "feeds": feeds}, EXIT_OK


def fetch_offline(
    feed: Dict[str, Any],
    params: Dict[str, str],
    url: Optional[str],
    as_of: Optional[str],
    snapshot_root: Path,
) -> Tuple[Dict[str, Any], int]:
    """Replay the latest snapshot for these parameters, or report that there is none."""
    feed_id = feed["feed_id"]
    snapshot = latest_snapshot(snapshot_root, feed_id, params)
    if snapshot is None:
        envelope = base_envelope(feed, url, as_of)
        envelope["retrieval"] = "snapshot"
        envelope["error"] = "offline, and no snapshot exists for these parameters"
        envelope["not_retrieved"] = [{"field": feed_id, "reason": "host not contacted (--offline)"}]
        return finish(envelope, "failed", EXIT_FETCH_FAILED)
    sidecar = sidecar_path(snapshot)
    if sidecar.is_file():
        stored = json.loads(sidecar.read_text(encoding="utf-8"))
        envelope = stored.get("envelope", stored)
        envelope["retrieval"] = "snapshot"
        return envelope, int(stored.get("exit_code", EXIT_OK))
    envelope = base_envelope(feed, url, as_of)
    envelope["retrieval"] = "snapshot"
    envelope["snapshot"] = display_path(snapshot)
    raw = snapshot.read_bytes()
    envelope["sha256"] = hashlib.sha256(raw).hexdigest()
    envelope["source"] = {
        "host": urllib.parse.urlsplit(url).netloc if url else None,
        "dataset": feed_id,
        "tier": feed.get("tier"),
    }
    document = feed_id in DOCUMENT_FEEDS
    kind = payload_kind(feed, raw, "")
    if kind is None:
        envelope["error"] = "the snapshot is not an HTML document" if document else "the snapshot is neither JSON nor CSV"
        return finish(envelope, "unrecognized", EXIT_UNRECOGNIZED)
    parsed = parse_payload(snapshot, kind, feed_id)
    envelope["periods"] = parsed.periods
    if not as_of:
        envelope["as_of"] = parsed.market_time
    if parsed.problem:
        envelope["error"] = parsed.problem
        return finish(envelope, "unrecognized", EXIT_UNRECOGNIZED)
    return finish(envelope, "ok" if parsed.periods else "empty", EXIT_OK)


def classify_404(
    feed: Dict[str, Any],
    params: Dict[str, str],
    envelope: Dict[str, Any],
    *,
    registry: Dict[str, Any],
    environ: Dict[str, str],
    allow_disabled: bool,
    timeout: float,
    max_bytes: int,
    opener: Callable[..., Response],
    limiter: RateLimiter,
    sleeper: Callable[[float], None],
) -> Tuple[Dict[str, Any], int]:
    """A 404 is absent, empty, or an unresolved identifier. The control call decides."""
    feed_id = feed["feed_id"]
    kind = RESOURCE_KIND.get(feed_id, "resource")
    if kind == "tag":
        control_id, shared = CONTROL_FEED[feed_id]
        control = feeds_by_id(registry).get(control_id)
        control_params = {key: params[key] for key in shared if key in params}
        if control is None or not control_params:
            envelope["error"] = "HTTP 404, and no control call is available to classify it"
            return finish(envelope, "failed", EXIT_FETCH_FAILED)
        control_url = build_url(control["endpoint"], control_params)
        headers = check_policy(control, environ, allow_disabled)
        limiter.wait(urllib.parse.urlsplit(control_url).netloc, min_interval(control.get("rate_limit")))
        try:
            response, _ = get_with_retry(control_url, headers, timeout=timeout, max_bytes=max_bytes, opener=opener, sleeper=sleeper)
        except FetchError as exc:
            envelope["error"] = f"HTTP 404, and the control call failed, so the 404 cannot be classified: {exc}"
            return finish(envelope, "failed", EXIT_FETCH_FAILED)
        if response.status == 404:
            kind = "identifier"
            params = control_params
        elif response.status == 200:
            tag = f"{params.get('taxonomy', '')}:{params.get('tag', '')}".strip(":")
            envelope["not_retrieved"] = [
                {
                    "field": tag or feed_id,
                    "reason": "not published by this source: the filer resolves and has never reported this tag (HTTP 404)",
                }
            ]
            envelope["pointer"] = "the filing text: search the filing for the item before concluding it does not exist"
            return finish(envelope, "absent", EXIT_OK)
        else:
            envelope["error"] = f"HTTP 404, and the control call answered HTTP {response.status}"
            return finish(envelope, "failed", EXIT_FETCH_FAILED)
    if kind == "identifier":
        envelope["missing"] = [f"{key}={params[key]}" for key in sorted(params)]
        envelope["error"] = "HTTP 404: the identifier was not resolved by this source"
        return finish(envelope, "unrecognized", EXIT_UNRECOGNIZED)
    envelope["not_retrieved"] = [{"field": feed_id, "reason": "not published by this source (HTTP 404)"}]
    envelope["pointer"] = "the issuer filing, the exchange record, or the issuer IR page that carries the figure"
    return finish(envelope, "absent", EXIT_OK)


def command_fetch(
    args: argparse.Namespace,
    *,
    registry: Dict[str, Any],
    snapshot_root: Path,
    environ: Optional[Dict[str, str]] = None,
    opener: Callable[..., Response] = http_get,
    limiter: Optional[RateLimiter] = None,
    sleeper: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = now_utc,
) -> Tuple[Dict[str, Any], int]:
    environ = os.environ if environ is None else environ
    limiter = RateLimiter() if limiter is None else limiter
    feed = feeds_by_id(registry).get(args.feed_id)
    if feed is None:
        raise UsageError(f"unknown feed id {args.feed_id!r}; run `feeds` to list the registry")
    if args.as_of and not DATE_RE.match(args.as_of):
        raise UsageError(f"--as-of expects YYYY-MM-DD, got {args.as_of!r}")
    params = parse_params(args.param, args.feed_id)
    if args.offline:
        try:
            url = build_url(feed.get("endpoint", ""), params)
        except RefusedError:
            url = None
        return fetch_offline(feed, params, url, args.as_of, snapshot_root)
    url = build_url(feed.get("endpoint", ""), params)

    headers = check_policy(feed, environ, args.allow_disabled)
    host = urllib.parse.urlsplit(url).netloc
    limiter.wait(host, min_interval(feed.get("rate_limit")))
    envelope = base_envelope(feed, url, args.as_of)
    envelope["retrieval"] = "network"
    envelope["source"] = {"host": host, "dataset": feed["feed_id"], "tier": feed.get("tier")}
    try:
        response, attempts = get_with_retry(
            url, headers, timeout=args.timeout, max_bytes=args.max_bytes, opener=opener, sleeper=sleeper
        )
    except FetchError as exc:
        envelope["error"] = str(exc)
        envelope["not_retrieved"] = [{"field": feed["feed_id"], "reason": "host still down after bounded retries"}]
        return finish(envelope, "failed", EXIT_FETCH_FAILED)
    sys.stderr.write(f"{TOOL}: {feed['feed_id']} answered HTTP {response.status} on attempt {attempts}\n")

    if response.truncated:
        envelope["error"] = f"the payload is larger than --max-bytes ({args.max_bytes})"
        return finish(envelope, "failed", EXIT_FETCH_FAILED)
    if response.status == 404:
        return classify_404(
            feed,
            params,
            envelope,
            registry=registry,
            environ=environ,
            allow_disabled=args.allow_disabled,
            timeout=args.timeout,
            max_bytes=args.max_bytes,
            opener=opener,
            limiter=limiter,
            sleeper=sleeper,
        )
    if response.status == 204:
        envelope["fetched_at"] = iso(now())
        return finish(envelope, "empty", EXIT_OK)
    if response.status != 200:
        envelope["error"] = f"HTTP {response.status}: {body_snippet(response.body)}".rstrip(": ")
        envelope["not_retrieved"] = [{"field": feed["feed_id"], "reason": f"the host answered HTTP {response.status}"}]
        return finish(envelope, "failed", EXIT_FETCH_FAILED)

    moment = now()
    content_type = response.headers.get("content-type", "")
    document = feed["feed_id"] in DOCUMENT_FEEDS
    kind = payload_kind(feed, response.body, content_type)
    snapshot = write_snapshot(snapshot_root, feed["feed_id"], params, moment, kind, response.body)
    envelope["snapshot"] = display_path(snapshot)
    envelope["sha256"] = hashlib.sha256(response.body).hexdigest()
    envelope["fetched_at"] = iso(moment)
    if kind is None:
        envelope["error"] = f"the response is {content_type or 'of an unknown type'} and " + (
            "is not an HTML document" if document else "is neither JSON nor CSV"
        )
        result = finish(envelope, "unrecognized", EXIT_UNRECOGNIZED)
    else:
        parsed = parse_payload(snapshot, kind, feed["feed_id"])
        envelope["periods"] = parsed.periods
        if not args.as_of:
            envelope["as_of"] = parsed.market_time
        if parsed.problem:
            envelope["error"] = parsed.problem
            result = finish(envelope, "unrecognized", EXIT_UNRECOGNIZED)
        else:
            result = finish(envelope, "ok" if parsed.periods else "empty", EXIT_OK)
    stored = {"exit_code": result[1], "envelope": result[0]}
    sidecar_path(snapshot).write_text(json.dumps(stored, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stderr.write(f"{TOOL}: wrote {envelope['snapshot']}\n")
    return result


def probe_params(feed_id: str, moment: datetime) -> Optional[Dict[str, str]]:
    probe = PROBES.get(feed_id)
    if probe is None:
        return None
    return {key: value.replace("{year}", str(moment.year)) for key, value in probe.items()}


def command_health(
    args: argparse.Namespace,
    *,
    registry: Dict[str, Any],
    registry_path: Path,
    catalogue_path: Optional[Path],
    health_path: Path,
    environ: Optional[Dict[str, str]] = None,
    opener: Callable[..., Response] = http_get,
    limiter: Optional[RateLimiter] = None,
    sleeper: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = now_utc,
) -> Tuple[Dict[str, Any], int]:
    """Check the enabled feeds. A feed that answers is marked verified with today's date.

    A disabled feed is checked only when it is named and `--allow-disabled` is passed. Its
    check date is recorded and its status is left as it is: a vendor endpoint stays off
    until its licence is established.
    """
    if args.offline:
        raise UsageError("health needs the network; --offline cannot check a feed")
    if args.allow_disabled and not args.feed_id:
        raise UsageError("--allow-disabled checks the feeds named by --feed-id")
    environ = os.environ if environ is None else environ
    limiter = RateLimiter() if limiter is None else limiter
    known = feeds_by_id(registry)
    if args.feed_id:
        unknown = [feed_id for feed_id in args.feed_id if feed_id not in known]
        if unknown:
            raise UsageError("unknown feed id " + ", ".join(unknown))
        selected = [known[feed_id] for feed_id in args.feed_id]
    else:
        selected = [feed for feed in known.values() if feed.get("status") in ENABLED_STATUSES]

    moment = now()
    results = []
    verified: Dict[str, Dict[str, Any]] = {}
    recorded: Dict[str, Dict[str, Any]] = {}
    for feed in selected:
        feed_id = feed["feed_id"]
        entry: Dict[str, Any] = {"feed_id": feed_id, "checked_at": iso(now()), "state": "failed", "http_status": None, "url": None, "error": None}
        results.append(entry)
        params = probe_params(feed_id, moment)
        try:
            if params is None:
                raise RefusedError(f"{feed_id} has no known-positive probe in this tool")
            url = build_url(feed.get("endpoint", ""), feed_params(feed_id, params))
            headers = check_policy(feed, environ, args.allow_disabled)
        except LensDataError as exc:
            entry["state"] = "refused" if isinstance(exc, RefusedError) else "unconfigured"
            entry["error"] = str(exc)
            continue
        entry["url"] = redact_url(url)
        limiter.wait(urllib.parse.urlsplit(url).netloc, min_interval(feed.get("rate_limit")))
        try:
            response, _ = get_with_retry(
                url, headers, timeout=args.timeout, max_bytes=args.probe_bytes, opener=opener, sleeper=sleeper
            )
        except FetchError as exc:
            entry["error"] = str(exc)
            continue
        entry["http_status"] = response.status
        if response.status == 404:
            entry["state"] = "absent"
            entry["error"] = "HTTP 404: the probe identifier was not resolved"
        elif response.status != 200:
            entry["error"] = f"HTTP {response.status}: {body_snippet(response.body)}".rstrip(": ")
        elif payload_kind(feed, response.body, response.headers.get("content-type", "")) is None:
            entry["state"] = "unrecognized"
            entry["error"] = (
                "the response is not an HTML document" if feed_id in DOCUMENT_FEEDS else "the response is neither JSON nor CSV"
            )
        else:
            parsed = parse_feed_json(feed_id, response.body) if feed_id in FEED_PARSERS else None
            if parsed is not None and (parsed.problem or not parsed.periods):
                entry["state"] = "unrecognized" if parsed.problem else "empty"
                entry["error"] = parsed.problem or "the probe returned no rows"
            else:
                entry["state"] = "ok"
                if feed.get("status") == "disabled":
                    recorded[feed_id] = {"last_checked": moment.date().isoformat()}
                else:
                    verified[feed_id] = {"last_checked": moment.date().isoformat(), "status": "verified"}

    updates = {**verified, **recorded}
    if updates:
        update_registry_rows(registry_path, updates)
        if catalogue_path is not None and catalogue_path.is_file():
            update_catalogue_rows(catalogue_path, updates, list(registry.get("columns", [])))
        else:
            sys.stderr.write(f"{TOOL}: no catalogue to sync; update the registry tables by hand\n")
    report = {
        "checked_at": iso(moment),
        "checked": len(results),
        "ok": sum(1 for entry in results if entry["state"] == "ok"),
        "verified": sorted(verified),
        "recorded": sorted(recorded),
        "feeds": results,
    }
    health_path.parent.mkdir(parents=True, exist_ok=True)
    health_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report, EXIT_OK


# --------------------------------------------------------------------------------------
# point-in-time stitching
# --------------------------------------------------------------------------------------


class Dated(NamedTuple):
    start: Optional[date]
    end: date
    filed: date
    value: float
    identifier: str


def iso_date(value: str) -> date:
    return date.fromisoformat(value.strip())


def concept_facts(payload: Dict[str, Any], concept: str) -> List[Dated]:
    """Every dated fact of one taxonomy:tag concept in a companyfacts payload."""
    taxonomy, _, tag = concept.partition(":")
    try:
        units = payload["facts"][taxonomy][tag]["units"]
    except (KeyError, TypeError):
        return []
    if not isinstance(units, dict):
        return []
    entries = max(units.values(), key=lambda items: len(items) if isinstance(items, list) else 0, default=[])
    facts: List[Dated] = []
    for entry in entries if isinstance(entries, list) else []:
        value = entry.get("val") if isinstance(entry, dict) else None
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        try:
            end = iso_date(entry["end"])
            filed = iso_date(entry["filed"])
            start = iso_date(entry["start"]) if entry.get("start") else None
        except (KeyError, TypeError, ValueError):
            continue
        identifier = f"{concept}|{entry.get('start', '')}|{entry['end']}|{entry['filed']}|{entry.get('accn', '')}"
        facts.append(Dated(start, end, filed, float(value), identifier))
    return facts


def latest_by_period(facts: List[Dated], cutoff: date, flow: bool) -> Dict[Tuple[Optional[date], date], Dated]:
    """The fact known at the cutoff for each period: the one filed last, not the one filed first.

    A later restatement adds a second fact for one period. At a date before the restatement
    was filed, the earlier fact is the one a holder could have seen.
    """
    latest: Dict[Tuple[Optional[date], date], Dated] = {}
    for fact in facts:
        if fact.filed > cutoff or fact.end > cutoff or (flow and fact.start is None):
            continue
        key = (fact.start, fact.end)
        current = latest.get(key)
        if current is None or (fact.filed, fact.identifier) > (current.filed, current.identifier):
            latest[key] = fact
    return latest


def quarter_values(facts: List[Dated], cutoff: date) -> Dict[date, Tuple[float, List[str], date]]:
    """Single-quarter values known at the cutoff, keyed by period end.

    A fact whose duration is one quarter is that quarter, so a first-quarter year-to-date
    figure needs no reconstruction. A longer year-to-date fact yields its quarter as the
    difference from the previous year-to-date fact with the same start, when that previous
    fact ends one quarter earlier. A gap in the chain leaves the quarter missing.
    """
    quarters: Dict[date, Tuple[float, List[str], date]] = {}
    by_start: Dict[Optional[date], List[Dated]] = defaultdict(list)
    for fact in latest_by_period(facts, cutoff, flow=True).values():
        by_start[fact.start].append(fact)
        if fact.start is not None and QUARTER_MIN_DAYS <= (fact.end - fact.start).days <= QUARTER_MAX_DAYS:
            quarters[fact.end] = (fact.value, [fact.identifier], fact.filed)
    for items in by_start.values():
        items.sort(key=lambda fact: fact.end)
        for previous, fact in zip(items, items[1:]):
            if fact.end in quarters or previous.start is None or fact.start is None:
                continue
            if QUARTER_MIN_DAYS <= (fact.end - previous.end).days <= QUARTER_MAX_DAYS:
                quarters[fact.end] = (
                    fact.value - previous.value,
                    [fact.identifier, previous.identifier],
                    max(fact.filed, previous.filed),
                )
    return quarters


def trailing_twelve(quarters: Dict[date, Tuple[float, List[str], date]]) -> Optional[Tuple[float, List[str], date]]:
    """The sum of the latest four consecutive quarters, or None when fewer are known."""
    if not quarters:
        return None
    end = max(quarters)
    total = 0.0
    identifiers: List[str] = []
    known: Optional[date] = None
    for step in range(4):
        entry = quarters.get(end)
        if entry is None:
            return None
        value, ids, filed = entry
        total += value
        identifiers.extend(ids)
        known = filed if known is None else max(known, filed)
        if step == 3:
            break
        earlier = [candidate for candidate in quarters if QUARTER_MIN_DAYS <= (end - candidate).days <= QUARTER_MAX_DAYS]
        if not earlier:
            return None
        end = max(earlier)
    return total, identifiers, known


def shares_outstanding(payload: Dict[str, Any], cutoff: date) -> Optional[Tuple[float, str, Dated]]:
    """The cover-page share count known at the cutoff, else the latest diluted weighted average.

    The cover-page count is a point-in-time number and is the market-cap share count.
    The weighted average is a period average that belongs to the EPS denominator; it is a
    fallback here and the basis says so.
    """
    cover = [fact for fact in concept_facts(payload, SHARES_TAG) if fact.filed <= cutoff and fact.end <= cutoff]
    if cover:
        fact = max(cover, key=lambda item: (item.filed, item.end))
        return fact.value, "dei-cover-page", fact
    diluted = [fact for fact in concept_facts(payload, DILUTED_SHARES_TAG) if fact.filed <= cutoff and fact.end <= cutoff]
    if diluted:
        fact = max(diluted, key=lambda item: (item.end, item.filed))
        return fact.value, "weighted-average-diluted-fallback", fact
    return None


class Split(NamedTuple):
    """One change of share-count basis, from the older basis to the newer one."""

    date: date  # the first price date on the new basis, or the filing date of the first count on it
    ratio: float  # shares on the new basis per share on the old basis
    source: str  # "declared", "price-gap", or "count-jump"
    before: Optional[date]  # cover date of the last count on the old basis
    after: Optional[date]  # cover date of the first count on the new basis
    confirmed_at: Optional[date]  # filing date of the first count on the new basis
    price_factor: Optional[float]  # the single-day price move that matched the jump


class Suspect(NamedTuple):
    """A basis change the tool could not confirm, and the dates whose rows it puts in doubt."""

    since: Optional[date]  # the first row date in doubt; None when every earlier row is in doubt too
    until: date  # a share count or EPS figure filed before this date may be on the older basis
    reason: str


def cover_count_series(payload: Dict[str, Any]) -> List[Dated]:
    """The cover-page share count of each cover date, the latest filed for that date.

    Unlike a row's figures this reads the whole snapshot. A split is an event a holder
    saw on its date, and the count that confirms it is often filed after an `--as-of`
    that falls between the two; no row uses a count filed after its own date.
    """
    latest: Dict[date, Dated] = {}
    for fact in concept_facts(payload, SHARES_TAG):
        if fact.value <= 0:
            continue
        current = latest.get(fact.end)
        if current is None or (fact.filed, fact.identifier) > (current.filed, current.identifier):
            latest[fact.end] = fact
    return [latest[day] for day in sorted(latest)]


def simple_ratio(value: float) -> Optional[float]:
    """The split-like fraction n/m closest to `value`, when within the snap tolerance.

    A candidate has n and m at most 20 and the smaller of the two at most 5, which covers
    the ratios splits are declared in (2:1, 3:2, 4:3, 5:4, 8:5, 10:1, 20:1, and their
    inverses) and leaves out fractions no filer announces, such as 13:8.
    """
    best: Optional[float] = None
    for numerator in range(1, 21):
        for denominator in range(1, 21):
            if numerator == denominator or min(numerator, denominator) > 5:
                continue
            candidate = numerator / denominator
            if abs(candidate / value - 1) > SPLIT_SNAP_TOLERANCE:
                continue
            if best is None or abs(candidate - value) < abs(best - value):
                best = candidate
    return best


def matching_price_gap(
    prices: List[Tuple[date, float]], jump: float, low: date, high: date
) -> Optional[Tuple[date, float]]:
    """The single-day price move inside (low, high] whose implied ratio is closest to a count jump.

    A split moves the price by about 1/jump on one day. The day that matches best is a
    match only inside the tolerance, so a count jump and a price move of different sizes
    do not pair up.
    """
    best: Optional[Tuple[date, float]] = None
    best_distance: Optional[float] = None
    for (_, previous), (day, price) in zip(prices, prices[1:]):
        if day <= low or day > high or previous <= 0 or price <= 0:
            continue
        factor = price / previous
        if 1 / SPLIT_GAP_FACTOR < factor < SPLIT_GAP_FACTOR:
            continue
        distance = abs((1 / factor) / jump - 1)
        if best_distance is None or distance < best_distance:
            best, best_distance = (day, factor), distance
    if best is None or best_distance is None or best_distance > SPLIT_MATCH_TOLERANCE:
        return None
    return best


def resolve_splits(
    payload: Dict[str, Any],
    prices: List[Tuple[date, float]],
    declared: Optional[List[Tuple[date, float]]],
    price_basis: str,
) -> Tuple[List[Split], List[Suspect], List[str]]:
    """The splits the rows are restated for, the basis changes the tool could not confirm, and warnings.

    `declared` is None when the tool detects splits, a list when the caller states them,
    and an empty list when the caller states there are none. Detection pairs each jump
    in the cover-page count with a single-day price move of about the inverse factor
    between the earlier count's cover date and the later count's filing date; the ratio
    is the count jump, snapped to a simple fraction, because the day's own return makes
    the price gap a noisy measure of it.
    """
    splits: List[Split] = []
    suspects: List[Suspect] = []
    warnings: List[str] = []
    if declared is not None:
        splits = [Split(day, ratio, "declared", None, None, None, None) for day, ratio in declared]
        splits.sort(key=lambda split: split.date)
        return splits, suspects, warnings
    counts = cover_count_series(payload)
    matched: List[date] = []
    for earlier, later in zip(counts, counts[1:]):
        jump = later.value / earlier.value
        if not (jump >= SPLIT_JUMP_FACTOR or jump <= 1 / SPLIT_JUMP_FACTOR):
            continue
        ratio = simple_ratio(jump) or jump
        if price_basis == "adjusted":
            splits.append(Split(later.filed, ratio, "count-jump", earlier.end, later.end, later.filed, None))
            continue
        gap = matching_price_gap(prices, jump, earlier.end, later.filed)
        if gap is None:
            suspects.append(
                Suspect(
                    None,
                    later.filed,
                    f"the cover-page share count changed {jump:.4g}x between {earlier.end} and {later.end} and no "
                    f"single-day price move matches it, so every row that uses a share count or EPS figure filed "
                    f"before {later.filed} is basis_unverified; pass --splits DATE:RATIO if it was a split, "
                    f"--price-basis adjusted if the prices are adjusted, or --splits none if it was not a split",
                )
            )
            continue
        splits.append(Split(gap[0], ratio, "price-gap", earlier.end, later.end, later.filed, gap[1]))
        matched.append(gap[0])
    if price_basis == "adjusted":
        warnings.append(
            "adjusted prices are taken to be on the basis of the latest share count in the snapshot; "
            "every earlier count and EPS figure is restated to it"
        )
        return splits, suspects, warnings
    share_filings = {
        fact.filed for tag in (SHARES_TAG, DILUTED_SHARES_TAG) for fact in concept_facts(payload, tag)
    }
    for (_, previous), (day, price) in zip(prices, prices[1:]):
        if previous <= 0 or price <= 0 or day in matched:
            continue
        factor = price / previous
        if 1 / SPLIT_UNEXPLAINED_FACTOR < factor < SPLIT_UNEXPLAINED_FACTOR:
            continue
        if factor <= 1 / SPLIT_UNEXPLAINED_FACTOR and not any(filed > day for filed in share_filings):
            suspects.append(
                Suspect(
                    day,
                    day,
                    f"the price fell to {factor:.4g}x on {day} and the snapshot has no share count filed after "
                    f"that date, so every row from {day} that uses a share count or EPS figure filed before "
                    f"{day} is basis_unverified; pass --splits {day}:{1 / factor:.4g} if it was a split, or "
                    f"--splits none if it was not",
                )
            )
            continue
        warnings.append(
            f"a single-day price move of {factor:.4g}x on {day} is not explained by the cover-page share count; "
            f"pass --splits {day}:{1 / factor:.4g} if it was a split"
        )
    return splits, suspects, warnings


def split_record(split: Split) -> Dict[str, Any]:
    return {
        "date": split.date.isoformat(),
        "ratio": split.ratio,
        "source": split.source,
        "before": split.before.isoformat() if split.before else None,
        "after": split.after.isoformat() if split.after else None,
        "confirmed_at": split.confirmed_at.isoformat() if split.confirmed_at else None,
        "price_factor": split.price_factor,
    }


def restate(
    fact: Dated, kind: str, day: date, splits: List[Split], price_basis: str
) -> Tuple[Dated, List[Split]]:
    """A fact on the price's basis, and the splits that were applied to it.

    `kind` is "cover" for a cover-page share count, "period" for a weighted average, and
    "eps" for an earnings-per-share figure; a share count is multiplied by the split
    ratio and an EPS figure is divided by it. Net income is not restated: a split does
    not change it.

    With unadjusted prices a figure is restated only for a split that was filed after
    the figure and no later than the row's date, so each row stays on the basis of its
    own price. With adjusted prices every figure is restated to the latest basis in the
    snapshot.
    """
    factor = 1.0
    applied: List[Split] = []
    for split in splits:
        if price_basis == "adjusted":
            if kind == "cover":
                boundary = split.after if split.after is not None else split.date
                older = fact.end < boundary
            else:
                older = fact.filed < split.date
        else:
            older = fact.filed < split.date <= day
        if older:
            factor *= split.ratio
            applied.append(split)
    if not applied:
        return fact, applied
    value = fact.value / factor if kind == "eps" else fact.value * factor
    return fact._replace(value=value, identifier=f"{fact.identifier}|split-adjusted/{factor:g}"), applied


def filed_of(identifier: str) -> date:
    """The filing date inside a fact identifier built by `concept_facts`."""
    return iso_date(identifier.split("|")[3])


def parse_split(value: str) -> Tuple[date, float]:
    """`DATE:RATIO` or `DATE=N:M`, for example 2024-06-10:10 or 2024-06-10=10:1."""
    text = value.strip()
    if "=" in text:
        day_text, ratio_text = text.split("=", 1)
    elif ":" in text:
        day_text, ratio_text = text.split(":", 1)
    else:
        raise UsageError(f"--splits expects DATE:RATIO or DATE=N:M, got {value!r}")
    if not DATE_RE.match(day_text.strip()):
        raise UsageError(f"--splits expects a YYYY-MM-DD date, got {value!r}")
    ratio_text = ratio_text.strip()
    try:
        if ":" in ratio_text:
            numerator, denominator = ratio_text.split(":", 1)
            ratio = float(numerator) / float(denominator)
        else:
            ratio = float(ratio_text)
    except (ValueError, ZeroDivisionError):
        raise UsageError(f"--splits expects a positive ratio, got {value!r}") from None
    if not math.isfinite(ratio) or ratio <= 0:
        raise UsageError(f"--splits expects a positive ratio, got {value!r}")
    return iso_date(day_text), ratio


def build_pit(
    payload: Dict[str, Any],
    prices: List[Tuple[date, float]],
    ni_tags: List[str],
    as_of: Optional[date] = None,
    pe_method: str = "market-cap",
    price_basis: str = "unadjusted",
    declared_splits: Optional[List[Tuple[date, float]]] = None,
    price_source: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Pair every price date with the earnings and the share count known on that date.

    The market-cap method computes PE = price x shares / TTM net income; its `ttm_eps`
    column is that net income over the share count, a derived helper and not a reported
    EPS. The EPS method sums the four reported quarterly diluted EPS figures, each on its
    own weighted average, and PE = price / that sum.

    Share-count basis. A split that the price series confirms restates a count or EPS
    figure filed before it on the rows dated from the price gap onward, so the price and
    the count are on one basis. A count jump no price move confirms, and a halved price
    on a day the snapshot has no later count for, leave the rows that use the older
    figures `basis_unverified` with no multiple.

    `price_source` names the record the prices came from, such as
    `vendor-eastmoney-kline@sha256:ab12cd34`, and is written into every row's basis.
    """
    if pe_method not in ("market-cap", "eps"):
        raise UsageError(f"unknown --pe-method {pe_method!r}")
    if price_basis not in ("unadjusted", "adjusted"):
        raise UsageError(f"unknown --price-basis {price_basis!r}")
    if price_source is not None and not PRICE_SOURCE_RE.match(price_source):
        raise UsageError(
            "--price-source expects a record name such as vendor-eastmoney-kline@sha256:ab12cd34, "
            "with no spaces or semicolons"
        )
    facts_by_tag = {tag: concept_facts(payload, tag) for tag in ni_tags}
    eps_facts = concept_facts(payload, EPS_TAG) if pe_method == "eps" else []
    visible = [(day, price) for day, price in prices if as_of is None or day <= as_of]
    splits, suspects, split_warnings = resolve_splits(payload, visible, declared_splits, price_basis)
    rows: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {}
    flagged: List[Suspect] = []
    for day, price in visible:
        cutoff = day if as_of is None else min(day, as_of)
        row: Dict[str, Any] = {
            "date": day.isoformat(),
            "price": price,
            "ttm_ni": None,
            "shares": None,
            "ttm_eps": None,
            "pe": None,
            "known_at": None,
            "status": "missing:ttm",
            "basis": "",
            "fact_ids": "",
        }
        identifiers: List[str] = []
        basis_identifiers: List[str] = []
        known: Optional[date] = None
        basis: List[str] = ["price=" + price_source] if price_source else []
        active = splits if price_basis == "adjusted" else [split for split in splits if split.date <= day]
        ttm = None
        tag_used = None
        for tag in ni_tags:
            ttm = trailing_twelve(quarter_values(facts_by_tag[tag], cutoff))
            if ttm is not None:
                tag_used = tag
                break
        if ttm is not None:
            row["ttm_ni"] = ttm[0]
            identifiers.extend(ttm[1])
            known = ttm[2]
            basis.append("ni=" + str(tag_used))
        shares = shares_outstanding(payload, cutoff)
        if shares is not None:
            kind = "cover" if shares[1] == "dei-cover-page" else "period"
            fact, applied = restate(shares[2], kind, day, active, price_basis)
            row["shares"] = fact.value
            identifiers.append(fact.identifier)
            basis_identifiers.append(fact.identifier)
            known = fact.filed if known is None else max(known, fact.filed)
            basis.append("shares=" + shares[1])
            basis.extend(dict.fromkeys(f"split-adjusted={split.ratio:g}@{split.date.isoformat()}" for split in applied))
        if pe_method == "market-cap":
            if ttm is None:
                row["status"] = "missing:ttm"
            elif shares is None or row["shares"] <= 0:
                row["status"] = "missing:shares"
            elif ttm[0] <= 0:
                row["status"] = "non-positive-earnings"
            else:
                row["ttm_eps"] = ttm[0] / row["shares"]
                row["pe"] = price * row["shares"] / ttm[0]
                row["status"] = "ok"
                basis.append("pe=price*shares/ttm_ni")
        else:
            if active:
                restated = [restate(fact, "eps", day, active, price_basis) for fact in eps_facts]
                applied_by_id = {fact.identifier: applied for fact, applied in restated}
                facts_for_day = [fact for fact, _ in restated]
            else:
                applied_by_id = {}
                facts_for_day = eps_facts
            eps = trailing_twelve(quarter_values(facts_for_day, cutoff))
            if eps is None:
                row["status"] = "missing:eps"
            elif eps[0] <= 0:
                row["status"] = "non-positive-earnings"
            else:
                row["ttm_eps"] = eps[0]
                row["pe"] = price / eps[0]
                row["status"] = "ok"
                identifiers.extend(eps[1])
                basis_identifiers.extend(eps[1])
                known = eps[2] if known is None else max(known, eps[2])
                basis.append("pe=price/ttm_diluted_eps;eps=" + EPS_TAG)
                basis.extend(
                    dict.fromkeys(
                        f"split-adjusted={split.ratio:g}@{split.date.isoformat()}"
                        for identifier in eps[1]
                        for split in applied_by_id.get(identifier, [])
                    )
                )
        # With unadjusted prices a row dated after a split is on a share basis that many
        # times the basis of the series' first row; the chart reads the token to compare
        # the two ends of a window.
        passed = [split for split in splits if split.date <= day]
        if passed and price_basis == "unadjusted":
            factor = 1.0
            for split in passed:
                factor *= split.ratio
            basis.append(f"after-split={factor:g}@{passed[-1].date.isoformat()}")
        if row["status"] == "ok" and suspects:
            filed_dates = [filed_of(identifier) for identifier in basis_identifiers]
            for suspect in suspects:
                if (suspect.since is None or day >= suspect.since) and any(
                    filed < suspect.until for filed in filed_dates
                ):
                    row["status"] = "basis_unverified"
                    row["pe"] = None
                    row["ttm_eps"] = None
                    basis.append("basis-unverified")
                    if suspect not in flagged:
                        flagged.append(suspect)
                    break
        row["known_at"] = known.isoformat() if known else None
        row["basis"] = ";".join(basis)
        row["fact_ids"] = ";".join(identifiers)
        counts[row["status"]] = counts.get(row["status"], 0) + 1
        rows.append(row)
    if not rows:
        raise UsageError("no price date is at or before --as-of")
    # A basis change that puts no row in doubt, such as a split before the price series
    # starts, is not reported: the warning would describe rows that do not exist.
    warnings: List[str] = list(split_warnings)
    warnings.extend(suspect.reason for suspect in flagged)
    for split in splits:
        if split.source == "price-gap" and split.confirmed_at is not None and split.confirmed_at > visible[-1][0]:
            warnings.append(
                f"the split at {split.date} is confirmed by a share count filed {split.confirmed_at}, after the "
                f"last price date {rows[-1]['date']}; the rows between the two restate the earlier count by "
                f"{split.ratio:g}x, which a holder on those dates knew from the price, not from a filing"
            )
    if any(tag.split(":")[-1] == "ProfitLoss" for tag in ni_tags) and any(
        fact.value for fact in concept_facts(payload, NCI_TAG)
    ):
        warnings.append(
            "us-gaap:ProfitLoss includes noncontrolling interests and this filer reports "
            + NCI_TAG
            + ", so the denominator is not attributable to parent"
        )
    summary = {
        "cik": payload.get("cik"),
        "as_of": as_of.isoformat() if as_of else None,
        "ni_tags": ni_tags,
        "pe_method": pe_method,
        "price_basis": price_basis,
        "price_source": price_source,
        "splits": [split_record(split) for split in splits],
        "price_dates": len(rows),
        "ok": counts.get("ok", 0),
        "missing_ttm": counts.get("missing:ttm", 0),
        "missing_shares": counts.get("missing:shares", 0),
        "missing_eps": counts.get("missing:eps", 0),
        "non_positive_earnings": counts.get("non-positive-earnings", 0),
        "basis_unverified": counts.get("basis_unverified", 0),
        "first_date": rows[0]["date"],
        "last_date": rows[-1]["date"],
        "warnings": warnings,
    }
    return rows, summary


def read_prices(path: Path) -> List[Tuple[date, float]]:
    """A CSV of date,close: the unadjusted close of each date."""
    prices: Dict[date, float] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or ())
        if "date" not in fields or "close" not in fields:
            raise UsageError(f"the price CSV needs date and close columns; found {sorted(fields)}")
        for number, row in enumerate(reader, start=2):
            try:
                day = iso_date(row["date"])
                close = float(row["close"])
            except (KeyError, TypeError, ValueError):
                raise UsageError(f"the price CSV row {number} has no usable date and close") from None
            if not math.isfinite(close) or close <= 0:
                raise UsageError(f"the price CSV row {number} has a non-positive close")
            prices[day] = close
    if not prices:
        raise UsageError("the price CSV has no rows")
    return sorted(prices.items())


def format_number(value: Any) -> Any:
    if isinstance(value, float):
        return f"{value:.10g}"
    return value


def command_pit(args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    """Rebuild a point-in-time PE series from a companyfacts snapshot and a price series."""
    if args.as_of and not DATE_RE.match(args.as_of):
        raise UsageError(f"--as-of expects YYYY-MM-DD, got {args.as_of!r}")
    for tag in args.ni_tag:
        if ":" not in tag:
            raise UsageError(f"--ni-tag expects TAXONOMY:TAG, got {tag!r}")
    try:
        payload = json.loads(Path(args.facts).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise UsageError(f"the facts file is not valid JSON: {exc}") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("facts"), dict):
        raise UsageError("the facts file is not a companyfacts payload; pit needs every fact of the filer")
    if args.cik and str(payload.get("cik", "")).lstrip("0") != str(args.cik).lstrip("0"):
        raise UsageError(f"the facts file carries CIK {payload.get('cik')!r}, not {args.cik!r}")
    prices = read_prices(Path(args.prices))
    declared: Optional[List[Tuple[date, float]]] = None
    if args.splits:
        declared = []
        for item in args.splits:
            if item.strip().lower() == "none":
                if len(args.splits) > 1:
                    raise UsageError("--splits none cannot be combined with a declared split")
                declared = []
                break
            declared.append(parse_split(item))
    rows, summary = build_pit(
        payload,
        prices,
        args.ni_tag,
        iso_date(args.as_of) if args.as_of else None,
        args.pe_method,
        args.price_basis,
        declared,
        args.price_source,
    )
    with Path(args.output).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=PIT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: ("" if row[key] is None else format_number(row[key])) for key in PIT_COLUMNS})
    summary["output"] = str(args.output)
    for warning in summary["warnings"]:
        sys.stderr.write(f"{TOOL}: warning: {warning}\n")
    return summary, EXIT_OK


# --------------------------------------------------------------------------------------
# command line
# --------------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--offline", action="store_true", default=argparse.SUPPRESS, help="read snapshots only; never open a connection")
    common.add_argument("--registry", type=Path, default=argparse.SUPPRESS, help="registry JSON (default scripts/feeds.json)")
    common.add_argument("--snapshot-dir", type=Path, default=argparse.SUPPRESS, help="snapshot root (default data/snapshots)")

    parser = argparse.ArgumentParser(prog="lens_data.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--offline", action="store_true", default=False, help="read snapshots only; never open a connection")
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH, help="registry JSON (default scripts/feeds.json)")
    parser.add_argument("--snapshot-dir", type=Path, default=SNAPSHOT_ROOT, help="snapshot root (default data/snapshots)")
    sub = parser.add_subparsers(dest="command", required=True, metavar="{feeds,health,fetch}")

    feeds = sub.add_parser("feeds", parents=[common], help="list the registry")
    feeds.add_argument("--market", help="us, hk, a-share, global-macro, or all")
    feeds.add_argument("--status", help="candidate, verified, unstable, manual, or disabled")

    health = sub.add_parser("health", parents=[common], help="check the enabled feeds")
    health.add_argument("--feed-id", action="append", help="check this feed only; repeatable")
    health.add_argument("--allow-disabled", action="store_true", help="check the disabled feeds named by --feed-id for a local run; records the check date and leaves the status as it is")
    health.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    health.add_argument("--probe-bytes", type=int, default=DEFAULT_PROBE_BYTES)

    fetch = sub.add_parser("fetch", parents=[common], help="retrieve one feed and return its envelope")
    fetch.add_argument("feed_id")
    fetch.add_argument("--param", action="append", default=[], metavar="KEY=VALUE", help="fills a {placeholder} in the endpoint; repeatable")
    fetch.add_argument("--as-of", help="the market date the values describe, YYYY-MM-DD")
    fetch.add_argument("--allow-disabled", action="store_true", help="fetch a disabled feed with a known licence for a local snapshot run")
    fetch.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    fetch.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    fetch.add_argument("--envelope-output", type=Path, help="also write the envelope JSON to this path")

    pit = sub.add_parser("pit", parents=[common], help="rebuild a point-in-time PE series from a companyfacts snapshot and a price series")
    pit.add_argument("--facts", required=True, type=Path, help="a sec-companyfacts snapshot")
    pit.add_argument("--prices", required=True, type=Path, help="CSV with date,close: the unadjusted close")
    pit.add_argument("--ni-tag", action="append", required=True, metavar="TAXONOMY:TAG", help="net income attributable to parent; repeatable, tried in order")
    pit.add_argument("--cik", help="assert the filer's CIK")
    pit.add_argument("--as-of", help="last date to rebuild, YYYY-MM-DD")
    pit.add_argument("--pe-method", choices=("market-cap", "eps"), default="market-cap")
    pit.add_argument("--price-basis", choices=("unadjusted", "adjusted"), default="unadjusted", help="adjusted: the prices are already restated for every split in the snapshot")
    pit.add_argument("--price-source", help="the record the price file came from, for example vendor-eastmoney-kline@sha256:ab12cd34; written into every row's basis column")
    pit.add_argument("--splits", action="append", metavar="DATE:RATIO", help="state a split, for example 2024-06-10:10 or 2024-06-10=10:1; repeatable; `none` states there is none. Stated splits replace detection")
    pit.add_argument("--output", required=True, type=Path, help="CSV for the band chart: date,price,ttm_ni,shares,ttm_eps,pe,known_at,status,basis,fact_ids")
    return parser


def ensure_isolated(argv: List[str]) -> None:
    """Re-run under `python -I` before any snapshot is read."""
    if sys.flags.isolated:
        return
    if os.environ.get(ISOLATED_ENV):
        raise UsageError("Python would not start in isolated mode; run this script with `python3 -I`")
    if not sys.executable:
        raise UsageError("cannot find the Python interpreter to restart in isolated mode")
    os.environ[ISOLATED_ENV] = "1"
    os.execv(sys.executable, [sys.executable, "-I", str(Path(__file__).resolve()), *argv])


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command in ("fetch", "pit"):
            ensure_isolated(argv)
        registry_path: Path = args.registry
        registry = load_registry(registry_path)
        if args.command == "feeds":
            payload, code = command_feeds(args, registry=registry)
        elif args.command == "health":
            catalogue = CATALOGUE_PATH if registry_path.resolve() == REGISTRY_PATH.resolve() else None
            payload, code = command_health(
                args,
                registry=registry,
                registry_path=registry_path,
                catalogue_path=catalogue,
                health_path=HEALTH_PATH,
            )
        elif args.command == "pit":
            payload, code = command_pit(args)
        else:
            payload, code = command_fetch(args, registry=registry, snapshot_root=args.snapshot_dir)
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        if getattr(args, "envelope_output", None):
            args.envelope_output.write_text(text, encoding="utf-8")
        sys.stdout.write(text)
        return code
    except LensDataError as exc:
        sys.stderr.write(f"{TOOL}: {exc}\n")
        return exc.exit_code
    except (OSError, json.JSONDecodeError, KeyError) as exc:
        sys.stderr.write(f"{TOOL}: {type(exc).__name__}: {exc}\n")
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
