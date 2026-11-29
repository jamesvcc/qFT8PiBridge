# Changelog

## 1.0.0-rc.2

- Correctly handle an empty release channel, report actual lookup failures, and display last check time.
- Discover candidate packages on candidate installations; stable installations remain stable-only.
- Publish tested candidate bundles automatically when VERSION changes on main.

## 1.0.0-rc.1 — release candidate

- Passive USB serial/audio inventory, station readiness and firmware undervoltage/throttling flags.
- Bounded persistent power/temperature history and estimated discharge mAh.
- Opt-in sustained low-battery shutdown and systemd watchdog settings.
- Six TFT pages and optional connection QR.
- Non-secret settings with validation, export/import and reset.
- Stable appliance-release discovery, SHA-256 verified package install, local transactional upgrade and previous-software rollback.
- Automated validation workflow, release packaging workflow, local first-install wizard, BOM, commissioning and adjustable enclosure.
- Existing qFT8, Trixie, network and time-sync capabilities retained.

Release candidate only: live hardware commissioning and browser/upgrade/rollback tests outstanding.
