# Architecture and design decisions

Record agreed decisions here before introducing substantial implementation complexity. Include context, alternatives, the selected design and consequences.

The initial scope is a Raspberry Pi appliance that integrates with the upstream qFT8 Bridge. The [approved baseline](DECISIONS.md) records the implementation decisions and target hardware; physical qualification remains open.

## Battery estimates

The independent monitor owns one in-memory discharge session. All clients see the same figures through the existing snapshot. A voltage-only table would need a measured discharge curve for each battery and load. Instead the operator confirms full charge once and the monitor integrates measured current over elapsed time. Voltage gates the starting reference and the low-voltage advisory takes priority over any forecast. Estimates have low confidence because usable capacity and sampled load can vary.

A short-lived request in the existing preferences directory identifies the live measurement session. It cannot re-establish a full battery after a restart. Configuration restore affects preferences only. History is bounded in RAM and published under /run to avoid a permanent sample log on the SD card.
