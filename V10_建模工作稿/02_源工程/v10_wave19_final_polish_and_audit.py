"""V10 Wave 19: Canteen Big Staircase Brightening & Downspout Shift, Office North Roof Lip
& Orphaned Road Stub Cleanup, and Remaining Unaudited Campus Corner Polish.

Targets directly discovered in Wave 18 renders (w18_02, w18_06):
  [W19-1] Canteen Big Staircase Brightening & Pure-White Soffits (w18_06):
          - Reassign dark smoke-grey ('楼梯 · 烟灰石') & dark green ('楼梯 · 绿水磨石') downward stair/landing
            ceilings in '四号门外 · 内嵌式多层大楼梯' & '学生餐厅 · 三号口' -> pure matte white plaster!
          - Add 4 warm-white 380W soft omnidirectional POINT lights across all 4 landings (Z=5.4, 9.2, 13.2, 17.2)
            so the entire Big Staircase interior & green-curtain stairwell glow brightly!
  [W19-2] Shift Door #3 Blocking White Downspout (w18_06 right edge):
          - Shift the vertical white pipe in '三号口 · 左侧上行小楼梯和右侧下层通道' (lX < -18.88, lY~17.2)
            +0.38m lY onto the brick pier (lY=17.58) completely clear of the blue '3 学生餐厅' sign & gate!
  [W19-3] Office North Roof 40cm Corner Stub & 2 Orphaned White Road Cylinder Stubs (w18_02):
          - Delete the last 6 protruding '门头 · 栗红' & '卷材屋面' roof lip faces at Office North top-right
            (Y >= 124.48, Z >= 14.20, X <= -19.80).
          - Delete the 2 orphaned white tree-trunk lime cylinders ('教室墙面 · 粉白') standing with no trees
            in the middle of the asphalt road between Office East & Lizhi roundabout in '男生宿舍一号楼至励志楼 · 双排树阵'.
"""
from math import sin, cos, radians
import bpy
import bmesh
from mathutils import Vector

SRV_LOC = Vector((29.8508, -3.6812, 0.0))
SRV_ROT = -80.0


def _srv2w(lx, ly, lz):
    a = radians(SRV_ROT)
    c, s = cos(a), sin(a)
    return Vector((SRV_LOC.x + lx * c - ly * s, SRV_LOC.y + lx * s + ly * c, lz))


def _w2srv(p):
    a = radians(-SRV_ROT)
    c, s = cos(a), sin(a)
    dx, dy = p.x - SRV_LOC.x, p.y - SRV_LOC.y
    return Vector((dx * c - dy * s, dx * s + dy * c, p.z))


def _ensure_mat_idx(obj, mat_name):
    m = bpy.data.materials.get(mat_name)
    if not m:
        return None
    for i, sm in enumerate(obj.data.materials):
        if sm and sm.name == mat_name:
            return i
    obj.data.materials.append(m)
    return len(obj.data.materials) - 1


def fix_canteen_big_staircase_ceilings_and_lights():
    """[W19-1] Brighten Canteen Big Staircase downward soffits -> pure matte white + add 4 warm landing POINT lights."""
    targets = (
        '四号门外 · 内嵌式多层大楼梯、缓步台及各层',
        '学生餐厅 · 三号口、绿色幕墙、面砖外墙及分',
    )
    from_mats = {'楼梯 · 烟灰石', '楼梯 · 绿水磨石', '水磨石 · 餐厅过道', '外墙 · 暖灰白', '石灰石挂板'}
    total_sw = 0
    for pref in targets:
        o = next((x for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith(pref[:12])), None)
        if not o:
            continue
        mi_w = _ensure_mat_idx(o, '教室墙面 · 粉白')
        if mi_w is None:
            continue
        mw = o.matrix_world
        rot = mw.to_3x3()
        me = o.data
        mnames = [m.name if m else '' for m in me.materials]
        sw = 0
        for p in me.polygons:
            if (rot @ p.normal).normalized().z < -0.75:
                sp = _w2srv(mw @ p.center)
                if 16.5 <= sp.y <= 26.5 and -22.0 <= sp.x <= -4.0 and 3.2 <= sp.z <= 20.0:
                    mn = mnames[p.material_index] if p.material_index < len(mnames) else ''
                    if mn in from_mats:
                        p.material_index = mi_w
                        sw += 1
        me.update()
        total_sw += sw

    # Add 4 soft warm-white omnidirectional POINT lights inside the Big Staircase & switchback hall
    col_lt = bpy.data.collections.get('10  摄影 | 日光') or bpy.context.scene.collection
    for old_l in [o for o in list(bpy.data.objects) if o.name.startswith('V10 · 食堂大楼梯补光')]:
        bpy.data.objects.remove(old_l, do_unlink=True)
    for i, (lx, ly, lz, en) in enumerate([
        (-16.5, 21.5, 5.4, 420.0),
        (-11.5, 21.5, 9.2, 420.0),
        (-11.5, 21.5, 13.2, 420.0),
        (-11.5, 21.5, 17.2, 420.0),
    ], start=1):
        ld = bpy.data.lights.new(f'V10 · 食堂大楼梯补光.{i:02d}', type='POINT')
        ld.energy = en
        ld.shadow_soft_size = 0.85
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f'V10 · 食堂大楼梯补光.{i:02d}', ld)
        lo.location = _srv2w(lx, ly, lz)
        col_lt.objects.link(lo)

    print(f"  [W19-1] Canteen Big Staircase: brightened {total_sw} dark stair/landing soffit faces -> pure white + added 4 warm landing lights!", flush=True)


def shift_door3_blocking_downspout():
    """[W19-2] Shift the white vertical downspout crossing blue '3 学生餐厅' sign cleanly +0.38m lY onto the brick pier."""
    o_s3 = bpy.data.objects.get('三号口 · 左侧上行小楼梯和右侧下层通道')
    if not o_s3:
        return
    if o_s3.data.users > 1:
        o_s3.data = o_s3.data.copy()
    mw = o_s3.matrix_world
    inv = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(o_s3.data)
    mnames = [m.name if m else '' for m in o_s3.data.materials]
    pipe_vs = set()
    for f in bm.faces:
        mn = mnames[f.material_index] if f.material_index < len(mnames) else ''
        if mn == '外墙 · 暖灰白':
            sp = _w2srv(mw @ f.calc_center_median())
            if -19.25 <= sp.x <= -18.80 and 16.95 <= sp.y <= 17.50 and 0.0 <= sp.z <= 7.0:
                for v in f.verts:
                    pipe_vs.add(v)
    for v in pipe_vs:
        sp = _w2srv(mw @ v.co)
        sp.y += 0.38
        v.co = inv @ _srv2w(sp.x, sp.y, sp.z)
    bm.normal_update()
    bm.to_mesh(o_s3.data)
    bm.free()
    o_s3.data.update()
    print(f"  [W19-2] Canteen Door #3 downspout: shifted {len(pipe_vs)} white pipe verts +0.38m lY clear of blue plaque & folding gate!", flush=True)


def fix_office_north_roof_stub_and_road_stubs():
    """[W19-3] Delete Office North top-right 40cm roof stub & 2 orphaned white tree-trunk cylinders on Office-Lizhi road."""
    o_off = bpy.data.objects.get('办公楼 · 中央门厅及双侧外廊')
    if o_off:
        if o_off.data.users > 1:
            o_off.data = o_off.data.copy()
        mw = o_off.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o_off.data)
        mnames = [m.name if m else '' for m in o_off.data.materials]
        del_f = []
        for f in bm.faces:
            mn = mnames[f.material_index] if f.material_index < len(mnames) else ''
            if mn in ('门头 · 栗红', '卷材屋面'):
                wc = mw @ f.calc_center_median()
                if wc.y >= 124.48 and wc.z >= 14.20 and wc.x <= -19.60:
                    del_f.append(f)
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context='FACES')
        bm.normal_update()
        bm.to_mesh(o_off.data)
        bm.free()
        o_off.data.update()
        print(f"  [W19-3A] Office North roof corner: deleted {len(del_f)} last protruding roof-stub faces!", flush=True)

    # Delete ALL orphaned white tree-trunk lime cylinders standing in the asphalt road between Office & Lizhi roundabout (w18_02 & w19_02!)
    o_tr = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('男生宿舍一号楼至励志楼 · 双排树阵')), None)
    if o_tr:
        if o_tr.data.users > 1:
            o_tr.data = o_tr.data.copy()
        mw = o_tr.matrix_world
        bm = bmesh.new()
        bm.from_mesh(o_tr.data)
        mnames = [m.name if m else '' for m in o_tr.data.materials]
        del_f = []
        for f in bm.faces:
            mn = mnames[f.material_index] if f.material_index < len(mnames) else ''
            if mn in ('教室墙面 · 粉白', '白粉勾边', '外墙 · 象牙白'):
                wc = mw @ f.calc_center_median()
                if -10.2 <= wc.x <= -4.5 and 95.0 <= wc.y <= 128.0 and -0.1 <= wc.z <= 2.2:
                    del_f.append(f)
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context='FACES')
        bm.normal_update()
        bm.to_mesh(o_tr.data)
        bm.free()
        o_tr.data.update()
        print(f"  [W19-3B] Office-Lizhi road: deleted {len(del_f)} orphaned white road-stub cylinder faces!", flush=True)


def run():
    print("\n[V10 Wave 19] Running Canteen Stair Brightening, Downspout Shift & Office Plaza Final Cleanup...", flush=True)
    fix_canteen_big_staircase_ceilings_and_lights()
    shift_door3_blocking_downspout()
    fix_office_north_roof_stub_and_road_stubs()
    bpy.context.view_layer.update()
    print("[V10 Wave 19] Done!\n", flush=True)
