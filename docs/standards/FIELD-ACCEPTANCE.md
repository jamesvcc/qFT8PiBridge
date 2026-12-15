# Field acceptance and Golden Path

All sessions are **unrun on this revision**. Record actual outcomes separately for each combination. Never use an operating station or the only copy of a card for fault trials.

## Run record

Create a private record per run. Include session and step, UTC start and finish, tested commit and tree digest, installer source, OS and kernel, board and RAM, radio and firmware, interface, cable and port, audio device, power supply, battery age and load, display driver, client version, browser and network type. Record expected and observed behaviour, timings, deviations, pass or fail, recovery outcome, operator and reviewer. Attach redacted screenshots, service states, timing samples and a reviewed support ZIP. Exclude credentials, QR codes, exact location, callsigns, contact details and raw journals from published evidence.

Use a cloned card and a verified recovery image. Keep local console access independent of the Wi-Fi being tested. Physically inhibit RF, disable client TX and automatic operation and disconnect operating clients before maintenance. Stop on unexpected keying, device contention, lost recovery access, unstable power or contradictory evidence. Disconnect the test setup and restore the known working card before checking receive again. Do not interrupt a live transmission, package write or real station supply to simulate a failure.

## G · One continuous first-use journey

Use a new operator, the reference field setup in A, an empty card, home Wi-Fi and a phone with a downloaded manual. Record every hesitation, workaround, missing instruction and request for help. Keep one run ID through all steps. An assisted step needs a fresh independent repeat.

1. Find the repository from the project page. Explain which device runs the bridge and which runs the client. Compare the equipment against the preparation chapter. Identify the trusted LAN restriction and backup route before installing.
2. Prepare the documented 64-bit OS. Follow Install and verify from a clean checkout. Choose unique credentials without recording them. Verify the service-owned listener with ./install.sh --verify and open Overview. Fail on any undocumented dependency or generated password.
3. Set identity and saved Wi-Fi in Settings. Reconnect from a second device. Select the radio through the qFT8 client. Observe receive only, compare model, audio and frequency with Radio, then disconnect. The console must never offer operating controls.
4. Record the first FT8 contact only from a separately authorised, owner-operated client session. This is outside maintenance testing. Record success and elapsed time without contact data. If absent, mark the journey incomplete. Resume tests only after restoring physical TX inhibition and closing clients.
5. Leave home coverage on the isolated test network. Join the recovery hotspot, open the book without Internet, read battery and clock state and compare the local display. Return to home Wi-Fi and confirm the trial. Repeat once without confirming and verify return to the prior profile.
6. Perform the reviewed maintenance exercise in C. Introduce a missing status reading, identify the reason on Update, collect a ZIP and recover locally. Find the relevant answer in the offline book and repeat the receive comparison.
7. Pass only with a complete continuous record, no unexplained loss of access, no unsafe action, correct state changes and no specialist intervention beyond the manual. Log each blocker against the step and repeat from a fresh card after correction.

## A · Portable reference

Use a Zero 2 W with QMX, then QMX+, known data cable, Waveshare C 1000 mAh, ST7789 and buttons. Repeat with no display, no UPS and with the profile disabled. Record SPI orientation, offsets, brightness and button mapping. Check one page change per press, reversed rotation, wake and restart. Compare the screen with Overview during receive and after closing the client. An absent device must leave console access intact and no stale values.

With a separately verified meter compare sign under external power, idle and battery load. Follow [power qualification](../power/QUALIFICATION.md) through normal charge, discharge, a monitor restart and a missing sample. Retain timestamped voltage, current, estimate and reference readings. Stop before the equipment limit. Restore external power and use a controlled shutdown if necessary. Missing estimates must be honest. Capacity and runtime accuracy remain open until measured against agreed tolerances.

## B · Desktop and interface variants

Use Pi 5, native HDMI and IC-7300 MKII with a known USB data cable. Repeat separately with QDX, G90 plus DE-19 and any proposed alternative. Verify serial enumeration, capture and playback devices, PipeWire routing, qFT8 stream open and client reporting in that order. Record each layer before and after a cold boot without the interface. Reattach with the station idle and check recovery. No second process may open the serial port or audio stream for these observations. Fail on phantom devices, a null sink reported as usable, or stale radio data. Restore the original cable and restart only after verifying idle.

For A and B use the same workload before and after. Warm up five minutes, then sample once a minute for 30 minutes per headless, display, visible and hidden browser condition. Follow [performance](PERFORMANCE.md). Record extrema, missed slots and recovery time. No unexplained drift, audio loss or thermal event is acceptable. Numerical budgets still require owner agreement.

## C · Maintenance, access and recovery

Use a spare Pi and cloned media with the radio physically disconnected, independent access and two clients. Verify a private address and mDNS work. Confirm a guest device cannot reach the console under the site's network isolation rules. Check duplicate headers and foreign hosts only in the isolated HTTP fixture. A routed private peer is still trusted by the appliance.

1. Keep a receive client connected. Review all three offers and confirm installation stays disabled. Disconnect, wait for healthy idle status, then reconnect during review. Verify refusal and unchanged versions. Compare the status reason with the support record.
2. Test an abandoned network trial, unavailable access point, invalid saved credential and return to home Wi-Fi. Allow the full 120-second confirmation interval plus reconnection time. Record which profile returned. If access fails, use the independent console and the manual recovery procedure.
3. Use known test releases. Verify a successful upgrade, failed health check, changed offer, expired offer and rollback. Save both selected versions before and after. In a disposable image simulate interruption before either link, between links and after both by seeding the pending record and links offline. Boot twice. Both components must return to the recorded pair without further change. A missing target must leave the record for repair. Repeat a first-install interruption and verify the documented local repair. These simulations do not qualify abrupt electrical power loss.
4. Review the support archive locally for missing layers and private data. Restore the reference image on any partial recovery. Record OS repair separately. Actual power-loss trials require an owner-approved sacrificial bench procedure.

## D · Reader and accessibility

Use a phone in sunlight, desktop keyboard, VoiceOver and Apple Books. Visit every tab and the blocked update example in both colour schemes. Verify focus order, disabled reasons, enlarged text, motion preferences and screen-reader names. Follow each numbered key to its control. With networking off open all chapters, search and navigate back. Check both paper sizes at actual size, including the longest figures, page turns, contents and release history. Fail on missing assets, clipping, inaccessible controls or instructions requiring colour alone. Retain the failing chapter, page, browser and capture. Revert to the previous verified edition for field use.

## Capturing a contributor baseline

Use [Hardware check](../manual/index.html#hardware-check) at the start of each session and when the symptom appears. To collect 31 observations with a minute between them, run the following on the Pi from the checkout.

```sh
python3 src/qft8_appliance/qualification.py --case inventory --samples 31 --interval 60 --output baseline.zip
```

Keep the report with the private run record. Compare elapsed times, USB IDs, audio nodes, CPU, memory, temperature and clock status. Check missing observations explicitly. The console provides a single sample. The recorder cannot measure RF, audio quality, battery capacity or service recovery by itself. Verify those independently. Unknown hardware can be reported without installing a driver. Review the two files and send them privately only if you choose.
