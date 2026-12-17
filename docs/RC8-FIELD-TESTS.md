# RC8 to RC9 · Field test record

Use a private copy for each setup. Start on the Zero 2 W with the TFT. Repeat on the Pi 5 with a monitor. If a setup is unavailable, mark its rows **Not run**. Record the exact build, even when two builds say RC8.

| Run | Fill in before testing |
|---|---|
| Date, UTC start and finish, operator | |
| Previous version, offered revision, running revision | |
| Pi model, RAM, OS, kernel and card | |
| Radio, firmware, USB cable and audio device | |
| Power supply, UPS, display, resolution and buttons | |
| Client, browser, OS and versions | |
| Network types and recovery route | |

## Before you start

- [ ] Use a cloned card. Check the original boots and put it aside. Keep independent access available.
- [ ] Use a trusted isolated network. Physically inhibit RF, disable automatic operation and TX. Use receive only. Disconnect clients normally before updates, network changes or service restarts.
- [ ] Stop on unexpected keying, unstable power, contradictory status or loss of recovery access. Do not pull power during writes, delete lock files or force a busy station through maintenance.
- [ ] Save the [operator manual](https://jamesvcc.github.io/qFT8PiBridge/) for offline use. Record only redacted evidence. Never publish passwords, join codes, callsigns, raw logs or identifying network details.

Mark **Pass**, **Fail**, **Blocked**, **Not run** or **N/A** with a reason. For every failure record what happened, the time, what restored operation and the issue number. A command-line rescue during a web task counts as a failure of that task.

## 1 · Upgrade and first use

| ID | Do this | Expect | Result / evidence |
|---|---|---|---|
| U1 | On RC7 record the station label, saved networks, selected page, sleep timers and button choices. Open Update. | Installed version and offered revision are distinguishable. | |
| U2 | Choose Beta for a published RC8 or Development for the reviewed main revision. Save, check and compare the exact offer before installing. | Only the selected appliance update is proposed. Stop if the revision differs. | |
| U3 | Install once while idle. Wait for reconnection, reload and compare Station and Update with the offer. | RC8 runs at the expected revision. The U1 preferences remain. Check history and elapsed time. | |
| U4 | Restart from Station → Controls while idle. Reopen by hostname and by displayed IP. | The console, display and bridge return unaided. Preferences persist. | |
| U5 | Separately install the same build on blank spare media using the manual. | The documented first-use path works. Record every extra step. | |

## 2 · Console and help

| ID | Do this | Expect | Result / evidence |
|---|---|---|---|
| C1 | On phone portrait and landscape, tablet and desktop, visit Overview, Radio, Power, Station, Update, Settings and Terminal. Repeat in both appearances and with 200% browser zoom. | No overlap, cut-off labels or page-wide sideways scrolling. Values stay under their labels. Record the narrowest failing width. | |
| C2 | Open all eight Settings rows one by one, then together. Compare Display & Brightness with its neighbours. | Icon, title, subtitle, chevron, expansion, spacing and input edges match. | |
| C3 | Select every question mark, including Station, Update, overrides, passwords and Pi login. Check the question mark sits inside its circle and the tip sits beside it. Tap outside to dismiss. Repeat with Tab, Enter and Escape. Try a screen reader. | Help names the field, explains the choice and never echoes the value. Closing returns focus. No setting changes or form submissions. | |
| C4 | Compare virtual, installed and unsupported display states on a spare setup. Restore the original. | Pixel dimensions belong to virtual output. TFT alignment is absent on active HDMI. Unsupported backlight controls are absent. | |
| C5 | With the client disconnected, then connected without and with sharing, compare Overview and Radio with qFT8. | No invented frequency, false TX state or stale decodes. Clock, level and CAT agree with the source. Zero remains distinct from unknown. | |
| C6 | Check Power with monitoring available and absent. Review Station checks and update history. | Only applicable readings and populated histories appear. Note any term still needing explanation. | |
| C7 | On an isolated network open Terminal help and sign out after a test session. Review a support ZIP privately. | The HTTP warning is visible. Sign-out closes the session. No credentials or QR data in the ZIP. | |
| C8 | Observe Power with the UPS charger connected near full charge. Compare with normal battery operation. | Near-zero current reads Battery steady in both places. No charger claim, raw status codes or discharge forecast while steady. Record volts and mA. | |
| C9 | Switch through Checks, Network, Controls and Support. Show a console QR then leave Network. | One group at a time. No repeated URL. The QR disappears. | |
| C10 | Compare Update on desktop, tablet and phone. | Three desktop cards, compact tablet rows and readable phone controls. Help stays on screen. | |

## 3 · Physical displays

| ID | Do this | Expect | Result / evidence |
|---|---|---|---|
| D1 | On the 240 × 240 TFT check each page. Try A/B, hold B and wake. Set dim before sleep. Test normal and battery delays, then restore them. | Corners and text fit. Dim changes the image. Sleep extinguishes the backlight. Wake restores live readings. | |
| D2 | Start the installed HDMI backend with a connected monitor. Choose Automatic and wait three intervals. Repeat at 720p and 1080p where available. | Compare with the [example](manual/panel-hdmi.png). One dashboard remains. All edges and the full console address are visible at your normal viewing distance. | |
| D3 | Compare HDMI before connecting, while receiving with sharing, and after normal disconnect. | Activity and frequency follow the client. Counts update without page changes. Private or absent readings disappear. | |
| D4 | Choose Network, scan the offered codes privately, then select Automatic. Test hot-plug on spare equipment. | Network and QR pages remain accessible. The dashboard returns. Record any blank screen, fallback or restart needed. | |
| D5 | In a controlled fixture with stale status or bridge fault, check both outputs. | The old dial clears. The warning is readable without colour. Record recovery time. | |

## 4 · Field network and recovery

| ID | Do this | Expect | Result / evidence |
|---|---|---|---|
| N1 | Switch home → hotspot → home three times. Join on Mac, iPhone and Android. Keep the hotspot offline. | Each joins without timeout. Open the console and manual offline. Record timings for [#31](https://github.com/jamesvcc/qFT8PiBridge/issues/31). | |
| N2 | After each return, open the local hostname and IP separately from a second device. Wait beyond both the trial and configured retry delays. | Both work and home Wi-Fi stays connected. Record any IP-only access for [#37](https://github.com/jamesvcc/qFT8PiBridge/issues/37). | |
| N3 | Compare a button switch, a confirmed web switch and an unconfirmed web switch on the test network. | Button choice persists. Web confirmation keeps the connection. An expired trial restores the prior route. | |
| N4 | Compare deliberate hotspot use with automatic fallback when the test router is absent. Restore the router. | A selected hotspot stays selected. Automatic retry respects settings, idle state and joined devices. Old QR data clears after switching. | |
| R1 | Compare normal Disconnect with closing a client. Reconnect and disconnect normally. Reconnect USB only while idle. | Link loss is explained. Unsafe maintenance stays blocked. Verify receive and audio after recovery. | |
| R2 | On separate spare media use the [recovery exercise](standards/FIELD-ACCEPTANCE.md) for lock handling, interrupted switching and rollback. | No overlapping installers. Recover or restore from the console. Verify the running revision, retained profiles and next update check. | |
| R3 | Record RAM, CPU, temperature, clock drift and missed slots during idle, receive, HDMI use and console refresh on both boards. | Record duration and actual figures. Investigate audio gaps, unexplained drift, exhaustion or missed slots. | |

## RC9 decision

| Record | Findings |
|---|---|
| Passed / failed / blocked / not run / N/A totals | |
| Failed ID, steps, expected and actual results, UTC time and recovery | |
| Redacted evidence, issue links and retest revision | |
| Further fixes, reviewer and decision | |

Carry failures and untested combinations forward explicitly. Resolve safety, data loss and recovery failures before recommending wider testing. This worksheet informs the RC9 decision. Stable still requires the [separate nine-gate review](standards/RELEASE.md).

## RC8 · Installation and applied settings

- [ ] On spare Trixie Lite media, install without radio, desktop or monitor. Check the default name, upfront questions, stage indicator and console. Verify the download contains no secrets.
- [ ] Repeat after interruption and on an upgrade with customised names. Check saved passwords, hardware and network.
- [ ] Connect HDMI after boot, wait 30 seconds and inspect the dashboard. Record fallback and recovery.
- [ ] Inhibit RF physically, disable TX and disconnect clients. Apply a name and audio level, search again and restore. Verify stale edits and busy changes are refused. Check drive before enabling TX.
