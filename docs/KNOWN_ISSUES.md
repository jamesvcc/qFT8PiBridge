# RC4 field issues · 16 December 2026

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) An equal-version Beta can hide an older revision. Compare the installed revision with the tag.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Installer verification checks service health. Check REVISION separately.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Older RC1 instructions created an extra folder. Keep the existing checkout.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) RC3 hotspot joins can time out. Both Apple clients joined with PMF off on one Zero 2 W. Recheck offline bridge access before travel.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) If the panel clips an edge, use the alignment grid and adjust the memory window. All rotations need field checks.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) RC2 Terminal requires certificates. Install locally for the integrated Terminal or use SSH. Mobile and offline checks remain open.
- [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37) If the local name fails after a switch, use the displayed IP on port 8080. Verify from another device after recovery.
- [#38](https://github.com/jamesvcc/qFT8PiBridge/issues/38) If button presses do nothing, check the input profile and Buttons ready in Settings. Use Station while physical tests remain open.

## Historical RC1 notes

Reviewed 15 December 2026 against [the published tag](https://github.com/jamesvcc/qFT8PiBridge/releases/tag/v1.0.0-rc.1). [GitHub Issues](https://github.com/jamesvcc/qFT8PiBridge/issues?q=is%3Aissue+is%3Aopen+label%3Abug) holds the live status and closure criteria. The references below apply to the appliance. The qFT8 application has a separate version.

| What you see | Affected path | What to do |
|---|---|---|
| [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) · Up to date on an earlier build | Beta when two builds have the same version | Check the eight characters under qFT8PiBridge on Update. Published RC1 is `7c3bafa8`. |
| [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) · Verification passes but the intended build is missing | Local installation and `./install.sh --verify` | [Compare revisions](UPDATES.md#check-the-active-revision) before relying on the installation. |
| [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) · Instructions ask for another folder | Original RC1 handbook on the Pi and in archived downloads | Keep `~/qFT8PiBridge`. Use the [corrected migration steps](https://jamesvcc.github.io/qFT8PiBridge/#recovery). |

## How to tell them apart

**An earlier build reports the same version.** Both `0f8e9de5` and `7c3bafa8` show `1.0.0-rc.1`. The Beta check stops at an equal version before looking up the tag. The runtime files in these two builds match, but their manuals differ. Use the local upgrade path for the earlier build. A different revision could be newer. Do not roll back simply because two identifiers differ.

**The checkout advanced but the appliance did not.** Fetching a tag changes the source available to Git. The installer activates a staged copy under `/opt/qft8-appliance`. Verification tests readiness without changing that copy. A browser update can legitimately leave the checkout behind. If the console and active installation disagree after a reload, keep TX disabled, preserve SSH and [report the mismatch](../SUPPORT.md).

**Two source folders exist.** A second checkout does not install a second service. Check the active revision first. If the published revision is running, no reinstall is needed. Retain local edits and backups. Never remove the active release directory. [PR #24](https://github.com/jamesvcc/qFT8PiBridge/pull/24) corrected the working guide. The original downloads retain their original checksums. [PR #28](https://github.com/jamesvcc/qFT8PiBridge/pull/28) added public corrections and publication checks.

## Earlier reports and remaining work

| Report | Disposition |
|---|---|
| Beta 1 cannot offer RC tags | [PR #22](https://github.com/jamesvcc/qFT8PiBridge/pull/22) added RC ordering. Beta 1 still needs one local migration. Equal-version detection is tracked separately under #25. |
| A closing connection blocked maintenance | [PR #11](https://github.com/jamesvcc/qFT8PiBridge/pull/11) identifies peers. [PR #12](https://github.com/jamesvcc/qFT8PiBridge/pull/12) allows released sockets. An established connection still blocks maintenance by design. |
| The online handbook loaded mismatched styles | [PR #18](https://github.com/jamesvcc/qFT8PiBridge/pull/18) changed how updated reader assets are loaded. Use the [current handbook](https://jamesvcc.github.io/qFT8PiBridge/). |
| Battery tracking reset after interruptions and the manual full reference disappeared | [PR #6](https://github.com/jamesvcc/qFT8PiBridge/pull/6) and [PR #7](https://github.com/jamesvcc/qFT8PiBridge/pull/7) addressed the earlier monitor. RC1 estimates charge automatically. Endurance remains unqualified. |
| Overview lost its live instruments | [PR #16](https://github.com/jamesvcc/qFT8PiBridge/pull/16) restored the summary. A client without status sharing can still leave readings blank. |

See [RC1 assessment](standards/RC1.md) for the remaining hardware, privacy, accessibility, recovery and performance checks. Keep clients disconnected throughout maintenance because a new connection can arrive after the last check. Follow the [trusted network guidance](../SECURITY.md). Report suspected vulnerabilities privately.

## RC2 carry-over

All three entries remain open. RC3 targets revision handling, installer evidence and repeat in-place upgrade checks. Terminal setup and certificate renewal are separate local operations.

## RC3 field checks

- [#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25) Compare tag and running revision for equal-version Beta builds.
- [#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26) Verify the active revision independently after installation.
- [#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27) Keep the existing checkout when following older RC1 guidance.
- [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31) Mac and iPhone hotspot joins can time out on Zero 2 W with Trixie. After password rotation both clients joined with PMF disabled and the console opened. With the same password and optional PMF, the Mac failed and no leases appeared. Both trials returned to LAN after two minutes. The new installer requires field verification. Retain wired access and confirm the client address before leaving home.
- [#32](https://github.com/jamesvcc/qFT8PiBridge/issues/32) Replacement TFTs can show stray rows. Use the alignment grid and restore the previous window if necessary.
- [#33](https://github.com/jamesvcc/qFT8PiBridge/issues/33) The RC2 Terminal requires certificates. Use SSH until the integrated login is installed and checked.
