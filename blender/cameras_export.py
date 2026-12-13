"""
GEARS — write the tuned CAM_<i> / TGT_<i> positions back to web/src/cameras.json
(three.js coords). The web reads that file and overrides story.js cam/target.

Live/MCP:  exec(open(r"<repo>/blender/cameras_export.py").read())
Headless:  blender -b blender/gears_pc.blend --python blender/cameras_export.py
"""
import bpy, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(
    globals().get("__file__") or os.path.join(os.getcwd(), "blender", "x.py"))))
if not os.path.isdir(os.path.join(ROOT, "web", "src")):
    ROOT = r"C:\Users\amass\gears"
OUT = os.path.join(ROOT, "web", "src", "cameras.json")

def t(v):  # blender (x, y, z) -> three.js (x, z, -y)
    return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]

bpy.context.view_layer.update()
cams = sorted((o for o in bpy.data.objects if o.name.startswith("CAM_")), key=lambda o: o.name)
out = []
for cam in cams:
    tgt = bpy.data.objects[cam.name.replace("CAM_", "TGT_")]
    out.append({"title": cam.get("title", cam.name),
                "cam": t(cam.matrix_world.translation),
                "target": t(tgt.matrix_world.translation)})
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
print(f"GEARS_EXPORT {len(out)} cameras -> {OUT}")
