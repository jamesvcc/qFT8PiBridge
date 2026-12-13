# Bridge maintenance

The single-port, no-login console shows systemd process status and passive TCP listener/established connection counts at port 13498, the commissioned qFT8 3.46 bridge port. A port-level observation does not verify ownership, qFT8 session state, CAT, audio or transmission. The browser stores a proposed name and TX audio level (1–100, not RF watts), with previous-proposal restore. No default audio level is assumed. Proposals never automatically activate, including after reboot.

On a physically attended, idle station, use the installed root-owned command:

```bash
sudo python3 -I /opt/qft8-appliance/current/src/qft8_appliance/bridge.py show
```

Use the current revision printed by show in the browser-generated apply command. The command previews old and new values and requires interactive confirmation after physically inhibiting RF transmission, disabling TX and disconnecting all clients. The local tool uses the existing installer lock, validates the exact environment fields, preserves the PipeWire configuration, refuses unknown service-owned listener state or active TCP sockets, writes a private backup, restarts only the bridge and verifies its service-owned listener. A failed activation attempts rollback. For restore or restart use the same command with action restore or restart and the current --expect revision.

The connection guard is a point-in-time check, not an atomic session lock or RF interlock. Keep clients disconnected throughout. A disconnected client does not establish idle RF. There is no remote restart or TX-level activation endpoint, and no new authentication mechanism. Boot-transaction recovery for bridge settings and live browser activation require further qualification. Automated tests do not transmit RF.
