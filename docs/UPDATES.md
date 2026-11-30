# Software updates and recovery

There are three independent software channels. Update them deliberately: an appliance update is not the same as an upstream qFT8 update, and neither replaces the operating system.

| Channel | Source | Effect |
|---|---|---|
| qFT8 | Official upstream stable release | Replaces the bridge executable when eligible; may restart radio service |
| Raspberry Pi OS Trixie | Configured signed APT repositories | Conservative package upgrades without removals |
| qFT8 Pi Bridge | Versioned packages from this repository | Updates the management software and hardware controller |

## Before any update

Finish all QSOs and disable TX. Connect reliable external power, join the saved home Wi-Fi and confirm Internet access. Export non-secret settings if needed, and keep a secure backup of the private configuration and a recoverable SD card. Do not start overlapping jobs. Network transitions, reboots and updates can interrupt the client.

## Check for updates

In **Maintenance**:

- **Check qFT8** queries the official stable qFT8 release.
- **Check appliance release** queries the release channel applicable to the installed appliance.
- **Scan all updates** refreshes signed APT indexes, checks package upgrades and queries both release channels; it does not install software.

The historical v1.0.0-rc.1 through v1.0.0-rc.5 development tags remain reserved; the next genuine 1.0 RC must start at rc.6 or later. The beta-ready updater selects its channel from the installed version: alpha sees alpha/beta/RC/stable, beta sees beta/RC/stable, RC sees RC/stable and stable sees stable only. An existing 0.96 RC must opt into 1.0 beta by a reviewed local migration from the published tag, while idle and backed up. The old RC updater cannot parse beta releases. Ordinary upgrades never install an older version.

| Release-check outcome | Meaning |
|---|---|
| Appliance is already current | Latest eligible package is not newer than installed |
| Appliance update available | A newer eligible verified bundle exists |
| No appliance release published for this channel | The query succeeded but no eligible publication exists |
| Check failed | Network, API, validation or package verification failed; read the detailed message |

The latest check time, release channel, installed version, eligible version and result are shown in the appliance software card. Check the [GitHub releases](https://github.com/jamesvcc/qFT8PiBridge/releases) independently when diagnosing a discrepancy.

A published package must have the expected asset name and API-provided SHA-256 digest. The digest detects mismatched content; it is not an independent signing key. A missing or invalid bundle is a genuine error.

## Install an update

Choose the required control: **Update qFT8**, **Update Trixie** or **Install appliance release**. **Update everything** processes the available channels; during initial commissioning, individual upgrades make it easier to isolate failures. APT uses ordinary upgrades with no removals, not a distribution migration.

Follow the maintenance log, package list and independent appliance update status. A job accepted message does not mean installation succeeded. During a service restart the portal can disappear briefly; reconnect and inspect the final result. Reboot only if required and while idle. The reboot marker is advisory, not a guarantee that no reboot is needed.

New installations default to no automatic upstream qFT8 installation. Existing preferences are retained; when enabled, the controller requests an update on a new home connection. The preference is configurable in Settings. Appliance release upgrades are not automatic merely because a new package is published.

## Migrate an earlier development installation to 0.95 RC

!!! important "Use the new local entry point for this migration"
    The former 1.0.0-rc.x tags belong to the development history. The old updater considers 0.9.0-rc.1 older, so migrate locally from a fresh tagged checkout. Do not run the fresh installer over an existing appliance.

From your normal SSH account:

```bash
git clone --branch v0.95.0-rc.1 https://github.com/jamesvcc/qFT8PiBridge.git ~/qFT8PiBridge-0.95
cd ~/qFT8PiBridge-0.95
sudo bash migrate.sh
```

If the checkout has local modifications, resolve them deliberately; do not force a reset or overwrite private configuration. The script builds the compatibility distribution from canonical source and installs the appliance software without replacing the saved home profile, configuration, telemetry or upstream executable.

The new updater requires the relevant static unit definitions to match those in the bundle. If a unit migration is reported as required, stop and investigate the mismatch. Do not bypass the check by blindly replacing service files. Earlier installations should first follow their documented upgrade path to rc.2.

## How version switching works

The stable helper path `/usr/local/lib/qft8` becomes a symbolic link to a complete root-owned release directory under `/usr/local/lib/qft8-releases`. Linux renameat2 can atomically exchange the legacy directory and a link on the same filesystem. Subsequent updates stage files, validate code, flush the staged tree and atomically replace the active pointer. A previous-release pointer is retained for rollback. If the filesystem cannot support the legacy exchange, the updater refuses the unsafe migration.

After activation the updater checks the relevant systemd services, HTTP health route and fresh telemetry over a brief continuous healthy interval. This is operational software validation, not CAT, PTT, audio or SWR verification. Physical power-loss behaviour remains unqualified.

Inspect the current state:

```bash
ls -ld /usr/local/lib/qft8
ls -l /usr/local/lib/qft8-releases/previous
cat /usr/local/lib/qft8/APPLIANCE_VERSION
systemctl status qft8-controller qft8-status qft8-admin qft8-health --no-pager
```

If a fresh or legacy installation has not yet migrated, the releases directory or previous link may not exist. This does not by itself mean a software failure.

## Roll back appliance software

Rollback affects appliance code, not OS packages, upstream qFT8, settings or telemetry.

1. Stop TX and finish maintenance. Confirm the previous version exists.
2. Select **Maintenance → Restore previous appliance**. Confirm the operation.
3. Allow the services to restart, reconnect and verify the version and health.
4. Recheck network connectivity, UTC, USB inventory and actual radio operation.

If the portal is unavailable but SSH works:

```bash
sudo python3 /usr/local/lib/qft8/console/appliance.py rollback
```

A rollback selects the previous complete release; older recovery implementations may restore the original real directory. A rollback from the previous software can change which features are available. If no previous release exists or the rollback fails, retain the existing state and inspect the logs before attempting another change. Do not remove the active directory manually.

## Recover an unsuccessful update

Use the [troubleshooting guide](manual/troubleshooting.md) for the correct network recovery marker procedure and diagnostics. Check the independent appliance job and service journal. Keep external power connected. If there is a persistent boot or storage failure, restore from a known-good backup rather than guessing at on-disk changes.

A candidate package does not become stable simply because it can be installed. Complete the [commissioning checklist](BUILD.md) for the physical appliance.

## Interrupted appliance activation (0.95 RC)

Use the local SSH upgrade path for the first 0.95 RC migration. The new script provisions a root-owned, version-independent recovery helper and enables `qft8-recovery.service`. This service runs at boot before the appliance services. The updater records its intended activation and old version in a durable journal before switching pointers, and removes the journal only after sustained software health checks. If activation is interrupted, the helper attempts to restore the previous code and pointer state at next boot.

Verify the helper after installation:

```bash
systemctl is-enabled qft8-recovery.service
journalctl -u qft8-recovery -b --no-pager
```

If the independent service is missing, install it locally while idle:

```bash
sudo python3 /usr/local/lib/qft8/console/appliance.py enable-recovery
```

If recovery is required and SSH is available, first stop transmitting and ensure maintenance is idle. Inspect the recovery journal and service log, then run:

```bash
sudo python3 /usr/local/lib/qft8-recovery.py recover
sudo reboot
```

Do not manually delete activation.json or the active directory. If recovery reports an ambiguous state, retain the storage and obtain local recovery assistance. The appliance activation journal protects code activation. The upstream binary update now separately journals executable and version replacement in /opt/qft8/update-intent.json, and boot recovery can restore the preceding binary and version. Explicit rollback also has a transaction journal; APT transactions remain outside that guarantee. Do not delete either journal manually. Physical power-loss tests remain outstanding.

## Private configuration backup and restore

The local administrative tool can create a private, mode-0600 archive of controller.conf, bridge.env and appliance.json when present. The archive contains credentials; it is not encrypted. Store it on protected storage, never in Git or an issue.

```bash
cd ~/qFT8PiBridge
sudo python3 scripts/manage.py backup /var/backups/qft8-private.tgz
sudo python3 scripts/manage.py restore /var/backups/qft8-private.tgz
```

The restore command without `--apply` validates archive members and describes the plan. Use only a trusted backup from the same appliance, with the corresponding NetworkManager profiles still available. To apply the restore while idle, add `--apply`; the tool first creates a local backup of the previous appliance configuration. Reboot and verify the radio, network and protective settings. This is not a complete OS or network backup; NetworkManager profiles, hostname, watchdog systemd drop-in, telemetry, upstream binary and OS packages are excluded. Keep a separate secure OS backup for disaster recovery.

## Retire the appliance

A local retirement command can stop and disable project services, without deleting OS packages, credentials, network profiles or hardware overlays:

```bash
sudo python3 scripts/manage.py retire
sudo python3 scripts/manage.py retire --apply
```

Run only with local access, stable power and TX disabled. The first command is a plan. The second requests service retirement; verify the result. It is not a complete uninstall or factory reset. A full removal procedure needs a verified inventory of changes and is not yet implemented.

## Manifest-format migration (0.95.0-rc.1)

The assurance remediation changes the exact archive allowlist to include LICENSE, THIRD_PARTY.md and MANIFEST.json. Older 0.9.0-rc.1 or earlier portal updaters cannot install this format directly. Use a reviewed checkout of the new release and `sudo bash update-dashboard.sh` once, while idle, on external power, after backing up the SD card and private configuration. The local migration refreshes the independent recovery unit and its service drop-ins; verify after reboot. Do not use the fresh installer on an existing appliance. Existing automatic-update preferences are preserved. Subsequent packages use the new manifest validation.

For independent artifact provenance verification on a workstation with a current GitHub CLI, run `bash scripts/verify-release.sh qft8-pibridge.tar.gz`. SHA-256 and file manifests alone do not establish independent publisher trust. The beta-ready updater requires successful on-device GitHub CLI attestation verification for downloaded appliance archives before extraction or activation. Provision a trusted current GitHub CLI at /usr/bin/gh or /usr/local/bin/gh using an independently verified administrator-controlled package or binary. Stock Trixie versions may lack the command. Missing, outdated or failing verification blocks remote appliance installation; it does not fall back to digest-only verification. No automatic verifier bootstrap is introduced. Explicit local migration remains a separate trust boundary: verify the published archive and corresponding tagged checkout on a trusted workstation before running the local installer. Physical ARM64 verification, resource use and failure behaviour remain beta qualification items.

### Restore selected host configuration after retirement

For a fresh installation made with the assurance-remediation installer, `/var/lib/qft8-install/host-state.json` records selected original and post-install configuration files. Run `sudo python3 scripts/host_state.py restore` to preview. After retiring the appliance services, add `--apply` only if the plan is correct. This restores the recorded boot configuration, module and journal files only when they still match their installed fingerprints; later user edits are preserved. It does not remove packages, users, network profiles, credentials, installed software or restore the hostname. Older installations have no such baseline. Do not assume this is a complete uninstall.

## Portable manuals (from 0.95.0-rc.2)

The appliance package includes the PDF and EPUB generated for the exact release version. Existing 0.95.0-rc.1 installations can update through Maintenance → Check appliance release → Update appliance; the archive member list and manifest schema are unchanged. The local installer and local update wrapper obtain the two exact-version public release assets and verify their GitHub SHA-256 digests before building. Use a published tagged checkout; unpublished development versions cannot obtain these downloads. After an appliance update, open User manual and select PDF (A4) or EPUB. Rollback restores the previous edition; rc.1 has HTML only.

For rc.2, the appliance updater installs the missing signed distribution package pulseaudio-utils if needed before activating the new appliance. This additive OS dependency is retained on appliance rollback. Finish QSOs and connect to home Wi-Fi before upgrading.

rc.4 changes automatic USB-return bridge restart to opt-in. Review Advanced installation settings after upgrade; manual audio recovery remains available. Commissioning records remain stored but are not automatically applied to a different appliance version, upstream version or preferred radio label.

## Opt into 1.0 public testing beta

Existing RC installations do not discover beta tags. With TX disabled, reliable external power, local SSH access and a recoverable SD backup, first verify the published archive provenance and tagged source independently. Then use the exact beta checkout:

```bash
git clone --branch v1.0.0-beta.1 https://github.com/jamesvcc/qFT8PiBridge.git ~/qFT8PiBridge-beta1
cd ~/qFT8PiBridge-beta1
sudo bash migrate.sh
```

Check the active version and recovery service, reboot while idle, and re-commission the station. Live migration and rollback on ARM64 are beta test targets, not proven outcomes. The remote updater requires a trusted current GitHub CLI; do not bypass verification if it fails. Keep the previous SD backup until physical qualification succeeds.
