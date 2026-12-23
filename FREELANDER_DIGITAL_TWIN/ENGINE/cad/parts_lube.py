"""Układ smarowania silnika L-Series (20T2N) – bryły szczegółowe (status D, o ile nie podano inaczej).

Obieg oleju przyjęty w modelu (ZAŁOŻENIE konstrukcyjne, nie odczyt z dokumentacji fabrycznej):
miska → smok ERR6229 → gniazdo w nadlewie bloku pod pokrywą łożyska nr 1 → poziomy kanał ssawny → wnęka ssawna
w czole bloku (strona +Y) → pompa gerotorowa (wirnik wewnętrzny na płaskach czopu wału) → nerka tłoczna w dnie
gniazda obudowy (strona −Y) → kanał do pierścienia wlotowego filtra → filtr ERR5542 → króciec CAM5331L → kanał do
gniazda termostatu oleju → rura ERR7141L → chłodnica PBC101260 (olej w przestrzeni między płaszczem a rurą
wewnętrzną z cieczą chłodzącą) → rura ERR7140L → gniazdo w żebrze kanału głównego bloku → kanał główny (dysze
chłodzenia tłoków) → czoło kanału → gniazdo w obudowie pompy → włącznik ciśnienia oleju NUC10003.
Zawór redukcyjny (WZX1917) upuszcza nadmiar z kanału tłocznego do skrzyni korbowej. Obejście chłodnicy przez
termostat nie jest zamodelowane.

Kierunek obrotu wału: dodatni wokół +X (od +Y ku +Z) = zgodnie z ruchem wskazówek zegara patrząc od strony
rozrządu – spójny z układem paska rozrządu (napinacz po stronie luźnej +Y). Stąd ssanie po +Y, tłoczenie po −Y.
"""
from __future__ import annotations

import math

import cadquery as cq

import cadlib as L
import engine_layout as E
import fasteners as F
import parts_core as C

Vec = cq.Vector

X0 = E.BLOCK_X0                       # −224: czoło bloku
GASKET_T = 0.4                        # uszczelka LVG10005
PF = X0 - E.OILPUMP_T                 # −244: czoło obudowy pompy
PB = X0 - GASKET_T                    # −224,4: tył obudowy (na uszczelce)

# ---- Gerotor (D): wirnik wewnętrzny N = 8 zębów, zewnętrzny 9 rolek łukowych ----
GN, GE, GR, GRC = 8, 3.0, 40.0, 9.0   # liczba zębów, mimośród, promień osi rolek, promień rolki
GCLR = 0.04                           # luz międzyzębny: zarys wirnika wewnętrznego odsunięty o 0,04 mm
ROTOR_T = 10.5
ROTOR_X = (X0 - 0.05 - ROTOR_T, X0 - 0.05)      # −234,55 … −224,05 (luz osiowy 0,05 + 0,05)
POCKET_X = ROTOR_X[0] - 0.05                    # dno gniazda wirników
OUTER_OD = 92.0
OUTER_ROOT_R = 37.5                   # promień den między rolkami (ząb wewn. sięga 34 + 3 = 37 od osi zewn.)
O2 = (0.0, GE)                        # oś wirnika zewnętrznego (y, z): przesunięta o mimośród ku +Z
POCKET_D = OUTER_OD + 0.2
SEAL_D, SEAL_OD, SEAL_W = 45.0, 60.0, E.FRONT_SEAL_W   # WZX1915 (D): warga na piaście ⌀45 koła zębatego wału
FLAT_HALF = 19.1                      # połowa wymiaru pod klucz otworu wirnika (płaski czopu ±19)
OUTLET_KIDNEY = (32.5, 38.0, 110.0, 250.0)      # nerka tłoczna w dnie gniazda (r0, r1, φ0, φ1)

# ---- Obudowa: gniazdo filtra (płat −Y), termostat, włącznik ciśnienia, zawór redukcyjny (D) ----
LOBE = dict(x0=-291.0, x1=-212.0, y0=-116.0, y1=-93.5, z0=-33.0, z1=48.0)
LOBE_REAR = dict(y1=-96.0, z0=26.0)   # część płata za płaszczyzną uszczelki (gniazdo rury) – nad wybrzuszeniem bloku
FILTER_C = (E.OILFILTER_POS[0], E.OILFILTER_POS[2])       # (x, z) osi filtra
FILTER_FACE_Y = E.OILFILTER_POS[1]                         # −117: czoło pierścienia gniazda
THERMO_YZ = (-104.0, 34.0)            # oś gniazda termostatu (wzdłuż X)
THERMO_X = (-293.0, -226.0)           # od czoła nadlewu korka do dna
FEED_PORT_X = (-224.0, LOBE["x1"])    # gniazdo rury ERR7141L (⌀10,2, oring) w tylnej ścianie płata
SWITCH_POS = (-234.0, -103.0, 70.0)   # czoło gniazda włącznika ciśnienia (oś −Y)
GALLERY_PORT = C.GALLERY              # (y, z) gniazdo czoła kanału głównego w tylnej ścianie obudowy
RELIEF_POS = (-234.0, -68.0)          # (x, y) osi zaworu redukcyjnego (pionowa)
RELIEF_Z = (-62.0, -2.0)              # od czoła nadlewu korka do kanału tłocznego


def world(shape, pos=(0.0, 0.0, 0.0), eul=(0.0, 0.0, 0.0)):
    s = shape
    for ax, a in zip(("X", "Y", "Z"), eul):
        if abs(a) > 1e-12:
            s = s.rotate(Vec(0, 0, 0), Vec(*{"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[ax]), a)
    return s.translate(Vec(*pos))


def seat(shape, pt, into):
    """Śruba/wkręt (łeb w +Z, trzpień w −Z, oparcie w z = 0) → oparcie w pt, trzpień w kierunku 'into'."""
    return L.frame_to(shape, pt, tuple(-c for c in into))


def _sector(r0, r1, a0, a1, cy=0.0, cz=0.0, n=24):
    return C._kidney(r0, r1, a0, a1, cy, cz, n)


# ----------------------------------------------------------------------------------------------
# Gerotor
# ----------------------------------------------------------------------------------------------
def gerotor_inner_profile(step=0.5):
    """Zarys wirnika wewnętrznego: obwiednia (ekwidystanta do wewnątrz o GRC + luz) epitrochoidy osi rolek
    C(u) = (R cos u + e cos 9u, R sin u + e sin 9u) – w układzie wirnika wewnętrznego, oś lokalna p → +Z.
    Punkty rozłożone co 'step' mm długości łuku (strzałka cięciwy przy dnie zęba R≈9: 0,5²/72 ≈ 0,004 mm < luz)."""
    fine = _gerotor_raw(GN * 2000)
    seg = [math.dist(fine[i], fine[(i + 1) % len(fine)]) for i in range(len(fine))]
    total = sum(seg)
    n = int(total / step)
    out, acc, j = [], 0.0, 0
    for k in range(n):
        target = k * total / n
        while acc + seg[j] < target:
            acc += seg[j]
            j += 1
        t = (target - acc) / seg[j]
        a, b = fine[j], fine[(j + 1) % len(fine)]
        out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def _gerotor_raw(M):
    pts = []
    for k in range(M):
        u = 2 * math.pi * k / M
        cx = GR * math.cos(u) + GE * math.cos((GN + 1) * u)
        cy = GR * math.sin(u) + GE * math.sin((GN + 1) * u)
        dx = -GR * math.sin(u) - (GN + 1) * GE * math.sin((GN + 1) * u)
        dy = GR * math.cos(u) + (GN + 1) * GE * math.cos((GN + 1) * u)
        nl = math.hypot(dx, dy)
        p, q = cx - (GRC + GCLR) * dy / nl, cy + (GRC + GCLR) * dx / nl
        pts.append((-q, p))
    return pts


def oil_pump_inner_rotor():
    """Wirnik wewnętrzny (część LPF101200): 8 zębów, otwór ⌀45 z dwoma płaskami ±19,1 (napęd od wału)."""
    body = L.yz_prism(gerotor_inner_profile(), ROTOR_X[0], ROTOR_X[1])
    bore = L.cyl("X", 45.1, ROTOR_T + 2, (ROTOR_X[0] - 1, 0, 0)).intersect(
        L.box(ROTOR_X[0] - 2, ROTOR_X[1] + 2, -30, 30, -FLAT_HALF, FLAT_HALF))
    body = L.cut(body, bore)
    return L.cut(body, L.cyl("X", 3.0, 0.6, (ROTOR_X[0] - 0.1, -24.0, 0.0)))   # znak montażowy (kropka) na czole


def oil_pump_outer_rotor():
    """Wirnik zewnętrzny (część LPF101200) w układzie własnym (oś w 0,0): pierścień ⌀92 z 9 rolkami łukowymi
    R9 na promieniu 40; rolka nr 0 w kierunku +Z (położenie montażowe przy kącie wału 0°)."""
    ring = L.tube("X", OUTER_OD, 2 * OUTER_ROOT_R, ROTOR_T, (ROTOR_X[0], 0, 0))
    pins = []
    for k in range(GN + 1):
        a = 2 * math.pi * k / (GN + 1)
        pins.append(L.cyl("X", 2 * GRC, ROTOR_T, (ROTOR_X[0], -GR * math.sin(a), GR * math.cos(a))))
    body = L.fuse(ring, *pins).intersect(L.cyl("X", OUTER_OD, ROTOR_T + 2, (ROTOR_X[0] - 1, 0, 0)))
    return L.cut(body, L.cyl("X", 3.0, 0.6, (ROTOR_X[0] - 0.1, 0.0, 42.0)))   # znak montażowy


OUTER_ROTOR_POS = (0.0, O2[0], O2[1])
OUTER_ROTOR_RATIO = GN / (GN + 1)     # prędkość wirnika zewnętrznego względem wału (8/9)


# ----------------------------------------------------------------------------------------------
# Obudowa pompy (pokrywa przednia bloku) LPF101200
# ----------------------------------------------------------------------------------------------
def _housing_circles():
    c = [(O2[0], O2[1], POCKET_D / 2 + 4.5), (0.0, 0.0, 36.0)]
    c += [(y, z, 7.5) for (y, z) in E.OILPUMP_BOLTS_M6]
    c += [(*E.OILPUMP_BOLT_M6X40, 7.5), (*E.OILPUMP_BOLT_M10, 10.0)]
    c += [(y, z, 7.5) for (y, z) in E.OILPUMP_DOWELS]
    c += [(GALLERY_PORT[0], GALLERY_PORT[1] + 2.0, 14.0)]
    return c


def housing_outline():
    return L.circle_hull(_housing_circles())


def _lobe():
    g = LOBE
    lobe = L.box(g["x0"], g["x1"], g["y0"], g["y1"], g["z0"], g["z1"])
    lobe = L.try_fillet(lobe, "|Y", 8.0)
    r = LOBE_REAR
    lobe = L.cut(lobe, L.box(PB, g["x1"] + 1, g["y0"] - 1, g["y1"] + 1, g["z0"] - 1, r["z0"]),          # luz do bloku
                 L.box(PB, g["x1"] + 1, r["y1"], g["y1"] + 1, g["z0"] - 1, g["z1"] + 1))
    return lobe


def oil_pump_housing():
    """LPF101200 – obudowa pompy oleju = pokrywa przednia bloku (stop Al): gniazdo wirników, gniazdo
    uszczelniacza WZX1915, nerka tłoczna, płat −Y z gniazdem filtra, gniazdem termostatu i gniazdem rury do
    chłodnicy, gniazdo włącznika ciśnienia na czole kanału głównego, gniazdo zaworu redukcyjnego, 3 nadlewy
    zaczepów osłony zewnętrznej dolnej, otwory 9 śrub i 2 kołków."""
    body = L.yz_prism(housing_outline(), PF, PB)
    clip = L.yz_prism(L.circle_hull(E.front_cover_circles()), PF, PB).intersect(L.box(PF - 1, PB + 1, -200, 200, -200, 92.0))
    adds = [clip, _lobe()]
    for p in E.FCOVER_LOWER_LUGS:                                                     # nadlewy zaczepów osłony
        adds.append(L.cyl("X", 12.0, 6.0, (E.FCOVER_LUG_FACE, p[0], p[1])))
    tx, ty = THERMO_X[0], THERMO_YZ
    adds.append(L.cyl("X", 28.0, 8.0, (tx, ty[0], ty[1])))                            # nadlew korka termostatu
    sx, sy, sz = SWITCH_POS
    adds.append(L.cyl("Y", 19.0, sy - (-84.0) if sy > -84.0 else -84.0 - sy, (sx, sy, sz)))  # nadlew włącznika ciśnienia
    rx, ry = RELIEF_POS
    adds.append(L.cyl("Z", 19.0, RELIEF_Z[1] - RELIEF_Z[0], (rx, ry, RELIEF_Z[0])))   # nadlew gniazda zaworu (na całej długości)
    fx, fz = FILTER_C
    adds.append(L.cyl("Y", 76.0, 2.0, (fx, FILTER_FACE_Y, fz)))                       # pierścień gniazda filtra
    body = L.fuse(body, *adds)

    cuts = []
    # gniazdo uszczelniacza i przejście wału
    cuts.append(L.revolve([(0, PF - 1), (SEAL_OD / 2 + 1.0, PF - 1), (SEAL_OD / 2 + 1.0, PF), (SEAL_OD / 2, PF + 1.0),
                           (SEAL_OD / 2, PF + SEAL_W), (0, PF + SEAL_W)], axis="X"))
    cuts.append(L.cyl("X", 47.0, POCKET_X - (PF + SEAL_W) + 1, (PF + SEAL_W - 0.5, 0, 0)))
    # gniazdo wirników (mimośrodowe) i nerka tłoczna
    cuts.append(L.cyl("X", POCKET_D, PB - POCKET_X + 1, (POCKET_X, *O2)))
    r0, r1, a0, a1 = OUTLET_KIDNEY
    cuts.append(L.yz_prism(_sector(r0, r1, a0, a1), POCKET_X - 5.0, POCKET_X + 0.5))
    # kanał tłoczny: nerka → pierścień wlotowy filtra
    fx, fz = FILTER_C
    cuts.append(L.cyl_between((-236.5, -36.0, 0.0), (-237.0, FILTER_FACE_Y + 2.0, -2.0), 8.0))
    # gniazdo filtra: gwint M20×1,5 króćca, pierścień wlotowy
    cuts.append(L.tapped_hole_tool(20.0, 1.5, 18.0, (fx, FILTER_FACE_Y, fz), (0, 1, 0)))
    cuts.append(L.cut(L.cyl("Y", 54.0, 3.0, (fx, FILTER_FACE_Y - 0.1, fz)), L.cyl("Y", 32.0, 4.0, (fx, FILTER_FACE_Y - 1, fz))))
    # wyjście z filtra (króciec) → gniazdo termostatu → gniazdo rury do chłodnicy
    cuts.append(L.cyl_between((fx, -104.0, fz), (fx, -104.0, THERMO_YZ[1] + 2.0), 8.0))
    cuts.append(L.cyl("X", 14.0, THERMO_X[1] - THERMO_X[0] + 1, (THERMO_X[0] - 1, *THERMO_YZ)))
    cuts.append(L.tapped_hole_tool(18.0, 1.5, 12.0, (THERMO_X[0], *THERMO_YZ), (1, 0, 0)))
    cuts.append(L.cyl("X", 8.0, FEED_PORT_X[0] - THERMO_X[1] + 1, (THERMO_X[1] - 0.5, *THERMO_YZ)))
    cuts.append(L.hole_tool(10.2, 12.0, (FEED_PORT_X[1], *THERMO_YZ), (-1, 0, 0), point=False))
    # czoło kanału głównego → włącznik ciśnienia
    gy, gz = GALLERY_PORT
    cuts.append(L.hole_tool(10.0, PB - (-238.0), (PB, gy, gz), (-1, 0, 0)))
    cuts.append(L.tapped_hole_tool(14.0, 1.5, 17.0, (sx, sy, sz), (0, 1, 0)))
    # zawór redukcyjny: gniazdo pionowe od korka do kanału tłocznego, spust do skrzyni korbowej
    cuts.append(L.cyl("Z", 14.0, RELIEF_Z[1] - RELIEF_Z[0], (rx, ry, RELIEF_Z[0])))
    cuts.append(L.tapped_hole_tool(16.0, 1.5, 12.0, (rx, ry, RELIEF_Z[0]), (0, 0, 1)))
    cuts.append(L.cyl("X", 8.0, PB - rx + 1, (rx, *C.SPILL_YZ)))
    # śruby i kołki
    for (y, z) in E.OILPUMP_BOLTS_M6 + [E.OILPUMP_BOLT_M6X40]:
        cuts.append(L.cyl("X", 6.6, E.OILPUMP_T + 2, (PF - 1, y, z)))
    cuts.append(L.cyl("X", 10.5, E.OILPUMP_T + 2, (PF - 1, *E.OILPUMP_BOLT_M10)))
    for (y, z) in E.OILPUMP_DOWELS:
        cuts.append(L.hole_tool(8.0, 7.0, (PB, y, z), (-1, 0, 0), point=False))
    for p in E.FCOVER_LOWER_LUGS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (E.FCOVER_LUG_FACE, p[0], p[1]), (1, 0, 0)))
    cuts.append(_front_pockets())
    return L.drop_slivers(L.cut(body, *cuts))


FRONT_POCKET_DEPTH = 5.0


def _front_pockets():
    """Odlewnicze wnęki odciążające w czole obudowy (głęb. 5 mm) z żebrami promieniowymi do nadlewów śrub;
    omijają kanały, gniazda i pas uszczelki osłony – D."""
    circ = _housing_circles()
    inner = L.circle_hull([(y, z, r - 4.0) for (y, z, r) in circ if r > 6.0])
    slab = L.yz_prism(inner, PF - 1.0, PF + FRONT_POCKET_DEPTH)
    keep = [L.cyl("X", 2 * (POCKET_D / 2 + 7.5), 20.0, (PF - 5, *O2))]
    bosses = [(y, z) for (y, z) in E.OILPUMP_BOLTS_M6] + [E.OILPUMP_BOLT_M6X40, E.OILPUMP_BOLT_M10] + list(E.OILPUMP_DOWELS)
    for (y, z) in bosses:
        keep.append(L.cyl("X", 2 * 10.5, 20.0, (PF - 5, y, z)))
        keep.append(L.yz_prism(L.slot(O2, (y, z), 2.5), PF - 5, PF + 15))
    for p in E.FCOVER_LOWER_LUGS:
        keep.append(L.cyl("X", 18.0, 20.0, (PF - 5, p[0], p[1])))
    keep.append(L.box(PF - 5, PF + 15, -200.0, -80.0, -200.0, 200.0))                 # płat filtra, kanał główny
    keep.append(L.box(PF - 5, PF + 15, -125.0, -25.0, -14.0, 10.0))                   # kanał tłoczny
    keep.append(L.box(PF - 5, PF + 15, RELIEF_POS[1] - 10.0, RELIEF_POS[1] + 10.0, -80.0, 8.0))   # zawór redukcyjny
    cov = E.front_cover_circles()                                                     # pas przylgi uszczelki osłony dolnej
    band = L.cut(L.yz_prism(L.circle_hull(cov), PF - 5, PF + 15),
                 L.yz_prism(L.circle_hull([(y, z, r - 7.0) for (y, z, r) in cov]), PF - 6, PF + 16))
    keep.append(band.intersect(L.box(PF - 5, PF + 15, -200, 200, -200, 96.0)))
    return L.cut(slab, *keep)


def oil_pump_gasket():
    """LVG10005 – uszczelka pompy oleju (0,4 mm) – zarys = zarys obudowy (bez płata filtra)."""
    g = L.yz_prism(housing_outline(), PB, X0)
    holes = [L.cyl("X", POCKET_D, 2.0, (PB - 0.5, *O2)), L.cyl("X", 47.0, 2.0, (PB - 0.5, 0, 0))]
    holes += [L.cyl("X", 6.6, 2.0, (PB - 0.5, y, z)) for (y, z) in E.OILPUMP_BOLTS_M6 + [E.OILPUMP_BOLT_M6X40]]
    holes += [L.cyl("X", 10.5, 2.0, (PB - 0.5, *E.OILPUMP_BOLT_M10))]
    holes += [L.cyl("X", 8.2, 2.0, (PB - 0.5, y, z)) for (y, z) in E.OILPUMP_DOWELS]
    holes += [L.cyl("X", 10.0, 2.0, (PB - 0.5, *GALLERY_PORT)), L.cyl("X", 8.0, 2.0, (PB - 0.5, *C.SPILL_YZ))]
    holes += [L.box(PB - 1, X0 + 1, -200.0, LOBE_REAR["y1"] + 2.5, LOBE["z0"], LOBE["z1"] + 1)]   # tu płat (bez styku z blokiem)
    holes += [L.box(PB - 1, X0 + 1, -200.0, -101.0, LOBE["z1"], 200.0)]                 # poza czołem bloku (przy włączniku)
    return L.cut(g, *holes)


def front_crank_seal():
    """WZX1915 – uszczelniacz przedni wału (⌀45 × ⌀60 × 7, D): obudowa stalowa w gumie, warga główna od strony
    oleju (+X) ze sprężyną opaskową, warga przeciwpyłowa od strony paska."""
    a = PF                                                            # czoło (strona powietrza)
    prof = [(SEAL_OD / 2, a + 0.5), (SEAL_OD / 2, a + SEAL_W - 0.5), (SEAL_OD / 2 - 0.5, a + SEAL_W),
            (26.0, a + SEAL_W), (24.2, a + SEAL_W - 1.4), (SEAL_D / 2, a + 4.6), (23.6, a + 3.2),
            (23.2, a + 2.0), (SEAL_D / 2 + 0.1, a + 0.9), (23.6, a), (SEAL_OD / 2 - 0.5, a)]
    seal = L.revolve(prof, axis="X")
    spring = cq.Solid.makeTorus(25.0, 0.8, pnt=Vec(a + 5.2, 0, 0), dir=Vec(1, 0, 0))
    return L.fuse(seal, spring)


# ---- zawór redukcyjny WZX1917 (tłoczek, sprężyna, korek) ----
def relief_plunger():
    rx, ry = RELIEF_POS
    z1 = RELIEF_Z[1] - 2.0
    p = L.revolve([(0, z1 - 18.0), (6.95, z1 - 18.0), (6.95, z1 - 1.0), (5.5, z1), (0, z1)], axis="Z")
    p = L.cut(p, L.cyl("Z", 9.6, 12.0, (0, 0, z1 - 18.1)))
    return p.translate(Vec(rx, ry, 0))


RELIEF_SPRING_Z = (RELIEF_Z[0] + 12.0 + 4.0, RELIEF_Z[1] - 2.0 - 6.0)   # od czopa korka do dna kieszeni tłoczka


def relief_spring():
    rx, ry = RELIEF_POS
    z0, z1 = RELIEF_SPRING_Z
    return L.helical_spring(8.0, 1.4, z1 - z0 - 0.2, 6.0).translate(Vec(rx, ry, z0))


def relief_plug():
    rx, ry = RELIEF_POS
    z0 = RELIEF_Z[0]
    th = L.thread_solid(16.0, 1.5, 12.0, z0=z0)
    spigot = L.cyl("Z", 6.0, 5.0, (0, 0, z0 + 11.0))
    head = L.xy_prism(L.hex_outline(17.0), z0 - 7.0, z0)
    head = head.intersect(L.revolve([(0, z0 - 7.0), (8.0, z0 - 7.0), (9.9, z0 - 5.1), (9.9, z0), (0, z0)], axis="Z"))
    return L.fuse(th, spigot, head).translate(Vec(rx, ry, 0))


# ---- termostat oleju LQX100110L, korek LQX100120L z podkładką LRH100000L ----
def oil_thermostat():
    y, z = THERMO_YZ
    x0 = -266.0
    body = L.revolve([(0, x0), (6.0, x0), (6.0, x0 + 20.0), (6.95, x0 + 20.0), (6.95, x0 + 22.0), (3.0, x0 + 22.0),
                      (3.0, x0 + 30.0), (0, x0 + 30.0)], axis="X")
    spring = L.axis_to(L.helical_spring(10.0, 1.2, 14.0, 5.0), (1, 0, 0)).translate(Vec(x0 - 13.6, 0, 0))
    return L.fuse(body, spring).translate(Vec(0, y, z))


def thermostat_plug():
    y, z = THERMO_YZ
    x0 = THERMO_X[0]
    th = L.axis_to(L.thread_solid(18.0, 1.5, 13.5), (1, 0, 0)).translate(Vec(x0 - 1.5, 0, 0))
    head = L.yz_prism(L.hex_outline(22.0), x0 - 1.5 - 6.0, x0 - 1.5)
    collar = L.cyl("X", 24.0, 1.0, (x0 - 1.5 - 1.0, 0, 0))
    return L.fuse(th, head, collar).translate(Vec(0, y, z))


def thermostat_plug_washer():
    y, z = THERMO_YZ
    return L.tube("X", 26.0, 18.2, 1.5, (THERMO_X[0] - 1.5, y, z))


# ---- filtr ERR5542 i króciec CAM5331L ----
FILTER_D, FILTER_L = 93.2, 81.0       # wymiary ERR5542 wg odpowiednika OC312 – ZAŁOŻENIE (powiązanie niepotwierdzone)
UNF_D, UNF_P = 13.0 / 16.0 * 25.4, 25.4 / 16.0      # gwint 13/16"-16 UNF filtra


def oil_filter():
    """ERR5542 – filtr puszkowy: puszka ⌀93,2 × 81 z zawinięciem, płyta denna z gwintem 13/16"-16 UNF i 6 otworami
    wlotowymi, uszczelka ⌀72/⌀62. Lokalnie: oś +Z od czoła uszczelki."""
    R = FILTER_D / 2
    can = L.revolve([(UNF_D / 2 - UNF_P / 2, 2.0), (R - 1.2, 2.0), (R - 1.2, 3.0), (R + 0.4, 3.6), (R + 0.4, 7.0), (R, 7.6),
                     (R, FILTER_L - 6.0), (R - 6.0, FILTER_L), (0, FILTER_L), (0, 22.0), (14.0, 22.0), (14.0, 10.0),
                     (UNF_D / 2 - UNF_P / 2, 10.0)], axis="Z")
    gasket = L.tube("Z", 72.0, 62.0, 3.0, (0, 0, 0))
    holes = [L.cyl("Z", 8.0, 6.0, (22.0 * math.cos(math.radians(30 + 60 * k)), 22.0 * math.sin(math.radians(30 + 60 * k)), 1.0))
             for k in range(6)]
    flutes = []
    for k in range(24):                                                    # rowki na klucz przy dnie puszki
        a = 2 * math.pi * k / 24
        flutes.append(L.cyl("Z", 4.0, 14.0, (R * math.cos(a), R * math.sin(a), FILTER_L - 20.0)))
    return L.cut(L.fuse(can, gasket), *holes, *flutes)


def oil_filter_placed():
    fx, fz = FILTER_C
    return L.frame_to(oil_filter(), (fx, FILTER_FACE_Y, fz), (0, -1, 0))


def filter_adaptor():
    """CAM5331L – króciec drążony: M20×1,5 (w obudowę, 18) + 13/16"-16 UNF (w filtr, 18), gniazdo 6-kątne 10."""
    fx, fz = FILTER_C
    body = L.fuse(L.thread_solid(20.0, 1.5, 17.0, z0=-18.0), L.cyl("Z", 18.2, 3.0, (0, 0, -1.5)), L.thread_solid(UNF_D, UNF_P, 17.0, z0=1.0))
    body = L.cut(body, L.cyl("Z", 10.0, 38.0, (0, 0, -19.0)), L.xy_prism(L.hex_outline(12.0), 12.0, 18.5))
    return L.frame_to(body, (fx, FILTER_FACE_Y, fz), (0, -1, 0))


# ---- włącznik ciśnienia oleju NUC10003 ----
def oil_pressure_switch():
    """NUC10003 – włącznik ciśnienia: gwint M14×1,5 (D), sześciokąt 24, korpus z izolatorem, końcówka 6,3 mm."""
    th = L.fuse(L.thread_solid(14.0, 1.5, 12.0, z0=-12.0), L.cyl("Z", 12.0, 3.0, (0, 0, -1.0)))
    washer = L.tube("Z", 20.0, 14.2, 1.5, (0, 0, 0))
    hexa = L.xy_prism(L.hex_outline(24.0), 1.5, 9.5).intersect(L.revolve([(0, 1.5), (13.2, 1.5), (13.9, 2.2), (13.9, 9.5), (0, 9.5)], axis="Z"))
    body = L.revolve([(0, 9.5), (10.5, 9.5), (10.5, 22.0), (7.0, 26.0), (4.0, 26.0), (4.0, 30.0), (0, 30.0)], axis="Z")
    spade = L.box(-3.15, 3.15, -0.4, 0.4, 29.0, 37.0)
    return L.frame_to(L.fuse(th, washer, hexa, body, spade), SWITCH_POS, (0, -1, 0))


# ----------------------------------------------------------------------------------------------
# Miska olejowa LSB102490 (odlew Al – ZAŁOŻENIE: kołnierz 6 mm wynika z długości śrub M8×25 i głębokości
# gwintów w bloku), korek spustowy LSF100040L z podkładką ALU1403L
# ----------------------------------------------------------------------------------------------
SUMP_T = 4.0
SUMP_UPPER = (-207.0, 207.0, -80.0, 80.0)           # zewnętrzny obrys części górnej (ściany wewnątrz linii śrub ±91)
SUMP_UPPER_R = 8.0                                  # promień naroży części górnej (wewn. 4 – miejsce na pręt bagnetu)
SUMP_UPPER_Z = -130.0
SUMP_WELL = (-207.0, 60.0, -70.0, 70.0)             # studzienka (smok) – dno zewn. z = −224
SUMP_REAR = (55.0, 207.0, -72.0, 72.0)              # część tylna płytsza – dno zewn. z = −184
SUMP_WELL_Z, SUMP_REAR_Z = E.SUMP_Z1 - SUMP_T, -184.0
DRAIN_POS = (-60.0, -35.0)
OIL_TEMP_POS = (-20.0, SUMP_WELL[2], -165.0)        # czujnik temperatury oleju ERR6397 w ścianie −Y studzienki


def _sump_solid(off):
    """Bryła miski (pełna) odsunięta do wewnątrz o 'off' (0 = obrys zewnętrzny)."""
    top = E.SKIRT_Z - E.SUMP_FLANGE_T + 1.0
    x0, x1, y0, y1 = SUMP_UPPER
    a = L.xy_prism(L.rect((x0 + x1) / 2, 0, x1 - x0 - 2 * off, y1 - y0 - 2 * off, max(SUMP_UPPER_R - off, 2.0)), SUMP_UPPER_Z + off,
                   top if off == 0 else E.SKIRT_Z + 1.0)
    x0, x1, y0, y1 = SUMP_WELL
    b = L.xy_prism(L.rect((x0 + x1) / 2, 0, x1 - x0 - 2 * off, y1 - y0 - 2 * off, max(16.0 - off, 2.0)), SUMP_WELL_Z + off, SUMP_UPPER_Z + 20.0)
    x0, x1, y0, y1 = SUMP_REAR
    c = L.xy_prism(L.rect((x0 + x1) / 2, 0, x1 - x0 - 2 * off, y1 - y0 - 2 * off, max(14.0 - off, 2.0)), SUMP_REAR_Z + off, SUMP_UPPER_Z + 20.0)
    s = L.fuse(a, b, c)
    return L.try_fillet(s, "<Z", max(8.0 - off, 2.0)) if off == 0 else s


def oil_sump():
    """LSB102490 – miska: kołnierz 6 mm (17 otworów ⌀9), ściany 4 mm wewnątrz linii śrub, studzienka ze smokiem,
    część tylna płytsza, nadlew korka spustowego M14×1,5 (D), nadlew czujnika temperatury, żebra."""
    z_f0, z_f1 = E.SKIRT_Z - E.SUMP_FLANGE_T, E.SKIRT_Z
    flange = L.xy_prism(L.rect(0, 0, E.BLOCK_X1 - E.BLOCK_X0, 2 * E.SKIRT_HW, 10.0), z_f0, z_f1)
    outer = _sump_solid(0.0)
    body = L.fuse(flange, outer)
    ribs = []
    for x in (-150.0, -90.0, -30.0, 30.0):                                         # żebra poprzeczne studzienki
        ribs.append(L.box(x - 2.5, x + 2.5, -66.0, 66.0, SUMP_WELL_Z - 3.0, SUMP_WELL_Z + 1.0))
    for s in (-1, 1):                                                             # żebra pionowe na bokach (między śrubami)
        for x in (-168.0, -84.0, 0.0, 84.0, 168.0):
            y0, y1 = (79.0, 84.0) if s > 0 else (-84.0, -79.0)
            ribs.append(L.box(x - 2.0, x + 2.0, y0, y1, SUMP_UPPER_Z + 2.0, z_f0))
    dx, dy = DRAIN_POS
    ribs.append(L.cyl("Z", 30.0, 8.0, (dx, dy, SUMP_WELL_Z - 6.0)))
    tx, ty, tz = OIL_TEMP_POS
    ribs.append(L.cyl("Y", 24.0, 8.0, (tx, ty - 6.0, tz)))
    body = L.fuse(body, *ribs)
    cav = _sump_solid(SUMP_T)
    cuts = [cav]
    for (x, y) in E.SUMP_BOLTS:
        cuts.append(L.cyl("Z", 9.0, 10.0, (x, y, z_f0 - 2.0)))
    cuts.append(L.tapped_hole_tool(14.0, 1.5, 16.0, (dx, dy, SUMP_WELL_Z - 6.0), (0, 0, 1)))
    cuts.append(L.tapped_hole_tool(12.0, 1.5, 14.0, (tx, ty - 6.0, tz), (0, 1, 0)))
    return L.cut(body, *cuts)


def sump_drain_plug():
    dx, dy = DRAIN_POS
    z0 = SUMP_WELL_Z - 6.0 - 2.0                                                    # oparcie łba (pod podkładką)
    th = L.thread_solid(14.0, 1.5, 14.0, z0=z0 + 2.0)
    head = L.xy_prism(L.hex_outline(17.0), z0 - 8.0, z0).intersect(L.revolve([(0, z0 - 8.0), (8.4, z0 - 8.0), (9.8, z0 - 6.6), (9.8, z0), (0, z0)], axis="Z"))
    collar = L.cyl("Z", 21.0, 1.0, (0, 0, z0 - 1.0))
    neck = L.cyl("Z", 12.0, 3.0, (0, 0, z0))
    return L.fuse(th, head, collar, neck).translate(Vec(dx, dy, 0))


def sump_plug_washer():
    dx, dy = DRAIN_POS
    return L.tube("Z", 22.0, 14.2, 2.0, (dx, dy, SUMP_WELL_Z - 8.0))


def oil_temp_sensor():
    """ERR6397 – czujnik temperatury oleju: M12×1,5 (D), sześciokąt 19, korpus, złącze."""
    th = L.thread_solid(12.0, 1.5, 12.0, z0=-12.0)
    probe = L.cyl("Z", 6.0, 7.0, (0, 0, -18.0))
    hexa = L.xy_prism(L.hex_outline(19.0), 0.0, 7.0)
    body = L.revolve([(0, 7.0), (8.5, 7.0), (8.5, 17.0), (6.5, 19.0), (0, 19.0)], axis="Z")
    plug = L.box(-7.0, 7.0, -5.0, 5.0, 19.0, 31.0)
    tx, ty, tz = OIL_TEMP_POS
    return L.frame_to(L.fuse(th, probe, hexa, body, plug), (tx, ty - 6.0, tz), (0, -1, 0))


# ----------------------------------------------------------------------------------------------
# Smok ERR6229 z oringiem CDU1344L, wspornik
# ----------------------------------------------------------------------------------------------
PU_PIPE_D = 16.0
PU_FLANGE_T = 2.5
STRAINER_C = (-120.0, 0.0)
STRAINER_Z = (SUMP_WELL_Z + SUMP_T + 8.0, SUMP_WELL_Z + SUMP_T + 26.0)    # dno … góra kosza
PU_TOP = (C.PICKUP_PORT[0], C.PICKUP_PORT[1], C.SUCTION_Z + 3.0)          # koniec rury w gnieździe bloku
PU_BEAD_Z = E.SKIRT_Z + 3.0             # garb oporowy oringu (w gnieździe bloku, nad kołnierzem)
PU_POINTS = [PU_TOP, (C.PICKUP_PORT[0], C.PICKUP_PORT[1], -112.0), (STRAINER_C[0], STRAINER_C[1], -160.0),
             (STRAINER_C[0], STRAINER_C[1], STRAINER_Z[1] - 2.0)]
PU_CLAMP_Z = (-94.0, -86.0)           # obejma wspornika na pionowym odcinku rury (pod łbami śrub kołnierza)


def pickup_pipe():
    """ERR6229 – smok: rura ⌀16 × 1,2 z kołnierzem (2 otwory M6), wywalcowanym garbem ⌀19 oporowym dla oringu
    (rura cienkościenna – bez toczonego rowka) i koszem ⌀90 z siatką."""
    x, y = C.PICKUP_PORT
    pipe = L.bent_tube(PU_POINTS, PU_PIPE_D, PU_PIPE_D - 2.4, bend_r=32.0)
    bead = cq.Solid.makeTorus(PU_PIPE_D / 2.0, 1.5, pnt=Vec(x, y, PU_BEAD_Z), dir=Vec(0, 0, 1))
    pipe = L.cut(L.fuse(pipe, bead), L.cyl("Z", PU_PIPE_D - 2.4, 8.0, (x, y, PU_BEAD_Z - 4.0)))
    (ax, ay), (bx, by) = C.PICKUP_SCREWS
    fl = L.xy_prism(L.rpoly([(x - 8, ay - 8), (x + 8, ay - 8), (x + 8, by + 8), (x - 8, by + 8)], 7.5), E.SKIRT_Z - PU_FLANGE_T, E.SKIRT_Z)
    fl = L.cut(fl, *[L.cyl("Z", 6.6, 5.0, (px, py, E.SKIRT_Z - 4.0)) for (px, py) in C.PICKUP_SCREWS],
               L.cyl("Z", PU_PIPE_D - 2.4, 5.0, (x, y, E.SKIRT_Z - 4.0)))
    sx, sy = STRAINER_C
    z0, z1 = STRAINER_Z
    cup = L.revolve([(0, z0), (45.0, z0), (45.0, z0 + 6.0), (41.0, z1 - 6.0), (14.0, z1), (8.0, z1 + 2.0), (0, z1 + 2.0)], axis="Z")
    cup = L.cut(cup, L.revolve([(0, z0 + 1.5), (43.6, z0 + 1.5), (43.6, z0 + 5.5), (39.8, z1 - 7.0), (13.0, z1 - 1.2),
                                (0, z1 - 1.2)], axis="Z"))
    mesh_holes = [L.cyl("Z", 2.5, 3.0, (2.0 * 3.4 * i, 2.0 * 3.4 * j, z0 - 1.0)) for i in range(-6, 7) for j in range(-6, 7)
                  if math.hypot(i, j) * 6.8 < 40.0]
    cup = L.cut(cup, *mesh_holes, L.cyl("Z", PU_PIPE_D - 2.4, 6.0, (0, 0, z1 - 3.0)))
    cup = cup.translate(Vec(sx, sy, 0))
    return L.fuse(pipe, fl, cup)


def pickup_oring():
    """CDU1344L – oring na rurze smoka nad garbem; przekrój pokazany w stanie zaciśniętym (r 8 … 10 w gnieździe ⌀20) – D."""
    x, y = C.PICKUP_PORT
    return cq.Solid.makeTorus(PU_PIPE_D / 2.0 + 1.0, 1.0, pnt=Vec(x, y, PU_BEAD_Z + 2.5), dir=Vec(0, 0, 1))


PU_BRACKET_SCREW = (E.MAIN_X[0] + C.PICKUP_BRACKET_TAP[0], C.PICKUP_BRACKET_TAP[1], -E.MAINCAP_H)


def pickup_bracket():
    """Wspornik smoka (część ERR6229): stopka pod śrubę FS106127ML na pokrywie łożyska nr 1, pionowe ramię,
    poprzeczka i obejma rury."""
    sx, sy, sz = PU_BRACKET_SCREW
    t = 2.5
    za = 0.5 * (PU_CLAMP_Z[0] + PU_CLAMP_Z[1]) - t / 2
    yl = sy + 13.0                                                                # ramię pionowe poza kołnierzem łba śruby
    foot = L.box(sx - 8.0, sx + 8.0, sy - 8.0, yl, sz - t, sz)
    leg = L.box(sx - 8.0, sx + 8.0, yl - t, yl, za, sz)
    px, py = C.PICKUP_PORT
    arm = L.xy_prism([(sx - 8.0, yl - t), (sx + 8.0, yl - t), (px + 8.0, py - 9.0), (px - 8.0, py - 9.0)], za, za + t)
    clamp = L.tube("Z", PU_PIPE_D + 4.0, PU_PIPE_D, PU_CLAMP_Z[1] - PU_CLAMP_Z[0], (px, py, PU_CLAMP_Z[0]))
    b = L.fuse(foot, leg, arm, clamp)
    return L.cut(b, L.cyl("Z", 6.6, 6.0, (sx, sy, sz - 4.0)))


# ----------------------------------------------------------------------------------------------
# Bagnet ERR6219 i rurka ERR5646L
# ----------------------------------------------------------------------------------------------
def _dip_pt(s):
    return C._pt(C.DIPSTICK_P0, tuple(-c for c in C.DIPSTICK_DIR), s)


# Trasa rurki (D): z przedniej ściany bloku łukiem na zewnątrz wokół pompy cieczy (kształt „S” z rysunku JLR EABYDA1A – C),
# dalej pionowo do otworu w osłonie silnika (żółty uchwyt widoczny w otworze – zdjęcie właściciela).
DIP_TOP = (-126.0, -177.0, 430.0)
DIP_BEND_R = 30.0
DIP_TUBE_PTS = [_dip_pt(0.5), _dip_pt((45.0 - C.DIPSTICK_P0[2]) / math.cos(C.DIPSTICK_TILT)), (C.DIPSTICK_X, -214.0, 140.0),
                (C.DIPSTICK_X, -214.0, 215.0), (DIP_TOP[0], DIP_TOP[1], 340.0), DIP_TOP]
DIP_TIP_Z = -172.0
DIP_TIP = C._pt(C.DIPSTICK_P0, C.DIPSTICK_DIR, (C.DIPSTICK_P0[2] - DIP_TIP_Z) / math.cos(C.DIPSTICK_TILT))
DIP_PLATE_T = 3.0
DIP_ARM_X, DIP_ARM_Z = -118.0, 362.0          # ramię wspornika: lewo od pętli przewodu cyl. 2, nad wiązką świec


def dipstick_tube():
    """ERR5646L – rurka bagnetu ⌀10 × 1 z rozszerzonym końcem i przylutowanym wspornikiem (śruba FS108122 do kolumny śruby
    głowicy; wspornik przy górnym końcu – rysunek EABYDA1A, kształt i wymiary D)."""
    od = C.DIPSTICK_TUBE_D
    tube = L.bent_tube(DIP_TUBE_PTS, od, od - 2.0, bend_r=DIP_BEND_R)
    x, y, z = DIP_TOP
    lip = L.revolve([(od / 2 - 1.0, z - 4.0), (od / 2, z - 4.0), (od / 2 + 1.2, z - 1.0), (od / 2 + 1.2, z), (od / 2 - 1.0, z)]).translate(Vec(x, y, 0))
    bx, yf, bz = E.DIP_BRACKET
    t = DIP_PLATE_T
    ax, az = DIP_ARM_X, DIP_ARM_Z
    foot = L.xz_prism(L.circle_hull([(bx, bz, 11.0), (bx - 4.0, bz + 14.0, 9.0)]), yf - t, yf)
    web = L.xz_prism([(bx - 11.0, bz + 6.0), (bx + 5.0, bz + 14.0), (ax + 7.0, az), (ax - 7.0, az), (ax - 7.0, az - 12.0)], yf - t, yf)
    arm = L.xy_prism([(ax - 7.0, yf), (ax + 7.0, yf), (ax + 7.0, y + 14.0), (x + 7.0, y - 3.0), (x - 7.0, y - 3.0), (x - 7.0, y + 14.0),
                      (ax - 7.0, y + 28.0)], az - t, az)
    clip = L.cyl("Z", od + 5.0, 10.0, (x, y, az - 6.0))
    bracket = L.cut(L.fuse(foot, web, arm, clip), L.cyl("Z", od - 1.0, 20.0, (x, y, az - 10.0)), L.cyl("Y", 8.6, t + 2.0, (bx, yf - t - 1.0, bz)))
    return L.fuse(tube, lip, bracket)


def dipstick():
    """ERR6219 – bagnet: pręt ⌀4 prowadzony w rurce, końcówka ze znacznikami (uchwyt: dipstick_handle)."""
    x, y, z = DIP_TOP
    rod = L.bent_tube([(x, y, z + 4.0)] + [DIP_TOP] + DIP_TUBE_PTS[-2:0:-1] + [_dip_pt(0.5), DIP_TIP], 4.0, None, bend_r=DIP_BEND_R)
    tip = L.cyl_between(C._pt(DIP_TIP, C.DIPSTICK_DIR, -40.0), DIP_TIP, 5.0)
    return L.fuse(rod, tip)


def dipstick_handle():
    """ERR6219 – żółty uchwyt bagnetu z okrągłą tarczą (kształt wg zdjęcia właściciela; rysunek EABYDA1A pokazuje uchwyt
    prostokątny – rozbieżność nierozstrzygnięta), osadzony na pręcie."""
    x, y, z = DIP_TOP
    r = C.DIPSTICK_TUBE_D / 2
    grip = L.revolve([(0.0, z - 9.0), (r - 1.4, z - 9.0), (r - 1.2, z - 8.0), (r - 1.2, z), (r + 2.6, z), (r + 2.6, z + 9.0), (4.5, z + 11.0),
                      (4.5, z + 15.0), (13.5, z + 16.0), (15.5, z + 17.5), (15.5, z + 21.0), (14.0, z + 23.0), (0.0, z + 23.0)]).translate(Vec(x, y, 0))
    ribs = L.box(x - 13.0, x + 13.0, y - 1.5, y + 1.5, z + 10.0, z + 17.0)
    return L.cut(L.fuse(grip, ribs), L.cyl("Z", 4.0, 13.0, (x, y, z - 9.0)))


# ----------------------------------------------------------------------------------------------
# Chłodnica oleju PBC101260 z pokrywami PBQ100000 / PBQ100010, termostat PBM100040, rury ERR7141L / ERR7140L
# ----------------------------------------------------------------------------------------------
CO_Y, CO_Z = E.OILCOOLER_AXIS
CO_X = (-140.0, 110.0)                # płaszcz ⌀64 × 2
CO_R = 32.0
CO_RING_W = 6.0
CO_EAR_A = (60.0, 180.0, 300.0)       # ucha śrub pokryw (φ od +Y ku +Z)
CO_EAR_R = 40.0
CO_EAR_BOSS_L = 18.0                  # nadlewy gwintowane śrub pokryw: śruba 4378449 = M6×25 (C) – 6 mm kołnierz pokrywy
                                      # + 19 mm w nadlewie (koniec wystaje 1 mm z przelotowego gwintu) – długość nadlewu D
CO_PORTS_X = (-128.0, 85.0)           # króćce olejowe (dół płaszcza): wlot (ERR7141L), wylot (ERR7140L)
CO_PORT_FACE_Z = CO_Z - CO_R - 8.0    # czoło króćców (z = 12)
CAP_L = 40.0


def _ear_pts():
    return [(CO_Y + CO_EAR_R * math.cos(math.radians(a)), CO_Z + CO_EAR_R * math.sin(math.radians(a))) for a in CO_EAR_A]


LUG_T = 9.0                           # grubość łap chłodnicy (przylga y = −100, oparcie łba y = −109)


def _cooler_lug(x, zc, d_hole, spot):
    """Łapa: płyta 16 mm (x) od płaszcza do przylgi nadlewu bloku, otwór i pogłębienie pod kołnierz łba."""
    fy = C.COOLER_BOSS_FACE
    prof = L.circle_hull([(fy - 4.5, zc, spot / 2 + 1.0), (CO_Y + 12.0, CO_Z + 22.0, 8.0)])
    lug = L.yz_prism(prof, x - 8.0, x + 8.0).intersect(L.box(x - 9, x + 9, -400, fy, -400, 400))
    lug = L.cut(lug, L.cyl("Y", d_hole, 40.0, (x, fy - 30.0, zc)), L.cyl("Y", spot, 30.0, (x, fy - LUG_T - 30.0, zc)))
    return lug


def oil_cooler():
    """PBC101260 – chłodnica oleju: płaszcz ⌀64 × 2 (olej), dna sitowe, pierścienie końcowe z 3 uchami i nadlewami
    gwintowanymi M6 (przelotowe, 18 mm – pod śruby 4378449 M6×25),
    2 łapy górne (M10) i 1 dolna (M8) do nadlewów bloku, 2 króćce olejowe z gniazdami oringów."""
    x0, x1 = CO_X
    shell = L.tube("X", 2 * CO_R, 2 * CO_R - 4.0, x1 - x0, (x0, CO_Y, CO_Z))
    sheets = [L.tube("X", 2 * CO_R - 3.0, 30.2, 2.0, (x0 + 2.0, CO_Y, CO_Z)), L.tube("X", 2 * CO_R - 3.0, 30.2, 2.0, (x1 - 4.0, CO_Y, CO_Z))]
    rings = []
    for xa, xb in ((x0, x0 + CO_RING_W), (x1 - CO_RING_W, x1)):
        prof = L.circle_hull([(CO_Y, CO_Z, 35.0)] + [(py, pz, 7.0) for (py, pz) in _ear_pts()])
        ring = L.cut(L.yz_prism(prof, xa, xb), L.cyl("X", 2 * CO_R - 4.0, CO_RING_W + 2, (xa - 1, CO_Y, CO_Z)))
        rings.append(ring)
    lugs = []
    for (x, z, m) in C.COOLER_BOSSES:
        lugs.append(_cooler_lug(x, z, 10.5 if m == 10 else 8.5, 24.0 if m == 10 else 20.0))
    bosses = [L.cyl("Z", 22.0, CO_Z - CO_R + 0.5 - CO_PORT_FACE_Z, (x, CO_Y, CO_PORT_FACE_Z)) for x in CO_PORTS_X]
    ears = []
    for xa, d in ((x0, 1.0), (x1, -1.0)):                     # nadlewy gwintowane śrub pokryw z żeberkami do płaszcza
        lo, hi = sorted((xa, xa + d * CO_EAR_BOSS_L))
        for (py, pz) in _ear_pts():
            a = math.atan2(pz - CO_Z, py - CO_Y)
            web = L.circle_hull([(CO_Y + (CO_R - 1.5) * math.cos(a), CO_Z + (CO_R - 1.5) * math.sin(a), 2.5), (py, pz, 2.5)])
            ears += [L.cyl("X", 14.0, hi - lo, (lo, py, pz)), L.yz_prism(web, lo, hi)]
    body = L.fuse(shell, *sheets, *rings, *lugs, *bosses, *ears)
    cuts = [L.hole_tool(10.2, 14.0, (x, CO_Y, CO_PORT_FACE_Z), (0, 0, 1), point=False) for x in CO_PORTS_X]
    for xa, d in ((x0, 1), (x1, -1)):
        for (py, pz) in _ear_pts():
            cuts.append(L.cyl("X", 6.0 - 1.0, CO_EAR_BOSS_L + 2.0, (xa - 1.0 if d > 0 else xa - CO_EAR_BOSS_L - 1.0, py, pz)))
            cuts.append(L.hole_tool(5.0, 0.5, (xa, py, pz), (d, 0, 0), csink=6.5, point=False))   # fazka 90° wejścia gwintu
    return L.cut(body, *cuts)


SPIGOT_A = 125.0                      # kierunek króćców węży w pokrywach (φ od +Y ku +Z): między uchami 60° i 180° – D


def _cap(x_face, sgn, spigot_x):
    """Pokrywa: kołnierz z 3 uchami, miska ⌀64, króciec węża ⌀32 skierowany pod kątem SPIGOT_A (na zewnątrz i w górę)."""
    xa = x_face
    xb = x_face + sgn * CAP_L
    prof = L.circle_hull([(CO_Y, CO_Z, 35.0)] + [(py, pz, 7.0) for (py, pz) in _ear_pts()])
    lo, hi = sorted((xa, xa + sgn * 6.0))
    fl = L.yz_prism(prof, lo, hi)
    lo2, hi2 = sorted((xa + sgn * 6.0, xb))
    cup = L.cyl("X", 2 * CO_R, hi2 - lo2, (lo2, CO_Y, CO_Z))
    cup = L.try_fillet(cup, ">X" if sgn > 0 else "<X", 8.0)
    rot = lambda s: s.rotate(Vec(spigot_x, CO_Y, CO_Z), Vec(spigot_x + 1.0, CO_Y, CO_Z), SPIGOT_A - 180.0)   # noqa: E731
    spig = rot(L.cyl("Y", 32.0, 44.0, (spigot_x, CO_Y - 44.0 - 20.0, CO_Z)))
    bead = rot(L.cyl("Y", 35.0, 3.0, (spigot_x, CO_Y - 44.0 - 20.0 + 6.0, CO_Z)))
    body = L.fuse(fl, cup, spig, bead)
    lo3, hi3 = sorted((xa, xb - sgn * 3.0))
    cav = L.cyl("X", 2 * CO_R - 6.0, hi3 - lo3, (lo3, CO_Y, CO_Z))
    cuts = [cav, rot(L.cyl("Y", 27.0, 70.0, (spigot_x, CO_Y - 70.0, CO_Z)))]
    for (py, pz) in _ear_pts():
        cuts.append(L.cyl("X", 6.6, 20.0, (xa - 10.0, py, pz)))
    oring = L.cut(L.cyl("X", 68.6, 1.4, (xa if sgn > 0 else xa - 1.4, CO_Y, CO_Z)),
                  L.cyl("X", 64.4, 3.0, (xa - 1.5, CO_Y, CO_Z)))
    cuts.append(oring)
    if sgn > 0:                                                                   # gniazdo kołnierza termostatu
        cuts.append(L.cyl("X", 54.4, 1.5, (xa, CO_Y, CO_Z)))
    return L.cut(body, *cuts)


SPIGOT_X = (CO_X[0] - 6.0 - 17.0, CO_X[1] + 6.0 + 17.0)      # osie króćców węży ⌀32 w pokrywach (RH, LH)


def cooler_cap_rh():
    """PBQ100000 – pokrywa prawa (strona rozrządu, −X) z rurą wewnętrzną ⌀30 × 1,5 (ciecz chłodząca)."""
    cap = _cap(CO_X[0], -1.0, SPIGOT_X[0])
    x_end = CO_X[0] - CAP_L + 3.5                                                 # rura wciśnięta w dno pokrywy
    pipe = L.tube("X", 30.0, 27.0, (CO_X[1] - 2.0) - x_end, (x_end, CO_Y, CO_Z))
    xs = SPIGOT_X[0]
    windows = [L.cyl_between((xs, CO_Y, CO_Z), (xs, CO_Y + 20.0 * math.cos(math.radians(a)), CO_Z + 20.0 * math.sin(math.radians(a))), 10.0)
               for a in (45, 135, 225, 315)]
    return L.fuse(cap, L.cut(pipe, *windows))


def cooler_cap_lh():
    """PBQ100010 – pokrywa lewa (strona skrzyni, +X) = obudowa termostatu silnika."""
    return _cap(CO_X[1], 1.0, SPIGOT_X[1])


def cooler_cap_oring(x_face, sgn):
    """LUE100110 – oring pokrywy (przekrój po zaciśnięciu 2,0 × 1,4)."""
    lo = x_face if sgn > 0 else x_face - 1.4
    return L.tube("X", 68.4, 64.6, 1.4, (lo, CO_Y, CO_Z))


def engine_thermostat():
    """PBM100040 – termostat układu chłodzenia: kołnierz ⌀54, zawór talerzowy, element woskowy, sprężyna, jarzmo."""
    x0 = CO_X[1] + 1.5                                                            # kołnierz w gnieździe pokrywy
    fl = L.tube("X", 54.0, 36.0, 1.5, (x0 - 1.5, CO_Y, CO_Z))
    valve = L.cyl("X", 38.0, 1.2, (x0, CO_Y, CO_Z))
    wax = L.cyl("X", 20.0, 18.0, (x0 - 18.0, CO_Y, CO_Z))
    pin = L.cyl("X", 5.0, 10.0, (x0, CO_Y, CO_Z))
    yoke = L.box(x0 + 1.2, x0 + 10.0, CO_Y - 18.0, CO_Y + 18.0, CO_Z - 2.0, CO_Z + 2.0).cut(
        L.box(x0, x0 + 8.0, CO_Y - 16.0, CO_Y + 16.0, CO_Z - 3, CO_Z + 3))
    spring = L.axis_to(L.helical_spring(30.0, 1.8, 9.0, 2.0), (1, 0, 0)).translate(Vec(x0 + 1.2, CO_Y, CO_Z))
    return L.fuse(fl, valve, wax, pin, yoke, spring)


# Trasy rur (D): pod chłodnicą, z dala od wybrzuszenia bloku (y −104 przy z −36…2); gięcie R20
CO_PIPE_A = [(FEED_PORT_X[0] + 2.0, *THERMO_YZ), (-192.0, *THERMO_YZ), (-176.0, -128.0, -10.0),   # skośnie za rurką bagnetu (x −200)
             (CO_PORTS_X[0], CO_Y, -10.0), (CO_PORTS_X[0], CO_Y, CO_PORT_FACE_Z + 10.0)]
_RX, _RZ = C.COOLER_RETURN_PORT
CO_PIPE_B = [(CO_PORTS_X[1], CO_Y, CO_PORT_FACE_Z + 10.0), (CO_PORTS_X[1], CO_Y, -10.0), (_RX, -128.0, -10.0),
             (_RX, -128.0, _RZ), (_RX, C.COOLER_RETURN_FACE + 11.0, _RZ)]


def _oring_groove_cut(pts, depth_in):
    """Rowki oringów 1,6 mm na obu końcach rury (r 4,3 … 5,0), 'depth_in' mm od końca."""
    out = []
    for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        d = Vec(*b) - Vec(*a)
        d = d.normalized()
        c = Vec(*a) + d * depth_in
        g = L.frame_to(L.tube("Z", 10.2, 8.6, 1.6, (0, 0, -0.8)), (c.x, c.y, c.z), (d.x, d.y, d.z))
        out.append(g)
    return out


def cooler_pipe(pts):
    """ERR7141L / ERR7140L – rura olejowa ⌀10 × 1 z końcówkami wtykowymi (rowki oringów ESR1594L)."""
    return L.cut(L.bent_tube(pts, 10.0, 8.0, bend_r=20.0), *_oring_groove_cut(pts, 5.0))


def cooler_pipe_orings(pts):
    out = []
    for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        d = (Vec(*b) - Vec(*a)).normalized()
        c = Vec(*a) + d * 5.0
        out.append(L.frame_to(L.tube("Z", 10.15, 8.6, 1.4, (0, 0, -0.7)), (c.x, c.y, c.z), (d.x, d.y, d.z)))
    return out


# ----------------------------------------------------------------------------------------------
# Złączki – lista osadzeń (część, punkt oparcia łba, kierunek trzpienia) – D (numery z katalogu)
# ----------------------------------------------------------------------------------------------
def pump_bolt_frames():
    out = []
    for (y, z) in E.OILPUMP_BOLTS_M6:
        out.append(("LYG10035L", (PF, y, z)))
    out.append(("FB106081L", (PF, *E.OILPUMP_BOLT_M6X40)))
    out.append(("FB110091L", (PF, *E.OILPUMP_BOLT_M10)))
    return out


def sump_bolt_frames():
    return [("FS108256", (x, y, E.SKIRT_Z - E.SUMP_FLANGE_T)) for (x, y) in E.SUMP_BOLTS]


def cooler_screw_frames():
    fy = C.COOLER_BOSS_FACE - LUG_T
    out = []
    for (x, z, m) in C.COOLER_BOSSES:
        out.append(("FS110251L" if m == 10 else "FS108256", (x, fy, z)))
    return out


def cooler_cap_screw_frames():
    out = []
    for xa, d in ((CO_X[0] - 6.0, 1.0), (CO_X[1] + 6.0, -1.0)):
        for (py, pz) in _ear_pts():
            out.append(("4378449", (xa, py, pz), (d, 0.0, 0.0)))
    return out


PUMP_DOWELS = [("12H4636L", E.OILPUMP_DOWELS[0]), ("LYU100300L", E.OILPUMP_DOWELS[1])]   # RH (+Y), LH (−Y)
