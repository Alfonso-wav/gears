"""
GEARS — shared procedural-modelling helpers (Blender bpy).

Conventions (same as build_pc.py):
- metres, Z up; every exploding piece is an Empty named PART_<id> with custom props
  explode=[x,y,z] (three.js coords: Y up) and label.
- meshes named *_rotor with prop spin=1 spin around their local Y in three.js.
Call reset() before building each model and export_glb() at the end.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler

COL = None
CUTTERS = []
M = {}

# ---------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def mat(name, hexc, metal=0.0, rough=0.5, emit=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*srgb(hexc), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*srgb(emit), 1)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m

def make_materials():
    # PBR values follow the "materials" skill (arjun988/blender-skills): metallic is
    # binary (0 = paint/plastic/ceramic/PCB, 1 = bare metal); roughness per surface type.
    return dict(
        chassis=mat("chassis", "#1c1e23", 0.0, 0.42),            # powder-coated steel = paint
        chassis_dark=mat("chassis_dark", "#111216", 0.0, 0.55),
        glass=mat("glass", "#a9bccc", 0.0, 0.05, alpha=0.18),   # replaced by a physical material in the web
        pcb=mat("pcb_black", "#16191d", 0.0, 0.62),
        pcb_green=mat("pcb_green", "#123b2b", 0.0, 0.55),
        alu=mat("aluminium", "#9aa0a8", 1.0, 0.32),
        alu_dark=mat("aluminium_dark", "#3a3f47", 1.0, 0.38),   # anodised
        steel=mat("steel", "#8d939b", 1.0, 0.4),
        copper=mat("copper", "#c27a48", 1.0, 0.28),
        nickel=mat("nickel", "#cfd3d8", 1.0, 0.18),
        gold=mat("gold", "#d9a93e", 1.0, 0.25),
        plastic=mat("plastic_black", "#0d0e10", 0.0, 0.45),
        plastic_grey=mat("plastic_grey", "#3b3e45", 0.0, 0.5),
        chip=mat("chip", "#0b0c0e", 0.0, 0.35),
        substrate=mat("substrate", "#1d5a3a", 0.0, 0.45),
        silicon=mat("silicon", "#283253", 0.7, 0.18),           # stylised: keeps the die's sheen readable
        silicon_core=mat("silicon_core", "#41507e", 0.6, 0.25),
        silicon_cache=mat("silicon_cache", "#5b4a86", 0.6, 0.25),
        tim=mat("tim_indium", "#b8bcc2", 1.0, 0.35),
        thermal_pad=mat("thermal_pad", "#7d8a99", 0.0, 0.85),
        smd=mat("smd_cap", "#b59a6a", 0.0, 0.5),                # ceramic
        ferrite=mat("ferrite", "#2b2b2e", 0.0, 0.6),            # ceramic
        tape=mat("transformer_tape", "#e0b93c", 0.0, 0.55),
        capsleeve=mat("cap_sleeve", "#1f2c48", 0.0, 0.4),       # PVC sleeve
        x2cap=mat("x2_cap", "#d9c24a", 0.0, 0.5),
        rubber=mat("rubber", "#3b3f46", 0.0, 0.9),
        choke=mat("choke", "#3d4046", 1.0, 0.45),
        dielectric=mat("dielectric", "#23362b", 0.0, 0.7),
        fan_blade=mat("fan_blade", "#1d1f24", 0.0, 0.5),
        led=mat("led_amber", "#ff8a1f", 0.0, 0.4, emit="#ff7a12", strength=6.0),
        led_soft=mat("led_soft", "#ffd2a0", 0.0, 0.3, emit="#ffb366", strength=3.0),
        shroud=mat("gpu_shroud", "#202328", 0.0, 0.4),          # plastic shroud
        backplate=mat("gpu_backplate", "#2b2f36", 1.0, 0.35),
        ram_spreader=mat("ram_spreader", "#262a31", 1.0, 0.3),
        psu=mat("psu_body", "#141518", 0.0, 0.6),               # painted steel
        label=mat("label_white", "#d8dade", 0.0, 0.6),
    )

def reset():
    """Empty scene + fresh materials. Headless use only (wipes the open file)."""
    global COL, CUTTERS, M
    bpy.ops.wm.read_factory_settings(use_empty=True)
    COL = bpy.context.scene.collection
    CUTTERS = []
    M = make_materials()

# ---------------------------------------------------------------- geometry
AXIS_ROT = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}

def _finish(name, bm, material, parent, loc, rot, bevel=0.0, segs=3):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if material:
        me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    if bevel > 0:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = segs
        md.limit_method = "ANGLE"
    return ob

def _off(parent, local):
    return Vector() if (local or parent is None) else Vector(parent.location)

def box(parent, name, size, center, material, bevel=0.0, local=False, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return _finish(name, bm, material, parent, Vector(center) - _off(parent, local), rot, bevel)

def box_minmax(parent, name, mn, mx, material, bevel=0.0):
    mn, mx = Vector(mn), Vector(mx)
    return box(parent, name, mx - mn, (mn + mx) / 2, material, bevel)

def cyl(parent, name, r, depth, center, material, axis="Z", segs=32, bevel=0.0, local=False, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    return _finish(name, bm, material, parent, Vector(center) - _off(parent, local), AXIS_ROT[axis], bevel)

def boxes(parent, name, specs, material, local=False):
    """Many boxes merged into one mesh. specs: (size, center[, rot_z])."""
    bm = bmesh.new()
    off = _off(parent, local)
    for s in specs:
        size, c = s[0], s[1]
        rz = s[2] if len(s) > 2 else 0.0
        m = Matrix.Translation(Vector(c) - off) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((*size, 1))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return _finish(name, bm, material, parent, Vector(), (0, 0, 0))

def cyls(parent, name, specs, material, segs=24, local=False):
    """Many cylinders merged. specs: (r, depth, center, axis)."""
    bm = bmesh.new()
    off = _off(parent, local)
    for r, d, c, ax in specs:
        m = Matrix.Translation(Vector(c) - off) @ Euler(AXIS_ROT[ax]).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d, matrix=m)
    return _finish(name, bm, material, parent, Vector(), (0, 0, 0))

def ring(parent, name, rin, rout, depth, center, material, axis="Z", segs=48, local=False):
    bm = bmesh.new()
    vs = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        vs.append([bm.verts.new((rout * c, rout * s, -depth / 2)), bm.verts.new((rout * c, rout * s, depth / 2)),
                   bm.verts.new((rin * c, rin * s, depth / 2)), bm.verts.new((rin * c, rin * s, -depth / 2))])
    for i in range(segs):
        A, B = vs[i], vs[(i + 1) % segs]
        for k in range(4):
            bm.faces.new((A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, material, parent, Vector(center) - _off(parent, local), AXIS_ROT[axis])

def torus(parent, name, R, r, center, material, axis="Z", su=64, sv=10, local=False):
    bm = bmesh.new()
    rings = []
    for i in range(su):
        u = 2 * math.pi * i / su
        rg = []
        for j in range(sv):
            v = 2 * math.pi * j / sv
            rg.append(bm.verts.new(((R + r * math.cos(v)) * math.cos(u),
                                    (R + r * math.cos(v)) * math.sin(u), r * math.sin(v))))
        rings.append(rg)
    for i in range(su):
        for j in range(sv):
            a, b = rings[i][j], rings[(i + 1) % su][j]
            c, d = rings[(i + 1) % su][(j + 1) % sv], rings[i][(j + 1) % sv]
            bm.faces.new((a, b, c, d))
    return _finish(name, bm, material, parent, Vector(center) - _off(parent, local), AXIS_ROT[axis])

def _curve_to_mesh(name, cu, material, parent, loc, rot=(0, 0, 0)):
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    COL.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.name = name
    me.materials.clear()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob

def text(parent, name, body, size, center, rot, material, extrude=0.0004, local=False):
    cu = bpy.data.curves.new(name + "_curve", "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    return _curve_to_mesh(name, cu, material, parent, Vector(center) - _off(parent, local), rot)

def pipe(parent, name, pts, radius, material, local=False):
    cu = bpy.data.curves.new(name + "_curve", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    off = _off(parent, local)
    for p, co in zip(sp.points, pts):
        v = Vector(co) - off
        p.co = (v.x, v.y, v.z, 1)
    return _curve_to_mesh(name, cu, material, parent, Vector())

def u_path(a, y, zb, zt, rb, n=6):
    """U-shaped heat-pipe path in the XZ plane: legs at x=±a from zt down to zb."""
    pts = [(-a, y, zt), (-a, y, zb + rb)]
    for i in range(1, n):
        t = math.pi + (math.pi / 2) * i / n
        pts.append((-a + rb + rb * math.cos(t), y, zb + rb + rb * math.sin(t)))
    pts += [(-a + rb, y, zb), (a - rb, y, zb)]
    for i in range(1, n):
        t = 1.5 * math.pi + (math.pi / 2) * i / n
        pts.append((a - rb + rb * math.cos(t), y, zb + rb + rb * math.sin(t)))
    pts += [(a, y, zb + rb), (a, y, zt)]
    return pts

def cut(target, cutter):
    md = target.modifiers.new("cut", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.object = cutter
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    CUTTERS.append(cutter)
    return md

def bevel_last(ob, width, segs=3):
    old = ob.modifiers.get("bevel")
    if old:
        ob.modifiers.remove(old)
    md = ob.modifiers.new("bevel", "BEVEL")
    md.width = width
    md.segments = segs
    md.limit_method = "ANGLE"

def part(pid, label, center, explode_blender, rot=(0, 0, 0)):
    e = bpy.data.objects.new("PART_" + pid, None)
    e.empty_display_size = 0.01
    COL.objects.link(e)
    e.location = center
    e.rotation_euler = rot
    bx, by, bz = explode_blender
    e["explode"] = [bx, bz, -by]  # three.js: (x, z, -y)
    e["label"] = label
    return e

# ---------------------------------------------------------------- fans
def rotor_mesh(parent, name, size, depth, loc=(0, 0, 0), blades=9):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=size * 0.16,
                          radius2=size * 0.15, depth=depth * 0.7)
    for k in range(blades):
        blen = size * 0.31
        m = (Matrix.Rotation(k * 2 * math.pi / blades, 4, "Z") @ Matrix.Rotation(math.radians(32), 4, "X")
             @ Matrix.Translation((size * 0.15 + blen / 2, 0, 0)) @ Matrix.Diagonal((blen, size * 0.2, 0.0016, 1)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    rotor = _finish(name, bm, M["fan_blade"], parent, Vector(loc), (0, 0, 0))
    rotor["spin"] = 1
    return rotor

def fan(pid, label, center, rot, explode, size=0.12, depth=0.025, led=True, top=True):
    root = part(pid, label, center, explode, rot)
    if not top:
        root.name = "SUB_" + pid
        del root["explode"]
    W = Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
    fr = box(root, pid + "_frame", (size, size, depth), (0, 0, 0), M["plastic"], local=True)
    hole = cyl(None, pid + "_cut", size * 0.475, depth * 2, W @ Vector((0, 0, 0)), None, segs=64)
    hole.rotation_euler = rot
    cut(fr, hole)
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = cyl(None, pid + "_screw", 0.0022, depth * 2, (0, 0, 0), None, segs=12)
            h.location = W @ Vector((sx * size * 0.43, sy * size * 0.43, 0))
            h.rotation_euler = rot
            cut(fr, h)
    bevel_last(fr, 0.003)
    z = depth / 2 - 0.002
    cyl(root, pid + "_stator", size * 0.17, 0.004, (0, 0, z), M["plastic"], local=True)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        L = size * 0.32
        r = size * 0.17 + L / 2 - 0.004
        box(root, f"{pid}_spoke{k}", (L, 0.004, 0.003), (r * math.cos(a), r * math.sin(a), z),
            M["plastic"], local=True, rot=(0, 0, a))
    rotor = rotor_mesh(root, pid + "_rotor", size, depth, (0, 0, -0.001))
    cyl(rotor, pid + "_badge", size * 0.1, 0.001, (0, 0, -depth * 0.35 - 0.0005),
        M["led"] if led else M["alu"], local=True, segs=32)
    if led:
        torus(root, pid + "_ring", size * 0.475 - 0.0005, 0.0014, (0, 0, -depth / 2 + 0.002), M["led"], local=True)
    return root

def strip_frame(fan_root):
    for ch in list(fan_root.children):
        if ch.name.endswith("_frame"):
            bpy.data.objects.remove(ch)

# ---------------------------------------------------------------- export
# Pipeline rules taken from arjun988/blender-skills (hard-surface, asset-optimization,
# export-pipeline, qa-review):
# - bevelled meshes get a Weighted Normal modifier after the bevel, so big flat faces
#   shade perfectly flat instead of smearing towards the rounded edges;
# - meshes are cleaned (loose verts/edges, zero-area faces) before export;
# - the GLB is Draco-compressed (three.js decodes it with DRACOLoader);
# - every export prints an audit table (tris per part, heaviest meshes, issues).
SHARP_ANGLE = math.radians(35)

def finalize(cutters):
    """Bake modifiers (bevel + weighted normals, booleans), drop cutters, clean meshes."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in cutters]
    for ob in meshes:
        for poly in ob.data.polygons:
            poly.use_smooth = True
        if ob.modifiers.get("bevel"):
            w = ob.modifiers.new("weighted_normal", "WEIGHTED_NORMAL")
            w.mode = "FACE_AREA"
            w.keep_sharp = True
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in meshes:
        if ob.modifiers:
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            ob.modifiers.clear()
            ob.data = me
    for c in cutters:
        bpy.data.objects.remove(c)
    issues = {}
    for ob in meshes:
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        loose = [v for v in bm.verts if not v.link_faces]
        degen = [f for f in bm.faces if f.calc_area() < 1e-12]
        if loose or degen:
            issues[ob.name] = (len(loose), len(degen))
            if not me.has_custom_normals:  # rewriting would drop custom normals; only report
                bmesh.ops.delete(bm, geom=degen, context="FACES_ONLY")
                bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
                bm.to_mesh(me)
        bm.free()
        if not me.has_custom_normals:
            for poly in me.polygons:
                poly.use_smooth = True
            me.set_sharp_from_angle(angle=SHARP_ANGLE)
    return issues

def audit(name, issues=None):
    """qa-review style report: tris per PART, heaviest meshes, material count."""
    def tris(o):
        return sum(len(p.vertices) - 2 for p in o.data.polygons)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    per_part = {}
    for o in meshes:
        p = o
        while p.parent and not p.name.startswith("PART_"):
            p = p.parent
        key = p.name[5:] if p.name.startswith("PART_") else "(sin PART)"
        per_part[key] = per_part.get(key, 0) + tris(o)
    mats = {m.name for o in meshes for m in o.data.materials if m}
    total = sum(per_part.values())
    print(f"GEARS_AUDIT {name}: meshes={len(meshes)} tris={total} materials={len(mats)}")
    for k, v in sorted(per_part.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<24}{v:>8}  {100 * v / max(total, 1):5.1f}%")
    print("  heaviest meshes: " + ", ".join(f"{o.name}={tris(o)}" for o in sorted(meshes, key=tris)[::-1][:5]))
    if issues:
        print("  cleaned/flagged (loose verts, zero-area faces): " +
              ", ".join(f"{k}={v}" for k, v in sorted(issues.items())))
    if "(sin PART)" in per_part:
        print("  WARNING: some meshes are not under a PART_ empty (the web cannot animate them)")

def write_glb(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_apply=True, export_extras=True,
        export_yup=True, export_cameras=False, export_lights=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=16,  # ~7 um at PC scale: keeps 40 um die layers intact
        export_draco_normal_quantization=12,
        export_draco_texcoord_quantization=12,
    )

def export_glb(path):
    issues = finalize(CUTTERS)
    write_glb(path)
    audit(os.path.basename(path), issues)
    parts = [o.name[5:] for o in bpy.data.objects if o.name.startswith("PART_")]
    print(f"GEARS_OK {os.path.basename(path)} parts={len(parts)} {sorted(parts)}")
