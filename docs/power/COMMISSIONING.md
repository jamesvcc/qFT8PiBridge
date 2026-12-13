# UPS measurement commissioning

The first optional power backend targets the Waveshare UPS HAT (C) with an INA219, single-cell 3.7 V lithium battery. See the [manufacturer documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)) for battery compatibility, polarity and the current direction convention. The Pi must be powered safely through the HAT as directed by its manufacturer.

From the repository checkout, with I2C enabled and python3-smbus installed, use:

```bash
PYTHONPATH=src python3 -m qft8_appliance.power --backend waveshare-c --bus 1 --address 0x43 --samples 5
```

The command reads only the selected INA219 registers; it does not configure the sensor or its calibration register. It requires the sensor already to be in continuous measurement mode. Bus voltage is the INA219 bus-node reading; it is not independently verified battery-terminal voltage. Current is derived from signed shunt voltage and an explicitly confirmed resistor. The manufacturer's FAQ specifies 0.1 ohm but the HAT (C) schematic lists R9 as 0.01 ohm. Leave calibration unknown until the actual board is identified. Without an explicit shunt value, current and power are null; direction uses a conservative raw shunt threshold of 2 mV. Signed battery power is an approximation using bus voltage. Positive current indicates charging, negative indicates discharge, and within 20 mA of zero the direction is reported as near_zero. Near-zero current cannot establish external power or a fully charged battery. If conversion, range or access checks fail, no valid reading is emitted.

Start with the charger attached. If the battery is known to be charged, keep the radio disconnected, disable TX, and briefly unplug only the HAT charger input. Repeat the measurement and reconnect the charger promptly. Never disconnect the battery or turn off the UPS output during this test. Do not test by deliberately draining to cutoff.

Battery percentage, runtime, external supply detection and automatic shutdown are deliberately unavailable at this stage. Capacity, cell characteristics and charging/discharging measurements must be established before estimation or protection policy is enabled. The probe does not install a service.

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

The console Power view separates raw and derived measurements, unknown capacity/runtime and disabled shutdown protection. The display header shows a signed direction marker followed by positive measured bus voltage (+ charging, - discharging); it is not a state-of-charge gauge. Unavailable UPS data shows UPS ?. Headless configurations without UPS omit the indicator.

## Browser power preferences

After updating, install `systemd/qft8-power.service.d/management.conf` under `/etc/systemd/system/qft8-power.service.d/`, reload systemd and restart the existing UPS service. The Power view can select the locally commissioned monitor or pause sampling, select a verified shunt or leave it unknown, record nominal battery capacity, set a 2–8 second sampling interval and optionally set an advisory threshold between 3200 and 3800 mV. Three consecutive discharging samples at or below that threshold show an advisory only. An invalid, missing or non-discharging sample clears the consecutive count. No threshold is enabled by default. Verify the threshold against the battery manufacturer's specification. The monitor acknowledges preference revisions in its snapshot. Capacity is metadata, not remaining charge. No GPIO, I2C bus/address, charging, cutoff or shutdown actions are exposed. Removing the management drop-in and restarting the UPS service restores local profile settings. Pause stops reads, not power delivery. Existing local hardware commissioning remains necessary.
