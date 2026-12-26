# Stable 1.1.0 release assessment

21 December 2026 · **Hold Stable.** This is planning evidence only. The release process and [mandatory gates](RELEASE.md) remain in force. The owner reports a working V4 on the Zero 2 W with QMX. That result covers one setup and an earlier build.

## Work to finish before freezing a candidate

1. **Recover a compatible display.** An interrupted activation restored Beta 3 while leaving a version 2 Radio Face record. The old driver rejected it. Boot recovery currently restores software links and services without matching display preferences. Reproduce on a spare card. Cover both local and console recovery, first use with no previous preferences, repeated saves and a failed restore. Preserve the new layout for retry. Confirm the physical image and settings after reboot. The interruption cause is unknown. Test lost SSH during activation independently.
2. **Verify the optional service.** The local installer verifies core services before restarting optional units. A successful install alone cannot prove display readiness. Show a useful result for a failed or still-starting configured display and keep headless recovery possible.
3. **Close the Pi 5 evidence gap.** Repeat a fresh Trixie Lite installation and check executable staging [#48](https://github.com/jamesvcc/qFT8PiBridge/issues/48). The owner reports the 3.51 connection correction; compare the same iPhone and Mac client versions with dedicated bridge 3.51 on both boards. Verify RF instrumentation independently as described in the [capability register](../architecture/RADIO_TELEMETRY.md). Capture receive-only CAT, audio, reconnect and stale-session results. Isolate any upstream failure and define supported combinations before claiming compatibility.
4. **Retest recovery and maintenance.** Verify home network → hotspot → home by IP and local hostname [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37). Exercise throttling [#57](https://github.com/jamesvcc/qFT8PiBridge/issues/57), stale and unsafe status, interrupted activation and recovery. Reconcile the older blanket disconnect step in field session C with the approved confirmed-maintenance and Force update cases in AGENTS.md. Keep the stricter local-install procedure. Record the result and disposition of each issue.
5. **Bound the release.** The current panel sends a full RAM plane for partial updates. Region writes, automatic detection and assured power-off indication are outside the demonstrated capability. Keep unavailable client platform, peak audio and TX permission readings disabled until upstream evidence exists. Broader radio coverage and battery estimates on the roadmap are proposals. Avoid adding them to the release criteria by implication.

## Evidence to collect on the frozen tree

| Gate | Evidence still needed |
|---|---|
| RF safety | Inhibit RF physically and verify refusal with keyed, armed, ambiguous and stale evidence, including recovery paths. Review all permitted interruption cases. |
| Security | Review trusted-LAN boundaries, Terminal exposure, privileged helpers, origin checks and a redacted real support archive. |
| Dependencies | Verify clean OS packages, upstream artifacts, licences, hashes, offline failure and restore. |
| Recovery | Exercise cold boot, upgrade from 1.0.0, failed activation, network recovery, matching preferences and return to the known working card. |
| Performance | Run the workload in the field protocol on both boards. Measure CPU, RAM, audio underruns and sustained power. Compare headless and display runs. |
| Accessibility | Check keyboard, screen reader, phone, contrast and zoom. Include numbered areas, conflicts, errors and the confirmed pattern test. |
| Documentation | Check the install journey, every edition, actual print, Apple Books, public links, release notes and recovery instructions. |
| Hardware | Record both reference systems and each claimed configuration. Add the [V4 bench run](../display/RADIO_FACE.md), timing, repeated clean cycles, ghosting, shutdown and UPS coexistence. |
| Independent review | Obtain independent sign-off on the exact candidate and tracked results. The 1.0.0 exception expired. |

Use [field acceptance](FIELD-ACCEPTANCE.md) for the Zero 2 W and Pi 5 runs. Keep private logs out of the repository. Record failures and open limitations. A synthetic test result cannot replace a physical measurement.

## Promotion

Prepare 1.1.0 metadata and matching publications on Beta. Bind signed-off reports to the final candidate digest in docs/qualification/1.1.0.json. Run the qualification check, repeat the five protected checks and review the exact tree. Obtain explicit owner approval before a Main pull request. Verify Main, Pages, the owner-dispatched release and every published checksum under the release procedure.
