# Management console

The local web console is available on HTTP port 8080. It is responsive and has seven tabs. Its purpose is visibility and administration of the Pi appliance, not control of an active radio QSO.

Open `http://qFT8.local:8080/` on home Wi-Fi, or `http://192.168.50.1:8080/` on the default portable hotspot. Substitute the actual hostname or IP. The **Dark mode** control changes the appearance for that browser; it does not alter the physical TFT.

Select **User manual** in the header or footer to open the locally bundled, searchable manual. It remains available in portable hotspot mode without Internet, and is updated and rolled back with appliance software. Use **Back to console** to return. See the [interface gallery](screenshots.md) for views generated using simulated data from the actual console.

## Overview

A station summary displays bridge service, radio detection, network mode, IP, battery and system health. The station-readiness and pre-flight cards combine passive checks; they are advisory.

| Indicator | Meaning | Action if unexpected |
|---|---|---|
| Live / stale | Freshness of sampled status | Check connection or dashboard service |
| Bridge running | systemd reports the upstream bridge active | Verify actual radio operation in qFT8 |
| Radio detected | One or more matching serial candidates | Inspect cable, USB inventory and radio configuration |
| NTP synchronised | OS reports NTP synchronisation | Check UTC independently if needed |
| Battery | Voltage-derived estimate when telemetry is valid | Check power and age; do not infer precise endurance |
| Readiness | Summary of process/device/time checks | Review individual conditions before operating |

The summary may still advise checking station status when using a manual offline clock correction, because OS NTP status is separate. A green indicator does not certify CAT/PTT/SWR.

## Performance

Shows current CPU utilisation, per-core load, temperature, frequency, RAM and storage use, and short rolling charts. Treat temperature and throttling in context; check firmware flags and physical cooling if performance falls. Historical chart data is sampled, not an oscilloscope trace.

## Network & power

Shows SSID, interface, IPv4, gateway, signal strength, link rate, cumulative transferred data, short throughput history and associated hotspot stations when available. Associated station count is not an identity list.

The battery panel provides voltage, signed current, estimated charge, warning, sample age, runtime estimate, discharge history and accumulated mAh. A negative current indicates discharge on the supported UPS. See [Power and battery management](power.md) for interpretation and threshold commissioning.

## Radio & system

Shows USB serial and audio inventory, advertised audio sample rates, OS/kernel/model, service status and hardware warning flags. Recent kernel storage warnings and service-warning metadata aid diagnosis; absence of warnings is not a storage integrity test. Audio and CAT are not opened by the console. The bridge owns the devices.

## Time & sync

Displays connected-device UTC, an estimated Pi UTC following measurement, Pi-minus-device offset, best network round-trip delay, valid sample count, clock source/confidence, last manual correction and hardware RTC detection. **Measure clock difference** is read-only. The other controls can step system time or request NTP. See [Time synchronisation](time.md) for the procedures.

## Maintenance

This tab contains administration, software release checks, package lists, job activity and diagnostic export. A confirmation precedes operations that may interrupt the client or radio.

| Control | Effect |
|---|---|
| Scan all updates | Refresh APT indexes and check qFT8 and appliance releases; no software installation |
| Check qFT8 | Check official upstream stable release |
| Update qFT8 | Install eligible upstream release; bridge may restart |
| Update Trixie | Conservative package upgrade, no removals |
| Update everything | Process OS, upstream qFT8 and eligible appliance updates |
| Force hotspot | Switch to portable WLAN |
| Join home Wi-Fi | Request saved infrastructure WLAN |
| Reboot appliance | Restart the Pi |
| Shut down appliance | Orderly halt; wait before removing power |
| Restart qFT8 bridge | Restart upstream process; verify radio operation afterwards |
| Restart controller | Restart display and network monitoring |
| View cached Wi-Fi networks | Display cached SSID, signal and security inventory in home mode; no active scan |
| Check appliance release | Query the installed appliance release channel |
| Install appliance release | Install an eligible verified package |
| Restore previous appliance | Roll back appliance code if a previous release exists |
| Download sanitised report | Download a reduced diagnostics JSON file |

A job accepted message is not a completion message. Observe **Job status**, the job log and **Appliance update status** (independent appliance service) before starting another operation. A browser disconnect during restart or network switching is expected. Reconnect and verify the result.

The diagnostic report excludes raw USB identifiers and network addresses from its reduced radio/network fields; it may still contain system details. Inspect it before sharing. Do not publish raw logs or configuration without redacting credentials and identifiers.

## Settings

Contains schema-driven fields for display name, radio label, battery capacity, thresholds, low-voltage shutdown, watchdog, backlight timeout and automatic qFT8 updates. Read [Configuration](configuration.md) for defaults and validation rules.

**Save settings** submits a job; check its result in Maintenance. **Export configuration** downloads the current form values as non-secret JSON. Imported values populate the form but are not applied until Save. **Reset settings** restores non-secret defaults, not Wi-Fi or bridge credentials. Backlight and watchdog changes require a controlled reboot.

!!! warning "Trusted networks only"
    No portal login or TLS is present. Anyone with network access to port 8080 may be able to initiate management operations. Do not expose it on the public Internet or an untrusted shared network. The portal's origin checks and fixed-action broker are not authentication.

Each tab now links directly to its relevant offline manual chapter. The Settings presets **Normal**, **Portable** and **Endurance** change the form's backlight timeout and automatic qFT8 update preference, but do not apply settings until Save. The latter two disable automatic upstream update requests and use 60- or 20-second backlight timeouts; reboot to apply the timeout. Battery savings have not been measured. Radio timing, audio and network operation are not deliberately throttled.

## Advanced settings and audio recovery

Use the ordinary trusted-network HTTP console to access advanced installation settings and the explicit audio recovery button; see [Configuration reference](configuration.md). Disable TX and disconnect all clients first. Recovery restarts the bridge and user audio services; it does not reset the USB bus or automatically interrupt an active station. The normal LAN console is unchanged.

The Radio & system tab also displays audio utility availability and bounded bridge counters. Settings contains a persistent operator commissioning checklist; it does not automatically certify receive, CAT, TX or SWR.

Bridge and hotspot passwords are write-only replacements; leave blank to preserve them. HTTP does not encrypt changes in transit. Do not use the console on untrusted networks.

Save commissioning records on the appliance with timestamp, preferred radio and software versions. New WPA personal profiles are saved without switching the current network.
