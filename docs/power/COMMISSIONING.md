# UPS measurement commissioning

The first optional power backend targets the Waveshare UPS HAT (C) with an INA219, 0.1 ohm shunt and single-cell 3.7 V lithium battery. See the [manufacturer documentation](https://www.waveshare.com/wiki/UPS_HAT_(C)) for battery compatibility, polarity and the current direction convention. The Pi must be powered safely through the HAT as directed by its manufacturer.

From the repository checkout, with I2C enabled and python3-smbus installed, use:

```bash
PYTHONPATH=src python3 -m qft8_appliance.power --backend waveshare-c --bus 1 --address 0x43 --samples 5
```

The command reads only the selected INA219 registers; it does not configure the sensor or its calibration register. It requires the sensor already to be in continuous measurement mode. Bus voltage is the INA219 bus-node reading; it is not independently verified battery-terminal voltage. Current is derived from signed shunt voltage and the documented resistor. Signed battery power is an approximation using bus voltage. Positive current indicates charging, negative indicates discharge, and within 20 mA of zero the direction is reported as near_zero. Near-zero current cannot establish external power or a fully charged battery. If conversion, range or access checks fail, no valid reading is emitted.

Start with the charger attached. If the battery is known to be charged, keep the radio disconnected, disable TX, and briefly unplug only the HAT charger input. Repeat the measurement and reconnect the charger promptly. Never disconnect the battery or turn off the UPS output during this test. Do not test by deliberately draining to cutoff.

Battery percentage, runtime, external supply detection and automatic shutdown are deliberately unavailable at this stage. Capacity, cell characteristics and charging/discharging measurements must be established before estimation or protection policy is enabled. No service or automatic polling is installed by this probe.
