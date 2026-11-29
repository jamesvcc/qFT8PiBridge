# ADR 0008: Energy-aware scheduling

Status: proposed, pending commissioning.

Use local activity leases and monotonic deadlines rather than an additional always-running coordinator daemon. Dashboard and display collectors enter active intervals only on demand. Radio, battery safety, recovery and timing remain independent. Experimental device notifications supplement periodic checks rather than replace recovery. Keep the existing Portable settings preset as the safe hardware profile.

Do not change CPU governors, network power modes or USB suspend settings automatically. No assumption about transmission activity may be made from browser visibility. A future cross-service coordinator or D-Bus subscription must demonstrate a net improvement and pass physical tests before replacing the current recovery mechanism.

Performance acceptance is defined in docs/assurance/power-acceptance.md.
