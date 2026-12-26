# UPS measurement commissioning

The first optional power backend targets the Waveshare UPS HAT (C) with an INA219, single-cell 3.7 V lithium battery. See the [manufacturer documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)) for battery compatibility, polarity and the current direction convention. The Pi must be powered safely through the HAT as directed by its manufacturer.

From the repository checkout, with I2C enabled and python3-smbus installed, use:

```bash
PYTHONPATH=src python3 -m qft8_appliance.power --backend waveshare-c --bus 1 --address 0x43 --samples 5
```

The command reads only the selected INA219 registers; it does not configure the sensor or its calibration register. It requires the sensor already to be in continuous measurement mode. Bus voltage is the INA219 bus-node reading; it is not independently verified battery-terminal voltage. Current is derived from signed shunt voltage and an explicitly confirmed resistor. The manufacturer's FAQ specifies 0.1 ohm but the HAT (C) schematic lists R9 as 0.01 ohm. Leave calibration unknown until the actual board is identified. Without an explicit shunt value, current and power are null; direction uses a conservative raw shunt threshold of 2 mV. Signed battery power is an approximation using bus voltage. Positive current indicates charging, negative indicates discharge, and within 20 mA of zero the direction is reported as near_zero. Near-zero current cannot establish external power or a fully charged battery. If conversion, range or access checks fail, no valid reading is emitted.

Start with the charger attached. If the battery is known to be charged, keep the radio disconnected, disable TX, and briefly unplug only the HAT charger input. Repeat the measurement and reconnect the charger promptly. Never disconnect the battery or turn off the UPS output during this test. Do not test by deliberately draining to cutoff.

The standalone probe reports individual readings. The optional monitor below tracks discharge over time. External supply detection and automatic shutdown are unavailable.

## Automatic estimate

Select the R010 preset during installation for the Waveshare C. See [Power and battery life](../manual/index.html#power). The 1,000 mAh preset uses a load-corrected voltage estimate and integrates discharge between samples. No manual full reference is needed.

## Understand interruptions

- During a positive reading the direction changes immediately and the forecast pauses. Charging for at least 15 consecutive seconds clears the session. Shorter pulses never increase the remaining capacity.
- A failed read hides live values. Failed reads and intervals longer than 1.5 times the configured sample period pause the forecast. The monitor excludes the entire time between valid samples, so remaining capacity can be overstated. One gap over 15 seconds or cumulative gaps over 30 seconds clear the estimate.
- A low-voltage advisory, lost calibration, changed preferences or a clock discontinuity invalidate tracking. Three consecutive low discharging readings are still required for an advisory.
- A short service restart on the same boot can recover the counter with matching hardware and preferences. It counts as a gap. A reboot or a separate stop and start triggers a fresh automatic estimate.
- Load confidence starts low. A continuous 45-second window within 25% of its mean can reach medium. A 60-second window within 10% can reach high. Gaps, restarts or a charging pulse cap confidence at low for the session. This rating cannot verify the battery capacity. A missing estimate has no confidence rating.

For the non-sensor Geekworm X306 V1.3 see [autonomous installation and field tests](X306-V1.3.md). Do not use the Waveshare probe or I²C settings for X306.
