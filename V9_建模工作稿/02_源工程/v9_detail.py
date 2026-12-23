"""V9 High-Poly Architectural Detail Upgrade & Micro-Realism Pass.

1. Campus-wide topology-safe angle-limited beveling (`bmesh.ops.bevel`) across ALL hero buildings,
   teaching blocks, dorms, gates, library, office building, canteen, gym, stairs, and interiors
   that were skipped by V8.2's narrow allowlist — adding crisp sunlit chamfer highlights everywhere.
2. Physically grounded campus micro-details matching real Hengyang No. 8 photos:
   - Recessed cast-iron circular & rectangular manhole / storm-drain covers along Gate 4 & main avenues
     (matching real-life Gate 4 photo media_1797348792740_03ceafab.jpg!).
   - Sleek steel-and-glass overhead rain shelter canopies above the outdoor face-recognition
     turnstile zones at Boys' Dorm 1, Boys' Dorm 2, and Girls' Dorm (mounted at Z=3.25m, 100% walkable!).
   - Architectural stone bollards flanking key pedestrian plaza transitions.
"""
import math
import bpy
import bmesh
from v9_geom import MeshBuilder, get_mat, SIDES
from v9_roads import grade9

# Skip terrain, roads, smooth ramps, foliage, skyline, decals/markings, and meshes that already carry modifiers
SKIP_PREFIXES = (
    'PH ', '远景 /', '地面', '地形', '校园道路', '教学区与生活区', '西侧林荫', 'V9 · 图书馆前平滑接坡',
    'V9 · 明德东路', 'V9 · 明德楼转角', 'V9 · 女生宿舍西大道', 'V9 · 明德楼北端半圆阳台',
    '路面标线', '路面标黄', '展示底面', '水面', '湖面', '前坪',
    '原型 · 香樟', '原型 · 银杏', '原型 · 灌木', '原型 · 草', '苏铁', '花钵 · 羽叶',
    '乔木', '树', '灌木', '草', '操场 · 草坪', '操场 · 跑道', '跑道', '国旗',
)
SKIP_SUBSTRINGS = (
    '叶片', '苏铁', '灌木', '绿植', '草坪', '标线', '树冠', '花钵', '网架', '球网',
    '远景', '水面', '荷塘', '文字', '雕像', '石狮', '刷脸机', '道路', '地形', '接坡', '石坪', '沥青', '路面',
)


def _apply_campus_bevel_pass():
    """Apply clean, topology-safe chamfer bevels across un-beveled architectural & furniture meshes."""
    sc = bpy.context.scene
    seen = set()
    beveled_meshes = 0
    beveled_edges = 0
    added_tris = 0

    for ob in list(sc.objects):
        if ob.type != 'MESH' or not ob.visible_get() or ob.modifiers:
            continue
        me = ob.data
        if me is None or me in seen:
            continue
        nm = ob.name
        mn = me.name
        if nm.startswith(SKIP_PREFIXES) or mn.startswith(SKIP_PREFIXES):
            continue
        if any(sub in nm or sub in mn for sub in SKIP_SUBSTRINGS):
            continue
        # Skip extremely dense meshes (> 45,000 polys already) or tiny props (< 12 polys)
        n_polys = len(me.polygons)
        if n_polys < 12 or n_polys > 45000:
            continue
        # Skip non-uniformly scaled objects to avoid skewed bevel widths
        sx, sy, sz = abs(ob.scale.x), abs(ob.scale.y), abs(ob.scale.z)
        if max(sx, sy, sz) / max(1e-4, min(sx, sy, sz)) > 1.25:
            continue

        seen.add(me)
        is_interior = any(k in nm or k in mn for k in ('教室', '寝室', '宿舍内装', '餐桌', '八窗口', '座椅', '琴房', '讲台', '办公'))
        offset = 0.0045 if is_interior else 0.011
        min_area = 0.004 if is_interior else 0.018

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.normal_update()

        # Select clean flat quad architectural faces large enough to accept a chamfer cleanly
        good_faces = set()
        for f in bm.faces:
            if len(f.verts) != 4 or f.smooth:
                continue
            area = f.calc_area()
            if area < min_area:
                continue
            if min(e.calc_length() for e in f.edges) < offset * 5.0:
                continue
            good_faces.add(f)

        # Sharp ~90-degree manifold architectural edges between two good faces
        edges = [
            e for e in bm.edges
            if e.is_manifold
            and len(e.link_faces) == 2
            and e.link_faces[0] in good_faces
            and e.link_faces[1] in good_faces
            and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.20
        ]

        if not edges:
            bm.free()
            continue

        # Cap per-mesh edge count so massive meshes prioritize largest visible architectural corners
        max_e = 5500 if not is_interior else 3200
        if len(edges) > max_e:
            edges.sort(key=lambda e: e.calc_length(), reverse=True)
            edges = edges[:max_e]

        before_f = len(bm.faces)
        try:
            res = bmesh.ops.bevel(
                bm,
                geom=edges,
                offset=offset,
                segments=2,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
                material=-1,
            )
            for nf in res.get('faces', ()):
                nf.smooth = True
            bm.normal_update()
            after_f = len(bm.faces)
            bm.to_mesh(me)
            me.update()
            beveled_meshes += 1
            beveled_edges += len(edges)
            added_tris += max(0, (after_f - before_f) * 2)
        except Exception:
            pass
        finally:
            bm.free()

    print(
        f"V9_BEVEL_PASS_DONE: meshes={beveled_meshes} edges={beveled_edges} est_added_tris={added_tris}",
        flush=True,
    )


def _add_manhole_and_drain_details(mb, cast_iron, granite):
    """Add realistic flush-recessed cast-iron manhole covers & rectangular utility grates along campus avenues."""
    # Exact locations inspired by real Gate-4 canteen approach photo & main campus avenues
    round_covers = [
        (33.2, 23.6, 0.42), (35.8, 34.5, 0.38), (32.0, 48.5, 0.40),
        (21.5, 56.0, 0.42), (10.5, 56.0, 0.38),
        (-2.5, 68.0, 0.40), (-2.5, 86.0, 0.40), (-2.5, 108.0, 0.40),
        (-36.0, 74.0, 0.40), (-54.0, 122.0, 0.40), (-92.0, 152.0, 0.40),
        (-16.0, 162.0, 0.40), (14.0, 148.0, 0.40),
    ]
    for cx, cy, r in round_covers:
        z = grade9(cx, cy)
        # Outer granite collar ring + recessed cast-iron lid with concentric grip ring
        mb.disc(cx, cy, z - 0.008, r + 0.06, 0.012, granite, 24)
        mb.disc(cx, cy, z - 0.004, r, 0.011, cast_iron, 24)
        mb.disc(cx, cy, z + 0.005, r * 0.72, 0.004, cast_iron, 20)

    rect_grates = [
        (36.4, 21.8, 0.85, 0.62, 10.0),
        (37.6, 25.4, 0.78, 0.56, 10.0),
        (35.0, 40.5, 0.75, 0.52, 0.0),
        (26.5, 53.5, 0.72, 0.48, 0.0),
        (-5.8, 78.0, 0.68, 0.42, 0.0),
        (-5.8, 96.0, 0.68, 0.42, 0.0),
        (-38.5, 56.0, 0.72, 0.44, 0.0),
    ]
    for gx, gy, w, d, ang in rect_grates:
        z = grade9(gx, gy)
        p = len(mb.verts)
        mb.box(0.0, 0.0, 0.002, w + 0.08, d + 0.08, 0.012, granite)
        mb.box(0.0, 0.0, 0.005, w, d, 0.010, cast_iron)
        # Slotted drainage ribs
        n_ribs = 6
        for i in range(n_ribs):
            rx = -w * 0.42 + w * 0.84 * i / (n_ribs - 1)
            mb.box(rx, 0.0, 0.011, 0.028, d - 0.06, 0.005, granite)
        mb.transform(p, gx, gy, ang, z)


def _add_dorm_scanner_canopy(mb, cx, cy, z0, ang_deg, width, depth, iron, steel, glass):
    """Build a sleek cantilevered dark-steel & tempered-glass rain canopy at Z=3.15m over outdoor dorm face scanners."""
    p = len(mb.verts)
    hw = width * 0.5
    hd = depth * 0.5
    h = 3.12
    # Two outer corner slim cylindrical dark-steel columns (kept cleanly OUTSIDE the scanner walk lanes!)
    for sx in SIDES:
        px = sx * (hw + 0.14)
        mb.disc(px, 0.0, 0.0, 0.10, 0.05, iron, 16)
        mb.rod((px, 0.0, 0.04), (px, 0.0, h), 0.062, iron, 16)
        # Diagonal tension tie-rods supporting glass canopy frame
        mb.rod((px, 0.0, h + 0.34), (px, -hd + 0.18, h + 0.02), 0.014, steel, 10)
        mb.rod((px, 0.0, h + 0.34), (px, +hd - 0.18, h + 0.02), 0.014, steel, 10)
        mb.rod((px, 0.0, h), (px, 0.0, h + 0.38), 0.052, iron, 14)
    # Overhead HORIZONTAL steel perimeter beam (mb.rect = XY plane!) + cross purlins + clear tempered glass roof at Z = h
    mb.rect(0.0, 0.0, width + 0.36, depth, 0.08, 0.09, iron, z0=h - 0.045)
    for px in (-hw * 0.55, 0.0, hw * 0.55):
        mb.box(px, 0.0, h, 0.055, depth - 0.10, 0.075, iron)
    mb.box(0.0, 0.0, h + 0.05, width + 0.30, depth - 0.04, 0.022, glass)
    mb.transform(p, cx, cy, ang_deg, z0)


def _add_stone_bollards(mb, granite, steel):
    """Add crisp turned granite pedestrian bollards with brushed steel rings at key plaza edges."""
    bollards = [
        # Library pedestrian forecourt plaza edges ONLY (keep Gate-4 vehicle carriageway 100% open!)
        (-25.2, 44.0), (-25.2, 52.0), (-25.2, 60.0), (-25.2, 68.0),
    ]
    for bx, by in bollards:
        z = grade9(bx, by)
        mb.disc(bx, by, z - 0.02, 0.13, 0.06, granite, 18)
        mb.rod((bx, by, z + 0.04), (bx, by, z + 0.72), 0.095, granite, 18, 0.082)
        mb.disc(bx, by, z + 0.58, 0.088, 0.032, steel, 18)
        mb.rod((bx, by, z + 0.72), (bx, by, z + 0.79), 0.082, granite, 18, 0.052)


def apply_v9_highpoly_details():
    """Run campus-wide architectural bevel pass + realistic micro-detail additions."""
    _apply_campus_bevel_pass()

    mb = MeshBuilder('51  V9 | 写实建筑细节与市政设施')
    cast_iron = get_mat('铸铁井盖 · 暗褐灰', '4A433E', 0.55, 0.65)
    granite = get_mat('花岗岩 · 锯缝')
    iron = get_mat('二号门 · 烤漆')
    steel = get_mat('不锈钢')
    glass = get_mat('平板玻璃 · 透光')

    # 1. Flush cast-iron manholes & drainage grates on main campus avenues
    _add_manhole_and_drain_details(mb, cast_iron, granite)

    # 2. High-clearance sleek glass rain canopies over outdoor dorm face-recognition turnstile plazas
    #    (Boys' Dorm 1: X=4.55, Y=56.0, rot=90°; Boys' Dorm 2: X=42.35, Y=60.2, rot=90°; Girls' Dorm: X=-111.15, Y=166.0, rot=-90°)
    _add_dorm_scanner_canopy(mb, 4.55, 56.0, grade9(4.55, 56.0), 90.0, 3.85, 2.15, iron, steel, glass)
    _add_dorm_scanner_canopy(mb, 42.35, 60.2, grade9(42.35, 60.2), 90.0, 3.85, 2.15, iron, steel, glass)
    _add_dorm_scanner_canopy(mb, -111.15, 166.0, grade9(-111.15, 166.0), -90.0, 4.20, 2.15, iron, steel, glass)

    # 3. Turned granite pedestrian bollards at plaza edges
    _add_stone_bollards(mb, granite, steel)

    mb.flush('V9 · 全校高精度市政井盖、入口雨棚与石材路桩', bevel=0.005)
    bpy.context.view_layer.update()
    print("V9_HIGHPOLY_MICRO_DETAILS_COMPLETE", flush=True)
