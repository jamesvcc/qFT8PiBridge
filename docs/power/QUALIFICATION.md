# UPS field tests

## Observed on 13 December 2026

Raspberry Pi Zero 2 W Rev 1.0, Trixie arm64, Waveshare UPS HAT (C), INA219 on bus 1 at `0x43`. The profile used a 0.01 Ω shunt, 1,000 mAh capacity and three-second sampling. The restart test used revision `9f4b636`.

| Monitor restart | Current | Discharge counted | Charge | Time left |
| --- | ---: | ---: | ---: | ---: |
| Before | −290 mA | 31.86 mAh | 97% | 131 min |
| About 5 seconds later | −314 mA | 32.12 mAh | 97% | Sampling |
| Another 40 seconds later | −408 mA | 36.37 mAh | 96% | 149 min |

The counter survived the restart. The monitor excluded 2.2 seconds and reported no reset. Average draw fell from 441.1 to 386.1 mA as sampling resumed, increasing the forecast.

After power returned, three readings from +546 to +569 mA showed a charge check. The fourth captured reading (+551 mA) showed a single sustained-charge reset. The timestamp stayed unchanged for the next 20 seconds. The capture began during the check.

## Automated checks

Simulated samples exercise brief charge pulses, sustained charging, gaps, monitor restarts and CSV retention. Browser fixtures and rendered frames check the interface without a physical panel.

## Still to measure

Check the graphics on the fitted display and verify the shunt independently. For endurance, confirm a full charge, start a run and use a representative load. At the normal stopping point, save the [CSV](COMMISSIONING.md#save-a-discharge-run) and reconnect power. Record elapsed time, counted mAh and gaps. Compare the early forecast with the observed duration and repeat under similar conditions. Shutdown remains manual. Do not run to power loss.
