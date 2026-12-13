"""
GEARS — third level: the inside of a component's part (e.g. PC > CPU > substrate).

Same conventions as build_components.py (Z up, PART_<id> empties with explode vectors).
Each model keeps roughly the size and proportions of the part it opens from, so the web
can morph the part into it. Exports web/public/models/sub_<component>_<part>.glb.

Run all:   blender -b --factory-startup --python blender/build_subcomponents.py
Run some:  blender -b --factory-startup --python blender/build_subcomponents.py -- cpu_substrate ram_chip
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gears_lib as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "web", "public", "models")
PI = math.pi


from sub_generators import *  # extra_mats, more_mats, sweep, gen_* generators



# ============================================================== CPU > substrate (37.5 mm, layers)
def build_cpu_substrate():
    M, X = L.M, extra_mats()
    S = 0.0375
    rnd = random.Random(3)
    dies = ((-0.0072, 0.0062, 0.0105, 0.0072), (-0.0072, -0.0062, 0.0105, 0.0072), (0.0068, 0, 0.0115, 0.0165))

    lga = L.part("lga", "Contactos LGA y máscara inferior", (0, 0, -0.0001), (0, 0, -0.03))
    L.box(lga, "mask_bottom", (S, S, 0.00008), (0, 0, -0.00004), X["mask"])
    n, grid = 34, []
    pitch = S / (n + 1)
    for i in range(n):
        for j in range(n):
            x, y = -S / 2 + pitch * (i + 1), -S / 2 + pitch * (j + 1)
            if abs(x) < 0.006 and abs(y) < 0.006:
                continue
            grid.append(((pitch * 0.6, pitch * 0.6, 0.00006), (x, y, -0.00011)))
    L.boxes(lga, "pads", grid, M["gold"])
    L.boxes(lga, "lsc", [((0.001, 0.0005, 0.0003), (x * 0.0016, y * 0.0022, -0.00023))
                         for x in range(-3, 4) for y in (-1, 1)], M["smd"])

    bot = L.part("buildup_bottom", "Capas inferiores", (0, 0, 0.0001), (0, 0, -0.018))
    L.box(bot, "abf_bottom", (S, S, 0.00012), (0, 0, 0.00006), X["abf"])
    tr = []
    for _ in range(160):
        x, y = rnd.uniform(-0.017, 0.017), rnd.uniform(-0.017, 0.017)
        ln = rnd.uniform(0.003, 0.012)
        tr.append(((ln, 0.00025, 0.00002), (x, y, 0.00013)) if rnd.random() < 0.5
                  else ((0.00025, ln, 0.00002), (x, y, 0.00013)))
    L.boxes(bot, "traces_bottom", tr, M["copper"])

    core = L.part("core", "Núcleo de fibra de vidrio", (0, 0, 0.0005), (0, 0, 0))
    L.box(core, "core", (S, S, 0.0007), (0, 0, 0.00049), X["fr4"])
    vias = []
    for i in range(18):
        for j in range(18):
            x, y = -0.0165 + i * 0.00194, -0.0165 + j * 0.00194
            vias.append((0.00028, 0.00078, (x, y, 0.00049), "Z"))
    L.cyls(core, "pth", vias, M["copper"], segs=10)

    plane = L.part("plane", "Planos de alimentación y tierra", (0, 0, 0.0009), (0, 0, 0.012))
    L.box(plane, "abf_plane", (S, S, 0.0001), (0, 0, 0.0009), X["abf"])
    zones = ((-0.0185, 0.0005, -0.0005, 0.0185), (0.0005, 0.0005, 0.0185, 0.0185),
             (-0.0185, -0.0185, -0.0005, -0.0005), (0.0005, -0.0185, 0.0185, -0.0005))
    L.boxes(plane, "copper_plane", [((x1 - x0, y1 - y0, 0.00003), ((x0 + x1) / 2, (y0 + y1) / 2, 0.000965))
                                    for x0, y0, x1, y1 in zones], M["copper"])

    sig = L.part("signals", "Capas de señales (fan-out)", (0, 0, 0.00105), (0, 0, 0.024))
    L.box(sig, "abf_signal", (S, S, 0.0001), (0, 0, 0.00103), X["abf"])
    fan = []
    for (cx, cy, w, h) in dies:
        for k in range(40):
            a = rnd.uniform(0, 2 * PI)
            r0 = 0.4 * min(w, h)
            x0, y0 = cx + math.cos(a) * r0, cy + math.sin(a) * r0
            r1 = rnd.uniform(0.008, 0.016)
            x1 = max(-0.0175, min(0.0175, x0 + math.cos(a) * r1))
            y1 = max(-0.0175, min(0.0175, y0 + math.sin(a) * r1))
            ln = math.hypot(x1 - x0, y1 - y0)
            fan.append(((ln, 0.00012, 0.00002), ((x0 + x1) / 2, (y0 + y1) / 2, 0.00109), a))
    L.boxes(sig, "fanout", fan, M["copper"])
    # the die-to-die links: short, dense buses between each CCD and the I/O die
    bus = [((0.0055, 0.00008, 0.00002), (-0.0005, y + dy, 0.00109)) for y in (0.0062, -0.0062)
           for dy in [i * 0.00025 - 0.0018 for i in range(15)]]
    L.boxes(sig, "d2d_bus", bus, M["gold"])

    top = L.part("top", "Máscara y bumps C4", (0, 0, 0.0012), (0, 0, 0.036))
    L.box(top, "mask_top", (S, S, 0.00008), (0, 0, 0.00118), X["mask"])
    bumps = []
    for (cx, cy, w, h) in dies:
        p = 0.0006
        nx, ny = int(w / p) - 1, int(h / p) - 1
        for i in range(nx):
            for j in range(ny):
                bumps.append((0.0002, 0.00012, (cx - w / 2 + p * (i + 1), cy - h / 2 + p * (j + 1), 0.00128), "Z"))
    L.cyls(top, "c4", bumps, X["solder"], segs=8)
    for (cx, cy, w, h) in dies:  # outline of where each chiplet lands
        for (sx, sy, x, y) in ((w, 0.00015, cx, cy + h / 2), (w, 0.00015, cx, cy - h / 2),
                               (0.00015, h, cx + w / 2, cy), (0.00015, h, cx - w / 2, cy)):
            L.box(top, "outline", (sx, sy, 0.00002), (x, y, 0.00123), M["gold"])

    caps = L.part("caps", "Condensadores de desacoplo", (0, 0, 0.0014), (0, 0, 0.048))
    smd = []
    for k in range(10):
        t = -0.015 + k * 0.0033
        for (x, y, rz) in ((t, 0.0172, 0), (t, -0.0172, 0), (0.0172, t, PI / 2), (-0.0172, t, PI / 2)):
            smd.append(((0.001, 0.0005, 0.0004), (x, y, 0.0014), rz))
    L.boxes(caps, "smd", smd, M["smd"])
    L.boxes(caps, "smd_ends", [((0.00018, 0.00052, 0.00042), (x + c * 0.00042 * (1 if rz == 0 else 0),
                                                              y + c * 0.00042 * (0 if rz == 0 else 1), 0.0014), rz)
                               for (s, (x, y, _), rz) in smd for c in (-1, 1)], X["solder"])


# ============================================================== CPU > chiplet (one CCD, 10.5 x 7.2 mm)
def build_cpu_dies():
    M, X = L.M, extra_mats()
    W, H = 0.0105, 0.0072
    rnd = random.Random(11)
    si = L.part("silicon", "Oblea de silicio", (0, 0, 0.00025), (0, 0, -0.01))
    L.box(si, "silicon", (W, H, 0.0005), (0, 0, 0.00025), M["silicon"])

    # floorplan: 4 cores per row, L3 in the middle
    cw, ch = 0.0024, 0.0027
    cores = L.part("cores", "Los 8 núcleos", (0, 0, 0.00052), (0, 0, 0.004))
    for r, y in enumerate((0.0019, -0.0019)):
        for c in range(4):
            x = -0.0039 + c * 0.0026
            L.box(cores, f"core{r}{c}", (cw, ch, 0.00004), (x, y, 0.00052), M["silicon_core"])
            s = 1 if y > 0 else -1
            blocks = [((cw * 0.42, ch * 0.32, 0.00002), (x - cw * 0.24, y + s * ch * 0.28, 0.000545)),  # front-end
                      ((cw * 0.42, ch * 0.32, 0.00002), (x + cw * 0.24, y + s * ch * 0.28, 0.000545)),  # ALUs
                      ((cw * 0.9, ch * 0.22, 0.00002), (x, y + s * ch * 0.0, 0.000545))]               # FPU
            L.boxes(cores, f"core{r}{c}_units", blocks, X["logic"])
            L.box(cores, f"core{r}{c}_l2", (cw * 0.9, ch * 0.2, 0.00002), (x, y - s * ch * 0.33, 0.000545),
                  M["silicon_cache"])
    l3 = L.part("l3", "Caché L3 (32 MB)", (0, 0, 0.00052), (0, 0, 0.007))
    L.box(l3, "l3", (0.0102, 0.0011, 0.00004), (0, 0, 0.00052), M["silicon_cache"])
    L.boxes(l3, "l3_banks", [((0.00058, 0.00042, 0.00002), (-0.0048 + i * 0.00064, j * 0.00025, 0.000545))
                             for i in range(16) for j in (-1, 1)], X["logic"])
    L.boxes(l3, "edge_io", [((0.0002, H * 0.9, 0.00004), (s * 0.0051, 0, 0.00052)) for s in (-1, 1)], M["gold"])

    def lines(part, name, z, along_x, n, width, mat, rnd_len=False):
        out = []
        for i in range(n):
            t = -0.5 + (i + 0.5) / n
            if along_x:
                ln = W * (rnd.uniform(0.2, 0.6) if rnd_len else 0.96)
                x = rnd.uniform(-W / 2 + ln / 2, W / 2 - ln / 2) if rnd_len else 0
                out.append(((ln, width, 0.00002), (x, t * H * 0.96, z)))
            else:
                ln = H * (rnd.uniform(0.2, 0.6) if rnd_len else 0.96)
                y = rnd.uniform(-H / 2 + ln / 2, H / 2 - ln / 2) if rnd_len else 0
                out.append(((width, ln, 0.00002), (t * W * 0.96, y, z)))
        L.boxes(part, name, out, mat)

    m1 = L.part("metal_low", "Metal 1–4: cableado fino", (0, 0, 0.0006), (0, 0, 0.011))
    L.box(m1, "ild_low", (W, H, 0.00003), (0, 0, 0.000585), X["abf"])
    lines(m1, "m1", 0.00061, True, 120, 0.000018, M["copper"], rnd_len=True)
    lines(m1, "m2", 0.00063, False, 150, 0.000018, M["copper"], rnd_len=True)
    m2 = L.part("metal_mid", "Metal 5–10: rutas largas", (0, 0, 0.00067), (0, 0, 0.016))
    L.box(m2, "ild_mid", (W, H, 0.00003), (0, 0, 0.000655), X["abf"])
    lines(m2, "m5", 0.00068, True, 46, 0.00005, M["copper"])
    lines(m2, "m6", 0.0007, False, 60, 0.00005, M["copper"], rnd_len=True)
    m3 = L.part("metal_top", "Metal superior: alimentación", (0, 0, 0.00074), (0, 0, 0.021))
    L.box(m3, "ild_top", (W, H, 0.00003), (0, 0, 0.000725), X["abf"])
    lines(m3, "power_x", 0.00075, True, 14, 0.00022, M["copper"])
    lines(m3, "power_y", 0.00077, False, 20, 0.00022, M["copper"])
    bp = L.part("bumps", "Microbumps", (0, 0, 0.0008), (0, 0, 0.027))
    L.cyls(bp, "bumps", [(0.00009, 0.00008, (-W / 2 + 0.00035 + i * 0.0004, -H / 2 + 0.00035 + j * 0.0004, 0.00083),
                          "Z") for i in range(25) for j in range(17)], X["solder"], segs=8)


# ============================================================== RAM > one DRAM chip (11 x 9 mm FBGA)
def build_ram_chip():
    M, X = L.M, extra_mats()
    W, H = 0.011, 0.009
    balls = L.part("balls", "Bolas de soldadura (BGA)", (0, 0, -0.0002), (0, 0, -0.012))
    L.cyls(balls, "balls", [(0.00022, 0.0003, (x * 0.0008 + s * 0.0028, -0.0048 + j * 0.0008, -0.00015), "Z")
                            for s in (-1, 1) for x in (-1, 0, 1) for j in range(13)], X["solder"], segs=12)
    sub = L.part("substrate", "Sustrato del encapsulado", (0, 0, 0.00015), (0, 0, -0.005))
    L.box(sub, "substrate", (W, H, 0.0003), (0, 0, 0.00015), X["mask"])
    L.boxes(sub, "fingers", [((0.00025, 0.0005, 0.00002), (s * 0.0049, -0.0036 + i * 0.0006, 0.00031))
                             for s in (-1, 1) for i in range(13)], M["gold"])
    die = L.part("die", "Chip de silicio", (0, 0, 0.0004), (0, 0, 0.008))
    L.box(die, "die", (0.0085, 0.0075, 0.00018), (0, 0, 0.00039), M["silicon"])
    L.box(die, "periphery", (0.0083, 0.0008, 0.00002), (0, 0, 0.00049), X["logic"])
    L.boxes(die, "pads", [((0.00016, 0.00016, 0.00002), (s * 0.004, -0.0036 + i * 0.0006, 0.00049))
                          for s in (-1, 1) for i in range(13)], M["gold"])
    banks = L.part("banks", "32 bancos de memoria", (0, 0, 0.0005), (0, 0, 0.014))
    tiles, lines = [], []
    for gx in range(8):
        for y in (-0.0029, -0.0012, 0.0012, 0.0029):
            x = -0.003325 + gx * 0.00095
            tiles.append(((0.0009, 0.0015, 0.00002), (x, y, 0.0005)))
            lines += [((0.00086, 0.00002, 0.00001), (x, y - 0.0006 + k * 0.0002, 0.000515)) for k in range(7)]
    L.boxes(banks, "banks", tiles, M["silicon_cache"])
    L.boxes(banks, "bitlines", lines, X["logic"])
    wires = L.part("wires", "Hilos de oro", (0, 0, 0.0006), (0, 0, 0.02))
    for s in (-1, 1):
        for i in range(13):
            y = -0.0036 + i * 0.0006
            pts = [(s * 0.004, y, 0.0005), (s * 0.0044, y, 0.00078), (s * 0.0048, y, 0.0006), (s * 0.0049, y, 0.00032)]
            L.pipe(wires, f"wire", pts, 0.000025, M["gold"])
    mold = L.part("mold", "Encapsulado de resina", (0, 0, 0.0008), (0, 0, 0.03))
    L.box_minmax(mold, "mold", (-W / 2, -H / 2, 0.0003), (W / 2, H / 2, 0.0012), X["mold"], 0.00015)
    L.text(mold, "mold_txt", "GEARS\nD5-16G", 0.0012, (0, 0, 0.0012), (0, 0, 0), M["label"], 0.00002)


# ============================================================== SSD > NAND package (16.5 x 13 mm, 8 stacked dies)
def build_ssd_nand():
    M, X = L.M, extra_mats()
    W, H = 0.0165, 0.013
    balls = L.part("balls", "Bolas de soldadura (BGA)", (0, 0, -0.0002), (0, 0, -0.012))
    L.cyls(balls, "balls", [(0.0003, 0.0003, (-0.006 + i * 0.001, -0.0045 + j * 0.001, -0.00015), "Z")
                            for i in range(13) for j in range(10)], X["solder"], segs=12)
    sub = L.part("substrate", "Sustrato del encapsulado", (0, 0, 0.00015), (0, 0, -0.005))
    L.box(sub, "substrate", (W, H, 0.0003), (0, 0, 0.00015), X["mask"])
    L.boxes(sub, "fingers", [((0.0005, 0.0003, 0.00002), (-0.0072, -0.0048 + i * 0.0006, 0.00031)) for i in range(17)],
            M["gold"])
    dies = L.part("dies", "8 chips apilados", (0, 0, 0.0006), (0, 0, 0.008))
    wires = L.part("wires", "Hilos de oro", (0, 0, 0.0007), (0, 0, 0.022))
    for k in range(8):
        z = 0.00033 + k * 0.00009
        x0 = -0.0058 + k * 0.0004  # staircase: every die leaves its pad row exposed
        L.box_minmax(dies, f"nand_die{k}", (x0, -0.0055, z), (x0 + 0.011, 0.0055, z + 0.00006), M["silicon"])
        L.box_minmax(dies, f"daf{k}", (x0, -0.0055, z + 0.00006), (x0 + 0.011, 0.0055, z + 0.00009), X["insul"])
        # plane blocks (4 per die) and the pad row
        L.boxes(dies, f"pads{k}", [((0.00015, 0.00015, 0.00001), (x0 + 0.00015, -0.0048 + i * 0.0006, z + 0.000065))
                                   for i in range(17)], M["gold"])
        for i in range(0, 17, 2):
            y = -0.0048 + i * 0.0006
            pts = [(x0 + 0.00015, y, z + 0.00007), (x0 - 0.0002 - k * 0.00012, y, z + 0.00028),
                   (-0.0072, y, 0.00045), (-0.0072, y, 0.00032)]
            L.pipe(wires, "wire", pts, 0.000022, M["gold"])
    mold = L.part("mold", "Encapsulado de resina", (0, 0, 0.0009), (0, 0, 0.036))
    L.box_minmax(mold, "mold", (-W / 2, -H / 2, 0.0003), (W / 2, H / 2, 0.0014), X["mold"], 0.0002)
    L.text(mold, "mold_txt", "GEARS  1Tb\n3D TLC", 0.0014, (0, 0, 0.0014), (0, 0, 0), M["label"], 0.00002)
    # a cut-away of the cell array on the top die: word-line floors pierced by vertical channels (not to scale)
    arr = L.part("array", "Pisos de celdas 3D", (0.0045, 0, 0.0012), (0.0, 0, 0.05))
    for f in range(10):
        z = 0.00106 + f * 0.00002
        L.box_minmax(arr, "wordline", (0.0012, -0.0045, z), (0.0078, 0.0045, z + 0.00001),
                     M["copper"] if f % 2 == 0 else X["insul"])
    L.cyls(arr, "channels", [(0.00011, 0.00024, (0.0016 + i * 0.0005, -0.0041 + j * 0.0005, 0.00116), "Z")
                             for i in range(13) for j in range(17)], M["silicon_core"], segs=10)


# ============================================================== PSU > transformer (34 x 26 x 31 mm)
def build_psu_transformer():
    M, X = L.M, extra_mats()
    def e_core(part, name, z0, z1, up):
        # back plate + two outer legs + round centre leg; legs point towards the gap at z=0.0155
        zb0, zb1 = (z0, z0 + 0.005) if up else (z1 - 0.005, z1)
        L.box_minmax(part, name + "_plate", (-0.016, -0.011, zb0), (0.016, 0.011, zb1), M["ferrite"], 0.0005)
        lz0, lz1 = (zb1, z1) if up else (z0, zb0)
        for s in (-1, 1):
            x0, x1 = sorted((s * 0.0115, s * 0.016))
            L.box_minmax(part, name + "_leg", (x0, -0.011, lz0), (x1, 0.011, lz1), M["ferrite"], 0.0004)
        L.cyl(part, name + "_centre", 0.0048, lz1 - lz0, (0, 0, (lz0 + lz1) / 2), M["ferrite"], segs=32)

    cb = L.part("core_bottom", "Núcleo de ferrita (abajo)", (0, 0, 0.007), (0, 0, -0.03))
    e_core(cb, "core_bottom", 0.0, 0.0155, True)
    ct = L.part("core_top", "Núcleo de ferrita (arriba)", (0, 0, 0.024), (0, 0, 0.12))
    e_core(ct, "core_top", 0.0155, 0.031, False)

    bob = L.part("bobbin", "Carrete", (0, 0, 0.0155), (0, 0, 0.03))
    L.ring(bob, "bobbin_tube", 0.0050, 0.0056, 0.020, (0, 0, 0.0155), M["plastic"], segs=40)
    for z in (0.0057, 0.0253):
        L.ring(bob, "bobbin_flange", 0.0050, 0.0113, 0.0008, (0, 0, z), M["plastic"], segs=40)
    L.box_minmax(bob, "pin_rail", (-0.009, -0.0135, 0.0045), (0.009, -0.0112, 0.0065), M["plastic"])
    L.boxes(bob, "pins", [((0.0006, 0.0006, 0.006), (-0.0075 + i * 0.0025, -0.0125, 0.0018)) for i in range(7)],
            X["solder"])

    pri = L.part("primary", "Devanado primario", (0, 0, 0.0155), (0, 0, 0.05))
    for layer in range(3):
        R = 0.0062 + layer * 0.0007
        for t in range(26):
            L.torus(pri, "turn", R, 0.00034, (0, 0, 0.0066 + t * 0.00072), X["enamel"], su=36, sv=6)
    ins = L.part("insulation", "Aislamiento", (0, 0, 0.0155), (0, 0, 0.065))
    L.ring(ins, "insulation", 0.0081, 0.0085, 0.0186, (0, 0, 0.0155), X["insul"], segs=48)
    sec = L.part("secondary", "Devanado secundario", (0, 0, 0.0155), (0, 0, 0.08))
    for k in range(4):
        L.ring(sec, "foil", 0.0086 + k * 0.0005, 0.0089 + k * 0.0005, 0.018, (0, 0, 0.0155), M["copper"], segs=48)
    L.box_minmax(sec, "foil_lead", (0.009, 0.0095, 0.008), (0.0115, 0.0145, 0.024), M["copper"])
    tape = L.part("tape", "Cinta aislante", (0, 0, 0.0155), (0, 0, 0.1))
    L.ring(tape, "tape", 0.0107, 0.0111, 0.0188, (0, 0, 0.0155), M["tape"], segs=48)


# ============================================================== Cooler > one heat pipe, cut open
def build_cooler_heatpipe():
    M, X = L.M, extra_mats()
    pts = L.u_path(0.034, 0.0, 0.0065, 0.158, 0.006, n=10)
    R = 0.003
    # front = -Y (the camera side); "a" sweeps around the tube, a=0 → +Y, a=PI → -Y
    back = L.part("shell_back", "Pared de cobre (detrás)", (0, 0.001, 0.08), (0, 0.012, 0))
    sweep(back, "shell_back", pts, R - 0.0003, R, -PI / 2, PI / 2, M["copper"])
    wb = L.part("wick_back", "Mecha sinterizada (detrás)", (0, 0.0008, 0.08), (0, 0.004, 0))
    sweep(wb, "wick_back", pts, R - 0.0009, R - 0.0003, -PI / 2, PI / 2, X["wick"])
    vap = L.part("vapor", "Canal de vapor", (0, 0, 0.08), (0, -0.004, 0))
    sweep(vap, "vapor", pts, 0.0, R - 0.0011, 0, 2 * PI, X["vapor"], segs=16)
    # arrows on the vapour: up the legs (hot → cold)
    for s in (-1, 1):
        for z in (0.04, 0.08, 0.12):
            L.cyl(vap, "arrow", 0.0016, 0.004, (s * 0.034, -0.0019, z), M["nickel"], segs=3, r2=0.0)
    wf = L.part("wick_front", "Mecha sinterizada (delante)", (0, -0.0008, 0.08), (0, -0.018, 0))
    sweep(wf, "wick_front", pts, R - 0.0009, R - 0.0003, PI / 2, 3 * PI / 2, X["wick"])
    front = L.part("shell_front", "Pared de cobre (delante)", (0, -0.001, 0.08), (0, -0.034, 0))
    sweep(front, "shell_front", pts, R - 0.0003, R, PI / 2, 3 * PI / 2, M["copper"])


from sub_builders import NEW_BUILDERS  # noqa: E402
from deep_builders import DEEP_BUILDERS  # noqa: E402  (fourth level)
from deep_builders2 import DEEP2_BUILDERS  # noqa: E402  (fourth level, shared deep_<name>.glb)
from deep_builders3 import DEEP3_BUILDERS  # noqa: E402  (circuit boards, logic gates, the crystal)

BUILDERS = dict(cpu_substrate=build_cpu_substrate, cpu_dies=build_cpu_dies, ram_chip=build_ram_chip,
                ssd_nand=build_ssd_nand, psu_transformer=build_psu_transformer,
                cooler_heatpipe=build_cooler_heatpipe, **NEW_BUILDERS, **DEEP_BUILDERS, **DEEP2_BUILDERS, **DEEP3_BUILDERS)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name, fn in BUILDERS.items():
        if argv and name not in argv:
            continue
        L.reset()
        fn()
        L.export_glb(os.path.join(OUT, f"{name}.glb" if name.startswith("deep_") else f"sub_{name}.glb"))
