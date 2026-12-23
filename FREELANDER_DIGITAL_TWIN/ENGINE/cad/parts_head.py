"""
Głowica i rozrząd zaworowy: uszczelka, głowica (kanały, gniazda, prowadnice, otwory wtryskiwaczy/świec, łoża wałka),
nośnik wałka, wałek rozrządu, zawory, gniazda, prowadnice, uszczelniacze trzonków, sprężyny, talerzyki, kliny,
popychacze hydrauliczne, ucho do podnoszenia. Pokrywa wałka i osłona silnika: parts_cover.py.
Układ głowicy i nośnika wałka (kolumny śrub i wnęki wtryskiwaczy po stronie −Y, skrzynka wylotu cieczy i blok ucha przy
końcu od rozrządu, gładka ściana kolektorów +Y) – rysunek JLR LB0011 (C); wymiary – D, otwory płaszczyzny – pomiar uszczelki.

Bryły nieruchome – w układzie silnika. Zawór: początek w środku czoła grzybka, trzonek w +Z.
Gniazdo, prowadnica, sprężyna, uszczelniacz: początek na osi zaworu w podanej płaszczyźnie (patrz funkcje).
"""
from __future__ import annotations

import math

import cadquery as cq

import cadlib as L
import engine_layout as E
from engine_layout import v

Vec = cq.Vector
X0, X1 = E.BLOCK_X0, E.BLOCK_X1
HW = E.HEAD_HW
Z0 = E.HEAD_Z0
CAMZ = E.CAM_Z
RJC = v("cam_journal_d") / 2.0
VALVES = [(c, kind, E.valve_x(xc, kind)) for c, xc in enumerate(E.XC, start=1) for kind in ("EX", "IN")]   # W-D-D-W-W-D-D-W
VD = {"IN": (v("inlet_valve_d"), v("inlet_valve_stem_d"), v("inlet_valve_len")),
      "EX": (v("exhaust_valve_d"), v("exhaust_valve_stem_d"), v("exhaust_valve_len"))}
INSERT_H = 7.0
INSERT_WALL = 2.0          # D: ścianka gniazda wstawianego; przy 3,5 mm gniazda dolotu i wydechu nachodziły na siebie
                           # (rozstaw zaworów 41 mm ograniczony gniazdami popychaczy ⌀33 i łożyskami wałka)
GUIDE_OD = 12.0
TAPPET_BORE = v("tappet_d")
BRIDGE_TOP = CAMZ + 26.0      # górna płaszczyzna końców mostków nośnika (łby FB106075L) – D
WOUT_DEPTH = 14.0      # komora wylotu cieczy w skrzynce głowicy (za nią kolumna śruby nr 1; płaszcz niezamodelowany) – D
SEAL_BORE = 42.0


PORT_BEND_Z = 17.0     # koniec odcinka pionowego nad czołem zaworu (VALVE_Z +) – D
PORT_MID_Y = 34.0      # punkt środkowy osi kanału: y = 34, z = VALVE_Z + 21 – kanał przechodzi pod gniazdem sprężyny (D)
PORT_MID_Z = 21.0
PORT_FLARE_Y = HW - 16.0   # początek przejścia kanału okrągłego w wylot prostokątny (odlew) – D
PORT_END_Y = HW + 6.0      # koniec narzędzia kanału (za przylgą kolektorów)


def port_exit(c, kind):
    """(x, z) środka wylotu kanału na przylgi kolektorów (ściana +Y)."""
    xc = E.XC[c - 1]
    away = 1 if E.valve_x(xc, kind) > xc else -1
    return xc + away * E.PORT_EXIT_DX, E.PORT_Z[kind]


def _port_points(c, kind):
    """Oś kanału: pionowo nad gniazdem, łuk, prawie poziomo pod gniazdem sprężyny (odchylenie od osi zaworu na
    zewnątrz – omija wtryskiwacz), wznios do wylotu na ścianie +Y."""
    xc = E.XC[c - 1]
    xv = E.valve_x(xc, kind)
    away = 1 if xv > xc else -1
    xo, zo = port_exit(c, kind)
    return [(xv, 0.0, E.VALVE_Z + 1.0), (xv, 0.0, E.VALVE_Z + PORT_BEND_Z),
            (xc + away * E.PORT_MID_DX[kind], PORT_MID_Y, E.VALVE_Z + PORT_MID_Z), (xo, PORT_END_Y, zo)]


def port_tool(c, kind):
    """Narzędzie kanału: gardziel nad gniazdem, kanał okrągły ⌀ PORT_D, przejście (loft) w wylot o przekroju prostokąta
    z zaokrąglonymi narożami (PORT_MOUTH) w płaszczyźnie przylgi, odcinek prosty przez przylgę."""
    pts = _port_points(c, kind)
    d = E.PORT_D[kind]
    p2, p3 = Vec(*pts[2]), Vec(*pts[3])
    tf = (PORT_FLARE_Y - p2.y) / (p3.y - p2.y)
    pf = p2 + (p3 - p2) * tf
    tube = L.bent_tube(pts[:3] + [(pf.x, pf.y, pf.z)], d, bend_r=18.0)
    w, h, r = E.PORT_MOUTH[kind]
    xo, zo = pts[3][0], pts[3][2]
    yface = HW + 2.0
    sec0 = cq.Wire.makeCircle(d / 2.0, pf, (p3 - p2).normalized())
    sec1 = L.wire(L.plane("XZ", (0.0, yface, 0.0)), L.rect(xo, zo, w, h, r))
    flare = cq.Solid.makeLoft([sec0, sec1], False)
    mouth = L.xz_prism(L.rect(xo, zo, w, h, r), yface, PORT_END_Y)
    # gardziel nad gniazdem (⌀ o 1 mm większa od kanału: współosiowe walce o równej średnicy psują sumę brył OCC)
    throat = L.cyl("Z", d + 1.0, E.GUIDE_Z0 + 2.0 - (E.VALVE_Z + 1.0), (pts[0][0], 0, E.VALVE_Z + 1.0))
    return L.fuse(tube, flare, mouth, throat)


def manifold_taps():
    """{nazwa: (x, z)} gwintów M8 kolektorów w ścianie +Y."""
    out = {}
    for prefix, lst in (("TAP.EXS", E.EXH_STUDS), ("TAP.EXE", E.EXH_SCREWS), ("TAP.INS", E.INL_SCREWS), ("TAP.INT", E.INL_STUDS)):
        for i, p in enumerate(lst, start=1):
            out[f"{prefix}.{i}"] = p
    return out


# ----------------------------------------------------------------------------------------------
# Uszczelka pod głowicę (LVB100920 – 1,20 mm, 2 otwory identyfikacyjne)
# ----------------------------------------------------------------------------------------------
def _corner_opening(sign):
    pts = [(sign * x, y) for (x, y) in E.HG_CORNER]
    return L.rpoly(pts if sign > 0 else pts[::-1], 2.5)


def head_gasket():
    """Obrys i otwory – pomiar ze zdjęć trzech uszczelek (engine_layout: HG_*); grubość 1,20 mm (katalog)."""
    t, D = E.GASKET_T, E.DECK
    z0, z1 = D - 1.0, D + t + 1.0
    body = L.xy_prism(L.rpoly(E.HG_OUTLINE, 3.5), D, D + t)
    ring = E.HG_BORE_D + 7.0
    cuts = [L.cyl("Z", ring, t + 2.0, (xc, 0, z0)) for xc in E.XC]
    for i, (x, y) in enumerate(E.HEAD_BOLTS):
        if (x, y) in E.HEAD_DOWELS:
            cuts.append(L.cyl("Z", 14.2, t + 2.0, (x, y, z0)))                       # okrągły otwór na pierścień ustalający
        elif abs(x) < 150.0:                                                       # otwory „grzybkowe”: śruba + przelot oleju/odma
            w, h, yc = E.HG_FRONT_OPEN if y < 0 else E.HG_REAR_OPEN
            cuts.append(L.xy_prism(L.rect(x, yc, w, h, 6.0), z0, z1))
            cuts.append(L.cyl("Z", 2 * E.HG_BOLT_R, t + 2.0, (x, y, z0)))
    cuts += [L.xy_prism(_corner_opening(s_), z0, z1) for s_ in (-1, 1)]            # narożne otwory +Y (śruby nr 2 i 10)
    cuts += [L.cyl("Z", d, t + 2.0, (x, y, z0)) for (x, y, d) in E.HG_HOLES]
    cuts += [L.xy_prism(L.slot(*E.hg_slot(*f)), z0, z1) for f in E.HG_SLOTS]
    cuts.append(L.cyl("Z", 8.0, t + 2.0, (*E.HEAD_OIL_FEED, z0)))
    cuts.append(L.cyl("Z", E.HG_REAR_HOLE[2], t + 2.0, (*E.HG_REAR_HOLE[:2], z0)))
    cuts += [L.cyl("Z", 4.7, t + 2.0, (x, y, z0)) for (x, y) in E.HG_ID_HOLES]     # 2 otwory ID = 1,20 mm
    cuts += [L.cyl("Z", 5.0, t + 2.0, (x, y, z0)) for (x, y) in E.HG_RIVETS]
    body = L.cut(body, *cuts)
    # pierścienie ogniowe (stal, stan po dokręceniu – grubość równa uszczelce): jako osobne bryły do wyróżnienia
    rings = [L.tube("Z", ring, E.HG_BORE_D, t, (xc, 0, D)) for xc in E.XC]
    return cq.Compound.makeCompound([body, *rings])


HEAD_RLUGS = [p for p in E.RCOVER_LUGS if p[1] >= E.DECK]                      # zaczepy osłony tylnej na głowicy


FRONT_PLATE_T = 12.0       # grubość ścianki czołowej głowicy pod nadlewy osłon rozrządu – D
LUG_EAR_X = (X0 - 12.0, X0 + 2.0)   # uszy zaczepów osłony górnej poza obrysem głowicy (|y| 76) – D
LUG_EAR_DEPTH = (5.5, 12.0)         # głębokość nasady ucha za czołem: dolne kończy się przed kołnierzem króćca wylotu cieczy – D


def _timing_bosses():
    """Ścianki czołowe i nadlewy głowicy: osłona wewnętrzna górna (5 śrub), kominki i zaczepy osłony zewnętrznej górnej,
    tył: zaczepy i kominek osłony paska pompy, śruby płyty wewnętrznej, nadlew mimośrodu napinacza tylnego."""
    xi = E.FCOVER_INNER_X[1]
    xr = E.RCOVER_INNER_X[0]
    front = L.circle_hull([(-66.0, 331.0, 9.5), (-66.5, Z0 + 9.5, 9.5), (-40.0, CAMZ - 9.0, 9.0), (-20.0, Z0 + 9.0, 9.0), (-10.0, CAMZ - 9.0, 9.0)])
    rear = L.circle_hull([(-67.0, Z0 + 9.0, 9.0), (-80.0, 262.0, 8.0), (-69.0, 297.0, 9.0), (-40.0, 352.0, 9.0), (-20.0, Z0 + 9.0, 9.0)])
    out = [L.yz_prism(front, X0, X0 + FRONT_PLATE_T), L.yz_prism(rear, X1 - 14.0, X1)]
    for (y, z), dp in zip(E.FCOVER_UPPER_LUGS, LUG_EAR_DEPTH):
        s_ = 1.0 if y > 0 else -1.0
        out.append(L.yz_prism(L.circle_hull([(y, z, 6.8), (s_ * 62.0, z, 10.0)]), X0, X0 + dp))
        out.append(L.xboss(y, z, 13.6, *LUG_EAR_X))             # przed czołem: obok ścianki osłony wewnętrznej (|y| ≤ 77,3)
    out += [L.xboss(y, z, 14.0, X0, xi) for (y, z) in E.FCOVER_INNER_UPPER_SCREWS + E.FCOVER_UPPER_TOWERS]
    out += [L.xboss(y, z, 12.0, LUG_EAR_X[0], E.FCOVER_LUG_FACE) for (y, z) in E.FCOVER_UPPER_LUGS]
    out += [L.xboss(y, z, 12.0, X1, E.RCOVER_LUG_FACE) for (y, z) in HEAD_RLUGS]
    out += [L.xboss(y, z, 14.0, X1, xr) for (y, z) in E.RCOVER_INNER_SCREWS + E.RCOVER_TOWERS]
    out.append(L.xboss(*E.RTENS_BOLT, 28.0, X1, E.RTENS_BOSS_X))
    return out


def _timing_taps():
    xi = E.FCOVER_INNER_X[1]
    xr = E.RCOVER_INNER_X[0]
    out = [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_INNER, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_INNER_UPPER_SCREWS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_TOWER_HEAD, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_UPPER_TOWERS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_LUG, (E.FCOVER_LUG_FACE, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_UPPER_LUGS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_RLUG, (E.RCOVER_LUG_FACE, y, z), (-1, 0, 0)) for (y, z) in HEAD_RLUGS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_RINNER, (xr, y, z), (-1, 0, 0)) for (y, z) in E.RCOVER_INNER_SCREWS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_RTOWER, (xr, y, z), (-1, 0, 0)) for (y, z) in E.RCOVER_TOWERS]
    out.append(L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_RTENS, (E.RTENS_BOSS_X, *E.RTENS_BOLT), (-1, 0, 0)))
    return out


# ----------------------------------------------------------------------------------------------
# Głowica
# ----------------------------------------------------------------------------------------------
TUNNEL_X = (X0 + 14.0, X1 - 14.0)
TUNNEL_Z = CAMZ - 29.0                   # dno wanny wałka w głowicy
WATER_H = {-1: 12.0, 1: 8.0}             # głębokość kieszeni wodnych nad przylgą (strona −Y / +Y: pod kanałami) – D
DRAIN_F_TOP = (-21.0, CAMZ - 23.0)       # (y, z) końca ukośnego spływu −Y w wannie wałka
DRAIN_R_TOP = (202.5, 22.0, CAMZ - 23.0)  # (|x|, y, z) końca spływów narożnych +Y
FEED_D, FEED_Z = 7.0, CAMZ - 60.0        # zasilanie oleju: pion ⌀7 do z FEED_Z, dalej ukośnie ⌀5 do siodła łożyska nr 1
FEED_END = (E.MAIN_X[0] - 0.5, 0.0, CAMZ - RJC + 1.5)
INJ_PAD_R, INJ_PAD_R2 = 15.5, 10.5       # obrys podstawy: wokół wtryskiwacza i wokół śruby docisku
INJ_CLAMP_SLOT = (15.5, 7.0, 42.0, 22.0)  # wybranie ściany na docisk: ±x, w głąb, na zewnątrz, wysokość wzdłuż osi
INJ_SCREW_TAP = 21.0
CORE_PLUG_D, CORE_PLUG_YZ = 28.0, (-30.0, Z0 + 48.0)   # zaślepki LYB100430L na obu czołach – D
GALLERY_PLUG_TAP = 10.0                  # głębokość gwintu M14 × 1,5 korka DBM572L – D


def inj_plane(xc, t, out=0.0):
    """Płaszczyzna ⟂ osi wtryskiwacza w odległości t od końcówki: u = +X, v = ku środkowi silnika (−v = na zewnątrz)."""
    s_, c_ = math.sin(E.INJ_TILT), math.cos(E.INJ_TILT)
    return L.custom_plane(E.inj_point(xc, t, out), (1.0, 0.0, 0.0), (0.0, E.INJ_SIDE * s_, c_))


def inj_dir(sign=1.0):
    return (0.0, sign * E.INJ_SIDE * math.sin(E.INJ_TILT), sign * math.cos(E.INJ_TILT))


def deck_hole_tools():
    """Otwory przylgi głowicy zgodne z uszczelką: kieszenie wodne (WATER.n), ukośne spływy oleju z wanny wałka (DRAIN.*),
    zasilanie oleju łożyska wałka nr 1 (FEED)."""
    t = {}
    n = 0
    for (x, y, d) in E.HG_HOLES:
        n += 1
        t[f"WATER.{n}"] = L.cyl("Z", d, WATER_H[-1] + 1.0, (x, y, Z0 - 1.0))
    for (x, y, ln, w) in E.HG_SLOTS:
        n += 1
        t[f"WATER.{n}"] = L.xy_prism(L.slot(*E.hg_slot(x, y, ln, w)), Z0 - 1.0, Z0 + WATER_H[1])
    for i, (x, y) in enumerate(E.DRAINS_F, start=1):
        ty, tz = DRAIN_F_TOP
        dy = (ty - y) / (tz - Z0)
        t[f"DRAIN.F{i}"] = L.cyl_between((x, y - 1.5 * dy, Z0 - 1.5), (x, ty, tz), E.DRAIN_D)
    for i, (x, y) in enumerate(E.DRAINS_R, start=1):
        tx, ty, tz = DRAIN_R_TOP
        tx = math.copysign(tx, x)
        k = 1.5 / (tz - Z0)
        t[f"DRAIN.R{i}"] = L.cyl_between((x - k * (tx - x), y - k * (ty - y), Z0 - 1.5), (tx, ty, tz), E.DRAIN_D)
    fx, fy = E.HEAD_OIL_FEED
    t["FEED"] = L.fuse(L.cyl("Z", FEED_D, FEED_Z - Z0 + 1.0, (fx, fy, Z0 - 1.0)), L.cyl_between((fx, fy, FEED_Z - 2.0), FEED_END, 5.0))
    return t


def head_cavity_tools():
    """Narzędzia wnęk głowicy (nazwane): gniazda popychaczy, prowadnic, gniazd zaworów, kanały, otwory wtryskiwaczy,
    świec i śrub, spływy i zasilanie oleju, kieszenie wodne, gwinty osprzętu. Używane przez cyl_head() i przez kontrolę
    minimalnych grubości ścianek (check_interference: walls)."""
    t = {}
    for c, kind, xv in VALVES:
        dh, ds, lv = VD[kind]
        t[f"TAPPET.{c}.{kind}"] = L.cyl("Z", TAPPET_BORE, CAMZ + 1 - E.SPRING_SEAT_Z, (xv, 0, E.SPRING_SEAT_Z))
        t[f"GUIDE.{c}.{kind}"] = L.cyl("Z", GUIDE_OD, E.SPRING_SEAT_Z + 0.5 - E.GUIDE_Z0, (xv, 0, E.GUIDE_Z0))
        t[f"INSERT.{c}.{kind}"] = L.cyl("Z", dh + 2 * INSERT_WALL, INSERT_H + 1, (xv, 0, Z0 - 1))
        t[f"PORT.{c}.{kind}"] = port_tool(c, kind)
    sx, sin_, sout, sh = INJ_CLAMP_SLOT
    for c, xc in enumerate(E.XC, start=1):           # otwory wtryskiwaczy (stopniowane) i świec żarowych
        t[f"INJ.{c}"] = L.fuse(
            L.cyl_between(E.inj_point(xc, -3.0), E.inj_point(xc, E.INJ_SEAT_T + 1.0), 7.5),       # rozpylacz ⌀7
            L.cyl_between(E.inj_point(xc, E.INJ_SEAT_T), E.inj_point(xc, E.INJ_NUT_T + 1.0), 17.4),  # nakrętka; dno = gniazdo podkładki
            L.cyl_between(E.inj_point(xc, E.INJ_NUT_T), E.inj_point(xc, E.INJ_PAD_T + 2.0), 21.0),
            L.cyl_between(E.inj_point(xc, E.INJ_PAD_T), E.inj_point(xc, 150.0), 2 * E.INJ_POCKET_R),   # wybranie ściany nad podstawą
            L.prism(inj_plane(xc, E.INJ_PAD_T), L.rpoly([(-sx, -sout), (sx, -sout), (sx, sin_), (-sx, sin_)], [0, 0, 5.0, 5.0]), sh))
        t[f"TAP.INJ.{c}"] = L.tapped_hole_tool(8.0, 1.25, INJ_SCREW_TAP, E.inj_point(xc, E.INJ_PAD_T, E.INJ_CLAMP_OUT), inj_dir(-1.0))
        t[f"GLOW.{c}"] = L.fuse(
            L.cyl_between(E.glow_point(xc, -3.0), E.glow_point(xc, 22.0), 5.6),
            L.frame_to(L.revolve([(0.0, 20.3), (2.8, 20.3), (4.5, 22.09), (0.0, 22.09)]), E.glow_point(xc, 0.0),
                       (0.0, E.INJ_SIDE * math.sin(E.GLOW_TILT), math.cos(E.GLOW_TILT))),                      # gniazdo stożkowe świecy
            L.cyl_between(E.glow_point(xc, 22.0), E.glow_point(xc, 45.0), 9.0),
            L.cyl_between(E.glow_point(xc, 44.0), E.glow_point(xc, 140.0), 16.0))          # łukowe wybranie: klucz, zacisk przewodu
    for i, (x, y) in enumerate(E.HEAD_BOLTS, start=1):
        t[f"HBOLT.{i}"] = L.cyl("Z", 12.2, E.HEAD_BOLT_SEAT_Z - Z0 + 2, (x, y, Z0 - 1))
    for name, (x, z) in manifold_taps().items():     # gwinty M8 kolektorów (szpilki, śruby)
        t[name] = L.tapped_hole_tool(8.0, 1.25, E.MANIFOLD_TAP, (x, HW + 2.0, z), (0, -1, 0))
    wx, wy, wz = E.WOUTLET_POS                       # komora i gwinty króćca wylotu cieczy
    t["WOUT"] = L.xz_prism(L.rpoly([(wx + dx, wz + dz) for (dx, dz) in E.WOUT_OPEN][::-1], 2.5), wy - 1.0, wy + WOUT_DEPTH)
    for i, (dx, dz) in enumerate(E.WOUTLET_SCREWS, start=1):
        t[f"TAP.WO.{i}"] = L.tapped_hole_tool(8.0, 1.25, 15.0, (wx + dx, wy, wz + dz), (0, 1, 0))
    for i, (x, z) in enumerate(E.LIFT_BOLTS, start=1):
        t[f"TAP.LIFT.{i}"] = L.tapped_hole_tool(8.0, 1.25, 14.0, (x, E.LIFT_BLOCK[2], z), (0, 1, 0))
    t["TAP.DIP"] = L.tapped_hole_tool(8.0, 1.25, 12.0, E.DIP_BRACKET, (0, 1, 0))
    gx, gz = E.HEAD_GALLERY_PLUG
    t["TAP.GALLERY"] = L.tapped_hole_tool(14.0, 1.5, GALLERY_PLUG_TAP, (gx, -HW, gz), (0, 1, 0))
    for i, (xs, d) in enumerate(((X0, 1), (X1, -1)), start=1):
        t[f"CORE.{i}"] = L.hole_tool(CORE_PLUG_D, 8.0, (xs, *CORE_PLUG_YZ), (d, 0, 0), point=False)
    for i, (x, y) in enumerate(E.CARRIER_BOLTS, start=1):
        t[f"TAP.CARRIER.{i}"] = L.tapped_hole_tool(6.0, 1.0, 18.0, (x, y, CAMZ), (0, 0, -1))
    t["TUNNEL"] = L.box(*TUNNEL_X, -E.CAM_TUNNEL_HW, E.CAM_TUNNEL_HW, TUNNEL_Z, CAMZ + 1.0)   # wanna wałka (tylko kontrola ścianek)
    t.update(deck_hole_tools())
    return t


def head_wall_pairs():
    """Pary wnęk, między którymi musi zostać ścianka (minimum w check_interference). Pomija pary połączone z założenia
    (kanał–prowadnica–gniazdo tego samego zaworu, spływ–wanna wałka)."""
    pairs = []
    pos = {}                                         # położenia (x, y) otworów przylgi i gwintów – do wyszukania sąsiadów
    for i, p in enumerate(E.HEAD_BOLTS, start=1):
        pos[f"HBOLT.{i}"] = p
    for i, h in enumerate(list(E.HG_HOLES) + list(E.HG_SLOTS), start=1):
        pos[f"WATER.{i}"] = h[:2]
    for i, p in enumerate(E.DRAINS_F, start=1):
        pos[f"DRAIN.F{i}"] = p
    for i, p in enumerate(E.DRAINS_R, start=1):
        pos[f"DRAIN.R{i}"] = p
    pos["FEED"] = E.HEAD_OIL_FEED
    ks = sorted(pos)
    pairs += [(a, b) for i, a in enumerate(ks) for b in ks[i + 1:] if math.dist(pos[a], pos[b]) < 30.0]
    for c, xc in enumerate(E.XC, start=1):
        near = [k for k in ks if abs(pos[k][0] - xc) < 62.0]
        for kind in ("IN", "EX"):
            o = "EX" if kind == "IN" else "IN"
            for other in (f"PORT.{c}.{kind}", f"INSERT.{c}.{kind}", f"GUIDE.{c}.{kind}", f"TAPPET.{c}.{kind}"):
                pairs += [(f"INJ.{c}", other), (f"GLOW.{c}", other)]
            pairs.append((f"PORT.{c}.{kind}", f"TAPPET.{c}.{kind}"))
            pairs += [(f"PORT.{c}.{kind}", f"{k}.{c}.{o}") for k in ("INSERT", "GUIDE", "TAPPET")]
            for name in ("PORT", "INSERT", "TAPPET"):
                pairs += [(f"{name}.{c}.{kind}", k) for k in near]
            pairs.append((f"PORT.{c}.{kind}", "TUNNEL"))
        pairs += [(f"INJ.{c}", f"GLOW.{c}"), (f"INSERT.{c}.IN", f"INSERT.{c}.EX"), (f"PORT.{c}.IN", f"PORT.{c}.EX")]
        pairs += [(f"INJ.{c}", k) for k in near] + [(f"GLOW.{c}", k) for k in near]
        pairs += [(f"INJ.{c}", "TUNNEL"), (f"TAP.INJ.{c}", f"INJ.{c}"), (f"TAP.INJ.{c}", f"GLOW.{c}")]
    pairs = [p for p in pairs if not (p[0].startswith("TAP.INJ") and p[1].startswith("INJ."))]   # gwint wychodzi na podstawę (INJ)
    # sąsiednie wyloty tego samego rodzaju z różnych cylindrów (D-D, W-W, D-D)
    pairs += [("PORT.1.IN", "PORT.2.IN"), ("PORT.2.EX", "PORT.3.EX"), ("PORT.3.IN", "PORT.4.IN")]
    for name, (x, z) in manifold_taps().items():     # gwinty kolektorów: kanały, śruby głowicy, woda, spływy
        pairs += [(name, f"PORT.{c}.{k}") for c in (1, 2, 3, 4) for k in ("IN", "EX") if abs(port_exit(c, k)[0] - x) < 60.0]
        pairs += [(name, k) for k in ks if pos[k][1] > 0 and abs(pos[k][0] - x) < 45.0]
    wx, _wy, _wz = E.WOUTLET_POS                      # strona −Y: wylot cieczy, ucho, korek kanału, wspornik bagnetu
    front = {"WOUT": wx, "TAP.DIP": E.DIP_BRACKET[0], "TAP.GALLERY": E.HEAD_GALLERY_PLUG[0]}
    front.update({f"TAP.WO.{i}": wx + dx for i, (dx, dz) in enumerate(E.WOUTLET_SCREWS, start=1)})
    front.update({f"TAP.LIFT.{i}": x for i, (x, z) in enumerate(E.LIFT_BOLTS, start=1)})
    for name, x in front.items():
        pairs += [(name, k) for k in ks if pos[k][1] < 10.0 and abs(pos[k][0] - x) < 45.0]
        pairs += [(name, f"{k}.{c}") for c, xc in enumerate(E.XC, start=1) for k in ("INJ", "GLOW") if abs(xc - x) < 60.0]
    pairs += [("WOUT", f"TAP.WO.{i}") for i in range(1, 5)]
    for i in (1, 2):
        near = ["FEED", "TUNNEL"] if i == 1 else ["TUNNEL"]
        near += [f"DRAIN.R{i}", f"HBOLT.{1 if i == 1 else 9}"] + (["WOUT", "TAP.WO.1", "TAP.WO.4"] if i == 1 else [])
        pairs += [(f"CORE.{i}", k) for k in near]
    for i, (x, y) in enumerate(E.CARRIER_BOLTS, start=1):
        pairs += [(f"TAP.CARRIER.{i}", k) for k in ks if math.dist(pos[k], (x, y)) < 40.0]
    return pairs


L_EDGE_FRONT_V = "(|Z) and (<Y)"      # pionowe krawędzie czoła kolumny


def _head_columns():
    """Strona −Y: kolumny śrub głowicy (u dołu szersze – spływy oleju po obu stronach śruby), podstawy docisków wtryskiwaczy,
    skrzynka wylotu cieczy, blok ucha do podnoszenia, nadlew wspornika bagnetu."""
    out = []
    ys = -40.0
    for x in E.MAIN_X[1:]:
        hw_low = 22.5 if x < 150.0 else 20.0
        low = [(ys, Z0), (-HW, Z0), (-HW, Z0 + 50.0), (-70.0, Z0 + 57.0), (ys, Z0 + 57.0)]
        x1 = min(x + hw_low, X1)
        p = L.yz_prism(low, x - hw_low, x1)
        out.append(L.try_fillet(p, L_EDGE_FRONT_V, 5.0))
        up = L.xy_prism(L.rpoly([(x - 12.5, -70.0), (x + 12.5, -70.0), (x + 12.5, ys), (x - 12.5, ys)], [5.0, 5.0, 0, 0]), Z0 + 40.0, CAMZ)
        out.append(up)
    for xc in E.XC:                                   # podstawy docisków: górna część prosta, dół przechodzi skośnie w ścianę
        top = L.circle_hull([(0.0, 0.0, INJ_PAD_R), (0.0, -E.INJ_CLAMP_OUT, INJ_PAD_R2)])
        out.append(L.prism(inj_plane(xc, E.INJ_PAD_T - 27.0), top, 27.0))
        w0 = L.wire(inj_plane(xc, E.INJ_PAD_T - 27.0), top)
        w1 = L.wire(inj_plane(xc, 48.0), L.circle_hull([(0.0, 0.0, INJ_PAD_R - 2.0), (0.0, -9.0, INJ_PAD_R2 - 2.0)]))
        out.append(cq.Solid.makeLoft([w1, w0], True))
    bx0, bx1, bz0, bz1 = E.WOUT_BOX                   # skrzynka wylotu cieczy
    box = L.xz_prism(L.rpoly([(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)], [0, 4.0, 5.0, 0]), E.WOUT_FACE, ys)
    out.append(box)
    lx0, lx1, ly, lz = E.LIFT_BLOCK                   # blok ucha: wspornikowo pod płaszczyzną podziału
    out.append(L.xz_prism(L.rpoly([(lx0, lz), (lx1, lz), (lx1, CAMZ), (lx0, CAMZ)], [6.0, 6.0, 0, 0]), ly, ys))
    out.append(L.box(E.MAIN_X[0] - 16.0, E.MAIN_X[0] + 16.0, -66.0, ys, Z0, CAMZ))   # kolumna śruby nr 1 (za skrzynką)
    dx, dy, dz = E.DIP_BRACKET
    out.append(L.cyl("Y", 17.0, -HW + 3.0 - dy, (dx, dy, dz)))
    return out


def cyl_head():
    top = CAMZ
    # przekrój: ściana kolektorów +Y prosta do płaszczyzny podziału; strona −Y: kołnierz dolny, ściana −57, wyżej −48,5
    prof = [(HW, Z0), (HW, top), (-48.5, top), (-48.5, Z0 + 90.0), (-57.0, Z0 + 76.0), (-57.0, Z0 + 32.0), (-62.0, Z0 + 26.0),
            (-HW, Z0 + 23.0), (-HW, Z0)]
    body = L.yz_prism(prof[::-1], X0, X1)
    env = L.xy_prism(L.rect((X0 + X1) / 2, 0.0, X1 - X0, 2 * HW, 8.0), Z0 - 1.0, top + 1.0)
    body = body.intersect(env)
    body = L.try_chamfer(body, "<Z", 0.8)
    adds = []
    fx0, fx1, fz0, fz1 = E.MANIFOLD_FACE              # obrobiona przylga kolektorów (wspólna uszczelka LKJ100790)
    adds.append(L.xz_prism(L.rect((fx0 + fx1) / 2, (fz0 + fz1) / 2, fx1 - fx0, fz1 - fz0, 6.0), HW - 0.5, HW + 2.0))
    adds += _head_columns()
    adds += _timing_bosses()
    body = L.fuse(body, *adds)
    # wanna wałka z siodłami łożysk
    tools = head_cavity_tools()
    body = L.cut(body, L.box(*TUNNEL_X, -E.CAM_TUNNEL_HW, E.CAM_TUNNEL_HW, TUNNEL_Z, top + 40))
    saddles = [L.box(x - E.CAM_JOURNAL_W / 2, x + E.CAM_JOURNAL_W / 2, -E.CAM_TUNNEL_HW - 0.5, E.CAM_TUNNEL_HW + 0.5, TUNNEL_Z - 1.0, top)
               for x in E.MAIN_X]
    body = L.fuse(body, *saddles)
    cuts = [L.cyl("X", 2 * RJC + 0.06, X1 - X0 + 2, (X0 - 1, 0, CAMZ))]
    for xs in (X0, X1):
        d = 1 if xs == X0 else -1
        cuts.append(L.hole_tool(SEAL_BORE, 8.0, (xs, 0, CAMZ), (d, 0, 0), point=False))
    cuts += [t for k, t in tools.items() if k != "TUNNEL"]
    for (x, y) in E.HEAD_DOWELS:
        cuts.append(L.hole_tool(14.1, 8.0, (x, y, Z0), (0, 0, 1), point=False))
    for (x, y) in E.CARRIER_DOWELS:
        cuts.append(L.hole_tool(8.0, 6.0, (x, y, CAMZ), (0, 0, -1), point=False))
    cuts += _timing_taps()
    body = L.cut(body, *cuts)
    return L.drop_slivers(body)


# ----------------------------------------------------------------------------------------------
# Nośnik wałka rozrządu
# ----------------------------------------------------------------------------------------------
CARRIER_BOLT_SEAT = BRIDGE_TOP           # oparcie łbów FB106075L (M6×35 → koniec CAMZ − 9; gwint w głowicy 18 mm)
BRIDGE_ARCH_R = RJC + 5.5                # łuk nad łożyskiem; końce mostków pod śruby są wyższe (LB0011)
CARRIER_X_END = 227.2                    # tylne kolumny śrub pokrywy ścięte przed płytą osłony tylnej (x 228) – D
NICHE_R, NICHE_H = 11.5, 14.0            # wybrania nad łbami śrub głowicy (Torx, kołnierz ⌀20) – D
CARRIER_WALL_T = 3.0                     # grubość ścianki przy wybraniach (wtryskiwacze R 14, łby śrub) – D


def _niche(x, y):
    """Wybranie nad łbem śruby głowicy, z kopułowym zakończeniem (LB0011: półkopuły nad skrajnymi śrubami)."""
    return L.revolve([(0.0, -1.0), (NICHE_R, -1.0), (NICHE_R, NICHE_H), (NICHE_R - 2.6, NICHE_H + 2.6), (0.0, NICHE_H + 3.0)]).translate(
        Vec(x, y, CAMZ))


def cam_carrier():
    """Nośnik (obudowa) wałka: ramka wysokości 41 mm z mostkami łożysk; ściana −Y z wybraniami na wtryskiwacze i niskimi
    uszami gwintowanymi, ściana +Y z kolumnami śrub pokrywy na pełną wysokość (LB0011 – C; wymiary D)."""
    zt = E.HEAD_TOP
    yi, (_x0, _x1, yo0, yo1) = E.CARRIER_IN, E.CAMCOVER_EDGE
    outer = L.xy_prism(L.rect((X0 + X1) / 2, (yo0 + yo1) / 2, X1 - X0, yo1 - yo0, 7.0), CAMZ, zt)
    body = L.cut(outer, L.xy_prism(L.rect((X0 + X1) / 2, 0.0, X1 - X0 - 28.0, 2 * yi, 6.0), CAMZ - 1.0, zt + 1.0))
    adds = []
    for (x, y) in E.CAMCOVER_BOLTS_R:                 # kolumny śrub pokrywy, ściana +Y
        adds.append(L.cyl("Z", 2 * E.CAMCOVER_EAR_R, zt - CAMZ, (x, y, CAMZ)))
    for i, (x, y) in enumerate(E.CAMCOVER_BOLTS_F):   # ściana −Y: skrajna przednia na pełną wysokość, pozostałe – niskie ucha
        h = zt - CAMZ if i == 0 else E.CC_EAR_LOW
        adds.append(L.xy_prism(L.circle_hull([(x, y, E.CAMCOVER_EAR_R), (x, yo0 + 4.0, E.CAMCOVER_EAR_R + 1.0)]), CAMZ, CAMZ + h))
    r_in = E.INJ_GROOVE_R + CARRIER_WALL_T
    inside = L.box(X0, X1, yo0, -20.0, CAMZ, zt)
    for xc in E.XC:                                   # wygarbienia ściany do wewnątrz wokół wybrań wtryskiwaczy
        adds.append(L.cyl_between(E.inj_point(xc, 125.0), E.inj_point(xc, 190.0), 2 * r_in).intersect(inside))
    for (x, y) in E.HEAD_BOLTS:                       # wygarbienia wokół łbów śrub głowicy
        s_ = 1.0 if y > 0 else -1.0
        lim = L.box(X0, X1, *sorted((s_ * 30.0, yo1 if s_ > 0 else yo0)), CAMZ, zt)
        adds.append(L.cyl("Z", 2 * (NICHE_R + CARRIER_WALL_T), NICHE_H + 6.0, (x, y, CAMZ)).intersect(lim))
    w = E.CAM_JOURNAL_W / 2
    for x in E.MAIN_X:                                # mostki łożysk: łuk nad czopem, wyższe końce pod śruby M6
        ends = L.box(x - w, x + w, -yi - 0.5, yi + 0.5, CAMZ, BRIDGE_TOP)
        ends = L.cut(ends, L.box(x - w - 1, x + w + 1, -24.0, 24.0, CAMZ - 1.0, BRIDGE_TOP + 1.0))
        arch = L.cyl("X", 2 * BRIDGE_ARCH_R, 2 * w, (x - w, 0.0, CAMZ)).intersect(L.box(x - w - 1, x + w + 1, -40.0, 40.0, CAMZ, zt))
        foot = L.box(x - w, x + w, -25.0, 25.0, CAMZ, CAMZ + 12.0)
        adds += [ends, arch, foot]
    body = L.fuse(body, *adds)
    cuts = [L.box(CARRIER_X_END, X1 + 20.0, -80.0, 80.0, CAMZ - 1.0, zt + 1.0), L.cyl("X", 2 * RJC + 0.06, X1 - X0 + 2, (X0 - 1, 0, CAMZ))]
    for xs in (X0, X1):
        cuts.append(L.hole_tool(SEAL_BORE, 8.0, (xs, 0, CAMZ), (1 if xs == X0 else -1, 0, 0), point=False))
    for xc in E.XC:
        cuts.append(L.cyl_between(E.inj_point(xc, 120.0), E.inj_point(xc, 195.0), 2 * E.INJ_GROOVE_R))
    cuts += [_niche(x, y) for (x, y) in E.HEAD_BOLTS]
    for (x, y) in E.CARRIER_BOLTS:
        cuts.append(L.hole_tool(6.6, BRIDGE_TOP - CAMZ + 2, (x, y, BRIDGE_TOP), (0, 0, -1), point=False))
    for (x, y) in E.CARRIER_DOWELS:
        cuts.append(L.hole_tool(8.0, 6.0, (x, y, CAMZ), (0, 0, 1), point=False))
    for i, (x, y) in enumerate(E.CAMCOVER_BOLTS):
        low = y < 0 and i != 0
        ztop = CAMZ + E.CC_EAR_LOW if low else zt
        if low:                                       # niskie ucho: gwint przelotowy
            cuts.append(L.cyl("Z", 5.0, E.CC_EAR_LOW + 2.0, (x, y, CAMZ - 1.0)))
        else:                                         # kolumna: gwint M6 na pełną wysokość (koniec śruby z 368,95)
            cuts.append(L.cyl("Z", 5.0, zt - CAMZ + 2.0, (x, y, CAMZ - 1.0)))
        cuts.append(L.revolve([(0.0, 0.5), (3.75, 0.5), (3.25, 0.0), (2.5, -0.75), (0.0, -0.75)]).translate(Vec(x, y, ztop)))
    return L.cut(body, *cuts)


# ----------------------------------------------------------------------------------------------
# Wałek rozrządu
# ----------------------------------------------------------------------------------------------
CAM_FRONT_X = E.BELT_X1 - 4.0
CAM_PIN_YZ = [(9.5, 0.0), (-9.5, 0.0)]
CAM_REAR_X = E.RBELT_X0 - 2.0
CAM_TAP_FRONT = 36.0          # FS112406 M12×40: oparcie −296 → koniec −256 (wkręcenie 34)
CAM_TAP_REAR = 40.0           # FS112406 M12×40: oparcie 240 → koniec 200 (wkręcenie 36)


def lobe_angle(cyl, kind):
    """Kąt montażowy krzywki (obrót wokół +X przy OWK = 0): szczyt wzniosu przy OWK = GMP_cyl + kąt szczytu;
    popychacz pod wałkiem (−Z), wałek obraca się z prędkością θ/2."""
    peak = v("inlet_peak_deg") if kind == "IN" else v("exhaust_peak_deg")
    crank_at_peak = 180.0 * v("firing_order").index(cyl) + peak
    return (180.0 - crank_at_peak / 2.0) % 360.0


def camshaft():
    """Układ lokalny: oś X, początek na osi wałka (instancja w (0, 0, CAM_Z))."""
    rb, rn, h, w = v("cam_base_r"), v("cam_nose_r"), v("valve_lift"), v("cam_lobe_w")
    parts = [L.cyl("X", v("cam_shaft_d"), X1 - X0 - 20.0, (X0 + 10.0, 0, 0))]
    for x in E.MAIN_X:
        parts.append(L.revolve([(0, x - 9.0), (RJC - 0.5, x - 9.0), (RJC, x - 8.5), (RJC, x + 8.5), (RJC - 0.5, x + 9.0), (0, x + 9.0)], axis="X"))
    lobe2d = L.circle_hull([(0.0, 0.0, rb), (0.0, rb + h - rn, rn)])
    for c, kind, xv in VALVES:
        lobe = L.yz_prism(lobe2d, xv - w / 2, xv + w / 2)
        parts.append(lobe.rotate(Vec(0, 0, 0), Vec(1, 0, 0), lobe_angle(c, kind)))
    parts.append(L.revolve([(0, X0 - 1.0), (15.0, X0 - 1.0), (15.0, E.MAIN_X[0] - 9.0), (0, E.MAIN_X[0] - 9.0)], axis="X"))
    parts.append(L.revolve([(0, CAM_FRONT_X), (12.0, CAM_FRONT_X), (12.5, CAM_FRONT_X + 0.5), (12.5, X0 - 0.5), (0, X0 - 0.5)], axis="X"))
    parts.append(L.revolve([(0, E.MAIN_X[4] + 9.0), (15.0, E.MAIN_X[4] + 9.0), (15.0, X1 + 1.0), (0, X1 + 1.0)], axis="X"))
    parts.append(L.revolve([(0, X1 + 0.5), (12.5, X1 + 0.5), (12.5, CAM_REAR_X - 0.5), (12.0, CAM_REAR_X), (0, CAM_REAR_X)], axis="X"))
    cam = L.fuse(*parts)
    cuts = [L.tapped_hole_tool(12.0, 1.75, CAM_TAP_FRONT, (CAM_FRONT_X, 0, 0), (1, 0, 0)),
            L.tapped_hole_tool(12.0, 1.75, CAM_TAP_REAR, (CAM_REAR_X, 0, 0), (-1, 0, 0))]
    for (y, z) in CAM_PIN_YZ:                            # otwory kołków PA112180 (ustalenie koła)
        cuts.append(L.hole_tool(5.0, 8.0, (CAM_FRONT_X, y, z), (1, 0, 0), point=False))
    cuts.append(L.box(CAM_REAR_X - 12.0, CAM_REAR_X + 1, -12.6, 12.6, 9.5, 13.0))        # płaska zabierakowa piasty tylnej
    return L.cut(cam, *cuts)


def cam_seal():
    """Uszczelniacz wałka (zestaw LZB100271) 30 × 42 × 7 – wymiary D: obudowa stalowa w gumie, warga z pierścieniem
    sprężynującym, warga przeciwpyłowa. Układ lokalny: oś +Z w głąb głowicy, z = 0 – czoło zewnętrzne."""
    # przekrój „U” otwarty w stronę oleju: noga zewnętrzna (wcisk w gniazdo ⌀42), warga główna z pierścieniem
    # sprężynującym (drut ⌀1,2) w rowku, warga przeciwpyłowa przy czole; obudowa stalowa zatopiona w gumie (niewidoczna)
    rub = L.revolve([(16.2, 0.0), (21.0, 0.0), (21.0, 7.0), (19.6, 7.0), (19.6, 1.8), (16.8, 1.8), (16.8, 5.0), (16.0, 5.6),
                     (15.0, 5.4), (15.0, 4.6), (15.6, 3.6), (15.6, 2.2), (15.0, 1.2), (15.0, 0.6)])
    spring = L.revolve([("A", (16.75, 4.2), (17.35, 4.8), (17.95, 4.2)), ("A", (17.95, 4.2), (17.35, 3.6), (16.75, 4.2))])
    return L.fuse(rub, spring)


# ----------------------------------------------------------------------------------------------
# Zawory i elementy zaworowe
# ----------------------------------------------------------------------------------------------
def valve(kind):
    dh, ds, lv = VD[kind]
    R, rs = dh / 2.0, ds / 2.0
    tip = [(rs, lv - 7.6), (rs - 0.55, lv - 7.1), (rs, lv - 6.6), (rs, lv - 5.4), (rs - 0.55, lv - 4.9), (rs, lv - 4.4),
           (rs, lv - 3.2), (rs - 0.55, lv - 2.7), (rs, lv - 2.2), (rs, lv - 0.5), (rs - 0.5, lv), (0.0, lv)]
    segs = [("L", (0.0, 0.0), (R - 0.3, 0.0)), ("L", (R - 0.3, 0.0), (R, 0.3)), ("L", (R, 0.3), (R, 1.5)),
            ("L", (R, 1.5), (R - 2.0, 3.5)), ("A", (R - 2.0, 3.5), (rs + 0.45 * (R - 2.0 - rs), 6.2), (rs, 14.0)),
            ("L", (rs, 14.0), tip[0])]
    for a, b in zip(tip[:-1], tip[1:]):
        segs.append(("L", a, b))
    segs.append(("L", tip[-1], (0.0, 0.0)))
    return L.revolve(segs)


def valve_seat(kind):
    """Gniazdo wstawiane: układ lokalny – oś zaworu, z = 0 w płaszczyźnie dolnej głowicy."""
    R = VD[kind][0] / 2.0
    zc = E.VALVE_FACE_Z[kind] - Z0 + 1.5              # początek przylgni stożkowej zaworu (czoło grzybka danego rodzaju)
    ro = R + INSERT_WALL
    prof = [(R + 0.4, 0.0), (ro - 0.4, 0.0), (ro, 0.4), (ro, INSERT_H), (0.85 * R, INSERT_H), (0.85 * R, zc + 3.4),
            (R - 2.6, zc + 2.6), (R + 0.4, zc - 0.4)]
    return L.revolve(prof)


def valve_guide():
    """Prowadnica (LGJ100510L): ⌀12, otwór ⌀7,0; układ lokalny z = 0 w dolnym końcu."""
    hgt = E.GUIDE_Z1 - E.GUIDE_Z0
    return L.revolve([(3.52, 0.0), (5.6, 0.0), (6.0, 0.4), (6.0, hgt - 9.0), (5.4, hgt - 8.4), (5.4, hgt - 0.5), (4.9, hgt), (3.52, hgt)])


def stem_seal():
    """Uszczelniacz trzonka (LJQ100680L): kołpak gumowy z pierścieniem sprężynującym; z = 0 na czole prowadnicy − 8."""
    rub = L.revolve([(5.4, 0.0), (7.6, 0.0), (7.6, 9.5), (6.6, 11.0), (3.4, 11.0), (3.4, 10.2), (5.0, 9.4), (5.0, 8.6), (5.4, 8.4)])
    spring = L.revolve([("A", (6.8, 10.0), (7.4, 10.6), (8.0, 10.0)), ("A", (8.0, 10.0), (7.4, 9.4), (6.8, 10.0))])
    return L.fuse(rub, spring)


def valve_spring(length=None):
    """Sprężyna (LGL100430L) w długości montażowej (z = 0 – gniazdo); przeglądarka skaluje ją z wzniosem.
    length – długość po ściśnięciu (kontrola kolizji przy otwartym zaworze); domyślnie długość montażowa."""
    wire, od = v("spring_wire"), v("spring_od")
    return L.helical_spring(od - wire, wire, length or v("spring_installed_l"), v("spring_coils"), n_end=1.0)


def spring_solid_length():
    """Długość sprężyny zwiniętej do przylegania (zwoje czynne + 2 × zwój końcowy, końce szlifowane o 0,25·d)."""
    return (v("spring_coils") + 2.0) * v("spring_wire") - 0.5 * v("spring_wire")


def spring_cap():
    """Talerzyk (LJC100130L): układ lokalny – oś zaworu, z = 0 w płaszczyźnie oporu sprężyny."""
    # czop ⌀22,4 wchodzi w sprężynę (wewn. ⌀22,8), kołnierz ⌀30,4 opiera cały zwój (⌀22,8…30), zwężenie ⌀29 poniżej
    # spódnicy popychacza (wewn. ⌀29,76); otwór stożkowy o tym samym kącie co klin (1 : 7,6)
    rk = 5.1 + 6.6 / 7.6
    return L.revolve([(5.1, -1.8), (11.0, -1.8), (11.2, -1.6), (11.2, 0.0), (15.2, 0.0), (15.2, 1.0), (14.5, 1.6), (14.5, 3.0),
                      (11.0, 6.6), (rk, 6.6), (5.1, 0.0)])


def valve_collet(ds):
    """Klin (WAM2578L) – połówka stożka 7° z 3 występami pasującymi do rowków trzonka; z = 0 na dolnej krawędzi."""
    rs = ds / 2.0
    h = 7.6
    prof = [(rs + 0.02, 0.0), (5.1, 0.0), (6.1, h), (rs + 0.02, h), (rs + 0.02, h - 0.8), (rs - 0.5, h - 1.3), (rs + 0.02, h - 1.8),
            (rs + 0.02, h - 3.0), (rs - 0.5, h - 3.5), (rs + 0.02, h - 4.0), (rs + 0.02, h - 5.2), (rs - 0.5, h - 5.7), (rs + 0.02, h - 6.2)]
    half = L.revolve(prof, angle=176.0).rotate(Vec(0, 0, 0), Vec(0, 0, 1), 2.0)
    return half


def tappet():
    """Popychacz hydrauliczny szklankowy (LGR100340L): z = 0 – styk z trzonkiem, denko u góry (z = tappet_h)."""
    H = E.TAPPET_H
    ro = TAPPET_BORE / 2.0 - 0.02
    outer = L.revolve([(0.0, H), (ro - 0.6, H), (ro, H - 0.6), (ro, -7.0), (ro - 0.4, -7.4), (ro - 1.6, -7.4), (ro - 1.6, H - 3.5),
                       (11.0, H - 3.5), (11.0, 0.0), (0.0, 0.0)])
    gap = L.revolve([(8.6, -0.1), (10.6, -0.1), (10.6, H - 8.0), (8.6, H - 8.0)])        # szczelina elementu hydraulicznego
    groove = L.revolve([(ro - 0.8, 10.0), (ro + 0.1, 10.0), (ro + 0.1, 13.0), (ro - 0.8, 13.0)])
    hole = L.cyl("Y", 2.0, 6.0, (0, ro - 3.0, 11.5))
    return L.cut(outer, gap, groove, hole)


# ----------------------------------------------------------------------------------------------
# Ucho do podnoszenia silnika (ERR5726L)
# ----------------------------------------------------------------------------------------------
LIFT_T = 6.0                             # blacha – D
LIFT_EYE = (-192.0, 26.0, 11.0, 17.0)    # x środka otworu, odległość od przylgi (−Y), promień otworu, promień obrysu – D


def lifting_bracket():
    """Ucho ERR5726L: kątownik na bloku głowicy przy końcu od rozrządu – pionowa stopka z 2 otworami na śruby M8 (od przodu)
    i poziome ucho z otworem u góry (układ z rysunku JLR LB0011 – C; wymiary D)."""
    lx0, lx1, yf, z0 = E.LIFT_BLOCK
    x0, x1 = lx0 + 1.0, lx1 - 1.0
    foot = L.xz_prism(L.rpoly([(x0, z0 + 1.0), (x1, z0 + 1.0), (x1, CAMZ + LIFT_T), (x0, CAMZ + LIFT_T)], [6.0, 6.0, 0, 0]), yf - LIFT_T, yf)
    ex, ed, eh, er = LIFT_EYE
    ye = yf - ed
    tab = L.xy_prism(L.circle_hull([(ex, ye, er), (x0 + 3.0, yf - 3.0, 3.0), (x1 - 3.0, yf - 3.0, 3.0)]), CAMZ, CAMZ + LIFT_T)
    b = L.fuse(foot, tab)
    b = L.try_fillet(b, "(|X) and (>Z) and (>Y)", 3.0)
    cuts = [L.cyl("Y", 9.0, LIFT_T + 2.0, (x, yf - LIFT_T - 1.0, z)) for (x, z) in E.LIFT_BOLTS]
    cuts.append(L.cyl("Z", 2 * eh, LIFT_T + 2.0, (ex, ye, CAMZ - 1.0)))
    return L.cut(b, *cuts)


def oil_restrictor():
    """Dławik zasilania oleju głowicy (LCL100010L): tulejka ⌀11 × 6, otwór ⌀2 – wymiary D; z = 0 dno gniazda."""
    return L.revolve([(1.0, 0.0), (5.5, 0.0), (5.5, 6.0), (1.0, 6.0)])
