"""
Dolot powietrza i odpowietrzenie skrzyni korbowej (strona +Y i góra silnika).

  * LKB106700L – kolektor dolotowy z komorą; kształt wg zdjęcia sprzedawcy części (komora z 8 żebrami, dwie grupy kanałów
    w postaci ćwiartek walca, czerpnia pośrodku, 2 słupki pod osłonę silnika, korek na końcu) – C; wymiary ze zdjęcia ±15 mm – D,
  * LKJ100790 – wspólna uszczelka kolektorów (8 okien: W D D W W D D W) – układ ze zdjęcia C, wymiary D,
  * LKB106420L – aluminiowy kanał pod środkowym pasem osłony: kołnierz do kolektora z otworem odnogi spalin (EGR), króciec
    przewodu z przodu, ucho z wkładką gwintowaną pod przedni wkręt osłony – zdjęcie sprzedawcy C,
  * WAL100120 – uszczelka kanału: proporcje zmierzone na zdjęciu – C; skala z ZAŁOŻONEJ średnicy otworów śrub 9,0 mm – D,
  * PNH101720 – przewód chłodnica powietrza → kanał: katalog (przewód jednoczęściowy), przebieg wg zdjęcia właściciela – D,
  * ERR6161, PYC101400, LLN100140L – przewód odpowietrzenia pokrywy wałka, opaski i zawór podciśnienia – D.
Bryły w układzie silnika (opaska przewodu – lokalnie, oś Z).
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E
import parts_cover as K
import parts_exhaust as X
import parts_head as H

Vec = cq.Vector

# ----------------------------------------------------------------------------------------------
# Kanał dolotowy LKB106420L i uszczelka WAL100120 (współrzędne kołnierza: x, z względem środka otworu prostokątnego)
# ----------------------------------------------------------------------------------------------
DUCT_Z = 475.0                                # wysokość środka otworu prostokątnego – D (pod pasem osłony, nad pokrywą wałka)
DUCT_FACE = 62.0                              # przylga kołnierza kanału (y) – D
DUCT_FLANGE_T = 12.0
DUCT_OPEN = (68.4, 38.1, 5.6)                 # otwór: szerokość, wysokość, promień (WAL100120: proporcje C, skala D)
DUCT_EGR = (-91.0, -1.8, 28.0)                # otwór spalin EGR (x, dz, ⌀)
DUCT_HOLES = [(44.2, -18.1, 9.0), (-44.6, 12.9, 9.0), (-113.5, -17.3, 9.0), (-68.8, 13.3, 7.7)]   # (x, dz, ⌀)
DUCT_SCREWS = DUCT_HOLES[:2]                  # 2 × FS108305L w ucha czerpni kolektora
DUCT_GASKET_T = 1.5
DUCT_HULL = [(32.7, 13.5, 11.0), (32.7, -13.5, 11.0), (-32.7, 13.5, 11.0), (44.2, -18.1, 9.4), (-44.6, 12.9, 11.5), (-68.8, 13.3, 8.5),
             (-91.0, -1.8, 20.5), (-113.5, -17.3, 9.0)]   # obrys kołnierza i uszczelki (zdjęcie: x −121…+53, dz −28…+25)
SPIGOT_OD, SPIGOT_ID = 53.0, 46.5             # króciec przewodu – D
# stacje osi kanału: (x, y, z), szerokość, wysokość, promień naroży (zewn.), ścianka
DUCT_ST = [((0.0, 52.0, 475.0), 74.0, 44.0, 9.0, 3.4), ((-2.0, 40.0, 474.2), 69.0, 46.0, 13.0, 3.4), ((-9.0, 6.0, 471.0), 67.0, 48.5, 18.0, 3.4),
           ((-22.0, -52.0, 463.5), 58.0, 51.0, 22.5, 3.3), ((-29.0, -98.0, 454.5), 53.6, 53.0, 26.0, 3.25)]
SPIGOT_P0, SPIGOT_P1 = (-30.0, -114.0, 449.0), (-30.0, -150.0, 434.5)   # odcinek walcowy i koniec króćca (nachylenie 22° – D)
DUCT_EAR = (K.CV_SCREW_FRONT[0], K.CV_SCREW_FRONT[1], K.CV_EAR_Z)


def _flange(y0, y1):
    return L.xz_prism(L.circle_hull([(x, DUCT_Z + dz, r) for (x, dz, r) in DUCT_HULL]), y0, y1)


def _flange_cuts(y0, y1):
    ex, ez, ed = DUCT_EGR
    w, h, r = DUCT_OPEN
    out = [L.xz_prism(L.rect(0.0, DUCT_Z, w, h, r), y0, y1), L.cyl("Y", ed, y1 - y0, (ex, y0, DUCT_Z + ez))]
    return out + [L.cyl("Y", d, y1 - y0, (x, y0, DUCT_Z + dz)) for (x, dz, d) in DUCT_HOLES]


def duct_gasket():
    """WAL100120 – uszczelka kanału dolotowego i kanału spalin EGR (płaska, 1,5 mm)."""
    y0, y1 = DUCT_FACE, DUCT_FACE + DUCT_GASKET_T
    return L.cut(_flange(y0, y1), *_flange_cuts(y0 - 1.0, y1 + 1.0))


def _duct_loft(off):
    """Kanał główny: przejście z prostokąta w okrąg wzdłuż osi DUCT_ST; off = 0 – zewnątrz, 1 – wnętrze (ścianka ze stacji)."""
    pts = [np.array(s[0]) for s in DUCT_ST] + [np.array(SPIGOT_P0)]
    wires = []
    for i, (p, w, h, r, t) in enumerate(DUCT_ST):
        d = pts[i + 1] - pts[i - 1] if i else np.array([0.0, -1.0, 0.0])
        if i == 0:
            d = np.array([0.0, -1.0, 0.0])
        d = d / np.linalg.norm(d)
        xd = np.cross(d, [0.0, 0.0, 1.0])                  # u – poprzecznie (ku −X dla biegu −Y)
        pl = L.custom_plane(p, xd / np.linalg.norm(xd), d)
        o = t * off
        wires.append(L.wire(pl, L.rect(0.0, 0.0, w - 2 * o, h - 2 * o, min(r, h / 2 - 0.2, w / 2 - 0.2) - o)))
    d = np.array(SPIGOT_P1) - np.array(SPIGOT_P0)
    d = d / np.linalg.norm(d)
    xd = np.cross(d, [0.0, 0.0, 1.0])
    dia = (SPIGOT_ID if off else SPIGOT_OD)
    wires.append(L.wire(L.custom_plane(SPIGOT_P0, xd / np.linalg.norm(xd), d), L.rect(0.0, 0.0, dia, dia, dia / 2 - 0.2)))
    return cq.Solid.makeLoft(wires, False)


def spigot_dir():
    d = np.array(SPIGOT_P1) - np.array(SPIGOT_P0)
    return tuple(float(q) for q in d / np.linalg.norm(d))


def _spigot_pt(s):
    """Punkt osi króćca w odległości s od jego końca (s > 0 – na zewnątrz, w przewód)."""
    d = spigot_dir()
    return tuple(SPIGOT_P1[i] + s * d[i] for i in range(3))


def intake_duct():
    """LKB106420L – kanał dolotowy (odlew aluminiowy): kołnierz z otworem prostokątnym i otworem EGR, odnoga spalin
    dołączona z boku, okrągły króciec przewodu, ucho z wkładką gwintowaną M6, boczny króciec z czarną zaślepką."""
    y0, y1 = DUCT_FACE - DUCT_FLANGE_T, DUCT_FACE
    ex, ez, ed = DUCT_EGR
    spig = L.cyl_between(SPIGOT_P0, SPIGOT_P1, SPIGOT_OD)
    bead = L.cyl_between(_spigot_pt(-8.0), _spigot_pt(-4.5), SPIGOT_OD + 2.4)
    egr_pts = [(ex, y0 + 4.0, DUCT_Z + ez), (ex + 2.0, 22.0, DUCT_Z + ez - 1.0), (-34.0, -44.0, 464.5)]
    egr = L.bent_tube(egr_pts, 36.0, None, bend_r=30.0)
    ax, ay, az = DUCT_EAR
    ear = L.cyl("Z", 21.0, az - 446.0, (ax, ay, 446.0))
    web = L.box(-15.0, ax, ay - 5.5, ay + 5.5, 446.0, az - 9.0)
    pb = np.array([-53.0, -103.0, 452.0])                                       # boczny króciec z zaślepką (strona −X)
    pdir = np.array([-0.93, 0.36, 0.0])

    def P(s):
        return tuple(float(q) for q in pb + pdir * s)
    port = [L.cyl_between(P(-14.0), P(6.0), 17.0), L.cyl_between(P(6.0), P(11.0), 15.0), L.cyl_between(P(11.0), P(25.0), 12.5)]
    lug = L.cyl_between((-62.0, -20.0, 470.0), (-86.0, -34.0, 474.0), 14.0)      # nadlew z gwintem na odnodze EGR
    pad = L.box(-34.0, -26.0, -118.0, -112.0, 466.0, 476.5)
    out = _flange(y0, y1)
    for s in (_duct_loft(0), spig, bead, egr, web, ear, *port, lug, pad):       # po kolei: łączenie naraz psuje bryłę (OCCT)
        out = L.fuse(out, s)
    cuts = [_duct_loft(1), L.cyl_between(SPIGOT_P0, _spigot_pt(1.0), SPIGOT_ID), L.bent_tube(egr_pts, ed, None, bend_r=30.0)]
    w, h, r = DUCT_OPEN
    cuts.append(L.xz_prism(L.rect(0.0, DUCT_Z, w, h, r), DUCT_ST[0][0][1] - 0.1, DUCT_FACE + 1.0))
    cuts.append(L.cyl("Y", ed, 12.0, (ex, y0 + 1.0, DUCT_Z + ez)))
    cuts += [L.cyl("Y", d, DUCT_FLANGE_T + 2.0, (x, y0 - 1.0, DUCT_Z + dz)) for (x, dz, d) in DUCT_HOLES]
    cuts += [L.cyl("Y", 19.4, 40.0, (x, y0 - 40.0, DUCT_Z + dz)) for (x, dz, _d) in DUCT_SCREWS]                # miejsce na łby M8
    cuts.append(L.hole_tool(5.2, 16.0, (ax, ay, az), (0, 0, -1), point=False))
    cuts.append(L.cyl_between((-80.0, -30.5, 473.0), (-87.0, -34.6, 474.2), 5.0))
    for s in cuts:
        out = L.cut(out, s)
    return L.drop_slivers(out)


def duct_screw_frames():
    """(oparcie łba, kierunek trzpienia) 2 śrub FS108305L: od przodu, przez kołnierz kanału w ucha czerpni kolektora."""
    return [((x, DUCT_FACE - DUCT_FLANGE_T, DUCT_Z + dz), (0.0, 1.0, 0.0)) for (x, dz, _d) in DUCT_SCREWS]


# ----------------------------------------------------------------------------------------------
# Kolektor dolotowy LKB106700L i uszczelka LKJ100790
# ----------------------------------------------------------------------------------------------
MF_Y0 = E.MANIFOLD_Y                          # przylga głowicy (y)
MG_T = E.MANIFOLD_GASKET_T                    # grubość uszczelki kolektorów – D
MI_Y0 = MF_Y0 + MG_T                          # przylga kolektora
MI_FLANGE_T = 11.0
MI_GROUPS = [(-138.0, -48.0), (48.0, 138.0)]  # zakres x dwóch grup kanałów (cyl. 1–2 i 3–4)
MI_PLENUM = (-143.0, 150.0)                   # komora: zakres x
MI_PROFILE = [(95.0, 374.0), (170.0, 374.0), (177.0, 386.0), (172.0, 443.0), (160.0, 452.0), (95.0, 452.0)]   # przekrój komory (y, z)
MI_PROFILE_R = [8.0, 6.0, 6.0, 7.0, 7.0, 10.0]
MI_WALL = 4.0
HOOD_Y = DUCT_FACE + DUCT_GASKET_T            # przylga czerpni (pod uszczelkę WAL100120)
HOOD_T = 12.0
MI_POSTS = K.CV_SCREWS_REAR                   # słupki pod tylne wkręty osłony silnika
MI_POST_D = 27.0
MI_LOWER = [(x, z) for (x, z) in E.INL_SCREWS + E.INL_STUDS]      # dolny rząd: 4 śruby FT108301ML i 2 szpilki TE108101L (BOM – B)
MI_HALF = [(x, z) for (x, z) in E.EXH_STUDS]                      # otwarte ucha (półksiężyce) przy szpilkach kolektora wydechowego
MI_SEAT_Y = MI_Y0 + E.MANIFOLD_SEAT_T          # oparcie łbów i nakrętek dolnego rzędu (nadlewy ⌀20; M8×30 → 14,5 mm w głowicy) – D
STUD_SET = 14.0                               # długość wkręcenia szpilki TE108101L w głowicę – D


def manifold_gasket():
    """LKJ100790 – uszczelka kolektorów (wspólna dla dolotu i wydechu): 8 okien, 12 otworów śrub/kołków; grubość 1,5 – D."""
    y0, y1 = MF_Y0, MF_Y0 + MG_T
    x0, x1, z0, z1 = E.MANIFOLD_FACE
    plate = L.xz_prism(L.rect((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 2.0, z1 - z0 - 2.0, 7.0), y0, y1)
    cuts = []
    for c in range(1, 5):
        for kind in ("IN", "EX"):
            xo, zo = H.port_exit(c, kind)
            w, h, r = E.PORT_MOUTH[kind]
            cuts.append(L.xz_prism(L.rect(xo, zo, w + 1.0, h + 1.0, r + 0.5), y0 - 1.0, y1 + 1.0))
    for (x, z) in E.EXH_STUDS + E.EXH_SCREWS + MI_LOWER:
        cuts.append(L.cyl("Y", 9.0, MG_T + 2.0, (x, y0 - 1.0, z)))
    for x in (-181.0, 0.0, 181.0):                                              # wycięcia między oknami (góra/dół)
        cuts.append(L.cyl("Y", 16.0, MG_T + 2.0, (x, y0 - 1.0, z1 - 1.0)))
    return L.cut(plate, *cuts)


def _runner(x0, x1, off):
    """Grupa kanałów: ćwiartka walca eliptycznego od spodu komory do kołnierza; off – odsunięcie do wnętrza."""
    cy, cz, a, b = 88.0, 386.0, 85.0 - off, 126.0 - off
    segs = L.ellipse_arcs(cy, cz, a, b, 0.0, math.pi / 2, 3)                    # łuki styczne – gładki zarys i czyste zaokrąglenia
    ya, zt = MI_Y0 + (0.0 if off == 0 else -1.0), 400.0
    yw = 95.0 + off
    zf = 308.0 - off
    top = [(cy + a, zt), (yw, zt), (yw, zf + 10.0), (yw - 7.0, zf), (ya, zf), (ya, cz - b)]
    pts = [segs[-1][3]] + top + [segs[0][1]]
    segs += [("L", pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    s = L.yz_prism(segs, x0 + off, x1 - off)
    return s


def _plenum(off):
    x0, x1 = MI_PLENUM
    body = L.yz_prism(L.rpoly([(y + (off if y < 120 else -off), z + (off if z < 400 else -off)) for (y, z) in MI_PROFILE],
                              [max(r - off, 2.0) for r in MI_PROFILE_R]), x0 + off, x1 - off)
    plan = L.xy_prism(L.rect((x0 + x1) / 2, 135.0, x1 - x0 - 2 * off, 90.0 - 2 * off, 20.0 - off), 360.0, 470.0)
    return body.intersect(plan)


def _hood(off):
    """Czerpnia: przejście od prostokątnego wlotu (przylga czerpni) do grzbietu komory."""
    w, h, r = DUCT_OPEN
    ya = HOOD_Y + 2.0 if off == 0 else HOOD_Y - 1.0
    wa, ha, ra = (w + 9.0, h + 9.0, r + 4.0) if off == 0 else (w, h, r)
    a = L.wire(L.plane("XZ", (0.0, ya, 0.0)), L.rect(0.0, DUCT_Z, wa, ha, ra))
    b = L.wire(L.plane("XZ", (0.0, 128.0 - off, 0.0)), L.rect(1.0, 459.0, 104.0 - 2 * off, 42.0 - 2 * off, 12.0 - off))
    c = L.wire(L.plane("XZ", (0.0, 162.0 - off, 0.0)), L.rect(2.0, 447.0, 122.0 - 2 * off, 16.0 - 2 * min(off, 3.0), 6.0 - off * 0.5))
    return cq.Solid.makeLoft([a, b, c], False)


def inlet_manifold():
    """LKB106700L – kolektor dolotowy (odlew aluminiowy) z czerpnią pod kanał LKB106420L i słupkami osłony silnika."""
    t = MI_FLANGE_T
    adds = [_plenum(0.0), _hood(0.0)]
    cuts = []
    for (x0, x1) in MI_GROUPS:
        run = _runner(x0, x1, 0.0)
        try:                                                                    # zaokrąglone boki ćwiartki walca
            es = [e for f in run.Faces() if abs(f.normalAt().x) > 0.99 for e in f.Edges() if e.geomType() != "LINE"]
            soft = cq.Workplane().add(run).newObject(es).fillet(7.0).val()
            run = soft if soft.isValid() and len(soft.Solids()) == 1 else run
        except Exception:  # noqa: BLE001
            pass
        adds.append(run)
        cuts.append(_runner(x0, x1, MI_WALL))
        adds.append(L.xz_prism(L.circle_hull([(x0 + 5.0, 266.0, 8.0), (x1 - 5.0, 266.0, 8.0), (x0 + 5.0, 304.0, 8.0), (x1 - 5.0, 304.0, 8.0)]),
                               MI_Y0, MI_Y0 + t))
        for (x, z) in MI_LOWER:                                                 # osobne ucha dolnego rzędu (między nimi miejsce na półki wydechu)
            if x0 < x < x1:
                adds.append(L.xz_prism(L.circle_hull([(x, z, 9.4), (x, 268.0, 11.0)]), MI_Y0, MI_Y0 + t))
    for (x, z) in MI_HALF:                                                      # otwarte ucha przy szpilkach wydechu
        gx = min((q for g in MI_GROUPS for q in g), key=lambda q: abs(q - x))
        d = 1.0 if gx in [g[0] for g in MI_GROUPS] else -1.0                    # kierunek ku środkowi grupy
        adds.append(L.xz_prism(L.circle_hull([(x, z, 11.0), (x + d * 16.0, z, 11.0)]), MI_Y0, MI_SEAT_Y))
        cuts.append(L.cyl("Y", 10.0, 40.0, (x, MI_Y0 - 1.0, z)))
        cuts.append(L.cyl("Y", 19.0, 40.0, (x, MI_SEAT_Y, z)))                  # miejsce na tulejkę LKS100150L i nakrętkę
    for (x, z) in MI_LOWER:
        adds.append(L.cyl("Y", 20.0, MI_SEAT_Y - MI_Y0, (x, MI_Y0, z)))
        cuts.append(L.cyl("Y", 9.0, 60.0, (x, MI_Y0 - 1.0, z)))
        cuts.append(L.cyl("Y", 18.6, 70.0, (x, MI_SEAT_Y, z)))                  # dostęp do łba / nakrętki
    # żebra na tylnej ściance komory
    x0, x1 = MI_PLENUM
    yb0, yb1 = MI_PROFILE[2], MI_PROFILE[3]
    for k in range(8):
        z = 389.0 + 7.2 * k
        y = yb0[0] + (yb1[0] - yb0[0]) * (z - yb0[1]) / (yb1[1] - yb0[1])
        adds.append(L.box(x0 + 14.0, x1 - 14.0, y - 2.0, y + 1.6, z - 1.7, z + 1.7))
    # słupki osłony silnika, ucha czerpni, podstawki ze śrubami, korek, ucho pod komorą
    for (x, y) in MI_POSTS:
        adds.append(L.cyl("Z", MI_POST_D, K.CV_POST_Z - 430.0, (x, y, 430.0)))
        cuts.append(L.hole_tool(5.2, 20.0, (x, y, K.CV_POST_Z), (0, 0, -1), point=False))
    w, h, r = DUCT_OPEN
    lugs = [(x, DUCT_Z + dz, 10.0) for (x, dz, _d) in DUCT_SCREWS]
    adds.append(L.xz_prism(L.circle_hull([(sx * (w / 2 - 5.0), DUCT_Z + sz * (h / 2 - 5.0), 10.0) for sx in (-1, 1) for sz in (-1, 1)] + lugs),
                           HOOD_Y, HOOD_Y + HOOD_T))
    for (x, z, rr) in lugs:
        adds.append(L.cyl("Y", 2 * rr, 24.0, (x, HOOD_Y, z)))
    for x in (20.0, -30.0):
        adds.append(L.box(x - 9.0, x + 9.0, 150.0, 168.0, 440.0, 461.0))
        adds.append(L.cyl("Y", 5.0, 9.0, (x, 167.0, 455.0)))
    adds.append(L.cyl("X", 27.0, 12.0, (x0 - 6.0, 128.0, 428.0)))
    adds.append(L.cyl("X", 23.0, 5.0, (x0 - 11.0, 128.0, 428.0)))
    adds.append(L.box(-26.0, 6.0, 97.0, 120.0, 366.0, 376.0))
    cuts += X.flange_clearance(1.0, MI_Y0 - 1.0, MI_SEAT_Y + 1.0)               # szczelina 1 mm do kołnierzy kolektora wydechowego
    out = L.fuse(*adds)
    cuts += [_plenum(MI_WALL), _hood(MI_WALL)]
    cuts.append(L.box(-40.0, 42.0, 106.0, 150.0, 440.0, 455.0))                 # przelot czerpnia → komora
    for c in range(1, 5):
        xo, zo = H.port_exit(c, "IN")
        pw, ph, pr = E.PORT_MOUTH["IN"]
        cuts.append(L.xz_prism(L.rect(xo, zo, pw, ph, pr), MI_Y0 - 1.0, MI_Y0 + t + 8.0))
    for (x, dz, _d) in DUCT_SCREWS:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 19.0, (x, HOOD_Y, DUCT_Z + dz), (0, 1, 0)))
    cuts.append(L.xy_prism(L.poly(L.hex_outline(10.0)), 0.0, 5.0).rotate(Vec(0, 0, 0), Vec(0, 1, 0), 90.0).translate(Vec(x0 - 11.5, 128.0, 428.0)))
    cuts.append(L.cyl("Z", 7.0, 14.0, (-16.0, 104.0, 364.0)))
    return L.drop_slivers(L.cut(out, *cuts))


def manifold_fix_frames():
    """Złącza dolotu: [(oparcie łba, kierunek)] 4 śrub FT108301ML oraz [(x, z)] 2 szpilek TE108101L."""
    return [((x, MI_SEAT_Y, z), (0.0, -1.0, 0.0)) for (x, z) in E.INL_SCREWS], list(E.INL_STUDS)


# ----------------------------------------------------------------------------------------------
# Przewód dolotowy PNH101720 i opaski
# ----------------------------------------------------------------------------------------------
HOSE_OD, HOSE_ID = 64.0, SPIGOT_OD
HOSE_INSERT = 20.0                            # długość przewodu na króćcu (kończy się przed uchem śruby osłony) – D
HOSE_CORNER_Y = -266.0                        # przewód przed osłoną silnika (zdjęcie właściciela, ±20 mm) – D
HOSE_END = (228.0, -266.0, 384.0)
HOSE_BEND = 58.0
HOSE_CLIP_S = -14.0                           # opaska na króćcu (odległość od jego końca)


def intake_hose():
    """PNH101720 – przewód gumowy chłodnica powietrza doładowującego → kanał dolotowy: od króćca przez łukowe wycięcie osłony
    i łagodnym łukiem w stronę skrzyni biegów (+X). Dalszy odcinek do chłodnicy powietrza niezamodelowany (koniec swobodny)."""
    corner = _spigot_pt((HOSE_CORNER_Y - SPIGOT_P1[1]) / spigot_dir()[1])         # na przedłużeniu osi króćca
    pts = [_spigot_pt(-HOSE_INSERT), corner, HOSE_END]
    body = L.bent_tube(pts, HOSE_OD, HOSE_ID, bend_r=HOSE_BEND)
    p0, p1 = np.array(HOSE_END), np.array(corner)
    d = (p0 - p1) / np.linalg.norm(p0 - p1)
    cuff = L.cut(L.cyl_between(tuple(p0 - d * 34.0), tuple(p0), HOSE_OD + 3.0), L.cyl_between(tuple(p0 - d * 36.0), tuple(p0 + d), HOSE_OD - 1.0))
    bead = L.cyl_between(_spigot_pt(-8.4), _spigot_pt(-4.1), SPIGOT_OD + 2.6)      # rozepchnięcie na zgrubieniu króćca
    return L.cut(L.fuse(body, cuff), bead)


def hose_clip_frame():
    """(środek, oś, kierunek obudowy ze śrubą) opaski na króćcu kanału: śruba z boku (−X), z dala od osłony silnika i przewodów wtryskowych."""
    return _spigot_pt(HOSE_CLIP_S), spigot_dir(), (-1.0, 0.0, -0.15)


def hose_clip(d, w=12.0, box=(16.0, 9.0)):
    """Opaska zaciskowa ślimakowa na przewód ⌀d (oś Z, środek w 0): taśma, obudowa ze śrubą ślimakową (łeb sz. 7) u góry (+Y)."""
    r = d / 2
    band = L.tube("Z", d + 1.8, d + 0.1, w, (0, 0, -w / 2))
    bl, bh = box
    hx = L.xz_prism(L.rect(0.0, 0.0, bl, w + 2.0, 1.5), r + 0.3, r + 0.3 + bh * 0.45)
    drum = L.cyl("X", bh, bl, (-bl / 2, r + 0.3 + bh * 0.5, 0.0))
    head = L.yz_prism(L.poly(L.hex_outline(7.0, r + 0.3 + bh * 0.5, 0.0)), bl / 2 - 0.5, bl / 2 + 5.0)
    tail = L.xz_prism(L.rect(-bl / 2 - 6.0, 0.0, 14.0, w, 2.0), r + 0.9, r + 1.8)
    return L.cut(L.fuse(band, hx, drum, head, tail), L.cyl("Z", d + 0.1, w + 6.0, (0, 0, -w / 2 - 3.0)))


# ----------------------------------------------------------------------------------------------
# Odpowietrzenie pokrywy wałka: przewód ERR6161, opaski PYC101400, zawór podciśnienia LLN100140L
# ----------------------------------------------------------------------------------------------
BH_OD, BH_ID = 26.0, K.BREATHER_OD
VALVE_POS = (320.0, 296.0, 497.0)             # środek zaworu wg zdjęcia właściciela (±30 mm) – D
VALVE_R, VALVE_H = 31.0, 22.0
VALVE_SPIGOT_R = 52.0                         # koniec bocznego króćca od osi zaworu
_vd = np.array([-0.80, -0.60, 0.0])           # kierunek bocznego króćca (ku silnikowi)


def _valve_pt(r):
    return tuple(float(q) for q in np.array(VALVE_POS) + _vd * r)


BH_PTS = [(K.BREATHER_PORT[0], K.BREATHER_PORT[1] - 19.0, K.BREATHER_PORT[2]), (K.BREATHER_PORT[0], 60.0, 445.0), (72.0, 94.0, 468.5),
          (74.0, 158.0, 474.0), (162.0, 168.0, 480.0), _valve_pt(82.0), _valve_pt(VALVE_SPIGOT_R - 18.0)]   # wzdłuż tylnej krawędzi osłony (zdjęcie)


def breather_hose():
    """ERR6161 – przewód odpowietrzenia: króciec pokrywy wałka → nad komorą kolektora (między czerpnią a słupkiem osłony)
    → zawór LLN100140L przy przewodzie powietrza (trasa D)."""
    body = L.bent_tube(BH_PTS, BH_OD, BH_ID, bend_r=60.0)
    x, y, z = K.BREATHER_PORT
    cut = L.cyl("Y", K.BREATHER_BEAD + 0.2, 5.4, (x, y - 5.4, z))
    q0, q1 = _valve_pt(VALVE_SPIGOT_R - 5.4), _valve_pt(VALVE_SPIGOT_R + 0.1)
    return L.cut(body, cut, L.cyl_between(q0, q1, K.BREATHER_BEAD + 0.2))


def breather_clip():
    """PYC101400 – opaska sprężynująca przewodu odpowietrzenia (taśma z 2 uszkami; oś Z, środek w 0) – kształt D."""
    r = BH_OD / 2
    band = L.tube("Z", BH_OD + 2.2, BH_OD + 0.1, 11.0, (0, 0, -5.5))
    ears = [L.box(-1.2 + dx, 1.2 + dx, r + 0.3, r + 9.0, -4.0 + dz, 4.0 + dz) for (dx, dz) in ((-3.2, 0.0), (3.2, 0.0))]
    return L.cut(L.fuse(band, *ears), L.cyl("Z", BH_OD + 0.1, 14.0, (0, 0, -7.0)))


def depression_valve():
    """LLN100140L – zawór regulacji podciśnienia w skrzyni korbowej: okrągła puszka z pokrywą, króciec boczny (przewód
    ERR6161) i dolny (przewód powietrza) – układ wg zdjęcia sprzedawcy C, wymiary D."""
    x, y, z = VALVE_POS
    r, h = VALVE_R, VALVE_H
    body = L.revolve([(0.0, -h / 2), (r - 5.0, -h / 2), (r - 2.0, -h / 2 + 3.0), (r - 2.0, 2.0), (r, 3.0), (r, 6.0), (r - 1.0, 7.0), (r - 1.0, h / 2 - 2.0),
                      (r - 3.0, h / 2), (13.0, h / 2), (12.0, h / 2 - 1.0), (0.0, h / 2 - 1.0)]).translate(Vec(x, y, z))
    zc = z - 3.0
    od, idd, bd = K.BREATHER_OD, K.BREATHER_ID, K.BREATHER_BEAD
    s0, s1 = _valve_pt(r - 8.0), _valve_pt(VALVE_SPIGOT_R)
    side = L.cyl_between(s0, s1, od)
    bead = L.cyl_between(_valve_pt(VALVE_SPIGOT_R - 5.0), _valve_pt(VALVE_SPIGOT_R - 2.0), bd)
    low = L.cyl("Z", 24.0, 30.0, (x + 4.0, y, zc - 38.0))
    lowb = L.cyl("Z", 27.0, 3.5, (x + 4.0, y, zc - 36.0))
    out = L.fuse(body, side, bead, low, lowb)
    return L.cut(out, L.cyl_between(_valve_pt(r - 12.0), _valve_pt(VALVE_SPIGOT_R + 1.0), idd), L.cyl("Z", 19.0, 34.0, (x + 4.0, y, zc - 39.0)))


def breather_clip_frames():
    """[(środek, oś, kierunek uszek)] opasek przewodu ERR6161: na króćcu pokrywy i na zaworze (uszka do góry)."""
    x, y, z = K.BREATHER_PORT
    up = (0.0, 0.0, 1.0)
    return [((x, y - 12.0, z), (0.0, 1.0, 0.0), up), (_valve_pt(VALVE_SPIGOT_R - 11.5), tuple(float(q) for q in _vd), up)]
