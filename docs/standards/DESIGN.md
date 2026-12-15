# Design · §7

Use the [G5JCC assets and colour tokens](../brand/README.md). Review Overview, Radio, Power, Station, Update and Settings at phone, tablet and desktop widths. Preserve live readings, distinguish empty from zero, and label states alongside colour. Compare receiving, armed, keyed, limited client and lost data fixtures. Preserve the priority of a positive transmit indication.

Exercise keyboard-only navigation, focus return after cancellation, zoom, light and dark appearance, touch targets, reduced motion and screen-reader announcements. Record viewport, operating system, assistive technology, expected action, result and defect. CI checks labels, phone overflow and instrument transitions. Human checks cover legibility, visual hierarchy and interaction on target devices.

## Terminal and modes

Use the seventh workspace for setup and launch. Keep the shell on its own trusted origin. Keep disclosure labels keyboard accessible. Show reported modes without inferring protocol from frequency. Reserve timed bars for validated clocks and intervals.

## Superseding owner decision · 15 December 2026 · RC3

The owner explicitly accepts HTTP for the integrated interactive Terminal. This replaces the earlier HTTPS requirement for Terminal in sections 6 and 7. Use the same private port 8080 with no external tab, certificate, extra management account or Internet dependency. Keep the ordinary console login-free. Require an existing non-root Linux login through pinned loopback SSH, exact Host and Origin checks, resource limits and disconnection cleanup. HTTP exposes credentials, output and session integrity to network interception. Use an isolated network. Do not expose either interface publicly.
