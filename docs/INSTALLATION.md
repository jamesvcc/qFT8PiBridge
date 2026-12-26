# Install without a monitor

Use Raspberry Pi OS Lite, Trixie 64-bit, on a spare card. Enable SSH and configure your home connection in Raspberry Pi Imager. Keep a working card and independent access. Disconnect the radio, inhibit TX and close all operating clients before installing or attempting recovery. Anyone on the trusted network who can reach the HTTP console can use its management controls.

## Check the Pi

Current Release 1.1.0 and applicable Beta versions download the verified upstream dedicated bridge JAR (qFT8 3.49 or newer) and installs OpenJDK 21 Headless from the configured OS repositories when required. No desktop is needed. A new dedicated install does not explicitly request the legacy graphical libraries; APT resolves the headless runtime dependencies. Existing OS packages are not removed. The full distribution is retained only when explicitly restoring compatibility with a pre-dedicated-bridge release such as 1.0.0.

Follow the [beta installation guide](../README.md#installation) to clone and switch to beta before installation. For an installed appliance follow [local updates](UPDATES.md#update-the-stable-checkout). Use a clean, reviewed Git checkout on the Pi. A source ZIP lacks the Git revision required by the installer. Connect over SSH and run these commands in the checkout.

```sh
uname -m
dpkg --print-architecture
df -h / /opt /var
./install.sh --check
```

Expect `aarch64`, `arm64` and a recognised Raspberry Pi. Preflight checks for at least 1 GiB free on the root filesystem. Check separately mounted filesystems too. Keep the Pi online throughout installation.

## Install and verify

```sh
./install.sh && ./install.sh --verify
```

Choose **none** for the screen and decline the UPS unless it is fitted and commissioned. Confirm the appropriate TX audio setting before entering it. Do not infer an audio setting from RF power. Expect ten stages, a running version and revision, and a console address. Use the printed private IPv4 address on your own network if the hostname fails. An address on another interface may be unreachable.

The installer creates the bridge user's persistent session and enables PipeWire, its PulseAudio-compatible socket and WirePlumber. A desktop is unnecessary. The following checks require no radio or display.

```sh
loginctl show-user qft8-bridge -p Linger
uid=$(id -u qft8-bridge)
sudo -u qft8-bridge env XDG_RUNTIME_DIR="/run/user/$uid" pactl info
systemctl is-active qft8-bridge.service qft8-appliance.service
git rev-parse HEAD
cat /opt/qft8-appliance/current/REVISION
```

Expect `Linger=yes`, server information, two active services and matching hashes immediately after local installation. A null audio endpoint is possible without a radio. Verification checks core software and the service-owned listener. Optional service state is reported separately; an active service does not prove hardware operation. A display report may show waiting, paused, active, testing, fault or fallback; inspect the physical image. If a fresh report is unavailable, wait and repeat `./install.sh --verify`. A failed optional startup or reported fault/fallback stops installation with a clear message, but the verified core remains selected. Verification alone reports accessory observations as advisory. Check `systemctl status qft8-display.service` and `sudo journalctl -u qft8-display.service -b` for a configured display. No radio readiness or actual UPS measurement is established.

## If installation stops

A non-zero exit means installation or verification did not finish. Keep SSH open and TX inhibited. Check the last completed step and any reported error.

```sh
sudo tail -n 30 /var/log/qft8-install/summary.log
sudo tail -n 60 /var/log/qft8-install/details.log
sudo dpkg --audit
systemctl --failed
```

Logs begin after confirmation. Only the summary is offered in Station. Keep the administrator-only details and the previous log pair private. If package lists fail to refresh, check the clock, network and package sources. If packages are incomplete, resolve the reported package problem first. Never remove lock files, recovery journals or installation directories to force a retry. Wait for running maintenance to finish. A leftover lock filename alone does not indicate an active lock. If the installer expects a software link but finds an ordinary file or directory, preserve it and inspect the installation over SSH. Recovery stops before replacing it.

On failed initial activation, the installer disables both core services and removes the newly selected software links. It retains configuration and staged files for a retry. On upgrade it checks the previous software paths, restores the recorded selection and verifies services, listener and appliance revision. If that check fails, the recovery record remains. Preserve the card and use independent access for repair. Boot recovery selects prior software separately. Always verify it after startup. Configuration, service changes outside the record and OS package changes can require restoring a card backup.

## Test on spare media

Repeat the checks on a Zero 2 W and Pi 5. Record the image, revision, connection type, peripherals and actual output without secrets. Repeat installation, then perform a controlled reboot with the radio disconnected. Reconnect via SSH and repeat verification. Check that settings survived, the bridge user can reach audio before any desktop login, and the console works without a monitor. Rehearse package failure and recovery on test media before relying on an upgrade in the field. These are acceptance steps, not evidence of completed hardware tests.

## Optional display on a fresh card

On a Zero 2 W with a matching 240 × 240 Adafruit Mini PiTFT, choose **2**. Confirm SPI0 CE0, DC GPIO25 and backlight GPIO22. The installer enables SPI if needed and sets rotation to 180° and the start row to 80. Confirm the two buttons only for active-low GPIO23 and GPIO24. If SPI needs a reboot, reboot and rerun `./install.sh` from the checkout. Other panels need their own wiring profile.

For X306 V1.3 on Zero 2 W, follow [the dedicated installation and electrical safety guide](power/X306-V1.3.md). Answer No to the Waveshare installer question; select the autonomous UPS through Settings after installation.
