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

The Power view shows voltage and signed power trends for up to 15 minutes. Each point averages a window of about 15 seconds, followed by the latest reading. Minima and maxima describe the plotted points. The display header shows measured bus voltage with a direction marker (+ charging, − discharging). A percentage prefixed with ~ is an estimate. Unavailable UPS data shows UPS ?. Headless configurations without UPS omit the indicator.

## Browser power preferences

After updating, install `systemd/qft8-power.service.d/management.conf` under `/etc/systemd/system/qft8-power.service.d/`, reload systemd and restart the existing UPS service. The Power view can select the locally commissioned monitor or pause sampling, select a verified shunt or leave it unknown, record nominal battery capacity, set a 2–8 second sampling interval and optionally set an advisory threshold between 3200 and 3800 mV. Three consecutive discharging samples at or below that threshold show an advisory only. An invalid, missing or non-discharging sample clears the consecutive count. No threshold is enabled by default. Verify the threshold against the battery manufacturer's specification. The monitor acknowledges preference revisions in its snapshot. Capacity supplies the starting value for discharge estimates. No GPIO, I2C bus/address, charging, cutoff or shutdown actions are exposed. Removing the management drop-in and restarting the UPS service restores local profile settings. Pause stops reads, not power delivery. Existing local hardware commissioning remains necessary.


## Estimate charge and runtime

On an existing managed installation, update with the station idle, TX disabled and operating clients disconnected. Run the following from the checkout. The installer refreshes the console. The two optional services need a restart to load the new code. Omit the display restart on a headless installation.

```bash
git pull --ff-only
./install.sh
sudo systemctl restart qft8-power.service
sudo systemctl restart qft8-display.service
```

1. Open **Power**. Enable the [console preferences](../architecture/SETTINGS.md) and the managed UPS drop-in above if needed. Check the resistor on your board before setting the shunt. Enter capacity in mAh, for example 1000 for a 1000 mAh cell. Apply preferences and wait for monitor acknowledgement.
2. Independently confirm that the battery is full. Choose **Start from full** and confirm. The control appears only with a configured current scale and capacity, a 4.00–4.25 V reading, no active charging and no advisory. The voltage range is a check on the starting point. It cannot establish full charge.
3. Check that the estimate starts at 100%. With the appliance running on battery, allow at least 30 seconds of continuous discharge for a runtime estimate. Compare the console with the local Power page. The header uses ~ for an estimate.
4. To refine capacity, use **Charge used** from a representative full session ending at your normal stopping point. Enter that measured usable capacity for a future session under similar load. Avoid running the battery down to cutoff. Restore the previous preference if needed.

The monitor sums discharge current over elapsed time. Estimated percentage uses the remaining fraction of configured capacity. Runtime divides the remaining mAh by the time-weighted average draw over approximately the last minute. Near-zero readings pause the counter and clear the rolling load. A new discharge needs another 30 seconds. Estimates have low confidence because of load changes, battery condition and sampling limits. Zero means the configured budget is spent. The battery may stop supplying power sooner or later.

Charging, a low-voltage advisory, a missed measurement beyond the allowed gap, a read failure, a monitor restart or changed UPS preferences clear the estimate. Start again only with a confirmed full battery. An expired confirmation can be retried after the next live reading. History is local to the current monitor session and resets on faults, long gaps and settings changes. The advisory still requires three consecutive low discharging readings. Shutdown remains manual.
