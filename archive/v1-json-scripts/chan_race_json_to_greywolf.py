#!/usr/bin/env python3
"""Transmit race-tracker positions as APRS objects through GrayWolf.

The script deliberately defaults to a dry run.  Pass --transmit only after
checking the rendered plan and confirming the station is authorized to transmit.
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_API = "http://127.0.0.1:8080/api"
DEFAULT_STATE = Path.home() / ".local" / "state" / "graywolf-race-objects.json"
OBJECT_RE = re.compile(r"^[A-Z0-9 -]{1,9}$")


class ScriptError(Exception):
    pass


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


class GrayWolfAPI:
    def __init__(self, base_url: str, headers: list[str]) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = {"Accept": "application/json", "Content-Type": "application/json"}
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookie_jar))
        for entry in headers:
            if ":" not in entry:
                raise ScriptError(f"header must be NAME: VALUE, got {entry!r}")
            name, value = entry.split(":", 1)
            self.headers[name.strip()] = value.strip()

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data, headers=self.headers, method=method
        )
        try:
            with self.opener.open(request, timeout=15) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            raise ScriptError(f"GrayWolf {method} {path} returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ScriptError(f"cannot reach GrayWolf at {self.base_url}: {exc.reason}") from exc
        try:
            return json.loads(raw) if raw else {}
        except json.JSONDecodeError as exc:
            raise ScriptError(f"GrayWolf {method} {path} returned non-JSON: {raw[:300]!r}") from exc

    def login(self, username: str, password: str) -> None:
        self.request("POST", "/auth/login", {"username": username, "password": password})
        if not any(cookie.name == "graywolf_session" for cookie in self.cookie_jar):
            raise ScriptError("GrayWolf accepted login but did not issue a graywolf_session cookie")


def require_number(record: dict[str, Any], field: str, low: float, high: float) -> float:
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ScriptError(f"racer {record.get('object_name', '<unnamed>')!r}: {field} must be {low}..{high}")
    return float(value)


def beacon_payload(racer: dict[str, Any], defaults: dict[str, Any]) -> tuple[str, dict[str, Any]]:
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
    symbol = pick("symbol", "[")  # APRS primary-table person symbol.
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
    payload = {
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
        # We always trigger Send Now.  The long scheduled delay prevents the
        # beacon scheduler from producing an additional periodic transmission.
        "delay_seconds": 31536000,
        "interval": 31536000,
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
    # Scheduler-only fields are constant; position/comment/symbol changes should transmit.
    relevant = {key: payload[key] for key in (
        "latitude", "longitude", "alt_ft", "symbol_table", "symbol", "overlay", "comment", "path", "send_path"
    )}
    return hashlib.sha256(json.dumps(relevant, sort_keys=True).encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("positions", type=Path, help="race-position JSON file")
    parser.add_argument("--api", default=DEFAULT_API, help=f"GrayWolf API URL (default: {DEFAULT_API})")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE, help="script state file")
    parser.add_argument("--header", action="append", default=[], help="HTTP header, e.g. 'Cookie: name=value'")
    parser.add_argument("--username", help="GrayWolf web-UI username; password is prompted or read from GRAYWOLF_PASSWORD")
    parser.add_argument("--password-env", default="GRAYWOLF_PASSWORD", help="environment variable holding the GrayWolf password")
    parser.add_argument("--min-interval", type=float, default=None, help="minimum seconds between RF sends")
    parser.add_argument("--transmit", action="store_true", help="apply changes and transmit; otherwise dry-run")
    parser.add_argument("--force", action="store_true", help="transmit unchanged records too (requires --transmit)")
    parser.add_argument("--adopt-existing", action="store_true", help="allow an existing same-name object beacon to be adopted")
    args = parser.parse_args()
    if args.force and not args.transmit:
        raise ScriptError("--force requires --transmit")
    if args.min_interval is not None and args.min_interval < 0:
        raise ScriptError("--min-interval cannot be negative")

    config = load_json(args.positions, "positions file")
    defaults = config.get("defaults", {})
    racers = config.get("racers")
    if not isinstance(defaults, dict) or not isinstance(racers, list) or not racers:
        raise ScriptError("positions file needs a defaults object and a non-empty racers array")
    min_interval = args.min_interval if args.min_interval is not None else float(defaults.get("min_interval_seconds", 30))
    if min_interval < 0:
        raise ScriptError("defaults.min_interval_seconds cannot be negative")

    state = load_json(args.state, "state file") if args.state.exists() else {"beacons": {}, "sent": {}}
    state.setdefault("beacons", {})
    state.setdefault("sent", {})
    if not isinstance(state["beacons"], dict) or not isinstance(state["sent"], dict):
        raise ScriptError("state file is malformed; use a new --state path rather than overwriting it")

    prepared = []
    seen = set()
    for racer in racers:
        if not isinstance(racer, dict):
            raise ScriptError("each racers entry must be an object")
        if racer.get("active", True) is False:
            continue
        name, payload = beacon_payload(racer, defaults)
        if name in seen:
            raise ScriptError(f"duplicate object_name {name!r}")
        seen.add(name)
        prepared.append((name, payload, fingerprint(payload)))

    print(f"Prepared {len(prepared)} active race object(s). {'TRANSMIT' if args.transmit else 'DRY RUN'}")
    for name, payload, digest in prepared:
        changed = args.force or state["sent"].get(name) != digest
        print(f"  {name:9} {payload['latitude']:.5f}, {payload['longitude']:.5f} "
              f"{'SEND' if changed else 'unchanged; skip'}")
    if not args.transmit:
        print("No GrayWolf settings were changed. Re-run with --transmit after reviewing this plan.")
        return 0

    api = GrayWolfAPI(args.api, args.header)
    if args.username:
        password = os.environ.get(args.password_env)
        if password is None:
            password = getpass.getpass(f"GrayWolf password for {args.username}: ")
        if not password:
            raise ScriptError("empty GrayWolf password")
        api.login(args.username, password)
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
    missing_channels = [channel for channel in required_channels if channel not in channel_names]
    if missing_channels:
        available = ", ".join(f"{ident} ({name})" for ident, name in sorted(channel_names.items())) or "none"
        raise ScriptError(
            f"configured channel ID(s) {missing_channels} do not exist. "
            f"Available GrayWolf channels: {available}. Update defaults.channel in the positions JSON."
        )
    remote_by_name = {
        item.get("object_name"): item for item in remote
        if isinstance(item, dict) and item.get("type") == "object" and isinstance(item.get("object_name"), str)
    }
    last_tx = 0.0
    for name, payload, digest in prepared:
        beacon_id = state["beacons"].get(name)
        if beacon_id is None:
            conflict = remote_by_name.get(name)
            if conflict and not args.adopt_existing:
                raise ScriptError(
                    f"GrayWolf already has object {name!r} (ID {conflict.get('id')}); refusing to overwrite it. "
                    "Use a different object_name or re-run once with --adopt-existing."
                )
            if conflict:
                beacon_id = conflict.get("id")
            else:
                created = api.request("POST", "/beacons", payload)
                beacon_id = created.get("id") if isinstance(created, dict) else None
                if not isinstance(beacon_id, int):
                    raise ScriptError(f"GrayWolf did not return an ID while creating {name!r}")
                print(f"Created GrayWolf object beacon {name} (ID {beacon_id}).")
            state["beacons"][name] = beacon_id
        if not isinstance(beacon_id, int):
            raise ScriptError(f"state entry for {name!r} has an invalid beacon ID")

        should_send = args.force or state["sent"].get(name) != digest
        if not should_send:
            continue
        api.request("PUT", f"/beacons/{beacon_id}", payload)
        delay = min_interval - (time.monotonic() - last_tx)
        if last_tx and delay > 0:
            time.sleep(delay)
        api.request("POST", f"/beacons/{beacon_id}/send")
        last_tx = time.monotonic()
        state["sent"][name] = digest
        print(f"Sent {name} via GrayWolf beacon {beacon_id}.")
    save_json(args.state, state)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ScriptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)

