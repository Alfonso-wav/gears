"""
GEARS — third-level models for GPU, motherboard, fan, PSU, RAM, SSD, CPU lid and cooler base.
Each builder sizes a generic generator (sub_generators.py) to the part it opens from.
"""
import bpy, math
import gears_lib as L
from sub_generators import (PI, extra_mats, more_mats, sweep, gen_wirebond, gen_flipchip, fp_gpu, fp_chipset,
                            fp_controller, gen_leadframe, gen_qfn, gen_power_stage, gen_cap, gen_toroid, gen_slot,
                            gen_led)


# ============================================================== GPU
def build_gpu_chip():
    gen_flipchip(0.042, 0.042, 0.0012, 0.022, 0.018, 0.0008, fp_gpu)

def build_gpu_vram():
    gen_wirebond(0.014, 0.012, 0.0012, 0.011, 0.009, 4, 4, "GEARS\nG6X 2GB", "16 bancos de memoria")

def build_gpu_vrm():
    gen_power_stage(0.008, 0.008, 0.005)

def build_gpu_heatsink():
    """Vapour chamber under the GPU heatsink (30 x 50 x 3.2 mm)."""
    M, X = L.M, extra_mats()
    W, H, T = 0.03, 0.05, 0.0032
    bot = L.part("bottom_plate", "Placa inferior", (0, 0, 0.0004), (0, 0, -0.012))
    L.box(bot, "bottom", (W, H, 0.0008), (0, 0, 0.0004), M["copper"], 0.0002)
    wb = L.part("wick_bottom", "Mecha inferior", (0, 0, 0.001), (0, 0, 0))
    L.box(wb, "wick_b", (W - 0.002, H - 0.002, 0.0004), (0, 0, 0.001), X["wick"])
    pl = L.part("pillars", "Columnas de soporte", (0, 0, T / 2), (0, 0, 0.012))
    L.cyls(pl, "pillars", [(0.0004, T - 0.0024, (-W / 2 + 0.003 + i * 0.004, -H / 2 + 0.003 + j * 0.004, T / 2), "Z")
                           for i in range(7) for j in range(12)], M["copper"], segs=12)
    vp = L.part("vapor", "Flujo de vapor", (0, 0, T / 2), (0, 0, 0.022))
    for x in (-0.009, 0.0, 0.009):
        for sd in (-1, 1):  # vapour spreads from the hot centre towards the edges
            ob = L.cyl(vp, "arrow", 0.0012, 0.003, (x, sd * 0.012, T / 2), M["nickel"], segs=3, r2=0.0)
            ob.rotation_euler = (-sd * PI / 2, 0, 0)
    wt = L.part("wick_top", "Mecha superior", (0, 0, T - 0.001), (0, 0, 0.034))
    L.box(wt, "wick_t", (W - 0.002, H - 0.002, 0.0004), (0, 0, T - 0.001), X["wick"])
    top = L.part("top_plate", "Placa superior", (0, 0, T - 0.0004), (0, 0, 0.046))
    L.box(top, "top", (W, H, 0.0008), (0, 0, T - 0.0004), M["copper"], 0.0002)

def build_gpu_port():
    """One DisplayPort receptacle (opening towards +X)."""
    M = L.M
    D, Wd, Hh = 0.012, 0.014, 0.0065
    sb = L.part("shell_bottom", "Carcasa metálica (abajo)", (0, 0, 0.00015), (0, 0, -0.014))
    L.box_minmax(sb, "shell_b", (-D / 2, -Wd / 2, 0), (D / 2, Wd / 2, 0.0003), M["nickel"])
    stp = L.part("shell_top", "Carcasa metálica (arriba)", (0, 0, Hh / 2), (0, 0, 0.022))
    L.box_minmax(stp, "shell_t", (-D / 2, -Wd / 2, Hh - 0.0003), (D / 2, Wd / 2, Hh), M["nickel"])
    for sd in (-1, 1):
        y0, y1 = sorted((sd * Wd / 2, sd * (Wd / 2 - 0.0003)))
        L.box_minmax(stp, "shell_side", (-D / 2, y0, 0.0003), (D / 2, y1, Hh - 0.0003), M["nickel"])
    L.boxes(stp, "springs", [((0.002, 0.001, 0.0002), (D / 2 - 0.002, y, Hh - 0.0004)) for y in (-0.004, 0.004)], M["steel"])
    ho = L.part("housing", "Lengüeta y cuerpo", (0, 0, Hh / 2), (0, 0, 0))
    L.box_minmax(ho, "body", (-D / 2 + 0.0003, -Wd / 2 + 0.0003, 0.0003), (-D / 2 + 0.004, Wd / 2 - 0.0003, Hh - 0.0003),
                 M["plastic"])
    L.box_minmax(ho, "tongue", (-D / 2 + 0.004, -0.0055, 0.0029), (D / 2 - 0.0012, 0.0055, 0.0041), M["plastic"], 0.0002)
    co = L.part("contacts", "20 contactos", (0, 0, 0.0035), (0, 0, 0.012))
    cs = []
    for i in range(10):
        y = -0.0045 + i * 0.001
        cs.append(((0.0065, 0.00045, 0.00005), (0.0005, y, 0.00413)))
        cs.append(((0.0065, 0.00045, 0.00005), (0.0005, y + 0.0005, 0.00287)))
        cs.append(((0.0004, 0.00045, 0.004), (-D / 2 - 0.0002, y + (i % 2) * 0.0005, 0.0015)))
    L.boxes(co, "contacts", cs, M["gold"])


# ============================================================== MOTHERBOARD
def build_motherboard_socket():
    M, X = L.M, extra_mats()
    S, Wc = 0.054, 0.04
    ho = L.part("housing", "Cuerpo del zócalo", (0, 0, 0.002), (0, 0, 0))
    hb = L.box_minmax(ho, "housing", (-S / 2, -S / 2, 0), (S / 2, S / 2, 0.004), M["plastic_grey"], 0.0006)
    L.cut(hb, L.box_minmax(None, "c_cav", (-Wc / 2, -Wc / 2, 0.001), (Wc / 2, Wc / 2, 0.01), None))
    n, p = 30, Wc / 31
    base, arm, tip = [], [], []
    for i in range(n):
        for j in range(n):
            x, y = -Wc / 2 + p * (i + 1), -Wc / 2 + p * (j + 1)
            base.append(((p * 0.3, p * 0.3, 0.0008), (x, y, 0.0014)))
            arm.append(((p * 0.3, p * 0.9, 0.00015), (x, y + p * 0.3, 0.0019)))
            tip.append(((p * 0.34, p * 0.34, 0.00015), (x, y + p * 0.7, 0.0021)))
    ct = L.part("contacts", "Pines de resorte", (0, 0, 0.0018), (0, 0, 0.022))
    L.boxes(ct, "contact_base", base, M["nickel"])
    L.boxes(ct, "contact_arm", arm, M["nickel"])
    L.boxes(ct, "contact_tip", tip, M["gold"])
    bl = L.part("balls", "Bolas de soldadura", (0, 0, -0.0002), (0, 0, -0.014))
    L.cyls(bl, "balls", [(p * 0.28, 0.0004, (-Wc / 2 + p * (i + 1), -Wc / 2 + p * (j + 1), -0.0002), "Z")
                         for i in range(n) for j in range(n)], X["solder"], segs=6)
    cp = L.part("cap", "Tapa protectora", (0, 0, 0.0047), (0, 0, 0.045))
    L.box_minmax(cp, "cap", (-Wc / 2 - 0.003, -Wc / 2 - 0.003, 0.004), (Wc / 2 + 0.003, Wc / 2 + 0.003, 0.0054),
                 M["plastic"], 0.0004)
    L.text(cp, "cap_txt", "PnP", 0.006, (0, 0, 0.0054), (0, 0, 0), M["label"], 0.00003)

def build_motherboard_retention():
    M = L.M
    fr = L.part("frame", "Bastidor", (0, 0, 0.0004), (0, 0, 0))
    f = L.box_minmax(fr, "frame", (-0.031, -0.035, 0), (0.031, 0.035, 0.0008), M["steel"], 0.0003)
    L.cut(f, L.box_minmax(None, "c_fr", (-0.028, -0.028, -0.01), (0.028, 0.028, 0.01), None))
    L.boxes(fr, "hinge", [((0.006, 0.003, 0.003), (sx * 0.02, -0.0335, 0.0019)) for sx in (-1, 1)], M["steel"])
    lp = L.part("load_plate", "Placa de presión", (0, 0, 0.005), (0, 0, 0.04))
    p = L.box_minmax(lp, "load_plate", (-0.029, -0.029, 0.0045), (0.029, 0.029, 0.0055), M["steel"], 0.0004)
    L.cut(p, L.box_minmax(None, "c_lp", (-0.021, -0.021, 0), (0.021, 0.021, 0.01), None))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.029, sx * 0.0278))
        L.box_minmax(lp, "flange", (x0, -0.029, 0.0025), (x1, 0.029, 0.0055), M["steel"])
    lv = L.part("lever", "Palanca", (0.032, 0, 0.002), (0.03, 0, 0.02))
    L.cyl(lv, "lever", 0.0012, 0.062, (0.032, 0, 0.002), M["steel"], axis="Y", segs=12)
    L.box_minmax(lv, "handle", (0.032, 0.03, 0.0012), (0.04, 0.0325, 0.0028), M["steel"], 0.0005)
    bp = L.part("backplate", "Placa trasera", (0, 0, -0.0045), (0, 0, -0.03))
    L.box_minmax(bp, "backplate", (-0.0375, -0.0375, -0.0055), (0.0375, 0.0375, -0.004), M["alu_dark"], 0.0005)
    L.cyls(bp, "studs", [(0.0016, 0.0045, (sx * 0.0335, sy * 0.0335, -0.0018), "Z") for sx in (-1, 1) for sy in (-1, 1)],
           M["nickel"], segs=16)
    sc = L.part("screws", "Tornillos", (0, 0, 0.002), (0, 0, 0.06))
    L.cyls(sc, "screws", [(0.0025, 0.0012, (sx * 0.0335, sy * 0.0335, 0.0014), "Z") for sx in (-1, 1) for sy in (-1, 1)],
           M["nickel"], segs=20)

def build_motherboard_vrm():
    gen_power_stage(0.0085, 0.0085, 0.005)

def build_motherboard_chipset():
    gen_flipchip(0.022, 0.022, 0.001, 0.009, 0.009, 0.0006, fp_chipset)

def build_motherboard_pcie():
    gen_slot(0.089, 0.007, 0.011, 0.001, "pcie")

def build_motherboard_dimm():
    gen_slot(0.135, 0.0055, 0.006, 0.00092, "dimm")

def build_motherboard_bios():
    """SOIC-8 SPI flash: lead frame in the middle of the body, gull-wing leads."""
    lead, wires = [], []
    for i in range(4):
        x = -0.0019 + i * 0.00127
        for sd in (-1, 1):
            y0, y1 = sorted((sd * 0.0012, sd * 0.003))
            lead.append(((x - 0.0002, y0, 0.0005), (x + 0.0002, y1, 0.0007)))
            y2, y3 = sorted((sd * 0.0027, sd * 0.003))
            lead.append(((x - 0.0002, y2, 0), (x + 0.0002, y3, 0.0006)))
            wires.append(((x * 0.6, sd * 0.0007, 0.00085), (x, sd * 0.0013, 0.0007), 0.00002))
    gen_leadframe(((-0.0025, -0.00195, 0.0001), (0.0025, 0.00195, 0.0012)),
                  [((-0.0016, -0.0011, 0.0005), (0.0016, 0.0011, 0.0007))],
                  [((-0.0013, -0.0009, 0.0007), (0.0013, 0.0009, 0.00085), "silicon_cache")], lead, wires, "25Q256")

def build_motherboard_cmos():
    """CR2032 coin cell."""
    M, X, X2 = L.M, extra_mats(), more_mats()
    can = L.part("can", "Carcasa positiva (+)", (0, 0, 0.0005), (0, 0, 0))
    L.cyl(can, "can_floor", 0.01, 0.0003, (0, 0, 0.00015), M["nickel"], segs=64)
    L.ring(can, "can_wall", 0.0097, 0.01, 0.0032, (0, 0, 0.0016), M["nickel"], segs=64)
    for pid, lab, r, z0, z1, mt, ex in (("cathode", "Cátodo (dióxido de manganeso)", 0.0086, 0.0003, 0.0015, X2["mno2"], 0.008),
                                        ("separator", "Separador", 0.0088, 0.0015, 0.0016, X["insul"], 0.014),
                                        ("anode", "Ánodo de litio", 0.0083, 0.0016, 0.0024, X2["lithium"], 0.02)):
        pt = L.part(pid, lab, (0, 0, (z0 + z1) / 2), (0, 0, ex))
        L.cyl(pt, pid, r, z1 - z0, (0, 0, (z0 + z1) / 2), mt, segs=64)
    gk = L.part("gasket", "Junta aislante", (0, 0, 0.0027), (0, 0, 0.026))
    L.ring(gk, "gasket", 0.0088, 0.0097, 0.0012, (0, 0, 0.0027), M["plastic"], segs=64)
    cp = L.part("cap", "Tapa negativa (−)", (0, 0, 0.0028), (0, 0, 0.034))
    L.cyl(cp, "cap", 0.0087, 0.0008, (0, 0, 0.0029), M["nickel"], segs=64, bevel=0.0002)
    L.text(cp, "cap_txt", "CR2032  3V", 0.0022, (0, 0, 0.0033), (0, 0, 0), M["chip"], 0.00003)


# ============================================================== FAN
def build_fan_bearing():
    """Fluid-dynamic bearing, sleeve cut open: shaft, oil film, grooved sleeve, retainer, thrust pad."""
    M, X2 = L.M, more_mats()
    path = [(0, 0, 0.004), (0, 0, 0.015)]
    sb = L.part("sleeve_back", "Casquillo (detrás)", (0, 0.0015, 0.0095), (0, 0, 0))
    sweep(sb, "sleeve_back", path, 0.00125, 0.0031, -PI / 2, PI / 2, M["gold"])
    for k in range(6):  # herringbone grooves on the inner wall
        th = (-50 + 20 * k) * PI / 180
        for z, tilt in ((0.0075, 0.55), (0.0088, -0.55), (0.0115, 0.55), (0.0128, -0.55)):
            L.box(sb, "groove", (0.0005, 0.00006, 0.0012), (-math.sin(th) * 0.00128, math.cos(th) * 0.00128, z),
                  M["copper"], rot=(0, tilt, th + PI))
    sf = L.part("sleeve_front", "Casquillo (delante)", (0, -0.0015, 0.0095), (0, -0.012, 0))
    sweep(sf, "sleeve_front", path, 0.00125, 0.0031, PI / 2, 3 * PI / 2, M["gold"])
    oil = L.part("oil", "Película de aceite", (0, 0, 0.0095), (0, -0.006, 0))
    L.ring(oil, "oil", 0.00112, 0.00124, 0.0105, (0, 0, 0.0095), X2["oil"], segs=32)
    sh = L.part("shaft", "Eje", (0, 0, 0.0085), (0, 0, 0.022))
    L.cyl(sh, "shaft", 0.0011, 0.016, (0, 0, 0.0085), M["nickel"], segs=24)
    rt = L.part("retainer", "Anillo de retención", (0, 0, 0.0034), (0, 0, -0.01))
    L.ring(rt, "retainer", 0.0009, 0.0019, 0.0004, (0, 0, 0.0034), M["steel"], segs=24)
    tp = L.part("thrust", "Placa de empuje", (0, 0, 0.0003), (0, 0, -0.017))
    L.cyl(tp, "thrust", 0.0017, 0.0006, (0, 0, 0.0003), M["plastic"], segs=24)

def build_fan_stator():
    M = L.M
    lam = L.part("laminations", "Chapas de acero", (0, 0, 0.0095), (0, 0, 0))
    poles = [q * PI / 2 for q in range(4)]
    for k in range(10):
        z = 0.0067 + k * 0.00058
        mt = M["steel"] if k % 2 == 0 else M["alu_dark"]
        L.ring(lam, "lam_ring", 0.0035, 0.007, 0.0005, (0, 0, z), mt, segs=32)
        L.boxes(lam, "lam_poles", [((0.0052, 0.002, 0.0005), (0.0094 * math.cos(a), 0.0094 * math.sin(a), z), a) for a in poles]
                + [((0.0016, 0.0075, 0.0005), (0.0122 * math.cos(a), 0.0122 * math.sin(a), z), a) for a in poles], mt)
    for pid, lab, z, ex in (("insulator_top", "Aislante superior", 0.0127, 0.03),
                            ("insulator_bottom", "Aislante inferior", 0.0063, -0.016)):
        pt = L.part(pid, lab, (0, 0, z), (0, 0, ex))
        L.ring(pt, pid, 0.0035, 0.0075, 0.0006, (0, 0, z), M["plastic"], segs=32)
        L.boxes(pt, pid + "_arms", [((0.0045, 0.0026, 0.0006), (0.0094 * math.cos(a), 0.0094 * math.sin(a), z), a)
                                    for a in poles], M["plastic"])
    co = L.part("coils", "Bobinas de cobre", (0, 0, 0.0095), (0, 0, 0.021))
    for a in poles:
        for R in (0.0021, 0.0026):
            for t in range(5):
                rr = 0.0081 + t * 0.0006
                ob = L.torus(co, "turn", R, 0.00027, (rr * math.cos(a), rr * math.sin(a), 0.0095), M["copper"], su=24, sv=6)
                ob.rotation_euler = (0, PI / 2, a)
                ob.scale = (1.55, 1.0, 1.0)  # oval: the pole is taller than it is wide

def build_fan_magnet():
    M, X2 = L.M, more_mats()
    path = [(0, 0, 0.008), (0, 0, 0.017)]
    pn = L.part("poles_n", "Polos norte", (0, 0, 0.0125), (0, 0, 0.026))
    ps = L.part("poles_s", "Polos sur", (0, 0, 0.0125), (0, 0, 0))
    for k in range(8):
        a0, a1 = k * PI / 4 + 0.01, (k + 1) * PI / 4 - 0.01
        sweep(pn if k % 2 == 0 else ps, "pole", path, 0.0134, 0.0156, a0, a1,
              X2["pole_n"] if k % 2 == 0 else X2["pole_s"], segs=10)
    cup = L.part("cup", "Vaso de acero del rotor", (0, 0, 0.0125), (0, 0, 0.05))
    L.ring(cup, "cup", 0.0157, 0.0166, 0.0095, (0, 0, 0.0125), M["steel"], segs=64)

def build_fan_led():
    gen_led("ring")

def build_fan_driver():
    gen_qfn(0.004, 0.003, 0.0008, "", die=(0.5, 0.5))


# ============================================================== PSU
def build_psu_emi():
    gen_toroid(0.0065, 0.003, 2, 11, False, 0.0004)

def build_psu_pfcchoke():
    gen_toroid(0.012, 0.0055, 1, 26, True, 0.0006)

def build_psu_bulkcap():
    gen_cap(0.013, 0.036, "470µF 420V")

def build_psu_outcap():
    gen_cap(0.004, 0.011, "1000µF")

def build_psu_mosfet():
    """TO-247: copper tab with a mounting hole, die, thick aluminium wires, three legs."""
    leads = [((x - 0.0006, -0.0075, 0.0005), (x + 0.0006, -0.0035, 0.0011)) for x in (-0.0035, 0, 0.0035)]
    wires = [((-0.001, -0.0005, 0.0021), (-0.0035, -0.0032, 0.0011), 0.00018),
             ((0.0005, -0.0005, 0.0021), (0.0035, -0.0032, 0.0011), 0.00018),
             ((0.0012, -0.0005, 0.0021), (0.0035, -0.0032, 0.0011), 0.00018)]
    gen_leadframe(((-0.005, -0.0035, 0.0015), (0.005, 0.0045, 0.0045)), [((-0.005, -0.0035, 0), (0.005, 0.0075, 0.0015))],
                  [((-0.0028, -0.0015, 0.0015), (0.0028, 0.0028, 0.0021), "silicon")], leads, wires, "G60N65")
    tab = next(o for o in bpy.data.objects if o.name.startswith("frame") and o.type == "MESH")
    L.cut(tab, L.cyl(None, "c_hole", 0.0018, 0.01, (0, 0.0058, 0), None, segs=24))

def build_psu_bridge():
    """Bridge rectifier: 4 diodes on two copper frames, 4 legs."""
    frame = [((-0.0095, -0.004, 0.0012), (-0.0005, 0.005, 0.0016)), ((0.0005, -0.004, 0.0012), (0.0095, 0.005, 0.0016))]
    leads = [((x - 0.0005, -0.0072, 0.0012), (x + 0.0005, -0.004, 0.0016)) for x in (-0.0075, -0.0025, 0.0025, 0.0075)]
    dies, wires = [], []
    for x in (-0.007, -0.003, 0.003, 0.007):
        dies.append(((x - 0.0012, -0.0005, 0.0016), (x + 0.0012, 0.0019, 0.0019), "silicon"))
        wires.append(((x, 0.0007, 0.0019), (x + (0.0005 if x < 0 else -0.0005), -0.0055, 0.0016), 0.00012))
    gen_leadframe(((-0.01, -0.004, 0.0), (0.01, 0.0072, 0.004)), frame, dies, leads, wires, "GBU 1006",
                  label_die="4 diodos")


# ============================================================== RAM / SSD / CPU / cooler
def build_ram_pmic():
    gen_qfn(0.0045, 0.0045, 0.0009, "PM5", die=(0.55, 0.55))

def build_ram_light():
    gen_led("bar")

def build_ssd_controller():
    gen_flipchip(0.012, 0.012, 0.0005, 0.006, 0.006, 0.0003, fp_controller, caps=False, mold_t=0.0007, txt="GEARS\nC5")

def build_ssd_dram():
    gen_wirebond(0.008, 0.008, 0.001, 0.0062, 0.0055, 4, 2, "D4 1GB", "8 bancos de memoria")

def build_cpu_ihs():
    M = L.M
    cu = L.part("copper", "Cuerpo de cobre", (0, 0, 0.003), (0, 0, 0))
    lid = L.box_minmax(cu, "copper", (-0.0159, -0.0159, 0.0012), (0.0159, 0.0159, 0.0045), M["copper"])
    L.cut(lid, L.box_minmax(None, "c_cu", (-0.0145, -0.0145, 0.0), (0.0145, 0.0145, 0.0021), None))
    L.bevel_last(lid, 0.0006)
    ni = L.part("nickel", "Niquelado", (0, 0, 0.0046), (0, 0, 0.014))
    L.box_minmax(ni, "nickel", (-0.016, -0.016, 0.0045), (0.016, 0.016, 0.0046), M["nickel"])
    L.text(ni, "ihs_text", "GEARS\nG1", 0.0045, (0.002, 0, 0.0046), (0, 0, 0), M["chip"], 0.00008)
    au = L.part("gold", "Zonas doradas (soldadura)", (0, 0, 0.002), (0, 0, -0.008))
    for (sx, sy, x, y) in ((0.0105, 0.0072, -0.0072, 0.0062), (0.0105, 0.0072, -0.0072, -0.0062),
                           (0.0115, 0.0165, 0.0068, 0)):
        L.box(au, "gold", (sx + 0.0006, sy + 0.0006, 0.00004), (x, y, 0.00208), M["gold"])
    se = L.part("sealant", "Adhesivo de sellado", (0, 0, 0.00115), (0, 0, -0.014))
    for (sx, sy, x, y) in ((0.031, 0.0008, 0, 0.0152), (0.031, 0.0008, 0, -0.0152),
                           (0.0008, 0.031, 0.0152, 0), (0.0008, 0.031, -0.0152, 0)):
        L.box(se, "sealant", (sx, sy, 0.0002), (x, y, 0.00115), M["rubber"])

def build_cooler_coldplate():
    M, X = L.M, extra_mats()
    pl = L.part("plate", "Base de cobre", (0, 0, 0.0015), (0, 0, 0))
    b = L.box_minmax(pl, "plate", (-0.02, -0.02, 0.0001), (0.02, 0.02, 0.003), M["copper"])
    for y in (-0.009, 0, 0.009):
        L.cut(b, L.box_minmax(None, "c_groove", (-0.03, y - 0.0034, 0.0016), (0.03, y + 0.0034, 0.01), None))
    mi = L.part("mirror", "Superficie pulida", (0, 0, 0.00005), (0, 0, -0.01))
    L.box_minmax(mi, "mirror", (-0.02, -0.02, 0), (0.02, 0.02, 0.0001), M["nickel"])
    so = L.part("solder", "Soldadura", (0, 0, 0.0017), (0, 0, 0.01))
    L.boxes(so, "solder", [((0.04, 0.0068, 0.0001), (0, y, 0.00165)) for y in (-0.009, 0, 0.009)], M["tim"])
    pp = L.part("pipes", "Heatpipes aplastados", (0, 0, 0.0024), (0, 0, 0.022))
    for y in (-0.009, 0, 0.009):
        L.box_minmax(pp, "pipe_flat", (-0.02, y - 0.0033, 0.0017), (0.02, y + 0.0033, 0.0031), M["copper"], 0.0006)


NEW_BUILDERS = dict(
    gpu_chip=build_gpu_chip, gpu_vram=build_gpu_vram, gpu_vrm=build_gpu_vrm, gpu_heatsink=build_gpu_heatsink,
    gpu_port=build_gpu_port,
    motherboard_socket=build_motherboard_socket, motherboard_retention=build_motherboard_retention,
    motherboard_vrm=build_motherboard_vrm, motherboard_chipset=build_motherboard_chipset,
    motherboard_pcie=build_motherboard_pcie, motherboard_dimm=build_motherboard_dimm,
    motherboard_bios=build_motherboard_bios, motherboard_cmos=build_motherboard_cmos,
    fan_bearing=build_fan_bearing, fan_stator=build_fan_stator, fan_magnet=build_fan_magnet, fan_led=build_fan_led,
    fan_driver=build_fan_driver,
    psu_emi=build_psu_emi, psu_pfcchoke=build_psu_pfcchoke, psu_bulkcap=build_psu_bulkcap, psu_outcap=build_psu_outcap,
    psu_mosfet=build_psu_mosfet, psu_bridge=build_psu_bridge,
    ram_pmic=build_ram_pmic, ram_light=build_ram_light, ssd_controller=build_ssd_controller, ssd_dram=build_ssd_dram,
    cpu_ihs=build_cpu_ihs, cooler_coldplate=build_cooler_coldplate,
)
