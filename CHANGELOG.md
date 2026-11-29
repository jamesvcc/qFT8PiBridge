# Changelog

## 1.0.0-rc.5 — product-readiness candidate

- Persistent appliance activation journal and independent boot-time recovery helper; local first migration required.
- Safe-mode boot marker, additional fixed maintenance actions, cached WLAN inventory, contextual help, portable presets and storage warning.
- Installer preflight and post-install checks, private stage log, local configuration backup/restore planning and service retirement.
- Expanded browser matrix, release file inventory and provenance workflow, support and security policies, compatibility records, downloadable manual export workflow.
- Physical commissioning, complete transaction coordination, installer resume, full network credential management, hardware qualification and complete uninstall remain outstanding.

## 1.0.0-rc.4

- Guided first installer: hostname, home profile, hotspot and bridge credentials, hardware and operational settings; private confirmed configuration.
- Built-in searchable offline user manual at `/manual/`, packaged and rolled back with appliance software.
- Document the installer and add browser and HTTP tests for local documentation. Existing installs retain network credentials and hostname.

## 1.0.0-rc.3 — engineering refactor

- Extract canonical Python source, HTML/CSS/JS sections and static units; generate compatibility bundle for rc.2 clients.
- Numeric UPS telemetry and shared validation; physical actions participate in maintenance lock.
- Version directories, atomic migration and rollback; require matching static unit definitions.
- Settings schema endpoint and experimental named headless profiles.
- Browser smoke tests, coverage and separate documentation; retire display-only software patching.
- Physical hardware, power-loss and live update qualification remain outstanding.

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
