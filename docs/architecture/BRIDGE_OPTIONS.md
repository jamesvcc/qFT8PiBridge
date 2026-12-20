# Dedicated bridge option coverage

**Target 3.50 · partial evidence · blocked for complete coverage.** The [release record](https://api.github.com/repos/lquesada/qFT8/releases/assets/907510189) identifies qFT8-v3.50-bridge.jar, 1,231,381 bytes, SHA-256 `fc9256d680edb709442c2480ecfd7f987fdf5f81cba1c9a91d4b842cc181dbf0`. The asset metadata and [manual](https://qft8.com/manual/) were available. The binary and its exact help text were unavailable. A published checksum is not a signature. The [download page](https://qft8.com/) distinguishes this distribution from the full application. Do not infer option parity from a different executable.

Evidence codes refer to the manual’s bridge command-line and minimal JAR sections (M), information server section (I), the appliance service, installer and worker (A), or reported older tests (H). M and I establish documentation only. A describes actual wrapper use. H needs verification against 3.50. All unlisted upstream bounds, defaults, repeatability, exclusions and version ranges remain unknown. No repetition is allowed by the profile. Runtime changes require a bridge restart. Only arguments labelled editable in this table enter the profile. No option below authorises direct radio operation.

| Syntax | Kind | Upstream meaning and default | Appliance policy, control and validation | Evidence |
|---|---|---|---|---|
| `--name TEXT` | editable | Discovery name, default qFT8 bridge | Text, 1–64 ASCII letters, digits, spaces, dot, underscore or hyphen. Reject blank or leading hyphen on change. Installer suggests hostname with qFT8 prefix as needed. Identity may be private. | M A |
| `--tx-volume N` | editable | Required drive percentage, integer 1–100 | Numeric stepper, explicit commissioning with physical RF inhibition and disconnected clients. No generic default. | M A |
| `--password TEXT` | credential | Replaces generated password | Never pass secrets in arguments. Separate protected field uses QFT8_BRIDGE_PASSWORD via private file. See [password rules](SETTINGS.md#passwords). Confirm login on target version. | M A |
| `--show-password` | diagnostic | Prints stored secret | Excluded from console and logs. Replace a lost credential instead. | M |
| `--new-password` | one-shot | Generates a new secret | Excluded to avoid competing with managed password override. | M |
| `--allow-outside-lan` | prohibited | Enables external access, off | Fixed off under trusted LAN policy. | M |
| `--from-anywhere` | prohibited | Alias for external access | Fixed off for the same reason. | M |
| `--bind ADDRESS` | pending | Restricts listener, default all interfaces | Omitted. Requires local address discovery and failover qualification during hotspot transitions. | M |
| `--only TEXT` | pending | Filters shared device names | Omitted. Needs tested matching semantics and verification against renames and ambiguous devices. | M |
| `--sdr` | pending | Receive-only SDR support | Omitted. Exact syntax and ownership implications unverified. | M |
| `--info-port N` | fixed | API port, disabled by default | 13502 only, distinct from bridge port 13498. Required for local health checks. | I A |
| `--info-access device\|local\|anywhere` | fixed | API audience, default local | Device only. No network publication of status. | I A |
| `--info-key KEY` | credential | Read key, mandatory for anywhere with minimum length 8 | Omitted. No external audience. Secret must never enter argv. | I |
| `--info-https` | fixed | Enables TLS for API | Omitted. Existing collector expects HTTP on loopback. | I |
| `--version` | diagnostic | Prints version | Installer verifies staged version. No user input. | A |
| `--help` | diagnostic | Lists supported options | Offline review only. Never expose a free-form command. | M |
| `--addresses` | candidate | Lists local addresses on full application | Dedicated support unverified. Never publish private addresses via an automatic diagnostic. | M |
| `--list-devices` | candidate | Device enumeration reported on 3.49 | Dedicated 3.50 support unverified. Avoid parallel radio access. | H |
| `--bridge` | wrapper | Selects bridge in full application | Compatibility launcher removes the initial switch. Do not send it to dedicated JAR. | M A |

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
