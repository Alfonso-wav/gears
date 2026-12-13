"""
GEARS — generic generators for the third level (build_subcomponents.py).

One function per kind of thing, sized per use: a GDDR chip and an SSD cache chip are the same idea
at different sizes. Explode distances scale with the model size E.
"""
import bpy, math, random
import gears_lib as L

PI = math.pi


def extra_mats():
    return dict(
        fr4=L.mat("fr4_core", "#8d8a4e", 0.0, 0.6),             # glass fibre + epoxy
        abf=L.mat("abf_buildup", "#2f4a3a", 0.0, 0.55),         # build-up dielectric
        mask=L.mat("solder_mask", "#1d5a3a", 0.0, 0.4),
        solder=L.mat("solder", "#c9ccd1", 1.0, 0.3),
        mold=L.mat("mold_compound", "#141518", 0.0, 0.7),
        logic=L.mat("silicon_logic", "#6f86c4", 0.6, 0.25),
        vapor=L.mat("vapor", "#9cc0ff", 0.0, 0.3, emit="#6f9dff", strength=0.6),
        wick=L.mat("sintered_wick", "#a8673d", 0.0, 0.85),     # copper powder: rough, not shiny
        enamel=L.mat("enamel_wire", "#b8622c", 1.0, 0.35),
        insul=L.mat("insulation", "#d8d2b8", 0.0, 0.6),
    )


def more_mats():
    return dict(
        oil=L.mat("oil", "#d9a441", 0.0, 0.15, emit="#d9a441", strength=0.4),
        pole_n=L.mat("pole_n", "#2f6bff", 0.0, 0.4),
        pole_s=L.mat("pole_s", "#8d97a6", 0.0, 0.4),
        red=L.mat("led_red", "#ff3b3b", 0.0, 0.3, emit="#ff2020", strength=4.0),
        green=L.mat("led_green", "#3bff6b", 0.0, 0.3, emit="#20ff50", strength=4.0),
        blue=L.mat("led_blue", "#3b7bff", 0.0, 0.3, emit="#2060ff", strength=4.0),
        white=L.mat("led_housing", "#eef0f3", 0.0, 0.5),
        coat=L.mat("epoxy_coat", "#c9b23c", 0.0, 0.5),
        lithium=L.mat("lithium", "#b9bec6", 1.0, 0.45),
        mno2=L.mat("mno2", "#24252a", 0.0, 0.9),
    )


def sweep(parent, name, pts, r_in, r_out, a0, a1, material, segs=24):
    """Partial annulus (angles a0..a1 around the path) swept along a polyline in the XZ plane.
    a=0 points to +Y, a=PI to -Y (the camera side)."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    n = len(P)
    full = abs(a1 - a0) >= 2 * PI - 1e-6
    cnt = segs if full else segs + 1
    rings = []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        side = Vector((0, 1, 0))
        u = t.cross(side).normalized()
        ring = []
        for k in range(cnt):
            a = a0 + (a1 - a0) * k / segs
            d = u * math.sin(a) + side * math.cos(a)
            ring.append((bm.verts.new(P[i] + d * r_out), bm.verts.new(P[i] + d * r_in)))
        rings.append(ring)
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(cnt if full else cnt - 1):
            k2 = (k + 1) % cnt
            bm.faces.new((A[k][0], B[k][0], B[k2][0], A[k2][0]))
            if r_in > 0:
                bm.faces.new((A[k2][1], B[k2][1], B[k][1], A[k][1]))
        if not full:
            for k in (0, cnt - 1):
                f = (A[k][0], A[k][1], B[k][1], B[k][0])
                bm.faces.new(f if k == 0 else f[::-1])
    for i, ring in ((0, rings[0]), (n - 1, rings[-1])):
        for k in range(cnt if full else cnt - 1):
            k2 = (k + 1) % cnt
            f = (ring[k][0], ring[k2][0], ring[k2][1], ring[k][1])
            try:
                bm.faces.new(f if i == 0 else f[::-1])
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-9)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    off = L._off(parent, False)
    for v in bm.verts:
        v.co -= off
    return L._finish(name, bm, material, parent, Vector(), (0, 0, 0))


def grid_tiles(cx, cy, w, h, nx, ny, z, gap=0.1, th=0.00002, stripe=0.0):
    """nx*ny tiles filling w*h, the rows split by a horizontal stripe of height `stripe`."""
    out = []
    tw, tht = w / nx, (h - stripe) / ny
    for i in range(nx):
        for j in range(ny):
            y = cy - h / 2 + tht * (j + 0.5) + (stripe if j >= ny / 2 else 0)
            out.append(((tw * (1 - gap), tht * (1 - gap), th), (cx - w / 2 + tw * (i + 0.5), y, z)))
    return out


# ---------------------------------------------------------------- packaged chips
def gen_wirebond(W, H, T, dw, dh, nx, ny, txt, pattern_label, pitch=0.0008):
    """Wire-bonded memory chip (DRAM / GDDR): mold, gold wires, die with its banks, substrate, BGA."""
    M, X = L.M, extra_mats()
    E = max(W, H)
    zs, zd = 0.0003, 0.00018
    nbx, nby = int((W - 0.001) / pitch), int((H - 0.001) / pitch)
    balls = L.part("balls", "Bolas de soldadura (BGA)", (0, 0, -0.0002), (0, 0, -1.0 * E))
    L.cyls(balls, "balls", [(pitch * 0.28, 0.0003, (-(nbx - 1) * pitch / 2 + i * pitch, -(nby - 1) * pitch / 2 + j * pitch,
                                                     -0.00015), "Z")
                            for i in range(nbx) for j in range(nby) if abs(i - (nbx - 1) / 2) > nbx * 0.15],
           X["solder"], segs=10)
    sub = L.part("substrate", "Sustrato del encapsulado", (0, 0, zs / 2), (0, 0, -0.45 * E))
    L.box(sub, "substrate", (W, H, zs), (0, 0, zs / 2), X["mask"])
    nf = max(6, int(dh * 0.85 / 0.0006))
    fy = [-(nf - 1) * 0.0006 / 2 + i * 0.0006 for i in range(nf)]
    fx = dw / 2 + (W / 2 - dw / 2) * 0.55
    L.boxes(sub, "fingers", [((0.00025, 0.0004, 0.00002), (sd * fx, y, zs + 0.00001)) for sd in (-1, 1) for y in fy],
            M["gold"])
    die = L.part("die", "Chip de silicio", (0, 0, zs + zd / 2), (0, 0, 0.7 * E))
    L.box(die, "die", (dw, dh, zd), (0, 0, zs + zd / 2), M["silicon"])
    L.boxes(die, "pads", [((0.00016, 0.00016, 0.00002), (sd * (dw / 2 - 0.00025), y, zs + zd + 0.00001))
                          for sd in (-1, 1) for y in fy], M["gold"])
    zt = zs + zd + 0.00002
    pat = L.part("pattern", pattern_label, (0, 0, zt), (0, 0, 1.25 * E))
    L.boxes(pat, "banks", grid_tiles(0, 0, dw - 0.0009, dh * 0.92, nx, ny, zt, stripe=dh * 0.1), M["silicon_cache"])
    L.box(pat, "periphery", (dw - 0.0009, dh * 0.08, 0.00002), (0, 0, zt), X["logic"])
    wires = L.part("wires", "Hilos de oro", (0, 0, zs + zd), (0, 0, 1.8 * E))
    for sd in (-1, 1):
        for y in fy:
            x0, x1 = sd * (dw / 2 - 0.00025), sd * fx
            L.pipe(wires, "wire", [(x0, y, zs + zd + 0.00001), (x0 + sd * 0.0002, y, zs + zd + 0.00028),
                                   ((x0 + x1) / 2 + sd * 0.0002, y, zs + zd + 0.0001), (x1, y, zs + 0.00002)],
                   0.000025, M["gold"])
    mold = L.part("mold", "Encapsulado de resina", (0, 0, (zs + T) / 2), (0, 0, 2.7 * E))
    L.box_minmax(mold, "mold", (-W / 2, -H / 2, zs), (W / 2, H / 2, T), X["mold"], min(W, H) * 0.012)
    L.text(mold, "mold_txt", txt, min(W, H) * 0.11, (0, 0, T), (0, 0, 0), M["label"], 0.00002)


def gen_flipchip(SW, SH, ST, dw, dh, dt, floorplan, caps=True, mold_t=0.0, txt=""):
    """Flip-chip package (GPU, chipset, SSD controller): die on bumps + underfill, substrate, BGA, caps."""
    M, X = L.M, extra_mats()
    E = max(SW, SH)
    rnd = random.Random(int(SW * 1e5))
    pitch = max(0.0008, SW / 30)
    n, m = int(SW / pitch) - 1, int(SH / pitch) - 1
    balls = L.part("balls", "Bolas de soldadura (BGA)", (0, 0, -0.0002), (0, 0, -0.35 * E))
    L.cyls(balls, "balls", [(pitch * 0.3, 0.0003, (-(n - 1) * pitch / 2 + i * pitch, -(m - 1) * pitch / 2 + j * pitch,
                                                    -0.00015), "Z") for i in range(n) for j in range(m)],
           X["solder"], segs=8)
    sub = L.part("substrate", "Sustrato", (0, 0, ST / 2), (0, 0, 0))
    L.box(sub, "substrate", (SW, SH, ST), (0, 0, ST / 2), X["mask"])
    fan = []
    for _ in range(90):
        a = rnd.uniform(0, 2 * PI)
        r0, r1 = 0.45 * min(dw, dh), rnd.uniform(0.6, 0.95) * min(SW, SH) / 2
        x0, y0, x1, y1 = math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * r1, math.sin(a) * r1
        fan.append(((math.hypot(x1 - x0, y1 - y0), max(0.00008, E * 0.003), 0.00002),
                    ((x0 + x1) / 2, (y0 + y1) / 2, ST + 0.00001), a))
    L.boxes(sub, "fanout", fan, M["copper"])
    zb = ST + 0.00008
    pb = max(0.00025, dw / 40)
    bumps = L.part("bumps", "Bumps (microsoldaduras)", (0, 0, ST + 0.00004), (0, 0, 0.12 * E))
    L.cyls(bumps, "bumps", [(pb * 0.3, 0.00008, (-dw / 2 + pb * (i + 0.5), -dh / 2 + pb * (j + 0.5), ST + 0.00004), "Z")
                            for i in range(int(dw / pb)) for j in range(int(dh / pb))], X["solder"], segs=6)
    uf = L.part("underfill", "Underfill", (0, 0, ST + 0.00004), (0, 0, 0.25 * E))
    L.box(uf, "underfill", (dw + 0.0008, dh + 0.0008, 0.00009), (0, 0, ST + 0.000045), X["insul"], 0.0002)
    die = L.part("die", "Chip de silicio", (0, 0, zb + dt / 2), (0, 0, 0.42 * E))
    L.box(die, "die", (dw, dh, dt), (0, 0, zb + dt / 2), M["silicon"])
    blocks = L.part("blocks", "Plano del chip", (0, 0, zb + dt), (0, 0, 0.58 * E))
    floorplan(blocks, dw, dh, zb + dt + 0.00001, M, X)
    if caps:
        cp = L.part("caps", "Condensadores", (0, 0, ST + 0.0003), (0, 0, 0.72 * E))
        cs = []
        k = max(4, int(dw / 0.003))
        for i in range(k):
            t = -dw / 2 + dw * (i + 0.5) / k
            for sd in (-1, 1):
                cs.append(((0.001, 0.0005, 0.0004), (t, sd * (dh / 2 + 0.0025), ST + 0.0002), 0))
        k = max(3, int(dh / 0.003))
        for i in range(k):
            t = -dh / 2 + dh * (i + 0.5) / k
            for sd in (-1, 1):
                cs.append(((0.001, 0.0005, 0.0004), (sd * (dw / 2 + 0.0025), t, ST + 0.0002), PI / 2))
        L.boxes(cp, "caps", cs, M["smd"])
    if mold_t:
        mo = L.part("mold", "Encapsulado", (0, 0, ST + mold_t / 2), (0, 0, 0.9 * E))
        L.box_minmax(mo, "mold", (-SW / 2, -SH / 2, ST), (SW / 2, SH / 2, ST + mold_t), X["mold"], 0.0002)
        if txt:
            L.text(mo, "mold_txt", txt, SW * 0.1, (0, 0, ST + mold_t), (0, 0, 0), M["label"], 0.00002)


def fp_gpu(part, dw, dh, z, M, X):
    """6 GPCs of 2 x 4 SMs, L2 cache across the middle, memory controllers along the edges."""
    L.box(part, "l2", (dw * 0.9, dh * 0.12, 0.00002), (0, 0, z), M["silicon_cache"])
    sms = []
    for gx in range(3):
        for gy in (-1, 1):
            sms += grid_tiles(-dw * 0.3 + gx * dw * 0.3, gy * dh * 0.26, dw * 0.27, dh * 0.3, 4, 2, z + 0.00001, gap=0.15)
    L.boxes(part, "sms", sms, M["silicon_core"])
    L.boxes(part, "gpcs", [((dw * 0.28, dh * 0.32, 0.00001), (-dw * 0.3 + gx * dw * 0.3, gy * dh * 0.26, z))
                           for gx in range(3) for gy in (-1, 1)], X["logic"])
    L.boxes(part, "memctl", [((dw * 0.12, dh * 0.035, 0.00002), (-dw * 0.39 + i * dw * 0.156, sd * dh * 0.47, z))
                             for i in range(6) for sd in (-1, 1)], M["gold"])


def fp_chipset(part, dw, dh, z, M, X):
    L.boxes(part, "io", grid_tiles(0, 0, dw * 0.9, dh * 0.9, 3, 3, z, gap=0.12), X["logic"])
    L.box(part, "pcie", (dw * 0.9, dh * 0.08, 0.00002), (0, dh * 0.4, z + 0.00001), M["gold"])


def fp_controller(part, dw, dh, z, M, X):
    L.boxes(part, "cores", grid_tiles(-dw * 0.25, dh * 0.2, dw * 0.4, dh * 0.45, 2, 2, z, gap=0.15), M["silicon_core"])
    L.box(part, "ecc", (dw * 0.4, dh * 0.4, 0.00002), (dw * 0.22, dh * 0.2, z), M["silicon_cache"])
    L.boxes(part, "channels", grid_tiles(0, -dh * 0.28, dw * 0.9, dh * 0.3, 8, 1, z, gap=0.15), X["logic"])


def gen_leadframe(body, frame, dies, leads, wires, txt, label_die="Chip de silicio"):
    """Lead-frame package (QFN, SOIC, TO-247, bridge): mold, bond wires, die(s), copper frame + leads.
    body=(min,max) of the mould; frame/leads=[(min,max)]; dies=[(min,max,mat)]; wires=[(p0,p1,radius)]."""
    M, X = L.M, extra_mats()
    mn, mx = body
    E = max(mx[0] - mn[0], mx[1] - mn[1])
    fr = L.part("frame", "Marco metálico y patillas", (0, 0, mn[2]), (0, 0, 0))
    for a, b in frame:
        L.box_minmax(fr, "frame", a, b, M["copper"])
    for a, b in leads:
        L.box_minmax(fr, "lead", a, b, X["solder"])
    dz = L.part("die", label_die, (0, 0, (mn[2] + mx[2]) / 2), (0, 0, 0.55 * E))
    for a, b, mt in dies:
        L.box_minmax(dz, "die", a, b, M[mt] if mt in M else X[mt])
    wz = L.part("wires", "Hilos de unión", (0, 0, (mn[2] + mx[2]) / 2), (0, 0, 0.9 * E))
    for p0, p1, r in wires:
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, max(p0[2], p1[2]) + (mx[2] - mn[2]) * 0.25)
        L.pipe(wz, "wire", [p0, mid, p1], r, M["gold"] if r < 0.0001 else M["alu"])
    mo = L.part("mold", "Encapsulado", (0, 0, (mn[2] + mx[2]) / 2), (0, 0, 1.35 * E))
    L.box_minmax(mo, "mold", mn, mx, X["mold"], min(mx[2] - mn[2], mx[0] - mn[0]) * 0.08)
    if txt:
        L.text(mo, "mold_txt", txt, min(mx[0] - mn[0], mx[1] - mn[1]) * 0.16,
               ((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mx[2]), (0, 0, 0), M["label"], 0.00002)
    return fr


def gen_qfn(W, H, T, txt, die=(0.55, 0.55), mat="silicon"):
    """QFN: exposed pad under the die, flat leads around the four edges."""
    dw, dh = W * die[0], H * die[1]
    leads, wires = [], []
    for side_len, along_x in ((W, True), (H, False)):
        n = max(3, int(side_len / 0.0005) - 2)
        for k in range(n):
            t = -side_len / 2 + side_len * (k + 1) / (n + 1)
            for sd in (-1, 1):
                edge = sd * ((H if along_x else W) / 2)
                lo, hi = sorted((edge, edge - sd * 0.0004))
                if along_x:
                    leads.append(((t - 0.00012, lo, 0), (t + 0.00012, hi, 0.0002)))
                    wires.append(((t * die[0], sd * dh * 0.45, 0.0004), (t, edge - sd * 0.0002, 0.0002), 0.00002))
                else:
                    leads.append(((lo, t - 0.00012, 0), (hi, t + 0.00012, 0.0002)))
                    wires.append(((sd * dw * 0.45, t * die[1], 0.0004), (edge - sd * 0.0002, t, 0.0002), 0.00002))
    gen_leadframe(((-W / 2, -H / 2, 0), (W / 2, H / 2, T)),
                  [((-W * 0.31, -H * 0.31, 0), (W * 0.31, H * 0.31, 0.0002))],
                  [((-dw / 2, -dh / 2, 0.0002), (dw / 2, dh / 2, 0.0004), mat)], leads, wires, txt)


# ---------------------------------------------------------------- power parts
def gen_power_stage(cw, ch, chh):
    """One VRM phase: ferrite choke with a copper strap through it + the power stage (DrMOS) beside it."""
    M, X = L.M, extra_mats()
    E = max(cw, ch)
    cb = L.part("core_bottom", "Núcleo de ferrita (base)", (0, 0, 0.001), (0, 0, 0))
    L.box_minmax(cb, "base", (-cw / 2, -ch / 2, 0), (cw / 2, ch / 2, 0.0012), M["ferrite"], 0.0002)
    for sd in (-1, 1):
        y0, y1 = sorted((sd * 0.0018, sd * ch / 2))
        L.box_minmax(cb, "rail", (-cw / 2, y0, 0.0012), (cw / 2, y1, 0.0022), M["ferrite"], 0.0001)
    st = L.part("strap", "Pletina de cobre", (0, 0, 0.0017), (0, 0, 1.5 * E))
    L.box_minmax(st, "bar", (-cw / 2 - 0.0005, -0.0016, 0.00125), (cw / 2 + 0.0005, 0.0016, 0.00215), M["copper"])
    for sd in (-1, 1):
        x0, x1 = sorted((sd * (cw / 2 + 0.0001), sd * (cw / 2 + 0.0005)))
        L.box_minmax(st, "leg", (x0, -0.0016, 0), (x1, 0.0016, 0.00215), M["copper"])
    ct = L.part("core_top", "Núcleo de ferrita (tapa)", (0, 0, (0.0022 + chh) / 2), (0, 0, 2.4 * E))
    L.box_minmax(ct, "cap", (-cw / 2, -ch / 2, 0.0022), (cw / 2, ch / 2, chh), M["ferrite"], 0.0003)
    L.text(ct, "cap_txt", "R22", cw * 0.22, (0, 0, chh), (0, 0, 0), M["label"], 0.00002)
    oy = -(ch / 2 + 0.0045)  # power stage, 6 x 5 mm, next to the choke
    mf = L.part("mos_frame", "Marco y patillas", (0, oy, 0.0001), (0, 0, 0))
    for x0, x1 in ((-0.0028, -0.0002), (0.0002, 0.0028)):
        L.box_minmax(mf, "pad", (x0, oy - 0.002, 0), (x1, oy + 0.0018, 0.0002), M["copper"])
    L.boxes(mf, "pins", [((0.0003, 0.0005, 0.0002), (-0.0025 + i * 0.00065, oy + 0.0026, 0.0001)) for i in range(9)],
            X["solder"])
    md = L.part("mos_dies", "MOSFET y driver", (0, oy, 0.0003), (0, 0, 0.6 * E))
    L.box_minmax(md, "high_side", (-0.0025, oy - 0.0015, 0.0002), (-0.0009, oy + 0.0005, 0.00035), M["silicon"])
    L.box_minmax(md, "low_side", (0.0004, oy - 0.0018, 0.0002), (0.0026, oy + 0.0012, 0.00035), M["silicon"])
    L.box_minmax(md, "driver", (-0.0025, oy + 0.0008, 0.0002), (-0.0012, oy + 0.0017, 0.00032), X["logic"])
    mc = L.part("mos_clip", "Puente de cobre (clip)", (0, oy, 0.0005), (0, 0, 0.95 * E))
    L.box_minmax(mc, "clip", (-0.0024, oy - 0.0014, 0.00036), (0.0025, oy - 0.0006, 0.00048), M["copper"])
    L.box_minmax(mc, "clip2", (0.0005, oy - 0.0017, 0.00036), (0.0025, oy + 0.0011, 0.00048), M["copper"])
    mm = L.part("mos_mold", "Encapsulado del power stage", (0, oy, 0.0005), (0, 0, 1.3 * E))
    L.box_minmax(mm, "mold", (-0.003, oy - 0.0025, 0), (0.003, oy + 0.0025, 0.0009), X["mold"], 0.0001)


def gen_cap(R, Hh, txt):
    """Aluminium electrolytic capacitor: sleeve, can, wound roll of foils + paper, rubber seal, leads."""
    M, X = L.M, extra_mats()
    lead = L.part("leads", "Pestañas y patas", (0, 0, -0.002), (0, 0, -0.9 * Hh))
    for sd in (-1, 1):
        L.box_minmax(lead, "tab", (sd * R * 0.35 - 0.0005, -0.00008, -0.0005),
                     (sd * R * 0.35 + 0.0005, 0.00008, Hh * 0.18), M["alu"])
        L.cyl(lead, "pin", max(0.0003, R * 0.05), 0.004, (sd * R * 0.35, 0, -0.0025), X["solder"], segs=10)
    seal = L.part("seal", "Tapón de goma", (0, 0, Hh * 0.07), (0, 0, -0.45 * Hh))
    L.cyl(seal, "seal", R - 0.0004, Hh * 0.12, (0, 0, Hh * 0.07), M["rubber"], segs=40)
    roll = L.part("roll", "Rollo de láminas", (0, 0, Hh * 0.55), (0, 0, 0))
    mats = [M["alu"], X["insul"], M["alu_dark"], X["insul"]]
    r0, r1, k = R * 0.22, R - 0.0005, 14
    for i in range(k):
        a, b = r0 + (r1 - r0) * i / k, r0 + (r1 - r0) * (i + 0.85) / k
        L.ring(roll, "layer", a, b, Hh * 0.74, (0, 0, Hh * 0.55), mats[i % 4], segs=40)
    can = L.part("can", "Bote de aluminio", (0, 0, Hh * 0.55), (0, 0, 1.4 * Hh))
    L.ring(can, "can_wall", R - 0.0004, R, Hh * 0.9, (0, 0, Hh * 0.55), M["alu"], segs=48)
    L.cyl(can, "can_top", R, 0.0004, (0, 0, Hh * 0.998), M["alu"], segs=48)
    L.boxes(can, "vent", [((R * 1.6, R * 0.05, 0.0001), (0, 0, Hh * 0.998 + 0.00025), a) for a in (0, PI / 2, PI / 4)],
            M["alu_dark"])
    sl = L.part("sleeve", "Funda de PVC", (0, 0, Hh * 0.55), (0, 0, 2.3 * Hh))
    L.ring(sl, "sleeve", R, R + 0.0002, Hh * 0.93, (0, 0, Hh * 0.535), M["capsleeve"], segs=48)
    L.text(sl, "sleeve_txt", txt, R * 0.32, (0, -R - 0.00021, Hh * 0.55), (PI / 2, 0, 0), M["label"], 0.00003)


def gen_toroid(R, r, windings, turns, coated, wire):
    """Toroidal choke: core, optional coating, one or two windings (lifted off the core when exploded)."""
    M, X2 = L.M, more_mats()
    core = L.part("core", "Núcleo toroidal", (0, 0, 0), (0, 0, 0))
    L.torus(core, "core", R, r, (0, 0, 0), M["ferrite"], su=64, sv=16)
    if coated:
        co = L.part("coating", "Recubrimiento aislante", (0, 0, 0), (0, 0, 1.2 * R))
        L.torus(co, "coating", R, r * 1.07, (0, 0, 0), X2["coat"], su=64, sv=16)
    names = (("winding_a", "Devanado 1", 2.4 * R), ("winding_b", "Devanado 2", 3.6 * R))
    for w in range(windings):
        pid, lab, ex = names[w]
        pt = L.part(pid, lab, (0, 0, 0), (0, 0, ex))
        span = PI * 0.85 if windings == 2 else 2 * PI * 0.9
        a0 = w * PI + (PI - span) / 2 if windings == 2 else 0.1 * PI
        rr = r * (1.07 if coated else 1.0) + wire * 1.1
        for t in range(turns):
            phi = a0 + span * t / max(1, turns - 1)
            ob = L.torus(pt, "turn", rr, wire, (R * math.cos(phi), R * math.sin(phi), 0), M["copper"], su=20, sv=6)
            ob.rotation_euler = (PI / 2, 0, phi)
        for phi in (a0, a0 + span):
            L.cyl(pt, "lead", wire, R, (R * math.cos(phi), R * math.sin(phi), -R * 0.6), M["copper"], segs=8)


# ---------------------------------------------------------------- connectors, LEDs
def gen_slot(Lx, Wy, Hz, pitch, kind):
    """PCIe / DIMM slot cut open: two housing halves, two rows of spring contacts, latch."""
    M = L.M
    g = 0.0008  # half of the card groove
    for sd, pid, lab in ((-1, "housing_front", "Carcasa (delante)"), (1, "housing_back", "Carcasa (detrás)")):
        h = L.part(pid, lab, (0, sd * Wy / 4, Hz / 2), (0, sd * 3.5 * Wy, 0))
        y0, y1 = sorted((sd * g, sd * Wy / 2))
        L.box_minmax(h, pid, (-Lx / 2, y0, 0), (Lx / 2, y1, Hz), M["plastic_grey"], 0.0003)
        yb0, yb1 = sorted((0, sd * g))
        L.box_minmax(h, pid + "_floor", (-Lx / 2, yb0, 0), (Lx / 2, yb1, Hz * 0.35), M["plastic_grey"])
        if sd > 0:  # the key that stops a card going in the wrong way
            kx = -Lx / 2 + Lx * (0.12 if kind == "pcie" else 0.45)
            L.box_minmax(h, "key", (kx - 0.0008, -g, 0), (kx + 0.0008, g, Hz * 0.7), M["plastic_grey"])
    ct = L.part("contacts", "Contactos de resorte", (0, 0, Hz / 2), (0, 0, 2.2 * Hz))
    n = int(Lx * 0.92 / pitch)
    bx, tips = [], []
    for i in range(n):
        x = -Lx * 0.46 + i * pitch
        for sd in (-1, 1):
            bx.append(((pitch * 0.45, 0.00015, Hz * 0.6), (x, sd * (g + 0.0004), Hz * 0.32)))
            bx.append(((pitch * 0.45, 0.00015, 0.002), (x, sd * (g + 0.0002), -0.0008)))
            tips.append(((pitch * 0.45, 0.0005, 0.0004), (x, sd * (g + 0.00005), Hz * 0.62)))
    L.boxes(ct, "springs", bx, M["nickel"])
    L.boxes(ct, "tips", tips, M["gold"])
    la = L.part("latch", "Pestillo", (Lx / 2, 0, Hz / 2), (1.2 * Hz, 0, Hz))
    for sx in ((1,) if kind == "pcie" else (-1, 1)):
        x0, x1 = sorted((sx * Lx / 2, sx * (Lx / 2 + 0.004)))
        L.box_minmax(la, "latch", (x0, -Wy / 2, Hz * 0.2), (x1, Wy / 2, Hz * 1.25), M["plastic"], 0.0004)


def gen_led(shape):
    """Addressable RGB LEDs: diffuser, LED packages, their tiny dies (R, G, B + controller), PCB strip."""
    M, X2 = L.M, more_mats()
    if shape == "ring":
        R0 = 0.0565
        pcb = L.part("pcb", "Tira flexible", (0, 0, -0.0012), (0, 0, 0))
        L.ring(pcb, "pcb", R0 - 0.002, R0 + 0.002, 0.0003, (0, 0, -0.0012), M["pcb"], segs=96)
        pos = [(R0 * math.cos(a), R0 * math.sin(a), a + PI / 2) for a in (2 * PI * k / 16 for k in range(16))]
        df = L.part("diffuser", "Difusor", (0, 0, 0), (0, 0, 0.03))
        L.torus(df, "diffuser", R0, 0.0015, (0, 0, 0), M["led_soft"], su=96, sv=12)
        E, zl = 0.12, -0.0006
    else:
        pcb = L.part("pcb", "Tira de LEDs", (0, 0, 0.0003), (0, 0, 0))
        L.box(pcb, "pcb", (0.128, 0.005, 0.0005), (0, 0, 0.00025), M["pcb"])
        pos = [(-0.06 + k * 0.12 / 13, 0, 0) for k in range(14)]
        df = L.part("diffuser", "Difusor", (0, 0, 0.0025), (0, 0, 0.022))
        L.box(df, "diffuser", (0.13, 0.008, 0.0025), (0, 0, 0.00275), M["led_soft"], 0.0008)
        E, zl = 0.03, 0.00095
    leds = L.part("leds", "LEDs direccionables", (0, 0, zl), (0, 0, 0.12 * E))
    L.boxes(leds, "packages", [((0.002, 0.002, 0.0009), (x, y, zl), a) for x, y, a in pos], X2["white"])
    dies = L.part("dies", "Chips rojo, verde, azul y controlador", (0, 0, zl + 0.0005), (0, 0, 0.25 * E))
    for k, key in enumerate(("red", "green", "blue")):
        L.boxes(dies, "die_" + key, [((0.00035, 0.00035, 0.0001),
                                      (x + math.cos(a) * (k - 1) * 0.0005, y + math.sin(a) * (k - 1) * 0.0005, zl + 0.0005), a)
                                     for x, y, a in pos], X2[key])
    L.boxes(dies, "die_ic", [((0.0006, 0.0004, 0.0001), (x - math.sin(a) * 0.0006, y + math.cos(a) * 0.0006, zl + 0.0005), a)
                             for x, y, a in pos], M["chip"])
