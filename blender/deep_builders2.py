"""
GEARS — fourth level, shared models. Each one is a phenomenon that appears in many places (a gold
bond wire is the same in a RAM chip, a GDDR chip or the BIOS chip), so it is built once as
deep_<name>.glb and several stories point at it (web/src/deep2.js, `model` field).
Not to scale; drawn a few cm wide.
"""
import math, random
import gears_lib as L
from sub_generators import PI, extra_mats, more_mats, sweep, grid_tiles
from deep_builders import spheres


def arrow(parent, name, start, direction, length, r, material):
    """Cylinder shaft + cone head along `direction` (unit, in the XY plane or Z)."""
    from mathutils import Vector
    d = Vector(direction).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    s = Vector(start)
    shaft = L.cyl(parent, name, r, length * 0.7, s + d * length * 0.35, material, segs=10)
    shaft.rotation_euler = q
    head = L.cyl(parent, name + "_head", r * 2.4, length * 0.3, s + d * length * 0.85, material, segs=10, r2=0.0)
    head.rotation_euler = q


# ============================================================== SRAM cells (6 transistors per bit)
def build_deep_sram():
    M, X = L.M, extra_mats()
    W, H = 0.032, 0.022
    sub = L.part("substrate", "Silicio", (0, 0, 0.0005), (0, 0, 0))
    L.box(sub, "substrate", (W, H, 0.001), (0, 0, 0.0005), M["silicon"])
    fins, gates, cts, bls, vdd, wls = [], [], [], [], [], []
    cw, ch = 0.008, 0.0055
    for i in range(4):
        for j in range(4):
            cx, cy = -W / 2 + cw * (i + 0.5), -H / 2 + ch * (j + 0.5)
            for fx in (-0.0028, -0.001, 0.001, 0.0028):
                fins.append(((0.0005, ch * 0.9, 0.0005), (cx + fx, cy, 0.00125)))
            for gy, gx0, gx1 in ((-0.0012, -0.0036, -0.0002), (0.0012, 0.0002, 0.0036), (-0.0012, 0.0002, 0.0036),
                                 (0.0012, -0.0036, -0.0002)):
                gates.append(((gx1 - gx0, 0.0006, 0.0008), (cx + (gx0 + gx1) / 2, cy + gy, 0.0014)))
            for fx in (-0.0028, 0.0028):
                cts.append(((0.0006, 0.0006, 0.0012), (cx + fx, cy, 0.0022)))
            bls += [((0.0007, ch, 0.0005), (cx + sx * 0.0028, cy, 0.0033)) for sx in (-1, 1)]
            vdd.append(((0.0007, ch, 0.0005), (cx, cy, 0.0033)))
        wls.append(((W, 0.0012, 0.0005), (0, -H / 2 + ch * (i + 0.5), 0.0045)))
    p = L.part("fins", "Aletas de silicio", (0, 0, 0.00125), (0, 0, 0.004)); L.boxes(p, "fins", fins, M["silicon_core"])
    p = L.part("gates", "Puertas", (0, 0, 0.0014), (0, 0, 0.01)); L.boxes(p, "gates", gates, M["nickel"])
    p = L.part("contacts", "Contactos", (0, 0, 0.0022), (0, 0, 0.016)); L.boxes(p, "contacts", cts, M["steel"])
    p = L.part("bitlines", "Líneas de bit (BL y BL̅) y VDD", (0, 0, 0.0033), (0, 0, 0.023))
    L.boxes(p, "bitlines", bls, M["copper"]); L.boxes(p, "vdd", vdd, X["logic"])
    p = L.part("wordlines", "Líneas de palabra", (0, 0, 0.0045), (0, 0, 0.031)); L.boxes(p, "wordlines", wls, M["gold"])


# ============================================================== copper interconnect (dual damascene)
def build_deep_wiring():
    M, X = L.M, extra_mats()
    W, H = 0.03, 0.02
    sub = L.part("devices", "Transistores", (0, 0, 0.0008), (0, 0, 0))
    L.box(sub, "silicon", (W, H, 0.0012), (0, 0, 0.0006), M["silicon"])
    L.boxes(sub, "gates", [((0.0006, H * 0.8, 0.0006), (-0.012 + i * 0.002, 0, 0.0015)) for i in range(13)], M["nickel"])
    levels = (("m1", "Metal 1", 0.003, True, 0.0006, 0.0015, 0.01), ("m2", "Metal 2", 0.0055, False, 0.0008, 0.0022, 0.02),
              ("m3", "Metal 3 (grueso)", 0.0085, True, 0.0016, 0.004, 0.03))
    rnd = random.Random(2)
    prev_z = 0.0018
    for pid, lab, z, along_x, w, pitch, ex in levels:
        pt = L.part(pid, lab, (0, 0, z), (0, 0, ex))
        lines, barrier, vias = [], [], []
        n = int((H if along_x else W) * 0.9 / pitch)
        for k in range(n):
            t = -(n - 1) * pitch / 2 + k * pitch
            ln = (W if along_x else H) * rnd.uniform(0.5, 0.9)
            o = rnd.uniform(-0.2, 0.2) * (W if along_x else H)
            if along_x:
                lines.append(((ln, w, w * 1.6), (o, t, z)))
                barrier.append(((ln + 0.0002, w + 0.0002, 0.0001), (o, t, z - w * 0.8)))
                vias.append(((w * 0.8, w * 0.8, z - prev_z), (o + ln * 0.3, t, (z + prev_z) / 2)))
            else:
                lines.append(((w, ln, w * 1.6), (t, o, z)))
                barrier.append(((w + 0.0002, ln + 0.0002, 0.0001), (t, o, z - w * 0.8)))
                vias.append(((w * 0.8, w * 0.8, z - prev_z), (t, o - ln * 0.3, (z + prev_z) / 2)))
        L.boxes(pt, pid + "_lines", lines, M["copper"])
        L.boxes(pt, pid + "_barrier", barrier, M["steel"])
        L.boxes(pt, pid + "_vias", vias, M["copper"])
        prev_z = z
    die = L.part("dielectric", "Aislante low-k", (0, 0, 0.005), (0, 0, 0.045))
    L.box_minmax(die, "lowk", (-W / 2, -H / 2, 0.0018), (W / 2, H / 2, 0.0102), X["insul"])


# ============================================================== copper pillar bump / C4
def build_deep_bump():
    M, X = L.M, extra_mats()
    sub = L.part("substrate", "Sustrato", (0, 0, 0.0015), (0, 0, 0))
    L.box(sub, "substrate", (0.03, 0.03, 0.003), (0, 0, 0.0015), X["mask"])
    L.cyl(sub, "pad", 0.006, 0.0006, (0, 0, 0.0033), M["copper"], segs=40)
    imc = L.part("imc", "Capa intermetálica", (0, 0, 0.0038), (0, 0, 0.008))
    L.cyl(imc, "imc", 0.0052, 0.0004, (0, 0, 0.0038), M["gold"], segs=40)
    so = L.part("solder", "Soldadura (estaño-plata)", (0, 0, 0.0055), (0, 0, 0.016))
    spheres(so, "solder", [(0.0055, (0, 0, 0.0058), 0.45)], X["solder"], segs=32, rings=16)
    ni = L.part("nickel", "Barrera de níquel", (0, 0, 0.0083), (0, 0, 0.024))
    L.cyl(ni, "nickel", 0.0046, 0.0006, (0, 0, 0.0083), M["nickel"], segs=40)
    pi = L.part("pillar", "Pilar de cobre", (0, 0, 0.0125), (0, 0, 0.033))
    L.cyl(pi, "pillar", 0.0045, 0.0078, (0, 0, 0.0125), M["copper"], segs=40)
    die = L.part("die", "Chip (boca abajo)", (0, 0, 0.0185), (0, 0, 0.045))
    L.box(die, "die", (0.03, 0.03, 0.003), (0, 0, 0.0185), M["silicon"])
    L.cyl(die, "ubm", 0.0055, 0.0005, (0, 0, 0.0167), M["alu"], segs=40)


# ============================================================== MLCC (multilayer ceramic capacitor)
def build_deep_mlcc():
    M, X, X2 = L.M, extra_mats(), more_mats()
    Lx, Wy, Hz = 0.03, 0.016, 0.014
    cer = L.part("ceramic", "Cerámica (titanato de bario)", (0, 0, Hz / 2), (0, 0, 0.04))
    n = 12
    for k in range(n + 1):
        z = 0.001 + k * (Hz - 0.002) / n
        L.box(cer, "ceramic", (Lx - 0.006, Wy - 0.002, (Hz - 0.002) / n * 0.55), (0, 0, z), X2["white"])
    for pid, lab, sx, ex in (("electrodes_a", "Electrodos (lado izquierdo)", -1, 0.0), ("electrodes_b", "Electrodos (lado derecho)", 1, 0.02)):
        pt = L.part(pid, lab, (0, 0, Hz / 2), (0, 0, ex))
        for k in range(n):
            if (k % 2 == 0) != (sx < 0):
                continue
            z = 0.001 + (k + 0.5) * (Hz - 0.002) / n
            L.box(pt, pid, (Lx * 0.74, Wy - 0.003, 0.0003), (sx * 0.0025, 0, z), M["nickel"])
    for pid, lab, sx in (("term_left", "Terminal izquierdo", -1), ("term_right", "Terminal derecho", 1)):
        pt = L.part(pid, lab, (sx * (Lx / 2 - 0.002), 0, Hz / 2), (sx * 0.022, 0, 0))
        x0, x1 = sorted((sx * (Lx / 2 - 0.0035), sx * Lx / 2))
        L.box_minmax(pt, pid + "_cu", (x0, -Wy / 2, 0), (x1, Wy / 2, Hz), M["copper"], 0.0006)
        x2, x3 = sorted((sx * Lx / 2, sx * (Lx / 2 + 0.0004)))
        L.box_minmax(pt, pid + "_sn", (x2, -Wy / 2 - 0.0002, -0.0002), (x3, Wy / 2 + 0.0002, Hz + 0.0002), X["solder"])


# ============================================================== gold wire bond (ball + stitch)
def build_deep_wirebond():
    M, X = L.M, extra_mats()
    die = L.part("die", "Chip", (-0.008, 0, 0.004), (0, 0, 0))
    L.box_minmax(die, "die", (-0.02, -0.008, 0.002), (0.0, 0.008, 0.006), M["silicon"])
    L.box_minmax(die, "pad", (-0.0075, -0.0035, 0.006), (-0.0005, 0.0035, 0.0064), M["alu"])
    sub = L.part("substrate", "Sustrato y dedo dorado", (0.012, 0, 0.001), (0, 0, 0))
    L.box_minmax(sub, "substrate", (-0.02, -0.008, 0), (0.025, 0.008, 0.002), X["mask"])
    L.box_minmax(sub, "finger", (0.009, -0.003, 0.002), (0.022, 0.003, 0.0024), M["gold"])
    imc = L.part("imc", "Unión intermetálica", (-0.004, 0, 0.0065), (0, 0, 0.008))
    L.cyl(imc, "imc", 0.0028, 0.00015, (-0.004, 0, 0.00648), M["copper"], segs=32)
    w = L.part("wire", "Hilo de oro", (0.004, 0, 0.01), (0, 0, 0.02))
    spheres(w, "ball", [(0.0028, (-0.004, 0, 0.0076), 0.45)], M["gold"], segs=24, rings=12)
    pts = [(-0.004, 0, 0.0082), (-0.0035, 0, 0.0135), (0.002, 0, 0.0155), (0.01, 0, 0.009), (0.0145, 0, 0.0028)]
    L.pipe(w, "wire", pts, 0.00055, M["gold"])
    L.box_minmax(w, "stitch", (0.013, -0.0012, 0.0024), (0.0175, 0.0012, 0.0031), M["gold"], 0.0003)


# ============================================================== BGA solder ball
def build_deep_ball():
    M, X = L.M, extra_mats()
    pcb = L.part("pcb", "Placa (PCB) y su almohadilla", (0, 0, 0.0015), (0, 0, 0))
    L.box(pcb, "pcb", (0.03, 0.03, 0.003), (0, 0, 0.0015), X["mask"])
    L.cyl(pcb, "pcb_pad", 0.0065, 0.0005, (0, 0, 0.00325), M["copper"], segs=40)
    for pid, lab, z, ex in (("imc_bottom", "Intermetálico (abajo)", 0.0037, 0.007), ("imc_top", "Intermetálico (arriba)", 0.0153, 0.027)):
        pt = L.part(pid, lab, (0, 0, z), (0, 0, ex))
        L.cyl(pt, pid, 0.0062, 0.0003, (0, 0, z), M["gold"], segs=40)
    b = L.part("ball", "Bola de soldadura (SAC)", (0, 0, 0.0095), (0, 0, 0.016))
    spheres(b, "ball", [(0.0075, (0, 0, 0.0095), 0.78)], X["solder"], segs=32, rings=18)
    pk = L.part("package", "Encapsulado y su almohadilla", (0, 0, 0.017), (0, 0, 0.038))
    L.cyl(pk, "pkg_pad", 0.0065, 0.0005, (0, 0, 0.0157), M["copper"], segs=40)
    L.box(pk, "package", (0.03, 0.03, 0.003), (0, 0, 0.0175), X["mask"])


# ============================================================== contact plating (base / nickel / gold)
def build_deep_plating():
    M, X = L.M, extra_mats()
    W, D = 0.03, 0.018
    base = L.part("base", "Aleación de cobre (resorte)", (0, 0, 0.003), (0, 0, 0))
    L.box_minmax(base, "base", (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.006), M["copper"], 0.0008)
    ni = L.part("nickel", "Capa de níquel", (0, 0, 0.0065), (0, 0, 0.012))
    L.box_minmax(ni, "nickel", (-W / 2, -D / 2, 0.006), (W / 2, D / 2, 0.0072), M["nickel"], 0.0003)
    au = L.part("gold", "Capa de oro", (0, 0, 0.0075), (0, 0, 0.024))
    L.box_minmax(au, "gold", (-W / 2, -D / 2, 0.0072), (W / 2, D / 2, 0.0078), M["gold"], 0.0002)
    pk = L.part("peaks", "Puntos de contacto reales", (0, 0, 0.008), (0, 0, 0.024))
    rnd = random.Random(4)
    spheres(pk, "peaks", [(rnd.uniform(0.0004, 0.0008), (rnd.uniform(-0.013, 0.013), rnd.uniform(-0.008, 0.008), 0.0079), 0.5)
                          for _ in range(40)], M["gold"], segs=10, rings=6)


# ============================================================== magnetic domains (ferrite / magnet grains)
def build_deep_domains():
    M, X2 = L.M, more_mats()
    rnd = random.Random(9)
    g = L.part("grains", "Granos de ferrita", (0, 0, 0.004), (0, 0, 0))
    ar = L.part("arrows", "Dominios magnéticos", (0, 0, 0.012), (0, 0, 0.012))
    cells = []
    for i in range(6):
        for j in range(5):
            x, y = -0.0125 + i * 0.005 + rnd.uniform(-0.0006, 0.0006), -0.01 + j * 0.005 + rnd.uniform(-0.0006, 0.0006)
            cells.append(((0.0046, 0.0046, rnd.uniform(0.0055, 0.0075)), (x, y, 0.0035), rnd.uniform(-0.25, 0.25)))
            a = rnd.uniform(0, 2 * PI)
            arrow(ar, "domain", (x - math.cos(a) * 0.0016, y - math.sin(a) * 0.0016, 0.0085), (math.cos(a), math.sin(a), 0),
                  0.0032, 0.00022, X2["pole_n"] if math.cos(a) > 0 else X2["pole_s"])
    L.boxes(g, "grains_a", cells[0::2], M["ferrite"])
    L.boxes(g, "grains_b", cells[1::2], M["alu_dark"])
    fd = L.part("field", "Campo aplicado", (0, 0, 0.016), (0, 0, 0.024))
    for y in (-0.008, 0, 0.008):
        arrow(fd, "field", (-0.014, y, 0.016), (1, 0, 0), 0.028, 0.0005, M["led"])


# ============================================================== trench power MOSFET cells
def build_deep_trench():
    M, X = L.M, extra_mats()
    W, D = 0.03, 0.014
    dr = L.part("drain", "Drenador (metal trasero)", (0, 0, 0.0005), (0, 0, -0.012))
    L.box_minmax(dr, "drain_metal", (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.001), M["alu"])
    nsub = L.part("drift", "Silicio N (zona de deriva)", (0, 0, 0.004), (0, 0, 0))
    L.box_minmax(nsub, "nplus", (-W / 2, -D / 2, 0.001), (W / 2, D / 2, 0.003), M["silicon"])
    L.box_minmax(nsub, "drift", (-W / 2, -D / 2, 0.003), (W / 2, D / 2, 0.008), X["logic"])
    body = L.part("body", "Cuerpo P y fuentes N+", (0, 0, 0.0095), (0, 0, 0.012))
    trench_x = [-0.0105 + k * 0.007 for k in range(4)]
    for k in range(5):
        x0 = -W / 2 if k == 0 else trench_x[k - 1] + 0.0012
        x1 = W / 2 if k == 4 else trench_x[k] - 0.0012
        L.box_minmax(body, "pbody", (x0, -D / 2, 0.008), (x1, D / 2, 0.0105), M["silicon_cache"])
        for xs in ((x0, x0 + 0.0012) if k > 0 else ()), ((x1 - 0.0012, x1) if k < 4 else ()):
            if xs:
                L.box_minmax(body, "nsource", (xs[0], -D / 2, 0.0098), (xs[1], D / 2, 0.011), M["silicon_core"])
    gt = L.part("gates", "Puertas en trinchera", (0, 0, 0.007), (0, 0, 0.024))
    for x in trench_x:
        L.box_minmax(gt, "oxide", (x - 0.0012, -D / 2, 0.0045), (x + 0.0012, D / 2, 0.011), X["insul"])
        L.box_minmax(gt, "poly", (x - 0.0008, -D / 2 - 0.0001, 0.005), (x + 0.0008, D / 2 + 0.0001, 0.0105), M["nickel"])
    src = L.part("source", "Metal de fuente", (0, 0, 0.0125), (0, 0, 0.036))
    L.box_minmax(src, "source", (-W / 2, -D / 2, 0.0112), (W / 2, D / 2, 0.0135), M["alu"])


# ============================================================== floating-gate flash cell
def build_deep_floating():
    M, X, X2 = L.M, extra_mats(), more_mats()
    sub = L.part("substrate", "Silicio, fuente y drenador", (0, 0, 0.002), (0, 0, 0))
    L.box_minmax(sub, "substrate", (-0.015, -0.008, 0), (0.015, 0.008, 0.004), M["silicon"])
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.004, sx * 0.012))
        L.box_minmax(sub, "sd", (x0, -0.006, 0.0025), (x1, 0.006, 0.0041), X["logic"])
    for pid, lab, z0, z1, mt, ex in (("tunnel", "Óxido de túnel", 0.004, 0.0045, X["insul"], 0.006),
                                     ("floating", "Puerta flotante", 0.0045, 0.0075, M["silicon_core"], 0.013),
                                     ("ono", "Aislante entre puertas", 0.0075, 0.0083, X2["white"], 0.02),
                                     ("control", "Puerta de control", 0.0083, 0.0115, M["nickel"], 0.028)):
        pt = L.part(pid, lab, (0, 0, (z0 + z1) / 2), (0, 0, ex))
        L.box_minmax(pt, pid, (-0.0045, -0.006, z0), (0.0045, 0.006, z1), mt, 0.0002 if z1 - z0 > 0.001 else 0)
        if pid == "floating":
            spheres(pt, "electrons", [(0.00045, (x, y, 0.0072)) for x in (-0.003, -0.001, 0.001, 0.003) for y in (-0.003, 0.0, 0.003)],
                    X2["blue"], segs=10, rings=6)


# ============================================================== LED die (InGaN)
def build_deep_led():
    M, X, X2 = L.M, extra_mats(), more_mats()
    W, D = 0.024, 0.02
    layers = (("sapphire", "Zafiro", 0, 0.005, X2["white"], 0.0),
              ("ngan", "GaN tipo N", 0.005, 0.0085, X["logic"], 0.006),
              ("mqw", "Pozos cuánticos", 0.0085, 0.0095, X2["blue"], 0.014),
              ("pgan", "GaN tipo P", 0.0095, 0.0115, M["silicon_cache"], 0.022),
              ("ito", "Contacto transparente", 0.0115, 0.012, M["nickel"], 0.03))
    for pid, lab, z0, z1, mt, ex in layers:
        pt = L.part(pid, lab, (0, 0, (z0 + z1) / 2), (0, 0, ex))
        x0 = -W / 2 if pid in ("sapphire", "ngan") else -W / 2 + 0.006  # the mesa leaves the N layer exposed
        if pid == "mqw":
            for k in range(5):
                L.box_minmax(pt, "qw", (x0, -D / 2, z0 + k * 0.0002), (W / 2, D / 2, z0 + k * 0.0002 + 0.0001),
                             X2["blue"] if k % 2 == 0 else X["logic"])
        else:
            L.box_minmax(pt, pid, (x0, -D / 2, z0), (W / 2, D / 2, z1), mt)
    pads = L.part("pads", "Contactos de oro", (0, 0, 0.012), (0, 0, 0.04))
    L.cyl(pads, "p_pad", 0.0022, 0.0012, (0.006, 0, 0.0126), M["gold"], segs=24)
    L.cyl(pads, "n_pad", 0.0022, 0.0012, (-0.009, 0, 0.0091), M["gold"], segs=24)
    ph = L.part("photons", "Luz", (0, 0, 0.016), (0, 0, 0.05))
    for x in (-0.002, 0.003, 0.008):
        for y in (-0.006, 0.0, 0.006):
            arrow(ph, "photon", (x, y, 0.013), (0.15, 0.1, 1), 0.006, 0.00025, X2["blue"])


# ============================================================== electrolytic capacitor foil
def build_deep_foil():
    M, X = L.M, extra_mats()
    W, D = 0.03, 0.016
    an = L.part("anode", "Lámina de ánodo grabada", (0, 0, 0.003), (0, 0, 0))
    L.box_minmax(an, "anode", (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.006), M["alu"])
    rnd = random.Random(6)
    pits = [(rnd.uniform(0.0004, 0.0007), rnd.uniform(0.002, 0.0045), (rnd.uniform(-0.014, 0.014), rnd.uniform(-0.0075, 0.0075), 0.006), "Z")
            for _ in range(70)]
    # the tunnel mouths, drawn on the surface (a boolean with 70 overlapping cylinders is not reliable)
    L.cyls(an, "pit_mouths", [(r, 0.00004, (c[0], c[1], 0.00602), "Z") for r, d, c, _ in pits], X["mold"], segs=10)
    ox = L.part("oxide", "Óxido de aluminio (el aislante)", (0, 0, 0.0062), (0, 0, 0.01))
    L.box_minmax(ox, "oxide", (-W / 2, -D / 2, 0.006), (W / 2, D / 2, 0.0064), X["insul"])
    L.cyls(ox, "oxide_pits", [(r * 1.05, d, (c[0], c[1], 0.006 - d / 2), "Z") for r, d, c, _ in pits], X["insul"], segs=10)
    pa = L.part("paper", "Papel con electrolito", (0, 0, 0.008), (0, 0, 0.02))
    L.box_minmax(pa, "paper", (-W / 2, -D / 2, 0.0066), (W / 2, D / 2, 0.0094), X["fr4"])
    L.cyls(pa, "fibres", [(0.0003, W, (0, -0.007 + k * 0.0012, 0.0096), "X") for k in range(12)], X["insul"], segs=8)
    ca = L.part("cathode", "Lámina de cátodo", (0, 0, 0.0105), (0, 0, 0.03))
    L.box_minmax(ca, "cathode", (-W / 2, -D / 2, 0.0098), (W / 2, D / 2, 0.0112), M["alu_dark"])


# ============================================================== PN diode
def build_deep_diode():
    M, X, X2 = L.M, extra_mats(), more_mats()
    W, D = 0.026, 0.016
    cat = L.part("cathode", "Contacto de cátodo", (0, 0, 0.0005), (0, 0, -0.012))
    L.box_minmax(cat, "cathode", (-W / 2, -D / 2, 0), (W / 2, D / 2, 0.001), M["alu"])
    n = L.part("n_layer", "Silicio tipo N", (0, 0, 0.004), (0, 0, 0))
    L.box_minmax(n, "n", (-W / 2, -D / 2, 0.001), (W / 2, D / 2, 0.007), X["logic"])
    spheres(n, "electrons", [(0.0004, (-0.011 + i * 0.0022, -0.006 + j * 0.003, 0.004)) for i in range(11) for j in range(5)],
            X2["blue"], segs=8, rings=5)
    dep = L.part("depletion", "Zona de unión", (0, 0, 0.0075), (0, 0, 0.007))
    L.box_minmax(dep, "depletion", (-W / 2, -D / 2, 0.007), (W / 2, D / 2, 0.008), M["led_soft"])
    p = L.part("p_layer", "Silicio tipo P", (0, 0, 0.0095), (0, 0, 0.014))
    L.box_minmax(p, "p", (-W / 2, -D / 2, 0.008), (W / 2, D / 2, 0.011), M["silicon_cache"])
    spheres(p, "holes", [(0.0004, (-0.011 + i * 0.0022, -0.006 + j * 0.003, 0.0095)) for i in range(11) for j in range(5)],
            X2["white"], segs=8, rings=5)
    an = L.part("anode", "Contacto de ánodo", (0, 0, 0.0115), (0, 0, 0.024))
    L.box_minmax(an, "anode", (-W / 2 + 0.002, -D / 2 + 0.002, 0.011), (W / 2 - 0.002, D / 2 - 0.002, 0.012), M["alu"])


# ============================================================== lithium coin cell chemistry
def build_deep_battery():
    M, X, X2 = L.M, extra_mats(), more_mats()
    rnd = random.Random(8)
    ca = L.part("cathode", "Cristal de MnO₂", (0, 0, 0.003), (0, 0, 0))
    lat = [(0.0011, (-0.012 + i * 0.003, -0.006 + j * 0.003, 0.0012 + k * 0.0024)) for i in range(9) for j in range(5) for k in range(2)]
    spheres(ca, "mn", lat, X2["mno2"], segs=12, rings=8)
    spheres(ca, "lithium_in", [(0.0006, (p[0] + 0.0015, p[1] + 0.0015, p[2] + 0.0012)) for _, p in lat[::5]], X2["lithium"], segs=8, rings=5)
    se = L.part("separator", "Separador poroso", (0, 0, 0.0075), (0, 0, 0.01))
    L.box_minmax(se, "separator", (-0.014, -0.008, 0.0062), (0.014, 0.008, 0.0088), X["insul"])
    io = L.part("ions", "Iones de litio (Li⁺)", (0, 0, 0.0075), (0, 0, 0.02))
    spheres(io, "ions", [(0.0006, (rnd.uniform(-0.012, 0.012), rnd.uniform(-0.007, 0.007), rnd.uniform(0.009, 0.0125)))
                         for _ in range(22)], X2["lithium"], segs=10, rings=6)
    an = L.part("anode", "Litio metálico", (0, 0, 0.0145), (0, 0, 0.032))
    L.box_minmax(an, "lithium", (-0.014, -0.008, 0.0128), (0.014, 0.008, 0.0165), X2["lithium"])
    el = L.part("electrons", "Electrones (por fuera)", (0, 0, 0.02), (0, 0, 0.04))
    arrow(el, "e_path", (0.015, 0, 0.02), (1, 0, 0), 0.006, 0.0004, X2["blue"])


# ============================================================== laminated core vs eddy currents
def build_deep_lamination():
    M, X2 = L.M, more_mats()
    sh = L.part("sheets", "Chapas de acero al silicio", (0, 0, 0.006), (0, 0, 0))
    co = L.part("coating", "Barniz aislante", (0, 0, 0.006), (0, 0, 0.022))
    ed = L.part("eddies", "Corrientes parásitas", (0, 0, 0.006), (0, 0, 0.04))
    for k in range(6):
        z = 0.0005 + k * 0.0021
        L.box_minmax(sh, "sheet", (-0.015, -0.009, z), (0.015, 0.009, z + 0.0016), M["steel"])
        L.box_minmax(co, "coat", (-0.015, -0.009, z + 0.0016), (0.015, 0.009, z + 0.0021), X2["coat"])
        ob = L.torus(ed, "eddy", 0.006, 0.00025, (0, 0, z + 0.0008), M["led"], su=40, sv=6)
        ob.scale = (1.8, 1.0, 0.12)


DEEP2_BUILDERS = dict(
    deep_sram=build_deep_sram, deep_wiring=build_deep_wiring, deep_bump=build_deep_bump, deep_mlcc=build_deep_mlcc,
    deep_wirebond=build_deep_wirebond, deep_ball=build_deep_ball, deep_plating=build_deep_plating,
    deep_domains=build_deep_domains, deep_trench=build_deep_trench, deep_floating=build_deep_floating,
    deep_led=build_deep_led, deep_foil=build_deep_foil, deep_diode=build_deep_diode, deep_battery=build_deep_battery,
    deep_lamination=build_deep_lamination,
)
