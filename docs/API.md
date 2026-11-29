# Local API

All endpoints on HTTP 8080. Trusted LAN only. No login. JSON is UTF-8.

| Route | Method | Purpose |
|---|---|---|
| /health | GET | HTTP liveness, not hardware health |
| /api/status | GET | Cached telemetry, age_seconds, service states, settings, jobs |
| /api/time | GET | Wall-clock and monotonic timestamps in milliseconds |
| /api/settings-schema | GET | Authoritative non-secret field metadata and current values |
| /api/action | POST | Fixed-action request, same-origin JSON |

POST requires Content-Type application/json and matching Origin. Example body: {"action":"scan-appliance"}. Settings: {"action":"save-settings","settings":{...}}. Clock transfer: {"action":"sync-clock","timing":{...}}. Use the schema endpoint for field names/types, not guessed defaults.

An accepted request returns ok and job_id; acceptance is not completion. Poll maintenance.phase (idle/running/succeeded/failed/interrupted) and matching job_id. Independent appliance updates have appliance_job status and may restart the HTTP connection. Never treat status freshness, an active process or detected audio as proof of radio operation.
