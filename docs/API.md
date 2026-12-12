# Local API

The following HTTP interface is provided by the appliance management service. It is intended for the bundled local UI and diagnostics; this release-candidate interface may change.

!!! warning "Unauthenticated local API"
    All routes use HTTP port 8080. The portal is intended only for trusted LANs and the private hotspot. Same-origin checks and the restricted broker are not authentication. Do not expose the API to the Internet.

## Endpoints

| Route | Method | Purpose |
|---|---|---|
| /health | GET | HTTP liveness, not hardware health |
| /api/status | GET | Cached telemetry and job state |
| /api/time | GET | Wall-clock and monotonic timestamps in milliseconds |
| /api/settings-schema | GET | Authoritative non-secret field metadata and current values |
| /api/install-settings | GET | Installed non-secret values, saved Wi-Fi profile names and commissioning record; write-only password fields are blank |
| /api/action | POST | Fixed-action request; same-origin JSON |

Read-only examples, run on the Pi:

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/api/status | python3 -m json.tool
curl -fsS http://127.0.0.1:8080/api/settings-schema | python3 -m json.tool
```

An unavailable sampler may return HTTP 503. Inspect `age_seconds` for freshness. The status document contains system, network, battery, radio, services, updates, settings, clock and health information; it may contain identifiers. Do not publish raw responses without review.

## Action requests

POST requires Content-Type application/json and an Origin matching the HTTP host. Requests have a bounded body and are forwarded to a fixed-action root broker over a restricted Unix socket. The broker validates input; arbitrary commands are not supported.

Example request body for a release check:

```json
{"action":"scan-appliance"}
```

The UI exposes scan/update commands, network switching, reboot, time synchronisation, settings operations and appliance rollback. Refer to the [management console](manual/console.md) and actual broker source for the supported actions. Action acceptance may interrupt the radio or network; use the UI confirmations rather than blindly scripting state-changing operations.

Settings requests include an action and a settings object. Discover field names, types, defaults and permitted ranges from the schema endpoint. Time-transfer requests include the source, reference epoch and server monotonic anchor, measured RTT and signed correction. Use the bundled measurement algorithm rather than constructing an arbitrary clock request.

## Job completion

An accepted request returns `ok` and `job_id`. It is not completion. Poll `maintenance.phase` and match the returned job ID. States include idle, running, succeeded, failed and interrupted. Independent appliance updates also expose `appliance_job` and can restart the HTTP service. Check final version and health after reconnection. Never use an active process or detected audio as proof of radio readiness.

## Implementation

See [Architecture](ARCHITECTURE.md) and the canonical [HTTP handler](https://github.com/jamesvcc/qFT8PiBridge/blob/main/src/qft8bridge/web/status.py), [maintenance broker](https://github.com/jamesvcc/qFT8PiBridge/blob/main/src/qft8bridge/services/admin.py), [settings schema](https://github.com/jamesvcc/qFT8PiBridge/blob/main/src/qft8bridge/core/settings.py) and [clock validator](https://github.com/jamesvcc/qFT8PiBridge/blob/main/src/qft8bridge/core/clock_sync.py).

Advanced installation requests use `save-install-settings` with the discovered schema; `restore-install-settings` restores the previous non-secret values. `create-wifi-profile` takes a settings object with `ssid` and `password` and creates an inactive WPA personal profile. `save-commissioning` takes the nine Boolean operator checks. `recover-audio` is explicit, checks TCP sessions and USB/ALSA before interrupting the bridge, and restarts the bridge user audio services only if the lower layers are present. Passwords are transmitted over unencrypted HTTP; do not use on untrusted networks. An accepted job is not evidence of completion.

`maintenance.audio_recovery` records the latest explicit attempt: `at` (UTC), `code` (fixed result), `before` and `after` (nullable counts-only snapshots with their own `code`). Missing or unrun evidence is `null`. `os_audio_visible` means a corresponding physical USB ALSA and Pulse-compatible source/sink pair was visible and the bridge start check passed; it does not certify radio identity, device opening, CAT or TX. The record persists across unrelated jobs and must not be interpreted as live telemetry.
