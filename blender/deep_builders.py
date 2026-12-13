"""
GEARS — fourth level: the microscopic inside of a level-3 part (PC > CPU > chiplet > transistor).

Not to scale: each model is drawn at a convenient size (a few cm) and the web text says how much it
is magnified. Exports sub_<component>_<part>_<detail>.glb via build_subcomponents.py.
"""
import bmesh, math, random
from mathutils import Vector, Matrix
import gears_lib as L
from sub_generators import PI, extra_mats, more_mats, sweep, grid_tiles


def spheres(parent, name, specs, material, segs=10, rings=6):
    """Many UV spheres merged. specs: (radius, center[, z-scale])."""
    bm = bmesh.new()
    off = L._off(parent, False)
    for s in specs:
        r, c = s[0], s[1]
        sz = s[2] if len(s) > 2 else 1.0
        m = Matrix.Translation(Vector(c) - off) @ Matrix.Diagonal((1, 1, sz, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r, matrix=m)
    return L._finish(name, bm, material, parent, Vector(), (0, 0, 0))

def tile(part, name, x0, y0, x1, y1, z, mat, h=0.0004, gap=0.0002):
    return L.box_minmax(part, name, (x0 + gap, y0 + gap, z), (x1 - gap, y1 - gap, z + h), mat, min(h, 0.0003) * 0.4)


# ============================================================== chiplet > one core (2.4 x 2.7 mm drawn x10)
def build_cpu_dies_core():
    M, X = L.M, extra_mats()
    mm = 0.001
    base = L.part("base", "Silicio", (0, 0, 0.0005), (0, 0, 0))
    L.box(base, "base", (24 * mm, 27 * mm, 0.001), (0, 0, 0.0005), M["silicon"])
    z = 0.001
    def block(pid, label, ex, rects, mat, sub=None):
        pt = L.part(pid, label, (0, 0, z + 0.0002), (0, 0, ex))
        for x0, y0, x1, y1 in rects:
            tile(pt, pid, x0 * mm, y0 * mm, x1 * mm, y1 * mm, z, mat)
            if sub:
                nx, ny = sub
                L.boxes(pt, pid + "_units", grid_tiles((x0 + x1) / 2 * mm, (y0 + y1) / 2 * mm, (x1 - x0) * mm * 0.86,
                                                       (y1 - y0) * mm * 0.8, nx, ny, z + 0.00045, gap=0.18, th=0.0001),
                        X["logic"] if mat is not X["logic"] else M["silicon_core"])
    block("frontend", "Búsqueda y decodificación", 0.050, [(-12, 7, -4, 13.5), (-4, 7, 4, 13.5), (4, 7, 12, 13.5)],
          M["silicon_core"], (2, 2))
    block("rename", "Renombrado y planificadores", 0.043, [(-12, 3, 12, 7)], X["logic"], (6, 1))
    block("alus", "Unidades de enteros (ALU)", 0.036, [(-12, -4, 0, 3)], M["silicon_core"], (4, 1))
    block("fpu", "Unidad vectorial (FPU)", 0.029, [(0, -4, 12, 3)], M["silicon_core"], (2, 2))
    block("loadstore", "Carga y almacenamiento", 0.022, [(-12, -8, 0, -4)], X["logic"], (3, 1))
    block("l1", "Cachés L1", 0.015, [(0, -8, 6, -4), (6, -8, 12, -4)], M["silicon_cache"], (4, 2))
    block("l2", "Caché L2", 0.008, [(-12, -13.5, 12, -8)], M["silicon_cache"], (12, 3))


# ============================================================== chiplet > one transistor (GAA nanosheet, x ~10^6)
def build_cpu_dies_transistor():
    M, X = L.M, extra_mats()
    sub = L.part("substrate", "Silicio de base", (0, 0, 0.0007), (0, 0, 0))
    L.box_minmax(sub, "substrate", (-0.015, -0.0103, 0), (0.015, 0.0103, 0.0014), M["silicon"])
    L.box_minmax(sub, "fin", (-0.013, -0.002, 0.0014), (0.013, 0.002, 0.0024), M["silicon"])
    sh = L.part("sheets", "Nanoláminas (canal)", (0, 0, 0.0042), (0, 0, 0))
    for z in (0.003, 0.0042, 0.0054):
        L.box_minmax(sh, "sheet", (-0.0045, -0.0018, z), (0.0045, 0.0018, z + 0.0006), M["silicon_core"])
    sd = L.part("source_drain", "Fuente y drenador", (0, 0, 0.0044), (0, 0, 0))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.0047, sx * 0.012))
        L.box_minmax(sd, "sd", (x0, -0.0026, 0.0024), (x1, 0.0026, 0.0064), X["logic"], 0.0008)
    ox = L.part("oxide", "Óxido de puerta", (0, 0, 0.0045), (0, 0, 0.012))
    for z in (0.003, 0.0042, 0.0054):
        L.box_minmax(ox, "oxide", (-0.004, -0.0021, z - 0.00025), (0.004, 0.0021, z + 0.00085), X["insul"])
    sp = L.part("spacers", "Espaciadores", (0, 0, 0.005), (0, 0, 0.019))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.004, sx * 0.0047))
        L.box_minmax(sp, "spacer", (x0, -0.006, 0.0024), (x1, 0.006, 0.0075), X["insul"])
    gt = L.part("gate", "Puerta metálica", (0, 0, 0.005), (0, 0, 0.027))
    g = L.box_minmax(gt, "gate", (-0.004, -0.006, 0.0024), (0.004, 0.006, 0.0075), M["nickel"])
    for z in (0.003, 0.0042, 0.0054):  # the gate wraps the sheets: tunnels through it
        L.cut(g, L.box_minmax(None, "c_sheet", (-0.005, -0.0021, z - 0.00025), (0.005, 0.0021, z + 0.00085), None))
    ct = L.part("contacts", "Contactos", (0, 0, 0.0075), (0, 0, 0.036))
    for sx in (-1, 1):
        L.box_minmax(ct, "contact", (sx * 0.0085 - 0.0015, -0.0015, 0.0064), (sx * 0.0085 + 0.0015, 0.0015, 0.0086), M["steel"])
    L.box_minmax(ct, "gate_contact", (-0.0012, 0.0035, 0.0075), (0.0012, 0.0058, 0.0086), M["steel"])
    mt = L.part("metal", "Primer nivel de metal", (0, 0, 0.009), (0, 0, 0.046))
    L.boxes(mt, "m0", [((0.0022, 0.02, 0.001), (x, 0, 0.0091)) for x in (-0.0085, 0.0, 0.0085)], M["copper"])


# ============================================================== GPU chip > one SM (drawn x ~20)
def build_gpu_chip_sm():
    M, X = L.M, extra_mats()
    mm, z = 0.001, 0.001
    base = L.part("base", "Silicio", (0, 0, 0.0005), (0, 0, 0))
    L.box(base, "base", (24 * mm, 30 * mm, 0.001), (0, 0, 0.0005), M["silicon"])
    def part(pid, label, ex):
        return L.part(pid, label, (0, 0, z + 0.0002), (0, 0, ex))
    l1 = part("l1", "Caché L1 / memoria compartida", 0.05)
    tile(l1, "l1", -12 * mm, 10 * mm, 12 * mm, 15 * mm, z, M["silicon_cache"])
    L.boxes(l1, "l1_banks", grid_tiles(0, 12.5 * mm, 22 * mm, 4 * mm, 16, 2, z + 0.00045, gap=0.2, th=0.0001), X["logic"])
    rt = part("rt", "Núcleo RT y texturas", 0.042)
    tile(rt, "rt", -12 * mm, 7 * mm, 0, 10 * mm, z, X["logic"])
    tile(rt, "tex", 0, 7 * mm, 12 * mm, 10 * mm, z, M["silicon_core"])
    parts = {k: part(k, lab, ex) for k, lab, ex in (("schedulers", "Planificadores de warps", 0.034),
                                                    ("registers", "Banco de registros", 0.026),
                                                    ("cores", "128 núcleos FP32", 0.018),
                                                    ("tensor", "Núcleos tensor", 0.010))}
    for qx in (-12, 0):
        for qy in (-15, -4):
            x0, x1, y1 = qx, qx + 12, qy + 11
            tile(parts["schedulers"], "sched", x0 * mm, (y1 - 1.5) * mm, x1 * mm, y1 * mm, z, X["logic"])
            tile(parts["registers"], "regs", x0 * mm, (y1 - 4) * mm, x1 * mm, (y1 - 1.5) * mm, z, M["silicon_cache"])
            tile(parts["cores"], "cores_area", x0 * mm, qy * mm, (x0 + 8) * mm, (y1 - 4) * mm, z, M["silicon"], h=0.0002)
            L.boxes(parts["cores"], "fp32", grid_tiles((x0 + 4) * mm, (qy + 3.5) * mm, 7.4 * mm, 6.4 * mm, 4, 8,
                                                       z + 0.00025, gap=0.25, th=0.0003), M["silicon_core"])
            tile(parts["tensor"], "tensor", (x0 + 8) * mm, qy * mm, x1 * mm, (y1 - 4) * mm, z, M["gold"])


# ============================================================== DRAM chip > the cells (x ~10^5)
def build_ram_chip_cell():
    M, X = L.M, extra_mats()
    sub = L.part("substrate", "Silicio", (0, 0, 0.00075), (0, 0, 0))
    L.box_minmax(sub, "substrate", (-0.015, -0.013, 0), (0.015, 0.013, 0.0015), M["silicon"])
    act = L.part("active", "Transistores de acceso", (0, 0, 0.0016), (0, 0, 0))
    L.boxes(act, "active", [((0.005, 0.0012, 0.0002), (-0.0125 + i * 0.0036 + (j % 2) * 0.0018, -0.0105 + j * 0.003, 0.0016), 0.45)
                            for i in range(8) for j in range(8)], X["logic"])
    wl = L.part("wordlines", "Líneas de palabra", (0, 0, 0.0016), (0, 0, 0.004))
    L.boxes(wl, "wl", [((0.0005, 0.025, 0.0004), (-0.0135 + i * 0.0018, 0, 0.0017)) for i in range(16)], M["steel"])
    bl = L.part("bitlines", "Líneas de bit", (0, 0, 0.0024), (0, 0, 0.012))
    L.boxes(bl, "bl", [((0.029, 0.0006, 0.0005), (0, -0.0105 + j * 0.003, 0.0026)) for j in range(8)], M["copper"])
    cp = L.part("capacitors", "Condensadores", (0, 0, 0.0075), (0, 0, 0.022))
    caps = []
    for i in range(8):
        for j in range(8):
            x, y = -0.0125 + i * 0.0036 + (j % 2) * 0.0018, -0.0105 + j * 0.003 + 0.0013
            caps.append((0.0009, 0.009, (x, y, 0.0077), "Z"))
    L.cyls(cp, "caps", caps, M["nickel"], segs=16)
    L.cyls(cp, "cap_contacts", [(0.0005, 0.0006, (c[2][0], c[2][1], 0.0029), "Z") for c in caps], M["steel"], segs=10)
    pl = L.part("plate", "Placa común", (0, 0, 0.0128), (0, 0, 0.034))
    L.box_minmax(pl, "plate", (-0.015, -0.013, 0.0122), (0.015, 0.013, 0.0134), X["insul"], 0.0003)


# ============================================================== NAND array > one 3D string (x ~10^5)
def build_ssd_nand_string():
    M, X, X2 = L.M, extra_mats(), more_mats()
    R = 0.0045
    wl = L.part("wordlines", "Pisos de puertas (líneas de palabra)", (0, 0.005, 0.0065), (0, 0, 0))
    for k in range(12):  # back half only: the stack is cut through the string
        z0 = k * 0.0011
        mt, h = (M["steel"], 0.0006) if k % 2 == 0 else (X["insul"], 0.0005)
        b = L.box_minmax(wl, "layer", (-0.011, 0, z0), (0.011, 0.011, z0 + h), mt)
        L.cut(b, L.cyl(None, "c_hole", R, 0.01, (0, 0, z0), None, segs=48))
    rings = (("blocking", "Óxido de bloqueo", R, 0.004, X["insul"], 0.045),
             ("trap", "Capa de atrapamiento", 0.004, 0.0034, M["silicon_cache"], 0.035),
             ("tunnel", "Óxido de túnel", 0.0034, 0.003, X2["white"], 0.026),
             ("channel", "Canal de polisilicio", 0.003, 0.0022, M["silicon_core"], 0.017),
             ("core", "Núcleo aislante", 0.0, 0.0022, X["insul"], 0.008))
    for pid, lab, ro, ri, mt, ex in rings:
        pt = L.part(pid, lab, (0, 0, 0.0065), (0, 0, ex))
        if ri <= 0 or ro <= 0:
            L.cyl(pt, pid, max(ro, ri), 0.013, (0, 0, 0.0065), mt, segs=32)
        else:
            L.ring(pt, pid, min(ro, ri), max(ro, ri), 0.013, (0, 0, 0.0065), mt, segs=48)
        if pid == "trap":  # trapped electrons in the programmed cells
            L.cyls(pt, "electrons", [(0.00025, 0.0005, (0.0037 * math.cos(a), 0.0037 * math.sin(a), k * 0.0011 + 0.0003), "Z")
                                     for k in (0, 4, 6, 10) for a in (PI * 1.25 + q * 0.35 for q in range(4))], X2["blue"], segs=8)


# ============================================================== substrate core > a plated via (x ~100)
def build_cpu_substrate_via():
    M, X = L.M, extra_mats()
    R = 0.0025
    core = L.part("core", "Fibra de vidrio y resina", (0, 0.004, 0.004), (0, 0, 0))
    c = L.box_minmax(core, "core", (-0.015, 0, 0), (0.015, 0.008, 0.008), X["fr4"])
    L.cut(c, L.cyl(None, "c_pth", R, 0.03, (0, 0, 0.004), None, segs=48))
    fib = []
    for zz in (0.0015, 0.004, 0.0065):
        for y in (0.0015, 0.004, 0.0065):
            fib.append((0.0009, 0.03, (0, y, zz), "X"))
    gl = L.cyls(core, "fibres", fib, X["insul"], segs=16)
    L.cut(gl, L.cyl(None, "c_pth2", R + 0.0002, 0.03, (0, 0, 0.004), None, segs=48))
    br = L.part("barrel", "Vía pasante de cobre", (0, 0, 0.004), (0, -0.022, 0))
    sweep(br, "barrel", [(0, 0, 0), (0, 0, 0.008)], R - 0.0004, R, -PI / 2, PI / 2, M["copper"], segs=24)
    sweep(br, "plug", [(0, 0, 0), (0, 0, 0.008)], 0.0, R - 0.0004, -PI / 2, PI / 2, X["mold"], segs=24)
    for zz in (-0.0002, 0.0082):
        L.box_minmax(br, "land", (-0.0045, 0, zz - 0.0002), (0.0045, 0.0045, zz + 0.0002), M["copper"])
    for pid, lab, z0, ex in (("buildup_top", "Capas superiores", 0.0084, 0.016), ("buildup_bottom", "Capas inferiores", -0.0044, -0.016)):
        bu = L.part(pid, lab, (0, 0.004, z0 + 0.002), (0, 0, ex))
        L.box_minmax(bu, pid, (-0.015, 0, z0), (0.015, 0.008, z0 + 0.004), X["abf"])
        L.boxes(bu, pid + "_traces", [((0.012, 0.0015, 0.0003), (sx * 0.0085, 0.004, z0 + 0.002 + dz))
                                      for sx in (-1, 1) for dz in (-0.0012, 0.0012)], M["copper"])
    mv = L.part("microvias", "Microvías apiladas", (0, 0, 0.012), (0, 0, 0.03))
    for k, z0 in enumerate((0.0084, 0.0104, -0.0044, -0.0024)):
        L.cyl(mv, "microvia", 0.0011, 0.0018, (0, 0.0005, z0 + 0.001), M["copper"], segs=24, r2=0.0016)
    bp = L.part("bump", "Bump hacia el chip", (0, 0, 0.0135), (0, 0, 0.045))
    spheres(bp, "bump", [(0.002, (0, 0.0005, 0.0138), 0.75)], X["solder"], segs=20, rings=12)


# ============================================================== heat pipe wick > sintered copper (x ~200)
def build_cooler_heatpipe_wick():
    M, X, X2 = L.M, extra_mats(), more_mats()
    rnd = random.Random(5)
    wall = L.part("wall", "Pared del tubo", (0, 0, 0.0008), (0, 0, 0))
    L.box_minmax(wall, "wall", (-0.012, -0.007, 0), (0.012, 0.007, 0.0016), M["copper"])
    pa = L.part("particles", "Granos de cobre sinterizados", (0, 0, 0.004), (0, 0, 0.016))
    sp, wet = [], []
    for layer in range(3):
        for i in range(11):
            for j in range(7):
                r = rnd.uniform(0.0008, 0.0011)
                x = -0.01 + i * 0.002 + (layer % 2) * 0.001 + rnd.uniform(-0.0002, 0.0002)
                y = -0.006 + j * 0.002 + (layer % 2) * 0.001 + rnd.uniform(-0.0002, 0.0002)
                if abs(x) > 0.011 or abs(y) > 0.0065:
                    continue
                zc = 0.0016 + r + layer * 0.0017
                sp.append((r, (x, y, zc)))
                if rnd.random() < 0.55:
                    wet.append((0.00055, (x + 0.001, y, zc - 0.0002), 0.5))
    spheres(pa, "particles", sp, X["wick"], segs=12, rings=8)
    wa = L.part("water", "Agua en los poros", (0, 0, 0.004), (0, 0, 0.03))
    spheres(wa, "water", wet, X2["blue"], segs=10, rings=6)


# ============================================================== transformer winding > Litz wire (x ~20)
def build_psu_transformer_litz():
    M, X = L.M, extra_mats()
    Lw = 0.032
    strands = []
    for b, (by, bz) in enumerate([(0, 0)] + [(0.0042 * math.cos(a), 0.0042 * math.sin(a)) for a in (k * PI / 3 for k in range(6))]):
        for s, (sy, sz) in enumerate([(0, 0)] + [(0.0013 * math.cos(a), 0.0013 * math.sin(a)) for a in (k * PI / 3 for k in range(6))]):
            strands.append((by + sy, bz + sz + 0.008))
    cu = L.part("strands", "49 hilos de cobre", (0, 0, 0.008), (0, 0, 0))
    L.cyls(cu, "strands", [(0.00045, Lw, (0, y, z), "X") for y, z in strands], M["copper"], segs=12)
    en = L.part("enamel", "Esmalte aislante", (0, 0, 0.008), (0, 0, 0.012))
    for y, z in strands:
        L.ring(en, "enamel", 0.00045, 0.00058, Lw * 0.8, (0, y, z), X["enamel"], axis="X", segs=14)
    sv = L.part("serving", "Recubrimiento textil", (0, 0, 0.008), (0, 0, 0.026))
    L.ring(sv, "serving", 0.0062, 0.0068, Lw * 0.6, (0, 0, 0.008), X["insul"], axis="X", segs=40)


DEEP_BUILDERS = dict(
    cpu_dies_core=build_cpu_dies_core, cpu_dies_transistor=build_cpu_dies_transistor, gpu_chip_sm=build_gpu_chip_sm,
    ram_chip_cell=build_ram_chip_cell, ssd_nand_string=build_ssd_nand_string, cpu_substrate_via=build_cpu_substrate_via,
    cooler_heatpipe_wick=build_cooler_heatpipe_wick, psu_transformer_litz=build_psu_transformer_litz,
)
