# Known issues

- [#37 · The Pi name stops resolving](https://github.com/jamesvcc/qFT8PiBridge/issues/37). After returning from the hotspot, allow one network timer cycle. Open the current LAN address on port 8080. Check the router lease and client isolation before changing any saved network.
- [#48 · Clean installation on Pi 5](https://github.com/jamesvcc/qFT8PiBridge/issues/48). The installer now selects the executable before verifying the service and avoids duplicating the discovery prefix. A clean-card retest is outstanding. If verification fails, leave TX inhibited, retain the log and check the active links before retrying. Never bypass service verification.

## Limits

HDMI on Lite remains experimental. Test wake, network switching and independent SSH recovery at home. UPS runtime is an estimate for the Pi. [Field checks](standards/FIELD-ACCEPTANCE.md) describe the required evidence. Report new faults through [Support](../SUPPORT.md).
