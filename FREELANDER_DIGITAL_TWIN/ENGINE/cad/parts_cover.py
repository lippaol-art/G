"""
Góra silnika: pokrywa wałka LDR102190L z uszczelką LVP100400, korek wlewu LQC100270L z pierścieniem LWY100020L
i osłona silnika ERR5558.

Podstawa kształtu:
  * uszczelka LVP100400 – pomiar z 2 zdjęć sprzedawców (otwory, krawędzie, wycięcia na wtryskiwacze) – C,
  * pokrywa, korek, pierścień, osłona – rysunek katalogu JLR LB0008a (układ i proporcje – C),
  * osłona – zdjęcie komory silnika właściciela: rekonstrukcja z jednego ujęcia (skala z rozstawu śrub; ±15…20 mm) – D.
Wymiary niewymienione wyżej – założenia (D). Bryły w układzie silnika, korek i pierścień – lokalnie (oś Z).
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E

Vec = cq.Vector

# ----------------------------------------------------------------------------------------------
# Uszczelka i pokrywa wałka
# ----------------------------------------------------------------------------------------------
ZG = E.HEAD_TOP                               # spód uszczelki = góra nośnika wałka
ZC = ZG + E.CC_GASKET_T                       # spód pokrywy
RIM_TOP = E.CC_BOLT_SEAT                      # góra kołnierza i uch pokrywy (oparcie łbów M6)
TOP_FRONT, TOP_LOW, TOP_BOX = 438.0, 430.0, 462.0   # góra części przedniej, niskiej i komory odpowietrzenia – D (LB0008a)
WALL = 3.0
BREATHER_X = (37.0, 137.0)                    # komora odpowietrzenia: zakres x i y (LB0008a: przednia część pokrywy) – D
BREATHER_Y = (-44.0, 9.0)
BREATHER_PORT = (70.0, 46.0, 445.0)           # koniec króćca węża ERR6161: z tylnej ściany komory ku tyłowi (LB0008a – C; położenie D)
BREATHER_OD, BREATHER_BEAD, BREATHER_ID = 20.0, 22.5, 15.0
NECK_OD, NECK_BORE, NECK_TOP = 41.0, 34.0, 445.0     # szyjka wlewu – D (LB0008a: ⌀ ok. 40, wysokość ok. 5–7 mm)
NECK_BOTTOM = 424.0
BAYONET_Z = (NECK_TOP - 13.4, NECK_TOP - 9.6)        # rowek zamka bagnetowego korka


def _outline(grow, z0, z1, recess):
    """Płyta w obrysie uszczelki (z uchami śrub i wycięciami na wtryskiwacze); grow – powiększenie obrysu."""
    x0, x1, y0, y1 = E.CAMCOVER_EDGE
    body = L.xy_prism(L.rect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 + 2 * grow, y1 - y0 + 2 * grow, 7.0), z0, z1)
    ears = []
    r = E.CAMCOVER_EAR_R + grow
    for (x, y) in E.CAMCOVER_BOLTS:
        yi = y0 + 5.0 if y < 0 else y1 - 5.0
        ears.append(L.xy_prism(L.circle_hull([(x, y, r), (max(x - 5.0, x0 + r + 1.0), yi, r - 1.0), (min(x + 5.0, x1 - r + 1.0), yi, r - 1.0)]), z0, z1))
    body = L.fuse(body, *ears)
    cuts = [L.cyl("Z", 2 * recess, z1 - z0 + 2.0, (xc + E.INJ_DX, E.CC_RECESS_Y, z0 - 1.0)) for xc in E.XC]
    return L.cut(body, *cuts)


def cam_cover_gasket():
    """LVP100400 – płaska uszczelka płytowa (zamknięta; zdjęcia): otwór wlewu, 12 przelotów ⌀15,2, 12 otworów śrub."""
    z0, z1 = ZG - 1.0, ZC + 1.0
    h = z1 - z0
    cuts = [L.cyl("Z", 7.2, h, (x, y, z0)) for (x, y) in E.CAMCOVER_BOLTS]
    cuts += [L.cyl("Z", 15.2, h, (x, y, z0)) for (x, y) in E.CC_GASKET_HOLES]
    cuts.append(L.cyl("Z", E.CC_FILLER_D, h, (*E.CC_FILLER, z0)))
    return L.cut(_outline(0.0, ZG, ZC, E.CC_RECESS_R), *cuts)


def _cover_volumes(o):
    """Bryły komór pokrywy: o = 0 – powierzchnia zewnętrzna, o = grubość ścianki – wnętrze (otwarte od dołu)."""
    x0, x1, _y0, _y1 = E.CAMCOVER_EDGE
    zb = RIM_TOP - 2.0 if o == 0.0 else ZC - 1.0
    ax0, bx1 = x0 + 4.5 + o, x1 - 4.5 - o
    # część przednia: ukośna krawędź tylna biegnie wzdłuż kanału dolotowego i odnogi EGR (LB0008a)
    d = o * 1.35
    front = L.rpoly([(ax0, -44.0 + o), (-72.0 - d, -44.0 + o), (-139.0 - d * 0.75, 43.0 - o), (ax0, 43.0 - o)], [10.0 - o, 8.0, 8.0, 10.0 - o])
    low = L.rect((-160.0 + bx1) / 2, 0.0, bx1 + 160.0, 2 * (42.0 - o), 9.0 - o)
    bx0, bx2 = BREATHER_X
    by0, by1 = BREATHER_Y
    box = L.rpoly([(bx0 + o, by0 + o + 14.0), (bx0 + 14.0 + 0.41 * o, by0 + o), (bx2 - o, by0 + o), (bx2 - o, by1 - o), (bx0 + o, by1 - o)],
                  [8.0, 8.0, 9.0 - o, 9.0 - o, 9.0 - o])             # przedni lewy narożnik ścięty (LB0008a)
    out = []
    for prof, zt, r in ((front, TOP_FRONT, 6.0), (low, TOP_LOW, 5.0), (box, TOP_BOX, 7.0)):
        out.append(L.try_fillet(L.xy_prism(prof, zb, zt - o), ">Z", max(r - o, 1.5)))
    return out


def cam_cover():
    """LDR102190L – pokrywa wałka: niski kołnierz z 12 uchami, część przednia z szyjką wlewu, ukośny uskok wzdłuż kanału
    dolotowego, wysoka komora odpowietrzenia w przedniej części, z króćcem węża ERR6161 skierowanym do tyłu (układ – LB0008a)."""
    fx, fy = E.CC_FILLER
    body = L.fuse(_outline(0.0, ZC, RIM_TOP, E.CC_RECESS_R + 0.4), *_cover_volumes(0.0))
    body = L.cut(body, *_cover_volumes(WALL))
    px, py, pz = BREATHER_PORT
    by1 = BREATHER_Y[1]
    neck = L.revolve([(0.0, NECK_BOTTOM), (22.5, NECK_BOTTOM), (22.5, TOP_FRONT + 1.0), (NECK_OD / 2 + 0.5, TOP_FRONT + 1.6),
                      (NECK_OD / 2 - 1.0, NECK_TOP - 3.0), (NECK_OD / 2 - 1.0, NECK_TOP - 2.6), (NECK_OD / 2, NECK_TOP - 2.0),
                      (NECK_OD / 2, NECK_TOP - 0.6), (NECK_OD / 2 - 0.6, NECK_TOP), (0.0, NECK_TOP)]).translate(Vec(fx, fy, 0.0))
    ln = py - by1 + 1.5                                               # długość króćca (od czoła do ściany komory)
    port = L.revolve([(0.0, 0.0), (BREATHER_OD / 2 - 0.6, 0.0), (BREATHER_OD / 2, 0.8), (BREATHER_BEAD / 2, 2.2), (BREATHER_BEAD / 2, 3.6),
                      (BREATHER_OD / 2, 5.5), (BREATHER_OD / 2, ln), (0.0, ln)], axis="Y").mirror("XZ").translate(Vec(px, py, pz))
    base = L.cyl("Y", 26.0, 4.0, (px, by1 - 1.5, pz))
    ribs = [L.box(x - 1.5, x + 1.5, BREATHER_Y[0] + 5.0, by1 - 5.0, TOP_BOX - 6.0, TOP_BOX - WALL + 0.5) for x in (70.0, 104.0)]
    body = L.fuse(body, neck, port, base, *ribs)
    cuts = [L.cyl("Z", NECK_BORE, NECK_TOP - NECK_BOTTOM + 2.0, (fx, fy, NECK_BOTTOM - 1.0)),
            L.cyl("Z", 38.4, BAYONET_Z[1] - BAYONET_Z[0], (fx, fy, BAYONET_Z[0])),               # rowek zamka bagnetowego
            L.cyl("Y", BREATHER_ID, ln + 4.0, (px, by1 - 5.0, pz))]
    for y0, y1 in ((fy + 12.0, fy + 19.0), (fy - 19.0, fy - 12.0)):                              # wejścia zaczepów korka
        cuts.append(L.box(fx - 4.6, fx + 4.6, y0, y1, BAYONET_Z[0], NECK_TOP + 1.0))
    for (x, y) in E.CAMCOVER_BOLTS:
        cuts.append(L.cyl("Z", 6.8, RIM_TOP - ZC + 2.0, (x, y, ZC - 1.0)))
        cuts.append(L.cyl("Z", 17.0, 40.0, (x, y, RIM_TOP)))                                     # miejsce na łeb i klucz przy ścianie
    return L.drop_slivers(L.cut(body, *cuts))


# ----------------------------------------------------------------------------------------------
# Korek wlewu oleju i pierścień (układ lokalny: oś Z, z = 0 na czole szyjki wlewu)
# ----------------------------------------------------------------------------------------------
GROMMET_H = TOP_FRONT - NECK_TOP + 14.0       # górna powierzchnia pierścienia względem czoła szyjki (+7)


def _lobed(r_lobe, r_c, r_mid, z0, z1):
    """Obrys o 6 płatach: okręgi r_lobe na promieniu r_c i krążek środkowy."""
    parts = [L.cyl("Z", 2 * r_lobe, z1 - z0, (r_c * math.cos(math.radians(a)), r_c * math.sin(math.radians(a)), z0)) for a in range(0, 360, 60)]
    return L.fuse(L.cyl("Z", 2 * r_mid, z1 - z0, (0, 0, z0)), *parts)


def oil_filler_cap():
    """LQC100270L – żółty korek o 6 płatach z wgłębieniem na środku (LB0008a, zdjęcie L-Series w Wikimedia Commons),
    trzpień z oringiem LUD100040L i 2 zaczepami bagnetu – wymiary D."""
    z0 = GROMMET_H + 0.2
    knob = L.try_fillet(_lobed(8.5, 20.5, 23.5, z0, z0 + 17.0), ">Z", 2.0)
    knob = L.cut(knob, L.revolve([(0.0, z0 + 11.0), (15.0, z0 + 11.0), (17.0, z0 + 18.0), (0.0, z0 + 18.0)]))
    spigot = L.revolve([(12.0, -15.0), (15.4, -15.0), (15.4, -4.6), (14.4, -4.6), (14.4, -1.6), (16.6, -1.6), (16.6, z0 + 0.5), (12.0, z0 + 0.5)])
    seal = L.revolve([(14.4, -4.5), (16.4, -4.5), (17.0, -3.6), (17.0, -2.6), (16.4, -1.7), (14.4, -1.7)])   # oring w stanie ściśniętym
    lugs = [L.box(14.0, 18.4, -4.0, 4.0, -13.0, -10.0).rotate(Vec(0, 0, 0), Vec(0, 0, 1), a) for a in (0, 180)]
    return L.fuse(knob, spigot, seal, *lugs)


def filler_grommet():
    """LWY100020L – gumowy pierścień wokół szyjki wlewu, pod korkiem (⌀72/⌀41 × 14 – odczyt LB0008a: C/D)."""
    z0 = TOP_FRONT - NECK_TOP + 0.3
    ri = NECK_OD / 2 + 0.9
    return L.revolve([("L", (ri, z0 + 2.0), (ri + 1.5, z0)), ("L", (ri + 1.5, z0), (30.0, z0)), ("A", (30.0, z0), (36.0, z0 + 6.5), (30.0, GROMMET_H)),
                      ("L", (30.0, GROMMET_H), (ri + 1.0, GROMMET_H)), ("L", (ri + 1.0, GROMMET_H), (ri, GROMMET_H - 1.0)),
                      ("L", (ri, GROMMET_H - 1.0), (ri, z0 + 2.0))])


# ----------------------------------------------------------------------------------------------
# Osłona silnika ERR5558
# ----------------------------------------------------------------------------------------------
CV_X = (-244.5, 232.0)                        # długość 476 mm: zdjęcie 485–495 mm (skala ±5 %), LB0008a ok. 495 mm – D
CV_Y = (-240.0, 136.0)                        # głębokość ok. 361 mm (LB0008a) / 360–380 mm (zdjęcie) – C/D
CV_T = 3.2                                    # grubość ścianki – D
CV_Z = 500.0                                  # powierzchnia górna – D
CV_BAND = (-65.0, 33.0)                       # wyższy pas środkowy nad kanałem dolotowym (zdjęcie: x −65…+33)
CV_BAND_H = 8.0
CV_STEP = 8.0                                 # szerokość skośnego przejścia pas – boki
CV_SCREWS_REAR = [(-105.0, 112.0), (105.0, 112.0)]   # rozstaw 210 mm: słupki kolektora LKB106700L i zdjęcie – C/D
CV_SCREW_FRONT = (9.0, -124.0)                # wkręt w uchu kanału LKB106420L (oba zdjęcia zgodne) – C/D
CV_POST_Z = 484.0                             # czoła słupków kolektora (oparcie osłony) – D
CV_EAR_Z = 478.0                              # czoło ucha kanału dolotowego – D
CV_ARCH = (-18.0, -217.0, 51.0)               # wycięcie na przewód dolotowy: środek łuku (x, y) i promień; szerokość = pas środkowy (zdjęcie) – D
CV_POCKET_Z = 424.0                           # dno kieszeni z otworem na uchwyt bagnetu – D
CV_POCKET_HOLE = (-128.0, -169.0, 50.0)       # otwór ⌀50 (zdjęcie)
CV_GROOVES_Y = [20.0 - 11.4 * k for k in range(7)]   # 7 rowków (zdjęcie: y od ok. +18 do −49)
CV_FLAT_Y = -20.0                             # od tylnej krawędzi do tego y góra osłony jest płaszczyzną; dalej splajn styczny – D
# przekroje powierzchni zewnętrznej (y, z): boki i pas środkowy; prawa część zwisa niżej (LB0008a)
_SIDE = [(-55.0, 500.0), (-95.0, 492.5), (-130.0, 477.0), (-160.0, 457.0), (-190.0, 431.0), (-212.0, 407.0)]
_BAND = [(-60.0, 508.0), (-100.0, 502.0), (-130.0, 492.0), (-160.0, 476.0), (-190.0, 450.0), (-212.0, 420.0)]
_TAIL_L = [(-226.0, 388.0), (-232.0, 360.0), (-234.0, 320.0)]
_TAIL_R = [(-227.0, 384.0), (-237.0, 355.0), (-240.0, 320.0)]
_TAIL_B = [(-229.0, 385.0), (-239.0, 355.0), (-242.0, 320.0)]       # pas pozostaje o 1,5–2 mm wyżej niż boki


def _curve(pts, off):
    """Punkty krzywej odsunięte do wnętrza o 'off' (normalna wyznaczona z gęstego splajnu)."""
    from scipy.interpolate import CubicSpline

    p = np.array(pts, float)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    cs = CubicSpline(s, p, bc_type=((1, np.array([-1.0, 0.0])), (2, np.zeros(2))))     # początek styczny do płaskiej góry
    q, d = cs(s), cs(s, 1)
    n = np.stack([-d[:, 1], d[:, 0]], axis=1)            # krzywa biegnie ku −y: normalna w stronę +y/−z = do wnętrza
    n /= np.linalg.norm(n, axis=1)[:, None]
    n *= np.where((n[:, 1] <= 0) | (np.abs(n[:, 1]) < 1e-9), 1.0, -1.0)[:, None]
    return q + n * off


def _section(x, kind, off):
    """Zamknięty przekrój (płaszczyzna YZ w x) obszaru pod powierzchnią osłony; off – odsunięcie do wnętrza."""
    zt = CV_Z + (CV_BAND_H if kind == "B" else 0.0)
    yr = CV_Y[1]
    pts = [(CV_FLAT_Y, zt)] + (_BAND if kind == "B" else _SIDE) + {"L": _TAIL_L, "B": _TAIL_B, "R": _TAIL_R}[kind]
    c = _curve(pts, off)
    r = 9.0 - min(off, 6.0)
    y0, z1 = yr - off, zt - off
    zb = 300.0

    def V(y, z):
        return Vec(x, float(y), float(z))

    pr = [V(c[0][0], z1)] + [V(*q) for q in c[1:]]
    a = r * math.sin(math.radians(45.0))
    edges = [cq.Edge.makeLine(V(y0, zb), V(y0, z1 - r)),
             cq.Edge.makeThreePointArc(V(y0, z1 - r), V(y0 - r + a, z1 - r + a), V(y0 - r, z1)),
             cq.Edge.makeLine(V(y0 - r, z1), pr[0]),
             cq.Edge.makeSpline(pr, tangents=[Vec(0, -1, 0), pr[-1] - pr[-2]]),
             cq.Edge.makeLine(pr[-1], V(c[-1][0], zb)),
             cq.Edge.makeLine(V(c[-1][0], zb), V(y0, zb))]
    return cq.Wire.assembleEdges(edges)


def _cover_body(off):
    """Obszar pod powierzchnią osłony (off = 0) lub wnętrze (off = grubość ścianki): odcinki proste i skośne przejścia."""
    x0, x1 = CV_X[0] + off, CV_X[1] - off
    b0, b1 = CV_BAND
    t = min(off, 1.0) * 0.6                                   # wewnętrzne przejścia przesunięte, by ścianka uskoku miała grubość
    st = [(x0, "L", off + 8.0), (x0 + 2.4, "L", off + 3.4), (x0 + 8.0, "L", off), (b0 - CV_STEP + 2 * t, "L", off), (b0 + 2 * t, "B", off),
          (b1 - 2 * t, "B", off), (b1 + CV_STEP - 2 * t, "R", off), (x1 - 8.0, "R", off), (x1 - 2.4, "R", off + 3.4), (x1, "R", off + 8.0)]
    wires = [_section(*s_) for s_ in st]
    parts = [cq.Solid.makeLoft([a, b], True) for a, b in zip(wires[:-1], wires[1:])]
    return L.fuse(*parts)


def _under(z_curve, x0, x1):
    """Obszar poniżej łamanej (y, z) – obcięcie dolnych krawędzi osłony."""
    pts = [(z_curve[0][0] + 30.0, z_curve[0][1])] + list(z_curve) + [(z_curve[-1][0] - 30.0, z_curve[-1][1])]
    return L.yz_prism(pts + [(pts[-1][0], 250.0), (pts[0][0], 250.0)], x0, x1)


def cover_z(x, y):
    """Wysokość powierzchni zewnętrznej osłony w (x, y) – bez skosów przejść."""
    from scipy.interpolate import CubicSpline

    band = CV_BAND[0] <= x <= CV_BAND[1]
    zt = CV_Z + (CV_BAND_H if band else 0.0)
    if y >= CV_FLAT_Y:
        return zt
    p = np.array([(CV_FLAT_Y, zt)] + (_BAND + _TAIL_B if band else _SIDE + (_TAIL_L if x < CV_BAND[0] else _TAIL_R)), float)
    return float(CubicSpline(-p[:, 0], p[:, 1], bc_type=((1, 0.0), (2, 0.0)))(-y))


def _text(txt, size, depth, at, normal=(0.0, 0.0, 1.0)):
    """Napis wypukły (pismo proste bezszeryfowe) wyśrodkowany w punkcie 'at' na płaszczyźnie o danej normalnej; góra liter: +Y."""
    n = Vec(*normal).normalized()
    pl = cq.Plane(origin=Vec(*at), xDir=Vec(1, 0, 0), normal=n)
    return cq.Workplane(pl).text(txt, size, depth, kind="bold", font="DejaVu Sans", halign="center", valign="center", combine=False).vals()


def engine_cover():
    """ERR5558 – osłona silnika: płaska góra przechodząca łukiem w przedni spadek, wyższy pas środkowy, płytkie pole z
    prostokątnym panelem i 7 rowkami, napis DIRECT INJECTION, owalny znak, kieszeń z otworem na bagnet, wycięcie na przewód
    dolotowy, 3 zagłębienia wkrętów (zdjęcie właściciela, LB0008a)."""
    outer, inner = _cover_body(0.0), _cover_body(CV_T)
    y0, y1 = CV_Y
    # narożniki pionowe w rzucie z góry
    plan = L.xy_prism(L.rect(sum(CV_X) / 2, (y0 + y1) / 2 - 10.0, CV_X[1] - CV_X[0], y1 - y0 + 20.0, 20.0), 260.0, 540.0)
    plan_in = L.xy_prism(L.rect(sum(CV_X) / 2, (y0 + y1) / 2 - 10.0, CV_X[1] - CV_X[0] - 2 * CV_T, y1 - y0 + 20.0 - 2 * CV_T, 17.0), 260.0, 540.0)
    outer, inner = outer.intersect(plan), inner.intersect(plan_in)
    body = L.cut(outer, inner)
    adds, cuts = [], []
    # gniazda wkrętów: dno na słupkach kolektora / uchu kanału dolotowego
    for (x, y), zs, dr in [(p, CV_POST_Z, 28.0) for p in CV_SCREWS_REAR] + [(CV_SCREW_FRONT, CV_EAR_Z, 32.0)]:
        adds.append(L.cyl("Z", dr + 2 * CV_T, cover_z(x, y) + 12.0 - zs, (x, y, zs)))
        cuts += [L.cyl("Z", dr, 60.0, (x, y, zs + CV_T)), L.cyl("Z", 7.0, 20.0, (x, y, zs - 5.0))]
    # kieszeń bagnetu na przednim spadku
    pk = [(-164.0, -140.0), (-164.0, -186.0), (-148.0, -204.0), (-108.0, -204.0), (-92.0, -186.0), (-92.0, -140.0)]
    adds.append(L.xy_prism(L.rpoly([(x + (CV_T if x > -128 else -CV_T), y + (CV_T if y > -170 else -CV_T * 0.7)) for (x, y) in pk],
                                   [11, 13, 15, 15, 13, 11]), CV_POCKET_Z - CV_T, 490.0))
    cuts.append(L.xy_prism(L.rpoly(pk, [8, 10, 12, 12, 10, 8]), CV_POCKET_Z, 520.0))
    hx, hy, hd = CV_POCKET_HOLE
    cuts.append(L.cyl("Z", hd, 60.0, (hx, hy, CV_POCKET_Z - 30.0)))
    adds = [a.intersect(outer) for a in adds]
    body = L.fuse(body, *adds)
    # wycięcie na przewód dolotowy (łuk w rzucie z góry)
    ax, ay, ar = CV_ARCH
    cuts.append(L.fuse(L.cyl("Z", 2 * ar, 300.0, (ax, ay, 280.0)), L.box(ax - ar, ax + ar, -300.0, ay, 280.0, 580.0)))
    # obrys dolny: lewy koniec schodkowy (LB0008a), prawy – ponad osłoną paska pompy, tył – ponad komorą kolektora
    xm = ax
    cuts.append(_under([(140.0, 462.0), (88.0, 460.0), (40.0, 431.0), (36.0, 416.0), (-190.0, 399.0), (-250.0, 394.0)], CV_X[0] - 10.0, xm))
    cuts.append(_under([(140.0, 462.0), (-30.0, 444.0), (-98.0, 356.0), (-160.0, 334.0), (-250.0, 326.0)], xm, CV_X[1] + 10.0))
    cuts.append(L.box(CV_BAND[0] + 4.0, CV_BAND[1] - 4.0, y1 - 12.0, y1 + 10.0, 400.0, CV_Z + CV_BAND_H - 7.0))   # tył pasa otwarty (kolektor)
    cuts.append(L.box(CV_BAND[1] - 6.0, 95.0, y1 - 12.0, y1 + 10.0, 400.0, 489.0))   # tył obok pasa: czerpnia kolektora i przewód odpowietrzenia – D
    # płytkie pola z panelem i rowki
    f = 1.1
    b0, b1 = CV_BAND[0] - CV_STEP, CV_BAND[1] + CV_STEP
    cuts.append(L.xy_prism(L.rpoly([(-232.0, -54.0), (b0 - 2.0, -54.0), (b0 - 2.0, 104.0), (-232.0, 104.0)], [14, 3, 3, 14]), CV_Z - f, CV_Z + 5.0))
    cuts.append(L.xy_prism(L.rpoly([(b1 + 2.0, -54.0), (206.0, -54.0), (206.0, 90.0), (b1 + 2.0, 90.0)], [3, 14, 14, 3]), CV_Z - f, CV_Z + 5.0))
    cuts.append(L.xy_prism(L.rect(-138.5, 29.5, 113.0, 129.0, 6.0), CV_Z - 2 * f, CV_Z + 5.0))
    gw, gd = 3.6, 1.0
    for k, y in enumerate(CV_GROOVES_Y):
        zside, zband = CV_Z - f - gd, CV_Z + CV_BAND_H - gd - 0.6
        spans = [(b1 - 1.0, 190.0)] if k not in (2, 3, 4) else [(b1 - 1.0, 50.0), (148.0, 190.0)]
        left = (-228.0, b0 + 1.0) if k == 6 else None
        for (xa, xb) in spans + ([left] if left else [(-228.0, -203.0)]):
            cuts.append(L.box(xa, xb, y - gw / 2, y + gw / 2, zside, CV_Z + 3.0))
        cuts.append(L.box(b0 - 4.0 if k == 6 else CV_BAND[0] - 1.0, CV_BAND[1] + 1.0, y - gw / 2, y + gw / 2, zband, CV_Z + CV_BAND_H + 3.0)
                    if k != 6 else L.box(CV_BAND[0] - 1.0, CV_BAND[1] + 1.0, y - gw / 2, y + gw / 2, zband, CV_Z + CV_BAND_H + 3.0))
    body = L.cut(body, *cuts)
    # napisy i owalny znak na pasie (położenie i wielkość ze zdjęcia)
    marks = []
    zf = CV_Z - f - 0.2
    marks += _text("DIRECT", 11.0, 1.1, (99.0, CV_GROOVES_Y[2] - 2.0, zf))
    marks += _text("INJECTION", 11.0, 1.1, (99.0, CV_GROOVES_Y[4] + 2.0, zf))
    bx, by = -15.0, -81.0
    zb = cover_z(bx, by)
    sl = math.atan((cover_z(bx, by + 15.0) - cover_z(bx, by - 15.0)) / 30.0)
    nrm = (0.0, -math.sin(sl), math.cos(sl))
    pl = cq.Plane(origin=Vec(bx, by, zb), xDir=Vec(1, 0, 0), normal=Vec(*nrm))
    oval = cq.Workplane(pl).workplane(offset=-1.8).ellipse(38.5, 20.0).extrude(3.2).cut(cq.Workplane(pl).workplane(offset=0.4).ellipse(36.0, 17.5).extrude(3.0))
    marks += oval.vals()

    def on_badge(v, h):
        return (bx, by + v * math.cos(sl) - h * math.sin(sl), zb + v * math.sin(sl) + h * math.cos(sl))

    marks += _text("LAND", 11.0, 1.2, on_badge(6.4, 0.2), nrm) + _text("ROVER", 11.0, 1.2, on_badge(-6.4, 0.2), nrm)
    return L.drop_slivers(L.fuse(body, *marks), 20.0)
