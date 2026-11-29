# Compatibility matrix

Software profiles are not a substitute for hardware testing. Record tests in [commissioning](../docs/BUILD.md). None of the following entries constitutes a certified combination.

| Configuration | Status | Evidence required |
|---|---|---|
| Pi Zero 2 W / WH + Mini PiTFT + UPS HAT C | Reference, commissioning pending | Complete C01–C23 as applicable |
| Pi Zero 2 W headless | Experimental | Clean install, USB, network and recovery |
| Pi 4 headless | Experimental | Same, on actual Pi 4 |
| Pi 5 headless | Experimental | Same, on actual Pi 5 |
| DS3231 | Optional, unqualified | Clock retention and Linux detection |
| Other display/UPS, Pi 3, GPS, Ethernet | Not qualified or explicitly supported | Driver and hardware testing before claiming support |

| Radio/interface | RX | CAT | Controlled TX | Reconnect |
|---|---|---|---|---|
| QMX | Not recorded | Not recorded | Not recorded | Not recorded |
| QMX+ | Not recorded | Not recorded | Not recorded | Not recorded |
| QDX | Not recorded | Not recorded | Not recorded | Not recorded |
| IC-7300 Mk II | Not recorded | Not recorded | Not recorded | Not recorded |
| G90 / DE-19 | Not recorded | Not recorded | Not recorded | Not recorded |
| PebbleHF | Not recorded | Not recorded | Not recorded | Not recorded |

For each test, record date, appliance and upstream versions, radio firmware, interface, operating mode, supply, result and limitations. A process or device appearing in the console is not proof of radio function.
