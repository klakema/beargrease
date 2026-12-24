---
name: graywolf-rest-api
description: >-
  Complete reference and integration guide for the Graywolf APRS station REST Management API
  (github.com/chrissnell/graywolf). Use this skill whenever writing, debugging, or verifying
  scripts, clients, or automation that interact with Graywolf HTTP/WebSocket/SSE endpoints
  (authentication, beacons, channels, packets, stations, APRS messaging, digipeater, iGate,
  GPS, KISS/AGW, PTT, actions, or offline maps).
---

# Graywolf REST API Skill

Graywolf (`github.com/chrissnell/graywolf`) exposes a Go-based JSON REST Management API under `/api` (default listener `http://127.0.0.1:8080/api`).

## 1. Authentication & Public Endpoints

Graywolf is a single-user station. Every `/api/*` endpoint is mounted behind `webauth.RequireAuth` **except**:

- `GET /api/version` *(public — use for readiness/health probes before login)*
- `GET /api/auth/setup` *(public — returns `{"needs_setup": true|false}`)*
- `POST /api/auth/setup` *(public — creates first admin user; returns `403` once any user exists; password 8–72 bytes)*
- `POST /api/auth/login` *(public — validates `{"username", "password"}` and sets `Set-Cookie: graywolf_session=<token>; Path=/; HttpOnly; SameSite=Strict`)*
- `POST /api/auth/logout` *(public — invalidates session and clears `graywolf_session`)*

> **Note:** Even `GET /api/health` is mounted on the authenticated `apiMux` and requires a valid session.

### Auth Modes

1. **Desktop / Linux / Server (Session Cookie — default):**
   - `POST /api/auth/login` with `{"username": "...", "password": "..."}` → `200 {"status": "ok"}`.
   - Store and replay the `graywolf_session` cookie (default lifetime: 7 days).
   - `Secure` cookie flag is set when Graywolf binds to a non-loopback address; use HTTPS when remote so cookie jars transmit it.
   - Long-running scripts should handle HTTP `401` by re-calling `POST /api/auth/login` once and retrying the request.
2. **Android Build (Bearer Token):**
   - When launched with Android's per-launch bearer middleware, send `Authorization: Bearer <token>` on HTTP requests (or `?token=<hex>` on WebSocket upgrades). Cookie login is bypassed.

## 2. Global API Contracts (Critical!)

Follow these server invariants whenever constructing requests:

1. **Strict JSON decoding (`DisallowUnknownFields`):**
   Every request decoder rejects unrecognized or misspelled JSON keys with HTTP `400 {"error": "decode: json: unknown field ..."}`. Always check exact field names in [references/schemas.md](./references/schemas.md) before sending payloads.
2. **Replace-style `PUT`:**
   `PUT /api/<resource>/{id}` overwrites the entire record rather than patching individual fields. Always send the complete DTO (except specific pointer-nullable fields documented in [references/beacons-and-channels.md](./references/beacons-and-channels.md), such as `BeaconRequest.callsign: null` preserving an existing override).
3. **JSON key vs Go struct quirks:**
   - In `BeaconRequest` / `BeaconResponse`, the Go field `EverySeconds` serializes as **`"interval"`** — never send `"every_seconds"`.
   - Focused toggles exist for `PUT /api/channels/{id}/enabled` and `PUT /api/kiss/{id}/enabled` (`{"enabled": true|false}`) so you don't need a full `PUT`.
4. **Error & Method Contracts:**
   - All JSON errors use `{"error": "<message>"}` (`webtypes.ErrorResponse`).
   - Wrong HTTP verbs return `405 Method Not Allowed` with an `Allow` header (Go 1.22 method-scoped `ServeMux`).
   - `POST` creates return `201 Created`; `DELETE` returns `204 No Content`.
   - Optional/disabled subsystems (e.g., iGate disabled, Messages/AX.25/Maps unwired) return `503 Service Unavailable`.

## 3. Common Workflows

### Login & Verify Channels Before Transmitting Beacons (Python stdlib)

```python
import http.cookiejar, json, urllib.request

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
BASE = "http://127.0.0.1:8080/api"

def req(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method=method,
    )
    with opener.open(r, timeout=15) as resp:
        raw = resp.read().decode()
        return json.loads(raw) if raw else {}

req("POST", "/auth/login", {"username": "admin", "password": "secret"})
channels = req("GET", "/channels")          # verify TX-capable channel ID exists
beacons  = req("GET", "/beacons")           # inspect existing beacons
```

### Create / Update / Transmit an APRS Object Beacon

1. Verify target `channel` ID exists in `GET /api/channels` and is TX-capable (`POST`/`PUT /api/beacons` rejects non-existent or non-TX-capable channels with `400`).
2. `POST /api/beacons` with `"type": "object"`, `"object_name"` (1–9 chars), coordinates, `"symbol_table"` (`"/"` or `"\\"`), `"symbol"` (1 char), optional `"overlay"` (`0–9`/`A–Z`, only active when `symbol_table == "\\"`), and `"delay_seconds": 31536000`, `"interval": 31536000`, `"slot_seconds": -1` if you want script-driven sends only.
3. For subsequent updates, `PUT /api/beacons/{id}` with the full `BeaconRequest` body. (Graywolf always encodes live `*` objects; `DELETE /api/beacons/{id}` to retire a killed object.)
4. Trigger immediate transmission with `POST /api/beacons/{id}/send` → `200 {"status": "sent"}`.
5. **Relaying third-party APRS-IS objects onto RF:** Graywolf's native IS→RF iGate only forwards non-message packets matching the station's own base callsign (`sourceIsOwnSSID`), so third-party APRS-IS object relays must push via `/api/beacons` with `"send_path": "rf"` and `"path": "WIDE1-1,NOGATE"`.

### Query Live APRS Data & Messaging

- **Recent packets:** `GET /api/packets?since=<RFC3339>&source=rf|is&type=...&direction=RX|TX|IS&channel=<id>&limit=<n>`
- **Heard stations:** `GET /api/stations` (plus `GET /api/stations/autocomplete`)
- **Heatmap:** `GET /api/heatmap?bbox=minLon,minLat,maxLon,maxLat&timerange=3600` (GeoJSON `FeatureCollection`)
- **APRS Messaging:** `GET/POST /api/messages`, `GET /api/messages/conversations`, live SSE stream at `GET /api/messages/events`
- **AX.25 Terminal:** WebSocket at `GET /api/ax25/terminal` (same-origin enforced)
- **Station status & logs:** `GET /api/status`, `GET /api/system-logs`, `GET /api/storage/usage`

## 4. Verification Checklist

When integrating a script against a running Graywolf instance:

1. Probe `GET /api/version` (no auth) to confirm connectivity and build version.
2. Authenticate via `POST /api/auth/login` and verify a `graywolf_session` cookie is present.
3. Fetch `GET /api/channels` and confirm the configured channel ID exists and is TX-capable.
4. Keep scripts dry-run by default before calling mutating or RF-transmitting endpoints (`POST /api/beacons/{id}/send`, `POST /api/messages`, `POST /api/channels/{id}/ptt`, `POST /api/channels/{id}/test-tx`).

## 5. Detailed References (Load On Demand)

- **[references/beacons-and-channels.md](./references/beacons-and-channels.md)** — Full `BeaconRequest` JSON template, validation rules, `callsign` 3-state semantics, `SendNow` error status mapping (`409`/`422`/`503`), and `ChannelRequest` / `backing` details.
- **[references/endpoints.md](./references/endpoints.md)** — Complete table of all 114+ REST endpoints across all 30 resource groups plus WebSocket, SSE, heatmap, and tile routes.
- **[references/schemas.md](./references/schemas.md)** — Exact field names, JSON types, and enums for all 170 Graywolf DTO definitions.
