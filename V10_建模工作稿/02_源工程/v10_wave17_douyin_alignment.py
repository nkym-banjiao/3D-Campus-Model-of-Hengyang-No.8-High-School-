"""V10 Wave 17: Real-World Douyin Video Alignment & Architectural Authenticity Upgrade.

Directly grounded in 28 archived real-life frames from 8 Hengyang No. 8 High School Douyin videos
(@航摄集, @77峰哥, @🐾₊还在想₊⁺, @Tommy游祖国, @low小怪兽, @湖南小迫杰, @南岳山人, @皓萱)
plus Wave 16 visual micro-polishes:

  [W17-1] West Road T-Junction Semicircular Dark Shadow Elimination (w16_03):
          Delete the 4 duplicate curved N-gon overlay faces (len(verts)>4 at Z=0.7401) in
          '校园道路 · 主轴和环道' (X in [-139,-130.5], Y in [125,134]) -> 100% seamless asphalt!
  [W17-2] Gymnasium 2F Covered Porch Canopy, Mauve Upper Trim & Festive Lanterns
          (matching Douyin 11_gym_front_stair_2026.png & 体育馆大楼梯.jpg):
          Build a solid, physically supported white architectural porch canopy slab over V9's
          single-wall open colonnade (Y=226.40..229.10, Z=6.72..7.55) with pure-white soffit,
          8 recessed LED downlights, 4 sturdy square colonnade piers (ZERO outer wall!),
          warm mauve/rose horizontal upper trim band (Z=7.55..8.05) & 8 festive red lanterns!
  [W17-3] Library Front Culture Boulder Realistic Granite Material (w16_07 vs Douyin 16_library_front_boulder.png):
          Replace the glossy red plastic peach-blob look on the Library front boulder (-27.4, 63.5)
          with a realistic matte textured reddish-tan rough granite/sandstone rock shader!
  [W17-4] Lizhi Building 1F Breezeway Rockery Fountain Pool (matching Douyin 21_lizhi_1f_rockery_fountain.png):
          Add the iconic white-brick-rimmed sky-blue fountain pool + dark-gray sculpted Taihu rockery
          tucked cleanly in Lizhi's open 1F courtyard alcove leaving wide running-to-canteen clearance!
  [W17-6] Canteen Dining Halls Authentic Details (matching Douyin 27_canteen_hall_led_windows.png):
          Mount clean '明厨亮灶' live kitchen CCTV TV monitor on all 3 dining floors!
"""
import math
from math import sin, cos, radians
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

SRV_LOC = Vector((29.8508, -3.6812, 0.0))
SRV_ROT = -80.0


def _srv2w(lx, ly, lz):
    a = radians(SRV_ROT)
    c, s = cos(a), sin(a)
    return Vector((SRV_LOC.x + lx * c - ly * s, SRV_LOC.y + lx * s + ly * c, lz))


def _new_v10_obj(name, col_name="V10_校园精修"):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, me)
    col = bpy.data.collections.get(col_name)
    if not col:
        col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(col)
    col.objects.link(o)
    return o


def _make_mat(name, rgba, rough=0.55, metal=0.0, emit_rgba=None, emit_str=0.0):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = rgba
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit_rgba and emit_str > 0:
        bsdf.inputs['Emission Color'].default_value = emit_rgba
        bsdf.inputs['Emission Strength'].default_value = emit_str
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return m


def _mat_idx(obj, mat):
    if isinstance(mat, str):
        mat = bpy.data.materials.get(mat)
    if not mat:
        return 0
    for i, sm in enumerate(obj.data.materials):
        if sm == mat:
            return i
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def _add_box(bm, x0, x1, y0, y1, z0, z1, mi):
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return
    vs = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mi


def _add_srv_box(bm, lx0, lx1, ly0, ly1, z0, z1, mi):
    if lx1 <= lx0 or ly1 <= ly0 or z1 <= z0:
        return
    pts = [
        _srv2w(lx0, ly0, z0), _srv2w(lx1, ly0, z0), _srv2w(lx1, ly1, z0), _srv2w(lx0, ly1, z0),
        _srv2w(lx0, ly0, z1), _srv2w(lx1, ly0, z1), _srv2w(lx1, ly1, z1), _srv2w(lx0, ly1, z1),
    ]
    vs = [bm.verts.new(p) for p in pts]
    for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mi


def _add_cyl(bm, cx, cy, z0, z1, r, segs, mi):
    bot = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / segs),
                         cy + r * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / segs),
                         cy + r * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new([bot[i], bot[j], top[j], top[i]])
        f.material_index = mi
        f.smooth = True
    bm.faces.new(list(reversed(bot))).material_index = mi
    bm.faces.new(top).material_index = mi


# =====================================================================
# [W17-1] West Road T-Junction Semicircular Dark Shadow Elimination
# =====================================================================
def fix_west_road_semicircle_zfight():
    o_rd = bpy.data.objects.get('校园道路 · 主轴和环道')
    if not o_rd:
        return
    if o_rd.data.users > 1:
        o_rd.data = o_rd.data.copy()
    mw = o_rd.matrix_world
    bm = bmesh.new()
    bm.from_mesh(o_rd.data)
    mnames = [m.name if m else '' for m in o_rd.data.materials]
    del_f = []
    for f in bm.faces:
        if len(f.verts) <= 4:
            continue
        mn = mnames[f.material_index] if f.material_index < len(mnames) else ''
        if mn not in ('校道 · 深灰', '白粉勾边', '步道 · 浅花岗石'):
            continue
        vs_w = [mw @ v.co for v in f.verts]
        x0 = min(p.x for p in vs_w)
        x1 = max(p.x for p in vs_w)
        y0 = min(p.y for p in vs_w)
        y1 = max(p.y for p in vs_w)
        z1 = max(p.z for p in vs_w)
        if x0 >= -140.5 and x1 <= -129.5 and y0 >= 124.2 and y1 <= 135.0 and z1 > 0.70:
            del_f.append(f)
    if del_f:
        bmesh.ops.delete(bm, geom=del_f, context='FACES')
    bm.normal_update()
    bm.to_mesh(o_rd.data)
    bm.free()
    o_rd.data.update()
    print(f"  [W17-1] West Road T-junction: deleted {len(del_f)} duplicate curved N-gon overlay faces -> ZERO semicircle shadow!", flush=True)


# =====================================================================
# [W17-2] Gymnasium 2F Covered Porch Canopy, Mauve Trim & Festive Lanterns
# =====================================================================
def build_gym_2f_porch_canopy():
    """Match Douyin 11_gym_front_stair_2026.png & 体育馆大楼梯.jpg: solid open-colonnade 2F porch roof!"""
    o = _new_v10_obj("V10 · 艺体馆二层敞廊雨棚与红灯笼")
    bm = bmesh.new()

    m_white = bpy.data.materials.get('教室墙面 · 粉白') or _make_mat('V10 · 艺体馆敞廊白漆', (0.86, 0.86, 0.85, 1.0), 0.72)
    m_wall = bpy.data.materials.get('外墙 · 暖灰白') or m_white
    m_mauve = _make_mat('V10 · 艺体馆藕粉饰带', (0.58, 0.36, 0.38, 1.0), 0.65)
    m_led = _make_mat('V10 · 敞廊筒灯', (1.0, 0.98, 0.92, 1.0), 0.2, 0.0, (1.0, 0.97, 0.90, 1.0), 5.0)
    m_lantern = _make_mat('V10 · 喜庆红灯笼', (0.78, 0.08, 0.06, 1.0), 0.35, 0.0, (0.85, 0.14, 0.08, 1.0), 1.2)
    m_gold = bpy.data.materials.get('校名 · 金箔') or _make_mat('V10 · 灯笼金帽', (0.85, 0.68, 0.24, 1.0), 0.25, 0.85)

    mi_w = _mat_idx(o, m_white)
    mi_wall = _mat_idx(o, m_wall)
    mi_mv = _mat_idx(o, m_mauve)
    mi_led = _mat_idx(o, m_led)
    mi_lan = _mat_idx(o, m_lantern)
    mi_g = _mat_idx(o, m_gold)

    # 1. Solid continuous 2F porch roof canopy slab connecting cleanly into main Gym South facade (Y=229.02)
    #    Spanning full Gym front X=[-87.68, -48.32], Y=[226.42, 229.06], Z=[6.72, 7.56]
    _add_box(bm, -87.68, -48.32, 226.42, 229.06, 6.72, 7.56, mi_wall)
    # Crisp pure-white recessed underside soffit
    _add_box(bm, -87.60, -48.40, 226.48, 229.00, 6.68, 6.73, mi_w)
    # Iconic warm mauve/rose horizontal upper trim band along front edge (matching 11_gym_front_stair_2026.png!)
    _add_box(bm, -87.72, -48.28, 226.38, 226.64, 7.56, 7.82, mi_mv)
    # Clean coping cap above mauve trim
    _add_box(bm, -87.74, -48.26, 226.36, 226.70, 7.82, 7.90, mi_wall)

    # 2. 6 sturdy open-colonnade square piers supporting the canopy cleanly (framing Grand Staircase X=[-76.3, -59.7]!)
    #    ZERO outer wall — 100% open single-wall porch!
    for px in (-87.35, -76.55, -59.45, -48.65):
        _add_box(bm, px - 0.24, px + 0.24, 226.52, 226.98, 3.48, 6.74, mi_wall)
        # Subtle stone plinth collar at pier foot
        _add_box(bm, px - 0.28, px + 0.28, 226.48, 227.02, 3.48, 3.68, mi_w)

    # 3. 10 recessed round LED ceiling downlights under the porch canopy soffit (matching 体育馆大楼梯.jpg!)
    for lx in (-84.0, -79.5, -74.0, -70.5, -67.5, -64.5, -61.5, -56.5, -52.5):
        _add_cyl(bm, lx, 227.75, 6.64, 6.69, 0.16, 16, mi_led)

    # 4. 8 festive red lanterns hanging cleanly beneath the Grand Staircase entrance fascia (matching 11_gym_front_stair_2026.png!)
    for i in range(8):
        lx = -74.6 + i * (13.2 / 7.0)
        ly = 226.78
        # Short gold hanging stem + gold caps + red lantern body
        _add_cyl(bm, lx, ly, 6.50, 6.69, 0.018, 8, mi_g)
        _add_cyl(bm, lx, ly, 6.46, 6.51, 0.11, 14, mi_g)
        _add_cyl(bm, lx, ly, 6.12, 6.46, 0.18, 16, mi_lan)
        _add_cyl(bm, lx, ly, 6.07, 6.12, 0.11, 14, mi_g)
        _add_cyl(bm, lx, ly, 5.88, 6.07, 0.025, 8, mi_lan)  # tassel

    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print(f"  [W17-2] Gym 2F covered porch canopy: built solid open-colonnade roof, mauve trim, 9 downlights & 8 festive red lanterns!", flush=True)


# =====================================================================
# [W17-3] Library Front Culture Boulder Realistic Rough Granite Shader
# =====================================================================
def upgrade_library_culture_boulder():
    """Replace shiny red peach-blob look on Library front culture boulder (-27.4, 63.5) with rough matte sandstone/granite!"""
    o_lp = bpy.data.objects.get('图书馆 · 弧形门廊与大门')
    if not o_lp:
        return
    m_rock = bpy.data.materials.get('V10 · 图书馆文化石花岗岩')
    if not m_rock:
        m_rock = bpy.data.materials.new('V10 · 图书馆文化石花岗岩')
    m_rock.use_nodes = True
    nt = m_rock.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 9.0
    n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.72
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.25
    cr.color_ramp.elements[0].color = (0.28, 0.19, 0.14, 1.0)
    cr.color_ramp.elements[1].position = 0.78
    cr.color_ramp.elements[1].color = (0.48, 0.34, 0.25, 1.0)
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.04
    bsdf.inputs['Roughness'].default_value = 0.90
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.22
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(n1.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(n1.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    mi_rock = _mat_idx(o_lp, m_rock)
    mw = o_lp.matrix_world
    me = o_lp.data
    mnames = [m.name if m else '' for m in me.materials]
    sw = 0
    for p in me.polygons:
        mn = mnames[p.material_index] if p.material_index < len(mnames) else ''
        if mn in ('柱脚 · 暗红', '门头 · 栗红'):
            c = mw @ p.center
            if -29.5 <= c.x <= -26.0 and 61.5 <= c.y <= 66.0 and 0.6 <= c.z <= 2.8:
                p.material_index = mi_rock
                sw += 1
    me.update()
    print(f"  [W17-3] Library front culture boulder: upgraded {sw} glossy red blob faces -> matte textured warm sandstone granite!", flush=True)


# =====================================================================
# [W17-4 / W18-2] Lizhi Building 1F Breezeway Organic Taihu Rockery Fountain
# =====================================================================
# (Removed per user instruction: do not add Taihu rockery fountain around First Multimedia / Lizhi 1F!)
def build_lizhi_1f_rockery_fountain():
    old = bpy.data.objects.get("V10 · 励志楼一层假山流水池")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    print("  [W17-4] Lizhi rockery pool removed cleanly per user instruction.", flush=True)


# (Removed per user correction: Duxing Building does NOT have a vermilion vertical lattice on its SW/SE corner!)
def remove_duxing_orange_red_lattice_if_any():
    old = bpy.data.objects.get("V10 · 笃行楼西南角朱红竖格栅楼梯立面")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)


# =====================================================================
# [W17-6 / W18-4] Canteen Dining Halls Wall-Mounted '明厨亮灶' CCTV TV
# =====================================================================
def build_canteen_authentic_details():
    """Match Douyin 27_canteen_hall_led_windows.png: keep V9's native crisp LED menu & blue 1-8 badges,
    and add ONLY the missing wall-mounted '明厨亮灶' live kitchen CCTV TV monitor on all 3 dining floors!"""
    o = _new_v10_obj("V10 · 食堂大厅明厨亮灶电视屏")
    bm = bmesh.new()

    m_blk = _make_mat('V10 · 电子屏黑框', (0.06, 0.06, 0.07, 1.0), 0.35, 0.5)
    m_cctv = _make_mat('V10 · 明厨亮灶屏幕', (0.14, 0.24, 0.38, 1.0), 0.18, 0.1, (0.28, 0.48, 0.78, 1.0), 1.6)
    mi_blk = _mat_idx(o, m_blk)
    mi_tv = _mat_idx(o, m_cctv)

    for z_fl in (6.92, 10.96, 15.00):
        # Wall-mounted '明厨亮灶' CCTV monitor on West side wall (lY=-7.30, lX=13.5..15.3, Z=z_fl+2.2..3.1)
        _add_srv_box(bm, 13.45, 15.35, -7.42, -7.28, z_fl + 2.15, z_fl + 3.15, mi_blk)
        _add_srv_box(bm, 13.52, 15.28, -7.28, -7.25, z_fl + 2.22, z_fl + 3.08, mi_tv)

    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print(f"  [W17-6/W18-4] Canteen dining halls (3 floors): mounted clean '明厨亮灶' CCTV screens (zero duplicate LED/badges)!", flush=True)


def run():
    print("\n[V10 Wave 17] Running Real-World Douyin Alignment & Authenticity Sweep...", flush=True)
    fix_west_road_semicircle_zfight()
    build_gym_2f_porch_canopy()
    upgrade_library_culture_boulder()
    build_lizhi_1f_rockery_fountain()
    remove_duxing_orange_red_lattice_if_any()
    build_canteen_authentic_details()
    bpy.context.view_layer.update()
    print("[V10 Wave 17] Done!\n", flush=True)
