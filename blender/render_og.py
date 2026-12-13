"""
GEARS — social preview: the CPU fully exploded, rendered with a soft shadow on a transparent background.
Composited into web/public/og.png by blender/compose_og.py.

blender -b --factory-startup --python blender/render_og.py -- <out.png>
"""
import bpy, sys, os, math
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "web", "public", "models", "comp_cpu.glb"))

# explode every part like the story's last step ("explode" is stored in three.js axes: x, y-up, z-front)
for o in bpy.data.objects:
    if o.name.startswith("PART_") and "explode" in o:
        e = o["explode"]
        o.location = o.location + Vector((e[0], -e[2], e[1])) * 1.0
bpy.context.view_layer.update()

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c, r = (lo + hi) / 2, (hi - lo).length / 2

sc = bpy.context.scene
try:
    sc.render.engine = "CYCLES"
except TypeError:
    pass
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 1400, 1260   # composited at half size: crisp edges
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

# no shadow catcher: it also brightens the background; compose_og.py paints a soft contact shadow

# camera: three-quarter view from the front-right, slightly high (as in the story)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 70
d = Vector((0.85, -1.0, 0.95)).normalized()
cam.location = c + d * r * 4.6
cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.clip_start, cam.data.clip_end = r * 0.01, r * 50

# lights: key (soft area), cool rim, bright neutral world
def area(name, loc, energy, size, color=(1, 1, 1)):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    l.data.energy, l.data.size, l.data.color = energy, size, color
    l.location = loc
    l.rotation_euler = (c - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(l)
area("key", c + Vector((r * 2.5, -r * 2.0, r * 4.0)), 2.2 * (r / 0.05) ** 2, r * 2.5)
area("rim", c + Vector((-r * 3.0, r * 2.5, r * 1.5)), 1.4 * (r / 0.05) ** 2, r * 2.0, (0.62, 0.75, 1.0))
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.93, 0.95, 0.98, 1)
bg.inputs[1].default_value = 0.35

sc.render.filepath = out
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
bpy.ops.render.render(write_still=True)
print("OG_RENDER_OK", out)
