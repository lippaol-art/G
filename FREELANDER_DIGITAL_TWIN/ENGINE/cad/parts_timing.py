"""
Napęd rozrządu L-Series.

Przód (płaszczyzna pasa x ∈ [−286; −256]): koło wału 22 z. (LHH100670) i koło wałka 44 z. (LHB101610) – liczby
zębów D, pasek 112 z. × 9,525 mm × 30 mm (LHN100760, C), napinacz z wahaczem, sprężyną skrętną w miseczce
i śrubą blokującą w łukowym wycięciu (LHP100840, LHR100330L, LXQ100020L), rolka prowadząca na szpilce
(LHV100160, LXJ100010, LXE100010L), koło pasowe wału z tłumikiem drgań (LHG100740), tłumik koła wałka (LHG100760L),
osłony wewnętrzne (LJR104570, LJR104590) i zewnętrzne (LJR104550L, ERR6147L) z uszczelkami i zaślepkami.
Tył: piasta (LHC100380) i koło wałka 30 z. (LXX100010L), koło pompy 30 z. (MVE100100), pasek (MVF100040,
82 z. – D), napinacz mimośrodowy (LHP100550L), osłony (LJJ100380L, LJR103770) z uszczelką (LJQ100690).

Długość każdego paska jest DOKŁADNIE równa liczba zębów × podziałka: kąt wahacza (przód) i kąt mimośrodu (tył)
napinacza wyznacza się numerycznie (brentq). Fazy zębów kół dobrano tak, by przy OWK = 0 środki zębów pasa
trafiały w środki wrębów kół. Wszystkie kształty i wymiary szczegółowe – status D (brak rysunków producenta).

Układy lokalne: koło i tłumik wału – układ silnika (dziecko wału); koło i tłumik wałka, piasta i koło tylne –
układ wałka (początek na osi wałka); rolki i koło pompy – początek na własnej osi (oś X, współrzędna x jak
w układzie silnika); pozostałe – układ silnika.
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np
from scipy.optimize import brentq

import cadlib as L
import engine_layout as E
from engine_layout import v

Vec = cq.Vector
BT = L.BELT["back_t"]
P_F, P_R = E.PITCH, v("rear_belt_pitch")
FT0, FT1 = E.BELT_X1 - 1.0, E.BELT_X0 + 1.0          # −287 … −255: wieńce kół i rolek przednich
RT0, RT1 = E.RBELT_X0 - 1.0, E.RBELT_X1 + 1.0        # 237 … 259: wieńce kół i rolki tylnych
GEAR_FRONT_X = -290.0                                # przód piasty koła wału (styk z piastą tłumika) = czoło wałka
BOSS_X = E.TIMING_BOSS_X                             # −248
ARM_X = (BOSS_X - 6.5, BOSS_X)                       # wahacz napinacza (blacha 6,5 mm)
CUP_X = (ARM_X[0] - 10.0, ARM_X[0])                  # miseczka sprężyny przed wahaczem
IC0, IC1 = E.FCOVER_INNER_X                          # płyty osłon wewnętrznych
SPLIT = E.FCOVER_SPLIT_Z
INNER_SKIRT_ZMAX = E.CAM_Z - 3.0                     # kołnierz osłony wewnętrznej górnej – tylko na czole głowicy
CT = E.FCOVER_T


# ----------------------------------------------------------------------------------------------
# Geometria pasków (dokładna długość) i fazy zazębienia
# ----------------------------------------------------------------------------------------------
def front_path(phi):
    ty, tz = E.tensioner_pos(phi)
    return L.BeltPath([(0.0, 0.0, E.RP_CRANK, 1), (ty, tz, E.TENS_R + BT, -1), (0.0, E.CAM_Z, E.RP_CAM, 1),
                       (E.IDLER_POS[0], E.IDLER_POS[1], E.IDLER_R + BT, -1)])


TENS_PHI = brentq(lambda ph: front_path(ph).length - E.FRONT_TEETH * P_F, 90.0, 175.0)
FRONT_PATH = front_path(TENS_PHI)
TENS_C = E.tensioner_pos(TENS_PHI)


def rear_tensioner_c(psi):
    a = math.radians(psi)
    return (E.RTENS_BOLT[0] + E.RTENS_ECC * math.cos(a), E.RTENS_BOLT[1] + E.RTENS_ECC * math.sin(a))


# kolejność kół w pętli = obieg przeciwny do ruchu wskazówek zegara w płaszczyźnie (y, z): przy pompie po stronie −Y
# wałek → pompa → napinacz (przy +Y było: wałek → napinacz → pompa)
REAR_ORDER = ("cam", "pump", "tens") if E.PUMP_SIDE < 0 else ("cam", "tens", "pump")
REAR_IDX = {k: i for i, k in enumerate(REAR_ORDER)}


def rear_path(psi):
    c = rear_tensioner_c(psi)
    wheels = {"cam": (0.0, E.CAM_Z, E.RP_RCAM, 1), "tens": (c[0], c[1], E.RTENS_R + BT, -1),
              "pump": (E.PUMP_AXIS[0], E.PUMP_AXIS[1], E.RP_RCAM, 1)}
    return L.BeltPath([wheels[k] for k in REAR_ORDER])


_PSI_RANGE = (-135.0, 45.0) if E.PUMP_SIDE > 0 else (-225.0, -45.0)   # lustrzane odbicie zakresu: ψ → 180° − ψ
RTENS_PSI = brentq(lambda s: rear_path(s).length - E.REAR_TEETH * P_R, *_PSI_RANGE)
REAR_PATH = rear_path(RTENS_PSI)
RTENS_C = rear_tensioner_c(RTENS_PSI)


def _arc(path, i):
    """(s na początku łuku, kąt początkowy, promień) łuku pasa na kole i."""
    n = len(path.p)
    k = 2 * ((i - 1) % n) + 1
    return sum(sg[-1] for sg in path.segs[:k]), path.segs[k][3], path.segs[k][2]


def _belt_s0(path, i, p):
    """Przesunięcie zębów pasa, przy którym środki zębów leżą w środkach wrębów koła i o fazie 0."""
    s, a0, r = _arc(path, i)
    return (s - a0 * r) % p


def _gear_phase(path, i, s0, z):
    s, a0, r = _arc(path, i)
    return (a0 + (s0 - s) / r) % (2 * math.pi / z)


FRONT_S0 = _belt_s0(FRONT_PATH, 0, P_F)
CAM_PHASE = _gear_phase(FRONT_PATH, 2, FRONT_S0, int(E.Z_CAM_GEAR))
REAR_S0 = _belt_s0(REAR_PATH, REAR_IDX["cam"], P_R)
PUMP_PHASE = _gear_phase(REAR_PATH, REAR_IDX["pump"], REAR_S0, int(E.Z_RCAM))
# prędkości kątowe rolek (od strony grzbietu – obrót przeciwny) względem prędkości wału
SPIN_TENS = -E.RP_CRANK / (E.TENS_R + BT)
SPIN_IDLER = -E.RP_CRANK / (E.IDLER_R + BT)
SPIN_RTENS = -0.5 * E.RP_RCAM / (E.RTENS_R + BT)


def _gear_face(z, pitch, x0, phase, holes=()):
    c, s = math.cos(phase), math.sin(phase)
    pts = [(c * y - s * w, s * y + c * w) for (y, w) in L.pulley_outline(z, pitch)]
    return L.poly_face(L.plane("YZ", (x0, 0, 0)), pts, holes)


def _r_root(rp):
    return rp - L.BELT["pld"] - 3.45


def _kidney(rm, a_deg, half_deg, w):
    pts = [(rm * math.cos(math.radians(a_deg + d)), rm * math.sin(math.radians(a_deg + d))) for d in (-half_deg, 0.0, half_deg)]
    return L.circle_hull([(p[0], p[1], w / 2) for p in pts])


def _arc_slot(c, r, w, a0_deg, a1_deg, n=16):
    """Wycięcie łukowe (środek c, promień r, szerokość w) od kąta a0 do a1 – wielokąt."""
    pts = []
    for k in range(n + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * k / n)
        pts.append((c[0] + (r + w / 2) * math.cos(a), c[1] + (r + w / 2) * math.sin(a)))
    a1 = math.radians(a1_deg)
    e1 = (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1))
    for k in range(1, 8):
        t = a1 + math.pi * k / 8
        pts.append((e1[0] + w / 2 * math.cos(t), e1[1] + w / 2 * math.sin(t)))
    for k in range(n + 1):
        a = math.radians(a1_deg - (a1_deg - a0_deg) * k / n)
        pts.append((c[0] + (r - w / 2) * math.cos(a), c[1] + (r - w / 2) * math.sin(a)))
    a0 = math.radians(a0_deg)
    e0 = (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))
    for k in range(1, 8):
        t = a0 + math.pi + math.pi * k / 8
        pts.append((e0[0] + w / 2 * math.cos(t), e0[1] + w / 2 * math.sin(t)))
    return L.poly(pts)


# ----------------------------------------------------------------------------------------------
# Przód: koło wału, koło pasowe z tłumikiem, śruba wału
# ----------------------------------------------------------------------------------------------
def crank_gear():
    """LHH100670 – koło zębate wału 22 z.: wieniec −287…−255, obrzeża boczne, piasty oporowe, rowek wpustu."""
    z, rp = int(E.Z_CRANK_GEAR), E.RP_CRANK
    fl = rp + 2.2
    teeth = L.extrude(_gear_face(z, P_F, FT0, 0.0, holes=[(0.0, 0.0, 17.5)]), Vec(FT1 - FT0, 0, 0))
    front = L.revolve([(17.5, GEAR_FRONT_X), (21.0, GEAR_FRONT_X), (22.0, GEAR_FRONT_X + 1.0), (22.0, FT0 - 1.2),
                       (fl - 0.4, FT0 - 1.2), (fl, FT0 - 0.8), (fl, FT0), (17.5, FT0)], axis="X")
    xs = E.CRANK_SHOULDER_X                     # piasta tylna ⌀45 = bieżnia wargi uszczelniacza WZX1915 (D)
    rear = L.revolve([(17.5, FT1), (fl, FT1), (fl, FT1 + 0.8), (fl - 0.4, FT1 + 1.2), (24.0, FT1 + 1.2),
                      (24.0, -251.0), (23.0, -250.0), (22.5, -250.0), (22.5, xs - 0.6), (22.1, xs - 0.2), (21.7, xs),
                      (17.5, xs)], axis="X")
    g = L.fuse(teeth, front, rear)
    cuts = [L.box(GEAR_FRONT_X - 1.0, -249.0, -2.55, 2.55, 15.0, 17.5 + 2.3),              # rowek wpustu (LEK100080L)
            L.yz_prism([(-1.2, fl + 0.1), (1.2, fl + 0.1), (0.0, fl - 2.2)], FT0 - 1.3, FT0 + 0.1),   # znak ustawienia
            L.revolve([(17.0, GEAR_FRONT_X - 0.1), (18.6, GEAR_FRONT_X - 0.1), (17.0, GEAR_FRONT_X + 1.5)], axis="X"),
            L.revolve([(17.0, E.CRANK_SHOULDER_X + 0.1), (18.6, E.CRANK_SHOULDER_X + 0.1), (17.0, E.CRANK_SHOULDER_X - 1.5)], axis="X")]
    return L.cut(g, *cuts)


def crank_damper():
    """LHG100740 – koło pasowe z tłumikiem: piasta z tarczą i pierścieniem wewnętrznym + pierścień bezwładnościowy
    z 6 rowkami klinowymi PK (podziałka 3,56 mm, 40°); guma – osobna bryła (crank_damper_rubber)."""
    xf = -340.0
    x0, x1 = E.DAMPER_X1 - E.DAMPER_W, E.DAMPER_X1
    R = v("damper_d") / 2.0
    hub = L.revolve([(16.0, xf + 1.0), (17.0, xf), (27.0, xf), (27.0, -326.0), (52.0, -326.0), (52.0, x0 + 2.0),
                     (57.0, x0 + 2.0), (57.0, x1 - 2.0), (52.0, x1 - 2.0), (52.0, -318.0), (30.0, -318.0),
                     (30.0, GEAR_FRONT_X), (17.75, GEAR_FRONT_X), (17.75, -292.5), (16.0, -292.5)], axis="X")
    prof = [(60.5, x0 + 1.0), (61.5, x0), (R - 1.0, x0), (R, x0 + 1.0)]
    w, h, pv = 1.75, 2.4, 3.56
    for k in range(6):
        xc = E.ACC_X + (k - 2.5) * pv
        prof += [(R, xc - w / 2), (R - h, xc), (R, xc + w / 2)]
    prof += [(R, x1 - 1.0), (R - 1.0, x1), (61.5, x1), (60.5, x1 - 1.0)]
    ring = L.revolve(prof, axis="X")
    ring = L.cut(ring, L.yz_prism([(-1.5, R + 0.1), (1.5, R + 0.1), (0.0, R - 2.5)], x1 - 4.0, x1 + 0.1))   # znak GMP – D
    cuts = [L.tapped_hole_tool(8.0, 1.25, 12.0, (xf, 22.0 * math.cos(math.radians(a)), 22.0 * math.sin(math.radians(a))), (1, 0, 0))
            for a in (0.0, 180.0)]                                                     # otwory ściągacza
    for k in range(4):                                                                 # odciążenia tarczy
        cuts.append(L.cyl("X", 14.0, 10.0, (-327.0, 40.0 * math.cos(math.radians(45 + 90 * k)), 40.0 * math.sin(math.radians(45 + 90 * k)))))
    return L.fuse(L.cut(hub, *cuts), ring)


def crank_damper_rubber():
    x0, x1 = E.DAMPER_X1 - E.DAMPER_W, E.DAMPER_X1
    return L.tube("X", 121.0, 114.0, (x1 - 1.0) - (x0 + 1.0), (x0 + 1.0, 0, 0))


CRANK_BOLT_FACE = -340.0                     # płaszczyzna oporowa śruby LFH100160L (czoło piasty tłumika)


# ----------------------------------------------------------------------------------------------
# Przód: koło wałka z tłumikiem (układ wałka)
# ----------------------------------------------------------------------------------------------
CAMGEAR_PLATE_X = (-296.0, GEAR_FRONT_X)     # tarcza czołowa koła wałka (kołki, śruba środkowa, śruby tłumika)


def cam_gear():
    """LHB101610 – koło zębate wałka 44 z.: wieniec, tarcza z 5 okienkami, piasta na czopie Ø25, tarcza czołowa
    z otworami kołków PA112180, śruby FS112406 i 3 gwintami M6 śrub tłumika."""
    z, rp = int(E.Z_CAM_GEAR), E.RP_CAM
    r_in = _r_root(rp) - 5.0
    rim = L.extrude(_gear_face(z, P_F, FT0, CAM_PHASE, holes=[(0.0, 0.0, r_in)]), Vec(FT1 - FT0, 0, 0))
    web = L.tube("X", 2 * r_in + 1.0, 64.0, 8.0, (-270.0, 0, 0))
    hub = L.revolve([(6.6, CAMGEAR_PLATE_X[0]), (32.0, CAMGEAR_PLATE_X[0]), (33.0, CAMGEAR_PLATE_X[0] + 1.0), (33.0, -257.0),
                     (12.6, -257.0), (12.6, GEAR_FRONT_X), (6.6, GEAR_FRONT_X)], axis="X")
    g = L.fuse(rim, web, hub)
    cuts = [L.yz_prism(_kidney(46.0, 90.0 + 72.0 * k, 17.0, 13.0), -271.0, -261.0) for k in range(5)]
    for (y, zz) in E.CAMGEAR_DAMPER_SCREWS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 14.0, (CAMGEAR_PLATE_X[0], y, zz), (1, 0, 0)))
    for (y, zz) in [(9.5, 0.0), (-9.5, 0.0)]:
        cuts.append(L.cyl("X", 5.1, 8.0, (CAMGEAR_PLATE_X[0] - 1.0, y, zz)))
    cuts.append(L.box(CAMGEAR_PLATE_X[0] - 0.1, CAMGEAR_PLATE_X[0] + 0.8, -0.8, 0.8, 26.0, 33.1))   # znak ustawienia
    return L.cut(g, *cuts)


def cam_gear_damper():
    """LHG100760L – tłumik koła wałka: piasta (blacha) z kołnierzem, pierścień bezwładnościowy (guma osobno)."""
    hub = L.revolve([(17.0, -300.0), (31.0, -300.0), (31.0, -309.0), (34.0, -309.0), (34.0, -296.0), (17.0, -296.0)], axis="X")
    ring = L.revolve([(37.0, -309.0), (38.0, -310.0), (47.0, -310.0), (48.0, -309.0), (48.0, -297.0), (47.0, -296.0),
                      (37.0, -296.0)], axis="X")
    cuts = [L.cyl("X", 6.6, 6.0, (-301.0, y, zz)) for (y, zz) in E.CAMGEAR_DAMPER_SCREWS]
    return L.fuse(L.cut(hub, *cuts), ring)


def cam_gear_damper_rubber():
    return L.tube("X", 74.0, 68.0, 11.0, (-308.0, 0, 0))


CAMGEAR_DAMPER_SCREW_FACE = -300.0
CAMGEAR_BOLT_FACE = CAMGEAR_PLATE_X[0]


# ----------------------------------------------------------------------------------------------
# Przód: pasek, napinacz, rolka prowadząca
# ----------------------------------------------------------------------------------------------
def front_belt():
    return L.toothed_belt(FRONT_PATH, int(E.FRONT_TEETH), E.BELT_W, E.BELT_X1, s0=FRONT_S0)


SPRING_R = 10.5                               # promień średni sprężyny skrętnej napinacza (wewn. 9,25 > tulejka 8)
CUP_RI, CUP_RO = 13.0, 15.0                   # miseczka: promień wewnętrzny / zewnętrzny ścianki


def _spring_leg_points():
    P = E.TENS_PIVOT
    rear = (P[0], P[1] + SPRING_R)            # noga tylna → otwór w wahaczu
    front = (P[0] + SPRING_R, P[1])           # noga przednia → otwór w dnie miseczki
    return rear, front


def tensioner_arm():
    """LHP100840 (część) – wahacz napinacza: blacha 6,5 mm z otworem osi, łukowym wycięciem śruby blokującej,
    otworem nogi sprężyny i czopem rolki (wciskanym, z łbem zakuwanym)."""
    P, C, K = E.TENS_PIVOT, TENS_C, E.TENS_LOCK
    a = math.degrees(math.atan2(K[1] - P[1], K[0] - P[0]))
    rk = math.dist(P, K)
    s1 = (P[0] + rk * math.cos(math.radians(a - 14)), P[1] + rk * math.sin(math.radians(a - 14)))
    s2 = (P[0] + rk * math.cos(math.radians(a + 14)), P[1] + rk * math.sin(math.radians(a + 14)))
    outline = L.circle_hull([(P[0], P[1], 15.0), (C[0], C[1], 13.0), (s1[0], s1[1], 10.0), (s2[0], s2[1], 10.0)])
    leg, _ = _spring_leg_points()
    holes = [(P[0], P[1], 8.1), _arc_slot(P, rk, 10.6, a - 12.0, a + 12.0), (leg[0], leg[1], 1.6)]
    arm = L.yz_prism(outline, ARM_X[0], ARM_X[1], holes=holes)
    arm = L.try_chamfer(arm, "|X", 0.6)
    stub = L.revolve([(0.0, -279.0), (10.5, -279.0), (11.0, -278.5), (11.0, -277.0), (8.5, -277.0), (8.5, -265.0),
                      (11.0, -265.0), (11.0, ARM_X[0] + 0.5), (0.0, ARM_X[0] + 0.5)], axis="X").translate(Vec(0, C[0], C[1]))
    return L.fuse(arm, stub)


def tensioner_sleeve():
    """Tulejka osi wahacza (w zestawie LHP100840): zaciskana śrubą FS110306 do nadlewu bloku."""
    P = E.TENS_PIVOT
    return L.tube("X", 16.0, 10.5, BOSS_X - CUP_X[0], (CUP_X[0], P[0], P[1]))


def tensioner_pulley():
    """Rolka napinacza (w zestawie LHP100840) z łożyskiem 17×40×12; układ lokalny – oś rolki."""
    outer = L.revolve([(17.6, -277.0), (21.0, -277.0), (21.0, -274.0), (27.0, -274.0), (27.0, -287.0), (29.5, -287.0),
                       (30.0, -286.5), (30.0, -255.5), (29.5, -255.0), (27.0, -255.0), (27.0, -268.0), (21.0, -268.0),
                       (21.0, -265.0), (17.6, -265.0)], axis="X")
    seals = [L.tube("X", 35.6, 22.6, 0.6, (-277.0, 0, 0)), L.tube("X", 35.6, 22.6, 0.6, (-265.6, 0, 0))]
    inner = L.tube("X", 22.0, 17.0, 12.0, (-277.0, 0, 0))
    return L.fuse(outer, *seals).fuse(inner)


def tensioner_cup():
    """LXQ100020L – miseczka sprężyny: dno z otworem tulejki i nogi sprężyny, ścianka, łapa pod śrubę blokującą."""
    P, K = E.TENS_PIVOT, E.TENS_LOCK
    _, leg = _spring_leg_points()
    cup = L.revolve([(8.3, CUP_X[0]), (CUP_RO, CUP_X[0]), (CUP_RO, CUP_X[1] - 2.0), (CUP_RI, CUP_X[1] - 2.0),
                     (CUP_RI, CUP_X[0] + 2.0), (8.3, CUP_X[0] + 2.0)], axis="X").translate(Vec(0, P[0], P[1]))
    tab = L.yz_prism(L.circle_hull([(P[0], P[1], CUP_RO), (K[0], K[1], 11.0)]), CUP_X[1] - 2.0, CUP_X[1],
                     holes=[(P[0], P[1], CUP_RI), (K[0], K[1], 5.4)])
    c = L.fuse(cup, tab)
    return L.cut(c, L.cyl("X", 3.2, 4.0, (CUP_X[0] - 1.0, leg[0], leg[1])))


def tensioner_spring():
    """LHR100330L – sprężyna skrętna (drut 2,5 mm, 2¼ zwoju, ⌀ śr. 21 mm) z nogami osiowymi – D."""
    P = E.TENS_PIVOT
    wire, turns, length = 2.5, 2.25, (CUP_X[1] - 2.0) - (CUP_X[0] + 2.0)
    pitch = (length - wire) / turns
    helix = cq.Wire.makeHelix(pitch=pitch, height=pitch * turns, radius=SPRING_R)
    coil = cq.Workplane("XZ").center(SPRING_R, 0.0).circle(wire / 2).sweep(cq.Workplane().add(helix), isFrenet=True).val()
    coil = coil.translate(Vec(0, 0, wire / 2))
    start = Vec(SPRING_R, 0.0, wire / 2)
    end = helix.positionAt(1.0) + Vec(0, 0, wire / 2)
    # noga przednia kończy się 0,3 mm przed zewnętrznym czołem dna miseczki (nie wystaje pod łeb śruby osi wahacza)
    z_front = (CUP_X[1] - 2.0) - (CUP_X[0] + 0.3)
    legs = [L.cyl("Z", 0.92 * wire, 3.0 + wire / 2, (start.x, start.y, -3.0)),
            L.cyl("Z", 0.92 * wire, z_front - (end.z - wire / 2), (end.x, end.y, end.z - wire / 2))]
    spr = L.fuse(coil, *legs)
    # lokalne +Z → −X silnika; początek → (CUP_X[1] − 2, P)
    return L.axis_to(spr, (-1, 0, 0)).translate(Vec(CUP_X[1] - 2.0, P[0], P[1]))


IDLER_SLEEVE_X = (BOSS_X, -278.0)


def idler():
    """LHV100160 – rolka prowadząca: wieniec ⌀56, tarcza, łożysko 10×30×9, tuleja wewnętrzna (dystans do nadlewu)."""
    outer = L.revolve([(13.2, -277.0), (15.0, -277.0), (16.0, -276.0), (16.0, -275.0), (25.0, -275.0), (25.0, -287.0),
                       (27.5, -287.0), (28.0, -286.5), (28.0, -255.5), (27.5, -255.0), (25.0, -255.0), (25.0, -269.0),
                       (16.0, -269.0), (16.0, -268.0), (13.2, -268.0)], axis="X")
    seals = [L.tube("X", 26.4, 15.2, 0.5, (-277.0, 0, 0)), L.tube("X", 26.4, 15.2, 0.5, (-268.5, 0, 0))]
    sleeve = L.revolve([(5.15, IDLER_SLEEVE_X[1]), (7.5, IDLER_SLEEVE_X[1]), (7.5, -268.0), (9.0, -268.0), (9.0, BOSS_X),
                        (5.15, BOSS_X)], axis="X")
    return L.fuse(outer, *seals).fuse(sleeve)


# ----------------------------------------------------------------------------------------------
# Osłony przednie (układ silnika)
# ----------------------------------------------------------------------------------------------
def _fc_outline(margin=0.0):
    return L.circle_hull(E.front_cover_circles(margin))


def _band(circles, w, x0, x1, zmin=-1e4, zmax=1e4, ymin=-1e4, ymax=1e4):
    """Pas wzdłuż brzegu otoczki (szerokość w do wewnątrz) w x ∈ [x0, x1], przycięty prostokątem (y, z)."""
    outer = L.yz_prism(L.circle_hull(circles), x0, x1)
    inner = L.yz_prism(L.circle_hull([(y, z, r - w) for (y, z, r) in circles]), x0 - 1, x1 + 1)
    band = L.cut(outer, inner)
    return band.intersect(L.box(x0 - 1, x1 + 1, max(ymin, -1e3), min(ymax, 1e3), max(zmin, -1e3), min(zmax, 1e3)))


def _lug(circles, p, x0, x1, ear_x0, ear_x1, r=6.0, hole=3.3):
    """Zaczep zewnętrzny osłony: tulejka r w x ∈ [x0, x1] + mostek (x ∈ [ear_x0, ear_x1]) do ścianki."""
    pts, nrm = L.hull_boundary(circles)
    i = int(np.argmin(np.linalg.norm(pts - np.array(p), axis=1)))
    q = pts[i] - 3.0 * nrm[i]
    seam = math.degrees(math.atan2(-nrm[i][0], nrm[i][1]))        # szew walca (domyślnie +Z) na zewnątrz osłony
    sleeve = L.cyl("X", 2 * r, x1 - x0, (x0, p[0], p[1])).rotate(Vec(0, p[0], p[1]), Vec(1, p[0], p[1]), seam)
    ear = L.yz_prism(L.circle_hull([(p[0], p[1], r), (q[0], q[1], 4.0)]), ear_x0, ear_x1)
    ear = L.cut(ear, L.yz_prism(L.circle_hull([(y, z, rr - CT) for (y, z, rr) in circles]), ear_x0 - 1.0, ear_x1 + 1.0))
    return L.fuse(sleeve, ear), L.cyl("X", 2 * hole, abs(x1 - x0) + abs(ear_x1 - ear_x0) + 30.0, (min(x0, ear_x0) - 10.0, p[0], p[1]))


def _tower(p, x_front, x_bottom, x_seat, od=18.0, id_=15.0):
    """Kominek śruby w osłonie: rura od ściany czołowej do dna (oparcie łba w x_bottom), dno do x_seat.
    Działa w obu kierunkach (osłona przednia: x rośnie ku silnikowi; tylna: maleje)."""
    def span(a, b):
        return min(a, b), abs(b - a)
    x0, ln = span(x_front, x_bottom)
    tube = L.tube("X", od, id_, ln, (x0, p[0], p[1]))
    x0, ln = span(x_bottom, x_seat)
    bottom = L.tube("X", od, 6.6, ln, (x0, p[0], p[1]))
    return L.fuse(tube, bottom), L.cyl("X", id_, 4.0, (x_front - 2.0, p[0], p[1]))


def inner_cover_upper():
    """LJR104570 – osłona wewnętrzna górna: płyta na nadlewach głowicy + kołnierz do czoła głowicy."""
    circ = E.front_cover_circles()
    plate = L.yz_prism(_fc_outline(), IC0, IC1).intersect(L.box(IC0 - 1, IC1 + 1, -200, 200, SPLIT, 600))
    skirt = _band(circ, 2.0, IC1, E.BLOCK_X0 - 2.0, zmin=SPLIT, zmax=INNER_SKIRT_ZMAX)
    holes = [L.cyl("X", 34.0, 10.0, (IC0 - 5, 0.0, E.CAM_Z)), L.cyl("X", 20.0, 10.0, (IC0 - 5, *E.FCOVER_INNER_PLUG))]
    holes += [L.cyl("X", 6.6, 10.0, (IC0 - 5, y, z)) for (y, z) in E.FCOVER_INNER_UPPER_SCREWS + E.FCOVER_UPPER_TOWERS]
    bead = L.tube("X", 92.0, 84.0, 1.0, (IC0 - 1.0, 0.0, E.CAM_Z))                    # przetłoczenie usztywniające
    return L.cut(L.fuse(plate, skirt, bead), *holes)


def inner_cover_lower():
    """LJR104590 – osłona wewnętrzna dolna: płyta nad pompą oleju (z ≥ 90) z otworami nadlewów napinacza i rolki."""
    circ = E.front_cover_circles()
    plate = L.yz_prism(_fc_outline(), IC0, IC1).intersect(L.box(IC0 - 1, IC1 + 1, -200, 200, 90.0, SPLIT - 3.0))
    skirt = _band(circ, 2.0, IC1, E.BLOCK_X0 - 2.0, zmin=100.0, zmax=SPLIT - 3.0)
    holes = [L.cyl("X", 28.0, 10.0, (IC0 - 5, *E.TENS_PIVOT)), L.cyl("X", 26.0, 10.0, (IC0 - 5, *E.TENS_LOCK)),
             L.cyl("X", 24.0, 10.0, (IC0 - 5, *E.IDLER_POS))]
    holes += [L.cyl("X", 6.6, 10.0, (IC0 - 5, y, z)) for (y, z) in E.FCOVER_INNER_LOWER_SCREWS + E.FCOVER_LOWER_TOWERS]
    return L.cut(L.fuse(plate, skirt), *holes)


def outer_cover_upper():
    """LJR104550L – osłona zewnętrzna górna: ściana czołowa przed tłumikiem koła wałka, ścianki boczne,
    stopień nad osłoną dolną, 3 zaczepy zewnętrzne i 1 kominek śruby."""
    circ = E.front_cover_circles()
    xf = E.FCOVER_UPPER_FRONT
    front = L.yz_prism(_fc_outline(), xf, xf + CT).intersect(L.box(xf - 1, xf + CT + 1, -200, 200, SPLIT, 600))
    skirt = _band(circ, CT, xf, E.FCOVER_SKIRT_X, zmin=SPLIT)
    step = L.yz_prism(_fc_outline(), xf + CT - 0.01, E.FCOVER_LOWER_FRONT).intersect(L.box(xf, E.FCOVER_LOWER_FRONT, -200, 200, SPLIT, SPLIT + CT))
    parts, cuts = [front, skirt, step], []
    for p in E.FCOVER_UPPER_LUGS:
        lug, hole = _lug(circ, p, E.FCOVER_LUG_FACE - 8.0, E.FCOVER_LUG_FACE, E.FCOVER_LUG_FACE - 8.0, E.FCOVER_LUG_FACE - 2.0)
        parts.append(lug)
        cuts.append(hole)
    for p in E.FCOVER_UPPER_TOWERS:
        tw, cut_front = _tower(p, xf + CT - 0.5, IC0 - 3.5, IC0)
        parts.append(tw)
        cuts += [cut_front, L.cyl("X", 6.6, 10.0, (IC0 - 6, p[0], p[1]))]
    ribs = [L.yz_prism(L.rect(0.0, E.CAM_Z + 20.0 * k, 120.0, 2.0), xf + CT - 0.01, xf + CT + 2.0).intersect(
        L.yz_prism(_fc_outline(-4.0), xf, xf + 10)) for k in (-2, 2)]
    return L.cut(L.fuse(*parts, *ribs), *cuts)


def outer_cover_lower():
    """ERR6147L – osłona zewnętrzna dolna: ściana czołowa (otwór piasty koła pasowego, otwór zaślepki dostępu do
    śruby blokującej napinacza), ścianki, 3 kominki śrub M6×30 i 3 zaczepy przy pompie oleju."""
    circ = E.front_cover_circles()
    xf = E.FCOVER_LOWER_FRONT
    front = L.yz_prism(_fc_outline(), xf, xf + CT).intersect(L.box(xf - 1, xf + CT + 1, -200, 200, -100, SPLIT))
    skirt = _band(circ, CT, xf, E.FCOVER_SKIRT_X, zmax=SPLIT)
    parts = [front, skirt]
    cuts = [L.cyl("X", 64.0, 10.0, (xf - 5, 0.0, 0.0)), L.cyl("X", 25.0, 10.0, (xf - 5, *E.FCOVER_OUTER_PLUG))]
    for p in E.FCOVER_LOWER_TOWERS:
        tw, cut_front = _tower(p, xf + CT - 0.5, IC0 - 3.5, IC0)
        parts.append(tw)
        cuts += [cut_front, L.cyl("X", 6.6, 10.0, (IC0 - 6, p[0], p[1]))]
    for p in E.FCOVER_LOWER_LUGS:
        lug, hole = _lug(circ, p, E.FCOVER_LUG_FACE - 8.0, E.FCOVER_LUG_FACE, E.FCOVER_LUG_FACE - 8.0, E.FCOVER_LUG_FACE - 2.0)
        parts.append(lug)
        cuts.append(hole)
    rim = L.cut(L.tube("X", 76.0, 64.0, 3.0, (xf - 3.0, 0.0, 0.0)), L.cyl("X", 64.0, 5.0, (xf - 4, 0, 0)))   # obrzeże otworu
    return L.cut(L.fuse(*parts, rim), *cuts)


# Uszczelki osłon: pasy gumowe 3 mm na krawędziach (nazwy stron: patrząc na osłonę od przodu silnika –
# prawa strona = −Y; ZAŁOŻENIE odczytu opisu katalogowego)
def _seal_outer(zmin, zmax, ymin=-1e4, ymax=1e4, deep_below=90.0):
    circ = E.front_cover_circles()
    x0 = E.FCOVER_SKIRT_X
    parts = []
    if zmax > deep_below:
        parts.append(_band(circ, 3.0, x0, IC0, zmin=max(zmin, deep_below), zmax=zmax, ymin=ymin, ymax=ymax))
    if zmin < deep_below:
        parts.append(_band(circ, 3.0, x0, E.BLOCK_X0 - 20.0, zmin=zmin, zmax=min(zmax, deep_below), ymin=ymin, ymax=ymax))
    return L.fuse(*parts)


FRONT_SEALS = {
    # klucz: (PN, opis, funkcja budująca)
    "seal_fcover_outer_upper": ("LJQ100490", "outer upper cover", lambda: _band(E.front_cover_circles(), 3.0, E.FCOVER_SKIRT_X, IC0, zmin=SPLIT)),
    "seal_fcover_outer_rh_upper": ("LJQ101000", "outer lower cover > RH upper", lambda: _seal_outer(90.0, SPLIT, ymax=0.0)),
    "seal_fcover_outer_rh_lower": ("LJQ101020", "outer lower cover > RH lower", lambda: _seal_outer(-100.0, 90.0, ymax=0.0)),
    "seal_fcover_outer_lh_top": ("LJQ101010", "outer lower cover > LH top", lambda: _seal_outer(190.0, SPLIT, ymin=0.0)),
    "seal_fcover_outer_lh_2nd_top": ("LJQ100430", "outer lower cover > LH 2nd from top", lambda: _seal_outer(120.0, 190.0, ymin=0.0)),
    "seal_fcover_outer_lh_2nd_bottom": ("LJQ100450", "outer lower cover > LH 2nd from bottom", lambda: _seal_outer(40.0, 120.0, ymin=0.0)),
    "seal_fcover_outer_lh_bottom": ("LJQ101020", "outer lower cover > LH bottom", lambda: _seal_outer(-100.0, 40.0, ymin=0.0)),
    "seal_fcover_inner_upper_upper": ("LJQ101080", "inner upper cover > upper",
                                      lambda: _band(E.front_cover_circles(), 2.0, E.BLOCK_X0 - 2.0, E.BLOCK_X0, zmin=300.0, zmax=INNER_SKIRT_ZMAX)),
    "seal_fcover_inner_upper_lower": ("LJQ101090", "inner upper cover > lower",
                                      lambda: _band(E.front_cover_circles(), 2.0, E.BLOCK_X0 - 2.0, E.BLOCK_X0, zmin=SPLIT, zmax=300.0)),
    "seal_fcover_inner_lower_upper": ("LJQ100630", "inner lower cover > upper",
                                      lambda: _band(E.front_cover_circles(), 2.0, E.BLOCK_X0 - 2.0, E.BLOCK_X0, zmin=170.0, zmax=SPLIT - 3.0)),
    "seal_fcover_inner_lower_lower": ("LJQ100470", "inner lower cover > lower",
                                      lambda: _band(E.front_cover_circles(), 2.0, E.BLOCK_X0 - 2.0, E.BLOCK_X0, zmin=100.0, zmax=170.0)),
}


def plug_inner_cover():
    """EYB10009L – zaślepka gumowa otworu w osłonie wewnętrznej (⌀20)."""
    y, z = E.FCOVER_INNER_PLUG
    return L.revolve([(0.0, IC0 - 2.0), (12.5, IC0 - 2.0), (12.5, IC0 - 0.5), (9.4, IC0), (9.4, IC1), (10.6, IC1 + 1.2),
                      (8.0, IC1 + 3.0), (0.0, IC1 + 3.0)], axis="X").translate(Vec(0, y, z))


def plug_outer_cover():
    """LGY100030L – zaślepka gumowa otworu dostępu w osłonie zewnętrznej dolnej (⌀25)."""
    y, z = E.FCOVER_OUTER_PLUG
    xf = E.FCOVER_LOWER_FRONT
    return L.revolve([(0.0, xf - 2.0), (15.5, xf - 2.0), (15.5, xf - 0.5), (12.0, xf), (12.0, xf + CT), (13.4, xf + CT + 1.2),
                      (10.0, xf + CT + 4.0), (0.0, xf + CT + 4.0)], axis="X").translate(Vec(0, y, z))


# ----------------------------------------------------------------------------------------------
# Tył: piasta, koła, pasek, napinacz, osłony
# ----------------------------------------------------------------------------------------------
RHUB_X = (226.0, 232.0, 240.0)               # piasta: początek, kołnierz od…do


def rear_cam_hub():
    """LHC100380 – piasta koła tylnego na czopie wałka (otwór z płaską zabierakową), kołnierz z 4 gwintami M8."""
    x0, xf, x1 = RHUB_X
    hub = L.revolve([(12.6, x0), (17.0, x0), (18.0, x0 + 1.0), (18.0, xf), (31.0, xf), (32.0, xf + 1.0), (32.0, x1),
                     (6.6, x1), (6.6, E.RBELT_X0 - 2.0), (12.6, E.RBELT_X0 - 2.0)], axis="X")
    flat = L.box(x0, E.RBELT_X0 - 2.0, -12.6, 12.6, 9.6, 12.7).intersect(L.cyl("X", 25.2, 20.0, (x0 - 1, 0, 0)))
    hub = L.fuse(hub, flat)
    cuts = [L.tapped_hole_tool(8.0, 1.25, x1 - xf + 1.0, (x1, y, z), (-1, 0, 0)) for (y, z) in E.RHUB_SCREWS]
    return L.cut(hub, *cuts)


RHUB_BOLT_FACE = RHUB_X[2]
RGEAR_WEB = (240.0, 248.0)


def rear_cam_gear():
    """LXX100010L – koło wałka napędu pompy 30 z.: wieniec, tarcza z 4 wycięciami łukowymi (regulacja kąta pompy)."""
    z, rp = int(E.Z_RCAM), E.RP_RCAM
    r_in = _r_root(rp) - 4.0
    rim = L.extrude(_gear_face(z, P_R, RT0, 0.0, holes=[(0.0, 0.0, r_in)]), Vec(RT1 - RT0, 0, 0))
    web = L.tube("X", 2 * r_in + 1.0, 32.0, RGEAR_WEB[1] - RGEAR_WEB[0], (RGEAR_WEB[0], 0, 0))
    g = L.fuse(rim, web)
    cuts = []
    for k in range(4):
        a = 45.0 + 90.0 * k
        cuts.append(L.yz_prism(_arc_slot((0.0, 0.0), 24.0, 8.8, a - 9.0, a + 9.0), RGEAR_WEB[0] - 1, RGEAR_WEB[1] + 1))
    cuts.append(L.box(RT1 - 0.8, RT1 + 0.1, -0.7, 0.7, r_in - 0.1, r_in + 3.0))
    return L.cut(g, *cuts)


PGEAR_WEB = (242.0, 248.0)


def pump_gear():
    """MVE100100 – koło pompy wtryskowej 30 z. (układ lokalny – oś pompy): wieniec, tarcza, piasta ze stożkiem."""
    z, rp = int(E.Z_RCAM), E.RP_RCAM
    r_in = _r_root(rp) - 4.0
    rim = L.extrude(_gear_face(z, P_R, RT0, PUMP_PHASE, holes=[(0.0, 0.0, r_in)]), Vec(RT1 - RT0, 0, 0))
    body = L.revolve([(10.0, 228.0), (22.0, 228.0), (23.0, 229.0), (23.0, PGEAR_WEB[0]), (r_in + 0.5, PGEAR_WEB[0]),
                      (r_in + 0.5, PGEAR_WEB[1]), (14.0, PGEAR_WEB[1]), (8.5, PGEAR_WEB[1])], axis="X")
    g = L.fuse(rim, body)
    cuts = [L.cyl("X", 9.0, 8.0, (PGEAR_WEB[0] - 1, 32.0 * math.cos(math.radians(a)), 32.0 * math.sin(math.radians(a))))
            for a in (30.0, 150.0, 270.0)]
    cuts.append(L.box(228.0 - 1, PGEAR_WEB[1] + 1, -1.6, 1.6, 7.5, 11.2))           # rowek wpustu czółenkowego
    return L.cut(g, *cuts)


def pump_shaft_nut():
    """Nakrętka M12×1,5 wału pompy z podkładką sprężystą (w zespole pompy ERR5634E) – D."""
    from fasteners import hex_nut
    nut = hex_nut(12.0, 1.5, m=8.0)
    washer = L.tube("Z", 21.0, 12.4, 2.5, (0, 0, -2.5))
    n = L.fuse(nut, washer)
    return L.axis_to(n, (1, 0, 0)).translate(Vec(PGEAR_WEB[1] + 2.5, 0, 0))


def rear_belt():
    return L.toothed_belt(REAR_PATH, int(E.REAR_TEETH), E.RBELT_W, E.RBELT_X0, s0=REAR_S0)


RTENS_HUB_X = (E.RTENS_BOSS_X, E.RTENS_BOSS_X + 8.0)    # 244 … 252: mimośród zaciskany śrubą SS110201E


def rear_tensioner_base():
    """LHP100550L (część) – mimośród z pierścieniem wewnętrznym łożyska (układ silnika)."""
    c, b = RTENS_C, E.RTENS_BOLT
    hub = L.cyl("X", 25.0, RTENS_HUB_X[1] - RTENS_HUB_X[0], (RTENS_HUB_X[0], c[0], c[1]))
    ring = L.tube("X", 30.0, 25.0, 7.0, (RTENS_HUB_X[0] + 0.5, c[0], c[1]))
    base = L.fuse(hub, ring)
    u = np.array([b[0] - c[0], b[1] - c[1]])
    u /= np.linalg.norm(u)
    perp = np.array([-u[1], u[0]])
    cuts = [L.cyl("X", 10.5, 20.0, (RTENS_HUB_X[0] - 5, b[0], b[1]))]
    for s in (-1, 1):                                    # otwory klucza czołowego (obrót mimośrodu)
        q = np.array(c) + s * 8.0 * perp
        cuts.append(L.hole_tool(4.0, 5.0, (RTENS_HUB_X[1], q[0], q[1]), (-1, 0, 0), point=False))
    return L.cut(base, *cuts)


def rear_tensioner_roller():
    """Rolka napinacza tylnego (w LHP100550L): pierścień zewnętrzny łożyska 25×37×7 z wieńcem ⌀52; oś lokalna."""
    x0, x1 = RTENS_HUB_X[0] + 0.5, RTENS_HUB_X[0] + 7.5
    return L.revolve([(16.0, x0), (18.5, x0), (18.5, x0 + 1.5), (22.0, x0 + 1.5), (22.0, RT0), (25.5, RT0), (26.0, RT0 + 0.5),
                      (26.0, RT1 - 0.5), (25.5, RT1), (22.0, RT1), (22.0, x1 - 1.5), (18.5, x1 - 1.5), (18.5, x1),
                      (16.0, x1)], axis="X")


def _rc_outline(margin=0.0):
    return L.circle_hull(E.rear_cover_circles(margin))


def rear_inner_cover():
    """LJJ100380L – tylna osłona wewnętrzna (płyta 2,5 mm) przykręcona 2 śrubami do tylnej ściany głowicy."""
    x0, x1 = E.RCOVER_INNER_X
    plate = L.yz_prism(_rc_outline(), x0, x1)
    holes = [L.cyl("X", 68.0, 10.0, (x0 - 5, 0.0, E.CAM_Z)), L.cyl("X", 60.0, 10.0, (x0 - 5, *E.PUMP_AXIS)),
             L.cyl("X", 30.0, 10.0, (x0 - 5, *E.RTENS_BOLT))]
    holes += [L.cyl("X", 6.6, 10.0, (x0 - 5, y, z)) for (y, z) in E.RCOVER_INNER_SCREWS + E.RCOVER_TOWERS]
    return L.cut(plate, *holes)


def rear_outer_cover():
    """LJR103770 – tylna osłona zewnętrzna: ściana tylna, ścianki boczne, 6 zaczepów."""
    circ = E.rear_cover_circles()
    xb = E.RCOVER_BACK_X
    back = L.yz_prism(_rc_outline(), xb, xb + CT)
    skirt = _band(circ, CT, E.RCOVER_SKIRT_X, xb + 0.01)
    parts, cuts = [back, skirt], []
    for p in E.RCOVER_LUGS:
        lug, hole = _lug(circ, p, E.RCOVER_LUG_FACE, E.RCOVER_LUG_FACE + 8.0, E.RCOVER_LUG_FACE + 2.0, E.RCOVER_LUG_FACE + 8.0)
        parts.append(lug)
        cuts.append(hole)
    x_in = E.RCOVER_INNER_X[1]
    for p in E.RCOVER_TOWERS:
        tw, _ = _tower(p, xb + 0.5, x_in + 3.5, x_in)
        parts.append(tw)
        cuts += [L.cyl("X", 15.0, CT + 4.0, (xb - 1.0, p[0], p[1])), L.cyl("X", 6.6, 10.0, (x_in - 2.0, p[0], p[1]))]
    ry = E.PUMP_SIDE * 80.0                                                  # żebro ściany tylnej – w stronę koła pompy
    ribs = [L.yz_prism(L.rect(ry, 274.0, 2.0, 120.0), xb - 2.0, xb + 0.01).rotate(Vec(0, ry, 274.0), Vec(1, ry, 274.0), E.PUMP_SIDE * 40.0)
            .intersect(L.yz_prism(_rc_outline(-4.0), xb - 4, xb + 1))]
    return L.cut(L.fuse(*parts, *ribs), *cuts)


def rear_cover_seal():
    """LJQ100690 – uszczelka osłony tylnej (pas 3 mm między ściankami osłony zewnętrznej a płytą wewnętrzną)."""
    return _band(E.rear_cover_circles(), 3.0, E.RCOVER_INNER_X[1], E.RCOVER_SKIRT_X)
