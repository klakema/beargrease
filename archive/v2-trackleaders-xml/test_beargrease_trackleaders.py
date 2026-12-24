#!/usr/bin/env python3
"""Tests for beargrease_trackleaders_to_graywolf.py."""

from __future__ import annotations

import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

import beargrease_trackleaders_to_graywolf as mod

HERE = Path(__file__).resolve().parent


class MockGrayWolfHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, code: int, payload: object, extra_headers: dict[str, str] | None = None) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _check_auth(self) -> bool:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if state.get("expire_next_once"):
            state["expire_next_once"] = False
            self._send_json(401, {"error": "session expired"})
            return False
        cookie = self.headers.get("Cookie", "")
        if "graywolf_session=valid-token" not in cookie:
            self._send_json(401, {"error": "unauthorized"})
            return False
        return True

    def do_GET(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if self.path == "/feed.xml":
            xml_bytes = state["feed_xml"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/xml")
            self.send_header("Content-Length", str(len(xml_bytes)))
            self.end_headers()
            self.wfile.write(xml_bytes)
            return

        if not self._check_auth():
            return

        if self.path == "/api/beacons":
            self._send_json(200, list(state["beacons"].values()))
            return
        if self.path == "/api/channels":
            self._send_json(200, state["channels"])
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if self.path == "/api/auth/login":
            body = self._read_json()
            if body.get("username") == "admin" and body.get("password") == "secret":
                state["logins"] += 1
                self._send_json(
                    200,
                    {"ok": True},
                    extra_headers={"Set-Cookie": "graywolf_session=valid-token; Path=/"},
                )
            else:
                self._send_json(401, {"error": "bad credentials"})
            return

        if not self._check_auth():
            return

        if self.path == "/api/beacons":
            body = self._read_json()
            beacon_id = state["next_id"]
            state["next_id"] += 1
            record = {"id": beacon_id, **body}
            state["beacons"][beacon_id] = record
            state["ops"].append(("POST", "/api/beacons", beacon_id))
            self._send_json(201, record)
            return

        if self.path.startswith("/api/beacons/") and self.path.endswith("/send"):
            beacon_id = int(self.path.split("/")[3])
            if beacon_id not in state["beacons"]:
                self._send_json(404, {"error": "missing beacon"})
                return
            state["sent_ids"].append(beacon_id)
            state["ops"].append(("POST", self.path, beacon_id))
            self._send_json(200, {"sent": True})
            return

        self._send_json(404, {"error": "not found"})

    def do_PUT(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if not self._check_auth():
            return
        if self.path.startswith("/api/beacons/"):
            beacon_id = int(self.path.split("/")[3])
            if beacon_id not in state["beacons"]:
                self._send_json(404, {"error": "missing beacon"})
                return
            body = self._read_json()
            state["beacons"][beacon_id] = {"id": beacon_id, **body}
            state["ops"].append(("PUT", self.path, beacon_id))
            self._send_json(200, state["beacons"][beacon_id])
            return
        self._send_json(404, {"error": "not found"})


class TrackLeadersTests(unittest.TestCase):
    def test_parse_sample_xml_picks_latest_per_racer(self) -> None:
        xml_text = (HERE / "sample_trackleaders_feed.xml").read_text(encoding="utf-8")
        fixes, warnings = mod.parse_trackleaders_xml(xml_text)
        self.assertEqual(warnings, [])
        self.assertEqual([f.racer_id for f in fixes], ["0", "1"])

        r0, r1 = fixes
        self.assertEqual(r0.message_id, "2418212451")
        self.assertEqual(r0.esn, "0-2447989")
        self.assertAlmostEqual(r0.latitude, 64.50038)
        self.assertAlmostEqual(r0.longitude, -165.40660)
        self.assertEqual(r0.epoch, 1773665058)
        self.assertEqual(mod.elevation_to_alt_ft(r0.elevation_raw, "meters"), 0.0)

        self.assertEqual(r1.message_id, "2418211209")
        self.assertEqual(r1.esn, "0-2424201")
        self.assertAlmostEqual(r1.latitude, 64.50040)
        self.assertAlmostEqual(r1.longitude, -165.40649)

    def test_parse_out_of_order_and_skips_zero_coords_and_converts_elevation(self) -> None:
        xml_text = """
        <trackleaders_aggregate_feed>
          <trackleaders_feed>
            <trackleaders_racer_ID>12</trackleaders_racer_ID>
            <message>
              <id>100</id><esn>0-111</esn><esnName>0-111</esnName>
              <messageType>UNLIMITED-TRACK</messageType><messageDetail></messageDetail>
              <timestamp>2026-01-25T15:00:00.000Z</timestamp><timeInGMTSecond>1769353200</timeInGMTSecond>
              <latitude>46.7867</latitude><longitude>-92.1005</longitude>
              <batteryState>GOOD</batteryState><elevation>300.0</elevation>
            </message>
            <message>
              <id>102</id><esn>0-111</esn><esnName>0-111</esnName>
              <messageType>POWER-OFF</messageType><messageDetail></messageDetail>
              <timestamp>2026-01-25T15:20:00.000Z</timestamp><timeInGMTSecond>1769354400</timeInGMTSecond>
              <latitude>0.0</latitude><longitude>0.0</longitude>
              <batteryState>LOW</batteryState><elevation>-1.0</elevation>
            </message>
            <message>
              <id>101</id><esn>0-111</esn><esnName>0-111</esnName>
              <messageType>HELP</messageType><messageDetail>Need vet</messageDetail>
              <timestamp>2026-01-25T15:10:00.000Z</timestamp><timeInGMTSecond>1769353800</timeInGMTSecond>
              <latitude>47.001</latitude><longitude>-91.670</longitude>
              <batteryState>LOW</batteryState><elevation>304.8</elevation>
            </message>
          </trackleaders_feed>
        </trackleaders_aggregate_feed>
        """
        fixes, _ = mod.parse_trackleaders_xml(xml_text)
        self.assertEqual(len(fixes), 1)
        fix = fixes[0]
        self.assertEqual(fix.message_id, "101")
        self.assertAlmostEqual(mod.elevation_to_alt_ft(fix.elevation_raw, "meters"), 1000.0, places=1)
        comment = mod.format_comment(fix, {"name": "Musher A"})
        self.assertIn("Musher A", comment)
        self.assertIn("15:10Z", comment)
        self.assertIn("BAT:LOW", comment)
        self.assertIn("HELP", comment)
        self.assertIn("Need vet", comment)

    def test_csv_roster_lookup_by_id_and_esn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "roster.csv"
            csv_path.write_text(
                "racer_id,esn,object_name,name,active\n"
                "0,0-2447989,BG-MUSH0,Alice,true\n"
                "1,0-2424201,BG-MUSH1,Bob,false\n",
                encoding="utf-8",
            )
            roster = mod.load_roster(csv_path)
            xml_text = (HERE / "sample_trackleaders_feed.xml").read_text(encoding="utf-8")
            fixes, _ = mod.parse_trackleaders_xml(xml_text)
            racers, skipped = mod.build_racer_records(
                fixes=fixes,
                defaults={"object_prefix": "BG-", "zero_pad_id": 3},
                roster=roster,
                elevation_unit="meters",
                max_age_seconds=0,
            )
            self.assertEqual(len(racers), 1)
            self.assertEqual(racers[0]["object_name"], "BG-MUSH0")
            self.assertIn("Alice", racers[0]["comment"])
            self.assertEqual(len(skipped), 1)

    def test_end_to_end_mock_graywolf_sync_dedup_reauth_and_stale_recovery(self) -> None:
        sample_xml = (HERE / "sample_trackleaders_feed.xml").read_text(encoding="utf-8")
        server = http.server.HTTPServer(("127.0.0.1", 0), MockGrayWolfHandler)
        server.mock_state = {  # type: ignore[attr-defined]
            "feed_xml": sample_xml,
            "beacons": {},
            "channels": [{"id": 3, "name": "VHF-APRS"}],
            "next_id": 10,
            "sent_ids": [],
            "ops": [],
            "logins": 0,
            "expire_next_once": False,
        }
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                state_path = Path(tmp) / "state.json"
                export_path = Path(tmp) / "exported.json"
                defaults = {
                    "channel": 3,
                    "callsign": "KC0ZZQ-6",
                    "destination": "APGRWO",
                    "path": "WIDE1-1",
                    "send_path": "rf",
                    "symbol_table": "/",
                    "symbol": "p",
                    "object_prefix": "BG-",
                    "zero_pad_id": 3,
                }
                api = mod.GrayWolfAPI(
                    base_url=f"http://127.0.0.1:{port}/api",
                    headers={},
                    username="admin",
                    password="secret",
                )

                # 1st sync: creates 2 beacons and sends both without redundant PUT
                sent1 = mod.sync_once(
                    source=f"http://127.0.0.1:{port}/feed.xml",
                    feed_headers={},
                    feed_timeout=5.0,
                    defaults=defaults,
                    roster={},
                    elevation_unit="meters",
                    max_age_seconds=0.0,
                    interval_field="interval",
                    min_interval=0.0,
                    state_path=state_path,
                    write_json_path=export_path,
                    transmit=True,
                    force=False,
                    adopt_existing=False,
                    api=api,
                )
                self.assertEqual(sent1, 2)
                self.assertEqual(server.mock_state["logins"], 1)  # type: ignore[attr-defined]
                self.assertEqual(server.mock_state["sent_ids"], [10, 11])  # type: ignore[attr-defined]
                puts = [op for op in server.mock_state["ops"] if op[0] == "PUT"]  # type: ignore[attr-defined]
                self.assertEqual(puts, [])
                self.assertTrue(export_path.exists())

                # 2nd sync with unchanged feed + expired session cookie -> auto re-login, 0 sends
                server.mock_state["expire_next_once"] = True  # type: ignore[attr-defined]
                sent2 = mod.sync_once(
                    source=f"http://127.0.0.1:{port}/feed.xml",
                    feed_headers={},
                    feed_timeout=5.0,
                    defaults=defaults,
                    roster={},
                    elevation_unit="meters",
                    max_age_seconds=0.0,
                    interval_field="interval",
                    min_interval=0.0,
                    state_path=state_path,
                    write_json_path=None,
                    transmit=True,
                    force=False,
                    adopt_existing=False,
                    api=api,
                )
                self.assertEqual(sent2, 0)
                self.assertEqual(server.mock_state["logins"], 2)  # type: ignore[attr-defined]

                # 3rd sync: beacon 10 deleted remotely -> recovers by recreating beacon 10 cleanly
                del server.mock_state["beacons"][10]  # type: ignore[attr-defined]
                sent3 = mod.sync_once(
                    source=f"http://127.0.0.1:{port}/feed.xml",
                    feed_headers={},
                    feed_timeout=5.0,
                    defaults=defaults,
                    roster={},
                    elevation_unit="meters",
                    max_age_seconds=0.0,
                    interval_field="interval",
                    min_interval=0.0,
                    state_path=state_path,
                    write_json_path=None,
                    transmit=True,
                    force=False,
                    adopt_existing=False,
                    api=api,
                )
                self.assertEqual(sent3, 1)
                self.assertEqual(server.mock_state["sent_ids"], [10, 11, 12])  # type: ignore[attr-defined]
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
