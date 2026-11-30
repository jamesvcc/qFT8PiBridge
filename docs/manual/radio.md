# Radio integration

The appliance runs the official qFT8 bridge. The upstream executable is responsible for radio communications; the management console deliberately does not take control of the CAT or audio interface.

![The upstream bridge owns CAT and audio; the web console reads passive inventory only.](../assets/radio.svg)

## Radio and interface reference

The preferred-radio list and USB identification heuristics are useful descriptions, not a certified compatibility list.

| Radio | Typical arrangement | What to verify |
|---|---|---|
| QRP Labs QMX / QMX+ | Direct USB audio and CAT | Correct cable, input/output, firmware and operating mode |
| QRP Labs QDX | Direct USB audio and CAT | Correct band, audio and control |
| Icom IC-7300 Mk II | USB interface | Correct USB audio routing, CAT configuration and data mode |
| Xiegu G90 with DE-19 | DE-19 interface | Correct cabling, drivers/audio and control in qFT8 |
| PebbleHF | Appropriate audio/control interface | Actual available functions and hardware-specific setup |

Use the radio manufacturer and qFT8 documentation for exact CAT parameters, transmit levels, firmware and modes. A USB name may be generic, so automatic identification is not definitive.

## Before transmitting

- Inspect the USB connection. On Pi Zero, the USB OTG/data port is separate from the power input. A charge-only cable cannot carry radio data.
- Supply the radio from its own suitable power source; do not rely on the Pi UPS to power the rig.
- In **Radio & system**, verify that serial and audio candidates match the intended device.
- Connect the operating qFT8 client using the bridge name and bridge password. Follow the upstream client instructions for bridge discovery and configuration.
- Confirm receive audio, waterfall/decodes and frequency reporting in qFT8. Check that UTC is correct in both the client and Pi.
- With a suitable antenna or rated dummy load and legal operating conditions, verify controlled transmit, RF power and SWR. Keep the rig within its limits.

!!! warning "TX_VOLUME is not RF output power"
    The installer passes `TX_VOLUME` to the official qFT8 executable as a transmit audio-volume parameter. The default is 100; verify the correct value for your radio/interface. It does not set RF output in watts. Incorrect audio drive may cause poor signals or inappropriate output. Set and verify RF power on the radio.

## Interpret the console

**Detected** means a USB serial candidate matched the inventory. USB audio **Capture & playback detected** means corresponding kernel devices exist. Advertised sample rates, when exposed by the kernel, are descriptive. None proves the actual audio path, CAT, PTT, frequency or SWR.

The configured radio name in Settings is a manual label. The console does not program the radio, adjust its RF power, or read its live CAT state. Avoid opening a second program that competes for the serial or audio interface.

## USB disconnect and reconnect

If the cable disconnects, stop TX immediately. Reconnect the correct cable and allow the controller to detect changed serial candidates. If explicitly enabled, it may restart the bridge when a radio reappears, provided maintenance locks permit it. Automatic recovery is disabled by default. Reconnect the qFT8 client and repeat receive/control checks. If recovery does not occur, consult [Troubleshooting](troubleshooting.md) before restarting services.

For qFT8 operating application details, consult [the upstream project](https://github.com/lquesada/qFT8) and [qFT8 manual](https://qft8.com/manual/).

### Recovery and commissioning

Automatic recovery is opt-in through Advanced installation settings. USB serial arrival is debounced and restart attempts are rate-limited. The controller defers recovery when an established TCP session is visible or socket inspection fails; this is a conservative check, not proof of TX state and does not detect UDP-only sessions. Disable TX before reconnecting. Use the explicit recovery action while idle if audio needs reinitialising. The Settings commissioning checklist saves operator checks on the appliance with the appliance version, upstream version, preferred radio label and timestamp. Previous results are not preselected when those identifiers differ. This does not identify the physical radio or validate unchanged hardware. No radio profile is certified by enumeration alone.
