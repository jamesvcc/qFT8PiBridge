# Known issues

- [#37 · The Pi name stops resolving](https://github.com/jamesvcc/qFT8PiBridge/issues/37). After returning from the hotspot, allow one network timer cycle. Open the current LAN address on port 8080. Check the router lease and client isolation before changing any saved network.
- [#48 · Clean installation on Pi 5](https://github.com/jamesvcc/qFT8PiBridge/issues/48). The installer now selects the executable before verifying the service and avoids duplicating the discovery prefix. A clean-card retest is outstanding. If verification fails, leave TX inhibited, retain the log and check the active links before retrying. Never bypass service verification.

- [#57 · Temporary information API throttling](https://github.com/jamesvcc/qFT8PiBridge/issues/57). Affects beta.2. Retain the working bridge and upgrade the appliance before migrating qFT8. Beta.3 introduces bounded fresh-read retries; physical verification remains outstanding. Never bypass safety checks.

## Limits

HDMI on Lite remains experimental. Test wake, network switching and independent SSH recovery at home. UPS runtime is an estimate for the Pi. [Field checks](standards/FIELD-ACCEPTANCE.md) describe the required evidence. Report new faults through [Support](../SUPPORT.md).

X306 V1.3: no software battery telemetry, external power detection or automatic low-battery shutdown; power transitions, display fit and Pi firmware access are not physically qualified. [Guide and evidence](power/X306-V1.3.md).
