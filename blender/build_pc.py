"""
GEARS — procedural PC model builder.

Builds an original, stylised ATX mid-tower PC (chassis, motherboard, CPU,
tower cooler, RAM, GPU, NVMe SSD, PSU, fans) entirely from code, then exports
web/public/models/pc.glb and blender/gears_pc.blend.

Run:  blender -b --python blender/build_pc.py

Conventions
- Blender units = metres, Z up. Case occupies X[-0.105,0.105] Y[-0.225,0.225] Z[0,0.46].
- Front of the case is -Y. Glass side panel is +X. Motherboard sits on the -X wall.
- Every component is an Empty named PART_<id>; the web viewer animates those.
- Custom props on each PART (exported as glTF extras):
    explode : [x,y,z] offset in *three.js* coords (Y up) for the exploded view
    label   : human-readable name
- Fan rotors are named <part>_rotor with prop spin=1 (spin around local Y in three.js).
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_GLB = os.path.join(ROOT, "web", "public", "models", "pc.glb")
OUT_BLEND = os.path.join(ROOT, "blender", "gears_pc.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.context.scene.collection
CUTTERS = []

# ---------------------------------------------------------------- materials
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gears_lib as L  # shared PBR materials + finalize/export pipeline

M = L.make_materials()

# ---------------------------------------------------------------- geometry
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

def _local(parent, world):
    """World point -> parent-local (parents of world-placed parts are unrotated)."""
    return Vector(world) - parent.location if parent else Vector(world)

AXIS_ROT = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}

def box(parent, name, size, center, material, bevel=0.0, local=False, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    loc = Vector(center) if local else _local(parent, center)
    return _finish(name, bm, material, parent, loc, rot, bevel)

def box_minmax(parent, name, mn, mx, material, bevel=0.0):
    mn, mx = Vector(mn), Vector(mx)
    return box(parent, name, mx - mn, (mn + mx) / 2, material, bevel)

def cyl(parent, name, r, depth, center, material, axis="Z", segs=32, bevel=0.0, local=False, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=depth)
    loc = Vector(center) if local else _local(parent, center)
    return _finish(name, bm, material, parent, loc, AXIS_ROT[axis], bevel)

def torus(parent, name, R, r, center, material, axis="Z", su=64, sv=10, local=False):
    bm = bmesh.new()
    rings = []
    for i in range(su):
        u = 2 * math.pi * i / su
        ring = []
        for j in range(sv):
            v = 2 * math.pi * j / sv
            ring.append(bm.verts.new(((R + r * math.cos(v)) * math.cos(u),
                                      (R + r * math.cos(v)) * math.sin(u),
                                      r * math.sin(v))))
        rings.append(ring)
    for i in range(su):
        for j in range(sv):
            a, b = rings[i][j], rings[(i + 1) % su][j]
            c, d = rings[(i + 1) % su][(j + 1) % sv], rings[i][(j + 1) % sv]
            bm.faces.new((a, b, c, d))
    loc = Vector(center) if local else _local(parent, center)
    return _finish(name, bm, material, parent, loc, AXIS_ROT[axis])

def text(parent, name, body, size, center, rot, material, extrude=0.0004, local=False):
    cu = bpy.data.curves.new(name + "_curve", "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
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
    ob.location = Vector(center) if local else _local(parent, center)
    ob.rotation_euler = rot
    return ob

def cut(target, cutter):
    md = target.modifiers.new("cut", "BOOLEAN")
    md.operation = "DIFFERENCE"
    md.object = cutter
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    CUTTERS.append(cutter)
    return md

def part(pid, label, center, explode_blender, rot=(0, 0, 0)):
    e = bpy.data.objects.new("PART_" + pid, None)
    e.empty_display_size = 0.02
    COL.objects.link(e)
    e.location = center
    e.rotation_euler = rot
    bx, by, bz = explode_blender
    e["explode"] = [bx, bz, -by]  # three.js: (x, z, -y)
    e["label"] = label
    return e

# Order bevel after booleans: we add booleans before bevel by building the
# cutters first where needed; helper that re-creates bevel at the end:
def bevel_last(ob, width, segs=3):
    old = ob.modifiers.get("bevel")
    if old:
        ob.modifiers.remove(old)
    md = ob.modifiers.new("bevel", "BEVEL")
    md.width = width
    md.segments = segs
    md.limit_method = "ANGLE"

# ---------------------------------------------------------------- fan
def fan(pid, label, center, rot, explode, size=0.12, depth=0.025, led=True, top=True):
    from mathutils import Euler
    root = part(pid, label, center, explode, rot)
    if not top:
        root.name = "SUB_" + pid
        del root["explode"]
    W = Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
    fr = box(root, pid + "_frame", (size, size, depth), (0, 0, 0), M["plastic"], local=True)
    hole = cyl(None, pid + "_cut", size * 0.475, depth * 2, W @ Vector((0, 0, 0)),
               None, segs=64)
    hole.rotation_euler = rot
    cut(fr, hole)
    for sx in (-1, 1):  # mounting holes
        for sy in (-1, 1):
            h = cyl(None, pid + "_screw", 0.0022, depth * 2, (0, 0, 0), None, segs=12)
            h.location = W @ Vector((sx * size * 0.43, sy * size * 0.43, 0))
            h.rotation_euler = rot
            cut(fr, h)
    bevel_last(fr, 0.003)
    # stator + spokes on exhaust side (+Z local)
    z = depth / 2 - 0.002
    cyl(root, pid + "_stator", size * 0.17, 0.004, (0, 0, z), M["plastic"], local=True)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        L = size * 0.32
        r = size * 0.17 + L / 2 - 0.004
        box(root, f"{pid}_spoke{k}", (L, 0.004, 0.003), (r * math.cos(a), r * math.sin(a), z),
            M["plastic"], local=True, rot=(0, 0, a))
    # rotor (spins)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=size * 0.16,
                          radius2=size * 0.15, depth=depth * 0.7)
    nb = 9
    for k in range(nb):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        blen = size * 0.31
        bmesh.ops.scale(tmp, vec=(blen, size * 0.2, 0.0016), verts=tmp.verts)
        bmesh.ops.translate(tmp, vec=(size * 0.15 + blen / 2, 0, 0), verts=tmp.verts)
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(32), 3, "X"), verts=tmp.verts)
        bmesh.ops.rotate(tmp, cent=(0, 0, 0), matrix=Matrix.Rotation(k * 2 * math.pi / nb, 3, "Z"), verts=tmp.verts)
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    rotor = _finish(pid + "_rotor", bm, M["fan_blade"], root, Vector((0, 0, -0.001)), (0, 0, 0))
    rotor["spin"] = 1
    # badge on hub
    cyl(rotor, pid + "_badge", size * 0.1, 0.001, (0, 0, -depth * 0.35 - 0.0005), M["led"] if led else M["alu"],
        local=True, segs=32)
    if led:
        torus(root, pid + "_ring", size * 0.475 - 0.0005, 0.0014, (0, 0, -depth / 2 + 0.002), M["led"], local=True)
    return root

# ================================================================ CHASSIS
T = 0.004
chassis = part("chassis", "Chasis", (0, 0, 0.23), (-0.30, 0, 0))
left = box_minmax(chassis, "ch_left", (-0.105, -0.225, 0), (-0.105 + T, 0.225, 0.46), M["chassis"], 0.002)
top = box_minmax(chassis, "ch_top", (-0.105, -0.225, 0.46 - T), (0.105, 0.225, 0.46), M["chassis"])
bottom = box_minmax(chassis, "ch_bottom", (-0.105, -0.225, 0), (0.105, 0.225, T), M["chassis"])
front = box_minmax(chassis, "ch_front", (-0.105, -0.225, 0), (0.105, -0.225 + T, 0.46), M["chassis"])
back = box_minmax(chassis, "ch_back", (-0.105, 0.225 - T, 0), (0.105, 0.225, 0.46), M["chassis"])
# back panel cut-outs
cut(back, box_minmax(None, "c_io", (-0.096, 0.2, 0.285), (-0.05, 0.24, 0.445), None))
cut(back, cyl(None, "c_rfan", 0.057, 0.05, (0.012, 0.225, 0.37), None, axis="Y", segs=64))
for i in range(7):
    z = 0.262 - i * 0.0203
    cut(back, box_minmax(None, f"c_slot{i}", (-0.082, 0.2, z - 0.006), (0.022, 0.24, z + 0.006), None))
cut(back, box_minmax(None, "c_psu", (-0.074, 0.2, 0.008), (0.074, 0.24, 0.09), None))
# top vents
for i in range(14):
    y = -0.15 + i * 0.022
    cut(top, box_minmax(None, f"c_top{i}", (-0.07, y - 0.006, 0.44), (0.07, y + 0.006, 0.47), None))
# front intake vents (side slits)
for side in (-1, 1):
    for i in range(18):
        z = 0.06 + i * 0.021
        cut(front, box_minmax(None, f"c_fr{side}{i}", (side * 0.085 - 0.012, -0.24, z - 0.004),
                              (side * 0.085 + 0.012, -0.21, z + 0.004), None))
# bottom PSU intake
cut(bottom, box_minmax(None, "c_bot", (-0.058, 0.095, -0.01), (0.058, 0.205, 0.01), None))
for ob in (top, bottom, front, back):
    bevel_last(ob, 0.0015, 2)
# front bezel + LED strip + power button
box_minmax(chassis, "ch_bezel", (-0.098, -0.232, 0.01), (0.098, -0.225, 0.45), M["chassis_dark"], 0.004)
box_minmax(chassis, "ch_led", (-0.0015, -0.2335, 0.06), (0.0015, -0.231, 0.40), M["led"])
cyl(chassis, "ch_power", 0.007, 0.004, (0, -0.2335, 0.43), M["alu"], axis="Y", bevel=0.001)
text(chassis, "ch_logo", "GEARS", 0.018, (0, -0.2325, 0.035), (math.pi / 2, 0, 0), M["label"])
# feet
for x in (-0.085, 0.085):
    for y in (-0.19, 0.19):
        box_minmax(chassis, "ch_foot", (x - 0.015, y - 0.03, -0.014), (x + 0.015, y + 0.03, 0), M["plastic"], 0.003)
# motherboard standoffs
for y in (-0.02, 0.09, 0.205):
    for z in (0.145, 0.29, 0.43):
        cyl(chassis, "ch_standoff", 0.0025, 0.008, (-0.097, y, z), M["gold"], axis="X", segs=6)

# ================================================================ GLASS
glass = part("glass", "Panel de cristal", (0.103, 0, 0.23), (0.22, 0, 0.05))
box_minmax(glass, "glass_pane", (0.101, -0.223, 0.003), (0.105, 0.223, 0.457), M["glass"], 0.002)

# ================================================================ MOTHERBOARD
F = -0.0914  # board top surface (X)
mb = part("motherboard", "Placa base", (-0.092, 0.094, 0.2875), (-0.08, 0, 0))
box_minmax(mb, "mb_pcb", (-0.093, -0.028, 0.135), (F, 0.216, 0.44), M["pcb"], 0.0006)
# CPU socket
box(mb, "mb_socket", (0.004, 0.052, 0.054), (F + 0.002, 0.13, 0.36), M["plastic_grey"], 0.0008)
sf = box(mb, "mb_socket_frame", (0.0015, 0.056, 0.058), (F + 0.0045, 0.13, 0.36), M["alu_dark"])
cut(sf, box(None, "c_sock", (0.01, 0.044, 0.044), (F + 0.0045, 0.13, 0.36), None))
cyl(mb, "mb_socket_lever", 0.001, 0.06, (F + 0.004, 0.16, 0.36), M["alu"], axis="Z", segs=8)
# VRM heatsinks
def heatsink(name, mn, mx, fins_axis, nf):
    mn, mx = Vector(mn), Vector(mx)
    base_mx = Vector(mx)
    base_mx.x = mn.x + (mx.x - mn.x) * 0.4
    box_minmax(mb, name + "_base", mn, base_mx, M["alu_dark"], 0.001)
    span = (mx - mn)
    for i in range(nf):
        t = (i + 0.5) / nf
        c = (mn + mx) / 2
        s = Vector(span)
        if fins_axis == "Y":
            c.y = mn.y + span.y * t
            s.y = span.y / nf * 0.55
        else:
            c.z = mn.z + span.z * t
            s.z = span.z / nf * 0.55
        c.x = (base_mx.x + mx.x) / 2
        s.x = mx.x - base_mx.x
        box(mb, f"{name}_fin{i}", s, c, M["alu_dark"], 0.0005)
heatsink("mb_vrm_top", (F, 0.098, 0.396), (F + 0.026, 0.19, 0.424), "Y", 12)
heatsink("mb_vrm_rear", (F, 0.172, 0.29), (F + 0.026, 0.194, 0.39), "Z", 12)
# rear I/O cover
io = box_minmax(mb, "mb_io_cover", (F, 0.196, 0.305), (F + 0.024, 0.216, 0.44), M["shroud"], 0.002)
box_minmax(mb, "mb_io_led", (F + 0.024, 0.2, 0.32), (F + 0.0248, 0.202, 0.43), M["led"])
for i, (z, h) in enumerate([(0.42, 0.012), (0.40, 0.012), (0.375, 0.016), (0.35, 0.016), (0.325, 0.012)]):
    box_minmax(mb, f"mb_port{i}", (F + 0.004, 0.214, z - h / 2), (F + 0.018, 0.222, z + h / 2),
               M["alu"] if i % 2 else M["plastic"], 0.0005)
# DIMM slots
for i in range(4):
    y = 0.045 + i * 0.008
    box(mb, f"mb_dimm{i}", (0.006, 0.0055, 0.135), (F + 0.003, y, 0.36), M["plastic_grey"], 0.0005)
    for zz in (0.2905, 0.4295):
        box(mb, f"mb_dimm{i}_latch", (0.008, 0.0055, 0.004), (F + 0.004, y, zz), M["plastic"], 0.0005)
# power connectors
box_minmax(mb, "mb_atx24", (F, -0.027, 0.295), (F + 0.012, -0.016, 0.355), M["plastic"], 0.0006)
box_minmax(mb, "mb_eps8", (F, 0.03, 0.428), (F + 0.012, 0.05, 0.438), M["plastic"], 0.0006)
# PCIe slots
for i, z in enumerate((0.262, 0.16)):
    box_minmax(mb, f"mb_pcie{i}", (F, 0.117, z - 0.0035), (F + 0.011, 0.206, z + 0.0035), M["plastic_grey"], 0.0005)
    box_minmax(mb, f"mb_pcie{i}_arm", (F, 0.112, z - 0.0038), (F + 0.013, 0.118, z + 0.0038), M["alu"], 0.0005)
# M.2 connector + standoff
box_minmax(mb, "mb_m2_conn", (F, 0.11, 0.195), (F + 0.005, 0.117, 0.215), M["plastic"], 0.0004)
cyl(mb, "mb_m2_standoff", 0.002, 0.0045, (F + 0.00225, 0.03, 0.205), M["gold"], axis="X", segs=8)
# chipset heatsink with accent
box_minmax(mb, "mb_chipset", (F, -0.015, 0.142), (F + 0.009, 0.035, 0.19), M["alu_dark"], 0.0015)
box_minmax(mb, "mb_chipset_led", (F + 0.009, -0.01, 0.164), (F + 0.0094, 0.03, 0.168), M["led"])
# audio section: caps + codec cover
box_minmax(mb, "mb_audio", (F, 0.175, 0.142), (F + 0.004, 0.21, 0.19), M["chip"], 0.0005)
for i in range(5):
    cyl(mb, f"mb_cap{i}", 0.0032, 0.008, (F + 0.004, 0.15 + i * 0.0045 * 1.0, 0.148 + (i % 2) * 0.007),
        M["gold"], axis="X", segs=16, bevel=0.0004)
# CMOS battery + misc chips
cyl(mb, "mb_cmos", 0.01, 0.003, (F + 0.0015, 0.07, 0.235), M["nickel"], axis="X", segs=32)
for i, (y, z, s) in enumerate([(0.0, 0.25, 0.012), (0.09, 0.14, 0.008), (-0.02, 0.41, 0.01), (0.06, 0.29, 0.007)]):
    box(mb, f"mb_ic{i}", (0.0012, s, s), (F + 0.0006, y, z), M["chip"])
# board label
text(mb, "mb_logo", "GEARS  Z1", 0.008, (F + 0.0002, 0.06, 0.143), (math.pi / 2, 0, math.pi / 2), M["label"], 0.0002)

# ================================================================ CPU
cpu = part("cpu", "Procesador (CPU)", (F + 0.006, 0.13, 0.36), (0.14, 0, 0))
box(cpu, "cpu_substrate", (0.0012, 0.0375, 0.0375), (F + 0.0046, 0.13, 0.36), M["substrate"], 0.0003)
box(cpu, "cpu_ihs", (0.003, 0.032, 0.032), (F + 0.0067, 0.13, 0.36), M["nickel"], 0.0012)
box(cpu, "cpu_die_marker", (0.0004, 0.003, 0.003), (F + 0.0083, 0.115, 0.345), M["gold"])
text(cpu, "cpu_text", "GEARS\nG1", 0.006, (F + 0.0083, 0.13, 0.36), (math.pi / 2, 0, math.pi / 2), M["chip"], 0.0002)

# ================================================================ COOLER
cx0 = F + 0.0082
cool = part("cooler", "Disipador de CPU", (0.0, 0.13, 0.36), (0.30, 0, 0.17))
box_minmax(cool, "cool_coldplate", (cx0, 0.111, 0.341), (cx0 + 0.004, 0.149, 0.379), M["copper"], 0.0006)
box_minmax(cool, "cool_base", (cx0 + 0.004, 0.108, 0.338), (cx0 + 0.015, 0.152, 0.382), M["alu"], 0.002)
for i, dz in enumerate((-0.03, -0.012, 0.012, 0.03)):
    cyl(cool, f"cool_pipe{i}", 0.003, 0.064 - cx0 - 0.006, (((cx0 + 0.006) + 0.064) / 2, 0.13, 0.36 + dz),
        M["copper"], axis="X", segs=16)
    cyl(cool, f"cool_pipecap{i}", 0.003, 0.004, (0.0665, 0.13, 0.36 + dz), M["nickel"], axis="X", segs=16, bevel=0.001)
nf = 46
for i in range(nf):
    x = -0.056 + i * (0.116 / (nf - 1))
    box(cool, f"cool_fin{i}", (0.0004, 0.05, 0.125), (x, 0.13, 0.36), M["alu"])
box_minmax(cool, "cool_top", (0.061, 0.104, 0.296), (0.066, 0.156, 0.424), M["shroud"], 0.0015)
box_minmax(cool, "cool_top_led", (0.0662, 0.104, 0.297), (0.0668, 0.106, 0.423), M["led"])
text(cool, "cool_logo", "GEARS", 0.014, (0.0662, 0.132, 0.36), (math.pi / 2, 0, math.pi / 2), M["label"])
cfan = fan("cooler_fan", "Ventilador del disipador", (0.002, 0.0925, 0.36), (-math.pi / 2, 0, 0), (0, 0, 0), top=False)
cfan.parent = cool
cfan.location = Vector((0.002, 0.0925, 0.36)) - cool.location

# ================================================================ RAM
for idx, y in enumerate((0.053, 0.069)):
    pid = f"ram_{idx + 1}"
    r = part(pid, f"Memoria RAM {idx + 1}", (F + 0.02, y, 0.36), (0.17 + 0.05 * idx, 0, 0))
    box_minmax(r, pid + "_pcb", (F + 0.003, y - 0.0005, 0.2955), (F + 0.034, y + 0.0005, 0.4245), M["pcb_green"])
    box_minmax(r, pid + "_pins", (F + 0.003, y - 0.0006, 0.297), (F + 0.007, y + 0.0006, 0.423), M["gold"])
    for s in (-1, 1):
        y1, y2 = sorted((y + s * 0.0008, y + s * 0.002))
        box_minmax(r, pid + f"_spreader{s}", (F + 0.008, y1, 0.2965), (F + 0.037, y2, 0.4235), M["ram_spreader"], 0.0004)
    box_minmax(r, pid + "_light", (F + 0.037, y - 0.0025, 0.2975), (F + 0.041, y + 0.0025, 0.4225), M["led_soft"], 0.0008)

# ================================================================ GPU
g = part("gpu", "Tarjeta gráfica (GPU)", (-0.03, 0.065, 0.24), (0.26, 0, -0.10))
box_minmax(g, "gpu_pcb", (F + 0.003, -0.084, 0.2612), (F + 0.111, 0.216, 0.2628), M["pcb"])
box_minmax(g, "gpu_fingers", (F + 0.003, 0.118, 0.2608), (F + 0.011, 0.205, 0.2632), M["gold"])
sh = box_minmax(g, "gpu_shroud", (F + 0.012, -0.088, 0.207), (F + 0.118, 0.212, 0.245), M["shroud"])
gpu_fans = (-0.04, 0.055, 0.15)
for i, yc in enumerate(gpu_fans):
    cut(sh, cyl(None, f"c_gfan{i}", 0.045, 0.024, (F + 0.065, yc, 0.207), None, segs=64))
bevel_last(sh, 0.004)
for i, yc in enumerate(gpu_fans):
    fr = fan(f"gpu_fan{i}", "Ventilador GPU", (F + 0.065, yc, 0.212), (0, 0, 0), (0, 0, 0),
             size=0.088, depth=0.008, led=False, top=False)
    fr.parent = g
    fr.location = Vector((F + 0.065, yc, 0.212)) - g.location
    for ch in list(fr.children):
        if ch.name.endswith("_frame"):
            bpy.data.objects.remove(ch)  # shroud acts as the frame
# heatsink fins between shroud and PCB
for i in range(80):
    y = -0.082 + i * (0.29 / 79)
    box(g, f"gpu_fin{i}", (0.1, 0.0005, 0.0155), (F + 0.064, y, 0.2532), M["alu"])
box_minmax(g, "gpu_backplate", (F + 0.006, -0.088, 0.2632), (F + 0.118, 0.212, 0.2655), M["backplate"], 0.0008)
box_minmax(g, "gpu_led", (F + 0.118, -0.06, 0.222), (F + 0.1186, 0.17, 0.227), M["led"])
text(g, "gpu_logo", "GEARS  RX", 0.012, (F + 0.1185, 0.03, 0.2335), (math.pi / 2, 0, math.pi / 2), M["label"])
box_minmax(g, "gpu_power", (F + 0.111, 0.06, 0.2632), (F + 0.119, 0.082, 0.272), M["plastic"], 0.0006)
br = box_minmax(g, "gpu_bracket", (-0.096, 0.2175, 0.205), (0.028, 0.219, 0.27), M["nickel"])
for i in range(4):
    box_minmax(g, f"gpu_dp{i}", (-0.075 + i * 0.022, 0.219, 0.225), (-0.061 + i * 0.022, 0.2235, 0.233), M["plastic"], 0.0005)

# ================================================================ M.2 SSD
ssd = part("ssd", "SSD NVMe M.2", (F + 0.005, 0.07, 0.205), (0.11, 0, -0.02))
box_minmax(ssd, "ssd_pcb", (F + 0.0045, 0.03, 0.194), (F + 0.0053, 0.112, 0.216), M["pcb_green"])
box_minmax(ssd, "ssd_fingers", (F + 0.0044, 0.108, 0.195), (F + 0.0054, 0.114, 0.215), M["gold"])
box_minmax(ssd, "ssd_ctrl", (F + 0.0053, 0.092, 0.198), (F + 0.0065, 0.104, 0.212), M["chip"], 0.0003)
for i, y0 in enumerate((0.04, 0.064)):
    box_minmax(ssd, f"ssd_nand{i}", (F + 0.0053, y0, 0.197), (F + 0.0066, y0 + 0.02, 0.213), M["chip"], 0.0003)
box_minmax(ssd, "ssd_label", (F + 0.0066, 0.042, 0.199), (F + 0.0068, 0.082, 0.211), M["label"])

# ================================================================ PSU
p = part("psu", "Fuente de alimentación", (0, 0.151, 0.049), (0.24, -0.02, 0.0))
body = box_minmax(p, "psu_body", (-0.075, 0.081, 0.006), (0.075, 0.221, 0.092), M["psu"])
cut(body, cyl(None, "c_psufan", 0.058, 0.02, (0, 0.151, 0.006), None, segs=64))
bevel_last(body, 0.003)
pf = fan("psu_fan", "Ventilador PSU", (0, 0.151, 0.012), (math.pi, 0, 0), (0, 0, 0), led=False, depth=0.01, top=False)
pf.parent = p
pf.location = Vector((0, 0.151, 0.012)) - p.location
for ch in list(pf.children):
    if ch.name.endswith("_frame"):
        bpy.data.objects.remove(ch)
for k in range(1, 5):  # grill rings
    torus(p, f"psu_grill{k}", 0.0145 * k, 0.0006, (0, 0.151, 0.0058), M["alu"], su=48, sv=6)
box_minmax(p, "psu_grill_bar", (-0.058, 0.1505, 0.0052), (0.058, 0.1515, 0.0064), M["alu"])
box_minmax(p, "psu_back", (-0.07, 0.221, 0.012), (0.07, 0.2225, 0.086), M["alu_dark"])
box_minmax(p, "psu_socket", (-0.06, 0.2225, 0.03), (-0.035, 0.226, 0.05), M["plastic"], 0.0006)
box_minmax(p, "psu_switch", (-0.025, 0.2225, 0.035), (-0.015, 0.226, 0.047), M["plastic"], 0.0006)
for i in range(6):
    box_minmax(p, f"psu_mod{i}", (-0.06 + i * 0.02, 0.0795, 0.03), (-0.046 + i * 0.02, 0.081, 0.07), M["plastic"], 0.0004)
box_minmax(p, "psu_stripe", (0.075, 0.09, 0.044), (0.0756, 0.212, 0.048), M["led"])
text(p, "psu_logo", "GEARS 850", 0.013, (0.0756, 0.15, 0.062), (math.pi / 2, 0, math.pi / 2), M["label"])

# ================================================================ CASE FANS
for i, z in enumerate((0.15, 0.275, 0.40)):
    fan(f"fan_front_{i + 1}", f"Ventilador frontal {i + 1}", (0.0, -0.2085, z), (-math.pi / 2, 0, 0),
        (0, -0.20 - 0.03 * i, 0))
fan("fan_rear", "Ventilador trasero", (0.012, 0.2085, 0.37), (-math.pi / 2, 0, 0), (0, 0.18, 0))

# ================================================================ finalise
ISSUES = L.finalize(CUTTERS)

# Camera + lights for working in Blender (not exported)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
COL.objects.link(cam)
cam.location = (0.95, -0.75, 0.6)
cam.rotation_euler = (math.radians(68), 0, math.radians(52))
bpy.context.scene.camera = cam
for n, loc, e in (("Key", (1, -1, 1.5), 300), ("Fill", (-1, -1, 0.8), 80)):
    l = bpy.data.objects.new(n, bpy.data.lights.new(n, "AREA"))
    l.data.energy = e
    l.data.size = 1
    l.location = loc
    COL.objects.link(l)

L.write_glb(OUT_GLB)
L.audit("pc.glb", ISSUES)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
parts = [o.name for o in bpy.data.objects if o.name.startswith("PART_")]
print(f"GEARS_OK parts={len(parts)} -> {OUT_GLB}")
print("PARTS", parts)
