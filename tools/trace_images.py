#!/usr/bin/env python3
"""Write Lambda Manager's device, cover and pen pictures (src/images/*.svg).

Traced from Aurora-StFM's own photos of their Surface Pro X, Signature
Keyboard and Slim Pen (13 Dec 2026): the coordinates below are pixel
positions in those photos (2212 x 1659 for the tablet and the cover). Logos,
regulatory marks, key legends and the wallpaper are left out on purpose.

    python3 tools/trace_images.py src/images
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "src/images"


def pts(*p):
    return " ".join(f"{x},{y}" for x, y in p)


def write(name, body, viewbox, comment):
    x, y, w, h = viewbox
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w // 4}" height="{h // 4}" viewBox="{x} {y} {w} {h}">\n'
           f'<!-- {comment}\n     Traced from the maintainer\'s own photo (tools/trace_images.py). -->\n'
           + body + "</svg>\n")
    with open(os.path.join(OUT, name), "w") as f:
        f.write(svg)


# --- the tablet on its kickstand ---------------------------------------------
body = """<defs>
  <linearGradient id="screen" gradientUnits="userSpaceOnUse" x1="1368" y1="320" x2="931" y2="1271">
    <stop offset="0" stop-color="#2a6aa4"/>
    <stop offset="0.6" stop-color="#78c4e6"/>
    <stop offset="1" stop-color="#22457f"/>
  </linearGradient>
  <linearGradient id="sheen" gradientUnits="userSpaceOnUse" x1="700" y1="330" x2="1500" y2="1100">
    <stop offset="0" stop-color="#fff" stop-opacity="0.16"/>
    <stop offset="0.45" stop-color="#fff" stop-opacity="0.04"/>
    <stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="stand" gradientUnits="userSpaceOnUse" x1="1900" y1="860" x2="1980" y2="1196">
    <stop offset="0" stop-color="#1d1f22"/>
    <stop offset="1" stop-color="#0a0b0c"/>
  </linearGradient>
  <radialGradient id="floor" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#000" stop-opacity="0.32"/>
    <stop offset="1" stop-color="#000" stop-opacity="0"/>
  </radialGradient>
</defs>
<ellipse cx="1180" cy="1268" rx="1000" ry="90" fill="url(#floor)"/>
"""
# kickstand: comes out from behind the right edge, foot on the floor
body += f'<polygon points="{pts((1864, 860), (2116, 1196), (1734, 1192))}" fill="url(#stand)" stroke="#3e4147" stroke-width="6" stroke-linejoin="round"/>\n'
body += f'<polygon points="{pts((1734, 1192), (2116, 1196), (2112, 1204), (1736, 1200))}" fill="#2a2c30"/>\n'
# right side face (thickness), then the front with its bezel
body += f'<polygon points="{pts((2080, 270), (2096, 284), (1642, 1452), (1628, 1442))}" fill="#26282c" stroke="#3e4147" stroke-width="5" stroke-linejoin="round"/>\n'
body += f'<polygon points="{pts((704, 266), (2080, 270), (1628, 1442), (236, 1202))}" fill="#0c0c0d" stroke="#0c0c0d" stroke-width="34" stroke-linejoin="round"/>\n'
body += f'<polygon points="{pts((704, 266), (2080, 270), (1628, 1442), (236, 1202))}" fill="none" stroke="#3e4147" stroke-width="5" stroke-linejoin="round"/>\n'
screen = pts((712, 316), (2024, 324), (1580, 1378), (282, 1164))
body += f'<polygon points="{screen}" fill="url(#screen)"/>\n<polygon points="{screen}" fill="url(#sheen)"/>\n'
body += '<circle cx="1372" cy="290" r="5" fill="#2a2d33"/>\n'
write("device.svg", body, (180, 220, 2000, 1290), "Surface Pro X on its kickstand.")

# --- the Signature Keyboard (seen from above) ---------------------------------
KEY_ROWS = [
    # (y0, y1, [(x0, x1), ...])
    (336, 396, [(247, 387)] + [(405 + 120 * k, 505 + 120 * k) for k in range(13)] + [(1845, 1985)]),
    (416, 512, [(250, 350)] + [(365 + 120 * k, 467 + 120 * k) for k in range(12)] + [(1805, 1975)]),
    (532, 628, [(248, 378)] + [(396 + 120 * k, 500 + 120 * k) for k in range(12)]),
    (648, 744, [(247, 400)] + [(418 + 120 * k, 520 + 120 * k) for k in range(12)]),
    (766, 862, [(245, 338), (357, 462)] + [(480 + 120 * k, 584 + 120 * k) for k in range(10)] + [(1690, 1985)]),
    (882, 984, [(243, 372), (392, 496), (516, 618), (638, 740), (760, 1382), (1402, 1503), (1522, 1623),
                (1643, 1745), (1885, 1987)]),
]
body = """<defs>
  <linearGradient id="fabric" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#3e475b"/>
    <stop offset="1" stop-color="#323a4c"/>
  </linearGradient>
  <linearGradient id="key" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#535d73"/>
    <stop offset="1" stop-color="#465066"/>
  </linearGradient>
  <radialGradient id="floor" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#000" stop-opacity="0.28"/>
    <stop offset="1" stop-color="#000" stop-opacity="0"/>
  </radialGradient>
</defs>
<ellipse cx="1118" cy="1530" rx="960" ry="60" fill="url(#floor)"/>
"""
O = 'stroke="#4b5468" stroke-width="5"'
body += f'<rect x="360" y="116" width="1506" height="90" rx="14" fill="#262b35" {O}/>\n'          # hinge strip
body += '<rect x="940" y="116" width="80" height="18" rx="6" fill="#4a5163"/>\n'                  # magnets
body += '<rect x="1210" y="116" width="80" height="18" rx="6" fill="#4a5163"/>\n'
body += f'<rect x="196" y="210" width="1844" height="1312" rx="44" fill="url(#fabric)" {O}/>\n'   # body
body += '<rect x="363" y="190" width="1500" height="30" fill="url(#fabric)"/>\n'                   # neck to the strip
body += '<rect x="660" y="198" width="880" height="94" rx="47" fill="#2b3240" stroke="#1f242e" stroke-width="4"/>\n'  # pen tray
body += '<rect x="228" y="226" width="372" height="58" rx="29" fill="#2f3645" stroke="#232834" stroke-width="3"/>\n'
body += '<rect x="1624" y="226" width="388" height="58" rx="29" fill="#2f3645" stroke="#232834" stroke-width="3"/>\n'
body += '<rect x="230" y="318" width="1772" height="678" rx="20" fill="#2b3241"/>\n'               # keyboard well
for y0, y1, keys in KEY_ROWS:
    for x0, x1 in keys:
        body += f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="7" fill="url(#key)" stroke="#232936" stroke-width="3"/>\n'
# Enter (spans two rows) and the split up/down keys
body += f'<polygon points="{pts((1840, 532), (1982, 532), (1982, 744), (1866, 744), (1866, 628), (1840, 628))}" fill="url(#key)" stroke="#232936" stroke-width="3" stroke-linejoin="round"/>\n'
body += '<rect x="1763" y="882" width="103" height="48" rx="7" fill="url(#key)" stroke="#232936" stroke-width="3"/>\n'
body += '<rect x="1763" y="936" width="103" height="48" rx="7" fill="url(#key)" stroke="#232936" stroke-width="3"/>\n'
body += '<rect x="796" y="1070" width="648" height="366" rx="22" fill="#434c61" stroke="#2a303d" stroke-width="4"/>\n'  # touchpad
write("cover.svg", body, (170, 90, 1900, 1480), "Surface Pro Signature Keyboard, from above.")

# --- the Slim Pen (lying diagonally) -------------------------------------------
# Measured along the pen: 1450 px from nib to cap end, 100 px wide; the cap is
# the last 82 px, the taper starts 160 px from the nib, the side button sits
# 280-420 px from the nib.
body = """<defs>
  <linearGradient id="pen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#3a3c40"/>
    <stop offset="0.22" stop-color="#1e1f22"/>
    <stop offset="0.8" stop-color="#161719"/>
    <stop offset="1" stop-color="#0e0f10"/>
  </linearGradient>
  <radialGradient id="floor" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#000" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#000" stop-opacity="0"/>
  </radialGradient>
</defs>
<ellipse cx="800" cy="545" rx="700" ry="36" fill="url(#floor)"/>
<g transform="translate(90 430) rotate(-14)">
"""
S = 'stroke="#3a3c41" stroke-width="4" stroke-linejoin="round"'
body += f'<path d="M35,-10 L7,-4 Q0,0 7,4 L35,10 Z" fill="#2c2d30" {S}/>\n'                                  # nib
body += f'<path d="M160,-50 C110,-48 62,-24 35,-11 L35,11 C62,24 110,48 160,50 Z" fill="url(#pen)" {S}/>\n'   # taper
body += f'<rect x="158" y="-50" width="1210" height="100" fill="url(#pen)" {S}/>\n'                         # body
body += '<line x1="170" y1="-44" x2="1360" y2="-44" stroke="#4a4d53" stroke-width="3" opacity="0.7"/>\n'     # edge light
body += f'<rect x="280" y="-57" width="140" height="10" rx="4" fill="#202125" {S}/>\n'                       # side button
body += f'<path d="M1371,-50 L1410,-50 A42,50 0 0 1 1410,50 L1371,50 Z" fill="url(#pen)" {S}/>\n'           # top button (cap)
body += '<line x1="1369" y1="-48" x2="1369" y2="48" stroke="#3a3c41" stroke-width="4"/>\n'
body += "</g>\n"
write("pen.svg", body, (0, 0, 1600, 600), "Surface Slim Pen.")
