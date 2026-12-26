"""Clean focused V10 builder on top of read-only HY8_Campus_V9.blend:
Preserves ONLY the verified Canteen/Service Building & Stadium Grandstand upgrades,
leaving Library, Office, Lizhi, Teaching Buildings, Dorms, Gym, Roads & Trees 100% untouched V9!"""
import hashlib
import sys
from pathlib import Path
import bpy

V10_SRC = Path(__file__).resolve().parent
V10_DIR = V10_SRC.parent
ROOT_DIR = V10_DIR.parent
if str(V10_SRC) not in sys.path:
    sys.path.insert(0, str(V10_SRC))


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for blk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(blk)
    return h.hexdigest().upper()


def _brighten_canteen_ceilings_only():
    """Brighten downward dark terrazzo ceilings ONLY inside Canteen & Big Staircase."""
    mat_w = bpy.data.materials.get('教室墙面 · 粉白')
    if not mat_w:
        return
    from_mats = {'水磨石 · 餐厅过道', '楼梯 · 绿水磨石', '楼梯 · 烟灰石'}
    tot = 0
    for pref in ('学生餐厅 · 三号口', '四号门外 · 内嵌式多层大楼梯'):
        o = next((x for x in bpy.data.objects if x.type == 'MESH' and x.name.startswith(pref)), None)
        if not o:
            continue
        mi_w = next((i for i, m in enumerate(o.data.materials) if m and m.name == mat_w.name), None)
        if mi_w is None:
            o.data.materials.append(mat_w)
            mi_w = len(o.data.materials) - 1
        mw = o.matrix_world
        rot = mw.to_3x3()
        me = o.data
        mnames = [m.name if m else '' for m in me.materials]
        sw = 0
        for p in me.polygons:
            if p.area < 0.8:
                continue
            if (rot @ p.normal).normalized().z < -0.75 and (mw @ p.center).z >= 2.6:
                mn = mnames[p.material_index] if p.material_index < len(mnames) else ''
                if mn in from_mats:
                    p.material_index = mi_w
                    sw += 1
        if sw:
            me.update()
            tot += sw
    print(f"  [CANTEEN_CEIL] Brightened {tot} downward Canteen/BigStair terrazzo ceiling faces -> pure white.", flush=True)


def update_v10_metadata():
    sc = bpy.context.scene
    sc.name = '衡阳八中 | V10'
    sc['版本'] = 'V10'
    sc['修订说明'] = 'V10 精简版（基于只读 V9 底稿）：仅保留学生餐厅/服务楼连廊楼梯与操场看台/主席台/地面红旗杆修改，其余建筑、路面与绿化完整保持 V9 原样。'


def main():
    v9 = ROOT_DIR / 'HY8_Campus_V9.blend'
    out_blend = ROOT_DIR / 'HY8_Campus_V10.blend'
    if v9.exists():
        print(f"V10_BASE_V9_SHA256: {_sha256(v9)}", flush=True)

    # 1. Stadium Grandstand, Rostrum, Ground-Level 3-Pole Red Flag Dais, Training Rooms & Elevated Front Corridor
    from v10_stadium import apply_v10_stadium_overhaul
    apply_v10_stadium_overhaul()

    from v10_fix_corridors import fix_stadium_grandstand_corridor, fix_service_building_corridors
    fix_stadium_grandstand_corridor()

    # 2. Canteen / Service Building / Shop Corridors, Switchback Staircases, Door #3, Big Staircase & Dining Halls
    from v10_fix_dorms_canteen_gym import fix_canteen_and_shop
    fix_canteen_and_shop()

    fix_service_building_corridors()

    from v10_wave17_douyin_alignment import build_canteen_authentic_details
    build_canteen_authentic_details()

    from v10_wave19_final_polish_and_audit import (
        fix_canteen_big_staircase_ceilings_and_lights,
        shift_door3_blocking_downspout,
    )
    fix_canteen_big_staircase_ceilings_and_lights()
    shift_door3_blocking_downspout()

    _brighten_canteen_ceilings_only()

    update_v10_metadata()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"V10_SAVED_SUCCESS: {out_blend} ({out_blend.stat().st_size / (1024*1024):.1f} MB)", flush=True)


if __name__ == '__main__':
    main()
