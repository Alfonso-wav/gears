"""
GEARS — build one Blender camera per scroll step from web/src/story.js
(or from web/src/cameras.json if it was already tuned).

For every step i:
  CAM_<i>  camera (Track To -> TGT_<i>), same vertical FOV / view offset as the web
  TGT_<i>  empty the camera looks at
  timeline marker at frame 1 + 20*i bound to CAM_<i>, with every PART_* keyframed
  to that step's exploded position -> scrub the timeline to preview each step.

Move CAM_<i> / TGT_<i> to fine-tune, then run cameras_export.py.

Headless:  blender -b blender/gears_pc.blend --python blender/cameras_setup.py
Live/MCP:  exec(open(r"<repo>/blender/cameras_setup.py").read())
"""
import bpy, json, math, os, subprocess
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(
    globals().get("__file__") or os.path.join(os.getcwd(), "blender", "x.py"))))
if not os.path.exists(os.path.join(ROOT, "web", "src", "story.js")):
    ROOT = r"C:\Users\amass\gears"
STORY = os.path.join(ROOT, "web", "src", "story.js").replace("\\", "/")
TUNED = os.path.join(ROOT, "web", "src", "cameras.json")
FRAME_STEP = 20
WEB_FOV = 32.0         # must match main.js (desktop)
WEB_VIEW_SHIFT = -0.16  # main.js setViewOffset(-0.16 * w)

def b(v):  # three.js (x, y, z) -> blender (x, -z, y)
    return Vector((v[0], -v[2], v[1]))

js = ("import('file:///" + STORY + "').then(m => console.log(JSON.stringify("
      "m.STEPS.map(({html, ...s}) => s))))")
steps = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", js], text=True))
tuned = json.load(open(TUNED, encoding="utf-8")) if os.path.exists(TUNED) else []

scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = 1440, 900

# clean previous run
for ob in [o for o in bpy.data.objects if o.name.startswith(("CAM_", "TGT_"))]:
    bpy.data.objects.remove(ob, do_unlink=True)
scene.timeline_markers.clear()
col = bpy.data.collections.get("GEARS_cameras") or bpy.data.collections.new("GEARS_cameras")
if col.name not in scene.collection.children:
    scene.collection.children.link(col)

parts = {o.name[5:]: o for o in bpy.data.objects if o.name.startswith("PART_")}
for pid, ob in parts.items():
    if "base" not in ob:
        ob["base"] = list(ob.location)
    ob.animation_data_clear()
    for ch in ob.children_recursive:
        ch.animation_data_clear()

for i, s in enumerate(steps):
    t = tuned[i] if i < len(tuned) and tuned[i].get("title") == s["title"] else s
    tgt = bpy.data.objects.new(f"TGT_{i:02d}", None)
    tgt.empty_display_type = "SPHERE"
    tgt.empty_display_size = 0.01
    tgt.location = b(t["target"])
    col.objects.link(tgt)

    cd = bpy.data.cameras.new(f"CAM_{i:02d}")
    cd.sensor_fit = "VERTICAL"
    cd.angle_y = math.radians(WEB_FOV)
    cd.shift_x = WEB_VIEW_SHIFT
    cd.clip_start, cd.clip_end = 0.01, 20
    cam = bpy.data.objects.new(f"CAM_{i:02d}", cd)
    cam.location = b(t["cam"])
    cam["title"] = s["title"]
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis, con.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    col.objects.link(cam)

    f = 1 + FRAME_STEP * i
    m = scene.timeline_markers.new(f"{i:02d} {s['title']}", frame=f)
    m.camera = cam

    ex = s.get("explode", {})
    for pid, ob in parts.items():
        amt = ex.get(pid, ex.get("*", 0))
        ob.location = Vector(ob["base"]) + b(ob["explode"]) * amt
        for ff in (f, f + FRAME_STEP // 2):  # hold, then ease to next step
            ob.keyframe_insert("location", frame=ff)
        if pid == "glass":  # the web fades the glass out once it moves away
            for ch in ob.children_recursive:
                ch.hide_render = ch.hide_viewport = amt > 0.3
                ch.keyframe_insert("hide_render", frame=f)
                ch.keyframe_insert("hide_viewport", frame=f)

scene.frame_start, scene.frame_end = 1, 1 + FRAME_STEP * (len(steps) - 1)
scene.frame_set(1)
scene.camera = bpy.data.objects["CAM_00"]
if bpy.app.background:
    bpy.ops.wm.save_mainfile()
print(f"GEARS_CAMS {len(steps)} steps, tuned={'yes' if tuned else 'no'}")
