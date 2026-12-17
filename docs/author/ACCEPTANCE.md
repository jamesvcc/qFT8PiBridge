# Publication checks · 1.0.0

## Scope

The operator manual covers the Raspberry Pi appliance. The separately supplied qFT8 application has its own documentation. The local reader, print editions and EPUB share the same chapters. Reproduce the checks in the [publication guide](README.md). Use [coverage.json](coverage.json) to trace controls, selected status labels, illustrations, services and command options.

The browser checks exercise chapter navigation, search, illustration loading and responsive layout using local files. They do not qualify the Pi web server, assistive technologies or live network operation. The console illustrations use simulated inputs. Numbers match the adjacent explanation. Platform prompts, secrets and real joining codes are deliberately excluded. Automated mappings cannot establish editorial completeness.

## Outstanding evidence

A successful build does not authorise publication. Require the matching CI results and independent review before release. Record physical checks against the exact revision with board, software, firmware, equipment, procedure and outcome. Keep personal credentials and live station data private.

## Device acceptance still required

- [ ] On an actual Pi, disconnect the Internet and open /manual. Check all downloads, the screen and hardware buttons. Compare receive-only views with the actual clients. Confirm recovery on a spare installation.
- [ ] Import the new EPUB into Apple Books on Mac and iPhone or iPad. Verify the portrait thumbnail, author, title and distinct edition. Open the cover and title page.
- [ ] Jump through parts and chapters. Follow cross-references and return. Search for Bridge only. Check reading order and VoiceOver descriptions.
- [ ] Increase type size, rotate the phone and switch to dark appearance. Verify numbered keys, diagrams, code wrapping, zoom and release history. Reopen offline and confirm the saved position.
- [ ] Print representative pages on both paper sizes at actual size. Check line legibility, greyscale contrast, margins and binding clearance. Record device, system version, edition, finding and corrective action.

## Local build · 17 December 2026

The 1.0.0 build mapped 111 controls, 52 console views and 13 path diagrams across 43 chapters. Chromium opened each chapter in both the offline reader and a local Pages staging directory at 1280 pixels in light appearance and 375 pixels in dark appearance. Search, history, skip focus, command selection without clipboard access and image loading passed. These are local tests.

WeasyPrint 70.0 produced 82 A4 and 85 US Letter pages. Both PDF outlines contain 145 entries. Sampled the cover, contents, opening, installation and release pages in both formats. EPUBCheck 5.4.0 reported zero errors and warnings. The build verified cover and navigation metadata. The edition checksums cover the checked-in reader and books. Repeat all checks for the final source revision.

## 1.1.0-beta.1 · 17 December 2026

Review both release choices, the updated console capture and the warning about returning to an older build. Confirm the offer expires when the selected branch changes. Check the three choices after returning to 1.0.0. Physical testing remains outstanding.

Mini PiTFT field check pending. On a clean Zero 2 W test with SPI off and on, verify rotation, colours, all four corners, buttons, reboot and return to main. Preserve the working card. Confirm separate HDMI, custom and headless flows.
