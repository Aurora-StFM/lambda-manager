#!/usr/bin/env python3
"""Generate the Lambda Manager icon: a Surface with its kickstand out, seen
from the side in an orthographic view and turned slightly towards the viewer,
so that screen and kickstand form a lambda.

The device is modelled as two slabs in 3D (x right, y up, z towards the
viewer), rotated about the vertical axis, projected orthographically and
drawn back to front.
"""
import math
import sys

import numpy as np

# --- model (units: screen height = 1) --------------------------------------
LEAN = math.radians(26)      # screen leans back this far from vertical
THICK = 0.055                # screen thickness
DEPTH = 0.45                # screen width (into the picture before rotation)
HINGE = 0.48                # kickstand hinge, fraction of the screen height
KICK_LEN = 0.60              # kickstand length
KICK_THICK = 0.032
YAW = math.radians(-14)      # turn the screen face towards the viewer
SIZE = 256

def slab(p0, p1, thick, depth, normal_side):
    """Box along the 2D segment p0->p1 (in the x/y plane), `thick` wide on
    `normal_side` (+1/-1 of the segment's left normal), `depth` deep in z."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([-d[1], d[0]]) * normal_side * thick
    quad = [p0, p1, p1 + n, p0 + n]
    zs = (-depth / 2, depth / 2)
    v = [np.array([q[0], q[1], z]) for z in zs for q in quad]
    # faces as vertex indices (counter-clockwise seen from outside is not
    # needed: visibility comes from the face normal's z after rotation)
    faces = {
        "front": [4, 5, 6, 7],   # z = +depth/2
        "rear": [0, 3, 2, 1],    # z = -depth/2
        "a": [0, 1, 5, 4],       # p0-p1 side
        "b": [3, 7, 6, 2],       # offset side
        "top": [1, 2, 6, 5],     # p1 end
        "bottom": [0, 4, 7, 3],  # p0 end
    }
    return v, faces

def rot_y(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * p[0] + s * p[2], p[1], -s * p[0] + c * p[2]])

# Screen: bottom edge at the right, leaning back (to the left).
base = np.array([0.0, 0.0])
top = base + np.array([-math.sin(LEAN), math.cos(LEAN)])
# The display face is on the right of the panel (it faces right, up a bit);
# the panel's thickness goes to the left (towards the back).
scr_v, scr_f = slab(base, top, THICK, DEPTH, +1)
# Kickstand: from the hinge on the back of the panel down to the floor.
hinge = base + (top - base) * HINGE + np.array([-math.cos(LEAN), -math.sin(LEAN)]) * THICK
foot_x = hinge[0] - math.sqrt(KICK_LEN**2 - hinge[1]**2)
kick_v, kick_f = slab(np.array([foot_x, 0.0]), hinge, KICK_THICK, DEPTH * 0.96, -1)

# Which named faces are what (for colours): the screen slab's "b" side is the
# back (offset to the left), its "a" side is the display.
parts = [
    ("screen", scr_v, scr_f),
    ("kick", kick_v, kick_f),
]

polys = []
for name, verts, faces in parts:
    rv = [rot_y(v, YAW) for v in verts]
    centre = np.mean(rv, axis=0)
    for fname, idx in faces.items():
        pts = [rv[i] for i in idx]
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        fc = np.mean(pts, axis=0)
        if np.dot(n, fc - centre) < 0:
            n = -n
        if n[2] <= 1e-9:
            continue  # facing away from the viewer
        polys.append((fc[2], name, fname, [(p[0], p[1]) for p in pts], n / np.linalg.norm(n)))

# Fit into the canvas.
allp = np.array([p for *_, pts, _ in polys for p in pts])
lo, hi = allp.min(axis=0), allp.max(axis=0)
margin = SIZE * 0.10
scale = (SIZE - 2 * margin) / max(hi - lo)
off = (np.array([SIZE, SIZE]) - (hi - lo) * scale) / 2

def to_svg(p):
    x = (p[0] - lo[0]) * scale + off[0]
    y = SIZE - ((p[1] - lo[1]) * scale + off[1])
    return f"{x:.2f},{y:.2f}"

COLOURS = {
    ("screen", "a"): "url(#display)",   # the display face
    ("screen", "b"): "#8f96a1",         # back of the screen
    ("kick", "a"): "#7d8590",
    ("kick", "b"): "#9ea5af",
}
EDGE = "#c3c8cf"                         # aluminium edges

out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">',
       '<defs>',
       '<linearGradient id="display" x1="0" y1="0" x2="1" y2="1">',
       '<stop offset="0" stop-color="#3b4a63"/><stop offset="0.55" stop-color="#1d2433"/>',
       '<stop offset="1" stop-color="#121722"/></linearGradient>',
       '<linearGradient id="shadow" x1="0" y1="0" x2="0" y2="1">',
       '<stop offset="0" stop-color="#000" stop-opacity="0.22"/>',
       '<stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>',
       '</defs>']
# Soft floor shadow under the device.
fy = SIZE - off[1] + 2
out.append(f'<ellipse cx="{SIZE/2:.1f}" cy="{fy:.1f}" rx="{SIZE*0.36:.1f}" ry="{SIZE*0.035:.1f}" '
           'fill="#000" fill-opacity="0.18"/>')
for depth, name, fname, pts, n in sorted(polys, key=lambda t: t[0]):
    fill = COLOURS.get((name, fname), EDGE)
    # simple shading for the plain-coloured faces: lighter when facing up
    out.append(f'<polygon points="{" ".join(to_svg(p) for p in pts)}" fill="{fill}" '
               'stroke="#4d545e" stroke-width="1.6" stroke-linejoin="round"/>')
out.append('</svg>')
path = sys.argv[1] if len(sys.argv) > 1 else "lambda-manager.svg"
open(path, "w").write("\n".join(out) + "\n")
print("wrote", path, "faces:", [(n, f) for _, n, f, _, _ in sorted(polys, key=lambda t: t[0])])
