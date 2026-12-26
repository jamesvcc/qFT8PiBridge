# Dedicated bridge option coverage

The owner's 21 December 2026 Linux ARM64 capture of the installed 3.50 dedicated JAR matched the [asset record](https://api.github.com/repos/lquesada/qFT8/releases/assets/907510189), SHA-256 `fc9256d680edb709442c2480ecfd7f987fdf5f81cba1c9a91d4b842cc181dbf0`. The two help reports establish names and syntax. They do not establish which receiver combinations work. The application accepts validated settings and uses individual arguments. Shell input is never accepted.

| Argument | Kind | Console behaviour |
|---|---|---|
| `--name TEXT` | editable | Discovery name, 1–64 simple characters. |
| `--tx-volume N` | editable | Commissioned 1–100% audio level, preserved for both modes. |
| `--password TEXT` | credential | Passwords writes a protected QFT8_BRIDGE_PASSWORD override. |
| `--show-password` | action | Confirmed one-shot reveal of the active managed override for 15 seconds. |
| `--new-password` | action | Generate and activate a random managed replacement. The JAR's separate saved password is not used to manage the override. |
| `--port N` | profile | TCP control and UDP audio, default 13498. |
| `--bind ADDRESS` | profile | Empty for all, localhost or IP. Check reachability on hotspot change. |
| `--no-discovery` | profile | Clear Advertise to clients to stop discovery on UDP 13499. |
| `--no-encryption` | confirmed | Both ends must agree. Audio and control traffic become readable. |
| `--allow-outside-lan` | confirmed | Wider bridge scope on every start. No console exposure or port forwarding. |
| `--from-anywhere` | alias | Same control as allow-outside-lan. |
| `--local-only` | alias | Local default when the wider scope switch is off. |
| `--max-tx-seconds N` | profile | Continuous TX limit. Appliance range 1–86400, default 600. |
| `--serial-port PATH` | profile | Up to 32 distinct Linux serial device paths. |
| `--only TEXT` | profile | Up to 32 distinct filters. Empty shares all. |
| `--sdr SPEC` | profile | Receiver, optional host and port, then comma-separated modifiers. Radio filters remain saved. |
| `--info-port N` | profile | Default 13502. Both configured ports must be distinct, 1024–65535 excluding 8080 and 13499. |
| `--info-access WHO` | confirmed | Device by default. Confirm local or anywhere. Anywhere needs a key. |
| `--info-key KEY` | credential | QFT8_INFO_KEY via protected environment. Collector sends a bearer header. |
| `--info-https` | profile | Pin the local service certificate at startup. HTTP console unchanged. |
| `--list-devices` | diagnostic | Confirm, check idle, stop, inspect saved filters as bridge user, restart and verify. |
| `--version` | diagnostic | Read installed version in a temporary home. |
| `--help` | diagnostic | Display bounded command help. SDR help uses --sdr help. |
| `--bridge` | wrapper | Only the compatibility launcher consumes this historical switch. |

## Dedicated 3.51 review

The 23 top-level options above are unchanged in the actual 3.49, 3.50 and 3.51 dedicated help reports. 3.51 SHA-256 and isolated runtime evidence are in [the capability register](RADIO_TELEMETRY.md). New nested modifier `serial=NUMBER` appears in 3.51 normal help; it is not listed in its SDR-only help. An isolated `--sdr rtl-usb,serial=FIXTURE01` parsed in 3.51 and was rejected by 3.50. This verifies syntax, not reception or physical device selection. The profile field `sdr_serial` defaults to empty and accepts at most 64 ASCII letters, digits, period, underscore and hyphen (first character alphanumeric); the UI limits it to USB RTL and Airspy receivers, with Airspy hardware qualification pending. Restart and ordinary commissioning safety checks apply. Empty values are omitted in stored JSON. Clear the selector before changing to an unreviewed bridge or older appliance. The existing managed configuration and credential separation remain unchanged.

## Receivers and persistence

The 22 receiver identifiers are rtl-net, kiwi, hpsdr1, airspy-net, remote-host, hpsdr2, tci-iq, netsdr, flex-rx, rtp-iq, web-audio, web-wide, app-server, rtl-usb, airspyhf-usb, airspy-usb, hackrf-usb, hydrasdr-usb, r8600-usb, sdrplay, pluto and soundcard-iq. Options are gain=DB or auto, ppm=N, rate=N, hf-direct, centre=KHZ, swap, input=NAME, dial=HZ and bias-tee. Unsupported combinations can fail when a client opens the source. Do not assume a listener proves reception.

The existing root-only /etc/qft8-appliance/bridge.env stores BRIDGE_OPTIONS as single-quoted compact JSON alongside the original name, volume and audio values. QFT8_INFO_KEY is private. The separate bridge-password.env remains authoritative. The boot helper publishes a root-owned 0640 collector record in /run/qft8-bridge-api.json, including the private API key when set. Do not share these files. New ports apply to status, socket checks, installation and maintenance. Legacy ports remain defaults. Only the managed unit is migrated at first extended apply. Custom overrides require local review.

The bridge profile POST limit is 15872 bytes, the corresponding socket limit 16384 bytes. Other operations keep their former limits. Apply binds the current and previous profiles to the confirmation. Restrict access to a private LAN. Any console user can confirm a reveal over clear HTTP. Do not share raw responses. Only the bridge password can be revealed. Credentials are omitted from exports, diagnostic command arguments and general status. API HTTPS does not secure the console.

## Reconcile a verified distribution

On an isolated non-radio test machine with a licensed copy of the exact JAR, use an unprivileged account with an empty home, no credentials, network or attached hardware. Check the digest above before running any code. From the repository root, with the reviewed JAR at /tmp/qft8-review/bridge.jar, run the following.

```bash
cd /tmp/qft8-review
sha256sum bridge.jar
```

After matching the digest, use the isolated test machine to capture help and version.

```bash
timeout 10s java -jar bridge.jar --version
timeout 10s java -jar bridge.jar --help > help.txt 2>&1
```

From the repository root compare the captured help with the table.

```bash
python3 tests/test_bridge_options.py /tmp/qft8-review/help.txt
```

The audit emits JSON. Exit 0 means matching option names only. Exit 1 indicates a difference, exit 2 invalid input. Inspect both missing and added flags, defaults, changed syntax, aliases and semantics manually. No command modifies the appliance. Do not auto-enable newly discovered flags. Retain the installed configuration until each difference has been reviewed with regression fixtures.
