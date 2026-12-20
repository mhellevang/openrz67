# SPDX-License-Identifier: CERN-OHL-S-2.0
# /// script
# requires-python = ">=3.12"
# dependencies = ["solidcraft>=0.68"]
# ///
"""openrz67 nRF54L15 trigger enclosure (SolidCraft).

Two-part box for the coin-cell board in ../kicad/ (29.5 x 29 mm, CR2032 clip on the back):
a one-piece shell (top and walls, open at the bottom) and a sliding floor. The board sits in
the shell component side up, against four bosses off the ceiling. The floor slides in from
the back in dovetail grooves along the shell's side walls and front wall, and holds the
board up from below: its plate presses on the cell clip's strap, a rail on it under the one
side edge the clip leaves free. The floor carries the lower back wall with it, so with the
floor out the cell slides out of the clip backwards. A latch arm in the floor plate clicks a
catch into a window in the right side wall; push the catch in to slide the floor out. The
arm prints flat and bends in the plane of the layers.

The shell carries a cantilever button tab over SW1, a light pipe over D1 and the opening for
the JST SH camera plug in its back wall.

Parts: lid (the shell), base (the sliding floor) and light pipe (clear filament, glued into
the lid). Print orientation: lid upside-down, base floor-down, light pipe head-down. No
supports.

Coordinate system: case coords, origin at the outer box's front-left-bottom corner.
Board coords are the KiCad coords of ../kicad/openrz67-nrf.kicad_pcb (origin top-left of
the board, Y down in KiCad = toward the back wall here). bx()/by() map them into case
coords. KiCad shows the board from above with the antenna at the top of the screen; with
the antenna at the front wall that view is turned 180 degrees, so board X runs right to
left in case coords (bx mirrors it) while board Y keeps its direction. Antenna end of the module at the front wall (board y = 0), camera connector mouth
at the back wall (board y = 29).

Run (builds the design in SolidCraft, checks the assertions, writes the STLs to stl/ and the
design to openrz67-nrf-case.sc):
    uv run openrz67_nrf_case.py

Env overrides: PCB_T, OUTDIR (STL directory, default stl/), SLIDE_TEST=true (also export the
back end of both parts for tuning slide_gap / the latch), LID_TEXT_SHOW=false, LID_TEXT,
LID_TEXT_SIZE.
"""

import math
import os
from pathlib import Path

import solidcraft as sc


def check(cond, msg):
    """Keepout / printability guard. Not `assert`: `python -O` would strip those."""
    if not cond:
        raise SystemExit(msg)


# --- Board (from ../kicad/tools/design.py) --------------------------------------------
board_w, board_h, board_r = 29.5, 29.0, 0.8
pcb_t = float(os.environ.get("PCB_T", "1.6"))
cell_c = (13.5, 18.0)                 # CR2032 centre (BT1), on the back
cell_d, cell_t = 20.0, 3.2
clip_l, clip_w, clip_h = 25.9, 9.4, 3.75   # MY-2032-16 clip incl. feet; highest point under the board
# From the clip's 3D model: within 2.5 mm of the board only the two solder legs (pad 2 height)
# are there; the strap and its contact dimples take the lowest clip_strap_h.
clip_leg_w, clip_strap_h = 5.0, 1.3
sw_c, sw_h = (6.0, 27.6), 1.6         # B3U-1000P centre and height
led_c = (18.2, 27.6)                  # D1
conn_c, conn_w, conn_h, conn_mouth = (23.6, 24.7), 6.0, 2.9, 2.47   # SM04B-SRSS-TB (J1): centre, body, height, body past the centre toward the mouth
swd_c = (12.3, 24.7)                  # J2, same connector, same mouth direction, no opening (flashing is a lid-off job)
module = (1.0, 0.0, 13.0, 17.2, 2.5)  # E73-2G4M08S1F: x0, y0, x1, y1, height (2.4 per the manual)
max_part_h = 2.9                      # tallest part above the board (the connector)

# --- Enclosure ---------------------------------------------------------------------------
clr = 0.4                 # board edge to inner wall
wall = 3.4                 # the lid text sets the width, not the parts
floor_t = 1.6             # sliding floor plate
lid_top_t = 1.6
edge_r = 1.0              # 45 deg chamfer on the top and bottom outer edges
clip_gap = 0.1            # floor plate to the clip strap, and rail to the board: the board's play
over_clr = 0.6            # air over the tallest part
# lid hold-down bosses: (board x, y, diameter). Not at the board corners: the module owns
# the front-left one and C1 + J1 the back-right one
bosses = [(1.3, 21.2, 2.4), (28.0, 1.5, 2.4), (1.5, 27.5, 2.4), (28.5, 23.0, 2.0)]
ant_wall_clr = 1.0        # air in front of the antenna end (board y 0)
# Locating ribs: two per wall, at the board's height only, so the walls keep clr everywhere
# else and the board still drops in. Without them the board slid clr sideways and
# clr + ant_wall_clr forward when the camera plug was pushed in.
board_fit = 0.15          # rib to board edge, per side: the board's play in X and Y
rib_w, rib_lead = 2.0, 0.4   # along the wall; 45 deg lead-in at the rib's lower end
ribs_side = (8.0, 24.0)   # board y, on both side walls
ribs_front = (18.0, 26.0) # board x: right of the antenna, which keeps its air
ribs_back = (4.0, 16.0)   # board x: clear of the plug opening
# Sliding floor: dovetail edge, slide_d into the side and front walls, the lower slide_d of it
# a 45 deg chamfer (prints without support on both parts).
slide_d, slide_gap = 1.0, 0.15
# Latch: the floor's right edge strip is a cantilever arm cut free by a slot, flexing in the
# plane of the layers. A catch at its free end (the dovetail edge pushed out by latch_p) clicks
# into a window through the right side wall; its back face is square, so the floor cannot be
# pulled out until the catch is pushed in through the window. A bump detent (shell walls
# springing over it) held only by friction and let go to a pull at 0.3 and 0.4 proud.
# The slots lean 45 deg (inward and backward going down) so nothing shows through the floor
# from below; the lean widens the arm's section, so it is longer than the 15 of the straight
# slot to keep the strain and about the same push force.
latch_l, latch_w, latch_slot = 18.0, 2.2, 1.4   # arm root to free end, width at the plate top, slot
latch_lean = floor_t      # slot shift over the plate thickness: 45 deg
latch_p, latch_catch_l = 1.2, 3.0               # catch proud of the floor edge, catch length
latch_hold = 3.0          # side wall behind the window: takes the pull
latch_strain = 0.02       # max bending strain at the arm root (ABS yields around 3 %)
# Rail on the floor under the board edge at board x = board_w: the only edge the clip leaves free
# along the whole slide path (the clip spans board x 0.55 .. 26.45).
rail_x0 = cell_c[0] + clip_l / 2 + 0.45

# Button: cantilever tab in the lid top over SW1, nub underneath
tab_w, tab_l, tab_slot, tab_r = 6.0, 7.45, 0.7, 1.5   # tab_r: free-end corners
tab_tip = 1.45            # switch centre to the tab's free end: the tip stays over the cavity
tab_t = 0.8               # tab thinned from the inside to this: about 5 N to press (8 N at 1.0)
nub_d, nub_gap = 2.4, 0.3  # nub diameter, air over the switch cap at rest
# Light pipe: top hat as on the ESP32 case (esp32/case/openrz67_case.py at tag esp32-final has the history):
# tapered head in a funnel, stem in a slip-fit window, glued. The collar off the ceiling
# keeps it from tilting; only D1 and R3 sit under its ring, both under low_part_h.
led_stem_d = 2.2
led_head_lip, led_head_t, led_pipe_clr, led_pipe_gap = 0.7, 1.4, 0.2, 0.8   # gap from the board top
led_collar_w = 0.87       # two perimeter lines
low_part_h = 0.6          # D1 (0603 LED); R3 (0402) is lower
conn_clr = 0.5            # around the connector body in the wall opening
cell_mark_l, cell_mark_w, cell_mark_d = 10.0, 1.5, 0.4   # "+" debossed in the floor under the cell: its + side faces the floor
# Lid text: debossed in the top, filled by an inlay part on filament 2 (make_3mf.py), as on
# the ESP32 case (esp32/case/openrz67_case.py at tag esp32-final has the reasoning). Centred in X, and in Y
# between the front edge chamfer and the LED seat. A rail runs from the left wall into the
# light-pipe seat, as on the ESP32 case: the LED reads as an indicator on a line.
# (text, capital height, letter spacing)
lid_text_show = os.environ.get("LID_TEXT_SHOW", "true") == "true"
lid_font = "Futura"
lid_texts = [(os.environ.get("LID_TEXT", "OpenRZ67"), float(os.environ.get("LID_TEXT_SIZE", 4.35)), 0.0),
             ("TRIGGER", 3.0, 0.6)]
lid_text_gap, lid_text_min_stroke, lid_text_depth = 1.2, 0.6, 0.8
# At the size this lid allows, Futura Bold's thinnest strokes ("e", "pn") are 0.52 mm; every
# glyph outline is grown by this much per side (a sketch offset) to clear lid_text_min_stroke.
# No more: it closes the counters.
lid_text_bold = 0.05
lid_rail_w, lid_rail_end, lid_rail_gap = 0.9, 4.0, 1.2   # width, inset from the left wall, air to the LED seat
eps = 0.01

# --- Derived --------------------------------------------------------------------------------
inner_w = board_w + 2 * clr
inner_h = board_h + 2 * clr + ant_wall_clr
inner_r = board_r + clr
outer_w, outer_h, outer_r = inner_w + 2 * wall, inner_h + 2 * wall, inner_r + wall
pcb_z = floor_t + clip_h + clip_gap
pcb_top_z = pcb_z + pcb_t
comp_clr = max_part_h + over_clr
total_h = pcb_top_z + comp_clr + lid_top_t
ceiling_z = total_h - lid_top_t
band_y = outer_h - wall   # the floor's back band: the back wall below the board
# Latch, in case coords: floor edge, arm inner side, catch from y0 to y1 (the free end)
latch_xe = outer_w - wall + slide_d
latch_xa = latch_xe - latch_w
latch_y1 = band_y - 2 * slide_gap - latch_hold
latch_y0 = latch_y1 - latch_catch_l
latch_defl = latch_p - slide_gap          # the arm's bend while the catch rides in the groove

check((wall - edge_r) / math.sqrt(2) >= 0.87, "groove lip between the two chamfers under two perimeter lines")
check(latch_slot >= latch_defl + 0.3, "latch slot too narrow for the arm to bend")
check(latch_lean >= latch_slot + 0.1 and latch_lean <= floor_t, "latch slot see-through or leaning past 45 deg")
check(1.5 * (latch_w + latch_lean) * latch_defl / latch_l ** 2 <= latch_strain, "latch arm bends past latch_strain: lengthen it")
check(latch_p < wall - slide_d - slide_gap, "latch catch pokes out of the side wall")
check(floor_t - cell_mark_d >= 1.0, "floor under the + mark too thin")


def bx(x):
    return wall + clr + board_w - x


def by(y):
    return wall + ant_wall_clr + clr + y


# --- SolidCraft helpers ------------------------------------------------------------------------
# Every feature and body gets a unique name. While _temp is a list, the names go into it: the
# probes the checks build, deleted before the design is saved.
_s = None
_n = 0
_temp = None
_sketches = []     # hidden at the end: only the bodies show when the design is opened


def _name(prefix):
    global _n
    _n += 1
    n = f"{prefix}{_n}"
    if _temp is not None:
        _temp.append(n)
    elif prefix == "sketch":
        _sketches.append(n)
    return n


def box(x0, y0, z0, dx, dy, dz):
    n = _name("box")
    _s.cmd.solid.box(corner=[x0, y0, z0], length=dx, width=dy, height=dz, name=n, body_name=n)
    return n


def cyl(x, y, z0, d, h):
    n = _name("cyl")
    _s.cmd.solid.cylinder(base=[x, y, z0], diameter=d, height=h, name=n, body_name=n)
    return n


def cone(x, y, z0, d0, d1, h):
    n = _name("cone")
    _s.cmd.solid.cone(base=[x, y, z0], diameter=d0, top_diameter=d1, height=h, name=n, body_name=n)
    return n


def rbox(x0, y0, z0, w, h, dz, r, back_only=False):
    """Box with its vertical edges rounded: all four, or the two at the back (max Y)."""
    b = box(x0, y0, z0, w, h, dz)
    corners = [(x0 + w, y0 + h), (x0, y0 + h)] + ([] if back_only else [(x0, y0), (x0 + w, y0)])
    _s.cmd.solid.fillet(body=b, edges=[[x, y, z0 + dz / 2] for x, y in corners], radius=r, name=_name("fillet"))
    return b


def prism(pts, z0, h):
    """Polygon (world XY points) extruded up from z0."""
    sk = _name("sketch")
    _s.cmd.sketch.create(plane="XY", offset=z0, name=sk)
    _s.cmd.sketch.line(points=[list(p) for p in pts], closed=True)
    _s.cmd.sketch.finish()
    n = _name("prism")
    _s.cmd.solid.extrude(sketch=sk, distance=h, name=n, body_name=n)
    return n


def cut(target, *tools, keep=False):
    _s.cmd.solid.combine(target=target, tools=list(tools), operation="cut", keep_tools=keep, name=_name("cut"))
    return target


def join(target, *tools):
    _s.cmd.solid.combine(target=target, tools=list(tools), operation="join", name=_name("join"))
    return target


def intersect(target, *tools):
    _s.cmd.solid.combine(target=target, tools=list(tools), operation="intersect", name=_name("intersect"))
    return target


def moved(body, dx=0.0, dy=0.0, dz=0.0):
    """A moved copy of body."""
    n = _name("copy")
    _s.cmd.solid.move(bodies=[body], translate=[dx, dy, dz], copy=True, name=n, body_name=n)
    return n


def bbox(*bodies):
    bs = [b["bbox"] for b in _s.measure()["bodies"] if b["name"] in bodies]
    check(len(bs) == len(bodies), f"bbox: {bodies} not all found")
    return ([min(b["min"][i] for b in bs) for i in range(3)], [max(b["max"][i] for b in bs) for i in range(3)])


def volume(body):
    return _s.measure(body=body)["bodies"][0]["volume_mm3"]


def overlap(a, b):
    """Volume a and b share."""
    r = _s.cmd.inspect.interference(bodies=[a], against=[b])
    check(not r.get("unchecked") and not r.get("budget_exceeded") and not r.get("truncated"),
          f"interference {a} / {b} incomplete")
    return sum(i["volume_mm3"] for i in r["interferences"])


def _open(solid, probe, what):
    v = overlap(solid, probe)
    check(v < 1e-6, f"{what} blocked (probe volume {v:.3f})")


def _clear(solid, keep, what):
    v = overlap(solid, keep)
    check(v < 1e-6, f"{what} collides (volume {v:.3f})")


def envelope():
    e = rbox(0, 0, 0, outer_w, outer_h, total_h, outer_r)
    _s.cmd.solid.chamfer(body=e, edges=[[outer_w / 2, 0, 0], [outer_w / 2, 0, total_h]], distance=edge_r, name=_name("chamfer"))
    return e


def dovetail(x0, y0, w, h, r, grow, top):
    """Sliding-floor body: the rounded rectangle (x0, y0, w, h, r) grown by `grow`, its lower
    slide_d a 45 deg chamfer, up to z = top. Starts 1 mm below z = 0 so the shell's groove cut
    clears the bottom face."""
    b = rbox(x0 - grow, y0 - grow, -1, w + 2 * grow, h + 2 * grow, top + 1, r + grow)
    _s.cmd.solid.chamfer(body=b, edges=[[x0 + w / 2, y0 - grow, -1]], distance=slide_d + 1, name=_name("chamfer"))
    return b


def leaned(pts):
    """Polygon pts (its footprint at z = floor_t) swept through z = -1 .. floor_t + 1 along the latch lean."""
    sections = []
    for z in (-1, floor_t + 1):
        s = (z - floor_t) * latch_lean / floor_t
        sk = _name("sketch")
        _s.cmd.sketch.create(plane="XY", offset=z, name=sk)
        _s.cmd.sketch.line(points=[[x + s, y - s] for x, y in pts], closed=True)
        _s.cmd.sketch.finish()
        sections.append({"sketch": sk})
    n = _name("loft")
    _s.cmd.solid.loft(sections=sections, name=n, body_name=n)
    return n


def rect(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def rib(x, y, nx, ny, p):
    """Locating rib on the wall face at (x, y), inward normal (nx, ny), standing p proud over
    the board's thickness. 45 deg at both ends: a lead-in for the board from below, and no
    overhang on the print (the shell prints upside-down)."""
    c = min(p, rib_lead)
    pts = ((-0.2, pcb_z), (p - c, pcb_z), (p, pcb_z + c), (p, pcb_top_z), (0, pcb_top_z + p), (-0.2, pcb_top_z + p))
    sk = _name("sketch")
    _s.cmd.sketch.create(plane={"origin": [x, y, 0], "x_dir": [nx, ny, 0], "y_dir": [0, 0, 1]}, name=sk)
    _s.cmd.sketch.line(points=[list(q) for q in pts], closed=True)
    _s.cmd.sketch.finish()
    n = _name("rib")
    _s.cmd.solid.extrude(sketch=sk, distance=rib_w, direction="symmetric", name=n, body_name=n)
    return n


def text_line(txt, size, tracking, z0, grow):
    """Text at the origin, each glyph outline offset by grow, extruded lid_text_depth up from
    z0. Returns the glyph bodies."""
    sk = _name("sketch")
    _s.cmd.sketch.create(plane="XY", offset=z0, name=sk)
    t = _s.cmd.sketch.text(text=txt, at=[0, 0], font=lid_font, bold=True, height=size, letter_spacing=tracking)
    if grow:
        _s.cmd.sketch.offset(curves=t["curves"], distance=grow)
        _s.cmd.sketch.construction(curves=t["curves"], value=True)
    _s.cmd.sketch.finish()
    n = _name("text")
    return _s.cmd.solid.extrude(sketch=sk, distance=lid_text_depth, name=n, body_name=n)["created_bodies"]


# --- Derived positions ---------------------------------------------------------------------------
# Camera plug opening: body width + clearance, from the board top up
conn_x0 = bx(conn_c[0]) - conn_w / 2 - conn_clr
conn_open_w = conn_w + 2 * conn_clr
conn_open_h = conn_h + conn_clr
# Button: U-slot around a tab hinged at its front end, tab thinned from inside, nub under it
tx, ty = bx(sw_c[0]), by(sw_c[1])
tab_y0 = ty - (tab_l - tab_tip)
tab_x0 = tx - tab_w / 2
nub_z0 = pcb_top_z + sw_h + nub_gap
# LED light pipe: collar off the ceiling, stem window through plate + collar, funnel for the head
lx, ly = bx(led_c[0]), by(led_c[1])
led_taper = math.degrees(math.atan(led_head_lip / led_head_t))
check(led_taper <= 28, f"light-pipe head taper {led_taper:.1f} deg would get slicer support (30 deg threshold)")
check(led_head_t < lid_top_t, "light-pipe head seat goes through the top plate")
pipe_z0 = pcb_top_z + led_pipe_gap
collar_z = pipe_z0
collar_d = led_stem_d + led_pipe_clr + 2 * led_collar_w
check(collar_z - pcb_top_z >= low_part_h + 0.2 - 1e-9, "light-pipe collar sits on D1/R3")
led_seat_r = (led_stem_d + led_pipe_clr) / 2 + led_head_lip
rail_x1 = lx - led_seat_r - lid_rail_gap
check(rail_x1 - lid_rail_end > 5, "rail too short")
# The floor plate in plan (x0, y0, w, h, r), and its slide path (the same, run out past the back)
floor_rr = (wall - slide_d, wall - slide_d, inner_w + 2 * slide_d, outer_h - wall + slide_d, inner_r + slide_d)
slide_rr = (wall - slide_d, wall - slide_d, inner_w + 2 * slide_d, outer_h + 10, inner_r + slide_d)
_far = latch_xe + latch_p + 1
catch_pts = [(latch_xa, latch_y0), (latch_xe, latch_y0), (_far, latch_y0 + _far - latch_xe), (_far, latch_y1), (latch_xa, latch_y1)]
# Latch arm: slot along its inner side and behind its free end
latch_slot_pts = [(latch_xa - latch_slot, latch_y1 - latch_l), (latch_xa, latch_y1 - latch_l), (latch_xa, latch_y1),
                  (outer_w + 3, latch_y1), (outer_w + 3, latch_y1 + latch_slot), (latch_xa - latch_slot, latch_y1 + latch_slot)]
# Bosses press on bare board: clear of every top-side part (KiCad footprint bboxes, board coords)
top_parts = {"U1": (0.78, 0.17, 13.22, 17.32), "U2": (16.68, 5.67, 21.0, 14.32), "U3": (21.07, 5.67, 25.4, 14.32),
             "R1": (18.85, 3.43, 20.89, 4.57), "R2": (22.82, 3.43, 24.86, 4.57), "R3": (16.83, 24.38, 17.97, 26.42),
             "C1": (25.33, 14.37, 27.67, 19.64), "C2": (8.03, 19.73, 10.51, 20.87), "C3": (1.28, 17.21, 2.42, 19.69), "D1": (16.73, 26.78, 19.76, 28.43),
             "J1": (20.2, 21.98, 27.0, 27.54), "J2": (8.9, 21.98, 15.7, 27.54), "SW1": (3.38, 26.22, 8.62, 28.98),
             "Q1": (3.67, 19.34, 7.12, 23.25)}


def plan_gap(cx, cy, d, x0, y0, x1, y1):
    return ((max(x0 - cx, 0, cx - x1)) ** 2 + (max(y0 - cy, 0, cy - y1)) ** 2) ** 0.5 - d / 2


for cx, cy, d in bosses:
    for ref, bb in top_parts.items():
        gap = plan_gap(cx, cy, d, *bb)
        check(gap >= 0.2, f"boss at ({cx}, {cy}) within {gap:.2f} mm of {ref}")
# Light-pipe collar: clear of the tall parts in plan. J1/J2 by their bodies: the footprint bbox
# includes the flat side pads, which the collar passes over.
_tall = {r: bb for r, bb in top_parts.items() if r not in ("D1", "R3")}
for ref, c in (("J1", conn_c), ("J2", swd_c)):
    _tall[ref] = (c[0] - conn_w / 2, top_parts[ref][1], c[0] + conn_w / 2, top_parts[ref][3])
for ref, bb in _tall.items():
    gap = plan_gap(*led_c, collar_d, *bb)
    check(gap >= 0.2, f"light-pipe collar within {gap:.2f} mm of {ref}")
check(min(ribs_front) >= module[2] + 2, "front rib in front of the antenna")
# J1 sits at board x 23.6, right of centre in KiCad: seen from above with the antenna at the
# front it is on the left. Catches a board mapped without the mirror.
check(conn_x0 + conn_open_w / 2 < outer_w / 2, "camera plug opening not on the left: board mirrored?")
# Button tab: the tip ends over the cavity (no wall under it to bottom out on), the nub sits on the tab
check(tab_y0 + tab_l <= by(board_h + clr) - 0.3, "button tab tip over the wall")
check(ty + nub_d / 2 <= tab_y0 + tab_l - 0.2, "nub overhangs the tab tip")
check(abs(pcb_z - clip_h - clip_gap - floor_t) < 1e-6, "floor not under the clip strap")
check(bx(rail_x0) - (wall + clr) >= 1.0, "rail reaches less than 1 mm under the board")


def build(session):
    """Build lid, base, light pipe and lid text into the session's design and run the checks.
    Returns the body names by part."""
    global _s, _temp, _sketches
    _s, _temp, _sketches = session, None, []

    # --- LID (the shell) -------------------------------------------------------------------------
    lid = envelope()
    cut(lid,
        box(-1, band_y - slide_gap, -1, outer_w + 2, wall + 2, pcb_z + 1),          # the back band's place
        rbox(wall, wall, -1, inner_w, inner_h, ceiling_z + 1, inner_r),              # cavity, open at the bottom
        box(wall, wall + inner_r, -1, inner_w, outer_h, pcb_z + 1),                 # square back corners below the board: the rail's way out
        dovetail(*slide_rr, slide_gap, floor_t + slide_gap),                         # floor grooves
        box(outer_w - wall, latch_y0 - slide_gap, -1, wall + 1, latch_catch_l + 2 * slide_gap, floor_t + slide_gap + 1))   # latch window
    join(lid, *[cyl(bx(cx), by(cy), pcb_top_z, d, ceiling_z - pcb_top_z + eps) for cx, cy, d in bosses])
    ribs = ([rib(wall, by(y), 1, 0, clr - board_fit) for y in ribs_side]
            + [rib(wall + inner_w, by(y), -1, 0, clr - board_fit) for y in ribs_side]
            + [rib(bx(x), wall, 0, 1, clr + ant_wall_clr - board_fit) for x in ribs_front]
            + [rib(bx(x), wall + inner_h, 0, -1, clr - board_fit) for x in ribs_back])
    join(lid, *ribs)
    cut(lid, box(conn_x0, band_y - 1, pcb_top_z - eps, conn_open_w, wall + 2, conn_open_h + eps))
    slot = rbox(tab_x0 - tab_slot, tab_y0, ceiling_z - 1, tab_w + 2 * tab_slot, tab_l + tab_slot, lid_top_t + 2, tab_r + tab_slot, True)
    cut(slot, rbox(tab_x0, tab_y0, ceiling_z - 1, tab_w, tab_l, lid_top_t + 2, tab_r, True))
    cut(lid, slot)
    cut(lid, rbox(tab_x0, tab_y0, ceiling_z - eps, tab_w, tab_l, lid_top_t - tab_t + eps, tab_r, True))   # thin the tab
    join(lid, cyl(tx, ty, nub_z0, nub_d, (ceiling_z + lid_top_t - tab_t) - nub_z0 + eps))
    join(lid, cyl(lx, ly, collar_z, collar_d, ceiling_z - collar_z + eps))
    head_d = led_stem_d + led_pipe_clr
    cut(lid, cyl(lx, ly, collar_z - eps, head_d, total_h - collar_z + 2 * eps),
        cone(lx, ly, total_h - led_head_t, head_d, head_d + 2 * led_head_lip * (led_head_t + eps) / led_head_t, led_head_t + eps))
    pipe = join(cone(lx, ly, total_h - led_head_t, led_stem_d, led_stem_d + 2 * led_head_lip, led_head_t),
                cyl(lx, ly, pipe_z0, led_stem_d, total_h - led_head_t - pipe_z0 + eps))

    lid_text = None            # the inlay: exactly the pocket volume, printed in filament 2
    if lid_text_show:
        z0 = total_h - lid_text_depth
        lines = [text_line(*t, z0, lid_text_bold) for t in lid_texts]
        boxes = [bbox(*l) for l in lines]
        block_h = sum(b[1][1] - b[0][1] for b in boxes) + lid_text_gap * (len(lines) - 1)
        band_y0, band_y1 = edge_r, tab_y0 - tab_slot
        y = (band_y0 + ly - led_seat_r) / 2 + block_h / 2      # top of the block
        for (txt, *_), l, (lo, hi) in zip(lid_texts, lines, boxes):
            dx, dy = outer_w / 2 - (lo[0] + hi[0]) / 2, y - hi[1]
            _s.cmd.solid.move(bodies=l, translate=[dx, dy, 0], name=_name("move"))
            check(lo[0] + dx > edge_r + 1 and hi[0] + dx < outer_w - edge_r - 1, f"'{txt}' too wide ({hi[0] - lo[0]:.1f}mm)")
            check(hi[1] + dy < band_y1 - 1, f"'{txt}' hits the button tab")
            check(lo[1] + dy > band_y0 + 0.5, f"'{txt}' runs into the top-edge chamfer")
            y -= hi[1] - lo[1] + lid_text_gap
        rail = box(lid_rail_end, ly - lid_rail_w / 2, z0, rail_x1 - lid_rail_end, lid_rail_w, lid_text_depth)
        lid_text = join(rail, *[b for l in lines for b in l])
        cut(lid, lid_text, keep=True)

    # --- BASE (the sliding floor) -----------------------------------------------------------------
    base = join(dovetail(*floor_rr, 0, floor_t), box(-1, band_y, -1, outer_w + 2, wall + 2, pcb_z - slide_gap + 1))
    intersect(base, envelope())
    # Rail under the free board edge, behind the front corner's rounding
    join(base, box(wall + slide_gap, wall + inner_r, floor_t - eps,
                   bx(rail_x0) - wall - slide_gap, band_y - wall - inner_r + eps, pcb_z - clip_gap - floor_t + eps))
    cut(base, leaned(latch_slot_pts))
    _temp = []
    base_slide = moved(base)               # without the catch: what must pass the shell freely
    _temp = None
    fx0, fy0, fw, fh, fr = floor_rr
    catch = intersect(dovetail(fx0 + latch_p, fy0, fw, fh, fr, 0, floor_t), prism(catch_pts, 0, floor_t))   # 45 deg lead-in ramp at the front, square back face
    _temp = []
    latch_catch = moved(catch)
    _temp = None
    join(base, catch)
    # "+" in the floor under the cell
    for dx, dy in ((cell_mark_l, cell_mark_w), (cell_mark_w, cell_mark_l)):
        cut(base, box(bx(cell_c[0]) - dx / 2, by(cell_c[1]) - dy / 2, floor_t - cell_mark_d, dx, dy, cell_mark_d + eps))

    for b, n in ((lid, "Lid"), (base, "Base"), (pipe, "Lightpipe"), (lid_text, "LidText")):
        if b:
            _s.cmd.body.rename(body=b, name=n)
    lid, base, pipe = "Lid", "Base", "Lightpipe"
    lid_text = lid_text and "LidText"

    # --- Assertions --------------------------------------------------------------------------------
    _temp = []
    parts = [p for p in (lid, base, pipe, lid_text) if p]
    bodies = {b["name"]: b for b in _s.measure()["bodies"]}
    check(set(bodies) == set(parts) | {base_slide, latch_catch}, f"bodies {sorted(bodies)}: something floats or split")
    for p in parts:
        check(bodies[p]["closed"], f"{p}: not a closed solid")
    lb = bodies[lid]["bbox"]
    check(abs(lb["max"][0] - lb["min"][0] - outer_w) < 1e-3 and abs(lb["max"][1] - lb["min"][1] - outer_h) < 1e-3, "lid X/Y")
    check(abs(lb["min"][2]) < 1e-3 and abs(lb["max"][2] - total_h) < 1e-3, "lid Z")
    bb = bodies[base]["bbox"]
    check(abs(bb["min"][2]) < 1e-3 and abs(bb["max"][2] - (pcb_z - clip_gap)) < 1e-3 and abs(bb["max"][1] - outer_h) < 1e-3, "base")
    if lid_text:
        tb = bodies[lid_text]["bbox"]
        check(bodies[lid_text]["volume_mm3"] > 1e-3, "lid text inlay empty")
        check(abs(tb["max"][2] - total_h) < 1e-3 and tb["min"][2] > total_h - lid_text_depth - 1e-3, "inlay not in the pocket")
        _clear(lid, lid_text, "inlay in the lid")
        # every stroke >= lid_text_min_stroke once grown: the raw glyphs shrunk by half of the
        # rest must keep one body each
        for t in lid_texts:
            n_raw = len(text_line(*t, -20, 0))
            try:
                n_thin = len(text_line(*t, -30, -(lid_text_min_stroke / 2 - lid_text_bold)))
            except sc.SolidCraftError:   # the outline collapsed: stroke too thin
                n_thin = 0
            check(n_thin == n_raw, f"'{t[0]}' has strokes under {lid_text_min_stroke} mm ({n_raw} glyphs -> {n_thin})")

    # Keepouts: the board itself, the cell + clip below it, the parts above it
    board_rr = (bx(board_w), by(0), board_w, board_h, board_r)
    board_keep = rbox(*board_rr[:2], pcb_z + eps, *board_rr[2:4], pcb_t - 2 * eps, board_r)
    under_keep = join(cyl(bx(cell_c[0]), by(cell_c[1]), pcb_z - cell_t - 0.1, cell_d + 1.0, cell_t + 0.1 - eps),
                      box(bx(cell_c[0]) - clip_l / 2 - 0.3, by(cell_c[1]) - clip_w / 2 - 0.3, pcb_z - clip_h + eps,
                          clip_l + 0.6, clip_w + 0.6, clip_strap_h),
                      box(bx(cell_c[0]) - clip_l / 2 - 0.3, by(cell_c[1]) - clip_leg_w / 2 - 0.3, pcb_z - clip_h + eps,
                          clip_l + 0.6, clip_leg_w + 0.6, clip_h - 2 * eps))
    for p in (base, lid):
        _clear(p, board_keep, "board")
        _clear(p, under_keep, "cell + clip")
    # The ribs hold the board to board_fit each way, and no tighter
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        _clear(lid, moved(board_keep, dx * (board_fit - 0.03), dy * (board_fit - 0.03)), "rib tighter than board_fit")
        check(overlap(lid, moved(board_keep, dx * (board_fit + 0.1), dy * (board_fit + 0.1))) > 1e-3,
              f"board free to move more than board_fit toward ({dx}, {dy})")
    _clear(lid, box(bx(module[2]), by(module[1]), pcb_top_z, module[2] - module[0], module[3] - module[1], module[4] + 0.3), "module")
    _clear(lid, box(bx(conn_c[0]) - conn_w / 2 - 0.3, by(conn_c[1]) - 2.5, pcb_top_z, conn_w + 0.6, 2.5 + conn_mouth + clr + 1, conn_h + 0.3), "connector")
    _clear(lid, cyl(bx(led_c[0]), by(led_c[1]), pcb_top_z, 2.4, 0.9), "LED")
    _clear(lid, cyl(bx(sw_c[0]), by(sw_c[1]), pcb_top_z, 3.6, sw_h + 0.1), "switch")
    # the whole board top stays free up to the tallest part, except under the bosses and the nub
    free = rbox(*board_rr[:2], pcb_top_z, *board_rr[2:4], max_part_h - eps, board_r)
    cut(free, cyl(tx, ty, pcb_top_z - 1, nub_d + 0.5, max_part_h + 2),
        cyl(lx, ly, pcb_top_z - 1, collar_d + 0.2, max_part_h + 2),
        *[cyl(bx(cx), by(cy), pcb_top_z - 1, d + 0.2, max_part_h + 2) for cx, cy, d in bosses])
    _clear(lid, free, "parts under the lid")
    # Openings break through
    _open(lid, box(conn_x0 + 0.2, band_y - 0.5, pcb_top_z + 0.1, conn_open_w - 0.4, wall + 1, conn_open_h - 0.3), "plug opening")
    _open(lid, cyl(lx, ly, collar_z - 0.5, led_stem_d + led_pipe_clr - 0.1, total_h - collar_z + 1), "light-pipe window")
    _clear(lid, pipe, "light pipe")
    _open(lid, box(tab_x0 + tab_r, tab_y0 + tab_l + 0.1, ceiling_z - 0.5, tab_w - 2 * tab_r, tab_slot - 0.2, lid_top_t + 1), "button slot")
    for x0 in (tab_x0 - tab_slot + 0.1, tab_x0 + tab_w + 0.1):
        _open(lid, box(x0, tab_y0 + 0.1, ceiling_z - 0.5, tab_slot - 0.2, tab_l - tab_r, lid_top_t + 1), "button slot side")
    _clear(base, lid, "lid")
    _open(base, box(bx(cell_c[0]) - cell_mark_l / 2 + 0.1, by(cell_c[1]) - cell_mark_w / 2 + 0.1, floor_t - cell_mark_d + 0.05,
                    cell_mark_l - 0.2, cell_mark_w - 0.2, cell_mark_d), "+ mark in the floor")
    # The board goes into the shell from below, up to the bosses
    _open(lid, rbox(*board_rr[:2], -1, *board_rr[2:4], pcb_top_z + 1 - eps, board_r), "board's way in from below")
    # The floor slides out backwards: past the shell, and under the board, cell and clip
    for dy in (0.5, 1, 2, 4, 8, 14, 20, outer_h):
        m = moved(base_slide, 0, dy)
        _clear(lid, m, f"floor slid back {dy} mm")
        _clear(board_keep, m, f"floor slid back {dy} mm, under the board")
        _clear(under_keep, m, f"floor slid back {dy} mm, under the cell")
    # Latch: the catch hits the window's back face on a pull, rides in the wall until the window
    # (the arm bends), and its outer face shows in the window for a fingernail
    check(overlap(lid, moved(latch_catch, 0, slide_gap + 0.1)) > 1e-3, "latch catch does not hold against a pull")
    check(overlap(lid, moved(latch_catch, 0, latch_catch_l + 2 * slide_gap + 0.5)) > 1e-3, "latch catch does not bend the arm")
    _clear(base, leaned(rect(latch_xa - latch_slot + eps, latch_y1 - latch_l + 0.5, latch_slot - 2 * eps, latch_l - 0.5)), "latch slot")
    _clear(base, leaned(rect(latch_xa + 0.1, latch_y1 + eps, outer_w - latch_xa, latch_slot - 2 * eps)), "latch end slot")
    # ...but closed when seen straight from below: a column through the slot's top footprint hits plastic
    for x, y in ((latch_xa - latch_slot / 2, latch_y1 - latch_l / 2), (latch_xa - latch_slot / 2, latch_y1 + latch_slot / 2),
                 (outer_w - wall - 0.5, latch_y1 + latch_slot / 2)):
        check(overlap(base, box(x - 0.05, y - 0.05, 0, 0.1, 0.1, floor_t)) > 1e-4, f"floor see-through at the latch slot ({x:.1f}, {y:.1f})")
    _open(lid, box(latch_xe + latch_p + 0.1, latch_y0 + latch_p + 0.1, 0.2, outer_w, latch_y1 - latch_y0 - latch_p - 0.2, floor_t - 0.2), "latch window")
    # The floor holds the board: the rail top and the plate top clip_gap under board and strap
    rail_top = box(wall + slide_gap + 0.1, by(5), pcb_z - clip_gap - 0.05, bx(rail_x0) - wall - slide_gap - 0.2, board_h - 10, 0.05 - eps)
    check(overlap(base, rail_top) > 0.9 * volume(rail_top), "rail does not reach under the board")
    # With the floor out the cell slides out of the clip backwards (it needs 14.5 mm to clear the strap)
    _cx, _cy, _cz0 = bx(cell_c[0]), by(cell_c[1]), pcb_z - cell_t - 0.1
    _open(lid, join(cyl(_cx, _cy, _cz0, cell_d, cell_t), box(_cx - cell_d / 2, _cy, _cz0, cell_d, outer_h - _cy + 1, cell_t)), "cell exit (floor out)")

    _s.cmd.timeline.delete(features=_temp + [base_slide, latch_catch])
    _temp = None
    _s.cmd.browser.visibility(visible=False, items=_sketches)
    for p, colour, opacity in ((lid, "#3a3a3c", 1), (base, "#3a3a3c", 1), (pipe, "#f2f2f2", 0.6), (lid_text, "#e8e2d4", 1)):
        if p:
            _s.cmd.appearance.assign(bodies=[p], color=colour, opacity=opacity)
    return {"lid": lid, "base": base, "lightpipe": pipe, "lid_text": lid_text}


# --- Export -------------------------------------------------------------------------------------
if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out = Path(os.environ.get("OUTDIR", here / "stl")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sc.session() as s:
        p = build(s)
        parts = [("openrz67-nrf-base", p["base"]), ("openrz67-nrf-lid", p["lid"]), ("openrz67-nrf-lightpipe", p["lightpipe"])]
        stale = out / "openrz67-nrf-lid-text.stl"
        if p["lid_text"]:
            parts.append(("openrz67-nrf-lid-text", p["lid_text"]))
        elif stale.exists():
            stale.unlink()     # make_3mf.py would otherwise add an old inlay
        s.cmd.file.save(path=str(here / "openrz67-nrf-case.sc"))
        if os.environ.get("SLIDE_TEST", "false") == "true":
            # back end of both parts from the latch root: band, latch and grooves, the shell cut off above the plug opening
            _y = latch_y1 - latch_l - 1
            for name, b in (("openrz67-nrf-slidetest-base", p["base"]), ("openrz67-nrf-slidetest-lid", p["lid"])):
                parts.append((name, intersect(moved(b), box(-1, _y, -1, outer_w + 2, outer_h - _y + 1, pcb_top_z + conn_open_h + 2))))
        bodies = {b["name"]: b for b in s.measure()["bodies"]}
        for name, b in parts:
            s.cmd.file.export_stl(path=str(out / f"{name}.stl"), bodies=[b], ascii=True)
            lo, hi = bodies[b]["bbox"]["min"], bodies[b]["bbox"]["max"]
            print(f"{name}: {hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f} mm, {bodies[b]['volume_mm3'] / 1000:.2f} cm3")
    print(f"outer {outer_w:.1f} x {outer_h:.1f} x {total_h:.1f} mm; STLs in {out}")
