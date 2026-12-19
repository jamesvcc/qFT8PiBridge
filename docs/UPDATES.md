# Software updates

Back up the card, keep SSH access by IP address, physically inhibit RF and disconnect all operating clients. Choose **Current Release** for normal use. Save the channel, check for updates and compare the offered component, version and revision before confirming. Keep power and network connected. Reload after restart.

Choose Force check to retry a busy check or Force update to wait for the reviewed installation. Keep this tab open. It retries a busy lock every three seconds for up to three minutes. Cancel wait ends retries. An accepted job continues. A live installer keeps its lock. An expired offer needs a new check. If the client closed the connection, reconnect and disconnect normally. A fault, active client or uncertain transmit state still blocks installation.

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

On an existing **Beta** appliance, first update qFT8PiBridge to beta.3 or later, reload the console and check qFT8. A Dedicated bridge offer can have the same version as the full distribution. Confirm only after physically inhibiting RF and closing all clients. First migration may add the headless Java package through APT without removing OS packages. Keep the working card, SSH access, power and Internet connected. The old runtime remains available for activation recovery. Update shows the selected distribution. Confirm qFT8 health and the exact version, then check reception with TX inhibited.

Main 1.0.0 and earlier appliance revisions do not understand the dedicated package. The console refuses activation of such revisions while the dedicated bridge is installed, including rollback. To return, use a clean checkout of this Beta, physically inhibit RF, disconnect all clients, run `./install.sh --full-bridge` and `./install.sh --verify`. This explicitly selects the latest eligible full ARM64 package and preserves station configuration. Open Update and confirm Full distribution; do not check/install qFT8 again until after switching branches. Then follow the [Beta to Main instructions](../README.md#beta--main). Java remains installed for recovery; OS packages are not rolled back.

## When Install update is greyed out

Open **Update** and review the connection warning. A connected socket can belong to a background application or a device that went offline without disconnecting. Check the address against your router’s device list and close the connection on that device. The buttons refresh automatically when the listener is ready and no clients remain. The console and update worker ignore TIME-WAIT and locally closing sockets that Linux marks as released (ino:0). An established connection still blocks installation. If the review expires, check again.

To inspect a persistent connection over SSH, run `sudo ss -H -Otanep "sport = :13498"`. The peer address is the remote end. A listening port alone is normal. The web console and SSH use different ports. No update disconnects a peer automatically.

## Recovery

Disable TX and disconnect operating clients before confirming. The worker checks the listener and connected sockets again before activation, including a second socket observation after the service health checks. A new connection or lost listener at that observation refuses maintenance. A later connection remains possible; keep clients disconnected throughout maintenance. This cannot establish actual RF state. Keep power and SSH available. The installer refuses incompatible unit definitions. The installer can replace recognised services and helpers from the selected repository revision. The installed worker controls destinations and backs up previous content before activation.

If the console drops during activation, wait for verification and reconnect. Inspect the local worker log over SSH with `sudo journalctl -u 'qft8-updates@*.service' -b --no-pager -n 80`. Verify services with `./install.sh --verify`. Failed software activation attempts to switch back. If activation was interrupted, leave TX disabled and reboot for pending switch recovery. OS package changes have no automatic rollback. Keep a current SD card image.

## Qualification

Automated checks cover confirmation, expiry, replay, busy transport, changed package plans, digest mismatch, activation and rollback. A real Pi upgrade, power interruption during a switch, OS package installation and radio commissioning remain hardware checks.

## Station checks

If beta.2 reports qFT8 health unavailable during a migration but the old bridge remains healthy, retain that version and upgrade the appliance before retrying. Beta.3 handles explicit HTTP 429 by waiting 1.1 seconds and fetching the complete status/health pair again, at most three attempts. Sustained throttling or non-429 failures refuse maintenance. An observed unsafe or incomplete status cannot be retried into a pass. If an appliance update is refused, use the local Beta installer with all safety prerequisites and verify the result.

Keep independent access, physically inhibit TX and close all clients. An offer can still be checked while connected. Installation needs fresh, healthy, idle qFT8 status and service ownership on ports 13498 and 13502. The local installer can migrate a pre-3.47 bridge using its transport checks. For failed telemetry on a newer bridge, first verify idle locally and inhibit TX. Only then stop the bridge for offline repair. See [Recover or upgrade locally](manual/index.html#recovery).

A combined upgrade records both previous targets in pending.json. Missing or redirected destinations stop boot recovery. Keep the record, preserve the card and inspect the recovery unit over SSH. Package, secret and hardware profile changes remain outside switch recovery. One successful link switch alone does not establish station health.

For deliberate testing on a spare Pi see [both switching commands](../README.md#switch-between-main-and-beta-for-testing). A console channel change does not move the source checkout.
