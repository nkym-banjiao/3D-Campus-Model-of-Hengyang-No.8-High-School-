"""Export HY8_Campus_V10.blend geometry, materials, instances, and markers for V10 HTML walkthrough."""
import json
import math
import time
from collections import Counter
from pathlib import Path
import bpy
import mathutils
import numpy as np

OUT = Path(__file__).resolve().parents[1] / '04_网站' / 'geo'
OUT.mkdir(exist_ok=True, parents=True)

sc = bpy.context.scene
mat_names = [m.name for m in bpy.data.materials]
mat_index = {m.name: i for i, m in enumerate(bpy.data.materials)}
tex_mats = set()
for m in bpy.data.materials:
    if m.node_tree and any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes):
        tex_mats.add(mat_index[m.name])


def read(prop, name, n, dtype):
    a = np.empty((len(prop), n), dtype=dtype)
    prop.foreach_get(name, a.ravel())
    return a


unique = {}
obs = []
t0 = time.time()
dg = bpy.context.evaluated_depsgraph_get()

for ob in sc.objects:
    if ob.type != 'MESH':
        continue
    col = ob.users_collection[0]
    if col.hide_render or ob.hide_render or not ob.visible_get() or ob.name == '展示底面':
        continue
    m = ob.data
    if ob.modifiers and any(md.show_render for md in ob.modifiers):
        m = ob.evaluated_get(dg).data
    if m.name.startswith('香樟 · '):
        base = m.name.split('.')[0]
        if any(a and '银杏叶片' in a.name for a in m.materials):
            base = '香樟 · ' + str(int(base[-1]) % 2) + '.001'
        m = bpy.data.meshes.get(base, m)
    if not len(m.polygons):
        continue
    if m.name not in unique:
        m.calc_loop_triangles()
        nv = len(m.vertices)
        nl = len(m.loops)
        nt = len(m.loop_triangles)
        co = read(m.vertices, 'co', 3, np.float32)
        tv = read(m.loop_triangles, 'vertices', 3, np.int32)
        tl = read(m.loop_triangles, 'loops', 3, np.int32)
        tmi = read(m.loop_triangles, 'material_index', 1, np.int32).ravel()
        poly_idx = read(m.loop_triangles, 'polygon_index', 1, np.int32).ravel()
        smooth_all = np.zeros(len(m.polygons), dtype=bool)
        m.polygons.foreach_get('use_smooth', smooth_all)
        tsmooth = smooth_all[poly_idx]
        cn = np.empty(nl * 3, np.float32)
        m.corner_normals.foreach_get('vector', cn)
        cn = cn.reshape(-1, 3)
        if m.uv_layers.active:
            uv = np.empty(nl * 2, np.float32)
            m.uv_layers.active.data.foreach_get('uv', uv)
            uv = uv.reshape(-1, 2)
        else:
            uv = np.zeros((nl, 2), np.float32)
        me_mats = [mat_index[mm.name] if mm is not None else 0 for mm in m.materials]
        me_mats_a = np.array(me_mats, dtype=np.int32)
        tmat = me_mats_a[tmi] if len(me_mats) else np.full(nt, 0, np.int32)
        cl = tl.reshape(-1)
        cpos = tv.reshape(-1)
        cnor = cn[cl]
        cuv = uv[cl]
        cmat = np.repeat(tmat, 3)
        nq = np.rint(cnor * 120).clip(-127, 127).astype(np.int8)
        uvmin = cuv.min(0)
        uvmax = cuv.max(0)
        uvr = np.maximum(uvmax - uvmin, 1e-6)
        uq = np.rint((cuv - uvmin) / uvr * 65535).clip(0, 65535).astype(np.uint16)
        istx = np.isin(cmat & 0x7FFF, list(tex_mats))
        uq[~istx] = 0
        keys = np.empty(len(cl), dtype=[('v', '<i4'), ('n', '<i1', (3,)), ('u', '<u2', (2,)), ('m', '<i4')])
        keys['v'] = cpos
        keys['n'] = nq
        keys['u'] = uq
        keys['m'] = cmat
        kv = keys.view(np.dtype((np.void, keys.dtype.itemsize))).ravel()
        _, first, inv = np.unique(kv, return_index=True, return_inverse=True)
        inv = inv.ravel()
        rpos = co[cpos[first]]
        cnor_q = cnor[first].astype(np.float32)
        cuv_r = cuv[first].astype(np.float32)
        cuv_r[~(istx[first])] = 0
        rmat = cmat[first].astype(np.int32)
        idx = inv.astype(np.int32).reshape(-1, 3)
        nt2 = len(idx)
        unique[m.name] = dict(name=m.name, nv=len(first), nt=nt2, raw_nv=nv, raw_tris=nt)
        np.savez(
            OUT / f'm{len(unique)-1:03d}.npz',
            pos=rpos, nor=cnor_q, uv=cuv_r, mat=rmat, idx=idx,
            tmat=tmat.astype(np.int32), smooth=tsmooth.astype(np.uint8),
        )
    M = ob.matrix_world
    obs.append(dict(
        name=ob.name,
        mesh=list(unique.keys()).index(m.name),
        coll=col.name[:2],
        m=[round(float(M[r][c]), 6) for r in range(4) for c in range(4)],
        parent=ob.parent.name if ob.parent else None,
    ))

sun = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN'][0]
tosun = (sun.matrix_world.to_quaternion() @ mathutils.Vector((0, 0, 1))).normalized()
info = dict(
    objects=obs,
    meshes=[dict(v, name=k) for k, v in unique.items()],
    mats=mat_names,
    sun={'to': [float(x) for x in tosun], 'color': [float(x) for x in sun.data.color], 'energy': float(sun.data.energy)},
    trees=['PHtree_green', 'PHtree_gold'],
)
cams = {}
for x in sc.timeline_markers:
    if x.camera:
        M = x.camera.matrix_world
        d = M.to_quaternion() @ mathutils.Vector((0, 0, -1))
        cams[str(x.frame)] = [x.name, *list(M.translation), math.atan2(d.x, d.y), math.asin(max(-1, min(1, d.z)))]
info['cams'] = cams

palette = []
for mat in bpy.data.materials:
    nodes = list(mat.node_tree.nodes) if mat.node_tree else []
    bs = next((x for x in nodes if x.type == 'BSDF_PRINCIPLED'), None)
    ims = []
    for n in nodes:
        if n.type == 'TEX_IMAGE' and n.image and not n.image.name.startswith(('PH / ', 'PH9 / ')):
            if not n.image.packed_file and n.image.source == 'FILE':
                try:
                    n.image.pack()
                except Exception:
                    pass
            if n.image.packed_file:
                ims.append(n.image)
    color = list(mat.diffuse_color[:3])
    rough = mat.roughness
    metal = mat.metallic
    light = 0.0
    if bs:
        if not bs.inputs[0].is_linked:
            color = list(bs.inputs[0].default_value[:3])
        elif not ims:
            # Extract realistic mid-tone from ColorRamp for procedural stone/rockery shaders
            ramp_node = next((n for n in nodes if n.type == 'VALTORGB'), None)
            if ramp_node and len(ramp_node.color_ramp.elements) >= 2:
                elems = ramp_node.color_ramp.elements
                mid = elems[len(elems) // 2]
                color = [float(mid.color[0]), float(mid.color[1]), float(mid.color[2])]
        rough = bs.inputs['Roughness'].default_value
        metal = bs.inputs['Metallic'].default_value
        light = bs.inputs['Emission Strength'].default_value if any(bs.inputs['Emission Color'].default_value[:3]) else 0.0
    key = ''
    if ims and not mat.name.startswith('PH '):
        im = ims[0]
        key = im.name
        (OUT / f'i{list(bpy.data.images).index(im)}.img').write_bytes(im.packed_file.data)
        info.setdefault('tex', {})[key] = f'i{list(bpy.data.images).index(im)}.img'
    palette.append([mat.name, [round(t, 5) for t in color], round(rough, 3), round(metal, 3), round(light, 3), key])

info['palette'] = palette
(OUT / 'scene_export.json').write_text(json.dumps(info, ensure_ascii=False), encoding='utf8')
print(f"V10_EXPORT_DONE: objects={len(obs)} unique={len(unique)} cams={len(cams)} time={time.time()-t0:.1f}s", flush=True)
print("mods", Counter(md.type for ob in sc.objects if ob.type == 'MESH' and not ob.hide_render for md in ob.modifiers), flush=True)
