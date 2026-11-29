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
- Experimental GPIO and kernel device events are disabled by default. On a bench only, back up /etc/qft8/controller.conf, set BUTTON_EDGE_EVENTS=1 or DEVICE_EVENTS=1 individually, restart the controller, and verify gestures and reconnects. Restore the original configuration if any regression occurs. NetworkManager D-Bus subscriptions are not implemented; periodic recovery is retained.
- Health history batches five minute samples; abrupt power loss can discard the uncommitted batch. Battery protection remains independent.
- Portable documents stream from the verified compatibility helper; archive membership remains unchanged.
- Run the read-only benchmark as root for access to service I/O counters: sudo python3 scripts/benchmark-appliance.py --seconds 1800 --label baseline-idle. Repeat with the candidate and the same hardware. A changing process set invalidates comparisons; per-process counters do not capture short-lived subprocesses or whole-system energy.
- Hardware profiles: use the existing Portable settings preset for display timeout and automatic update policy. Do not automatically disable Bluetooth, HDMI, Wi-Fi or CPU cores. Record independent trials with recovery access and revert any setting that degrades radio or network behaviour.
