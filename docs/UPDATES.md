# Software updates

Use the [offline manual](manual/index.html#update) for operating steps. For an existing installation, update the checkout and run the installer once over SSH to install the maintenance service. The installer preserves the existing qFT8 version. The initial installation still starts with 3.46.

| Update tab | Check | Apply |
| --- | --- | --- |
| Raspberry Pi OS | Refresh APT and simulate the current release upgrade | Recheck the package plan, allow new dependencies, refuse removals and preserve local configuration files |
| qFT8 | Compare the installed version with the [approved catalogue](../src/qft8_appliance/upstream.json) | Fetch the official Linux ARM64 archive, verify its digest and switch the bridge |
| qFT8PiBridge | Compare the installed commit with protected main | Clone the fixed repository, match the reviewed commit and stage the runtime using the local installer |

When updating both applications, update qFT8PiBridge first so the qFT8 check uses the current catalogue. New upstream releases become available when the project updates its catalogue. The 3.47 entry does not enable the optional information server. The appliance update leaves the operator’s checkout alone. Pull main before any later local install.

## Access

Every user on the trusted LAN can request updates. There is no login. A direct HTTP client can submit the same confirmation as the browser. Keep the console off guest networks and the public Internet. Disable console updates independently of display preferences with `sudo systemctl disable --now qft8-updates.socket`. Let an active job finish first. A local installation enables the socket again.

The unprivileged console validates the request origin, host and LAN peer. A root-owned, socket-activated helper accepts only a check or a revision-bound install for one of the three components. The private Unix socket grants access to the appliance group. The browser supplies no shell commands, paths, URLs, package names or service names. Checks are throttled per component. Approval expires after 15 minutes and is consumed on use. The installer and maintenance worker share a lock.

## When Install update is greyed out

Open **Bridge**. The TCP connections card lists up to eight distinct peer addresses on port 13498. A connected socket can belong to a background application or a device that went offline without disconnecting. Check the address against your router’s device list and close the connection on that device. The buttons refresh automatically when the listener is ready and no clients remain. The console and update worker ignore TIME-WAIT and locally closing sockets that Linux marks as released (ino:0). An established connection still blocks installation. If the review expires, check again.

To inspect a persistent connection over SSH, run `sudo ss -H -Otanep "sport = :13498"`. The peer address is the remote end. A listening port alone is normal. The web console and SSH use different ports. No update disconnects a peer automatically.

## Recovery

Disable TX and disconnect operating clients before confirming. The worker checks the listener and connected sockets again before activation. This cannot establish actual RF state. Keep power and SSH available. The installer refuses incompatible unit definitions. Changes to the privileged installation files require a reviewed local install. The browser cannot modify systemd units or run a downloaded installer.

If the console drops during activation, wait for verification and reconnect. Inspect the local worker log over SSH with `sudo journalctl -u 'qft8-updates@*.service' -b --no-pager -n 80`. Verify services with `./install.sh --verify`. Failed software activation attempts to switch back. If activation was interrupted, leave TX disabled and reboot for pending switch recovery. OS package changes have no automatic rollback. Keep a current SD card image.

## Qualification

Automated checks cover confirmation, expiry, replay, busy transport, changed package plans, digest mismatch, activation and rollback. A real Pi upgrade, power interruption during a switch, OS package installation and radio commissioning remain hardware checks.
