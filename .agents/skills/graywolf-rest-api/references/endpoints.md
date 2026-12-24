# Graywolf REST API Endpoints Reference

Extracted from `github.com/chrissnell/graywolf` (`pkg/webapi/docs/gen/swagger.json`, commit `bde16a17`, 2026-10-30).
Base path: `/api`. Unless marked **(Public)**, all endpoints require the `graywolf_session` cookie (or Android `Authorization: Bearer <token>`).

## `channels`
Radio channel configuration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/channels` | List channels | — | 200 `[dto.ChannelResponse]` |
| `POST` | `/api/channels` | Create channel | body: `dto.ChannelRequest` | 201 `dto.ChannelResponse` |
| `DELETE` | `/api/channels/{id}` | Delete channel | `{id}`, `?cascade` | 204 |
| `GET` | `/api/channels/{id}` | Get channel | `{id}` | 200 `dto.ChannelResponse` |
| `PUT` | `/api/channels/{id}` | Update channel | `{id}`, `?force`, body: `dto.ChannelRequest` | 200 `dto.ChannelResponse` |
| `PUT` | `/api/channels/{id}/enabled` | Enable or disable a channel | `{id}`, body: `dto.ChannelEnabledRequest` | 200 `dto.ChannelResponse` |
| `POST` | `/api/channels/{id}/ptt` | Manual PTT key/unkey | `{id}`, body: `object` | 204 |
| `GET` | `/api/channels/{id}/referrers` | List referrers of a channel | `{id}` | 200 `webapi.ChannelReferrersResponse` |
| `GET` | `/api/channels/{id}/stats` | Get channel stats | `{id}` | 200 `modembridge.ChannelStats` |
| `POST` | `/api/channels/{id}/test-tx` | Send a TX test signal (CW callsign or tone) on a channel | `{id}`, body: `dto.TestSignalRequest` | 200 `dto.TestSignalResponse` |

## `beacons`
Beacon configuration and send-now.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/beacons` | List beacons | — | 200 `[dto.BeaconResponse]` |
| `POST` | `/api/beacons` | Create beacon | body: `dto.BeaconRequest` | 201 `dto.BeaconResponse` |
| `DELETE` | `/api/beacons/{id}` | Delete beacon | `{id}` | 204 |
| `GET` | `/api/beacons/{id}` | Get beacon | `{id}` | 200 `dto.BeaconResponse` |
| `PUT` | `/api/beacons/{id}` | Update beacon | `{id}`, body: `dto.BeaconRequest` | 200 `dto.BeaconResponse` |
| `POST` | `/api/beacons/{id}/send` | Send beacon now | `{id}` | 200 `dto.BeaconSendResponse` |
| `GET` | `/api/smart-beacon` | Get SmartBeacon configuration | — | 200 `dto.SmartBeaconConfigResponse` |
| `PUT` | `/api/smart-beacon` | Update SmartBeacon configuration | body: `dto.SmartBeaconConfigRequest` | 200 `dto.SmartBeaconConfigResponse` |

## `fixed-points`
Operator-placed map landmarks, shared across devices.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/fixed-points` | List fixed points | — | 200 `[dto.FixedPointResponse]` |
| `POST` | `/api/fixed-points` | Create fixed point | body: `dto.FixedPointRequest` | 201 `dto.FixedPointResponse` |
| `DELETE` | `/api/fixed-points/{id}` | Delete fixed point | `{id}` | 204 |
| `GET` | `/api/fixed-points/{id}` | Get fixed point | `{id}` | 200 `dto.FixedPointResponse` |
| `PUT` | `/api/fixed-points/{id}` | Update fixed point | `{id}`, body: `dto.FixedPointRequest` | 200 `dto.FixedPointResponse` |

## `audio-devices`
Audio input/output device binding.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/audio-devices` | List audio devices | — | 200 `[dto.AudioDeviceResponse]` |
| `POST` | `/api/audio-devices` | Create audio device | body: `dto.AudioDeviceRequest` | 201 `dto.AudioDeviceResponse` |
| `GET` | `/api/audio-devices/available` | List available audio devices | — | 200 `[modembridge.AvailableDevice]` |
| `GET` | `/api/audio-devices/levels` | Get audio device levels | — | 200 `dto.AudioDeviceLevelsResponse` |
| `POST` | `/api/audio-devices/scan-levels` | Scan audio device input levels | — | 200 `[modembridge.InputLevel]` |
| `DELETE` | `/api/audio-devices/{id}` | Delete audio device | `{id}`, `?cascade` | 200 `dto.AudioDeviceDeleteResponse` |
| `GET` | `/api/audio-devices/{id}` | Get audio device | `{id}` | 200 `dto.AudioDeviceResponse` |
| `PUT` | `/api/audio-devices/{id}` | Update audio device | `{id}`, body: `dto.AudioDeviceRequest` | 200 `dto.AudioDeviceResponse` |
| `PUT` | `/api/audio-devices/{id}/gain` | Set audio device gain | `{id}`, body: `dto.AudioDeviceSetGainRequest` | 200 `dto.AudioDeviceResponse` |

## `kiss`
KISS TCP server interfaces.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/kiss` | List KISS interfaces | — | 200 `[dto.KissResponse]` |
| `POST` | `/api/kiss` | Create KISS interface | body: `dto.KissRequest` | 201 `dto.KissResponse` |
| `GET` | `/api/kiss/available-serial-ports` | List available host serial ports | — | 200 `[gps.SerialPortInfo]` |
| `GET` | `/api/kiss/available-usb-serial-devices` | List attached USB serial devices (Android only) | — | 200 `webapi.AvailableUsbSerialDevicesResponse` |
| `GET` | `/api/kiss/bonded-bt-devices` | List bonded Bluetooth devices (Android only) | — | 200 `webapi.BondedBtDevicesResponse` |
| `DELETE` | `/api/kiss/{id}` | Delete KISS interface | `{id}` | 204 |
| `GET` | `/api/kiss/{id}` | Get KISS interface | `{id}` | 200 `dto.KissResponse` |
| `PUT` | `/api/kiss/{id}` | Update KISS interface | `{id}`, body: `dto.KissRequest` | 200 `dto.KissResponse` |
| `PUT` | `/api/kiss/{id}/enabled` | Enable or disable a KISS interface | `{id}`, body: `dto.KissEnabledRequest` | 200 `dto.KissResponse` |
| `POST` | `/api/kiss/{id}/reconnect` | Reconnect a KISS tcp-client interface now | `{id}` | 200 |

## `tx-timing`
Per-channel TX timing parameters.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/tx-timing` | List tx-timing records | — | 200 `[dto.TxTimingResponse]` |
| `POST` | `/api/tx-timing` | Upsert tx-timing record | body: `dto.TxTimingRequest` | 201 `dto.TxTimingResponse` |
| `GET` | `/api/tx-timing/{id}` | Get tx-timing record | `{id}` | 200 `dto.TxTimingResponse` |
| `PUT` | `/api/tx-timing/{id}` | Update tx-timing record | `{id}`, body: `dto.TxTimingRequest` | 200 `dto.TxTimingResponse` |

## `ptt`
Push-to-talk device configuration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/ptt` | List PTT configs | — | 200 `[dto.PttResponse]` |
| `POST` | `/api/ptt` | Upsert PTT config | body: `dto.PttRequest` | 201 `dto.PttResponse` |
| `GET` | `/api/ptt/available` | List PTT devices | — | 200 `[pttdevice.AvailableDevice]` |
| `GET` | `/api/ptt/capabilities` | Get PTT capabilities | — | 200 `webapi.pttCapabilities` |
| `POST` | `/api/ptt/check-device` | Check a PTT device path | body: `dto.CheckDeviceRequest` | 200 `dto.CheckDeviceResponse` |
| `GET` | `/api/ptt/gpio-chips/{chip}/lines` | List GPIO lines | `{chip}` | 200 `[pttdevice.GpioLineInfo]` |
| `POST` | `/api/ptt/test-rigctld` | Test rigctld connection | body: `dto.TestRigctldRequest` | 200 `dto.TestRigctldResponse` |
| `DELETE` | `/api/ptt/{channel}` | Delete PTT config | `{channel}` | 204 |
| `GET` | `/api/ptt/{channel}` | Get PTT config | `{channel}` | 200 `dto.PttResponse` |
| `PUT` | `/api/ptt/{channel}` | Update PTT config | `{channel}`, body: `dto.PttRequest` | 200 `dto.PttResponse` |

## `digipeater`
Digipeater configuration and rules.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/digipeater` | Get digipeater config | — | 200 `dto.DigipeaterConfigResponse` |
| `PUT` | `/api/digipeater` | Update digipeater config | body: `dto.DigipeaterConfigRequest` | 200 `dto.DigipeaterConfigResponse` |
| `GET` | `/api/digipeater/blocklist` | List digipeater blocklist entries | — | 200 `[dto.BlocklistEntryResponse]` |
| `POST` | `/api/digipeater/blocklist` | Create digipeater blocklist entry | body: `dto.BlocklistEntryRequest` | 201 `dto.BlocklistEntryResponse` |
| `DELETE` | `/api/digipeater/blocklist/{id}` | Delete digipeater blocklist entry | `{id}` | 204 |
| `PUT` | `/api/digipeater/blocklist/{id}` | Update digipeater blocklist entry | `{id}`, body: `dto.BlocklistEntryRequest` | 200 `dto.BlocklistEntryResponse` |
| `GET` | `/api/digipeater/rules` | List digipeater rules | — | 200 `[dto.DigipeaterRuleResponse]` |
| `POST` | `/api/digipeater/rules` | Create digipeater rule | body: `dto.DigipeaterRuleRequest` | 201 `dto.DigipeaterRuleResponse` |
| `DELETE` | `/api/digipeater/rules/{id}` | Delete digipeater rule | `{id}` | 204 |
| `PUT` | `/api/digipeater/rules/{id}` | Update digipeater rule | `{id}`, body: `dto.DigipeaterRuleRequest` | 200 `dto.DigipeaterRuleResponse` |

## `igate`
Igate configuration, filters, status, and simulation.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/igate` | Get igate status | — | 200 `igate.Status` |
| `GET` | `/api/igate/config` | Get igate config | — | 200 `dto.IGateConfigResponse` |
| `PUT` | `/api/igate/config` | Update igate config | body: `dto.IGateConfigRequest` | 200 `dto.IGateConfigResponse` |
| `GET` | `/api/igate/filters` | List igate RF filters | — | 200 `[dto.IGateRfFilterResponse]` |
| `POST` | `/api/igate/filters` | Create igate RF filter | body: `dto.IGateRfFilterRequest` | 201 `dto.IGateRfFilterResponse` |
| `DELETE` | `/api/igate/filters/{id}` | Delete igate RF filter | `{id}` | 204 |
| `PUT` | `/api/igate/filters/{id}` | Update igate RF filter | `{id}`, body: `dto.IGateRfFilterRequest` | 200 `dto.IGateRfFilterResponse` |
| `POST` | `/api/igate/simulation` | Toggle igate simulation mode | body: `webapi.IgateToggleRequest` | 200 `webapi.IgateSimulationResponse` |

## `station`
Station-wide callsign (APRS-IS login, messaging identity, default for beacons and digipeater).

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/station/config` | Get station config | — | 200 `dto.StationConfigResponse` |
| `PUT` | `/api/station/config` | Update station config | body: `dto.StationConfigRequest` | 200 `dto.StationConfigResponse` |

## `gps`
GPS source configuration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/gps` | Get GPS config | — | 200 `dto.GPSResponse` |
| `PUT` | `/api/gps` | Update GPS config | body: `dto.GPSRequest` | 200 `dto.GPSResponse` |
| `GET` | `/api/gps/available` | List available GPS serial ports | — | 200 `[gps.SerialPortInfo]` |

## `position-log`
Position logging configuration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/position-log` | Get position log config | — | 200 `dto.PositionLogResponse` |
| `PUT` | `/api/position-log` | Update position log config | body: `dto.PositionLogRequest` | 200 `dto.PositionLogResponse` |

## `agw`
AGW TCP server configuration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/agw` | Get AGW config | — | 200 `dto.AgwResponse` |
| `PUT` | `/api/agw` | Update AGW config | body: `dto.AgwRequest` | 200 `dto.AgwResponse` |

## `packets`
Received packet history.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/packets` | List packets | `?since`, `?source`, `?type`, `?direction`, `?channel`, `?limit` | 200 `[webapi.packetDTO]` |

## `system-logs`
Daemon log buffer: recent slog records (the lines also printed to the console).

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/system-logs` | List system logs | `?limit`, `?since`, `?level` | 200 `webapi.SystemLogsResponse` |

## `stations`
Station registry derived from received packets.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/stations` | List stations | `?bbox`*, `?timerange`, `?since`, `?include` | 200 `[webapi.StationDTO]` |

## `position`
Current station position.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/gps/state` | Get raw GPS state (fix + per-sat status) | — | 200 `webapi.GpsStateDTO` |
| `GET` | `/api/position` | Get station position | — | 200 `webapi.PositionDTO` |

## `messages`
APRS text messaging: DMs, tactical threads, preferences, and SSE events.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/messages` | List messages | `?folder`, `?peer`, `?thread_kind`, `?thread_key`, `?since`, `?cursor`, `?unread_only`, `?limit` | 200 `dto.MessageListResponse` |
| `POST` | `/api/messages` | Send message | body: `dto.SendMessageRequest` | 202 `dto.MessageResponse` |
| `GET` | `/api/messages/blocklist` | List blocked call signs | — | 200 `[dto.BlockedCallsignResponse]` |
| `POST` | `/api/messages/blocklist` | Block a call sign | body: `dto.BlockedCallsignRequest` | 201 `dto.BlockedCallsignResponse` |
| `DELETE` | `/api/messages/blocklist/{id}` | Unblock a call sign | `{id}` | 204 |
| `PUT` | `/api/messages/blocklist/{id}` | Update a blocked call sign | `{id}`, body: `dto.BlockedCallsignRequest` | 200 `dto.BlockedCallsignResponse` |
| `GET` | `/api/messages/config` | Get messages config | — | 200 `dto.MessagesConfig` |
| `PUT` | `/api/messages/config` | Update messages config | body: `dto.MessagesConfig` | 200 `dto.MessagesConfig` |
| `GET` | `/api/messages/conversations` | List conversations | `?limit` | 200 `[dto.ConversationSummary]` |
| `GET` | `/api/messages/conversations/{kind}/{key}/prefs` | Get conversation preferences | `{kind}`, `{key}` | 200 `dto.ConversationPrefsResponse` |
| `PUT` | `/api/messages/conversations/{kind}/{key}/prefs` | Update conversation preferences | `{kind}`, `{key}`, body: `dto.ConversationPrefsRequest` | 200 `dto.ConversationPrefsResponse` |
| `GET` | `/api/messages/events` | Stream message events | — | 200 `string` |
| `GET` | `/api/messages/preferences` | Get message preferences | — | 200 `dto.MessagePreferencesResponse` |
| `PUT` | `/api/messages/preferences` | Update message preferences | body: `dto.MessagePreferencesRequest` | 200 `dto.MessagePreferencesResponse` |
| `GET` | `/api/messages/tactical` | List tactical callsigns | — | 200 `[dto.TacticalCallsignResponse]` |
| `POST` | `/api/messages/tactical` | Create tactical callsign | body: `dto.TacticalCallsignRequest` | 201 `dto.TacticalCallsignResponse` |
| `DELETE` | `/api/messages/tactical/{id}` | Delete tactical callsign | `{id}` | 204 |
| `PUT` | `/api/messages/tactical/{id}` | Update tactical callsign | `{id}`, body: `dto.TacticalCallsignRequest` | 200 `dto.TacticalCallsignResponse` |
| `GET` | `/api/messages/tactical/{key}/participants` | Tactical thread participants | `{key}`, `?within` | 200 `dto.ParticipantsEnvelope` |
| `DELETE` | `/api/messages/threads/{kind}/{key}` | Delete message thread | `{kind}`, `{key}` | 204 |
| `DELETE` | `/api/messages/{id}` | Delete message | `{id}` | 204 |
| `GET` | `/api/messages/{id}` | Get message | `{id}` | 200 `dto.MessageResponse` |
| `POST` | `/api/messages/{id}/read` | Mark message read | `{id}` | 204 |
| `POST` | `/api/messages/{id}/resend` | Resend message | `{id}` | 202 `dto.MessageResponse` |
| `POST` | `/api/messages/{id}/unread` | Mark message unread | `{id}` | 204 |
| `GET` | `/api/stations/autocomplete` | Station autocomplete | `?q`, `?limit` | 200 `[dto.StationAutocomplete]` |
| `POST` | `/api/tacticals` | Accept a tactical invite (subscribe) | body: `dto.AcceptInviteRequest` | 200 `dto.AcceptInviteResponse` |

## `ax25`
AX.25 connected-mode terminal: per-link sessions, terminal-route configuration, saved profiles, and transcripts.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/ax25/profiles` | List AX.25 session profiles | — | 200 `[dto.AX25SessionProfile]` |
| `POST` | `/api/ax25/profiles` | Create AX.25 session profile | body: `dto.AX25SessionProfile` | 201 `dto.AX25SessionProfile` |
| `DELETE` | `/api/ax25/profiles/{id}` | Delete AX.25 session profile | `{id}` | 204 |
| `GET` | `/api/ax25/profiles/{id}` | Get AX.25 session profile | `{id}` | 200 `dto.AX25SessionProfile` |
| `PUT` | `/api/ax25/profiles/{id}` | Update AX.25 session profile | `{id}`, body: `dto.AX25SessionProfile` | 200 `dto.AX25SessionProfile` |
| `POST` | `/api/ax25/profiles/{id}/pin` | Pin or unpin an AX.25 session profile | `{id}`, body: `dto.AX25SessionProfilePin` | 200 `dto.AX25SessionProfile` |
| `GET` | `/api/ax25/terminal-config` | Get AX.25 terminal config | — | 200 `dto.AX25TerminalConfig` |
| `PUT` | `/api/ax25/terminal-config` | Update AX.25 terminal config | body: `dto.AX25TerminalConfigPatch` | 200 `dto.AX25TerminalConfig` |
| `DELETE` | `/api/ax25/transcripts` | Delete every AX.25 transcript session | — | 204 |
| `GET` | `/api/ax25/transcripts` | List AX.25 transcript sessions | — | 200 `[dto.AX25TranscriptSession]` |
| `DELETE` | `/api/ax25/transcripts/{id}` | Delete AX.25 transcript session | `{id}` | 204 |
| `GET` | `/api/ax25/transcripts/{id}` | Get AX.25 transcript session detail | `{id}` | 200 `dto.AX25TranscriptDetail` |

## `release-notes`
Per-release user-facing news; drives the login-time popup and About-page 'What's new' section.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/release-notes` | List all release notes | — | 200 `dto.ReleaseNotesResponse` |
| `POST` | `/api/release-notes/ack` | Acknowledge every release note through the current build | — | 204 |
| `GET` | `/api/release-notes/unseen` | List unseen release notes for the caller | — | 200 `dto.ReleaseNotesResponse` |

## `updates`
Daily GitHub update-check: controls the outbound poll and exposes the latest known release to the UI.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/updates/config` | Get updates check configuration | — | 200 `dto.UpdatesConfigResponse` |
| `PUT` | `/api/updates/config` | Update updates check configuration | body: `dto.UpdatesConfigRequest` | 200 `dto.UpdatesConfigResponse` |
| `GET` | `/api/updates/status` | Get latest-release status | — | 200 `dto.UpdatesStatusResponse` |

## `preferences`
Operator display preferences stored server-side (units, etc.).

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/preferences/maps` | Get maps preference | `?include_token` | 200 `dto.MapsConfigResponse` |
| `PUT` | `/api/preferences/maps` | Update maps preference | body: `dto.MapsConfigRequest` | 200 `dto.MapsConfigResponse` |
| `POST` | `/api/preferences/maps/register` | Register this device with auth.nw5w.com | body: `dto.RegisterRequest` | 200 `dto.RegisterResponse` |
| `GET` | `/api/preferences/theme` | Get theme preference | — | 200 `dto.ThemeConfigResponse` |
| `PUT` | `/api/preferences/theme` | Update theme preference | body: `dto.ThemeConfigRequest` | 200 `dto.ThemeConfigResponse` |
| `GET` | `/api/preferences/units` | Get units preference | — | 200 `dto.UnitsConfigResponse` |
| `PUT` | `/api/preferences/units` | Update units preference | body: `dto.UnitsConfigRequest` | 200 `dto.UnitsConfigResponse` |

## `maps`
Offline PMTiles map downloads: per-state download lifecycle and status.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/maps/catalog` | Get the offline-maps download catalog | — | 200 `dto.Catalog` |
| `GET` | `/api/maps/downloads` | List offline map downloads | — | 200 `[dto.DownloadStatus]` |
| `DELETE` | `/api/maps/downloads/{slug}` | Delete an offline download | `{slug}` | 204 |
| `GET` | `/api/maps/downloads/{slug}` | Get one download's status | `{slug}` | 200 `dto.DownloadStatus` |
| `POST` | `/api/maps/downloads/{slug}` | Start an offline download | `{slug}` | 202 `dto.DownloadStatus` |
| `GET` | `/api/maps/local-bounds` | Get the bbox of every completed offline map | — | 200 `dto.LocalBounds` |
| `GET` | `/api/maps/style/{path}` | Serve a cached MapLibre style asset | `{path}` | 200 `string` |

## `storage`
On-disk storage usage: where offline maps, position history, and config data live and how much space they use.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/storage/usage` | Report on-disk storage usage | — | 200 `dto.StorageUsageResponse` |

## `actions`
On-air remote command/webhook execution: action definitions, OTP credentials, listener addressees, audit log, and operator test-fire.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/actions` | List actions | — | 200 `[dto.Action]` |
| `POST` | `/api/actions` | Create action | body: `dto.Action` | 201 `dto.Action` |
| `DELETE` | `/api/actions/invocations` | Clear action invocations | — | 204 |
| `GET` | `/api/actions/invocations` | List action invocations | `?action_id`, `?sender_call`, `?status`, `?source`, `?q`, `?limit`, `?offset` | 200 `[dto.ActionInvocation]` |
| `GET` | `/api/actions/listeners` | List action listener addressees | — | 200 `[dto.ActionListenerAddressee]` |
| `POST` | `/api/actions/listeners` | Create action listener addressee | body: `dto.ActionListenerAddressee` | 201 `dto.ActionListenerAddressee` |
| `DELETE` | `/api/actions/listeners/{name}` | Delete action listener addressee | `{name}` | 204 |
| `DELETE` | `/api/actions/{id}` | Delete action | `{id}` | 204 |
| `GET` | `/api/actions/{id}` | Get action | `{id}` | 200 `dto.Action` |
| `PUT` | `/api/actions/{id}` | Update action | `{id}`, body: `dto.Action` | 200 `dto.Action` |
| `POST` | `/api/actions/{id}/test-fire` | Test-fire an action | `{id}`, body: `dto.TestFireRequest` | 200 `dto.TestFireResponse` |
| `GET` | `/api/otp-credentials` | List OTP credentials | — | 200 `[dto.OTPCredential]` |
| `POST` | `/api/otp-credentials` | Create OTP credential | body: `dto.OTPCredential` | 201 `dto.OTPCredentialCreated` |
| `DELETE` | `/api/otp-credentials/{id}` | Delete OTP credential | `{id}` | 204 |
| `GET` | `/api/otp-credentials/{id}` | Get OTP credential | `{id}` | 200 `dto.OTPCredential` |

## `remote-actions`
Outbound Actions: operator-curated macros plus remote-station TOTP credentials used to fire @@<otp>#<action> invocations from inside Messages.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/remote-actions/credentials` | List remote OTP credentials | — | 200 `[dto.RemoteOTPCredential]` |
| `POST` | `/api/remote-actions/credentials` | Create remote OTP credential | — | 201 `dto.RemoteOTPCredential` |
| `DELETE` | `/api/remote-actions/credentials/{id}` | Delete remote OTP credential | — | 204 |
| `PUT` | `/api/remote-actions/credentials/{id}` | Update remote OTP credential | — | 200 `dto.RemoteOTPCredential` |
| `GET` | `/api/remote-actions/macros` | List remote action macros for one target | `?target`* | 200 `[dto.RemoteActionMacro]` |
| `POST` | `/api/remote-actions/macros` | Create remote action macro | — | 201 `dto.RemoteActionMacro` |
| `POST` | `/api/remote-actions/macros/reorder` | Reorder remote action macros for one target | — | 204 |
| `DELETE` | `/api/remote-actions/macros/{id}` | Delete remote action macro | — | 204 |
| `PUT` | `/api/remote-actions/macros/{id}` | Update remote action macro | — | 200 `dto.RemoteActionMacro` |
| `POST` | `/api/remote-actions/otp/{id}` | Generate one-shot TOTP code for a remote credential | `{id}` | 200 `dto.RemoteOTPCode` |

## `auth`
Session login, logout, and first-user setup.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/login` | Log in *(Public)* | body: `webauth.LoginRequest` | 200 `webauth.StatusResponse` |
| `POST` | `/api/auth/logout` | Log out *(Public)* | — | 200 `webauth.StatusResponse` |
| `GET` | `/api/auth/setup` | Get first-run setup status *(Public)* | — | 200 `webauth.SetupStatusResponse` |
| `POST` | `/api/auth/setup` | Create first-run user *(Public)* | body: `webauth.SetupRequest` | 201 `webauth.SetupCreatedResponse` |

## `version`
Build version and commit hash.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/version` | Get server version *(Public)* | — | 200 `webapi.VersionResponse` |

## `status`
Aggregated runtime status for the dashboard.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/status` | System status dashboard | — | 200 `webapi.StatusDTO` |

## `health`
Liveness probe for orchestration.

| Method | Path | Summary | Params / Body | Success |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Health check | — | 200 `dto.HealthResponse` |

## Additional Non-OpenAPI / Streaming / Asset Endpoints

| Method | Path | Type | Auth | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/ax25/terminal` | WebSocket | Cookie / Bearer (`?token=` on WS) | Interactive AX.25 connected-mode terminal & raw-tail bridge (`30s` ping, `90s` idle timeout, same-origin check). |
| `GET` | `/api/messages/events` | SSE (`text/event-stream`) | Cookie / Bearer | Live APRS messaging event stream (`15s` keepalive comment). |
| `GET` | `/api/heatmap` | JSON (GeoJSON `FeatureCollection`) | Cookie / Bearer | Query params: `?bbox=minLon,minLat,maxLon,maxLat` (required), `?timerange=<seconds>` (default `3600`). |
| `GET` | `/tiles/{slug}.pmtiles` | Binary PMTiles | Cookie / Bearer | Offline map tile archive served from local cache outside `/api/`. |
