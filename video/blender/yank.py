# The film's hero shot: a phone on a black floor, a white USB-C cable yanked out of it, photoreal in
# Cycles. The cable is a real rope simulation, so it whips and settles by itself.
#   Blender -b -P video/blender/yank.py -- --out DIR [--frames 0,30,60] [--size 1280 720] [--samples 64]
import argparse, math, os, sys
import bmesh, bpy
import numpy as np
from mathutils import Vector

args = argparse.ArgumentParser()
args.add_argument("--out", required=True)
args.add_argument("--frames", default="")
args.add_argument("--size", nargs=2, type=int, default=[1280, 720])
args.add_argument("--samples", type=int, default=64)
args.add_argument("--screen", default="")
args.add_argument("--blur", type=int, default=4)
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:])
FPS, LENGTH = 60, 150
T_PULL = 20   # The hand starts pulling.

# Units: 1 = 1 cm. The phone lies screen up, its port end facing -Y, its centre on the Y axis.
W, L, T, R_CORNER = 7.4, 16.0, 0.82, 1.15
PORT = Vector((0, 0, T / 2))

scene = bpy.context.scene
scene.unit_settings.scale_length = 0.01
for block in list(bpy.data.objects):
    bpy.data.objects.remove(block)

def material(name, color, rough=.4, metal=0., coat=0., emit=None, strength=1.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = .04
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = strength
    return m

def rounded_outline(w, l, r, steps=16):
    points = []
    for cx, cy, a in ((w/2-r, l/2-r, 0), (-w/2+r, l/2-r, 90), (-w/2+r, -l/2+r, 180), (w/2-r, -l/2+r, 270)):
        for i in range(steps + 1):
            t = math.radians(a + 90 * i / steps)
            points.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return points

def slab(name, outline, z0, z1, mat, bevel=0., segments=4, location=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    low = [bm.verts.new((x, y, z0)) for x, y in outline]
    top = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(low[::-1]); bm.faces.new(top)
    n = len(outline)
    for i in range(n):
        bm.faces.new((low[i], low[(i+1) % n], top[(i+1) % n], top[i]))
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, segments, "ANGLE", math.radians(30)
    for p in mesh.polygons:
        p.use_smooth = True
    w = obj.modifiers.new("n", "WEIGHTED_NORMAL")
    return obj

metal = material("frame", (.3, .305, .32), rough=.2, metal=1)
glass = material("glass", (.004, .004, .005), rough=.05, coat=1)
back = material("back", (.012, .013, .016), rough=.32, coat=.6)
dark = material("port", (.002, .002, .002), rough=.5)
shell = material("shell", (.82, .83, .85), rough=.14, metal=1)
tongue = material("tongue", (.02, .02, .022), rough=.4)
rubber = material("rubber", (.95, .95, .94), rough=.32)

# The phone. Its centre is +L/2 from the port.
phone = bpy.data.objects.new("phone", None); scene.collection.objects.link(phone)
phone.location = (0, L / 2, 0)
parts = [slab("body", rounded_outline(W, L, R_CORNER), 0, T, metal, bevel=.1)]
parts.append(slab("front", rounded_outline(W - .1, L - .1, R_CORNER - .05), T - .03, T + .012, glass, bevel=.02, segments=2))
screen_mat = bpy.data.materials.new("screen"); screen_mat.use_nodes = True
nodes, links = screen_mat.node_tree.nodes, screen_mat.node_tree.links
nodes.clear()
out = nodes.new("ShaderNodeOutputMaterial")
mix = nodes.new("ShaderNodeAddShader")
emission = nodes.new("ShaderNodeEmission"); emission.inputs["Strength"].default_value = .3
gloss = nodes.new("ShaderNodeBsdfPrincipled")
gloss.inputs["Base Color"].default_value = (.002, .002, .002, 1); gloss.inputs["Roughness"].default_value = .05
links.new(emission.outputs[0], mix.inputs[0]); links.new(gloss.outputs[0], mix.inputs[1]); links.new(mix.outputs[0], out.inputs[0])
if args.screen and os.path.exists(args.screen):
    tex = nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(args.screen)
    links.new(tex.outputs[0], emission.inputs["Color"])
else:
    emission.inputs["Color"].default_value = (.05, .09, .3, 1)
display = slab("display", rounded_outline(W - .42, L - .42, R_CORNER - .2), T + .012, T + .014, screen_mat)
mesh = display.data
uv = mesh.uv_layers.new(name="UVMap")
for poly in mesh.polygons:
    for li in poly.loop_indices:
        co = mesh.vertices[mesh.loops[li].vertex_index].co
        uv.data[li].uv = (co.x / (W - .42) + .5, co.y / (L - .42) + .5)
parts.append(display)
hole = bpy.ops.mesh.primitive_cylinder_add(radius=.19, depth=.01, location=(0, L / 2 - .78, T + .018))
bpy.context.object.data.materials.append(dark); parts.append(bpy.context.object)
for part in parts:
    part.parent = phone

# The port, speaker holes and buttons on the -Y end.
def stadium(width, height, steps=10):
    r = height / 2
    pts = [(width/2 - r + r*math.cos(t), r*math.sin(t)) for t in np.linspace(-math.pi/2, math.pi/2, steps)]
    pts += [(-width/2 + r + r*math.cos(t), r*math.sin(t)) for t in np.linspace(math.pi/2, 3*math.pi/2, steps)]
    return pts

port = slab("port", stadium(.92, .34), 0, .02, dark)
port.rotation_euler = (math.pi / 2, 0, 0); port.location = (0, .002, T / 2)
lip = slab("lip", stadium(.98, .38), 0, .012, material("lip", (.5, .5, .52), rough=.25, metal=1))
lip.rotation_euler = (math.pi / 2, 0, 0); lip.location = (0, .004, T / 2)
hole = slab("hole", stadium(.88, .29), 0, .014, dark)
hole.rotation_euler = (math.pi / 2, 0, 0); hole.location = (0, -.001, T / 2)
pins = slab("pins", stadium(.56, .05), 0, .016, material("pins", (.75, .55, .2), rough=.3, metal=1))
pins.rotation_euler = (math.pi / 2, 0, 0); pins.location = (0, -.003, T / 2)
for i in range(7):
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=.052, depth=.02, location=(side * (1.3 + i * .2), .0, T / 2), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(dark)

# USB-C plug: slim moulded boot, ribbed strain relief, stainless shell, dark tongue with contacts.
plug = bpy.data.objects.new("plug", None); scene.collection.objects.link(plug)
BOOT = 2.15
boot = slab("boot", stadium(1.12, .54, 16), -BOOT, 0, rubber, bevel=.09, segments=6)
boot.rotation_euler = (-math.pi / 2, 0, 0); boot.parent = plug
seam = slab("seam", stadium(1.125, .545, 16), -.62, -.6, material("seam", (.5, .5, .5), rough=.5))
seam.rotation_euler = (-math.pi / 2, 0, 0); seam.parent = plug
for i in range(5):
    w = .5 - i * .05
    rib = slab(f"rib{i}", stadium(w, w * .72, 12), -BOOT - .1 - i * .17, -BOOT - i * .17, rubber, bevel=.03, segments=3)
    rib.rotation_euler = (-math.pi / 2, 0, 0); rib.parent = plug
metal_shell = slab("shell", stadium(.84, .262, 16), -.1, .68, shell, bevel=.016, segments=3)
metal_shell.rotation_euler = (-math.pi / 2, 0, 0); metal_shell.parent = plug
inner = slab("inner", stadium(.74, .17, 12), .4, .682, tongue)
inner.rotation_euler = (-math.pi / 2, 0, 0); inner.parent = plug
blade = slab("blade", stadium(.6, .05, 8), .42, .67, material("blade", (.16, .13, .06), rough=.3, metal=1))
blade.rotation_euler = (-math.pi / 2, 0, 0); blade.parent = plug

# The rope: verlet points, stiff enough to hold curves, on a floor with friction.
N, SEG, RADIUS = 96, .75, .135
def simulate():
    dt = 1 / (FPS * 8)
    x = np.zeros((N, 3))
    tip = np.array([0., -.72, T / 2])          # Back of the shell, seated in the port.
    start = np.array([0., -.72 - BOOT - .9, T / 2])  # Where the lead leaves the boot.
    # The lead leaves the port straight, drops to the floor, then wanders right and out of shot.
    x[0] = start
    for i in range(1, N):
        u = i / (N - 1)
        heading = math.radians(-90 + 118 * min(u * 3.2, 1) ** 1.4 - 62 * math.sin(max(u - .3, 0) * 5.2))
        x[i] = x[i - 1] + SEG * np.array([math.cos(heading), math.sin(heading), 0])
        x[i, 2] = RADIUS + (T / 2 - RADIUS) * max(0, 1 - i / 9) ** 2
    # Even out the spacing before it begins.
    prev = x.copy()
    frames = []
    def solve(p, pin, straight=True):
        for _ in range(14):
            d = p[1:] - p[:-1]
            length = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            c = (length - SEG) / length * d * .5
            p[:-1] += c; p[1:] -= c
            bend = p[2:] + p[:-2] - 2 * p[1:-1]      # Stiffness: straightens tight bends.
            p[1:-1] += bend * .16
            p[2:] -= bend * .04; p[:-2] -= bend * .04
            p[:, 2] = np.maximum(p[:, 2], RADIUS)
            if pin is not None:
                p[0] = pin
                if straight:
                    for k in (1, 2, 3):
                        p[k] = pin + np.array([0., -SEG * k, 0.])
            p[-1] = far
        return p
    far = x[-1].copy()
    for _ in range(600):
        x = solve(x, start); prev = x.copy()
    held = True
    hand = start.copy(); hand_v = np.zeros(3)
    plug_dir = []
    for frame in range(LENGTH):
        for sub in range(8):
            t = frame / FPS + sub * dt
            # The hand: a hard straight pull, then the plug drops to the floor and bounces once.
            age = (frame + sub / 8 - T_PULL) / FPS
            out = start + np.array([-.7, -2.6, 1.3])
            land = np.array([-3.4, -6.4, .34])
            if age < 0:
                hand = start.copy()
            elif age < .14:
                hand = start + (out - start) * (age / .14) ** 2.4
            elif age < .44:
                u = (age - .14) / .3
                hand = out + (land - out) * u ** 1.3
                hand[2] = out[2] * (1 - u) ** 2 + .34 + 2.6 * u * (1 - u)
            else:
                u = min((age - .44) / .2, 1)
                hand = land + np.array([-.7 * math.sin(u * math.pi / 2), -.4 * math.sin(u * math.pi / 2), .6 * math.sin(u * math.pi)])
            held = age < .1
            v = (x - prev) * .988
            prev = x.copy()
            x = x + v
            x[:, 2] -= 981 * dt * dt * .35
            low = x[:, 2] <= RADIUS + .001
            x[low, :2] -= (x[low, :2] - prev[low, :2]) * .42    # Floor friction.
            x = solve(x, hand, held)
        frames.append(x.copy())
    return frames

rope = simulate()

cable_data = bpy.data.curves.new("cable", "CURVE")
cable_data.dimensions = "3D"; cable_data.bevel_depth = RADIUS; cable_data.bevel_resolution = 6
cable_data.resolution_u = 6
spline = cable_data.splines.new("NURBS"); spline.points.add(N - 1); spline.use_endpoint_u = True; spline.order_u = 4
cable = bpy.data.objects.new("cable", cable_data); scene.collection.objects.link(cable)
cable_data.materials.append(rubber)

def set_frame(frame):
    low = int(frame); mix = frame - low
    p = rope[low] if low + 1 >= len(rope) else rope[low] * (1 - mix) + rope[low + 1] * mix
    for i in range(N):
        spline.points[i].co = (*p[i], 1)
    head, next_ = Vector(p[0]), Vector(p[3])
    forward = (head - next_).normalized()
    plug.location = head + forward * (BOOT + .9)
    plug.rotation_euler = (forward.to_track_quat("Y", "Z")).to_euler()

# The floor: black, glossy enough to mirror the rim light, as in the reference.
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, 0))
floor = material("floor", (.0008, .0008, .001), rough=.42)
floor.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .12
bpy.context.object.data.materials.append(floor)

world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
scene.world = world

def strip(name, location, rotation, size, power, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"; data.size, data.size_y = size; data.energy = power; data.color = color
    obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj)
    obj.location, obj.rotation_euler = location, rotation
    return obj

# Thin strips: they draw edges and leave everything else in the dark.
strip("rim-back", (30, 40, 5), (math.radians(-84), 0, math.radians(32)), (40, 1.6), 9000, (.9, .94, 1))
strip("low-front", (-20, -30, 5), (math.radians(83), 0, math.radians(-34)), (34, 2.2), 2200)
strip("top-soft", (-5, -10, 42), (0, 0, 0), (26, 20), 3400)
strip("rim-left", (-34, -2, 11), (math.radians(80), 0, math.radians(-90)), (2.4, 60), 2400)
strip("edge-right", (32, -16, 15), (math.radians(68), 0, math.radians(62)), (2.4, 44), 1500, (.86, .91, 1))
strip("fill-front", (-10, -30, 34), (math.radians(40), 0, math.radians(-18)), (14, 14), 180)

def reflector(name, location, rotation, size, strength):
    bpy.ops.mesh.primitive_plane_add(size=1, location=location, rotation=rotation)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    r = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], r.inputs[0])
    o.data.materials.append(m)
    o.visible_camera = False; o.visible_diffuse = False; o.visible_shadow = False; o.visible_transmission = False

reflector("soft-top", (0, 8, 46), (0, 0, 0), (70, 60), 1.1)
reflector("soft-left", (-46, -8, 14), (0, math.radians(80), 0), (26, 70), 1.6)
reflector("soft-front", (6, -52, 16), (math.radians(78), 0, 0), (70, 16), .9)

camera_data = bpy.data.cameras.new("cam")
camera_data.lens = 92; camera_data.sensor_width = 36
camera_data.dof.use_dof = True; camera_data.dof.aperture_fstop = 3.2
camera = bpy.data.objects.new("cam", camera_data); scene.collection.objects.link(camera)
camera.location = (15.5, -33, 12.5)
focus = Vector((-.8, -2.6, .6))
camera.rotation_euler = (focus - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.dof.focus_distance = (focus - camera.location).length
scene.camera = camera

scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = args.size
scene.render.fps = FPS
scene.render.film_transparent = False
scene.render.use_motion_blur = False
scene.render.image_settings.file_format = "PNG"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - High Contrast"
scene.view_settings.exposure = .95
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for device in prefs.devices:
    device.use = True
scene.cycles.device = "GPU"

frames = [int(f) for f in args.frames.split(",") if f] or list(range(LENGTH))
os.makedirs(args.out, exist_ok=True)
def moving(frame):
    return frame + 1 < len(rope) and np.abs(rope[frame + 1] - rope[frame]).max() > .02

for frame in frames:
    target = os.path.join(args.out, f"yank-{frame:03d}.png")
    subs = args.blur if moving(frame) else 1
    scene.cycles.samples = max(10, args.samples // subs)
    total = None
    for sub in range(subs):
        set_frame(frame + sub / subs * .6)   # A 216 degree shutter.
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
