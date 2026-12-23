"""Items 6 & 7 for HY8 V9:
  - Item 6: Rebuild Boys' Dormitory 2 (男生宿舍二号楼) so staircases exist ONLY at the two ends
            (no middle staircase/entrance), and its SOLE exterior entrance sits at the SW corner
            closest to relocated Gate 4 (Y = 56.0). Keep 2F-6F open exterior corridors with
            exposed maroon doors & 1F enclosed with white-tiled dwarf wall + black iron pickets.
  - Item 7: Add detailed bevelled face-recognition turnstile machines (刷脸机) at the entrances
            of ALL THREE dormitories (男生宿舍一号楼, 男生宿舍二号楼, 女生宿舍).
"""
from math import pi, sin, cos, radians
import bpy
from mathutils import Vector as V
from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj, add_face_scanners, lin, SIDES


def _dorm_announce(mb, x, y, z, w, h, dormwhite, crem, grille, metal, papers):
    """Compact glass-fronted dormitory notice board mounted on 1F facade."""
    mb.box(x, y, z, w, 0.08, h, grille)
    mb.box(x, y - 0.025, z, w - 0.12, 0.05, h - 0.12, dormwhite)
    for k in range(5):
        px = x + (k - 2) * (w - 0.36) / 4.5
        mb.box(px, y - 0.055, z + (0.14 if k % 2 == 0 else -0.14), 0.36, 0.015, 0.48, papers[k % len(papers)])
    mb.box(x, y - 0.04, z + h * 0.5 + 0.04, w + 0.14, 0.22, 0.06, metal)


def _add_dorm_stairwell(mb, u_c, floors, slope, front, dormwhite, crem, tileslab, stone2, silver, porcelain, glass3, grille, lightpanel, white2):
    """Build a complete 1F-6F enclosed double-flight staircase bay centered at local X = u_c (width 5.40m).

    Matches dorm4.py exact stairwell cross-section (core half-width = 2.623m) with zero floating steps.
    """
    for j in range(floors):
        h = 0.157 + j * slope
        # Side stairwell partition walls separating stairwell from adjacent room bays
        for s in SIDES:
            mb.box(u_c + s * 2.58, 1.468, h + 1.548, 0.184, 8.613, 3.106, porcelain)
            mb.box(u_c + s * 2.46, -3.26, h + 1.714, 0.194, 0.395, 3.069, dormwhite)
        # Floor landings on j >= 1 (front corridor landing extends seamlessly to v=-2.02 meeting Flight 2 top step!)
        if j > 0:
            mb.box(u_c, -4.29, h - 0.111, 5.40, 4.54, 0.219, tileslab)
            mb.box(u_c, 5.867, h - 0.111, 5.40, 1.231, 0.219, tileslab)
        # Double-flight 20-step staircase climbing from floor j to j+1
        if j < floors - 1:
            for s in SIDES:
                for k in range(10):
                    lev = (k + 1 if s < 0 else k + 11) * slope / 20.0
                    yy = -0.485 - (k - 4.5) * 0.31 * s
                    mb.box(u_c + s * 1.227, yy, h + lev - 0.081, 2.264, 0.315, 0.164, stone2)
                    mb.disc(u_c + s * 0.143, yy, h + lev - 0.04, 0.022, 0.962, silver, 8)
                for zoff in (0.222, 0.925):
                    mb.rod(
                        (u_c + s * 0.143, -2.027, h + zoff + (slope if s > 0 else 0.0)),
                        (u_c + s * 0.143, 1.076, h + zoff + slope * 0.5),
                        0.048 if zoff > 0.5 else 0.023,
                        silver,
                        10,
                    )
            # Half-landing slab at rear of stairwell
            mb.box(u_c, 3.084, h + slope * 0.5 - 0.101, 4.956, 4.103, 0.202, tileslab)
            # Continuous sloped soffit backing under both flights for solid visual underside
            for s in SIDES:
                mb.span(
                    (u_c + s * 1.227, -2.03, h + (slope if s > 0 else 0.0) - 0.18),
                    (u_c + s * 1.227, 1.08, h + slope * 0.5 - 0.18),
                    2.24,
                    0.18,
                    white2,
                )
        else:
            # Top floor safety guardrail across the open stair shaft so nobody can step down the void
            for kx in range(17):
                gx = u_c - 2.35 + kx * 4.70 / 16.0
                mb.rod((gx, -2.68, h), (gx, -2.68, h + 1.04), 0.018 if kx % 4 else 0.030, silver, 8)
            mb.rod((u_c - 2.40, -2.68, h + 1.04), (u_c + 2.40, -2.68, h + 1.04), 0.042, silver, 10)
            mb.rod((u_c - 2.40, -2.68, h + 0.52), (u_c + 2.40, -2.68, h + 0.52), 0.020, silver, 8)

        # Rear stairwell tall daylight glazing
        p = len(mb.verts)
        mb.glazing(0.0, 0.0, 1.744, 5.127, 2.988, 6, glass3, grille)
        mb.transform(p, u_c, 5.228, 180.0, h)
        # Front corridor parapet on upper floors (j >= 1)
        if j > 0:
            mb.box(u_c, front + 0.144, h + 0.471, 5.40, 0.194, 0.942, dormwhite)
            mb.box(u_c, front + 0.142, h + 0.972, 5.44, 0.262, 0.094, crem)
            mb.box(u_c, front + 0.142, h + 1.068, 5.40, 0.043, 0.041, silver)
            for w0 in (-1.8, 0.0, 1.8):
                mb.box(u_c + w0, front + 0.142, h + 1.016, 0.035, 0.035, 0.118, silver)
        # Corridor ceiling light panel
        mb.box(u_c, -4.74, h + 3.002, 1.24, 0.201, 0.056, lightpanel)


def apply_items6_7_dorms():
    """Rebuild Boys' Dorm 2 (Item 6) and install face-recognition scanners at all 3 dorms (Item 7)."""
    sc = bpy.context.scene
    col_dorm = '11  生活区 | 学生宿舍与配套'
    col_v9 = '51  V9 | 宿舍改造与刷脸机'

    # =========================================================================
    # ITEM 6: REBUILD BOYS' DORMITORY 2 (男生宿舍二号楼)
    #   - Staircases ONLY at the two ends (North end & South end); NO middle stairs!
    #   - SOLE exterior entrance at the SW corner closest to relocated Gate 4 (Y = 56.0)!
    #   - 17 continuous open-corridor room bays in the middle (1F enclosed by white-tile
    #     dwarf wall + black iron picket railing; 2F-6F open corridors exposing maroon doors)
    # =========================================================================
    old_d2 = one_obj('男生宿舍二号楼')

    # Preserve V8.2's bevelled child room & bunk-bed meshes before removing old Dorm 2!
    mesh_closed = bpy.data.meshes.get('外廊寝室 · 门关闭、花格窗与布帘')
    mesh_open = bpy.data.meshes.get('外廊寝室 · 门开启、花格窗与布帘')
    mesh_bunk = bpy.data.meshes.get('宿舍内装 · 男二 · 绿钢床及木柜')
    assert mesh_closed and mesh_open and mesh_bunk, "Missing V8.2 Dorm 2 child meshes!"

    # Unlink & remove old Dorm 2 children (keeping the 3 shared mesh datablocks alive via fake user temporarily)
    for m in (mesh_closed, mesh_open, mesh_bunk):
        m.use_fake_user = True
    for ch in list(old_d2.children):
        bpy.data.objects.remove(ch, do_unlink=True)
    remove_obj(old_d2)

    # Materials from V8.2 palette
    tileslab = get_mat('水磨石面层')
    dormwhite = get_mat('公寓 · 白瓷砖')
    crem = get_mat('石灰石挂板')
    stone2 = get_mat('楼梯 · 烟灰石')
    metal = get_mat('铁艺')
    silver = get_mat('不锈钢')
    glint = get_mat('不锈钢亮边')
    grille = get_mat('灰银百叶')
    porcelain = get_mat('教室墙面 · 粉白')
    white2 = get_mat('外墙 · 暖灰白')
    glass3 = get_mat('平板玻璃 · 透光')
    gdoor2 = get_mat('门楣 · 反光玻璃')
    wainscot = get_mat('花岗岩墙裙')
    lightpanel = get_mat('灯光 · 日光灯', 'FFFFF2', 0.2, 0.0, 2.8)
    gold = get_mat('校名 · 金箔')
    roofm = get_mat('卷材屋面')
    stone = get_mat('步道 · 浅花岗石')
    papers = [
        get_mat('书册 · AE5247', 'AE5247'),
        get_mat('书册 · DDBF73', 'DDBF73'),
        get_mat('书册 · 4F858C', '4F858C'),
        get_mat('书册 · 4889BF', '4889BF'),
        get_mat('书册 · 619872', '619872'),
        get_mat('书册 · EEEDE6', 'EEEDE6'),
    ]

    # Exact V9 Boys' Dorm 2 layout:
    #   World placement: loc = (51.0, 96.475, 0.0), rotZ = -90°
    #   world_x = 51.0 + v   (West front = 44.43, East rear = 57.34)
    #   world_y = 96.475 - u (South end u=+38.975 -> Y=57.50 right next to Gate 4;
    #                         North end u=-38.975 -> Y=135.45 right at Stadium Arch Bridge!)
    floors = 6
    slope = 3.285
    H_tot = slope * floors  # 19.71m
    stair_w = 5.40
    n_bays = 17
    pitch = 3.950
    mid_half = n_bays * pitch * 0.5  # 33.575m
    half = mid_half + stair_w        # 38.975m (total length = 77.95m)
    u_north_st = -(mid_half + stair_w * 0.5)  # -36.275 (Y = 132.75)
    u_south_st = +(mid_half + stair_w * 0.5)  # +36.275 (Y = 60.20 -> SOLE Gate-4 corner entrance!)
    front = -6.571

    mb = MeshBuilder(col_dorm)
    saved_rooms = []

    # 1. Floor slabs & exterior end gables + 17 continuous middle room bays
    for j in range(floors):
        h = 0.157 + j * slope
        # Floor slab across entire middle 17-bay span (plus continuous 1F ground slab under both end stairwells)
        if j == 0:
            mb.box(0.0, -0.061, h - 0.102, half * 2.0, 13.062, 0.201, tileslab)
        else:
            mb.box(0.0, -0.061, h - 0.111, mid_half * 2.0, 13.060, 0.219, tileslab)
            # Continuous front fascia band across full length
            mb.box(0.0, front + 0.139, h - 0.099, half * 2.0, 0.268, 0.217, dormwhite)

        # North & South end gable walls (with stairwell windows & subtle horizontal trim)
        for s in SIDES:
            mb.box(s * (half - 0.056), -0.077, h + 1.536, 0.133, 12.993, 3.073, dormwhite)
            for wy in (-4.416, -0.307, 3.638):
                p = len(mb.verts)
                mb.glazing(0.0, 0.0, 1.825, 1.318, 1.616, 2, gdoor2)
                mb.transform(p, half * s, wy, 90.0 * s, h)

        # 17 continuous middle room bays (ZERO middle staircase!)
        for i in range(n_bays):
            u = -mid_half + (i + 0.5) * pitch
            opened = ((i + j) % 4 == 1)
            saved_rooms.append((u, h, opened))

            # Structural columns on West corridor & East rear balcony
            for v in (front + 0.148, 6.341):
                mb.box(-mid_half + i * pitch, v, h + 1.530, 0.226, 0.269, 3.071, dormwhite)
            if i == n_bays - 1:
                for v in (front + 0.148, 6.341):
                    mb.box(mid_half, v, h + 1.530, 0.226, 0.269, 3.071, dormwhite)

            # Rear balcony parapet + drying pole + clothes + AC units (all floors 1F-6F)
            mb.box(u, 6.341, h + 0.482, pitch, 0.172, 0.954, dormwhite)
            mb.box(u, 6.341, h + 0.977, pitch, 0.233, 0.084, crem)
            mb.box(u, 6.341, h + 1.068, pitch, 0.043, 0.041, silver)
            for w0 in (-1.411, 0.0, 1.411):
                mb.box(u + w0, 6.341, h + 1.016, 0.035, 0.035, 0.118, silver)
            mb.box(u, 6.22, h + 2.61, pitch, 0.043, 0.042, silver)
            if (i + j) % 3:
                for side_l in SIDES:
                    vl = u + side_l * 0.42
                    mb.tube(
                        [(vl - 0.20, 6.22, h + 2.386), (vl, 6.22, h + 2.597), (vl + 0.20, 6.22, h + 2.386), (vl - 0.20, 6.22, h + 2.386)],
                        0.012,
                        metal,
                        5,
                    )
                    mb.box(vl, 6.221, h + 2.033, 0.464, 0.054, 0.734, papers[(i + j + side_l) % len(papers)])
            if i % 2 == 0:
                p = len(mb.verts)
                mb.acunit(0.0, 0.0, 0.0)
                mb.transform(p, u, 6.594, 180.0, h + 0.534)

            # West front corridor enclosure:
            #   - 1F (j == 0): White-tiled dwarf wall + stone coping + black wrought-iron vertical picket railing!
            #   - 2F-6F (j >= 1): Open exterior gallery parapet + coping + stainless handrail (exposing maroon dorm doors!)
            if j == 0:
                mb.box(u, front + 0.148, h + 0.34, pitch, 0.22, 0.68, dormwhite)
                mb.box(u, front + 0.148, h + 0.695, pitch, 0.26, 0.07, stone2)
                # Black wrought-iron fence rails + vertical pickets from Z=0.73 up to 1.75 (matching V8.2 Z[0.91, 1.90])
                mb.box(u, front + 0.148, h + 0.80, pitch - 0.12, 0.04, 0.04, metal)
                mb.box(u, front + 0.148, h + 1.72, pitch - 0.12, 0.045, 0.045, metal)
                n_pk = 22
                for k in range(n_pk):
                    px = u - (pitch - 0.24) * 0.5 + (pitch - 0.24) * k / (n_pk - 1)
                    mb.box(px, front + 0.148, h + 1.26, 0.024, 0.028, 0.94, metal)
            else:
                mb.box(u, front + 0.148, h + 0.482, pitch, 0.172, 0.954, dormwhite)
                mb.box(u, front + 0.148, h + 0.977, pitch, 0.233, 0.084, crem)
                mb.box(u, front + 0.148, h + 1.068, pitch, 0.043, 0.041, silver)
                for w0 in (-1.411, 0.0, 1.411):
                    mb.box(u + w0, front + 0.148, h + 1.016, 0.035, 0.035, 0.118, silver)

            # Exterior corridor soffit light panel
            mb.box(u, -4.468, h + 3.015, 1.221, 0.183, 0.059, lightpanel)
            if j > 0 and i % 3 == 0:
                mb.disc(-mid_half + i * pitch - 0.17, front - 0.024, h, 0.069, slope, grille, 8)

    # 2. Build the TWO end staircases (North end & South end — ZERO middle staircase!)
    _add_dorm_stairwell(mb, u_north_st, floors, slope, front, dormwhite, crem, tileslab, stone2, silver, porcelain, glass3, grille, lightpanel, white2)
    _add_dorm_stairwell(mb, u_south_st, floors, slope, front, dormwhite, crem, tileslab, stone2, silver, porcelain, glass3, grille, lightpanel, white2)

    # 3. 1F Front of NORTH-END Stairwell (u_north_st): ENCLOSED with dwarf wall + iron picket railing (NO door!)
    h0 = 0.157
    mb.box(u_north_st, front + 0.148, h0 + 0.34, stair_w, 0.22, 0.68, dormwhite)
    mb.box(u_north_st, front + 0.148, h0 + 0.695, stair_w, 0.26, 0.07, stone2)
    mb.box(u_north_st, front + 0.148, h0 + 0.80, stair_w - 0.18, 0.04, 0.04, metal)
    mb.box(u_north_st, front + 0.148, h0 + 1.72, stair_w - 0.18, 0.045, 0.045, metal)
    for k in range(30):
        px = u_north_st - (stair_w - 0.26) * 0.5 + (stair_w - 0.26) * k / 29.0
        mb.box(px, front + 0.148, h0 + 1.26, 0.024, 0.028, 0.94, metal)
    mb.box(u_north_st - stair_w * 0.5 + 0.12, front + 0.148, h0 + 1.53, 0.24, 0.27, 3.07, dormwhite)

    # 4. 1F Front of SOUTH-END Stairwell (u_south_st = +36.275, world Y = 60.20):
    #    THE SOLE EXTERIOR ENTRANCE OF BOYS' DORM 2 (right at the corner closest to Gate 4!)
    for s in SIDES:
        mb.box(u_south_st + s * 2.467, front + 0.284, 1.671, 0.488, 0.659, 3.226, dormwhite)
        mb.box(u_south_st + s * 2.473, front - 0.08, 0.569, 0.517, 0.102, 1.138, wainscot)
        # Retracted open stainless accordion security gate stacked neatly against both jamb piers
        for i in range(7):
            x0 = u_south_st + s * (2.164 - 0.067 * i)
            mb.box(x0, front + 0.26, 1.426, 0.026, 0.186, 2.515, silver)
            for k in range(4):
                mb.rod((x0, front + 0.136, 0.252 + 0.567 * k), (x0 - s * 0.272, front + 0.353, 0.813 + 0.567 * k), 0.014, grille, 6)
    mb.grille_top(u_south_st, front + 0.218, 2.972, 4.471, 0.707)
    # Exterior entrance granite steps + wide welcoming forecourt landing pad for outdoor face scanners
    for k in range(2):
        mb.box(u_south_st, front - 0.189 - 0.336 * k, 0.104 - 0.084 * k, 5.02, 0.35, 0.11, stone2)
    mb.box(u_south_st, front - 1.95, 0.012, 6.40, 3.10, 0.06, stone)
    # Cantilevered glass-and-steel entrance canopy over the sole Gate-4 corner doorway
    for uu in lin(u_south_st - 2.65, u_south_st + 2.65, 5):
        mb.rod((uu, front - 0.003, 3.292), (uu, front - 1.628, 3.041), 0.035, grille)
    mb.span((u_south_st, front, 3.346), (u_south_st, front - 1.694, 3.086), 5.60, 0.066, glass3)
    # Golden 3D "男生公寓" lettering centered above the sole entrance
    for i, ch in enumerate('男生公寓'):
        mb.lettering(ch, u_south_st + (i - 1.5) * 1.18, front - 0.017, 3.917, 0.58, gold)
    # Notice board mounted immediately North of the sole entrance on 1F
    _dorm_announce(mb, u_south_st - 4.70, front + 0.04, 1.56, 2.65, 1.42, dormwhite, crem, grille, metal, papers)

    # 5. Roof slab, parapet walls, and 3 stainless solar water tanks
    mb.box(0.0, 0.0, H_tot + 0.024, 2.0 * half + 0.341, 13.395, 0.227, dormwhite)
    mb.box(0.0, 0.0, H_tot + 0.165, half * 2.0, 13.086, 0.053, roofm)
    mb.rect(0.0, 0.0, half * 2.0 + 0.147, 13.191, 0.193, 0.95, dormwhite, z0=H_tot + 0.10)
    for s in (-1, 0, 1):
        tx = s * half * 0.65
        for r, h_off, d in ((1.251, 0.20, 0.198), (1.160, 0.396, 2.041), (1.189, 2.451, 0.085), (0.34, 2.541, 0.126)):
            mb.disc(tx, 1.0, H_tot + h_off, r, d, silver, 24)
        mb.tube([(tx, 1.0, H_tot + 2.671), (tx + 1.46, 1.0, H_tot + 2.671), (tx + 1.46, 1.0, H_tot + 0.328), (tx + 1.46, 5.0, H_tot + 0.328)], 0.044, grille)
    mb.box(0.0, 5.0, H_tot + 0.321, half * 1.71, 0.098, 0.112, silver)

    d2_root = mb.flush('男生宿舍二号楼 · 外廊露门、两侧楼梯与唯一角门', loc=(51.0, 96.475, 0.0), rot_deg=-90.0)
    d2_root['V9改造'] = '仅南北两端设双跑楼梯，中部无楼梯；唯一入口设于靠四号门西南角，门口配刷脸机。'

    # Re-instantiate the 102 rooms (17 bays x 6 floors) reusing V8.2's bevelled room & interior meshes!
    col_d = bpy.data.collections.get(col_dorm)
    sx = pitch / 3.817
    for idx, (u, h, opened) in enumerate(saved_rooms):
        for me in (mesh_open if opened else mesh_closed, mesh_bunk):
            ob = bpy.data.objects.new(f'男生宿舍二号楼 · {me.name}', me)
            col_d.objects.link(ob)
            ob.parent = d2_root
            ob.location = (u, 0.0, h)
            ob.scale = (sx, 1.0, 1.0)
    for m in (mesh_closed, mesh_open, mesh_bunk):
        m.use_fake_user = False

    # Update Collection 17 map label for Boys' Dorm 2
    for o in sc.objects:
        if '男生宿舍 2' in o.name and o.users_collection and o.users_collection[0].name.startswith('17 '):
            o.location.y += 6.475

    # Cleanly dress the vacated South ground (Y in [43.0, 57.5], X in [43.1, 58.6]) outside relocated Gate 4
    # with lush campus lawn & a brick-and-iron East boundary fence continuing South from Gate 4's East pier!
    mb_v9 = MeshBuilder(col_v9)
    grass = get_mat('绿地')
    seaTile = get_mat('服务楼 · 浅粉方砖')
    granite = get_mat('挡墙 · 麻石')
    # Lawn + perimeter stone curb
    mb_v9.platform(43.25, 58.60, 42.50, 57.55, 0.018, 0.08, grass)
    mb_v9.platform(43.10, 43.30, 42.50, 56.00, 0.08, 0.16, granite)
    # Brick-base + black wrought-iron fence continuing South from Gate 4 East wall (X=43.20, Y in [43.0, 56.0])
    # so the parked bikes along X in [41.3, 43.1], Y in [45.1, 52.2] lean cleanly beside the school fence!
    mb_v9.box(43.20, 49.50, 0.48, 0.28, 13.00, 0.96, seaTile)
    mb_v9.box(43.20, 49.50, 0.99, 0.34, 13.06, 0.07, crem)
    for py in lin(43.2, 55.8, 5):
        mb_v9.box(43.20, py, 1.25, 0.36, 0.36, 2.50, seaTile)
        mb_v9.box(43.20, py, 2.54, 0.44, 0.44, 0.09, crem)
    for hz in (1.12, 2.34):
        mb_v9.box(43.20, 49.50, hz, 0.045, 12.60, 0.045, metal)
    for ky in lin(43.4, 55.6, 76):
        mb_v9.box(43.20, ky, 1.73, 0.025, 0.025, 1.24, metal)
    mb_v9.flush('V9 · 四号门外东侧围墙与绿化收边', bevel=0.002)

    print(f"V9_ITEM6_DORM2_REBUILT: bays={n_bays}, rooms={len(saved_rooms)}, Y=[57.50, 135.45], sole_entry=(44.43, 60.20)", flush=True)

    # =========================================================================
    # ITEM 7: INSTALL FACE-RECOGNITION TURNSTILE MACHINES (刷脸机) OUTSIDE ON
    #   THE OPEN FORECOURT PLAZA IN FRONT OF ALL 3 DORMITORIES (宿舍楼下门前空地上)!
    #   Each entrance gets 3 stainless-steel turnstile pedestals (= 2 wide 1.04m walkable lanes)
    #   sitting cleanly on the open paved forecourt in front of the doorway, facing approaching students!
    # =========================================================================
    # 1. Boys' Dorm 1 (男生宿舍一号楼): doorway at X=6.43, steps end X=5.75, open forecourt plaza West -> place at X=4.55, Y=56.00!
    mb_v9.platform(3.20, 6.20, 52.80, 59.20, 0.015, 0.06, stone)
    add_face_scanners(mb_v9, 4.55, 56.00, 0.015, ang_deg=-90.0, count=3, spacing=1.28, flap_open=True)
    ob_s1 = mb_v9.flush('V9 · 男生宿舍一号楼 · 门口刷脸机', bevel=0.002)

    # 2. Boys' Dorm 2 (男生宿舍二号楼): SOLE corner entrance at X=44.43, Y=60.20, steps end X=43.75 -> place outside on forecourt at X=42.35, Y=60.20!
    add_face_scanners(mb_v9, 42.35, 60.20, 0.015, ang_deg=-90.0, count=3, spacing=1.28, flap_open=True)
    ob_s2 = mb_v9.flush('V9 · 男生宿舍二号楼 · 门口刷脸机', bevel=0.002)

    # 3. Girls' Dorm (女生宿舍): doorway at X=-112.43, Y=166.00, Z=0.750, flat forecourt plaza X in [-112.4, -110.5] -> place outside on forecourt at X=-111.15, Y=166.00!
    add_face_scanners(mb_v9, -111.15, 166.00, 0.750, ang_deg=+90.0, count=3, spacing=1.28, flap_open=True)
    ob_s3 = mb_v9.flush('V9 · 女生宿舍 · 门口刷脸机', bevel=0.002)

    bpy.context.view_layer.update()
    print("V9_ITEM7_FACE_SCANNERS_INSTALLED:", ob_s1.name, ob_s2.name, ob_s3.name, flush=True)
