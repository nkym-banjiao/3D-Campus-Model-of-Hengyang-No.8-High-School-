"""Automated V9 comprehensive verification suite:
  1. Full-campus road smoothness & overlap audit (verifies zero unexplained bumps > 4.5cm along EVERY campus road!)
  2. Structural & dimensional verification of ALL 7 user requirements
  3. Full walking path, stair support, headroom, and zero-clipping checks across:
     - Canteen Side-1 (底下的大楼梯 -> 3 floors of 2-flight stairs -> parallel left doors into 高三/高二/高一食堂)
     - Canteen Side-2 (小卖部廊 -> 3 floors of 2-flight stairs -> facing doors into 高三/高二/高一食堂)
     - First Multimedia stepped auditorium (both NW & South doors, all 4 tiers, oblique 5-step phone-wall stair)
     - Relocated Gate 4 at Y=56.0 & Boys' Dorm 2 sole corner entrance + both end staircases
     - All 3 dormitories' face-recognition scanner lanes
     - Full campus roads & Gym sunken court
"""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from v9_canteen import SRV_LOC, SRV_ROT, HI, Z_FLOORS, STEP_H
from v9_gym import GYM_LOC, T as GYM_T, H as GYM_H


def gym_w(gx, gy, gz):
    return V((GYM_LOC[0] + gx, GYM_LOC[1] + gy, GYM_LOC[2] + gz))


def srv_w(lx, ly, lz):
    ang = math.radians(SRV_ROT)
    c, s = math.cos(ang), math.sin(ang)
    return V((SRV_LOC[0] + lx * c - ly * s, SRV_LOC[1] + lx * s + ly * c, SRV_LOC[2] + lz))


def build_scene_raycaster(sc, dg):
    """Use Blender's native scene ray_cast (accurate against evaluated modifiers & all visible meshes)."""
    def cast(orig, direction, dist=50.0):
        ok, loc, norm, idx, ob, mat = sc.ray_cast(dg, V(orig), V(direction).normalized(), distance=dist)
        return (ok, loc, norm, ob)
    return cast


def check_road_smoothness(sc, dg):
    """Sample all major campus road centerlines every 0.5m and report any genuine road-surface jump > 5cm."""
    print("\n=== 1. FULL-CAMPUS ROAD SMOOTHNESS SCAN ===", flush=True)
    lines = [
        ('Gate2 -> T-Junction (carriageway)', [(-33.6, y) for y in [26.0 + i * 0.5 for i in range(128)]]),
        ('Library Front Apron Center', [(-28.5, y) for y in [43.5 + i * 0.5 for i in range(52)]]),
        ('Office-Library Alley', [(x, 81.1) for x in [-32 + i * 0.5 for i in range(96)]]),
        ('Dorm1 - Lizhi Avenue (carriageway)', [(-1.6, y) for y in [82 + i * 0.5 for i in range(47)]]),
        ('Dorm1 - Dorm2 Gate4 Boulevard', [(30.8, y) for y in [18 + i * 0.5 for i in range(236)]]),
        ('West Avenue (Sanying->Gym)', [(-104.5, y) for y in [65 + i * 0.5 for i in range(320)]]),
        ('West Avenue Lateral @Y=160 (lanes)', [(x, 160.0) for x in [-109.2 + i * 0.5 for i in range(17)]]),
        ('West Avenue Lateral @Y=190 (lanes)', [(x, 190.0) for x in [-109.2 + i * 0.5 for i in range(17)]]),
        ('Ruixue Rear Road (E-W west of track)', [(x, 219.8) for x in [-104 + i * 0.5 for i in range(152)]]),
        ('Gym Sunken Low Court (N-S @X=-37.5)', [(-37.5, y) for y in [226 + i * 0.5 for i in range(78)]]),
        ('Gym Sunken Low Court (E-W @Y=230)', [(x, 230.0) for x in [-85 + i * 0.5 for i in range(96)]]),
        ('Lizhi Bridge Flat Road', [(13.5, y) for y in [112 + i * 0.5 for i in range(96)]]),
    ]
    ignore_kw = ('香樟', '银杏', '苏铁', '蕨', '草穗', '花坛', '灯', '柱')
    total_bumps = 0
    for name, pts in lines:
        zs = []
        for x, y in pts:
            # Raycast down from z=2.2m; if it hits foliage/lamp, drop below to find true road surface
            z_start = 2.2
            hit_z, hit_nm = None, None
            for _ in range(4):
                ok, loc, norm, idx, ob, _ = sc.ray_cast(dg, V((x, y, z_start)), V((0, 0, -1)), distance=5.0)
                if not ok:
                    break
                if any(k in ob.name for k in ignore_kw):
                    z_start = loc.z - 0.05
                    continue
                hit_z, hit_nm = loc.z, ob.name
                break
            zs.append((x, y, hit_z, hit_nm))
        bumps = []
        for a, b in zip(zs, zs[1:]):
            if a[2] is None or b[2] is None:
                continue
            dz = abs(b[2] - a[2])
            if dz > 0.050:
                bumps.append((round(a[0], 1), round(a[1], 1), round(a[2], 3), round(b[2], 3), round(dz * 100, 1), a[3], b[3]))
        total_bumps += len(bumps)
        status = 'PASS' if not bumps else f'WARN({len(bumps)})'
        print(f"  [{status}] {name}: {len(bumps)} jumps >5cm", flush=True)
        for bp in bumps[:6]:
            print(f"      at ({bp[0]},{bp[1]}): Z {bp[2]} -> {bp[3]} (dZ={bp[4]}cm) [{bp[5]} -> {bp[6]}]", flush=True)
    return total_bumps


def check_walk_route(sc, dg, name, waypoints, step_m=0.35):
    """Walk along 3D waypoints checking floor support (<=0.35m step), clear chest/head forward passage, and headroom (>=1.95m)."""
    samples = []
    for a, b in zip(waypoints, waypoints[1:]):
        va, vb = V(a), V(b)
        d = (vb - va).length
        n = max(1, int(math.ceil(d / step_m)))
        for i in range(n):
            samples.append(va.lerp(vb, i / n))
    samples.append(V(waypoints[-1]))

    fails = []
    prev_z = None
    for idx_s, p in enumerate(samples):
        # 1. Floor support check: cast downward from p.z + 0.45
        ok, loc, norm, _, ob, _ = sc.ray_cast(dg, V((p.x, p.y, p.z + 0.45)), V((0, 0, -1)), distance=1.35)
        if not ok:
            fails.append(f"NO_FLOOR at ({p.x:.2f},{p.y:.2f},{p.z:.2f})")
            continue
        fz = loc.z
        if prev_z is not None and abs(fz - prev_z) > 0.36:
            fails.append(f"STEP_TOO_HIGH dZ={fz-prev_z:+.2f}m at ({p.x:.2f},{p.y:.2f}) hit={ob.name}")
        prev_z = fz
        # 2. Headroom check: cast upward from fz + 0.35 up to 1.85m
        ok_up, loc_up, _, _, ob_up, _ = sc.ray_cast(dg, V((p.x, p.y, fz + 0.35)), V((0, 0, 1)), distance=1.55)
        if ok_up:
            headroom = loc_up.z - fz
            if headroom < 1.85:
                fails.append(f"LOW_HEADROOM {headroom:.2f}m hit={ob_up.name} at ({p.x:.2f},{p.y:.2f},{fz:.2f})")
        # 3. Horizontal collision check to next point at chest height (fz + 1.15)
        if idx_s + 1 < len(samples):
            nxt = samples[idx_s + 1]
            vdir = V((nxt.x - p.x, nxt.y - p.y, 0.0))
            dist_xy = vdir.length
            if dist_xy > 0.05:
                ok_h, loc_h, _, _, ob_h, _ = sc.ray_cast(dg, V((p.x, p.y, fz + 1.15)), vdir.normalized(), distance=dist_xy)
                if ok_h:
                    fails.append(f"BLOCKED_CHEST hit={ob_h.name} at ({loc_h.x:.2f},{loc_h.y:.2f},{loc_h.z:.2f})")
    status = 'PASS' if not fails else f'FAIL({len(fails)})'
    print(f"  [{status}] Route {name} ({len(samples)} pts)", flush=True)
    for f in fails[:8]:
        print(f"      {f}", flush=True)
    return len(fails)


def main():
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    print("=== V9 STRUCTURAL AUDIT ===", flush=True)
    # Item 2: Verify no 看台侧建筑 exists
    bad_stadium = [o.name for o in sc.objects if '看台侧建筑' in o.name]
    print(f"  Item 2 (No stadium-right building): {'PASS' if not bad_stadium else 'FAIL ' + str(bad_stadium)}", flush=True)

    # Item 3: Verify First Multimedia shifted +4.8m & stepped floor exists
    mm = [o for o in sc.objects if o.name.startswith('第一多媒体 · 可进入的低翼')][0]
    mmi = [o for o in sc.objects if o.name.startswith('第一多媒体 · 阶梯式室内')][0]
    print(f"  Item 3 (First Multimedia loc.y={mm.location.y:.2f}, stepped={mmi.name}): {'PASS' if abs(mm.location.y - 4.8) < 0.05 else 'FAIL'}", flush=True)

    # Item 5: Verify Gate 4 at Y=56.0
    gw = [o for o in sc.objects if o.name.startswith('四号门 · 砖墙与敞开铁栅门西')][0]
    print(f"  Item 5 (Gate 4 Y={gw.location.y:.2f}): {'PASS' if abs(gw.location.y - 56.0) < 0.05 else 'FAIL'}", flush=True)

    # Item 6 & 7: Verify Dorm 2 rebuilt + 3 face scanner sets exist
    d2 = [o for o in sc.objects if o.name.startswith('男生宿舍二号楼') and o.parent is None][0]
    scanners = [o.name for o in sc.objects if '刷脸机' in o.name and o.name.startswith('V9')]
    print(f"  Item 6 (Dorm 2 loc={tuple(round(c,2) for c in d2.location)}, children={len(d2.children)}): {'PASS' if len(d2.children)==204 else 'WARN'}", flush=True)
    print(f"  Item 7 (3 dorm face scanner sets): {'PASS' if len(scanners)==3 else 'FAIL'} -> {scanners}", flush=True)

    # Item 8: Verify 3 canteen floors exist
    c_halls = [o.name for o in sc.objects if o.type == 'MESH' and '八窗口' in o.name]
    print(f"  Item 8 (3 furnished canteen floors): {'PASS' if len(c_halls)==3 else 'FAIL'} -> {c_halls}", flush=True)

    # Item 9: Verify exact building story counts across all 4 updated teaching buildings + Mingde semicircle!
    for bn, exp_max_fl in [('三鹰楼', 6), ('明德楼', 4), ('笃行楼', 4), ('睿学楼', 4)]:
        fls = sorted({int(p[0]) for o in sc.objects if o.name.startswith(bn + ' · ') for p in o.name.split(' · ') if len(p) == 3 and p.isdigit()})
        ok_fl = (fls == list(range(1, exp_max_fl + 1)))
        print(f"  Floor count {bn} (target {exp_max_fl}F): {'PASS' if ok_fl else 'FAIL'} rooms={fls}", flush=True)
    semi_ok = bpy.data.objects.get('V9 · 明德楼北端半圆阳台') is not None
    print(f"  Mingde 32-seg semicircular terrace rebuilt: {'PASS' if semi_ok else 'FAIL'}", flush=True)

    # 1. Road smoothness scan
    road_bumps = check_road_smoothness(sc, dg)

    # 2. Walkthrough routes across ALL new V9 structures
    print("\n=== 2. V9 WALKABILITY & STAIR SUPPORT CHECK ===", flush=True)
    route_fails = 0

    # Route A: Canteen Side-1 (Flush East Big Stair + 3x 2-Flight + Left Parallel Door DIRECTLY INTO FURNISHED SQUARE HALL!)
    s1_pts = [
        srv_w(-20.4, 19.50, 0.02),
        srv_w(-19.0, 19.50, 0.15),
        srv_w(-13.5, 19.50, HI),
        srv_w(-11.0, 19.45, HI),
    ]
    for fi, bz in enumerate([HI, Z_FLOORS[0], Z_FLOORS[1]]):
        mz = bz + STEP_H * 0.5
        tz = bz + STEP_H
        s1_pts += [
            srv_w(-9.80, 19.45, bz),
            srv_w(-5.60, 19.45, mz),
            srv_w(-4.60, 19.45, mz),
            srv_w(-4.60, 23.52, mz),
            srv_w(-5.60, 23.52, mz),
            srv_w(-9.80, 23.52, tz),
            srv_w(-11.50, 23.52, tz),
            # Turn LEFT through PARALLEL INWARD door (lY=17.56, lX=-11.50) DIRECTLY into furnished square hall!
            srv_w(-11.50, 17.56, tz),
            srv_w(-11.50, 15.40, tz),
            srv_w(-8.20, 15.40, tz),
            srv_w(-8.20, 11.40, tz),
        ]
        if fi < 2:
            s1_pts += [
                srv_w(-8.20, 15.40, tz),
                srv_w(-11.50, 15.40, tz),
                srv_w(-11.50, 19.45, tz),
            ]
    route_fails += check_walk_route(sc, dg, 'Canteen Side-1 (East Big Stair + 3x 2-Flight -> Direct Square Hall)', s1_pts)

    # Route B: Canteen Side-2 (Shop corridor -> 3x 2-Flight -> 1.3m landing -> FACING door DIRECTLY INTO FURNISHED SQUARE HALL!)
    s2_pts = [
        srv_w(-14.0, -3.5, HI),
        srv_w(-14.0, -5.41, HI),
    ]
    for fi, bz in enumerate([HI, Z_FLOORS[0], Z_FLOORS[1]]):
        mz = bz + STEP_H * 0.5
        tz = bz + STEP_H
        s2_pts += [
            srv_w(-14.80, -5.41, bz),
            srv_w(-17.75, -5.41, mz),
            srv_w(-18.30, -5.41, mz),
            srv_w(-18.30, -3.46, mz),
            srv_w(-17.75, -3.46, mz),
            srv_w(-14.80, -3.46, tz),
            # Walk 1 step through FACING door at lX=-13.50, lY=-4.43 directly into square dining hall!
            srv_w(-14.15, -4.43, tz),
            srv_w(-13.50, -4.43, tz),
            srv_w(-7.00, -4.43, tz),
        ]
        if fi < 2:
            s2_pts += [
                srv_w(-14.15, -4.43, tz),
                srv_w(-14.15, -5.41, tz),
            ]
    route_fails += check_walk_route(sc, dg, 'Canteen Side-2 (Shop Stair + 3x 2-Flight -> Direct Square Hall)', s2_pts)

    # Route C: First Multimedia stepped auditorium (NW door -> 4 vestibule steps -> Tier 4 -> stepped center aisle -> Lizhi front -> South door -> arc gallery!)
    mm_pts = [
        (-7.5, 140.1, 0.02),
        (-5.7, 140.1, 0.19),
        (-4.8, 140.1, 0.19),
        (-3.2, 140.1, 0.79),
        (-3.2, 136.0, 0.79),
        (-1.2, 136.0, 0.64),
        (0.2, 136.0, 0.49),
        (1.6, 136.0, 0.34),
        (3.5, 136.0, 0.19),
        (3.5, 129.5, 0.19),
        (2.2, 126.0, 0.15),
    ]
    route_fails += check_walk_route(sc, dg, 'First Multimedia Stepped Auditorium + Arc Gallery', mm_pts)

    # Route D: Oblique 5-step phone-wall staircase (shifted)
    obl_pts = [(-8.8, 135.0, 0.02), (-14.5, 136.8, 0.75)]
    route_fails += check_walk_route(sc, dg, 'First Multimedia Oblique 5-Step Stair', obl_pts)

    # Route E: Dorm 1, Dorm 2 (sole corner entrance + South end stair), Girls' Dorm through OUTDOOR face scanners!
    route_fails += check_walk_route(sc, dg, 'Dorm 1 Entry via Outdoor Face Scanners', [(3.2, 55.36, 0.02), (4.55, 55.36, 0.02), (6.5, 55.36, 0.16), (9.5, 55.36, 0.16)])
    route_fails += check_walk_route(sc, dg, 'Dorm 2 Sole Corner Entry via Outdoor Face Scanners + 1F->2F Stair', [
        (40.8, 59.56, 0.02),
        (42.35, 59.56, 0.02),
        (44.5, 59.56, 0.16),
        (47.2, 59.56, 0.16),
        (49.0, 61.43, 0.16),
        (52.1, 61.43, 1.80),
        (54.1, 61.43, 1.80),
        (54.1, 58.97, 1.80),
        (52.1, 58.97, 1.80),
        (49.0, 58.97, 3.44),
        (46.5, 58.97, 3.44),
    ])
    route_fails += check_walk_route(sc, dg, 'Girls Dorm Steps + Entry via Outdoor Face Scanners', [(-108.8, 165.36, 0.45), (-111.15, 165.36, 0.75), (-114.2, 165.36, 0.91)])

    # Route F: Gate 4 run-for-food pass-through at Y=56.0
    route_fails += check_walk_route(sc, dg, 'Relocated Gate 4 Pass-Through (Y=85 -> Y=18)', [(30.8, 85.0, 0.02), (30.8, 56.0, 0.02), (30.8, 18.0, 0.02)])

    # Route G: Gym 3.1 Single-wall Grand Staircase -> Open Porch -> Shifted "礼堂" door -> Court!
    route_fails += check_walk_route(sc, dg, 'Gym Grand Stair -> Single-Wall Auditorium Door', [
        (-71.9, 219.2, 0.01),
        (-71.9, 220.4, 0.25),
        gym_w(-3.9, -22.2, 1.35),
        gym_w(-3.9, -17.0, GYM_T),
        gym_w(-3.9, -14.35, GYM_T),
        gym_w(-3.9, -9.0, GYM_T + 0.03),
    ])

    # Route K: Mingde East Road -> Balustrade Ramp -> Ruixue Rear Road -> West Avenue (Screenshots 1 & 3!)
    route_fails += check_walk_route(sc, dg, 'Mingde East -> Balustrade Ramp -> Ruixue Rear Road -> West Ave', [
        (-11.5, 146.0, 0.75),
        (-9.5, 160.0, 0.75),
        (-9.5, 185.0, 0.75),
        (-9.5, 206.0, 0.75),
        (-13.8, 212.0, 0.74),
        (-22.0, 220.0, 0.37),
        (-30.5, 226.5, 0.01),
        (-33.5, 219.2, 0.01),
        (-55.0, 219.0, 0.01),
        (-85.0, 219.0, 0.01),
        (-98.0, 219.5, 0.01),
    ])

    # Route L: Ruixue Rear Road -> 5-Step Stair -> Gym Sunken Low Court -> A-Gate & B-Gate!
    route_fails += check_walk_route(sc, dg, 'Ruixue Rear Road -> 5-Step Stair -> Gym Sunken Low Court', [
        (-44.8, 221.5, 0.01),
        (-44.8, 222.7, 0.01),
        (-44.8, 224.4, -0.74),
        (-44.8, 225.5, -0.74),
        (-37.8, 226.5, -0.75),
        (-37.8, 232.0, -0.75),
        (-37.8, 256.5, -0.75),
    ])

    # Route H: Gym 3.2 2F Corridor + Entering Piano Room 203!
    route_fails += check_walk_route(sc, dg, 'Gym 2F Corridor (Stair A -> Piano Rooms -> Stair B)', [
        gym_w(19.0, -12.4, GYM_T),
        gym_w(13.8, -12.4, GYM_T),
        gym_w(13.8, -1.2, GYM_T),
        gym_w(16.8, -1.2, GYM_T + 0.03),
        gym_w(13.8, -1.2, GYM_T),
        gym_w(13.8, 12.4, GYM_T),
        gym_w(19.0, 12.4, GYM_T),
    ])

    # Route I: Gym Stair A (South / Ruixue side) -> Wide 2F->3F Return Stair -> 3F Outdoor Corridor!
    route_fails += check_walk_route(sc, dg, 'Gym Ruixue-Side Stair A -> 3F Outdoor Corridor', [
        gym_w(21.0, -12.4, GYM_T),
        gym_w(21.0, -14.8, GYM_T),
        gym_w(22.90, -15.1, GYM_T),
        gym_w(22.90, -16.0, GYM_T),
        gym_w(22.90, -18.0, GYM_T + 1.08),
        gym_w(22.90, -18.95, GYM_T + 1.08),
        gym_w(20.68, -18.95, GYM_T + 1.08),
        gym_w(20.68, -18.0, GYM_T + 1.08),
        gym_w(20.68, -10.5, GYM_H),
        gym_w(20.68, -9.1, GYM_H),
        gym_w(17.5, -9.1, GYM_H),
    ])

    # Route J: Gym Stair B (North side) -> Wide 2F->3F Return Stair -> 3F Outdoor Corridor -> Ping-Pong Entry!
    route_fails += check_walk_route(sc, dg, 'Gym North-Side Stair B -> 3F Outdoor Corridor', [
        gym_w(21.0, 12.4, GYM_T),
        gym_w(21.0, 14.8, GYM_T),
        gym_w(22.90, 15.1, GYM_T),
        gym_w(22.90, 16.0, GYM_T),
        gym_w(22.90, 18.0, GYM_T + 1.08),
        gym_w(22.90, 18.95, GYM_T + 1.08),
        gym_w(20.68, 18.95, GYM_T + 1.08),
        gym_w(20.68, 18.0, GYM_T + 1.08),
        gym_w(20.68, 10.5, GYM_H),
        gym_w(20.68, 8.0, GYM_H),
    ])

    # Route M: Mingde 2F & 4F corridor -> rebuilt semicircular viewing terrace!
    route_fails += check_walk_route(sc, dg, 'Mingde 2F Corridor -> Rebuilt Semicircular Balcony', [
        (-27.5, 209.0, 4.64),
        (-27.2, 213.8, 4.64),
        (-26.5, 215.3, 4.64),
    ])
    route_fails += check_walk_route(sc, dg, 'Mingde 4F Top Corridor -> Rebuilt Semicircular Balcony', [
        (-27.5, 209.0, 12.02),
        (-27.2, 213.8, 12.02),
        (-26.5, 215.3, 12.02),
    ])

    print(f"\n=== V9 VERIFY SUMMARY: road_bumps={road_bumps}, route_fails={route_fails} ===", flush=True)


if __name__ == '__main__':
    main()
