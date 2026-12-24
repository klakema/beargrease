# Graywolf REST API DTO Schemas Reference

Extracted from `github.com/chrissnell/graywolf` (`pkg/webapi/docs/gen/swagger.json`, commit `bde16a17`, 2026-10-30).
Every request decoder uses `json.Decoder.DisallowUnknownFields()` — misspelled or unrecognized keys return HTTP 400.

## `aprs.Capabilities`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `entries` | `map[string]string` | key → value (value empty for flag entries) |

## `aprs.DecodedAPRSPacket`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `caps` | `aprs.Capabilities` | — |
| `channel` | `integer` | — |
| `comment` | `string` | residual free-form text after structured fields |
| `dest` | `string` | — |
| `df` | `aprs.DirectionFinding` | — |
| `direction` | `any` | Direction identifies the ingress path: DirectionRF for packets heard over RF via the modem bridge / KISS / AGW, DirectionIS for packets received from APRS-IS by the iGate. Unset (DirectionUnknown) when the packet is synthesized (e.g. inner third-party decode, tests) or constructed before ingress provenance is known. |
| `item` | `aprs.Item` | — |
| `message` | `aprs.Message` | — |
| `micE` | `aprs.MicE` | — |
| `object` | `aprs.Object` | — |
| `path` | `[string]` | — |
| `position` | `aprs.Position` | — |
| `quality` | `integer` | modem-reported quality (0..100) if available |
| `raw` | `[integer]` | original AX.25 frame bytes |
| `source` | `string` | callsign-SSID |
| `status` | `string` | for '>' status reports |
| `telemetry` | `aprs.Telemetry` | — |
| `telemetryMeta` | `any` | PARM/UNIT/EQNS/BITS metadata (APRS101 ch 13) |
| `thirdParty` | `any` | recursively-decoded inner packet for '}' traffic (APRS101 ch 20) |
| `timestamp` | `string` | — |
| `type` | `aprs.PacketType` | — |
| `weather` | `aprs.Weather` | — |

## `aprs.DeviceInfo`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `class` | `string` | — |
| `model` | `string` | — |
| `vendor` | `string` | — |

## `aprs.Direction`
Type: `string`

## `aprs.DirectionFinding`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bearing` | `integer` | degrees true |
| `number` | `integer` | 0..9 station count |
| `quality` | `integer` | 0..9 |
| `range` | `integer` | miles |

## `aprs.Item`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `comment` | `string` | — |
| `live` | `boolean` | — |
| `name` | `string` | — |
| `position` | `aprs.Position` | — |

## `aprs.Message`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `addressee` | `string` | 1..9 chars, space-padded in packet |
| `hasReplyAck` | `boolean` | true if a reply-ack trailer was present (ack may still be "") |
| `isAck` | `boolean` | — |
| `isBulletin` | `boolean` | addressee starts with BLN |
| `isNWS` | `boolean` | NWS-originated |
| `isRej` | `boolean` | — |
| `messageID` | `string` | optional identifier used for ACK/REJ correlation |
| `replyAck` | `string` | piggybacked reply-ack id (aprs11/replyacks), empty if absent |
| `text` | `string` | — |

## `aprs.MicE`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `manufacturer` | `string` | e.g. "Kenwood TH-D74", "" if unknown |
| `messageCode` | `integer` | 0..7 index into the standard Mic-E message table |
| `messageText` | `string` | — |
| `position` | `aprs.Position` | — |
| `status` | `string` | trailing status text |

## `aprs.Object`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `comment` | `string` | — |
| `live` | `boolean` | — |
| `name` | `string` | — |
| `position` | `aprs.Position` | — |
| `timestamp` | `string` | — |

## `aprs.PHG`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `directivity` | `integer` | 0=omni, 1..8 = 45°·d compass direction (N, NE, E, …) |
| `gainDB` | `integer` | g dB (0..9) |
| `heightFt` | `integer` | 10·2^h feet above average terrain |
| `powerWatts` | `integer` | p² watts |
| `raw` | `string` | four-digit "phgd" body (e.g. "7700"); never includes the "PHG" prefix |

## `aprs.PacketType`
Type: `string`

## `aprs.Position`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `altitude` | `number` | meters (0 if none reported) |
| `ambiguity` | `integer` | 0..4, digits of ambiguity introduced by spaces |
| `compressed` | `boolean` | — |
| `course` | `integer` | degrees true (0..359) |
| `daodatum` | `integer` | DAO datum byte (APRS101 DAO extension), 0 if not present |
| `hasAlt` | `boolean` | — |
| `hasCourse` | `boolean` | — |
| `latitude` | `number` | decimal degrees, positive north |
| `localTime` | `boolean` | true if the timestamp was the '/' local-time form (APRS101 ch 6) |
| `longitude` | `number` | decimal degrees, positive east |
| `phg` | `any` | decoded Power/Height/Gain/Directivity extension (APRS101 ch 7), nil if not present |
| `speed` | `number` | knots |
| `symbol` | `aprs.Symbol` | — |
| `timestamp` | `string` | nil if positionless or no embedded time |

## `aprs.Symbol`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `code` | `integer` | — |
| `table` | `integer` | — |

## `aprs.Telemetry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `analog` | `[number]` | — |
| `analogHas` | `[boolean]` | true for channels actually reported (distinguishes 0 from missing) |
| `comment` | `string` | trailing free-form |
| `digital` | `integer` | bits 0..7 (only lower 8) |
| `hasDigital` | `boolean` | — |
| `seq` | `integer` | 0..999, -1 if absent |

## `aprs.TelemetryMeta`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bits` | `integer` | BITS. sense-bits bitmap (active-high per bit) |
| `eqns` | `[[number]]` | a, b, c coefficients per analog channel |
| `kind` | `string` | "parm", "unit", "eqns", or "bits" |
| `parm` | `[string]` | — |
| `projectName` | `string` | BITS. project title |
| `unit` | `[string]` | — |

## `aprs.Weather`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `hasHumidity` | `boolean` | — |
| `hasLuminosity` | `boolean` | — |
| `hasPressure` | `boolean` | — |
| `hasRain1h` | `boolean` | — |
| `hasRain24h` | `boolean` | — |
| `hasRainMid` | `boolean` | — |
| `hasRawRain` | `boolean` | — |
| `hasSnow` | `boolean` | — |
| `hasTemp` | `boolean` | — |
| `hasWindDir` | `boolean` | — |
| `hasWindGust` | `boolean` | — |
| `hasWindSpeed` | `boolean` | — |
| `humidity` | `integer` | percent (0..100) |
| `luminosity` | `integer` | watts/m^2 |
| `pressure` | `number` | tenths of millibar (e.g. 10132 = 1013.2) |
| `rain1Hour` | `number` | hundredths of an inch |
| `rain24Hour` | `number` | — |
| `rainSinceMid` | `number` | — |
| `rawRainCounter` | `integer` | raw rain counter ('#' field) |
| `snowfall24h` | `number` | inches (via 's' after 'g') |
| `softwareType` | `string` | one-letter software code (e.g. 'w', 'x', 'd') |
| `temperature` | `number` | degrees F |
| `weatherUnitTag` | `string` | 2..4 ASCII letters identifying the unit/model |
| `windDirection` | `integer` | degrees true |
| `windGust` | `number` | mph (5-minute peak) |
| `windSpeed` | `number` | mph (1-minute sustained) |

## `configstore.Referrer`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | `integer` | — |
| `name` | `string` | — |
| `type` | `string` | — |

## `dto.AX25SessionProfile`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel_id` | `integer` | — |
| `dest_call` | `string` | — |
| `dest_ssid` | `integer` | — |
| `id` | `integer` | — |
| `last_used` | `string` | — |
| `local_call` | `string` | — |
| `local_ssid` | `integer` | — |
| `maxframe` | `integer` | — |
| `mod128` | `boolean` | — |
| `n2` | `integer` | — |
| `name` | `string` | — |
| `paclen` | `integer` | — |
| `pinned` | `boolean` | — |
| `t1_ms` | `integer` | — |
| `t2_ms` | `integer` | — |
| `t3_ms` | `integer` | — |
| `via_path` | `string` | — |

## `dto.AX25SessionProfilePin`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `pinned` | `boolean` | — |

## `dto.AX25TerminalConfig`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `cursor_blink` | `boolean` | — |
| `default_modulo` | `integer` | — |
| `default_paclen` | `integer` | — |
| `macros` | `[dto.AX25TerminalMacro]` | — |
| `raw_tail_filter` | `string` | — |
| `scrollback_rows` | `integer` | — |

## `dto.AX25TerminalConfigPatch`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `cursor_blink` | `boolean` | — |
| `default_modulo` | `integer` | — |
| `default_paclen` | `integer` | — |
| `macros` | `[dto.AX25TerminalMacro]` | — |
| `raw_tail_filter` | `string` | — |
| `scrollback_rows` | `integer` | — |

## `dto.AX25TerminalMacro`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `label` | `string` | — |
| `payload` | `string` | — |

## `dto.AX25TranscriptDetail`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `entries` | `[dto.AX25TranscriptEntry]` | — |
| `session` | `dto.AX25TranscriptSession` | — |

## `dto.AX25TranscriptEntry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `direction` | `string` | rx\|tx |
| `id` | `integer` | — |
| `kind` | `string` | data\|event |
| `payload` | `[integer]` | — |
| `ts` | `string` | — |

## `dto.AX25TranscriptSession`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `byte_count` | `integer` | — |
| `channel_id` | `integer` | — |
| `end_reason` | `string` | — |
| `ended_at` | `string` | — |
| `frame_count` | `integer` | — |
| `id` | `integer` | — |
| `peer_call` | `string` | — |
| `peer_ssid` | `integer` | — |
| `started_at` | `string` | — |
| `via_path` | `string` | — |

## `dto.AcceptInviteRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | required; Callsign is the tactical label to subscribe to. Required. Must match the APRS tactical syntax (1-9 of [A-Z0-9-]) after uppercase normalization. |
| `source_message_id` | `integer` | SourceMessageID, when non-zero, identifies the inbound invite message that triggered the accept. Used only for audit — the handler sets InviteAcceptedAt on that row if it resolves to a valid invite for the same tactical. Zero = accept without audit. |

## `dto.AcceptInviteResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `already_member` | `boolean` | AlreadyMember is true when the operator was already subscribed and enabled before this request. Lets the UI suppress the "Joined TAC" toast and emit "Already a member" instead. |
| `tactical` | `any` | Tactical is the post-accept state of the subscription. Always populated with Enabled=true (accept is the "turn it on" verb). |

## `dto.Action`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `arg_mode` | `string` | "kv" (default) \| "freeform" |
| `arg_schema` | `[dto.ArgSpec]` | — |
| `command_path` | `string` | — |
| `description` | `string` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `last_invoked_at` | `string` | — |
| `last_invoked_by` | `string` | — |
| `max_reply_lines` | `integer` | — |
| `name` | `string` | — |
| `otp_credential_id` | `integer` | — |
| `otp_required` | `boolean` | — |
| `queue_depth` | `integer` | — |
| `rate_limit_sec` | `integer` | — |
| `sender_allowlist` | `string` | — |
| `timeout_sec` | `integer` | — |
| `type` | `string` | "command" \| "webhook" |
| `webhook_body_template` | `string` | — |
| `webhook_headers` | `map[string]string` | — |
| `webhook_method` | `string` | — |
| `webhook_url` | `string` | — |
| `working_dir` | `string` | — |

## `dto.ActionInvocation`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action_id` | `integer` | — |
| `action_name` | `string` | — |
| `args` | `map[string]string` | — |
| `created_at` | `string` | — |
| `exit_code` | `integer` | — |
| `http_status` | `integer` | — |
| `id` | `integer` | — |
| `otp_credential_id` | `integer` | — |
| `otp_verified` | `boolean` | — |
| `output_capture` | `string` | — |
| `reply_line_count` | `integer` | — |
| `reply_text` | `string` | — |
| `sender_call` | `string` | — |
| `source` | `string` | — |
| `status` | `string` | — |
| `status_detail` | `string` | — |
| `truncated` | `boolean` | — |

## `dto.ActionListenerAddressee`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `addressee` | `string` | — |
| `created_at` | `string` | — |
| `id` | `integer` | — |

## `dto.AgwRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsigns` | `string` | — |
| `enabled` | `boolean` | — |
| `listen_addr` | `string` | — |

## `dto.AgwResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsigns` | `string` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `listen_addr` | `string` | — |

## `dto.ArgSpec`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `key` | `string` | — |
| `max_len` | `integer` | — |
| `regex` | `string` | — |
| `required` | `boolean` | — |

## `dto.AudioDeviceDeleteConflict`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channels` | `[dto.ChannelResponse]` | — |
| `error` | `string` | — |

## `dto.AudioDeviceDeleteResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `deleted` | `[dto.ChannelResponse]` | — |

## `dto.AudioDeviceLevelsResponse`
Type: `object`

## `dto.AudioDeviceRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channels` | `integer` | — |
| `device_path` | `string` | — |
| `direction` | `string` | — |
| `format` | `string` | — |
| `gain_db` | `number` | — |
| `name` | `string` | — |
| `sample_rate` | `integer` | — |
| `source_type` | `string` | — |

## `dto.AudioDeviceResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channels` | `integer` | — |
| `device_path` | `string` | — |
| `direction` | `string` | — |
| `format` | `string` | — |
| `gain_db` | `number` | — |
| `id` | `integer` | — |
| `name` | `string` | — |
| `sample_rate` | `integer` | — |
| `source_type` | `string` | — |

## `dto.AudioDeviceSetGainRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `gain_db` | `number` | — |

## `dto.BeaconRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alt_ft` | `number` | — |
| `ambiguity` | `integer` | — |
| `callsign` | `string` | — |
| `channel` | `integer` | — |
| `comment` | `string` | — |
| `comment_cmd` | `string` | — |
| `custom_info` | `string` | — |
| `delay_seconds` | `integer` | — |
| `destination` | `string` | — |
| `dir` | `integer` | — |
| `enabled` | `boolean` | — |
| `freq` | `string` | — |
| `freq_offset` | `string` | — |
| `gain` | `integer` | — |
| `height` | `integer` | — |
| `interval` | `integer` | — |
| `latitude` | `number` | — |
| `longitude` | `number` | — |
| `messaging` | `boolean` | — |
| `object_name` | `string` | — |
| `overlay` | `string` | — |
| `path` | `string` | — |
| `position_format` | `string` | — |
| `power` | `integer` | — |
| `sb_fast_rate` | `integer` | — |
| `sb_fast_speed` | `integer` | — |
| `sb_min_turn_time` | `integer` | — |
| `sb_slow_rate` | `integer` | — |
| `sb_slow_speed` | `integer` | — |
| `sb_turn_angle` | `integer` | — |
| `sb_turn_slope` | `integer` | — |
| `send_path` | `string` | enum: `rf`, `both`, `is_only`; example: `rf` |
| `slot_seconds` | `integer` | — |
| `smart_beacon` | `boolean` | — |
| `symbol` | `string` | — |
| `symbol_table` | `string` | — |
| `tone` | `string` | — |
| `type` | `string` | — |
| `use_gps` | `boolean` | — |

## `dto.BeaconResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alt_ft` | `number` | — |
| `ambiguity` | `integer` | — |
| `callsign` | `string` | — |
| `channel` | `integer` | — |
| `comment` | `string` | — |
| `comment_cmd` | `string` | — |
| `custom_info` | `string` | — |
| `delay_seconds` | `integer` | — |
| `destination` | `string` | — |
| `dir` | `integer` | — |
| `enabled` | `boolean` | — |
| `freq` | `string` | — |
| `freq_offset` | `string` | — |
| `gain` | `integer` | — |
| `height` | `integer` | — |
| `id` | `integer` | — |
| `interval` | `integer` | — |
| `latitude` | `number` | — |
| `longitude` | `number` | — |
| `messaging` | `boolean` | — |
| `object_name` | `string` | — |
| `overlay` | `string` | — |
| `path` | `string` | — |
| `position_format` | `string` | — |
| `power` | `integer` | — |
| `sb_fast_rate` | `integer` | — |
| `sb_fast_speed` | `integer` | — |
| `sb_min_turn_time` | `integer` | — |
| `sb_slow_rate` | `integer` | — |
| `sb_slow_speed` | `integer` | — |
| `sb_turn_angle` | `integer` | — |
| `sb_turn_slope` | `integer` | — |
| `send_path` | `string` | enum: `rf`, `both`, `is_only`; example: `rf` |
| `slot_seconds` | `integer` | — |
| `smart_beacon` | `boolean` | — |
| `symbol` | `string` | — |
| `symbol_table` | `string` | — |
| `tone` | `string` | — |
| `type` | `string` | — |
| `use_gps` | `boolean` | — |

## `dto.BeaconSendResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `status` | `string` | "sent" |

## `dto.BlockedCallsignRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `enabled` | `boolean` | — |
| `note` | `string` | — |

## `dto.BlockedCallsignResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `created_at` | `string` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `note` | `string` | — |
| `updated_at` | `string` | — |

## `dto.BlocklistEntryRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |
| `pattern` | `string` | — |
| `reason` | `string` | — |

## `dto.BlocklistEntryResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `pattern` | `string` | — |
| `reason` | `string` | — |

## `dto.Catalog`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `countries` | `[dto.CatalogCountry]` | — |
| `generatedAt` | `string` | — |
| `provinces` | `[dto.CatalogProvince]` | — |
| `schemaVersion` | `integer` | — |
| `states` | `[dto.CatalogState]` | — |
| `world` | `dto.CatalogWorld` | — |

## `dto.CatalogCountry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bbox` | `[number]` | — |
| `iso2` | `string` | — |
| `name` | `string` | — |
| `sha256` | `string` | — |
| `sizeBytes` | `integer` | — |

## `dto.CatalogProvince`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bbox` | `[number]` | — |
| `code` | `string` | — |
| `iso2` | `string` | — |
| `name` | `string` | — |
| `sha256` | `string` | — |
| `sizeBytes` | `integer` | — |
| `slug` | `string` | — |

## `dto.CatalogState`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bbox` | `[number]` | — |
| `code` | `string` | — |
| `name` | `string` | — |
| `sha256` | `string` | — |
| `sizeBytes` | `integer` | — |
| `slug` | `string` | — |

## `dto.CatalogWorld`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bbox` | `[number]` | — |
| `maxZoom` | `integer` | — |
| `name` | `string` | — |
| `sha256` | `string` | — |
| `sizeBytes` | `integer` | — |

## `dto.ChannelBacking`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `health` | `string` | — |
| `kiss_tnc` | `[dto.ChannelKissTncEntry]` | — |
| `modem` | `dto.ChannelModemBacking` | — |
| `summary` | `string` | — |
| `tx` | `dto.TxCapability` | — |

## `dto.ChannelEnabledRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `dto.ChannelKissTncEntry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `allow_tx_from_governor` | `boolean` | — |
| `interface_id` | `integer` | — |
| `interface_name` | `string` | — |
| `last_error` | `string` | — |
| `retry_at_unix_ms` | `integer` | — |
| `state` | `string` | — |

## `dto.ChannelModemBacking`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `active` | `boolean` | — |
| `reason` | `string` | — |

## `dto.ChannelPtt`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `configured` | `boolean` | — |
| `detail` | `string` | — |
| `gpio_pin` | `integer` | GpioPin is the CM108 HID pin (cm108 method only). 0 = unset. |
| `method` | `string` | — |
| `ptt_method` | `integer` | PttMethod is the Android USB-PTT transport (PttMethod enum 1..4) when Method=="android"; 0 otherwise. The channel-edit modal restores the selected Android method from this. |

## `dto.ChannelRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bit_rate` | `integer` | — |
| `decoder_offset` | `integer` | — |
| `enabled` | `boolean` | Enabled gates whether graywolf brings the channel up. A pointer so an omitted field means "leave at the default" (true) rather than "disable": older clients and partial callers that never send the key keep their channels running. ToModel substitutes true when nil. A channel PUT is a full-resource replace, so an editor that echoes the row's current enabled value preserves a disabled state across unrelated field edits. |
| `fix_bits` | `string` | — |
| `fx25_encode` | `boolean` | — |
| `il2p_encode` | `boolean` | — |
| `input_channel` | `integer` | — |
| `input_device_id` | `integer` | — |
| `mark_freq` | `integer` | — |
| `mode` | `string` | — |
| `modem_type` | `string` | — |
| `name` | `string` | — |
| `num_decoders` | `integer` | — |
| `num_slicers` | `integer` | — |
| `output_channel` | `integer` | — |
| `output_device_id` | `integer` | — |
| `profile` | `string` | — |
| `space_freq` | `integer` | — |

## `dto.ChannelResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `backing` | `dto.ChannelBacking` | — |
| `bit_rate` | `integer` | — |
| `decoder_offset` | `integer` | — |
| `enabled` | `boolean` | Enabled gates whether graywolf brings the channel up. A pointer so an omitted field means "leave at the default" (true) rather than "disable": older clients and partial callers that never send the key keep their channels running. ToModel substitutes true when nil. A channel PUT is a full-resource replace, so an editor that echoes the row's current enabled value preserves a disabled state across unrelated field edits. |
| `fix_bits` | `string` | — |
| `fx25_encode` | `boolean` | — |
| `id` | `integer` | — |
| `il2p_encode` | `boolean` | — |
| `input_channel` | `integer` | — |
| `input_device_id` | `integer` | — |
| `mark_freq` | `integer` | — |
| `mode` | `string` | — |
| `modem_type` | `string` | — |
| `name` | `string` | — |
| `num_decoders` | `integer` | — |
| `num_slicers` | `integer` | — |
| `output_channel` | `integer` | — |
| `output_device_id` | `integer` | — |
| `profile` | `string` | — |
| `ptt` | `dto.ChannelPtt` | — |
| `space_freq` | `integer` | — |

## `dto.CheckDeviceRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `device_path` | `string` | — |

## `dto.CheckDeviceResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `char_device` | `boolean` | — |
| `exists` | `boolean` | — |
| `message` | `string` | — |

## `dto.ConversationPrefsRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `send_path` | `string` | SendPath overrides transport for this conversation. Empty ('') means "inherit the global fallback policy"; otherwise one of rf_only \| is_only \| both. |
| `wait_for_ack` | `boolean` | WaitForAck, when false, sends DMs to this contact once and skips the retry ladder (no re-sends) — for handhelds that never ACK. Defaults true. |

## `dto.ConversationPrefsResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `send_path` | `string` | — |
| `thread_key` | `string` | — |
| `thread_kind` | `string` | — |
| `wait_for_ack` | `boolean` | — |

## `dto.ConversationSummary`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alias` | `string` | — |
| `archived` | `boolean` | — |
| `last_at` | `string` | — |
| `last_sender_call` | `string` | — |
| `last_snippet` | `string` | — |
| `participant_count` | `integer` | — |
| `thread_key` | `string` | — |
| `thread_kind` | `string` | — |
| `total_count` | `integer` | — |
| `unread_count` | `integer` | — |

## `dto.DigipeaterConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `dedupe_window_seconds` | `integer` | — |
| `enabled` | `boolean` | — |
| `my_call` | `string` | — |

## `dto.DigipeaterConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `dedupe_window_seconds` | `integer` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `my_call` | `string` | — |

## `dto.DigipeaterRuleRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action` | `string` | — |
| `alias` | `string` | — |
| `alias_type` | `string` | — |
| `enabled` | `boolean` | — |
| `from_channel` | `integer` | — |
| `max_hops` | `integer` | — |
| `priority` | `integer` | — |
| `to_channel` | `integer` | — |

## `dto.DigipeaterRuleResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action` | `string` | — |
| `alias` | `string` | — |
| `alias_type` | `string` | — |
| `enabled` | `boolean` | — |
| `from_channel` | `integer` | — |
| `id` | `integer` | — |
| `max_hops` | `integer` | — |
| `priority` | `integer` | — |
| `to_channel` | `integer` | — |

## `dto.DownloadStatus`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bytes_downloaded` | `integer` | — |
| `bytes_total` | `integer` | — |
| `downloaded_at` | `string` | — |
| `error_message` | `string` | — |
| `slug` | `string` | — |
| `state` | `string` | — |

## `dto.FixedPointRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `latitude` | `number` | — |
| `longitude` | `number` | — |
| `name` | `string` | — |
| `overlay` | `string` | — |
| `symbol` | `string` | — |
| `symbol_table` | `string` | — |

## `dto.FixedPointResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | `integer` | — |
| `latitude` | `number` | — |
| `longitude` | `number` | — |
| `name` | `string` | — |
| `overlay` | `string` | — |
| `symbol` | `string` | — |
| `symbol_table` | `string` | — |

## `dto.GPSRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `baud_rate` | `integer` | — |
| `fixed_alt` | `number` | metres above MSL; 0 = unspecified |
| `fixed_lat` | `number` | decimal degrees, north positive (source=fixed) |
| `fixed_lon` | `number` | decimal degrees, east positive (source=fixed) |
| `gpsd_host` | `string` | — |
| `gpsd_port` | `integer` | — |
| `serial_port` | `string` | — |
| `source` | `string` | — |

## `dto.GPSResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `baud_rate` | `integer` | — |
| `enabled` | `boolean` | — |
| `fixed_alt` | `number` | metres above MSL; 0 = unspecified |
| `fixed_lat` | `number` | decimal degrees, north positive (source=fixed) |
| `fixed_lon` | `number` | decimal degrees, east positive (source=fixed) |
| `gpsd_host` | `string` | — |
| `gpsd_port` | `integer` | — |
| `id` | `integer` | — |
| `serial_port` | `string` | — |
| `source` | `string` | — |

## `dto.HealthResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `started_at` | `string` | process start time, RFC3339 |
| `status` | `string` | "ok" |
| `time` | `string` | current UTC time, RFC3339 |

## `dto.IGateConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |
| `gate_is_to_rf` | `boolean` | — |
| `gate_rf_to_is` | `boolean` | — |
| `is_tx_via` | `string` | — |
| `port` | `integer` | — |
| `rf_channel` | `integer` | — |
| `server` | `string` | — |
| `server_filter` | `string` | — |
| `simulation_mode` | `boolean` | — |
| `software_name` | `string` | — |
| `software_version` | `string` | — |
| `tx_channel` | `integer` | — |

## `dto.IGateConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |
| `gate_is_to_rf` | `boolean` | — |
| `gate_rf_to_is` | `boolean` | — |
| `id` | `integer` | — |
| `is_tx_via` | `string` | — |
| `port` | `integer` | — |
| `rf_channel` | `integer` | — |
| `server` | `string` | — |
| `server_filter` | `string` | — |
| `simulation_mode` | `boolean` | — |
| `software_name` | `string` | — |
| `software_version` | `string` | — |
| `tx_channel` | `integer` | — |

## `dto.IGateRfFilterRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action` | `string` | — |
| `channel` | `integer` | — |
| `enabled` | `boolean` | — |
| `pattern` | `string` | — |
| `priority` | `integer` | — |
| `type` | `string` | — |

## `dto.IGateRfFilterResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action` | `string` | — |
| `channel` | `integer` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `pattern` | `string` | — |
| `priority` | `integer` | — |
| `type` | `string` | — |

## `dto.KissEnabledRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `dto.KissRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `allow_connected_mode` | `boolean` | AllowConnectedMode opts a KISS interface in to passing non-UI (connected-mode) AX.25 frames through to the radio instead of dropping them, so connected-mode packet apps (Pat/Winlink via the kernel AX.25 stack + kissattach) can use graywolf as a raw KISS modem. Default false; the far end owns the LAPB session state. |
| `allow_tx_from_governor` | `boolean` | AllowTxFromGovernor opts this TNC-mode interface in to receive frames from the TX governor (beacon / digipeater / iGate / KISS / AGW submissions). Only meaningful when Mode == "tnc"; the validator rejects true with any other mode. Default false on migrated rows so existing TNC servers do not silently start transmitting; Phase 4 sets the DTO default to true for newly created tcp-client rows. |
| `baud_rate` | `integer` | — |
| `channel` | `integer` | — |
| `enabled` | `boolean` | Enabled gates whether graywolf runs this interface. When false the manager stops the supervisor and releases the underlying device (closing the fd / socket) instead of looping reconnect attempts, while the row's configuration is preserved for a later re-enable. A pointer so an omitted field means "leave at the default" (true) rather than "disable": older clients and partial callers that never send the key keep their interfaces running. ToModel substitutes true when nil. |
| `gate_tx_to_is` | `boolean` | GateTxToIs opts a Mode=modem KISS interface in to gating frames submitted by connected KISS clients to APRS-IS, after the TX governor has accepted them. The iGate's own filter chain still runs, so this only opens the gate — it does not bypass NOGATE / RFONLY / TCPIP markers or the operator's filter rules. Default false on all migrated rows; meaningless in Mode=tnc (which already feeds the iGate via the RX fanout) and silently ignored there by the server. |
| `local_only` | `boolean` | LocalOnly, when set on a tcp (server-listen) interface, binds the KISS listener to loopback (127.0.0.1) instead of all interfaces (0.0.0.0). The intended use is an on-device iGate client (a KISS app on the same phone/host) dialing in over loopback without exposing the port to the LAN. Ignored for non-tcp types. Stored in the existing ListenAddr host -- no schema change. |
| `mode` | `string` | — |
| `reconnect_init_ms` | `integer` | — |
| `reconnect_max_ms` | `integer` | — |
| `remote_host` | `string` | Tcp-client fields (Phase 4): RemoteHost:RemotePort is the dial target; ReconnectInitMs / ReconnectMaxMs size the supervisor's exponential-backoff reconnect schedule. Unused / zero for Type != "tcp-client". |
| `remote_port` | `integer` | — |
| `serial_device` | `string` | — |
| `tcp_port` | `integer` | — |
| `tnc_ingress_burst` | `integer` | — |
| `tnc_ingress_rate_hz` | `integer` | — |
| `type` | `string` | — |

## `dto.KissResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `allow_connected_mode` | `boolean` | — |
| `allow_tx_from_governor` | `boolean` | — |
| `backoff_seconds` | `integer` | — |
| `baud_rate` | `integer` | — |
| `channel` | `integer` | — |
| `connected_since` | `integer` | — |
| `enabled` | `boolean` | Enabled mirrors KissInterface.Enabled so the Kiss page can show a "Disabled" state and offer a re-enable action. A disabled interface is not running, so the live status fields below stay zero-valued for it. |
| `gate_tx_to_is` | `boolean` | — |
| `id` | `integer` | — |
| `last_error` | `string` | — |
| `local_only` | `boolean` | LocalOnly mirrors KissRequest.LocalOnly: true when a tcp interface listens on loopback only. Derived from the ListenAddr host. |
| `mode` | `string` | — |
| `needs_reconfig` | `boolean` | — |
| `peer_addr` | `string` | — |
| `reconnect_count` | `integer` | — |
| `reconnect_init_ms` | `integer` | — |
| `reconnect_max_ms` | `integer` | — |
| `remote_host` | `string` | Tcp-client fields (Phase 4). Zero-valued for non-tcp-client rows. |
| `remote_port` | `integer` | — |
| `retry_at_unix_ms` | `integer` | — |
| `serial_device` | `string` | — |
| `state` | `string` | Per-interface runtime status (Phase 4). Surfaced verbatim from kiss.Manager.Status(); zero-valued when the row is not running or when the manager has nothing to report. Omitted from the wire when the interface is not tcp-client (State == "" + omitempty). |
| `tcp_port` | `integer` | — |
| `tnc_ingress_burst` | `integer` | — |
| `tnc_ingress_rate_hz` | `integer` | — |
| `type` | `string` | — |

## `dto.LocalBounds`
Type: `object`

## `dto.LocalBoundsEntry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bbox` | `[number]` | — |
| `maxZoom` | `integer` | — |

## `dto.MapsConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `source` | `string` | — |

## `dto.MapsConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `registered` | `boolean` | — |
| `registered_at` | `string` | — |
| `source` | `string` | — |
| `token` | `string` | — |

## `dto.MessageChange`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | `integer` | — |
| `kind` | `string` | — |
| `message` | `dto.MessageResponse` | — |

## `dto.MessageListResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `changes` | `[dto.MessageChange]` | — |
| `cursor` | `string` | — |

## `dto.MessagePreferencesRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `default_path` | `string` | — |
| `fallback_policy` | `string` | — |
| `max_message_text_override` | `integer` | MaxMessageTextOverride raises the default 67-char addressee-line direct-message cap. 0 (or field absent) means "use the default"; any positive value must fall in [MaxMessageText+1, MaxMessageTextUnsafe] (68..200). Applies to addressee-line DMs only — bulletins, status beacons, and position/weather frames are unaffected. The server rejects out-of-range values with 400 rather than silently clamping so operators see a clear error. |
| `retention_days` | `integer` | — |
| `retry_max_attempts` | `integer` | — |

## `dto.MessagePreferencesResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `default_path` | `string` | — |
| `fallback_policy` | `string` | — |
| `max_message_text_override` | `integer` | MaxMessageTextOverride mirrors the request field on read. 0 means "default enforce 67" — older servers that have never been upgraded return 0 here, which is also what a fresh singleton with no override set returns. Positive values fall in (MaxMessageText, MaxMessageTextUnsafe]. |
| `retention_days` | `integer` | — |
| `retry_max_attempts` | `integer` | — |

## `dto.MessageResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `acked_at` | `string` | — |
| `attempts` | `integer` | — |
| `channel` | `integer` | — |
| `created_at` | `string` | — |
| `direction` | `string` | "in" \| "out" |
| `extended` | `boolean` | Extended is true when the transmitted body exceeded the default MaxMessageText (67). The UI renders an "extended" badge on these rows so operators can correlate if recipients report missing or truncated messages. Derived from len(Text) > MaxMessageText; no dedicated column. |
| `failure_reason` | `string` | — |
| `from_call` | `string` | — |
| `id` | `integer` | — |
| `invite_accepted_at` | `string` | InviteAcceptedAt is audit-only: set when the local operator accepted this invite. The UI must NOT use this to decide "joined" state — that comes from the live TacticalSet cache. Kept so operators can see when/if an invite was acted on. |
| `invite_tactical` | `string` | InviteTactical is the tactical callsign referenced by an invite. Empty (and omitted) on non-invite rows. |
| `is_ack` | `boolean` | — |
| `is_bulletin` | `boolean` | — |
| `kind` | `string` | Kind is the body classification. Always populated — "text" for normal messages, "invite" for tactical invitations. Never omitted so clients can use a simple equality check without worrying about a legacy empty string. |
| `msg_id` | `string` | — |
| `next_retry_at` | `string` | — |
| `our_call` | `string` | — |
| `path` | `string` | — |
| `peer_call` | `string` | — |
| `received_at` | `string` | — |
| `received_by_call` | `string` | — |
| `sent_at` | `string` | — |
| `source` | `string` | "rf" \| "is" |
| `status` | `string` | derived — see DeriveMessageStatus |
| `text` | `string` | — |
| `thread_key` | `string` | — |
| `thread_kind` | `string` | — |
| `to_call` | `string` | — |
| `unread` | `boolean` | — |
| `via` | `string` | — |

## `dto.MessagesConfig`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `tx_channel` | `integer` | 0 = auto-resolve |

## `dto.OTPCredential`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `account` | `string` | — |
| `algorithm` | `string` | — |
| `created_at` | `string` | — |
| `digits` | `integer` | — |
| `id` | `integer` | — |
| `issuer` | `string` | — |
| `last_used_at` | `string` | — |
| `name` | `string` | — |
| `period` | `integer` | — |
| `used_by` | `[string]` | Action names that reference this cred |

## `dto.OTPCredentialCreated`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `account` | `string` | — |
| `algorithm` | `string` | — |
| `created_at` | `string` | — |
| `digits` | `integer` | — |
| `id` | `integer` | — |
| `issuer` | `string` | — |
| `last_used_at` | `string` | — |
| `name` | `string` | — |
| `otpauth_uri` | `string` | — |
| `period` | `integer` | — |
| `secret_b32` | `string` | — |
| `used_by` | `[string]` | Action names that reference this cred |

## `dto.ParticipantResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `last_active` | `string` | — |
| `message_count` | `integer` | — |

## `dto.ParticipantsEnvelope`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `effective_within_days` | `integer` | — |
| `participants` | `[dto.ParticipantResponse]` | — |

## `dto.PositionLogRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `dto.PositionLogResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `db_path` | `string` | — |
| `enabled` | `boolean` | — |

## `dto.PttRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel_id` | `integer` | — |
| `device_path` | `string` | — |
| `dwait_ms` | `integer` | — |
| `gpio_line` | `integer` | GpioLine is the gpiochip v2 line offset (0-indexed) used by the `gpio` method. Ignored for every other method. |
| `gpio_pin` | `integer` | GpioPin is the CM108 HID GPIO pin number (1-indexed, default 3). cm108 method only. The `gpio` method uses `gpio_line` instead. |
| `invert` | `boolean` | — |
| `method` | `string` | — |
| `persist` | `integer` | — |
| `ptt_method` | `integer` | PttMethod is the Android USB-PTT transport (PttMethod enum 1..4) when Method=="android". Not used by desktop methods. |
| `slot_time_ms` | `integer` | — |

## `dto.PttResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel_id` | `integer` | — |
| `device_path` | `string` | — |
| `dwait_ms` | `integer` | — |
| `gpio_line` | `integer` | GpioLine is the gpiochip v2 line offset (0-indexed) used by the `gpio` method. Ignored for every other method. |
| `gpio_pin` | `integer` | GpioPin is the CM108 HID GPIO pin number (1-indexed, default 3). cm108 method only. The `gpio` method uses `gpio_line` instead. |
| `id` | `integer` | — |
| `invert` | `boolean` | — |
| `method` | `string` | — |
| `persist` | `integer` | — |
| `ptt_method` | `integer` | PttMethod is the Android USB-PTT transport (PttMethod enum 1..4) when Method=="android". Not used by desktop methods. |
| `slot_time_ms` | `integer` | — |

## `dto.RegisterRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |

## `dto.RegisterResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `registered` | `boolean` | — |
| `registered_at` | `string` | — |
| `source` | `string` | — |
| `token` | `string` | — |

## `dto.ReleaseNoteDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `body` | `string` | pre-sanitized HTML |
| `date` | `string` | ISO YYYY-MM-DD |
| `schema_version` | `integer` | — |
| `style` | `string` | "info" \| "cta" |
| `title` | `string` | — |
| `version` | `string` | — |

## `dto.ReleaseNotesResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `current` | `string` | — |
| `last_seen` | `string` | LastSeen is the authenticated caller's last acknowledged release version at the moment the request was served. Empty on the /api/release-notes endpoint (caller-agnostic) and on /unseen for a user who has never acked. The frontend uses this to render a "Since your last visit · vA → vB" subtitle in the news popup. |
| `notes` | `[dto.ReleaseNoteDTO]` | — |
| `schema_version` | `integer` | — |

## `dto.RemoteActionMacro`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `action_name` | `string` | — |
| `args_string` | `string` | — |
| `created_at` | `string` | — |
| `id` | `integer` | — |
| `label` | `string` | — |
| `position` | `integer` | — |
| `remote_otp_credential_id` | `integer` | — |
| `target_call` | `string` | — |
| `updated_at` | `string` | — |

## `dto.RemoteOTPCode`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `code` | `string` | — |
| `expires_at` | `string` | — |

## `dto.RemoteOTPCredential`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `algorithm` | `string` | — |
| `created_at` | `string` | — |
| `digits` | `integer` | — |
| `id` | `integer` | — |
| `last_used_at` | `string` | — |
| `name` | `string` | — |
| `period` | `integer` | — |
| `used_by` | `[string]` | — |

## `dto.SendMessageRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel` | `integer` | Channel overrides the configured TX channel. Nil = use default. |
| `client_id` | `string` | ClientID is an opaque client-side correlation token. Echoed back unchanged in the response so the optimistic UI can reconcile its local row with the persisted ID. |
| `invite_tactical` | `string` | InviteTactical is the tactical callsign referenced by an invite. Must be set when Kind == "invite"; ignored otherwise. |
| `kind` | `string` | Kind classifies the outbound row. Empty or "text" is a normal DM/tactical message; "invite" makes the sender build a `!GW1 INVITE <InviteTactical>` body and stamp the row with Kind=invite + InviteTactical. The sender (Phase 2) is responsible for honoring this; the DTO just carries it. |
| `path` | `string` | Path overrides the default RF path from preferences. Empty = use MessagePreferences.DefaultPath. |
| `prefer_is` | `boolean` | PreferIS, when true, routes the outbound via APRS-IS regardless of the current fallback policy. |
| `text` | `string` | Text is the message body (<= 67 APRS chars after validation). Ignored when Kind == "invite" — the server builds the wire body from InviteTactical. |
| `to` | `string` | To is the addressee: a station callsign for a DM or a tactical label for a group broadcast. Uppercase-normalized server-side. |

## `dto.SmartBeaconConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | Enabled is true when SmartBeacon curve computation is active. When false, every beacon with smart_beacon=true falls back to its fixed interval. |
| `fast_rate` | `integer` | FastRateSec is the beacon interval in seconds at or above FastSpeedKt. Must be shorter than SlowRateSec. |
| `fast_speed` | `integer` | FastSpeedKt is the knots threshold at or above which beacons transmit at FastRateSec. The "moving fast" end of the curve. Must be greater than SlowSpeedKt. |
| `min_turn_angle` | `integer` | MinTurnDeg is the fixed-component turn angle threshold, in degrees, used in the corner-pegging formula. Must be in [1, 179]. |
| `min_turn_time` | `integer` | MinTurnSec is the minimum interval in seconds between turn-triggered beacons. Must be greater than zero. |
| `slow_rate` | `integer` | SlowRateSec is the beacon interval in seconds at or below SlowSpeedKt. Must be longer than FastRateSec. |
| `slow_speed` | `integer` | SlowSpeedKt is the knots threshold at or below which beacons transmit at SlowRateSec. Must be greater than zero to prevent a degenerate middle-branch division by zero inside beacon.SmartBeaconConfig.Interval(). |
| `turn_slope` | `integer` | TurnSlope is the speed-dependent component (degrees·knots) of the corner-pegging turn threshold. Higher speed → lower effective threshold → corner pegs fire sooner. Must be greater than zero. |

## `dto.SmartBeaconConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | Enabled is true when SmartBeacon curve computation is active. |
| `fast_rate` | `integer` | FastRateSec is the beacon interval in seconds at or above FastSpeedKt. |
| `fast_speed` | `integer` | FastSpeedKt is the knots threshold at or above which beacons transmit at FastRateSec. |
| `min_turn_angle` | `integer` | MinTurnDeg is the fixed-component turn angle threshold in degrees. |
| `min_turn_time` | `integer` | MinTurnSec is the minimum interval in seconds between turn-triggered beacons. |
| `slow_rate` | `integer` | SlowRateSec is the beacon interval in seconds at or below SlowSpeedKt. |
| `slow_speed` | `integer` | SlowSpeedKt is the knots threshold at or below which beacons transmit at SlowRateSec. |
| `turn_slope` | `integer` | TurnSlope is the speed-dependent component (degrees·knots) of the corner-pegging turn threshold. |

## `dto.StationAutocomplete`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `description` | `string` | — |
| `last_heard` | `string` | RFC3339, empty for bots / missing |
| `source` | `string` | "bot" \| "cache" \| "history" \| "cache+history" |

## `dto.StationConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |

## `dto.StationConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `disabled` | `[string]` | — |

## `dto.StorageUsageLocation`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `bytes` | `integer` | Bytes is the total size in bytes. 0 when the path does not exist yet (e.g. no offline maps downloaded, history logging disabled). |
| `key` | `string` | Key is a stable identifier for the location: "maps", "history", or "config". Clients key colors/labels off this, not off Label. |
| `label` | `string` | Label is the human-readable name shown in the UI. |
| `path` | `string` | Path is the absolute path on the server host. Informational — shown to operators so they know where to look / back up. |

## `dto.StorageUsageResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `locations` | `[dto.StorageUsageLocation]` | — |
| `total_bytes` | `integer` | — |

## `dto.TacticalCallsignRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alias` | `string` | — |
| `callsign` | `string` | — |
| `enabled` | `boolean` | — |

## `dto.TacticalCallsignResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alias` | `string` | — |
| `callsign` | `string` | — |
| `created_at` | `string` | — |
| `enabled` | `boolean` | — |
| `id` | `integer` | — |
| `updated_at` | `string` | — |

## `dto.TestFireRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `args` | `map[string]string` | — |
| `text` | `string` | — |

## `dto.TestFireResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `exit_code` | `integer` | — |
| `http_status` | `integer` | — |
| `invocation_id` | `integer` | — |
| `output_capture` | `string` | — |
| `reply_line_count` | `integer` | — |
| `reply_lines` | `[string]` | — |
| `reply_text` | `string` | — |
| `status` | `string` | — |
| `status_detail` | `string` | — |
| `truncated` | `boolean` | — |

## `dto.TestRigctldRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `host` | `string` | — |
| `port` | `integer` | — |

## `dto.TestRigctldResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `latency_ms` | `integer` | — |
| `message` | `string` | — |
| `ok` | `boolean` | — |

## `dto.TestSignalRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `signal` | `string` | example: `cw` |

## `dto.TestSignalResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `status` | `string` | example: `sent` |

## `dto.ThemeConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | `string` | — |

## `dto.ThemeConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | `string` | — |

## `dto.TxCapability`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `capable` | `boolean` | — |
| `reason` | `string` | — |

## `dto.TxTimingRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel` | `integer` | — |
| `full_dup` | `boolean` | — |
| `persist` | `integer` | — |
| `rate_1min` | `integer` | — |
| `rate_5min` | `integer` | — |
| `slot_ms` | `integer` | — |
| `tx_delay_ms` | `integer` | — |
| `tx_tail_ms` | `integer` | — |

## `dto.TxTimingResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channel` | `integer` | — |
| `full_dup` | `boolean` | — |
| `id` | `integer` | — |
| `persist` | `integer` | — |
| `rate_1min` | `integer` | — |
| `rate_5min` | `integer` | — |
| `slot_ms` | `integer` | — |
| `tx_delay_ms` | `integer` | — |
| `tx_tail_ms` | `integer` | — |

## `dto.UnitsConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `system` | `string` | — |

## `dto.UnitsConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `system` | `string` | — |

## `dto.UpdatesConfigRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `dto.UpdatesConfigResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `dto.UpdatesStatusResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `checked_at` | `string` | RFC3339, omitted if zero |
| `current` | `string` | — |
| `latest` | `string` | — |
| `status` | `string` | — |
| `url` | `string` | — |

## `gps.SerialPortInfo`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `description` | `string` | human-readable description |
| `is_usb` | `boolean` | — |
| `name` | `string` | basename of path |
| `path` | `string` | device path, e.g. /dev/cu.usbserial-110 |
| `pid` | `string` | — |
| `product` | `string` | — |
| `recommended` | `boolean` | Recommended is true for the device path users should pick. On macOS we recommend the /dev/cu.* callout device over /dev/tty.* (which blocks until DCD is asserted). |
| `serial_number` | `string` | — |
| `vid` | `string` | — |
| `warning` | `string` | Warning is set when there's a known gotcha with this path (e.g. the macOS tty.* / cu.* distinction). |

## `igate.Status`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | — |
| `connected` | `boolean` | — |
| `is_to_rf_gated` | `integer` | — |
| `last_connected` | `string` | — |
| `packets_filtered` | `integer` | — |
| `rf_to_is_dropped` | `integer` | — |
| `rf_to_is_gated` | `integer` | — |
| `server` | `string` | — |
| `simulation_mode` | `boolean` | — |

## `modembridge.AvailableDevice`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channels` | `[integer]` | — |
| `description` | `string` | human-friendly name (e.g. USB product string) |
| `enhancements_enabled` | `boolean` | EnhancementsEnabled is Windows-only: the endpoint has audio "enhancements" (system effects / APOs) active, which corrupt AFSK/packet audio. Always false on Linux/macOS. |
| `host_api` | `string` | — |
| `is_default` | `boolean` | — |
| `is_input` | `boolean` | — |
| `name` | `string` | — |
| `path` | `string` | pcm_id (used as device_path in config) |
| `recommended` | `boolean` | true for plughw: devices (ALSA software conversion) |
| `sample_rates` | `[integer]` | — |

## `modembridge.ChannelStats`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `audio_level_mark` | `number` | — |
| `audio_level_peak` | `number` | — |
| `audio_level_space` | `number` | — |
| `channel` | `integer` | — |
| `dcd_state` | `boolean` | — |
| `dcd_transitions` | `integer` | — |
| `rx_bad_fcs` | `integer` | — |
| `rx_frames` | `integer` | — |
| `tx_frames` | `integer` | — |

## `modembridge.DeviceLevel`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `clipping` | `boolean` | — |
| `device_id` | `integer` | — |
| `peak_dbfs` | `number` | — |
| `rms_dbfs` | `number` | — |

## `modembridge.InputLevel`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `error` | `string` | — |
| `has_signal` | `boolean` | — |
| `name` | `string` | — |
| `peak_dbfs` | `number` | — |

## `packetlog.AudioLevel`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `level_dbfs` | `number` | LevelDBFS is the overall level in dBFS (mean tone amplitude), floored at -60. |
| `mark` | `integer` | Mark is the legacy mark-tone amplitude, scaled linearly to ~0-100. |
| `mark_dbfs` | `number` | MarkDBFS is the mark-tone level in dBFS, floored at -60. |
| `space` | `integer` | Space is the legacy space-tone amplitude, scaled linearly to ~0-100. |
| `space_dbfs` | `number` | SpaceDBFS is the space-tone level in dBFS, floored at -60. |

## `packetlog.Direction`
Type: `string`

## `pttdevice.AvailableDevice`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `description` | `string` | human-friendly label (USB product, GPIO chip) |
| `name` | `string` | — |
| `path` | `string` | — |
| `recommended` | `boolean` | Recommended is true for the device path users should prefer. On macOS we recommend /dev/cu.* over /dev/tty.* (which blocks until DCD). |
| `type` | `string` | serial, gpio, cm108 |
| `usb_product` | `string` | — |
| `usb_vendor` | `string` | — |
| `warning` | `string` | Warning is set when there's a known gotcha with this path. |

## `pttdevice.GpioLineInfo`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `consumer` | `string` | Consumer is the label of the driver currently holding the line, if any. |
| `name` | `string` | Name is the kernel-assigned line name. May be empty if the line is unnamed on this chip. |
| `offset` | `integer` | Offset is the 0-indexed line offset within the chip. |
| `used` | `boolean` | Used is true when another driver has claimed this line (e.g. SPI, I2C, UART, or a previously-running graywolf process). |

## `webapi.AvailableUsbSerialDevice`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `has_permission` | `boolean` | — |
| `manufacturer` | `string` | — |
| `product` | `string` | — |
| `vid_pid` | `string` | — |

## `webapi.AvailableUsbSerialDevicesResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `devices` | `[webapi.AvailableUsbSerialDevice]` | — |

## `webapi.BondedBtDevice`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `mac` | `string` | — |
| `name` | `string` | — |

## `webapi.BondedBtDevicesResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `devices` | `[webapi.BondedBtDevice]` | — |

## `webapi.ChannelReferrersResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `error` | `string` | — |
| `referrers` | `[configstore.Referrer]` | — |

## `webapi.GnssStatusDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `sats` | `[webapi.SatInfoDTO]` | — |
| `sats_in_view` | `integer` | — |
| `sats_used` | `integer` | — |

## `webapi.GpsFixDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `accuracy_m` | `number` | — |
| `alt_m` | `number` | — |
| `course_deg` | `number` | — |
| `has_alt` | `boolean` | — |
| `has_course` | `boolean` | — |
| `has_speed` | `boolean` | — |
| `lat` | `number` | — |
| `lon` | `number` | — |
| `speed_mps` | `number` | — |
| `time_unix_ms` | `integer` | — |

## `webapi.GpsStateDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `fix` | `webapi.GpsFixDTO` | — |
| `gnss_status` | `webapi.GnssStatusDTO` | — |

## `webapi.IgateSimulationResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `simulation_mode` | `boolean` | — |

## `webapi.IgateToggleRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `enabled` | `boolean` | — |

## `webapi.PositionDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alt_m` | `number` | — |
| `has_alt` | `boolean` | — |
| `has_course` | `boolean` | — |
| `heading_deg` | `number` | — |
| `lat` | `number` | — |
| `lon` | `number` | — |
| `source` | `string` | "gps", "fixed", or "none" |
| `speed_kt` | `number` | — |
| `timestamp` | `string` | — |
| `valid` | `boolean` | — |

## `webapi.SatInfoDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `azimuth_deg` | `number` | — |
| `cn0_dbhz` | `number` | — |
| `constellation` | `string` | — |
| `elevation_deg` | `number` | — |
| `svid` | `integer` | — |
| `used_in_fix` | `boolean` | — |

## `webapi.StationDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | Callsign is the station or object name (APRS callsign-SSID for stations, object/item name otherwise). |
| `channel` | `integer` | Channel is the graywolf channel ID that received the most recent packet. |
| `comment` | `string` | Comment is the free-form comment field from the most recent packet. |
| `direction` | `string` | Direction indicates the source of the most recent packet: "RX" (heard on air), "TX" (sent by us), or "IS" (APRS-IS). |
| `gated` | `boolean` | Gated is true when the most recent packet reached us as Internet-to-RF gated traffic (the inner packet of a third-party gate) rather than heard directly on RF. |
| `hops` | `integer` | Hops is the APRS digipeater hop count (number of H-bit entries in Path). |
| `is_object` | `boolean` | IsObject is true for APRS objects and items; false for regular stations. |
| `last_direct_heard` | `string` | LastDirectHeard is the UTC RFC3339 timestamp of the most recent reception heard directly on RF (RX, zero digi hops). Zero value (serialized as the JSON zero time) means the station has never been heard directly. The Live Map "Direct RX" filter requires this to fall within the selected time range. |
| `last_heard` | `string` | LastHeard is the UTC RFC3339 timestamp of the most recent packet from this station. |
| `path` | `[string]` | Path is the raw AX.25 digipeater path from the most recent packet (entries with trailing "*" have the H-bit set). |
| `path_positions` | `[[number]]` | PathPositions lists [lat, lon] pairs resolved for H-bit digipeaters in Path; zero pair when position is unknown. |
| `positions` | `[webapi.StationPosDTO]` | Positions is the station's position history, newest first; static stations have exactly one entry. |
| `source` | `string` | Source is the originating station's callsign for an object/item — the station that created and transmitted it, which may differ from the digipeater that relayed it. Empty for regular stations, where Callsign already is the source. |
| `symbol_code` | `string` | SymbolCode is the APRS symbol code character within the selected table. |
| `symbol_table` | `string` | SymbolTable is the APRS symbol table character ("/" primary, "\\" alternate, or an overlay char). |
| `via` | `string` | Via is how the most recent packet reached us: "rf" (heard on radio) or "is" (received from APRS-IS). |
| `weather` | `any` | Weather is optional weather telemetry; present only when include=weather is requested and the station reports weather. |

## `webapi.StationPosDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `alt_m` | `number` | Alt is the reported altitude in meters above mean sea level; omitted when not reported. |
| `channel` | `integer` | Channel is the graywolf channel ID that received this position packet. |
| `comment` | `string` | Comment is the free-form comment field from this position packet. |
| `course` | `integer` | Course is the reported course over ground in degrees true (0-359); omitted when not reported. |
| `direction` | `string` | Direction indicates the source of this position packet: "RX", "TX", or "IS". |
| `gated` | `boolean` | Gated is true when this position fix reached us as Internet-to-RF gated traffic (the inner packet of a third-party gate) rather than heard directly on RF. |
| `has_alt` | `boolean` | HasAlt is true when the originating packet reported an altitude. |
| `hops` | `integer` | Hops is the APRS digipeater hop count (number of H-bit entries in Path) for this fix. |
| `lat` | `number` | Lat is the reported latitude in decimal degrees (WGS84, north positive). |
| `lon` | `number` | Lon is the reported longitude in decimal degrees (WGS84, east positive). |
| `path` | `[string]` | Path is the AX.25 digipeater path recorded with this position fix. |
| `path_positions` | `[[number]]` | PathPositions lists [lat, lon] pairs resolved for H-bit digipeaters in Path; zero pair when position is unknown. |
| `speed_kt` | `number` | Speed is the reported ground speed in knots; omitted when not reported. |
| `timestamp` | `string` | Timestamp is the UTC RFC3339 time the position was received. |
| `via` | `string` | Via is how this position packet reached us: "rf" (heard on radio) or "is" (received from APRS-IS). |

## `webapi.StatusChannel`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `audio_peak` | `number` | — |
| `bit_rate` | `integer` | — |
| `dcd_state` | `boolean` | — |
| `device_clipping` | `boolean` | — |
| `device_peak_dbfs` | `number` | — |
| `device_rms_dbfs` | `number` | — |
| `id` | `integer` | — |
| `input_device_id` | `integer` | — |
| `modem_type` | `string` | — |
| `name` | `string` | — |
| `rx_bad_fcs` | `integer` | — |
| `rx_frames` | `integer` | — |
| `tx_frames` | `integer` | — |

## `webapi.StatusDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `channels` | `[webapi.StatusChannel]` | Channels is the per-channel live status snapshot (frame counters, audio levels). |
| `igate` | `any` | Igate is the current iGate session state; omitted when no iGate is configured. |
| `uptime_seconds` | `integer` | UptimeSeconds is the server process uptime in whole seconds. |

## `webapi.StatusIgateDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `callsign` | `string` | Callsign is the login callsign-SSID presented to APRS-IS. |
| `connected` | `boolean` | Connected is true while an APRS-IS session is established. |
| `is_to_rf_gated` | `integer` | Downlinked is the cumulative count of IS packets transmitted on RF. |
| `last_connected` | `string` | LastConnected is the UTC RFC3339 timestamp of the most recent successful IS login; omitted if never connected. |
| `packets_filtered` | `integer` | Filtered is the cumulative count of packets dropped by the filter engine. |
| `rf_to_is_dropped` | `integer` | DroppedOffline is the cumulative count of RF packets dropped because the IS session was offline. |
| `rf_to_is_gated` | `integer` | Gated is the cumulative count of RF packets forwarded to APRS-IS. |
| `server` | `string` | Server is the APRS-IS host:port currently in use (or last attempted). |
| `simulation_mode` | `boolean` | SimulationMode is true when RF->IS uploads are suppressed for testing. |

## `webapi.SystemLogEntry`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `attrs` | `map[string]` | Attrs are the structured key/value attributes attached to the record; omitted when none. |
| `component` | `string` | Component is the slog "component" group (e.g. "webapi"); omitted when unset. |
| `level` | `string` | Level is the slog level: DEBUG, INFO, WARN, or ERROR. |
| `message` | `string` | Message is the log message text. |
| `timestamp` | `string` | Timestamp is the RFC3339 (UTC) time the record was emitted. |

## `webapi.SystemLogsResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `available` | `boolean` | Available is false when the log buffer is disabled; Logs is then empty. |
| `cursor` | `string` | Cursor is the RFC3339 timestamp of the newest returned record, for incremental `since` polling; omitted when empty. |
| `logs` | `[webapi.SystemLogEntry]` | Logs are the matching records in ascending chronological order. |

## `webapi.VersionResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `commit` | `string` | Commit is the build-time git commit of the running server. The web UI captures (version, commit) at load and re-checks this endpoint to notice when the server binary changed underneath it (e.g. the operator upgraded graywolf) so it can prompt a reload. Including the commit — not just the release version — means a same-version rebuild from source is still detected. |
| `platform` | `string` | Platform is runtime.GOOS of the server process — "windows", "linux", "darwin", etc. The UI uses it to surface platform-specific guidance (e.g. the Windows app-volume warning on the Audio Devices page). |
| `version` | `string` | — |

## `webapi.WeatherDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `gust_mph` | `number` | WindGust is the peak wind gust in miles per hour; nil when not reported. |
| `humidity` | `integer` | Humidity is the relative humidity in percent (0-100); nil when not reported. |
| `luminosity_wm2` | `integer` | Luminosity is solar radiation in watts per square meter; nil when not reported. |
| `pressure_mb` | `number` | Pressure is the barometric pressure in millibars; nil when not reported. |
| `rain_1h_in` | `number` | Rain1h is rainfall in the last hour in inches; nil when not reported. |
| `rain_24h_in` | `number` | Rain24h is rainfall in the last 24 hours in inches; nil when not reported. |
| `snow_24h_in` | `number` | Snow24h is snowfall in the last 24 hours in inches; nil when not reported. |
| `temp_f` | `number` | Temperature is the ambient temperature in degrees Fahrenheit; nil when not reported. |
| `wind_dir` | `integer` | WindDir is the wind direction in degrees true (0-359); nil when not reported. |
| `wind_mph` | `number` | WindSpeed is the sustained wind speed in miles per hour; nil when not reported. |

## `webapi.packetDTO`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `audio_level` | `any` | AudioLevel is the demodulator's per-packet received audio level (dBFS, plus legacy linear mark/space). Present only for frames heard off-air via the modem; nil for TX, APRS-IS, and hardware KISS-TNC entries, which carry no soundcard-domain level. |
| `channel` | `integer` | Channel is the graywolf channel ID that observed or transmitted the packet. |
| `channel_name` | `string` | ChannelName is the display name of the channel that handled the packet, resolved from the numeric Channel ID; omitted when the ID maps to no configured channel (e.g. channel 0, used for non-RF / APRS-IS arrivals). |
| `decoded` | `any` | Decoded is the parsed APRS payload when decoding succeeded; nil otherwise. |
| `device` | `any` | Device is APRS device identification (manufacturer, model) inferred from the TOCALL field; omitted when unknown. |
| `direction` | `any` | Direction labels the flow: "RX" (heard on air), "TX" (transmitted by us), or "IS" (APRS-IS upload/download). |
| `display` | `string` | Display is a direwolf-style human-readable rendering: "SRC>DEST[,DIGI*]:info". |
| `distance_mi` | `number` | DistanceMi is the great-circle distance from this station's GPS fix to the packet's reported position, in statute miles; omitted when either position is unavailable. |
| `lat` | `number` | Lat/Lon are the packet's reported coordinates in decimal degrees (WGS84), surfaced for any transmission type that carries a fix -- position, Mic-E, weather-with-position, object, and item alike. Omitted for positionless packets (messages, telemetry, status). The web UI uses these to render the click-to-zoom map reticle on a log entry; unlike DistanceMi they do not depend on the local station having its own GPS fix. |
| `lon` | `number` | — |
| `notes` | `string` | Notes is a short annotation describing how this entry was handled (e.g. "deduped", "rate-limited", "digi consumed WIDE1-1"). |
| `raw` | `[integer]` | Raw is the on-air AX.25 frame bytes with FCS stripped; omitted for entries without raw framing. |
| `source` | `string` | Source identifies the subsystem that produced this entry: "kiss", "agw", "digi", "igate-tx", "beacon", "modem", or "igate-is". |
| `timestamp` | `string` | Timestamp is the UTC RFC3339 time the packet was recorded. |
| `type` | `string` | Type is the APRS packet type (position, message, status, ...) when the payload decoded successfully. |
| `via` | `string` | Via is the callsign of the last digipeater that forwarded this packet (H-bit set); empty string for direct packets. |

## `webapi.pttCapabilities`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `platform_supports_gpio` | `boolean` | PlatformSupportsGpio is true on Linux, where the gpiochip v2 character-device API is available. The UI consults this flag — not the presence of enumerated chips — to decide whether the GPIO method appears in its dropdown, so a Linux host without any detected chips still shows GPIO with an explained empty state rather than silently omitting the option. |

## `webauth.LoginRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `password` | `string` | — |
| `username` | `string` | — |

## `webauth.SetupCreatedResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `status` | `string` | — |
| `username` | `string` | — |

## `webauth.SetupRequest`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `password` | `string` | — |
| `username` | `string` | — |

## `webauth.SetupStatusResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `needs_setup` | `boolean` | — |

## `webauth.StatusResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `status` | `string` | — |

## `webtypes.ErrorResponse`
| Field | Type | Notes |
| :--- | :--- | :--- |
| `error` | `string` | — |
