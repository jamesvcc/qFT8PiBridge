# Documentation impact log

## Field edition · 14 December 2026

The Pi serves local reader JavaScript and additional approved illustration files. The installer already copies the manual directory. Reviewed the station status contract, command parsers, control forms, maintenance worker, system units, hardware profiles and earlier handbook. Added operator examples, status interpretation, a troubleshooting route, source paths and publishing checks. All six tabs and seven Settings sections have corresponding views. No change to radio operation, UPS calculations, credentials, OS maintenance, GPIO wiring or the published Beta 1 tag. Their existing operating procedures remain applicable. See ACCEPTANCE.md for the verification boundary.

## Web reader cache correction · 14 December 2026

The previous stylesheet with the current HTML rendered a rounded header and a two-column list above the article. Refreshing only the HTML left the stylesheet address unchanged. The Pages build now derives a cache key from each stylesheet, script and illustration after creating the offline ZIP. The native Pi routes use exact filenames and no-store. They and the local reader retain plain filenames. No change to instructions, artwork, console behaviour, book editions or release assets. The browser check now compares sidebar and article geometry and verifies every asset key in the staged website.

## Permanent governance integration · 14 December 2026

Owner instruction applies the full engineering standard to all increments. Reviewed the 10a64c5 tree, ruleset 29433657, service roles, bridge contract, installer, maintenance worker, CI and field edition. The governance and release checks run on development hosts only. New maintainer commands are documented in docs/standards/RELEASE.md. No changes to operator workflows, radio, service files, equipment, configuration, privileges, interface images, manual text, diagrams or edition assets are required. Existing captures and books are rebuilt for regression. The extended inventory records configuration constraints, instrument sources, alerts and panel keys. See docs/standards/COMPLIANCE.md for residual findings.

A new keyboard test reproduced a reader focus defect. Scrolling the active sidebar link on initial load moved the first Tab past Skip to article. Scroll only when navigating to a named destination. The control, its appearance, reading order and book text are unchanged. The offline HTML and Pages use the same corrected script. Regenerated the edition checksum and verified first-Tab focus and activation on desktop and mobile.

## Maintenance safety recheck · 15 December 2026

Finding 5.1: the privileged worker repeats its existing socket observation after service health checks to narrow the late-connection window. Updated UPDATES.md and regression fixtures for late connections, listener loss and probe failure. Operator instructions already require TX inhibition and disconnection throughout maintenance; no new controls, messages, settings, diagrams, screenshots, command options or edition text are required. A local installation is required for the changed worker. Physical RF inhibition and late connection qualification remain outstanding; this is not an interlock.
