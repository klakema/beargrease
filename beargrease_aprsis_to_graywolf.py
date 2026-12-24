#!/usr/bin/env python3
"""Stream filtered Beargrease APRS objects from APRS-IS and transmit them
onto local RF via GrayWolf's REST API (/api/beacons).

Architecture:
  TrackLeaders -> Kevin (KB3PLX) -> APRS-IS (read-only TCP, pass -1)
    -> this bridge (strict local AND-filter + coalescing queue + RF pacing)
    -> GrayWolf @ Skyport (POST/PUT /api/beacons + POST /api/beacons/{id}/send)
    -> Local RF (send_path="rf", path="WIDE1-1,NOGATE")

Defaults to DRY RUN. Pass --transmit only when authorized to transmit on RF.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import getpass
import hashlib
import http.cookiejar
import json
import math
import os
import re
import signal
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_API = "http://127.0.0.1:8080/api"
DEFAULT_STATE = Path.home() / ".local" / "state" / "beargrease-aprsis-state.json"
DEFAULT_APRSIS_HOST = "noam.aprs2.net"
DEFAULT_APRSIS_PORT = 14580
OBJECT_RE = re.compile(r"^[A-Z0-9 -]{1,9}$")
UNCOMP_LAT_RE = re.compile(r"^(\d{2})([\d ]{2}\.[\d ]{2})([NSns])$")
UNCOMP_LON_RE = re.compile(r"^(\d{3})([\d ]{2}\.[\d ]{2})([EWew])$")
ALT_RE = re.compile(r"/A=(-?\d{6})")
EARTH_RADIUS_M = 6371000.0


class ScriptError(Exception):
    pass


@dataclass(frozen=True)
class ParsedPacket:
    raw: str
    source: str
    dest: str
    path: tuple[str, ...]
    entry_station: str
    kind: str  # "object", "item", "position"
    object_name: str
    alive: bool
    latitude: float
    longitude: float
    alt_ft: float
    symbol_table: str
    symbol: str
    overlay: str
    comment: str
    received_epoch: float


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


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def _normalize_symbol_table(raw_table: str, compressed: bool = False) -> tuple[str, str] | None:
    if len(raw_table) != 1:
        return None
    if raw_table == "/":
        return ("/", "")
    if raw_table == "\\":
        return ("\\", "")
    if ("0" <= raw_table <= "9") or ("A" <= raw_table <= "Z"):
        # APRS 1.01: alphanumeric table byte means alternate table + overlay char.
        return ("\\", raw_table)
    if compressed and ("a" <= raw_table <= "j"):
        # APRS 1.01 compressed overlay digits 'a'..'j' -> '0'..'9'.
        return ("\\", str(ord(raw_table) - ord("a")))
    return None


def _decode_base91(chars: str) -> int | None:
    val = 0
    for ch in chars:
        code = ord(ch)
        if code < 33 or code > 124:
            return None
        val = val * 91 + (code - 33)
    return val


def _decode_position_and_comment(text: str) -> tuple[float, float, float, str, str, str, str] | None:
    """Decode APRS uncompressed or Base-91 compressed position + symbol + comment.

    Returns (lat, lon, alt_ft, symbol_table, symbol, overlay, comment) or None.
    """
    if not text:
        return None

    # 1. Try uncompressed: DDMM.hhN<sym_table>DDDMM.hhW<sym_code><rest> (19 chars)
    if len(text) >= 19:
        m_lat = UNCOMP_LAT_RE.match(text[0:8])
        m_lon = UNCOMP_LON_RE.match(text[9:18])
        if m_lat and m_lon:
            sym_norm = _normalize_symbol_table(text[8], compressed=False)
            if sym_norm is None:
                return None
            sym_table, overlay = sym_norm
            sym_code = text[18]
            lat_deg = int(m_lat.group(1))
            lat_min = float(m_lat.group(2).replace(" ", "0"))
            lat = lat_deg + lat_min / 60.0
            if m_lat.group(3).upper() == "S":
                lat = -lat
            lon_deg = int(m_lon.group(1))
            lon_min = float(m_lon.group(2).replace(" ", "0"))
            lon = lon_deg + lon_min / 60.0
            if m_lon.group(3).upper() == "W":
                lon = -lon
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                return None
            rest = text[19:]
            alt_ft = 0.0
            m_alt = ALT_RE.search(rest)
            if m_alt:
                alt_ft = float(int(m_alt.group(1)))
                rest = (rest[: m_alt.start()] + rest[m_alt.end() :]).strip()
            comment = re.sub(r"[\r\n\t]+", " ", rest).strip()
            return (round(lat, 6), round(lon, 6), alt_ft, sym_table, sym_code, overlay, comment)

    # 2. Try Base-91 compressed: <sym_table>YYYYXXXX<sym_code>csT<rest> (13 chars)
    if len(text) >= 13:
        sym_norm = _normalize_symbol_table(text[0], compressed=True)
        if sym_norm is None:
            return None
        y = _decode_base91(text[1:5])
        x = _decode_base91(text[5:9])
        if y is None or x is None:
            return None
        lat = 90.0 - (y / 380926.0)
        lon = -180.0 + (x / 190463.0)
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            return None
        sym_table, overlay = sym_norm
        sym_code = text[9]
        c_ch, s_ch, t_ch = text[10], text[11], text[12]
        alt_ft = 0.0
        if c_ch != " " and ord(t_ch) >= 33:
            t_bits = ord(t_ch) - 33
            if (t_bits & 0x18) == 0x10 and 33 <= ord(c_ch) <= 124 and 33 <= ord(s_ch) <= 124:
                cs_val = (ord(c_ch) - 33) * 91 + (ord(s_ch) - 33)
                alt_ft = round(1.002 ** cs_val, 1)
        rest = text[13:]
        m_alt = ALT_RE.search(rest)
        if m_alt:
            if alt_ft == 0.0:
                alt_ft = float(int(m_alt.group(1)))
            rest = (rest[: m_alt.start()] + rest[m_alt.end() :]).strip()
        comment = re.sub(r"[\r\n\t]+", " ", rest).strip()
        return (round(lat, 6), round(lon, 6), alt_ft, sym_table, sym_code, overlay, comment)

    return None


def _extract_entry_station(path: tuple[str, ...]) -> str:
    for idx, elem in enumerate(path):
        if elem in ("QAC", "QAR", "QAO", "QAS", "QAU", "QAI", "QAX") and idx + 1 < len(path):
            return path[idx + 1].upper().strip()
    return ""


def parse_tnc2_line(line: str, now_epoch: float | None = None) -> ParsedPacket | None:
    """Parse a TNC2 APRS-IS line into a ParsedPacket for Objects, Items, or Positions.

    Returns None for comment lines, non-position packets (messages/status/telemetry),
    or malformed packets.
    """
    raw = line.strip()
    if not raw or raw.startswith("#"):
        return None
    if ":" not in raw:
        return None
    header, info = raw.split(":", 1)
    if ">" not in header or not info:
        return None

    source_raw, dest_path_raw = header.split(">", 1)
    source = source_raw.strip().upper()
    parts = [p.strip().upper() for p in dest_path_raw.split(",") if p.strip()]
    if not source or not parts:
        return None
    dest = parts[0]
    path = tuple(parts[1:])
    entry_station = _extract_entry_station(path)
    ts_now = time.time() if now_epoch is None else now_epoch

    dti = info[0]

    # APRS Object: ;NAME_____*DDHHMMz<pos><comment>
    if dti == ";":
        if len(info) < 18:
            return None
        object_name = info[1:10].strip().upper()
        live_flag = info[10]
        if live_flag not in ("*", "_") or not object_name:
            return None
        alive = live_flag == "*"
        pos_part = info[18:]
        decoded = _decode_position_and_comment(pos_part)
        if decoded is None:
            return None
        lat, lon, alt_ft, sym_table, sym_code, overlay, comment = decoded
        return ParsedPacket(
            raw=raw,
            source=source,
            dest=dest,
            path=path,
            entry_station=entry_station,
            kind="object",
            object_name=object_name,
            alive=alive,
            latitude=lat,
            longitude=lon,
            alt_ft=alt_ft,
            symbol_table=sym_table,
            symbol=sym_code,
            overlay=overlay,
            comment=comment,
            received_epoch=ts_now,
        )

    # APRS Item: )NAME!<pos><comment> or )NAME_<pos><comment>
    if dti == ")":
        sep_idx = -1
        for i in range(4, min(len(info), 11)):
            if info[i] in ("!", "_"):
                sep_idx = i
                break
        if sep_idx == -1:
            return None
        object_name = info[1:sep_idx].strip().upper()
        if not object_name:
            return None
        alive = info[sep_idx] == "!"
        pos_part = info[sep_idx + 1 :]
        decoded = _decode_position_and_comment(pos_part)
        if decoded is None:
            return None
        lat, lon, alt_ft, sym_table, sym_code, overlay, comment = decoded
        return ParsedPacket(
            raw=raw,
            source=source,
            dest=dest,
            path=path,
            entry_station=entry_station,
            kind="item",
            object_name=object_name,
            alive=alive,
            latitude=lat,
            longitude=lon,
            alt_ft=alt_ft,
            symbol_table=sym_table,
            symbol=sym_code,
            overlay=overlay,
            comment=comment,
            received_epoch=ts_now,
        )

    # APRS Position: !, = (no timestamp), /, @ (7-char timestamp)
    if dti in ("!", "=", "/", "@"):
        pos_part = info[1:] if dti in ("!", "=") else info[8:]
        decoded = _decode_position_and_comment(pos_part)
        if decoded is None:
            return None
        lat, lon, alt_ft, sym_table, sym_code, overlay, comment = decoded
        return ParsedPacket(
            raw=raw,
            source=source,
            dest=dest,
            path=path,
            entry_station=entry_station,
            kind="position",
            object_name=source[:9],
            alive=True,
            latitude=lat,
            longitude=lon,
            alt_ft=alt_ft,
            symbol_table=sym_table,
            symbol=sym_code,
            overlay=overlay,
            comment=comment,
            received_epoch=ts_now,
        )

    return None


@dataclass(frozen=True)
class LocalFilterConfig:
    allowed_sources: frozenset[str]
    allowed_entries: frozenset[str]
    ignore_sources: frozenset[str]
    allowed_kinds: frozenset[str]
    object_prefix: str
    object_regex: re.Pattern[str] | None
    bbox: tuple[float, float, float, float] | None  # (min_lat, max_lat, min_lon, max_lon)


def packet_matches_filter(pkt: ParsedPacket, flt: LocalFilterConfig) -> tuple[bool, str]:
    """Strict local AND-filter to keep stray or self-echo traffic off RF."""
    if pkt.source in flt.ignore_sources:
        return False, f"ignored self/blocked source {pkt.source}"

    # Loop guard: ignore if any ignored/self callsign already appears in digi path.
    for elem in pkt.path:
        base = elem.rstrip("*")
        if base in flt.ignore_sources:
            return False, f"loop guard: {base} already in path"

    if flt.allowed_kinds and pkt.kind not in flt.allowed_kinds:
        return False, f"kind {pkt.kind!r} not in allowed_kinds"

    if flt.allowed_sources and pkt.source not in flt.allowed_sources:
        return False, f"source {pkt.source!r} not in allowed_sources"

    if flt.allowed_entries and pkt.entry_station not in flt.allowed_entries:
        return False, f"entry {pkt.entry_station!r} not in allowed_entries"

    if flt.object_prefix and not pkt.object_name.startswith(flt.object_prefix):
        return False, f"object_name {pkt.object_name!r} does not start with {flt.object_prefix!r}"

    if flt.object_regex and not flt.object_regex.fullmatch(pkt.object_name):
        return False, f"object_name {pkt.object_name!r} failed object_regex"

    if not OBJECT_RE.fullmatch(pkt.object_name):
        return False, f"object_name {pkt.object_name!r} is not a valid 1-9 char APRS object name"

    if pkt.latitude == 0.0 and pkt.longitude == 0.0:
        return False, "refusing 0,0 coordinates"

    if flt.bbox is not None:
        min_lat, max_lat, min_lon, max_lon = flt.bbox
        if not (min_lat <= pkt.latitude <= max_lat and min_lon <= pkt.longitude <= max_lon):
            return False, f"position ({pkt.latitude:.4f}, {pkt.longitude:.4f}) outside configured bbox"

    return True, "ok"


def build_beacon_payload(
    pkt: ParsedPacket,
    defaults: dict[str, Any],
    interval_field: str = "interval",
) -> dict[str, Any]:
    channel = defaults.get("channel")
    if isinstance(channel, bool) or not isinstance(channel, int) or channel < 1:
        raise ScriptError("defaults.channel must be a positive GrayWolf channel ID")

    callsign = defaults.get("callsign", None)
    if callsign is not None and not isinstance(callsign, str):
        raise ScriptError("defaults.callsign must be a string or null")

    force_symbol = bool(defaults.get("override_symbol", False))
    if force_symbol:
        symbol_table = str(defaults.get("symbol_table", "/"))
        symbol = str(defaults.get("symbol", "p"))
        overlay = str(defaults.get("overlay", ""))
    else:
        symbol_table = pkt.symbol_table or str(defaults.get("symbol_table", "/"))
        symbol = pkt.symbol or str(defaults.get("symbol", "p"))
        overlay = pkt.overlay if pkt.symbol_table else str(defaults.get("overlay", ""))

    if symbol_table not in ("/", "\\") or len(symbol) != 1:
        symbol_table = str(defaults.get("symbol_table", "/"))
        symbol = str(defaults.get("symbol", "p"))
        overlay = ""

    max_comment = int(defaults.get("max_comment_length", 67))
    comment = pkt.comment
    if len(comment) > max_comment:
        comment = comment[:max_comment].rstrip()

    send_path = str(defaults.get("send_path", "rf"))
    if send_path not in ("rf", "both", "is_only"):
        raise ScriptError(f"invalid defaults.send_path {send_path!r}")

    return {
        "type": "object",
        "channel": channel,
        "callsign": callsign,
        "destination": str(defaults.get("destination", "APGRWO")),
        "path": str(defaults.get("path", "WIDE1-1,NOGATE")),
        "use_gps": False,
        "latitude": pkt.latitude,
        "longitude": pkt.longitude,
        "alt_ft": float(pkt.alt_ft),
        "ambiguity": int(defaults.get("ambiguity", 0)),
        "symbol_table": symbol_table,
        "symbol": symbol,
        "overlay": overlay,
        "position_format": str(defaults.get("position_format", "compressed")),
        "messaging": False,
        "comment": comment,
        "comment_cmd": "",
        "custom_info": "",
        "object_name": pkt.object_name,
        "power": 0,
        "height": 0,
        "gain": 0,
        "dir": 0,
        "freq": "",
        "tone": "",
        "freq_offset": "",
        # Triggered via POST /api/beacons/{id}/send; 1-year delay prevents periodic auto-TX.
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
        "send_path": send_path,
        "enabled": True,
    }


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


class _HTTPStatusError(Exception):
    def __init__(self, code: int, method: str, path: str, detail: str) -> None:
        super().__init__(f"GrayWolf {method} {path} returned HTTP {code}: {detail}")
        self.code = code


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


class CoalescingQueue:
    """Thread-safe FIFO queue that coalesces multiple updates per object_name."""

    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._pending: collections.OrderedDict[str, ParsedPacket] = collections.OrderedDict()
        self._closed = False

    def put(self, pkt: ParsedPacket) -> bool:
        """Insert or replace pending packet for pkt.object_name. Returns True if coalesced."""
        with self._cond:
            replaced = pkt.object_name in self._pending
            self._pending[pkt.object_name] = pkt
            self._cond.notify()
            return replaced

    def pop(self, timeout: float = 0.5) -> ParsedPacket | None:
        with self._cond:
            if not self._pending and not self._closed:
                self._cond.wait(timeout=timeout)
            if not self._pending:
                return None
            _, pkt = self._pending.popitem(last=False)
            return pkt

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def size(self) -> int:
        with self._cond:
            return len(self._pending)


class GrayWolfBridge:
    def __init__(
        self,
        *,
        defaults: dict[str, Any],
        state_path: Path,
        api: GrayWolfAPI | None,
        transmit: bool,
        force: bool,
        adopt_existing: bool,
        min_interval: float,
        min_move_meters: float,
        refresh_seconds: float,
        delete_on_kill: bool,
        interval_field: str = "interval",
    ) -> None:
        self.defaults = defaults
        self.state_path = state_path
        self.api = api
        self.transmit = transmit
        self.force = force
        self.adopt_existing = adopt_existing
        self.min_interval = min_interval
        self.min_move_meters = min_move_meters
        self.refresh_seconds = refresh_seconds
        self.delete_on_kill = delete_on_kill
        self.interval_field = interval_field

        self.state = self._load_state()
        self.remote_by_id: dict[int, dict[str, Any]] = {}
        self.remote_by_name: dict[str, dict[str, Any]] = {}
        self._remote_synced = False

    def _load_state(self) -> dict[str, Any]:
        if self.state_path.exists():
            state = load_json(self.state_path, "state file")
        else:
            state = {"beacons": {}, "sent": {}, "last_sent": {}, "last_tx_epoch": 0.0}
        state.setdefault("beacons", {})
        state.setdefault("sent", {})
        state.setdefault("last_sent", {})
        state.setdefault("last_tx_epoch", 0.0)
        if not isinstance(state["beacons"], dict) or not isinstance(state["sent"], dict):
            raise ScriptError("state file is malformed; use a new --state path")
        return state

    def preflight(self) -> None:
        if not self.transmit:
            return
        assert self.api is not None
        try:
            ver = self.api.request("GET", "/version")
            if isinstance(ver, dict) and ver.get("version"):
                print(f"[{utc_now_str()}] Connected to GrayWolf version {ver.get('version')}")
        except ScriptError as exc:
            print(f"[{utc_now_str()}] warning: GET /version failed: {exc}", file=sys.stderr)

        if self.api.username and not self.api.logged_in:
            self.api.login()

        channels = self.api.request("GET", "/channels")
        if not isinstance(channels, list):
            raise ScriptError("GrayWolf GET /channels did not return a list")
        channel_map = {
            item["id"]: item
            for item in channels
            if isinstance(item, dict) and isinstance(item.get("id"), int)
        }
        req_channel = self.defaults.get("channel")
        if req_channel not in channel_map:
            avail = ", ".join(
                f"{cid} ({c.get('name', '<unnamed>')})" for cid, c in sorted(channel_map.items())
            ) or "none"
            raise ScriptError(
                f"configured channel ID {req_channel} does not exist. "
                f"Available GrayWolf channels: {avail}."
            )
        ch_info = channel_map[req_channel]
        if ch_info.get("enabled") is False:
            print(
                f"[{utc_now_str()}] warning: GrayWolf channel {req_channel} ({ch_info.get('name')}) is disabled!",
                file=sys.stderr,
            )
        self.refresh_remote_beacons()

    def refresh_remote_beacons(self) -> None:
        assert self.api is not None
        remote = self.api.request("GET", "/beacons")
        if not isinstance(remote, list):
            raise ScriptError("GrayWolf GET /beacons did not return a list")
        self.remote_by_id = {
            item["id"]: item
            for item in remote
            if isinstance(item, dict) and isinstance(item.get("id"), int)
        }
        self.remote_by_name = {
            item["object_name"]: item
            for item in remote
            if isinstance(item, dict) and item.get("type") == "object" and isinstance(item.get("object_name"), str)
        }
        self._remote_synced = True

    def _should_send(self, name: str, payload: dict[str, Any], digest: str) -> tuple[bool, str]:
        if self.force:
            return True, "forced"
        prev_digest = self.state["sent"].get(name)
        meta = self.state["last_sent"].get(name)
        now = time.time()

        if prev_digest == digest:
            if self.refresh_seconds > 0 and isinstance(meta, dict):
                age = now - float(meta.get("epoch", 0.0))
                if age >= self.refresh_seconds:
                    return True, f"refresh ({int(age)}s since last TX)"
            return False, "unchanged"

        if self.min_move_meters > 0 and isinstance(meta, dict):
            same_comment = meta.get("comment") == payload["comment"]
            same_sym = (
                meta.get("symbol_table") == payload["symbol_table"]
                and meta.get("symbol") == payload["symbol"]
                and meta.get("overlay") == payload["overlay"]
            )
            if same_comment and same_sym and "latitude" in meta and "longitude" in meta:
                dist = haversine_meters(
                    float(meta["latitude"]),
                    float(meta["longitude"]),
                    payload["latitude"],
                    payload["longitude"],
                )
                if dist < self.min_move_meters:
                    if self.refresh_seconds > 0 and (now - float(meta.get("epoch", 0.0))) >= self.refresh_seconds:
                        return True, f"refresh (moved {dist:.1f}m)"
                    return False, f"moved {dist:.1f}m (< {self.min_move_meters:.0f}m)"

        return True, "updated"

    def handle_packet(self, pkt: ParsedPacket, stop_event: threading.Event | None = None) -> str:
        """Process one accepted packet. Returns action taken ('sent', 'dry-run', 'skipped', 'killed')."""
        name = pkt.object_name

        # Handle killed APRS objects ('_')
        if not pkt.alive:
            if not self.transmit:
                print(f"[{utc_now_str()}] DRY RUN KILL {name:9} (from {pkt.source})")
                return "killed"
            beacon_id = self.state["beacons"].get(name)
            if beacon_id is not None and self.api is not None:
                if self.delete_on_kill:
                    try:
                        self.api.request("DELETE", f"/beacons/{beacon_id}")
                        print(f"[{utc_now_str()}] Deleted killed object beacon {name} (ID {beacon_id}).")
                    except ScriptError as exc:
                        print(f"[{utc_now_str()}] warning: delete killed beacon {name}: {exc}", file=sys.stderr)
                    self.remote_by_id.pop(beacon_id, None)
                    self.remote_by_name.pop(name, None)
                    self.state["beacons"].pop(name, None)
                self.state["sent"].pop(name, None)
                self.state["last_sent"].pop(name, None)
                save_json(self.state_path, self.state)
            else:
                print(f"[{utc_now_str()}] Received killed object {name} (no active beacon to remove).")
            return "killed"

        payload = build_beacon_payload(pkt, self.defaults, interval_field=self.interval_field)
        digest = fingerprint(payload)
        should_send, reason = self._should_send(name, payload, digest)

        if not should_send:
            print(
                f"[{utc_now_str()}] SKIP {name:9} ({reason}) "
                f"{payload['latitude']:8.5f}, {payload['longitude']:10.5f} | {payload['comment']}"
            )
            return "skipped"

        if not self.transmit:
            print(
                f"[{utc_now_str()}] DRY RUN SEND {name:9} ({reason}, src={pkt.source}) "
                f"{payload['latitude']:8.5f}, {payload['longitude']:10.5f} "
                f"sym={payload['symbol_table']}{payload['symbol']}{payload['overlay']} | {payload['comment']}"
            )
            return "dry-run"

        assert self.api is not None
        if not self._remote_synced:
            self.refresh_remote_beacons()

        beacon_id = self.state["beacons"].get(name)
        if beacon_id is not None and beacon_id not in self.remote_by_id:
            print(
                f"[{utc_now_str()}] Cached beacon ID {beacon_id} for {name} missing remotely; recreating.",
                file=sys.stderr,
            )
            self.state["beacons"].pop(name, None)
            self.state["sent"].pop(name, None)
            beacon_id = None

        just_created = False
        if beacon_id is None:
            conflict = self.remote_by_name.get(name)
            if conflict and not self.adopt_existing:
                raise ScriptError(
                    f"GrayWolf already has object {name!r} (ID {conflict.get('id')}); "
                    "refusing to overwrite without --adopt-existing."
                )
            if conflict:
                beacon_id = int(conflict["id"])
                print(f"[{utc_now_str()}] Adopted GrayWolf object beacon {name} (ID {beacon_id}).")
            else:
                created = self.api.request("POST", "/beacons", payload)
                beacon_id = created.get("id") if isinstance(created, dict) else None
                if not isinstance(beacon_id, int):
                    raise ScriptError(f"GrayWolf did not return an ID while creating {name!r}")
                just_created = True
                self.remote_by_id[beacon_id] = created
                self.remote_by_name[name] = created
                print(f"[{utc_now_str()}] Created GrayWolf object beacon {name} (ID {beacon_id}).")
            self.state["beacons"][name] = beacon_id
            save_json(self.state_path, self.state)

        if not just_created:
            updated = self.api.request("PUT", f"/beacons/{beacon_id}", payload)
            if isinstance(updated, dict):
                self.remote_by_id[beacon_id] = updated
                self.remote_by_name[name] = updated

        # Pace RF transmissions cleanly across queue items and restarts
        last_tx_epoch = float(self.state.get("last_tx_epoch", 0.0) or 0.0)
        elapsed = time.time() - last_tx_epoch
        if last_tx_epoch > 0 and elapsed < self.min_interval:
            wait_s = self.min_interval - elapsed
            if wait_s > 0:
                if stop_event is not None:
                    if stop_event.wait(timeout=wait_s):
                        return "skipped"
                else:
                    time.sleep(wait_s)

        self.api.request("POST", f"/beacons/{beacon_id}/send")
        now_tx = time.time()
        self.state["last_tx_epoch"] = now_tx
        self.state["sent"][name] = digest
        self.state["last_sent"][name] = {
            "epoch": now_tx,
            "latitude": payload["latitude"],
            "longitude": payload["longitude"],
            "symbol_table": payload["symbol_table"],
            "symbol": payload["symbol"],
            "overlay": payload["overlay"],
            "comment": payload["comment"],
        }
        save_json(self.state_path, self.state)
        print(
            f"[{utc_now_str()}] SENT {name:9} (ID {beacon_id}, {reason}) "
            f"{payload['latitude']:8.5f}, {payload['longitude']:10.5f} | {payload['comment']}"
        )
        return "sent"


def aprsis_reader_loop(
    *,
    host: str,
    port: int,
    login_callsign: str,
    server_filter: str,
    flt: LocalFilterConfig,
    queue: CoalescingQueue,
    stop_event: threading.Event,
    idle_timeout: float = 90.0,
    verbose: bool = False,
) -> None:
    """Connect read-only (pass -1) to APRS-IS and enqueue matching packets."""
    backoff = 2.0
    while not stop_event.is_set():
        sock: socket.socket | None = None
        try:
            print(f"[{utc_now_str()}] Connecting read-only to APRS-IS {host}:{port} (filter: {server_filter})")
            sock = socket.create_connection((host, port), timeout=15.0)
            sock.settimeout(idle_timeout)
            login_line = f"user {login_callsign} pass -1 vers beargrease-gw 1.0"
            if server_filter:
                login_line += f" filter {server_filter}"
            sock.sendall((login_line + "\r\n").encode("ascii"))
            backoff = 2.0

            buf = b""
            while not stop_event.is_set():
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    raise TimeoutError(f"no APRS-IS data or keepalive for {idle_timeout:.0f}s")
                if not chunk:
                    raise ConnectionError("APRS-IS server closed connection")
                buf += chunk
                while b"\n" in buf:
                    raw_line, buf = buf.split(b"\n", 1)
                    text = raw_line.decode("utf-8", errors="replace").strip()
                    if not text:
                        continue
                    if text.startswith("#"):
                        if verbose:
                            print(f"[{utc_now_str()}] APRS-IS: {text}")
                        continue
                    pkt = parse_tnc2_line(text)
                    if pkt is None:
                        continue
                    ok, reason = packet_matches_filter(pkt, flt)
                    if not ok:
                        if verbose:
                            print(f"[{utc_now_str()}] DROP {pkt.source} {pkt.object_name}: {reason}")
                        continue
                    replaced = queue.put(pkt)
                    if verbose:
                        note = "coalesced" if replaced else "queued"
                        print(f"[{utc_now_str()}] {note.upper()} {pkt.object_name} (src={pkt.source})")
        except Exception as exc:
            if not stop_event.is_set():
                print(
                    f"[{utc_now_str()}] APRS-IS disconnected ({exc}); reconnecting in {backoff:.0f}s...",
                    file=sys.stderr,
                )
                stop_event.wait(timeout=backoff)
                backoff = min(backoff * 2.0, 60.0)
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass


def build_filter_config(cfg: dict[str, Any], defaults: dict[str, Any]) -> LocalFilterConfig:
    flt_cfg = cfg.get("filter", {})
    if not isinstance(flt_cfg, dict):
        raise ScriptError("config.filter must be a JSON object")

    allowed_sources = frozenset(
        str(s).strip().upper() for s in flt_cfg.get("allowed_sources", []) if str(s).strip()
    )
    allowed_entries = frozenset(
        str(s).strip().upper() for s in flt_cfg.get("allowed_entries", []) if str(s).strip()
    )
    ignore_set = {
        str(s).strip().upper() for s in flt_cfg.get("ignore_sources", []) if str(s).strip()
    }
    own_call = defaults.get("callsign")
    if isinstance(own_call, str) and own_call.strip():
        ignore_set.add(own_call.strip().upper())

    allowed_kinds = frozenset(
        str(k).strip().lower() for k in flt_cfg.get("allowed_kinds", ["object", "item"]) if str(k).strip()
    )
    object_prefix = str(flt_cfg.get("object_prefix", "")).strip().upper()
    regex_text = str(flt_cfg.get("object_regex", "")).strip()
    object_regex = re.compile(regex_text) if regex_text else None

    bbox_cfg = flt_cfg.get("bbox")
    bbox: tuple[float, float, float, float] | None = None
    if bbox_cfg is not None:
        if not isinstance(bbox_cfg, dict):
            raise ScriptError("config.filter.bbox must be an object with min_lat, max_lat, min_lon, max_lon")
        bbox = (
            float(bbox_cfg["min_lat"]),
            float(bbox_cfg["max_lat"]),
            float(bbox_cfg["min_lon"]),
            float(bbox_cfg["max_lon"]),
        )

    return LocalFilterConfig(
        allowed_sources=allowed_sources,
        allowed_entries=allowed_entries,
        ignore_sources=frozenset(ignore_set),
        allowed_kinds=allowed_kinds,
        object_prefix=object_prefix,
        object_regex=object_regex,
        bbox=bbox,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Skyport gateway JSON config file")
    parser.add_argument(
        "--replay-file",
        type=Path,
        default=None,
        help="Offline test mode: replay saved TNC2 APRS-IS lines instead of connecting to APRS-IS",
    )
    parser.add_argument("--api", default=None, help=f"GrayWolf API URL (overrides config, default: {DEFAULT_API})")
    parser.add_argument("--state", type=Path, default=None, help=f"State file (default: {DEFAULT_STATE})")
    parser.add_argument("--header", action="append", default=[], help="GrayWolf HTTP header, e.g. 'Cookie: ...'")
    parser.add_argument("--username", default=None, help="GrayWolf username; password prompted or from --password-env")
    parser.add_argument("--password-env", default="GRAYWOLF_PASSWORD", help="Env var holding GrayWolf password")
    parser.add_argument("--min-interval", type=float, default=None, help="Minimum seconds between RF transmissions")
    parser.add_argument("--interval-field", choices=("interval", "every_seconds"), default="interval")
    parser.add_argument("--transmit", action="store_true", help="Apply beacons to GrayWolf and transmit on RF")
    parser.add_argument("--force", action="store_true", help="Transmit even unchanged objects (requires --transmit)")
    parser.add_argument("--adopt-existing", action="store_true", help="Adopt existing same-name GrayWolf object beacons")
    parser.add_argument("--verbose", action="store_true", help="Log APRS-IS keepalives and dropped/queued lines")
    args = parser.parse_args()

    if args.force and not args.transmit:
        raise ScriptError("--force requires --transmit")

    cfg = load_json(args.config, "config file")
    defaults = cfg.get("defaults", {})
    aprsis_cfg = cfg.get("aprsis", {})
    gw_cfg = cfg.get("graywolf", {})
    if not isinstance(defaults, dict) or not isinstance(aprsis_cfg, dict) or not isinstance(gw_cfg, dict):
        raise ScriptError("config sections defaults, aprsis, and graywolf must be JSON objects")

    flt = build_filter_config(cfg, defaults)

    api_url = args.api or str(gw_cfg.get("api", DEFAULT_API))
    state_path = args.state or Path(str(gw_cfg.get("state_file", DEFAULT_STATE))).expanduser()
    username = args.username or gw_cfg.get("username")
    min_interval = (
        args.min_interval
        if args.min_interval is not None
        else float(defaults.get("min_interval_seconds", 6.0))
    )
    if min_interval < 0:
        raise ScriptError("min_interval cannot be negative")
    min_move_meters = float(defaults.get("min_move_meters", 0.0))
    refresh_seconds = float(defaults.get("refresh_seconds", 0.0))
    delete_on_kill = bool(defaults.get("delete_on_kill", True))

    api: GrayWolfAPI | None = None
    if args.transmit:
        password: str | None = None
        if username:
            password = os.environ.get(args.password_env)
            if password is None:
                password = getpass.getpass(f"GrayWolf password for {username}: ")
            if not password:
                raise ScriptError("empty GrayWolf password")
        api = GrayWolfAPI(
            base_url=api_url,
            headers=parse_headers(args.header),
            username=username,
            password=password,
        )

    bridge = GrayWolfBridge(
        defaults=defaults,
        state_path=state_path,
        api=api,
        transmit=args.transmit,
        force=args.force,
        adopt_existing=args.adopt_existing,
        min_interval=min_interval,
        min_move_meters=min_move_meters,
        refresh_seconds=refresh_seconds,
        delete_on_kill=delete_on_kill,
        interval_field=args.interval_field,
    )
    bridge.preflight()

    if args.replay_file is not None:
        try:
            lines = args.replay_file.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise ScriptError(f"cannot read replay file {args.replay_file}: {exc}") from exc

        queue = CoalescingQueue()
        accepted = 0
        dropped = 0
        for line in lines:
            pkt = parse_tnc2_line(line)
            if pkt is None:
                continue
            ok, reason = packet_matches_filter(pkt, flt)
            if not ok:
                dropped += 1
                if args.verbose:
                    print(f"[{utc_now_str()}] DROP {pkt.source} {pkt.object_name}: {reason}")
                continue
            accepted += 1
            queue.put(pkt)

        print(
            f"[{utc_now_str()}] Replay loaded: {accepted} accepted, {dropped} dropped, "
            f"{queue.size()} unique object(s) after coalescing. {'TRANSMIT' if args.transmit else 'DRY RUN'}"
        )
        queue.close()
        while True:
            pkt = queue.pop(timeout=0.0)
            if pkt is None:
                break
            bridge.handle_packet(pkt)
        return 0

    # Live APRS-IS streaming mode
    host = str(aprsis_cfg.get("host", DEFAULT_APRSIS_HOST))
    port = int(aprsis_cfg.get("port", DEFAULT_APRSIS_PORT))
    login_call = str(aprsis_cfg.get("login_callsign") or defaults.get("callsign") or "N0CALL").strip().upper()
    server_filter = str(aprsis_cfg.get("server_filter", "")).strip()
    if "|" in server_filter:
        raise ScriptError("aprsis.server_filter cannot contain '|'; APRS-IS clauses are space-separated")
    idle_timeout = float(aprsis_cfg.get("idle_timeout_seconds", 90.0))

    stop_event = threading.Event()
    queue = CoalescingQueue()

    def handle_signal(signum: int, _frame: Any) -> None:
        print(f"\n[{utc_now_str()}] Received signal {signum}; shutting down...", file=sys.stderr)
        stop_event.set()
        queue.close()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    reader = threading.Thread(
        target=aprsis_reader_loop,
        kwargs={
            "host": host,
            "port": port,
            "login_callsign": login_call,
            "server_filter": server_filter,
            "flt": flt,
            "queue": queue,
            "stop_event": stop_event,
            "idle_timeout": idle_timeout,
            "verbose": args.verbose,
        },
        daemon=True,
    )
    reader.start()

    mode = "TRANSMIT" if args.transmit else "DRY RUN"
    print(f"[{utc_now_str()}] Skyport Beargrease APRS-IS -> GrayWolf bridge started ({mode}).")
    while not stop_event.is_set():
        pkt = queue.pop(timeout=0.5)
        if pkt is None:
            continue
        try:
            bridge.handle_packet(pkt, stop_event=stop_event)
        except ScriptError as exc:
            print(f"[{utc_now_str()}] GrayWolf error for {pkt.object_name} (continuing): {exc}", file=sys.stderr)

    reader.join(timeout=2.0)
    print(f"[{utc_now_str()}] Bridge stopped cleanly.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ScriptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
