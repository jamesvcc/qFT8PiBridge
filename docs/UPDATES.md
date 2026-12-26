# Software updates

Back up the card, keep SSH access by IP address, disable TX and physically inhibit RF. A confirmed installation stops the bridge and disconnects its client. Choose **Current Release** for normal use. Save the channel, check for updates and compare the offered component, version and revision before confirming. Keep power and network connected. Reload after restart.

<p><b>Force update · qFT8PiBridge only.</b> If a Mac or phone repeatedly connects without sharing activity, the normal Install update button may remain disabled. Back up your card and keep SSH available. Disable automatic TX on every client and physically inhibit RF. Select Force update on the appliance card, check the offered revision and confirm. Cancel sends no request. The operator accepts that client activity and arming information may be unavailable. Keep RF inhibited until you have checked the restarted station. Clients may reconnect immediately.</p>
<p>The worker checks fresh health, radio keying, activity and both listening services before staging and again before stopping. A single client can change or reconnect between checks. A transmitting or armed report, missing keying information, active link fault, conflicting socket evidence or multiple clients can still prevent installation. Check Radio and the station, then check for updates again. Force update does not repair the upstream client. The worker verifies shutdown and closed ports before switching, then restarts and verifies services. Failed recovery may require SSH.</p>
<p>Force check retries a busy check. Force update can wait for another installer. Keep the tab open. Retries run every three seconds for up to three minutes. Cancel wait ends retries. An accepted job continues. Expired or changed offers require a fresh check. The ordinary installation, recovery, operating system and upstream qFT8 controls retain their separate checks.</p>

If Update reports an interrupted installation, choose Recover appliance. Wait for services to restart, reload and check the revision before trying again. Recovery uses the saved switch record. It cannot restore operating system packages. A stopped console, damaged record or locally modified service can still require local repair.

Follow the [operator manual](manual/index.html#update). Both local installs and qFT8 checks look up the latest stable dedicated bridge JAR (3.49 or newer) from lquesada/qFT8. Missing or ambiguous assets or digests stop installation; there is no silent full-package fallback.

| Update tab | Check | Apply |
| --- | --- | --- |
| Raspberry Pi OS | Refresh APT and simulate the current release upgrade | Recheck the package plan, allow new dependencies, refuse removals and preserve local configuration files |
| qFT8 | Query the [official release](https://github.com/lquesada/qFT8/releases/latest) | Fetch the matching bridge JAR, verify SHA-256 and its version, install OpenJDK 21 Headless if required and switch the bridge |
| qFT8PiBridge | Compare the active commit with the saved branch | Clone the fixed repository, match the reviewed commit and stage the runtime using the local installer |

**Current Release** follows `main`. **Beta Release** follows `beta`. A missing preference or the old Development setting selects Current Release. A saved Beta choice follows the beta branch. Saving clears the previous offer. Check again, review the commit and confirm. This can install an older version. A changed branch head cancels the installation.

Returning to 1.0.0 restores its three choices. Its Beta setting follows published tags. To enter the new beta from 1.0.0, use the [spare card instructions](manual/index.html#update). The console leaves your source checkout alone.

## Check the active revision

Compare Station and Update with `cat /opt/qft8-appliance/current/REVISION`. Equal version numbers alone do not identify a build. A console update can leave the source checkout behind.

### Update the stable checkout

Back up the card, keep independent SSH access, inhibit RF and close all operating clients. Keep your original checkout.

```sh
cd ~/qFT8PiBridge && git status -sb && git remote get-url origin
```

Expect a clean `main` tracking `origin/main` at the official repository. If you installed the published v1.0.0 tag and are still detached at that exact commit, use `git switch main` first. Stop on other branches, unexpected revisions or local edits. Never discard changes or merge unrelated histories.

```sh
git fetch origin main &&
git log --oneline HEAD..origin/main
```

Inspect the changes and compare the target with GitHub. Never downgrade a newer running installation. When ready, run

```sh
git merge --ff-only origin/main &&
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" &&
./install.sh --check && ./install.sh && ./install.sh --verify &&
test "$(git rev-parse HEAD)" = "$(cat /opt/qft8-appliance/current/REVISION)"
```

The final comparison is silent on success. Stop if any command fails. Documentation fixes on `main` can put your installation ahead of the same version’s tag. Keep the newer checkout if Update reports that the installed revision is newer. The REVISION file attached to a release identifies the original tagged build.

## Access

Every user on the trusted LAN can request updates. There is no login. A direct HTTP client can submit the same confirmation as the browser. Keep the console off guest networks and the public Internet. Disable console updates independently of display preferences with `sudo systemctl disable --now qft8-updates.socket`. Let an active job finish first. A local installation enables the socket again.

The unprivileged console validates the request origin, host and LAN peer. A root-owned, socket-activated helper validates checks, reviewed installs, restoration and interrupted switch recovery. The private Unix socket grants access to the appliance group. The browser supplies no shell commands, paths, URLs, package names or service names. Checks are throttled per component. Approval expires after 15 minutes and is consumed on use. The installer and maintenance worker share a lock.

## Migrate to the dedicated bridge and return to Main

On an existing appliance with the full distribution, first update qFT8PiBridge to Current Release 1.1.0 or an applicable Beta (beta.3 or later), reload the console and check qFT8. A Dedicated bridge offer can have the same version as the full distribution. Confirm only after physically inhibiting RF and closing all clients. First migration may add the headless Java package through APT without removing OS packages. Keep the working card, SSH access, power and Internet connected. The old runtime remains available for activation recovery. Update shows the selected distribution. Confirm qFT8 health and the exact version, then check reception with TX inhibited.

Historical v1.0.0 and earlier appliance revisions do not understand the dedicated package. Current Release 1.1.0 does. The console refuses activation of such revisions while the dedicated bridge is installed, including rollback. To return, use a clean checkout of this Beta, physically inhibit RF, disconnect all clients, run `./install.sh --full-bridge` and `./install.sh --verify`. This explicitly selects the latest eligible full ARM64 package and preserves station configuration. Open Update and confirm Full distribution; do not check/install qFT8 again until after switching branches. Only use a separately verified historical checkout and matching preference backups if intentionally returning to that older software. Normal [branch switching](../README.md#switch-between-main-and-beta-for-testing) to 1.1.0 does not require this migration. Java remains installed for recovery; OS packages are not rolled back.

## Confirm an interruption

You can check versions and save a channel without stopping the bridge. Before installing OS, appliance or qFT8 updates, restoring the previous appliance, restarting the bridge, rebooting or shutting down, finish the QSO, disable automatic TX and physically inhibit RF at the station. Keep RF inhibited until you have verified reception and settings. Cancel before confirming to leave the bridge running.

The worker checks two fresh readings and compares them with the local connection table. A single client can remain connected if it shares idle, receiving or decoding activity, TX is unarmed, the radio is unkeyed and the bridge is healthy. **Bridge Only** clients do not share all these facts. For ordinary installation disconnect them normally before retrying. If the client or endpoint changes during the checks, wait for stable status. To inspect a persistent connection over SSH, run `sudo ss -H -Otanep "sport = :13498"`. The peer address is the remote end.

The worker verifies the reviewed offer and checks the station again. Appliance files can be staged in advance. Upstream package staging waits for verified shutdown because it may install Java. It asks the service manager to stop the bridge and checks the service state, main process and both listeners before activation. The client disconnects at shutdown. Avoid reconnecting until verification finishes. A socket check cannot reserve a session or prove physical RF inhibition.

After an update or restart, the worker starts the bridge and checks the running services. For reboot or power off, a successful request means Linux accepted the handover. Verify the appliance after boot. If Linux rejects the request, the worker attempts to restore the bridge. If stop or restart cannot be verified, keep TX inhibited and use SSH to inspect `systemctl status qft8-bridge.service` and `sudo journalctl -u qft8-bridge.service -b -n 80 --no-pager`. Do not force a process to terminate to clear a warning.

Disconnect all clients for local installation, interrupted-switch repair, network switches, password changes and TX commissioning. An older worker still requires disconnection until upgraded.

## Recovery

For local recovery, disable TX and disconnect operating clients before confirming. The worker checks the listener and connected sockets again before activation, including a second socket observation after the service health checks. A new connection or lost listener at that observation refuses maintenance. A later connection remains possible; keep clients disconnected throughout maintenance. This cannot establish actual RF state. Keep power and SSH available. The installer refuses incompatible unit definitions. The installer can replace recognised services and helpers from the selected repository revision. The installed worker controls destinations and backs up previous content before activation.

If the console drops during activation, wait for verification and reconnect. Inspect the local worker log over SSH with `sudo journalctl -u 'qft8-updates@*.service' -b --no-pager -n 80`. Verify services with `./install.sh --verify`. Failed software activation attempts to switch back. If activation was interrupted, leave TX disabled and reboot for pending switch recovery. OS package changes have no automatic rollback. Keep a current SD card image.

## Qualification

Automated checks cover confirmation, expiry, replay, busy transport, changed package plans, digest mismatch, activation and rollback. A real Pi upgrade, power interruption during a switch, OS package installation and radio commissioning remain hardware checks.

## Station checks

If beta.2 reports qFT8 health unavailable during a migration but the old bridge remains healthy, retain that version and upgrade the appliance before retrying. Beta.3 handles explicit HTTP 429 by waiting 1.1 seconds and fetching the complete status/health pair again, at most three attempts. Sustained throttling or non-429 failures refuse maintenance. An observed unsafe or incomplete status cannot be retried into a pass. If an appliance update is refused, use the local Beta installer with all safety prerequisites and verify the result.

Keep independent access and physically inhibit TX. An offer can still be checked while connected. Installation needs fresh, healthy and interruptible qFT8 status and service ownership on ports 13498 and 13502. The local installer can migrate a pre-3.47 bridge using its transport checks. For failed telemetry on a newer bridge, first verify idle locally and inhibit TX. Only then stop the bridge for offline repair. See [Recover or upgrade locally](manual/index.html#recovery).

Console activation checks the saved Radio Face and UPS record formats against known older-version boundaries before stopping the bridge. An incompatible record (or unreadable advisory record) requires local recovery; the worker does not rewrite it. Preserve newer records for retry. Restore the matched pre-upgrade card or original preference backups with services stopped, correct physical UPS and display fitted, RF inhibited and independent access. This guard does not retroactively protect earlier workers, prevent concurrent untrusted writes or migrate settings during boot recovery.

A combined upgrade records both previous targets in pending.json. Missing or redirected destinations stop boot recovery. Keep the record, preserve the card and inspect the recovery unit over SSH. Package, secret and hardware profile changes remain outside switch recovery. One successful link switch alone does not establish station health.

For deliberate testing on a spare Pi see [both switching commands](../README.md#switch-between-main-and-beta-for-testing). A console channel change does not move the source checkout.

## Beta 9 · Bridge configuration

With dedicated 3.50, use Settings → Bridge Configuration → Reset extended options, then Apply changes before changing the upstream version or reverting to pre-profile software. This removes the read key and restores local defaults. Preserve a private backup. Verify client access and both listeners before proceeding.
