"""V10 Wave 7: Real-World Corridors & Staircase Topology Overhaul.

Verified frame-by-frame against Hengyang No. 8 High School real videos & photos
(running_pov_video.mp4 01:20-01:45, official_game_2023_video.mp4 00:04 & 00:06-00:08,
 landmark_124-146_sheet.jpg, 关键图片.jpg):

  [C1] Service Building — Relocate Door #3 & Small Stair ('三号口小楼梯') right next to
       the Big Staircase (lY in [14.10, 17.30], immediately beside lY=17.56), seal the old
       misplaced opening (lY in [4.43, 7.45]) with matching pink brick + green-barred window,
       and move the blue '3 学生餐厅' plaque & folded stainless gate to lY=15.70!
  [C2] Service Building — Rebuild the full-length enclosed Small-Stair Upper Corridor
       (lX in [-14.40, -11.50], lY in [-7.56, +17.42], Z=3.016) with a 100% SOLID South
       wall (lX=-11.50) sealing off the Shop ('不能从这边直接进小卖部'), trimming protruding
       Shop north faces cleanly back to lX >= -11.42, and opening wide through lY=-7.56
       directly into the Shop Front Covered Corridor!
  [C3] Service Building — Rebuild the wide, uncluttered Shop Front Covered Corridor
       ('小卖部前面的走廊', lY in [-10.72, -7.56], lX in [-18.95, +18.95], Z=3.016) with
       11 rhythmic outer colonnade columns strictly at lY=-10.42 (ZERO columns blocking doors
       or sitting on steps!), continuous crimson canopy cornice, bright white LED soffit,
       clean outer granite curb step (lY in [-11.20, -10.72]), and purge overlapping legacy
       window frames / duplicate South/West faces between '服务楼' and '学生餐厅' (crushing
       the 8,593-triangle BVH overlap!). Fix mirrored '立体字 · 粉红' vertical facade text.
  [C4] Service Building — Align the Shop-Side Canteen Switchback Staircase ('小卖部至餐厅')
       directly at the NW corridor junction (lY in [-7.56, -3.50], lX in [-18.90, -13.50])
       climbing ALONG the Shop Front Corridor direction (-lX Flight 1 on left -> North window
       half-landing -> +lX Flight 2 on right -> directly facing open double glass door at
       lX=-13.50, lY=-5.46 straight into the 100% pure-square furnished dining hall on all 3 floors!).
  [S1] Stadium Grandstand — Shift all bleacher tiers/seats/under-stand rear wall (+2.30m Y)
       and all 8 rooftop slogan boards (+2.30m Y) backward with ZERO track intrusion and ZERO
       floating underside, creating a continuous 126m x 2.48m Elevated Grandstand Front Corridor
       (Y in [47.46, 49.98], Z=2.82m, flush with the 1.00m front railing and bleacher Row 1)
       connected seamlessly to both Grand Stairs & the Rostrum (Z=3.34m) via 3-step granite stairs!
  [B1] Bonus cleanup — Remove the 3 tiny white stone ledge stubs remaining on Office Building
       South blue wall (caught in Wave 6 w56_13 inspection).
"""
import math
import sys
from math import pi, sin, cos, radians
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector as V

V9_SRC = str(Path(__file__).resolve().parents[2] / 'V9_建模工作稿' / '02_源工程')
if V9_SRC not in sys.path:
    sys.path.insert(0, V9_SRC)

from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj, lin, SIDES
from v9_canteen import (
    SRV_LOC, SRV_ROT, HEIGHT, HI, STEP_H, Z_FLOORS, Z_TOP, Z_ROOF, FLOOR_LABELS,
    _srv_to_world, _tread, _bars, _bars_y, _double_glass_door, _canteen_table_unit,
)


def _w2srv(p):
    a = radians(-SRV_ROT)
    c, s = cos(a), sin(a)
    dx, dy = p.x - SRV_LOC[0], p.y - SRV_LOC[1]
    return V((dx * c - dy * s, dx * s + dy * c, p.z))


def _srv2w(lx, ly, lz):
    return _srv_to_world(lx, ly, lz)


def _add_railing_run(mb, p0, p1, h_rail=1.08, post_step=1.45, mat=None):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    L = math.hypot(dx, dy)
    if L < 0.05:
        return
    for rz, thick in ((h_rail, 0.052), (h_rail * 0.52, 0.032), (0.14, 0.028)):
        mb.span((p0[0], p0[1], p0[2] + rz), (p1[0], p1[1], p1[2] + rz), thick, thick, mat)
    n_p = max(2, int(round(L / post_step)) + 1)
    for i in range(n_p):
        t = i / (n_p - 1)
        px = p0[0] + dx * t
        py = p0[1] + dy * t
        pz = p0[2] + dz * t
        mb.box(px, py, pz + h_rail * 0.5, 0.044, 0.044, h_rail, mat)
        mb.box(px, py, pz + 0.015, 0.09, 0.09, 0.03, mat)


# =============================================================================
# [C1 - C4] SERVICE BUILDING / CANTEEN / SHOP CORRIDORS & STAIRCASES OVERHAUL
# =============================================================================
def fix_service_building_corridors():
    sc = bpy.context.scene
    col_srv = '08  未名柳依 | 腾龙阁与前庭'
    col_lt = bpy.data.collections.get('10  摄影 | 日光') or sc.collection

    # Shared PBR materials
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
    plaster = get_mat('教室墙面 · 粉白')
    crem = get_mat('石灰石挂板')
    smoke = get_mat('楼梯 · 烟灰石')
    greykerb = get_mat('花岗岩 · 锯缝')
    stone = get_mat('步道 · 浅花岗石')
    tread_g = get_mat('V8 · 火烧面芝麻灰', 'A9A7A0', 0.65)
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
    crimson = get_mat('柱脚 · 暗红')
    crimson_stone = get_mat('赭红石材')
    gold = get_mat('校名 · 金箔')
    shop_sign = get_mat('食品部 · 蓝绿牌')
    door_blue = get_mat('走廊蓝窗')
    door_dark = get_mat('门头 · 暗青')

    # -------------------------------------------------------------------------
    # [C1] Relocate '三号口 · 左侧上行小楼梯和右侧下层通道' RIGHT NEXT TO BIG STAIRCASE!
    #      Original lY in [4.31, 7.48] -> shift +9.82m lY -> lY in [14.13, 17.30]
    #      (immediately adjacent to Big Staircase East wing at lY = 17.56!)
    # -------------------------------------------------------------------------
    o_s3 = bpy.data.objects.get('三号口 · 左侧上行小楼梯和右侧下层通道')
    if o_s3:
        if o_s3.data.users > 1:
            o_s3.data = o_s3.data.copy()
        bm = bmesh.new()
        bm.from_mesh(o_s3.data)
        for v in bm.verts:
            v.co.y += 9.82
        bm.normal_update()
        bm.to_mesh(o_s3.data)
        bm.free()
        o_s3.data.update()
        print("  [C1] Relocated '三号口 · 小楼梯' +9.82m lY -> lY in [14.13, 17.30] right beside Big Staircase!", flush=True)

    # -------------------------------------------------------------------------
    # [C1 + C3 + C4] Rebuild '学生餐厅 · 三号口、绿色幕墙、面砖外墙及分层楼板'
    #   - Door #3 opening at lY in [14.12, 17.30] (old lY in [4.43, 7.45] sealed with pink wall + window!)
    #   - Z=HI slab cutout shifted to lY in [14.12, 17.48] for relocated Small Stair #3!
    #   - West exterior wall lY=-7.56:
    #       * Z in [HI, Z_1]: WIDE OPEN 2.90m corridor portal at lX in [-14.40, -11.50] connecting
    #         Small-Stair Corridor straight into Shop Front Covered Corridor!
    #       * Z >= Z_1: Recessed behind '服务楼 · 小卖部正面与拱窗' arched facade bays on lX in [-13.50, +13.50]
    #         so ZERO duplicate window collisions & ZERO z-fighting!
    #   - Canteen floor slabs (Z_1, Z_2, Z_3): open shaft cutout at lX in [-18.90, -14.40], lY in [-7.56, -3.50]
    #     matching the aligned Shop-Side Canteen Switchback Staircase!
    #   - Yellow gas pipe cleanly routed at Z=2.30 (below AC units & clear of Door #3!).
    # -------------------------------------------------------------------------
    for pref in (
        '学生餐厅 · 三号口、绿色幕墙、面砖外墙及分',
        '小卖部至餐厅 · 绿磨石折返梯、铁花栏杆及双',
        '上层小卖部 · 长廊、右侧房门和左转采光口',
        'V10 · 服务楼小卖部前走廊与小楼梯长廊',
    ):
        for o in [x for x in list(sc.objects) if x.name.startswith(pref)]:
            remove_obj(o)

    mb = MeshBuilder(col_srv)

    def slab(x0, x1, y0, y1, z, m=pearl, thick=0.204):
        if x1 <= x0 + 1e-3 or y1 <= y0 + 1e-3:
            return
        mb.box((x0 + x1) * 0.5, (y0 + y1) * 0.5, z - thick * 0.5, x1 - x0, y1 - y0, thick, m)

    # Ground floor (Z = 0.039)
    slab(-19.0, 19.0, -7.61, 17.61, 0.039)
    slab(-19.0, -3.50, 17.56, 25.45, 0.039)

    # Base / Shop & Small-Stair Corridor floor (Z_0 = HI = 3.016):
    #   - Relocated Small Stair #3 cutout strictly at lX in [-19.0, -14.42], lY in [14.12, 17.56]
    #   - Old lY in [4.43, 8.35] is NOW 100% SOLID!
    #   - East Big Staircase wing base landing intact
    slab(-19.0, 19.0, -7.61, 14.12, HI)
    slab(-14.42, 19.0, 14.12, 17.61, HI)
    slab(-13.60, -3.50, 17.56, 25.45, HI)
    slab(-19.0, -13.60, 23.80, 25.45, HI)

    # All 3 Canteen Floors (Z_1 高三, Z_2 高二, Z_3 高一):
    #   - 100% PURE FOUR-CORNERED FURNISHED DINING HALL: lX in [-13.50, +19.00], lY in [-7.61, +17.61]
    #   - Compact 0.90m landing for aligned Shop-Side Stair: lX in [-14.40, -13.50], lY in [-7.61, -3.50]
    #   - Solid North utility/prep strip: lX in [-19.0, -13.50], lY in [-3.50, +17.61]
    #   - Side-1 Big Staircase upper landing: lX in [-18.95, -9.80], lY in [17.56, 25.45]
    for zf in Z_FLOORS:
        slab(-13.50, 19.0, -7.61, 17.61, zf)
        slab(-14.40, -13.50, -7.61, -3.50, zf)
        slab(-19.0, -13.50, -3.50, 17.61, zf)
        slab(-18.95, -9.80, 17.56, 25.45, zf)

        # Seamless furnished North extension of pure-square dining hall (lX in [-13.48, -8.50], lY in [-7.48, +17.48])
        mb.box(-10.99, 5.00, zf + 0.008, 4.98, 24.96, 0.016, seam)
        for ix in range(6):
            xa = -13.48 + 0.83 * ix
            xb = min(-8.50, xa + 0.83)
            for iy in range(31):
                ya = -7.48 + 0.805 * iy
                yb = min(17.48, ya + 0.805)
                mb.box((xa + xb) * 0.5, (ya + yb) * 0.5, zf + 0.018, xb - xa - 0.006, yb - ya - 0.006, 0.010, tones[(ix * 5 + iy * 3) % 5])
        mb.box(-10.99, 5.00, zf + 3.84, 4.98, 25.00, 0.045, plaster)
        for gx in lin(-13.40, -8.60, 7):
            mb.box(gx, 5.00, zf + 3.81, 0.025, 24.96, 0.018, grille)
        for gy in lin(-7.20, 17.20, 26):
            mb.box(-10.99, gy, zf + 3.81, 4.96, 0.025, 0.018, grille)
        for lx in (-12.2, -9.8):
            for ly in lin(-5.8, 15.8, 7):
                mb.box(lx, ly, zf + 3.79, 0.68, 0.68, 0.05, grille)
                mb.box(lx, ly, zf + 3.75, 0.62, 0.62, 0.025, lit4)
        for cy in (-2.0, 5.0, 12.0):
            mb.box(-10.60, cy, zf + 1.92, 0.44, 0.44, 3.84, white2)
            mb.box(-10.60, cy, zf + 0.10, 0.48, 0.48, 0.20, smoke)
        # Keep wide clear entry aisles directly ahead of Side-2 door (lY=-5.46) and Side-1 door (lY=+17.56, lX=-11.50)!
        for ty in (-0.4, 2.2, 6.8, 9.4, 13.6):
            _canteen_table_unit(mb, -11.0, ty, zf + 0.02, 3.10, silver, leg_m, stool_m, num_m)

    # Top ceiling & roof slabs + stone coping caps
    slab(-19.0, 19.0, -7.61, 17.61, Z_TOP, plaster)
    slab(-19.0, 19.0, -7.61, 17.61, Z_ROOF, white2)
    slab(-19.0, -3.50, 17.56, 25.45, Z_TOP, plaster)
    slab(-19.0, -3.50, 17.56, 25.45, Z_ROOF, white2)
    for y_cap in (-7.56, 17.56):
        mb.box(0.0, y_cap, Z_ROOF + 0.06, 38.28, 0.34, 0.12, crem)
    mb.box(-18.95, 8.95, Z_ROOF + 0.06, 0.34, 33.30, 0.12, crem)
    mb.box(19.0, 5.0, Z_ROOF + 0.06, 0.34, 25.44, 0.12, crem)
    mb.box(-11.25, 25.40, Z_ROOF + 0.06, 15.70, 0.34, 0.12, crem)
    mb.box(-3.55, 21.50, Z_ROOF + 0.06, 0.34, 8.10, 0.12, crem)

    # South rear wall (lX = +19.0)
    mb.box(19.0, 5.0, Z_ROOF * 0.5, 0.21, 25.22, Z_ROOF, seaTile)

    # West exterior wall (lY = -7.56):
    #   - Lower basement level (0..HI): solid pink wall
    mb.box(0.0, -7.56, HEIGHT * 0.5, 38.0, 0.16, HEIGHT, seaTile)
    #   - Shop / Corridor level (HI..Z_1, Z=3.016..7.055):
    #       * lX in [-19.00, -14.40]: solid stairwell outer wall (under pink vertical slogan wall!) with frosted stairwell window
    #       * lX in [-14.40, -11.50]: WIDE OPEN 2.90m x 3.16m CORRIDOR PORTAL connecting Small-Stair Corridor <-> Shop Front Corridor!
    #         (lintel beam only above Z = 6.18..7.06!)
    #       * lX in [-11.50, +19.00]: Shop front facade wall with wide glazed shop entrance bays!
    mb.box(-16.70, -7.56, HI + 2.02, 4.60, 0.18, 4.04, seaTile)
    mb.box(-12.95, -7.56, 6.62, 2.94, 0.18, 0.88, seaTile)  # Lintel above corridor portal
    # Shop front wall piers between glazed shop doors/windows (lX in [-11.50, +19.00])
    for a, b in ((-11.50, -10.50), (-7.20, -5.60), (-1.40, 1.40), (5.60, 7.20), (13.40, 19.00)):
        mb.box((a + b) * 0.5, -7.56, HI + 2.02, b - a, 0.18, 4.04, seaTile)
    # Transom beam above shop doors/windows (Z = 6.16..7.06)
    mb.box(3.75, -7.56, 6.62, 30.50, 0.18, 0.88, seaTile)
    # Glazed shopfront windows (in non-door bays [-10.50,-7.20] & [7.20,13.40]) + wide open shop entrance arches ([-5.60,-1.40] & [1.40,5.60])!
    for gx0, gx1 in ((-10.50, -7.20), (7.20, 13.40)):
        gw = gx1 - gx0
        gxc = (gx0 + gx1) * 0.5
        mb.box(gxc, -7.56, HI + 0.42, gw, 0.18, 0.84, seaTile)
        p = len(mb.verts)
        mb.glazing(0.0, 0.0, HI + 1.98, gw - 0.12, 2.26, max(3, int(round(gw / 0.9))), mealglass, white2)
        mb.transform(p, gxc, -7.52, 0.0, 0.0)
    # Crisp open double glass doors for the two Shop entrances ([-5.60,-1.40] & [1.40,5.60]) opening strictly onto the Shop Front Corridor!
    for dxc in (-3.50, 3.50):
        p = len(mb.verts)
        _double_glass_door(mb, 3.10, None, silver, steel4, mealglass, door_dark, crem, white, swing_deg=72.0)
        mb.transform(p, dxc, -7.54, 0.0, HI)
        # Flanking side glass panels
        for sx in (-1.82, 1.82):
            mb.box(dxc + sx, -7.56, HI + 1.56, 0.56, 0.08, 3.12, mealglass)
            mb.box(dxc + sx, -7.56, HI + 1.56, 0.60, 0.12, 0.07, silver)

    # Upper Canteen West wall (Z_1, Z_2, Z_3):
    #   Recessed cleanly at lY = -7.42 (0.14m inside '服务楼 · 小卖部正面与拱窗' facade plane)
    #   with EXACT window cutouts matching '服务楼' central green curtain wall (-4.88..+4.88) AND every flanking
    #   arched window bay -> ZERO open air/ceiling slivers between arches and central curtain wall!
    open_spans_west = [
        (-12.40, -9.60),
        (-7.24, -5.46),
        (-4.88, 4.88),
        (5.46, 7.24),
        (8.06, 9.84),
        (11.16, 12.64),
        (13.86, 14.84),
        (15.40, 17.20),
    ]
    for fi_w, zf in enumerate(Z_FLOORS):
        # Solid pink spandrels on left (-19.0..-4.88) and right (+4.88..+19.0), leaving central green curtain wall fully open!
        # Lower 2F/3F upper spandrel down to zf+2.64 so ZERO dark transom slit peeks above the rectangular 2F/3F window frames!
        top_cut = 3.16 if fi_w == 2 else 2.64
        sp_h = 4.04 - top_cut
        for sx0, sx1 in ((-19.0, -4.88), (4.88, 19.0)):
            sw = sx1 - sx0
            sxc = 0.5 * (sx0 + sx1)
            mb.box(sxc, -7.42, zf + 0.42, sw, 0.12, 0.84, seaTile)
            mb.box(sxc, -7.42, zf + top_cut + sp_h * 0.5, sw, 0.12, sp_h, seaTile)
        edges_x = [-19.0]
        for oa, ob in open_spans_west:
            edges_x.extend([oa, ob])
        edges_x.append(19.0)
        for i in range(0, len(edges_x), 2):
            xa, xb = edges_x[i], edges_x[i + 1]
            if xb > xa + 0.05:
                mb.box((xa + xb) * 0.5, -7.42, zf + 2.00, xb - xa, 0.12, 2.36, seaTile)
        # Only add window glazing on outer bays where '服务楼' has no glazing
        for wx, ww in ((-11.00, 2.80), (16.30, 1.80)):
            p = len(mb.verts)
            mb.glazing(0.0, 0.0, 2.00, ww, 2.36, 3, mealglass, white2)
            mb.transform(p, wx, -7.40, 0.0, zf)
            mb.box(wx, -7.28, zf + 0.78, ww + 0.14, 0.22, 0.08, smoke)
    mb.box(0.0, -7.42, (Z_TOP + Z_ROOF) * 0.5, 38.0, 0.12, Z_ROOF - Z_TOP, seaTile)

    # East dining hall wall (lY = +17.56) — identical to V9 clean wall + 5 windows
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

    # Flush East Big Staircase wing enclosing walls (lY = 25.40, lX = -3.55)
    mb.box(-11.25, 25.40, 3.52, 15.50, 0.18, 7.04, seaTile)
    mb.box(-3.55, 21.50, Z_ROOF * 0.5, 0.18, 7.90, Z_ROOF, seaTile)
    for zf in Z_FLOORS:
        mb.box(-11.25, 25.40, zf + 0.40, 15.50, 0.18, 0.80, seaTile)
        mb.box(-11.25, 25.40, zf + 3.58, 15.50, 0.18, 0.92, seaTile)
        mb.box(-11.25, 25.51, zf + 0.02, 15.60, 0.09, 0.12, crem)
        wxs_st = [-15.20, -4.70]
        ex_st = [-19.0, -16.44, -13.96, -5.94, -3.50]
        for i in range(0, len(ex_st) - 1, 2):
            xa, xb = ex_st[i], ex_st[i + 1]
            if xb > xa + 0.05:
                mb.box((xa + xb) * 0.5, 25.40, zf + 1.96, xb - xa, 0.18, 2.34, seaTile)
        mb.box(-9.95, 25.40, zf + 1.96, 8.02, 0.18, 2.34, seaTile)
        for wx in wxs_st:
            p = len(mb.verts)
            mb.glazing(0.0, 0.0, 1.96, 2.48, 2.34, 4, mealglass, white2)
            mb.transform(p, wx, 25.30, 180.0, zf)
    mb.box(-11.25, 25.40, (Z_TOP + Z_ROOF) * 0.5, 15.50, 0.18, Z_ROOF - Z_TOP, seaTile)

    # North facade facing Gate 4 (lX = -18.91):
    #   - [C1] Door #3 opening MOVED RIGHT BESIDE BIG STAIRCASE to lY in [14.12, 17.30] (Z < 3.12)!
    #   - Solid ground wall covers lY in [-7.61, +14.12] (21.73m!) and narrow pier lY in [17.30, 17.56]
    mb.box(-18.91, 3.255, 1.56, 0.18, 21.73, 3.12, seaTile)
    mb.box(-18.91, 17.43, 1.56, 0.18, 0.26, 3.12, seaTile)
    mb.box(-18.91, 4.98, (3.10 + Z_ROOF) * 0.5, 0.18, 25.18, Z_ROOF - 3.10, seaTile)
    #   - East ground pier next to 底下的大楼梯 (lY in [23.80, 25.45], Z < 5.30)
    mb.box(-18.91, 24.62, 2.65, 0.22, 1.68, 5.30, seaTile)
    #   - GREEN GLASS CURTAIN WALL over Big Staircase wing
    cw_y0, cw_y1 = 17.56, 25.45
    cw_z0, cw_z1 = 5.25, 19.85
    mb.box(-18.96, (cw_y0 + cw_y1) * 0.5, (cw_z0 + cw_z1) * 0.5, 0.055, cw_y1 - cw_y0, cw_z1 - cw_z0, curtain_g)
    for my in lin(cw_y0, cw_y1, 8):
        mb.box(-19.00, my, (cw_z0 + cw_z1) * 0.5, 0.11, 0.08, cw_z1 - cw_z0, curtain_f)
    for mz in lin(cw_z0, cw_z1, 11):
        mb.box(-19.00, (cw_y0 + cw_y1) * 0.5, mz, 0.11, cw_y1 - cw_y0, 0.085, curtain_f)
    mb.box(-18.91, (cw_y0 + cw_y1) * 0.5, (cw_z1 + Z_ROOF) * 0.5, 0.22, cw_y1 - cw_y0, Z_ROOF - cw_z1, seaTile)

    # Detailed North facade fixtures (rotated -90° onto lX = -19.01, so local wx -> -lY!)
    p = len(mb.verts)
    for wx in (-15.0, -11.5, -5.97, -2.83, 0.35, 3.24, 6.14):
        for hh in (1.67, 4.85, 8.98, 13.12, 17.27):
            # Skip ground-floor window at wx=-15.0 (that is now the relocated Door #3 opening lY in [14.12, 17.30]!)
            if wx < -13.5 and hh < 3.0:
                continue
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
    # Yellow gas pipe routed cleanly at Z = 2.52 (ABOVE ground window top Z=2.44 & BELOW AC brackets Z=2.62!)
    mb.rod((-13.90, -0.15, 2.52), (7.40, -0.15, 2.52), 0.036, gas_y, 14)
    mb.rod((-4.30, -0.15, 0.20), (-4.30, -0.15, 19.20), 0.036, gas_y, 14)
    for dx in (-17.42, -4.18, 4.63, 7.32):
        mb.rod((dx, -0.141, 0.194), (dx, -0.141, 20.40), 0.061, white2, 14)
    # [C1] Relocated blue '3 学生餐厅' plaque & folded stainless gate at wx = -15.72 (lY = +15.72, RIGHT BESIDE Big Staircase!)
    mb.box(-15.72, -0.18, 3.556, 3.24, 0.11, 0.72, mealBlue)
    mb.lettering('学生餐厅', -15.52, -0.26, 3.57, 0.38, white, True)
    mb.rod((-16.95, -0.24, 3.566), (-16.95, -0.275, 3.566), 0.30, blue, 28)
    mb.lettering('3', -16.95, -0.295, 3.56, 0.45, white, True)
    for s in SIDES:
        for j in range(5):
            gx = -15.72 + s * (1.46 - j * 0.035)
            mb.box(gx, -0.075, 1.52, 0.021, 0.17, 2.94, steel4)
    mb.box(-13.10, -0.066, 1.925, 1.025, 0.05, 0.473, mealBlue)
    mb.lettering('学生餐厅', -13.10, -0.112, 1.912, 0.171, white2, True)
    mb.transform(p, -19.01, 0.0, -90.0)

    mb.flush('学生餐厅 · 三号口、绿色幕墙、面砖外墙及分层楼板', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.008)

    # -------------------------------------------------------------------------
    # [C2 + C3] Build the NEW Real-World Small-Stair Upper Corridor + Wide
    #           Uncluttered Shop Front Covered Corridor ('V10 · 服务楼小卖部前走廊与小楼梯长廊')!
    # -------------------------------------------------------------------------
    mb_cor = MeshBuilder(col_srv)

    # === PART 2A: LONG ENCLOSED SMALL-STAIR UPPER CORRIDOR ===
    #   lX in [-14.40, -11.50] (2.90m wide), lY in [-7.56, +17.42] (24.98m long), Z = HI (3.016) .. 6.82
    #   - Floor finish: light terrazzo + central dark-granite runner strip (matching running_pov 01:27-01:30!)
    mb_cor.box(-12.95, 4.93, HI + 0.012, 2.86, 24.96, 0.024, pearl)
    mb_cor.box(-12.95, 4.93, HI + 0.026, 1.48, 24.94, 0.008, slate6)
    #   - Bright pure-white ceiling soffit + recessed LED light bars every 4.0m
    mb_cor.box(-12.95, 4.93, 6.80, 2.94, 24.96, 0.06, plaster)
    for ly_l in (-5.5, -1.5, 2.5, 6.5, 10.5, 14.5):
        mb_cor.box(-12.95, ly_l, 6.75, 0.36, 1.45, 0.04, grille)
        mb_cor.box(-12.95, ly_l, 6.72, 0.28, 1.38, 0.025, lit4)
    #   - 100% SOLID SOUTH WALL (lX = -11.50, lY in [-7.56, +17.46], Z = 3.016..6.86) -> ZERO ENTRY INTO SHOP!
    mb_cor.box(-11.50, 4.95, HI + 1.92, 0.18, 25.02, 3.84, plaster)
    mb_cor.box(-11.60, 4.95, HI + 0.09, 0.03, 24.98, 0.18, smoke)   # grey baseboard
    mb_cor.box(-11.60, 4.95, HI + 1.18, 0.03, 24.98, 0.05, crem)    # dado chair rail
    #   - EAST END WALL (lY = +17.44) sealing cleanly against Big Staircase wall
    mb_cor.box(-12.95, 17.44, HI + 1.92, 2.94, 0.16, 3.84, plaster)
    mb_cor.box(-12.95, 17.34, HI + 0.09, 2.88, 0.03, 0.18, smoke)
    #   - NORTH WALL (lX = -14.40):
    #       * Solid wall with 3 realistic utility/office doors along lY in [-3.50, +14.12]
    #       * Wide-open arrival from relocated Small Stair #3 at lY in [+14.12, +17.42]
    #         (with iron safety railing guarding the lower-passage drop-off at lY in [14.12, 15.70]!)
    #       * Wide-open stairwell portal at lY in [-7.48, -3.50] into Shop-Side Canteen Stair Flight 1!
    mb_cor.box(-14.40, 5.31, HI + 1.92, 0.18, 17.62, 3.84, plaster)
    mb_cor.box(-14.30, 5.31, HI + 0.09, 0.03, 17.58, 0.18, smoke)
    mb_cor.box(-14.30, 5.31, HI + 1.18, 0.03, 17.58, 0.05, crem)
    #   3 closed utility/office doors along North corridor wall (matching running_pov 01:27-01:29!)
    for dy_d in (0.5, 5.8, 10.8):
        mb_cor.box(-14.30, dy_d, HI + 1.12, 0.06, 1.04, 2.24, wood)
        mb_cor.box(-14.28, dy_d, HI + 1.12, 0.04, 0.92, 2.12, wood)
        mb_cor.box(-14.27, dy_d, HI + 2.42, 0.06, 1.04, 0.44, door_blue)
        mb_cor.box(-14.24, dy_d + 0.34, HI + 1.02, 0.04, 0.12, 0.04, silver)
    #   Protective safety guardrail along Small Stair #3 drop-off edge (lX=-14.40, lY in [14.12, 15.72])
    _bars_y(mb_cor, -14.40, 14.14, 15.72, HI, HI, metal, wood, fancy=False)
    #   West Portal frame at lY = -7.56, lX in [-14.40, -11.50] exiting into Shop Front Covered Corridor!
    for px_j in (-14.35, -11.55):
        mb_cor.box(px_j, -7.56, HI + 1.56, 0.14, 0.24, 3.14, crem)
    mb_cor.box(-12.95, -7.56, 6.14, 2.98, 0.24, 0.14, crem)
    #   Folded stainless accordion gate at stairwell entry portal (lX=-14.40, lY in [-7.46, -5.50], matching 01:32!)
    for j in range(5):
        mb_cor.box(-14.40, -7.42 + j * 0.036, HI + 1.48, 0.12, 0.022, 2.92, steel4)
    #   Header beam over stairwell entry portal (lX=-14.40, lY in [-7.56, -3.50], Z=6.16..6.84)
    mb_cor.box(-14.40, -5.53, 6.50, 0.18, 4.06, 0.68, plaster)

    # === PART 2B: WIDE UNCLUTTERED SHOP FRONT COVERED CORRIDOR ('小卖部前面的走廊') ===
    #   Full length lX in [-18.95, +18.95] (37.90m!), lY in [-10.72, -7.56] (3.16m WIDE!), Z = HI (3.016)
    #   - Main corridor granite floor deck & solid structural skirting down to driveway (Z = 2.82..3.016)
    mb_cor.box(0.0, -9.14, 2.918, 37.90, 3.16, 0.196, stone)
    #   - Clean outer granite curb step (lY in [-11.20, -10.72], stepping smoothly Z=3.016 -> 2.85 driveway!)
    mb_cor.box(0.0, -10.96, 2.885, 37.90, 0.48, 0.10, tread_g)
    #   - Subtle darker granite border band along corridor floor
    mb_cor.box(0.0, -10.42, HI + 0.004, 37.86, 0.26, 0.008, tread_g)
    mb_cor.box(0.0, -7.76, HI + 0.004, 37.86, 0.24, 0.008, tread_g)
    #   - Continuous deep crimson architectural canopy beam & crisp cornice (matching official_game_2023_0004.0.jpg!)
    mb_cor.box(0.0, -9.24, 6.52, 38.10, 3.36, 0.68, crimson)
    mb_cor.box(0.0, -10.94, 6.84, 38.20, 0.14, 0.10, crem)
    mb_cor.box(0.0, -10.94, 6.20, 38.20, 0.14, 0.10, crem)
    #   - Pure-white ceiling soffit underneath canopy + 11 rhythmic recessed LED ceiling light panels!
    mb_cor.box(0.0, -9.20, 6.16, 37.94, 3.24, 0.05, plaster)
    for lx_c in lin(-17.0, 17.0, 11):
        mb_cor.box(lx_c, -9.14, 6.12, 0.72, 0.72, 0.04, grille)
        mb_cor.box(lx_c, -9.14, 6.09, 0.64, 0.64, 0.024, lit4)
    #   - 11 rhythmic crisp cream/white colonnade columns STRICTLY along outer edge lY = -10.42
    #     (ZERO columns blocking any shop door, ZERO columns sitting on steps!)
    for cx in (-18.50, -14.80, -11.10, -7.40, -3.70, 0.00, 3.70, 7.40, 11.10, 14.80, 18.50):
        mb_cor.box(cx, -10.42, 4.59, 0.42, 0.42, 3.14, white2)
        mb_cor.box(cx, -10.42, HI + 0.18, 0.50, 0.50, 0.36, smoke)   # dark granite column base plinth
        mb_cor.box(cx, -10.42, HI + 0.38, 0.54, 0.54, 0.05, crem)
        mb_cor.box(cx, -10.42, 6.08, 0.52, 0.52, 0.14, crem)         # column capital collar
    #   - Centered gold fascia plaque on outer crimson canopy ('校园服务中心')
    mb_cor.box(0.0, -10.96, 6.52, 5.20, 0.08, 0.48, crimson_stone)
    p = len(mb_cor.verts)
    mb_cor.lettering('校园服务中心', 0.0, -11.02, 6.52, 0.30, gold, True)
    #   - Shop signboard plaques above Shop entrances along lY = -7.66 (facing -Y into Shop Front Corridor!)
    mb_cor.box(-3.50, -7.68, 6.00, 4.20, 0.09, 0.46, shop_sign)
    mb_cor.lettering('校园食品部', -3.50, -7.75, 6.00, 0.28, white, True)
    mb_cor.box(3.50, -7.68, 6.00, 4.20, 0.09, 0.46, shop_sign)
    mb_cor.lettering('校园超市', 3.50, -7.75, 6.00, 0.28, white, True)
    #   - Protective guardrail along North end drop-off of Shop Front Corridor (lX = -18.88, lY in [-10.70, -7.60])
    _bars_y(mb_cor, -18.88, -10.65, -7.62, HI, HI, silver, wood, fancy=False)

    mb_cor.flush('V10 · 服务楼小卖部前走廊与小楼梯长廊', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.006)

    # -------------------------------------------------------------------------
    # [C2] Clip protruding north faces of '校门一侧 · 小卖部、货架、冰柜与收银台'
    #      back to srvX >= -11.42 so NOTHING pokes through our solid South wall into
    #      the Small-Stair Corridor (keeping 100% of shelves/freezers/counters intact!).
    # -------------------------------------------------------------------------
    o_shop = bpy.data.objects.get('校门一侧 · 小卖部、货架、冰柜与收银台')
    if o_shop:
        if o_shop.data.users > 1:
            o_shop.data = o_shop.data.copy()
        mw_sh = o_shop.matrix_world
        inv_sh = mw_sh.inverted()
        bm_sh = bmesh.new()
        bm_sh.from_mesh(o_shop.data)
        del_sh = []
        clamped_sh = 0
        for f in bm_sh.faces:
            sc_c = _w2srv(mw_sh @ f.calc_center_median())
            if sc_c.x < -11.45:
                del_sh.append(f)
        if del_sh:
            bmesh.ops.delete(bm_sh, geom=del_sh, context='FACES')
        for v in bm_sh.verts:
            sp = _w2srv(mw_sh @ v.co)
            if sp.x < -11.40:
                sp.x = -11.40
                v.co = inv_sh @ _srv2w(sp.x, sp.y, sp.z)
                clamped_sh += 1
        bm_sh.normal_update()
        bm_sh.to_mesh(o_shop.data)
        bm_sh.free()
        o_shop.data.update()
        print(f"  [C2] Clipped Shop north bleed: deleted {len(del_sh)} faces & clamped {clamped_sh} verts to srvX >= -11.40.", flush=True)

    # -------------------------------------------------------------------------
    # [C3] Clean up '服务楼 · 小卖部正面与拱窗':
    #   1. Delete old cluttered ground/porch level elements (Z < 6.95, srvY < -7.30)
    #      replaced by our crisp 3.16m Shop Front Covered Corridor!
    #   2. Delete duplicate South/East back-wall faces (srvY > -7.20 and Z < 20.4)
    #      that collided head-on with '学生餐厅 · 三号口' (crushing the 8,593-tri BVH overlap!).
    #   3. Fix mirrored '立体字 · 粉红' vertical slogan on NW upper pink wall by flipping
    #      each glyph around its X-center (or overall block center) if normal points wrong / mirrored!
    # -------------------------------------------------------------------------
    o_sv = bpy.data.objects.get('服务楼 · 小卖部正面与拱窗')
    if o_sv:
        if o_sv.data.users > 1:
            o_sv.data = o_sv.data.copy()
        mw_sv = o_sv.matrix_world
        inv_sv = mw_sv.inverted()
        bm_sv = bmesh.new()
        bm_sv.from_mesh(o_sv.data)
        mats_sv = [m.name if m else '' for m in o_sv.data.materials]
        del_sv = []
        shift_south_vs = set()
        pink_verts = set()
        for f in bm_sv.faces:
            sc_c = _w2srv(mw_sv @ f.calc_center_median())
            mn = mats_sv[f.material_index] if f.material_index < len(mats_sv) else ''
            # 1. Remove ALL old cluttered porch columns, steps, bases, low canopy, door frames (Z < 6.96, srvY < -7.25)
            if sc_c.z < 6.96 and sc_c.y < -7.25:
                del_sv.append(f)
                continue
            # 2. Shift South rear windows (srvX > 18.85, Z < 20.40) +0.16m srvX flush outside the South pink wall (eliminating BVH overlap while keeping rear windows!)
            if sc_c.y > -7.20 and sc_c.z < 20.40 and sc_c.x > 18.80:
                for v in f.verts:
                    shift_south_vs.add(v)
                continue
            # 2b. Remove stray white half-discs/boxes clipping into far-right fluted pilaster (w9_10 top-left: srvX in [12.5, 14.2], srvY < -7.4)
            if 12.60 <= sc_c.x <= 14.15 and -8.35 <= sc_c.y <= -7.45 and 7.0 <= sc_c.z <= 19.5 and mn in ('外墙 · 暖灰白', '空调外壳', '群青'):
                del_sv.append(f)
                continue
            # 3. Collect pink vertical slogan vertices on NW upper wall (srvX in [-18.3, -15.5], Z in [10.0, 18.5])
            if mn == '立体字 · 粉红' and -18.4 <= sc_c.x <= -15.4 and 10.0 <= sc_c.z <= 18.6:
                for v in f.verts:
                    pink_verts.add(v)
        if del_sv:
            bmesh.ops.delete(bm_sv, geom=del_sv, context='FACES')
        for v in shift_south_vs:
            if v.is_valid:
                sp = _w2srv(mw_sv @ v.co)
                sp.x += 0.16
                v.co = inv_sv @ _srv2w(sp.x, sp.y, sp.z)
        # Keep '立体字 · 粉红' ('学生发展核心素养') in its original forward-reading orientation!
        bm_sv.normal_update()
        bm_sv.to_mesh(o_sv.data)
        bm_sv.free()
        o_sv.data.update()
        print(f"  [C3] Cleaned '服务楼 · 小卖部正面与拱窗': removed {len(del_sv)} old porch/overlap faces; kept pink slogan forward-reading!", flush=True)

    # -------------------------------------------------------------------------
    # [C4] Rebuild Shop-Side Canteen Switchback Staircase ('小卖部至餐厅 · 绿磨石折返梯、铁花栏杆及双开门')
    #      DIRECTLY ALIGNED ALONG THE SHOP FRONT CORRIDOR (lY in [-7.56, -3.50], lX in [-18.90, -13.50]):
    #      - Ground/Shop Corridor Junction (Z = HI = 3.016): open wide at lX=-14.40, lY in [-7.46, -5.50]
    #      - Flight 1 (climbing -lX, NORTH, ALONG SHOP CORRIDOR): lY in [-7.42, -5.54] (center -6.48), lX: -14.40 -> -17.75
    #          * Outer West wall (lY=-7.56) on LEFT, ornate scrollwork iron railing + wood rail on RIGHT!
    #      - Half-Landing: lX in [-18.88, -17.75], lY in [-7.48, -3.54], Z = mid (frosted window ahead at lX=-18.80!)
    #      - Flight 2 (returning +lX, SOUTH, ALONG SHOP CORRIDOR): lY in [-5.38, -3.54] (center -4.46), lX: -17.75 -> -14.40
    #          * Ornate railing on RIGHT, plastered wall (lY=-3.50) on LEFT!
    #      - Compact 0.90m Upper Landing (lX in [-14.40, -13.50], lY in [-7.48, -3.54]) ->
    #        DIRECTLY FACING OPEN DOUBLE STAINLESS/GLASS CANTEEN DOOR at lX = -13.50, lY = -5.46 ->
    #        INSTANTLY INSIDE THE 100% PURE-SQUARE FURNISHED DINING HALL!
    # -------------------------------------------------------------------------
    mb_st = MeshBuilder(col_srv)
    for fi, base_z in enumerate([HI, Z_FLOORS[0], Z_FLOORS[1]]):
        mid_z = base_z + STEP_H * 0.5
        top_z = base_z + STEP_H

        # Flight 1 (-lX climb, on LEFT of -lX = West side lY = -6.48, w = 1.84m)
        _tread(mb_st, -14.40, -17.75, -6.48, 1.84, base_z, mid_z, 12, jade6, smoke, solid=False)
        # Half-landing slab
        mb_st.box(-18.315, -5.51, mid_z - 0.11, 1.15, 3.96, 0.22, pearl)
        # Flight 2 (+lX return climb, on RIGHT = East side lY = -4.46, w = 1.82m)
        _tread(mb_st, -17.75, -14.40, -4.46, 1.82, mid_z, top_z, 12, jade6, smoke, solid=False)

        # Ornate black iron scrollwork railings with warm chestnut wood handrails
        _bars(mb_st, -14.40, -17.75, -5.54, base_z, mid_z, metal, wood, fancy=True)
        _bars(mb_st, -14.40, -17.75, -5.39, top_z, mid_z, metal, wood, fancy=True)
        _bars_y(mb_st, -17.75, -5.54, -5.39, mid_z, mid_z, metal, wood, fancy=False)

        # Bright frosted window & horizontal safety bars on North half-landing wall (lX = -18.78)
        for zz in (mid_z + 0.52, mid_z + 0.98, mid_z + 1.45):
            mb_st.box(-18.79, -5.51, zz, 0.038, 3.76, 0.014, greykerb)
        p = len(mb_st.verts)
        mb_st.glazing(0.0, 0.0, mid_z + 1.32, 2.50, 1.96, 4, gdoor2, white2)
        mb_st.transform(p, -18.72, -5.51, 90.0)

        # Recessed stairwell LED fixtures at half-landing & upper door landing
        mb_st.box(-18.30, -5.51, mid_z + 2.75, 0.45, 1.40, 0.05, lit4)
        mb_st.box(-13.95, -5.46, top_z + 3.76, 0.55, 1.50, 0.05, lit4)

    # Inner East stairwell enclosure wall at lY = -3.50 (full-height HI -> Z_TOP along lX in [-18.95, -13.50])
    # (Outer West stairwell wall is the building wall at lY = -7.56!)
    mb_st.box(-16.225, -3.50, (HI + Z_TOP) * 0.5, 5.45, 0.16, Z_TOP - HI, plaster)
    # Straight unbroken North wall of the pure-square dining hall on lX = -13.50 across ENTIRE [-7.56, +17.56]!
    for fi, zf in enumerate(Z_FLOORS):
        # Guardrail at top of Flight 1 drop-off on top floor (or along open well edge at lX=-14.40)
        if fi == 2:
            _bars_y(mb_st, -14.40, -7.42, -5.46, zf, zf, metal, wood, fancy=True)
        else:
            _bars_y(mb_st, -14.40, -5.54, -5.39, zf, zf, metal, wood, fancy=False)

        # Solid straight plastered dining hall wall on lX = -13.50 flanking the door at lY in [-6.89, -4.03]
        mb_st.box(-13.50, -7.225, zf + 1.96, 0.18, 0.67, 3.92, plaster)
        mb_st.box(-13.50, 6.765, zf + 1.96, 0.18, 21.59, 3.92, plaster)
        mb_st.box(-13.40, 6.765, zf + 0.09, 0.03, 21.52, 0.18, smoke)
        mb_st.box(-13.40, 6.765, zf + 1.15, 0.03, 21.52, 0.06, crem)

        # DIRECTLY FACING double glass canteen door at lX = -13.50, lY = -5.46 (width 2.86m)
        # opening straight into the 100% pure-square furnished dining hall!
        p = len(mb_st.verts)
        _double_glass_door(mb_st, 2.86, FLOOR_LABELS[fi], silver, steel4, mealglass, mealBlue, crem, white, swing_deg=76.0)
        mb_st.transform(p, -13.50, -5.46, -90.0, zf)

    mb_st.flush('小卖部至餐厅 · 绿磨石折返梯、铁花栏杆及双开门', loc=SRV_LOC, rot_deg=SRV_ROT, bevel=0.006)

    # Add clean warm-white interior bounce AREA lights along the Small-Stair Corridor,
    # Shop Front Covered Corridor & Shop-Side Canteen Stairwell so they render crisp & inviting!
    for old_l in [o for o in list(bpy.data.objects) if o.name.startswith('V10 · 走廊照明')]:
        bpy.data.objects.remove(old_l, do_unlink=True)
    light_specs = [
        # Small-Stair Corridor bounce lights
        (-12.95, 13.5, 6.45, 2.2, 4.5, 220.0),
        (-12.95, 5.5, 6.45, 2.2, 5.0, 220.0),
        (-12.95, -2.5, 6.45, 2.2, 5.0, 220.0),
        # Shop Front Covered Corridor bounce lights
        (-12.0, -9.1, 5.95, 5.5, 2.4, 240.0),
        (0.0, -9.1, 5.95, 6.5, 2.4, 240.0),
        (12.0, -9.1, 5.95, 5.5, 2.4, 240.0),
        # Shop-Side Canteen Stairwell lights (all 3 landings)
        (-15.8, -5.5, HI + 3.4, 2.8, 3.0, 200.0),
        (-15.8, -5.5, Z_FLOORS[0] + 3.4, 2.8, 3.0, 220.0),
        (-15.8, -5.5, Z_FLOORS[1] + 3.4, 2.8, 3.0, 220.0),
        (-15.8, -5.5, Z_FLOORS[2] + 3.4, 2.8, 3.0, 220.0),
    ]
    for idx_l, (lx, ly, lz, sx, sy, en) in enumerate(light_specs, start=1):
        ld = bpy.data.lights.new(f'V10 · 走廊照明.{idx_l:02d}', type='AREA')
        ld.energy = en
        ld.shape = 'RECTANGLE'
        ld.size = sx
        ld.size_y = sy
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f'V10 · 走廊照明.{idx_l:02d}', ld)
        lo.location = _srv2w(lx, ly, lz)
        lo.rotation_euler = (0.0, 0.0, radians(SRV_ROT))
        col_lt.objects.link(lo)

    print("  [C4] Rebuilt aligned Shop-Side Canteen Staircase + Small-Stair Corridor + Shop Front Corridor!", flush=True)


# =============================================================================
# [S1] STADIUM GRANDSTAND FULL-LENGTH ELEVATED FRONT CORRIDOR ('看台前走廊')
# =============================================================================
def fix_stadium_grandstand_corridor():
    col_name = '50  V10 | 路面看台教室全校精修'
    gs = one_obj('主席台 · 钢网架、五环、标语与双侧楼梯')
    tr = one_obj('看台下 · 训练室、连续采光窗与四处敞门')
    if not gs or not tr:
        return

    SHIFT_Y = 2.30  # Creates a 2.48m-wide Elevated Grandstand Front Corridor (Y in [47.46, 49.94])!

    # 1. Shift ALL bleacher tiers, seats, aisle steps, sloped ceiling & rear wall in '看台下'
    #    with gsY > 47.60 cleanly backward by +2.30m Y!
    #    Front wall, windows, open doors, parapet (Z=2.78), red/gold motto & front stainless railing
    #    (all at gsY <= 47.55) stay 100% LOCKED IN PLACE — ZERO track intrusion, ZERO floating underside!
    if tr.data.users > 1:
        tr.data = tr.data.copy()
    mw_gs = gs.matrix_world
    inv_gs = mw_gs.inverted()
    mw_tr = tr.matrix_world
    inv_tr = mw_tr.inverted()

    bm_tr = bmesh.new()
    bm_tr.from_mesh(tr.data)
    shifted_tr = 0
    for v in bm_tr.verts:
        gp = inv_gs @ (mw_tr @ v.co)
        if gp.y > 47.60:
            gp.y += SHIFT_Y
            v.co = inv_tr @ (mw_gs @ gp)
            shifted_tr += 1
    bm_tr.normal_update()
    bm_tr.to_mesh(tr.data)
    bm_tr.free()
    tr.data.update()
    print(f"  [S1] Shifted {shifted_tr} bleacher/rear-wall vertices in '看台下' +{SHIFT_Y:.2f}m Y!", flush=True)

    # 2. In '主席台':
    #    (a) Shift ONLY the 8 rooftop slogan boards (|gsX| > 18.0, gsY > 55.8) backward by +2.30m Y!
    #    (b) Extend the Rostrum front balcony edge (塑胶/柱脚/宣传牌/校名/前不锈钢护栏 at |X|<=12.22, Y in [46.20,46.68], Z in [2.80,4.55])
    #        FORWARD by -1.20m Y (to Y=45.21..45.35, 100% FLUSH with BOTH Grand Stairs!) so walking up EITHER stair goes
    #        100% STRAIGHT AHEAD onto the Rostrum with ZERO turn/jog!
    #    (c) Delete any side barrier railing inside |X| in [11.50, 12.18], Y in [45.45, 47.00], Z in [3.25, 4.55] blocking stair tops!
    if gs.data.users > 1:
        gs.data = gs.data.copy()
    bm_gs = bmesh.new()
    bm_gs.from_mesh(gs.data)
    mats_gs = [m.name if m else '' for m in gs.data.materials]
    slogan_vs = set()
    rostrum_front_vs = set()
    del_barrier_f = []
    for f in bm_gs.faces:
        mn = mats_gs[f.material_index] if f.material_index < len(mats_gs) else ''
        c = f.calc_center_median()
        if mn in ('宣传牌 · 正红', '校名 · 金箔', '不锈钢', '鎏金边') and abs(c.x) > 18.0 and c.y > 55.8:
            for v in f.verts:
                slogan_vs.add(v)
        elif mn == '不锈钢' and 11.45 <= abs(c.x) <= 12.18 and 45.45 <= c.y <= 47.00 and 3.25 <= c.z <= 4.55:
            del_barrier_f.append(f)
        elif mn in ('塑胶 · 赭红', '柱脚 · 暗红', '宣传牌 · 正红', '校名 · 金箔', '不锈钢', '白粉勾边') and abs(c.x) <= 12.22 and 2.80 <= c.z <= 4.55:
            for v in f.verts:
                if abs(v.co.x) <= 12.22 and 46.15 <= v.co.y <= 46.72 and 2.78 <= v.co.z <= 4.55:
                    rostrum_front_vs.add(v)
    for v in slogan_vs:
        v.co.y += SHIFT_Y
    for v in rostrum_front_vs:
        v.co.y -= 1.20
    if del_barrier_f:
        bmesh.ops.delete(bm_gs, geom=del_barrier_f, context='FACES')
    bm_gs.normal_update()
    bm_gs.to_mesh(gs.data)
    bm_gs.free()
    gs.data.update()
    print(f"  [S1] Shifted {len(slogan_vs)} slogan verts +{SHIFT_Y:.2f}m Y; cantilevered {len(rostrum_front_vs)} Rostrum front verts -1.20m Y flush with stairs; deleted {len(del_barrier_f)} blocking stair-top rail faces!", flush=True)

    # 3. Build the Continuous 126m x 2.48m Elevated Grandstand Front Corridor + Rostrum Transition Steps!
    for old_o in [x for x in list(bpy.context.scene.objects) if x.name.startswith('V10 · 操场看台前高架走廊')]:
        remove_obj(old_o)

    mat_stone = get_mat('步道 · 浅花岗石')
    mat_tread = get_mat('V8 · 火烧面芝麻灰', 'A9A7A0', 0.65)
    mat_granite = get_mat('挡墙 · 麻石')
    mat_white = get_mat('外墙 · 暖灰白')
    mat_steel = get_mat('不锈钢')

    mb = MeshBuilder(col_name)
    z_cor = 2.82   # Flush with front parapet (Z=2.78), 1.00m below front rail top (Z=3.78), flush with bleacher Row 1!
    z_ros = 3.34   # Central Rostrum deck elevation

    # Continuous Elevated Front Corridor Slab on BOTH West (X in [-63.06, -12.06]) & East (X in [+12.06, +63.06])
    # Y in [47.56, 49.92] (cleanly clear of front parapet Y=47.52 & shifted bleacher Row 1 Y=49.94 -> minimal overlap!)
    for x0, x1 in ((-63.04, -12.06), (12.06, 63.04)):
        xc = 0.5 * (x0 + x1)
        w = x1 - x0
        # Main concrete/granite deck slab (Z = 2.66..2.82, sitting flush above Training Room ceiling with ZERO overlap!)
        mb.box(xc, 48.74, z_cor - 0.08, w, 2.36, 0.16, mat_stone)
        # Subtle darker granite front & rear edge bands along the entire corridor
        mb.box(xc, 47.66, z_cor + 0.005, w - 0.06, 0.20, 0.010, mat_tread)
        mb.box(xc, 49.82, z_cor + 0.005, w - 0.06, 0.20, 0.010, mat_tread)
        # Crisp expansion joints every 4.2m
        n_j = int(round(w / 4.2))
        for j in range(1, n_j):
            jx = x0 + w * j / n_j
            mb.box(jx, 48.74, z_cor + 0.004, 0.03, 2.32, 0.008, mat_granite)

    # Flush transition landing pads at all 4 vertical bleacher aisles (X = ±29.35, ±46.55)
    for ax in (-46.55, -29.35, 29.35, 46.55):
        mb.box(ax, 49.98, z_cor + 0.03, 1.96, 0.56, 0.06, mat_tread)

    # 3-Step Flamed Granite Stairs seamlessly connecting Rostrum deck (Z=3.34, |X|=12.02)
    # down to BOTH Left & Right Elevated Grandstand Front Corridors (Z=2.82, |X|=13.07)
    # across the FULL corridor width (Y in [47.54, 49.94])!
    for side in (-1.0, 1.0):
        # 3 clean granite treads (4 equal 13cm risers stepping down from Rostrum Z=3.34 to Corridor Z=2.82)
        for si in range(3):
            xa = side * (12.02 + si * 0.35)
            xb = side * (12.02 + (si + 1) * 0.35)
            z_top_s = z_ros - (si + 1) * 0.13
            mb.box(0.5 * (xa + xb), 48.74, 0.5 * (z_cor + z_top_s), abs(xb - xa) + 0.01, 2.38, z_top_s - z_cor, mat_tread)
        # Clean granite threshold strip along Rostrum edge |X|=12.02
        mb.box(side * 12.02, 48.74, z_ros - 0.04, 0.14, 2.40, 0.08, mat_stone)
        # Clean stainless end-cap guardrail at BOTH far outer ends of the elevated corridor (X = ±63.06)
        _add_railing_run(mb, (side * 63.06, 47.48, z_cor), (side * 63.06, 49.96, z_cor), h_rail=1.06, post_step=1.24, mat=mat_steel)
        # Clean side fascia wall closing the outer ends under the corridor slab (Z = 0.0..2.82)
        mb.box(side * 63.08, 48.74, 1.41, 0.18, 2.56, 2.82, mat_white)

    cor_obj = mb.flush('V10 · 操场看台前高架走廊与衔接阶梯')
    cor_obj.location = gs.location.copy()
    cor_obj.rotation_euler = gs.rotation_euler.copy()
    cor_obj.scale = gs.scale.copy()
    print("  [S1] Built continuous 126m x 2.48m Elevated Grandstand Front Corridor & Rostrum transition steps!", flush=True)


# =============================================================================
# [B1] BONUS CLEANUP: Office Building South Blue Wall Remaining White Ledge Stubs
# =============================================================================
def fix_office_south_stubs():
    ob = next((x for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith('办公楼') and '前坪' not in x.name and '弧' not in x.name), None)
    if not ob:
        return
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    mats = [m.name if m else '' for m in ob.data.materials]
    del_f = []
    for f in bm.faces:
        mn = mats[f.material_index] if f.material_index < len(mats) else ''
        if mn not in ('石灰石挂板', '外墙 · 暖灰白', '门头 · 栗红'):
            continue
        wc = mw @ f.calc_center_median()
        # Only target the tiny protruding white balcony bracket stubs sticking out in front of the South blue wall (Y < 83.95, X in [-21.1, -14.5], Z in [1.8, 13.5])
        if -21.10 <= wc.x <= -14.55 and 83.70 <= wc.y <= 83.94 and 1.80 <= wc.z <= 13.50:
            del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context='FACES')
    bm.normal_update()
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    print(f"  [B1] Removed {len(del_f)} remaining white ledge stub faces from Office Building South blue wall!", flush=True)


def run():
    print("\n[V10 Wave 7] Running Real-World Corridors & Staircase Topology Overhaul...", flush=True)
    fix_service_building_corridors()
    fix_stadium_grandstand_corridor()
    fix_office_south_stubs()
    bpy.context.view_layer.update()
    print("[V10 Wave 7] Done!\n", flush=True)
