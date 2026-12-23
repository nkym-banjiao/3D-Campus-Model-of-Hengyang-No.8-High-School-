"""Item 8 & V9 Final Architectural Fix: 100% Pure-Square Furnished 3-Floor Canteen (高三/高二/高一食堂)
with ZERO empty lobby/space in front of EITHER staircase and ZERO wall protrusions!

Exact verified geometry in Service Building local frame (loc=(29.8508, -3.6812, 0.0), rotZ=-80°):
  - Local -X faces North toward Gate 4; +X goes South toward the 8 serving windows.
  - Local -Y faces West toward the school gate / shop (小卖部); +Y faces East toward the Big Staircase (大楼梯).
  - Floor levels:
      Z_ground = 0.039
      Z_0 (HI) = 3.016  (Shop / base landing above 底下的大楼梯)
      Z_1      = 7.055  (高三食堂)
      Z_2      = 11.094 (高二食堂)
      Z_3      = 15.133 (高一食堂)
      Z_4      = 19.172 (Ceiling / roof slab)
  - 100% PURE FOUR-CORNERED FURNISHED DINING HALL ON ALL 3 FLOORS:
      Strictly rectangular lX in [-13.50, +18.90], lY in [-7.56, +17.56] (32.40m x 25.12m)!
      * Original 8-window dining hall fills lX in [-8.50, +18.90], lY in [-7.56, +17.56].
      * Seamless furnished dining hall extension fills lX in [-13.50, -8.50], lY in [-7.56, +17.56]
        with matching anti-slip granite tiles, white ceiling grid + LED panels, structural columns,
        and stainless-steel dining tables & green stools!
      * ZERO empty lobby/space in front of EITHER staircase! Stepping through EITHER door puts
        you INSTANTLY inside the full 4-walled rectangular dining hall!
  - Side 1 (四号门侧 · 大楼梯 — flush OUTSIDE East dining hall wall at lY in [+17.56, +25.40]):
      1. Bottom wide 底下的大楼梯 (+X: lX -19.20 -> -13.60, lY in [17.75, 23.75], Z: 0.022 -> 3.016, NO middle rail!)
         directly beneath the green glass curtain wall (lX = -18.96, lY in [17.56, 25.40]).
      2. Base landing lX in [-13.60, -9.80], lY in [17.56, 25.40], Z = 3.016.
      3. Per floor (Z_0->Z_1 高三, Z_1->Z_2 高二, Z_2->Z_3 高一):
         - Flight 1 on RIGHT of +X climb (lY in [17.75, 21.15], lX: -9.80 -> -5.60, Z: base -> mid)
         - Half-landing U-turn (lX in [-5.60, -3.60], lY in [17.56, 25.40], Z = mid)
         - Flight 2 returning -X on LEFT (lY in [21.85, 25.20], lX: -5.60 -> -9.80, Z: mid -> top)
         - Upper landing behind green glass curtain wall (lX in [-18.95, -9.80], lY in [17.56, 25.40])
         - Stepping off Flight 2 facing -X, DIRECTLY ON YOUR LEFT (lY = +17.56, lX in [-13.10, -9.90]) is the
           parallel inward-opening (-Y) double glass door opening DIRECTLY INTO THE PURE-SQUARE DINING HALL!
  - Side 2 (小卖部侧 · 折返梯 — enclosed stairwell lX in [-18.95, -13.50], lY in [-6.40, -2.48]):
      Per floor (Z_0->Z_1 高三, Z_1->Z_2 高二, Z_2->Z_3 高一):
         - Flight 1 on LEFT of -X climb (lY = -5.41, lX: -14.80 -> -17.75, Z: base -> mid)
         - Half-landing U-turn (lX in [-18.88, -17.75], lY in [-6.39, -2.49], Z = mid)
         - Flight 2 returning +X on RIGHT (lY = -3.46, lX: -17.75 -> -14.80, Z: mid -> top)
         - Compact normal 1.30m stair landing (lX in [-14.80, -13.50], lY in [-6.40, -2.48])
         - DIRECTLY FACING THE STAIRCASE at lX = -13.50, lY = -4.43 is the double glass canteen door
           opening DIRECTLY INTO THE PURE-SQUARE DINING HALL! (ZERO giant empty plaza!)
"""
from math import pi, sin, cos, radians
import bpy
import bmesh
from mathutils import Vector as V
from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj, lin, SIDES

SRV_LOC = (29.8508, -3.6812, 0.0)
SRV_ROT = -80.0

HEIGHT = 2.85
HI = HEIGHT + 0.166           # 3.016 (Shop / Base Landing)
STEP_H = 4.039                # Exact inter-floor story height matching V8.2 dining hall
Z_FLOORS = [
    HI + STEP_H,              # 7.055  (高三食堂)
    HI + 2.0 * STEP_H,        # 11.094 (高二食堂)
    HI + 3.0 * STEP_H,        # 15.133 (高一食堂)
]
Z_TOP = HI + 4.0 * STEP_H     # 19.172 (Top ceiling slab)
Z_ROOF = 20.60
FLOOR_LABELS = ['高三食堂', '高二食堂', '高一食堂']


def _srv_to_world(lx, ly, lz=0.0):
    a = radians(SRV_ROT)
    c, s = cos(a), sin(a)
    return V((SRV_LOC[0] + lx * c - ly * s, SRV_LOC[1] + lx * s + ly * c, SRV_LOC[2] + lz))


def _tread(mb, x0, x1, y, w, z0, z1, n, mat, smoke, solid=False):
    dx = (x1 - x0) / n
    dz = (z1 - z0) / n
    sg = 1.0 if dx > 0.0 else -1.0
    for j in range(n):
        x = x0 + dx * (j + 0.5)
        z = z0 + dz * (j + 1)
        d = (z + 0.108) if solid else (dz + 0.165)
        mb.box(x, y, z - d * 0.5, abs(dx) + 0.002, w, d, mat)
        mb.box(x - dx * 0.5 + sg * 0.012, y, z - 0.025, 0.046, w + 0.014, 0.048, mat)
        for gap in (0.024, 0.052, 0.080):
            mb.box(x - dx * 0.5 + sg * gap, y, z + 0.002, 0.011, w - 0.05, 0.005, smoke)
    if not solid:
        mb.span((x0, y, z0 - 0.138), (x1, y, z1 - 0.138), w, 0.178, mat)


def _bars(mb, x0, x1, y, z0, z1, mat, wood, fancy=False):
    n = max(3, round(abs(x1 - x0) / (0.242 if fancy else 0.20)))
    for j in range(n + 1):
        u = j / n
        x = x0 + (x1 - x0) * u
        z = z0 + (z1 - z0) * u
        is_newel = (j % 5 == 0) or (j == n)
        mb.rod((x, y, z - 0.013), (x, y, z + 1.02), 0.032 if is_newel else 0.017, mat, 14 if is_newel else 10)
        if is_newel:
            mb.disc(x, y, z - 0.010, 0.048, 0.022, mat, 14)
        if fancy and j < n:
            d = (x1 - x0) / n
            for hh in (0.44, 0.791):
                pts = [
                    (x + d * (0.5 + 0.422 * cos(a)), y, z + hh + 0.143 * sin(a) + (z1 - z0) / n * (0.5 + 0.422 * cos(a)))
                    for a in lin(0, 2.0 * pi, 14)
                ]
                mb.tube(pts, 0.011, mat, 8)
    for hh in (0.251, 0.921, 1.071):
        mb.rod((x0, y, z0 + hh), (x1, y, z1 + hh), 0.048 if hh > 1.0 else 0.022, wood if (hh > 1.0 and fancy) else mat, 16)


def _bars_y(mb, x, y0, y1, z0, z1, mat, wood, fancy=False):
    n = max(3, round(abs(y1 - y0) / (0.24 if fancy else 0.20)))
    for j in range(n + 1):
        u = j / n
        y = y0 + (y1 - y0) * u
        z = z0 + (z1 - z0) * u
        is_newel = (j % 5 == 0) or (j == n)
        mb.rod((x, y, z - 0.013), (x, y, z + 1.02), 0.032 if is_newel else 0.017, mat, 14 if is_newel else 10)
        if is_newel:
            mb.disc(x, y, z - 0.010, 0.048, 0.022, mat, 14)
    for hh in (0.251, 0.921, 1.071):
        mb.rod((x, y0, z0 + hh), (x, y1, z1 + hh), 0.048 if hh > 1.0 else 0.022, wood if (hh > 1.0 and fancy) else mat, 16)


def _double_glass_door(mb, w_open, label_txt, silver, steel4, mealglass, mealBlue, crem, white, swing_deg=76.0):
    """Build an open double glass canteen door with overhead blue sign (centered at origin, facing -Y, opening into +Y)."""
    hw = w_open * 0.5
    leaf_w = hw - 0.06
    for s in SIDES:
        mb.box(s * (hw + 0.045), -0.02, 1.42, 0.10, 0.22, 2.86, silver)
        mb.box(s * (hw + 0.045), -0.11, 1.42, 0.04, 0.04, 2.84, steel4)
        q = len(mb.verts)
        mb.frame(-s * (leaf_w * 0.5), 0.0, 1.26, leaf_w, 2.48, 0.082, 0.090, silver)
        mb.box(-s * (leaf_w * 0.5), 0.0, 1.265, leaf_w - 0.08, 0.045, 2.36, mealglass)
        mb.box(-s * (leaf_w * 0.5), 0.0, 1.04, leaf_w - 0.06, 0.075, 0.068, mealBlue)
        mb.box(-s * (leaf_w * 0.5), 0.0, 0.12, leaf_w - 0.04, 0.095, 0.18, steel4)
        for side in SIDES:
            mb.tube(
                [(-s * (leaf_w - 0.16), 0.0, 0.78), (-s * (leaf_w - 0.16), side * 0.13, 0.86),
                 (-s * (leaf_w - 0.16), side * 0.13, 1.47), (-s * (leaf_w - 0.16), 0.0, 1.54)],
                0.024,
                steel4,
                14,
            )
        mb.transform(q, s * hw, 0.0, -s * swing_deg)
    mb.box(0.0, 0.0, 3.30, w_open + 0.18, 0.19, 1.26, crem)
    mb.box(0.0, -0.02, 2.66, w_open + 0.22, 0.23, 0.07, silver)
    if label_txt:
        mb.box(0.0, -0.12, 2.96, min(w_open - 0.15, 2.64), 0.09, 0.46, mealBlue)
        mb.frame(0.0, -0.155, 2.96, min(w_open - 0.12, 2.68), 0.49, 0.028, 0.04, silver)
        mb.lettering(label_txt, 0.0, -0.195, 2.96, 0.30, white, True)


def _canteen_table_unit(mb, cx, cy, zf, length_x, silver, leg_m, stool_m, num_m):
    """Build a matching HY8 canteen long stainless dining table with integrated green round stools."""
    # Stainless tabletop (Z = zf + 0.76m, width along Y = 0.62m)
    mb.box(cx, cy, zf + 0.755, length_x, 0.64, 0.036, silver)
    mb.box(cx, cy, zf + 0.72, length_x - 0.10, 0.56, 0.032, leg_m)
    # Yellow table number badge at center
    mb.box(cx, cy, zf + 0.776, 0.22, 0.14, 0.008, num_m)
    # Welded dark steel base rails & legs
    for sx in SIDES:
        lx = cx + sx * (length_x * 0.5 - 0.22)
        for sy in SIDES:
            mb.box(lx, cy + sy * 0.24, zf + 0.36, 0.048, 0.048, 0.72, leg_m)
        mb.box(lx, cy, zf + 0.04, 0.048, 1.18, 0.048, leg_m)
    mb.box(cx, cy, zf + 0.16, length_x - 0.40, 0.048, 0.048, leg_m)
    # Integrated emerald-green round stools along both sides (every 0.62m)
    n_st = max(2, int(round(length_x / 0.62)))
    for i in range(n_st):
        sx = cx - (length_x * 0.5 - 0.34) + (length_x - 0.68) * i / max(1, n_st - 1)
        for sy in SIDES:
            sy_pos = cy + sy * 0.54
            mb.box(sx, cy + sy * 0.38, zf + 0.22, 0.04, 0.34, 0.04, leg_m)
            mb.rod((sx, sy_pos, zf + 0.22), (sx, sy_pos, zf + 0.43), 0.022, leg_m, 10)
            mb.disc(sx, sy_pos, zf + 0.43, 0.155, 0.042, stool_m, 16)


def apply_item8_canteen():
    """Rebuild Service Building + flush East Big Staircase wing + Side-2 stair directly entering
    a 100% pure-square furnished 3-floor dining hall (ZERO empty space before doors!)."""
    sc = bpy.context.scene
    col_srv = '08  未名柳依 | 腾龙阁与前庭'
    mb = MeshBuilder(col_srv)

    # Fetch V8.2/V9 PBR materials
    seaTile = get_mat('服务楼 · 浅粉方砖')
    mealBlue = get_mat('学生餐厅 · 入口蓝牌')
    spruce = get_mat('铝窗青玻璃')
    pearl = get_mat('水磨石 · 餐厅过道')
    slate6 = get_mat('外梯 · 芝麻灰花岗石')
    jade6 = get_mat('楼梯 · 绿水磨石')
    mealglass = get_mat('服务楼 · 透光玻璃')
    curtain_g = get_mat('服务楼 · 绿色玻璃幕墙', '2E6E5E', 0.12, 0.15)
    curtain_f = get_mat('幕墙框 · 深灰绿', '26423B', 0.35, 0.55)
    white = get_mat('白粉勾边')
    white2 = get_mat('外墙 · 暖灰白')
    crem = get_mat('石灰石挂板')
    smoke = get_mat('楼梯 · 烟灰石')
    greykerb = get_mat('花岗岩 · 锯缝')
    steel4 = get_mat('拉丝不锈钢')
    silver = get_mat('不锈钢')
    grille = get_mat('灰银百叶')
    metal = get_mat('铁艺')
    wood = get_mat('檐椽 · 栗色')
    gdoor2 = get_mat('门楣 · 反光玻璃')
    lit4 = get_mat('乳白灯罩', 'FFFFF4', 0.2, 0.0, 2.8)
    blue = get_mat('群青')
    gas_y = get_mat('燃气管 · 亮黄', 'E6B422', 0.42, 0.15)
    guard_g = get_mat('防盗窗 · 翠绿', '1C7D52', 0.38, 0.35)
    seam = get_mat('食堂 · 水泥填缝')
    tones = [get_mat(f'食堂 · 防滑地砖 {i}') for i in range(5)]
    leg_m = get_mat('餐桌 · 深色焊接方管')
    stool_m = get_mat('连体餐凳 · 翠绿')
    num_m = get_mat('餐桌 · 黄色编号')

    # Remove old structural/staircase objects
    for pref in (
        '学生餐厅 · 三号口、绿色幕墙、面砖外墙及分',
        '四号门外 · 内嵌式多层大楼梯、缓步台及各层',
        '小卖部至餐厅 · 绿磨石折返梯、铁花栏杆及双',
    ):
        o = bpy.data.objects.get(pref)
        if o is None:
            ms = [x for x in sc.objects if x.name.startswith(pref)]
            o = ms[0] if ms else None
        if o:
            remove_obj(o)

    # Shift any camphor tree standing inside the flush East Big Staircase wing (lY in [17.5, 27.0], lX in [-22, -2])
    a_inv = radians(-SRV_ROT)
    ci, si = cos(a_inv), sin(a_inv)
    for o in sc.objects:
        if o.type == 'MESH' and o.name.startswith(('香樟', '银杏')):
            dx, dy = o.location.x - SRV_LOC[0], o.location.y - SRV_LOC[1]
            lx = dx * ci - dy * si
            ly = dx * si + dy * ci
            if -24.0 <= lx <= -2.0 and 16.5 <= ly <= 27.2:
                wp = _srv_to_world(lx, 28.5, o.location.z)
                o.location.x, o.location.y = wp.x, wp.y

    # =========================================================================
    # PART 1: REBUILD SERVICE BUILDING SHELL, PURE-SQUARE 3-FLOOR SLABS &
    #         FLUSH EAST BIG-STAIRCASE WING (lY in [17.56, 25.40])!
    # =========================================================================
    def slab(x0, x1, y0, y1, z, m=pearl, thick=0.204):
        if x1 <= x0 + 1e-3 or y1 <= y0 + 1e-3:
            return
        mb.box((x0 + x1) * 0.5, (y0 + y1) * 0.5, z - thick * 0.5, x1 - x0, y1 - y0, thick, m)

    # Ground floor (Z = 0.039) covering main hall + flush East stair bay
    slab(-19.0, 19.0, -7.61, 17.61, 0.039)
    slab(-19.0, -3.50, 17.56, 25.45, 0.039)

    # Base/Shop floor (Z_0 = HI = 3.016):
    #   - Main building: keeps #3 small stair cutout (lX in [-19, -14.47], lY in [4.431, 8.35])
    #   - East stair wing (lY in [17.56, 25.45]): open cutout for 底下的大楼梯 (lX in [-19.0, -13.60], lY in [17.56, 23.80]),
    #     solid base landing at lX in [-13.60, -3.50], lY in [17.56, 25.45] (Flight 1 climbs from lX = -9.80!)
    slab(-19.0, 19.0, -7.61, 4.431, HI)
    slab(-14.47, 19.0, 4.431, 8.35, HI)
    slab(-19.0, 19.0, 8.35, 17.61, HI)
    slab(-13.60, -3.50, 17.56, 25.45, HI)
    slab(-19.0, -13.60, 23.80, 25.45, HI)

    # All 3 Canteen Floors (Z_1=7.055 高三, Z_2=11.094 高二, Z_3=15.133 高一):
    #   1. 100% PURE FOUR-CORNERED RECTANGULAR DINING HALL SLAB: lX in [-13.50, +19.00], lY in [-7.61, +17.61]!
    #   2. Side-2 compact landing (lX in [-14.80, -13.50], lY in [-6.40, -2.48]) — ONLY 1.30m landing right at door!
    #   3. North service/prep strip (lX in [-19.0, -13.50], lY in [-2.48, +17.61]) — walled off cleanly outside dining hall!
    #   4. Side-1 (大楼梯) upper landing in flush East wing (lX in [-18.95, -9.80], lY in [17.56, 25.45])!
    #      Shaft cutout sits strictly in lX in [-9.80, -3.50], lY in [17.56, 25.45] (100% OUTSIDE dining hall!)
    for zf in Z_FLOORS:
        slab(-13.50, 19.0, -7.61, 17.61, zf)
        slab(-14.80, -13.50, -6.40, -2.48, zf)
        slab(-19.0, -13.50, -2.48, 17.61, zf)
        slab(-19.0, -13.50, -7.61, -6.40, zf)
        slab(-18.95, -9.80, 17.56, 25.45, zf)

        # ---- SEAMLESS FURNISHED NORTH EXTENSION OF PURE-SQUARE DINING HALL (lX in [-13.48, -8.50], lY in [-7.48, +17.48]) ----
        # Matching non-slip granite tile grid (0.80m x 0.80m) so floor is 100% continuous from lX=-13.48 to +18.88!
        mb.box(-10.99, 5.00, zf + 0.008, 4.98, 24.96, 0.016, seam)
        for ix in range(6):
            xa = -13.48 + 0.83 * ix
            xb = min(-8.50, xa + 0.83)
            for iy in range(31):
                ya = -7.48 + 0.805 * iy
                yb = min(17.48, ya + 0.805)
                mb.box((xa + xb) * 0.5, (ya + yb) * 0.5, zf + 0.018, xb - xa - 0.006, yb - ya - 0.006, 0.010, tones[(ix * 5 + iy * 3) % 5])
        # Matching white gridded drop-ceiling & bright recessed LED light panels
        mb.box(-10.99, 5.00, zf + 3.84, 4.98, 25.00, 0.045, white2)
        for gx in lin(-13.40, -8.60, 7):
            mb.box(gx, 5.00, zf + 3.81, 0.025, 24.96, 0.018, grille)
        for gy in lin(-7.20, 17.20, 26):
            mb.box(-10.99, gy, zf + 3.81, 4.96, 0.025, 0.018, grille)
        for lx in (-12.2, -9.8):
            for ly in lin(-5.8, 15.8, 7):
                mb.box(lx, ly, zf + 3.79, 0.68, 0.68, 0.05, grille)
                mb.box(lx, ly, zf + 3.75, 0.62, 0.62, 0.025, lit4)
        # Matching white architectural columns aligned with dining hall column rows
        for cy in (-2.0, 5.0, 12.0):
            mb.box(-10.60, cy, zf + 1.92, 0.44, 0.44, 3.84, white2)
            mb.box(-10.60, cy, zf + 0.10, 0.48, 0.48, 0.20, smoke)
        # Matching stainless-steel dining tables with green round stools right inside the front zone!
        # Keep wide 2.6m clear entry aisles directly in front of Side-2 door (lY=-4.43) and Side-1 door (lY=+17.56, lX=-11.50)!
        for ty in (-0.4, 2.2, 6.8, 9.4, 13.6):
            _canteen_table_unit(mb, -11.0, ty, zf + 0.02, 3.10, silver, leg_m, stool_m, num_m)

    # Top ceiling & roof slabs + stone coping caps (main building + East stair bay)
    slab(-19.0, 19.0, -7.61, 17.61, Z_TOP, white2)
    slab(-19.0, 19.0, -7.61, 17.61, Z_ROOF, white2)
    slab(-19.0, -3.50, 17.56, 25.45, Z_TOP, white2)
    slab(-19.0, -3.50, 17.56, 25.45, Z_ROOF, white2)
    for y_cap in (-7.56, 17.56):
        mb.box(0.0, y_cap, Z_ROOF + 0.06, 38.28, 0.34, 0.12, crem)
    mb.box(-18.95, 8.95, Z_ROOF + 0.06, 0.34, 33.30, 0.12, crem)
    mb.box(19.0, 5.0, Z_ROOF + 0.06, 0.34, 25.44, 0.12, crem)
    mb.box(-11.25, 25.40, Z_ROOF + 0.06, 15.70, 0.34, 0.12, crem)
    mb.box(-3.55, 21.50, Z_ROOF + 0.06, 0.34, 8.10, 0.12, crem)

    # South rear wall (lX = +19.0)
    mb.box(19.0, 5.0, Z_ROOF * 0.5, 0.21, 25.22, Z_ROOF, seaTile)

    # West exterior wall (lY = -7.56): full dining hall windows extending cleanly into lX in [-13.5, +18.9]!
    mb.box(0.0, -7.56, HEIGHT * 0.5, 38.0, 0.16, HEIGHT, seaTile)
    for a, b in ((-19.0, -13.46), (-10.54, -1.46), (1.46, 10.54), (13.46, 19.0)):
        mb.box((a + b) * 0.5, -7.56, HEIGHT + 1.95, b - a, 0.18, 3.90, seaTile)
    win_xs_west = [-11.00] + lin(-5.30, 17.34, 6)
    win_w_west = 2.76
    for zf in Z_FLOORS:
        mb.box(0.0, -7.56, zf + 0.39, 38.0, 0.18, 0.78, seaTile)
        mb.box(0.0, -7.56, zf + 3.60, 38.0, 0.18, 0.88, seaTile)
        mb.box(0.0, -7.67, zf + 0.02, 38.12, 0.09, 0.12, crem)
        edges_x = [-19.0]
        for wx in win_xs_west:
            edges_x.extend([wx - win_w_west * 0.5, wx + win_w_west * 0.5])
        edges_x.append(19.0)
        for i in range(0, len(edges_x), 2):
            xa, xb = edges_x[i], edges_x[i + 1]
            if xb > xa + 0.05:
                mb.box((xa + xb) * 0.5, -7.56, zf + 1.97, xb - xa, 0.18, 2.38, seaTile)
        for wx in win_xs_west:
            p = len(mb.verts)
            mb.glazing(0.0, 0.0, 1.97, win_w_west, 2.38, 4, mealglass, white2)
            mb.transform(p, wx, -7.46, 0.0, zf)
            mb.box(wx, -7.30, zf + 0.74, win_w_west + 0.18, 0.28, 0.09, smoke)
            for k in range(10):
                mb.box(wx - 1.30 + k * 0.288, -7.29, zf + 1.24, 0.023, 0.05, 1.04, grille)
            mb.box(wx, -7.29, zf + 1.75, win_w_west + 0.08, 0.072, 0.075, steel4)
    mb.box(0.0, -7.56, (Z_TOP + Z_ROOF) * 0.5, 38.0, 0.18, Z_ROOF - Z_TOP, seaTile)

    # East dining hall wall (lY = +17.56):
    #   - South of East Big Staircase wing (lX in [-3.50, +19.0]): exterior pink-tile wall with 5 bright daylight windows!
    #   - Along East Big Staircase wing (lX in [-19.0, -3.50]):
    #       * Ground/Shop level (Z < 7.05): solid partition wall
    #       * Canteen floors (Z_1, Z_2, Z_3): solid interior wall at lX in [-19.0, -13.50] & [-9.90, -3.50],
    #         with the WIDE OPEN PARALLEL INWARD DOOR at lX in [-13.10, -9.90] (center lX = -11.50)!
    mb.box(0.0, 17.56, 3.52, 38.0, 0.18, 7.04, seaTile)
    win_xs_east = lin(-1.20, 16.40, 5)
    win_w_east = 2.48
    for zf in Z_FLOORS:
        mb.box(7.75, 17.56, zf + 0.40, 22.50, 0.18, 0.80, seaTile)
        mb.box(7.75, 17.56, zf + 3.58, 22.50, 0.18, 0.92, seaTile)
        mb.box(7.75, 17.67, zf + 0.02, 22.62, 0.09, 0.12, crem)
        edges_x = [-3.50]
        for wx in win_xs_east:
            edges_x.extend([wx - win_w_east * 0.5, wx + win_w_east * 0.5])
        edges_x.append(19.0)
        for i in range(0, len(edges_x), 2):
            xa, xb = edges_x[i], edges_x[i + 1]
            if xb > xa + 0.05:
                mb.box((xa + xb) * 0.5, 17.56, zf + 1.96, xb - xa, 0.18, 2.34, seaTile)
        for wx in win_xs_east:
            p = len(mb.verts)
            mb.glazing(0.0, 0.0, 1.96, win_w_east, 2.34, 4, mealglass, white2)
            mb.transform(p, wx, 17.46, 180.0, zf)
            mb.box(wx, 17.30, zf + 0.77, win_w_east + 0.16, 0.26, 0.10, white2)
    mb.box(0.0, 17.56, (Z_TOP + Z_ROOF) * 0.5, 38.0, 0.18, Z_ROOF - Z_TOP, seaTile)

    # Exterior enclosing walls of the flush East Big Staircase wing (lY = +25.40, South end lX = -3.50)
    mb.box(-11.25, 25.40, 3.52, 15.50, 0.18, 7.04, seaTile)
    mb.box(-3.55, 21.50, Z_ROOF * 0.5, 0.18, 7.90, Z_ROOF, seaTile)
    for zf in Z_FLOORS:
        # Daylight windows along East stairwell outer wall lY = 25.40
        mb.box(-11.25, 25.40, zf + 0.40, 15.50, 0.18, 0.80, seaTile)
        mb.box(-11.25, 25.40, zf + 3.58, 15.50, 0.18, 0.92, seaTile)
        mb.box(-11.25, 25.51, zf + 0.02, 15.60, 0.09, 0.12, crem)
        wxs_st = [-15.20, -4.70]
        ex_st = [-19.0, -16.44, -13.96, -5.94, -3.50]
        for i in range(0, len(ex_st) - 1, 2):
            xa, xb = ex_st[i], ex_st[i + 1]
            if xb > xa + 0.05:
                mb.box((xa + xb) * 0.5, 25.40, zf + 1.96, xb - xa, 0.18, 2.34, seaTile)
        # Pier between the two stairwell windows
        mb.box(-9.95, 25.40, zf + 1.96, 8.02, 0.18, 2.34, seaTile)
        for wx in wxs_st:
            p = len(mb.verts)
            mb.glazing(0.0, 0.0, 1.96, 2.48, 2.34, 4, mealglass, white2)
            mb.transform(p, wx, 25.30, 180.0, zf)
    mb.box(-11.25, 25.40, (Z_TOP + Z_ROOF) * 0.5, 15.50, 0.18, Z_ROOF - Z_TOP, seaTile)

    # North facade facing Gate 4 (lX = -18.91):
    #   - Main building portion lY in [-7.61, +17.56]: solid pink-tiled facade with #3 doorway (lY in [4.43, 7.45], Z < 3.12)
    mb.box(-18.91, -1.59, 1.54, 0.18, 12.04, 3.12, seaTile)
    mb.box(-18.91, 12.50, 1.54, 0.18, 10.12, 3.12, seaTile)
    mb.box(-18.91, 4.98, (3.08 + Z_ROOF) * 0.5, 0.18, 25.18, Z_ROOF - 3.08, seaTile)
    #   - East ground pier next to 底下的大楼梯 (lY in [23.80, 25.45], Z < 5.30)
    mb.box(-18.91, 24.62, 2.65, 0.22, 1.68, 5.30, seaTile)
    #   - GREEN GLASS CURTAIN WALL over the flush East Big Staircase wing (lX = -18.96, lY in [17.56, 25.45], Z in [5.25, 19.85])!
    cw_y0, cw_y1 = 17.56, 25.45
    cw_z0, cw_z1 = 5.25, 19.85
    mb.box(-18.96, (cw_y0 + cw_y1) * 0.5, (cw_z0 + cw_z1) * 0.5, 0.055, cw_y1 - cw_y0, cw_z1 - cw_z0, curtain_g)
    for my in lin(cw_y0, cw_y1, 8):
        mb.box(-19.00, my, (cw_z0 + cw_z1) * 0.5, 0.11, 0.08, cw_z1 - cw_z0, curtain_f)
    for mz in lin(cw_z0, cw_z1, 11):
        mb.box(-19.00, (cw_y0 + cw_y1) * 0.5, mz, 0.11, cw_y1 - cw_y0, 0.085, curtain_f)
    mb.box(-18.91, (cw_y0 + cw_y1) * 0.5, (cw_z1 + Z_ROOF) * 0.5, 0.22, cw_y1 - cw_y0, Z_ROOF - cw_z1, seaTile)

    # Detailed North facade fixtures (built in local front frame & rotated -90° onto lX = -19.01)
    p = len(mb.verts)
    for wx in (-15.0, -11.5, -2.83, 0.35, 3.24, 6.14):
        for hh in (1.67, 4.85, 8.98, 13.12, 17.27):
            mb.glazing(wx, -0.071, hh, 1.67, 1.53, 3, spruce, steel4)
            mb.box(wx, -0.16, hh - 0.80, 1.86, 0.34, 0.098, white2)
            for k in range(8):
                mb.box(wx - 0.78 + k * 0.223, -0.238, hh, 0.021, 0.023, 1.57, guard_g)
            for dh in (-0.75, -0.39, 0.29, 0.76):
                mb.box(wx, -0.229, hh + dh, 1.67, 0.039, 0.033, guard_g)
        if -4.0 < wx < 4.0:
            for az in (2.74, 6.53, 10.66, 14.78):
                mb.box(wx - 0.87, -0.276, az, 0.91, 0.51, 0.51, white2)
                mb.rod((wx - 0.98, -0.538, az), (wx - 0.98, -0.551, az), 0.213, smoke, 22)
                mb.tube([(wx - 0.42, -0.183, az), (wx - 0.22, -0.172, az - 0.27), (wx + 0.13, -0.102, az - 0.30)], 0.026, white2, 10)
    mb.rod((-4.30, -0.15, 2.88), (7.40, -0.15, 2.88), 0.036, gas_y, 14)
    mb.rod((-4.30, -0.15, 0.20), (-4.30, -0.15, 19.20), 0.036, gas_y, 14)
    for dx in (-17.20, -4.18, 4.63, 7.32):
        mb.rod((dx, -0.141, 0.194), (dx, -0.141, 20.40), 0.061, white2, 14)
    mb.box(-5.97, -0.18, 3.556, 3.40, 0.11, 0.72, mealBlue)
    mb.lettering('学生餐厅', -5.78, -0.26, 3.57, 0.39, white, True)
    mb.rod((-7.26, -0.24, 3.566), (-7.26, -0.275, 3.566), 0.31, blue, 28)
    mb.lettering('3', -7.26, -0.295, 3.56, 0.46, white, True)
    for s in SIDES:
        for j in range(6):
            gx = -5.96 + s * (1.41 - j * 0.035)
            mb.box(gx, -0.075, 1.52, 0.021, 0.17, 2.94, steel4)
    mb.box(1.78, -0.066, 1.925, 1.025, 0.05, 0.473, mealBlue)
    mb.lettering('学生餐厅', 1.78, -0.112, 1.912, 0.171, white2, True)
    mb.transform(p, -19.01, 0.0, -90.0)

    mb.flush('学生餐厅 · 三号口、绿色幕墙、面砖外墙及分层楼板', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.008)

    # =========================================================================
    # PART 2: REBUILD SIDE-1 BIG STAIRCASE (四号门侧 · 大楼梯)
    #   Flush OUTSIDE East dining wall (lY in [17.56, 25.40]):
    #   Stepping off Flight 2 -> turn LEFT through parallel inward door at lY = +17.56 ->
    #   INSTANTLY INSIDE THE PURE-SQUARE FURNISHED DINING HALL (ZERO empty lobby!!)!
    # =========================================================================
    # 2A. Bottom wide 底下的大楼梯 (NO middle handrail!) + Paved Forecourt Apron (NO grass under stair toe!)
    road_m = get_mat('校道 · 深灰')
    stone_m = get_mat('步道 · 浅花岗石')
    mb.box(-22.8, 20.75, -0.055, 8.20, 11.40, 0.145, road_m)
    mb.box(-22.8, 26.55, -0.040, 8.20, 0.26, 0.16, stone_m)
    mb.box(-26.95, 20.75, -0.040, 0.26, 11.70, 0.16, stone_m)
    _tread(mb, -19.20, -13.60, 20.75, 5.95, 0.022, HI, 16, slate6, smoke, solid=True)
    mb.box(-16.40, 23.82, HI * 0.5, 5.80, 0.24, HI + 0.12, seaTile)
    mb.box(-16.40, 23.82, HI + 0.10, 5.86, 0.30, 0.08, crem)
    mb.box(-13.62, 24.62, (Z_FLOORS[0] - 0.10) * 0.5, 0.22, 1.65, Z_FLOORS[0] - 0.10, white2)
    mb.box(-16.40, 17.64, HI * 0.5, 5.80, 0.22, HI + 0.12, seaTile)
    mb.box(-16.40, 17.64, HI + 0.10, 5.86, 0.28, 0.08, crem)
    # Outer handrails ONLY (ZERO middle rail!)
    for ry in (17.85, 23.65):
        _bars(mb, -19.15, -13.65, ry, 0.022, HI, steel4, wood, fancy=False)
    for lx in (-17.2, -14.8, -12.0):
        mb.box(lx, 20.75, Z_FLOORS[0] - 0.24, 1.35, 0.34, 0.07, lit4)

    # 2B. Per-Floor Double-Flight U-Turn Staircase (Z_0->Z_1 高三, Z_1->Z_2 高二, Z_2->Z_3 高一):
    #     - Flight 1 on RIGHT of +X climb: lY in [17.75, 21.15] (center 19.45, w=3.36m), lX: -9.80 -> -5.60 (+X)
    #     - Half-landing U-turn: lX in [-5.60, -3.60], lY in [17.56, 25.35], Z = mid_z
    #     - Flight 2 on LEFT returning -X: lY in [21.85, 25.20] (center 23.525, w=3.32m), lX: -5.60 -> -9.80 (-X)
    for fi, base_z in enumerate([HI, Z_FLOORS[0], Z_FLOORS[1]]):
        mid_z = base_z + STEP_H * 0.5
        top_z = base_z + STEP_H

        _tread(mb, -9.80, -5.60, 19.45, 3.36, base_z, mid_z, 12, jade6, smoke, solid=False)
        mb.box(-4.60, 21.48, mid_z - 0.105, 2.04, 7.80, 0.21, pearl)
        _tread(mb, -5.60, -9.80, 23.525, 3.32, mid_z, top_z, 12, jade6, smoke, solid=False)

        _bars(mb, -9.78, -5.62, 21.16, base_z, mid_z, metal, wood, fancy=True)
        _bars(mb, -5.62, -9.78, 21.84, mid_z, top_z, metal, wood, fancy=True)
        _bars_y(mb, -5.62, 21.16, 21.84, mid_z, mid_z, metal, wood, fancy=False)
        mb.rod((-9.72, 17.72, base_z + 0.95), (-5.68, 17.72, mid_z + 0.95), 0.028, steel4, 14)
        mb.rod((-5.68, 25.24, mid_z + 0.95), (-9.72, 25.24, top_z + 0.95), 0.028, steel4, 14)

        mb.box(-3.68, 21.48, mid_z + 2.85, 0.08, 2.20, 0.26, lit4)
        mb.box(-14.20, 21.48, top_z + 3.76, 2.20, 0.45, 0.07, lit4)
        # Bright recessed LED panels directly above Side-1 upper landing & dining hall door!
        mb.box(-11.50, 20.50, top_z + 3.76, 2.40, 0.55, 0.07, lit4)
        mb.box(-15.50, 21.50, top_z + 3.76, 2.20, 0.55, 0.07, lit4)

    # Solid wall separating Side-1 stair shaft from dining hall along lY = 17.56, lX in [-9.80, -3.50]
    # AND along North prep strip lX in [-18.95, -13.50]
    mb.box(-6.65, 17.56, (HI + Z_TOP) * 0.5, 6.32, 0.18, Z_TOP - HI, white2)
    mb.box(-16.22, 17.56, (HI + Z_TOP) * 0.5, 5.46, 0.18, Z_TOP - HI, white2)
    mb.box(-11.65, 17.56, HI + 1.95, 3.70, 0.18, 3.90, white2)

    # 2C. Upper Floor PARALLEL INWARD-OPENING (-Y) Doors at lY = +17.56, lX in [-13.10, -9.90] on ALL 3 CANTEEN FLOORS!
    #     Stepping through opens IMMEDIATELY into the 100% pure-square furnished dining hall (ZERO empty lobby!)
    for fi, zf in enumerate(Z_FLOORS):
        # Flanking narrow glazed strips filling [-13.50, -13.10] and [-9.90, -9.80]
        mb.box(-13.30, 17.56, zf + 1.96, 0.40, 0.18, 3.92, white2)
        p = len(mb.verts)
        _double_glass_door(mb, 3.20, FLOOR_LABELS[fi], silver, steel4, mealglass, mealBlue, crem, white, swing_deg=78.0)
        mb.transform(p, -11.50, 17.56, 180.0, zf)

        # Safety guardrail along landing drop-off at lX = -9.80
        if fi < 2:
            _bars_y(mb, -9.80, 21.16, 21.84, zf, zf, metal, wood, fancy=False)
        else:
            _bars_y(mb, -9.80, 17.68, 21.84, zf, zf, metal, wood, fancy=True)

    mb.flush('四号门外 · 内嵌式多层大楼梯、缓步台及各层食堂入口', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.006)

    # =========================================================================
    # PART 3: REBUILD SIDE-2 SHOP STAIRCASE + STRAIGHT SOLID NORTH DINING WALL (lX = -13.50)
    #   ZERO empty plaza! Stepping off Side-2 stairs (lX = -14.80) takes 1 step across a
    #   normal 1.30m enclosed stair landing directly through the FACING double door at
    #   lX = -13.50, lY = -4.43 -> INSTANTLY INSIDE THE 100% PURE-SQUARE FURNISHED DINING HALL!
    # =========================================================================
    for fi, base_z in enumerate([HI, Z_FLOORS[0], Z_FLOORS[1]]):
        mid_z = base_z + STEP_H * 0.5
        top_z = base_z + STEP_H

        # Flight 1 on LEFT of -X climb (lY = -5.41, lX: -14.80 -> -17.75)
        _tread(mb, -14.80, -17.75, -5.409, 1.878, base_z, mid_z, 12, jade6, smoke, solid=False)
        # Half-landing slab
        mb.box(-18.31, -4.443, mid_z - 0.111, 1.16, 3.913, 0.222, pearl)
        # Flight 2 returning +X on RIGHT (lY = -3.46, lX: -17.75 -> -14.80)
        _tread(mb, -17.75, -14.80, -3.464, 1.875, mid_z, top_z, 12, jade6, smoke, solid=False)

        _bars(mb, -14.80, -17.75, -4.494, base_z, mid_z, metal, wood, fancy=True)
        _bars(mb, -14.80, -17.75, -4.381, top_z, mid_z, metal, wood, fancy=True)

        for zz in (mid_z + 0.52, mid_z + 0.98, mid_z + 1.45):
            mb.box(-18.787, -4.425, zz, 0.038, 3.784, 0.014, greykerb)
        p = len(mb.verts)
        mb.glazing(0.0, 0.0, mid_z + 1.30, 2.48, 1.95, 4, gdoor2, white2)
        mb.transform(p, -18.71, -4.466, 90.0)

        # Compact stairwell ceiling light directly above the 1.30m door landing
        mb.box(-14.15, -4.43, top_z + 3.78, 0.65, 1.40, 0.06, lit4)

    # Stairwell shaft side walls full-height (HI -> Z_TOP) along lX in [-18.95, -14.80];
    # compact 1.30m landing enclosure walls (lX in [-14.80, -13.50]) ONLY on canteen floors (Z_FLOORS[0] -> Z_TOP)
    # so the shop corridor at Z = HI connects wide-open to the bottom of Side-2 Flight 1!
    for wy in (-2.489, -6.394):
        mb.box(-16.875, wy, (HI + Z_TOP) * 0.5, 4.16, 0.14, Z_TOP - HI, crem)
        mb.box(-14.15, wy, (Z_FLOORS[0] + Z_TOP) * 0.5, 1.32, 0.14, Z_TOP - Z_FLOORS[0], crem)

    # Straight unbroken North wall of the pure-square dining hall along lX = -13.50 across the ENTIRE width [-7.56, +17.56]!
    #   - Directly FACING Side-2 stairwell at lY = -4.43 (width 2.90m, lY in [-5.88, -2.98]): open double glass canteen door!
    #   - Solid plastered white dining hall wall along lY in [-7.56, -5.88] and lY in [-2.98, +17.56] (ZERO empty lobby, ZERO protrusion!)
    for fi, zf in enumerate(Z_FLOORS):
        if fi == 2:
            _bars(mb, -18.78, -14.80, -6.35, zf, zf, metal, wood, fancy=True)
            _bars_y(mb, -14.80, -6.35, -4.45, zf, zf, metal, wood, fancy=True)
        else:
            _bars(mb, -18.78, -14.80, -6.35, zf, zf, metal, wood, fancy=True)

        # Solid straight North wall segments of the pure-square dining hall on lX = -13.50
        mb.box(-13.50, -6.72, zf + 1.96, 0.18, 1.68, 3.92, white2)
        mb.box(-13.50, 7.29, zf + 1.96, 0.18, 20.54, 3.92, white2)
        # Interior baseboard & dado trim along dining-hall side (+X face of lX = -13.50)
        mb.box(-13.40, 7.29, zf + 0.09, 0.03, 20.48, 0.18, smoke)
        mb.box(-13.40, 7.29, zf + 1.15, 0.03, 20.48, 0.06, crem)

        # Facing double glass canteen entrance door directly at lX = -13.50, lY = -4.43!
        p = len(mb.verts)
        _double_glass_door(mb, 2.90, FLOOR_LABELS[fi], silver, steel4, mealglass, mealBlue, crem, white, swing_deg=76.0)
        mb.transform(p, -13.50, -4.43, -90.0, zf)

    mb.flush('小卖部至餐厅 · 绿磨石折返梯、铁花栏杆及双开门', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.006)

    # =========================================================================
    # PART 4: KEEP DINING HALL 100% PURE-SQUARE (NO NOTCH!), REMOVE OLD OVERLAPPING
    #         PVC CURTAINS AT x < -8.30, AND INSTANCE ALL 3 FLOORS (高三/高二/高一)!
    # =========================================================================
    dh = one_obj('学生餐厅 · 一字排开八窗口')
    bm = bmesh.new()
    bm.from_mesh(dh.data)
    bm.faces.ensure_lookup_table()
    mat_names = [m.name if m else '' for m in dh.data.materials]
    del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        mn = mat_names[f.material_index] if f.material_index < len(mat_names) else ''
        # Remove old PVC curtains & divider rod at x < -8.30 so original dining hall blends 100% seamlessly into our lX in [-13.50, -8.50] extension!
        if c.x < -8.25 and mn in ('门帘 · 透明软胶', '不锈钢', '铝窗青玻璃'):
            del_faces.append(f)
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context='FACES')
        print(f"V9_ITEM8_CLEANED_CURTAINS: removed {len(del_faces)} old divider faces for seamless 32.4m x 25.1m pure-square hall!", flush=True)
    bm.normal_update()
    bm.to_mesh(dh.data)
    bm.free()
    dh.data.update()

    col_s = bpy.data.collections.get(col_srv)
    base_dh_z = dh.location.z  # 6.889
    for idx, label in ((1, '高二食堂'), (2, '高一食堂')):
        nm = f'学生餐厅 · {label} · 八窗口纵列餐桌与绿圆凳'
        old = bpy.data.objects.get(nm)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        dup = bpy.data.objects.new(nm, dh.data)
        col_s.objects.link(dup)
        dup.location = (dh.location.x, dh.location.y, base_dh_z + idx * STEP_H)
        dup.rotation_euler = dh.rotation_euler.copy()
        dup.scale = dh.scale.copy()

    col_lt = bpy.data.collections.get('10  摄影 | 日光')
    if col_lt:
        orig_lights = [o for o in col_lt.objects if o.type == 'LIGHT' and o.name.startswith('食堂 · 吊顶散射') and 'V9' not in o.name]
        for idx, tag in ((1, 'V9_高二'), (2, 'V9_高一')):
            for i, lt in enumerate(orig_lights):
                if i % 2 == 1:
                    continue
                nl = bpy.data.objects.new(f'{tag}_{lt.name}', lt.data)
                col_lt.objects.link(nl)
                nl.location = (lt.location.x, lt.location.y, lt.location.z + idx * STEP_H)
                nl.rotation_euler = lt.rotation_euler.copy()

        # Bright overhead bounce lights inside Side-1 Big Staircase upper landings (so qa_2901 renders crisp & bright!)
        for fi, zf in enumerate(Z_FLOORS):
            lname = f'V9_大楼梯梯间照明_{fi + 1}'
            old_l = bpy.data.objects.get(lname)
            if old_l:
                bpy.data.objects.remove(old_l, do_unlink=True)
            ld = bpy.data.lights.new(lname, type='AREA')
            ld.energy = 320.0
            ld.shape = 'RECTANGLE'
            ld.size = 3.8
            ld.size_y = 2.8
            ld.color = (1.0, 0.97, 0.92)
            lo = bpy.data.objects.new(lname, ld)
            col_lt.objects.link(lo)
            lo.location = _srv_to_world(-12.8, 21.0, zf + 3.60)
            lo.rotation_euler = (0.0, 0.0, radians(SRV_ROT))

    # Clamp '上层小卖部 · 长廊' North edge behind North facade
    ob_shop_cor = bpy.data.objects.get('上层小卖部 · 长廊、右侧房门和左转采光口')
    if ob_shop_cor:
        bm_sc = bmesh.new()
        bm_sc.from_mesh(ob_shop_cor.data)
        for v in bm_sc.verts:
            if v.co.x < -18.88 and v.co.y > 4.0:
                v.co.x = -18.88
        bm_sc.normal_update()
        bm_sc.to_mesh(ob_shop_cor.data)
        bm_sc.free()
        ob_shop_cor.data.update()

    bpy.context.view_layer.update()
    print("V9_ITEM8_CANTEEN_PURE_SQUARE_ZERO_LOBBY_COMPLETE", flush=True)
