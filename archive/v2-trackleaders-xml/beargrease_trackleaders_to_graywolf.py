#!/usr/bin/env python3
"""Pull TrackLeaders GPS XML feed for the John Beargrease Sled Dog Marathon
and transmit racer positions as APRS objects through GrayWolf.

Supports:
  - Local XML file or live HTTP/HTTPS REST feed URL
  - On-demand single run or automated polling loop (--poll-seconds)
  - Optional roster mapping (JSON/CSV) from TrackLeaders racer ID / ESN to APRS object names
  - Optional export to racePositions.json format (--write-json)
  - Dry-run by default; pass --transmit only when authorized to transmit on RF
"""

from __future__ import annotations

import argparse
import csv
import datetime
import getpass
import hashlib
import http.cookiejar
import json
import math
import os
import re
import signal
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_API = "http://127.0.0.1:8080/api"
DEFAULT_STATE = Path.home() / ".local" / "state" / "beargrease-graywolf-state.json"
OBJECT_RE = re.compile(r"^[A-Z0-9 -]{1,9}$")
METERS_TO_FEET = 3.280839895013123
ROUTINE_MESSAGE_TYPES = frozenset({
    "",
    "TRACK",
    "UNLIMITED-TRACK",
    "EXTREME-TRACK",
    "NEWMOVEMENT",
    "OK",
    "STOP",
})


class ScriptError(Exception):
    pass


@dataclass(frozen=True)
class RacerFix:
    racer_id: str
    message_id: str
    esn: str
    esn_name: str
    message_type: str
    message_detail: str
    timestamp: str
    epoch: int
    latitude: float
    longitude: float
    battery_state: str
    elevation_raw: float | None


def utc_now_str() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ScriptError(f"cannot read {label} {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ScriptError(f"invalid JSON in {label} {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ScriptError(f"{label} must be a JSON object")
    return value


def save_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def parse_headers(entries: list[str], base: dict[str, str] | None = None) -> dict[str, str]:
    result = dict(base or {})
    for entry in entries:
        if ":" not in entry:
            raise ScriptError(f"header must be NAME: VALUE, got {entry!r}")
        name, value = entry.split(":", 1)
        result[name.strip()] = value.strip()
    return result


def parse_bool(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in ("",):
        return default
    if text in ("1", "true", "yes", "y", "on"):
        return True
    if text in ("0", "false", "no", "n", "off"):
        return False
    raise ScriptError(f"invalid boolean value {value!r}")


def load_roster(path: Path) -> dict[str, dict[str, Any]]:
    """Load optional racer roster from JSON or CSV.

    Keys in the returned dict can match TrackLeaders racer_id, esn, or esnName.
    """
    suffix = path.suffix.lower()
    if suffix == ".json":
        raw = load_json(path, "roster file")
        if "roster" in raw and isinstance(raw["roster"], dict):
            raw = raw["roster"]
        roster: dict[str, dict[str, Any]] = {}
        for key, entry in raw.items():
            if not isinstance(entry, dict):
                raise ScriptError(f"roster entry for {key!r} must be an object")
            roster[str(key).strip()] = entry
        return roster

    if suffix == ".csv":
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ScriptError(f"cannot read roster file {path}: {exc}") from exc
        roster = {}
        reader = csv.DictReader(text.splitlines())
        for row_num, row in enumerate(reader, start=2):
            cleaned = {k.strip(): (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k}
            racer_id = cleaned.get("racer_id") or cleaned.get("trackleaders_racer_ID") or ""
            esn = cleaned.get("esn") or ""
            if not racer_id and not esn:
                raise ScriptError(f"roster CSV line {row_num}: requires racer_id or esn column")
            entry: dict[str, Any] = {}
            for field in ("object_name", "name", "comment", "symbol_table", "symbol", "overlay", "path", "send_path"):
                if cleaned.get(field):
                    entry[field] = cleaned[field]
            if cleaned.get("active"):
                entry["active"] = parse_bool(cleaned["active"], default=True)
            if cleaned.get("channel"):
                try:
                    entry["channel"] = int(cleaned["channel"])
                except ValueError as exc:
                    raise ScriptError(f"roster CSV line {row_num}: invalid channel {cleaned['channel']!r}") from exc
            if racer_id:
                roster[racer_id] = entry
            if esn:
                roster[esn] = entry
        return roster

    raise ScriptError(f"unsupported roster file extension {path.suffix!r} (use .json or .csv)")


def fetch_feed_xml(
    source: str,
    headers: dict[str, str],
    timeout: float = 20.0,
) -> str:
    if source.startswith(("http://", "https://")):
        req_headers = {"Accept": "application/xml, text/xml, */*", **headers}
        request = urllib.request.Request(source, headers=req_headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(charset, errors="replace")
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:500]
            finally:
                exc.close()
            raise ScriptError(f"feed GET {source} returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ScriptError(f"cannot reach GPS feed at {source}: {exc.reason}") from exc

    path = Path(source)
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ScriptError(f"cannot read GPS feed file {path}: {exc}") from exc


def _child_text(elem: ET.Element, tag: str) -> str:
    child = elem.find(tag)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _parse_epoch(gmt_text: str, iso_text: str) -> int:
    if gmt_text:
        try:
            return int(float(gmt_text))
        except ValueError:
            pass
    if iso_text:
        normalized = iso_text[:-1] + "+00:00" if iso_text.endswith("Z") else iso_text
        try:
            dt = datetime.datetime.fromisoformat(normalized)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return int(dt.timestamp())
        except ValueError:
            pass
    return 0


def _parse_float(text: str) -> float | None:
    if not text:
        return None
    try:
        val = float(text)
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return val


def _message_sort_key(fix: RacerFix) -> tuple[int, int, str]:
    try:
        msg_num = int(fix.message_id)
    except ValueError:
        msg_num = -1
    return (fix.epoch, msg_num, fix.message_id)


def parse_trackleaders_xml(xml_text: str) -> tuple[list[RacerFix], list[str]]:
    """Parse TrackLeaders aggregate XML and return the latest valid fix per racer.

    Returns (fixes, warnings).
    """
    cleaned = xml_text.strip()
    if not cleaned:
        raise ScriptError("GPS feed XML is empty")
    try:
        root = ET.fromstring(cleaned)
    except ET.ParseError as exc:
        raise ScriptError(f"invalid TrackLeaders XML: {exc}") from exc

    if root.tag == "trackleaders_aggregate_feed":
        feeds = root.findall("trackleaders_feed")
    elif root.tag == "trackleaders_feed":
        feeds = [root]
    else:
        raise ScriptError(
            f"unexpected XML root tag <{root.tag}>; expected <trackleaders_aggregate_feed> or <trackleaders_feed>"
        )

    latest_by_racer: dict[str, RacerFix] = {}
    warnings: list[str] = []

    for idx, feed_elem in enumerate(feeds):
        racer_id = _child_text(feed_elem, "trackleaders_racer_ID")
        if not racer_id:
            warnings.append(f"trackleaders_feed #{idx} missing <trackleaders_racer_ID>; skipped")
            continue

        for msg_elem in feed_elem.findall("message"):
            lat = _parse_float(_child_text(msg_elem, "latitude"))
            lon = _parse_float(_child_text(msg_elem, "longitude"))
            if lat is None or lon is None:
                continue
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                warnings.append(f"racer {racer_id}: out-of-range coordinates ({lat}, {lon}); skipped")
                continue
            if lat == 0.0 and lon == 0.0:
                continue

            timestamp = _child_text(msg_elem, "timestamp")
            epoch = _parse_epoch(_child_text(msg_elem, "timeInGMTSecond"), timestamp)
            if not timestamp and epoch > 0:
                timestamp = datetime.datetime.fromtimestamp(
                    epoch, tz=datetime.timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")

            fix = RacerFix(
                racer_id=racer_id,
                message_id=_child_text(msg_elem, "id"),
                esn=_child_text(msg_elem, "esn"),
                esn_name=_child_text(msg_elem, "esnName"),
                message_type=_child_text(msg_elem, "messageType").upper(),
                message_detail=_child_text(msg_elem, "messageDetail"),
                timestamp=timestamp,
                epoch=epoch,
                latitude=lat,
                longitude=lon,
                battery_state=_child_text(msg_elem, "batteryState").upper(),
                elevation_raw=_parse_float(_child_text(msg_elem, "elevation")),
            )

            existing = latest_by_racer.get(racer_id)
            if existing is None or _message_sort_key(fix) > _message_sort_key(existing):
                latest_by_racer[racer_id] = fix

    def racer_sort_key(fix: RacerFix) -> tuple[int, int | str]:
        if fix.racer_id.isdigit():
            return (0, int(fix.racer_id))
        return (1, fix.racer_id)

    fixes = sorted(latest_by_racer.values(), key=racer_sort_key)
    return fixes, warnings


def elevation_to_alt_ft(elevation_raw: float | None, unit: str) -> float:
    """Convert SPOT elevation field to feet; SPOT uses -1.0 when unavailable."""
    if unit == "ignore" or elevation_raw is None:
        return 0.0
    if abs(elevation_raw - (-1.0)) < 1e-6:
        return 0.0
    if unit == "meters":
        return round(elevation_raw * METERS_TO_FEET, 1)
    if unit == "feet":
        return round(elevation_raw, 1)
    raise ScriptError(f"unsupported elevation unit {unit!r}")


def format_default_object_name(racer_id: str, prefix: str, zero_pad: int) -> str:
    clean_prefix = re.sub(r"[^A-Z0-9 -]", "", prefix.upper())
    clean_id = re.sub(r"[^A-Z0-9 -]", "", racer_id.upper().strip())
    if clean_id.isdigit() and zero_pad > 0:
        clean_id = clean_id.zfill(zero_pad)
    candidate = f"{clean_prefix}{clean_id}".strip()
    if len(candidate) > 9:
        candidate = candidate[:9].strip()
    if not OBJECT_RE.fullmatch(candidate):
        raise ScriptError(
            f"cannot derive valid 1-9 char APRS object_name from racer_id {racer_id!r} "
            f"(got {candidate!r}); map it in the roster file"
        )
    return candidate


def format_comment(fix: RacerFix, roster_entry: dict[str, Any], max_len: int = 67) -> str:
    if isinstance(roster_entry.get("comment"), str) and roster_entry["comment"].strip():
        base = roster_entry["comment"].strip()
    elif isinstance(roster_entry.get("name"), str) and roster_entry["name"].strip():
        base = roster_entry["name"].strip()
    else:
        base = f"Beargrease #{fix.racer_id}"

    parts = [base]

    if fix.epoch > 0:
        hhmm = datetime.datetime.fromtimestamp(fix.epoch, tz=datetime.timezone.utc).strftime("%H:%MZ")
        parts.append(hhmm)

    if fix.battery_state and fix.battery_state != "GOOD":
        parts.append(f"BAT:{fix.battery_state}")

    if fix.message_type and fix.message_type not in ROUTINE_MESSAGE_TYPES:
        parts.append(fix.message_type)

    if fix.message_detail:
        parts.append(fix.message_detail)

    joined = " ".join(parts)
    single_line = re.sub(r"[\r\n\t]+", " ", joined)
    single_line = re.sub(r" {2,}", " ", single_line).strip()
    if len(single_line) > max_len:
        single_line = single_line[:max_len].rstrip()
    return single_line


def build_racer_records(
    fixes: list[RacerFix],
    defaults: dict[str, Any],
    roster: dict[str, dict[str, Any]],
    elevation_unit: str,
    max_age_seconds: float,
    now_epoch: float | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Convert parsed TrackLeaders fixes into racePositions-compatible racer dicts."""
    now = time.time() if now_epoch is None else now_epoch
    prefix = str(defaults.get("object_prefix", "BG-"))
    zero_pad = int(defaults.get("zero_pad_id", 3))
    racers: list[dict[str, Any]] = []
    skipped: list[str] = []

    for fix in fixes:
        roster_entry = (
            roster.get(fix.racer_id)
            or roster.get(fix.esn)
            or roster.get(fix.esn_name)
            or {}
        )
        if roster_entry.get("active", True) is False:
            skipped.append(f"racer {fix.racer_id}: marked inactive in roster")
            continue

        if max_age_seconds > 0 and fix.epoch > 0 and (now - fix.epoch) > max_age_seconds:
            age_min = int((now - fix.epoch) // 60)
            skipped.append(f"racer {fix.racer_id}: fix is {age_min} min old (> max_age_seconds)")
            continue

        object_name = roster_entry.get("object_name")
        if isinstance(object_name, str) and object_name.strip():
            object_name = object_name.upper().strip()
        else:
            object_name = format_default_object_name(fix.racer_id, prefix, zero_pad)

        record: dict[str, Any] = {
            "object_name": object_name,
            "latitude": fix.latitude,
            "longitude": fix.longitude,
            "alt_ft": elevation_to_alt_ft(fix.elevation_raw, elevation_unit),
            "comment": format_comment(fix, roster_entry),
            "timestamp": fix.timestamp,
            "active": True,
            "trackleaders_racer_id": fix.racer_id,
            "trackleaders_message_id": fix.message_id,
            "esn": fix.esn,
            "battery_state": fix.battery_state,
            "message_type": fix.message_type,
        }
        for override_key in ("channel", "callsign", "destination", "path", "send_path", "symbol_table", "symbol", "overlay"):
            if override_key in roster_entry:
                record[override_key] = roster_entry[override_key]
        racers.append(record)

    return racers, skipped


def require_number(record: dict[str, Any], field: str, low: float, high: float) -> float:
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ScriptError(f"racer {record.get('object_name', '<unnamed>')!r}: {field} must be {low}..{high}")
    return float(value)


def beacon_payload(
    racer: dict[str, Any],
    defaults: dict[str, Any],
    interval_field: str = "interval",
) -> tuple[str, dict[str, Any]]:
    name = racer.get("object_name")
    if not isinstance(name, str):
        raise ScriptError("each racer needs an object_name")
    name = name.upper().strip()
    if not OBJECT_RE.fullmatch(name):
        raise ScriptError(f"object_name {name!r} must be 1-9 uppercase letters, digits, spaces, or hyphens")

    latitude = require_number(racer, "latitude", -90, 90)
    longitude = require_number(racer, "longitude", -180, 180)
    if latitude == 0 and longitude == 0:
        raise ScriptError(f"racer {name!r}: refusing 0,0 as a position")

    def pick(key: str, fallback: Any) -> Any:
        return racer.get(key, defaults.get(key, fallback))

    symbol_table = pick("symbol_table", "/")
    symbol = pick("symbol", "p")  # APRS primary-table dog symbol (/p) for sled dog teams.
    if symbol_table not in ("/", "\\") or not isinstance(symbol, str) or len(symbol) != 1:
        raise ScriptError(f"racer {name!r}: symbol_table must be / or \\ and symbol must be one character")
    comment = pick("comment", "")
    if not isinstance(comment, str) or "\r" in comment or "\n" in comment:
        raise ScriptError(f"racer {name!r}: comment must be one line")

    channel = pick("channel", None)
    if isinstance(channel, bool) or not isinstance(channel, int) or channel < 1:
        raise ScriptError(f"racer {name!r}: channel must be a GrayWolf channel ID (a positive integer)")
    callsign = pick("callsign", None)
    if callsign is not None and not isinstance(callsign, str):
        raise ScriptError(f"racer {name!r}: callsign must be a string or null")

    # Every field is included because GrayWolf PUT is replace-style, not a patch.
    payload: dict[str, Any] = {
        "type": "object",
        "channel": channel,
        "callsign": callsign,
        "destination": pick("destination", "APGRWO"),
        "path": pick("path", "WIDE1-1"),
        "use_gps": False,
        "latitude": latitude,
        "longitude": longitude,
        "alt_ft": float(pick("alt_ft", 0)),
        "ambiguity": int(pick("ambiguity", 0)),
        "symbol_table": symbol_table,
        "symbol": symbol,
        "overlay": pick("overlay", ""),
        "position_format": pick("position_format", "compressed"),
        "messaging": False,
        "comment": comment,
        "comment_cmd": "",
        "custom_info": "",
        "object_name": name,
        "power": 0,
        "height": 0,
        "gain": 0,
        "dir": 0,
        "freq": "",
        "tone": "",
        "freq_offset": "",
        # We always trigger Send Now. The long scheduled delay prevents the
        # beacon scheduler from producing an additional periodic transmission.
        "delay_seconds": 31536000,
        interval_field: 31536000,
        "slot_seconds": -1,
        "smart_beacon": False,
        "sb_fast_speed": 0,
        "sb_slow_speed": 0,
        "sb_fast_rate": 0,
        "sb_slow_rate": 0,
        "sb_turn_angle": 0,
        "sb_turn_slope": 0,
        "sb_min_turn_time": 0,
        "send_path": pick("send_path", "rf"),
        "enabled": True,
    }
    if payload["send_path"] not in ("rf", "both"):
        raise ScriptError(f"racer {name!r}: send_path must be rf or both")
    return name, payload


def fingerprint(payload: dict[str, Any]) -> str:
    relevant = {
        key: payload[key]
        for key in (
            "channel",
            "callsign",
            "destination",
            "path",
            "send_path",
            "latitude",
            "longitude",
            "alt_ft",
            "ambiguity",
            "position_format",
            "symbol_table",
            "symbol",
            "overlay",
            "comment",
        )
    }
    return hashlib.sha256(json.dumps(relevant, sort_keys=True).encode("utf-8")).hexdigest()


class GrayWolfAPI:
    def __init__(
        self,
        base_url: str,
        headers: dict[str, str],
        username: str | None = None,
        password: str | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {"Accept": "application/json", "Content-Type": "application/json", **headers}
        self.username = username
        self.password = password
        self.timeout = timeout
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookie_jar))
        self.logged_in = False

    def login(self) -> None:
        if not self.username or not self.password:
            raise ScriptError("cannot login to GrayWolf without username and password")
        self._raw_request("POST", "/auth/login", {"username": self.username, "password": self.password})
        if not any(cookie.name == "graywolf_session" for cookie in self.cookie_jar):
            raise ScriptError("GrayWolf accepted login but did not issue a graywolf_session cookie")
        self.logged_in = True

    def _raw_request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data, headers=self.headers, method=method
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:1000]
            finally:
                exc.close()
            raise _HTTPStatusError(exc.code, method, path, detail) from exc
        except urllib.error.URLError as exc:
            raise ScriptError(f"cannot reach GrayWolf at {self.base_url}: {exc.reason}") from exc
        try:
            return json.loads(raw) if raw else {}
        except json.JSONDecodeError as exc:
            raise ScriptError(f"GrayWolf {method} {path} returned non-JSON: {raw[:300]!r}") from exc

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        try:
            return self._raw_request(method, path, body)
        except _HTTPStatusError as exc:
            if exc.code == 401 and self.username and self.password and path != "/auth/login":
                print(f"[{utc_now_str()}] GrayWolf session expired (HTTP 401); re-authenticating...", file=sys.stderr)
                self.login()
                try:
                    return self._raw_request(method, path, body)
                except _HTTPStatusError as retry_exc:
                    raise ScriptError(str(retry_exc)) from retry_exc
            raise ScriptError(str(exc)) from exc


class _HTTPStatusError(Exception):
    def __init__(self, code: int, method: str, path: str, detail: str) -> None:
        super().__init__(f"GrayWolf {method} {path} returned HTTP {code}: {detail}")
        self.code = code


def sync_once(
    *,
    source: str,
    feed_headers: dict[str, str],
    feed_timeout: float,
    defaults: dict[str, Any],
    roster: dict[str, dict[str, Any]],
    elevation_unit: str,
    max_age_seconds: float,
    interval_field: str,
    min_interval: float,
    state_path: Path,
    write_json_path: Path | None,
    transmit: bool,
    force: bool,
    adopt_existing: bool,
    api: GrayWolfAPI | None,
) -> int:
    xml_text = fetch_feed_xml(source, feed_headers, timeout=feed_timeout)
    fixes, warnings = parse_trackleaders_xml(xml_text)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)

    racers, skipped = build_racer_records(
        fixes=fixes,
        defaults=defaults,
        roster=roster,
        elevation_unit=elevation_unit,
        max_age_seconds=max_age_seconds,
    )
    for note in skipped:
        print(f"skip: {note}", file=sys.stderr)

    if write_json_path is not None:
        export_doc = {
            "defaults": {
                k: v for k, v in defaults.items()
                if k not in ("object_prefix", "zero_pad_id")
            },
            "racers": racers,
        }
        save_json(write_json_path, export_doc)
        print(f"Wrote {len(racers)} racer position(s) to {write_json_path}.")

    if not racers:
        print(f"[{utc_now_str()}] No active racer positions to process.")
        return 0

    state = load_json(state_path, "state file") if state_path.exists() else {"beacons": {}, "sent": {}, "last_tx_epoch": 0.0}
    state.setdefault("beacons", {})
    state.setdefault("sent", {})
    state.setdefault("last_tx_epoch", 0.0)
    if not isinstance(state["beacons"], dict) or not isinstance(state["sent"], dict):
        raise ScriptError("state file is malformed; use a new --state path rather than overwriting it")

    prepared: list[tuple[str, dict[str, Any], str]] = []
    seen: set[str] = set()
    for racer in racers:
        name, payload = beacon_payload(racer, defaults, interval_field=interval_field)
        if name in seen:
            raise ScriptError(f"duplicate object_name {name!r}; check roster or object_prefix/zero_pad_id")
        seen.add(name)
        prepared.append((name, payload, fingerprint(payload)))

    mode = "TRANSMIT" if transmit else "DRY RUN"
    print(f"[{utc_now_str()}] Prepared {len(prepared)} active Beargrease object(s). {mode}")
    for name, payload, digest in prepared:
        changed = force or state["sent"].get(name) != digest
        print(
            f"  {name:9} {payload['latitude']:9.5f}, {payload['longitude']:10.5f} "
            f"alt={payload['alt_ft']:.0f}ft  {'SEND' if changed else 'unchanged; skip'}  "
            f"| {payload['comment']}"
        )

    if not transmit:
        print("No GrayWolf settings were changed. Re-run with --transmit after reviewing this plan.")
        return 0

    assert api is not None
    if api.username and not api.logged_in:
        api.login()

    remote = api.request("GET", "/beacons")
    if not isinstance(remote, list):
        raise ScriptError("GrayWolf GET /beacons did not return a list")

    channels = api.request("GET", "/channels")
    if not isinstance(channels, list):
        raise ScriptError("GrayWolf GET /channels did not return a list")
    channel_names = {
        item.get("id"): item.get("name", "<unnamed>")
        for item in channels
        if isinstance(item, dict) and isinstance(item.get("id"), int)
    }
    required_channels = sorted({payload["channel"] for _, payload, _ in prepared})
    missing_channels = [ch for ch in required_channels if ch not in channel_names]
    if missing_channels:
        available = ", ".join(f"{ident} ({cname})" for ident, cname in sorted(channel_names.items())) or "none"
        raise ScriptError(
            f"configured channel ID(s) {missing_channels} do not exist. "
            f"Available GrayWolf channels: {available}. Update defaults.channel."
        )

    remote_by_id = {
        item.get("id"): item
        for item in remote
        if isinstance(item, dict) and isinstance(item.get("id"), int)
    }
    remote_by_name = {
        item.get("object_name"): item
        for item in remote
        if isinstance(item, dict) and item.get("type") == "object" and isinstance(item.get("object_name"), str)
    }

    sent_count = 0
    for name, payload, digest in prepared:
        beacon_id = state["beacons"].get(name)
        if beacon_id is not None:
            if not isinstance(beacon_id, int):
                raise ScriptError(f"state entry for {name!r} has an invalid beacon ID")
            if beacon_id not in remote_by_id:
                print(
                    f"Cached GrayWolf beacon ID {beacon_id} for {name} no longer exists remotely; re-creating.",
                    file=sys.stderr,
                )
                state["beacons"].pop(name, None)
                state["sent"].pop(name, None)
                beacon_id = None

        just_created = False
        if beacon_id is None:
            conflict = remote_by_name.get(name)
            if conflict and not adopt_existing:
                raise ScriptError(
                    f"GrayWolf already has object {name!r} (ID {conflict.get('id')}); refusing to overwrite it. "
                    "Use a different object_name or re-run once with --adopt-existing."
                )
            if conflict:
                beacon_id = conflict.get("id")
                if not isinstance(beacon_id, int):
                    raise ScriptError(f"GrayWolf returned invalid ID for existing object {name!r}")
                print(f"Adopted existing GrayWolf object beacon {name} (ID {beacon_id}).")
            else:
                created = api.request("POST", "/beacons", payload)
                beacon_id = created.get("id") if isinstance(created, dict) else None
                if not isinstance(beacon_id, int):
                    raise ScriptError(f"GrayWolf did not return an ID while creating {name!r}")
                just_created = True
                print(f"Created GrayWolf object beacon {name} (ID {beacon_id}).")
            state["beacons"][name] = beacon_id
            save_json(state_path, state)

        should_send = force or state["sent"].get(name) != digest
        if not should_send:
            continue

        if not just_created:
            api.request("PUT", f"/beacons/{beacon_id}", payload)

        last_tx_epoch = float(state.get("last_tx_epoch", 0.0) or 0.0)
        elapsed = time.time() - last_tx_epoch
        if last_tx_epoch > 0 and elapsed < min_interval:
            wait_s = min_interval - elapsed
            if wait_s > 0:
                time.sleep(wait_s)

        api.request("POST", f"/beacons/{beacon_id}/send")
        state["last_tx_epoch"] = time.time()
        state["sent"][name] = digest
        save_json(state_path, state)
        sent_count += 1
        print(f"[{utc_now_str()}] Sent {name} via GrayWolf beacon {beacon_id}.")

    return sent_count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source",
        nargs="?",
        help="TrackLeaders XML file path or HTTP(S) REST API URL (falls back to feed.url in --config)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="JSON config file with defaults, optional feed settings, and optional roster",
    )
    parser.add_argument(
        "--roster",
        type=Path,
        default=None,
        help="Optional CSV or JSON roster mapping TrackLeaders racer ID / ESN to APRS object names",
    )
    parser.add_argument(
        "--feed-header",
        action="append",
        default=[],
        help="HTTP header for GPS tracking host, e.g. 'Authorization: Bearer ...'",
    )
    parser.add_argument(
        "--feed-bearer-env",
        default=None,
        help="Environment variable holding a Bearer token for the GPS tracking REST API",
    )
    parser.add_argument(
        "--elevation-unit",
        choices=("meters", "feet", "ignore"),
        default=None,
        help="Unit of <elevation> in the XML feed (default: meters; -1.0 sentinel -> 0 ft)",
    )
    parser.add_argument(
        "--max-age-seconds",
        type=float,
        default=None,
        help="Skip GPS fixes older than this many seconds (0 disables age filtering)",
    )
    parser.add_argument(
        "--write-json",
        type=Path,
        default=None,
        help="Optionally write parsed latest positions to a racePositions.json-compatible file",
    )
    parser.add_argument("--api", default=DEFAULT_API, help=f"GrayWolf API URL (default: {DEFAULT_API})")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE, help="Script state file")
    parser.add_argument("--header", action="append", default=[], help="GrayWolf HTTP header, e.g. 'Cookie: ...'")
    parser.add_argument("--username", help="GrayWolf web-UI username; password prompted or read from --password-env")
    parser.add_argument("--password-env", default="GRAYWOLF_PASSWORD", help="Env var holding GrayWolf password")
    parser.add_argument("--min-interval", type=float, default=None, help="Minimum seconds between RF transmissions")
    parser.add_argument(
        "--interval-field",
        choices=("interval", "every_seconds"),
        default="interval",
        help="GrayWolf beacon JSON field name for scheduler interval (default: interval)",
    )
    parser.add_argument("--transmit", action="store_true", help="Apply changes to GrayWolf and transmit; otherwise dry-run")
    parser.add_argument("--force", action="store_true", help="Transmit unchanged records too (requires --transmit)")
    parser.add_argument("--adopt-existing", action="store_true", help="Adopt an existing same-name GrayWolf object beacon")
    parser.add_argument(
        "--poll-seconds",
        type=float,
        default=0.0,
        help="If > 0, continuously pull the GPS feed every N seconds (Ctrl-C to stop)",
    )
    args = parser.parse_args()

    if args.force and not args.transmit:
        raise ScriptError("--force requires --transmit")
    if args.min_interval is not None and args.min_interval < 0:
        raise ScriptError("--min-interval cannot be negative")
    if args.poll_seconds < 0:
        raise ScriptError("--poll-seconds cannot be negative")
    if args.max_age_seconds is not None and args.max_age_seconds < 0:
        raise ScriptError("--max-age-seconds cannot be negative")

    config: dict[str, Any] = {}
    if args.config is not None:
        config = load_json(args.config, "config file")

    feed_cfg = config.get("feed", {})
    if not isinstance(feed_cfg, dict):
        raise ScriptError("config.feed must be a JSON object")

    defaults = config.get("defaults", {})
    if not isinstance(defaults, dict):
        raise ScriptError("config.defaults must be a JSON object")

    source = args.source or str(feed_cfg.get("url", "")).strip()
    if not source:
        raise ScriptError("provide a TrackLeaders XML file/URL argument or set feed.url in --config")

    raw_feed_headers = feed_cfg.get("headers", {})
    if not isinstance(raw_feed_headers, dict):
        raise ScriptError("config.feed.headers must be a JSON object")
    feed_headers = parse_headers(args.feed_header, base={str(k): str(v) for k, v in raw_feed_headers.items()})
    if args.feed_bearer_env:
        token = os.environ.get(args.feed_bearer_env, "").strip()
        if not token:
            raise ScriptError(f"environment variable {args.feed_bearer_env} is empty or unset")
        feed_headers["Authorization"] = f"Bearer {token}"

    feed_timeout = float(feed_cfg.get("timeout_seconds", 20.0))
    elevation_unit = args.elevation_unit or str(feed_cfg.get("elevation_unit", "meters"))
    max_age_seconds = (
        args.max_age_seconds
        if args.max_age_seconds is not None
        else float(feed_cfg.get("max_age_seconds", 0.0))
    )
    min_interval = (
        args.min_interval
        if args.min_interval is not None
        else float(defaults.get("min_interval_seconds", 30.0))
    )
    if min_interval < 0:
        raise ScriptError("defaults.min_interval_seconds cannot be negative")

    roster: dict[str, dict[str, Any]] = {}
    config_roster = config.get("roster")
    if isinstance(config_roster, dict):
        for k, v in config_roster.items():
            if not isinstance(v, dict):
                raise ScriptError(f"config.roster[{k!r}] must be a JSON object")
            roster[str(k).strip()] = v
    if args.roster is not None:
        roster.update(load_roster(args.roster))

    api: GrayWolfAPI | None = None
    if args.transmit:
        password: str | None = None
        if args.username:
            password = os.environ.get(args.password_env)
            if password is None:
                password = getpass.getpass(f"GrayWolf password for {args.username}: ")
            if not password:
                raise ScriptError("empty GrayWolf password")
        api = GrayWolfAPI(
            base_url=args.api,
            headers=parse_headers(args.header),
            username=args.username,
            password=password,
        )

    if args.poll_seconds == 0:
        sync_once(
            source=source,
            feed_headers=feed_headers,
            feed_timeout=feed_timeout,
            defaults=defaults,
            roster=roster,
            elevation_unit=elevation_unit,
            max_age_seconds=max_age_seconds,
            interval_field=args.interval_field,
            min_interval=min_interval,
            state_path=args.state,
            write_json_path=args.write_json,
            transmit=args.transmit,
            force=args.force,
            adopt_existing=args.adopt_existing,
            api=api,
        )
        return 0

    stop_requested = False

    def handle_signal(signum: int, _frame: Any) -> None:
        nonlocal stop_requested
        stop_requested = True
        print(f"\n[{utc_now_str()}] Received signal {signum}; stopping after current step...", file=sys.stderr)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    print(f"[{utc_now_str()}] Starting Beargrease polling loop every {args.poll_seconds:.0f}s (source: {source})")
    while not stop_requested:
        cycle_start = time.monotonic()
        try:
            sync_once(
                source=source,
                feed_headers=feed_headers,
                feed_timeout=feed_timeout,
                defaults=defaults,
                roster=roster,
                elevation_unit=elevation_unit,
                max_age_seconds=max_age_seconds,
                interval_field=args.interval_field,
                min_interval=min_interval,
                state_path=args.state,
                write_json_path=args.write_json,
                transmit=args.transmit,
                force=args.force,
                adopt_existing=args.adopt_existing,
                api=api,
            )
        except ScriptError as exc:
            print(f"[{utc_now_str()}] cycle error (will retry): {exc}", file=sys.stderr)

        elapsed = time.monotonic() - cycle_start
        remaining = args.poll_seconds - elapsed
        while remaining > 0 and not stop_requested:
            time.sleep(min(remaining, 1.0))
            remaining = args.poll_seconds - (time.monotonic() - cycle_start)

    print(f"[{utc_now_str()}] Polling loop stopped cleanly.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ScriptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
