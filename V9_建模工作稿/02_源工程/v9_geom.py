"""Shared geometry builder, V8.2/V9 PBR material helpers, and high-detail architectural widgets for HY8 V9."""
import math
from math import pi, sin, cos, radians, atan2, hypot, sqrt
import bpy
import bmesh
from mathutils import Vector as V, Matrix as M

Z_AXIS = V((0.0, 0.0, 1.0))
SIDES = (-1, 1)
CUBE_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

_FONT_CACHE = {}


def lin(a, b, n):
    if n <= 1:
        return [(a + b) * 0.5]
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def unit(u):
    return 0.0 if u <= 0.0 else (1.0 if u >= 1.0 else u)


def ramp(x, a, b):
    if abs(b - a) < 1e-9:
        return 1.0 if x >= b else 0.0
    return unit((x - a) / (b - a))


def ease(x, a, b):
    u = ramp(x, a, b)
    return u * u * (3.0 - 2.0 * u)


def ensure_collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def get_mat(name, fallback_hex=None, rough=0.55, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    if fallback_hex is None:
        for mm in bpy.data.materials:
            if mm.name.startswith(name):
                return mm
        fallback_hex = 'CCCCCC'
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    c = tuple(((u / 255.0 + 0.055) / 1.055) ** 2.4 for u in bytes.fromhex(fallback_hex)) + (1.0,)
    m.diffuse_color = c
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs:
        bs.inputs['Base Color'].default_value = c
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        if emit > 0.0:
            bs.inputs['Emission Color'].default_value = c
            bs.inputs['Emission Strength'].default_value = emit
    return m


def _font(sans=True):
    key = 'simhei' if sans else 'simkai'
    if key not in _FONT_CACHE or _FONT_CACHE[key].name not in bpy.data.fonts:
        path = r'C:\Windows\Fonts\simhei.ttf' if sans else r'C:\Windows\Fonts\simkai.ttf'
        _FONT_CACHE[key] = bpy.data.fonts.load(path, check_existing=True)
    return _FONT_CACHE[key]


def one_obj(prefix):
    matches = [o for o in bpy.context.scene.objects if o.name.startswith(prefix)]
    assert len(matches) >= 1, f"Missing object with prefix: {prefix}"
    return matches[0]


def remove_obj(o):
    if o is None:
        return
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)


class MeshBuilder:
    """High-detail procedural mesh builder matching HY8 V6-V9 conventions and materials."""

    def __init__(self, collection):
        self.col = ensure_collection(collection) if isinstance(collection, str) else collection
        self.verts = []
        self.faces = []
        self.mats = []
        self.mids = []
        self.smooth = []

    def clear(self):
        self.verts.clear()
        self.faces.clear()
        self.mats.clear()
        self.mids.clear()
        self.smooth.clear()

    def _mid(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, pts, fcs, mat, soft=False):
        k = len(self.verts)
        self.verts.extend(tuple(float(c) for c in p) for p in pts)
        mi = self._mid(mat)
        for f in fcs:
            self.faces.append(tuple(k + idx for idx in f))
            self.mids.append(mi)
            self.smooth.append(bool(soft and len(f) == 4))

    def box(self, x, y, z, w, d, h, mat):
        hw, hd, hh = w * 0.5, d * 0.5, h * 0.5
        pts = [
            (x - hw, y - hd, z - hh), (x + hw, y - hd, z - hh),
            (x + hw, y + hd, z - hh), (x - hw, y + hd, z - hh),
            (x - hw, y - hd, z + hh), (x + hw, y - hd, z + hh),
            (x + hw, y + hd, z + hh), (x - hw, y + hd, z + hh),
        ]
        self.add(pts, CUBE_FACES, mat)

    def floor(self, x, y, w, d, mat, z=0.0, thick=0.06):
        self.box(x, y, z - thick * 0.5, w, d, thick, mat)

    def platform(self, x0, x1, y0, y1, z_top, thick, mat):
        if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4:
            return
        self.box((x0 + x1) * 0.5, (y0 + y1) * 0.5, z_top - thick * 0.5, x1 - x0, y1 - y0, thick, mat)

    def rect(self, x, y, w, d, t, h, mat, z0=0.0):
        zc = z0 + h * 0.5
        for s in SIDES:
            self.box(x, y + s * (d - t) * 0.5, zc, w, t, h, mat)
            self.box(x + s * (w - t) * 0.5, y, zc, t, max(0.01, d - 2 * t), h, mat)

    def frame(self, x, y, z, w, h, bar, depth, mat):
        for s in SIDES:
            self.box(x, y, z + s * (h - bar) * 0.5, w, depth, bar, mat)
            self.box(x + s * (w - bar) * 0.5, y, z, bar, depth, max(0.01, h - 2 * bar), mat)

    def span(self, a, b, width, thick, mat):
        va, vb = V(a), V(b)
        d = vb - va
        L = d.length
        if L < 1e-5:
            return
        fwd = d / L
        lat = V((-fwd.y, fwd.x, 0.0))
        if lat.length < 1e-5:
            lat = V((1.0, 0.0, 0.0))
        else:
            lat.normalize()
        up = fwd.cross(lat).normalized()
        if up.z < 0:
            up = -up
        hw, ht = width * 0.5, thick * 0.5
        pts = [
            va - lat * hw - up * ht, vb - lat * hw - up * ht,
            vb + lat * hw - up * ht, va + lat * hw - up * ht,
            va - lat * hw + up * ht, vb - lat * hw + up * ht,
            vb + lat * hw + up * ht, va + lat * hw + up * ht,
        ]
        self.add(pts, CUBE_FACES, mat)

    def rod(self, a, b, r, mat, n=14, r2=None):
        n = max(12, n) if r >= 0.014 else max(8, n)
        va, vb = V(a), V(b)
        d = vb - va
        if d.length < 1e-5:
            return
        axis = d.normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        rb = r if r2 is None else r2
        ring_a = [va + (cos(2 * pi * i / n) * u + sin(2 * pi * i / n) * v) * r for i in range(n)]
        ring_b = [vb + (cos(2 * pi * i / n) * u + sin(2 * pi * i / n) * v) * rb for i in range(n)]
        fcs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        fcs += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
        self.add(ring_a + ring_b, fcs, mat, soft=True)

    def disc(self, x, y, z, r, h, mat, n=20):
        self.rod((x, y, z), (x, y, z + h), r, mat, max(16, n))

    def tube(self, pts, r, mat, n=12):
        n = max(10, n)
        for a, b in zip(pts, pts[1:]):
            self.rod(a, b, r, mat, n)

    def plinth(self, poly_xy, z0, z1, mat):
        m = len(poly_xy)
        pts = [(x, y, z0) for x, y in poly_xy] + [(x, y, z1) for x, y in poly_xy]
        fcs = [tuple(reversed(range(m))), tuple(range(m, 2 * m))]
        for i in range(m):
            j = (i + 1) % m
            fcs.append((i, j, m + j, m + i))
        self.add(pts, fcs, mat)

    def edge4(self, p0, p1, z0, z1, mat, thick=0.16):
        self.span((p0[0], p0[1], (z0 + z1) * 0.5), (p1[0], p1[1], (z0 + z1) * 0.5), thick, z1 - z0, mat)

    def glazing(self, x, y, z, w, h, n=3, pane_mat=None, trim_mat=None):
        pane_mat = pane_mat or get_mat('平板玻璃 · 透光')
        trim_mat = trim_mat or get_mat('外墙 · 暖灰白')
        crem = get_mat('石灰石挂板')
        self.box(x, y, z, w, 0.105, h, pane_mat)
        self.frame(x, y - 0.07, z, w, h, 0.068, 0.068, trim_mat)
        # Inner sash rebate trim for crisp 3D shadow depth
        self.frame(x, y - 0.045, z, w - 0.08, h - 0.08, 0.026, 0.042, trim_mat)
        for k in range(1, n):
            self.box(x - w * 0.5 + w * k / n, y - 0.091, z, 0.041, 0.062, h, trim_mat)
        self.box(x, y - 0.08, z + h * 0.205, w, 0.064, 0.052, trim_mat)
        # Stepped drip sill
        self.box(x, y - 0.048, z - h * 0.5 - 0.041, w + 0.176, 0.295, 0.096, crem)
        self.box(x, y - 0.175, z - h * 0.5 - 0.085, w + 0.176, 0.04, 0.03, crem)

    def grille_top(self, x, y, z, w, h):
        white2 = get_mat('外墙 · 暖灰白')
        metal = get_mat('铁艺')
        self.frame(x, y, z, w, h, 0.055, 0.09, white2)
        nb = max(4, int(w / 0.16))
        for k in range(1, nb):
            xx = x - w * 0.5 + w * k / nb
            self.box(xx, y, z, 0.025, 0.045, h - 0.06, metal)

    def acunit(self, x, y, z):
        unit_m = get_mat('空调外壳')
        metal = get_mat('铁艺')
        stone = get_mat('路沿')
        white2 = get_mat('外墙 · 暖灰白')
        blue = get_mat('群青', '1F4F8B')
        self.box(x, y, z, 0.825, 0.411, 0.564, unit_m)
        for s in SIDES:
            self.box(x + 0.29 * s, y, z - 0.321, 0.05, 0.57, 0.059, metal)
        self.rod((x - 0.081, y - 0.201, z), (x - 0.081, y - 0.225, z), 0.221, stone, 22)
        for j in range(7):
            self.box(x - 0.081, y - 0.232, z + (j - 3) * 0.055, 0.411, 0.017, 0.016, white2)
        self.box(x + 0.281, y - 0.212, z + 0.061, 0.146, 0.015, 0.073, blue)

    def lettering(self, txt, x, y, z, size, mat, sans=True):
        cv = bpy.data.curves.new('V9_Font', 'FONT')
        cv.font = _font(sans)
        cv.size = size
        cv.resolution_u = 5
        cv.extrude = 0.024
        cv.body = txt
        cv.align_x = 'CENTER'
        cv.align_y = 'CENTER'
        tmp = bpy.data.objects.new('V9_FontTmp', cv)
        bpy.context.scene.collection.objects.link(tmp)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = tmp.evaluated_get(dg)
        me = ev.to_mesh()
        pts = [(x + v.co.x, y - v.co.z, z + v.co.y) for v in me.vertices]
        fcs = [tuple(p.vertices) for p in me.polygons]
        if pts and fcs:
            self.add(pts, fcs, mat)
        ev.to_mesh_clear()
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.curves.remove(cv)

    def transform(self, start_idx, x, y, ang_deg=0.0, z=0.0):
        c, s = cos(radians(ang_deg)), sin(radians(ang_deg))
        self.verts[start_idx:] = [
            (x + u * c - v * s, y + u * s + v * c, z + w)
            for (u, v, w) in self.verts[start_idx:]
        ]

    def flush(self, name, loc=(0.0, 0.0, 0.0), rot_deg=0.0, bevel=0.0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        for m in self.mats:
            me.materials.append(m)
        if self.faces:
            me.polygons.foreach_set('material_index', self.mids)
            me.polygons.foreach_set('use_smooth', self.smooth)
        me.update()
        ob = bpy.data.objects.new(name, me)
        self.col.objects.link(ob)
        ob.location = loc
        ob.rotation_euler.z = radians(rot_deg)
        if bevel > 0.0:
            md = ob.modifiers.new('细倒角', 'BEVEL')
            md.width = bevel
            md.segments = 2
            md.limit_method = 'ANGLE'
            md.angle_limit = 0.61
            md.harden_normals = True
        self.clear()
        return ob


def add_face_scanners(mb, x0, y0, z0, ang_deg, count=3, spacing=1.32, flap_open=True):
    """Build a row of high-detail stainless-steel dorm entrance face-recognition turnstile machines (刷脸机)."""
    iron = get_mat('二号门 · 烤漆', '242C30', 0.36, 0.52)
    inox = get_mat('不锈钢', 'B8C0C4', 0.28, 0.80)
    bright = get_mat('不锈钢亮边', 'DBE1E3', 0.22, 0.85)
    smoke = get_mat('楼梯 · 烟灰石', '5B5E62', 0.68, 0.0)
    blue = get_mat('识别机 · 屏', '24537E', 0.30, 0.20, 0.55)
    green = get_mat('识别机 · 绿灯', '23EAAF', 0.28, 0.20, 1.65)
    glass = get_mat('平板玻璃 · 透光')

    p0 = len(mb.verts)
    for k in range(count):
        ux = (k - (count - 1) * 0.5) * spacing
        # Chamfered stone base plinth + stainless anchor plate with 4 bolts
        mb.box(ux, 0.0, 0.045, 0.31, 1.28, 0.09, smoke)
        mb.box(ux, 0.0, 0.10, 0.27, 1.22, 0.024, bright)
        for bx in SIDES:
            for by in (-0.54, 0.54):
                mb.disc(ux + bx * 0.115, by, 0.110, 0.011, 0.010, iron, 10)
        # Main brushed stainless turnstile body with rounded cylindrical end-noses!
        mb.box(ux, 0.0, 0.535, 0.24, 0.96, 0.85, inox)
        for sy in SIDES:
            mb.disc(ux, sy * 0.48, 0.11, 0.12, 0.85, inox, 18)
            mb.disc(ux, sy * 0.48, 0.96, 0.125, 0.035, bright, 18)
        mb.box(ux, 0.0, 0.975, 0.25, 0.96, 0.035, bright)
        # Black acrylic RFID card-reader pad embedded flush on top deck
        mb.box(ux, -0.10, 0.996, 0.15, 0.22, 0.008, iron)
        mb.box(ux, -0.10, 1.001, 0.08, 0.08, 0.004, blue)
        # Front & back backlit pass-arrow LED fascia
        for sy in SIDES:
            mb.box(ux, sy * 0.595, 0.72, 0.15, 0.022, 0.18, iron)
            for a in SIDES:
                mb.rod((ux + 0.042 * a, sy * 0.610, 0.72), (ux, sy * 0.610, 0.768), 0.007, green, 8)
            mb.rod((ux, sy * 0.610, 0.665), (ux, sy * 0.610, 0.762), 0.007, green, 8)
        # Side infrared sensor strips & indicator bezels
        for sx in SIDES:
            mb.box(ux + sx * 0.122, 0.0, 0.74, 0.012, 0.94, 0.09, iron)
            for ly in (-0.34, 0.0, 0.34):
                mb.rod((ux + sx * 0.125, ly, 0.74), (ux + sx * 0.134, ly, 0.74), 0.016, blue, 12)
        # Stainless flange + curved pedestal neck + dual-camera face-recognition terminal head
        mb.disc(ux, -0.34, 0.99, 0.052, 0.022, bright, 16)
        mb.rod((ux, -0.34, 1.00), (ux, -0.34, 1.15), 0.025, inox, 16)
        mb.box(ux, -0.34, 1.29, 0.145, 0.052, 0.28, iron)
        mb.frame(ux, -0.365, 1.29, 0.149, 0.284, 0.011, 0.016, bright)
        mb.box(ux, -0.371, 1.268, 0.116, 0.010, 0.178, blue)
        # Dual binocular lenses + IR fill LEDs with silver lens rings
        for cx in (-0.028, 0.0, 0.028):
            mb.rod((ux + cx, -0.368, 1.390), (ux + cx, -0.376, 1.390), 0.011 if cx else 0.015, bright, 14)
            mb.rod((ux + cx, -0.374, 1.390), (ux + cx, -0.381, 1.390), 0.007 if cx else 0.010, iron if cx else blue, 14)
        for a in SIDES:
            for b in SIDES:
                mb.box(ux + a * 0.036, -0.378, 1.268 + b * 0.044, 0.005, 0.004, 0.016, green)
                mb.box(ux + a * 0.030, -0.378, 1.268 + b * 0.051, 0.016, 0.004, 0.005, green)
        # Sleek open acrylic swing barrier wings with stainless hinge clamps
        wing_sides = []
        if k > 0:
            wing_sides.append(-1)
        if k < count - 1:
            wing_sides.append(1)
        for ws in wing_sides:
            if flap_open:
                mb.box(ux + ws * 0.145, 0.28, 0.62, 0.016, 0.42, 0.56, glass)
                mb.box(ux + ws * 0.145, 0.28, 0.89, 0.024, 0.42, 0.026, blue)
                mb.box(ux + ws * 0.132, 0.09, 0.62, 0.036, 0.06, 0.52, bright)
            else:
                mb.box(ux + ws * 0.34, 0.05, 0.62, 0.44, 0.016, 0.56, glass)
                mb.box(ux + ws * 0.34, 0.05, 0.89, 0.44, 0.024, 0.026, blue)
    mb.transform(p0, x0, y0, ang_deg, z0)
