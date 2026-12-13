"""
GEARS — detailed, original component models for the drill-down views.

Each builder makes one component around the origin (Z up, bottom at z≈0) out of
PART_<id> pieces with explode vectors, and exports web/public/models/comp_<name>.glb.

Run all:   blender -b --factory-startup --python blender/build_components.py
Run some:  blender -b --factory-startup --python blender/build_components.py -- cpu gpu
"""
import bpy, math, os, sys, random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gears_lib as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "web", "public", "models")
PI = math.pi

def each_box(parent, prefix, specs, material, start=0):
    """One mesh per box (<prefix><k>): the web can open the exact one that was clicked."""
    for k, s in enumerate(specs):
        L.box(parent, f"{prefix}{start + k}", s[0], s[1], material, rot=(0, 0, s[2] if len(s) > 2 else 0))

# ============================================================== CPU (37.5 mm LGA)
def build_cpu():
    M = L.M
    S = 0.0375
    sub = L.part("substrate", "Sustrato", (0, 0, 0.0006), (0, 0, 0))
    L.box(sub, "substrate", (S, S, 0.0012), (0, 0, 0.0006), M["substrate"], 0.0003)
    smd = []
    for k in range(10):
        t = -0.015 + k * 0.0033
        for (x, y, rz) in ((t, 0.0172, 0), (t, -0.0172, 0), (0.0172, t, PI / 2), (-0.0172, t, PI / 2)):
            smd.append(((0.001, 0.0005, 0.0004), (x, y, 0.0014), rz))
    L.boxes(sub, "smd", smd, M["smd"])
    L.box(sub, "marker", (0.002, 0.002, 0.0001), (-0.0172, -0.0172, 0.00125), M["gold"])

    pads = L.part("pads", "Contactos LGA", (0, 0, -0.00005), (0, 0, -0.014))
    n, grid = 34, []
    pitch = S / (n + 1)
    for i in range(n):
        for j in range(n):
            x, y = -S / 2 + pitch * (i + 1), -S / 2 + pitch * (j + 1)
            if abs(x) < 0.006 and abs(y) < 0.006:
                continue
            grid.append(((pitch * 0.6, pitch * 0.6, 0.0001), (x, y, -0.00005)))
    L.boxes(pads, "pads", grid, M["gold"])
    L.boxes(pads, "pads_caps", [((0.001, 0.0005, 0.0003), (x * 0.0016, y * 0.0022, -0.00015))
                                for x in range(-3, 4) for y in (-1, 1)], M["smd"])

    dies = L.part("dies", "Chiplets", (0, 0, 0.0016), (0, 0, 0.011))
    for k, y in enumerate((0.0062, -0.0062)):
        L.box(dies, f"ccd{k}", (0.0105, 0.0072, 0.0007), (-0.0072, y, 0.00155), M["silicon"])
        cores = [((0.0021, 0.0026, 0.00004), (-0.0110 + cx * 0.0025, y + s * 0.0019, 0.00192))
                 for cx in range(4) for s in (-1, 1)]
        L.boxes(dies, f"ccd{k}_cores", cores, M["silicon_core"])
        L.box(dies, f"ccd{k}_l3", (0.0098, 0.0010, 0.00004), (-0.0072, y, 0.00192), M["silicon_cache"])
    L.box(dies, "iod", (0.0115, 0.0165, 0.0007), (0.0068, 0, 0.00155), M["silicon"])
    L.boxes(dies, "iod_blocks", [((0.0095, 0.003, 0.00004), (0.0068, -0.0062, 0.00192)),
                                 ((0.0095, 0.003, 0.00004), (0.0068, 0.0062, 0.00192)),
                                 ((0.004, 0.006, 0.00004), (0.0045, 0, 0.00192))], M["silicon_core"])
    L.box(dies, "iod_gpu", (0.004, 0.006, 0.00004), (0.0092, 0, 0.00192), M["silicon_cache"])

    tim = L.part("tim", "Soldadura térmica", (0, 0, 0.002), (0, 0, 0.021))
    for (sx, sy, x, y) in ((0.0105, 0.0072, -0.0072, 0.0062), (0.0105, 0.0072, -0.0072, -0.0062),
                           (0.0115, 0.0165, 0.0068, 0)):
        L.box(tim, "tim", (sx, sy, 0.0002), (x, y, 0.002), M["tim"])

    ihs = L.part("ihs", "Tapa IHS", (0, 0, 0.0035), (0, 0, 0.032))
    lid = L.box_minmax(ihs, "ihs", (-0.016, -0.016, 0.0012), (0.016, 0.016, 0.0046), M["nickel"])
    L.cut(lid, L.box_minmax(None, "c_ihs", (-0.0145, -0.0145, 0.0), (0.0145, 0.0145, 0.0021), None))
    L.bevel_last(lid, 0.0008)
    L.text(ihs, "ihs_text", "GEARS\nG1", 0.0045, (0.002, 0, 0.0046), (0, 0, 0), M["chip"], 0.00008)

# ============================================================== CPU COOLER
def build_cooler():
    M = L.M
    cold = L.part("coldplate", "Base de cobre", (0, 0, 0.0015), (0, 0, -0.045))
    L.box_minmax(cold, "coldplate", (-0.02, -0.02, 0), (0.02, 0.02, 0.003), M["copper"], 0.0006)
    base = L.part("base", "Bloque y anclaje", (0, 0, 0.01), (0, 0, -0.025))
    L.box_minmax(base, "base", (-0.023, -0.024, 0.003), (0.023, 0.024, 0.014), M["alu"], 0.002)
    L.box_minmax(base, "bracket", (-0.048, -0.007, 0.014), (0.048, 0.007, 0.017), M["steel"], 0.001)
    L.cyls(base, "screws", [(0.0028, 0.01, (x, 0, 0.016), "Z") for x in (-0.043, 0.043)], M["nickel"])
    pipes = L.part("heatpipes", "Heatpipes", (0, 0, 0.08), (0, 0, 0))
    for k, (a, y) in enumerate(((0.034, -0.009), (0.021, 0.0), (0.008, 0.009))):
        L.pipe(pipes, f"pipe{k}", L.u_path(a, y, 0.0065, 0.158, 0.006), 0.003, M["copper"])
    fins = L.part("fins", "Aletas de aluminio", (0, 0, 0.098), (0, 0, 0.085))
    L.boxes(fins, "fins", [((0.125, 0.05, 0.0004), (0, 0, 0.04 + i * 0.115 / 45)) for i in range(46)], M["alu"])
    cover = L.part("cover", "Tapa superior", (0, 0, 0.159), (0, 0, 0.15))
    L.box_minmax(cover, "cover", (-0.064, -0.027, 0.1565), (0.064, 0.027, 0.1625), M["shroud"], 0.0015)
    L.box_minmax(cover, "cover_led", (-0.062, -0.0275, 0.158), (0.062, -0.0268, 0.1605), M["led"])
    L.text(cover, "cover_logo", "GEARS", 0.014, (0, 0, 0.1626), (0, 0, 0), M["label"])
    L.fan("fan", "Ventilador 120 mm", (0, -0.0375, 0.0975), (-PI / 2, 0, 0), (0, -0.09, 0))

# ============================================================== RAM (DDR5 DIMM)
def build_ram():
    M = L.M
    pcb = L.part("pcb", "Placa (PCB)", (0, 0, 0.0155), (0, 0, 0))
    board = L.box_minmax(pcb, "pcb", (-0.0665, -0.0005, 0), (0.0665, 0.0005, 0.031), M["pcb_green"])
    L.cut(board, L.box_minmax(None, "c_key", (-0.0125, -0.01, -0.01), (-0.0095, 0.01, 0.004), None))
    for x in (-0.0665, 0.0665):
        L.cut(board, L.cyl(None, "c_side", 0.0015, 0.01, (x, 0, 0.017), None, axis="Y", segs=16))
    pins = L.part("pins", "Contactos (288)", (0, 0, 0.002), (0, 0, 0))
    sp = []
    for side in (-1, 1):
        for i in range(144):
            x = -0.0635 + i * (0.127 / 143)
            if -0.0128 < x < -0.0092:
                continue
            sp.append(((0.00055, 0.0001, 0.003), (x, side * 0.00055, 0.002)))
    L.boxes(pins, "pins", sp, M["gold"])
    chip_x = [s * (0.0085 + k * 0.0145) for s in (-1, 1) for k in range(4)]
    for side, name, lab in ((-1, "chips_front", "Chips DRAM (cara A)"), (1, "chips_back", "Chips DRAM (cara B)")):
        p = L.part(name, lab, (0, side * 0.0011, 0.017), (0, side * 0.009, 0))
        for k, x in enumerate(chip_x):  # one mesh per chip: the web opens the exact chip that was clicked
            L.box(p, f"chip_{'a' if side < 0 else 'b'}{k}", (0.011, 0.0012, 0.009), (x, side * 0.0011, 0.017), M["chip"])
    pm = L.part("pmic", "PMIC y SPD", (0, -0.001, 0.0255), (0, -0.013, 0.004))
    L.box(pm, "pmic", (0.0045, 0.0009, 0.0045), (0, -0.00095, 0.0255), M["chip"])
    L.box(pm, "spd", (0.002, 0.0008, 0.002), (0.0, -0.0009, 0.0292), M["chip"])
    L.boxes(pm, "pmic_ind", [((0.0016, 0.001, 0.0016), (dx, -0.001, 0.0292)) for dx in (-0.0035, 0.0035)], M["choke"])
    for side, name in ((-1, "pad_front"), (1, "pad_back")):
        p = L.part(name, "Almohadilla térmica", (0, side * 0.0022, 0.017), (0, side * 0.021, 0))
        y1, y2 = sorted((side * 0.0017, side * 0.0027))
        L.box_minmax(p, name, (-0.06, y1, 0.012), (0.06, y2, 0.0225), M["thermal_pad"], 0.0003)
    for side, name, lab in ((-1, "spreader_front", "Disipador (cara A)"), (1, "spreader_back", "Disipador (cara B)")):
        p = L.part(name, lab, (0, side * 0.0035, 0.019), (0, side * 0.036, 0))
        y1, y2 = sorted((side * 0.0027, side * 0.0042))
        L.box_minmax(p, name, (-0.0665, y1, 0.004), (0.0665, y2, 0.0335), M["ram_spreader"], 0.0004)
        y3, y4 = sorted((side * 0.0042, side * 0.0044))
        L.box_minmax(p, name + "_accent", (-0.062, y3, 0.0295), (0.062, y4, 0.0305), M["alu"])
        if side < 0:
            L.text(p, "logo", "GEARS  DDR5", 0.0055, (0.028, -0.0044, 0.017), (PI / 2, 0, 0), M["label"], 0.0001)
    lt = L.part("light", "Barra de luz", (0, 0, 0.0355), (0, 0, 0.022))
    L.box_minmax(lt, "light", (-0.065, -0.004, 0.0335), (0.065, 0.004, 0.0375), M["led_soft"], 0.0008)

# ============================================================== GPU (flat, fans up)
def build_gpu():
    M = L.M
    bp = L.part("backplate", "Backplate", (0, 0, -0.003), (0, 0, -0.07))
    plate = L.box_minmax(bp, "backplate", (-0.152, -0.056, -0.0045), (0.142, 0.056, -0.0015), M["backplate"])
    L.cut(plate, L.box_minmax(None, "c_bp", (0.015, -0.018, -0.01), (0.065, 0.018, 0.0), None))
    L.bevel_last(plate, 0.001)
    L.text(bp, "bp_logo", "GEARS", 0.02, (-0.08, 0, -0.0046), (PI, 0, 0), M["label"], 0.0001)

    pcb = L.part("pcb", "Placa de circuito", (0, 0, 0), (0, 0, 0))
    L.box_minmax(pcb, "pcb", (-0.09, -0.052, -0.0008), (0.143, 0.052, 0.0008), M["pcb"])
    L.box_minmax(pcb, "fingers", (0.02, -0.0565, -0.0009), (0.109, -0.052, 0.0009), M["gold"])
    L.box_minmax(pcb, "power_conn", (-0.075, 0.042, 0.0008), (-0.055, 0.052, 0.0105), M["plastic"], 0.0006)
    L.boxes(pcb, "smd", [((0.002, 0.001, 0.0006), (0.02 + 0.004 * i, -0.045, 0.0011)) for i in range(20)], M["smd"])

    chip = L.part("gpu_chip", "Chip gráfico (GPU)", (0.04, 0, 0.0016), (0, 0, 0.032))
    L.box(chip, "gpu_substrate", (0.042, 0.042, 0.0012), (0.04, 0, 0.0014), M["substrate"], 0.0004)
    L.box(chip, "gpu_die", (0.022, 0.018, 0.0008), (0.04, 0, 0.0024), M["silicon"])
    L.boxes(chip, "gpu_cus", [((0.0024, 0.0034, 0.00004), (0.031 + i * 0.0029, j * 0.0042, 0.00282))
                               for i in range(7) for j in (-1.5, -0.5, 0.5, 1.5)], M["silicon_core"])
    L.boxes(chip, "gpu_caps", [((0.0012, 0.0006, 0.0004), (0.04 + x * 0.003, y * 0.019, 0.0022))
                                for x in range(-5, 6) for y in (-1, 1)], M["smd"])

    vram = L.part("vram", "Memoria GDDR", (0.04, 0, 0.0014), (0, 0, 0.022))
    spec = [((0.014, 0.012, 0.0012), (x, s * 0.035, 0.0014)) for x in (0.02, 0.04, 0.06) for s in (-1, 1)]
    spec += [((0.012, 0.014, 0.0012), (0.006, s * 0.012, 0.0014)) for s in (-1, 1)]
    each_box(vram, "vram", spec, M["chip"])

    vrm = L.part("vrm", "VRM (fases de alimentación)", (-0.052, 0, 0.003), (0, 0, 0.014))
    each_box(vrm, "choke", [((0.008, 0.008, 0.005), (-0.08 + i * 0.014, s * 0.02, 0.0033))
                            for i in range(5) for s in (-1, 1)], M["choke"])
    L.boxes(vrm, "mosfets", [((0.005, 0.005, 0.0009), (-0.08 + i * 0.014, s * 0.032, 0.00125))
                              for i in range(5) for s in (-1, 1)], M["chip"])
    L.cyls(vrm, "caps", [(0.0028, 0.006, (-0.088 + i * 0.008, 0.04, 0.0038), "Z") for i in range(4)], M["alu"])

    hs = L.part("heatsink", "Disipador", (0, 0, 0.02), (0, 0, 0.06))
    L.box_minmax(hs, "hs_base", (0.025, -0.025, 0.003), (0.055, 0.025, 0.0062), M["copper"], 0.0006)
    L.box_minmax(hs, "hs_frame", (-0.145, -0.05, 0.0062), (0.138, 0.05, 0.008), M["alu_dark"], 0.0008)
    L.cyls(hs, "hs_pipes", [(0.003, 0.275, (-0.0035, y, 0.0105), "X") for y in (-0.03, -0.015, 0, 0.015, 0.03)],
           M["copper"], segs=16)
    L.boxes(hs, "hs_fins", [((0.0005, 0.1, 0.03), (-0.145 + i * (0.283 / 89), 0, 0.023)) for i in range(90)], M["alu"])

    sh = L.part("shroud", "Carcasa", (0, 0, 0.042), (0, 0, 0.11))
    top = L.box_minmax(sh, "shroud_top", (-0.152, -0.056, 0.038), (0.142, 0.056, 0.046), M["shroud"])
    fan_x = (-0.105, -0.005, 0.095)
    for i, x in enumerate(fan_x):
        L.cut(top, L.cyl(None, f"c_fan{i}", 0.045, 0.03, (x, 0, 0.042), None, segs=64))
    L.bevel_last(top, 0.003)
    for s in (-1, 1):
        y1, y2 = sorted((s * 0.052, s * 0.056))
        L.box_minmax(sh, "skirt", (-0.152, y1, 0.008), (0.142, y2, 0.038), M["shroud"])
    L.box_minmax(sh, "shroud_led", (-0.12, 0.056, 0.02), (0.1, 0.0564, 0.024), M["led"])
    L.text(sh, "shroud_logo", "GEARS  RX", 0.012, (-0.01, 0.0565, 0.031), (PI / 2, 0, PI), M["label"])

    fans = L.part("fans", "Ventiladores", (0, 0, 0.042), (0, 0, 0.15))
    for i, x in enumerate(fan_x):
        fr = L.fan(f"gfan{i}", "Ventilador", (x, 0, 0.042), (PI, 0, 0), (0, 0, 0), size=0.088, depth=0.008,
                   led=False, top=False)
        fr.parent = fans
        fr.location = fr.location - fans.location
        L.strip_frame(fr)

    br = L.part("bracket", "Soporte y salidas de vídeo", (0.147, 0, 0.02), (0.07, 0, 0))
    plate = L.box_minmax(br, "bracket", (0.1465, -0.06, -0.006), (0.148, 0.058, 0.048), M["nickel"])
    ports_y = (-0.035, -0.015, 0.005, 0.025)
    for i, y in enumerate(ports_y):
        L.cut(plate, L.box_minmax(None, f"c_port{i}", (0.14, y - 0.0075, 0.0015), (0.155, y + 0.0075, 0.0085), None))
    for i in range(8):
        y = -0.045 + i * 0.0125
        L.cut(plate, L.box_minmax(None, f"c_vent{i}", (0.14, y - 0.0018, 0.016), (0.155, y + 0.0018, 0.043), None))
    each_box(br, "port", [((0.012, 0.014, 0.0065), (0.141, y, 0.005)) for y in ports_y], M["plastic"])

# ============================================================== SSD (M.2 2280)
def build_ssd():
    M = L.M
    pcb = L.part("pcb", "Placa (PCB)", (0, 0, 0.0004), (0, 0, 0))
    board = L.box_minmax(pcb, "pcb", (-0.04, -0.011, 0), (0.04, 0.011, 0.0008), M["pcb_green"])
    L.cut(board, L.box_minmax(None, "c_key", (0.0365, 0.0032, -0.01), (0.045, 0.0052, 0.01), None))
    L.cut(board, L.cyl(None, "c_screw", 0.0018, 0.01, (-0.04, 0, 0), None, segs=24))
    L.boxes(pcb, "smd", [((0.001, 0.0005, 0.0004), (-0.036 + i * 0.0025, -0.0095, 0.001)) for i in range(20)], M["smd"])
    con = L.part("connector", "Conector M.2", (0.038, 0, 0.0004), (0, 0, 0))
    pins = [((0.0035, 0.00032, 0.00005), (0.0382, -0.0105 + i * 0.0005, 0.00082)) for i in range(43)
            if not (0.0032 < -0.0105 + i * 0.0005 < 0.0052)]
    L.boxes(con, "pins", pins, M["gold"])
    ctrl = L.part("controller", "Controlador", (0.023, 0, 0.0014), (0, 0, 0.012))
    L.box_minmax(ctrl, "controller", (0.017, -0.006, 0.0008), (0.029, 0.006, 0.002), M["chip"], 0.0002)
    dram = L.part("dram", "Caché DRAM", (0.01, 0, 0.0013), (0, 0, 0.006))
    L.box_minmax(dram, "dram", (0.006, -0.004, 0.0008), (0.014, 0.004, 0.0018), M["chip"], 0.0002)
    nand = L.part("nand", "Memoria flash NAND", (-0.016, 0, 0.0015), (0, 0, 0.009))
    for x0 in (-0.031, -0.0125):
        L.box_minmax(nand, "nand", (x0, -0.0065, 0.0008), (x0 + 0.0165, 0.0065, 0.0022), M["chip"], 0.0002)
    lab = L.part("label", "Etiqueta", (0, 0, 0.0023), (0, 0, 0.02))
    L.box_minmax(lab, "label", (-0.033, -0.0095, 0.0022), (0.031, 0.0095, 0.0024), M["label"])
    L.text(lab, "label_txt", "GEARS  NVMe 2TB", 0.0028, (-0.001, 0.0035, 0.00245), (0, 0, 0), M["chip"], 0.00003)
    pad = L.part("pad", "Almohadilla térmica", (0, 0, 0.0027), (0, 0, 0.03))
    L.box_minmax(pad, "pad", (-0.034, -0.0105, 0.0024), (0.032, 0.0105, 0.003), M["thermal_pad"], 0.0002)
    hs = L.part("heatsink", "Disipador M.2", (0, 0, 0.0055), (0, 0, 0.045))
    L.box_minmax(hs, "hs", (-0.041, -0.012, 0.003), (0.035, 0.012, 0.0075), M["alu_dark"], 0.0008)
    L.boxes(hs, "hs_fins", [((0.07, 0.0015, 0.003), (-0.003, -0.0105 + i * 0.0026, 0.009)) for i in range(9)],
            M["alu_dark"])
    L.box_minmax(hs, "hs_led", (-0.038, -0.0122, 0.0045), (0.032, -0.012, 0.0055), M["led"])

# ============================================================== PSU (cover off from the top)
def build_psu():
    M = L.M
    hou = L.part("housing", "Carcasa", (0, 0, 0.04), (0, 0, 0))
    L.box_minmax(hou, "bottom", (-0.075, -0.07, 0), (0.075, 0.07, 0.0015), M["psu"])
    for s in (-1, 1):
        x1, x2 = sorted((s * 0.0735, s * 0.075))
        L.box_minmax(hou, "side", (x1, -0.07, 0.0015), (x2, 0.07, 0.084), M["psu"])
    rear = L.box_minmax(hou, "rear", (-0.0735, 0.0685, 0.0015), (0.0735, 0.07, 0.084), M["psu"])
    for i in range(7):
        for j in range(4):
            L.cut(rear, L.cyl(None, "c_grill", 0.003, 0.01, (0.012 + i * 0.0085, 0.069, 0.02 + j * 0.0085),
                              None, axis="Y", segs=12))
    L.cut(rear, L.box_minmax(None, "c_inlet", (-0.06, 0.06, 0.02), (-0.035, 0.08, 0.04), None))
    front = L.box_minmax(hou, "front", (-0.0735, -0.07, 0.0015), (0.0735, -0.0685, 0.084), M["psu"])
    L.cut(front, L.box_minmax(None, "c_front", (-0.068, -0.08, 0.008), (0.068, -0.06, 0.09), None))
    L.box_minmax(hou, "inlet", (-0.059, 0.068, 0.021), (-0.036, 0.074, 0.039), M["plastic"], 0.0008)
    L.box_minmax(hou, "switch", (-0.03, 0.069, 0.024), (-0.022, 0.0735, 0.036), M["plastic"], 0.0006)
    L.box_minmax(hou, "stripe", (0.075, -0.06, 0.03), (0.0753, 0.06, 0.033), M["led"])
    L.text(hou, "logo", "GEARS 850", 0.012, (0.0752, 0, 0.05), (PI / 2, 0, PI / 2), M["label"])

    cover = L.part("cover", "Tapa", (0, 0, 0.085), (0, 0, 0.16))
    top = L.box_minmax(cover, "cover", (-0.075, -0.07, 0.0845), (0.075, 0.07, 0.086), M["psu"])
    L.cut(top, L.cyl(None, "c_fan", 0.058, 0.01, (0, 0, 0.085), None, segs=64))
    L.bevel_last(top, 0.0006, 2)
    for k in range(1, 5):
        L.torus(cover, f"grill{k}", 0.0145 * k, 0.0006, (0, 0, 0.0858), M["alu"], su=48, sv=6)
    L.boxes(cover, "grill_bars", [((0.116, 0.0012, 0.0012), (0, 0, 0.0858), a) for a in (0, PI / 2)], M["alu"])
    L.fan("fan", "Ventilador 120 mm", (0, 0, 0.0705), (PI, 0, 0), (0, 0, 0.095), led=False)

    pcb = L.part("pcb", "Placa principal", (0, 0, 0.0048), (0, 0, 0))
    L.box_minmax(pcb, "pcb", (-0.072, -0.063, 0.004), (0.072, 0.067, 0.0056), M["pcb_green"])

    emi = L.part("emi", "Filtro EMI", (-0.02, 0.058, 0.012), (0, 0, 0.035))
    for x in (-0.048, -0.028):
        L.torus(emi, "emi_choke", 0.0065, 0.003, (x, 0.058, 0.0155), M["copper"], axis="Y", su=32, sv=8)
    L.boxes(emi, "x_caps", [((0.014, 0.0065, 0.011), (x, 0.06, 0.0112)) for x in (-0.006, 0.012)], M["x2cap"])

    pfc = L.part("pfc", "Rectificador y PFC", (0.03, 0.04, 0.02), (0, 0, 0.05))
    L.cyl(pfc, "bulk_cap", 0.013, 0.036, (0.05, 0.042, 0.0236), M["capsleeve"], segs=32, bevel=0.0015)
    L.cyl(pfc, "bulk_cap_top", 0.0122, 0.001, (0.05, 0.042, 0.0418), M["alu"], segs=32)
    L.torus(pfc, "pfc_choke", 0.012, 0.0055, (0.015, 0.035, 0.0235), M["copper"], axis="Y", su=40, sv=10)
    L.box_minmax(pfc, "bridge", (-0.05, 0.028, 0.0056), (-0.03, 0.032, 0.02), M["chip"], 0.0005)
    L.box_minmax(pfc, "bridge_hs", (-0.052, 0.032, 0.0056), (-0.028, 0.034, 0.028), M["alu"], 0.0005)

    hs = L.part("heatsinks", "Disipadores y MOSFET", (0, -0.01, 0.028), (0, 0, 0.065))
    for y in (0.012, -0.034):
        L.box_minmax(hs, "hs_plate", (-0.062, y, 0.0056), (0.042 if y > 0 else 0.062, y + 0.002, 0.05), M["alu"], 0.0005)
        L.boxes(hs, "hs_fins", [((0.003, 0.014, 0.008), (-0.056 + i * 0.014, y + 0.001, 0.046))
                                for i in range(8 if y > 0 else 9)], M["alu"])
        each_box(hs, "mosfet", [((0.01, 0.0045, 0.015), (-0.05 + i * 0.02, y - 0.0025, 0.016)) for i in range(4)],
                 M["chip"], start=0 if y > 0 else 4)

    tr = L.part("transformer", "Transformador", (-0.025, -0.01, 0.022), (0, 0, 0.085))
    L.box_minmax(tr, "core_bottom", (-0.04, -0.021, 0.0056), (-0.01, 0.001, 0.012), M["ferrite"], 0.0006)
    L.box_minmax(tr, "core_top", (-0.04, -0.021, 0.03), (-0.01, 0.001, 0.0365), M["ferrite"], 0.0006)
    L.box_minmax(tr, "winding", (-0.042, -0.023, 0.012), (-0.008, 0.003, 0.03), M["tape"], 0.002)

    out = L.part("outputs", "Salida DC y conectores", (0, -0.055, 0.03), (0, -0.03, 0.075))
    for i in range(6):
        L.cyl(out, f"out_cap{i}", 0.004, 0.011, (-0.055 + i * 0.011, -0.045, 0.0111), M["capsleeve"])
    L.box_minmax(out, "dcdc", (0.02, -0.05, 0.0056), (0.06, -0.048, 0.035), M["pcb_green"])
    L.boxes(out, "dcdc_chokes", [((0.008, 0.004, 0.008), (x, -0.046, 0.022)) for x in (0.03, 0.05)], M["choke"])
    L.box_minmax(out, "modular_pcb", (-0.066, -0.0665, 0.0056), (0.066, -0.065, 0.07), M["pcb_green"])
    L.boxes(out, "sockets", [((0.016, 0.004, 0.012 + (i % 3) * 0.008), (-0.055 + i * 0.022, -0.0685,
                                                                           0.04)) for i in range(6)], M["plastic"])

# ============================================================== FAN (120 mm, lying flat, intake up)
def build_fan():
    M = L.M
    fp = L.part("frame", "Marco", (0, 0, 0.0125), (0, 0, 0))
    fr = L.box(fp, "frame", (0.12, 0.12, 0.025), (0, 0, 0.0125), M["plastic"])
    L.cut(fr, L.cyl(None, "c_hole", 0.057, 0.05, (0, 0, 0.0125), None, segs=64))
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.cut(fr, L.cyl(None, "c_screw", 0.0022, 0.05, (sx * 0.0515, sy * 0.0515, 0.0125), None, segs=12))
    L.bevel_last(fr, 0.003)
    L.boxes(fp, "pads", [((0.012, 0.012, 0.0012), (sx * 0.054, sy * 0.054, z)) for sx in (-1, 1) for sy in (-1, 1)
                         for z in (-0.0006, 0.0256)], M["rubber"])
    L.cyl(fp, "motor_base", 0.021, 0.004, (0, 0, 0.002), M["plastic"], segs=48)
    L.boxes(fp, "spokes", [((0.038, 0.004, 0.003), (0.039 * math.cos(a), 0.039 * math.sin(a), 0.0015), a)
                           for a in (PI / 4 + k * PI / 2 for k in range(4))], M["plastic"])
    L.ring(fp, "bearing_tube", 0.0032, 0.0045, 0.011, (0, 0, 0.0095), M["plastic"], segs=24)

    drv = L.part("driver", "Placa controladora", (0, 0, 0.0051), (0, 0, 0.025))
    L.ring(drv, "driver_pcb", 0.0048, 0.0185, 0.0012, (0, 0, 0.0051), M["pcb_green"])
    L.box(drv, "driver_ic", (0.004, 0.003, 0.0008), (0.012, 0, 0.0061), M["chip"])
    L.box(drv, "hall", (0.0016, 0.0012, 0.001), (0, 0.0118, 0.0062), M["chip"])
    L.boxes(drv, "solder", [((0.0012, 0.0012, 0.0002), (0.0155 * math.cos(a), 0.0155 * math.sin(a), 0.0058))
                            for a in (PI * (0.6 + 0.15 * k) for k in range(4))], M["nickel"])

    st = L.part("stator", "Estátor y bobinas", (0, 0, 0.0095), (0, 0, 0.05))
    L.ring(st, "stator_core", 0.0035, 0.007, 0.006, (0, 0, 0.0095), M["steel"], segs=24)
    for k in range(4):
        a = k * PI / 2
        L.cyl(st, f"coil{k}", 0.0026, 0.0045, (0.0092 * math.cos(a), 0.0092 * math.sin(a), 0.0095), M["copper"],
              axis="X", segs=16).rotation_euler = (0, PI / 2, a)
        L.box(st, f"pole{k}", (0.0016, 0.0075, 0.006), (0.0122 * math.cos(a), 0.0122 * math.sin(a), 0.0095),
              M["steel"], rot=(0, 0, a))

    be = L.part("bearing", "Rodamiento", (0, 0, 0.01), (0, 0, 0.075))
    L.ring(be, "sleeve", 0.0013, 0.0031, 0.011, (0, 0, 0.0095), M["gold"], segs=24)
    for z in (0.0045, 0.0145):
        L.torus(be, "balls", 0.0022, 0.0008, (0, 0, z), M["nickel"], su=24, sv=6)

    mg = L.part("magnet", "Imán permanente", (0, 0, 0.0125), (0, 0, 0.1))
    L.ring(mg, "magnet", 0.0134, 0.0156, 0.009, (0, 0, 0.0125), M["ferrite"], segs=48)

    ro = L.part("rotor", "Rotor y aspas", (0, 0, 0.0165), (0, 0, 0.125))
    rot = L.rotor_mesh(ro, "rotor_rotor", 0.12, 0.025, (0, 0, 0))
    L.cyl(rot, "badge", 0.012, 0.001, (0, 0, 0.0092), M["led"], local=True, segs=32)
    L.cyl(ro, "shaft", 0.0011, 0.016, (0, 0, 0.0085), M["nickel"], segs=12)

    led = L.part("led", "Anillo LED", (0, 0, 0.0255), (0, 0, 0.15))
    L.torus(led, "led_ring", 0.0565, 0.0015, (0, 0, 0.0255), M["led"])

# ============================================================== MOTHERBOARD (flat, I/O at +x)
def build_motherboard():
    M = L.M
    rnd = random.Random(7)
    pcb = L.part("pcb", "PCB y conectores", (0, 0, 0.0008), (0, 0, 0))
    L.box_minmax(pcb, "pcb", (-0.122, -0.1525, 0), (0.122, 0.1525, 0.0016), M["pcb"], 0.0006)
    L.box_minmax(pcb, "atx24", (-0.121, 0.0075, 0.0016), (-0.11, 0.0675, 0.0136), M["plastic"], 0.0006)
    L.box_minmax(pcb, "eps8", (-0.064, 0.1405, 0.0016), (-0.044, 0.1505, 0.0136), M["plastic"], 0.0006)
    ports = [(0.142, 0.012, 0.012), (0.122, 0.012, 0.012), (0.098, 0.016, 0.014), (0.072, 0.016, 0.014),
             (0.046, 0.012, 0.01)]
    L.boxes(pcb, "io_ports", [((0.012, h, zz), (0.122, y, 0.0016 + zz / 2)) for y, h, zz in ports], M["alu"])
    L.cyls(pcb, "audio_caps", [(0.003, 0.007, (0.088 + 0.006 * i, -0.13 + 0.006 * (i % 2), 0.0051), "Z")
                               for i in range(5)], M["gold"], segs=16)
    L.box_minmax(pcb, "codec", (0.09, -0.112, 0.0016), (0.1, -0.102, 0.0026), M["chip"])
    L.boxes(pcb, "headers", [((0.01, 0.004, 0.006), (-0.1 + 0.03 * i, -0.148, 0.0046)) for i in range(5)], M["plastic"])
    L.text(pcb, "logo", "GEARS  Z1", 0.008, (-0.07, -0.135, 0.00165), (0, 0, 0), M["label"], 0.0001)

    names = (("layer_1", "Capa de señales", -0.03), ("layer_2", "Plano de alimentación", -0.06),
             ("layer_3", "Plano de tierra", -0.09))
    for k, (pid, lab, dz) in enumerate(names):
        z = 0.0012 - k * 0.0004
        ly = L.part(pid, lab, (0, 0, z), (0, 0, dz))
        L.box_minmax(ly, pid + "_fr4", (-0.121, -0.1515, z - 0.0001), (0.121, 0.1515, z), M["dielectric"])
        cu = []
        if k == 0:
            for _ in range(140):
                x, y = rnd.uniform(-0.11, 0.11), rnd.uniform(-0.14, 0.14)
                ln = rnd.uniform(0.01, 0.08)
                horiz = rnd.random() < 0.5
                cu.append(((ln, 0.0006, 0.00003) if horiz else (0.0006, ln, 0.00003), (x, y, z + 0.000015)))
        elif k == 1:
            for (x0, y0, x1, y1) in ((-0.11, 0.0, 0.0, 0.14), (0.005, 0.03, 0.11, 0.14), (-0.11, -0.14, 0.11, -0.005),
                                     (0.005, -0.0, 0.11, 0.025)):
                cu.append(((x1 - x0, y1 - y0, 0.00003), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.000015)))
        else:
            cu.append(((0.236, 0.296, 0.00003), (0, 0, z + 0.000015)))
        L.boxes(ly, pid + "_copper", cu, M["copper"])

    sock = L.part("socket", "Zócalo LGA", (0.036, 0.0725, 0.0036), (0, 0, 0.035))
    L.box_minmax(sock, "socket", (0.009, 0.0455, 0.0016), (0.063, 0.0995, 0.0056), M["plastic_grey"], 0.0008)
    L.box(sock, "pins", (0.038, 0.038, 0.0003), (0.036, 0.0725, 0.0057), M["gold"])
    ret = L.part("retention", "Mecanismo de retención", (0.036, 0.0725, 0.0063), (0, 0, 0.065))
    lp = L.box(ret, "load_plate", (0.058, 0.058, 0.001), (0.036, 0.0725, 0.0063), M["steel"], 0.0005)
    L.cut(lp, L.box(None, "c_lp", (0.042, 0.042, 0.01), (0.036, 0.0725, 0.0063), None))
    L.cyl(ret, "lever", 0.0012, 0.062, (0.068, 0.0725, 0.0065), M["steel"], axis="Y", segs=10)

    hs = L.part("vrm_heatsinks", "Disipadores VRM", (0.05, 0.1, 0.014), (0, 0, 0.1))
    for name, mn, mx, along in (("vrm_top", (0.004, 0.1085, 0.0016), (0.096, 0.1365, 0.026), "x"),
                                ("vrm_rear", (0.076, 0.0025, 0.0016), (0.1, 0.1025, 0.026), "y")):
        L.box_minmax(hs, name, mn, (mx[0], mx[1], 0.012), M["alu_dark"], 0.001)
        fins = []
        for i in range(12):
            t = (i + 0.5) / 12
            if along == "x":
                fins.append(((0.0045, mx[1] - mn[1], 0.014), (mn[0] + (mx[0] - mn[0]) * t, (mn[1] + mx[1]) / 2, 0.019)))
            else:
                fins.append(((mx[0] - mn[0], 0.0045, 0.014), ((mn[0] + mx[0]) / 2, mn[1] + (mx[1] - mn[1]) * t, 0.019)))
        L.boxes(hs, name + "_fins", fins, M["alu_dark"])
    io = L.part("io_cover", "Cubierta del panel I/O", (0.112, 0.085, 0.014), (0.05, 0, 0.09))
    L.box_minmax(io, "io_cover", (0.102, 0.0175, 0.0016), (0.1205, 0.1525, 0.026), M["shroud"], 0.002)
    L.box_minmax(io, "io_led", (0.1, 0.03, 0.026), (0.102, 0.14, 0.0264), M["led"])

    vrm = L.part("vrm", "VRM: bobinas y MOSFET", (0.06, 0.08, 0.004), (0, 0, 0.022))
    each_box(vrm, "choke", [((0.0085, 0.0085, 0.005), (0.012 + i * 0.0112, 0.126, 0.0041)) for i in range(8)]
             + [((0.0085, 0.0085, 0.005), (0.09, 0.009 + i * 0.0135, 0.0041)) for i in range(7)], M["choke"])
    L.boxes(vrm, "mosfets", [((0.005, 0.006, 0.001), (0.012 + i * 0.0112, 0.1145, 0.0021)) for i in range(8)]
            + [((0.006, 0.005, 0.001), (0.0805, 0.009 + i * 0.0135, 0.0021)) for i in range(7)], M["chip"])
    L.cyls(vrm, "caps", [(0.003, 0.007, (0.015 + i * 0.009, 0.103, 0.0051), "Z") for i in range(6)], M["alu"], segs=16)

    dimm = L.part("dimm", "Ranuras de memoria", (-0.037, 0.0725, 0.0046), (0, 0, 0.03))
    each_box(dimm, "slot", [((0.0055, 0.135, 0.006), (-0.049 + i * 0.008, 0.0725, 0.0046)) for i in range(4)],
             M["plastic_grey"])
    L.boxes(dimm, "latches", [((0.0055, 0.004, 0.008), (-0.049 + i * 0.008, y, 0.0056)) for i in range(4)
                              for y in (0.003, 0.142)], M["plastic"])
    pcie = L.part("pcie", "Ranuras PCIe", (0.067, -0.076, 0.007), (0, 0, 0.03))
    for y in (-0.0255, -0.1275):
        L.box_minmax(pcie, "pcie", (0.023, y - 0.0035, 0.0016), (0.112, y + 0.0035, 0.0126), M["plastic_grey"], 0.0005)
        L.box_minmax(pcie, "pcie_arm", (0.018, y - 0.0038, 0.0016), (0.024, y + 0.0038, 0.0146), M["alu"], 0.0005)

    m2 = L.part("m2", "Zócalo M.2 y disipador", (-0.025, -0.0825, 0.005), (0, 0, 0.05))
    L.box_minmax(m2, "m2_conn", (0.016, -0.0925, 0.0016), (0.023, -0.0725, 0.0066), M["plastic"], 0.0004)
    L.box_minmax(m2, "m2_hs", (-0.066, -0.094, 0.0016), (0.016, -0.071, 0.008), M["alu_dark"], 0.001)
    L.boxes(m2, "m2_hs_fins", [((0.08, 0.0015, 0.002), (-0.025, -0.092 + i * 0.0028, 0.009)) for i in range(8)],
            M["alu_dark"])

    cs = L.part("chipset", "Chipset", (-0.084, -0.1215, 0.0024), (0, 0, 0.03))
    L.box(cs, "cs_substrate", (0.022, 0.022, 0.001), (-0.084, -0.1215, 0.0021), M["substrate"], 0.0003)
    L.box(cs, "cs_die", (0.009, 0.009, 0.0006), (-0.084, -0.1215, 0.0029), M["silicon"])
    csh = L.part("chipset_heatsink", "Disipador del chipset", (-0.084, -0.1215, 0.006), (0, 0, 0.065))
    L.box_minmax(csh, "cs_hs", (-0.109, -0.1455, 0.0034), (-0.059, -0.0975, 0.0106), M["alu_dark"], 0.0015)
    L.box_minmax(csh, "cs_led", (-0.105, -0.1225, 0.0106), (-0.063, -0.1205, 0.011), M["led"])

    bios = L.part("bios", "BIOS/UEFI y pila CMOS", (-0.012, -0.058, 0.003), (0, 0, 0.025))
    L.box(bios, "bios_chip", (0.005, 0.006, 0.0012), (0.0, -0.065, 0.0022), M["chip"])
    L.ring(bios, "cmos_holder", 0.01, 0.0112, 0.003, (-0.024, -0.0525, 0.0031), M["plastic"], segs=32)
    L.cyl(bios, "cmos", 0.01, 0.0032, (-0.024, -0.0525, 0.0032), M["nickel"], segs=32, bevel=0.0004)


BUILDERS = dict(cpu=build_cpu, cooler=build_cooler, ram=build_ram, gpu=build_gpu, ssd=build_ssd, psu=build_psu,
                fan=build_fan, motherboard=build_motherboard)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name, fn in BUILDERS.items():
        if argv and name not in argv:
            continue
        L.reset()
        fn()
        L.export_glb(os.path.join(OUT, f"comp_{name}.glb"))
