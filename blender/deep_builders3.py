"""
GEARS — one level further: circuits and what chips are made of. Shared models exported as deep_<name>.glb
(web/src/deep3.js tells which pieces open them).

  deep_pcb      a corner of a printed circuit board, cut out: 4 copper layers, prepreg, core, vias, parts
  deep_gate     a CMOS NAND gate (4 transistors), the building block of every logic block of a core
  deep_lattice  the silicon crystal itself: atoms, covalent bonds, phosphorus dopants, free electrons

Not to scale; drawn a few cm wide like the other deep_* models.
"""
import math, random
import bmesh
from mathutils import Vector, Matrix
import gears_lib as L
from sub_generators import extra_mats, more_mats
from deep_builders import spheres


def rods(parent, name, pairs, r, material, segs=6):
    """Many thin cylinders merged, each from point a to point b."""
    bm = bmesh.new()
    off = L._off(parent, False)
    z = Vector((0, 0, 1))
    for a, b in pairs:
        a, b = Vector(a), Vector(b)
        d = b - a
        m = (Matrix.Translation((a + b) / 2 - off) @ z.rotation_difference(d.normalized()).to_matrix().to_4x4())
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d.length, matrix=m)
    return L._finish(name, bm, material, parent, Vector(), (0, 0, 0))


def new_mats():
    return dict(
        silk=L.mat("silkscreen", "#eef0f3", 0.0, 0.6),
        prepreg=L.mat("prepreg", "#b8b07a", 0.0, 0.65),
        glass=L.mat("glass_fibre", "#e6e2c6", 0.0, 0.4),
        resistor=L.mat("resistor_body", "#15161a", 0.0, 0.5),
        nwell=L.mat("n_well", "#4b5f9a", 0.5, 0.3),
        poly=L.mat("gate_metal", "#d0485a", 0.4, 0.35),
        phosphorus=L.mat("phosphorus", "#ff9a3c", 0.0, 0.35, emit="#ff8a1f", strength=0.6),
    )


# ============================================================== printed circuit board, a corner cut out
def build_deep_pcb():
    M, X, X2, N = L.M, extra_mats(), more_mats(), new_mats()
    W, D = 0.032, 0.022
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    rnd = random.Random(11)
    VIAS = [(-0.011, -0.006), (-0.004, 0.006), (0.003, -0.004), (0.009, 0.005), (0.012, -0.007), (-0.012, 0.007)]
    # stack, bottom to top (z ranges); each layer is a part that lifts off, the top one the furthest
    Z = dict(bottom=(0, 0.0008), prepreg_bottom=(0.0008, 0.0018), power=(0.0018, 0.0022), core=(0.0022, 0.0042),
             gnd=(0.0042, 0.0046), prepreg_top=(0.0046, 0.0056), top=(0.0056, 0.006), mask=(0.006, 0.0064))
    EX = dict(prepreg_bottom=0.014, power=0.022, core=0.03, gnd=0.038, prepreg_top=0.046, top=0.054, mask=0.062,
              components=0.07)
    mid = lambda k: (Z[k][0] + Z[k][1]) / 2

    # bottom: mask + the bottom copper layer (stays put)
    bt = L.part("bottom", "Capa inferior", (0, 0, 0.0004), (0, 0, 0))
    L.box_minmax(bt, "mask_bottom", (x0, y0, 0), (x1, y1, 0.0004), X["mask"])
    L.boxes(bt, "traces_bottom", [((W * rnd.uniform(0.4, 0.9), 0.0007, 0.0004), (rnd.uniform(-0.004, 0.004), -0.009 + k * 0.0026, 0.0006))
                                  for k in range(8)], M["copper"])

    # plated through holes: copper barrels through the whole stack (stay put, revealed as layers lift)
    vi = L.part("vias", "Vías metalizadas", (0, 0, 0.0032), (0, 0, 0))
    for i, (vx, vy) in enumerate(VIAS):
        L.ring(vi, f"barrel{i}", 0.0007, 0.001, 0.0064, (vx, vy, 0.0032), M["copper"], segs=24)
        L.cyl(vi, f"fill{i}", 0.0007, 0.0062, (vx, vy, 0.0032), X["insul"], segs=16)

    def sheet(pid, label, material, holes=True):
        p = L.part(pid, label, (0, 0, mid(pid)), (0, 0, EX[pid]))
        z0, z1 = Z[pid]
        ob = L.box_minmax(p, pid, (x0, y0, z0), (x1, y1, z1), material)
        if holes:  # clearance around every via
            for vx, vy in VIAS:
                L.cut(ob, L.cyl(None, "c", 0.0016 if material is M["copper"] else 0.001, 0.01, (vx, vy, (z0 + z1) / 2), None, segs=20))
        return p

    sheet("prepreg_bottom", "Preimpregnado inferior", N["prepreg"])
    pw = sheet("power", "Plano de alimentación (capa 3)", M["copper"])
    # split planes: two voltages, separated by a gap
    L.box_minmax(pw, "split", (0.0015, y0, Z["power"][1]), (0.0025, y1, Z["power"][1] + 0.00005), N["prepreg"])
    co = sheet("core", "Núcleo de fibra de vidrio", X["fr4"])
    # woven glass bundles, visible on the cut edges and through the resin
    weave = []
    for k in range(9):
        y = y0 + 0.0015 + k * 0.0024
        weave.append((0.0004, W, (0, y, 0.0028 + (k % 2) * 0.0008), "X"))
    for k in range(13):
        x = x0 + 0.0015 + k * 0.0024
        weave.append((0.0004, D, (x, 0, 0.0032 + (k % 2) * 0.0004), "Y"))
    L.cyls(co, "weave", weave, N["glass"], segs=8)
    sheet("gnd", "Plano de tierra (capa 2)", M["copper"])
    sheet("prepreg_top", "Preimpregnado superior", N["prepreg"])

    # top copper: traces, pads and via rings
    tp = L.part("top", "Pistas de cobre (capa 1)", (0, 0, mid("top")), (0, 0, EX["top"]))
    zt = mid("top")
    tr = []
    for k in range(5):  # a bus of parallel traces
        y = -0.0015 + k * 0.0012
        tr.append(((0.02, 0.0005, 0.0004), (-0.004, y, zt)))
    tr += [((0.0005, 0.008, 0.0004), (0.006, 0.006, zt)), ((0.0005, 0.007, 0.0004), (0.0075, -0.006, zt)),
           ((0.009, 0.0005, 0.0004), (-0.0075, 0.006, zt)), ((0.008, 0.0005, 0.0004), (0.008, -0.004, zt)),
           ((0.0005, 0.006, 0.0004), (-0.011, -0.003, zt)), ((0.006, 0.0005, 0.0004), (0.009, 0.005, zt))]
    L.boxes(tp, "traces", tr, M["copper"])
    for i, (vx, vy) in enumerate(VIAS):
        L.ring(tp, f"via_ring{i}", 0.001, 0.0015, 0.0004, (vx, vy, zt), M["copper"], segs=24)
    # pads poke up through the solder mask (gold finish)
    pads = [((0.0016, 0.0016, 0.0009), (x, 0.0068 + dy, 0.00625)) for x in (-0.0112, -0.0078) for dy in (0,)]
    pads += [((0.0012, 0.0016, 0.0009), (x, -0.0068, 0.00625)) for x in (-0.0002, 0.0026)]
    pads += [((0.0004, 0.0011, 0.0009), (0.0045 + i * 0.0009, 0.0002 + s * 0.0048, 0.00625)) for i in range(8) for s in (-1, 1)]
    L.boxes(tp, "pads", pads, M["gold"])

    # solder mask with white silkscreen on it
    mk = L.part("mask", "Máscara de soldadura y serigrafía", (0, 0, mid("mask")), (0, 0, EX["mask"]))
    m = L.box_minmax(mk, "mask", (x0, y0, Z["mask"][0]), (x1, y1, Z["mask"][1]), X["mask"])
    for (sx, sy, _), (cx, cy, _) in pads:
        L.cut(m, L.box(None, "c", (sx + 0.0003, sy + 0.0003, 0.002), (cx, cy, mid("mask")), None))
    zs = Z["mask"][1] + 0.00003
    silk = [((0.0055, 0.0002, 0.00006), (-0.0095, 0.0068 + s * 0.0017, zs)) for s in (-1, 1)]
    silk += [((0.0002, 0.0036, 0.00006), (-0.0095 + s * 0.0029, 0.0068, zs)) for s in (-1, 1)]
    silk += [((0.0094, 0.0002, 0.00006), (0.0076, 0.0002 + s * 0.0035, zs)) for s in (-1, 1)]
    silk += [((0.0002, 0.0072, 0.00006), (0.0076 + s * 0.0048, 0.0002, zs)) for s in (-1, 1)]
    L.boxes(mk, "silk", silk, N["silk"])
    L.text(mk, "silk_r", "R12", 0.0018, (-0.0095, 0.0098, zs), (0, 0, 0), N["silk"], 0.00004)
    L.text(mk, "silk_u", "U3", 0.0018, (0.0076, 0.0055, zs), (0, 0, 0), N["silk"], 0.00004)
    L.text(mk, "silk_c", "C7", 0.0018, (0.0012, -0.0096, zs), (0, 0, 0), N["silk"], 0.00004)

    # soldered parts: a 0603 resistor, a 0402 capacitor, a small chip (SOIC-like)
    cp = L.part("components", "Componentes soldados", (0, 0, 0.0075), (0, 0, EX["components"]))
    L.box(cp, "resistor", (0.004, 0.0018, 0.0011), (-0.0095, 0.0068, 0.0073), N["resistor"], 0.0001)
    L.boxes(cp, "resistor_ends", [((0.0008, 0.0019, 0.0012), (-0.0095 + s * 0.0017, 0.0068, 0.0073)) for s in (-1, 1)], M["nickel"])
    L.box(cp, "capacitor", (0.0026, 0.0014, 0.0013), (0.0012, -0.0068, 0.0074), M["smd"], 0.0001)
    L.boxes(cp, "capacitor_ends", [((0.0006, 0.0015, 0.0014), (0.0012 + s * 0.0011, -0.0068, 0.0074)) for s in (-1, 1)], M["nickel"])
    L.boxes(cp, "solder", [((0.0012, 0.0019, 0.0004), (x, y, 0.0069)) for x, y in
                           ((-0.0112, 0.0068), (-0.0078, 0.0068), (-0.0002, -0.0068), (0.0026, -0.0068))], X["solder"])
    L.box(cp, "chip", (0.0074, 0.004, 0.0015), (0.0076, 0.0002, 0.0082), M["chip"], 0.0001)
    L.text(cp, "chip_text", "GEARS", 0.001, (0.0076, 0.0002, 0.009), (0, 0, 0), M["label"], 0.00004)
    legs = []
    for i in range(8):
        for s in (-1, 1):
            x, y = 0.0045 + i * 0.0009, 0.0002 + s * 0.0021
            legs.append(((0.0003, 0.0012, 0.0003), (x, y + s * 0.0004, 0.0079)))
            legs.append(((0.0003, 0.0003, 0.0009), (x, y + s * 0.0011, 0.0073)))
            legs.append(((0.0003, 0.0009, 0.0003), (x, y + s * 0.0016, 0.0069)))
    L.boxes(cp, "legs", legs, M["steel"])


# ============================================================== a CMOS NAND gate (2 PMOS in parallel, 2 NMOS in series)
def build_deep_gate():
    M, X, N = L.M, extra_mats(), new_mats()
    W, D = 0.03, 0.024
    yP, yN = 0.0055, -0.0055          # PMOS row (top), NMOS row (bottom)
    GX = (-0.003, 0.003)              # gate A, gate B
    SD = (-0.0085, 0.0, 0.0085)       # source/drain strips between and beside the gates

    wl = L.part("wells", "Silicio: pozo N y pozo P", (0, 0, 0.0006), (0, 0, 0))
    L.box_minmax(wl, "pwell", (-W / 2, -D / 2, 0), (W / 2, 0, 0.0012), M["silicon"])
    L.box_minmax(wl, "nwell", (-W / 2, 0, 0), (W / 2, D / 2, 0.0012), N["nwell"])
    # isolation between the two rows
    L.box_minmax(wl, "sti", (-W / 2, -0.0012, 0.0012), (W / 2, 0.0012, 0.0016), X["insul"])

    fn = L.part("fins", "Aletas de silicio (canales)", (0, 0, 0.0017), (0, 0, 0.0045))
    fins = []
    for y in (yP, yN):
        for dy in (-0.0016, 0, 0.0016):
            fins.append(((0.023, 0.0005, 0.001), (0, y + dy, 0.0017)))
    L.boxes(fn, "fins", fins, M["silicon_core"])
    # raised source/drain epitaxy on the fins (between and beside the gates)
    sd = [((0.0035, 0.0045, 0.0008), (x, y, 0.0024)) for x in SD for y in (yP, yN)]
    L.boxes(fn, "source_drain", sd, X["logic"])

    gt = L.part("gates", "Puertas A y B", (0, 0, 0.0024), (0, 0, 0.009))
    g = [((0.0012, 0.019, 0.0022), (x, 0, 0.0023)) for x in GX]
    L.boxes(gt, "gates", g, N["poly"])
    L.boxes(gt, "dummy", [((0.0008, 0.019, 0.0022), (s * 0.013, 0, 0.0023)) for s in (-1, 1)], X["insul"])

    ct = L.part("contacts", "Contactos", (0, 0, 0.004), (0, 0, 0.0135))
    c = [((0.0012, 0.0012, 0.0014), (x, yP, 0.0042)) for x in SD]          # all three PMOS strips
    c += [((0.0012, 0.0012, 0.0014), (x, yN, 0.0042)) for x in (SD[0], SD[2])]  # NMOS: ends only (middle is internal)
    c += [((0.001, 0.001, 0.0012), (x, 0, 0.0041)) for x in GX]             # gate contacts
    L.boxes(ct, "contacts", c, M["steel"])

    m1 = L.part("metal1", "Metal 1: alimentación y salida", (0, 0, 0.0053), (0, 0, 0.018))
    z1 = 0.0053
    rails = [((W, 0.0024, 0.0008), (0, 0.0105, z1)), ((W, 0.0024, 0.0008), (0, -0.0105, z1))]
    straps = [((0.0012, 0.005, 0.0008), (SD[0], yP + 0.0025, z1)), ((0.0012, 0.005, 0.0008), (SD[2], yP + 0.0025, z1)),
              ((0.0012, 0.005, 0.0008), (SD[0], yN - 0.0025, z1))]
    L.boxes(m1, "rails", rails + straps, M["gold"])
    out = [((0.0012, 0.0085, 0.0008), (SD[1], yP - 0.0035, z1)),            # from the PMOS middle strip down
           ((0.0097, 0.0012, 0.0008), (0.0042, -0.0025, z1)),               # across, under gate B's pin
           ((0.0012, 0.0042, 0.0008), (SD[2], -0.0039, z1))]               # down to the NMOS right strip
    pins = [((0.0012, 0.0024, 0.0008), (x, 0.0006, z1)) for x in GX]
    L.boxes(m1, "output", out, M["copper"])
    L.boxes(m1, "pins", pins, M["copper"])
    L.text(m1, "t_vdd", "VDD", 0.0018, (-0.011, 0.0105, z1 + 0.0004), (0, 0, 0), M["label"], 0.00006)
    L.text(m1, "t_vss", "GND", 0.0018, (-0.011, -0.0105, z1 + 0.0004), (0, 0, 0), M["label"], 0.00006)

    vi = L.part("vias", "Vías", (0, 0, 0.0063), (0, 0, 0.0225))
    L.boxes(vi, "vias", [((0.0009, 0.0009, 0.0012), (x, 0.0012, 0.0063)) for x in GX] +
            [((0.0009, 0.0009, 0.0012), (SD[2] + 0.0, -0.0025, 0.0063))], M["steel"])

    m2 = L.part("metal2", "Metal 2: entradas A, B y salida Y", (0, 0, 0.0073), (0, 0, 0.027))
    z2 = 0.0073
    L.boxes(m2, "m2", [((0.0012, D * 0.95, 0.0008), (x, 0, z2)) for x in (GX[0], GX[1])] +
            [((0.0012, D * 0.95, 0.0008), (SD[2], 0, z2))], M["copper"])
    for lab, x in (("A", GX[0]), ("B", GX[1]), ("Y", SD[2])):
        L.text(m2, "t_" + lab, lab, 0.0026, (x, 0.0135, z2), (0, 0, 0), M["label"], 0.00008)


# ============================================================== the silicon crystal (diamond lattice), n-doped
def build_deep_lattice():
    M, X2, N = L.M, more_mats(), new_mats()
    a = 0.0075                      # cell edge
    nx, ny, nz = 4, 3, 2
    basis = [(0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0)]
    basis += [(x + .25, y + .25, z + .25) for x, y, z in basis]
    pts = set()
    for i in range(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                for bx, by, bz in basis:
                    p = (i + bx, j + by, k + bz)
                    if p[0] <= nx + 1e-6 and p[1] <= ny + 1e-6 and p[2] <= nz + 1e-6:
                        pts.add(tuple(round(c, 3) for c in p))
    off = Vector((nx / 2, ny / 2, 0))
    P = [((Vector(p) - off) * a + Vector((0, 0, 0.0012))) for p in sorted(pts)]
    # bonds: nearest neighbours (distance √3/4 · a)
    bl = math.sqrt(3) / 4 * a
    bonds = [(P[i], P[j]) for i in range(len(P)) for j in range(i + 1, len(P)) if abs((P[i] - P[j]).length - bl) < a * 0.02]
    rnd = random.Random(5)
    dop = set(rnd.sample(range(len(P)), 7))

    base = L.part("atoms", "Átomos de silicio", (0, 0, 0.008), (0, 0, 0))
    spheres(base, "si", [(a * 0.13, P[i]) for i in range(len(P)) if i not in dop], M["silicon_core"], segs=12, rings=8)
    bd = L.part("bonds", "Enlaces covalentes", (0, 0, 0.008), (0, 0, 0))
    rods(bd, "bonds", bonds, a * 0.028, M["nickel"])
    dp = L.part("dopants", "Átomos de fósforo", (0, 0, 0.008), (0, 0, 0.026))
    spheres(dp, "p", [(a * 0.15, P[i]) for i in dop], N["phosphorus"], segs=14, rings=9)
    el = L.part("electrons", "Electrones libres", (0, 0, 0.01), (0, 0, 0.04))
    es = []
    for i in dop:  # the fifth electron of each phosphorus wanders off nearby
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.6))).normalized() * a * 0.35
        es.append((a * 0.06, P[i] + d))
    es += [(a * 0.06, Vector((rnd.uniform(-1.8, 1.8) * a, rnd.uniform(-1.3, 1.3) * a, rnd.uniform(0.3, 1.7) * a + 0.0012)))
           for _ in range(6)]
    spheres(el, "e", es, X2["blue"], segs=10, rings=6)


DEEP3_BUILDERS = dict(deep_pcb=build_deep_pcb, deep_gate=build_deep_gate, deep_lattice=build_deep_lattice)
