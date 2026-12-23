"""Items 2, 3, and 5 for HY8 V9:
  - Item 2: Delete the non-HY8 building on the right side of the stadium (opposite the Gymnasium).
  - Item 3: Shift First Multimedia Classroom +4.80m North toward the stadium (reducing Lizhi overhang),
            seamlessly extend Lizhi curved arc gallery & rebuild the oblique 5-step phone-wall staircase,
            and convert First Multimedia's interior into a true stepped lecture hall (阶梯教室: high on Mingde side, low on Lizhi side).
  - Item 5: Move Gate 4 (四号门) to the exact midpoint of Boys' Dorm 1 (Y = 56.0) and clean up adjacent trees & signs.
"""
import math
from math import pi, sin, cos, radians
import bpy
import bmesh
from mathutils import Vector as V, Matrix as M
from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj, lin, SIDES, CUBE_FACES
from v9_roads import H, MM_DY, A_OBL, B_OBL, OBL_W, OBL_DX, OBL_DY, at9, uv9, grade9


def apply_item2_delete_stadium_right_building():
    """Item 2: Remove the building on the right side of the stadium (opposite Gymnasium) — not part of HY8."""
    removed = []
    for o in list(bpy.context.scene.objects):
        if '看台侧建筑' in o.name:
            removed.append(o.name)
            remove_obj(o)
    print(f"V9_ITEM2_DELETED: {removed}", flush=True)


def apply_item3_first_multimedia_and_stairs():
    """Item 3: Shift First Multimedia +4.80m toward stadium (+Y), extend arc gallery,
    rebuild 5-step phone-wall stairs & Mingde-Lizhi junction cleanly, and convert interior to stepped auditorium."""
    sc = bpy.context.scene
    col = '50  V9 | 第一多媒体阶梯教室与衔接'
    mb = MeshBuilder(col)

    # 1. Shift First Multimedia shell, doors, hinges, and phone-wall wiring by +MM_DY (+4.80m) in +Y!
    shift_prefixes = [
        '第一多媒体 · 可进入的低翼',
        '第一多媒体 · 木门 · 朝明德楼',
        '第一多媒体 · 木门 · 弧廊左端',
        '多媒体 · 两处门框合页',
        '电话墙 · 线槽与接线盒',
    ]
    for pref in shift_prefixes:
        o = one_obj(pref)
        o.location.y += MM_DY
        print(f"V9_ITEM3_SHIFTED +{MM_DY}m Y: {o.name}", flush=True)

    # Also shift the First Multimedia interior ceiling bounce lights (Collection 10)
    for o in sc.objects:
        if o.type == 'LIGHT' and '第一多媒体' in o.name:
            o.location.y += MM_DY
        elif o.type == 'LIGHT' and o.name.startswith('弧廊 · 反射光') and o.location.y > 122.0:
            o.location.y += MM_DY

    # Update '17 楼名' caption for 第一多媒体 if present
    for o in sc.objects:
        if '第一多媒体' in o.name and o.users_collection and o.users_collection[0].name.startswith('17 '):
            o.location.y += MM_DY

    # 2. Extend 'V7 · 励志楼收进的红柱弧廊与铺地' North arm from Y=123.45 to Y=128.25 to meet shifted First Multimedia canopy!
    hallstone = get_mat('门厅地砖')
    white2 = get_mat('外墙 · 暖灰白')
    crem = get_mat('石灰石挂板')
    smoke = get_mat('楼梯 · 烟灰石')
    nickel7 = get_mat('励志楼 · 柱脚青灰面砖', '767879', 0.44)
    col7 = get_mat('励志楼 · 暗红花岗岩', '95453F', 0.29)
    garnet = get_mat('门头 · 栗红')
    lightpanel = get_mat('灯光 · 日光灯', 'FFFFF2', 0.2, 0.0, 2.8)
    roofm = get_mat('卷材屋面')
    cement = get_mat('路沿')

    # Match lizhi7.py exact North-arm cross section at a1 = 1.23 (x_pave=2.11, x_roof=2.19)
    a1 = 1.23
    def arcpt(a, r, z):
        return (-1.31 + r * cos(a), 111.51 + r * sin(a), z)

    y_join_end = 123.45 + MM_DY  # 128.25 -> seamlessly enters shifted First Multimedia South eave (Y=126.9..129.5)
    for r, z, h, w, ma in [
        (10.237, 0.056, 0.198, 3.20, hallstone),
        (10.459, 3.807, 0.251, 2.20, white2),
        (10.55, 3.955, 0.042, 1.98, roofm),
        (9.515, 4.231, 0.647, 0.214, crem),
        (9.515, 4.596, 0.080, 0.324, smoke),
    ]:
        x, y0, _ = arcpt(a1, r, z)
        mb.span((x, 123.20, z), (x, y_join_end, z), w, h, ma)

    # Intermediate matching red granite column & soffit downlight along the extended North arm
    cx_col, _ = arcpt(a1, 10.81, 0)[:2]
    cy_col = 125.60
    for z0, z1, w, m in [(0.148, 0.227, 0.538, smoke), (0.227, 0.454, 0.478, nickel7), (0.454, 3.624, 0.432, col7), (3.624, 3.709, 0.469, col7)]:
        mb.box(cx_col, cy_col, (z0 + z1) * 0.5, w, w, z1 - z0, m)
    for hh in (1.254, 2.054, 2.854):
        mb.box(cx_col, cy_col, hh, 0.436, 0.436, 0.009, garnet)
    cx_lt, _ = arcpt(a1, 10.55, 0)[:2]
    mb.disc(cx_lt, 125.60, 3.664, 0.138, 0.037, lightpanel, 16)
    mb.flush('V9 · 励志楼弧廊北延衔接段')

    # 3. Rebuild First Multimedia Interior as a TRUE STEPPED LECTURE HALL (阶梯教室)!
    #    - Mingde Building side (West, X in [-5.6, -1.8]) is HIGHER (Z = 0.79m -> +0.60m above front floor)
    #    - Lizhi Main Building side (East, X in [+2.4, +9.8]) is LOWER (Z = 0.19m, podium Z = 0.35m)
    #    - 4 broad stepped auditorium tiers in the middle (+0.15m each: 0.19 -> 0.34 -> 0.49 -> 0.64 -> 0.79m)
    #      with oak-nosed stairs along both side aisles + center aisle, AND a clean 4-step interior entry landing
    #      inside the NW (朝明德楼) doorway so the doorway threshold stays flush at Z=0.19m while students step right up!
    old_int = one_obj('第一多媒体 · 室内示意，座次未核')
    remove_obj(old_int)

    oak = get_mat('实木 · 课桌面板', 'C48E54', 0.44)
    oakdark = get_mat('教室门 · 木色', '7A4A24', 0.48)
    blackboard = get_mat('黑板', '1E3A32', 0.72)
    grille = get_mat('灰银百叶')
    lit4 = get_mat('乳白灯罩', 'FFFFF4', 0.2, 0.0, 2.8)
    stone = get_mat('步道 · 浅花岗石')
    terrazzo = get_mat('水磨石面层')
    metal = get_mat('铁艺')
    chair_blue = get_mat('看台 · 天蓝', '2789CB', 0.46)

    # Interior footprint shifted by +MM_DY:
    #   X in [-5.58, +9.80]
    #   Y in [124.78 + MM_DY, 137.62 + MM_DY] = [129.58, 142.42] (center Y_mid = 136.00)
    #   SW curved corner: center (-2.1, 128.25 + MM_DY = 133.05), inner radius 3.45m
    #   NW door (朝明德楼): X = -5.70, Y_center = 135.30 + MM_DY = 140.10 (door opens inward into X in [-5.6, -4.3], Y in [139.2, 141.1])
    #   South door (弧廊左端): X_center = 3.51, Y = 124.65 + MM_DY = 129.45 (enters directly on lower flat floor Z = 0.19m!)
    y_min = 124.80 + MM_DY   # 129.60
    y_max = 137.60 + MM_DY   # 142.40
    y_mid = (y_min + y_max) * 0.5  # 136.00
    base_z = 0.191

    # Helper: clip floor/tier polygon cleanly to the curved SW corner (x < -2.1 and y < 133.05)
    xc_arc, yc_arc, r_arc = -2.10, 128.25 + MM_DY, 3.44

    def tier_y_min(x):
        if x >= xc_arc:
            return y_min
        dx = xc_arc - x
        if dx >= r_arc:
            return yc_arc
        return yc_arc - math.sqrt(max(0.0, r_arc * r_arc - dx * dx))

    # Build the 4 stepped auditorium tiers (high on Mingde West side -> descending East toward Lizhi podium):
    #   Tier 4 (highest, Mingde side): X in [-5.55, -2.00], Z_top = base_z + 0.60 = 0.791m
    #          (leaving a recessed 1.55m x 2.10m flat entry vestibule right inside NW door X in [-5.55, -4.00], Y in [139.15, 141.35]
    #           with 4 clean steps climbing from Z=0.191 up to Z=0.791 along the South/East edge of the vestibule!)
    #   Tier 3: X in [-2.00, -0.55], Z_top = base_z + 0.45 = 0.641m
    #   Tier 2: X in [-0.55, +0.90], Z_top = base_z + 0.30 = 0.491m
    #   Tier 1: X in [+0.90, +2.35], Z_top = base_z + 0.15 = 0.341m
    #   Tier 0 (lowest, Lizhi side + South door): X in [+2.35, +9.78], Z_top = base_z = 0.191m (already on shell plinth)
    tiers = [
        (-5.55, -2.00, base_z + 0.60),
        (-2.00, -0.55, base_z + 0.45),
        (-0.55,  0.90, base_z + 0.30),
        ( 0.90,  2.35, base_z + 0.15),
    ]
    for x0, x1, zt in tiers:
        # Subdivide X into 0.45m strips where curved SW corner intersects
        ns = max(1, int(round((x1 - x0) / 0.45)))
        for si in range(ns):
            xa = x0 + (x1 - x0) * si / ns
            xb = x0 + (x1 - x0) * (si + 1) / ns
            xm = (xa + xb) * 0.5
            yb0 = tier_y_min(xm)
            # Leave recessed entry vestibule right inside the NW (朝明德楼) door at X < -4.00, Y > 139.05
            if xb <= -3.95:
                # South main body of Tier 4
                mb.platform(xa, xb, yb0, 139.05, zt, zt - base_z + 0.02, terrazzo)
                # Narrow strip North of the door (Y in [141.45, y_max])
                mb.platform(xa, xb, 141.45, y_max, zt, zt - base_z + 0.02, terrazzo)
            else:
                mb.platform(xa, xb, yb0, y_max, zt, zt - base_z + 0.02, terrazzo)
        # Crisp dark-oak stair nosing strip along the front (East, x = x1) edge of every big tier step!
        y_n0 = tier_y_min(x1)
        mb.box(x1 - 0.03, (y_n0 + y_max) * 0.5, zt - 0.012, 0.07, y_max - y_n0, 0.028, oakdark)
        # Subtle anti-slip brass/grey tread edge across the central & side aisles
        mb.box(x1 - 0.08, (y_n0 + y_max) * 0.5, zt + 0.002, 0.022, y_max - y_n0, 0.005, smoke)

    # 4 crisp interior entrance steps rising from NW door vestibule (X in [-5.55, -4.00], Y in [139.05, 141.45], Z=0.191)
    # straight East onto Tier 4 (X=-2.80, Z=0.791) AND South onto Tier 4!
    for k in range(4):
        sx0 = -4.00 + k * 0.30
        sx1 = sx0 + 0.31
        sz = base_z + 0.15 * (k + 1)
        mb.platform(sx0, sx1, 139.05, 141.45, sz, sz - base_z + 0.01, stone)
        mb.box(sx0 + 0.015, 140.25, sz + 0.002, 0.025, 2.38, 0.006, oakdark)
    # Fill Tier 4 cleanly East of those 4 vestibule steps (X in [-2.80, -2.00], Y in [139.05, 141.45])
    # Already covered by Tier 4 loop above where xb > -3.95? Wait: for si covering [-3.95, -2.80], trim vestibule!
    # Let's rebuild Tier 4 cleanly without overlap:
    # Wait: in the loop above, `if xb <= -3.95` left `[-3.95, -2.80]` filled at zt=0.791, which WOULD overlap our 4 steps at [-4.00, -2.80]!
    # Let's fix that cleanly right now by putting the 4 steps at X in [-4.50, -3.30] and keeping the cutout up to -3.30!
    mb.clear()

    # Clean non-overlapping rebuild of the 4 broad auditorium tiers with EXACT x=-3.30 vestibule cutout (zero gap!):
    for x0, x1, zt in tiers:
        # Split Tier 4 cleanly at exact x = -3.30 so vestibule steps [-4.50, -3.30] meet solid Tier 4 [-3.30, -2.00] flush!
        segs = [(x0, -3.30, True), (-3.30, x1, False)] if (x0 < -3.30 < x1) else [(x0, x1, False)]
        for sx0, sx1, has_cut in segs:
            ns = max(1, int(round((sx1 - sx0) / 0.38)))
            for si in range(ns):
                xa = sx0 + (sx1 - sx0) * si / ns
                xb = sx0 + (sx1 - sx0) * (si + 1) / ns
                xm = (xa + xb) * 0.5
                yb0 = tier_y_min(xm)
                if has_cut:
                    if 139.00 > yb0 + 0.05:
                        mb.platform(xa, xb, yb0, 139.00, zt, zt - base_z + 0.02, terrazzo)
                    mb.platform(xa, xb, 141.45, y_max, zt, zt - base_z + 0.02, terrazzo)
                else:
                    mb.platform(xa, xb, yb0, y_max, zt, zt - base_z + 0.02, terrazzo)
        # Dark oak stair nosing along East face of each big tier step
        y_n0 = tier_y_min(x1)
        mb.box(x1 - 0.03, (y_n0 + y_max) * 0.5, zt - 0.012, 0.07, y_max - y_n0, 0.028, oakdark)
        mb.box(x1 - 0.08, (y_n0 + y_max) * 0.5, zt + 0.002, 0.022, y_max - y_n0, 0.005, smoke)

    # 4 entry steps inside NW door: X in [-4.50, -3.30], climbing East from vestibule [-5.55, -4.50] (Z=0.191) to Tier 4 (Z=0.791)
    for k in range(4):
        sx0 = -4.50 + k * 0.30
        sx1 = sx0 + 0.31
        sz = base_z + 0.15 * (k + 1)
        mb.platform(sx0, sx1, 139.00, 141.45, sz, sz - base_z + 0.01, stone)
        mb.box(sx0 + 0.015, 140.225, sz + 0.002, 0.025, 2.40, 0.006, oakdark)
    # Guardrail along South edge of the recessed NW entry stair pocket (Y = 139.00, X in [-5.55, -3.30])
    for rx in lin(-5.40, -3.40, 6):
        mb.rod((rx, 138.96, base_z + 0.60), (rx, 138.96, base_z + 1.48), 0.018, metal, 8)
    mb.rod((-5.45, 138.96, base_z + 1.48), (-3.32, 138.96, base_z + 1.48), 0.028, oakdark, 10)

    # Stepped Auditorium Long Desks & Chairs (7 clean rows following exact tier floor heights,
    # keeping NW entry landing & top aisle X in [-3.30, -2.55] completely unobstructed!)
    row_specs = [
        (-2.22, base_z + 0.60),
        (-1.18, base_z + 0.45),
        ( 0.25, base_z + 0.30),
        ( 1.70, base_z + 0.15),
        ( 3.15, base_z),
        ( 4.35, base_z),
        ( 5.55, base_z),
    ]
    for rx, rz in row_specs:
        for s in SIDES:
            ry = y_mid + s * 2.38
            # Keep North bank of back row clear of NW entry aisle (Y < 138.90), South bank clear of curved SW corner
            if rx < -2.0 and s > 0:
                bank_len = 2.45
                ry_c = y_mid + 1.92
            elif rx < -2.0 and s < 0:
                bank_len = 2.60
                ry_c = y_mid - 1.95
            else:
                bank_len = 3.80
                ry_c = ry
            # Continuous auditorium desktop + modesty panel
            mb.box(rx, ry_c, rz + 0.77, 0.44, bank_len, 0.055, oak)
            mb.box(rx + 0.20, ry_c, rz + 0.59, 0.038, bank_len - 0.02, 0.30, oakdark)
            n_seats = 5 if bank_len > 3.0 else 3
            for j in range(n_seats):
                vy = ry_c + (j - (n_seats - 1) * 0.5) * 0.74
                # Seat pan, backrest & steel legs grounded cleanly on rz
                mb.box(rx - 0.48, vy, rz + 0.45, 0.42, 0.50, 0.06, chair_blue)
                mb.box(rx - 0.68, vy, rz + 0.69, 0.05, 0.48, 0.38, chair_blue)
                mb.box(rx - 0.48, vy, rz + 0.20, 0.30, 0.04, 0.04, oakdark)
                for t in SIDES:
                    mb.box(rx - 0.50, vy + t * 0.20, rz + 0.23, 0.06, 0.045, 0.46, grille)
                    mb.box(rx + 0.09, vy + t * 0.28, rz + 0.38, 0.06, 0.045, 0.75, grille)

    # Front podium platform, lectern, green blackboard & projection screen on East wall (Lizhi side, low floor!)
    mb.box(8.48, y_mid, base_z + 0.095, 2.36, 9.70, 0.19, oakdark)
    mb.box(9.75, y_mid, base_z + 2.02, 0.13, 7.02, 2.82, blackboard)
    mb.box(9.66, y_mid, base_z + 2.10, 0.06, 4.52, 2.58, white2)
    mb.box(8.12, y_mid + 3.25, base_z + 0.75, 0.88, 1.42, 1.11, oakdark)
    mb.box(8.12, y_mid + 3.25, base_z + 1.35, 0.96, 1.50, 0.11, oak)

    # Ceiling LED light panels shifted to new Y range
    for lx in (-3.0, 0.0, 3.0, 6.0):
        for ly in (127.47 + MM_DY, 131.49 + MM_DY, 135.82 + MM_DY):
            mb.box(lx, ly, 4.086, 1.41, 0.38, 0.066, grille)
            mb.box(lx, ly, 4.044, 1.36, 0.35, 0.029, lit4)

    mb.flush('第一多媒体 · 阶梯式室内课桌与讲台', bevel=0.002)
    print("V9_ITEM3_STEPPED_AUDITORIUM_BUILT", flush=True)

    # 4. Rebuild the oblique 5-step phone-wall staircase & aprons along A_OBL -> B_OBL
    #    (replacing V8's old shorter Y=125.57..137.82 flight so it seamlessly spans to shifted First Multimedia Y=142.62!)
    for old_nm in ('V8 · 第一多媒体电话墙向明德楼上五级', 'V8 · 明德楼转角收边', 'V8 · 电话墙尽端石砌花池与平台挡墙'):
        o = bpy.data.objects.get(old_nm)
        if o:
            remove_obj(o)

    road = get_mat('校道 · 深灰')
    stone = get_mat('步道 · 浅花岗石')
    tread = get_mat('V8 · 火烧面芝麻灰', 'A9A7A0', 0.65)
    groove = get_mat('V8 · 防滑凹槽', '5F6564', 0.69)
    brush = get_mat('V8 · 石材侧边', 'CDCAAF', 0.63)
    gr = get_mat('艺体馆 · 水刷石压顶')
    edge = get_mat('路沿')
    granite = get_mat('挡墙 · 麻石')
    silver = get_mat('不锈钢')
    grass = get_mat('绿地')

    def paving_at(u0, u1, v0, v1, h, mat=road, depth=0.10):
        mb.span(at9(u0, (v0 + v1) * 0.5, h - depth * 0.5), at9(u1, (v0 + v1) * 0.5, h - depth * 0.5), v1 - v0, depth, mat)

    # 5-step wide oblique flight: u in [0.02, OBL_W + 0.04], v in [0.92, 2.44], z: 0.004 -> 0.754
    l_u, r_u = 0.02, OBL_W + 0.04
    st_v, en_v = 0.92, 2.44
    dh = H / 5.0
    step_v = (en_v - st_v) / 4.0
    paving_at(l_u, r_u, st_v - 0.39, st_v, 0.004, stone, 0.16)
    paving_at(l_u, r_u, en_v, en_v + 0.42, 0.754, stone, 0.24)
    for i in range(5):
        va = st_v + i * step_v
        vb = va + step_v if i != 4 else va + 0.39
        z = 0.004 + dh * (i + 1)
        if i != 4:
            paving_at(l_u, r_u, va, vb, z - 0.041, gr, z + 0.09)
            paving_at(l_u - 0.002, r_u + 0.002, va - 0.012, vb + 0.002, z, tread, 0.044)
        for s0 in (0.032, 0.061):
            paving_at(l_u + 0.05, r_u - 0.05, va + s0, va + s0 + 0.012, z + 0.002, groove, 0.004)
        n_j = max(2, round((r_u - l_u) / 1.22))
        for j0 in range(1, n_j):
            uu = l_u + (r_u - l_u) * j0 / n_j
            paving_at(uu - 0.004, uu + 0.004, va + 0.005, vb - 0.004, z + 0.001, edge, 0.004)
        paving_at(l_u, r_u, va - 0.002, va + 0.015, z - 0.023, brush, dh - 0.017)
    for side_u in (l_u - 0.07, r_u + 0.07):
        mb.span(at9(side_u, st_v - 0.075, 0.067), at9(side_u, en_v + 0.11, 0.818), 0.143, 0.179, stone)
    ob_fl = mb.flush('V9 · 第一多媒体电话墙向明德楼上五级')
    ob_fl['级数'] = 5
    ob_fl['每级净高'] = dh
    ob_fl['宽度'] = r_u - l_u

    # Smooth landing aprons & drainage channel along low edge (upper side meets unified Z=0.751 Mingde Plaza cleanly!)
    paving_at(-0.01, OBL_W + 0.04, 2.80, 3.06, 0.753, stone, 0.24)
    paving_at(0.04, OBL_W - 0.10, -0.35, 0.56, 0.014, road, 0.18)
    paving_at(0.16, OBL_W - 0.20, 0.336, 0.474, 0.017, edge, 0.024)
    for ix in range(22):
        xa = 0.18 + (OBL_W - 0.40) * ix / 22
        xb = xa + (OBL_W - 0.40) / 22
        paving_at(xa, xb - 0.018, 0.349, 0.465, 0.019, metal, 0.015)
        for j in range(12):
            uu = xa + 0.014 + (xb - xa - 0.026) * j / 12
            paving_at(uu, uu + 0.012, 0.357, 0.457, 0.022, silver, 0.009)
    # Fill forecourt seamlessly between First Multimedia West columns (X=-7.26) and the oblique drain
    ap9 = [
        (-11.71, 123.78),
        (-7.40, 123.78),
        (-7.40, 142.80),
        at9(OBL_W + 0.03, 0.355, 0)[:2],
        at9(0.03, 0.355, 0)[:2],
    ]
    cx_ap = sum(p[0] for p in ap9) / len(ap9)
    cy_ap = sum(p[1] for p in ap9) / len(ap9)
    for a0, b0 in zip(ap9, ap9[1:] + ap9[:1]):
        pts = [(cx_ap, cy_ap), a0, b0]
        mb.add(
            [(x, y, z) for z in (-0.16, 0.016) for x, y in pts],
            [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)],
            road,
        )
    mb.flush('V9 · 明德楼转角顺接与排水沟')

    # 5. COMPLETELY REMOVE ALL JAGGED OVERLAPPING FACES OF '三岔路 · 连接道' IN MINGDE / FIRST MULTIMEDIA ZONE
    #    (X in [-20, +10.5], Y in [124, 166]) so ZERO shattered black/white Z-fighting triangles ever appear!
    tri = one_obj('三岔路 · 连接道')
    bm = bmesh.new()
    bm.from_mesh(tri.data)
    bm.faces.ensure_lookup_table()
    tri_del = [
        f for f in bm.faces
        if -20.0 <= f.calc_center_median().x <= 10.5 and 124.0 <= f.calc_center_median().y <= 166.0
    ]
    if tri_del:
        bmesh.ops.delete(bm, geom=tri_del, context='FACES')
        print(f"V9_ITEM3_CLEANED_TRI_JUNCTION: removed {len(tri_del)} Z-fighting faces from 三岔路 · 连接道", flush=True)
    bm.normal_update()
    bm.to_mesh(tri.data)
    bm.free()
    tri.data.update()

    # Shift nearby bin & signpost cleanly onto the unified Mingde Upper Plaza (Z=0.751)
    for nm, new_loc in [('分类果皮箱 · 04', (-12.40, 143.60, 0.751)), ('校园指路牌 · 02', (-14.80, 143.40, 0.751))]:
        o = bpy.data.objects.get(nm)
        if o:
            o.location = V(new_loc)

    bpy.context.view_layer.update()
    print("V9_ITEM3_COMPLETE", flush=True)


def apply_item5_move_gate4():
    """Item 5: Relocate Gate 4 (四号门) to the exact midpoint of Boys' Dorm 1 (Y = 56.0).
    Trim West end flush against Boys' Dorm 1 East wall (X = 19.97) and connect East end cleanly to Boys' Dorm 2 SW corner (X = 43.12).
    """
    sc = bpy.context.scene
    new_y = 56.0
    gw = one_obj('四号门 · 砖墙与敞开铁栅门西')
    ge = one_obj('四号门 · 砖墙与敞开铁栅门东')
    gw.location.y = new_y
    ge.location.y = new_y

    # Trim any West wall vertices of gw that penetrate into Boys' Dorm 1 (world X < 19.95 -> local x < 19.95 - 30.8 = -10.85)
    bm = bmesh.new()
    bm.from_mesh(gw.data)
    for v in bm.verts:
        if v.co.x < -10.82:
            v.co.x = -10.82
    bm.normal_update()
    bm.to_mesh(gw.data)
    bm.free()
    gw.data.update()

    # Extend East pier end cleanly to meet Boys' Dorm 2 West wall (world X = 43.15 -> local x = +12.35)
    bm = bmesh.new()
    bm.from_mesh(ge.data)
    for v in bm.verts:
        if v.co.x > 11.40:
            v.co.x += 0.60
    bm.normal_update()
    bm.to_mesh(ge.data)
    bm.free()
    ge.data.update()

    # Move Gate 4 signpost ('校园指路牌 · 04') North to sit cleanly just inside the relocated Gate 4
    sign4 = bpy.data.objects.get('校园指路牌 · 04')
    if sign4:
        sign4.location = V((23.4, 58.6, 0.015))

    # Move map label for 四号门 (Collection 17)
    for o in sc.objects:
        if '四号门' in o.name and o.users_collection and o.users_collection[0].name.startswith('17 '):
            o.location.y = new_y

    # Clear or shift any street trees / V8.2 ground plants sitting directly inside Gate 4's new wall line (Y in [54.0, 58.2], X in [19.5, 43.5])
    # Also note trees at (39.5, 52.04), (41.0, 53.0), (40.23, 59.4), (39.0, 60.0):
    # Keep trees at Y=52 (4m south of Gate 4) clear of Dorm 2 (which now starts at Y=57.5!),
    # and shift any tree blocking Dorm 2's NEW sole corner entrance (X in [39..45], Y in [56.5..63.5]) slightly West/North!
    moved_trees = []
    for o in sc.objects:
        if o.type != 'MESH' or not o.visible_get():
            continue
        x, y, z = o.location
        if o.name.startswith(('香樟', '银杏')):
            if 19.5 <= x <= 44.0 and 54.0 <= y <= 63.5:
                if y < 56.0:
                    o.location.y = 50.5
                else:
                    o.location.y = 65.5
                moved_trees.append((o.name, round(o.location.x, 1), round(o.location.y, 1)))
        elif o.users_collection and o.users_collection[0].name.startswith('46 '):
            if 19.5 <= x <= 44.5 and 54.5 <= y <= 63.0:
                o.location.y = 50.0 if y < 56.0 else 65.5

    # Also relocate the square tree planter curb in '跑饭沿途' at (38.35, 60.0) if it blocks Dorm 2 entrance apron
    rr = one_obj('跑饭沿途 · 宽直道、四号门外前坪、井盖与树')
    bm = bmesh.new()
    bm.from_mesh(rr.data)
    for v in bm.verts:
        if 37.2 < v.co.x < 39.5 and 58.8 < v.co.y < 61.2:
            v.co.y += 5.5  # shifts the planter box cleanly to Y = 65.5 along with its tree!
    bm.normal_update()
    bm.to_mesh(rr.data)
    bm.free()
    rr.data.update()

    # Add a clean brick guardhouse / security booth on the East side immediately inside Gate 4 (matching running_pov_0074/0076.0.jpg!)
    col = '50  V9 | 第一多媒体阶梯教室与衔接'
    mb = MeshBuilder(col)
    seaTile = get_mat('服务楼 · 浅粉方砖')
    crem = get_mat('石灰石挂板')
    gdoor2 = get_mat('门楣 · 反光玻璃')
    # Compact low brick gatehouse tucked at X in [38.8, 42.9], Y in [56.3, 57.5] right between Gate 4 East wall & Dorm 2 South gable!
    mb.box(40.85, 56.85, 1.48, 3.90, 1.05, 2.96, seaTile)
    mb.box(40.85, 56.85, 3.02, 4.10, 1.25, 0.14, crem)
    mb.glazing(38.92, 56.85, 1.65, 0.85, 1.10, 2, gdoor2, crem)
    mb.flush('V9 · 四号门东侧值班室收边')

    bpy.context.view_layer.update()
    print(f"V9_ITEM5_GATE4_MOVED_TO_Y={new_y}, shifted trees={moved_trees}", flush=True)
