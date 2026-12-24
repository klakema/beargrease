# Graywolf Beacons, Channels & APRS Transmission Deep Dive

This reference documents the exact wire shapes, validation rules, and runtime behaviors for Graywolf's `/api/beacons`, `/api/smart-beacon`, and `/api/channels` endpoints (from `pkg/webapi/beacons.go`, `pkg/webapi/dto/beacon.go`, and `pkg/webapi/dto/channel.go`).

## Beacons (`/api/beacons`)

### Endpoints

| Method | Path | Behavior |
| :--- | :--- | :--- |
| `GET` | `/api/beacons` | Returns `[]BeaconResponse` (bare JSON array). |
| `POST` | `/api/beacons` | Validates body, checks channel exists and is TX-capable, persists, signals beacon scheduler reload, returns `201 BeaconResponse` (with assigned `id`). |
| `GET` | `/api/beacons/{id}` | Returns `200 BeaconResponse` or `404`. |
| `PUT` | `/api/beacons/{id}` | Replace-style update (except `callsign: null`/omitted preserves stored override). Signals beacon scheduler reload. Returns `200 BeaconResponse`. |
| `DELETE` | `/api/beacons/{id}` | Deletes beacon and signals beacon scheduler reload. Returns `204 No Content`. |
| `POST` | `/api/beacons/{id}/send` | Triggers immediate one-shot transmission via the beacon scheduler ("Beacon Now"). Returns `200 {"status": "sent"}`. |

### `BeaconRequest` Wire Format

```json
{
  "type": "object",
  "channel": 3,
  "callsign": "KC0ZZQ-6",
  "destination": "APGRWO",
  "path": "WIDE1-1",
  "use_gps": false,
  "latitude": 46.7867,
  "longitude": -92.1005,
  "alt_ft": 0,
  "ambiguity": 0,
  "symbol_table": "/",
  "symbol": "p",
  "overlay": "",
  "position_format": "compressed",
  "messaging": false,
  "comment": "Beargrease #1 12:44Z",
  "comment_cmd": "",
  "custom_info": "",
  "object_name": "BG-001",
  "power": 0,
  "height": 0,
  "gain": 0,
  "dir": 0,
  "freq": "",
  "tone": "",
  "freq_offset": "",
  "delay_seconds": 31536000,
  "interval": 31536000,
  "slot_seconds": -1,
  "smart_beacon": false,
  "sb_fast_speed": 0,
  "sb_slow_speed": 0,
  "sb_fast_rate": 0,
  "sb_slow_rate": 0,
  "sb_turn_angle": 0,
  "sb_turn_slope": 0,
  "sb_min_turn_time": 0,
  "send_path": "rf",
  "enabled": true
}
```

### Critical Field Rules & Gotchas

1. **JSON key is `"interval"` (not `"every_seconds"`):**
   In Go (`dto.BeaconRequest`), the struct field is `EverySeconds`, but its JSON wire tag is `json:"interval"`. Sending `"every_seconds"` fails with HTTP `400` because of `DisallowUnknownFields()`.
2. **Beacon `type` values:**
   `"position"`, `"object"`, `"tracker"`, `"custom"`, `"igate"`. (Graywolf models APRS named map entities as `"object"`, not `"item"`.)
3. **Three-state `callsign` field (`*string` on request, `string` on response):**
   - `null` or omitted on `PUT`: leaves the existing stored callsign override unchanged. On `POST`, treated as `""`.
   - `""`: inherits from Station Config (`GET/PUT /api/station/config`) at transmit time.
   - Non-empty string: explicit override (validated via `ax25.ParseAddress`, SSID must be `0..15`).
4. **Channel validation on `POST` and `PUT`:**
   - `channel` is a `uint32` channel ID. `0` means "none" (allowed only where appropriate, e.g. `is_only`).
   - Non-zero `channel` must exist (`ValidateChannelRef`) **and** be TX-capable (`requireTxCapableChannel`), otherwise returns HTTP `400`.
5. **`send_path` enum:**
   - `"rf"` (RF only), `"both"` (RF + APRS-IS), `"is_only"` (APRS-IS only). Empty string normalizes to `"rf"`.
6. **`position_format` & `ambiguity` (APRS 1.01 rules):**
   - Valid `position_format`: `"compressed"` (default if empty), `"uncompressed"`, `"mic_e"`.
   - `ambiguity`: `0..4`. Must be `0` when `position_format` is `"compressed"` (only `"uncompressed"` and `"mic_e"` support ambiguity).
7. **Coordinate checks:**
   - For `"position"` and `"igate"`, if `use_gps` is `false`, `latitude` and `longitude` cannot both be `0`.
8. **Address checks:**
   - `destination` (default `APGRWO`) and each comma-separated element of `path` (e.g. `WIDE1-1,WIDE2-1`) are validated with `ax25.ParseAddress`.
9. **APRS Symbol & Overlay rules (`pkg/app/adapters.go`):**
   - `symbol_table`: `"/"` (primary table, default if empty) or `"\\"` (alternate table).
   - `symbol`: single ASCII character (default `"-"` if empty).
   - `overlay`: optional single digit (`0–9`) or uppercase letter (`A–Z`). **Only applied when `symbol_table` is `"\\"`** — per APRS 1.01, Graywolf transmits `overlay[0]` in the table byte on the air.
   - Graywolf's object encoder (`pkg/beacon/builder.go`) always encodes live (`*`) objects; to retire a killed (`_`) object, disable or `DELETE /api/beacons/{id}`.
10. **On-demand-only transmission & RF loop avoidance:**
   - When an external script drives transmissions via `POST /api/beacons/{id}/send`, set `"delay_seconds": 31536000`, `"interval": 31536000`, `"slot_seconds": -1`, `"smart_beacon": false`, `"enabled": true` so the scheduler does not fire periodic transmissions on its own.
   - When relaying objects that already exist on APRS-IS onto local RF, use `"send_path": "rf"` and `"path": "WIDE1-1,NOGATE"` (or `RFONLY`) so local digipeaters repeat the packet while nearby iGates do not re-inject it back into APRS-IS.

## iGate IS→RF Gating Constraints (`/api/igate/config` & `/api/igate/filters`)

- **Hardcoded non-message ownership gate (`pkg/igate/igate.go`, `shouldForwardISToRF`):**
  - Directed APRS messages (`PacketMessage`, non-bulletin/non-NWS) follow the heard-direct RF rule.
  - All non-message packets (positions, objects, items, weather, status, telemetry) are **only** forwarded IS→RF if their source base callsign matches Graywolf's own station base callsign (and is not the exact transmitting SSID). Even with an `object` allow filter, Graywolf's native iGate **will drop objects injected by another callsign** — use an external APRS-IS client driving `/api/beacons` instead.
- **`server_filter` syntax (`PUT /api/igate/config`):**
  - Uses standard `javAPRSFilter` space-separated **OR** clauses; containing `|` is rejected with HTTP `400`.
- **Filter rule patterns (`POST/PUT /api/igate/filters`):**
  - `type` values: `"callsign"`, `"prefix"`, `"message_dest"`, `"object"`, `"packet_type"`.
  - Trailing `*` wildcards are only valid for `"object"` and `"message_dest"`; bare `"*"` is only permitted for `"message_dest"`.

### `POST /api/beacons/{id}/send` Status Codes

| Status | Meaning |
| :--- | :--- |
| `200` | Queued/sent (`{"status": "sent"}`). |
| `400` | Invalid numeric `id`. |
| `404` | Beacon `id` does not exist. |
| `409` | `SendNowErrorChannelMode` — channel mode/state conflict (e.g. packet-only or disabled). |
| `422` | `SendNowErrorBuild` / `SendNowErrorEncode` — packet could not be built/encoded (e.g. missing GPS fix or invalid object config). |
| `503` | `SendNowErrorSubmit` (transient TX submit failure) or beacon scheduler not wired. |

---

## Channels (`/api/channels`)

### Key Endpoints

- `GET /api/channels` — Returns `[]ChannelResponse` with runtime `backing` (`summary`: `"modem" | "kiss-tnc" | "unbound"`, `health`: `"live" | "down"`) and `ptt` summaries.
- `GET /api/channels/{id}` / `POST /api/channels` / `PUT /api/channels/{id}` / `DELETE /api/channels/{id}`
- `PUT /api/channels/{id}/enabled` — Toggle channel up/down (`{"enabled": true|false}`) without re-sending the full channel definition.
- `GET /api/channels/{id}/stats` — Per-channel RX/TX counters.
- `GET /api/channels/{id}/referrers` — Lists beacons/digipeater/iGate configs referencing this channel.
- `POST /api/channels/{id}/ptt` — Manual PTT key/unkey.
- `POST /api/channels/{id}/test-tx` — Transmit a test signal (CW callsign or tone).

### Channel Validation Rules

- `name` and `modem_type` are required.
- `mode`: `"aprs"`, `"packet"`, or `"aprs+packet"`.
- `input_device_id` (`*uint32`):
  - `null` = KISS-only channel (`output_device_id` must be `0`).
  - `0` is rejected (`400`) as ambiguous — pass `null` or a valid input audio device ID.
- `enabled` (`*bool`): omitted/`null` defaults to `true`.
