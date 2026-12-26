# Radio Face · Beta bench notes

Open **Settings → Display · Radio Face**. Select a number or tap the layout. The preview uses sample values even in Standby. Apply changes saves the layout. Use **Station → Support** for the physical test and support bundle. Check the panel by eye.

![Operating example](../manual/radio-face.png)
Radio Face stays visible with a radio, a qFT8 client or both. Standby means neither is detected. USB detected means a serial interface is present. An unrelated USB serial adaptor can also trigger it. Port open means qFT8 has opened a serial port. Neither confirms CAT. A sound card alone does not count. With no client, the display drops the previous dial, CAT and audio level readings.

![Radio only](../manual/radio-only.png)

![Client only](../manual/client-only.png)

![Standby example](../manual/standby.png)
![Shutdown request example](../manual/shutdown.png)

All three illustrations use synthetic data. The white canvas uses local DejaVu Sans Bold with tabular mono for the dial and identity. Stroke icons and a one-pixel divider adapt the G5JCC visual hierarchy to one-bit output. No colour represents a measurement.

| Area | Pixels from top | Default |
|---|---|---|
| Fixed | 0–24 | Product, connection or reported TX |
| 1 (A) | 25–39 | Client count and encryption |
| 2 (B) | 40–61 | Last sampled input level in dBFS |
| 3 (C) | 62–81 | Operating mode and dial |
| 4–6 (D–F) | 87–121 | Wi-Fi, Pi clock and TX |

For portable use try estimated Pi runtime in 1 and battery charge in 4. For a desk station try radio model in 1 and UTC in 4. A dash means unavailable. High audio by itself cannot confirm clipping. No audio peak, client platform, separate station call, locator or TX permission is inferred. See [operator instructions](../manual/index.html#screens).

## Data and recovery

The collector supplies a snapshot valid for 12 seconds. The panel process polls independently, prioritising authorised shutdown, maintenance, low battery, faults and connection uncertainty over normal operation. A healthy listening bridge reports client count. Conflicting transport evidence prevents standby. The exact client-closed fault can count as disconnection only with zero sessions and peers and explicit unkeyed status. Leaving either active layout for Standby requires two distinct reports with no serial candidates, a closed port, zero clients and peers and explicit unkeyed status. A browser does not count. The client owns session expiry. A half-open connection that upstream still reports as active can outlast a network loss.

The worker writes a 60-second monotonic shutdown hint after quiescing. The panel checks it on termination. A stop or reboot alone cannot establish completed shutdown. SPI may already be unavailable or a guard may prevent the final image. Never unplug based on the display. A previous image may persist during startup.

Version 2 defaults in paper.json are shown below without the outer revision, test and values fields.

```json
{"version":2,"flip":false,"interval":15,"slots":{"A":"client","B":"meter","C":"dial","D":"wifi","E":"clock","F":"armed"}}
```

Old records convert in memory. The first save or test preserves the original as paper.legacy in /var/lib/qft8-display-preferences. Each write backs up the previous record as paper.previous. Only the face record changes. For rollback isolate RF, disconnect clients, stop the display and console services, restore the matching software and copy paper.legacy over paper.json preserving ownership and mode 0600. Start the services and verify both settings and output. If in doubt boot the untouched card. The new standby identity is visible to anyone near the screen.

## Panel contract

The [Waveshare guide](https://www.waveshare.com/wiki/2.13inch_e-Paper_HAT) and [V4 reference](https://github.com/waveshareteam/e-Paper/blob/master/RaspberryPi_JetsonNano/python/lib/waveshare_epd/epd2in13_V4.py) inform the V4 policy. Verify the black-and-white V4 before connecting. The product does not detect the revision electrically.

The packed frame has 250 rows of 16 bytes, including six padding bits per row. Compare with the last acknowledged frame before writing. Unchanged pictures cause no panel access for refresh. A base writes both RAM planes (8,000 payload bytes). A partial waveform transfers one whole plane (4,000 bytes). Region writes and electrical isolation of unchanged pixels remain unverified. No custom waveform is loaded.

The [V4 specification, section on refresh methods](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf#page=9) recommends a full image after five partials. Sleep at that bound and use a full waveform on the next changed frame. Other reasons to sleep include non-operating writes, 45 seconds idle and intervals longer than 45 seconds. Allow at least five seconds from write completion, or from service start without a valid same-boot marker. Use monotonic time for protection. Faults invalidate the baseline and delay retry for 180 seconds. These timings require hardware qualification. More frequent full writes can increase energy use and flashing.

The optional display_output.face fields reason, next_check (Unix seconds) and error_kind describe the latest decision, projected check and last exception class. No exception text is exported. A check may skip identical pixels. Radio, client, identity, shared dial and mode events can advance the next opportunity. Standby still requires two independent disconnect samples after operation. Monitor clock synchronisation when comparing timestamps.

On a spare V4 log at least 13 changing frames at 15 s. Expect full frames at indices 0, 6 and 12 if continuously awake. Verify unchanged slots, wake after 45 s idle, restart, rapid reconnect and both orientations. Record current, ghosting, controller temperature and BUSY failures before promotion. Restore the previous release on excessive ghosting, heat or unexpected bus activity.

## Extending the library

Add an Item in src/qft8_appliance/complications.py with stable ID, label, group, slot letters, explanation and a pure Snapshot formatter. Supply a representative DEMO value, compact CAPTIONS label and capability guard where needed. Unknown values use a dash. Do not add device readers. Keep formatting within the fixed area and add negative, missing, zero and extreme-value tests. Regenerate captures and all editions. For a new visual instrument extend paper.render and the pixel matrix. Keep GPIO out of the registry.

## Performance evidence and qualification

On the development host, 10 warm-ups and 300 serial renders plus packing per process gave the following results with synthetic telemetry. The baseline used the prior Field renderer with a fixed timestamp. The figures include Python and Pillow. They do not predict Pi power or timing.

| Workload | Mean wall ms | Mean CPU ms | Peak RSS KiB |
|---|---:|---:|---:|
| Prior Field | 7.76 | 7.75 | 22616 |
| Operating | 2.26 | 2.23 | 19452 |
| Standby render | 0.79 | 0.77 | 18812 |

1. Use a spare backed-up Trixie ARM64 card. Keep RF physically inhibited. Record revision, Pi, OS, panel marking, wiring, ambient temperature, UPS, radio, cable and client versions. Follow [commissioning](../manual/index.html#screens). The driver permits Zero 2 W only. Use Pi 5 for headless previews and regression testing until its GPIO mapping is separately qualified.
2. Record headless and previous-version baselines. For each run warm up ten minutes. Log CPU, RSS, writes, temperature, throttling, audio underruns and client timing for 30 minutes each in standby and receive-only operation. Repeat on home Wi-Fi and protected hotspot, with and without the commissioned UPS C. Measure input power independently.
3. Test both orientations and every interval. Compare the retained image with the preview. Record BUSY widths and SPI bytes with a logic analyser. Check full and partial counts and wake events in diagnostics. Leave an unchanged image for 30 minutes and confirm no refresh. Exercise changing readings for 24 hours. Record residual images and daylight legibility before and after cleaning.
4. Connect a radio alone, add a client, remove the radio, then disconnect the client. Repeat in reverse order. Exercise manual closure, lost Wi-Fi, two clients, stale API, reconnect, service restart and approved shutdown. Check for misleading messages. Confirm standby has no recurring clock. Verify recovery after a simulated BUSY timeout on an isolated bench. Check that boot replaces stale content when eligible.
5. Verify clean install, legacy conversion, rollback and recovery on spare media. Stop on audio loss, unexpected keying, overheating, or panel errors. Save the results with the hardware record. No physical result has been established here.

## Pixel references

The [reference sheet](radio-face-reference.png) contains four columns of actual one-bit output. The first row shows default, portable, desk and rotated configurations. The next four rows exercise states, all areas off, long identities, missing data, weak signal and audio and TX boundaries. Subsequent rows show each selectable complication in each compatible position in registry order. To regenerate from the repository root after reviewing an intentional change, run the following with Pillow and DejaVu installed.

```sh
PYTHONPATH=tests python3 -c 'from test_paper import reference_sheet; reference_sheet().save("docs/display/radio-face-reference.png")'
python3 -m unittest discover -s tests -p test_paper.py
```

## RF instrumentation (3.51 review)

Field arrangement: choose radio model in 1, dial in 2 or 3 as supported, Last TX power and Last TX SWR in 4 and 5 and battery in 6. Alternatively use TX RF output and TX SWR for TX-only samples. These are configurable placements within the existing fixed layout, not an additional layout format. Last TX values expire after 120 s and clear when radio/session/dial changes. Radio supply fields are unavailable through the reviewed API; use appliance battery readings only when labelled as such. See the [capability register](../architecture/RADIO_TELEMETRY.md).

For X306 V1.3 the picker marks Pi battery readings incompatible. Stored incompatible areas render Off without rewriting the layout; choose other readings or switch back to compatible commissioned hardware. See [autonomous UPS](../power/X306-V1.3.md).
