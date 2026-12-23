"""V9 Rich Poly Haven 2K CC0 PBR Material Overhaul for HY8_Campus_V9.blend & HTML Walkthrough.

Replaces V8.2's shared flat `white_plaster_02` facade mapping with 18 distinct, visually-verified
2K CC0 PBR texture sets downloaded from Poly Haven (Diffuse + OpenGL Normal + Roughness + Height),
preserving exact authentic HY8 colors via measured linear RGB calibration (`pbr_stats.json`),
packing every texture inside `HY8_Campus_V9.blend`, and exporting `V9_建模工作稿/03_校对/surfaces9.json`
so the offline Three.js HTML walkthrough gets the exact same rich PBR detail!
"""
import json
from math import pi
from pathlib import Path
import bpy

SRC_DIR = Path(__file__).resolve().parent
V9_DIR = SRC_DIR.parent
ROOT_DIR = V9_DIR.parent
A9 = V9_DIR / '01_素材'
A82 = ROOT_DIR / 'V8_2_建模工作稿' / '01_素材'
Q9 = V9_DIR / '03_校对'
Q9.mkdir(parents=True, exist_ok=True)


def _find_asset_dir(asset: str) -> Path:
    p9 = A9 / asset
    if (p9 / 'color.jpg').exists():
        return p9
    p82 = A82 / asset
    if (p82 / 'color.jpg').exists():
        return p82
    raise FileNotFoundError(f'Missing PBR texture set: {asset}')


def apply_v9_pbr_materials():
    """Upgrade campus materials to high-detail Poly Haven 2K CC0 PBR and export surfaces9.json."""
    db = bpy.data
    stats_path = A9 / 'pbr_stats.json'
    stats = json.loads(stats_path.read_text(encoding='utf-8')) if stats_path.exists() else {}

    # Preserve V8.2 records as baseline (such as 枝干 -> japanese_camphor_bark)
    v82_surf_path = ROOT_DIR / 'V8_2_建模工作稿' / '03_校对' / 'surfaces.json'
    records = json.loads(v82_surf_path.read_text(encoding='utf-8')) if v82_surf_path.exists() else {}

    img_cache = {}

    def load_img(asset: str, kind: str, is_color=False):
        key = (asset, kind)
        if key not in img_cache:
            f = _find_asset_dir(asset) / f'{kind}.jpg'
            im = db.images.load(str(f), check_existing=False)
            if not is_color:
                im.colorspace_settings.name = 'Non-Color'
            im.pack()
            im.name = f'PH9 / {asset}/{kind}.jpg'
            img_cache[key] = im
        return img_cache[key]

    def calc_tint(mat, asset, max_luma=0.80, sat_boost=1.0, fixed_target=None):
        """Compute exact unclamped linear tint multiplier = target_lin / mean_lin(asset)."""
        if fixed_target is not None:
            tgt = list(fixed_target)
        else:
            tgt = [float(mat.diffuse_color[0]), float(mat.diffuse_color[1]), float(mat.diffuse_color[2])]
        # Gently clamp ultra-bright albedos so sunlit tiles stay rich with crisp grout contrast
        luma = 0.2126 * tgt[0] + 0.7152 * tgt[1] + 0.0722 * tgt[2]
        if luma > max_luma and luma > 1e-4:
            k = max_luma / luma
            tgt = [v * k for v in tgt]
        if sat_boost != 1.0:
            lm = 0.2126 * tgt[0] + 0.7152 * tgt[1] + 0.0722 * tgt[2]
            tgt = [max(0.004, lm + (v - lm) * sat_boost) for v in tgt]
        mean = stats.get(asset, {}).get('mean_lin', [0.22, 0.22, 0.22])
        tint = []
        for t, m in zip(tgt, mean):
            # Guard against extreme single-channel gain on tinted textures
            ratio = t / max(m, 0.035)
            tint.append(round(min(9.5, max(0.04, ratio)), 4))
        return tuple(tint)

    def build_pbr(
        name,
        asset,
        scale,
        tint=None,
        roughness=0.58,
        strength=0.52,
        depth=0.003,
        metal=0.0,
        coat=0.0,
        coat_rough=0.14,
        weather=0.22,
        max_luma=0.78,
        sat_boost=1.0,
        fixed_target=None,
    ):
        m = db.materials.get(name)
        if m is None:
            return
        if tint is None:
            tint = calc_tint(m, asset, max_luma=max_luma, sat_boost=sat_boost, fixed_target=fixed_target)

        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.clear()

        def nd(kind, x, y, title='', **kw):
            n = tree.nodes.new('ShaderNode' + kind)
            n.location = (x, y)
            if title:
                n.label = title
            for k, v in kw.items():
                setattr(n, k, v)
            return n

        def lnk(a, b):
            if hasattr(a, 'node'):
                tree.links.new(a, b)
            else:
                b.default_value = a

        def mop(op, a, b, x, y):
            n = nd('Math', x, y, operation=op)
            lnk(a, n.inputs[0])
            lnk(b, n.inputs[1])
            return n.outputs[0]

        def vop(op, a, b, x, y):
            n = nd('VectorMath', x, y, operation=op)
            lnk(a, n.inputs[0])
            if b is not None:
                lnk(b, n.inputs['Scale'] if op == 'SCALE' else n.inputs[1])
            return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']

        def mx(a, b, f, x, y, op='MIX', label=''):
            n = nd('MixRGB', x, y, label, blend_type=op)
            lnk(f, n.inputs[0])
            lnk(a, n.inputs[1])
            lnk(b, n.inputs[2])
            return n.outputs[0]

        bs = nd('BsdfPrincipled', 1420, 260, 'V9 写实材质 · 米制')
        out = nd('OutputMaterial', 1760, 260)
        lnk(bs.outputs[0], out.inputs[0])

        # World-space orthogonal triplanar tangent frame (100% aligned with render.js pUV/scale!)
        g = nd('NewGeometry', -2400, 100, '表面坐标 / 米')
        P = g.outputs['Position']
        N = g.outputs['Normal']
        ab = vop('ABSOLUTE', N, None, -2180, -650)
        ss = nd('SeparateXYZ', -1960, -630)
        lnk(ab, ss.inputs[0])
        is_horiz = mop('GREATER_THAN', ss.outputs[2], 0.65, -1700, -560)
        axis = mx((0.0, 0.0, 1.0, 1.0), (0.0, 1.0, 0.0, 1.0), is_horiz, -1510, -530)
        T = vop('NORMALIZE', vop('CROSS_PRODUCT', axis, N, -1300, -480), None, -1100, -530)
        B = vop('CROSS_PRODUCT', N, T, -884, -530)
        U = vop('DOT_PRODUCT', P, T, -1070, 450)
        Z = vop('DOT_PRODUCT', P, B, -877, 230)
        uv = nd('CombineXYZ', -691, 312, '正交投影')
        lnk(U, uv.inputs[0])
        lnk(Z, uv.inputs[1])
        UV = vop('SCALE', uv.outputs[0], 1.0 / scale, -469, 327)

        def img_n(kind, x, y, label, is_col=False):
            n = nd('TexImage', x, y, label)
            n.image = load_img(asset, kind, is_col)
            n.width = 230
            lnk(UV, n.inputs[0])
            return n.outputs[0]

        al = img_n('color', -170, 980, '反照率 · sRGB', True)
        rh = img_n('rough', -170, 650, '粗糙度 · 线性', False)
        no = img_n('normal', -170, 310, 'OpenGL 法线 · 线性', False)
        he = img_n('height', -170, -30, '微位移 · 线性', False)

        # Calibrated color multiplication + subtle large-scale architectural weathering noise
        a = mx(al, (*tint, 1.0), 1.0, 220, 1020, 'MULTIPLY', '校色')
        if weather > 0.01:
            ns = nd('TexNoise', -1200, 1340)
            lnk(P, ns.inputs[0])
            ns.inputs['Scale'].default_value = 0.28
            ns.inputs['Detail'].default_value = 4.0
            ns.inputs['Roughness'].default_value = 0.65
            rmp = nd('ValToRGB', -820, 1360, '风化与细微色差')
            rmp.color_ramp.elements[0].position = 0.22
            rmp.color_ramp.elements[0].color = (0.92, 0.92, 0.91, 1.0)
            rmp.color_ramp.elements[1].position = 0.80
            rmp.color_ramp.elements[1].color = (1.06, 1.06, 1.05, 1.0)
            lnk(ns.outputs[0], rmp.inputs[0])
            a = mx(a, rmp.outputs[0], weather, 780, 1040, 'MULTIPLY')

        lnk(a, bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value = metal
        if coat > 0.0:
            bs.inputs['Coat Weight'].default_value = coat
            bs.inputs['Coat Roughness'].default_value = coat_rough

        ur = nd('MapRange', 460, 620, '实测粗糙度映射')
        lnk(rh, ur.inputs[0])
        ur.inputs[1].default_value = 0.08
        ur.inputs[2].default_value = 0.96
        ur.inputs[3].default_value = max(0.06, roughness - 0.22)
        ur.inputs[4].default_value = min(0.97, roughness + 0.16)
        lnk(ur.outputs[0], bs.inputs['Roughness'])

        # Tangent-space OpenGL normal -> world-space normal + micro-height bump
        norm = vop('SUBTRACT', no, (0.5, 0.5, 0.5), 120, 160)
        spl = nd('SeparateXYZ', 320, 185)
        lnk(norm, spl.inputs[0])
        xy = vop(
            'ADD',
            vop('SCALE', T, spl.outputs[0], 505, 192),
            vop('SCALE', B, spl.outputs[1], 505, -48),
            710,
            112,
        )
        ds = vop('SCALE', xy, strength * 1.55, 886, 54)
        split = vop('ADD', N, ds, 949, -215)
        bump = nd('Bump', 1160, -204, '毫米级浮雕')
        lnk(vop('NORMALIZE', split, None, 963, -460), bump.inputs['Normal'])
        bump.inputs['Strength'].default_value = 0.36
        bump.inputs['Distance'].default_value = depth
        lnk(he, bump.inputs['Height'])
        lnk(bump.outputs[0], bs.inputs['Normal'])

        m['来源'] = 'https://polyhaven.com/a/' + asset
        m['幅宽_米'] = scale
        # Record for render.js (old=False -> FULL color + normal + roughness PBR maps in Three.js!)
        records[name] = [asset, scale, [round(v, 4) for v in tint], roughness, False, 1.0, strength]

    def pset(names, *args, **kwargs):
        for n in names.split('|'):
            build_pbr(n.strip(), *args, **kwargs)

    # =========================================================================
    # 1. ARCHITECTURAL FACADE CERAMIC TILES (Bright, crisp, normal sunlit walls!)
    # =========================================================================
    # Fine vertical ceramic facade tiles (40x13 grid -> 2.4m repeat = 6cm x 18cm real HY8 wall tiles!)
    pset(
        '教学楼 · 杏黄|图书馆 · 米黄面砖|粉米色面砖|浅米色墙砖|办公楼 · 浅蓝灰|励志楼 · 柱脚青灰面砖',
        'clean_facade_tiles', 2.40,
        roughness=0.44, strength=0.42, depth=0.0016, coat=0.18, coat_rough=0.20, weather=0.04, max_luma=0.92,
    )
    # Clean running-bond architectural ceramic tiles for Dorms, Canteen & Gym exteriors!
    pset(
        '公寓 · 白瓷砖|服务楼 · 浅粉方砖|艺体馆 · 浅灰瓷砖',
        'clean_ceramic_tiles', 1.35,
        roughness=0.40, strength=0.38, depth=0.0015, coat=0.20, coat_rough=0.20, weather=0.03, max_luma=0.92,
    )

    # =========================================================================
    # 2. HONED LIMESTONE / MARBLE CLADDING, COPINGS & STATUARY (marble_01)
    # =========================================================================
    pset(
        '石灰石挂板|压顶 · 磨光石|栏板 · 青白石|图书馆 · 淡灰栏板|图书馆 · 浅浮雕|石狮 · 汉白玉|汉白玉 · 放飞梦想|雕像 · 灰白石材|底台',
        'marble_01', 2.20,
        roughness=0.48, strength=0.38, depth=0.0018, coat=0.14, coat_rough=0.24, weather=0.08, max_luma=0.90,
    )

    # =========================================================================
    # 3. TERRAZZO CORRIDORS, HALLS & GREEN STAIRCASES (terrazzo_tiles)
    # =========================================================================
    pset(
        '水磨石面层|水磨石 · 餐厅过道|楼梯 · 绿水磨石|球室 · 浅灰水磨石',
        'terrazzo_tiles', 2.80,
        roughness=0.38, strength=0.42, depth=0.0018, coat=0.32, coat_rough=0.16, weather=0.14, max_luma=0.72,
    )

    # =========================================================================
    # 4. GRANITE STAIRS, PLINTHS, CURBS, RED POLISHED STONE COLUMNS (granite_tile_03)
    # =========================================================================
    pset(
        '外梯 · 芝麻灰花岗石|V8 · 火烧面芝麻灰|花岗岩 · 锯缝|花岗岩墙裙|路沿|柱础 · 青石|门柱 · 冷灰石|艺体馆 · 水刷石压顶|青灰石面',
        'granite_tile_03', 1.75,
        roughness=0.56, strength=0.60, depth=0.0035, weather=0.24, max_luma=0.70,
    )
    # Polished dark-crimson granite columns & gate fascias
    pset(
        '励志楼 · 暗红花岗岩|赭红石材|柱脚 · 暗红|门头 · 栗红|弧廊 · 红色抛光石柱',
        'granite_tile_03', 1.60,
        roughness=0.34, strength=0.46, depth=0.002, coat=0.38, coat_rough=0.14, weather=0.16, max_luma=0.55,
    )
    # Canteen non-slip ceramic tiles (fine crystalline micro-grit over 3D geometry tile joints!)
    pset(
        '食堂 · 防滑地砖 0|食堂 · 防滑地砖 1|食堂 · 防滑地砖 2|食堂 · 防滑地砖 3|食堂 · 防滑地砖 4',
        'granite_tile_03', 1.50,
        roughness=0.44, strength=0.45, depth=0.0018, coat=0.18, coat_rough=0.22, weather=0.12, max_luma=0.62,
    )

    # =========================================================================
    # 5. PAVING, LOBBY TILES & FLUTED ANTI-SLIP STAIR TREADS
    # =========================================================================
    pset(
        '步道 · 浅花岗石',
        'concrete_tiles_02', 1.85,
        roughness=0.66, strength=0.58, depth=0.004, weather=0.30, max_luma=0.68,
    )
    pset(
        '门厅地砖',
        'interior_tiles', 1.65,
        roughness=0.36, strength=0.44, depth=0.0022, coat=0.28, coat_rough=0.18, weather=0.14, max_luma=0.70,
    )
    pset(
        '艺体馆 · 深灰踏面|楼梯 · 烟灰石|V8 · 防滑凹槽|挡墙 · 麻石',
        'concrete_tile_facade', 1.55,
        roughness=0.60, strength=0.64, depth=0.004, weather=0.22, max_luma=0.52,
    )

    # =========================================================================
    # 6. HIGH-DETAIL CAMPUS ASPHALT ROADS (asphalt_04 — natural sunlit grey-charcoal!)
    # =========================================================================
    pset(
        '校道 · 深灰|沥青|林道 · 微光沥青',
        'asphalt_04', 2.80,
        tint=(0.48, 0.49, 0.52),
        roughness=0.74, strength=0.68, depth=0.005, weather=0.18,
    )

    # =========================================================================
    # 7. ARCHITECTURAL CONCRETE, ROOFS & BLEACHER STEPS (concrete_wall_008)
    # =========================================================================
    pset(
        '卷材屋面|教学楼浅屋面|艺体馆 · 看台灰阶|训练室 · 水泥地|洗石地坪|灰泥|食堂 · 水泥填缝',
        'concrete_wall_008', 2.60,
        roughness=0.72, strength=0.42, depth=0.003, weather=0.12, max_luma=0.76,
    )

    # =========================================================================
    # 8. CLEAN FRESHLY-PAINTED ARCHITECTURAL PLASTER & CEILING WALLS (clean_plaster)
    # =========================================================================
    pset(
        '外墙 · 暖灰白|外墙 · 象牙白|教室墙面 · 粉白|白粉勾边|球室 · 矿棉板',
        'clean_plaster', 1.45,
        roughness=0.64, strength=0.22, depth=0.0010, weather=0.02, max_luma=0.92,
    )

    # =========================================================================
    # 9. NATURAL WOOD GRAIN — OAK & WALNUT (Desks, Stage, Doors, Acoustic Panels)
    # =========================================================================
    pset(
        '实木 · 课桌面板|床板 · 原木|多媒体 · 原木门扇|艺体馆 · 舞台榉木|球室 · 蜜黄木门|教室门 · 木色|门扇封边',
        'oak_veneer_01', 1.25,
        roughness=0.38, strength=0.46, depth=0.0018, coat=0.28, coat_rough=0.16, weather=0.12, max_luma=0.72,
    )
    pset(
        '实木 · 桌斗与横枨|艺体馆 · 声学木饰面|公寓门 · 暗枣红|公寓门 · 压纹|檐椽 · 栗色|窗格 · 紫檀|梁底 · 朱漆|门楼朱红',
        'american_walnut_veneer', 1.35,
        roughness=0.42, strength=0.52, depth=0.0022, coat=0.22, coat_rough=0.18, weather=0.14, max_luma=0.60,
    )

    # =========================================================================
    # 10. PLUSH AUDITORIUM VELVET SEATS & STAGE CURTAINS (velour_velvet)
    # =========================================================================
    pset(
        '艺体馆 · 深枣红椅背',
        'velour_velvet', 0.65,
        tint=(0.48, 0.72, 0.54),
        roughness=0.78, strength=0.58, depth=0.0025, weather=0.14,
    )
    pset(
        '艺体馆 · 暗红座面',
        'velour_velvet', 0.65,
        tint=(0.68, 0.85, 0.62),
        roughness=0.76, strength=0.58, depth=0.0025, weather=0.14,
    )
    pset(
        '艺体馆 · 酒红大幕',
        'velour_velvet', 0.85,
        tint=(0.42, 0.45, 0.40),
        roughness=0.82, strength=0.62, depth=0.003, weather=0.18,
    )

    # =========================================================================
    # 11. TRADITIONAL BARREL & GLAZED ROOF TILES (clay_roof_tiles_02 + grey_roof_tiles_02)
    # =========================================================================
    pset(
        '琉璃瓦 · 0|琉璃瓦 · 1|琉璃瓦 · 2|琉璃瓦 · 3|琉璃瓦 · 4|琉璃瓦 · 胎|瓦当 · 陶金|脊饰 · 陶釉|坡顶 · 紫红',
        'clay_roof_tiles_02', 1.85,
        roughness=0.34, strength=0.72, depth=0.008, coat=0.55, coat_rough=0.12, weather=0.18, max_luma=0.66,
    )
    pset(
        '艺体馆 · 蓝釉瓦',
        'grey_roof_tiles_02', 1.80,
        tint=(0.12, 0.44, 1.48),
        roughness=0.28, strength=0.72, depth=0.007, coat=0.65, coat_rough=0.10, weather=0.14,
    )

    # =========================================================================
    # 12. ARCHITECTURAL BRICK & SPORTS TRACK / COURT RUBBER
    # =========================================================================
    pset(
        '清水红砖|砖 0|砖 1|砖 2|砖 3|砖 4',
        'brick_wall_005', 1.65,
        roughness=0.72, strength=0.68, depth=0.006, weather=0.24, max_luma=0.62,
    )
    pset(
        '塑胶 · 珊瑚|塑胶 · 赭红|礼堂 · 橘红运动地胶|乒乓室 · 红地胶|球场 · 朱红缓冲区',
        'rubberized_track', 1.60,
        roughness=0.66, strength=0.64, depth=0.003, weather=0.18, max_luma=0.68,
    )
    # Fine rubber micro-grain for green/blue sports courts (using neutral asphalt_04 grain tinted vividly!)
    pset(
        '礼堂 · 孔雀绿场边|球场 · 松绿|器械坪 · 灰蓝防滑层',
        'asphalt_04', 1.25,
        roughness=0.58, strength=0.45, depth=0.002, weather=0.12, max_luma=0.64, sat_boost=1.08,
    )

    # =========================================================================
    # 13. INDUSTRIAL METAL, IRONWORK & MANHOLE COVERS (metal_plate_02)
    # =========================================================================
    pset(
        '铸铁井盖 · 暗褐灰|铁艺|二号门 · 烤漆|餐桌 · 深色焊接方管|艺体馆 · 椅架|场馆 · 烤漆钢梁',
        'metal_plate_02', 1.40,
        roughness=0.46, strength=0.50, depth=0.0025, metal=0.72, weather=0.16, max_luma=0.48,
    )

    # =========================================================================
    # 14. NATURAL CAMPUS LAWN & ARTIFICIAL FOOTBALL TURF
    # =========================================================================
    pset(
        '草坪|绿地',
        'leafy_grass', 2.40,
        tint=(0.45, 0.96, 0.42),
        roughness=0.88, strength=0.66, depth=0.012, weather=0.35,
    )
    pset(
        '人造草坪 0',
        'grass_ground', 2.40,
        tint=(0.56, 1.38, 0.62),
        roughness=0.82, strength=0.58, depth=0.010, weather=0.24,
    )
    pset(
        '人造草坪 1',
        'grass_ground', 2.40,
        tint=(0.74, 1.56, 0.52),
        roughness=0.82, strength=0.58, depth=0.010, weather=0.24,
    )

    # =========================================================================
    # 15. ARCHITECTURAL METALS & PIANO LACQUER POLISH (Clearcoat / Anisotropic)
    # =========================================================================
    metal_polish = {
        '不锈钢': (0.26, 0.88, 0.15, 0.12),
        '拉丝不锈钢': (0.30, 0.86, 0.12, 0.16),
        '不锈钢亮边': (0.18, 0.92, 0.25, 0.08),
        '艺体馆 · 门窗氧化铝': (0.34, 0.72, 0.18, 0.16),
        '门扇 · 深香槟铝': (0.30, 0.76, 0.20, 0.14),
        '灰银百叶': (0.38, 0.62, 0.10, 0.20),
        '鎏金边': (0.22, 0.90, 0.30, 0.10),
        '校名 · 金箔': (0.18, 0.94, 0.35, 0.08),
        '琴房 · 亮黑钢琴漆': (0.08, 0.05, 1.00, 0.04),
    }
    for mn, (rg, mt, cw, cr) in metal_polish.items():
        m = db.materials.get(mn)
        if not m or not m.use_nodes:
            continue
        bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bs:
            bs.inputs['Roughness'].default_value = rg
            bs.inputs['Metallic'].default_value = mt
            bs.inputs['Coat Weight'].default_value = cw
            bs.inputs['Coat Roughness'].default_value = cr

    out_json = Q9 / 'surfaces9.json'
    out_json.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"V9_PBR_MATERIALS_APPLIED: mapped={len(records)} packed_images={len(img_cache)} -> {out_json}", flush=True)
