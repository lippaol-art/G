"""
Układ tłokowo-korbowy: tłok z komorą spalania (wtrysk bezpośredni), pierścienie, sworzeń, pierścienie osadcze,
korbowód dwuteowy z pokrywą, śruby i nakrętki korbowodu, tulejka główki, panewki stopy.

Układy lokalne (zgodne z rolami animacji przeglądarki):
  tłok      – początek w osi sworznia, denko w z = CH, oś sworznia = X;
  pierścień – dolna powierzchnia w z = 0 (instancja w dnie rowka);
  korbowód  – środek stopy w 0, środek główki w (0, 0, L); płaszczyzna podziału stopy z = 0.
"""
from __future__ import annotations

import math

import cadquery as cq

import cadlib as L
import engine_layout as E
from engine_layout import v

Vec = cq.Vector
CH = E.CH
R_SKIRT = (v("bore") - v("piston_clearance")) / 2.0      # 42,20 (B − D)
R_LAND = R_SKIRT - 0.20
R_TOP = R_SKIRT - 0.30
RW = v("ring_widths")
# rowki pierścieni: (z_dół, szerokość) – wysokość pierścieni z katalogu nieznana, układ D
GROOVES = [(CH - 11.0 - RW[0], RW[0]), (CH - 11.0 - RW[0] - 5.0 - RW[1], RW[1]), (CH - 11.0 - RW[0] - 5.0 - RW[1] - 4.0 - RW[2], RW[2])]
RING_RADIAL = 3.4
PIN_D, PIN_L = v("pin_d"), v("pin_l")
RBE = v("crankpin_d") / 2.0 + v("bearing_shell_t")        # gniazdo stopy korbowodu
ROD_W = v("rod_width")
SHELL_W = ROD_W - 3.0                  # szerokość panewki stopy korbowodu
TANG_X = (SHELL_W / 2 - 4.0, SHELL_W / 2 - 0.5)
ROD_BOLT_Y = RBE + 1.0 + v("rod_bolt_d") / 2.0
SHOULDER_Z = 22.0
CAP_Z = -22.0


def piston():
    z_bot = CH - v("piston_total_h")
    prof = [(0.0, z_bot), (R_SKIRT - 0.5, z_bot), (R_SKIRT, z_bot + 1.0), (R_SKIRT, GROOVES[2][0] - 3.0),
            (R_LAND, GROOVES[2][0] - 2.5)]
    for (z0, w) in GROOVES[::-1]:
        root = R_LAND - RING_RADIAL - 0.4
        prof += [(R_LAND, z0), (root, z0), (root, z0 + w), (R_LAND, z0 + w)]
    prof += [(R_TOP, GROOVES[0][0] + GROOVES[0][1] + 0.2), (R_TOP, CH - 0.8), (R_TOP - 0.8, CH), (0.0, CH)]
    body = L.revolve(prof)
    bowl = L.revolve([("L", (0.0, CH + 0.5), (19.6, CH + 0.5)), ("L", (19.6, CH + 0.5), (19.0, CH - 1.0)),
                      ("A", (19.0, CH - 1.0), (v("piston_bowl_d") / 2.0, CH - 6.5), (17.5, CH - v("piston_bowl_depth") + 1.0)),
                      ("A", (17.5, CH - v("piston_bowl_depth") + 1.0), (10.0, CH - v("piston_bowl_depth")), (4.0, CH - 10.0)),
                      ("L", (4.0, CH - 10.0), (0.0, CH - 6.0)), ("L", (0.0, CH - 6.0), (0.0, CH + 0.5))]).translate(Vec(*E.PISTON_BOWL_POS, 0.0))
    # wybrania zaworowe: oba pod średnicę grzybka dolotowego – w cylindrach 2 i 4 zawory są w odbiciu lustrzanym
    # (W-D-D-W-W-D-D-W), a ten sam tłok pasuje do każdego cylindra (D)
    pockets = [L.cyl("Z", v("inlet_valve_d") + 2.0, 3.0, (sx * E.VX, 0, CH - 1.2)) for sx in (-1.0, 1.0)]
    # wybranie w krawędzi komory pod końcówkę świecy żarowej (świeca wystaje poniżej płaszczyzny bloku – D)
    gx, gy, gz = E.GLOW_TIP(0.0)
    gz -= E.R + E.L                                       # w układzie tłoka w GMP
    gd = (0.0, E.INJ_SIDE * math.sin(E.GLOW_TILT), math.cos(E.GLOW_TILT))
    pockets.append(L.cyl_between((gx - 3 * gd[0], gy - 3 * gd[1], gz - 3 * gd[2]), (gx + 15 * gd[0], gy + 15 * gd[1], gz + 15 * gd[2]), 8.0))
    cavity = L.revolve([(0.0, z_bot - 1.0), (36.0, z_bot - 1.0), (36.0, 12.0), (30.0, 22.0), (0.0, 24.0)])
    body = L.cut(body, bowl, *pockets, cavity)
    bosses = []
    for s in (-1, 1):
        x0, x1 = (14.5, R_SKIRT) if s > 0 else (-R_SKIRT, -14.5)
        b = L.fuse(L.cyl("X", 44.0, x1 - x0, (x0, 0, 0)), L.box(x0, x1, -11.0, 11.0, 0.0, 23.0))
        bosses.append(b.intersect(L.cyl("Z", 2 * (R_SKIRT - 0.4), 60.0, (0, 0, -30.0))))
    body = L.fuse(body, *bosses)
    cuts = [L.cyl("X", PIN_D, 2 * R_SKIRT + 4, (-R_SKIRT - 2, 0, 0))]
    for (z0, w) in GROOVES:                               # rowki pierścieni po dodaniu piast (pełny obwód)
        cuts.append(L.tube("Z", 2 * R_LAND + 2.0, 2 * (R_LAND - RING_RADIAL - 0.4), w, (0, 0, z0)))
    for s in (-1, 1):
        xg = s * (PIN_L / 2 + 0.2)
        cuts.append(L.cyl("X", PIN_D + 1.3, 1.25, (xg if s > 0 else xg - 1.25, 0, 0)))   # rowek: drut wystaje 0,6 mm do otworu
        cuts.append(L.cyl("X", 36.0, 3.0, (s * (R_SKIRT - 1.0) if s > 0 else -R_SKIRT - 2.0, 0, 0)))
    for k in range(8):                                    # otwory spływu oleju w rowku pierścienia zgarniającego
        a = math.radians(22.5 + 45 * k)
        zc = GROOVES[2][0] + GROOVES[2][1] / 2
        cuts.append(L.cyl_between((30.0 * math.cos(a), 30.0 * math.sin(a), zc), (40.0 * math.cos(a), 40.0 * math.sin(a), zc), 2.5))
    return L.cut(body, *cuts)


def _ring_body(prof, gap=0.3):
    r_out = v("bore") / 2.0
    ang = 360.0 - math.degrees(gap / r_out)
    return L.revolve(prof, angle=ang).rotate(Vec(0, 0, 0), Vec(0, 0, 1), math.degrees(gap / r_out) / 2)


def piston_ring(k):
    """k = 1 – pierścień uszczelniający (prostokątny, fazka wewnętrzna), 2 – stożkowy z hakiem (Napier),
    3 – zgarniający szczelinowy. Średnica zewnętrzna = średnica cylindra (pierścień w cylindrze)."""
    ro = v("bore") / 2.0
    ri = ro - RING_RADIAL
    w = RW[k - 1]
    if k == 1:
        return _ring_body([(ri, 0.0), (ro, 0.0), (ro, w), (ri + 0.6, w), (ri, w - 0.6)])
    if k == 2:
        return _ring_body([(ri, 0.0), (ro - 0.7, 0.0), (ro - 0.7, 0.6), (ro - 0.02, 0.6), (ro, w), (ri, w)])
    body = _ring_body([(ri + 0.6, 0.0), (ro, 0.0), (ro, 0.9), (ro - 1.1, 0.9), (ro - 1.1, w - 0.9), (ro, w - 0.9), (ro, w),
                       (ri + 0.6, w), (ri + 0.6, 0.0)][:-1])
    slots = []
    for j in range(16):
        a = 360.0 * (j + 0.5) / 16
        slots.append(L.box(ri - 1, ro - 0.8, -2.0, 2.0, 1.0, w - 1.0).rotate(Vec(0, 0, 0), Vec(0, 0, 1), a))
    expander = L.revolve([(ri - 0.1, 0.9), (ri + 0.75, 0.9), (ri + 0.75, w - 0.9), (ri - 0.1, w - 0.9)], angle=350.0)
    return L.fuse(L.cut(body, *slots), expander)


def gudgeon_pin():
    r, ri, h = PIN_D / 2, 8.0, PIN_L / 2
    return L.revolve([(ri, -h), (r - 0.8, -h), (r, -h + 0.8), (r, h - 0.8), (r - 0.8, h), (ri, h), (ri - 0.5, h - 0.5),
                      (ri - 0.5, -h + 0.5)], axis="X")


def pin_circlip():
    """Pierścień osadczy drutowy (LFN10006L): drut ⌀1,2 na średnicy otworu sworznia (połowa przekroju w rowku, połowa
    wystaje i zatrzymuje sworzeń), przerwa z zagiętymi końcami – wymiary D."""
    rm, rw = PIN_D / 2.0, 0.6
    ring = L.revolve([("A", (rm - rw, 0.0), (rm, rw), (rm + rw, 0.0)), ("A", (rm + rw, 0.0), (rm, -rw), (rm - rw, 0.0))],
                     axis="X", angle=330.0)
    ring = ring.rotate(Vec(0, 0, 0), Vec(1, 0, 0), 105.0)
    hooks = []
    for a in (105.0, 75.0):
        p = (0.0, rm * math.cos(math.radians(a)), rm * math.sin(math.radians(a)))
        q = (0.0, (rm - 3.0) * math.cos(math.radians(a)), (rm - 3.0) * math.sin(math.radians(a)))
        hooks.append(L.cyl_between(p, q, 1.2))
    return L.fuse(ring, *hooks)


def conrod():
    Lr = E.L
    W2 = ROD_W / 2
    yb = ROD_BOLT_Y + 8.1
    shoulder = L.rpoly([(-yb, 0.0), (yb, 0.0), (yb, SHOULDER_Z - 3), (yb - 3, SHOULDER_Z), (-yb + 3, SHOULDER_Z),
                        (-yb, SHOULDER_Z - 3)], [0, 0, 2, 2, 2, 2])
    parts = [L.yz_prism(shoulder, -W2, W2),
             L.yz_prism(L.circle_hull([(0.0, 30.0, 17.0), (0.0, Lr - 25.0, 11.0)]), -W2, W2),
             L.yz_prism(L.circle_hull([(0.0, Lr - 25.0, 11.0), (0.0, Lr, 21.0)]), -W2, W2),
             L.yz_prism([("A", (RBE + 9.0, 0.0), (0.0, RBE + 9.0), (-RBE - 9.0, 0.0)), ("L", (-RBE - 9.0, 0.0), (RBE + 9.0, 0.0))], -W2, W2)]
    rod = L.fuse(*parts)
    cuts = []
    for x0, x1 in ((W2 - 8.0, W2 + 1), (-W2 - 1, -W2 + 8.0)):             # dwuteownik: kieszenie po obu stronach
        cuts.append(L.yz_prism(L.circle_hull([(0.0, 50.0, 10.0), (0.0, Lr - 32.0, 5.5)]), x0, x1))
    cuts.append(L.cyl("X", 2 * RBE, ROD_W + 2, (-W2 - 1, 0, 0)))
    cuts.append(L.cyl("X", PIN_D + 3.0, ROD_W + 2, (-W2 - 1, 0, Lr)))
    cuts.append(L.cyl("Z", 4.0, 12.0, (0, 0, Lr + 12.0)))                  # otwór smarowania główki
    for y in (-ROD_BOLT_Y, ROD_BOLT_Y):
        cuts.append(L.cyl("Z", v("rod_bolt_d") + 0.2, SHOULDER_Z + 6, (0, y, -1.0)))
        cuts.append(L.hole_tool(17.0, 0.6, (0, y, SHOULDER_Z), (0, 0, -1), point=False))
    cuts.append(L.box(-W2 - 1, W2 + 1, -RBE - 30, RBE + 30, -50.0, 0.0))
    cuts.append(L.box(TANG_X[0] - 0.3, TANG_X[1] + 0.3, -RBE - 1.6, -RBE + 0.2, 0.0, 3.4))   # wycięcie pod nosek panewki
    rod = L.try_chamfer(L.cut(rod, *cuts), "|X", 0.6)
    return L.cut(rod, *[L.cyl("Z", 17.0, 16.0, (0, y, SHOULDER_Z - 0.6)) for y in (-ROD_BOLT_Y, ROD_BOLT_Y)])      # miejsce na łeb przy pierścieniu stopy


def conrod_cap():
    W2 = ROD_W / 2
    yb = ROD_BOLT_Y + 8.1
    body = L.yz_prism(L.rpoly([(-yb, 0.0), (yb, 0.0), (yb, CAP_Z + 6), (yb - 7, CAP_Z), (-yb + 7, CAP_Z), (-yb, CAP_Z + 6)],
                              [0, 0, 3, 4, 4, 3]), -W2, W2)
    lower = L.yz_prism([("A", (-RBE - 8.0, 0.0), (0.0, -RBE - 8.0), (RBE + 8.0, 0.0)), ("L", (RBE + 8.0, 0.0), (-RBE - 8.0, 0.0))], -W2, W2)
    pad = L.yz_prism(L.rect(0.0, -RBE - 10.0, 20.0, 12.0, 3.0), -W2 + 2.0, W2 - 2.0)          # nadlew wyważający
    cap = L.fuse(body, lower, pad)
    cuts = [L.cyl("X", 2 * RBE, ROD_W + 2, (-W2 - 1, 0, 0))]
    for y in (-ROD_BOLT_Y, ROD_BOLT_Y):
        cuts.append(L.cyl("Z", v("rod_bolt_d") + 0.2, -CAP_Z + 4, (0, y, CAP_Z - 2.0)))
        cuts.append(L.hole_tool(18.0, 0.6, (0, y, CAP_Z), (0, 0, 1), point=False))
        cuts.append(L.cyl("Z", 19.0, 16.0, (0, y, CAP_Z - 16.0)))         # odciążenie łuku pokrywy pod nakrętką (⌀17,2)
    cuts.append(L.box(-W2 - 1, W2 + 1, -RBE - 30, RBE + 30, 0.0, 40.0))
    cuts.append(L.box(TANG_X[0] - 0.3, TANG_X[1] + 0.3, RBE - 0.2, RBE + 1.6, -3.4, 0.0))     # nosek panewki dolnej
    return L.try_chamfer(L.cut(cap, *cuts), "|X", 0.6)


def small_end_bush():
    ro, ri, h = (PIN_D + 3.0) / 2, PIN_D / 2, ROD_W / 2
    bush = L.revolve([(ri, -h), (ro - 0.4, -h), (ro, -h + 0.4), (ro, h - 0.4), (ro - 0.4, h), (ri, h)], axis="X")
    return L.cut(bush, L.cyl("Z", 4.0, 6.0, (0, 0, ri - 1.0)))


def bigend_shell():
    """Półpanewka stopy korbowodu (górna w korbowodzie; dolna = ta sama bryła obrócona o 180° wokół X, w pokrywie).
    Średnica wewnętrzna = czop + 0,04 (luz olejowy, D)."""
    w = SHELL_W
    sh = L.half_tube_x(v("crankpin_d") / 2 + 0.02, RBE, -w / 2, w / 2, upper=True)
    tang = L.box(TANG_X[0], TANG_X[1], -RBE - 1.2, -RBE + 0.5, 0.0, 3.0)
    return L.fuse(sh, tang)


def rod_bolt():
    """Śruba korbowodu (ERR6954L): łeb walcowy ze ścięciem (blokada obrotu), część pasowana, gwint M9×1 – wymiary D.
    Układ lokalny jak w fasteners: powierzchnia oporowa łba z = 0, trzpień w −Z."""
    d, P = v("rod_bolt_d"), 1.0
    length = SHOULDER_Z - CAP_Z + 12.0
    head = L.cut(L.revolve([(0, 0), (8.0, 0), (8.0, 5.2), (7.2, 6.0), (0, 6.0)]), L.box(-9, 9, 5.6, 9, -1, 7))
    fit = L.revolve([(0, 0.1), (d / 2 + 0.05, 0.1), (d / 2 + 0.05, -12.0), (d / 2 - 0.2, -13.0), (0, -13.0)])
    neck = L.cyl("Z", d - 1.4, length - 14.0 - 13.0, (0, 0, -(length - 14.0)))
    thread = L.thread_solid(d, P, 16.0, z0=-length)
    return L.fuse(head, fit, neck, thread)


def rod_nut():
    """Nakrętka korbowodu (CAM6263L): M9×1, sześciokąt 14, wys. 9 z kołnierzem – wymiary D. Powierzchnia oporowa z = 0, bryła w +Z."""
    import fasteners as F
    d, P = v("rod_bolt_d"), 1.0
    body = L.fuse(L.revolve([(0, 0), (8.6, 0), (8.6, 1.0), (7.0, 1.6), (0, 1.6)]),
                  L.prism(L.plane("XY"), L.poly(L.hex_outline(14.0)), 8.0, z0=1.0).intersect(
                      L.revolve([(0, 1.0), (8.3, 1.0), (8.3, 8.0), (6.7, 9.0), (0, 9.0)])))
    return F._internal_thread_cut(body, d, P, 9.0)
