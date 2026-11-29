# Networking and connectivity

The appliance is designed to run both with Internet access and on an isolated local wireless network.

![Home Wi-Fi and portable hotspot connection paths.](../assets/network.svg)

## Home-first selection

At boot, the network selector checks the configured infrastructure profile. If it is already connected with IPv4, it leaves it alone. Otherwise it attempts that profile, with the configured timeout, and then attempts the portable hotspot. The controller checks for loss of a usable connection and may recover the hotspot. It does not continuously roam back to the home network once it has fallen back.

The hotspot is the NetworkManager profile `qft8-hotspot`. Its default gateway/portal address is `192.168.50.1`. An existing home profile is deliberately preserved. The SSID visible on the client can differ from the internal profile name.

## Switch networks deliberately

**From the portal:** open **Maintenance** and choose **Force hotspot** or **Join home Wi-Fi**. Accept the confirmation only after stopping TX. The browser may lose connection while the Pi changes WLAN; this is expected. Rejoin the appropriate network and reopen the portal using the new IP or hostname.

**From the reference TFT:** hold button A for approximately three seconds. If the home connection cannot be established, the controller attempts the hotspot. Maintenance locks and the recovery marker can inhibit switching.

!!! note "A network is not the same as Internet access"
    An active home profile and IPv4 address establish a local connection, not guaranteed Internet reachability. A captive portal, failed DNS or upstream outage may prevent NTP and downloads.

## Identify the correct address

On the Pi:

```bash
hostname
nmcli -g GENERAL.CONNECTION,IP4.ADDRESS device show wlan0
ip -4 addr show wlan0
```

Replace `wlan0` if configured differently. In hotspot mode, use the configured AP address; in home mode, use the current DHCP address. Hostname resolution via `.local` depends on mDNS support on the network and client.

## Change the saved home network

Do not enter Wi-Fi passwords into the web console. Set up a new infrastructure profile locally using Raspberry Pi OS tools, for example the interactive `nmtui` utility if installed. Use local access or a safe alternative connection if changing the currently active network. Verify the desired profile has IPv4 and works before adopting it.

In the repository checkout, the commissioning script adopts an existing profile without switching the current connection:

```bash
cd ~/qFT8PiBridge
sudo bash update-commissioning.sh 'Your existing profile name'
```

Use the **profile name**, not necessarily the SSID. This script changes the saved controller configuration, preserves a backup and does not upgrade software. Reboot when idle to apply the change. Keep the recovery instructions available.

## Recovery mode

If the custom switching mechanism prevents access, use the `qft8-recovery` marker. It disables the appliance's automatic network selection/recovery; Raspberry Pi OS then manages its existing profiles. It does **not** create a new working profile or guarantee SSH access.

Follow the full procedure in [Troubleshooting](troubleshooting.md). Remove the marker after repairing the configuration so normal portable operation resumes.

## Local administration

From the release checkout, `sudo python3 scripts/manage.py networks` lists saved profiles and their autoconnect priorities without exposing passwords. To change the Pi hostname, preview with `sudo python3 scripts/manage.py hostname qft8-new`, then repeat with `--apply` while idle. Reconnect using the new hostname or actual IPv4. Use NetworkManager locally to add or change credentials, and the commissioning script to adopt an existing home profile. The appliance still selects one designated home profile; OS profile priorities are not a multi-home appliance failover algorithm.
