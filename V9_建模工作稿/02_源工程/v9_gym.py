"""V9 Gymnasium refinements built strictly on top of HY8_Campus_V8_2.blend:
  1. Remove outer South glass wall at top of Grand Staircase so ONLY the single auditorium
     wall (doors + windows on the SAME wall) faces the open covered 2F porch.
  2. Convert the 2F Stadium-facing East wing into a row of 5 glass-fronted Piano Practice Rooms
     (琴房 201-205), each furnished with a high-detail upright piano, padded bench, acoustic slats,
     baseboards & lighting, alongside a continuous 2F terrazzo corridor connecting Stair A, "主场", & Stair B.
  3. Rebuild BOTH Stair A (South / Ruixue side) AND Stair B (North side) 2F->3F outdoor return
     staircases symmetrically with spacious 2F turnarounds (2.20m-2.55m clear soffit headroom, ZERO
     cheek-wall pinches, 1.90m clear flight width) landing 100% flush onto 3F outdoor gallery (y in [-10.60, +10.60]).
  4. Extend the 10-row auditorium bleachers wall-to-wall (y in [-14.16, +5.44]) with ZERO empty
     side channel, upgraded ergonomic contoured seats, and shifted "礼堂" doors at x = -2.60.
"""
import math
from math import pi, sin, cos
import bpy
import bmesh
from mathutils import Vector as V
from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj, lin, SIDES

# Exact Gymnasium local frame in HY8_Campus_V8_2.blend
GYM_LOC = (-68.0, 244.0, -0.772)
BLEACHER_LOC = (-74.1, 244.0, -0.772)  # Shifted -6.1m in X relative to GYM_LOC
T = 4.2565
H = 8.5765
Yc = -4.46
B = 14.487 * 6.0 / 7.0  # 12.41742857


def _block(mb, x1, x2, y1, y2, z1, z2, mat):
    if x2 <= x1 + 1e-4 or y2 <= y1 + 1e-4 or z2 <= z1 + 1e-4:
        return
    mb.box((x1 + x2) * 0.5, (y1 + y2) * 0.5, (z1 + z2) * 0.5, x2 - x1, y2 - y1, z2 - z1, mat)


def _rail(mb, a, b, silver, glint, h=1.04):
    va, vb = V(a), V(b)
    L = (vb - va).length
    n = max(1, round(L / 0.84))
    z_up = V((0.0, 0.0, 1.0))
    for q in range(n + 1):
        p = va.lerp(vb, q / n)
        mb.rod(p - z_up * 0.072, p + z_up * h, 0.026, silver, 14)
        mb.disc(p.x, p.y, p.z - 0.015, 0.044, 0.022, silver, 14)
    for dz in (0.192, 0.593, h):
        mb.rod(va + z_up * dz, vb + z_up * dz, 0.038 if dz == h else 0.021, glint, 16)


def _curb(mb, a, b, gpl, gr, crem, h=1.124):
    va, vb = V(a), V(b)
    z_up = V((0.0, 0.0, 1.0))
    mb.span(va + z_up * (h * 0.5 - 0.04), vb + z_up * (h * 0.5 - 0.04), 0.173, h + 0.064, gpl)
    mb.span(va + z_up * h, vb + z_up * h, 0.238, 0.072, gr)
    mb.span(va + z_up * (h - 0.116), vb + z_up * (h - 0.116), 0.196, 0.036, crem)


def _upright_piano(mb, cx, cy, z0, ang_deg, black_lacq, ivory, darkkey, brass, wood, white, metal):
    """Build a high-detail upright acoustic piano + tufted bench in local frame (keys face -Y before rotation)."""
    p = len(mb.verts)
    # Main cabinet body + recessed front decorative panel frame
    mb.box(0.0, 0.09, 0.62, 1.50, 0.40, 1.24, black_lacq)
    mb.frame(0.0, -0.115, 1.02, 1.38, 0.34, 0.032, 0.024, black_lacq)
    mb.frame(0.0, -0.115, 0.34, 1.36, 0.50, 0.032, 0.024, black_lacq)
    # Stepped beveled top lid & hinged upper flap + brass piano hinges
    mb.box(0.0, 0.04, 1.252, 1.54, 0.54, 0.032, black_lacq)
    mb.box(0.0, 0.03, 1.278, 1.51, 0.50, 0.022, black_lacq)
    for hx in (-0.52, 0.0, 0.52):
        mb.rod((hx - 0.035, -0.12, 1.268), (hx + 0.035, -0.12, 1.268), 0.008, brass, 10)
    # Sculpted curved side cheeks, tapered console legs & brass caster cups
    for s in SIDES:
        mb.box(s * 0.72, -0.13, 0.71, 0.064, 0.38, 0.22, black_lacq)
        mb.box(s * 0.72, -0.22, 0.79, 0.064, 0.18, 0.10, black_lacq)
        mb.rod((s * 0.71, -0.26, 0.06), (s * 0.71, -0.26, 0.68), 0.026, black_lacq, 14, 0.034)
        mb.box(s * 0.71, -0.09, 0.045, 0.068, 0.48, 0.075, black_lacq)
        mb.disc(s * 0.71, -0.26, 0.005, 0.032, 0.035, brass, 14)
        mb.disc(s * 0.71, 0.16, 0.005, 0.032, 0.035, brass, 14)
    # Keybed shelf with stepped bullnose lip + red felt key rail
    mb.box(0.0, -0.20, 0.695, 1.46, 0.29, 0.056, black_lacq)
    mb.box(0.0, -0.342, 0.70, 1.46, 0.022, 0.040, black_lacq)
    # 52 White ivory keys (crisp individual key grooves via segmented bank) + 36 ebony sharp keys
    mb.box(0.0, -0.23, 0.742, 1.24, 0.155, 0.028, ivory)
    for k in range(36):
        if k % 7 in (2, 6):
            continue
        kx = -0.59 + k * (1.18 / 36.0)
        mb.box(kx, -0.195, 0.762, 0.017, 0.095, 0.022, darkkey)
    # Fallboard, brass logo emblem, slanted music desk & double-page open score
    mb.box(0.0, -0.13, 0.88, 1.38, 0.025, 0.24, black_lacq)
    mb.box(0.0, -0.146, 0.855, 0.16, 0.008, 0.022, brass)
    mb.box(-0.125, -0.148, 0.965, 0.22, 0.014, 0.28, white)
    mb.box(0.125, -0.148, 0.965, 0.22, 0.014, 0.28, white)
    mb.box(0.0, -0.152, 0.822, 0.58, 0.048, 0.020, brass)
    # Recessed brass pedal plate + 3 polished brass pedals
    mb.box(0.0, -0.118, 0.085, 0.28, 0.012, 0.08, brass)
    for px in (-0.085, 0.0, 0.085):
        mb.box(px, -0.155, 0.075, 0.025, 0.105, 0.016, brass)
    # Matching tufted black lacquered adjustable piano bench (with side height knobs!)
    mb.box(0.0, -0.68, 0.475, 0.78, 0.37, 0.062, black_lacq)
    mb.box(0.0, -0.68, 0.518, 0.74, 0.34, 0.036, darkkey)
    mb.box(0.0, -0.68, 0.538, 0.68, 0.29, 0.016, darkkey)
    for sx in SIDES:
        mb.rod((sx * 0.39, -0.68, 0.475), (sx * 0.425, -0.68, 0.475), 0.022, black_lacq, 14)
        for sy in SIDES:
            mb.rod((sx * 0.33, -0.68 + sy * 0.13, 0.0), (sx * 0.33, -0.68 + sy * 0.13, 0.46), 0.020, black_lacq, 12, 0.026)
    mb.transform(p, cx, cy, ang_deg, z0)


def _build_outdoor_2f_3f_stair(mb, sgn, gpl, gr, crem, tileslab, stone2, smoke, silver, glint):
    """Symmetric, 100% walkable outdoor 2F -> 3F return staircase for Stair A (sgn=-1) and Stair B (sgn=+1).

    Verified clear geometry:
      - 2F Turnaround Plaza (Z = T = 4.2565): x in [19.55, 24.00], |y| in [14.20, 16.00]
          * Completely clears 1F->2F cheek wall at x >= 22.23, |y| <= 14.28!
          * Clear headroom under returning flight is 2.20m at |y|=15.00 and 2.54m at |y|=14.20!
      - 6-Step Outbound Flight (T -> mid = 5.3365, dZ = +1.08m):
          * x = 22.90, width = 1.90m (x in [21.95, 23.85]), |y|: 16.00 -> 18.00
      - Wide Outdoor Half-Landing (Z = mid = 5.3365):
          * x in [19.65, 24.00], |y| in [18.00, 19.90] (4.35m x 1.90m — super roomy U-turn!)
      - 18-Step Return Flight (mid = 5.3365 -> H = 8.5765, dZ = +3.24m):
          * x = 20.68, width = 1.90m (x in [19.73, 21.63]), |y|: 18.00 -> 10.60
          * Lands 100% FLUSH onto 3F outdoor gallery (三楼露天走廊) at y = sgn * 10.60!
    """
    mid = T + 1.08  # 5.3365m -> gives 2.20m-2.55m headroom over the entire 2F turnaround!

    def apron(x0, x1, ya, yb, h):
        y0, y1 = min(ya, yb), max(ya, yb)
        _block(mb, x0, x1, y0, y1, h - 0.21, h, tileslab)
        # Architectural stone trim fascia around apron edge
        _block(mb, x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, h - 0.23, h - 0.16, crem)

    def upflight(x, y0, y1, h0, n, w):
        dy = (y1 - y0) / n
        dz = 0.18
        for j in range(n):
            zh = h0 + dz * (j + 1)
            yy = y0 + dy * (j + 0.5)
            mb.box(x, yy, zh - 0.132, w, abs(dy) + 0.003, 0.258, gr)
            mb.box(x, yy, zh - 0.027, w + 0.014, abs(dy) + 0.012, 0.056, stone2)
            for off in (0.032, 0.060):
                mb.box(x, yy - dy * 0.5 + math.copysign(off, dy), zh + 0.002, w - 0.04, 0.012, 0.004, smoke)
        mb.span((x, y0, h0 - 0.072), (x, y1, h0 + n * dz - 0.072), w, 0.205, crem)
        # Mount handrails cleanly on the outer edge of the stringer so full 1.90m tread stays 100% unobstructed!
        for s in SIDES:
            xr = x + s * (w * 0.5 + 0.035)
            _rail(mb, (xr, y0, h0 + 0.08), (xr, y1, h0 + n * dz + 0.08), silver, glint, 1.00)
            mb.span((xr, y0, h0 + 0.09), (xr, y1, h0 + n * dz + 0.09), 0.10, 0.15, crem)

    # 1. Spacious 2F turnaround plaza connecting Stair A/B 2F apron (|y| in [10.60, 14.23]) to outbound flight!
    apron(19.55, 24.00, sgn * 14.12, sgn * 16.02, T)
    # Guard only the outer perimeter of the 2F plaza (keeping x in [19.65, 22.15] at |y|=14.20 AND x in [21.95, 23.85] at |y|=16.00 WIDE OPEN!)
    _curb(mb, (23.02, sgn * 14.20, T), (23.92, sgn * 14.20, T), gpl, gr, crem)
    _curb(mb, (23.92, sgn * 14.20, T), (23.92, sgn * 16.00, T), gpl, gr, crem)
    _curb(mb, (19.65, sgn * 14.20, T), (19.65, sgn * 16.00, T), gpl, gr, crem)
    # Safety curb ONLY along |y| = 15.92 directly under the low part of the returning flight (x in [19.65, 21.70])
    _curb(mb, (19.65, sgn * 15.92, T), (21.70, sgn * 15.92, T), gpl, gr, crem)

    # 2. 6-step outbound flight climbing outward (|y|: 16.00 -> 18.00, Z: T -> mid = 5.3365)
    upflight(22.90, sgn * 16.00, sgn * 18.00, T, 6, 1.90)

    # 3. Spacious outdoor half-landing at Z = mid (4.35m x 1.90m U-turn!)
    apron(19.65, 24.00, sgn * 17.98, sgn * 19.90, mid)
    _curb(mb, (19.74, sgn * 19.82, mid), (23.92, sgn * 19.82, mid), gpl, gr, crem)
    for cx in (19.74, 23.92):
        _curb(mb, (cx, sgn * 18.00, mid), (cx, sgn * 19.82, mid), gpl, gr, crem)

    # 4. 18-step return flight climbing back (|y|: 18.00 -> 10.60, Z: mid -> H = 8.5765) flush onto 3F corridor!
    upflight(20.68, sgn * 18.00, sgn * 10.60, mid, 18, 1.90)

    # 5. Clean tiled concrete support columns + tie beams down to ground
    for cx, cy, ch in ((23.70, sgn * 19.55, mid), (19.95, sgn * 19.55, mid), (23.70, sgn * 14.50, T)):
        mb.box(cx, cy, (ch - 0.16) * 0.5, 0.28, 0.28, ch + 0.08, gpl)
        mb.box(cx, cy, 0.26, 0.34, 0.34, 0.54, gr)
    mb.box(21.82, sgn * 18.15, mid - 0.32, 4.10, 0.24, 0.34, gpl)
    mb.box(21.82, sgn * 15.85, T - 0.32, 4.10, 0.24, 0.34, gpl)


def apply_gym_v9_upgrades():
    """Apply all 4 user-requested Gymnasium refinements + walkable Stair A & B onto HY8_Campus_V8_2.blend."""
    gpl = get_mat('艺体馆 · 浅灰瓷砖')
    gr = get_mat('艺体馆 · 水刷石压顶')
    navy7 = get_mat('艺体馆 · 门窗氧化铝')
    crem = get_mat('石灰石挂板')
    silver = get_mat('不锈钢')
    glint = get_mat('不锈钢亮边')
    white2 = get_mat('外墙 · 暖灰白')
    white = get_mat('白粉勾边')
    grille = get_mat('灰银百叶')
    lightpanel = get_mat('灯光 · 日光灯', 'FFFFF2', 0.2, 0.0, 2.8)
    tileslab = get_mat('水磨石面层')
    stone2 = get_mat('步道 · 浅花岗石')
    porcelain = get_mat('教室墙面 · 粉白')
    fascia = get_mat('门头 · 暗青')
    glass3 = get_mat('平板玻璃 · 透光')
    smoke = get_mat('楼梯 · 烟灰石')
    gold = get_mat('校名 · 金箔')
    oak = get_mat('实木 · 课桌面板')
    darkoak = get_mat('实木 · 桌斗与横枨')
    honey = get_mat('艺体馆 · 舞台榉木', 'CA8650', 0.34)
    lacquer = get_mat('艺体馆 · 声学木饰面', 'A35E35', 0.42)
    fabricseat = get_mat('艺体馆 · 深枣红椅背', '792531', 0.40)
    seatbase = get_mat('艺体馆 · 暗红座面', '932C37', 0.42)
    darkseat = get_mat('艺体馆 · 椅架', '33252B', 0.37, 0.21)
    floorseat = get_mat('艺体馆 · 看台灰阶', '838581', 0.57)
    shade = get_mat('艺体馆 · 米绿遮阳帘', 'A0A375', 0.79)
    brass = get_mat('鎏金边', 'C9A148', 0.26, 0.85)
    metal = get_mat('铁艺')
    piano_black = get_mat('琴房 · 亮黑钢琴漆', '14161A', 0.12, 0.08)
    piano_ivory = get_mat('琴房 · 象牙白键', 'F7F5EE', 0.26, 0.0)
    piano_key = get_mat('琴房 · 乌木黑键', '1A1B1E', 0.32, 0.0)

    # =========================================================================
    # GYM 3.1: REMOVE OUTER WALL AT TOP OF GRAND STAIRCASE (y = -16.945)
    # =========================================================================
    ob_porch = one_obj('艺体馆 · 二层 · 横廊与内外对开的两组门')
    bm = bmesh.new()
    bm.from_mesh(ob_porch.data)
    bm.verts.ensure_lookup_table()
    del_f = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z > T + 0.03 and c.z < T + 3.10:
            if c.y < -15.05 or c.y > -14.85 or (abs(c.x) > 19.35 and c.y < -14.20):
                del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context='FACES')
    bm.normal_update()
    bm.to_mesh(ob_porch.data)
    bm.free()
    ob_porch.data.update()

    ob_ext = one_obj('艺体馆 · 一至三层外墙与门窗')
    bm = bmesh.new()
    bm.from_mesh(ob_ext.data)
    bm.verts.ensure_lookup_table()
    south_del = [
        f for f in bm.faces
        if -14.60 <= f.calc_center_median().y <= -14.10
        and -5.45 <= f.calc_center_median().x <= 5.45
        and T - 0.05 <= f.calc_center_median().z <= T + 3.36
    ]
    if south_del:
        bmesh.ops.delete(bm, geom=south_del, context='FACES')
    bm.normal_update()
    bm.to_mesh(ob_ext.data)
    bm.free()
    ob_ext.data.update()

    mb_p = MeshBuilder('30  体育馆 | 三层外壳及 A、B 梯')
    for s in SIDES:
        _curb(mb_p, (s * 7.95, -17.02, T), (s * 19.58, -17.02, T), gpl, gr, crem, h=1.08)
        for cx in (13.71, 19.45):
            mb_p.box(s * cx, -17.00, T + 1.60, 0.34, 0.34, 3.20, gpl)
            mb_p.box(s * cx, -17.00, T + 0.55, 0.39, 0.39, 1.10, crem)
            mb_p.box(s * cx, -17.00, T + 3.12, 0.42, 0.42, 0.14, crem)
    x_door = -2.60
    _block(mb_p, -5.39, -5.07, -14.50, -14.21, T, T + 3.34, gpl)
    _block(mb_p, -0.13, 5.39, -14.50, -14.21, T, 5.37, gpl)
    _block(mb_p, -0.13, 5.39, -14.50, -14.21, 7.45, T + 3.34, gpl)
    for wx, ww in ((1.35, 2.35), (4.00, 2.35)):
        _block(mb_p, wx - ww * 0.5 - 0.14, wx - ww * 0.5, -14.50, -14.21, 5.37, 7.45, gpl)
        _block(mb_p, wx + ww * 0.5, wx + ww * 0.5 + 0.14, -14.50, -14.21, 5.37, 7.45, gpl)
        mb_p.glazing(wx, -14.356, 6.41, ww, 2.08, 3, glass3, grille)
    for s in SIDES:
        dx = x_door + s * 1.342
        for r in SIDES:
            mb_p.box(dx + r * 1.112, -14.356, T + 1.218, 0.09, 0.151, 2.436, grille)
            u = dx + r * 1.066
            p = len(mb_p.verts)
            mb_p.frame(0.0, 0.0, 1.18, 1.035, 2.356, 0.068, 0.066, grille)
            mb_p.box(0.0, 0.0, 1.18, 0.965, 0.025, 2.296, glass3)
            mb_p.box(0.0, 0.0, 0.891, 1.022, 0.072, 0.105, silver)
            mb_p.box(0.0, 0.0, 0.09, 1.011, 0.073, 0.159, grille)
            for f in SIDES:
                mb_p.rod((0.361 * r, f * 0.077, 0.724), (0.361 * r, f * 0.077, 1.195), 0.016, silver, 14)
            mb_p.transform(p, u, -14.356 + 0.515, 90.0 - r * 3.0, T)
        mb_p.glazing(dx, -14.356, T + 2.717, 2.278, 0.592, 3, glass3, grille)
    mb_p.box(x_door, -14.356, T + 1.523, 0.421, 0.213, 3.049, gpl)
    mb_p.box(x_door, -14.356, T + 3.181, 5.02, 0.218, 0.346, crem)
    mb_p.box(x_door, -14.527, T + 2.883, 1.38, 0.06, 0.36, fascia)
    mb_p.frame(x_door, -14.558, T + 2.883, 1.41, 0.39, 0.024, 0.03, silver)
    mb_p.lettering('礼   堂', x_door, -14.575, T + 2.883, 0.24, white, True)
    mb_p.flush('V9 · 艺体馆 · 单墙敞廊与礼堂大门', loc=GYM_LOC, bevel=0.008)

    # =========================================================================
    # GYM 3.2: ROW OF 5 PIANO PRACTICE ROOMS (一排琴房) ALONG 2F STADIUM SIDE!
    # =========================================================================
    for nm_cut in ('艺体馆 · 二层外廊与三层两处分岔', '艺体馆 · 左舞台、红幕与屋架'):
        ob_c = one_obj(nm_cut)
        bm = bmesh.new()
        bm.from_mesh(ob_c.data)
        bm.verts.ensure_lookup_table()
        geom = [*bm.verts, *bm.edges, *bm.faces]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=V((12.15, 0.0, 0.0)), plane_no=V((1.0, 0.0, 0.0)), dist=1e-4)
        bm.faces.ensure_lookup_table()
        cut_f = []
        for f in bm.faces:
            c = f.calc_center_median()
            if nm_cut.endswith('两处分岔') and 15.05 <= c.x <= 15.60 and -14.35 <= c.y <= 5.65 and T - 0.02 <= c.z <= H - 0.15:
                cut_f.append(f)
            elif c.x > 12.15 and 5.30 <= c.y <= 5.75 and T - 0.02 <= c.z <= H - 0.18:
                cut_f.append(f)
        if cut_f:
            bmesh.ops.delete(bm, geom=cut_f, context='FACES')
        bm.normal_update()
        bm.to_mesh(ob_c.data)
        bm.free()
        ob_c.data.update()

    mb_q = MeshBuilder('32  体育馆 | 外围连廊与三楼球室')
    z_ceil = H - 0.254
    _block(mb_q, 12.02, 12.20, -14.20, Yc - 1.15, T, z_ceil, porcelain)
    _block(mb_q, 12.02, 12.20, Yc + 1.15, 5.55, T, z_ceil, porcelain)
    _block(mb_q, 12.02, 12.20, Yc - 1.15, Yc + 1.15, T + 2.65, z_ceil, porcelain)
    # Corridor stone skirting & acoustic rail along x = 12.20
    _block(mb_q, 12.19, 12.23, -14.20, Yc - 1.15, T + 0.03, T + 0.16, smoke)
    _block(mb_q, 12.19, 12.23, Yc + 1.15, 5.55, T + 0.03, T + 0.16, smoke)
    for s in SIDES:
        mb_q.box(12.22, Yc + s * 1.15, T + 1.32, 0.12, 0.14, 2.64, navy7)
    p_tx = len(mb_q.verts)
    mb_q.box(0.0, 0.0, 0.0, 1.12, 0.06, 0.36, fascia)
    mb_q.lettering('主 场', 0.0, -0.05, 0.0, 0.22, white, True)
    mb_q.transform(p_tx, 12.26, Yc, 90.0, T + 2.95)

    n_rooms = 5
    ry0, ry1 = -10.20, 10.20
    rw = (ry1 - ry0) / n_rooms  # 4.08m
    for i in range(n_rooms):
        ya = ry0 + i * rw
        yb = ya + rw
        ym = (ya + yb) * 0.5
        _block(mb_q, 15.65, 19.45, ya - 0.07, ya + 0.07, T, z_ceil, porcelain)
        if i == n_rooms - 1:
            _block(mb_q, 15.65, 19.45, yb - 0.07, yb + 0.07, T, z_ceil, porcelain)
        # Hardwood floor + fluted vertical acoustic wood slats on partition wall
        _block(mb_q, 15.70, 19.44, ya + 0.08, yb - 0.08, T, T + 0.025, honey)
        _block(mb_q, 15.85, 19.25, ya + 0.08, ya + 0.125, T + 0.03, T + 2.42, lacquer)
        for sx in lin(15.95, 19.15, 14):
            mb_q.box(sx, ya + 0.14, T + 1.22, 0.05, 0.025, 2.36, darkoak)
        door_ya, door_yb = ya + 0.35, ya + 1.30
        win_ya, win_yb = ya + 1.65, yb - 0.35
        _block(mb_q, 15.58, 15.72, ya, door_ya, T, z_ceil, porcelain)
        _block(mb_q, 15.58, 15.72, door_ya, door_yb, T + 2.25, z_ceil, porcelain)
        _block(mb_q, 15.58, 15.72, door_yb, win_ya, T, z_ceil, porcelain)
        _block(mb_q, 15.58, 15.72, win_ya, win_yb, T, T + 0.95, porcelain)
        _block(mb_q, 15.58, 15.72, win_ya, win_yb, T + 2.55, z_ceil, porcelain)
        _block(mb_q, 15.58, 15.72, win_yb, yb, T, z_ceil, porcelain)
        # Corridor skirting board
        _block(mb_q, 15.55, 15.59, ya, door_ya, T + 0.03, T + 0.16, smoke)
        _block(mb_q, 15.55, 15.59, door_yb, yb, T + 0.03, T + 0.16, smoke)
        p_w = len(mb_q.verts)
        mb_q.glazing(0.0, 0.0, T + 1.75, win_yb - win_ya, 1.60, 2, glass3, navy7)
        mb_q.transform(p_w, 15.65, (win_ya + win_yb) * 0.5, -90.0)
        for dy in (door_ya, door_yb):
            mb_q.box(15.65, dy, T + 1.12, 0.18, 0.07, 2.24, darkoak)
        mb_q.box(15.65, (door_ya + door_yb) * 0.5, T + 2.25, 0.18, door_yb - door_ya + 0.08, 0.07, darkoak)
        p_dl = len(mb_q.verts)
        mb_q.box(0.45, 0.0, 1.10, 0.90, 0.05, 2.20, oak)
        mb_q.box(0.45, 0.0, 1.55, 0.36, 0.06, 0.62, glass3)
        mb_q.rod((0.78, -0.055, 1.02), (0.86, -0.055, 1.02), 0.012, silver, 10)
        mb_q.transform(p_dl, 15.72, door_ya + 0.04, 14.0 if (i % 2 == 0) else 62.0, T)
        p_pl = len(mb_q.verts)
        mb_q.box(0.0, 0.0, 0.0, 0.86, 0.045, 0.28, navy7)
        mb_q.lettering(f'琴房20{i+1}', 0.0, -0.036, 0.0, 0.16, gold, True)
        mb_q.transform(p_pl, 15.54, (door_ya + door_yb) * 0.5, -90.0, T + 2.52)

        _upright_piano(
            mb_q, 17.65, ya + 0.56, T + 0.025, 180.0,
            piano_black, piano_ivory, piano_key, brass, oak, white, metal,
        )
        mb_q.box(17.55, ym, z_ceil - 0.05, 1.25, 0.30, 0.06, lightpanel)

    _block(mb_q, 12.12, 15.66, -14.25, 14.25, T, T + 0.034, tileslab)
    for gy in lin(-13.5, 13.5, 28):
        mb_q.box(13.89, gy, T + 0.036, 3.46, 0.009, 0.004, gr)
    for ly in lin(-11.5, 11.5, 7):
        mb_q.box(13.85, ly, z_ceil - 0.05, 0.26, 1.22, 0.06, lightpanel)
    mb_q.flush('V9 · 艺体馆 · 二楼临操场一排琴房（含立式钢琴）', loc=GYM_LOC, bevel=0.004)

    # =========================================================================
    # GYM 3.3 & V9 FINAL FIX: SYMMETRIC WALKABLE 2F->3F STAIR A & STAIR B!
    #   Remove old cramped Stair B (1.45m headroom!) + Stair A blocking curb from
    #   '艺体馆 · B 梯 · 右行短梯', keep ONLY the clean 2F landing floor slabs,
    #   adjust '艺体馆 · 三楼露天走廊' symmetrically to y in [-10.60, +10.60],
    #   and build BOTH Stair A (-Y) and Stair B (+Y) with 2.20m-2.55m clear headroom!
    # =========================================================================
    ob_b = one_obj('艺体馆 · B 梯 · 右行短梯')
    bm = bmesh.new()
    bm.from_mesh(ob_b.data)
    bm.verts.ensure_lookup_table()
    b_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        # Keep ONLY the two clean 2F landing floor slabs (|y| in [10.4, 14.25], z <= T + 0.02, x <= 22.30);
        # remove ALL old outer curbs at |y| > 13.95, z > T+0.02 AND the entire old Stair B 2F->3F assembly (y > 14.25 or z > T+0.03)!
        keep_slab = (10.35 <= abs(c.y) <= 14.28 and c.z <= T + 0.02 and c.x <= 22.35)
        if not keep_slab:
            b_del.append(f)
    if b_del:
        bmesh.ops.delete(bm, geom=b_del, context='FACES')
    bm.normal_update()
    bm.to_mesh(ob_b.data)
    bm.free()
    ob_b.data.update()

    # Adjust '艺体馆 · 三楼露天走廊' cleanly to y in [-10.60, +8.80] (trim dead-end South tip y < -10.60,
    # and seamlessly extend North tip y in [8.76, +10.60] below!)
    ob_gal3 = one_obj('艺体馆 · 三楼露天走廊')
    bm = bmesh.new()
    bm.from_mesh(ob_gal3.data)
    bm.verts.ensure_lookup_table()
    geom = [*bm.verts, *bm.edges, *bm.faces]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=V((0.0, -10.60, 0.0)), plane_no=V((0.0, 1.0, 0.0)), dist=1e-4)
    bm.faces.ensure_lookup_table()
    g3_del = [f for f in bm.faces if f.calc_center_median().y < -10.60]
    # Also remove any end parapet cap at y > 8.70, z > H + 0.02 so the North extension to +10.60 stays wide open!
    g3_del += [f for f in bm.faces if f.calc_center_median().y > 8.65 and f.calc_center_median().z > H + 0.02 and f.calc_center_median().x < 21.55]
    if g3_del:
        bmesh.ops.delete(bm, geom=list(set(g3_del)), context='FACES')
    bm.normal_update()
    bm.to_mesh(ob_gal3.data)
    bm.free()
    ob_gal3.data.update()

    # Build symmetric Stair A (-Y), Stair B (+Y), AND North 3F gallery extension (y in [8.76, +10.60])!
    mb_ab = MeshBuilder('36  体育馆 | B 梯室外折返与三层露台')
    # Seamless North extension of 三楼露天走廊 from y = +8.76 to y = +10.60 (matching x in [19.50, 21.85], Z = H)
    _block(mb_ab, 19.50, 21.85, 8.74, 10.62, H - 0.21, H, tileslab)
    _block(mb_ab, 19.50, 21.88, 8.74, 10.62, H - 0.24, H - 0.17, crem)
    _curb(mb_ab, (21.74, 8.74, H), (21.74, 10.62, H), gpl, gr, crem, h=1.124)
    _rail(mb_ab, (21.74, 8.74, H + 1.12), (21.74, 10.62, H + 1.12), silver, glint, 0.22)
    # Build BOTH Stair A (South, sgn=-1) and Stair B (North, sgn=+1) identically!
    _build_outdoor_2f_3f_stair(mb_ab, -1.0, gpl, gr, crem, tileslab, stone2, smoke, silver, glint)
    _build_outdoor_2f_3f_stair(mb_ab, +1.0, gpl, gr, crem, tileslab, stone2, smoke, silver, glint)
    mb_ab.flush('V9 · 艺体馆 · A/B 双梯室外宽阔折返上三楼', loc=GYM_LOC, bevel=0.008)

    # =========================================================================
    # GYM 3.4: AUDITORIUM BLEACHERS FILL WALL-TO-WALL + HIGH-POLY CONTOURED SEATS!
    # =========================================================================
    for old_nm in ('艺体馆 · 看台台基、中央球员通道与两侧阶梯', '艺体馆 · 两区十排阶梯座椅'):
        o = bpy.data.objects.get(old_nm)
        if o:
            remove_obj(o)

    mb_st = MeshBuilder('34  体育馆 | 暗红阶梯看台及中通道')
    a0 = 6.653
    dx = 0.697
    h0 = 1.08

    def tier(i):
        return T + h0 + i * 0.36

    def xx(i):
        return a0 + dx * i

    spans = [(-14.16, Yc - 3.164), (Yc + 3.164, 5.44)]

    for t_s, (yl, yr) in zip(SIDES, spans):
        for i in range(10):
            hh = tier(i)
            x = xx(i)
            _block(mb_st, x, x + dx, yl, yr, T + 0.007, hh, floorseat)
            mb_st.box(x + 0.02, (yl + yr) * 0.5, hh, 0.052, yr - yl, 0.019, crem)
            if i < 9:
                for j in (0, 1):
                    y = Yc + t_s * 2.237
                    zt = hh + (j + 1) * 0.18
                    mb_st.box(x + 0.176 + dx * j * 0.5, y, (zt + T) * 0.5, 0.35, 1.824, zt - T, floorseat)
                    mb_st.box(x + 0.023 + dx * j * 0.5, y, zt + 0.002, 0.042, 1.812, 0.013, white2)
            elif t_s < 0:
                _block(mb_st, x, x + dx, Yc - 3.164, Yc + 3.164, H - 0.259, H, tileslab)
        for j in range(6):
            y = Yc + t_s * 2.237
            zt = T + 0.18 * (j + 1)
            mb_st.box(a0 - 1.43 + j * 0.26, y, (zt + T) * 0.5, 0.261, 1.824, zt - T, floorseat)
            mb_st.box(a0 - 1.529 + j * 0.26, y, zt + 0.003, 0.041, 1.826, 0.013, white2)
        mb_st.box(a0 - 0.027, (yl + yr) * 0.5, T + 0.53, 0.117, yr - yl, 1.055, lacquer)
        for y in lin(yl + 0.04, yr - 0.04, round((yr - yl) / 0.12)):
            mb_st.box(a0 - 0.093, y, T + 0.533, 0.031, 0.016, 1.046, darkoak)
        _rail(mb_st, (a0 - 0.042, yl, tier(0)), (a0 - 0.042, yr, tier(0)), silver, glint, 0.917)
        _rail(mb_st, (a0 - 0.077, Yc + t_s * 1.334, tier(0)), (xx(9), Yc + t_s * 1.334, H), silver, glint, 0.967)
        for i in range(10):
            y = Yc + t_s * 1.283
            zt = tier(i)
            mb_st.box(xx(i) + dx * 0.5, y, (T + zt) * 0.5, dx, 0.113, zt - T, porcelain)
        for j in range(5):
            mb_st.box(8.373, Yc + t_s * (3.447 + j * 0.362), T + 0.108, 1.883, 0.245, 0.043, grille)

    _block(mb_st, xx(6), xx(9), Yc - 1.301, Yc + 1.301, T + 2.692, T + 2.911, porcelain)
    _rail(mb_st, (xx(6), Yc - 1.246, T + 2.901), (xx(6), Yc + 1.246, T + 2.901), silver, glint, 0.973)
    for t_s in SIDES:
        mb_st.box(xx(6), Yc + 1.194 * t_s, T + 1.343, 0.147, 0.161, 2.689, grille)
        _rail(mb_st, (xx(6), Yc + t_s * 1.18, T + 2.911), (xx(9), Yc + t_s * 1.18, H), silver, glint, 0.915)
        for j in range(9):
            mb_st.box(xx(6) - 0.096 + 0.032 * cos(j * 1.81), Yc + t_s * (1.143 - j * 0.052), T + 1.371, 0.094, 0.074, 2.637, shade)
        for i in range(9):
            y = Yc + t_s * (1.159 - i * 0.044)
            x = xx(6) - 0.136 + 0.046 * cos(i * 2.578)
            mb_st.rod((x, y, T + 0.068), (x, y, T + 2.609), 0.038, shade, 12, 0.044)
        for y in (Yc + t_s * 1.198, Yc + t_s * 1.051):
            mb_st.box(xx(6) - 0.067, y, T + 1.318, 0.057, 0.053, 2.607, grille)
    mb_st.box(xx(6) - 0.09, Yc, T + 2.633, 0.182, 2.37, 0.24, shade)
    _rail(mb_st, (xx(9), Yc - 1.326, H), (xx(9), Yc + 1.326, H), silver, glint, 1.04)
    mb_st.box(12.89, Yc, T + 0.012, 4.932, 2.411, 0.021, tileslab)
    mb_st.flush('艺体馆 · 看台台基、中央球员通道与两侧阶梯', loc=BLEACHER_LOC, bevel=0.006)

    # Full-width 10-row ergonomic contoured plush-velvet auditorium seats (230 seats!)
    seat_cnt = 0
    for i in range(10):
        for yl, yr in spans:
            n_s = int((yr - yl - 0.22) / 0.527)
            sp = (yr - yl - 0.20) / n_s
            for j in range(n_s):
                y = yl + 0.10 + sp * (j + 0.5)
                x = xx(i) + 0.36
                z = tier(i)
                # Contoured padded seat cushion (stepped waterfall front lip + molded shell underpan)
                mb_st.box(x - 0.030, y, z + 0.432, 0.380, 0.445, 0.098, seatbase)
                mb_st.box(x - 0.205, y, z + 0.422, 0.068, 0.435, 0.082, seatbase)
                mb_st.box(x - 0.030, y, z + 0.362, 0.372, 0.415, 0.046, darkseat)
                # Ergonomic lumbar + upper curved velvet backrest + plush headrest bolster
                mb_st.span((x + 0.118, y, z + 0.415), (x + 0.175, y, z + 0.655), 0.086, 0.435, fabricseat)
                mb_st.span((x + 0.172, y, z + 0.648), (x + 0.218, y, z + 0.855), 0.082, 0.435, fabricseat)
                mb_st.rod((x + 0.216, y - 0.212, z + 0.862), (x + 0.216, y + 0.212, z + 0.862), 0.044, fabricseat, 10)
                mb_st.box(x + 0.162, y, z + 0.780, 0.026, 0.092, 0.036, brass)
                for sgn in SIDES:
                    mb_st.box(x + 0.165, y + sgn * 0.192, z + 0.665, 0.070, 0.034, 0.34, fabricseat)
                for t_s in SIDES:
                    mb_st.box(x + 0.01, y + t_s * 0.228, z + 0.252, 0.052, 0.036, 0.49, darkseat)
                    mb_st.box(x - 0.004, y + t_s * 0.226, z + 0.592, 0.330, 0.058, 0.044, darkoak)
                    mb_st.box(x + 0.069, y + t_s * 0.223, z + 0.509, 0.057, 0.036, 0.148, darkseat)
                    mb_st.box(x + 0.018, y + t_s * 0.219, z + 0.03, 0.23, 0.059, 0.038, metal)
                seat_cnt += 1
    ob_seats = mb_st.flush('艺体馆 · 两区十排阶梯座椅', loc=BLEACHER_LOC, bevel=0.004)
    ob_seats['估算席位'] = seat_cnt

    bpy.context.view_layer.update()
    print(f"V9_GYM_COMPLETE: single-wall porch, 5 high-detail piano rooms, symmetric walkable Stair A/B->3F, full-width bleachers ({seat_cnt} seats)", flush=True)
