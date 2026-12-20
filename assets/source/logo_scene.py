"""Let's Play! logo + intro animation scene (Blender 4.0, Eevee).
Run: blender -b -P scene.py -- <mode> [out]
modes: still (transparent PNG, final pose), test (one frame preview), anim (frames to out dir)
"""
import bpy, bmesh, math, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['still']
MODE = argv[0]
OUT = argv[1] if len(argv) > 1 else '/tmp/logo.png'
FRAME = int(argv[2]) if len(argv) > 2 else 105

FONT = '/tmp/Baloo2_clean.ttf'
INK = (0.231, 0.165, 0.118)  # #3b2a1e
CREAM = (1.0, 0.965, 0.902)  # #fff6e6


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


COLS = ['#ee6a2c', '#f3b21b', '#5bb84e', '#2fa3a0', '#3e86e0', '#8a55d6', '#e8478f']

# ---------- reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
ee = sc.eevee
ee.taa_render_samples = 64
ee.use_soft_shadows = True
ee.use_gtao = True
ee.gtao_distance = 0.6
ee.shadow_cube_size = '2048'
ee.shadow_cascade_size = '2048'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.render.fps = 30
sc.frame_start = 1
sc.frame_end = 120

world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (*srgb('#fff3e0'), 1)
bg.inputs[1].default_value = 0.45


def mat(name, hexcol, rough=0.32, coat=0.4, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*srgb(hexcol), 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = 0.15
    if emit:
        p.inputs['Emission Color'].default_value = (*srgb(emit[0]), 1)
        p.inputs['Emission Strength'].default_value = emit[1]
    return m


def outline_mat():
    m = bpy.data.materials.new('outline')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*srgb('#3b2a1e'), 1)
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], o.inputs[0])
    m.use_backface_culling = True
    return m


OUTLINE = outline_mat()


def add_outline(ob, thick):
    ob.data.materials.append(OUTLINE)
    mod = ob.modifiers.new('outline', 'SOLIDIFY')
    mod.thickness = thick
    mod.offset = 1
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = len(ob.data.materials) - 1


# ---------- text -> letters ----------
def make_plate(text, size, y, off, depth, shift_x=0.0):
    cu = bpy.data.curves.new(text + '_plate', 'FONT')
    cu.body = text
    cu.font = bpy.data.fonts.load(FONT)
    cu.size = size
    cu.offset = off
    cu.extrude = depth
    cu.bevel_depth = 0.0
    cu.align_x = 'CENTER'
    cu.align_y = 'BOTTOM_BASELINE'
    cu.resolution_u = 8
    ob = bpy.data.objects.new(text + '_plate', cu)
    sc.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = (shift_x, 0.12, y)
    ob.data.materials.append(OUTLINE)
    return ob


def make_word(text, size, y, extrude, bevel):
    cu = bpy.data.curves.new(text, 'FONT')
    cu.body = text
    cu.font = bpy.data.fonts.load(FONT)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 5
    cu.align_x = 'CENTER'
    cu.align_y = 'BOTTOM_BASELINE'
    cu.resolution_u = 6
    ob = bpy.data.objects.new(text, cu)
    sc.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(90), 0, 0)  # stand up, facing -Y
    ob.location = (0, 0, y)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.ops.mesh.separate(type='LOOSE')
    parts = [o for o in bpy.context.selected_objects]
    # merge parts whose x-ranges overlap a lot (holes are not separate since font fills them; "!" dot+stem, "i" etc.)
    info = []
    for p in parts:
        xs = [(p.matrix_world @ v.co).x for v in p.data.vertices]
        info.append([min(xs), max(xs), p])
    info.sort(key=lambda a: a[0])
    groups = []
    for a in info:
        if groups and (min(a[1], groups[-1][1]) - max(a[0], groups[-1][0])) > 0.5 * (a[1] - a[0]):
            groups[-1][1] = max(groups[-1][1], a[1])
            groups[-1][2].append(a[2])
        else:
            groups.append([a[0], a[1], [a[2]]])
    letters = []
    for g in groups:
        bpy.ops.object.select_all(action='DESELECT')
        for p in g[2]:
            p.select_set(True)
        bpy.context.view_layer.objects.active = g[2][0]
        if len(g[2]) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        # origin at bottom-center of the letter
        zs = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
        xs = [(ob.matrix_world @ v.co).x for v in ob.data.vertices]
        ys = [(ob.matrix_world @ v.co).y for v in ob.data.vertices]
        pivot = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
        sc.cursor.location = pivot
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        letters.append(ob)
    for o in letters:
        o.select_set(False)
    return letters


big = make_word("Play!", 1.6, 0.0, 0.2, 0.05)
small = make_word("Let's", 0.95, 0.9, 0.15, 0.035)
LETS_DX = -0.55


def letter_plates(text, size, z, off, depth, letters):
    chars = [c for c in text]
    assert len(chars) == len(letters), (text, len(letters))
    plates = []
    for ch, L in zip(chars, letters):
        p = make_plate(ch, size, z, off, depth)
        bpy.context.view_layer.objects.active = p
        bpy.ops.object.select_all(action='DESELECT')
        p.select_set(True)
        bpy.ops.object.convert(target='MESH')
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        pxs = [(p.matrix_world @ v.co).x for v in p.data.vertices]
        lxs = [(L.matrix_world @ v.co).x for v in L.data.vertices]
        p.location.x += (min(lxs) + max(lxs)) / 2 - (min(pxs) + max(pxs)) / 2
        bpy.context.view_layer.update()
        mw = p.matrix_world.copy()
        p.parent = L
        p.matrix_world = mw
        plates.append(p)
    return plates


letter_plates("Play!", 1.6, 0.0, 0.075, 0.12, big)
letter_plates("Let's", 0.95, 0.9 + 0.03, 0.06, 0.1, small)

random.seed(4)
ci = 0
letters = []
for i, ob in enumerate(small + big):
    col = COLS[ci % len(COLS)]
    ci += 1
    ob.data.materials.clear()
    ob.data.materials.append(mat('L%d' % i, col))
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth()
    tilt = random.uniform(-7, 7)
    ob.rotation_euler = (0, math.radians(tilt), 0)
    letters.append(ob)

# small word: shift left so it sits like a hat over "Pl"
for o in small:
    o.location.x += LETS_DX
    o.location.z += 0.03

# ---------- star over the "!" ----------
def make_star(r1, r2, depth, name):
    bm = bmesh.new()
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = r1 if k % 2 == 0 else r2
        pts.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
    f = bm.faces.new(pts)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    vs = [v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    bev = ob.modifiers.new('bev', 'BEVEL')
    bev.width = 0.05
    bev.segments = 4
    bev.limit_method = 'ANGLE'
    # center depth
    for v in me.vertices:
        v.co.y -= depth / 2
    return ob


star = make_star(0.36, 0.165, 0.14, 'star')
star.data.materials.append(mat('gold', '#ffcf2e', 0.25, 0.6, ('#ffb800', 0.15)))
add_outline(star, 0.04)
bx = max((o.matrix_world @ v.co).x for o in big for v in o.data.vertices)
star_home = Vector((bx + 0.2, -0.1, 1.85))
star.location = star_home
star.rotation_euler = (0, math.radians(-14), 0)

# ---------- bee buddy (original, built from spheres) ----------
def sphere(name, r, loc, m, scale=(1, 1, 1), seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


bee = bpy.data.objects.new('bee', None)
sc.collection.objects.link(bee)
yel = mat('beeY', '#ffd23f', 0.35, 0.3)
blk = mat('beeK', '#3b2a1e', 0.4, 0.2)
wht = mat('beeW', '#ffffff', 0.2, 0.2)
wing = mat('wing', '#d9f3ff', 0.1, 0.5)
pinkm = mat('cheek', '#ff8fb1', 0.5, 0.0)
parts = []
body = sphere('beeBody', 0.36, (0, 0, 0), yel, (1.18, 1, 1))
add_outline(body, 0.025)
parts.append(body)
# stripes as thin tori slices
for k, x in enumerate((-0.08, 0.13)):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.33 - abs(x) * 0.25, minor_radius=0.055, location=(x - 0.02, 0, 0), rotation=(0, math.radians(90), 0))
    t = bpy.context.active_object
    t.scale = (1, 1, 1)
    bpy.ops.object.shade_smooth()
    t.data.materials.append(blk)
    parts.append(t)
for sx in (-1, 1):
    e = sphere('eye', 0.06, (-0.27, -0.27, 0.06 + 0.0), blk)
    e.location.x = -0.26
    e.location.y = -0.24
    e.location.z = 0.07
    e.location.x += sx * 0.0
    parts.append(e)
# two eyes side by side (facing camera = -Y)
eyes = [p for p in parts if p.name.startswith('eye')]
eyes[0].location = (-0.30, -0.25, 0.08)
eyes[1].location = (-0.12, -0.31, 0.09)
for e in eyes:
    hl = sphere('hl', 0.02, e.location + Vector((0.015, -0.05, 0.025)), wht, seg=16)
    parts.append(hl)
for loc in ((-0.36, -0.2, -0.04), (-0.02, -0.33, -0.02)):
    c = sphere('cheek', 0.045, loc, pinkm, (1.2, 0.5, 0.8), seg=16)
    parts.append(c)
wings = []
for wx in (-0.05, 0.12):
    w = sphere('wing', 0.2, (wx, 0.05, 0.38), wing, (0.55, 0.25, 1.0), seg=24)
    w.rotation_euler = (math.radians(-20), math.radians(25 if wx > 0 else -15), 0)
    add_outline(w, 0.018)
    wings.append(w)
    parts.append(w)
# stinger-less rounded tail
tail = sphere('tail', 0.07, (0.42, 0, -0.02), blk, (1.3, 1, 1), seg=16)
parts.append(tail)
for p in parts:
    p.parent = bee
bee.scale = (0.8, 0.8, 0.8)
bee_home = Vector((1.0, -0.3, 1.62))
bee.location = bee_home

# ---------- confetti dots ----------
confetti = []
random.seed(11)
conf_mats = [mat('c%d' % i, c, 0.4, 0.2) for i, c in enumerate(COLS)]
for i in range(26):
    a = random.uniform(0, 2 * math.pi)
    r = random.uniform(1.9, 2.5)
    home = Vector((math.cos(a) * r * 1.0, random.uniform(0.2, 0.8), 0.85 + math.sin(a) * r * 0.9))
    kind = random.random()
    if kind < 0.5:
        o = sphere('cf', random.uniform(0.05, 0.09), (0, 0, 0), conf_mats[i % 7], seg=16)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.active_object
        o.scale = (0.14, 0.04, 0.07)
        o.data.materials.append(conf_mats[i % 7])
        bev = o.modifiers.new('b', 'BEVEL')
        bev.width = 0.015
        bev.segments = 2
    o.location = home
    o.rotation_euler = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
    confetti.append((o, home, tuple(o.scale)))

# ---------- lights ----------
def area(name, loc, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy = energy
    l.size = size
    l.color = color
    o = bpy.data.objects.new(name, l)
    sc.collection.objects.link(o)
    o.location = loc
    d = Vector((0, 0, 0.8)) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


area('key', (-3.5, -5.5, 6.0), 520, 5)
area('fill', (5, -6, 1.5), 160, 6, (1, 0.95, 0.9))
area('rim', (0, 4, 5), 400, 4, (1, 0.92, 0.8))
sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = 1.0
sun.angle = math.radians(8)
so = bpy.data.objects.new('sun', sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(35), math.radians(-20), 0)

# ---------- backdrop (video only) ----------
backdrop = None
if MODE != 'still':
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 1.4, 0), rotation=(math.radians(90), 0, 0))
    backdrop = bpy.context.active_object
    bm_ = bpy.data.materials.new('backdrop')
    bm_.use_nodes = True
    nt = bm_.node_tree
    nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = (*srgb('#fff6e6'), 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0])
    backdrop.data.materials.append(bm_)
    backdrop.visible_shadow = False

# ---------- camera ----------
cam_d = bpy.data.cameras.new('cam')
cam_d.lens = 85
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
target = Vector((0.2, 0, 1.0))
cam.location = target + Vector((0.0, -8.6, 1.4))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- animation ----------
def key(o, f, loc=None, rot=None, scl=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert('rotation_euler', frame=f)
    if scl is not None:
        o.scale = scl
        o.keyframe_insert('scale', frame=f)


def ease_all(o, interp='BEZIER'):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = interp


if MODE in ('anim', 'test'):
    # big letters drop in with squash and stretch
    for i, o in enumerate(big):
        home = o.location.copy()
        r = o.rotation_euler.copy()
        f0 = 8 + i * 5
        key(o, f0, loc=home + Vector((0, 0, 6)), scl=(0.85, 0.85, 1.25), rot=r)
        key(o, f0 + 9, loc=home, scl=(0.85, 0.85, 1.2))
        key(o, f0 + 12, loc=home, scl=(1.25, 1.25, 0.72))
        key(o, f0 + 17, loc=home + Vector((0, 0, 0.35)), scl=(0.95, 0.95, 1.08))
        key(o, f0 + 22, loc=home, scl=(1.08, 1.08, 0.92))
        key(o, f0 + 27, loc=home, scl=(1, 1, 1))
        # gentle idle bob at the end
        key(o, 95, loc=home, rot=r)
        key(o, 105, loc=home + Vector((0, 0, 0.06 if i % 2 else 0.0)), rot=(r.x, r.y + math.radians(2 if i % 2 else -2), r.z))
    # small letters pop in
    for i, o in enumerate(small):
        home = o.location.copy()
        f0 = 40 + i * 3
        key(o, f0, scl=(0.001, 0.001, 0.001), loc=home)
        key(o, f0 + 6, scl=(1.3, 1.3, 1.3))
        key(o, f0 + 10, scl=(0.92, 0.92, 0.92))
        key(o, f0 + 14, scl=(1, 1, 1))
    # star spins in
    key(star, 1, loc=star_home + Vector((3, 0, 3)), rot=(0, 0, 0), scl=(0.01, 0.01, 0.01))
    key(star, 56, loc=star_home + Vector((3, 0, 3)), rot=(0, 0, 0), scl=(0.01, 0.01, 0.01))
    key(star, 70, loc=star_home, rot=(0, math.radians(-14), math.radians(720)), scl=(1.2, 1.2, 1.2))
    key(star, 76, scl=(1, 1, 1))
    key(star, 105, rot=(0, math.radians(-14), math.radians(720 + 20)))
    # bee flies a loop in from the right, lands beside "P"
    path = [(1, (5.5, -0.5, 3.2)), (14, (3.0, -0.8, 2.9)), (26, (0.5, -1.2, 3.1)), (38, (-1.8, -1.0, 2.4)),
            (52, (-3.2, -0.6, 1.4)), (64, (-2.6, -0.4, 0.6)), (74, bee_home)]
    for f, p in path:
        key(bee, f, loc=Vector(p))
    key(bee, 1, rot=(0, 0, math.radians(0)))
    key(bee, 40, rot=(0, math.radians(10), math.radians(-10)))
    key(bee, 74, rot=(0, math.radians(-6), 0))
    key(bee, 90, loc=bee_home + Vector((0, 0, 0.12)))
    key(bee, 105, loc=bee_home)
    key(bee, 120, loc=bee_home + Vector((0, 0, 0.1)))
    # wing flap
    for w in wings:
        base = w.rotation_euler.copy()
        for f in range(1, 123, 2):
            a = math.radians(28 if (f // 2) % 2 else -18)
            key(w, f, rot=(base.x + a, base.y, base.z))
        ease_all(w, 'LINEAR')
    # confetti bursts out from behind the word
    for o, home, s0 in confetti:
        r0 = o.rotation_euler.copy()
        key(o, 1, loc=Vector((0, 0.6, 1.0)), scl=(0.001, 0.001, 0.001), rot=r0)
        key(o, 62, loc=Vector((0, 0.6, 1.0)), scl=(0.001, 0.001, 0.001))
        key(o, 78, loc=home, scl=s0, rot=(r0.x + 3, r0.y + 2, r0.z))
        key(o, 105, loc=home + Vector((0, 0, -0.25)), rot=(r0.x + 4, r0.y + 3, r0.z + 1))
else:
    # still: settle bee and confetti only lightly (fewer, tidy)
    for o, home, s0 in confetti:
        o.hide_render = True
    keep = [c for c in confetti][:0]

sc.render.resolution_x = 1000
sc.render.resolution_y = 1000
sc.render.film_transparent = (MODE == 'still')
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA' if MODE == 'still' else 'RGB'

if MODE == 'icon':
    for o in list(sc.objects):
        if o.name.startswith(('Play','Let','star','cf')) or (o.type=='MESH' and o.parent is None and o.name.startswith(('Cube','Sphere','L'))):
            o.hide_render = True
    for o, home, s0 in confetti:
        o.hide_render = True
    star.hide_render = True
    for L in letters:
        L.hide_render = True
        for ch in L.children:
            ch.hide_render = True
    sc.render.resolution_x = 512
    sc.render.resolution_y = 512
    cam_d.lens = 85
    tgt = bee.location + Vector((-0.05, 0, 0.05))
    cam.location = tgt + Vector((-0.6, -4.2, 0.5))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
elif MODE == 'still':
    sc.render.resolution_x = 1400
    sc.render.resolution_y = 820
    cam.location = target + Vector((0.0, -17.5, 2.6))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
elif MODE == 'test':
    sc.frame_set(FRAME)
    sc.render.resolution_percentage = 50
    sc.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
else:
    ee.taa_render_samples = 20
    sc.render.resolution_x = 900
    sc.render.resolution_y = 900
    sc.render.filepath = OUT.rstrip('/') + '/f_'
    bpy.ops.render.render(animation=True)
