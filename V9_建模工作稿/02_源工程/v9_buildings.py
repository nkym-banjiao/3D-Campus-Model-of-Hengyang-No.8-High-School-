"""V9 Final Building Story-Count Alignment & Mingde North Semicircular Terrace Rebuild.

1. Exact Campus Building Story-Count Audit & Corrections (all 11 buildings verified):
   - 6F: Boys' Dorm 1 (6F OK), Boys' Dorm 2 (6F OK), Girls' Dorm (6F OK),
         Sanying Building (三鹰楼: upgraded 5F -> 6F by exact middle-story insertion +3.69m!)
   - 4F: Lizhi Building (4F OK), Office Building (4F OK), Library (4F OK),
         Mingde Building (明德楼: 5F -> 4F), Duxing Building (笃行楼: 5F -> 4F),
         Ruixue Building (睿学楼: 5F -> 4F) — removing 1 middle story (-3.69m) while
         preserving top-floor stairwell guardrails, roof parapets, and seamless 3F->4F stairs!
   - 5F: Science / Technology Building (科技楼/科学馆: 5F OK)

2. Complete Architectural Rebuild of Mingde North Protruding Semicircular Terrace (明德楼北端半圆台):
   - Deletes all 16 broken overlapping pie-wedge spans & jagged segmented parapets (Y > 214.03)
     and trims the protruding rectangular V8 concrete plinth back to Mingde's real North wall (Y = 214.06).
   - Builds ONE seamless, high-precision 32-segment semicircular bay across all 4 floors + 4F roof:
     * Curved granite masonry plinth & water-table drip band under 1F (flush with Ruixue North curb)
     * 1F: Terrazzo floor + curved apricot-yellow dwarf wall (0.64m) + smoke-grey stone sill + curved
       dark-iron vertical picket railing matching Mingde's adjacent 1F West corridor to 1mm!
     * 2F–4F: Seamless terrazzo semicircular decks + white soffits + continuous 32-segment curved
       apricot-yellow parapets + overhanging smoke-grey granite copings + stainless top safety rails!
     * 4F Roof: Matching curved limestone eave, roof membrane, and curved parapet seamlessly tied
       into Mingde's 4F roof parapet!
"""
import math
from math import pi, sin, cos
import bpy
import bmesh
from mathutils import Vector as V
from v9_geom import MeshBuilder, get_mat, one_obj, remove_obj

STORY_H = 3.69
# Exact repeating cross-section cut planes in building local Z (loc.z = 0.75):
#   z_lo = 10.97m sits 3.3cm below 4F floor slab (11.003..11.265)
#   z_hi = 14.66m sits 3.3cm below 5F floor slab (14.693..14.955)
#   z_hi - z_lo == 3.690000m (identical cross-section face count across all 4 buildings!)
Z_CUT_LO = 10.97
Z_CUT_HI = 14.66


def _bisect_z(bm, z_plane):
    geom = [*bm.verts, *bm.edges, *bm.faces]
    bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        plane_co=V((0.0, 0.0, z_plane)),
        plane_no=V((0.0, 0.0, 1.0)),
        dist=1e-4,
    )


def _reduce_5f_to_4f(bldg_name, shell_prefix, light_x_range):
    """Surgically convert a 5-story teaching building (Mingde / Duxing / Ruixue) to 4 stories."""
    sc = bpy.context.scene

    # 1. Remove all 5F classroom child objects (501..506 wall, furniture, front/back doors)
    rm_rooms = [o for o in list(sc.objects) if o.name.startswith(f'{bldg_name} · 5')]
    for o in rm_rooms:
        remove_obj(o)

    # 2. Remove 5F stair/landing bounce lights above Z = 15.2 inside this building's X band
    rm_lights = 0
    if light_x_range is not None:
        lx0, lx1 = light_x_range
        for o in list(sc.objects):
            if o.type == 'LIGHT' and o.name.startswith('教学楼 ·'):
                loc = o.matrix_world.translation
                if lx0 <= loc.x <= lx1 and loc.z > 15.2:
                    remove_obj(o)
                    rm_lights += 1

    # 3. Bisect shell at Z_CUT_LO & Z_CUT_HI, delete middle slice (old 4F), drop old 5F+Roof by -3.69m!
    sh = one_obj(shell_prefix)
    if sh.data.users > 1:
        sh.data = sh.data.copy()
    bm = bmesh.new()
    bm.from_mesh(sh.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    _bisect_z(bm, Z_CUT_LO)
    _bisect_z(bm, Z_CUT_HI)
    bm.faces.ensure_lookup_table()

    # Delete strictly interior faces of the excised middle story (Z_CUT_LO < center.z < Z_CUT_HI)
    del_f = [f for f in bm.faces if Z_CUT_LO + 1e-3 < f.calc_center_median().z < Z_CUT_HI - 1e-3]
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context='FACES')

    # Also remove any orphaned loose verts/edges left strictly inside (Z_CUT_LO, Z_CUT_HI)
    bm.verts.ensure_lookup_table()
    loose_v = [v for v in bm.verts if not v.link_faces and Z_CUT_LO + 1e-3 < v.co.z < Z_CUT_HI - 1e-3]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context='VERTS')

    # Shift everything belonging to old 5F + Roof (verts linked ONLY to faces >= Z_CUT_HI - 1e-3) down by -STORY_H!
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    hi_verts = set()
    for f in bm.faces:
        if f.calc_center_median().z >= Z_CUT_HI - 1e-3:
            for v in f.verts:
                hi_verts.add(v)
    for v in hi_verts:
        v.co.z -= STORY_H

    # Cleanly weld seam vertices along Z_CUT_LO (0.8mm tolerance)
    seam_v = [v for v in bm.verts if abs(v.co.z - Z_CUT_LO) < 0.008]
    if seam_v:
        bmesh.ops.remove_doubles(bm, verts=seam_v, dist=0.0012)

    bm.normal_update()
    bm.to_mesh(sh.data)
    bm.free()
    sh.data.update()
    print(
        f"V9_FLOOR_4F: {bldg_name} converted 5F->4F (deleted {len(rm_rooms)} 5F room objs, "
        f"{rm_lights} lights, {len(del_f)} middle-slice faces; new maxZ={max((sh.matrix_world @ v.co).z for v in sh.data.vertices):.2f}m)",
        flush=True,
    )


def _expand_sanying_5f_to_6f():
    """Surgically upgrade Sanying Building (三鹰楼) from 5 stories to 6 stories (+3.69m)."""
    sc = bpy.context.scene
    sh = one_obj('三鹰楼 · 中央内廊双侧房间、幕墙与屋面')
    if sh.data.users > 1:
        sh.data = sh.data.copy()

    bm = bmesh.new()
    bm.from_mesh(sh.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 1. Bisect shell cleanly at Z_CUT_LO (10.97) and Z_CUT_HI (14.66)
    _bisect_z(bm, Z_CUT_LO)
    _bisect_z(bm, Z_CUT_HI)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # 2. Identify the repeating middle story faces (Z_CUT_LO .. Z_CUT_HI) and upper top-story+roof faces (>= Z_CUT_HI)
    mid_faces = [f for f in bm.faces if Z_CUT_LO + 1e-3 < f.calc_center_median().z < Z_CUT_HI - 1e-3]
    hi_faces = [f for f in bm.faces if f.calc_center_median().z >= Z_CUT_HI - 1e-3]

    # Split edges along Z_CUT_HI so shifting hi_faces upward +3.69m never stretches mid_faces!
    cut_edges = [
        e for e in bm.edges
        if all(abs(v.co.z - Z_CUT_HI) < 2e-3 for v in e.verts)
    ]
    if cut_edges:
        bmesh.ops.split_edges(bm, edges=cut_edges)

    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Re-gather exact sets after edge split
    mid_faces = [f for f in bm.faces if Z_CUT_LO + 1e-3 < f.calc_center_median().z < Z_CUT_HI - 1e-3]
    hi_verts = {v for f in bm.faces if f.calc_center_median().z >= Z_CUT_HI - 1e-3 for v in f.verts}

    # Shift old 5F + entire roof + penthouse UP by +STORY_H (+3.69m) -> becomes NEW 6F + 6F Roof!
    for v in hi_verts:
        v.co.z += STORY_H

    # Duplicate the repeating middle story (mid_faces) UP by +STORY_H (+3.69m) to fill NEW 5F (14.66 .. 18.35)!
    mid_edges = list({e for f in mid_faces for e in f.edges})
    mid_verts = list({v for f in mid_faces for v in f.verts})
    dup = bmesh.ops.duplicate(bm, geom=mid_verts + mid_edges + mid_faces)
    for g in dup['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z += STORY_H

    # Weld vertices cleanly along both seam planes (Z_CUT_HI and Z_CUT_HI + STORY_H)
    for zp in (Z_CUT_HI, Z_CUT_HI + STORY_H):
        sv = [v for v in bm.verts if abs(v.co.z - zp) < 0.008]
        if sv:
            bmesh.ops.remove_doubles(bm, verts=sv, dist=0.0012)

    bm.normal_update()
    bm.to_mesh(sh.data)
    bm.free()
    sh.data.update()

    # 3. Duplicate the 16 5F classroom child objects (501..504) upward +3.69m as 601..604!
    col = sh.users_collection[0] if sh.users_collection else sc.collection
    s5_objs = sorted([o for o in sc.objects if o.name.startswith('三鹰楼 · 5')], key=lambda o: o.name)
    created = 0
    for o in s5_objs:
        new_nm = o.name.replace('三鹰楼 · 5', '三鹰楼 · 6', 1)
        old = bpy.data.objects.get(new_nm)
        if old:
            remove_obj(old)
        no = bpy.data.objects.new(new_nm, o.data)
        col.objects.link(no)
        no.location = (o.location.x, o.location.y, o.location.z + STORY_H)
        no.rotation_euler = o.rotation_euler.copy()
        no.scale = o.scale.copy()
        created += 1

    print(
        f"V9_FLOOR_6F: 三鹰楼 upgraded 5F->6F (duplicated {len(mid_faces)} shell faces + {created} 6F room objs; "
        f"new maxZ={max((sh.matrix_world @ v.co).z for v in sh.data.vertices):.2f}m)",
        flush=True,
    )


def _rebuild_mingde_semicircular_terrace():
    """Delete Mingde's broken 16-box pie-wedge semicircle & oversized rectangular plinth, and build ONE
    clean, seamless 32-segment semicircular balcony stack across all 4 floors + 4F curved roof canopy!"""
    md = one_obj('明德楼 · 连廊、踏步与屋面')
    mw = md.matrix_world
    bm = bmesh.new()
    bm.from_mesh(md.data)
    bm.faces.ensure_lookup_table()

    # 1. Remove ALL broken old semicircular balcony faces strictly North of Mingde's flat wall (world Y > 214.03, world X < -23.5)
    del_semi = []
    for f in bm.faces:
        wc = mw @ f.calc_center_median()
        if wc.y > 214.03 and wc.x < -23.5:
            del_semi.append(f)
    if del_semi:
        bmesh.ops.delete(bm, geom=del_semi, context='FACES')
        bm.normal_update()
        bm.to_mesh(md.data)
        md.data.update()
    bm.free()
    print(f"V9_MINGDE_SEMI_CLEANED: removed {len(del_semi)} broken semicircle faces from 明德楼", flush=True)

    # 2. Trim the protruding rectangular grey concrete plinth in 'V8 · 教学区建筑勒脚与三岔口道路'
    #    back from Y = 216.20 to Mingde's real flat North wall Y = 214.04 so it no longer sticks out awkwardly!
    v8p = one_obj('V8 · 教学区建筑勒脚与三岔口道路')
    bm_p = bmesh.new()
    bm_p.from_mesh(v8p.data)
    trimmed_v = 0
    for v in bm_p.verts:
        if -29.30 <= v.co.x <= -16.85 and v.co.y > 214.04:
            v.co.y = 214.04
            trimmed_v += 1
    bm_p.normal_update()
    bm_p.to_mesh(v8p.data)
    bm_p.free()
    v8p.data.update()
    print(f"V9_MINGDE_PLINTH_TRIMMED: clamped {trimmed_v} protruding plinth verts back to Y=214.04", flush=True)

    # 3. Build ONE crisp, 100% seamless 32-segment architectural semicircular terrace stack on ALL 4 FLOORS + 4F ROOF!
    col_name = md.users_collection[0].name if md.users_collection else '09  教学区 | 教学楼群'
    mb = MeshBuilder(col_name)

    peach = get_mat('教学楼 · 杏黄')
    smoke = get_mat('楼梯 · 烟灰石')
    terrazzo = get_mat('水磨石面层')
    white2 = get_mat('外墙 · 暖灰白')
    granite = get_mat('挡墙 · 麻石')
    stone = get_mat('步道 · 浅花岗石')
    crem = get_mat('石灰石挂板')
    roof_m = get_mat('教学楼浅屋面')
    metal = get_mat('铁艺')
    steel = get_mat('不锈钢')

    # Exact semicircle alignment with Mingde Building West corridor (world X in [-28.80, -24.24], North wall Y = 214.00)
    CX = -26.52
    CY = 214.00
    N = 32  # smooth 32-segment semicircle (angle theta from 0 (+X East) -> pi (-X West), sin(theta) >= 0 -> +Y North!)
    R_OUT = 2.28
    R_IN = 2.06

    def _semi_disc(r, z_bot, z_top, mat_top, mat_side, mat_bot=None):
        """Build a solid, watertight N-segment semicircle prism protruding +Y from (CX, CY) with ZERO overlapping faces!"""
        if mat_bot is None:
            mat_bot = mat_side
        ring = [(CX + r * cos(pi * i / N), CY + r * sin(pi * i / N)) for i in range(N + 1)]
        # Top & bottom semicircular fans from center (CX, CY)
        c_top = (CX, CY, z_top)
        c_bot = (CX, CY, z_bot)
        for i in range(N):
            p0, p1 = ring[i], ring[i + 1]
            # Top triangle (CCW -> +Z)
            mb.add([c_top, (p0[0], p0[1], z_top), (p1[0], p1[1], z_top)], [(0, 1, 2)], mat_top)
            # Bottom triangle (CW -> -Z)
            mb.add([c_bot, (p1[0], p1[1], z_bot), (p0[0], p0[1], z_bot)], [(0, 1, 2)], mat_bot)
            # Curved outer side quad (outward radial normal)
            mb.add(
                [(p0[0], p0[1], z_bot), (p1[0], p1[1], z_bot), (p1[0], p1[1], z_top), (p0[0], p0[1], z_top)],
                [(0, 1, 2, 3)],
                mat_side,
            )
        # Flat back closing face along Y = CY
        mb.add(
            [(ring[N][0], ring[N][1], z_bot), (ring[0][0], ring[0][1], z_bot),
             (ring[0][0], ring[0][1], z_top), (ring[N][0], ring[N][1], z_top)],
            [(0, 1, 2, 3)],
            mat_side,
        )

    def _semi_ring(r_in, r_out, z_bot, z_top, mat):
        """Build a solid, watertight N-segment semicircular annular wall/coping protruding +Y (ZERO gaps/overlaps!)."""
        in_r = [(CX + r_in * cos(pi * i / N), CY + r_in * sin(pi * i / N)) for i in range(N + 1)]
        ou_r = [(CX + r_out * cos(pi * i / N), CY + r_out * sin(pi * i / N)) for i in range(N + 1)]
        for i in range(N):
            a0, a1 = in_r[i], in_r[i + 1]
            b0, b1 = ou_r[i], ou_r[i + 1]
            pts = [
                (a0[0], a0[1], z_bot), (b0[0], b0[1], z_bot), (b1[0], b1[1], z_bot), (a1[0], a1[1], z_bot),
                (a0[0], a0[1], z_top), (b0[0], b0[1], z_top), (b1[0], b1[1], z_top), (a1[0], a1[1], z_top),
            ]
            # Top, bottom, outer curve, inner curve (no internal radial partition walls -> 100% clean single ring!)
            faces = [(4, 5, 6, 7), (0, 3, 2, 1), (1, 2, 6, 5), (3, 0, 4, 7)]
            if i == 0:
                faces.append((0, 1, 5, 4))
            if i == N - 1:
                faces.append((2, 3, 7, 6))
            mb.add(pts, faces, mat)

    # A. Curved Granite Masonry Foundation Plinth under 1F (Z = -0.18 .. +0.76) + Water-Table Drip Stone (+0.76 .. +0.83)
    _semi_disc(R_OUT + 0.04, -0.18, 0.76, granite, granite, granite)
    _semi_disc(R_OUT + 0.07, 0.76, 0.825, stone, stone, stone)

    # B. All 4 Floors (1F..4F: zf = 0.75 + 0.195 + j * 3.69)
    for j in range(4):
        zf = 0.75 + 0.195 + j * STORY_H
        slab_bot = 0.825 if j == 0 else (zf - 0.24)
        # Solid seamless semicircular terrace deck: terrazzo walkable top + apricot-yellow edge + crisp white soffit!
        _semi_disc(R_OUT, slab_bot, zf, terrazzo, peach, white2)

        if j == 0:
            # 1F: Matches Mingde's exact 1F West corridor dwarf wall (Z=0.945..1.585) + smoke sill (1.585..1.658) + dark-iron picket railing (up to Z=2.648)!
            _semi_ring(R_IN, R_OUT, zf + 0.002, zf + 0.640, peach)
            _semi_ring(R_IN - 0.025, R_OUT + 0.025, zf + 0.640, zf + 0.713, smoke)
            r_rail = (R_IN + R_OUT) * 0.5
            z_r0 = zf + 0.713
            z_r1 = zf + 1.703  # exact 2.648m matching Mingde 1F iron railing!
            # Continuous curved bottom, middle & top iron rails
            for zr, rad_r in ((z_r0 + 0.10, 0.018), (z_r1 - 0.09, 0.018), (z_r1, 0.028)):
                pts_rail = [(CX + r_rail * cos(pi * i / N), CY + r_rail * sin(pi * i / N), zr) for i in range(N + 1)]
                mb.tube(pts_rail, rad_r, metal, 8)
            # Crisp dark-iron vertical pickets around the entire semicircle
            n_pick = 30
            for k in range(n_pick + 1):
                ang = pi * k / n_pick
                px, py = CX + r_rail * cos(ang), CY + r_rail * sin(ang)
                is_post = (k % 6 == 0)
                mb.rod((px, py, z_r0), (px, py, z_r1), 0.024 if is_post else 0.012, metal, 8)
        else:
            # 2F, 3F, 4F: Seamless 32-segment curved apricot-yellow solid parapet (0.94m) + smoke-grey granite coping + stainless top rail!
            _semi_ring(R_IN, R_OUT, zf + 0.002, zf + 0.940, peach)
            _semi_ring(R_IN - 0.030, R_OUT + 0.030, zf + 0.940, zf + 1.022, smoke)
            # Subtle decorative plaster molding band along underside rim of each floor slab
            _semi_ring(R_OUT - 0.02, R_OUT + 0.03, zf - 0.24, zf - 0.18, crem)
            # Sleek stainless safety handrail 14cm above coping (Z = zf + 1.16m)
            r_rail = (R_IN + R_OUT) * 0.5
            pts_sr = [(CX + r_rail * cos(pi * i / N), CY + r_rail * sin(pi * i / N), zf + 1.16) for i in range(N + 1)]
            mb.tube(pts_sr, 0.020, steel, 8)
            for k in range(0, 19, 3):
                ang = pi * k / 18.0
                px, py = CX + r_rail * cos(ang), CY + r_rail * sin(ang)
                mb.rod((px, py, zf + 1.02), (px, py, zf + 1.16), 0.015, steel, 8)

    # C. Matching 4F Semicircular Roof Canopy, Limestone Cornice & Curved Parapet (H_4F = 0.75 + 4 * 3.69 = 15.51m!)
    z_roof_base = 0.75 + 4.0 * STORY_H  # 15.510
    _semi_disc(R_OUT + 0.09, z_roof_base - 0.07, z_roof_base + 0.20, crem, crem, white2)
    _semi_disc(R_OUT - 0.06, z_roof_base + 0.20, z_roof_base + 0.25, roof_m, roof_m, roof_m)
    _semi_ring(R_IN + 0.02, R_OUT + 0.02, z_roof_base + 0.20, z_roof_base + 0.42, peach)
    _semi_ring(R_IN - 0.01, R_OUT + 0.05, z_roof_base + 0.42, z_roof_base + 0.47, smoke)

    # D. Clean vertical end-pilasters tying both ends of the curved semicircle flush into Mingde's flat North facade (Y=214.00)
    for sx in (-1.0, 1.0):
        px = CX + sx * (R_OUT - 0.11)
        mb.box(px, CY - 0.04, (0.825 + z_roof_base + 0.42) * 0.5, 0.24, 0.24, z_roof_base + 0.42 - 0.825, crem)

    mb.flush('V9 · 明德楼北端半圆阳台')
    print("V9_MINGDE_SEMICIRCLE_REBUILT: 32-seg seamless 4F curved terraces + 1F granite plinth & railing + 4F curved roof!", flush=True)


def apply_v9_floor_counts_and_mingde_semicircle():
    """Run all V9 building story-count corrections (明德/笃行/睿学 -> 4F, 三鹰 -> 6F) + Mingde semicircle rebuild."""
    # 1. Convert 明德楼, 笃行楼, 睿学楼 from 5F -> 4F
    _reduce_5f_to_4f('明德楼', '明德楼 · 连廊、踏步与屋面', (-30.0, -16.0))
    _reduce_5f_to_4f('笃行楼', '笃行楼 · 连廊、踏步与屋面', (-78.0, -64.0))
    _reduce_5f_to_4f('睿学楼', '睿学楼 · 连廊、踏步与屋面', None)

    # 2. Upgrade 三鹰楼 from 5F -> 6F
    _expand_sanying_5f_to_6f()

    # 3. Rebuild 明德楼 protruding semicircular balcony cleanly for all 4 floors + 4F roof!
    _rebuild_mingde_semicircular_terrace()

    bpy.context.view_layer.update()
    print("V9_BUILDINGS_COMPLETE", flush=True)
