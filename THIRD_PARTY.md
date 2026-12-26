# Third-party software and attribution

The original project is copyright (C) 2026 James Currie-Cathey (G5JCC). Original contributions in this repository are provided under the GNU General Public License, version 3 or later (`GPL-3.0-or-later`).

The project is intended to integrate with the upstream [qFT8 application](https://github.com/lquesada/qFT8). qFT8 is a separate project; its software, documentation and assets remain subject to their own terms. No upstream executables or source code have been bundled in this initial repository.

Record the name, version, source, licence and applicable notices for each third-party component before distributing it. Preserve attribution when incorporating or adapting third-party work. Do not replace original copyright or licence notices. Follow the [source header and attribution standard](docs/development/SOURCE_HEADERS.md). Check that any combined or distributed work meets the applicable GPL and third-party licence requirements; independent upstream components retain their own licences.

Earlier commits were offered under MIT; that prior grant remains in effect for copies received under it. The current project and future original contributions are offered under GPL-3.0-or-later.

The validation workflow uses GitHub Actions checkout. It is a development tool, not part of an appliance distribution.

The publication job emits source.spdx.json, a file-level SPDX 2.3 inventory with SHA-1 and SHA-256 checksums for the exact source archive. Individual file licence conclusions are left as NOASSERTION pending review. This does not replace licence review or describe later OS packages, qFT8 downloads or the build host. The development workflow uses Playwright, Chromium, Beautiful Soup, PyYAML, Pillow, librsvg, DejaVu, Pandoc, Poppler, WeasyPrint and EPUBCheck. These are build or validation dependencies. Check embedded font terms and notices as part of the release evidence.

## Optional terminal

Debian supplies python3-wsproto, python3-asyncssh and libjs-xterm with the fit addon. See the corresponding copyright files in /usr/share/doc on the Pi for licence notices. No browser assets are fetched from a CDN.

## Headless user session

The installer requests [dbus-user-session](https://packages.debian.org/trixie/dbus-user-session) through the Pi's configured APT sources. The package supplies the systemd user session bus used for audio setup. It is installed on the device, outside the repository. APT verifies repository metadata and package hashes. The summary log records the installed version. Inspect the distribution notices in `/usr/share/doc/dbus-user-session/copyright` on the target.


## Dedicated qFT8 bridge runtime

Beta obtains qFT8-vVERSION-bridge.jar directly from [upstream releases](https://github.com/lquesada/qFT8/releases/latest), with the published SHA-256, and does not redistribute it. Debian supplies OpenJDK 21 Headless (`openjdk-21-jre-headless`) through the configured APT sources; inspect its copyright notices in /usr/share/doc on the Pi. The upstream application and its embedded dependencies retain their own terms.
