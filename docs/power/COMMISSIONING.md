# UPS measurement commissioning

The first optional power backend targets the Waveshare UPS HAT (C) with an INA219, single-cell 3.7 V lithium battery. See the [manufacturer documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)) for battery compatibility, polarity and the current direction convention. The Pi must be powered safely through the HAT as directed by its manufacturer.

From the repository checkout, with I2C enabled and python3-smbus installed, use:

```bash
PYTHONPATH=src python3 -m qft8_appliance.power --backend waveshare-c --bus 1 --address 0x43 --samples 5
```

The command reads only the selected INA219 registers; it does not configure the sensor or its calibration register. It requires the sensor already to be in continuous measurement mode. Bus voltage is the INA219 bus-node reading; it is not independently verified battery-terminal voltage. Current is derived from signed shunt voltage and an explicitly confirmed resistor. The manufacturer's FAQ specifies 0.1 ohm but the HAT (C) schematic lists R9 as 0.01 ohm. Leave calibration unknown until the actual board is identified. Without an explicit shunt value, current and power are null; direction uses a conservative raw shunt threshold of 2 mV. Signed battery power is an approximation using bus voltage. Positive current indicates charging, negative indicates discharge, and within 20 mA of zero the direction is reported as near_zero. Near-zero current cannot establish external power or a fully charged battery. If conversion, range or access checks fail, no valid reading is emitted.

Start with the charger attached. If the battery is known to be charged, keep the radio disconnected, disable TX, and briefly unplug only the HAT charger input. Repeat the measurement and reconnect the charger promptly. Never disconnect the battery or turn off the UPS output during this test. Do not test by deliberately draining to cutoff.

The standalone probe reports individual readings. The optional monitor below tracks discharge over time. External supply detection and automatic shutdown are unavailable.

## Optional live power monitoring

After successful probe testing, install the optional service separately. Update the application with the usual idle-station installer, then:

```bash
sudo install -d -m 0755 /etc/qft8-power
sudo install -m 0644 docs/power/profile.example.json /etc/qft8-power/profile.json
sudo install -m 0644 systemd/qft8-power.service /etc/systemd/system/qft8-power.service
sudo systemctl daemon-reload
sudo systemctl enable --now qft8-power.service
sudo systemctl restart qft8-display.service
```

The service publishes samples every three seconds. The console and display read the same snapshot; stale readings expire after twelve seconds. The default example leaves current and power unavailable until the actual shunt is confirmed. Set shunt_ohms only after verifying the hardware (0.01 or 0.1); restart only qft8-power.service. The power page is included when the monitor is configured, and omitted on installations without a UPS profile. Stop and disable the service if necessary; no radio operation or shutdown is controlled. Avoid running the manual probe concurrently with the monitor.

The Power view shows voltage and signed power trends for 15 minutes or four hours. The graphs average about 15 seconds or two minutes per point, respectively, and end with the latest reading. The longer range becomes available after its first complete window. Breaks indicate interruptions. Brief changes can disappear in averages. Minima and maxima describe the plotted points. The display header shows a battery icon on other pages. A bolt means charging, a question mark means the level is unknown and an exclamation mark signals low voltage. Open **Measurements** for the readings.

## Browser power preferences

After updating, install `systemd/qft8-power.service.d/management.conf` under `/etc/systemd/system/qft8-power.service.d/`, reload systemd and restart the existing UPS service. The Power view can select the locally commissioned monitor or pause sampling, select a verified shunt or leave it unknown, record nominal battery capacity, set a 2–8 second sampling interval and optionally set an advisory threshold between 3200 and 3800 mV. Three consecutive discharging samples at or below that threshold show an advisory only. An invalid, missing or non-discharging sample clears the consecutive count. No threshold is enabled by default. Verify the threshold against the battery manufacturer's specification. The monitor acknowledges preference revisions in its snapshot. Capacity supplies the starting value for discharge estimates. No GPIO, I2C bus/address, charging, cutoff or shutdown actions are exposed. Removing the management drop-in and restarting the UPS service restores local profile settings. Pause stops reads, not power delivery. Existing local hardware commissioning remains necessary.


## Estimate charge and runtime

On an existing managed installation, update with the station idle, TX disabled and operating clients disconnected. Run the following from the checkout. The installer refreshes the console. Update the optional unit below to retain the runtime directory on restart. Keep the existing hardware profile and management drop-in. If you customised the unit, merge the RuntimeDirectoryPreserve setting into it before reloading. Omit the display restart on a headless installation. An older monitor has no checkpoint to restore.

```bash
git pull --ff-only
./install.sh
sudo install -m 0644 systemd/qft8-power.service /etc/systemd/system/qft8-power.service
sudo systemctl daemon-reload
sudo systemctl restart qft8-power.service
sudo systemctl restart qft8-display.service
```

1. Open **Power**. Enable the [console preferences](../architecture/SETTINGS.md) and the managed UPS drop-in above if needed. Check the resistor on your board before setting the shunt. Enter capacity in mAh, for example 1000 for a 1000 mAh cell. Apply preferences and wait for monitor acknowledgement.
2. Independently confirm that the battery is full. Choose **Start from full** and confirm. The button stays visible at the top of **Power**. The message below it explains what to do when it is disabled. It becomes available when the console can write preferences, the monitor has acknowledged them and a fresh sample allows a new session. This requires a configured shunt and capacity, a 4.00–4.25 V reading, no active estimate, no charging and no advisory. The voltage range is a check on the starting point. It cannot establish full charge.
3. Check that the estimate starts at 100%. With the appliance running on battery, allow at least 30 seconds of continuous discharge for a runtime estimate. Compare the console with the local Power page. The header uses ~ for an estimate.
4. To refine capacity, use **Charge used** from a representative full session ending at your normal stopping point. Enter that measured usable capacity for a future session under similar load. Avoid running the battery down to cutoff. Restore the previous preference if needed.

The monitor integrates discharge current over elapsed time. Runtime divides remaining mAh by the time-weighted draw over roughly the last minute. Near-zero current pauses counting. After any interruption allow at least 30 seconds of continuous discharge for a new forecast. Zero means the configured budget is spent. Actual battery life depends on load, ageing and usable capacity. Shutdown remains manual.

## Understand interruptions

- During a positive reading the direction changes immediately and the forecast pauses. Charging for at least 15 consecutive seconds clears the session. Shorter pulses never increase the remaining capacity.
- A failed read hides live values. Failed reads and intervals longer than 1.5 times the configured sample period break the graph. The monitor excludes the entire time between valid samples, so remaining capacity can be overstated. One gap over 15 seconds or cumulative gaps over 30 seconds clear the estimate.
- A low-voltage advisory, lost calibration, changed preferences or a clock discontinuity invalidate tracking. Three consecutive low discharging readings are still required for an advisory.
- A short service restart on the same boot can recover the counter with matching hardware and preferences. It counts as a gap. The graph starts again. A reboot or a separate stop and start requires a fresh confirmation.
- Load confidence starts low. A continuous 45-second window within 25% of its mean can reach medium. A 60-second window within 10% can reach high. Gaps, restarts or a charging pulse cap confidence at low for the session. This rating cannot verify the battery capacity. A missing estimate has no confidence rating.

In **Power**, check **Session events** for the last reset, interruption and excluded time. Timestamps use the Pi’s clock and appear in the browser’s local time zone. For earlier events, run `journalctl -u qft8-power.service -b --no-pager`. The monitor logs transitions, so it does not print each sample.

To test recovery with a confirmed session and a stable power source, note **Charge used** and run `sudo systemctl restart qft8-power.service`. If the next valid reading arrives within the gap limits, **Charge used** should resume near its previous value. Check for the restart event and wait for a fresh forecast. If the estimate was cleared, wait for independently verified full charge before starting again. Do not drain the battery to cutoff.

## Save a discharge run

Choose **Start from full** when you have confirmed a full charge. The Pi records one row per sample with the browser closed or open. Choose **Discharge report · CSV** during the run or after reconnecting power. Download before another confirmed start, a service stop or a reboot. A short monitor restart can continue the same file.

The report uses up to 4 MiB in the volatile runtime directory. Recording stops at the limit. The console serves the file at `/api/power/discharge.csv` on the same trusted network as status. Use elapsed seconds for duration and UTC for comparison with logs. Negative current indicates discharge. Blank fields mean unavailable. Check events and cumulative unmeasured seconds before interpreting totals. A resumed run may include earlier consumption in its first row.

See [field tests](QUALIFICATION.md) for the comparison procedure.
