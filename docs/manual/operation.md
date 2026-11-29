# Everyday operation

This chapter covers the normal sequence from power-on to an FT8 session and safe shutdown. It assumes installation and commissioning are complete.

## The five-minute operating sequence

1. Power on the Pi using the approved UPS or supply, and allow it to finish booting.
2. Connect the phone, tablet or computer to the same WLAN as the Pi.
3. Open the management console and check **Overview** for fresh data, bridge status, radio candidates and power.
4. Open **Time & sync** and establish confidence in UTC. Keep TX off while adjusting a clock.
5. Open qFT8, connect to the named bridge using its separate password and verify receive, CAT, frequency, power and SWR before transmitting.

The management console and the qFT8 application may be open on the same device. The console does not initiate QSOs.

## At home

The appliance prefers its saved infrastructure Wi-Fi profile. The Pi and client must be able to communicate on the same LAN (guest-network isolation may prevent this).

Open `http://qFT8.local:8080/` or the current IPv4 address shown on the TFT. Use your actual hostname if different. Connect the qFT8 client to the bridge using upstream instructions. Internet NTP and upstream software updates are available when connectivity and DNS work.

Automatic qFT8 updates are off by default for new installations. If enabled, a new home-network connection can trigger an update and restart the bridge. Before a time-critical operating session, allow maintenance to complete or disable **Check and install qFT8 updates on home Wi-Fi** in **Settings**.

## In the field

If the saved home profile cannot obtain IPv4, the appliance attempts its own hotspot. This is normal behaviour when travelling. Wait for the home connection attempt and hotspot activation; the default client connection timeout is 45 seconds, plus network/boot overhead.

1. Select the configured hotspot SSID in the client device's Wi-Fi settings.
2. Enter the hotspot WPA password. If the device warns that the network has no Internet, remain connected to it.
3. Open `http://192.168.50.1:8080/` (or the configured AP address).
4. Check the network mode, radio inventory and battery. Establish UTC using your device or another suitable source.
5. Connect qFT8 to the local bridge.

Internet is not required for local bridge operation, browser clock transfer or the bundled manual. Open **User manual** in the console (default portable URL `http://192.168.50.1:8080/manual/`). Software downloads, Internet NTP and remote services require a suitable upstream connection.

## The physical display

Button A is GPIO23; button B is GPIO24. The reference controller cycles through six pages:

| Page | Contents |
|---|---|
| Station | Bridge status, serial candidate, network mode, IPv4 |
| System health | Processor load, RAM, temperature and processor frequency |
| Storage and WLAN | Disk space, Wi-Fi and update information |
| Portable power | Approximate accumulated discharge, warning and shutdown state |
| UTC clock | Current UTC date/time and last manual correction source |
| Connection | Network mode, address and portal port; optional URL QR |

| Action | Behaviour |
|---|---|
| Brief A press (approximately 50–1,000 ms) | Next page; if dimmed, first press wakes the display only |
| Hold A for approximately 3 seconds | Request a network switch; reconnect on the new network |
| Hold B for approximately 5 seconds | Request orderly shutdown |
| Intermediate A hold | No page or network action |

During software maintenance, physical shutdown and network switching are deferred when the maintenance lock is held. If the display says **MAINTENANCE BUSY**, do not repeatedly press buttons; wait for the operation to finish and verify its status. Update progress may temporarily replace the normal page.

The optional connection QR contains the portal URL, not Wi-Fi credentials. To install QR support on the Pi while idle and connected to the Internet:

```bash
sudo apt install python3-qrcode
sudo systemctl restart qft8-controller
```

## End a session

Finish the QSO and disable TX. Close the qFT8 operating session. Confirm maintenance is idle.

For the reference build, hold B for five seconds. From the portal choose **Maintenance → Shut down appliance** while idle. For headless operation, SSH is also available:

```bash
sudo systemctl poweroff
```

Wait for the Pi to halt before removing power or using the UPS power switch, following the UPS manufacturer's instructions. The TFT may stop updating before all storage writes are complete. A Linux shutdown does not necessarily disconnect the UPS battery or remove board power.

The portal's **Reboot appliance** button is a restart, not a power-off control; use **Shut down appliance** instead. Do not use it to end a portable session.

## Field quick reference

| Task | Action |
|---|---|
| Connect away from home | Join configured hotspot; open its IP on port 8080 |
| Verify UTC | Time & sync → Measure clock difference |
| Confirm radio | Check passive inventory; verify receive/CAT/TX in qFT8 |
| Read instructions offline | User manual, or contextual help on the active tab |
| Preserve battery | Select Portable preset, review and save; verify endurance independently |
| Finish operating | Finish QSO, disable TX, check maintenance idle, request orderly shutdown |
| Fault recovery | Use Troubleshooting before changing the system |

**Why does a detected radio still not work?** Detection is passive kernel inventory. Check the actual qFT8 client, audio, CAT and radio settings. **Why is there no Internet on the hotspot?** Local operation intentionally does not require it. **Why is an update unavailable?** The appliance must be on the configured home profile with Internet; its release channel must contain an eligible package.
