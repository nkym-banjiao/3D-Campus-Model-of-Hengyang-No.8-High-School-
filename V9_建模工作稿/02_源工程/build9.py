"""Master builder for HY8_Campus_V9.blend (built non-destructively on top of HY8_Campus_V8_2.blend).

Run with:
  blender --background HY8_Campus_V8_2.blend --python build9.py
"""
import hashlib
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector as V

SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = SRC_DIR.parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from v9_geom import ensure_collection
from v9_roads import repair_all_roads
from v9_campus_fixes import (
    apply_item2_delete_stadium_right_building,
    apply_item3_first_multimedia_and_stairs,
    apply_item5_move_gate4,
)
from v9_dorms import apply_items6_7_dorms
from v9_canteen import apply_item8_canteen, SRV_LOC, SRV_ROT, Z_FLOORS
from v9_gym import apply_gym_v9_upgrades, GYM_LOC, T as GYM_T
from v9_buildings import apply_v9_floor_counts_and_mingde_semicircle
from v9_cleanup import apply_all_v9_cleanups
from v9_detail import apply_v9_highpoly_details
from v9_materials import apply_v9_pbr_materials


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest().upper()


def _srv_world(lx, ly, lz):
    ang = math.radians(SRV_ROT)
    c, s = math.cos(ang), math.sin(ang)
    return (SRV_LOC[0] + lx * c - ly * s, SRV_LOC[1] + lx * s + ly * c, SRV_LOC[2] + lz)


def _add_cam(col, name, eye, target, lens=28.0):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.08
    cd.clip_end = 1500.0
    ob = bpy.data.objects.new(name, cd)
    col.objects.link(ob)
    ob.location = V(eye)
    direction = V(target) - V(eye)
    ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_v9_review_cameras():
    """Add dedicated V9 QA cameras covering every single user-requested fix & final PBR/detail upgrade."""
    col = ensure_collection('52  V9 | 复核机位 2890 至 2911')
    cams = [
        # 2890: Repaired Dorm 1 - Lizhi avenue & T-junction road smoothness + new ceramic tile/asphalt PBR
        ('2890 · V9 · 男一至励志楼与办公图书馆平滑路面', (-4.0, 74.0, 3.2), (-2.0, 102.0, 0.5), 26.0),
        # 2891: Repaired West Avenue + Girls' Dorm entrance steps + outdoor face scanners + canopy
        ('2891 · V9 · 西大道平整与女生宿舍刷脸机', (-103.5, 158.0, 2.3), (-113.8, 166.0, 1.8), 28.0),
        # 2892: Repaired Gym low court + deleted stadium-right building view
        ('2892 · V9 · 体育馆下沉坪与操场右侧清空', (-44.0, 244.0, 2.8), (110.0, 205.0, 6.0), 24.0),
        # 2893: Stadium overview confirming non-HY8 building on right side deleted
        ('2893 · V9 · 操场全景右侧楼已删', (45.0, 155.0, 34.0), (135.0, 208.0, 4.0), 24.0),
        # 2894: Shifted First Multimedia exterior + Lizhi main building overhang check + PBR tiles
        ('2894 · V9 · 第一多媒体北移与励志楼衔接', (-17.5, 134.0, 2.4), (5.0, 139.0, 4.5), 24.0),
        # 2895: First Multimedia interior stepped lecture hall
        ('2895 · V9 · 第一多媒体阶梯教室室内', (-4.3, 131.6, 2.4), (8.2, 136.8, 1.3), 22.0),
        # 2896: Relocated Gate 4 at Dorm 1 midpoint + Dorm 2 sole corner entrance & face scanners
        ('2896 · V9 · 四号门中段移位与男二唯一角门', (28.5, 42.0, 3.5), (38.0, 60.0, 2.5), 24.0),
        # 2897: Dorm 2 full facade (ends-only stairs, white ceramic tiles PBR, 1F dwarf wall + iron pickets)
        ('2897 · V9 · 男生宿舍二栋外立面无中梯', (24.0, 96.0, 10.0), (50.0, 96.0, 8.0), 22.0),
        # 2898: Dorm 2 sole corner entrance outdoor forecourt face-recognition scanners + rain canopy
        ('2898 · V9 · 男生宿舍二栋门前空地刷脸机', (38.4, 58.6, 1.72), (43.8, 60.2, 1.25), 26.0),
        # 2899: Dorm 1 entrance outdoor forecourt face-recognition scanners + rain canopy
        ('2899 · V9 · 男生宿舍一栋门前空地刷脸机', (0.4, 54.4, 1.72), (5.8, 56.0, 1.25), 26.0),
        # 2900: Canteen Big Staircase exterior (flush East wing) + bottom stair (no middle rail!) + green curtain wall
        ('2900 · V9 · 服务楼大楼梯外景与绿幕墙', _srv_world(-31.0, 17.5, 3.4), _srv_world(-16.5, 20.5, 5.2), 24.0),
        # 2901: Canteen Side-1 2-flight landing at Z_1 (高三食堂) showing Flight 1/2 + parallel LEFT door DIRECTLY INTO DINING HALL!
        ('2901 · V9 · 大楼梯高三食堂左侧门直入厅堂', _srv_world(-15.6, 23.4, Z_FLOORS[0] + 1.85), _srv_world(-11.2, 13.5, Z_FLOORS[0] + 1.45), 20.0),
        # 2902: Canteen Side-2 (小卖部侧) 2-flight landing at Z_1 showing ZERO empty space + FACING door DIRECTLY INTO DINING HALL!
        ('2902 · V9 · 小卖部侧高三食堂正面门直入厅堂', _srv_world(-14.65, -3.5, Z_FLOORS[0] + 1.75), _srv_world(-9.0, -4.4, Z_FLOORS[0] + 1.45), 22.0),
        # 2903: Canteen Side-1 2-flight stairwell landing at Z_2 (高二食堂)
        ('2903 · V9 · 大楼梯高二食堂左侧门直入厅堂', _srv_world(-15.6, 23.4, Z_FLOORS[1] + 1.85), _srv_world(-11.2, 13.5, Z_FLOORS[1] + 1.45), 20.0),
        # 2904: Canteen 高一食堂 (Z_3) pure-square interior dining hall + 8 serving windows!
        ('2904 · V9 · 高一食堂方正室内与八窗口', _srv_world(-12.2, 5.0, Z_FLOORS[2] + 1.85), _srv_world(12.0, 5.0, Z_FLOORS[2] + 1.5), 22.0),
        # 2905: Gym 3.1 Single auditorium wall at top of Grand Staircase (no outer wall!)
        ('2905 · V9 · 体育馆大楼梯单墙敞廊与礼堂大门', (GYM_LOC[0] - 4.5, GYM_LOC[1] - 25.5, GYM_LOC[2] + 3.2), (GYM_LOC[0] - 2.6, GYM_LOC[1] - 14.3, GYM_LOC[2] + GYM_T + 1.8), 24.0),
        # 2906: Gym 3.2 2F corridor showing row of 5 Piano Practice Rooms + terrazzo PBR
        ('2906 · V9 · 体育馆二楼临操场一排琴房走廊', (GYM_LOC[0] + 13.8, GYM_LOC[1] - 11.2, GYM_LOC[2] + GYM_T + 1.7), (GYM_LOC[0] + 16.5, GYM_LOC[1] + 2.0, GYM_LOC[2] + GYM_T + 1.4), 22.0),
        # 2907: Gym 3.2 Inside Piano Room 203 closeup showing high-detail upright piano & bench
        ('2907 · V9 · 体育馆二楼琴房室内立式钢琴', (GYM_LOC[0] + 16.2, GYM_LOC[1] + 1.5, GYM_LOC[2] + GYM_T + 1.55), (GYM_LOC[0] + 18.0, GYM_LOC[1] - 1.5, GYM_LOC[2] + GYM_T + 0.9), 24.0),
        # 2908: Gym 3.3 Stair A (South / Ruixue side) wide walkable 2F->3F turnaround!
        ('2908 · V9 · 体育馆A梯宽阔折返上三楼', (GYM_LOC[0] + 35.0, GYM_LOC[1] - 26.0, GYM_LOC[2] + 6.2), (GYM_LOC[0] + 21.0, GYM_LOC[1] - 15.0, GYM_LOC[2] + 6.2), 24.0),
        # 2909: Gym 3.4 Auditorium bleachers wall-to-wall + plush velvet contoured seats!
        ('2909 · V9 · 体育馆礼堂看台满铺与天鹅绒座椅', (GYM_LOC[0] - 10.5, GYM_LOC[1] - 4.5, GYM_LOC[2] + GYM_T + 2.5), (GYM_LOC[0] + 5.0, GYM_LOC[1] - 4.5, GYM_LOC[2] + GYM_T + 2.2), 20.0),
        # 2910: Canteen Pure-Square Interior viewed right from 小卖部 entrance looking across furnished hall!
        ('2910 · V9 · 食堂小卖部侧入口方正满铺厅堂', _srv_world(-12.8, -5.0, Z_FLOORS[0] + 1.80), _srv_world(-3.0, 12.0, Z_FLOORS[0] + 1.45), 20.0),
        # 2911: Gym Stair B (North side) wide walkable 2F->3F turnaround!
        ('2911 · V9 · 体育馆B梯宽阔折返上三楼', (GYM_LOC[0] + 35.0, GYM_LOC[1] + 26.0, GYM_LOC[2] + 6.2), (GYM_LOC[0] + 21.0, GYM_LOC[1] + 15.0, GYM_LOC[2] + 6.2), 24.0),
        # 2912: Exact Screenshot-1 verification (Mingde / First Multimedia clean ground, zero diagonal wall / boxes / Z-fighting!)
        ('2912 · V9 · 明德第一多媒体平整广场无错面', (-2.5, 151.5, 2.35), (-13.5, 137.0, 0.75), 24.0),
        # 2913: Exact Screenshot-2 verification (Wide steps to red track — ZERO middle stainless handrail!)
        ('2913 · V9 · 明德至操场大阶无中间扶手', (5.4, 159.8, 2.15), (7.2, 166.8, 0.35), 26.0),
        # 2914: Exact Screenshot-3 verification (standing at Mingde-Track upper plaza looking North along 沙坑侧连续石栏!)
        ('2914 · V9 · 明德东路至石栏平整路面无断层', (-2.2, 158.0, 2.35), (-3.2, 186.0, 0.75), 24.0),
        # 2915: Ruixue Rear Road & Gym-Track A-gate smooth corner & curved diagonal balustrade ramp!
        ('2915 · V9 · 睿学后路至体育馆与石栏顺接路面', (-44.0, 221.0, 2.8), (-15.0, 214.0, 0.6), 24.0),
        # 2916: High overhead audit of Mingde / First Multimedia / Track Upper Plaza (confirming ZERO seams/black patches!)
        ('2916 · V9 · 明德第一多媒体俯视无错面无黑块', (-5.0, 146.0, 28.0), (-5.0, 154.0, 0.5), 24.0),
        # 2917: Ruixue Rear Road + Gym Front + Gym Sunken Low Court (confirming ZERO black court & ZERO floating bar!)
        ('2917 · V9 · 睿学后路体育馆前坪与下沉低坪', (-93.0, 220.5, 2.8), (-55.0, 224.0, 0.0), 24.0),
        # 2918: High overhead audit of Ruixue NE / Diagonal Ramp / Gym Sunken Low Court!
        ('2918 · V9 · 睿学后路体育馆下沉坪与石栏俯视', (-40.0, 218.0, 34.0), (-36.0, 224.0, 0.0), 24.0),
        # 2919: Close-up of rebuilt 4-floor Mingde North Semicircular Balcony (zero pie-wedge bugs!)
        ('2919 · V9 · 明德楼北端半圆台精修四层全景', (-34.5, 224.5, 7.5), (-26.5, 215.0, 7.5), 26.0),
        # 2920: Teaching precinct overview confirming Mingde / Ruixue / Duxing = 4F!
        ('2920 · V9 · 明德睿学笃行四层教学楼全景', (-47.0, 128.0, 16.0), (-47.0, 198.0, 8.0), 20.0),
        # 2921: West precinct overview confirming Sanying = 6F & Science/Tech = 5F!
        ('2921 · V9 · 三鹰楼六层与科技楼五层全景', (-85.0, 52.0, 18.0), (-119.0, 94.0, 11.0), 22.0),
    ]
    sc = bpy.context.scene
    out = []
    for nm, eye, tgt, lens in cams:
        ob = _add_cam(col, nm, eye, tgt, lens)
        fr = int(nm[:4])
        for old_m in [m for m in sc.timeline_markers if m.frame == fr]:
            sc.timeline_markers.remove(old_m)
        mk = sc.timeline_markers.new(nm, frame=fr)
        mk.camera = ob
        out.append(ob)
    return out


def update_scene_metadata():
    sc = bpy.context.scene
    sc.name = '衡阳八中 | V9'
    sc['版本'] = 'V9'
    sc['修订说明'] = (
        'V9（终版精修）在 V8.2 基础上完成全面校核与质感升级：1.全校路面平整化与绿植标线清理；'
        '2.删除操场右侧非八中建筑；3.第一多媒体北移并改阶梯教室；4.四号门移至男一中段；'
        '5.男二两端楼梯与西南唯一角门；6.三栋宿舍门前空地刷脸机与雨棚；'
        '7.食堂方正四方空间（彻底消除小卖部与大楼梯侧凸出）与双侧三层两折楼梯；'
        '8.体育馆单墙礼堂敞廊、二楼5间琴房、满铺看台及A/B双梯宽阔可通行折返上三楼；'
        '9.全新引入18套 Poly Haven 2K CC0 高清PBR材质贴图与全校高精度倒角及市政细节。'
    )
    txt = bpy.data.texts.get('衡阳八中_交接与修改说明')
    if txt is None:
        txt = bpy.data.texts.new('衡阳八中_交接与修改说明')
    txt.from_string(
        "衡阳市第八中学三维数字校园 · V9 精修终版说明\n"
        "==============================================\n"
        "底稿：HY8_Campus_V8_2.blend\n\n"
        "全部整改与升级项：\n"
        "1. 全校路面平滑与绿植/标线整理，消除道路凸起与挡路绿植，取消各大楼梯中间扶手。\n"
        "2. 删除操场右侧非八中建筑。\n"
        "3. 第一多媒体北移 4.80m 并改建为西高东低阶梯教室。\n"
        "4. 四号门移至男生宿舍一号楼正中（Y=56.0），男二改为仅两端楼梯及西南角唯一入口。\n"
        "5. 三栋宿舍门前空地均增设高精度刷脸闸机与钢玻雨棚。\n"
        "6. 食堂改为 100% 四方方正厅堂（消除小卖部侧与大楼梯侧凸出），双侧三层两折楼梯通达高三/高二/高一食堂。\n"
        "7. 体育馆改为礼堂单墙敞廊、二楼临操场五间立式钢琴琴房、满铺暗红天鹅绒看台，\n"
        "   并重构 A/B 双梯室外折返上三楼（2.20m-2.55m 净高，畅通无卡顿）。\n"
        "8. 全面升级 18 套 Poly Haven 2K CC0 高清 PBR 材质（外墙瓷砖、水磨石、火烧花岗石、沥青、原木、天鹅绒、琉璃瓦、塑胶跑道等）\n"
        "   及全校建筑精细倒角与市政井盖/路桩细节，同步输出至 V9 离线漫游 HTML。\n"
    )


def main():
    v82 = ROOT_DIR / 'HY8_Campus_V8_2.blend'
    out_blend = ROOT_DIR / 'HY8_Campus_V9.blend'
    if v82.exists():
        print(f"V9_BASE_SHA256: {_sha256(v82)}", flush=True)

    # 1. Execute all V9 geometric fixes cleanly on top of HY8_Campus_V8_2.blend
    repair_all_roads()
    apply_item2_delete_stadium_right_building()
    apply_item3_first_multimedia_and_stairs()
    apply_item5_move_gate4()
    apply_items6_7_dorms()
    apply_item8_canteen()
    apply_gym_v9_upgrades()
    apply_v9_floor_counts_and_mingde_semicircle()
    apply_all_v9_cleanups()

    # 2. High-poly architectural bevels & micro-realism pass
    apply_v9_highpoly_details()

    # 3. Rich 18-set Poly Haven 2K CC0 PBR material overhaul (packed into blend + surfaces9.json!)
    apply_v9_pbr_materials()

    # 4. QA cameras & metadata
    add_v9_review_cameras()
    update_scene_metadata()

    # Save compressed HY8_Campus_V9.blend with all 2K PBR maps packed inside
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
    print(f"V9_SAVED_SUCCESS: {out_blend} ({out_blend.stat().st_size / (1024*1024):.1f} MB)", flush=True)


if __name__ == '__main__':
    main()
