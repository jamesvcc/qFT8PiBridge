# Software updates

## RC7 · Field development

Use a backed-up card on a trusted network. Inhibit TX and disconnect clients. From RC6, choose Development for the merged main build or Beta once a candidate is published. Save the channel, check for updates and verify the offered revision before installing. Reload and check the running revision. For a failed switch use Recover appliance when offered. Keep independent access and a known working card.

The RC7 worker records ten installation outcomes. The installing worker determines which stages are reported. The first RC6 upgrade uses its original progress display.

## RC6 · 16 December 2026

The physical display shows the active network even with recovery paused. Scan Join Wi-Fi on home Wi-Fi or the hotspot and Open console on wired or wireless connections. A successful button switch keeps the new network. Web switches retain their two-minute trial. Update can wait for a busy installer and recover interrupted switches.

Back up the card, inhibit TX and close operating clients. RC5 and earlier need one local installation to replace the old worker. The installer recognises the original RC4 bridge unit and preserves unknown edits. With RC6 installed, use Update for compatible appliance releases including managed services. Keep the network and screen private. A photograph can reveal the home Wi-Fi password.

Choose Force check to retry a busy check or Force update to wait for the reviewed installation. Keep this tab open. It retries a busy lock every three seconds for up to three minutes. Cancel wait ends retries. An accepted job continues. A live installer keeps its lock. An expired offer needs a new check. If the client closed the connection, reconnect and disconnect normally. A fault, active client or uncertain transmit state still blocks installation.

If Update reports an interrupted installation, choose Recover appliance. Wait for services to restart, reload and check the revision before trying again. Recovery uses the saved switch record. It cannot restore operating system packages. A stopped console, damaged record or locally modified service can still require local repair.

## Earlier RC4 field candidate

Install locally in your existing checkout. Disable TX, disconnect operating clients, retain SSH by IP and back up the card first. The network helper, display inputs and maintenance worker require this local upgrade. The browser updater cannot replace them.

On an ST7789 installation without a configured input profile, the installer offers the two active-low buttons on gpiochip0 lines 23 and 24. Confirm only if the wiring matches. It can enable an existing buttons.json instead. Other wiring requires a verified local profile. Existing input assignments are retained.

Follow the [operator manual](manual/index.html#update). Upgrade older installations locally once to install the new services. Both local installs and qFT8 checks look up the latest stable ARM64 build from lquesada/qFT8. Missing asset digests stop installation.

| Update tab | Check | Apply |
| --- | --- | --- |
| Raspberry Pi OS | Refresh APT and simulate the current release upgrade | Recheck the package plan, allow new dependencies, refuse removals and preserve local configuration files |
| qFT8 | Query the [official release](https://github.com/lquesada/qFT8/releases/latest) | Fetch the matching ARM64 archive, verify SHA-256 and switch the bridge |
| qFT8PiBridge | Compare versions on Stable and Beta, or compare the main revision on Development | Clone the fixed repository, match the reviewed commit and stage the runtime using the local installer |

Stable follows final tags, Beta includes published beta, RC and final releases, and Development tracks main. A channel change clears the appliance offer. The local checkout remains independent.

## Check the active revision

On RC1 a green **Up to date** result can hide a different build with the same version ([#25](https://github.com/jamesvcc/qFT8PiBridge/issues/25)). The installer checks readiness without confirming the target revision ([#26](https://github.com/jamesvcc/qFT8PiBridge/issues/26)). Run these read-only checks on the Pi.

```bash
git -C ~/qFT8PiBridge rev-parse HEAD
cat /opt/qft8-appliance/current/REVISION
curl -fsS http://localhost:8080/api/status | python3 -c 'import json,sys; print(json.load(sys.stdin)["updates"]["commit"])'
```

1. The first line is the source checkout. After installing from that checkout, expect the second line to match it exactly. A console update can leave the checkout behind.
2. The second line identifies the active deployment. The third line comes from the running console and should match its first eight characters. Reload Update if the browser shows an older value. If the mismatch persists, keep TX disabled and [contact support](../SUPPORT.md).
3. For published RC1 expect `7c3bafa8`. For `0f8e9de5` or Beta 1 use the [local procedure](https://jamesvcc.github.io/qFT8PiBridge/#recovery). Keep your existing folder even if an archived manual suggests a second checkout ([#27](https://github.com/jamesvcc/qFT8PiBridge/issues/27)). Do not reset an unfamiliar or newer build to the tag.

## Access

Every user on the trusted LAN can request updates. There is no login. A direct HTTP client can submit the same confirmation as the browser. Keep the console off guest networks and the public Internet. Disable console updates independently of display preferences with `sudo systemctl disable --now qft8-updates.socket`. Let an active job finish first. A local installation enables the socket again.

The unprivileged console validates the request origin, host and LAN peer. A root-owned, socket-activated helper validates checks, reviewed installs, restoration and interrupted switch recovery. The private Unix socket grants access to the appliance group. The browser supplies no shell commands, paths, URLs, package names or service names. Checks are throttled per component. Approval expires after 15 minutes and is consumed on use. The installer and maintenance worker share a lock.

## When Install update is greyed out

Open **Update** and review the connection warning. A connected socket can belong to a background application or a device that went offline without disconnecting. Check the address against your router’s device list and close the connection on that device. The buttons refresh automatically when the listener is ready and no clients remain. The console and update worker ignore TIME-WAIT and locally closing sockets that Linux marks as released (ino:0). An established connection still blocks installation. If the review expires, check again.

To inspect a persistent connection over SSH, run `sudo ss -H -Otanep "sport = :13498"`. The peer address is the remote end. A listening port alone is normal. The web console and SSH use different ports. No update disconnects a peer automatically.

## Recovery

Disable TX and disconnect operating clients before confirming. The worker checks the listener and connected sockets again before activation, including a second socket observation after the service health checks. A new connection or lost listener at that observation refuses maintenance. A later connection remains possible; keep clients disconnected throughout maintenance. This cannot establish actual RF state. Keep power and SSH available. The installer refuses incompatible unit definitions. RC6 can replace recognised services and helpers from the selected repository revision. The installed worker controls destinations and backs up previous content before activation.

If the console drops during activation, wait for verification and reconnect. Inspect the local worker log over SSH with `sudo journalctl -u 'qft8-updates@*.service' -b --no-pager -n 80`. Verify services with `./install.sh --verify`. Failed software activation attempts to switch back. If activation was interrupted, leave TX disabled and reboot for pending switch recovery. OS package changes have no automatic rollback. Keep a current SD card image.

## Qualification

Automated checks cover confirmation, expiry, replay, busy transport, changed package plans, digest mismatch, activation and rollback. A real Pi upgrade, power interruption during a switch, OS package installation and radio commissioning remain hardware checks.

## Station checks in RC1

Install this change locally with the reviewed checkout. It changes the root helper. Keep independent access, physically inhibit TX and close all clients. An offer can still be checked while connected. Installation needs fresh, healthy, idle qFT8 status and service ownership on ports 13498 and 13502. The local installer can migrate a pre-3.47 bridge using its transport checks. For failed telemetry on a newer bridge, first verify idle locally and inhibit TX. Only then stop the bridge for offline repair. See [Recover or upgrade locally](manual/index.html#recovery).

A combined upgrade records both previous targets in pending.json. Missing or redirected destinations stop boot recovery. Keep the record, preserve the card and inspect the recovery unit over SSH. Package, secret and hardware profile changes remain outside switch recovery. One successful link switch alone does not establish station health.

## Beta 1 to 1.0 RC1

Check the [release list](https://github.com/jamesvcc/qFT8PiBridge/releases) before selecting a tag. The version on main may precede publication. Use the [local migration procedure](manual/index.html#recovery). Make a restorable image, retain independent access, physically inhibit TX and close all clients. Confirm version, revision, credential retention and a receive-only session afterwards. Keep a known working card. Changing channel clears the offer. Development follows main regardless of version ordering.

Within the same version the order is beta, RC, final. Sequence numbers are numeric. Drafts, prerelease flag mismatches and unsupported labels are excluded. A cached qFT8 package from an older installer needs a fresh verified reference download. Reuse compares the extracted files, executable flags and links. A mismatch stops installation and leaves the suspect copy in place for local investigation. Verify the network and storage before starting. The download limit is 512 MiB, with up to 1 GiB expanded, at most 50,000 entries and 256 MiB reserved during extraction.
