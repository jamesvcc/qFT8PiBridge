# Performance · §§5 and 8

Before and after a change use the same board, OS, power source, peripherals, station state and measurement interval. Compare headless, display active and browser hidden/visible. Record process RSS, CPU and wakeups, available memory, storage writes, network requests, response latency, thermal and throttling indicators, audio underruns and lost telemetry. Include warm-up duration, workload, sample counts and outliers.

The Zero 2 W with 512 MB is the floor. Repeat on Pi 5. Record any missed slot, unexplained drift, resource exhaustion or audio disruption as a blocker for that configuration. Obtain owner agreement on thresholds before making performance claims. CI records transfer sizes and verifies bounded reads and hidden-reader behaviour where covered. Host measurements cannot qualify Pi timing, cell endurance or electrical safety.
