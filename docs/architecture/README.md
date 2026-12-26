# Architecture and design decisions

Record agreed decisions here before introducing substantial implementation complexity. Include context, alternatives, the selected design and consequences.

The initial scope is a Raspberry Pi appliance that integrates with the upstream qFT8 Bridge. The [approved baseline](DECISIONS.md) records the implementation decisions and target hardware; physical qualification remains open.

## Battery estimates

The Waveshare C monitor starts at the median of three load-adjusted cell voltage estimates. It counts measured discharge against 1,000 mAh. A 90-second rest at 4.12 V or higher establishes a full reference. Capacity and state of charge are estimates.

A single positive reading can disappear in a graph average. The monitor therefore evaluates individual samples and requires at least 15 seconds of uninterrupted charging before clearing the session. During that check it hides estimates and never credits positive current. A low-voltage advisory takes priority. An interrupted reading immediately invalidates the initial sample window and the rolling load. Missing time is excluded. A single gap over 15 seconds or a total over 30 seconds ends the session.

The monitor writes an optional checkpoint alongside the existing atomic snapshot in RAM. It records only the discharge total, last good monotonic time and skipped duration. A checksum detects accidental corruption. The identity binds the format version, Linux boot, hardware profile and effective preferences including their revision. The public API excludes these internal fields. The local service account remains trusted.

The systemd unit retains its runtime directory across service restarts. A fresh matching checkpoint can resume counting at low confidence below 4 V. Reboot, ordinary stop, mismatched settings or excessive gaps trigger automatic estimation. The monitor never restores a pending confirmation, charge timer or runtime forecast. A bounded five-minute load window restarts empty. Transition events go to the service journal with UTC timestamps. See the [commissioning guide](../power/COMMISSIONING.md) for installation and verification.

## Station instruments

The existing collector samples Linux counters without starting a second polling loop. CPU usage uses changes in the first eight aggregate CPU counters with idle and I/O wait excluded from busy time. Memory uses MemAvailable relative to MemTotal. Disk usage uses occupied blocks relative to total capacity. Temperature uses a 0–100 °C visual scale. Missing samples remain unknown.

The console and local display consume the same snapshot. Network management stays local to the existing recovery helper. A failed network observation clears the outage timer. Recovery details in the console exclude credentials. The browser offers no network switch or radio control.

During interactive activation the installer checks console health twice alongside service and listener checks. If activation fails, it checks the restored console before clearing the pending record. Interrupted boot recovery remains independent of the console.

## Appliance management and diagnostics

The console uses fixed same-origin POST operations on a trusted LAN. The socket worker owns host changes and the journal reader. Wi-Fi trials retain a previous profile until confirmation. Appliance updates review a specific revision and require local installation for infrastructure changes. The installer verifies the upstream stable ARM64 asset against its release digest.

The support collector accepts no paths, unit names or commands from the browser. It builds a ZIP in memory under a non-blocking lock. The snapshot is projected onto diagnostic fields. Journal text becomes fixed signals with timestamps, selected error types and source locations. Missing sources are recorded separately. There is no upload or archive directory. Treat operating frequency, device details and event times as private.

## Hardware feedback

The Station hardware check uses the console account and a single in-memory report lock. An accepted same-origin request carries one fixed observation label. The report combines the current filtered status and passive Linux inventory. It never calls the root worker. The standalone command uses the same projection, reading a local status file if fresh and retaining multiple observations only in memory until writing a new private ZIP. An unknown model can still be described through USB product IDs and interface counts. No radio-control commands, bus scans, submission service or stored profile changes are involved. See [the privacy and contributor instructions](../../SUPPORT.md).

UPS selection and capabilities are provided by power_settings, with measurements exclusively from commissioned power.py. The autonomous/external profiles bypass the sensor snapshot. Pi firmware flags are separate in system.power_health. See [X306 requirements and qualification](../power/X306-V1.3.md).
