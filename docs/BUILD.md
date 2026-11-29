# Build and commissioning

Commissioning demonstrates that a particular assembled appliance behaves as expected before it is relied on in the field. The tests in this chapter complement the automated software tests; they are not a certification.

If you are building a new appliance, start with [Hardware and assembly](manual/hardware.md) and [Installation and first start](manual/installation.md). If you are updating an existing appliance, start with [Updates and recovery](UPDATES.md).

## Record the test configuration

Complete a record for each hardware build or significant change:

| Item | Record |
|---|---|
| Appliance version | |
| Upstream qFT8 version | |
| Pi model and hardware profile | |
| OS release and architecture | |
| Display, UPS and cell revision/capacity | |
| Radio, firmware and interface | |
| Power supply and storage card | |
| Test date and operator | |
| Result and outstanding defects | |

Retrieve the installed versions using:

```bash
cat /usr/local/lib/qft8/APPLIANCE_VERSION
cat /opt/qft8/VERSION
dpkg --print-architecture
grep '^VERSION_CODENAME=' /etc/os-release
```

Do not include passwords or private network identifiers in a shared commissioning record.

## Acceptance sequence

Use a suitable bench supply, keep TX disabled except for controlled radio tests, and retain a recovery route. Record the actual result, not simply that a command ran.

| ID | Test | Expected result |
|---|---|---|
| C01 | Cold boot on home Wi-Fi | Existing infrastructure profile connects with IPv4; console reachable |
| C02 | Boot away from home Wi-Fi | Portable hotspot activates after bounded home attempt; local client connects |
| C03 | Force hotspot and rejoin home | Correct network change; expected browser interruption; access restored |
| C04 | Reference TFT and buttons | Orientation correct; six pages; short A cycles, long A switches, long B requests halt |
| C05 | Backlight timeout | First brief press after dimming wakes only; zero means always on |
| C06 | Receive path | qFT8 client connects; audio and FT8 receive work with verified UTC |
| C07 | Controlled transmit | CAT/frequency, PTT, RF output and SWR verified independently; no unexpected TX |
| C08 | USB reconnect | Radio inventory changes; bridge recovery works while idle; client reconnects |
| C09 | Browser time transfer | Read-only comparison, confirmed correction and residual verified against trusted UTC |
| C10 | NTP recovery | OS converges when Internet returns; provenance and status understood |
| C11 | Optional RF correction | Client's signed correction independently verified; no whole-slot ambiguity |
| C12 | Optional RTC | Linux detects RTC; correct retention after complete power loss |
| C13 | UPS readings | Voltage and signed current agree with independent reference under charge/discharge |
| C14 | Endurance estimate | Compare actual discharge duration with estimate; calibrate nominal capacity conservatively |
| C15 | Optional low-voltage halt | Sustained threshold produces orderly halt before hardware cutoff; supervised |
| C16 | Optional watchdog | Device exists; manager configuration verified after reboot; recovery route tested |
| C17 | Release checks | Empty/current/available/error outcomes clearly distinguished |
| C18 | Individual updates | Each channel completes and relevant services recover; external power present |
| C19 | Appliance migration and rollback | Version path, service health and prior version verified; configuration remains intact |
| C20 | Maintenance interlock | Physical WLAN/shutdown requests are deferred during a controlled maintenance lock test |
| C21 | Settings export/import/reset | Non-secret settings restored correctly; private credentials remain intact |
| C22 | Recovery marker | Custom switching bypassed; saved OS profile accessible; marker removed afterwards |
| C23 | Enclosure | Clearance, insulation, ventilation, controls and cable strain relief verified |

!!! danger "Do not test by cutting power during a real update"
    Power-loss recovery qualification belongs on a sacrificial test card or dedicated bench appliance with a recoverable backup. Do not deliberately corrupt the working station. Never test watchdog or battery cutoff while transmitting.

## Commission the radio separately

The portal's device and service checks are passive. Verify the actual upstream qFT8 receive and transmit functions on the intended radio and interface. Use the manufacturer's instructions, a suitable antenna or rated dummy load and lawful operating conditions. The bridge cannot be signed off solely because its process is active.

## Commission optional power protection

Leave automatic shutdown and the watchdog disabled until the appropriate tests above pass. Confirm that the actual battery and UPS protection characteristics permit an orderly halt before choosing thresholds. For detailed procedures, see [Power and battery](manual/power.md). A successful supervised battery test on one cell does not establish safe behaviour for every cell or load.

## Acceptance and defects

Classify each item as **Pass**, **Fail**, **Not applicable**, or **Not tested**. A failed or untested safety-critical or recovery test must remain an explicit limitation. Document the reproduction steps, observed and expected results, software versions and any mitigations. Do not enable optional protective controls whose acceptance checks have not passed.

Keep the release-candidate designation until the reference hardware, radio operation, migration and recovery have been physically commissioned. A passing GitHub Actions run is software evidence, not a substitute for this checklist.
