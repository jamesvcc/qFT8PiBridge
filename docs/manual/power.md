# Power, battery and hardware health

The reference UPS provides voltage and current measurements through its INA219 sensor. The controller owns the sensor reads; the health service and web portal consume a common telemetry record. This avoids competing I²C reads and keeps sampling independent of TFT rendering failures on the reference configuration.

## Interpret battery measurements

| Field | Interpretation |
|---|---|
| Voltage | Measured cell voltage, not the Pi's regulated 5 V rail |
| Current | Signed sensor current: positive charging, negative discharging |
| State | Charging above +20 mA, discharging below −20 mA, otherwise idle |
| Estimated percentage | Voltage-only estimate, clamped between 0 and 100 |
| Estimated endurance | Approximate remaining time from nominal capacity, voltage percentage and observed stable discharge |
| Used mAh | Integrated discharge within the current boot/session estimate |
| History | Bounded SQLite history, one sample per minute, at most 10,080 records; portal displays a downsampled recent history |

A voltage-only estimate is affected by load, temperature, battery chemistry and the cell's age. It is not a calibrated fuel gauge. The accumulated discharge is not net state of charge and does not reset at every charging cycle. Check freshness: unavailable or stale telemetry is not a reading of zero.

The reference TFT and some low-voltage indications use a fixed 3.4 V warning. The health service also supports a configurable warning threshold. These indicators can differ if you change the setting.

## Establish usable capacity

On the bench with stable external power available:

1. Confirm that the UPS and cell match the manufacturer's specifications.
2. Observe the sign and magnitude of current while charging and discharging. Check voltage against a suitable independent meter.
3. Run a representative discharge session without radio transmission or maintenance. Record voltage, load, elapsed time and accumulated mAh.
4. Restore power before the UPS cuts out. Compare actual endurance to the portal estimate and repeat across several cycles.
5. Set a conservative nominal capacity for the runtime estimate. Do not use a software estimate as the sole basis for a shutdown threshold.

## Automatic low-battery shutdown

By default automatic shutdown is **disabled**. The software defaults are a warning at 3.4 V, shutdown threshold at 3.25 V and a sustained interval of 90 seconds. They are configurable estimates, not a manufacturer-certified safe limit.

Only enable the feature after commissioning:

1. Confirm valid UPS measurements and current direction.
2. Choose a warning threshold and a lower shutdown threshold appropriate to the actual cell and UPS. Leave enough time for Linux to halt safely.
3. Enter the nominal capacity, voltage thresholds and sustained interval in **Settings**.
4. Enable **Enable automatic low battery shutdown**, save, verify job success and conduct a supervised idle test.
5. Check that shutdown occurs orderly before UPS hardware cutoff. Be ready to restore external power.

The health service requires a sustained low-voltage discharging state and valid telemetry, and defers shutdown while maintenance is active. A voltage recovery, charging state or missing telemetry interrupts the countdown. This protection does not guarantee a successful halt if the supply fails suddenly or an update consumes the remaining energy.

If the appliance lacks a supported UPS, leave this feature off.

## Hardware watchdog

The optional Linux/systemd watchdog is disabled by default. If `/dev/watchdog0` is detected, the setting can request a 30-second runtime watchdog through a systemd manager drop-in. It takes effect after reboot. This can recover some system hangs, not all qFT8 or radio faults.

Enable only after verifying local recovery access. Test separately while idle on stable power; do not intentionally cause a hang during an update or active QSO.

```bash
ls -l /dev/watchdog0
systemctl show --property=RuntimeWatchdogUSec
```

If the watchdog causes repeated reboots, see [Troubleshooting](troubleshooting.md) for recovery.

## Thermal and storage indications

The portal reports Raspberry Pi firmware undervoltage/throttling flags and recent matching kernel storage warnings when available. Active or historical warnings can be meaningful even if the CPU looks idle. Check power supply quality, cable resistance, cooling, SD card reliability and kernel logs. No warning is not proof of media health. The firmware flags can include historical events since boot.

For portable operation, prioritise a proven power supply, correctly fitted battery and orderly shutdown over extra telemetry.

The 256 MiB free-storage warning in Radio & system is advisory. Keep sufficient space for package downloads, staging and backups. The portable presets reduce display on-time and avoid automatic upstream update requests; neither is a measured battery-life guarantee. No change is made to the timing or audio path.
