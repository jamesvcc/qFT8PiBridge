# Energy efficiency acceptance

This branch is experimental until physical commissioning. Compare the same Pi, supply, radio, display, OS, ambient conditions and network mode against 0.95.0-rc.2. Record input Wh over repeated 30-minute idle, hotspot, connected, RX and representative TX sessions; report median and range. Do not infer input power from CPU percentage.

## Release gates

- No audio underruns, CAT regressions, timing degradation, missed button gestures, reconnect failures or lost hotspot recovery.
- Verify battery warning and sustained low-voltage shutdown with a controlled supply; do not change protection thresholds or sampling.
- Test interrupted activation, rollback, manual downloads and recovery mode.
- Compare process CPU time, context switches, RSS, storage writes and temperature; distinguish software counters from electrical measurements.
- Confirm browser hidden polling stops and resumes on visibility; verify maintenance controls and all tabs.
- No hardware tuning by default. Benchmark HDMI, Bluetooth and Wi-Fi power saving independently; never autosuspend active radio USB devices.
- Target at least 5% idle input energy improvement, subject to measurement; no unsupported undervolting.
- Outstanding work: edge-triggered GPIO, device and network subscriptions, adaptive server telemetry, batched history, streamed manual files, hardware profiles and automated performance budgets. Preserve safety and archive compatibility before enabling these.
