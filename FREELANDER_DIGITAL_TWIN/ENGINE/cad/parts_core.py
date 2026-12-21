"""
Bryły zespołu korbowego i korpusu: blok cylindrów, pokrywy łożysk, panewki, podkładki oporowe, wał korbowy,
koło zamachowe z wieńcem, płyta tylna, obudowa tylnego uszczelniacza, zaślepki, dysze chłodzenia tłoków.

Bryły nieruchome (blok) budowane są od razu w układzie silnika (instancja w punkcie 0); ruchome i powtarzalne –
w układzie lokalnym opisanym w docstringu funkcji. Wymiary: engine_layout / params_l_series.json (statusy tam).
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E
import fasteners as F
from engine_layout import v

Vec = cq.Vector
RJ = v("main_journal_d") / 2.0            # 31,0 (C)
RPIN = v("crankpin_d") / 2.0              # 27,0 (C)
SHELL_T = v("bearing_shell_t")            # 1,8 (D)
RHOUSE = RJ + SHELL_T                     # gniazdo łożyska głównego
CAP_HALF_W = 58.0                         # połowa szerokości pokrywy łożyska (D)
BULK_T = 22.0                             # grubość ściany łożyskowej / pokrywy (D)
GALLERY = (-60.0, 40.0)                   # główny kanał olejowy (y, z) – D
CKP_YZ = (40.0, 117.9)                    # oś czujnika położenia wału (y, z): r = 124,5 = promień otworów wieńca
                                          # impulsowego w czole koła zamachowego (czujnik osiowy) – D
CKP_BORE = (18.5, 25.0)                   # otwór korpusu czujnika w bloku: średnica, głębokość – D
GEARBOX_BOLTS = [(-88.0, 40.0), (88.0, 40.0), (-80.0, 205.0), (0.0, -62.0)]   # M12 obudowy sprzęgła – D
# (górna prawa śruba obudowy sprzęgła pominięta: w tym miejscu leży tylna osłona paska pompy – konflikt założeń D)
COOLER_BOSSES = [(-120.0, 95.0, 10), (100.0, 95.0, 10), (-10.0, 10.0, 8)]   # (x, z, M) na ścianie −Y – D
CORE_PLUGS = [(x, s) for s in (-1, 1) for x in (E.XC[0], E.XC[1], E.XC[3])]     # 6 szt. (B: liczba) – położenie D
CORE_PLUG_Z = 165.0
JET_POS = [(xc - 14.0, -79.0, 62.0) for xc in E.XC]                             # dysze chłodzenia tłoków – D
BACKPLATE_DOWELS = [(-72.0, -52.0), (72.0, -52.0)]                              # CAM7824L (y, z) – D
GEARBOX_DOWELS_LOW = [(-84.0, -64.0), (84.0, -64.0)]                            # BDU1649L – D
GEARBOX_DOWELS_UP = [(-78.0, 150.0), (78.0, 150.0)]                             # FRC2482 – D
BACKPLATE_CSK = [(-62.0, -60.0), (62.0, -60.0), (-80.0, 110.0), (80.0, 110.0)]  # CDU1346L ×4 – D
BACKPLATE_PAN = (0.0, 130.0)                                                    # SS106120ML – D
REAR_GALLERY_PLUG = GALLERY
REAR_CORE_PLUG = (0.0, 175.0)
PUMP_EAR = dict(x0=E.BLOCK_X1 - 22.0, x1=E.BLOCK_X1)                           # ucho mocowania pompy wtryskowej – D


FRONT_FLANGE_T = 10.0                                                           # grubość kołnierza czołowego bloku – D
EAR_LUGS = [p for p in E.RCOVER_LUGS if p[0] > 100.0]                          # zaczepy osłony tylnej na uchu pompy
BLOCK_RLUGS = [p for p in E.RCOVER_LUGS if p[1] < E.DECK]                       # zaczepy osłony tylnej na bloku


BACKPLATE_CIRCLES = [(0.0, 0.0, 168.0), (-95.0, 175.0, 30.0), (95.0, 175.0, 30.0)]


def _in_backplate(y, z, r=6.5):
    """Czy okrąg (y, z, r) zachodzi na płytę tylną (wtedy płyta ma otwór/wycięcie)."""
    q, n = L.hull_boundary(BACKPLATE_CIRCLES, n_line=200, n_arc=360)
    i = int(np.argmin(np.linalg.norm(q - np.array((y, z)), axis=1)))
    return float(np.dot(np.array((y, z)) - q[i], n[i])) < r


def _timing_bosses():
    """Nadlewy na czole bloku (napinacz, rolka, osłony) i tyle (zaczepy osłony paska pompy)."""
    X0, X1, B = E.BLOCK_X0, E.BLOCK_X1, E.TIMING_BOSS_X
    xi = E.FCOVER_INNER_X[1]
    # kołnierz czołowy pod uszczelki osłony wewnętrznej (obrys osłony + 3 mm; blok w talii ma tylko ±82) – D
    flange = L.yz_prism(L.circle_hull(E.front_cover_circles(3.0)), X0, X0 + FRONT_FLANGE_T).intersect(
        L.box(X0 - 1, X0 + FRONT_FLANGE_T + 1, -200, 200, 98.0, E.DECK))
    out = [flange, L.xboss(*E.TENS_PIVOT, 26.0, X0, B), L.xboss(*E.TENS_LOCK, 24.0, X0, B), L.xboss(*E.IDLER_POS, 22.0, X0, B)]
    out += [L.xboss(y, z, 14.0, X0, xi) for (y, z) in E.FCOVER_INNER_LOWER_SCREWS + E.FCOVER_LOWER_TOWERS]
    out += [L.xboss(y, z, 12.0, X1, E.RCOVER_LUG_FACE) for (y, z) in BLOCK_RLUGS]
    return out


def _timing_taps():
    X0, X1, B = E.BLOCK_X0, E.BLOCK_X1, E.TIMING_BOSS_X
    xi = E.FCOVER_INNER_X[1]
    out = [L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_PIVOT, (B, *E.TENS_PIVOT), (1, 0, 0)),
           L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_LOCK, (B, *E.TENS_LOCK), (1, 0, 0)),
           L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_STUD, (B, *E.IDLER_POS), (1, 0, 0))]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_INNER, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_INNER_LOWER_SCREWS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_TOWER_BLOCK, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_LOWER_TOWERS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_RLUG, (E.RCOVER_LUG_FACE, y, z), (-1, 0, 0)) for (y, z) in BLOCK_RLUGS]
    return out


# ----------------------------------------------------------------------------------------------
# Blok cylindrów
# ----------------------------------------------------------------------------------------------
def _block_profile():
    Z0, D = E.SKIRT_Z, E.DECK
    half = [(95, Z0), (95, Z0 + 10), (90, Z0 + 13), (90, 98), (82, 112), (82, D - 14), (95, D - 12), (95, D)]
    return [(-y, z) for (y, z) in half[::-1]] + half


def cyl_block():
    X0, X1, D, Z0 = E.BLOCK_X0, E.BLOCK_X1, E.DECK, E.SKIRT_Z
    body = L.yz_prism(_block_profile(), X0, X1)
    env = L.xy_prism(L.rect((X0 + X1) / 2, 0, X1 - X0, 2 * E.HW, 10.0), Z0 - 1, D + 1)
    body = body.intersect(env)
    adds = []
    for x in E.MAIN_X:                                   # żebra na ścianach bocznych (wysokość ścian łożyskowych)
        for s in (-1, 1):
            rib = [(s * 89, Z0 + 13), (s * 94, Z0 + 13), (s * 94, 96), (s * 86, 112), (s * 86, D - 15), (s * 81, D - 15),
                   (s * 81, 112), (s * 89, 98)]
            adds.append(L.yz_prism(rib, x - 4.0, x + 4.0))
    for (x, z, m) in COOLER_BOSSES:                      # nadlewy mocowania chłodnicy oleju (−Y)
        adds.append(L.cyl("Y", 2.4 * m + 6, 8.0, (x, -96.0, z)))
    for (x, s) in CORE_PLUGS:                            # nadlewy pod zaślepki rdzeni
        adds.append(L.cyl("Y", 44.0, 6.0, (x, 82.0 if s > 0 else -88.0, CORE_PLUG_Z)))
    # ucho mocowania pompy wtryskowej (tył, strona +Y) – ZAŁOŻENIE konstrukcyjne
    py, pz = E.PUMP_AXIS
    ear = L.circle_hull([(60.0, 150.0, 18.0), (60.0, 205.0, 18.0), (py, pz, 46.0)] + [(y, z, 8.0) for (y, z) in EAR_LUGS])
    adds.append(L.yz_prism(ear, PUMP_EAR["x0"], PUMP_EAR["x1"]))
    adds.append(L.cyl("Y", 24.0, 10.0, (E.XC[3] - 20.0, -92.0, 120.0)))   # nadlew powrotu oleju z turbosprężarki
    adds.append(L.cyl("Y", 20.0, 8.0, (X0 + 40.0, -96.0, 60.0)))          # nadlew czujnika ciśnienia oleju
    adds.append(L.cyl("Y", 18.0, 8.0, (X0 + 70.0, -96.0, 20.0)))          # nadlew rurki bagnetu
    adds += _timing_bosses()
    body = L.fuse(body, *adds)

    # skrzynia korbowa: wnęki między ścianami łożyskowymi, gniazda pokryw, końcówki
    cav = []
    for k in range(4):
        cav.append(L.box(E.MAIN_X[k] + BULK_T / 2, E.MAIN_X[k + 1] - BULK_T / 2, -80, 80, Z0 - 1, 110))
    cav.append(L.box(X0 + E.END_WALL, E.MAIN_X[0] - BULK_T / 2, -80, 80, Z0 - 1, 40))
    cav.append(L.box(E.MAIN_X[4] + BULK_T / 2, X1 - E.END_WALL, -80, 80, Z0 - 1, 40))
    for x in E.MAIN_X:
        cav.append(L.box(x - BULK_T / 2 - 0.1, x + BULK_T / 2 + 0.1, -CAP_HALF_W, CAP_HALF_W, Z0 - 1, 0))
    body = L.cut(body, *cav)
    barrels = [L.cyl("Z", v("bore") + 13.0, 111 - 78, (xc, 0, 78)) for xc in E.XC]
    body = L.fuse(body, *barrels)
    cuts = [L.cyl("Z", v("bore"), D - 70 + 1, (xc, 0, 70)) for xc in E.XC]
    for xc in E.XC:                                      # fazka wejściowa gładzi
        cuts.append(L.revolve([(0, D - 1.0), (v("bore") / 2, D - 1.0), (v("bore") / 2 + 1.0, D + 0.01), (0, D + 0.01)]).translate(Vec(xc, 0, 0)))
    cuts.append(L.cyl("X", 2 * RHOUSE, X1 - X0 + 2, (X0 - 1, 0, 0)))
    cuts.append(L.cyl("X", 80.0, E.END_WALL + 2, (X0 - 1, 0, 0)))
    cuts.append(L.cyl("X", 104.0, E.END_WALL + 2, (X1 - E.END_WALL - 1, 0, 0)))
    # płaszczyzna bloku: śruby głowicy, tuleje ustalające, otwory wodne, zasilanie oleju, spływy
    for (x, y) in E.HEAD_BOLTS:
        cuts.append(L.tapped_hole_tool(v("head_bolt_d"), v("head_bolt_pitch"), 98.0, (x, y, D), (0, 0, -1)))
    for (x, y) in E.HEAD_DOWELS:
        cuts.append(L.hole_tool(14.1, 8.0, (x, y, D), (0, 0, -1), point=False))
    for xc in E.XC:
        for a in (70, 90, 110, 250, 270, 290):
            cuts.append(L.hole_tool(9.0, 24.0, (xc + 54 * math.cos(math.radians(a)), 54 * math.sin(math.radians(a)), D), (0, 0, -1)))
    cuts.append(L.hole_tool(8.0, 40.0, (E.MAIN_X[3] + 22.0, -62.0, D), (0, 0, -1), cbore=(11.0, 6.0)))   # zasilanie oleju głowicy
    for x in (X0 + 12.0, X1 - 12.0):
        for y in (-70.0, 70.0):
            cuts.append(L.hole_tool(13.0, 40.0, (x, y, D), (0, 0, -1)))                                  # spływ oleju
    # kołnierz miski: 17 otworów M8
    for (x, y) in E.SUMP_BOLTS:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 20.0, (x, y, Z0), (0, 0, 1)))
    # śruby i tuleje pokryw łożysk
    for x in E.MAIN_X:
        for y in (-E.MAINCAP_BOLT_Y, E.MAINCAP_BOLT_Y):
            cuts.append(L.tapped_hole_tool(10.0, 1.5, 55.0, (x, y, 0.0), (0, 0, 1)))
            cuts.append(L.hole_tool(14.1, 6.0, (x, y, 0.0), (0, 0, 1), point=False))
    # czoło (−X): pompa oleju
    for (y, z) in E.OILPUMP_BOLTS_M6:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 14.0, (X0, y, z), (1, 0, 0)))
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 22.0, (X0, *E.OILPUMP_BOLT_M6X40), (1, 0, 0)))
    cuts.append(L.tapped_hole_tool(10.0, 1.5, 26.0, (X0, *E.OILPUMP_BOLT_M10), (1, 0, 0)))
    for (y, z) in E.OILPUMP_DOWELS:
        cuts.append(L.hole_tool(8.0, 8.0, (X0, y, z), (1, 0, 0), point=False))
    # tył (+X): obudowa uszczelniacza, kołki płyty/skrzyni, korki, czujnik położenia wału
    for (y, z) in E.REARSEAL_SCREWS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 13.0, (X1, y, z), (-1, 0, 0)))
    for (y, z) in BACKPLATE_DOWELS + GEARBOX_DOWELS_UP:
        cuts.append(L.hole_tool(10.0, 10.0, (X1, y, z), (-1, 0, 0), point=False))
    for (y, z) in GEARBOX_DOWELS_LOW:
        cuts.append(L.hole_tool(14.0, 12.0, (X1, y, z), (-1, 0, 0), point=False))
    for (y, z) in BACKPLATE_CSK:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 14.0, (X1, y, z), (-1, 0, 0)))
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (X1, *BACKPLATE_PAN), (-1, 0, 0)))
    for (y, z) in GEARBOX_BOLTS:
        cuts.append(L.tapped_hole_tool(12.0, 1.75, 24.0, (X1, y, z), (-1, 0, 0)))                       # śruby obudowy sprzęgła (skrzynia)
    cuts.append(L.hole_tool(22.0, 12.0, (X1, *REAR_GALLERY_PLUG), (-1, 0, 0), point=False))
    cuts.append(L.hole_tool(30.0, 9.0, (X1, *REAR_CORE_PLUG), (-1, 0, 0), point=False))
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (X1, CKP_YZ[0] + 16.0, CKP_YZ[1]), (-1, 0, 0)))
    cuts.append(L.hole_tool(CKP_BORE[0], CKP_BORE[1], (X1, *CKP_YZ), (-1, 0, 0)))
    cuts += _timing_taps()
    # ucho pompy wtryskowej: otwór piasty i 3 gwinty M8 kołnierza
    py, pz = E.PUMP_AXIS
    cuts.append(L.cyl("X", 64.0, 30.0, (PUMP_EAR["x0"] - 2, py, pz)))
    for a in (90, 210, 330):
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 16.0, (PUMP_EAR["x0"], py + 42 * math.cos(math.radians(a)),
                                                           pz + 42 * math.sin(math.radians(a))), (1, 0, 0)))
    # boki: zaślepki rdzeni, chłodnica oleju, czujniki, bagnet, powrót oleju z turbo, kanał oleju z tyłu
    for (x, s) in CORE_PLUGS:
        cuts.append(L.hole_tool(35.0, 9.0, (x, s * 88.0, CORE_PLUG_Z), (0, -s, 0), point=False))
    for (x, z, m) in COOLER_BOSSES:
        cuts.append(L.tapped_hole_tool(m, F.pitch(m), 20.0, (x, -104.0, z), (0, 1, 0)))
    cuts.append(L.tapped_hole_tool(14.0, 1.5, 16.0, (X0 + 40.0, -104.0, 60.0), (0, 1, 0)))     # czujnik ciśnienia oleju
    cuts.append(L.hole_tool(10.2, 30.0, (X0 + 70.0, -104.0, 20.0), (0, 1, 0)))                 # rurka bagnetu
    cuts.append(L.hole_tool(14.0, 20.0, (E.XC[3] - 20.0, -102.0, 120.0), (0, 1, 0)))           # powrót oleju z turbo
    for dz in (-17.0, 17.0):
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (E.XC[3] - 20.0, -102.0, 120.0 + dz), (0, 1, 0)))
    cuts.append(L.hole_tool(10.0, X1 - X0 - 40.0, (X1, *GALLERY), (-1, 0, 0), point=False))    # główny kanał olejowy
    for (x, y, z) in JET_POS:                                                                  # gwinty śrub dysz chłodzenia
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 12.0, (x, y + 1.0, z), (0, -1, 0)))
    body = L.cut(body, *cuts)
    # nadlewy pod dysze chłodzenia (wewnątrz skrzyni)
    pads = [L.cyl("Y", 20.0, 3.0, (x, y - 2.0, z)).cut(L.cyl("Y", 6.8, 6.0, (x, y - 4.0, z))) for (x, y, z) in JET_POS]
    return L.fuse(body, *pads)


# ----------------------------------------------------------------------------------------------
# Pokrywy łożysk, panewki, podkładki oporowe
# ----------------------------------------------------------------------------------------------
def main_cap(thrust=False):
    """Układ lokalny: oś wału = oś X, środek pokrywy w 0; pokrywa poniżej płaszczyzny podziału z = 0."""
    W, H, r = CAP_HALF_W, E.MAINCAP_H, RHOUSE
    m = (0.0, -r)
    segs = [("L", (-W, 0), (-r, 0)), ("A", (-r, 0), m, (r, 0)), ("L", (r, 0), (W, 0)), ("L", (W, 0), (W, -26)),
            ("L", (W, -26), (W - 8, -H)), ("L", (W - 8, -H), (-W + 8, -H)), ("L", (-W + 8, -H), (-W, -26)), ("L", (-W, -26), (-W, 0))]
    cap = L.yz_prism(segs, -BULK_T / 2, BULK_T / 2)
    pockets = []
    for s in (-1, 1):                       # odciążenia boczne
        pk = L.rpoly([(s * 14.0, -H + 7), (s * 30.0, -H + 7), (s * 40.0, -24.0)], 3.0)
        for x0, x1 in ((BULK_T / 2 - 3.0, BULK_T / 2 + 1), (-BULK_T / 2 - 1, -BULK_T / 2 + 3.0)):
            pockets.append(L.yz_prism(pk, x0, x1))
    for y in (-E.MAINCAP_BOLT_Y, E.MAINCAP_BOLT_Y):
        pockets.append(L.hole_tool(11.0, H + 2, (0, y, -H), (0, 0, 1), point=False))
        pockets.append(L.hole_tool(14.1, 6.0, (0, y, 0.0), (0, 0, -1), point=False))
        pockets.append(L.hole_tool(22.0, 0.8, (0, y, -H), (0, 0, 1), point=False))
    pockets.append(L.hole_tool(6.0, 10.0, (0, 0, -r), (0, 0, -1)))                     # otwór smarowania (dół panewki)
    if thrust:
        for x0, x1 in ((BULK_T / 2 - 2.3, BULK_T / 2 + 1), (-BULK_T / 2 - 1, -BULK_T / 2 + 2.3)):
            pockets.append(L.half_tube_x(r - 0.5, 46.4, x0, x1, upper=False))
    cap = L.cut(cap, *pockets)
    return L.try_chamfer(cap, "|X", 0.8)


def main_shell(upper=True):
    """Półpanewka łożyska głównego: górna (w bloku, z rowkiem i otworem olejowym) lub dolna (w pokrywie)."""
    w = 20.0
    sh = L.half_tube_x(RJ, RHOUSE, -w / 2, w / 2, upper=upper)
    tang = L.box(w / 2 - 4.5, w / 2 - 0.5, -RHOUSE - 1.2, -RHOUSE + 0.5, 0.0, 3.0) if upper else \
        L.box(w / 2 - 4.5, w / 2 - 0.5, -RHOUSE - 1.2, -RHOUSE + 0.5, -3.0, 0.0)
    sh = L.fuse(sh, tang)
    if upper:
        groove = L.half_tube_x(RJ - 1, RJ + 0.9, -2.0, 2.0, upper=True)
        hole = L.cyl("Z", 5.0, 10.0, (0, 0, RJ - 2))
        sh = L.cut(sh, groove, hole)
    return sh


def thrust_washer():
    """Półpierścień oporowy (górny), grubość 2,3 mm, z dwoma rowkami olejowymi; układ lokalny jak panewka."""
    t = 2.3
    ring = L.half_tube_x(RHOUSE - 0.5 + 0.6, 46.0, 0.0, t, upper=True)
    grooves = []
    for a in (55.0, 125.0):
        c = (0.0, 40.0 * math.cos(math.radians(a)), 40.0 * math.sin(math.radians(a)))
        grooves.append(L.box(-1, 0.6, -2.5, 2.5, -8, 8).rotate(Vec(0, 0, 0), Vec(1, 0, 0), a - 90).translate(Vec(*c)))
    return L.cut(ring, *grooves)


# ----------------------------------------------------------------------------------------------
# Wał korbowy
# ----------------------------------------------------------------------------------------------
def _pin_yz(c):
    ph = math.radians(v("crank_pin_phase_deg")[c])
    return (-E.R * math.sin(ph), E.R * math.cos(ph))


def _web(x0, x1, phase_deg):
    """Ramię z przeciwciężarem (zarys w YZ; czop korbowy w kierunku +Z przed obrotem)."""
    R = E.R
    hub = L.circle_hull([(0.0, 0.0, 44.0), (0.0, R, RPIN + 9.0)])
    rc = v("counterweight_r")
    P = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))   # noqa: E731
    cw = [("A", P(rc, 210), P(rc, 270), P(rc, 330)), ("L", P(rc, 330), P(36, 12)), ("L", P(36, 12), P(36, 168)),
          ("L", P(36, 168), P(rc, 210))]
    w = L.fuse(L.yz_prism(hub, x0, x1), L.yz_prism(cw, x0, x1))
    w = L.try_chamfer(w, "|X", 1.5)
    return w.rotate(Vec(0, 0, 0), Vec(1, 0, 0), phase_deg)


def crankshaft():
    """Układ lokalny = układ silnika (oś X, początek w połowie długości). Czop korbowy cylindra c w (−R·sinφ, R·cosφ)."""
    JW, JWT, WT = E.JW, v("thrust_journal_w"), v("crank_web_t")
    f = 2.5
    parts, cuts = [], []
    jw = [JW, JW, JWT, JW, JW]
    for k, x in enumerate(E.MAIN_X):
        parts.append(L.cyl("X", 2 * RJ, jw[k], (x - jw[k] / 2, 0, 0)))
        if k > 0:
            parts.append(L.fillet_ring(RJ, f, x - jw[k] / 2, outward=False))
        if k < 4:
            parts.append(L.fillet_ring(RJ, f, x + jw[k] / 2, outward=True))
    for c, xc in enumerate(E.XC):
        ph = v("crank_pin_phase_deg")[c]
        y, z = _pin_yz(c)
        xa = E.MAIN_X[c] + jw[c] / 2
        xb = E.MAIN_X[c + 1] - jw[c + 1] / 2
        wt_a = WT - ((JWT - JW) / 2 if c == 2 else 0.0)
        wt_b = WT - ((JWT - JW) / 2 if c + 1 == 2 else 0.0)
        pa, pb = xa + wt_a, xb - wt_b
        parts.append(_web(xa, pa, ph))
        parts.append(_web(pb, xb, ph))
        parts.append(L.cyl("X", 2 * RPIN, pb - pa, (pa, y, z)))
        parts.append(L.fillet_ring(RPIN, f, pa, outward=False, axis_pos=(y, z)))
        parts.append(L.fillet_ring(RPIN, f, pb, outward=True, axis_pos=(y, z)))
        # wiercenie olejowe: czop główny c → czop korbowy c (przelotowe przez czop korbowy)
        a = math.atan2(z, y) + math.radians(35)
        A = (E.MAIN_X[c] + 3.0, RJ * math.cos(a), RJ * math.sin(a))
        B = (xc - 3.0, y, z)
        u = Vec(*B) - Vec(*A)
        u = u.normalized()
        p0 = Vec(*A) - u * 4.0
        p1 = Vec(*B) + u * (RPIN + 3.0)
        cuts.append(L.cyl_between((p0.x, p0.y, p0.z), (p1.x, p1.y, p1.z), 6.0))
    # przód: czop uszczelniacza (z płaskami napędu pompy oleju), gniazdo koła zębatego z wpustem, gniazdo koła pasowego
    x_front = E.MAIN_X[0] - JW / 2
    x_seal_end = E.BELT_X0 + 6.0
    x_gear_end = E.DAMPER_X1 + 4.0
    x_nose = E.DAMPER_X1 - E.DAMPER_W - 2.0
    parts.append(L.cyl("X", 45.0, x_front - x_seal_end, (x_seal_end, 0, 0)))
    parts.append(L.cyl("X", 35.0, x_seal_end - x_gear_end + 0.5, (x_gear_end, 0, 0)))
    parts.append(L.cyl("X", 32.0, x_gear_end - x_nose + 0.5, (x_nose, 0, 0)))
    cuts.append(L.box(E.BLOCK_X0 - E.OILPUMP_T, E.BLOCK_X0 - 2.0, -30, 30, 19.0, 30).fuse(
        L.box(E.BLOCK_X0 - E.OILPUMP_T, E.BLOCK_X0 - 2.0, -30, 30, -30, -19.0)))               # płaski napęd wirnika pompy
    cuts.append(L.box(E.BELT_X1 - 1.0, x_seal_end - 3.0, -2.5, 2.5, 17.5 - 3.0, 18.0))           # rowek wpustu
    cuts.append(L.hole_tool(12.5, 38.0, (x_nose, 0, 0), (1, 0, 0), csink=14.6))                # gwint M14×1,5 śruby koła (D)
    cuts.append(L.revolve([(0, x_nose - 0.1), (16.0 + 0.1, x_nose - 0.1), (16.0 + 0.1, x_nose + 1.0)], axis="X"))
    # tył: czop uszczelniacza i kołnierz koła zamachowego
    x_rear = E.MAIN_X[4] + JW / 2
    parts.append(L.cyl("X", 70.0, 12.5, (x_rear - 0.5, 0, 0)))
    parts.append(L.cyl("X", 80.0, 234.0 - x_rear - 12.0, (x_rear + 12.0, 0, 0)))
    parts.append(L.revolve([(0, 234.0), (50.0, 234.0), (50.0, E.REAR_X - 1.0), (49.0, E.REAR_X), (0, E.REAR_X)], axis="X"))
    for (y, z) in E.FLYWHEEL_BOLTS:
        cuts.append(L.tapped_hole_tool(10.0, 1.0, 18.0, (E.REAR_X, y, z), (-1, 0, 0)))
    cuts.append(L.hole_tool(8.0, 8.0, (E.REAR_X, 0.0, 30.0), (-1, 0, 0), point=False))         # kołek ustalający 12H1301L
    cuts.append(L.hole_tool(15.0, 16.0, (E.REAR_X, 0, 0), (-1, 0, 0), point=False))            # gniazdo łożyska pilotującego
    crank = L.fuse(*parts)
    return L.cut(crank, *cuts)


def crank_key():
    """Wpust czółenkowy/pryzmatyczny koła zębatego (LEK100080L): 5 × 5 × 25 – D. Układ lokalny: w rowku, oś X."""
    return L.try_fillet(L.box(-12.5, 12.5, -2.5, 2.5, 0.0, 5.0), "|Z", 2.4)


# ----------------------------------------------------------------------------------------------
# Koło zamachowe, wieniec, płyta tylna, obudowa uszczelniacza
# ----------------------------------------------------------------------------------------------
FW_T = E.FLYWHEEL_T
FW_RING_W = 14.0
FW_R_SEAT = 136.0


def flywheel():
    """Układ lokalny: x = 0 – powierzchnia przylegania do kołnierza wału, oś +X (w stronę skrzyni biegów)."""
    prof = [(20.0, 0.0), (58.0, 0.0), (58.0, 4.0), (FW_R_SEAT, 4.0), (FW_R_SEAT, FW_RING_W), (140.0, FW_RING_W),
            (140.0, FW_T - 1.0), (139.0, FW_T), (75.0, FW_T), (75.0, FW_T - 4.0), (58.0, FW_T - 4.0), (58.0, 22.0),
            (20.0, 22.0)]
    body = L.revolve(prof, axis="X")
    cuts = []
    for (y, z) in E.FLYWHEEL_BOLTS:
        cuts.append(L.hole_tool(10.5, 24.0, (-1.0, y, z), (1, 0, 0), point=False))
    cuts.append(L.hole_tool(8.0, 8.0, (-0.01, 0.0, 30.0), (1, 0, 0), point=False))
    for (y, z) in E.CLUTCH_DOWELS:
        cuts.append(L.hole_tool(8.0, 9.0, (FW_T, y, z), (-1, 0, 0), point=False))
    for k in range(6):                                    # gwinty śrub docisku sprzęgła (śruby – zestaw sprzęgła)
        a = math.radians(15 + 60 * k)
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 14.0, (FW_T, 118.0 * math.cos(a), 118.0 * math.sin(a)), (-1, 0, 0)))
    for k in range(36):                                   # znaczniki koła impulsowego (36 − 2) – ZAŁOŻENIE
        if k in (0, 1):
            continue
        a = math.radians(10 * k)
        cuts.append(L.hole_tool(6.0, 5.0, (4.0, 124.5 * math.cos(a), 124.5 * math.sin(a)), (1, 0, 0), point=False))
    for k in range(6):                                    # otwory wyważające / odciążenia
        a = math.radians(30 * (2 * k + 1))
        cuts.append(L.hole_tool(18.0, 14.0, (4.0, 98.0 * math.cos(a), 98.0 * math.sin(a)), (1, 0, 0)))
    return L.cut(body, *cuts)


def ring_gear():
    """Wieniec zębaty (DAM8566L) – układ lokalny jak koło zamachowe; fazki zębów od strony rozrusznika (−X)."""
    pl = L.plane("YZ", (0.0, 0, 0))
    f = L.poly_face(pl, L.spur_ring_outline(int(E.RING_Z), E.RING_M), holes=[(0.0, 0.0, FW_R_SEAT)])
    ring = L.extrude(f, Vec(FW_RING_W, 0, 0))
    ra = E.RING_RP + E.RING_M
    env = L.revolve([(FW_R_SEAT - 1, -0.1), (ra - 2.2, -0.1), (ra + 0.1, 2.0), (ra + 0.1, FW_RING_W + 0.1), (FW_R_SEAT - 1, FW_RING_W + 0.1)], axis="X")
    return ring.intersect(env)


def backplate():
    """Płyta tylna silnika (ERR6157), blacha 2,5 mm w x ∈ [X1, X1 + 2,5] – zarys D."""
    X1, t = E.BLOCK_X1, E.BACKPLATE_T
    outline = L.circle_hull(BACKPLATE_CIRCLES)
    holes = [(0.0, 0.0, E.REARSEAL_R + 14.0)]
    holes += [(y, z, 5.1) for (y, z) in BACKPLATE_DOWELS + GEARBOX_DOWELS_UP] + [(y, z, 7.1) for (y, z) in GEARBOX_DOWELS_LOW]
    holes += [(y, z, 6.6) for (y, z) in GEARBOX_BOLTS]
    holes += [(y, z, 6.5) for (y, z) in E.RCOVER_LUGS if _in_backplate(y, z)]       # przejście nadlewu zaczepu osłony
    holes += [(CKP_YZ[0], CKP_YZ[1], 10.0), (CKP_YZ[0] + 16.0, CKP_YZ[1], 3.4), (*BACKPLATE_PAN, 3.4), (*REAR_CORE_PLUG, 16.0)]
    plate = L.yz_prism(outline, X1, X1 + t)
    bead = L.revolve([(128.0, X1 + t - 0.01), (134.0, X1 + t - 0.01), (132.0, X1 + t + 1.2), (130.0, X1 + t + 1.2)], axis="X")
    plate = L.fuse(plate, bead)
    cuts = [L.hole_tool(8.6, t + 3, (X1 + t + 1.2, y, z), (-1, 0, 0), csink=16.4 + 2.4, point=False) for (y, z) in BACKPLATE_CSK]
    cuts += [L.cyl("X", 2 * h[2], t + 4, (X1 - 1, h[0], h[1])) for h in holes]
    cuts.append(L.cyl("X", 84.0, t + 4, (X1 - 1, *E.STARTER_AXIS)))
    return L.cut(plate, *cuts)


def rear_seal_housing():
    """Obudowa tylnego uszczelniacza wału z uszczelniaczem (ERR7028): x ∈ [X1, X1 + 10]."""
    X1 = E.BLOCK_X1
    outline = L.circle_hull([(y, z, 9.5) for (y, z) in E.REARSEAL_SCREWS] + [(0.0, 0.0, 66.0)])
    body = L.yz_prism(outline, X1, X1 + 10.0, holes=[(0.0, 0.0, 50.0)])
    spigot = L.tube("X", 103.6, 100.0, 6.0, (X1 - 6.0, 0, 0))
    cuts = [L.hole_tool(6.6, 12.0, (X1 + 10.0, y, z), (-1, 0, 0), point=False) for (y, z) in E.REARSEAL_SCREWS]
    housing = L.cut(L.fuse(body, spigot), *cuts)
    seal = L.revolve([(40.0, X1 + 1.5), (50.0, X1 + 1.5), (50.0, X1 + 9.0), (44.0, X1 + 9.0), (40.4, X1 + 7.0),
                      (40.0, X1 + 5.0), (41.5, X1 + 3.5)], axis="X")
    return L.fuse(housing, seal)


def core_plug(d, depth=8.0, t=1.5):
    """Zaślepka miseczkowa: układ lokalny – oś +Z na zewnątrz, dno w z = 0, krawędź w z = depth."""
    r = d / 2.0
    return L.revolve([(0, 0.0), (r - t, 0.0), (r - t, depth - t), (r, depth - t), (r, depth), (r - t - 0.6, depth),
                      (r - t - 0.6, t), (0, t + 1.2)])


def cooling_jet():
    """Dysza chłodzenia tłoka (ERR5197): oczko banjo (oś Y, płaszczyzna przylgowa y = 0, wnętrze w −Y… +Y)
    i rurka wygięta ku denku tłoka. Układ lokalny: środek oczka w 0, oś śruby wzdłuż Y."""
    eye = L.tube("Y", 18.0, 8.2, 9.0, (0, 0.0, 0)).translate(Vec(0, 0, 0))
    tube_pts = [(0.0, 4.5, 6.0), (0.0, 8.0, 18.0), (6.0, 12.0, 46.0), (10.0, 16.0, 62.0)]
    tb = L.bent_tube(tube_pts, 6.0, 3.6, bend_r=10.0)
    nozzle = L.cyl_between((10.0, 16.0, 62.0), (10.6, 16.4, 66.0), 7.0)
    return L.fuse(eye, tb, nozzle)
