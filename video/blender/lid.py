# The laptop shot: a generic aluminium laptop on the same black floor, its real Pulli screen on the
# display, closing on its hinge.
#   Blender -b -P video/blender/lid.py -- --out DIR --screen IMAGE [--frames 0,30] [--size 1920 1080] [--samples 40]
import argparse, math, os, sys
import bmesh, bpy
from mathutils import Vector

args = argparse.ArgumentParser()
args.add_argument("--out", required=True)
args.add_argument("--screen", required=True)
args.add_argument("--frames", default="")
args.add_argument("--size", nargs=2, type=int, default=[1920, 1080])
args.add_argument("--samples", type=int, default=40)
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
LENGTH = 48
W, D, BASE, LID = 31.0, 22.0, .9, .55   # Centimetres: width, depth, base and lid thickness.

scene = bpy.context.scene
scene.unit_settings.scale_length = 0.01
for block in list(bpy.data.objects):
    bpy.data.objects.remove(block)

def material(name, color, rough=.4, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    return m

def outline(w, d, r, steps=14):
    pts = []
    for cx, cy, a in ((w/2-r, d/2-r, 0), (-w/2+r, d/2-r, 90), (-w/2+r, -d/2+r, 180), (w/2-r, -d/2+r, 270)):
        for i in range(steps + 1):
            t = math.radians(a + 90 * i / steps)
            pts.append((cx + r*math.cos(t), cy + r*math.sin(t)))
    return pts

def slab(name, pts, z0, z1, mat, bevel=0., parent=None):
    mesh = bpy.data.meshes.new(name); bm = bmesh.new()
    low = [bm.verts.new((x, y, z0)) for x, y in pts]; top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(low[::-1]); bm.faces.new(top)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((low[i], low[j], top[j], top[i]))
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method, b.angle_limit = bevel, 4, "ANGLE", math.radians(30)
    for p in mesh.polygons:
        p.use_smooth = True
    obj.modifiers.new("n", "WEIGHTED_NORMAL")
    if parent:
        obj.parent = parent
    return obj

alu = material("alu", (.62, .63, .66), rough=.3, metal=1)
black = material("black", (.006, .006, .007), rough=.3, coat=.8)
keys = material("keys", (.012, .012, .014), rough=.5)
base = bpy.data.objects.new("base", None); scene.collection.objects.link(base)
slab("deck", outline(W, D, 1.1), 0, BASE, alu, bevel=.12, parent=base)
slab("pad", outline(12.6, 7.8, .5), BASE, BASE + .006, material("pad", (.5, .51, .54), rough=.26, metal=1), parent=base).location = (0, -D * .3, 0)
keycap = material("key", (.018, .018, .02), rough=.42)
rows = [(14, 1.72), (14, 1.72), (14, 1.72), (13, 1.72), (12, 1.72)]
well = slab("well", outline(W - 3.1, 10.1, .5), BASE - .02, BASE + .004, material("well", (.08, .08, .09), rough=.5), parent=base)
well.location = (0, 4.2, 0)
y = 8.05
for count, pitch in rows:
    x = -(count - 1) * pitch / 2
    for i in range(count):
        slab("k", outline(pitch - .2, 1.5, .24), BASE, BASE + .09, keycap, bevel=.03, parent=base).location = (x + i * pitch, y, 0)
    y -= 1.82
slab("space", outline(9.4, 1.5, .24), BASE, BASE + .09, keycap, bevel=.03, parent=base).location = (0, y, 0)
for side in (-1, 1):
    for row in range(6):
        for col in range(5):
            bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=.02, location=(side * (W / 2 - 1.05 + col * .17 - .34), 2 + row * 1.0, BASE))
            bpy.context.object.data.materials.append(material("grille", (.01, .01, .01))); bpy.context.object.parent = base

hinge = bpy.data.objects.new("hinge", None); scene.collection.objects.link(hinge)
hinge.location = (0, D / 2 - .2, BASE + LID / 2)
# The lid is modelled shut, screen facing down; the hinge opens it.
back = slab("lid", outline(W, D, 1.1), -LID / 2, LID / 2, alu, bevel=.1, parent=hinge)
back.location = (0, -D / 2, 0)
slab("bezel", outline(W - .05, D - .05, 1.05), -LID / 2 - .015, -LID / 2, black, parent=hinge).location = (0, -D / 2, 0)
screen = bpy.data.materials.new("screen"); screen.use_nodes = True
nt = screen.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(args.screen); em.inputs["Strength"].default_value = .55
nt.links.new(tex.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
sw, sh = W - 1.4, (W - 1.4) * 720 / 1120
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -D / 2, -LID / 2 - .017), rotation=(math.pi, 0, 0))
display = bpy.context.object; display.scale = (sw, sh, 1); display.parent = hinge
display.data.materials.append(screen)

bpy.ops.mesh.primitive_plane_add(size=1200)
floor = material("floor", (.0008, .0008, .001), rough=.36)
floor.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .14
bpy.context.object.data.materials.append(floor)
world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); scene.world = world

def strip(name, location, rotation, size, power, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA"); d.shape = "RECTANGLE"; d.size, d.size_y = size; d.energy = power; d.color = color
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o)
    o.location, o.rotation_euler = location, rotation

def reflector(name, location, rotation, size, strength):
    bpy.ops.mesh.primitive_plane_add(size=1, location=location, rotation=rotation)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    r = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], r.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = False; o.visible_diffuse = False; o.visible_shadow = False; o.visible_transmission = False

reflector("soft-top", (0, 6, 70), (0, 0, 0), (120, 90), 1.0)
reflector("soft-left", (-80, 0, 24), (0, math.radians(80), 0), (46, 110), 1.3)
reflector("soft-right", (80, 0, 24), (0, math.radians(-80), 0), (46, 110), 1.0)
strip("left", (-52, 10, 22), (math.radians(78), 0, math.radians(-90)), (3, 70), 11000)
strip("right", (52, 6, 20), (math.radians(78), 0, math.radians(90)), (3, 70), 8000, (.88, .92, 1))
strip("top", (0, 34, 60), (math.radians(-22), 0, 0), (70, 4), 9000, (.92, .95, 1))
strip("front", (0, -70, 26), (math.radians(72), 0, 0), (60, 3), 2600)

cam = bpy.data.cameras.new("cam"); cam.lens = 60; cam.sensor_width = 36
camera = bpy.data.objects.new("cam", cam); scene.collection.objects.link(camera)
camera.location = (0, -86, 21); focus = Vector((0, 0, 14.5))
camera.rotation_euler = (focus - camera.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = camera

scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = args.size
scene.render.image_settings.file_format = "PNG"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - High Contrast"
scene.view_settings.exposure = .9
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"; prefs.get_devices()
for device in prefs.devices:
    device.use = True
scene.cycles.device = "GPU"

OPEN = math.radians(112)   # Open: the lid leans back from flat by this far from shut.
import numpy as np
frames = [int(f) for f in args.frames.split(",") if f] or list(range(LENGTH))
os.makedirs(args.out, exist_ok=True)
base_samples = args.samples
for frame in frames:
    target = os.path.join(args.out, f"lid-{frame:03d}.png")
    subs = 6 if frame > 24 else 1
    scene.cycles.samples = max(12, base_samples // subs)
    total = None
    for sub in range(subs):
        t = (frame + sub / subs * .6) / (LENGTH - 1)
        hinge.rotation_euler = (-OPEN * (1 - min(t, 1) ** 2.6), 0, 0)
        bpy.context.view_layer.update()
        scene.render.filepath = target
        bpy.ops.render.render(write_still=True)
        if subs > 1:
            image = bpy.data.images.load(target)
            pixels = np.array(image.pixels[:], dtype=np.float32)
            total = pixels if total is None else total + pixels
            size = image.size[:]
            bpy.data.images.remove(image)
    if subs > 1:
        result = bpy.data.images.new("blur", size[0], size[1], alpha=True)
        result.pixels = (total / subs).tolist()
        result.filepath_raw = target; result.file_format = "PNG"; result.save()
        bpy.data.images.remove(result)
