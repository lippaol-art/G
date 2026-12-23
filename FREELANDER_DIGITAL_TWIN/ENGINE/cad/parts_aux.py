"""
Osprzęt silnika L-Series – część 1: układ paliwowy (pompa wtryskowa, wtryskiwacze z dociskami, przewody wtryskowe,
przelewy) oraz świece żarowe z wiązką zasilającą.

Wszystkie wymiary osprzętu są ZAŁOŻENIAMI KONSTRUKCYJNYMI (status D), chyba że w docstringu podano źródło.
Numery części i liczby sztuk – katalog części (status B). Przyporządkowania niepewne opisano wprost.

Układy lokalne (część zbudowana lokalnie, wstawiana przez world(shape, pos, eul) – eul = obroty kolejno wokół X, Y, Z [°]):
* pompa wtryskowa i jej elektrozawór: oś X silnika, początek na osi pompy → pos = (0, *E.PUMP_AXIS);
* wtryskiwacz, podkładka, docisk, końcówka przelewu: oś +Z = oś wtryskiwacza, początek = końcówka rozpylacza, −Y = na
  zewnątrz silnika → pos = E.INJ_TIP(xc), eul = INJ_EUL; zasilanie osiowo od góry (rysunek JLR LB0141);
* świeca żarowa, nakrętka zacisku: oś +Z, początek = końcówka grzałki → pos = E.GLOW_TIP(xc), eul = GLOW_EUL.
Pozostałe części (przewody, wiązka, zaciski przewodów) – bezpośrednio w układzie silnika.
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np
from scipy.optimize import brentq

import cadlib as L
import engine_layout as E
import fasteners as F

Vec = cq.Vector
INJ_S, INJ_C = math.sin(E.INJ_TILT), math.cos(E.INJ_TILT)
INJ_DIR = (0.0, E.INJ_SIDE * INJ_S, INJ_C)
GLOW_DIR = (0.0, -math.sin(E.GLOW_TILT), math.cos(E.GLOW_TILT))
INJ_EUL = L.euler_for_z(INJ_DIR)
GLOW_EUL = L.euler_for_z(GLOW_DIR)
FIRING = (1, 3, 4, 2)


def world(shape, pos=(0.0, 0.0, 0.0), eul=(0.0, 0.0, 0.0)):
    """Obrót kolejno wokół X, Y, Z (stopnie; macierz Rz·Ry·Rx), potem przesunięcie."""
    s = shape
    for ax, ang in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), eul):
        if abs(ang) > 1e-9:
            s = s.rotate(Vec(0, 0, 0), Vec(*ax), ang)
    return s.translate(Vec(*pos))


def inj_pt(xc, p):
    """Punkt z układu lokalnego wtryskiwacza → układ silnika."""
    x, y, z = p
    tx, ty, tz = E.INJ_TIP(xc)
    return (tx + x, ty + y * INJ_C + E.INJ_SIDE * z * INJ_S, tz - E.INJ_SIDE * y * INJ_S + z * INJ_C)


def glow_pt(xc, p):
    x, y, z = p
    tx, ty, tz = E.GLOW_TIP(xc)
    cg, sg = math.cos(E.GLOW_TILT), math.sin(E.GLOW_TILT)
    return (tx + x, ty + y * cg - z * sg, tz + y * sg + z * cg)


def _arc_slot(r, w, a0, a1, n=16):
    """Otwór łukowy w płaszczyźnie (u, v): promień środkowy r, szerokość w, kąty a0…a1 [°]."""
    def p(rr, a):
        return (rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)))
    pts = [p(r + w / 2, a) for a in np.linspace(a0, a1, n)]
    c1 = p(r, a1)
    pts += [(c1[0] + w / 2 * math.cos(math.radians(a1 + t)), c1[1] + w / 2 * math.sin(math.radians(a1 + t))) for t in np.linspace(0, 180, 9)[1:-1]]
    pts += [p(r - w / 2, a) for a in np.linspace(a1, a0, n)]
    c0 = p(r, a0)
    pts += [(c0[0] + w / 2 * math.cos(math.radians(a0 + 180 + t)), c0[1] + w / 2 * math.sin(math.radians(a0 + 180 + t))) for t in np.linspace(0, 180, 9)[1:-1]]
    return [(float(u), float(v)) for (u, v) in pts]


# ==============================================================================================
# Pompa wtryskowa rozdzielaczowa ERR5634E (Bosch VP37 wg danych ogólnych silnika – C; wymiary D)
# ==============================================================================================
PUMP_FLANGE_X = (190.0, 202.0)        # kołnierz na czole ucha bloku x = 202 (parts_core.PUMP_EAR)
PUMP_BODY_X = (95.0, 178.0)          # korpus; szyjka ⌀60 x 178…190 (miejsce na łby śrub kołnierza)
PUMP_HEAD_X = (40.0, 95.0)            # głowica rozdzielacza
PUMP_OUTLET_R = 24.0
PUMP_OUTLET_A = (225.0, 135.0, 45.0, 315.0)   # kolejne wyjścia wg obrotu wałka → cylindry wg kolejności zapłonu 1-3-4-2 (D)
PUMP_OUTLET_X = 16.0                  # czoło króćców zaworów tłoczących
# Elementy niesymetryczne budowane dla pompy po stronie +Y i odbijane (płaszczyzna XZ) dla E.PUMP_SIDE = −1:
PUMP_ACT_ROT = -45.0                  # obudowa nastawnika dawki: obrót wokół osi pompy (na zewnątrz, od bloku)
PUMP_PORT_ROT = 25.0                  # króćce zasilania i przelewu: obrót ku blokowi
PUMP_FEED_X, PUMP_RET_X = 110.0, 134.0   # rozstaw 24 mm: miejsce na oczka ⌀20 obu przewodów
PUMP_SCREW_R, PUMP_SCREW_A = 42.0, (90.0, 210.0, 330.0)
PUMP_ADV_Z = -38.0                     # oś przestawiacza wtrysku pod osią pompy: pokrywy ⌀48 → dół z = 118 (4,4 mm nad
                                       # pokrywą chłodnicy oleju) – D
PUMP_SOL_X, PUMP_SOL_Z = 68.0, 44.0   # elektrozawór odcięcia: oś pionowa, czoło gniazda
PUMP_PORT_TOP = 58.0                  # czoło króćców zasilania i przelewu (promień od osi pompy)


def _side(shape):
    """Odbicie lustrzane (płaszczyzna XZ) elementu pompy budowanego dla strony +Y, gdy pompa jest po stronie −Y.
    Tylko dla brył bez gwintów (gwint po odbiciu byłby lewy)."""
    return shape.mirror("XZ") if E.PUMP_SIDE < 0 else shape


def pump_port_dir():
    """(dy, dz) – kierunek osi króćców zasilania i przelewu w układzie silnika (ku blokowi i w górę)."""
    a = math.radians(PUMP_PORT_ROT)
    return (-E.PUMP_SIDE * math.sin(a), math.cos(a))


def pump_outlet(cyl):
    """(y, z) wyjścia pompy dla cylindra (układ lokalny pompy)."""
    a = math.radians(PUMP_OUTLET_A[FIRING.index(cyl)])
    return (PUMP_OUTLET_R * math.cos(a), PUMP_OUTLET_R * math.sin(a))


def _rot_x(shape, deg):
    return shape.rotate(Vec(0, 0, 0), Vec(1, 0, 0), deg)


PUMP_SHAFT_X0, PUMP_SHAFT_R = 222.0, 10.0


def pump_drive_shaft():
    """Wałek napędowy pompy (część zespołu ERR5634E; obraca się z kołem MVE100100): czop ⌀20, stożek 228…248,
    wpust czółenkowy, gwint M12×1,5 – wymiary D. Układ: oś pompy = oś X (jak pompa)."""
    shaft = L.revolve([(0.0, PUMP_SHAFT_X0), (PUMP_SHAFT_R, PUMP_SHAFT_X0), (PUMP_SHAFT_R, 228.0), (8.5, 248.0), (0.0, 248.0)], axis="X")
    thread = L.axis_to(L.thread_solid(12.0, 1.5, 10.0, z0=0.0), (1, 0, 0)).translate(Vec(248.0, 0, 0))
    key = L.box(232.0, 246.0, -1.5, 1.5, 7.0, 10.5)                         # wpust czółenkowy koła pompy
    return L.fuse(shaft, thread, key)


def injection_pump():
    """ERR5634E – pompa wtryskowa (bez koła MVE100100 i elektrozaworu MAM100020L): kołnierz z 3 otworami łukowymi
    (regulacja kąta wtrysku), piasta ⌀62 w otworze ucha bloku, wałek ze stożkiem, wpustem czółenkowym i gwintem M12×1,5,
    korpus z żebrami, przestawiacz wtrysku (poprzecznie, u dołu) z pokrywami, obudowa nastawnika dawki ze złączem,
    głowica rozdzielacza z 4 zaworami tłoczącymi (M12×1,5, sz. 17) i korkiem centralnym, gniazdo elektrozaworu,
    króćce zasilania i przelewu."""
    x0f, x1f = PUMP_FLANGE_X
    lobes = [(PUMP_SCREW_R * math.cos(math.radians(a)), PUMP_SCREW_R * math.sin(math.radians(a)), 11.0) for a in PUMP_SCREW_A]
    flange = L.yz_prism(L.circle_hull([(0.0, 0.0, 50.0)] + lobes), x0f, x1f)
    flange = L.cut(flange, *[L.yz_prism(_arc_slot(PUMP_SCREW_R, 8.6, a - 6.0, a + 6.0), x0f - 1, x1f + 1) for a in PUMP_SCREW_A])
    hub = L.revolve([(0.0, x1f - 1.0), (31.0, x1f - 1.0), (31.0, 224.0), (29.5, 226.0), (0.0, 226.0)], axis="X")
    hub = L.cut(hub, L.cyl("X", 2 * (PUMP_SHAFT_R + 0.3), 6.0, (PUMP_SHAFT_X0 - 0.5, 0, 0)))   # wyjście wałka (uszczelniacz – w zespole)
    body = L.revolve([(0.0, PUMP_BODY_X[0]), (49.0, PUMP_BODY_X[0]), (52.0, PUMP_BODY_X[0] + 3.0), (52.0, PUMP_BODY_X[1] - 4.0),
                      (48.0, PUMP_BODY_X[1]), (30.0, PUMP_BODY_X[1]), (30.0, x0f), (0.0, x0f)], axis="X")
    ribs = [_rot_x(L.yz_prism(L.rect(0.0, 0.0, 6.0, 112.0), 120.0, PUMP_BODY_X[1] - 4.0), a) for a in (30.0, 150.0)]
    # przestawiacz wtrysku: cylinder poprzeczny (oś Y) pod korpusem, pokrywy z 4 wkrętami
    xa = 140.0
    za = PUMP_ADV_Z
    adv = L.cyl("Y", 46.0, 116.0, (xa, -52.0, za))
    adv_caps = [L.cyl("Y", 48.0, 8.0, (xa, y0, za)) for y0 in (-60.0, 64.0)]
    adv_web = L.xz_prism(L.rect(xa, za + 14.0, 46.0, 28.0), -24.0, 24.0)
    adv_screws = [L.cyl("Y", 9.0, 4.0, (xa + dx, y0, za + dz)) for y0 in (-64.0, 72.0)
                  for (dx, dz) in ((13, 13), (-13, -13), (13, -13), (-13, 13))]
    # nastawnik dawki (elektromagnes obrotowy) – obudowa, pokrywa, złącze, wkręty
    act = L.fuse(L.box(102.0, 174.0, -34.0, 34.0, 40.0, 76.0), L.box(100.0, 176.0, -36.0, 36.0, 76.0, 82.0),
                 L.cyl("Y", 18.0, 26.0, (160.0, 34.0, 60.0)), *[L.cyl("Z", 7.0, 3.0, (x, y, 82.0)) for x in (106.0, 170.0) for y in (-30.0, 30.0)])
    actuator = _rot_x(act, PUMP_ACT_ROT)
    # głowica rozdzielacza
    head = L.revolve([(0.0, PUMP_HEAD_X[0]), (34.0, PUMP_HEAD_X[0]), (38.0, PUMP_HEAD_X[0] + 4.0), (38.0, PUMP_HEAD_X[1]),
                      (0.0, PUMP_HEAD_X[1])], axis="X")
    head_flange = L.yz_prism(L.rect(0.0, 0.0, 92.0, 92.0, 18.0), PUMP_HEAD_X[1] - 10.0, PUMP_HEAD_X[1])
    head_screws = [L.cyl("X", 11.0, 6.0, (PUMP_HEAD_X[1] - 16.0, y, z)) for y in (-36.0, 36.0) for z in (-36.0, 36.0)]
    outlets = []
    for c in FIRING:
        y, z = pump_outlet(c)
        outlets.append(L.yz_prism(L.poly(L.hex_outline(17.0, y, z, 30.0)), PUMP_OUTLET_X + 12.0, PUMP_HEAD_X[0] + 0.5))
        outlets.append(L.axis_to(L.thread_solid(12.0, 1.5, 12.5), (1, 0, 0)).translate(Vec(PUMP_OUTLET_X, y, z)))   # gwint M12×1,5 króćca
    plug = L.yz_prism(L.poly(L.hex_outline(22.0, 0.0, 0.0, 0.0)), PUMP_OUTLET_X + 14.0, PUMP_HEAD_X[0] + 0.5)
    sol_boss = L.cyl("Z", 30.0, 14.0, (PUMP_SOL_X, 0.0, PUMP_SOL_Z - 14.0))
    ports = [_rot_x(L.cyl("Z", 22.0, 12.0, (PUMP_FEED_X, 0.0, 46.0)), PUMP_PORT_ROT),
             _rot_x(L.cyl("Z", 22.0, 12.0, (PUMP_RET_X, 0.0, 46.0)), PUMP_PORT_ROT)]
    side = _side(L.fuse(adv, *adv_caps, adv_web, *adv_screws, actuator, *ports))   # elementy zależne od strony silnika
    out = L.fuse(flange, hub, body, *ribs, side, head, head_flange, *head_screws, *outlets, plug, sol_boss)
    cuts = [L.cyl("X", 2.0, 14.0, (PUMP_OUTLET_X - 1.0, *pump_outlet(c))) for c in FIRING]
    cuts.append(L.cyl("Z", 19.0, 12.0, (PUMP_SOL_X, 0.0, PUMP_SOL_Z - 10.5)))            # gniazdo M19 elektrozaworu
    dy, dz = pump_port_dir()                                                             # gwinty M12×1,5 króćców (głęb. 11 mm)
    cuts += [L.tapped_hole_tool(12.0, 1.5, 11.0, (x, PUMP_PORT_TOP * dy, PUMP_PORT_TOP * dz), (0.0, -dy, -dz))
             for x in (PUMP_FEED_X, PUMP_RET_X)]
    return L.cut(out, *cuts)


def pump_shutoff_solenoid():
    """MAM100020L – elektrozawór odcięcia paliwa (układ pompy): gwint M19×1,5, sześciokąt 24, cewka ⌀28, zacisk M4."""
    z0 = PUMP_SOL_Z
    hexb = L.xy_prism(L.poly(L.hex_outline(24.0)), 0.0, 8.0)
    coil = L.revolve([(0.0, 8.0), (14.0, 8.0), (14.0, 40.0), (12.0, 42.0), (4.0, 42.0), (4.0, 46.0), (0.0, 46.0)])
    stud = L.thread_solid(4.0, 0.7, 8.0, z0=46.0)
    thread = L.thread_solid(19.0, 1.5, 10.0, z0=-10.0)
    return L.fuse(hexb, coil, stud, thread).translate(Vec(PUMP_SOL_X, 0.0, z0))


PUMP_SCREWS = [(PUMP_FLANGE_X[0], E.PUMP_AXIS[0] + PUMP_SCREW_R * math.cos(math.radians(a)),
                E.PUMP_AXIS[1] + PUMP_SCREW_R * math.sin(math.radians(a))) for a in PUMP_SCREW_A]   # oparcie łba (x = 190)


# ==============================================================================================
# Wtryskiwacze: MSC100620 ×3, MSC100610 ×1 (z czujnikiem wzniosu iglicy – cylinder 1: ZAŁOŻENIE)
# Układ z rysunku JLR LB0141 (C): zasilanie osiowo od góry, boczny przelew na zewnątrz, wybranie pod widły docisku.
# ==============================================================================================
INJ_NOZZLE_T = E.INJ_SEAT_T + E.INJ_WASHER_T     # koniec trzonka rozpylacza ⌀7 / czoło nakrętki ⌀17 (od końcówki wzdłuż osi) – D
INJ_END_T = float(E.v("injector_len"))           # koniec stożka przyłącza
INJ_THREAD_T = (150.0, E.INJ_TOP_T)              # gwint M12×1,5 przyłącza
LEAK_FACE = -12.5                                # czoło nadlewu przelewu (y lokalne, na zewnątrz) – D
LEAK_WASHER_H = 1.5
LEAK_EYE_Y = (LEAK_FACE - LEAK_WASHER_H - 8.0, LEAK_FACE - LEAK_WASHER_H)    # oczko 8 mm między podkładkami
LEAK_SEAT_Y = LEAK_EYE_Y[0] - LEAK_WASHER_H      # oparcie łba śruby drążonej (na zewnątrz)
LEAK_STUB_R = (7.0, 16.0)
LEAK_SIDE = 160.0                                    # króciec boczny: lekko w górę, rurka mija kolumnę śruby głowicy – D
LEAK_DIRS = {1: (90.0,), 2: (LEAK_SIDE, 90.0), 3: (LEAK_SIDE, 90.0, -48.0), 4: (LEAK_SIDE,)}   # króćce końcówek [°]: 0 = +X, 90 = w górę


def injector(flylead=False):
    """Wtryskiwacz dwusprężynowy w oprawie (układ lokalny): rozpylacz ⌀7, nakrętka rozpylacza ⌀17, oprawa ⌀20 z dwoma
    ścięciami pod widły docisku, boczny przelew M8×1 (−Y), osiowe przyłącze M12×1,5 ze stożkiem u góry (LB0141 – C;
    wymiary D). flylead=True – z króćcem czujnika wzniosu iglicy (MSC100610; przewód z wtyczką: injector_lead)."""
    t0, t1 = INJ_THREAD_T
    body = L.revolve([(0.0, 0.0), (2.2, 0.0), (3.5, 1.3), (3.5, INJ_NOZZLE_T), (8.0, INJ_NOZZLE_T), (8.5, INJ_NOZZLE_T + 0.5),
                      (8.5, E.INJ_NUT_T), (9.4, E.INJ_NUT_T), (10.0, E.INJ_NUT_T + 0.6), (10.0, 126.0), (9.0, 127.0), (9.0, 146.0),
                      (6.6, t0 - 0.5), (5.0, t0), (5.0, t0 + 0.5), (0.0, t0 + 0.5)])
    groove = L.revolve([(8.0, INJ_NOZZLE_T + 14.0), (8.6, INJ_NOZZLE_T + 14.0), (8.6, INJ_NOZZLE_T + 15.0), (8.0, INJ_NOZZLE_T + 15.0)])
    knurl = [L.box(-0.5, 0.5, 8.1, 9.0, 40.0, E.INJ_NUT_T - 2.0).rotate(Vec(0, 0, 0), Vec(0, 0, 1), a) for a in range(0, 360, 30)]
    n0, n1 = E.INJ_NOTCH_T
    notch = [L.box(x0, x1, -12.0, 12.0, n0, n1) for (x0, x1) in ((7.5, 12.0), (-12.0, -7.5))]
    thread = L.thread_solid(12.0, 1.5, t1 - t0 - 0.5, z0=t0 + 0.5)
    cone = L.revolve([(0.0, t1 - 0.5), (5.0, t1 - 0.5), (5.0, t1), (3.2, INJ_END_T), (0.0, INJ_END_T)])
    zl = E.INJ_LEAK_T
    boss = L.revolve([(0.0, 0.0), (7.0, 0.0), (7.0, 4.5), (8.0, 6.5), (0.0, 6.5)], axis="Y").translate(Vec(0.0, LEAK_FACE, zl))
    out = L.fuse(L.cut(body, groove, *knurl, *notch), thread, cone, boss)
    holes = [L.cyl("Z", 2.0, 34.0, (0.0, 0.0, INJ_END_T - 33.0)),                         # kanał zasilania
             L.hole_tool(7.0, 9.5, (0.0, LEAK_FACE, zl), (0, 1, 0), point=False)]        # otwór M8×1 przelewu (wiertło 7)
    out = L.cut(out, *holes)
    if flylead:
        out = L.fuse(out, L.cyl_between((-5.0, -5.0, LEAD_Z), LEAD_P0, 9.0))
    return out


LEAD_Z = 141.0                                      # czujnik wzniosu iglicy: skośnie na zewnątrz, między końcówką przelewu a uchem pokrywy wałka
LEAD_P0 = (-12.0, -12.0, LEAD_Z)
LEAD_PLUG = (-36.0, -38.0, LEAD_Z + 17.0, LEAD_Z + 37.0)      # oś wtyczki (x, y) i zakres z


def injector_lead():
    """Przewód czujnika wzniosu iglicy z wtyczką dwustykową (część wtryskiwacza MSC100610; układ wtryskiwacza) – kształt D."""
    px, py, z0, z1 = LEAD_PLUG
    cable = L.bent_tube([LEAD_P0, (-21.0, -21.0, LEAD_Z + 6.5), (px, py, z0 + 3.0)], 4.5, bend_r=7.0)      # nad blokiem ucha głowicy
    boot = L.revolve([(0.0, 0.0), (3.1, 0.0), (4.6, 5.0), (0.0, 5.0)]).translate(Vec(px, py, z0 - 1.0))
    body = L.xy_prism(L.rect(px, py, 19.0, 11.0, 3.0), z0 + 3.0, z1)
    collar = L.xy_prism(L.rect(px, py, 20.0, 12.0, 3.4), z0 + 9.0, z0 + 11.0)
    latch = L.box(px - 3.0, px + 3.0, py - 6.0, py - 5.0, z0 + 11.0, z1 - 1.0)
    out = L.fuse(body, collar, latch, boot, cable)
    socket = L.xy_prism(L.rect(px, py, 14.6, 7.0, 2.0), z1 - 11.0, z1 + 1.0)
    grips = [L.box(gx - 0.4, gx + 0.4, py - 3.5, py + 3.5, z0 + 4.0 + 1.6 * k, z0 + 4.8 + 1.6 * k) for gx in (px - 9.5, px + 9.5) for k in range(3)]
    out = L.cut(out, socket, *grips)
    pins = [L.cyl("Z", 1.6, 9.5, (px + s * 3.2, py, z1 - 11.5)) for s in (-1, 1)]
    return L.cut(L.fuse(out, *pins), L.cyl_between((-5.0, -5.0, LEAD_Z), LEAD_P0, 9.0))             # czoło na króćcu czujnika


def injector_washer():
    """ERR4621 – podkładka uszczelniająca wtryskiwacza (pod nakrętką rozpylacza): ⌀17,1 / ⌀7,6 × 2 – D."""
    t0, t1 = E.INJ_SEAT_T, INJ_NOZZLE_T
    return L.revolve([(3.8, t0), (8.4, t0), (8.55, t0 + 0.3), (8.55, t1 - 0.3), (8.4, t1), (3.8, t1)])


def leakoff_banjo(cyl):
    """Końcówka przelewu wtryskiwacza (z zestawu MSP100730L): oczko ⌀15 × 8 na osi bocznego przelewu, króćce ⌀7 wg LEAK_DIRS
    (końcówka 3 ma trzeci króciec – rurka MSP100840L do szyny paliwowej; LB0141 – C, wymiary D)."""
    y0, y1 = LEAK_EYE_Y
    yc, zl = (y0 + y1) / 2, E.INJ_LEAK_T
    r0, r1 = LEAK_STUB_R
    parts, cuts = [L.cyl("Y", 15.0, y1 - y0, (0.0, y0, zl))], [L.cyl("Y", 8.2, 12.0, (0.0, y0 - 2.0, zl))]
    for a in LEAK_DIRS[cyl]:
        u, w = math.cos(math.radians(a)), math.sin(math.radians(a))

        def P(r, u=u, w=w):
            return (r * u, yc, zl + r * w)
        parts.append(L.cyl_between(P(r0 - 2.0), P(r1), 7.0))
        cuts.append(L.cyl_between(P(r1 - 6.0), P(r1 + 0.5), 4.05))                       # gniazdo rurki
        cuts.append(L.cyl_between(P(3.0), P(r1 - 5.0), 2.2))                             # kanał
    return L.cut(L.fuse(*parts), *cuts)


def leakoff_washer():
    """ERR1304 – podkładka uszczelniająca przelewu ⌀8,2/⌀13 × 1,5 (oś +Z, z = 0 – spód)."""
    return L.revolve([(4.1, 0.0), (6.5, 0.0), (6.5, LEAK_WASHER_H), (4.1, LEAK_WASHER_H)])


def leakoff_bolt():
    """Śruba drążona przelewu M8×1 × 18, łeb sz. 12 (z zestawu MSP100730L; z = 0 – oparcie łba)."""
    return F.banjo_bolt(8.0, 18.0, P=1.0, head_s=12.0, bore=3.0, eye=(LEAK_EYE_Y[1] - LEAK_EYE_Y[0]) / 2 + LEAK_WASHER_H)


def leak_axis_pt(xc, y):
    """Punkt na osi bocznego przelewu wtryskiwacza (y lokalne) w układzie silnika."""
    return inj_pt(xc, (0.0, y, E.INJ_LEAK_T))


LEAK_BOLT_DIR = (0.0, INJ_C, -E.INJ_SIDE * INJ_S)       # kierunek wkręcania śruby drążonej (lokalne +Y, ku silnikowi)


def _leak_pt(cyl, a, r):
    """Punkt na osi króćca końcówki przelewu cylindra cyl (kąt a, promień r), układ silnika."""
    yc = sum(LEAK_EYE_Y) / 2
    return inj_pt(E.XC[cyl - 1], (r * math.cos(math.radians(a)), yc, E.INJ_LEAK_T + r * math.sin(math.radians(a))))


def leakoff_pipe(i):
    """MSP100850L – rurka przelewu między wtryskiwaczami i oraz i+1 (i = 1…3), ⌀4 × ⌀2,4: z górnego króćca łukiem i skośnie
    w dół do bocznego króćca następnej końcówki (LB0141 – C, wymiary D)."""
    r = LEAK_STUB_R[1] - 6.0
    pts = [_leak_pt(i, 90.0, r), _leak_pt(i, 90.0, 33.0), _leak_pt(i + 1, LEAK_SIDE, 28.0), _leak_pt(i + 1, LEAK_SIDE, r)]
    return L.bent_tube(pts, 4.0, 2.4, bend_r=9.0)


LEAK_RETURN_END = (69.0, -90.0, 266.0)      # wolny koniec: szyna paliwowa PEP103060 nie jest jeszcze zamodelowana – D


def leakoff_return_pipe():
    """MSP100840L – rurka przelewu od końcówki 3 w dół, przed ścianą głowicy (za wiązką świec), do szyny PEP103060 (⌀4 × ⌀2,4,
    trasa D; szyna niezamodelowana – koniec swobodny)."""
    a = LEAK_DIRS[3][2]
    x, y, z = LEAK_RETURN_END
    pts = [_leak_pt(3, a, LEAK_STUB_R[1] - 6.0), _leak_pt(3, a, 26.0), (x, y, 318.0), LEAK_RETURN_END]
    return L.bent_tube(pts, 4.0, 2.4, bend_r=9.0)


# docisk wtryskiwacza MUX100060L: płytka widełkowa ⟂ osi wtryskiwacza, dociskana jedną śrubą FT108255L (LB0141)
CLAMP_T = E.INJ_CLAMP_T
CLAMP_T0 = E.INJ_NOTCH_T[0]                       # spód docisku = dolny próg wybrania wtryskiwacza
CLAMP_SEAT_T = CLAMP_T0 + CLAMP_T                 # oparcie łba śruby


def injector_clamp():
    """MUX100060L – docisk widełkowy (układ wtryskiwacza): widły w ścięciach oprawy, stopka na skośnej podstawie głowicy."""
    yo = -E.INJ_CLAMP_OUT
    plate = L.xy_prism(L.circle_hull([(0.0, 0.0, 14.5), (0.0, yo, 11.0)]), CLAMP_T0, CLAMP_SEAT_T)
    plate = L.cut(plate, L.box(-20.0, 20.0, 6.0, 20.0, CLAMP_T0 - 1.0, CLAMP_SEAT_T + 1.0),
                  L.xy_prism(L.rpoly([(-7.7, -10.3), (7.7, -10.3), (7.7, 12.0), (-7.7, 12.0)], [4.0, 4.0, 0.0, 0.0]), CLAMP_T0 - 1.0, CLAMP_SEAT_T + 1.0))
    plate = L.try_chamfer(plate, ">Z", 0.8)
    heel = L.xy_prism(L.rect(0.0, yo - 6.8, 11.0, 4.0, 1.0), E.INJ_PAD_T, CLAMP_T0 + 0.5)
    return L.cut(L.fuse(plate, heel), L.cyl("Z", 9.0, CLAMP_T + 8.0, (0.0, yo, E.INJ_PAD_T - 1.0)))


def injector_clamp_screw():
    """FT108255L – śruba z kołnierzem M8×25 (dekoder: M8 × 25 – D)."""
    return F.flange_screw(8.0, 25.0)


# ==============================================================================================
# Przewody wtryskowe ⌀6 × ⌀2 (stal) z nakrętkami M12×1,5 sz. 17: dwa zestawy po 2 przewody ze wspólną obejmą
# (MSP101070 – prawy: cyl. 1–2, MSP101080 – lewy: cyl. 3–4; katalog JLR – C). Trasy – D.
# ==============================================================================================
HP_OD, HP_ID, HP_BEND = 6.0, 2.0, 12.0
RIBBON_Y = E.PUMP_SIDE * 125.0        # płaszczyzna przewodów przed ścianą głowicy (przed wiązką świec żarowych)
HP_COL_X = {2: -46.5, 1: -33.5, 4: -19.0, 3: -6.0}      # pionowe odcinki przed głowicą rozdzielacza pompy
HP_TOP_Z = {1: 402.0, 4: 402.0, 2: 386.0, 3: 386.0}     # poziomy odcinków wzdłuż silnika
HP_LOW = {1: (-26.0, 185.0), 2: (-40.0, 180.0), 3: (-1.0, 232.0), 4: (-12.0, 214.0)}   # (x końca odcinka prostego, z wejścia w pion)
HP_APEX_T = 194.0                     # wierzchołek przewodu na przedłużeniu osi wtryskiwacza
# Równa długość przewodów (jednakowy początek wtrysku) – założenie konstrukcyjne: wzorcem jest przewód cyl. 4 (bez pętli);
# cyl. 2 i 3 – pętle w pionie (z0, z1, strona ±X), cyl. 1 – ścięty narożnik odcinka górnego
HP_LOOP = {2: (276.0, 356.0, -1.0), 3: (290.0, 344.0, 1.0)}
NUT_ENGAGE, NUT_LEN = 11.0, 14.0


def _hp_ends(cyl):
    oy, oz = pump_outlet(cyl)
    return (PUMP_OUTLET_X, E.PUMP_AXIS[0] + oy, E.PUMP_AXIS[1] + oz), inj_pt(E.XC[cyl - 1], (0.0, 0.0, INJ_END_T))


def hp_points(cyl, depth=None):
    """Punkty osi przewodu pompa → wtryskiwacz; depth – głębokość pętli (cyl. 2, 3) lub ścięcia narożnika (cyl. 1)."""
    p_out, p_in = _hp_ends(cyl)
    xs, z_col = HP_LOW[cyl]
    xcol, ztop, xi = HP_COL_X[cyl], HP_TOP_Z[cyl], p_in[0]
    a = HP_LOOP_A.get(cyl, 0.0) if depth is None else depth
    apex = inj_pt(E.XC[cyl - 1], (0.0, 0.0, HP_APEX_T))
    low, run = [], [(xcol, RIBBON_Y, ztop)]
    if a and cyl in HP_LOOP:
        z0, z1, sg = HP_LOOP[cyl]
        low = [(xcol, RIBBON_Y, z0), (xcol + sg * a, RIBBON_Y, z0), (xcol + sg * a, RIBBON_Y, z1), (xcol, RIBBON_Y, z1)]
    if a and cyl == 1:                                       # przejście ukośne do osi wtryskiwacza
        q = np.array([xi, RIBBON_Y, ztop])
        u = (np.array(apex) - q) / np.linalg.norm(np.array(apex) - q)
        run += [(xi + math.copysign(a, xcol - xi), RIBBON_Y, ztop), tuple(float(w) for w in q + a * u)]
    elif abs(xi - xcol) > 1.0:
        run.append((xi, RIBBON_Y, ztop))
    return [p_out, (xs, p_out[1], p_out[2]), (xcol, RIBBON_Y, z_col), *low, *run, apex, p_in]


HP_LOOP_A: dict[int, float] = {}
HP_LEN = L.bent_length(hp_points(4, 0.0), HP_BEND)
HP_LOOP_A.update({c: brentq(lambda a, c=c: L.bent_length(hp_points(c, a), HP_BEND) - HP_LEN, lo, hi)
                  for c, lo, hi in ((2, 8.0, 250.0), (3, 8.0, 250.0), (1, 1.0, 60.0))})


def hp_pipe(cyl):
    """Przewód wtryskowy pompa → wtryskiwacz cylindra cyl (układ silnika)."""
    return L.bent_tube(hp_points(cyl), HP_OD, HP_ID, bend_r=HP_BEND)


def hp_union_nut():
    """Nakrętka przewodu wtryskowego M12×1,5, sz. 17, dł. 14 (oś +Z; z = 0 – strona gwintu, z = 14 – strona rury)."""
    hexp = L.xy_prism(L.poly(L.hex_outline(17.0)), 0.0, NUT_LEN)
    ch = L.revolve([(0.0, 0.0), (8.6, 0.0), (9.9, 1.2), (9.9, NUT_LEN - 1.2), (8.6, NUT_LEN), (0.0, NUT_LEN)])
    thread = L.thread_solid(12.1, 1.5, NUT_ENGAGE + 1.5, z0=-1.5, tip_chamfer=False, run_out=False)        # negatyw gwintu z luzem 0,05
    lead_in = L.revolve([(0.0, -0.01), (6.6, -0.01), (0.0, 6.59)])
    return L.cut(hexp.intersect(ch), thread, lead_in, L.cyl("Z", 6.4, NUT_LEN + 2.0, (0, 0, -1.0)))


def hp_nut_frames(cyl):
    """[(początek, kierunek osi +Z)] nakrętek: przy pompie i przy wtryskiwaczu."""
    p_out, _p_in = _hp_ends(cyl)
    return [((p_out[0] + NUT_ENGAGE, p_out[1], p_out[2]), (-1.0, 0.0, 0.0)),
            (inj_pt(E.XC[cyl - 1], (0.0, 0.0, INJ_END_T - NUT_ENGAGE)), INJ_DIR)]


HP_CLIP_Z = 256.0                     # pod pętlami wyrównującymi
HP_CLIP_PITCH = 13.0


def hp_clip():
    """Obejma pary przewodów wtryskowych (tworzywo; w zestawie przewodów – D): 2 gniazda ⌀6,2 co 13 mm, śruba M5 (oś Y)."""
    h = HP_CLIP_PITCH / 2
    blk = L.xy_prism(L.rect(0.0, 0.0, 26.0, 12.0, 4.0), -5.0, 5.0)
    return L.cut(blk, *[L.cyl("Z", 6.2, 12.0, (dx, 0.0, -6.0)) for dx in (-h, h)], L.box(-14.0, 14.0, -0.4, 0.4, -6.0, 6.0).intersect(
        L.fuse(L.box(-14.0, -h, -1.0, 1.0, -6.0, 6.0), L.box(h, 14.0, -1.0, 1.0, -6.0, 6.0))))


HP_CLIP_POS = [((HP_COL_X[a] + HP_COL_X[b]) / 2, RIBBON_Y, HP_CLIP_Z) for (a, b) in ((2, 1), (4, 3))]


# ==============================================================================================
# Świece żarowe NCC100050L ×4 (wariant od silnika 17N000187 wg katalogu) i wiązka NCD100080L.
# Wymiary świecy z opisu zamiennika (M10×1, dł. 105, gwint 32, ⌀ grzałki 5, sz. 10) – powiązanie NIEPOTWIERDZONE (C/D).
# ==============================================================================================
GLOW_THREAD_T = (22.0, 54.0)
GLOW_LEN = 105.0
GLOW_NUT_T = 101.0                    # oparcie nakrętki NH104041L (oczko wiązki t 100…101)


def glow_plug():
    """Świeca żarowa (oś +Z od końcówki): grzałka ⌀5, stożek uszczelniający, gwint M10×1, korpus ⌀8,5, sześciokąt sz. 10,
    izolator, trzpień M4."""
    t0, t1 = GLOW_THREAD_T
    heater = L.revolve([(0.0, 0.0), (1.8, 0.0), (2.5, 0.8), (2.5, 20.0), (4.4, 22.0), (0.0, 22.0)])
    thread = L.thread_solid(10.0, 1.0, t1 - t0 - 2.0, z0=t0 + 0.5)
    core = L.cyl("Z", 8.6, t1 - t0, (0, 0, t0))
    body = L.revolve([(0.0, t1 - 0.5), (4.25, t1 - 0.5), (4.25, 88.0), (0.0, 88.0)])
    hexp = L.xy_prism(L.poly(L.hex_outline(10.0)), 88.0, 96.0)
    hexp = hexp.intersect(L.revolve([(0, 88.0), (5.6, 88.0), (5.8, 88.4), (5.8, 95.6), (5.6, 96.0), (0, 96.0)]))
    insul = L.revolve([(0.0, 96.0), (3.5, 96.0), (3.5, 99.0), (2.8, 100.0), (0.0, 100.0)])
    stud = L.thread_solid(4.0, 0.7, GLOW_LEN - 100.0, z0=100.0)
    return L.fuse(heater, core, thread, body, hexp, insul, stud)


def glow_nut():
    """NH104041L – nakrętka M4 zacisku świecy."""
    return F.hex_nut(4.0)


GLOW_CABLE_Y, GLOW_CABLE_Z = -104.0, 312.0
GLOW_CONN_X = 196.0                   # złącze przy końcu od skrzyni biegów (strona wiązki silnika) – D


def glow_harness():
    """NCD100080L – wiązka świec: końcówki oczkowe ⌀11 (pod nakrętki M4), tulejki zaciskowe, przewody, wiązka wzdłuż
    głowicy (⌀7) i złącze przy końcu od skrzyni biegów (trasa D)."""
    parts, run = [], []
    for xc in E.XC:
        eye = L.cut(L.cyl("Z", 11.0, 1.0, (0.0, 0.0, GLOW_NUT_T - 1.0)), L.cyl("Z", 4.3, 3.0, (0.0, 0.0, GLOW_NUT_T - 2.0)))
        tab = L.box(4.5, 13.0, -2.5, 2.5, GLOW_NUT_T - 1.0, GLOW_NUT_T)
        barrel = L.cyl("X", 4.5, 7.0, (12.0, 0.0, GLOW_NUT_T + 1.5))
        parts.append(world(L.fuse(eye, tab, barrel), E.GLOW_TIP(xc), GLOW_EUL))
        a = glow_pt(xc, (19.0, 0.0, GLOW_NUT_T + 1.5))
        b = (xc + 30.0, GLOW_CABLE_Y, GLOW_CABLE_Z)
        parts.append(L.bent_tube([glow_pt(xc, (15.0, 0.0, GLOW_NUT_T + 1.5)), a, (b[0] - 4.0, b[1] + 4.0, b[2]), b], 2.8, bend_r=4.0))
        run.append(b)
    pts = run + [(GLOW_CONN_X - 8.0, GLOW_CABLE_Y, GLOW_CABLE_Z)]
    parts.append(L.bent_tube(pts, 7.0, bend_r=10.0))
    parts.append(L.box(GLOW_CONN_X - 8.0, GLOW_CONN_X + 10.0, GLOW_CABLE_Y - 9.0, GLOW_CABLE_Y + 9.0, GLOW_CABLE_Z - 7.0, GLOW_CABLE_Z + 9.0))
    return L.fuse(*parts)
