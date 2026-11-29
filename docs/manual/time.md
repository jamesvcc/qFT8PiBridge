# Time synchronisation

FT8 uses repeating 15-second transmission slots. Accurate UTC is important to successful operation. A Pi without an RTC may have an uncertain clock after complete power loss; a working network connection alone does not prove correct time.

The qFT8 client may maintain its own timing correction. Correcting the Pi system clock is not the same as correcting the client application's operating clock. Verify both before transmitting.

## Choose a time source

| Source | Internet required? | What it establishes |
|---|---|---|
| Internet NTP | Yes | OS time synchronisation when time servers are reachable |
| Connected browser | No | Pi time relative to that device's clock |
| qFT8 received-message correction | No | Manual transfer of an app-derived phase correction relative to the same device |
| Optional DS3231 | No during retention | Local hardware time retained if previously set and working |

Use NTP when available. In the field, a trusted phone/tablet/computer is a practical reference. RF timing cannot determine absolute UTC on its own.

!!! warning "Stop transmitting before adjusting time"
    A clock step can interrupt FT8 timing, log timestamps and system jobs. Finish the QSO, disable TX and ensure no maintenance is active before proceeding.

## Internet NTP

1. Connect the Pi to home Wi-Fi with Internet connectivity.
2. Open **Time & sync** and select **Request Internet NTP**.
3. Confirm TX is off. Wait for OS synchronisation; the request does not imply instant convergence.
4. Check time confidence and compare with an independent reliable reference.

From SSH, if required:

```bash
timedatectl status
timedatectl show -p NTPSynchronized
```

The broker enables the configured OS NTP service and restarts systemd-timesyncd if active. NTP may later supersede a manual adjustment.

## Browser synchronisation

1. Verify the client device's date, time and UTC accuracy using a trusted source.
2. Connect the browser to the appliance.
3. Select **Measure clock difference**. This measures without changing anything.
4. Review the offset and delay. **Pi minus device** is positive if the Pi clock is ahead.
5. Select **Synchronise from this device**, confirm TX is off and let the measurement and correction complete.
6. Review the measured residual and repeat the read-only comparison if needed.

The console sends ten timestamp exchanges, retains at least three valid samples, uses the lowest measured round-trip delay and rejects samples over 250 ms. It compensates approximately for half the round-trip delay and rejects expired timing measurements (older than 30 seconds). Network asymmetry and the accuracy of the device clock limit the result.

Example: an offset of +120 ms means the Pi is approximately 120 ms ahead of the browser, not necessarily ahead of UTC. A small residual after adjustment establishes agreement with the selected device, not independent UTC traceability.

The Pi UTC display after a comparison is estimated from the most recent sample and monotonic elapsed time. Measure again if it says **Measure to refresh**. Last manual correction is recorded with boot context; it is not a guarantee that the clock stayed correct after power-off.

## Emergency synchronisation using received FT8 messages

The native qFT8 application can refine its operating timing using received signals. The appliance has no documented upstream API to retrieve the correction automatically. Its portal transfers a verified offset entered by you; it does not decode the radio audio independently.

1. On the **same device** as the browser, open qFT8, select FT8 and disable TX.
2. Receive messages on an active band. Use qFT8's **Settings → Time and Location → Emergency Sync from Messages**, where available in the installed client.
3. Independently confirm the correct date, hour, minute and approximate UTC slot. Received FT8 phase cannot resolve a wrong date or a whole-slot ambiguity.
4. Determine the signed correction to the **device's own UTC** from qFT8. Confirm the sign convention using the app and its [manual](https://qft8.com/manual/). Do not enter a single station's delta-T, or assume a displayed offset is a correction without checking.
5. In **Time & sync**, enter the verified correction in milliseconds. Positive advances the Pi's clock relative to the device; negative retards it. The portal accepts −7,500 to +7,500 ms.
6. Select **Apply qFT8 correction to Pi**, confirm the warnings and verify the residual relative to the corrected reference.

If you cannot confidently establish the absolute UTC or sign, do not apply the correction. Prefer NTP or a separately verified clock.

## Hardware RTC

See [Hardware](hardware.md) for DS3231 configuration and safe initialisation. A detected RTC is not proof that its retained time or backup battery is good. A manual browser correction does not explicitly write the hardware clock. Test retention after a complete shutdown and power-off.

## Diagnose poor timing

If the browser reports fewer than three valid samples, move closer to the Pi, reduce network traffic and repeat. If offsets change unexpectedly, check for NTP corrections or a changing client clock. A clock-source label describes provenance, not a measured guarantee of accuracy. If qFT8 decodes remain inconsistent despite a good Pi clock, check the client application time settings and radio/audio path separately.
