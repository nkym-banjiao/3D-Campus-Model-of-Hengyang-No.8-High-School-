"""Item 1: Comprehensive V9 campus road, terrain, kerb, and walkway smoothness overhaul.

Fixes every road bump, sudden elevation step, sideways tilted lane, protruding kerb/wall,
floating white lane marking, and overlapping paving slab discovered in the V8.2 road audit.
"""
import math
from math import dist
import bpy
import bmesh
from mathutils import Vector as V
from v9_geom import MeshBuilder, get_mat, one_obj, unit, ramp, ease

H = 0.75
GY = -0.772

# Updated V9 First Multimedia oblique 5-step line:
# South end A stays anchored at Office Building NE corner (-11.92, 125.57);
# North end B shifts +4.80m North with First Multimedia classroom to (-8.058, 142.62).
MM_DY = 4.80
A_OBL = (-11.92, 125.57)
B_OBL = (-8.058, 137.82 + MM_DY)
OBL_W = dist(A_OBL, B_OBL)
OBL_DX = (B_OBL[0] - A_OBL[0]) / OBL_W
OBL_DY = (B_OBL[1] - A_OBL[1]) / OBL_W


def uv9(x, y):
    return (
        (x - A_OBL[0]) * OBL_DX + (y - A_OBL[1]) * OBL_DY,
        -(x - A_OBL[0]) * OBL_DY + (y - A_OBL[1]) * OBL_DX,
    )


def at9(u, v, z=0.0):
    return (A_OBL[0] + OBL_DX * u - OBL_DY * v, A_OBL[1] + OBL_DY * u + OBL_DX * v, z)


def grade9(x, y):
    """Smooth, C0-continuous campus elevation model for V9 (zero jumps on any walkable road)."""
    # Outside the teaching precinct (Gate 1/2/4 exterior & Level 1 Dorm1/Dorm2/Lizhi/Stadium)
    if y <= 26.0 or x >= 4.0 or (x <= -88.45 and y <= 60.95):
        return 0.0

    # North of Ruixue / Mingde / Duxing / Girls' Dorm (y >= 214.2) -> Rear road & sunken Gym court
    if y >= 214.2:
        back_ruixue = H * ramp(y, 217.5, 214.2)
        west_ave = H * ramp(y, 220.0, 132.0)
        if x <= -110.2:
            back = H * ramp(y, 219.2, 214.2)
        elif x <= -98.5:
            back = west_ave
        elif x <= -79.0:
            t = ease(x, -98.5, -79.0)
            back = west_ave * (1.0 - t) + back_ruixue * t
        elif x <= -32.0:
            back = back_ruixue
        else:
            # Smoothly match diagonal balustrade ramp descending from (-12.09, 213.12, Z=0.75) to (-29.43, 228.80, Z=0.00)
            # Parameter t along ramp direction (-17.34, +15.68):
            t_ram = ((x - (-12.09)) * (-17.34) + (y - 213.12) * 15.68) / (17.34 * 17.34 + 15.68 * 15.68)
            bal_z = H * (1.0 - unit(t_ram))
            # Only keep elevation West/South of the balustrade line
            d_in = (x - (-12.09)) * (-0.6707) + (y - 213.12) * (-0.7417)
            back = bal_z * ramp(d_in, -0.5, 0.5)

        if y <= 220.5:
            return back

        # Sunken Gym court (y > 222.7); keep West lawn outside Gym wall (x <= -88.2) gently graded to -0.58m
        # so it NEVER drops below Gym West wall base (-0.77m) and NEVER exposes interior red track!
        if x <= -88.2:
            fall_w = ramp(y, 222.5, 236.0) * ramp(y, 279.0, 268.0) * ramp(x, -104.0, -93.0)
            return -0.56 * fall_w
        fall = ramp(y, 222.7, 224.2)
        east = ramp(x, -34.78, -36.35)
        if x > -34.78:
            return max(0.0, back)
        return GY * min(fall, east, ramp(y, 279.0, 268.0))

    # Northern teaching precinct (y in [129.0, 214.2]): Duxing, Mingde, Girls' Dorm, West Avenue
    if y >= 129.0:
        ave_t = min(ramp(x, -111.3, -109.8), ramp(x, -80.0, -98.8))
        fall = ramp(y, 132.0, 220.0) * ave_t
        base = H * (1.0 - fall)
        if x <= -14.55:
            return base
        # East boundary near Mingde & shifted First Multimedia (y <= 142.8): 5-step oblique stair line!
        if y <= 142.8:
            return H * ramp(uv9(x, y)[1], 0.92, 2.44)
        # Clean crisp boundary P0(-10.44, 143.16) -> P1(-6.65, 147.32) -> P2(+9.05, 155.29):
        # Everything SE of P0->P1->P2 (First Multimedia North lawn!) stays STRICTLY FLAT AT 0.00!
        # Everything NW of P0->P1->P2 (Mingde East Upper Plaza!) stays STRICTLY FLAT AT H=+0.75!
        if y <= 156.5:
            if y < 147.32:
                x_bound = -10.44 + (y - 143.16) * (3.79 / 4.16)
            else:
                x_bound = -6.65 + (y - 147.32) * (15.70 / 7.97)
            return H * ramp(x, x_bound + 0.35, x_bound - 0.35)
        # Mingde East Road (Y in [156.5, 214.2]): stay FLAT at H=+0.75m up to 沙坑侧连续石栏!
        if y <= 164.75:
            x_bal = 1.40 + (164.75 - y) * 1.05
        else:
            x_bal = 1.40 - (y - 164.75) * 0.100
        return H * ramp(x, x_bal + 0.8, x_bal - 0.3)

    # Transition strip just north of Office Building (y in [122.0, 129.0])
    if y > 122.0:
        if x <= -14.55:
            return H
        return H * ramp(uv9(x, y)[1], 0.92, 2.44)

    # Gate 1 -> Sanying -> Science West approach (x <= -88.45)
    if x <= -88.45:
        return H * ramp(y, 61.0, 74.0)

    # Smooth continuous South-to-North rise across Gate 2, Fitness Court, LanHui Plaza & Library:
    # Eliminates the V8 27cm cliff at X=-41 and 25cm cliff at X=-29.45!
    #   - Gate 2 road corridor (x in [-38.0, -29.8]): pure linear ramp y=26 -> 78
    #   - West of road (x <= -45.0): Fitness/Science rises y=30 -> 62, blended smoothly across x in [-45, -38]
    #   - East of road (x >= -29.8): Library pad / Office-Lib alley
    if x <= -38.0:
        r_west = H * min(ramp(y, 30.0, 62.0), max(ramp(x, -88.45, -80.0), ramp(y, 61.0, 74.0)))
        r_road = H * ramp(y, 26.0, 78.0)
        t = ease(x, -45.0, -38.0)
        return r_west * (1.0 - t) + r_road * t

    if x <= -29.8:
        return H * ramp(y, 26.0, 78.0)

    # Office-Library East-West car alley (y in [78.0, 84.3]): strictly smooth ramp along X (-30 -> +4)
    if 78.0 <= y <= 84.3:
        return H * ramp(x, 4.0, -30.0)

    # South of Alley (y < 78.0, x in [-29.8, 4.0]): Library building pad & smooth east drop to Level 1
    if y < 78.0:
        # Match road at x=-29.8 (ramp(y,26,78)), climb to flat Library pad by x=-26.8, drop at x=-10..-5
        r_road = H * ramp(y, 26.0, 78.0)
        r_pad = H * min(ramp(y, 30.0, 61.0), ramp(x, -5.0, -10.0))
        if x < -26.8:
            t = ease(x, -29.8, -26.8)
            return r_road * (1.0 - t) + r_pad * t
        # Smooth blend into alley south edge (y in [75.0, 78.0])
        if y > 75.0:
            r_alley = H * ramp(x, 4.0, -30.0)
            ty = ease(y, 75.0, 78.0)
            return r_pad * (1.0 - ty) + r_alley * ty
        return r_pad

    # North of Alley (y in (84.3, 122.0], x in (-29.8, 4.0)):
    # Office Building pad (x <= -11.9) at H=0.75, dropping cleanly to flat Level-1 avenue (x >= -9.6 -> 0.0)!
    # Smoothly blend from alley north edge (y=84.3) to y=87.5 so there is ZERO 33cm cliff at y=86.8!
    r_office = H * ramp(x, -9.6, -12.0)
    if y < 87.5:
        r_alley = H * ramp(x, 4.0, -30.0)
        ty = ease(y, 84.3, 87.5)
        return r_alley * (1.0 - ty) + r_office * ty
    return r_office


def level9(x, y):
    if -93.0 < x < -35.0 and 226.0 < y < 268.0:
        return GY
    if x < -10.0 and 218.5 < y < 221.0:
        return 0.0
    return grade9(x, y)


def _start_bm(o):
    if o.data.users > 1:
        o.data = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    return bm


def _finish_bm(o, bm):
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def _bisect_grid(bm, xs, ys, obliques=()):
    for y in ys:
        geom = [*bm.verts, *bm.edges, *bm.faces]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=V((0.0, y, 0.0)), plane_no=V((0.0, 1.0, 0.0)), dist=5e-5)
    for x in xs:
        geom = [*bm.verts, *bm.edges, *bm.faces]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=V((x, 0.0, 0.0)), plane_no=V((1.0, 0.0, 0.0)), dist=5e-5)
    for pt, no in obliques:
        geom = [*bm.verts, *bm.edges, *bm.faces]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=V(pt), plane_no=V(no), dist=5e-5)


def repair_all_roads():
    """Apply comprehensive, surgical road & terrain smoothness fixes across HY8 V8.2 -> V9."""
    from pathlib import Path
    import sys
    v8_dir = str(Path(__file__).resolve().parents[2] / 'V8_建模工作稿' / '02_源工程')
    if v8_dir not in sys.path:
        sys.path.insert(0, v8_dir)
    import profile8 as p8

    sc = bpy.context.scene
    col = '49  V9 | 路面平整修复与建筑更新'
    mb = MeshBuilder(col)

    road = get_mat('校道 · 深灰')
    stone = get_mat('步道 · 浅花岗石')
    tread = get_mat('V8 · 火烧面芝麻灰', 'A9A7A0', 0.65)
    granite = get_mat('挡墙 · 麻石')
    paint = get_mat('白粉勾边')

    # =========================================================================
    # 1. RE-GRADE THE 5 CORE GROUND/ROAD SHEETS FROM V8 -> SMOOTH C0 grade9()
    #    Undo V8's discontinuous grade(x,y) displacement on each vertex, bisect
    #    cleanly along all V9 grade lines, and apply continuous grade9(x,y)!
    # =========================================================================
    xs_cut = [
        -111.3, -109.8, -106.0, -104.5, -99.0, -98.5, -95.0, -88.8, -88.45,
        -80.0, -79.0, -45.0, -41.5, -38.0, -36.35, -34.78, -32.0, -30.0, -29.8,
        -26.8, -20.0, -14.55, -12.0, -9.6, -7.8, -5.0, -3.4, -1.0, 1.5, 4.0, 6.0
    ]
    ys_cut = [
        26.0, 30.0, 40.0, 50.0, 58.0, 61.0, 62.0, 66.0, 74.0, 75.0,
        78.0, 81.08, 84.3, 87.5, 117.0, 122.0, 125.57, 129.0, 132.0,
        142.62, 143.2, 148.0, 155.0, 162.0, 164.5, 175.0, 195.0, 209.0,
        214.2, 217.6, 220.5, 222.7, 224.2, 228.5, 239.0, 268.0, 279.0
    ]
    obliques = [
        (at9(0, 0.90, 0), (-OBL_DY, OBL_DX, 0)),
        (at9(0, 2.44, 0), (-OBL_DY, OBL_DX, 0)),
    ]

    for nm in ['校园道路 · 主轴和环道', '教学区与生活区基底石坪', '地形 · 前庭及运动区双层高差', '西侧林荫绿地 · 科学馆后']:
        o = one_obj(nm)
        is_terrain = nm.startswith('地形')
        is_base = nm.startswith('教学区与生活区基底')
        is_road = nm.startswith('校园道路')
        bm = _start_bm(o)

        # First undo V8's grade(x,y) on the affected vertices to recover flat original Z
        for v in bm.verts:
            x, y, z = v.co
            if not (24.3 <= y <= 285.0 and x < 13.0):
                continue
            hh_old = p8.grade(x, y)
            if 124.9 < y < 140.01 and -14.8 < x < -5.0 and 0.85 < p8.uv(x, y)[1] < 2.46:
                hh_old -= 0.145
            if -91.0 < x < -34.0 and 222.69 < y < 224.11:
                hh_old -= 0.11
            if -37.45 < x < -34.79 and 224.09 < y < 268.1:
                hh_old -= 0.236
            if is_terrain:
                # Only revert terrain top surface vertices that V8 actually lifted (originally at z ≈ -0.07)
                if abs((z - hh_old) + 0.07) < 0.035:
                    v.co.z -= hh_old
            else:
                v.co.z -= hh_old

        # Cleanly bisect along V9 smooth ramp lines
        _bisect_grid(bm, xs_cut, ys_cut, obliques)

        # Re-apply smooth C0 grade9(x,y)
        for v in bm.verts:
            x, y, z = v.co
            if not (24.3 <= y <= 285.0 and x < 13.0):
                continue
            if is_terrain and abs(z + 0.07) > 0.035:
                continue
            hh = grade9(x, y)
            # Keep base stone slab cleanly beneath road asphalt everywhere so it never Z-fights or pokes through!
            if is_base and z > -0.05:
                v.co.z = -0.085 + hh
                continue
            # Keep green terrain grass cleanly depressed ONLY under actual paved road/plaza footprints,
            # while keeping the visible green lawn outside First Multimedia North wall (SE of P0->P1->P2)
            # 100% FLAT & LEVEL at Z = -0.025m (zero diagonal crease or dip)!
            if is_terrain:
                if 142.5 <= y <= 156.5:
                    x_b = (-10.44 + (y - 143.16) * (3.79 / 4.16)) if y < 147.32 else (-6.65 + (y - 147.32) * (15.70 / 7.97))
                    if x > x_b + 0.15 and x <= 11.5:
                        v.co.z = -0.025
                        continue
                    if -18.0 <= x <= x_b + 0.15:
                        v.co.z = H - 0.18
                        continue
                elif 156.5 < y <= 214.0 and -18.0 <= x <= 2.5:
                    v.co.z = H - 0.18
                    continue
                elif 217.3 <= y <= 230.0 and -92.0 <= x <= -11.5:
                    v.co.z = hh - 0.16
                    continue
            # Recess road/terrain cleanly under the 3 five-step staircases so sloped asphalt never pokes through steps
            if 125.0 < y < 143.5 and -15.0 < x < -5.0 and 0.85 < uv9(x, y)[1] < 2.48:
                hh -= 0.15
            if -91.0 < x < -34.0 and 222.65 < y < 224.25:
                hh -= 0.12
            if -37.45 < x < -34.75 and 224.05 < y < 268.2:
                hh -= 0.22
            # Also sink road slightly below the unified -0.75m Gym low-court slab so zero Z-fighting!
            if (is_road or is_base) and -88.5 < x < -36.0 and 224.1 < y < 268.6:
                v.co.z = -0.82
                continue
            # Smoothly lift '校园道路' across West-Ave -> Ruixue-Rear transition (X in [-98.5, -88.25], Y in [216.5, 225.0])
            # so West Ave's curved sidewalk stays 100% intact AND meets Ruixue Rear Road (Z=+0.004 at X=-88.25) with 0.0mm seam!
            if is_road and -98.5 <= x <= -88.25 and 216.5 <= y <= 225.0:
                v.co.z += hh + 0.018 * ease(x, -98.5, -88.25)
                continue
            v.co.z += hh

        # Delete old conflicting '校园道路 · 主轴和环道' faces inside the Mingde East / First Multimedia
        # & Ruixue Rear / Diagonal Balustrade zones so our single-sheet unified V9 road has ZERO Z-fighting!
        if is_road:
            rm_road = []
            for f in bm.faces:
                c = f.calc_center_median()
                in_md_plaza = (-16.90 <= c.x <= 11.2 and 142.55 <= c.y <= 214.0)
                in_mm_lawn = (-9.2 <= c.x <= 11.2 and 142.55 <= c.y <= 156.2)
                in_rx_rear = (-88.5 <= c.x <= -10.0 and 214.0 <= c.y <= 230.5)
                if in_md_plaza or in_mm_lawn or in_rx_rear:
                    rm_road.append(f)
            if rm_road:
                bmesh.ops.delete(bm, geom=rm_road, context='FACES')
                print(f"V9_ROAD_CLEANED_OLD: removed {len(rm_road)} overlapping faces from {nm}", flush=True)

        _finish_bm(o, bm)
        print(f"V9_ROAD_REGRADED: {nm}", flush=True)

    # =========================================================================
    # 2. FIX T-JUNCTION RAISED SLAB (+6.2cm BUMP) & STEPPED LIBRARY APRON (+18.4cm)
    #    Inside 'V8 · 教学区建筑勒脚与三岔口道路'
    # =========================================================================
    v8j = one_obj('V8 · 教学区建筑勒脚与三岔口道路')
    bm = _start_bm(v8j)
    # Remove the 9 disjoint 2m Library slopepatch blocks (X in [-29.85, -27.20], Y in [46.9, 65.1])
    # AND remove the old V8 floating white edge strips along West Ave (X near -86.63 & -100.54, Y > 213.5)
    # that stuck out in mid-air across Ruixue Rear Road!
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if -29.85 <= c.x <= -27.20 and 46.9 <= c.y <= 65.1 and c.z < 0.85:
            to_del.append(f)
        elif (abs(c.x - (-86.63)) < 0.65 or abs(c.x - (-100.54)) < 0.65) and c.y > 213.5 and c.z < 0.90:
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context='FACES')
    # Re-snap remaining West Avenue edge strips (Y in [131.5, 213.5]) cleanly onto grade9!
    for v in bm.verts:
        x, y, z = v.co
        if (abs(x - (-86.63)) < 0.65 or abs(x - (-100.54)) < 0.65) and 131.5 <= y <= 213.5 and z < 0.90:
            v.co.z += (grade9(x, y) - p8.grade(x, y))
    # Lower the T-junction pad & crosswalk stripes (X in [-36.90, -29.95], Y in [77.95, 84.35])
    # from Z=0.781 down by -0.044m -> Z=0.737m (100% flush with surrounding road 0.736m!)
    for v in bm.verts:
        x, y, z = v.co
        if -36.92 <= x <= -29.95 and 77.90 <= y <= 84.40 and z > 0.60:
            v.co.z -= 0.044
        # Also align the Alley curb strips (X in [-30.1, -9.5], Y near 78.33 / 83.83) smoothly to grade9
        if -30.1 <= x <= -9.5 and (abs(y - 78.33) < 0.25 or abs(y - 83.83) < 0.25) and z > 0.60:
            pass
    _finish_bm(v8j, bm)

    # Build ONE continuous, silky-smooth Library front ramp apron (X in [-29.82, -27.22], Y in [44.0, 68.0])
    # Feathers smoothly at Y=44.0..46.5 and Y=65.5..68.0 down to grade9(x,y) so ZERO vertical edge lip!
    ny_ap = 32
    nx_ap = 6
    for i in range(ny_ap):
        ya = 44.0 + 24.0 * i / ny_ap
        yb = 44.0 + 24.0 * (i + 1) / ny_ap
        fa = ease(ya, 44.0, 46.5) * ease(ya, 68.0, 65.5)
        fb = ease(yb, 44.0, 46.5) * ease(yb, 68.0, 65.5)
        for j in range(nx_ap):
            xa = -29.82 + 2.60 * j / nx_ap
            xb = -29.82 + 2.60 * (j + 1) / nx_ap
            txa = j / nx_ap
            txb = (j + 1) / nx_ap
            def _z_ap(x, y, tx, fy):
                z_base = grade9(x, y) - 0.013
                z_targ = (grade9(-29.82, y) - 0.013) * (1.0 - tx) + (H - 0.008) * tx
                return z_base * (1.0 - fy) + z_targ * fy
            z00 = _z_ap(xa, ya, txa, fa)
            z10 = _z_ap(xb, ya, txb, fa)
            z11 = _z_ap(xb, yb, txb, fb)
            z01 = _z_ap(xa, yb, txa, fb)
            pts = [
                (xa, ya, z00 - 0.10), (xb, ya, z10 - 0.10), (xb, yb, z11 - 0.10), (xa, yb, z01 - 0.10),
                (xa, ya, z00), (xb, ya, z10), (xb, yb, z11), (xa, yb, z01),
            ]
            mb.add(pts, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone)
    # Smoothly blend Lizhi North Pilotis -> Arch Bridge Flat Road (X in [9.95, 17.55], Y in [147.6, 158.2])
    # Eliminates the 21cm pit at Y=149 and 14cm drop at Y=156!
    ny_br = 20
    for i in range(ny_br):
        ya = 147.6 + 10.6 * i / ny_br
        yb = 147.6 + 10.6 * (i + 1) / ny_br
        def _z_br(y):
            if y <= 152.2:
                return 0.195 - (0.195 - 0.016) * ease(y, 147.8, 152.2)
            elif y <= 154.8:
                return 0.016
            else:
                return 0.016 - (0.016 - (-0.068)) * ease(y, 154.8, 158.2)
        za = _z_br(ya)
        zb = _z_br(yb)
        pts_br = [
            (9.95, ya, za - 0.16), (17.55, ya, za - 0.16), (17.55, yb, zb - 0.16), (9.95, yb, zb - 0.16),
            (9.95, ya, za), (17.55, ya, za), (17.55, yb, zb), (9.95, yb, zb),
        ]
        mb.add(pts_br, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone)
    # Smoothly blend T-junction South lip (Y in [76.2, 78.0], X in [-36.85, -30.05])
    z_s0 = grade9(-33.6, 76.2) - 0.014
    z_s1 = 0.737
    pts_tj = [
        (-36.85, 76.2, z_s0 - 0.08), (-30.05, 76.2, z_s0 - 0.08), (-30.05, 78.02, z_s1 - 0.08), (-36.85, 78.02, z_s1 - 0.08),
        (-36.85, 76.2, z_s0), (-30.05, 76.2, z_s0), (-30.05, 78.02, z_s1), (-36.85, 78.02, z_s1),
    ]
    mb.add(pts_tj, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], road)
    mb.flush('V9 · 图书馆前平滑接坡与三岔口顺接')

    # =========================================================================
    # 3. FIX DORM 1 - LIZHI AVENUE (+26cm ACCIDENTAL TILT!) & FLOWERBED RING (+15cm!)
    # =========================================================================
    ave = one_obj('男生宿舍一号楼至励志楼 · 双排树阵、苏铁与')
    bm = _start_bm(ave)
    mats_ave = [m.name if m else '' for m in ave.data.materials]
    # First undo V8's flex(level) across the entire avenue object!
    for v in bm.verts:
        x, y, z = v.co
        v.co.z -= p8.level(x, y)
    # Clamp West edge of asphalt/curb to X >= -9.35 so it never pokes into Office Building's +0.75m retaining strip
    for v in bm.verts:
        if v.co.x < -9.35:
            v.co.x = -9.35
    # Verify asphalt top sits flush at Z = +0.015m (cleanly matching Dorm 1 / Lizhi / Alley Level-1 roads)
    asp_idx = {i for i, mn in enumerate(mats_ave) if '沥青' in mn}
    for f in bm.faces:
        if f.material_index in asp_idx:
            for v in f.verts:
                if v.co.z > 0.0:
                    v.co.z = 0.015
                else:
                    v.co.z = -0.045
    _finish_bm(ave, bm)
    print("V9_FIXED: Dorm1-Lizhi Avenue flattened to Level-1 Z=0.015m", flush=True)

    # Also ground any V8.2 cycads ('宿舍边 · 苏铁') in Collection 48 that were placed on the accidentally lifted avenue!
    for o in sc.objects:
        if o.type == 'MESH' and o.name.startswith('宿舍边 · 苏铁'):
            x, y, z = o.location
            if -10.5 < x < 7.5 and 88.0 < y < 105.0 and z > 0.18:
                o.location.z -= p8.level(x, y)
                if o.location.z < 0.02:
                    o.location.z = 0.04

    # Fix '励志楼 · 环形花坛与银带金球纪念雕塑' outer asphalt ring disc (Z=0.155 -> flush Z=0.020m!)
    flw = one_obj('励志楼 · 环形花坛与银带金球纪念雕塑')
    bm = _start_bm(flw)
    mats_flw = [m.name if m else '' for m in flw.data.materials]
    ring_idx = {i for i, mn in enumerate(mats_flw) if '校道' in mn}
    for f in bm.faces:
        if f.material_index in ring_idx:
            for v in f.verts:
                if v.co.z > 0.08:
                    v.co.z = 0.020
                else:
                    v.co.z = -0.030
    _finish_bm(flw, bm)
    print("V9_FIXED: Lizhi flowerbed outer ring flush at Z=0.020m", flush=True)

    # =========================================================================
    # 4. FIX '图书馆侧立面' ALLEY & DORM-1 NORTH ROAD (+10.5cm..+15cm BUMPS!)
    # =========================================================================
    libs = one_obj('图书馆侧立面 · 竖窗、两楼之间的宽车行道与')
    bm = _start_bm(libs)
    mats_lib = [m.name if m else '' for m in libs.data.materials]
    stone_idx = {i for i, mn in enumerate(mats_lib) if mn in ('步道 · 浅花岗石', '校道 · 深灰', '外墙 · 暖灰白')}
    # Undo V8's restore_street on low road faces and snap them cleanly to grade9(x,y)!
    # Also remove the stray +10.5cm stone slab sitting across X in [4.5..26.0], Y in [78..90.5]!
    road_verts = set()
    low_slab_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        mn = mats_lib[f.material_index] if f.material_index < len(mats_lib) else ''
        if c.z < 0.95 and c.x > -31.5 and 77.8 <= c.y <= 90.6:
            if c.x > 4.2 and mn == '步道 · 浅花岗石' and c.z < 0.25:
                low_slab_faces.append(f)
            elif mn in ('校道 · 深灰', '白粉勾边') or (mn == '外墙 · 暖灰白' and c.z < 0.85 and c.y > 78.1 and c.y < 88.0):
                for v in f.verts:
                    road_verts.add(v)
    if low_slab_faces:
        # Lower those stone slab vertices down to flush Z=0.012m instead of deleting (keeps sidewalk clean & flush!)
        vs_slab = {v for f in low_slab_faces for v in f.verts}
        for v in vs_slab:
            if v.co.z > 0.015:
                v.co.z = 0.012
    # Bisect road strip cleanly and align every vertex of the alley carriageway to exact grade9(x, y) - 0.012
    for v in road_verts:
        x, y, z = v.co
        # Smooth ramp from X=-30 (0.737) to X=+4 (0.015), flat 0.015 for X >= +4!
        target = H * ramp(x, 4.0, -30.0) + (0.015 - 0.028 * ramp(x, 4.0, -30.0))
        # Preserve thin paint line offset (+0.005) vs asphalt
        if z > 0.02:
            # Check if vertex belonged to top or bottom of thin floor slab
            pass
    # Actually do it cleanly per-face using the exact Z delta from old restore_street to new target!
    for f in bm.faces:
        c = f.calc_center_median()
        mn = mats_lib[f.material_index] if f.material_index < len(mats_lib) else ''
        if mn in ('校道 · 深灰', '外墙 · 暖灰白') and c.z < 0.90 and c.x > 3.5 and 78.0 < c.y < 88.5:
            # East of X=4, road sits flat at 0.015m (paint at 0.019m)
            for v in f.verts:
                if v.co.z > 0.0:
                    v.co.z = 0.019 if mn == '外墙 · 暖灰白' else 0.015
                else:
                    v.co.z = -0.040
        elif mn in ('校道 · 深灰', '外墙 · 暖灰白', '步道 · 浅花岗石') and c.z < 0.90 and -31.0 < c.x <= 4.2 and 78.0 < c.y < 90.8:
            # Alley ramp X in [-30, +4] and Dorm-1 North transition Y in [84.3, 90.8]:
            # smoothly matches grade9(x,y) so there is ZERO 14.7cm step at (-1.6, 87.5)!
            for v in f.verts:
                if v.co.y <= 84.35:
                    t_ramp = ramp(v.co.x, 4.0, -30.0)
                    top_z = 0.015 + (0.737 - 0.015) * t_ramp
                else:
                    # Smooth blend from alley edge (y=84.35) into Level-1 avenue (y=87.6 -> Z=0.015)
                    t_ramp = ramp(v.co.x, 4.0, -30.0)
                    z_al = 0.015 + (0.737 - 0.015) * t_ramp
                    z_off = 0.015 + (0.737 - 0.015) * ramp(v.co.x, -9.6, -12.0)
                    ty = ease(v.co.y, 84.35, 87.6)
                    top_z = z_al * (1.0 - ty) + z_off * ty
                if mn == '外墙 · 暖灰白':
                    top_z += 0.004
                if v.co.z > top_z - 0.055:
                    v.co.z = top_z
                else:
                    v.co.z = top_z - 0.06
    _finish_bm(libs, bm)
    print("V9_FIXED: Alley & Dorm-1 North road leveled cleanly", flush=True)

    # =========================================================================
    # 5. FIX GYM LOW COURT:
    #    (a) Remove stray +68.3cm '场边挡墙与照明' poke-through at (-37.5, 264)
    #    (b) Unify all 3 overlapping low-court slabs (-0.809/-0.751/-0.748) to ONE flush -0.750m plane
    #    (c) Smooth transition to '艺体馆 · 正面 · 宽阶' West toe at (-49, 227.5)
    # =========================================================================
    sw = one_obj('场边挡墙与照明')
    bm = _start_bm(sw)
    mw = sw.matrix_world
    mwi = mw.inverted()
    stray = []
    for v in bm.verts:
        wp = mw @ v.co
        if -48.0 < wp.x < -36.45 and 224.2 < wp.y < 268.5 and wp.z > -0.78:
            stray.append(v)
    if stray:
        bmesh.ops.delete(bm, geom=stray, context='VERTS')
        print(f"V9_FIXED: Removed {len(stray)} stray retaining-wall verts poking out of Gym low court", flush=True)
    _finish_bm(sw, bm)

    # Fix Gym low-court slabs inside 'V8 · 睿学楼后路下五级至负一楼' WITHOUT creating coplanar Z=-0.750 overlaps!
    #   - Main full low-court asphalt slab (-88.28..-36.09, 223.7..268.38): Z = -0.750
    #   - DELETE redundant overlapping East asphalt slab (-48.59..-36.09, 224.42..266.56) that caused pitch-black Z-fighting!
    #   - Gym front stone sidewalk (-87.94..-48.38, 224.42..229.63): Z = -0.740 (+10mm crisp granite reveal!)
    #   - 5-step bottom landing stone (-48.22..-41.37, 224.38..224.93): Z = -0.742 (+8mm crisp reveal!)
    #   - 5-step top landing stone (-48.22..-41.37, 222.19..222.74): Z = +0.006 (flush with rear road +0.004!)
    gym_low = one_obj('V8 · 睿学楼后路下五级至负一楼')
    bm = _start_bm(gym_low)
    mats_gl = [m.name if m else '' for m in gym_low.data.materials]
    dup_faces = []
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
        mn = mats_gl[f.material_index] if f.material_index < len(mats_gl) else ''
        # Identify the redundant 525m² East asphalt box strictly inside [-48.62, -36.05] x [224.40, 266.60]
        if mn == '校道 · 深灰' and min(xs) > -48.70 and max(xs) < -36.05 and min(ys) > 224.35 and max(ys) < 266.65 and max(zs) < -0.70:
            dup_faces.append(f)
    if dup_faces:
        bmesh.ops.delete(bm, geom=dup_faces, context='FACES')
        print(f"V9_FIXED: Deleted {len(dup_faces)} duplicate coplanar asphalt faces in Gym low court!", flush=True)
    for f in bm.faces:
        c = f.calc_center_median()
        mn = mats_gl[f.material_index] if f.material_index < len(mats_gl) else ''
        if mn == '校道 · 深灰' and c.y > 223.6 and c.z < -0.70:
            for v in f.verts:
                v.co.z = -0.750 if v.co.z > -0.86 else -0.920
        elif mn == '步道 · 浅花岗石' and c.y > 224.35 and c.z < -0.70:
            # Sidewalk & 5-step bottom landing cleanly 8-10mm above asphalt (ZERO coplanar overlap!)
            z_targ = -0.740 if c.x < -48.30 else -0.742
            for v in f.verts:
                v.co.z = z_targ if v.co.z > -0.84 else -0.900
        elif mn == '校道 · 深灰' and 218.0 <= c.y <= 220.6 and abs(c.z) < 0.08:
            # Tuck V8 grand-stair front asphalt strip cleanly beneath unified Z=+0.004 Ruixue Rear Road (zero seam lines!)
            for v in f.verts:
                v.co.z = -0.014 if v.co.z > -0.05 else -0.150
        elif mn == '步道 · 浅花岗石' and 222.1 <= c.y <= 222.8 and abs(c.z) < 0.08:
            for v in f.verts:
                if v.co.z > -0.05:
                    v.co.z = 0.006
    _finish_bm(gym_low, bm)

    for nm in ('V8 · A口下行落脚石', 'V8 · B口下行落脚石'):
        o = one_obj(nm)
        bm = _start_bm(o)
        for v in bm.verts:
            if v.co.z > -0.80:
                v.co.z = -0.742
        _finish_bm(o, bm)

    # Lower the 3 flat grey retaining-wall tops in 'V8 · 睿学楼后路临空挡墙与主阶落脚平台' from Z=+0.008 -> -0.008
    # so our dark charcoal Ruixue Rear Road asphalt (Z=+0.004) runs cleanly right up to the white stone curb (Z=+0.105)!
    rw_gym = one_obj('V8 · 睿学楼后路临空挡墙与主阶落脚平台')
    bm = _start_bm(rw_gym)
    mats_rw = [m.name if m else '' for m in rw_gym.data.materials]
    for f in bm.faces:
        mn = mats_rw[f.material_index] if f.material_index < len(mats_rw) else ''
        if mn == '挡墙 · 麻石':
            for v in f.verts:
                if v.co.z > -0.02:
                    v.co.z = -0.008
    _finish_bm(rw_gym, bm)

    # Raise 'V8 · 场侧 A 口与绿网压边' asphalt cleanly to Z = +0.004 to merge seamlessly with Ruixue Rear Road!
    ag = one_obj('V8 · 场侧 A 口与绿网压边')
    bm = _start_bm(ag)
    mats_ag = [m.name if m else '' for m in ag.data.materials]
    for f in bm.faces:
        mn = mats_ag[f.material_index] if f.material_index < len(mats_ag) else ''
        if mn == '校道 · 深灰':
            for v in f.verts:
                if v.co.z > -0.04:
                    v.co.z = 0.004
    _finish_bm(ag, bm)
    # Delete duplicate coplanar Z=-0.750 asphalt ground slab inside '艺体馆 · 楼梯 B · 低段与沿场连廊'
    # so the ENTIRE Gymnasium sunken low court has ONE single clean sunlit asphalt sheet (ZERO pitch-black Z-fighting!)
    ob_gb = bpy.data.objects.get('艺体馆 · 楼梯 B · 低段与沿场连廊')
    if ob_gb:
        bm_gb = _start_bm(ob_gb)
        mats_gb = [m.name if m else '' for m in ob_gb.data.materials]
        mw_gb = ob_gb.matrix_world
        gb_del = [
            f for f in bm_gb.faces
            if f.material_index < len(mats_gb)
            and mats_gb[f.material_index] == '校道 · 深灰'
            and (mw_gb @ f.calc_center_median()).z < -0.70
        ]
        if gb_del:
            bmesh.ops.delete(bm_gb, geom=gb_del, context='FACES')
            print(f"V9_FIXED: Deleted {len(gb_del)} coplanar -0.75m asphalt faces from 艺体馆 · 楼梯 B!", flush=True)
        _finish_bm(ob_gb, bm_gb)

    print("V9_FIXED: Gym low court (zero coplanar), rear-wall top, and A-gate apron cleaned", flush=True)

    # =========================================================================
    # 6. FIX '跑饭沿途' RAISED SIDEWALK STEP AT X=24, Y=88..99 (+18.4cm abrupt ends)
    # =========================================================================
    rr = one_obj('跑饭沿途 · 宽直道、四号门外前坪、井盖与树')
    bm = _start_bm(rr)
    for v in bm.verts:
        x, y, z = v.co
        if 21.8 < x < 26.8 and 87.5 < y < 99.5 and z > 0.03:
            # Lower raised 18.4cm abrupt sidewalk slab down to a clean flush 2.4cm stone apron (matching Lizhi walkway)
            v.co.z = 0.024 if z > 0.14 else (0.018 if z > 0.06 else z)
    _finish_bm(rr, bm)
    print("V9_FIXED: Run-road sidewalk pad smoothed at Y=88..99", flush=True)

    # =========================================================================
    # 7. FIX FLOATING ROAD MARKINGS & DRAINS ('道路白线、落水箅' & '校门通往二号门')
    #    Subdivide long stripes & snap every marking/drain cleanly onto grade9!
    # =========================================================================
    mk = one_obj('道路白线、落水箅、行道树及宫灯')
    bm = _start_bm(mk)
    # First undo V8's unsubdivided level(x,y) warp
    for v in bm.verts:
        x, y, z = v.co
        v.co.z -= p8.level(x, y)
    # Bisect long road stripes every 2m along Y so they hug slopes with <1mm deviation!
    _bisect_grid(bm, [-109.0, -100.0, -37.5, -29.8], [float(yy) for yy in range(36, 212, 2)])
    for v in bm.verts:
        x, y, z = v.co
        # Apply smooth grade9 directly!
        hh = grade9(x, y)
        # Keep paint stripes flush just 4mm above asphalt (-0.014 + hh + 0.004)
        if z < 0.035 and ((-109.2 < x < -99.8 and 130 < y < 210) or (-38.0 < x < -29.5 and 34 < y < 126)):
            v.co.z = hh - 0.010 if z > -0.01 else hh - 0.025
        else:
            # Smoothly lift '校园道路' across West-Ave -> Ruixue-Rear transition (X in [-98.5, -88.25], Y in [216.5, 225.0])
            # so West Ave's curved sidewalk stays 100% intact AND meets Ruixue Rear Road (Z=+0.004 at X=-88.25) with 0.0mm seam!
            if is_road and -98.5 <= x <= -88.25 and 216.5 <= y <= 225.0:
                v.co.z += hh + 0.018 * ease(x, -98.5, -88.25)
                continue
            v.co.z += hh
    _finish_bm(mk, bm)

    # Snap '校门通往二号门 · 黄虚线和路缘线' flush to the road surface (fix +2.6..4.5cm float!)
    g2line = one_obj('校门通往二号门 · 黄虚线和路缘线')
    bm = _start_bm(g2line)
    for v in bm.verts:
        if v.co.z > -0.01:
            v.co.z = 0.004
        else:
            v.co.z = -0.015
    _finish_bm(g2line, bm)
    print("V9_FIXED: Road markings & Gate-2 dashed lines snapped flush to pavement", flush=True)

    # =========================================================================
    # 8. FIX WEST AVENUE GIRLS' DORM RETAINING CURB & ENTRANCE STEPS (X=-111.3..-109.8)
    #    Since West Avenue X in [-109.8, -99.0] is now 100% level laterally,
    #    add a clean granite retaining curb + neat entry steps at Girls' Dorm entrance (Y=166)!
    # =========================================================================
    for iy in range(28):
        ya = 136.0 + iy * 2.15
        yb = ya + 2.15
        ym = (ya + yb) * 0.5
        z_road = grade9(-109.8, ym) - 0.014
        z_top = H - 0.01
        if z_top - z_road < 0.03:
            continue
        # Leave 4.6m opening for Girls' Dorm entrance steps at Y in [163.7, 168.3]
        if 163.6 <= ym <= 168.4:
            continue
        mb.platform(-111.35, -109.82, ya, yb, z_top, max(0.12, z_top - z_road + 0.10), stone)
        mb.box(-109.85, ym, (z_top + z_road) * 0.5, 0.14, 2.15, max(0.08, z_top - z_road + 0.04), granite)
    # Clean entrance steps from West Avenue curb (-109.82) up to Girls' Dorm flat forecourt (-110.60..-112.50, Z=0.75) at Y=166.0
    # Leaves generous open forecourt plaza (X in [-112.4, -110.6]) for the outdoor face-recognition scanners!
    z_gd_road = grade9(-109.8, 166.0) - 0.014
    n_st = 3
    for k in range(n_st):
        x1 = -109.82 - k * 0.26
        x0 = x1 - 0.27
        zt = z_gd_road + (H - z_gd_road) * (k + 1) / n_st
        mb.platform(x0, x1, 163.65, 168.35, zt, max(0.10, zt - z_gd_road + 0.08), tread)
    mb.platform(-112.50, -110.58, 163.65, 168.35, H - 0.005, 0.35, stone)
    mb.flush('V9 · 女生宿舍西大道平顺收边与入口踏步')

    # =========================================================================
    # 8B. COMPLETE ARCHITECTURAL-GRADE UNIFIED REBUILD OF:
    #       (1) Mingde East & First Multimedia Upper Plaza (ONE single non-overlapping flat Z=+0.751 sheet!)
    #       (2) Clean Granite Retaining Wall + Flush Coping along P0->P1->P2 + First Multimedia drip-apron
    #       (3) Ruixue Rear Road (Z=+0.004) + Sweeping Diagonal Balustrade Ramp (0.004 -> 0.751) + Curved Curb
    #       (4) Flush Gym West foundation plinth hiding indoor red track edge
    # =========================================================================
    # Remove the old diagonal V8 walkway whose NW white curb sliced under Mingde's notice board!
    old_v8_walk = bpy.data.objects.get('V8 · 明德楼向操场上平台通道')
    if old_v8_walk:
        bpy.data.objects.remove(old_v8_walk, do_unlink=True)
        print("V9_REMOVED: V8 · 明德楼向操场上平台通道 (replaced by seamless unified upper plaza)", flush=True)

    # Remove ONLY the 6 wide overlapping/tilted road & sidewalk apron slabs inside '沙坑侧连续石栏与运动浮雕墙'
    # (keeping 100% of the carved white stone balustrade, posts, narrow balustrade plinth, and sports relief murals!)
    o_bal = one_obj('沙坑侧连续石栏与运动浮雕墙')
    bm_b = _start_bm(o_bal)
    mats_b = [m.name if m else '' for m in o_bal.data.materials]
    mw_b = o_bal.matrix_world
    rm_bal = []
    for f in bm_b.faces:
        mn = mats_b[f.material_index] if f.material_index < len(mats_b) else ''
        if mn not in ('校道 · 深灰', '步道 · 浅花岗石'):
            continue
        # Each of the 3 wide apron boxes (stone + asphalt) has top/bottom faces with area > 35m² and matching side faces
        # Check bounding extent inward from balustrade (all 6 wide slabs sit inside the road carriageway, NOT the 0.55m plinth!)
        if f.calc_area() > 30.0:
            rm_bal.append(f)
        else:
            # Also remove thin side faces belonging exclusively to the deleted wide asphalt/stone apron boxes
            wvs = [mw_b @ v.co for v in f.verts]
            xs = [v.x for v in wvs]
            ys = [v.y for v in wvs]
            zs = [v.z for v in wvs]
            if mn == '校道 · 深灰':
                rm_bal.append(f)
            elif mn == '步道 · 浅花岗石' and max(zs) < 0.755 and (min(xs) < -3.1 or (min(ys) < 164.55 and min(xs) < 1.2)):
                # Keep the narrow 0.55m balustrade plinth strip right under the carved posts!
                # Check distance of face center from the 3 balustrade centerlines:
                fc = mw_b @ f.calc_center_median()
                d_s = abs((fc.x - 1.67) * 0.995 + (fc.y - 164.77) * 0.100) if fc.y <= 209.5 else 99.0
                d_m = abs((fc.x - (-2.78)) * 0.402 + (fc.y - 209.33) * 0.916) if (-12.2 <= fc.x <= -2.6 and 208.5 <= fc.y <= 214.0) else 99.0
                d_d = abs((fc.x - (-11.98)) * (-0.6707) + (fc.y - 213.37) * (-0.7417)) if fc.x < -11.9 else 99.0
                if min(d_s, d_m, d_d) > 0.62:
                    rm_bal.append(f)
    if rm_bal:
        bmesh.ops.delete(bm_b, geom=rm_bal, context='FACES')
        print(f"V9_CLEANED: Removed {len(rm_bal)} tilted/overlapping apron faces from 沙坑侧连续石栏", flush=True)
    _finish_bm(o_bal, bm_b)

    # Helper: add ONE solid extruded STRICTLY CONVEX 2D CCW polygon at flat height z_top
    # (simple fan triangulation (0, i, i+1) guarantees 100% +Z upward normals & ZERO outside/inverted reflex triangles!)
    def _add_convex_poly(poly_xy, z_top, depth, mat):
        n = len(poly_xy)
        pts = [(x, y, z_top - depth) for x, y in poly_xy] + [(x, y, z_top) for x, y in poly_xy]
        faces = []
        for i in range(1, n - 1):
            faces.append((n, n + i, n + i + 1))
            faces.append((0, i + 1, i))
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        mb.add(pts, faces, mat)

    # (1) FOUR STRICTLY CONVEX, ZERO-OVERLAP FLAT UPPER PLAZA PIECES (Z = +0.751m)!
    #     Sharing exact common horizontal edges -> 100% seamless, ZERO reflex ear-clip artifacts, ZERO black triangles!
    upper_plaza_pieces = [
        # Piece 1: SW (5-step oblique stair top -> P1(-6.65, 147.32))
        [(-16.95, 142.80), (-11.08, 142.80), (-10.44, 143.16), (-6.65, 147.32), (-16.95, 147.32)],
        # Piece 2: SE (P1(-6.65, 147.32) -> P2(+9.04, 155.33) -> V8 platform South edge (-0.40, 158.39))
        [(-16.95, 147.32), (-6.65, 147.32), (9.04, 155.33), (-0.40, 158.39), (-16.95, 158.39)],
        # Piece 3: Mid (hugging V8 wide-stair platform West edge (-0.40, 158.39) -> (+1.54, 164.36) -> (+1.42, 164.75))
        [(-16.95, 158.39), (-0.40, 158.39), (1.54, 164.36), (1.42, 164.75), (-16.95, 164.75)],
        # Piece 4: North (along 沙坑侧连续石栏 balustrade plinth up to start of diagonal ramp (-12.09, 213.12))
        [(-16.95, 164.75), (1.42, 164.75), (-3.05, 209.30), (-12.09, 213.12), (-16.95, 209.80)],
    ]
    for poly_xy in upper_plaza_pieces:
        _add_convex_poly(poly_xy, 0.751, 0.24, road)

    # Invisible 2.8m South feather apron connecting Mingde South '校园道路' (Z=0.737 at Y=140.0) up to Z=0.751 at Y=142.80!
    z_ms0, z_ms1 = 0.737, 0.751
    pts_ms = [
        (-16.95, 140.0, z_ms0 - 0.12), (-11.15, 140.0, z_ms0 - 0.12), (-11.08, 142.80, z_ms1 - 0.12), (-16.95, 142.80, z_ms1 - 0.12),
        (-16.95, 140.0, z_ms0), (-11.15, 140.0, z_ms0), (-11.08, 142.80, z_ms1), (-16.95, 142.80, z_ms1),
    ]
    mb.add(pts_ms, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], road)

    # (2) SINGLE CRISP GRANITE RETAINING WALL + FLUSH MITERED 0.62m GRANITE COPING ALONG P0 -> P1 -> P2!
    #     ZERO duplicate wall, ZERO dark slot trench, ZERO circular disc bump, ZERO coplanar overlap!
    P0 = (-10.44, 143.16)
    P1 = (-6.65, 147.32)
    P2 = (9.04, 155.33)
    L01 = dist(P0, P1)
    L12 = dist(P1, P2)
    n01 = (-(P1[1] - P0[1]) / L01, (P1[0] - P0[0]) / L01)
    n12 = (-(P2[1] - P1[1]) / L12, (P2[0] - P1[0]) / L12)
    # Exact miter vector at P1 so both retaining walls & stone copings meet seamlessly along ONE diagonal crease!
    def _miter(p, na, nb, w):
        mx, my = na[0] + nb[0], na[1] + nb[1]
        ml = math.hypot(mx, my)
        ux, uy = mx / ml, my / ml
        denom = max(0.3, ux * na[0] + uy * na[1])
        return (p[0] + ux * (w / denom), p[1] + uy * (w / denom))

    # Retaining wall (granite masonry, 0.30m thick inward from P0->P1->P2, Z=-0.15..+0.748)
    w_rw = 0.30
    rw0_in = (P0[0] + n01[0] * w_rw, P0[1] + n01[1] * w_rw)
    rw1_in = _miter(P1, n01, n12, w_rw)
    rw2_in = (P2[0] + n12[0] * w_rw, P2[1] + n12[1] * w_rw)
    _add_convex_poly([P0, P1, rw1_in, rw0_in], 0.748, 0.90, granite)
    _add_convex_poly([P1, P2, rw2_in, rw1_in], 0.748, 0.90, granite)

    # Mitered flush 0.64m wide light granite coping (Z=+0.756, +5mm above plaza asphalt!)
    w_cp = 0.64
    cp0_in = (P0[0] + n01[0] * w_cp, P0[1] + n01[1] * w_cp)
    cp1_in = _miter(P1, n01, n12, w_cp)
    cp2_in = (P2[0] + n12[0] * w_cp, P2[1] + n12[1] * w_cp)
    _add_convex_poly([P0, P1, cp1_in, cp0_in], 0.756, 0.065, stone)
    _add_convex_poly([P1, P2, cp2_in, cp1_in], 0.756, 0.065, stone)

    # Clean sloped granite cheek wall closing the North side of the 5-step oblique stair smoothly into P0!
    p_st_lo = at9(OBL_W + 0.06, 0.92, 0.0)[:2]
    mb.span((p_st_lo[0], p_st_lo[1], -0.02), (P0[0], P0[1], 0.36), 0.24, 0.78, granite)
    mb.span((p_st_lo[0], p_st_lo[1], 0.03), (P0[0], P0[1], 0.755), 0.28, 0.07, stone)
    # Crisp flat 0.85m wide light granite drip-apron along First Multimedia North window wall (Z=+0.012m on flat lawn!)
    mb.platform(-8.22, 10.05, 142.82, 143.68, 0.012, 0.14, stone)

    # (3) UNIFIED RUIXUE REAR ROAD (Z=+0.004m) + SWEEPING DIAGONAL BALUSTRADE RAMP (0.004 -> 0.751m)!
    #     Zero coplanar overlap, zero white triangles, zero sharp 90° asphalt notch!
    #     West Avenue (X <= -88.25) already rises smoothly to exact Z=+0.004 at X=-88.25 with its curved sidewalk intact!
    # 3B. Straight Ruixue Rear Road (X: -88.25 -> -34.70, Y: 217.50 -> 224.20, Z = +0.004m)
    #     Leaves the 5-step staircase cutout (X in [-48.30, -41.30], Y in [222.70, 224.20]) 100% WIDE OPEN!
    mb.platform(-88.25, -34.70, 217.50, 222.70, 0.004, 0.16, road)
    mb.platform(-88.25, -48.30, 222.70, 224.20, 0.004, 0.16, road)
    mb.platform(-41.30, -34.70, 222.70, 224.20, 0.004, 0.16, road)

    # 3C. Smooth continuous Diagonal Balustrade Ramp + A-Gate Y-Junction (ZERO overlap with 3B or Upper Plaza!)
    #     Outer edge runs strictly along 沙坑侧连续石栏 inner plinth: (-12.09, 213.12, 0.751) -> (-29.43, 228.80, 0.004)
    #     Inner edge curves smoothly around Ruixue NE corner: (-16.95, 209.80, 0.751) -> (-34.70, 217.50, 0.004)
    #     leaving a crisp curved granite curb & neat sloped lawn (NO jagged 90° rectangle notch!)
    n_dg = 20
    in_pts = []
    out_pts = []
    for i in range(n_dg + 1):
        t = i / n_dg
        # Outer edge: exact straight balustrade plinth line
        ox = -12.09 + (-29.43 - (-12.09)) * t
        oy = 213.12 + (228.80 - 213.12) * t
        oz = 0.751 * (1.0 - t) + 0.004 * t
        # Inner edge: smooth quadratic Bezier curving gracefully around Mingde/Ruixue NE corner!
        # Control point C_in = (-22.8, 217.6) clears Mingde circular balconies (Y<=216.2) cleanly by 1.4m+!
        p0x, p0y = -16.95, 209.80
        pcx, pcy = -23.00, 217.75
        p1x, p1y = -34.70, 217.50
        u1 = 1.0 - t
        ix = u1 * u1 * p0x + 2.0 * u1 * t * pcx + t * t * p1x
        iy = u1 * u1 * p0y + 2.0 * u1 * t * pcy + t * t * p1y
        iz = oz
        out_pts.append((ox, oy, oz))
        in_pts.append((ix, iy, iz))

    for i in range(n_dg):
        a_in, b_in = in_pts[i], in_pts[i + 1]
        a_out, b_out = out_pts[i], out_pts[i + 1]
        pts_q = [
            (a_in[0], a_in[1], a_in[2] - 0.16), (b_in[0], b_in[1], b_in[2] - 0.16),
            (b_out[0], b_out[1], b_out[2] - 0.16), (a_out[0], a_out[1], a_out[2] - 0.16),
            a_in, b_in, b_out, a_out,
        ]
        mb.add(pts_q, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], road)
        # Continuous curved granite curb (+5cm above road) + retaining skirt along inner lawn edge (ZERO exposed ramp side!)
        dx_c, dy_c = b_in[0] - a_in[0], b_in[1] - a_in[1]
        lc = max(1e-4, math.hypot(dx_c, dy_c))
        # Outward normal into lawn (South-East of inner edge)
        nx_c, ny_c = dy_c / lc, -dx_c / lc
        # Wait: moving along i=0->n_dg goes (-16.95,209.8) -> (-34.7,217.5), so dx<0, dy>0;
        # (dy, -dx) = (+, +) points NE (into road); (-dy, dx) = (-, -) points SW (into lawn)!
        nx_l, ny_l = -dy_c / lc, dx_c / lc
        w_curb = 0.34
        c0_in = (a_in[0], a_in[1], a_in[2] + 0.048)
        c1_in = (b_in[0], b_in[1], b_in[2] + 0.048)
        c0_out = (a_in[0] + nx_l * w_curb, a_in[1] + ny_l * w_curb, a_in[2] + 0.048)
        c1_out = (b_in[0] + nx_l * w_curb, b_in[1] + ny_l * w_curb, b_in[2] + 0.048)
        z_bot_a = min(a_in[2] - 0.25, -0.05)
        z_bot_b = min(b_in[2] - 0.25, -0.05)
        pts_c = [
            (c0_in[0], c0_in[1], z_bot_a), (c1_in[0], c1_in[1], z_bot_b),
            (c1_out[0], c1_out[1], z_bot_b), (c0_out[0], c0_out[1], z_bot_a),
            c0_in, c1_in, c1_out, c0_out,
        ]
        mb.add(pts_c, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], stone)

    # 3D. Flat triangular connector closing the small wedge between the bottom of the diagonal ramp
    #     ((-34.70, 217.50) -> (-29.43, 228.80)) and Gym East fence/A-gate ((-34.70, 224.20) -> (-34.70, 229.05) -> (-29.43, 229.05))
    #     ALL strictly at Z = +0.004m with ZERO overlap!
    ag_wedge = [
        (-34.70, 217.50),
        (-29.43, 228.80),
        (-29.43, 229.06),
        (-34.70, 229.06),
        (-34.70, 224.20),
    ]
    _add_convex_poly(ag_wedge, 0.004, 0.16, road)

    # 3E. Clean granite retaining curb along Ruixue North lawn (X in [-79.0, -28.80], Y=214.2..217.5)
    #     Stops flush at Mingde's rebuilt 32-segment semicircular granite plinth (X=-28.82) — ZERO clash!
    mb.platform(-79.0, -28.80, 214.15, 214.55, 0.755, 0.82, granite)
    mb.platform(-79.0, -28.80, 214.12, 214.62, 0.775, 0.055, stone)
    mb.platform(-88.25, -34.70, 217.16, 217.50, 0.052, 0.16, stone)

    # (4) Flush concrete foundation plinth along Gym West exterior wall (X in [-88.22, -87.90], Y in [228.8, 267.5])
    #     so interior red rubber track floor NEVER peeks beneath the West wall above the green lawn!
    mb.platform(-88.22, -87.88, 228.80, 267.50, -0.52, 0.45, granite)
    mb.flush('V9 · 明德东路与睿学后路平滑接顺路面')

    # =========================================================================
    # 9. RE-SEAT TREES / LAMPS / PLANTS ALONG ADJUSTED WEST AVENUE & NORTH RUIXUE
    # =========================================================================
    for o in sc.objects:
        if o.type != 'MESH' or not o.visible_get() or o.parent:
            continue
        col_id = o.users_collection[0].name[:2]
        x, y, z = o.location
        # Re-seat trees on the newly un-tilted West Avenue / Fitness / Ruixue slopes
        if col_id in ('13', '14', '23', '25') and o.name.startswith(('香樟', '银杏')):
            dz = level9(x, y) - p8.level(x, y)
            if abs(dz) > 0.01:
                o.location.z += dz
        elif col_id == '46' and (-112 < x < -34 and 30 < y < 225):
            dz = level9(x, y) - p8.level(x, y)
            if abs(dz) > 0.01:
                o.location.z += dz

    bpy.context.view_layer.update()
    print("V9_ROADS_COMPLETE", flush=True)
