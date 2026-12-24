#!/usr/bin/env python3
"""Tests for beargrease_aprsis_to_graywolf.py."""

from __future__ import annotations

import http.server
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

import beargrease_aprsis_to_graywolf as mod

HERE = Path(__file__).resolve().parent


def encode_base91_lat_lon(lat: float, lon: float) -> str:
    y = int(round(380926.0 * (90.0 - lat)))
    x = int(round(190463.0 * (180.0 + lon)))

    def enc4(v: int) -> str:
        chars = []
        for _ in range(4):
            chars.append(chr((v % 91) + 33))
            v //= 91
        return "".join(reversed(chars))

    return enc4(y) + enc4(x)


class MockGrayWolfHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, code: int, payload: object | None, extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(code)
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        if payload is None:
            self.end_headers()
            return
        data = json.dumps(payload).encode("utf-8")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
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
        if "graywolf_session=gw-tok" not in cookie:
            self._send_json(401, {"error": "unauthorized"})
            return False
        return True

    def do_GET(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if self.path == "/api/version":
            self._send_json(200, {"version": "0.9.0", "commit": "test"})
            return
        if not self._check_auth():
            return
        if self.path == "/api/channels":
            self._send_json(200, state["channels"])
            return
        if self.path == "/api/beacons":
            self._send_json(200, list(state["beacons"].values()))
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
                    {"status": "ok"},
                    extra_headers={"Set-Cookie": "graywolf_session=gw-tok; Path=/"},
                )
            else:
                self._send_json(401, {"error": "invalid credentials"})
            return
        if not self._check_auth():
            return
        if self.path == "/api/beacons":
            body = self._read_json()
            bid = state["next_id"]
            state["next_id"] += 1
            rec = {"id": bid, **body}
            state["beacons"][bid] = rec
            self._send_json(201, rec)
            return
        if self.path.startswith("/api/beacons/") and self.path.endswith("/send"):
            bid = int(self.path.split("/")[3])
            state["sent"].append((bid, state["beacons"][bid]["object_name"], state["beacons"][bid]["comment"]))
            self._send_json(200, {"status": "sent"})
            return
        self._send_json(404, {"error": "not found"})

    def do_PUT(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if not self._check_auth():
            return
        if self.path.startswith("/api/beacons/"):
            bid = int(self.path.split("/")[3])
            body = self._read_json()
            state["beacons"][bid] = {"id": bid, **body}
            self._send_json(200, state["beacons"][bid])
            return
        self._send_json(404, {"error": "not found"})

    def do_DELETE(self) -> None:
        state = self.server.mock_state  # type: ignore[attr-defined]
        if not self._check_auth():
            return
        if self.path.startswith("/api/beacons/"):
            bid = int(self.path.split("/")[3])
            state["beacons"].pop(bid, None)
            state["deleted"].append(bid)
            self._send_json(204, None)
            return
        self._send_json(404, {"error": "not found"})


class APRSISBridgeTests(unittest.TestCase):
    def test_parse_uncompressed_object_item_overlay_and_killed(self) -> None:
        p1 = mod.parse_tnc2_line(
            "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB001    *241505z4703.25N/09138.10Wp/A=000910 Bib1 ETA Two Harbors 15:25"
        )
        self.assertIsNotNone(p1)
        assert p1 is not None
        self.assertEqual(p1.kind, "object")
        self.assertEqual(p1.object_name, "JB001")
        self.assertTrue(p1.alive)
        self.assertEqual(p1.entry_station, "T2NORTH")
        self.assertAlmostEqual(p1.latitude, 47.0 + 3.25 / 60.0, places=5)
        self.assertAlmostEqual(p1.longitude, -(91.0 + 38.10 / 60.0), places=5)
        self.assertAlmostEqual(p1.alt_ft, 910.0)
        self.assertEqual((p1.symbol_table, p1.symbol, p1.overlay), ("/", "p", ""))
        self.assertEqual(p1.comment, "Bib1 ETA Two Harbors 15:25")

        # Overlay digit '2' -> alternate table '\' + overlay '2'
        p2 = mod.parse_tnc2_line(
            "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB014    *241505z4735.12N209051.40WpBib14 ETA Sawbill 16:10"
        )
        assert p2 is not None
        self.assertEqual((p2.symbol_table, p2.symbol, p2.overlay), ("\\", "p", "2"))

        # APRS Item
        p3 = mod.parse_tnc2_line(
            "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:)JB022!4745.00N/09020.50WpBib22 ETA Trail Center"
        )
        assert p3 is not None
        self.assertEqual(p3.kind, "item")
        self.assertEqual(p3.object_name, "JB022")
        self.assertTrue(p3.alive)

        # Killed Object
        p4 = mod.parse_tnc2_line(
            "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB099    _241505z4745.00N/09020.50WpScratched"
        )
        assert p4 is not None
        self.assertFalse(p4.alive)

    def test_parse_compressed_object(self) -> None:
        b91 = encode_base91_lat_lon(47.25, -91.50)
        # csT = "  T" (no course/speed/alt), symbol_table '/' symbol 'p'
        line = f"KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB010    *241505z/{b91}p  TBib10 ETA Finland 18:00"
        pkt = mod.parse_tnc2_line(line)
        self.assertIsNotNone(pkt)
        assert pkt is not None
        self.assertAlmostEqual(pkt.latitude, 47.25, places=4)
        self.assertAlmostEqual(pkt.longitude, -91.50, places=4)
        self.assertEqual((pkt.symbol_table, pkt.symbol, pkt.overlay), ("/", "p", ""))
        self.assertEqual(pkt.comment, "Bib10 ETA Finland 18:00")

    def test_strict_local_filter_blocks_imposters_self_wrong_prefix_and_out_of_bbox(self) -> None:
        cfg = mod.load_json(HERE / "skyport_config.json", "skyport_config")
        flt = mod.build_filter_config(cfg, cfg["defaults"])
        lines = (HERE / "sample_aprsis_feed.txt").read_text(encoding="utf-8").splitlines()
        accepted = []
        rejected = []
        for line in lines:
            pkt = mod.parse_tnc2_line(line)
            if pkt is None:
                continue
            ok, reason = mod.packet_matches_filter(pkt, flt)
            if ok:
                accepted.append(pkt.object_name)
            else:
                rejected.append((pkt.object_name, reason))
        # JB001 (x2), JB014, JB022, JB099 accepted; JB007, self JB001, TEST01, JB055 rejected
        self.assertEqual(accepted, ["JB001", "JB001", "JB014", "JB022", "JB099"])
        self.assertEqual(len(rejected), 4)

    def test_live_mock_aprsis_to_mock_graywolf_end_to_end(self) -> None:
        # 1. Start mock GrayWolf REST server
        gw_server = http.server.HTTPServer(("127.0.0.1", 0), MockGrayWolfHandler)
        gw_server.mock_state = {  # type: ignore[attr-defined]
            "channels": [{"id": 3, "name": "VHF-APRS", "enabled": True}],
            "beacons": {},
            "next_id": 100,
            "sent": [],
            "deleted": [],
            "logins": 0,
            "expire_next_once": False,
        }
        gw_port = gw_server.server_address[1]
        gw_thread = threading.Thread(target=gw_server.serve_forever, daemon=True)
        gw_thread.start()

        # 2. Start mock APRS-IS TCP server
        aprs_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        aprs_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        aprs_sock.bind(("127.0.0.1", 0))
        aprs_port = aprs_sock.getsockname()[1]
        aprs_sock.listen(1)
        received_login: list[str] = []

        def serve_aprsis() -> None:
            conn, _ = aprs_sock.accept()
            with conn:
                login = conn.recv(1024).decode("ascii", errors="replace").strip()
                received_login.append(login)
                payload = (
                    "# aprsc mock server\r\n"
                    "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB001    *241500z4701.50N/09140.20WpBib1 ETA Two Harbors 15:30\r\n"
                    "N0CALL-9>APRS,TCPIP*,qAC,T2NORTH:;JB007    *241500z4710.00N/09130.00WpImposter\r\n"
                    "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB001    *241505z4703.25N/09138.10WpBib1 ETA Two Harbors 15:25\r\n"
                    "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB014    *241505z4735.12N209051.40WpBib14 ETA Sawbill 16:10\r\n"
                )
                conn.sendall(payload.encode("utf-8"))
                time.sleep(0.5)

        aprs_thread = threading.Thread(target=serve_aprsis, daemon=True)
        aprs_thread.start()

        try:
            with tempfile.TemporaryDirectory() as tmp:
                cfg = mod.load_json(HERE / "skyport_config.json", "skyport_config")
                flt = mod.build_filter_config(cfg, cfg["defaults"])
                queue = mod.CoalescingQueue()
                stop_event = threading.Event()

                reader = threading.Thread(
                    target=mod.aprsis_reader_loop,
                    kwargs={
                        "host": "127.0.0.1",
                        "port": aprs_port,
                        "login_callsign": "KC0ZZQ-6",
                        "server_filter": "b/KB3PLX-10",
                        "flt": flt,
                        "queue": queue,
                        "stop_event": stop_event,
                        "idle_timeout": 5.0,
                    },
                    daemon=True,
                )
                reader.start()

                # Wait briefly for all mock packets to arrive & coalesce
                deadline = time.time() + 3.0
                while queue.size() < 2 and time.time() < deadline:
                    time.sleep(0.05)
                stop_event.set()
                queue.close()
                reader.join(timeout=2.0)

                self.assertEqual(len(received_login), 1)
                self.assertIn("user KC0ZZQ-6 pass -1", received_login[0])
                self.assertIn("filter b/KB3PLX-10", received_login[0])

                api = mod.GrayWolfAPI(
                    base_url=f"http://127.0.0.1:{gw_port}/api",
                    headers={},
                    username="admin",
                    password="secret",
                )
                bridge = mod.GrayWolfBridge(
                    defaults=cfg["defaults"],
                    state_path=Path(tmp) / "state.json",
                    api=api,
                    transmit=True,
                    force=False,
                    adopt_existing=False,
                    min_interval=0.0,
                    min_move_meters=25.0,
                    refresh_seconds=0.0,
                    delete_on_kill=True,
                )
                bridge.preflight()

                while True:
                    pkt = queue.pop(timeout=0.0)
                    if pkt is None:
                        break
                    bridge.handle_packet(pkt)

                sent = gw_server.mock_state["sent"]  # type: ignore[attr-defined]
                self.assertEqual(len(sent), 2)
                self.assertEqual(sent[0][1], "JB001")
                # Must have sent the coalesced NEWER comment for JB001
                self.assertEqual(sent[0][2], "Bib1 ETA Two Harbors 15:25")
                self.assertEqual(sent[1][1], "JB014")
                self.assertEqual(gw_server.mock_state["beacons"][101]["overlay"], "2")  # type: ignore[attr-defined]
                self.assertEqual(gw_server.mock_state["beacons"][100]["path"], "WIDE1-1,NOGATE")  # type: ignore[attr-defined]

                # Expire session cookie and send a killed object for JB001 -> auto re-login + DELETE
                gw_server.mock_state["expire_next_once"] = True  # type: ignore[attr-defined]
                kill_pkt = mod.parse_tnc2_line(
                    "KB3PLX-10>APRS,TCPIP*,qAC,T2NORTH:;JB001    _241510z4703.25N/09138.10WpScratched"
                )
                assert kill_pkt is not None
                res = bridge.handle_packet(kill_pkt)
                self.assertEqual(res, "killed")
                self.assertEqual(gw_server.mock_state["logins"], 2)  # type: ignore[attr-defined]
                self.assertEqual(gw_server.mock_state["deleted"], [100])  # type: ignore[attr-defined]
        finally:
            aprs_sock.close()
            gw_server.shutdown()
            gw_server.server_close()


if __name__ == "__main__":
    unittest.main()
