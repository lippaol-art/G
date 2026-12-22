"""
Osprzęt silnika L-Series – część 1: układ paliwowy (pompa wtryskowa, wtryskiwacze z dociskami, przewody wtryskowe,
przelewy) oraz świece żarowe z wiązką zasilającą.

Wszystkie wymiary osprzętu są ZAŁOŻENIAMI KONSTRUKCYJNYMI (status D), chyba że w docstringu podano źródło.
Numery części i liczby sztuk – katalog części (status B). Przyporządkowania niepewne opisano wprost.

Układy lokalne (część zbudowana lokalnie, wstawiana przez world(shape, pos, eul) – eul = obroty kolejno wokół X, Y, Z [°]):
* pompa wtryskowa i jej elektrozawór: oś X silnika, początek na osi pompy → pos = (0, *E.PUMP_AXIS);
* wtryskiwacz, podkładka, końcówka przelewu, śruba drążona: oś +Z = oś wtryskiwacza, początek = końcówka rozpylacza
  → pos = E.INJ_TIP(xc), eul = INJ_EUL; króciec zasilania w kierunku +X;
* docisk wtryskiwacza: układ silnika dla xc = 0 → pos = (xc, 0, 0);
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
S25, C25 = math.sin(E.INJ_TILT), math.cos(E.INJ_TILT)
INJ_DIR = (0.0, S25, C25)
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
    return (tx + x, ty + y * C25 + z * S25, tz - y * S25 + z * C25)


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
PUMP_OUTLET_A = (45.0, 315.0, 225.0, 135.0)   # kolejne wyjścia wg obrotu wałka → cylindry wg kolejności zapłonu 1-3-4-2
PUMP_OUTLET_X = 16.0                  # czoło króćców zaworów tłoczących
# Elementy niesymetryczne budowane dla pompy po stronie +Y i odbijane (płaszczyzna XZ) dla E.PUMP_SIDE = −1:
PUMP_ACT_ROT = -45.0                  # obudowa nastawnika dawki: obrót wokół osi pompy (na zewnątrz, od bloku)
PUMP_PORT_ROT = 25.0                  # króćce zasilania i przelewu: obrót ku blokowi
PUMP_FEED_X, PUMP_RET_X = 110.0, 134.0   # rozstaw 24 mm: miejsce na oczka ⌀20 obu przewodów
PUMP_SCREW_R, PUMP_SCREW_A = 42.0, (90.0, 210.0, 330.0)
PUMP_ADV_Z = -38.0                     # oś przestawiacza wtrysku pod osią pompy: pokrywy ⌀48 → dół z = 118 (4,4 mm nad
                                       # pokrywą chłodnicy oleju) – D
PUMP_SOL_X, PUMP_SOL_Z = 68.0, 44.0   # elektrozawór odcięcia: oś pionowa, czoło gniazda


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
        outlets.append(L.cyl("X", 12.0, 12.5, (PUMP_OUTLET_X, y, z)))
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
# ==============================================================================================
INJ_STUB = (8.0, 26.0)                # króciec M12×1,5: od x = 8 do 26 (lokalnie), oś na wysokości INJ_INLET_T
LEAK_WASHER_T = (E.INJ_TOP_T, E.INJ_TOP_T + 1.5)
LEAK_EYE_T = (LEAK_WASHER_T[1], LEAK_WASHER_T[1] + 8.0)
LEAK_SEAT_T = LEAK_EYE_T[1] + 1.5     # oparcie łba śruby drążonej przelewu
LEAK_STUB_R = (7.0, 16.0)


INJ_NOZZLE_T = 14.0     # koniec trzonka rozpylacza ⌀7 / czoło nakrętki ⌀17 (od końcówki wzdłuż osi) – D


def injector(flylead=False):
    """Wtryskiwacz dwusprężynowy w oprawie (układ lokalny): rozpylacz ⌀7, korpus rozpylacza z nakrętką ⌀17,
    oprawa ⌀21, kołnierz ⌀26 pod widły docisku, sześciokąt 22, króciec M12×1,5 (+X), gwint M8×1 przelewu na wierzchu.
    flylead=True – czujnik wzniosu iglicy z przewodem i złączem."""
    c0, c1 = E.INJ_COLLAR_T
    top = E.INJ_TOP_T
    prof = [(0.0, 0.0), (2.2, 0.0), (3.5, 1.3), (3.5, INJ_NOZZLE_T), (8.5, INJ_NOZZLE_T), (8.5, 61.0), (10.5, 61.0), (10.5, c0), (13.0, c0),
            (13.0, c1), (10.5, c1), (10.5, top - 1.0), (9.5, top), (0.0, top)]
    body = L.revolve(prof)
    groove = L.revolve([(8.0, 33.5), (8.6, 33.5), (8.6, 34.5), (8.0, 34.5)])            # styk korpusu rozpylacza i nakrętki
    hexa = L.xy_prism(L.poly(L.hex_outline(22.0, 0.0, 0.0, 30.0)), 157.0, 166.0)
    hexa = hexa.intersect(L.revolve([(0, 157.0), (12.0, 157.0), (12.9, 157.9), (12.9, 165.1), (12.0, 166.0), (0, 166.0)]))
    zi = E.INJ_INLET_T
    stub = L.cyl("X", 12.0, INJ_STUB[1] - 4.0 - INJ_STUB[0], (INJ_STUB[0], 0.0, zi))
    cone = L.revolve([(0.0, 0.0), (6.0, 0.0), (4.0, 4.0), (0.0, 4.0)], axis="X").translate(Vec(INJ_STUB[1] - 4.0, 0, zi))
    boss = L.cyl("X", 16.0, 5.0, (6.0, 0.0, zi))
    out = L.fuse(L.cut(body, groove), hexa, stub, cone, boss)
    holes = [L.cyl("X", 2.0, INJ_STUB[1] - 4.0, (6.0, 0.0, zi)),                         # kanał zasilania
             L.hole_tool(7.0, 12.0, (0.0, 0.0, top), (0, 0, -1)),                      # otwór M8×1 przelewu (wiertło 7)
             L.cyl("Z", 1.6, 30.0, (0.0, 0.0, top - 40.0))]
    out = L.cut(out, *holes)
    if flylead:
        sensor = L.cyl("Y", 10.0, 9.0, (0.0, -19.0, 166.0))
        lead = L.bent_tube([(0.0, -17.0, 166.0), (0.0, -30.0, 166.0), (-30.0, -30.0, 166.0)], 4.5, bend_r=7.0)
        plug = L.box(-42.0, -29.0, -36.0, -24.0, 160.0, 172.0)
        out = L.fuse(out, sensor, lead, plug)
    return out


def injector_washer():
    """ERR4621 – podkładka uszczelniająca wtryskiwacza (lokalnie t 12…14, pod nakrętką rozpylacza): ⌀17,1 / ⌀7,6 × 2."""
    t0, t1 = INJ_NOZZLE_T - 2.0, INJ_NOZZLE_T
    return L.revolve([(3.8, t0), (8.4, t0), (8.55, t0 + 0.3), (8.55, t1 - 0.3), (8.4, t1), (3.8, t1)])


def leakoff_banjo(minus_x=True, plus_x=True):
    """Końcówka przelewu (z zestawu MSP100730L): oczko ⌀15 × 8 z otworem ⌀8,2 i króćcami ⌀7 wzdłuż ±X (lokalnie)."""
    e0, e1 = LEAK_EYE_T
    zc = (e0 + e1) / 2
    r0, r1 = LEAK_STUB_R
    parts, cuts = [L.cyl("Z", 15.0, e1 - e0, (0.0, 0.0, e0))], [L.cyl("Z", 8.2, 12.0, (0.0, 0.0, e0 - 1.0))]
    for sgn, on in ((-1.0, minus_x), (1.0, plus_x)):
        if not on:
            continue
        x_lo = (r0 - 2.0) if sgn > 0 else -r1
        parts.append(L.cyl("X", 7.0, r1 - r0 + 2.0, (x_lo, 0.0, zc)))
        cuts.append(L.cyl("X", 4.05, 6.5, ((r1 - 6.0) if sgn > 0 else (-r1 - 0.5), 0.0, zc)))      # gniazdo rurki
        cuts.append(L.cyl("X", 2.2, r1 - 4.0, (3.0 if sgn > 0 else -r1 + 1.0, 0.0, zc)))           # kanał
    return L.cut(L.fuse(*parts), *cuts)


def leakoff_washer():
    """ERR1304 – podkładka uszczelniająca przelewu ⌀8,2/⌀13 × 1,5 (oś +Z, z = 0 – spód)."""
    return L.revolve([(4.1, 0.0), (6.5, 0.0), (6.5, 1.5), (4.1, 1.5)])


def leakoff_bolt():
    """Śruba drążona przelewu M8×1 × 20, łeb sz. 12 (z zestawu MSP100730L; z = 0 – oparcie łba)."""
    return F.banjo_bolt(8.0, 20.0, P=1.0, head_s=12.0, bore=3.0, eye=(LEAK_EYE_T[1] - LEAK_EYE_T[0]) / 2 + 1.5)


def _leak_end(xc, sgn):
    """Koniec rurki przelewu włożony w króciec końcówki (6 mm w głąb), układ silnika."""
    zc = sum(LEAK_EYE_T) / 2
    return inj_pt(xc, (sgn * (LEAK_STUB_R[1] - 6.0), 0.0, zc))


def leakoff_pipe(i):
    """MSP100850L – rurka przelewu między wtryskiwaczami i oraz i+1 (i = 1…3), ⌀4 × ⌀2,4, łuk ku górze."""
    a, b = _leak_end(E.XC[i - 1], +1), _leak_end(E.XC[i], -1)
    mid = ((a[0] + b[0]) / 2, a[1] + 3.0, a[2] + 14.0)
    pts = [a, (a[0] + 16.0, a[1], a[2]), mid, (b[0] - 16.0, b[1], b[2]), b]
    return L.bent_tube(pts, 4.0, 2.4, bend_r=9.0)


def leakoff_return_pipe():
    """MSP100840L – rurka przelewu od wtryskiwacza 4 do oczka powrotu na pompie (strona −Y): nad pokrywą wałka, pod osłoną
    ERR5558 i w dół przed ścianą głowicy (trasa D), ⌀4 × ⌀2,4; oba końce w gniazdach króćców (6 mm)."""
    a = _leak_end(E.XC[3], +1)
    b = pump_ret_pt((RET_STUB_R[1] - 6.0, 0.0, RET_EYE_H / 2))
    sy = E.PUMP_SIDE
    xc = 178.0                                                     # między nadlewem wkrętu osłony (149,5) a przewodem cyl. 4 (192)
    pts = [a, (a[0] + 17.0, a[1], a[2]), (xc, 62.0, HP_OVER[2]), (xc, sy * 40.0, HP_OVER[2]), (xc, sy * 54.0, HP_UNDER[2]),
           (xc, sy * 84.0, HP_UNDER[2]), (xc, sy * 100.0, 410.0), (xc, sy * 100.0, 280.0), (b[0] + 20.0, b[1], b[2]), b]
    return L.bent_tube(pts, 4.0, 2.4, bend_r=10.0)


# --- oczko powrotu na króćcu przelewowym pompy (śruba drążona M12×1,5 = zawór przelewowy) – kształt i wymiary D
RET_EYE_H = 10.0                      # wysokość oczka
RET_WASHER_T = 1.5                    # podkładki miedziane
RET_STUB_R = (8.0, 18.0)              # króciec rurki przelewu (+X), gniazdo ⌀4,05 × 6,5
RET_HOSE_R = (8.0, 28.0)              # króciec przewodu powrotnego do zbiornika (−X) – przewód niezamodelowany
PUMP_PORT_TOP = 58.0                  # czoło króćca pompy (promień od osi pompy)


def pump_ret_pt(p):
    """Punkt układu oczka (oś Z = oś króćca, z = 0 – spód oczka na dolnej podkładce) w układzie silnika."""
    dy, dz = pump_port_dir()
    r = PUMP_PORT_TOP + RET_WASHER_T + p[2]
    # oś króćca (0, dy, dz); X silnika bez zmian; oś Y oczka = Z × X = (0, dz, −dy)
    return (PUMP_RET_X + p[0], E.PUMP_AXIS[0] + r * dy + p[1] * dz, E.PUMP_AXIS[1] + r * dz - p[1] * dy)


def pump_ret_banjo():
    """Oczko powrotu paliwa na króćcu przelewowym pompy: pierścień ⌀20 z otworem ⌀12,4 i kanałem obwodowym, króciec
    rurki przelewu (gniazdo ⌀4) i króciec ⌀8 przewodu powrotnego ze zgrubieniem."""
    zc = RET_EYE_H / 2
    ring = L.cyl("Z", 20.0, RET_EYE_H)
    s0, s1 = RET_STUB_R
    h0, h1 = RET_HOSE_R
    leak = L.cyl("X", 7.0, s1 - s0 + 2.0, (s0 - 2.0, 0.0, zc))
    hose = L.cyl("X", 8.0, h1 - h0 + 2.0, (-h1, 0.0, zc))
    bead = L.revolve([(0.0, 0.0), (4.0, 0.0), (4.8, 1.2), (4.8, 2.0), (4.0, 3.2), (0.0, 3.2)], axis="X").translate(Vec(-h1 + 2.0, 0.0, zc))
    out = L.fuse(ring, leak, hose, bead)
    return L.cut(out, L.cyl("Z", 12.4, RET_EYE_H + 2.0, (0.0, 0.0, -1.0)),
                 L.revolve([(6.0, zc - 2.8), (7.8, zc - 2.8), (7.8, zc + 2.8), (6.0, zc + 2.8)])
                 .rotate(Vec(0, 0, 0), Vec(0, 0, 1), 90.0),                           # kanał obwodowy (szew poza kanałami ±X)
                 L.cyl("X", 4.05, 6.5, (s1 - 6.0, 0.0, zc)), L.cyl("X", 2.4, s1 - 4.0, (5.0, 0.0, zc)),
                 L.cyl("X", 5.0, h1 - 5.0, (-h1 - 0.5, 0.0, zc)))


def pump_ret_washer():
    """Podkładka miedziana ⌀12,4/⌀18 × 1,5 śruby drążonej powrotu (z = 0 – spód) – D."""
    return L.revolve([(6.2, 0.0), (9.0, 0.0), (9.0, RET_WASHER_T), (6.2, RET_WASHER_T)])


def pump_ret_bolt():
    """Śruba drążona M12×1,5 × 22, sz. 17 (zawór przelewowy pompy): z = 0 – oparcie łba na górnej podkładce."""
    return F.banjo_bolt(12.0, 22.0, P=1.5, head_s=17.0, bore=5.0, eye=RET_WASHER_T + RET_EYE_H / 2)


# docisk wtryskiwacza MUX100060L: ramię poziome (śruba FT108255L, stopka na postumencie) + widły ⟂ osi wtryskiwacza
CLAMP_T = 6.0
CLAMP_BOTTOM_Z = E.INJ_PEDESTAL_Z + 1.5
CLAMP_X = (-33.0, -13.0)


def injector_clamp():
    """MUX100060L – docisk widełkowy (układ silnika, xc = 0)."""
    y0 = E.INJ_CLAMP_Y
    zb = CLAMP_BOTTOM_Z
    x0, x1 = CLAMP_X
    arm = L.xy_prism(L.rpoly([(x0, y0 - 7.5), (x1, y0 - 7.5), (x1, y0 + 7.5), (x0, y0 + 7.5)], [4.0, 0.0, 0.0, 4.0]), zb, zb + CLAMP_T)
    heel = L.xy_prism(L.rect(E.INJ_HEEL_DX, y0, 4.0, 13.0, 1.0), E.INJ_PEDESTAL_Z, zb + 0.5)
    arm = L.cut(L.fuse(arm, heel), L.cyl("Z", 9.0, 20.0, (E.INJ_CLAMP_DX, y0, zb - 5.0)))
    c1 = E.INJ_COLLAR_T[1]
    ring = L.tube("Z", 29.0, 22.0, CLAMP_T, (0.0, 0.0, c1))
    ring = L.cut(ring, L.box(4.0, 20.0, -9.0, 9.0, c1 - 1.0, c1 + CLAMP_T + 1.0))
    bridge = L.box(-18.0, -11.5, -7.0, 7.0, c1, c1 + CLAMP_T)
    fork = world(L.fuse(ring, bridge), E.INJ_TIP(0.0), INJ_EUL)
    fork = L.cut(fork, L.box(-40.0, -14.6, 0.0, 120.0, zb + CLAMP_T, zb + 20.0))     # mostek równo z górą ramienia (pod łbem śruby)
    return L.fuse(arm, fork)


def injector_clamp_screw():
    """FT108255L – śruba z kołnierzem M8×25 (dekoder: M8 × 25 – D)."""
    return F.flange_screw(8.0, 25.0)


CLAMP_SCREW_Z = CLAMP_BOTTOM_Z + CLAMP_T          # oparcie łba śruby docisku


# ==============================================================================================
# Przewody wtryskowe ⌀6 × ⌀2 (stal) z nakrętkami M12×1,5 sz. 17.
# W katalogu: MSP101070 i MSP101080 („pipe – fuel injection”) – przyporządkowanie do cylindrów NIEPOTWIERDZONE.
# ==============================================================================================
HP_OD, HP_ID, HP_BEND = 6.0, 2.0, 12.0
RIBBON_Y = E.PUMP_SIDE * 125.0        # wiązka przewodów przed ścianą głowicy (9 mm od wiązki świec żarowych)
HP_COL_X = {1: -42.0, 2: -30.0, 3: -18.0, 4: -6.0}      # pionowe odcinki przed głowicą rozdzielacza
HP_TOP_Z = {1: 420.0, 2: 428.0, 3: 416.0, 4: 404.0}     # poziomy odcinków wzdłuż silnika (stos: 2 nad 3 nad 4)
HP_LOW = {1: (-28.0, 214.0), 2: (-20.0, 232.0), 3: (-8.0, 180.0), 4: (-2.0, 192.0)}   # (x końca odcinka prostego, z wejścia w pion)
# Wtryskiwacze stoją po stronie kolektorów (+Y), pompa po −Y: przewody przechodzą nad pokrywą wałka, pod osłoną ERR5558
HP_UNDER = (E.PUMP_SIDE * 80.0, E.PUMP_SIDE * 54.0, 438.0)   # pod dolną krawędzią osłony (z 445,65)
HP_OVER = (E.PUMP_SIDE * 40.0, 62.0, 450.0)                  # nad żebrami pokrywy wałka (do z 443,65)
# Równa długość przewodów (jednakowy początek wtrysku) – założenie konstrukcyjne: pętle w płaszczyźnie wiązki, jedna
# w drugiej, o głębokości dobranej tak, by długość osi = długość przewodu cylindra 4 (najdłuższa trasa bez pętli)
HP_LOOP_Z = {1: (280.0, 352.0), 2: (292.0, 340.0), 3: (303.0, 329.0)}
NUT_ENGAGE, NUT_LEN = 11.0, 14.0


def _hp_ends(cyl):
    xc = E.XC[cyl - 1]
    oy, oz = pump_outlet(cyl)
    p_out = (PUMP_OUTLET_X, E.PUMP_AXIS[0] + oy, E.PUMP_AXIS[1] + oz)
    p_in = inj_pt(xc, (INJ_STUB[1], 0.0, E.INJ_INLET_T))
    return p_out, p_in


def hp_points(cyl, depth=None):
    """Punkty osi przewodu pompa → wtryskiwacz; depth – głębokość pętli wyrównującej (domyślnie HP_LOOP_A)."""
    p_out, p_in = _hp_ends(cyl)
    xs, z_col = HP_LOW[cyl]
    xcol, ztop = HP_COL_X[cyl], HP_TOP_Z[cyl]
    xa = p_in[0] + 25.0
    a = HP_LOOP_A.get(cyl, 0.0) if depth is None else depth
    loop = []
    if a:
        z0, z1 = HP_LOOP_Z[cyl]
        loop = [(xcol, RIBBON_Y, z0), (xcol - a, RIBBON_Y, z0), (xcol - a, RIBBON_Y, z1), (xcol, RIBBON_Y, z1)]
    y0, y1, zu = HP_UNDER
    y2, y3, zo = HP_OVER
    return [p_out, (xs, p_out[1], p_out[2]), (xcol, RIBBON_Y, z_col), *loop, (xcol, RIBBON_Y, ztop), (xa, RIBBON_Y, ztop),
            (xa, y0, zu), (xa, y1, zu), (xa, y2, zo), (xa, y3, zo), (xa, p_in[1], p_in[2]), p_in]


HP_LOOP_A: dict[int, float] = {}
HP_LEN = L.bent_length(hp_points(4, 0.0), HP_BEND)
HP_LOOP_A.update({c: brentq(lambda a, c=c: L.bent_length(hp_points(c, a), HP_BEND) - HP_LEN, 2 * HP_BEND + 1.0, 250.0)
                  for c in HP_LOOP_Z})


def hp_pipe(cyl):
    """Przewód wtryskowy pompa → wtryskiwacz cylindra cyl (układ silnika)."""
    return L.bent_tube(hp_points(cyl), HP_OD, HP_ID, bend_r=HP_BEND)


def hp_union_nut():
    """Nakrętka przewodu wtryskowego M12×1,5, sz. 17, dł. 14 (oś +Z; z = 0 – strona gwintu, z = 14 – strona rury)."""
    hexp = L.xy_prism(L.poly(L.hex_outline(17.0)), 0.0, NUT_LEN)
    ch = L.revolve([(0.0, 0.0), (8.6, 0.0), (9.9, 1.2), (9.9, NUT_LEN - 1.2), (8.6, NUT_LEN), (0.0, NUT_LEN)])
    return L.cut(hexp.intersect(ch), L.cyl("Z", 12.0, NUT_ENGAGE + 0.5, (0, 0, -0.5)), L.cyl("Z", 6.4, NUT_LEN + 2.0, (0, 0, -1.0)))


def hp_nut_frames(cyl):
    """[(początek, kierunek osi +Z)] nakrętek: przy pompie i przy wtryskiwaczu."""
    p_out, p_in = _hp_ends(cyl)
    return [((p_out[0] + NUT_ENGAGE, p_out[1], p_out[2]), (-1.0, 0.0, 0.0)),
            ((p_in[0] - NUT_ENGAGE, p_in[1], p_in[2]), (1.0, 0.0, 0.0))]


HP_CLIP_Z = (250.0, 376.0)            # poniżej i powyżej pętli wyrównujących (wszystkie 4 odcinki pionowe)


def hp_clip():
    """Obejma przewodów wtryskowych (tworzywo; w zestawach przewodów – D): 4 gniazda ⌀6,2 co 12 mm (oś Z, środek w 0)."""
    blk = L.xy_prism(L.rect(0.0, 0.0, 50.0, 12.0, 4.0), -5.0, 5.0)
    return L.cut(blk, *[L.cyl("Z", 6.2, 12.0, (dx, 0.0, -6.0)) for dx in (-18.0, -6.0, 6.0, 18.0)])


HP_CLIP_POS = [((HP_COL_X[1] + HP_COL_X[4]) / 2, RIBBON_Y, z) for z in HP_CLIP_Z]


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


GLOW_CABLE_Y, GLOW_CABLE_Z = -104.0, 306.0
GLOW_CONN_X = -170.0


def glow_harness():
    """NCD100080L – wiązka świec: końcówki oczkowe ⌀11 (pod nakrętki M4), tulejki zaciskowe, przewody, wiązka wzdłuż
    głowicy (⌀7) i złącze od strony rozrządu (trasa D)."""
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
    pts = [(GLOW_CONN_X + 8.0, GLOW_CABLE_Y, GLOW_CABLE_Z)] + run
    parts.append(L.bent_tube(pts, 7.0, bend_r=10.0))
    parts.append(L.box(GLOW_CONN_X - 10.0, GLOW_CONN_X + 8.0, GLOW_CABLE_Y - 9.0, GLOW_CABLE_Y + 9.0, GLOW_CABLE_Z - 7.0, GLOW_CABLE_Z + 9.0))
    return L.fuse(*parts)
