"""V10 Wave 5: Full Structural Repair of Dormitories (男一/男二/女宿), Canteen/Service Building (服务楼/食堂/小卖部) & Gymnasium (艺体馆).
Fixes verified against S2 BVH Audit & Multi-Angle Cycles Inspections:
  [D1] Remove colliding black steel canopies on Dorm 1 (smashing red fascia) & Dorm 2 (smashing Gate 4 brick wall).
  [D2] Raise Girls' Dorm '女生公寓' gold letters +0.24m clear of overhang; nudge face-scanners +0.18m off entry steps.
  [D3] Upgrade ALL 390 Dorm Rooms (6 shared meshes): replace opaque black '窗 · 1' with clear daylight glass '平板玻璃 · 透光', add bright ceiling LED light bar, brighten Dorm 2 exterior corridor ceilings -> crisp white plaster.
  [S1] Reroute Canteen North yellow gas pipe ('燃气管 · 亮黄') -0.58m Z clear of AC outdoor units!
  [S2] Remove Service Building misaligned floating upper window frames colliding with Canteen facade (8,978 tris!); shift door-blocking Shop front porch column clear of glass swing door & step-mounted column onto flat landing.
  [G1] Gym 1F Rain Track terracotta ceiling & 2F Piano Room corridor dark grey ceiling -> crisp pure white architectural plaster ('教室墙面 · 粉白').
  [G2] Gym 2F Auditorium dead black LED screen ('艺体馆 · 熄屏显示墙') -> crisp custom 1600x720 Hengyang No. 8 High School ceremonial LED backdrop packed into .blend with warm self-illumination!
  [G3] Hide stray floating Volleyball Net ('艺体馆 · 排球网 · 启用集合 35 即可架网') floating over Gate 1 garden.
  [G4] Ground Gym East 1F floating left downspout & trim legacy 2F porch outer wall overlapping V9 single-wall porch.
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector


def _mat(name):
    return bpy.data.materials.get(name)


def _mat_idx(obj, mat_name):
    m = _mat(mat_name)
    if not m:
        return 0
    me = obj.data
    for i, sm in enumerate(me.materials):
        if sm and sm.name == mat_name:
            return i
    me.materials.append(m)
    return len(me.materials) - 1


def _add_box_local(bm, x0, x1, y0, y1, z0, z1, mi):
    vs = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mi


# =====================================================================
# [D1-D3] Dormitories (男一 / 男二 / 女宿)
# =====================================================================
def fix_dorms():
    # D1. Delete colliding black canopies on Dorm 1 & Dorm 2 from V9 municipal props
    o_v9 = bpy.data.objects.get('V9 · 全校高精度市政井盖、入口雨棚与石材路桩')
    if o_v9:
        mw, me = o_v9.matrix_world, o_v9.data
        bm = bmesh.new(); bm.from_mesh(me)
        del_f = []
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            # Dorm 1 black canopy
            if 3.3 <= wc.x <= 5.8 and 53.6 <= wc.y <= 58.4 and -0.1 <= wc.z <= 3.7:
                del_f.append(f)
            # Dorm 2 black canopy colliding with Gate 4 brick wall
            elif 41.1 <= wc.x <= 43.6 and 57.8 <= wc.y <= 62.6 and -0.1 <= wc.z <= 3.7:
                del_f.append(f)
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context='FACES')
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [D1] Deleted {len(del_f)} colliding Dorm 1 & Dorm 2 black steel canopy faces.")

    # D2. Raise Girls' Dorm '女生公寓' gold letters +0.24m clear of overhang + nudge scanners off steps
    o_gd = bpy.data.objects.get('女生宿舍 · 双侧内廊、纯窗外立面与双跑楼梯')
    if o_gd:
        mw, me = o_gd.matrix_world, o_gd.data
        inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(me)
        moved = set()
        for f in bm.faces:
            mn = me.materials[f.material_index].name if f.material_index < len(me.materials) and me.materials[f.material_index] else ""
            if mn == '校名 · 金箔':
                wc = mw @ f.calc_center_median()
                if -112.5 <= wc.x <= -112.0 and 163.0 <= wc.y <= 169.0 and 4.2 <= wc.z <= 4.95:
                    for v in f.verts:
                        moved.add(v)
        for v in moved:
            wp = mw @ v.co; wp.z += 0.24; v.co = inv @ wp
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [D2] Raised {len(moved)} Girls' Dorm '女生公寓' gold letter verts +0.24m.")

    o_gsc = bpy.data.objects.get('V9 · 女生宿舍 · 门口刷脸机')
    if o_gsc:
        o_gsc.location.x += 0.22
        print("  [D2] Nudged Girls' Dorm face-scanners +0.22m East onto flat apron.")

    # D3. Upgrade ALL 390 Dorm Rooms across 6 shared meshes: daylight glass + bright ceiling light bar
    m_clear = _mat('平板玻璃 · 透光')
    m_lamp = _mat('灯光 · 日光灯')
    upgraded_meshes = 0
    for me in bpy.data.meshes:
        if not any(k in me.name for k in ['双廊寝室', '外廊寝室']):
            continue
        # Swap opaque black '窗 · 1' -> clear daylight glass
        if m_clear:
            for i, m in enumerate(me.materials):
                if m and m.name == '窗 · 1':
                    me.materials[i] = m_clear
        # Add bright ceiling LED luminaire strip flush on ceiling center
        if m_lamp:
            mi_l = None
            for i, m in enumerate(me.materials):
                if m and m.name == '灯光 · 日光灯':
                    mi_l = i; break
            if mi_l is None:
                me.materials.append(m_lamp)
                mi_l = len(me.materials) - 1
            pts = [v.co for v in me.vertices]
            cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
            cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
            z_ceil = max(p.z for p in pts) - 0.14
            bm = bmesh.new(); bm.from_mesh(me)
            _add_box_local(bm, cx - 0.75, cx + 0.75, cy - 0.14, cy + 0.14, z_ceil - 0.04, z_ceil, mi_l)
            bm.to_mesh(me); bm.free(); me.update()
        upgraded_meshes += 1
    print(f"  [D3] Upgraded {upgraded_meshes} shared dorm room meshes (all 390 rooms): daylight glass + ceiling LED luminaire!")

    # Brighten Dorm 2 exterior corridor ceiling soffits -> crisp white plaster
    o_d2 = bpy.data.objects.get('男生宿舍二号楼 · 外廊露门、两侧楼梯与唯一')
    if o_d2:
        mw, me = o_d2.matrix_world, o_d2.data
        mi_w = _mat_idx(o_d2, '教室墙面 · 粉白')
        sw = 0
        for p in me.polygons:
            c = mw @ p.center
            if 44.0 <= c.x <= 47.6 and 62.5 <= c.y <= 130.5 and 2.5 <= c.z <= 20.5:
                nz = (mw.to_3x3() @ p.normal).normalized().z
                mn = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ""
                if nz < -0.85 and mn in ('水磨石面层', '公寓 · 白瓷砖', '外墙 · 暖灰白'):
                    p.material_index = mi_w
                    sw += 1
        me.update()
        print(f"  [D3] Dorm 2 exterior corridor ceilings: reassigned {sw} soffit faces -> crisp white plaster.")


# =====================================================================
# [S1-S2] Service Building / Canteen / Shop (服务楼 / 食堂 / 小卖部)
# =====================================================================
def fix_canteen_and_shop():
    # S1. Reroute yellow gas pipe ('燃气管 · 亮黄') -0.58m Z clear of AC outdoor units (r2_10!)
    o_ct = bpy.data.objects.get('学生餐厅 · 三号口、绿色幕墙、面砖外墙及分')
    if o_ct:
        mw, me = o_ct.matrix_world, o_ct.data
        inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(me)
        gas_vs = set()
        for f in bm.faces:
            mn = me.materials[f.material_index].name if f.material_index < len(me.materials) and me.materials[f.material_index] else ""
            if mn == '燃气管 · 亮黄':
                for v in f.verts:
                    gas_vs.add(v)
        for v in gas_vs:
            wp = mw @ v.co
            # Horizontal run at Z~2.88 piercing AC boxes -> drop cleanly to Z~2.28 below AC brackets!
            if 2.60 <= wp.z <= 3.15:
                wp.z -= 0.58
                v.co = inv @ wp
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [S1] Canteen yellow gas pipe: shifted {len(gas_vs)} verts -0.58m Z clear of AC units.")

    # S2. Fix Service Building misaligned upper floating window frames (8,978 overlapping tris!) + shop door-blocking column!
    o_sv = bpy.data.objects.get('服务楼 · 小卖部正面与拱窗')
    if o_sv:
        mw, me = o_sv.matrix_world, o_sv.data
        inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()

        # First: find connected components for shop front porch columns (Col 0 at Y~10.89 on stairs, Col 1 at Y~7.93 blocking glass door!)
        visited = set()
        col_shifted = 0
        for f in bm.faces:
            if f.index in visited: continue
            wc = mw @ f.calc_center_median()
            if not (17.0 <= wc.x <= 18.6 and 7.2 <= wc.y <= 11.4 and 2.80 <= wc.z <= 6.85):
                continue
            st = [f]; comp = []; visited.add(f.index)
            while st:
                cur = st.pop(); comp.append(cur)
                for e in cur.edges:
                    for lf in e.link_faces:
                        if lf.index not in visited:
                            visited.add(lf.index); st.append(lf)
            pts = [mw @ v.co for cf in comp for v in cf.verts]
            dz = max(p.z for p in pts) - min(p.z for p in pts)
            dx = max(p.x for p in pts) - min(p.x for p in pts)
            dy = max(p.y for p in pts) - min(p.y for p in pts)
            if dz > 2.2 and dx < 1.2 and dy < 1.2:
                cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
                verts_u = {v for cf in comp for v in cf.verts}
                # Porch axis direction along column line: dX = +0.52, dY = -2.955 -> unit dir = (-0.1733, +0.9849) going North
                if 7.4 <= cy <= 8.4:
                    # Col 1 blocking the swinging glass shop door -> shift +0.92m North along porch line clear of door!
                    for v in verts_u:
                        wp = mw @ v.co
                        wp.x -= 0.1733 * 0.92
                        wp.y += 0.9849 * 0.92
                        v.co = inv @ wp
                    col_shifted += 1
                elif 10.4 <= cy <= 11.4:
                    # Col 0 standing on stairs -> shift +0.42m East onto flat top landing!
                    for v in verts_u:
                        wp = mw @ v.co
                        wp.x += 0.42
                        v.co = inv @ wp
                    col_shifted += 1

        # Second: delete misaligned floating white rectangular window frames plastered over pilasters (s2_06 upper facade!)
        del_frames = []
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            mn = me.materials[f.material_index].name if f.material_index < len(me.materials) and me.materials[f.material_index] else ""
            # Upper window frames at Z=[6.85, 19.8], X=[18.4, 21.8], Y=[2.5, 9.6] overlapping fluted pilasters & solid wall!
            if 18.4 <= wc.x <= 21.9 and 2.2 <= wc.y <= 9.8 and 6.85 <= wc.z <= 19.80:
                if mn in ('白粉勾边', '服务楼 · 透光玻璃'):
                    del_frames.append(f)
        if del_frames:
            bmesh.ops.delete(bm, geom=del_frames, context='FACES')
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [S2] Service Building: shifted {col_shifted} door/stair-blocking porch columns; deleted {len(del_frames)} misaligned overlapping upper window frame faces.")


# =====================================================================
# [G1-G4] Gymnasium (艺体馆)
# =====================================================================
def _build_led_banner_image(out_path: Path):
    """Generate a crisp 1600x720 Hengyang No. 8 High School ceremonial auditorium LED backdrop via PIL."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1600, 720
    img = Image.new("RGB", (W, H), (110, 14, 18))
    dr = ImageDraw.Draw(img)
    # Rich radial/vertical ceremonial crimson gradient
    for y in range(H):
        t = y / (H - 1)
        # Deeper velvet at top/bottom, warm glowing crimson center
        glow = math.sin(math.pi * t)
        r = int(95 + 78 * glow)
        g = int(12 + 16 * glow)
        b = int(16 + 14 * glow)
        dr.line([(0, y), (W, y)], fill=(r, g, b))
    # Subtle golden architectural double border
    gold = (242, 204, 108)
    gold_dim = (196, 152, 64)
    dr.rectangle([28, 28, W - 29, H - 29], outline=gold, width=4)
    dr.rectangle([42, 42, W - 43, H - 43], outline=gold_dim, width=2)
    # Corner accents
    for cx, cy in [(42, 42), (W - 43, 42), (42, H - 43), (W - 43, H - 43)]:
        dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=gold)
    # Load Chinese bold font
    def load_font(sz):
        for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\STZHONGS.TTF"):
            if Path(fp).exists():
                try:
                    return ImageFont.truetype(fp, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = load_font(112)
    f_sub = load_font(54)
    f_en = load_font(30)

    def center_text(text, y, font, fill):
        bb = dr.textbbox((0, 0), text, font=font)
        tw = bb[2] - bb[0]
        # Subtle shadow
        dr.text(((W - tw) // 2 + 3, y + 3), text, font=font, fill=(52, 6, 8))
        dr.text(((W - tw) // 2, y), text, font=font, fill=fill)

    center_text("衡 阳 市 第 八 中 学", 170, f_title, (255, 224, 130))
    # Decorative gold divider line
    dr.line([(340, 340), (W - 340, 340)], fill=gold, width=3)
    center_text("忠 信 笃 敬  ·  从 高 从 严  ·  求 真 求 美", 390, f_sub, (255, 245, 214))
    center_text("HENGYANG NO. 8 HIGH SCHOOL  ·  EST. 1907", 510, f_en, (232, 196, 126))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path), quality=95)
    return out_path


def fix_gymnasium():
    # G1. Gym 1F Rain Track ceiling -> crisp matte white plaster (fixes reddish terracotta ceiling in r2_14!)
    o_1f = bpy.data.objects.get('艺体馆 · 一层 · 四道风雨跑道与蓝球桌')
    if o_1f:
        mw, me = o_1f.matrix_world, o_1f.data
        mi_w = _mat_idx(o_1f, '教室墙面 · 粉白')
        sw = 0
        for p in me.polygons:
            c = mw @ p.center
            if c.z > 2.65:
                nz = (mw.to_3x3() @ p.normal).normalized().z
                mn = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ""
                if (nz < -0.35 or c.z > 2.95) and mn in ('石灰石挂板', '艺体馆 · 浅灰瓷砖', '外墙 · 暖灰白'):
                    p.material_index = mi_w
                    sw += 1
        me.update()
        print(f"  [G1] Gym 1F Rain Track ceiling: reassigned {sw} terracotta/tile ceiling faces -> pure matte white.")

    # Also brighten 2F piano room corridor ceiling (s2_10!)
    o_2c = bpy.data.objects.get('艺体馆 · 二层外廊与三层两处分岔')
    if o_2c:
        mw, me = o_2c.matrix_world, o_2c.data
        mi_w = _mat_idx(o_2c, '教室墙面 · 粉白')
        sw = 0
        for p in me.polygons:
            c = mw @ p.center
            if -57.0 <= c.x <= -48.0 and 229.0 <= c.y <= 266.0 and 6.8 <= c.z <= 8.0:
                nz = (mw.to_3x3() @ p.normal).normalized().z
                if nz < -0.8:
                    p.material_index = mi_w
                    sw += 1
        me.update()
        print(f"  [G1] Gym 2F piano corridor ceiling: reassigned {sw} terrazzo faces -> pure matte white.")

    # G2. Gym 2F Auditorium LED Stage Screen (r2_13!) -> custom ceremonial Hengyang No. 8 LED backdrop!
    o_st = bpy.data.objects.get('艺体馆 · 左舞台、红幕与屋架')
    if o_st:
        tex_path = Path(__file__).resolve().parent / "v10_gym_led_banner.png"
        if not tex_path.exists():
            _build_led_banner_image(tex_path)
        img = bpy.data.images.load(str(tex_path), check_existing=True)
        img.pack()

        m_led = _mat('艺体馆 · 熄屏显示墙')
        if m_led:
            m_led.use_nodes = True
            nt = m_led.node_tree
            nt.nodes.clear()
            out = nt.nodes.new('ShaderNodeOutputMaterial')
            bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            tex.extension = 'CLIP'
            bsdf.inputs['Roughness'].default_value = 0.28
            bsdf.inputs['Emission Strength'].default_value = 1.45
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission Color'])
            nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

        # Clean (0..1) planar UV projection across the screen faces (X~-86.41, Y=[233.97, 245.11], Z=[5.48, 10.41])
        mw, me = o_st.matrix_world, o_st.data
        bm = bmesh.new(); bm.from_mesh(me)
        uv_layer = bm.loops.layers.uv.verify()
        led_faces = [f for f in bm.faces if f.material_index < len(me.materials) and me.materials[f.material_index] and me.materials[f.material_index].name == '艺体馆 · 熄屏显示墙']
        if led_faces:
            ys = [(mw @ v.co).y for f in led_faces for v in f.verts]
            zs = [(mw @ v.co).z for f in led_faces for v in f.verts]
            y0, y1 = min(ys), max(ys)
            z0, z1 = min(zs), max(zs)
            dy = max(y1 - y0, 1e-4); dz = max(z1 - z0, 1e-4)
            # Viewing from +X looking toward -X: +Y is RIGHT and -Y is LEFT!
            for f in led_faces:
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    u = (wp.y - y0) / dy
                    v = (wp.z - z0) / dz
                    lp[uv_layer].uv = (u, v)
            bm.to_mesh(me); me.update()
        bm.free()
        print(f"  [G2] Gym 2F LED stage screen upgraded with packed ceremonial banner ({len(led_faces)} faces UV-mapped).")

    # G3. Hide stray floating Volleyball Net floating over Gate 1 garden!
    vnet = bpy.data.objects.get('艺体馆 · 排球网 · 启用集合 35 即可架网')
    if vnet:
        vnet.hide_viewport = True
        vnet.hide_render = True
        print("  [G3] Hidden stray floating Volleyball Net ('艺体馆 · 排球网') over Gate 1 garden.")

    # G4. Ground Gym East 1F floating left downspout & trim colliding legacy 2F front porch outer wall
    o_ext = bpy.data.objects.get('艺体馆 · 一至三层外墙与门窗')
    if o_ext:
        mw, me = o_ext.matrix_world, o_ext.data
        inv = mw.inverted()
        bm = bmesh.new(); bm.from_mesh(me)
        grounded = 0
        for f in bm.faces:
            mn = me.materials[f.material_index].name if f.material_index < len(me.materials) and me.materials[f.material_index] else ""
            if mn == '灰银百叶':
                wc = mw @ f.calc_center_median()
                if -48.6 <= wc.x <= -47.9 and 229.0 <= wc.y <= 240.0 and -0.75 <= wc.z <= -0.35:
                    for v in f.verts:
                        wp = mw @ v.co
                        if wp.z < -0.55:
                            wp.z = -0.83
                            v.co = inv @ wp
                            grounded += 1
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [G4] Grounded {grounded} Gym East 1F floating downspout vertices to Z=-0.83.")

    o_2p = bpy.data.objects.get('艺体馆 · 二层 · 横廊与内外对开的两组门')
    if o_2p:
        mw, me = o_2p.matrix_world, o_2p.data
        bm = bmesh.new(); bm.from_mesh(me)
        del_f = []
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            # Delete legacy outer wall & overlapping slabs on Y=[226.3, 229.4] replaced by V9 single-wall porch
            if 226.2 <= wc.y <= 229.45 and 3.55 <= wc.z <= 7.05:
                del_f.append(f)
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context='FACES')
        bm.to_mesh(me); bm.free(); me.update()
        print(f"  [G4] Gym 2F front porch: removed {len(del_f)} legacy faces colliding with V9 single-wall porch.")


def run():
    print("\n[V10 Wave 5] Running Dormitories, Canteen/Shop & Gymnasium Structural Repair...")
    fix_dorms()
    fix_canteen_and_shop()
    fix_gymnasium()
    print("[V10 Wave 5] Done!\n")
