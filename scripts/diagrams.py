# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Generate editable signal paths and rasterise book illustrations.
#
# =============================================================================

import json
import subprocess
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / 'docs'
header = (DOC/'development/templates/html.txt').read_text().replace(
    "[Brief description of this file's responsibility]", "Illustrate a station signal path.")
for key, (title, *lanes) in json.loads((DOC/'author/paths.json').read_text()).items():
    parts = [header, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 460">',
             f'<title>{title}</title><rect width="1200" height="460" rx="24" fill="#0B1E34"/>',
             '<g font-family="DejaVu Sans" fill="#F4F6F8">',
             f'<text x="45" y="70" font-size="40" font-weight="bold">{title}</text>']
    for row, lane in enumerate(lanes):
        y = 150 + row * 116
        for col, label in enumerate(lane.split('|')):
            x = 200 + col * 400
            colour = ('#224362', '#095958', '#224362')[col]
            parts.append(f'<rect x="{x-158}" y="{y-42}" width="316" height="84" fill="{colour}" rx="15"/>')
            parts.append(f'<text x="{x}" y="{y+11}" text-anchor="middle" font-size="31">{label}</text>')
            if col < 2:
                parts.append(f'<path d="M{x+167} {y}h64l-17-17m17 17-17 17" stroke="#E7AB62" stroke-width="7" fill="none"/>')
    svg = DOC/'author'/f'path-{key}.svg'
    svg.write_text('\n'.join(parts+['</g></svg>'])+'\n')
    subprocess.run(['rsvg-convert','-w','1200','-o',str(DOC/'manual'/svg.with_suffix('.png').name),str(svg)],check=True)

# Keep the legend faithful to the shipped paths.
import re
icons = (DOC.parent/'web/app.js').read_text().split('const icons = {')[1].split('};')[0]
labels = dict(terminal='Terminal',sun='Brightness',overview='Overview',update='Update',settings='Settings',ok='Passed',
              missing='Attention',unknown='Unknown',clients='Client',port='Port',
              bridge='Bridge',usb='USB',audio='Audio',network='Wi-Fi',clock='Time',
              chip='Resources',temperature='Temperature',storage='Storage',pulse='Activity',
              power='Power',paper='Radio Face',screen='Display',link='Link')
parts = [header,'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560">',
         '<rect width="1200" height="560" rx="24" fill="#0B1E34"/>']
for i,(key,d) in enumerate(re.findall(r"(\w+):'([^']+)'",icons)):
    x,y=40+i%4*294,30+i//4*90
    parts.append(f'<path transform="translate({x} {y}) scale(2)" d="{d}" stroke-width="2" stroke="#69DDD2" fill="none"/>')
    parts.append(f'<text x="{x+62}" y="{y+34}" font-size="30" font-family="DejaVu Sans" fill="white">{labels[key]}</text>')
svg=DOC/'author/icons.svg'
svg.write_text('\n'.join(parts+['</svg>'])+'\n')
subprocess.run(['rsvg-convert','-w','1200','-o',str(DOC/'manual/icons.png'),str(svg)],check=True)
