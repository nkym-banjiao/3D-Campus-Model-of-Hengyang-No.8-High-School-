"""V10 Wave 2: Complete Stadium Grandstand, Bleachers, Under-Stand Training Rooms & Courts Overhaul.

Fixes all 6 stadium issues found in Round 1 visual audit (audit_01..05):
  [S1] Replace rough red-brick rostrum stairs with architectural granite/limestone; remove misplaced
       window-front step boxes and add crisp entry steps directly in front of both green doors;
       upgrade both ground-floor green doors (fixing tree-leaf material!) & upper back-wall doors
       with frames, handles & transoms; smooth stair-to-rostrum balustrade transitions.
  [S2] Add complete tubular stainless safety guardrails along all 4 exposed bleacher side drops
       (left/right of rostrum + West/East outer ends) and continuous top-row rear guardrail.
  [S3] Relocate the 3 flagpoles off the blue seats onto a dedicated parapet plinth with sculpted
       waved 3D red flags & gold finials; add steel A-frame support brackets behind all 8 rooftop
       slogan boards ('不忘初心' / '牢记使命').
  [S4] Swing open the 4 blocking right door leaves on under-stand Training Rooms ('训练室'),
       add clean aluminum frames/handles and bright interior AREA lighting so rooms aren't dark caves.
  [S5] Furnish central rostrum balcony with crimson-draped leadership table, 7 chairs, speaker
       lectern with mic, PA column speakers on canopy pillars, and column base plinth collars.
  [S6] Tune stadium court chain-link fence ('护网 · 墨绿') to authentic vibrant PE stadium green.
"""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector as V, Matrix

V9_SRC = str(Path(__file__).resolve().parents[2] / 'V9_建模工作稿' / '02_源工程')
if V9_SRC not in sys.path:
    sys.path.insert(0, V9_SRC)

from v9_geom import MeshBuilder, get_mat, one_obj


def _start_bm(o):
    if o.data.users > 1:
        o.data = o.data.copy()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    return bm


def _finish_bm(o, bm):
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def _ensure_mat_slot(obj, mat):
    for idx, m in enumerate(obj.data.materials):
        if m == mat:
            return idx
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def _add_railing_run(mb, p0, p1, h_rail=1.08, post_step=1.45, mat=None):
    """Build a crisp architectural tubular stainless guardrail from p0=(x,y,z) to p1=(x,y,z)."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    L = math.hypot(dx, dy)
    if L < 0.05:
        return
    # Top rail & mid rail (two continuous bars)
    for rz, thick in ((h_rail, 0.052), (h_rail * 0.52, 0.032), (0.14, 0.028)):
        a = (p0[0], p0[1], p0[2] + rz)
        b = (p1[0], p1[1], p1[2] + rz)
        mb.span(a, b, thick, thick, mat)
    # Vertical balusters
    n_p = max(2, int(round(L / post_step)) + 1)
    for i in range(n_p):
        t = i / (n_p - 1)
        px = p0[0] + dx * t
        py = p0[1] + dy * t
        pz = p0[2] + dz * t
        mb.box(px, py, pz + h_rail * 0.5, 0.044, 0.044, h_rail, mat)
        mb.box(px, py, pz + 0.015, 0.09, 0.09, 0.03, mat)


def _add_waved_flag(mb, x0, y0, z_bot, w=1.22, h=0.80, mat=None):
    """Build a gently sin-waved 3D cloth flag flying from pole at (x0, y0) toward +X."""
    nx, nz = 12, 4
    verts = []
    for iz in range(nz + 1):
        vz = z_bot + h * iz / nz
        for ix in range(nx + 1):
            t = ix / nx
            vx = x0 + w * t
            # Gentle S-wave flutter increasing away from pole
            amp = 0.095 * (t ** 1.15)
            vy = y0 + amp * math.sin(t * 2.3 * math.pi + iz * 0.18)
            verts.append((vx, vy, vz))
    # Give slight 1.2cm double-sided thickness so both sides shade cleanly
    n_front = len(verts)
    for vx, vy, vz in list(verts):
        verts.append((vx, vy + 0.012, vz))
    faces = []
    for iz in range(nz):
        for ix in range(nx):
            a = iz * (nx + 1) + ix
            b = a + 1
            c = a + (nx + 1) + 1
            d = a + (nx + 1)
            faces.append((a, b, c, d))
            fa = n_front + a
            fb = n_front + b
            fc = n_front + c
            fd = n_front + d
            faces.append((fa, fd, fc, fb))
    mb.add(verts, faces, mat)


def apply_v10_stadium_overhaul():
    col_name = '50  V10 | 路面看台教室全校精修'
    gs = one_obj('主席台 · 钢网架、五环、标语与双侧楼梯')
    tr = one_obj('看台下 · 训练室、连续采光窗与四处敞门')

    mat_stone = get_mat('步道 · 浅花岗石')
    mat_tread = get_mat('V8 · 火烧面芝麻灰', 'A9A7A0', 0.65)
    mat_granite = get_mat('挡墙 · 麻石')
    mat_limestone = get_mat('石灰石挂板')
    mat_steel = get_mat('不锈钢')
    mat_steel_hi = get_mat('不锈钢亮边')
    mat_iron = get_mat('铁艺')
    mat_frame = get_mat('灰银百叶')
    mat_green_door = get_mat('教室门 · 走廊绿漆')
    mat_glass = get_mat('平板玻璃 · 透光')
    mat_wood = get_mat('实木 · 课桌面板')
    mat_wood_dk = get_mat('实木 · 桌斗与横枨')
    mat_red_cloth = get_mat('看台横幅 · 正红')
    mat_flag = get_mat('宣传牌 · 正红')
    mat_gold = get_mat('校名 · 金箔')
    mat_white = get_mat('外墙 · 暖灰白')
    mat_chair = get_mat('艺体馆 · 暗红座面')
    mat_led = get_mat('灯光 · 日光灯')

    # =========================================================================
    # 1. SURGICAL MESH CLEANUP INSIDE '主席台 · 钢网架、五环、标语与双侧楼梯'
    # =========================================================================
    idx_granite = _ensure_mat_slot(gs, mat_granite)
    idx_limestone = _ensure_mat_slot(gs, mat_limestone)
    idx_green_door = _ensure_mat_slot(gs, mat_green_door)
    bm = _start_bm(gs)
    mats_gs = [m.name if m else '' for m in gs.data.materials]

    rm_gs = []
    brick_reassigned = 0
    door_reassigned = 0
    for f in bm.faces:
        c = f.calc_center_median()
        mn = mats_gs[f.material_index] if f.material_index < len(mats_gs) else ''
        # [S1A] Replace raw rough red brick on stair cheeks/risers with sleek architectural granite/limestone
        if mn == '清水红砖':
            f.material_index = idx_limestone if abs(f.normal.y) > 0.5 else idx_granite
            brick_reassigned += 1
            continue
        # [S1C] Replace tree-leaf material '香樟 · 5' on the two ground-floor green doors with real painted steel green
        if mn == '香樟 · 5':
            f.material_index = idx_green_door
            door_reassigned += 1
            continue
        # [S1B] Delete the 2 misplaced small white 2-step concrete blocks sitting awkwardly in front of the far-left & far-right windows
        #       (X in [-11.8, -9.4] or [+9.4, +11.8], Y in [45.0, 47.2], Z < 0.60)
        if mn in ('步道 · 浅花岗石', '白粉勾边', '石灰石挂板') and 9.2 <= abs(c.x) <= 12.1 and 45.2 <= c.y <= 47.12 and c.z < 0.65:
            rm_gs.append(f)
            continue
        # [S3A] Delete the 3 seat-piercing flagpoles (X in [-18.1, -13.9], Y in [47.7, 48.5], Z > 3.1),
        #       their stiff plastic flag plates, and their buried bases inside the blue seats!
        if -18.2 <= c.x <= -13.8 and 47.70 <= c.y <= 48.50 and c.z > 3.15 and mn in ('宣传牌 · 正红', '不锈钢', '步道 · 浅花岗石', '校名 · 金箔'):
            rm_gs.append(f)
            continue
    if rm_gs:
        bmesh.ops.delete(bm, geom=rm_gs, context='FACES')
    _finish_bm(gs, bm)
    print(f"V10_STADIUM_GS: brick->{brick_reassigned}f, green_door->{door_reassigned}f, deleted_old_steps_and_flags={len(rm_gs)}f", flush=True)

    # =========================================================================
    # 2. CLEAN MISPLACED WINDOW STEPS & SWING OPEN ALL 4 TRAINING ROOM RIGHT DOOR LEAVES IN '看台下'
    # =========================================================================
    bm_tr = _start_bm(tr)
    mats_tr = [m.name if m else '' for m in tr.data.materials]
    # [S1B] Delete the 32 misplaced 2-step concrete blocks sitting in front of the outer ground-floor windows!
    rm_tr_steps = [
        f for f in bm_tr.faces
        if f.material_index < len(mats_tr) and mats_tr[f.material_index] == '步道 · 浅花岗石'
        and abs(f.calc_center_median().x) <= 12.4 and 46.20 <= f.calc_center_median().y <= 47.38
        and f.calc_center_median().z < 0.65
    ]
    if rm_tr_steps:
        bmesh.ops.delete(bm_tr, geom=rm_tr_steps, context='FACES')
        print(f"V10_STADIUM_TR: deleted {len(rm_tr_steps)} misplaced window-front step faces", flush=True)
    # [S4] Cleanly DELETE the 4 closed right door leaves (glass + inner mullions) from '看台下'
    #      (avoiding any shared-vertex diagonal stretch!) and build crisp inward-open framed door leaves in V10!
    rm_tr_door = []
    for lo, hi in ((-52.45, -50.70), (-22.70, -20.95), (22.55, 24.30), (52.30, 54.05)):
        for f in bm_tr.faces:
            mn = mats_tr[f.material_index] if f.material_index < len(mats_tr) else ''
            if mn not in ('走廊蓝窗', '灰银百叶', '不锈钢', '不锈钢亮边', '平板玻璃 · 透光'):
                continue
            c = f.calc_center_median()
            if lo <= c.x <= hi and 47.38 <= c.y <= 47.65 and 0.16 <= c.z <= 2.30:
                rm_tr_door.append(f)
    if rm_tr_door:
        bmesh.ops.delete(bm_tr, geom=list(set(rm_tr_door)), context='FACES')
    _finish_bm(tr, bm_tr)
    print(f"V10_STADIUM_TR: cleanly removed {len(set(rm_tr_door))} closed right-door faces from 看台下", flush=True)

    # =========================================================================
    # 3. BUILD NEW ARCHITECTURAL DETAILS IN EXACT GRANDSTAND LOCAL FRAME!
    # =========================================================================
    mb = MeshBuilder(col_name)

    # [S1B & S1C] Ground-floor green double doors (X = ±8.06, Y = 47.18):
    #             crisp 2-step flamed granite entry threshold DIRECTLY in front of the doors + door frames + stainless pull handles!
    for sx in (-8.06, 8.06):
        # 2-step granite threshold cleanly aligned to the door width (2.30m wide)
        mb.platform(sx - 1.18, sx + 1.18, 46.50, 47.22, 0.10, 0.18, mat_tread)
        mb.platform(sx - 1.18, sx + 1.18, 46.84, 47.24, 0.18, 0.18, mat_stone)
        # Outer anodized aluminum door frame + transom + center meeting stile
        mb.box(sx - 0.98, 47.12, 1.44, 0.09, 0.14, 2.74, mat_frame)
        mb.box(sx + 0.98, 47.12, 1.44, 0.09, 0.14, 2.74, mat_frame)
        mb.box(sx, 47.12, 2.80, 2.04, 0.14, 0.10, mat_frame)
        mb.box(sx, 47.12, 2.26, 1.92, 0.12, 0.07, mat_frame)
        mb.box(sx, 47.10, 1.18, 0.05, 0.08, 2.16, mat_frame)
        # Stainless pull handles & bottom kickplates on both leaves
        for hx in (sx - 0.14, sx + 0.14):
            mb.box(hx, 47.06, 1.18, 0.025, 0.06, 0.42, mat_steel_hi)
            mb.box(hx, 47.09, 1.36, 0.025, 0.05, 0.025, mat_steel_hi)
            mb.box(hx, 47.09, 1.00, 0.025, 0.05, 0.025, mat_steel_hi)
        mb.box(sx, 47.10, 0.24, 1.88, 0.03, 0.22, mat_steel)

    # [S1C] Upper rostrum back-wall double doors (X = ±10.07, Y = 54.60, Z = 3.35..5.67):
    #       add crisp silver aluminum perimeter frames, threshold sills & stainless pull handles!
    for sx in (-10.07, 10.07):
        mb.box(sx, 54.56, 3.37, 2.48, 0.16, 0.06, mat_stone)
        mb.box(sx - 1.22, 54.58, 4.52, 0.08, 0.12, 2.34, mat_frame)
        mb.box(sx + 1.22, 54.58, 4.52, 0.08, 0.12, 2.34, mat_frame)
        mb.box(sx, 54.58, 5.69, 2.52, 0.12, 0.09, mat_frame)
        mb.box(sx, 54.56, 4.52, 0.05, 0.08, 2.28, mat_frame)
        for hx in (sx - 0.12, sx + 0.12):
            mb.box(hx, 54.50, 4.42, 0.025, 0.07, 0.44, mat_steel_hi)

    # [S1D] Smooth INLINE stainless handrail connecting both stair outer rails (|X|=12.10, Y=45.26)
    #       STRAIGHT onto the cantilevered Rostrum front rail (|X|=11.64, Y=45.32) — ZERO blocking bar across stair top!
    #       Plus crisp white architectural ceiling soffit under the cantilevered Rostrum balcony (Y in [45.21, 47.25])!
    mb.box(0.0, 46.23, 3.09, 24.40, 2.04, 0.32, mat_white)
    for side in (-1.0, 1.0):
        # Flush granite threshold strip bridging stair top (|X|=12.08) seamlessly onto Rostrum deck (Z=3.34)
        mb.platform(min(side * 11.95, side * 12.15), max(side * 11.95, side * 12.15), 45.21, 47.22, 3.34, 0.24, mat_stone)
        # Straight inline rail splice along front edge ONLY (leaving full 1.90m stair width 100% OPEN onto Rostrum!)
        _add_railing_run(mb, (side * 12.10, 45.26, 3.34), (side * 11.64, 45.35, 3.34), h_rail=1.02, post_step=0.6, mat=mat_steel)
        # Short rear rail splice connecting stair inner top post (|X|=12.26, Y=47.08) back to Grandstand Corridor front rail (Y=47.48)
        _add_railing_run(mb, (side * 12.26, 47.08, 3.34), (side * 12.26, 47.48, 2.82), h_rail=1.00, post_step=0.6, mat=mat_steel)

    # [S2] Complete safety tubular stainless guardrails along ALL 4 exposed bleacher side drops + rear top-row parapet!
    #      Bleachers shifted +2.30m Y for the 2.48m Elevated Grandstand Front Corridor (Y in [47.46, 49.95])
    #      and now rake smoothly from (Y=49.95, Z=2.96) up to (Y=58.88, Z=6.91) — leaving the corridor entries at X=±12.0 WIDE OPEN!
    for x_edge in (-62.55, -12.48, 12.48, 62.55):
        _add_railing_run(mb, (x_edge, 49.95, 3.10), (x_edge, 58.88, 6.94), h_rail=1.08, post_step=1.48, mat=mat_steel)
    # Continuous rear top-row safety guardrail along BOTH West & East bleachers
    _add_railing_run(mb, (-62.55, 58.88, 6.94), (-12.48, 58.88, 6.94), h_rail=1.08, post_step=2.0, mat=mat_steel)
    _add_railing_run(mb, (12.48, 58.88, 6.94), (62.55, 58.88, 6.94), h_rail=1.08, post_step=2.0, mat=mat_steel)

    # [S3A] REAL-WORLD GROUND-LEVEL 3-POLE CEREMONIAL FLAG DAIS (matching 看台近景.jpg!):
    #       Stands ON THE GROUND (Z=0.00 -> 0.42m) in front of the Left Yellow Bleachers (X in [-38.10, -33.10],
    #       Y in [45.65, 46.85], strictly behind track drainage ditch Y=45.34 & in front of grandstand wall Y=47.15,
    #       dead-center between Training Room doors at X=-52.38 and X=-22.62 — ZERO poles on the grandstand!)
    mb.platform(-38.20, -33.00, 45.62, 46.90, 0.22, 0.24, mat_granite)
    mb.platform(-37.90, -33.30, 45.78, 46.74, 0.42, 0.22, mat_stone)
    # Crisp low stainless perimeter rail along front edge of ground flag dais
    _add_railing_run(mb, (-38.05, 45.70, 0.22), (-33.15, 45.70, 0.22), h_rail=0.72, post_step=1.25, mat=mat_steel)
    for px, pole_h in ((-37.10, 10.95), (-35.60, 12.15), (-34.10, 10.95)):
        # Ground granite pole plinth collar
        mb.box(px, 46.26, 0.56, 0.30, 0.30, 0.28, mat_stone)
        # Tall tapered stainless steel flagpole rising from ground dais up above bleachers!
        r_b, r_t = 0.068, 0.036
        z0_p, z1_p = 0.68, 0.68 + pole_h
        n_c = 10
        p_verts = []
        for k in range(n_c):
            a = 2.0 * math.pi * k / n_c
            p_verts.append((px + r_b * math.cos(a), 46.26 + r_b * math.sin(a), z0_p))
        for k in range(n_c):
            a = 2.0 * math.pi * k / n_c
            p_verts.append((px + r_t * math.cos(a), 46.26 + r_t * math.sin(a), z1_p))
        p_faces = [(k, (k + 1) % n_c, n_c + (k + 1) % n_c, n_c + k) for k in range(n_c)]
        mb.add(p_verts, p_faces, mat_steel_hi)
        # Golden finial sphere atop pole
        mb.box(px, 46.26, z1_p + 0.08, 0.13, 0.13, 0.13, mat_gold)
        # Gently waved 3D cloth red flag ('红旗') flying gracefully toward +X
        _add_waved_flag(mb, px + 0.04, 46.26, z1_p - 0.96, w=1.45, h=0.94, mat=mat_flag)

    # [S3B] Galvanized steel rear A-frame truss brackets behind ALL 8 giant rooftop slogan boards ('不忘初心' / '牢记使命')
    #       Shifted +2.30m Y to match the relocated rear bleacher parapet (Y = 59.22)!
    for sx in (-50.56, -42.14, -33.72, -25.30, 25.30, 33.72, 42.14, 50.56):
        # Rear backing frame + 2 heavy H-posts + 2 diagonal back-braces anchored at Y=59.55, Z=6.60
        for dx_p in (-1.05, 1.05):
            mb.box(sx + dx_p, 59.22, 7.95, 0.09, 0.09, 3.10, mat_iron)
            mb.span((sx + dx_p, 59.22, 9.25), (sx + dx_p, 59.95, 6.65), 0.07, 0.07, mat_iron)
            mb.box(sx + dx_p, 59.60, 6.65, 0.12, 0.85, 0.09, mat_iron)
        for z_h in (7.20, 8.85):
            mb.box(sx, 59.22, z_h, 2.55, 0.06, 0.07, mat_iron)

    # [S4] Under-Stand Training Rooms ('训练室') doorway anodized frames, bright ceiling LED panels & equipment benches
    for dc in (-52.38, -22.62, 22.62, 52.38):
        # Clean anodized aluminum outer doorway frame & threshold
        mb.box(dc - 1.62, 47.42, 1.25, 0.09, 0.16, 2.24, mat_frame)
        mb.box(dc + 1.62, 47.42, 1.25, 0.09, 0.16, 2.24, mat_frame)
        mb.box(dc, 47.42, 2.34, 3.32, 0.16, 0.09, mat_frame)
        # Clean brand-new inward-open right glass door leaf (swung 82 deg inward at X = dc + 1.56, Y = 47.46..48.95)
        mb.box(dc + 1.52, 48.20, 1.24, 0.06, 1.48, 2.12, mat_frame)
        mb.box(dc + 1.52, 48.20, 1.58, 0.03, 1.32, 1.24, mat_glass)
        mb.box(dc + 1.52, 48.20, 0.56, 0.05, 1.34, 0.72, mat_stone)
        mb.box(dc + 1.47, 48.80, 1.15, 0.03, 0.05, 0.36, mat_steel_hi)
        # Bright ceiling LED light panels inside each training room bay (flush under Z=2.54 corridor slab!)
        for dx_l in (-2.4, 0.0, 2.4):
            for y_l in (49.2, 52.4):
                mb.box(dc + dx_l, y_l, 2.50, 1.15, 0.32, 0.05, mat_led)
        # Neat timber training bench & athletic hurdle/mat rack inside
        mb.box(dc - 1.6, 51.2, 0.44, 2.20, 0.42, 0.06, mat_wood)
        for lx in (-0.95, 0.95):
            mb.box(dc - 1.6 + lx, 51.2, 0.21, 0.07, 0.36, 0.42, mat_iron)

    # [S5] Central Rostrum Balcony Furnishing + Column Base Plinth Collars + PA Speakers!
    #      Rostrum deck sits at Z = 3.34, X in [-12.0, +12.0], Y in [46.5, 54.5]
    z_deck = 3.34
    # 5A. Exact column base plinth collars & PA column speakers mounted DEAD CENTER on the two actual canopy columns (X=±10.80, Y=50.77)!
    for cx in (-10.80, 10.80):
        mb.box(cx, 50.77, z_deck + 0.18, 0.72, 0.72, 0.36, mat_granite)
        mb.box(cx, 50.77, z_deck + 0.38, 0.78, 0.78, 0.06, mat_stone)
        # White PA column speaker bracketed directly onto the front face of the round column (Y=50.45) facing track!
        mb.box(cx, 50.46, 7.65, 0.24, 0.24, 0.95, mat_white)
        mb.box(cx, 50.33, 7.65, 0.18, 0.04, 0.82, mat_frame)
        mb.box(cx, 50.62, 7.85, 0.08, 0.18, 0.06, mat_steel)
        mb.box(cx, 50.62, 7.45, 0.08, 0.18, 0.06, mat_steel)

    # 5B. Crimson-draped leadership table (8.4m wide, centered at X=0, Y=49.5) + microphones + 7 executive chairs!
    mb.box(0.0, 49.55, z_deck + 0.40, 8.40, 0.92, 0.78, mat_red_cloth)
    mb.box(0.0, 49.55, z_deck + 0.79, 8.44, 0.96, 0.035, mat_red_cloth)
    # Subtle gold front trim hem along table skirt
    mb.box(0.0, 49.08, z_deck + 0.10, 8.42, 0.02, 0.05, mat_gold)
    for i_c in range(7):
        cx = -3.45 + i_c * 1.15
        # Table microphone + base
        mb.box(cx, 49.30, z_deck + 0.82, 0.10, 0.12, 0.03, mat_iron)
        mb.span((cx, 49.30, z_deck + 0.83), (cx, 49.52, z_deck + 1.06), 0.014, 0.014, mat_iron)
        # Conference chair behind table (Y = 50.45)
        mb.box(cx, 50.45, z_deck + 0.44, 0.48, 0.46, 0.07, mat_chair)
        mb.box(cx, 50.68, z_deck + 0.76, 0.46, 0.07, 0.56, mat_chair)
        for lx in (-0.20, 0.20):
            for ly in (-0.19, 0.19):
                mb.box(cx + lx, 50.45 + ly, z_deck + 0.22, 0.035, 0.035, 0.44, mat_steel)

    # 5C. Wood-and-aluminum Speaker Lectern / Podium at X = -5.65, Y = 48.20
    mb.box(-5.65, 48.20, z_deck + 0.56, 0.78, 0.54, 1.12, mat_wood_dk)
    mb.box(-5.65, 48.18, z_deck + 1.14, 0.88, 0.62, 0.06, mat_wood)
    mb.box(-5.65, 47.92, z_deck + 0.60, 0.62, 0.03, 0.92, mat_wood)
    mb.span((-5.65, 48.10, z_deck + 1.17), (-5.65, 48.28, z_deck + 1.44), 0.015, 0.015, mat_iron)

    # Flush our new stadium object & align its transform identically to '主席台'!
    new_st = mb.flush('V10 · 操场主席台与看台精修构件')
    new_st.location = gs.location.copy()
    new_st.rotation_euler = gs.rotation_euler.copy()
    new_st.scale = gs.scale.copy()

    # =========================================================================
    # 4. ADD 4 WARM-WHITE INTERIOR AREA LIGHTS INSIDE UNDER-STAND TRAINING ROOMS
    # =========================================================================
    col_obj = bpy.data.collections.get(col_name) or bpy.context.scene.collection
    for old_l in [o for o in list(bpy.data.objects) if o.name.startswith('V10 · 训练室补光')]:
        bpy.data.objects.remove(old_l, do_unlink=True)
    mw_gs = gs.matrix_world
    for idx_l, dc in enumerate((-52.38, -22.62, 22.62, 52.38), start=1):
        ld = bpy.data.lights.new(f'V10 · 训练室补光.{idx_l:02d}', type='AREA')
        ld.energy = 420.0
        ld.shape = 'RECTANGLE'
        ld.size = 4.5
        ld.size_y = 2.4
        ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f'V10 · 训练室补光.{idx_l:02d}', ld)
        lo.location = mw_gs @ V((dc, 50.6, 2.45))
        lo.rotation_euler = (0.0, 0.0, gs.rotation_euler.z)
        col_obj.objects.link(lo)

    # =========================================================================
    # 5. [S6] TUNE COURT CHAIN-LINK FENCE MATERIAL ('护网 · 墨绿') TO CRISP PE GREEN
    # =========================================================================
    fm = bpy.data.materials.get('护网 · 墨绿')
    if fm and fm.use_nodes:
        bsdf = next((n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf and len(bsdf.inputs['Base Color'].links) == 0:
            bsdf.inputs['Base Color'].default_value = (0.038, 0.195, 0.105, 1.0)
            bsdf.inputs['Roughness'].default_value = 0.36
            bsdf.inputs['Metallic'].default_value = 0.18

    bpy.context.view_layer.update()
    print("V10_WAVE2_STADIUM_COMPLETE", flush=True)
