"""
Głowica i rozrząd zaworowy: uszczelka, głowica (kanały, gniazda, prowadnice, otwory wtryskiwaczy/świec, łoża wałka),
nośnik wałka, wałek rozrządu, zawory, gniazda, prowadnice, uszczelniacze trzonków, sprężyny, talerzyki, kliny,
popychacze hydrauliczne, pokrywa wałka z uszczelką i korkiem wlewu, osłona silnika, ucho do podnoszenia.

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
BRIDGE_TOP = CAMZ + 22.0
WOUT_DEPTH = 20.0      # kanał wylotu cieczy ⌀28 w głowicy (do płaszcza wodnego – niezamodelowany) – D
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
def head_gasket():
    t = E.GASKET_T
    D = E.DECK
    outline = L.rect((X0 + X1) / 2, 0.0, X1 - X0 - 2.0, 2 * E.HW - 6.0, 9.0)
    body = L.xy_prism(outline, D, D + t)
    cuts = [L.cyl("Z", v("bore") + 1.0, t + 2, (xc, 0, D - 1)) for xc in E.XC]
    for (x, y) in E.HEAD_BOLTS:
        cuts.append(L.cyl("Z", 14.6, t + 2, (x, y, D - 1)))
    for xc in E.XC:
        for a in (70, 90, 110, 250, 270, 290):
            cuts.append(L.cyl("Z", 9.0 if a in (90, 270) else 7.0, t + 2, (xc + 54 * math.cos(math.radians(a)), 54 * math.sin(math.radians(a)), D - 1)))
    cuts.append(L.cyl("Z", 9.0, t + 2, (*E.HEAD_OIL_FEED, D - 1)))
    for x in (X0 + 12.0, X1 - 12.0):
        for y in (-70.0, 70.0):
            cuts.append(L.cyl("Z", 13.0, t + 2, (x, y, D - 1)))
    tab = L.xy_prism(L.rect(X1 - 30.0, -E.HW + 1.0, 36.0, 14.0, 3.0), D, D + t)          # języczek z otworami ID
    body = L.fuse(body, tab)
    for dx in (-8.0, 8.0):
        cuts.append(L.cyl("Z", 4.0, t + 2, (X1 - 30.0 + dx, -E.HW - 2.0, D - 1)))
    body = L.cut(body, *cuts)
    # pierścienie ogniowe (stal, stan po dokręceniu – grubość równa uszczelce): jako osobne bryły do wyróżnienia
    rings = [L.tube("Z", v("bore") + 7.0, v("bore") + 1.0, t, (xc, 0, D)) for xc in E.XC]
    body = L.cut(body, *[L.cyl("Z", v("bore") + 7.0, t + 2, (xc, 0, D - 1)) for xc in E.XC])
    return cq.Compound.makeCompound([body, *rings])


HEAD_RLUGS = [p for p in E.RCOVER_LUGS if p[1] >= E.DECK]                      # zaczepy osłony tylnej na głowicy


def _timing_bosses():
    """Nadlewy na czołach głowicy: osłona wewnętrzna górna (5 śrub), kominki i zaczepy osłony zewnętrznej górnej,
    tył: zaczepy i kominek osłony paska pompy, śruby płyty wewnętrznej, nadlew mimośrodu napinacza tylnego."""
    xi = E.FCOVER_INNER_X[1]
    xr = E.RCOVER_INNER_X[0]
    out = [L.xboss(y, z, 14.0, X0, xi) for (y, z) in E.FCOVER_INNER_UPPER_SCREWS + E.FCOVER_UPPER_TOWERS]
    out += [L.xboss(y, z, 12.0, X0, E.FCOVER_LUG_FACE) for (y, z) in E.FCOVER_UPPER_LUGS]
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
def head_cavity_tools():
    """Narzędzia wnęk głowicy (nazwane): gniazda popychaczy, prowadnic, gniazd zaworów, kanały, otwory wtryskiwaczy,
    świec i śrub. Używane przez cyl_head() i przez kontrolę minimalnych grubości ścianek (check_interference: walls)."""
    t = {}
    for c, kind, xv in VALVES:
        dh, ds, lv = VD[kind]
        t[f"TAPPET.{c}.{kind}"] = L.cyl("Z", TAPPET_BORE, CAMZ + 1 - E.SPRING_SEAT_Z, (xv, 0, E.SPRING_SEAT_Z))
        t[f"GUIDE.{c}.{kind}"] = L.cyl("Z", GUIDE_OD, E.SPRING_SEAT_Z + 0.5 - E.GUIDE_Z0, (xv, 0, E.GUIDE_Z0))
        t[f"INSERT.{c}.{kind}"] = L.cyl("Z", dh + 2 * INSERT_WALL, INSERT_H + 1, (xv, 0, Z0 - 1))
        t[f"PORT.{c}.{kind}"] = port_tool(c, kind)
    for c, xc in enumerate(E.XC, start=1):           # otwory wtryskiwaczy (stopniowane) i świec żarowych
        t[f"INJ.{c}"] = L.fuse(
            L.cyl_between(E.inj_point(xc, -3.0), E.inj_point(xc, 14.0), 7.5),             # rozpylacz ⌀7 między gniazdami zaworów
            L.cyl_between(E.inj_point(xc, 12.0), E.inj_point(xc, 62.0), 17.2),            # nakrętka rozpylacza; dno = gniazdo podkładki
            L.cyl_between(E.inj_point(xc, 60.0), E.inj_point(xc, 175.0), 21.5),
            L.cyl_between(E.inj_point(xc, E.INJ_BOSS_T), E.inj_point(xc, 190.0), 34.0))   # kieszeń kołnierza i docisku
        t[f"GLOW.{c}"] = L.fuse(
            L.cyl_between(E.glow_point(xc, -3.0), E.glow_point(xc, 22.0), 5.6),
            L.cyl_between(E.glow_point(xc, 21.0), E.glow_point(xc, 35.0), 9.0),
            L.cyl_between(E.glow_point(xc, 34.0), E.glow_point(xc, 140.0), 12.5),
            L.cyl_between(E.glow_point(xc, 86.0), E.glow_point(xc, 140.0), 20.0))         # pogłębienie: klucz do sześciokąta, zacisk
    for i, (x, y) in enumerate(E.HEAD_BOLTS, start=1):
        t[f"HBOLT.{i}"] = L.cyl("Z", 12.2, E.HEAD_BOLT_SEAT_Z - Z0 + 2, (x, y, Z0 - 1))
    for name, (x, z) in manifold_taps().items():     # gwinty M8 kolektorów (szpilki, śruby)
        t[name] = L.tapped_hole_tool(8.0, 1.25, E.MANIFOLD_TAP, (x, HW + 2.0, z), (0, -1, 0))
    wx, _wy, wz = E.WOUTLET_POS                      # kanał i gwinty króćca wylotu cieczy
    t["WOUT"] = L.hole_tool(28.0, WOUT_DEPTH, (wx, HW + 2.0, wz), (0, -1, 0), point=False)
    for i, (dx, dz) in enumerate(E.WOUTLET_SCREWS, start=1):
        t[f"TAP.WO.{i}"] = L.tapped_hole_tool(8.0, 1.25, 16.0, (wx + dx, HW + 2.0, wz + dz), (0, -1, 0))
    return t


def head_wall_pairs():
    """Pary wnęk, między którymi musi zostać ścianka (minimum w check_interference). Pomija pary połączone z założenia
    (kanał–prowadnica–gniazdo tego samego zaworu)."""
    pairs = []
    for c, xc in enumerate(E.XC, start=1):
        near_bolts = [f"HBOLT.{i}" for i, (x, y) in enumerate(E.HEAD_BOLTS, start=1) if abs(x - xc) < 60.0]
        for kind in ("IN", "EX"):
            o = "EX" if kind == "IN" else "IN"
            for other in (f"PORT.{c}.{kind}", f"INSERT.{c}.{kind}", f"GUIDE.{c}.{kind}", f"TAPPET.{c}.{kind}"):
                pairs += [(f"INJ.{c}", other), (f"GLOW.{c}", other)]
            pairs.append((f"PORT.{c}.{kind}", f"TAPPET.{c}.{kind}"))
            pairs += [(f"PORT.{c}.{kind}", f"{k}.{c}.{o}") for k in ("INSERT", "GUIDE", "TAPPET")]
            pairs += [(f"PORT.{c}.{kind}", b) for b in near_bolts]
        pairs += [(f"INJ.{c}", f"GLOW.{c}"), (f"INSERT.{c}.IN", f"INSERT.{c}.EX"), (f"PORT.{c}.IN", f"PORT.{c}.EX")]
        pairs += [(f"INJ.{c}", b) for b in near_bolts] + [(f"GLOW.{c}", b) for b in near_bolts]
    # sąsiednie wyloty tego samego rodzaju z różnych cylindrów (D-D, W-W, D-D)
    pairs += [("PORT.1.IN", "PORT.2.IN"), ("PORT.2.EX", "PORT.3.EX"), ("PORT.3.IN", "PORT.4.IN")]
    # gwinty kolektorów i króćca wylotu cieczy: do kanałów, śrub głowicy i wtryskiwaczy w pobliżu
    wx, _wy, wz = E.WOUTLET_POS
    taps = dict(manifold_taps())
    taps.update({f"TAP.WO.{i}": (wx + dx, wz + dz) for i, (dx, dz) in enumerate(E.WOUTLET_SCREWS, start=1)})
    taps["WOUT"] = (wx, wz)
    for name, (x, z) in taps.items():
        pairs += [(name, f"PORT.{c}.{k}") for c in (1, 2, 3, 4) for k in ("IN", "EX") if abs(port_exit(c, k)[0] - x) < 60.0]
        pairs += [(name, f"HBOLT.{i}") for i, (bx, by) in enumerate(E.HEAD_BOLTS, start=1) if by > 0 and abs(bx - x) < 45.0]
        pairs += [(name, f"INJ.{c}") for c, xc in enumerate(E.XC, start=1) if abs(xc - x) < 60.0]
    return pairs


def cyl_head():
    top = CAMZ
    body = L.xy_prism(L.rect((X0 + X1) / 2, 0.0, X1 - X0, 2 * HW, 8.0), Z0, top)
    body = L.try_chamfer(body, "<Z", 1.0)
    adds = []
    fx0, fx1, fz0, fz1 = E.MANIFOLD_FACE              # obrobiona przylga kolektorów (wspólna uszczelka LKJ100790)
    adds.append(L.xz_prism(L.rect((fx0 + fx1) / 2, (fz0 + fz1) / 2, fx1 - fx0, fz1 - fz0, 6.0), HW - 0.5, HW + 2.0))
    for (x, y) in E.HEAD_BOLTS:                      # kolumny śrub głowicy (gniazda na półce)
        adds.append(L.cyl("Z", 26.0, E.HEAD_BOLT_SEAT_Z - (top - 12.0), (x, y, top - 12.0)))
    for xc in E.XC:                                   # nadlewy wtryskiwaczy (oś pochylona) i postumenty śrub docisków
        adds.append(L.cyl_between(E.inj_point(xc, 95.0), E.inj_point(xc, E.INJ_BOSS_T), 30.0))
        px0, px1 = xc + E.INJ_PED_X[0], xc + E.inj_group_dx(xc) + E.INJ_PED_X[1]   # postument wydłużony o przesunięcie zespołu
        adds.append(L.xy_prism(L.rect((px0 + px1) / 2, E.INJ_CLAMP_Y, px1 - px0, 18.0, 3.0), top - 3.0, E.INJ_PEDESTAL_Z))
    wx, wy, wz = E.WOUTLET_POS                        # podkładka króćca wylotu cieczy
    adds.append(L.xz_prism(L.rect(wx, wz, *E.WOUTLET_PAD, 8.0), HW - 0.5, HW + 2.0))
    adds += _timing_bosses()
    body = L.fuse(body, *adds)
    # tunel wałka z siodłami łożysk
    body = L.cut(body, L.box(X0 + 14.0, X1 - 14.0, -E.CAM_TUNNEL_HW, E.CAM_TUNNEL_HW, top - 29.0, top + 40))
    saddles = [L.box(x - E.CAM_JOURNAL_W / 2, x + E.CAM_JOURNAL_W / 2, -E.CAM_TUNNEL_HW - 0.5, E.CAM_TUNNEL_HW + 0.5, top - 30.0, top)
               for x in E.MAIN_X]
    body = L.fuse(body, *saddles)
    cuts = [L.cyl("X", 2 * RJC + 0.06, X1 - X0 + 2, (X0 - 1, 0, CAMZ))]
    for xs in (X0, X1):
        d = 1 if xs == X0 else -1
        cuts.append(L.hole_tool(SEAL_BORE, 8.0, (xs, 0, CAMZ), (d, 0, 0), point=False))
    cuts += list(head_cavity_tools().values())
    for (x, y) in E.HEAD_BOLTS:
        cuts.append(L.hole_tool(24.0, 0.8, (x, y, E.HEAD_BOLT_SEAT_Z), (0, 0, -1), point=False))
    for (x, y) in E.HEAD_DOWELS:
        cuts.append(L.hole_tool(14.1, 8.0, (x, y, Z0), (0, 0, 1), point=False))
    for xc in E.XC:                                   # otwory wodne i kanały w płaszczyźnie przylgowej
        for a in (70, 110, 250, 290):
            cuts.append(L.hole_tool(7.0, 18.0, (xc + 54 * math.cos(math.radians(a)), 54 * math.sin(math.radians(a)), Z0), (0, 0, 1)))
    cuts.append(L.hole_tool(8.0, 60.0, (*E.HEAD_OIL_FEED, Z0), (0, 0, 1)))
    for x in (X0 + 12.0, X1 - 12.0):
        for y in (-70.0, 70.0):
            cuts.append(L.hole_tool(13.0, 70.0, (x, y, Z0), (0, 0, 1)))
    # śruby i kołki nośnika wałka
    for (x, y) in E.CARRIER_BOLTS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 18.0, (x, y, CAMZ), (0, 0, -1)))
    for (x, y) in E.CARRIER_DOWELS:
        cuts.append(L.hole_tool(8.0, 6.0, (x, y, CAMZ), (0, 0, -1), point=False))
    # czoła: zaślepki rdzeni (LYB100430L), korek kanału (DBM572L), ucho do podnoszenia, docisk wtryskiwaczy
    for (xs, d, y, z) in ((X0, 1, -35.0, 285.0), (X1, -1, -35.0, 285.0)):
        cuts.append(L.hole_tool(28.0, 8.0, (xs, y, z), (d, 0, 0), point=False))
    cuts.append(L.tapped_hole_tool(14.0, 1.5, 14.0, (X1, *E.HEAD_REAR_PLUG), (-1, 0, 0)))
    cuts += _timing_taps()
    for (y, z) in LIFT_BOLTS:
        cuts.append(L.tapped_hole_tool(10.0, 1.5, 18.0, (X1, y, z), (-1, 0, 0)))
    for xc in E.XC:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 21.0, E.inj_clamp_screw(xc), (0, 0, -1)))
    body = L.cut(body, *cuts)
    return L.drop_slivers(body)


LIFT_Y = 80.0                          # ucho na tylnym czole przy krawędzi strony kolektorów (+Y), poza obrysem tylnej osłony
                                       # paska pompy (osłona po stronie pompy, −Y). Rysunek JLR LB0041 pokazuje ucho nad
                                       # kolankiem wylotu cieczy w tylnym narożu strony kolektorów – odczyt rysunku C/D; wymiary D
LIFT_BOLTS = [(LIFT_Y, 315.0), (LIFT_Y, 343.0)]
LIFT_EYE = (LIFT_Y + 6.0, 400.0, 20.0, 11.0)   # środek ucha (y, z), promień zewnętrzny, promień otworu – D


# ----------------------------------------------------------------------------------------------
# Nośnik wałka rozrządu
# ----------------------------------------------------------------------------------------------
CARRIER_BOLT_SEAT = BRIDGE_TOP - 0.6     # oparcie łbów FB106075L (M6×35 → koniec 354,35; gwint w głowicy do 349,95)
CAMCOVER_TAP = 18.0                      # FB106105L M6×50: oparcie 436,05 → koniec 386,05 (dno gwintu 383,65)


def cam_carrier():
    hw, t = E.CARRIER_HW, E.CAM_TUNNEL_HW
    rails = [L.box(X0, X1, t, hw, CAMZ, E.HEAD_TOP), L.box(X0, X1, -hw, -t, CAMZ, E.HEAD_TOP)]
    ends = [L.box(X0, X0 + 14.0, -hw, hw, CAMZ, E.HEAD_TOP), L.box(X1 - 14.0, X1, -hw, hw, CAMZ, E.HEAD_TOP)]
    bridges = [L.box(x - E.CAM_JOURNAL_W / 2, x + E.CAM_JOURNAL_W / 2, -t - 0.5, t + 0.5, CAMZ, BRIDGE_TOP) for x in E.MAIN_X]
    body = L.fuse(*rails, *ends, *bridges)
    body = L.try_fillet(body, "|Z", 3.0)
    cuts = [L.cyl("X", 2 * RJC + 0.06, X1 - X0 + 2, (X0 - 1, 0, CAMZ))]
    for xs in (X0, X1):
        cuts.append(L.hole_tool(SEAL_BORE, 8.0, (xs, 0, CAMZ), (1 if xs == X0 else -1, 0, 0), point=False))
    for (x, y) in E.CARRIER_BOLTS:
        cuts.append(L.hole_tool(6.6, BRIDGE_TOP - CAMZ + 2, (x, y, BRIDGE_TOP), (0, 0, -1), point=False))
        cuts.append(L.cyl("Z", 17.0, E.HEAD_TOP + 1.0 - CARRIER_BOLT_SEAT, (x, y, CARRIER_BOLT_SEAT)))   # gniazdo łba + dostęp klucza
    for (x, y) in E.CARRIER_DOWELS:
        cuts.append(L.hole_tool(8.0, 6.0, (x, y, CAMZ), (0, 0, 1), point=False))
    for (x, y) in E.CAMCOVER_BOLTS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, CAMCOVER_TAP, (x, y, E.HEAD_TOP), (0, 0, -1)))
    cuts.append(L.box(X0 + 14.0, X1 - 14.0, -t, t, BRIDGE_TOP, E.HEAD_TOP + 1))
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
# Pokrywa wałka, uszczelka, korek wlewu, osłona silnika, ucho
# ----------------------------------------------------------------------------------------------
FILLER = (-140.0, 0.0)
FILLER_NECK_TOP = E.HEAD_TOP + E.CAMCOVER_H + 14.0      # czoło szyjki wlewu (uszczelka korka)
BAYONET_Z = (FILLER_NECK_TOP - 12.6, FILLER_NECK_TOP - 7.6)   # rowek obwodowy zamka bagnetowego (zaczepy korka: −11,4 … −8,4)
ENGCOVER_Z0 = E.HEAD_TOP + E.CAMCOVER_H + 4.0
ENGCOVER_TOP = E.HEAD_TOP + E.CAMCOVER_H + 34.0
ENGCOVER_SCREW_SEAT = E.HEAD_TOP + E.CAMCOVER_H + 13.0   # dno pogłębienia ⌀13 (oparcie łba wkrętu SN106165L)


GASKET_DEPTH = 2.5
# (połowa szerokości pasa względem obrysu stopy pokrywy: zewn., wewn.; promienie oczka wokół śruby: zewn., wewn.)
GASKET_GROOVE = dict(out=2.0, inn=5.0, eye_ro=6.5, eye_ri=4.2, y_in=30.3)
GASKET_BEAD = dict(out=2.2, inn=4.8, eye_ro=6.3, eye_ri=4.4, y_in=30.5)


def _gasket_shape(g, z0, z1):
    """Pas wzdłuż obrysu stopy pokrywy + pętle (oczka otwarte od wnętrza) wokół śrub: linia uszczelnienia obiega
    otwór śruby od zewnątrz; część oczka nad tunelem wałka (|y| < y_in, brak powierzchni nośnej) – pominięta."""
    hw = E.CARRIER_HW
    lx, ly = X1 - X0 - 6.0, 2 * hw
    band = L.xy_prism(L.rect((X0 + X1) / 2, 0.0, lx - 2 * g["out"], ly - 2 * g["out"], 8.0), z0, z1).cut(
        L.xy_prism(L.rect((X0 + X1) / 2, 0.0, lx - 2 * g["inn"], ly - 2 * g["inn"], 5.0), z0 - 1.0, z1 + 1.0))
    eyes = [L.cyl("Z", 2 * g["eye_ro"], z1 - z0, (x, y, z0)) for (x, y) in E.CAMCOVER_BOLTS]
    holes = [L.cyl("Z", 2 * g["eye_ri"], z1 - z0 + 2.0, (x, y, z0 - 1.0)) for (x, y) in E.CAMCOVER_BOLTS]
    inner = [L.box(x - g["eye_ro"] - 1.0, x + g["eye_ro"] + 1.0, -g["y_in"], g["y_in"], z0 - 1.0, z1 + 1.0) for (x, y) in E.CAMCOVER_BOLTS]
    return L.cut(L.fuse(band, *eyes), *holes, *inner)


def cam_cover():
    hw = E.CARRIER_HW
    zt = E.HEAD_TOP
    H = E.CAMCOVER_H
    foot = L.rect((X0 + X1) / 2, 0.0, X1 - X0 - 6.0, 2 * hw, 10.0)
    outer = L.try_fillet(L.xy_prism(foot, zt, zt + H), ">Z", 9.0)
    inner = L.try_fillet(L.xy_prism(L.rect((X0 + X1) / 2, 0.0, X1 - X0 - 13.0, 2 * hw - 7.0, 7.0), zt + 4.0, zt + H - 3.5), ">Z", 6.0)
    inner_foot = L.xy_prism(L.rect((X0 + X1) / 2, 0.0, X1 - X0 - 20.0, 2 * hw - 14.0, 5.0), zt - 1.0, zt + 4.5)   # stopa 7 mm
    shell = L.cut(outer, inner, inner_foot)
    adds = []
    for (x, y) in E.CAMCOVER_BOLTS:
        adds.append(L.cyl("Z", 16.0, 35.0, (x, y, zt)))
    for (x, y) in E.ENGCOVER_SCREWS:
        adds.append(L.cyl("Z", 14.0, H + 6.0, (x, y, zt + 4.0)))
    adds.append(L.cyl("Z", 46.0, FILLER_NECK_TOP - (zt + 6.0), (FILLER[0], FILLER[1], zt + 6.0)))
    for y in (-14.0, 14.0):                              # żebra wzdłużne
        adds.append(L.box(X0 + 40.0, X1 - 40.0, y - 2.0, y + 2.0, zt + H - 4.0, zt + H + 2.0))
    adds.append(L.cyl_between((X1 - 60.0, -hw + 6.0, zt + 24.0), (X1 - 60.0, -hw - 22.0, zt + 24.0), 16.0))   # króciec odpowietrzenia
    shell = L.fuse(shell, *adds)
    cuts = []
    for (x, y) in E.CAMCOVER_BOLTS:
        cuts.append(L.cyl("Z", 6.6, 40.0, (x, y, zt - 1.0)))
        cuts.append(L.hole_tool(15.0, 0.6, (x, y, zt + 35.0), (0, 0, -1), point=False))
    for (x, y) in E.ENGCOVER_SCREWS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 14.0, (x, y, zt + H + 10.0), (0, 0, -1)))
    cuts.append(L.cyl("Z", 33.0, H + 20.0, (FILLER[0], FILLER[1], zt)))
    fx, fy = FILLER                                      # zamek bagnetowy: rowek obwodowy + 2 wejścia pionowe (±Y)
    cuts.append(L.cyl("Z", 37.0, BAYONET_Z[1] - BAYONET_Z[0], (fx, fy, BAYONET_Z[0])))
    for y0, y1 in ((fy + 12.0, fy + 18.5), (fy - 18.5, fy - 12.0)):
        cuts.append(L.box(fx - 4.6, fx + 4.6, y0, y1, BAYONET_Z[0], FILLER_NECK_TOP + 1.0))
    cuts.append(L.cyl_between((X1 - 60.0, -hw + 2.0, zt + 24.0), (X1 - 60.0, -hw - 23.0, zt + 24.0), 10.0))
    cuts.append(_gasket_shape(GASKET_GROOVE, zt - 1.0, zt + GASKET_DEPTH))      # rowek uszczelki (z oczkami wokół śrub)
    return L.cut(shell, *cuts)


def cam_cover_gasket():
    """Uszczelka pokrywy (gumowa, w rowku pokrywy) – kształt w stanie zamontowanym: wysokość = głębokość rowka 2,5 mm,
    szerokość 2,6 w rowku 3,0; oczka wokół 12 śrub (śruby przechodzą przez środek oczek). Przekrój – D."""
    return _gasket_shape(GASKET_BEAD, E.HEAD_TOP, E.HEAD_TOP + GASKET_DEPTH)


def oil_filler_cap():
    """Korek wlewu (LQC100270L, żółty) z uszczelką; układ lokalny: oś Z, z = 0 na czole szyjki."""
    knob = L.revolve([(0.0, 0.0), (21.0, 0.0), (22.5, 1.5), (22.5, 10.0), (20.0, 14.0), (0.0, 15.0)])
    grip = L.box(-19.0, 19.0, -4.0, 4.0, 10.0, 24.0)
    grip = L.try_fillet(grip, "|Y", 3.0)
    spigot = L.revolve([(0.0, -14.0), (15.6, -14.0), (16.3, -9.0), (16.3, 0.1), (0.0, 0.1)])
    lugs = [L.box(15.0, 18.0, -4.0, 4.0, -13.0, -10.0).rotate(Vec(0, 0, 0), Vec(0, 0, 1), a) for a in (0, 180)]
    seal = L.revolve([(16.3, -1.6), (20.0, -1.6), (20.0, 0.0), (16.3, 0.0)])
    return L.fuse(knob, grip, spigot, seal, *lugs)


def engine_cover():
    """Osłona wygłuszająca (ERR5558) – skorupa 3 mm nad pokrywą wałka i wtryskiwaczami (kształt D)."""
    z0, z1 = ENGCOVER_Z0, ENGCOVER_TOP
    foot = L.rect((X0 + X1) / 2 - 5.0, 20.0, X1 - X0 - 20.0, 170.0, 30.0)
    outer = L.try_fillet(L.xy_prism(foot, z0, z1), ">Z", 16.0)
    inner = L.try_fillet(L.xy_prism(L.rect((X0 + X1) / 2 - 5.0, 20.0, X1 - X0 - 26.0, 164.0, 27.0), z0 - 1.0, z1 - 3.0), ">Z", 13.0)
    shell = L.cut(outer, inner)
    adds = [L.cyl("Z", 16.0, z1 - (E.HEAD_TOP + E.CAMCOVER_H + 10.0), (x, y, E.HEAD_TOP + E.CAMCOVER_H + 10.0)) for (x, y) in E.ENGCOVER_SCREWS]
    for k in range(5):                                    # przetłoczenia ozdobne
        x = X0 + 90.0 + k * 70.0
        adds.append(L.box(x - 18.0, x + 18.0, 60.0, 64.0, z1 - 1.0, z1 + 1.5))
    shell = L.fuse(shell, *adds)
    cuts = [L.cyl("Z", 6.6, 60.0, (x, y, E.HEAD_TOP + E.CAMCOVER_H)) for (x, y) in E.ENGCOVER_SCREWS]
    cuts += [L.hole_tool(13.0, z1 - ENGCOVER_SCREW_SEAT, (x, y, z1), (0, 0, -1), point=False) for (x, y) in E.ENGCOVER_SCREWS]
    cuts.append(L.cyl("Z", 58.0, 60.0, (FILLER[0], FILLER[1], z0 - 5.0)))
    return L.cut(shell, *cuts)


def filler_grommet():
    """Przelotka korka wlewu w osłonie (LWY100020L); z = 0 – górna powierzchnia osłony."""
    return L.revolve([(23.5, -6.0), (31.0, -6.0), (31.0, -3.0), (29.0, -3.0), (29.0, 0.0), (32.0, 0.0), (32.0, 2.0), (23.5, 2.0)])


def lifting_bracket():
    """Ucho do podnoszenia silnika (ERR5726L) – blacha 6 mm na tylnym czole głowicy (kształt D)."""
    ey, ez, er, eh = LIFT_EYE
    out = L.circle_hull([(LIFT_BOLTS[0][0], LIFT_BOLTS[0][1], 13.0), (LIFT_BOLTS[1][0], LIFT_BOLTS[1][1], 13.0), (ey, ez, er)])
    holes = [(y, z, 5.3) for (y, z) in LIFT_BOLTS] + [(ey, ez, eh)]
    return L.yz_prism(out, X1, X1 + 6.0, holes=holes)


def oil_restrictor():
    """Dławik zasilania oleju głowicy (LCL100010L): tulejka ⌀11 × 6, otwór ⌀2 – wymiary D; z = 0 dno gniazda."""
    return L.revolve([(1.0, 0.0), (5.5, 0.0), (5.5, 6.0), (1.0, 6.0)])
