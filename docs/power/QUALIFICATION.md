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

## Replay on 14 December 2026

A 1,476-sample capture covered 73 minutes 57 seconds, including idle time and one excluded 4.7-second delay. Replaying the current and timing data reproduced 292.70 mAh used and 71% remaining from a configured 1,000 mAh. During the final ten minutes a five-minute rolling load gave forecasts from 100 to 114 minutes, compared with 90 to 125 minutes over a one-minute window. The recording ended before discharge was complete. Usable capacity and total endurance remain unmeasured.

Automated tests cover charge pulses, sustained charging, gaps, restarts and the rolling forecast. The monitor keeps a short working window in memory and a restart checkpoint. It no longer creates downloadable discharge logs.

X306 V1.3 qualification is separate and NOT RUN. Use the [owner test record](X306-V1.3.md#owner-physical-qualification).
