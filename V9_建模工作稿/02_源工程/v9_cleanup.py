"""V9 Campus-Wide Cleanup Module:
  1. Remove center/middle handrails on all big staircases (现实里都没有中间扶手):
     - Canteen bottom wide stair (handled in v9_canteen.py)
     - Shop-front wide steps (小卖部前马路 · 下行宽阶)
     - Office Building main entrance steps (办公楼 · 中央门厅)
     - Mingde->Confucius wide stone stair (V8 · 明德楼宽阶上平台)
  2. Relocate or remove ALL trees, shrubs, ferns, grasses, and cycads standing directly on
     paved asphalt roads, walkways, ramps, stadium track, or dorm face-scanner forecourts!
  3. Clean up orphan white tree-trunk stubs by Gate 4 and messy/duplicate/cutting road markings!
"""
import math
import bpy
import bmesh
from mathutils import Vector as V
from v9_geom import one_obj, remove_obj
from v9_roads import grade9


def _delete_faces_by_pred(ob, pred):
    if ob is None or ob.type != 'MESH':
        return 0
    me = ob.data
    mats = [m.name if m else '' for m in me.materials]
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    mw = ob.matrix_world
    del_f = []
    for f in bm.faces:
        mn = mats[f.material_index] if f.material_index < len(mats) else ''
        wc = mw @ f.calc_center_median()
        if pred(f, wc, mn):
            del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context='FACES')
        bm.normal_update()
        bm.to_mesh(me)
        me.update()
    bm.free()
    return len(del_f)


def remove_middle_handrails():
    """Remove middle/center divider handrails from campus wide staircases (keeping outer edge rails)."""
    removed_total = 0

    # 1. Shop-front wide steps ('小卖部前马路 · 下行宽阶、石栏及花园横路'):
    #    Stair spans Y in [7.2, 14.8], X in [9.5, 19.7]; outer rails sit at Y < 8.1 and Y > 13.8!
    #    Delete any interior stainless handrail sitting in Y in [8.3, 13.6], X in [9.4, 19.8]!
    ob_shop = bpy.data.objects.get('小卖部前马路 · 下行宽阶、石栏及花园横路')
    n1 = _delete_faces_by_pred(
        ob_shop,
        lambda f, wc, mn: '不锈钢' in mn and 9.4 <= wc.x <= 19.8 and 8.35 <= wc.y <= 13.65,
    )
    removed_total += n1

    # 2. Office Building front steps ('办公楼 · 中央门厅及双侧外廊'):
    #    Steps sit in X in [-27.6, -24.2], Y in [100.8, 107.7]; outer rails sit at Y <= 101.4 and Y >= 107.1!
    #    Delete any center stainless step rail sitting in Y in [101.8, 106.7], X in [-27.6, -24.2], Z < 2.4!
    ob_off = bpy.data.objects.get('办公楼 · 中央门厅及双侧外廊')
    n2 = _delete_faces_by_pred(
        ob_off,
        lambda f, wc, mn: '不锈钢' in mn and -27.6 <= wc.x <= -24.2 and 101.8 <= wc.y <= 106.7 and wc.z < 2.4,
    )
    removed_total += n2

    # 3. Mingde wide stair down to red running track ('V8 · 明德楼宽阶上平台与孔子像石廊接梯'):
    #    field8.py placed a 3-post center divider rail at u=-19.05 -> world X ≈ 6.30, Y in [161.5, 165.5], Z < 2.2!
    #    Delete ALL center stainless rail faces in X in [3.5, 8.8], Y in [160.5, 166.5], Z < 2.2 (keeping outer corridor rails at X >= 9.5)!
    ob_md = bpy.data.objects.get('V8 · 明德楼宽阶上平台与孔子像石廊接梯')
    n3 = _delete_faces_by_pred(
        ob_md,
        lambda f, wc, mn: '不锈钢' in mn and 3.5 <= wc.x <= 8.8 and 160.5 <= wc.y <= 166.5 and wc.z < 2.2,
    )
    removed_total += n3

    # 3B. Also guard 'V8 · 明德楼至操场连排大阶' & 'V8 · 睿学楼后路下五级至负一楼' against any interior divider rail!
    ob_md2 = bpy.data.objects.get('V8 · 明德楼至操场连排大阶')
    n3b = _delete_faces_by_pred(
        ob_md2,
        lambda f, wc, mn: '不锈钢' in mn and 3.5 <= wc.x <= 9.8 and 160.5 <= wc.y <= 166.5 and wc.z < 2.2,
    )
    removed_total += n3b

    # 4. Also check Gym front wide stair ('艺体馆 · 正面 · 宽阶'): ensure ZERO center stainless rails in |x_local| < 7.4 (world X in [-75.4, -60.6], Y < 226.8)!
    ob_gym_st = bpy.data.objects.get('艺体馆 · 正面 · 宽阶、压顶与风雨通道')
    n4 = _delete_faces_by_pred(
        ob_gym_st,
        lambda f, wc, mn: '不锈钢' in mn and -75.4 <= wc.x <= -60.6 and wc.y < 226.8 and wc.z < 4.5,
    )
    removed_total += n4

    print(f"V9_MIDDLE_HANDRAILS_REMOVED: shop={n1}, office={n2}, mingde={n3}, gym={n4} (total={removed_total} faces)", flush=True)


def clean_road_markings_and_stumps():
    """Remove duplicate, misaligned, floating, or gate-crossing road markings & orphan Gate-4 tree stumps."""
    # 1. Remove ALL stray V6 white road markings on '三岔路 · 连接道' (which ran awkwardly across shifted First Multimedia & 5-step stair!)
    ob_tri = bpy.data.objects.get('三岔路 · 连接道')
    n_tri = _delete_faces_by_pred(ob_tri, lambda f, wc, mn: '白粉勾边' in mn)

    # 2. Remove messy/overlapping road white lines & orphan white tree-stump cylinders from '跑饭沿途':
    #    - Delete ALL [路面标线] in '跑饭沿途' (duplicated & crossed right through relocated Gate 4!)
    #    - Delete orphan white cylinders ('外墙 · 暖灰白' & '石灰石挂板' & '柱础 · 青石' & '灰银百叶' planters)
    #      around relocated Gate 4 / Dorm 2 entrance (X in [36.5, 42.5], Y in [46.0, 68.5], Z > 0.03)!
    ob_rr = bpy.data.objects.get('跑饭沿途 · 宽直道、四号门外前坪、井盖与树')
    n_rr = _delete_faces_by_pred(
        ob_rr,
        lambda f, wc, mn: (
            '路面标线' in mn
            or (36.5 <= wc.x <= 42.5 and 46.0 <= wc.y <= 68.5 and wc.z > 0.025 and mn in ('外墙 · 暖灰白', '石灰石挂板', '草坪', '路沿', '柱础 · 青石'))
        ),
    )

    # 3. Remove duplicate / raised / awkward white road lines from '道路白线、落水箅、行道树及宫灯':
    #    - Remove [路面标线] everywhere (since '校园道路' ALREADY has clean, flush built-in edge markings,
    #      and '道路白线' drew thick raised +6.5cm bars that conflicted with Gate 4, West Ave, and intersections!)
    ob_mk = bpy.data.objects.get('道路白线、落水箅、行道树及宫灯')
    n_mk = _delete_faces_by_pred(ob_mk, lambda f, wc, mn: '路面标线' in mn)

    # 4. Remove floating/stray white curb line '图书馆 · 花池外侧路沿白线' (conflicted with smooth Library front ramp)
    ob_libw = bpy.data.objects.get('图书馆 · 花池外侧路沿白线')
    if ob_libw:
        remove_obj(ob_libw)

    # 5. Clean stray road edge white lines inside '校园道路 · 主轴和环道' that cut right through intersections:
    #    - Relocated Gate 4 gate opening (X in [20.0, 42.5], Y in [50.5, 59.5])
    #    - T-junction & Dorm 1-Lizhi junction (X in [-37.0, 6.0], Y in [77.5, 86.0])
    #    - First Multimedia shifted forecourt (X in [-16.0, -5.0], Y in [124.0, 144.0])
    ob_rd = bpy.data.objects.get('校园道路 · 主轴和环道')
    n_rd = _delete_faces_by_pred(
        ob_rd,
        lambda f, wc, mn: '白粉勾边' in mn and (
            (20.0 <= wc.x <= 42.5 and 50.5 <= wc.y <= 59.5)
            or (-37.0 <= wc.x <= 6.0 and 77.5 <= wc.y <= 86.0)
            or (-16.0 <= wc.x <= -5.0 and 124.0 <= wc.y <= 144.0)
        ),
    )

    # 6. Snap '校门通往二号门 · 黄虚线和路缘线' strictly flush 3mm above asphalt (Z=0.003) and keep tidy
    ob_g2l = bpy.data.objects.get('校门通往二号门 · 黄虚线和路缘线')
    if ob_g2l:
        bm = bmesh.new()
        bm.from_mesh(ob_g2l.data)
        for v in bm.verts:
            v.co.z = 0.003 if v.co.z > -0.005 else -0.008
        bm.normal_update()
        bm.to_mesh(ob_g2l.data)
        bm.free()
        ob_g2l.data.update()

    print(f"V9_MARKINGS_CLEANED: tri={n_tri}, runroad={n_rr}, mk={n_mk}, road_int={n_rd}", flush=True)


def clear_greenery_blocking_roads():
    """Systematically relocate or remove EVERY tree, shrub, fern, grass, or cycad standing on a paved road/walkway!"""
    sc = bpy.context.scene

    # Collect all individual plant/tree objects
    plants = []
    for o in list(sc.objects):
        if o.type != 'MESH' or not o.visible_get() or o.parent:
            continue
        col_id = o.users_collection[0].name[:2]
        is_tree = o.name.startswith(('香樟', '银杏'))
        is_small_plant = col_id in ('46', '48')
        if not (is_tree or is_small_plant):
            continue
        bb = [o.matrix_world @ V(c) for c in o.bound_box]
        sx = max(v.x for v in bb) - min(v.x for v in bb)
        sy = max(v.y for v in bb) - min(v.y for v in bb)
        if sx > 18.0 or sy > 18.0:
            continue
        cx = (min(v.x for v in bb) + max(v.x for v in bb)) * 0.5
        cy = (min(v.y for v in bb) + max(v.y for v in bb)) * 0.5
        zmin = min(v.z for v in bb)
        plants.append((o, is_tree, cx, cy, zmin))

    # Temporarily hide all plants so raycast hits the EXACT ground/pavement/lawn underneath!
    for o, _, _, _, _ in plants:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    PAVED_KEYS = (
        '校道', '沥青', '路面标线', '路面标黄', '洗石地坪', '步道 · 浅花岗石',
        '门厅地砖', '水磨石', '跑道', '地胶', '器械坪', '火烧面芝麻灰',
        '楼梯 · 烟灰石', '外梯 · 芝麻灰', '艺体馆 · 深灰踏面', '艺体馆 · 浅灰瓷砖',
        '球场', '看台', '挡墙 · 麻石', '柱础 · 青石',
    )
    LAWN_KEYS = ('绿地', '草坪', '林地', '泥土', '土', 'PH 绿地', 'PH 草坪')

    def ground_at(x, y, z_hint):
        ok, loc, n, idx, hit_ob, _ = sc.ray_cast(dg, V((x, y, z_hint + 1.2)), V((0.0, 0.0, -1.0)), distance=3.5)
        if not ok or hit_ob.type != 'MESH':
            return None, '', ''
        poly = hit_ob.data.polygons[idx] if idx < len(hit_ob.data.polygons) else None
        mn = (
            hit_ob.data.materials[poly.material_index].name
            if (poly and poly.material_index < len(hit_ob.data.materials) and hit_ob.data.materials[poly.material_index])
            else ''
        )
        return loc.z, mn, hit_ob.name

    # Protected open forecourt / entrance exclusion zones (NO trees/shrubs blocking doors, stairs, or outdoor face scanners!)
    def in_protected_zone(x, y):
        # Dorm 1 outdoor face scanners & entrance forecourt
        if 2.0 <= x <= 7.0 and 52.5 <= y <= 59.5:
            return True
        # Dorm 2 sole corner entrance & outdoor face scanners + Gate 4 opening
        if 38.5 <= x <= 45.0 and 55.0 <= y <= 64.5:
            return True
        if 20.5 <= x <= 42.5 and 51.5 <= y <= 59.5:
            return True
        # Girls' Dorm steps & outdoor face scanners
        if -113.0 <= x <= -108.0 and 162.5 <= y <= 169.5:
            return True
        # First Multimedia shifted forecourt & oblique 5-step stair
        if -19.0 <= x <= -5.0 and 125.0 <= y <= 144.0:
            return True
        # Library smooth front ramp apron (X in [-30.2, -26.8], Y in [43.5, 68.5])
        if -30.2 <= x <= -26.8 and 43.5 <= y <= 68.5:
            return True
        # Gym Stair A new outdoor upper stair footprint (world X in [-48.5, -43.5], Y in [224.0, 235.0])
        if -48.8 <= x <= -43.0 and 224.0 <= y <= 235.0:
            return True
        # Gym Grand Staircase approach & low court
        if -86.0 <= x <= -36.5 and 219.5 <= y <= 232.0:
            return True
        # Service Building flush East Big Staircase wing & approach forecourt
        if 38.0 <= x <= 56.0 and 10.0 <= y <= 28.0:
            return True
        # Mingde East Road & Ruixue Rear Road connector
        if -16.5 <= x <= 2.0 and 142.0 <= y <= 214.0:
            return True
        if -92.0 <= x <= -28.0 and 217.0 <= y <= 230.0:
            return True
        return False

    moved_trees = 0
    removed_trees = 0
    moved_plants = 0
    removed_plants = 0

    for o, is_tree, cx, cy, zmin in plants:
        gz, mn, hname = ground_at(cx, cy, zmin)
        if gz is None:
            o.hide_viewport = False
            continue
        is_lawn = any(lk in mn for lk in LAWN_KEYS)
        is_paved = any(pk in mn for pk in PAVED_KEYS)
        blocked = in_protected_zone(cx, cy) or (is_paved and not is_lawn)
        if not blocked:
            o.hide_viewport = False
            continue

        # Try relocating cleanly to nearest genuine lawn spot!
        found = None
        radii = (1.4, 2.2, 3.2, 4.4, 5.6) if is_tree else (0.9, 1.6, 2.4)
        for r in radii:
            for k in range(12):
                ang = k * (2.0 * math.pi / 12.0)
                nx = cx + r * math.cos(ang)
                ny = cy + r * math.sin(ang)
                if in_protected_zone(nx, ny):
                    continue
                ngz, nmn, nhn = ground_at(nx, ny, zmin)
                if ngz is None or abs(ngz - gz) > 1.2:
                    continue
                if any(lk in nmn for lk in LAWN_KEYS) and not any(pk in nmn for pk in PAVED_KEYS):
                    # Verify a 0.65m safety ring around candidate is also NOT asphalt road (so canopy/roots don't spill onto road!)
                    ring_ok = True
                    for rk in range(4):
                        ra = rk * math.pi * 0.5
                        _, rmn, _ = ground_at(nx + 0.65 * math.cos(ra), ny + 0.65 * math.sin(ra), ngz)
                        if any(pk in rmn for pk in ('校道', '沥青', '跑道', '地胶')):
                            ring_ok = False
                            break
                    if ring_ok:
                        found = (nx, ny, ngz)
                        break
            if found:
                break

        if found:
            nx, ny, ngz = found
            dx, dy = nx - cx, ny - cy
            dz = ngz - zmin
            o.location.x += dx
            o.location.y += dy
            o.location.z += dz
            o.hide_viewport = False
            if is_tree:
                moved_trees += 1
            else:
                moved_plants += 1
        else:
            # No nearby lawn -> remove road-blocking plant/tree cleanly!
            o.hide_viewport = False
            remove_obj(o)
            if is_tree:
                removed_trees += 1
            else:
                removed_plants += 1

    # Also trim any merged shrub foliage inside '灌木带与庭灯' that spills onto our smooth Library ramp apron (X in [-30.0, -27.2], Y in [43.5, 68.5])!
    ob_sh = bpy.data.objects.get('灌木带与庭灯')
    n_sh = _delete_faces_by_pred(
        ob_sh,
        lambda f, wc, mn: -30.1 <= wc.x <= -27.2 and 43.5 <= wc.y <= 68.5 and '香樟' in mn,
    )

    bpy.context.view_layer.update()
    print(
        f"V9_GREENERY_CLEANED: trees(moved={moved_trees}, removed={removed_trees}), "
        f"shrubs/ferns(moved={moved_plants}, removed={removed_plants}), merged_shrub_faces={n_sh}",
        flush=True,
    )


def apply_all_v9_cleanups():
    remove_middle_handrails()
    clean_road_markings_and_stumps()
    clear_greenery_blocking_roads()
