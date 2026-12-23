"""Kolektor wydechowy ERR6154, tulejki LKS100150L (silnik L-Series, Freelander I).

Kształt odczytany z rysunku katalogowego JLR Classic EABYHC1A (rzut izometryczny, silnik narysowany „do góry nogami”): zarys rur
i kołnierzy przeliczony na milimetry skalą z rozstawu skrajnych okien (326 mm – uszczelka LKJ100790). Układ i proporcje – C,
wymiary bezwzględne – D (±2–3 mm w płaszczyźnie kołnierzy, ±10 mm w głębokości).
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E

Vec = cq.Vector
XM_Y0 = E.MANIFOLD_Y + E.MANIFOLD_GASKET_T     # przylga (strona głowicy)
XM_T = E.MANIFOLD_SEAT_T                                    # grubość kołnierzy: rysunek 13–14,5 mm; M8×30 daje wtedy 14,5 mm gwintu w głowicy
LOG = (206.0, 239.9)                           # oś rury zbiorczej (y, z): dwie odnogi dają y ≈ 205–207
PIPE_OD, PIPE_ID = 39.0, 31.0
MID_W = 82.0                                   # szerokość wspólnej odnogi cylindrów 2 i 3
PORT_CX = {1: -163.0, 2: -23.0, 3: 23.0, 4: 163.0}
PZ = E.PORT_Z["EX"]
WIN = (29.0, 25.0, 5.0)                        # okno kołnierza (szer., wys., promień)
TURBO_C = (249.0, 206.0)                       # oś wylotu do turbosprężarki (x, y)
TURBO_Z = (297.0, 311.0)                       # kołnierz turbosprężarki: spód i przylga (przylga do góry)
TURBO_HOLES = [(34.0, -21.5), (-35.0, -21.5), (6.5, 25.5)]     # względem osi
TURBO_HOLE_D = 10.5
BEND_T = 42.0
RUN_BEND = (126.0, 60.0)                       # odnogi: miejsce załamania (y) i promień
TURBO_OUT = [(-46.0, -4.5), (-46.0, -34.5), (46.8, -34.5), (47.2, -4.8), (34.2, -4.8), (12.5, 34.8), (-6.0, 34.8), (-29.0, -4.5)]
TURBO_OUT_R = [1.5, 10.0, 12.0, 1.5, 2.0, 8.0, 8.0, 6.0]
EGR_X = 0.0                                    # króciec EGR w połowie długości, pod kątem 45° do tyłu i w górę
EGR_E = (41.0, 50.0)                           # kołnierz EGR: tył i przylga od osi rury
EGR_S = -10.0                                  # oś króćca przesunięta od osi rury ku tyłowi i w dół (s – ku głowicy i w górę)
EGR_HOLES = [(7.2, -27.0), (-7.2, 27.0)]       # (x, s) względem osi króćca; rozstaw 56 (uszczelka na rysunku LL0053B, ±8)
EGR_NECK = (19.2, 28.0, 26.0)                  # szyjka stożkowa: promień przy rurze, promień przy kołnierzu (łuk na rysunku), ⌀ kanału
EGR_LUG = (15.7, 8.6)                          # ucho kołnierza EGR: pół szerokości i odległość otworu od końca
SHELF = (121.0, 162.2, 81.0, 132.5, 247.5, 252.2)   # półka przy skrajnym kołnierzu (|x|, y, z); krawędź wewnętrzna na rysunku 117,8 – odsunięta od śrub dolotu
BAR_Y = (112.0, 125.0)                         # listwy łączące kołnierze
_END = [(7.0, 315.3), (-5.8, 315.3), (-6.3, 306.7), (-20.8, 291.1), (-20.8, 250.0), (14.8, 249.6), (24.2, 242.8), (45.6, 242.8),
        (46.0, 267.2), (26.2, 268.9), (21.4, 276.0), (19.8, 284.6), (9.6, 293.0), (7.5, 299.0)]          # (od osi okna na zewnątrz, z)
_END_R = [3.0, 3.0, 1.5, 3.0, 2.5, 4.0, 4.0, 3.0, 3.0, 4.0, 3.0, 4.0, 3.0, 2.0]
_MID = [(0.0, 293.3), (13.0, 293.3), (19.5, 297.2), (24.3, 303.8), (25.5, 315.5), (30.3, 315.5), (31.7, 307.5), (46.0, 290.6), (46.0, 244.0), (40.0, 244.0), (33.8, 250.0)]
_MID_R = [0.0, 7.0, 7.0, 3.0, 2.2, 2.2, 1.5, 3.0, 2.0, 3.0, 5.0]
_BAR = [(152.0, 262.0), (102.2, 261.7), (89.0, 247.2), (81.7, 242.8), (75.6, 246.0), (75.6, 254.5), (63.5, 262.5), (15.0, 262.5), (15.0, 250.5),
        (29.4, 247.8), (40.6, 241.1), (58.3, 241.1), (69.0, 236.8), (80.6, 230.6), (92.0, 233.0), (118.3, 248.0), (152.0, 249.5)]
_BAR_R = [0.0, 5.0, 3.0, 6.0, 3.0, 3.0, 4.0, 0.0, 0.0, 6.0, 6.0, 6.0, 8.0, 8.0, 6.0, 6.0, 0.0]


def _tube(points, radii, od, id_=None):
    """Rura gięta z osobnym promieniem na każdym narożu."""
    pts = [np.array(p, float) for p in points]
    edges, cur = [], pts[0]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        ua, ub = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(float(np.clip(ua @ ub, -1.0, 1.0)))
        t = radii[i - 1] / math.tan(ang / 2)
        p1, p2, bis = p + ua * t, p + ub * t, (ua + ub) / np.linalg.norm(ua + ub)
        c = p + bis * (radii[i - 1] / math.sin(ang / 2))
        if np.linalg.norm(p1 - cur) > 1e-6:
            edges.append(cq.Edge.makeLine(Vec(*cur), Vec(*p1)))
        edges.append(cq.Edge.makeThreePointArc(Vec(*p1), Vec(*(c - bis * radii[i - 1])), Vec(*p2)))
        cur = p2
    edges.append(cq.Edge.makeLine(Vec(*cur), Vec(*pts[-1])))
    path = cq.Wire.assembleEdges(edges)
    t0 = Vec(*(pts[1] - pts[0])).normalized()
    f = cq.Face.makeFromWires(cq.Wire.makeCircle(od / 2, Vec(*pts[0]), t0), [cq.Wire.makeCircle(id_ / 2, Vec(*pts[0]), t0)] if id_ else [])
    s = cq.Solid.sweep(f, path, isFrenet=False, transitionMode="round")
    return s if isinstance(s, cq.Shape) else s.val()


def _runner_path(x):
    return [(x, XM_Y0 + XM_T - 1.0, PZ), (x, RUN_BEND[0], PZ), (x, LOG[0], LOG[1])]


def _log_path(z_end):
    ya = XM_Y0 + XM_T - 1.0
    return [(PORT_CX[1], ya, PZ), (PORT_CX[1], RUN_BEND[0], PZ), (PORT_CX[1], LOG[0], LOG[1]), (TURBO_C[0], LOG[0], LOG[1]), (TURBO_C[0], LOG[0], z_end)]


def _xz(pts, y):
    return L.wire(L.plane("XZ", (0.0, y, 0.0)), pts)


def _mid_branch(w, h, y0, z_drop=0.0):
    """Wspólna odnoga cylindrów 2 i 3: przekrój wydłużony (w × h) prowadzony tą samą linią co odnogi skrajne."""
    r = h / 2 - 0.05
    pl = cq.Plane(origin=Vec(0.0, y0, PZ), xDir=Vec(1, 0, 0), normal=Vec(0, 1, 0))
    prof = L.wire(pl, L.rect(0.0, 0.0, w, h, r))
    pts = [np.array(p) for p in _runner_path(0.0)]
    pts[0] = np.array([0.0, y0, PZ])
    a, p, b = pts
    ua, ub = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
    ang = math.acos(float(ua @ ub)); R = RUN_BEND[1]; t = R / math.tan(ang / 2)
    p1, p2, bis = p + ua * t, p + ub * t, (ua + ub) / np.linalg.norm(ua + ub)
    c = p + bis * (R / math.sin(ang / 2))
    path = cq.Wire.assembleEdges([cq.Edge.makeLine(Vec(*a), Vec(*p1)), cq.Edge.makeThreePointArc(Vec(*p1), Vec(*(c - bis * R)), Vec(*p2)),
                                  cq.Edge.makeLine(Vec(*p2), Vec(*b))])
    s = cq.Solid.sweep(prof, [], path, isFrenet=False)
    return s if isinstance(s, cq.Shape) else s.val()


def _end_outline(sign):
    x0 = 163.0 * sign
    return L.rpoly([(x0 + sign * u, z) for (u, z) in _END], _END_R)


def _mid_outline():
    right, rr = _MID[1:], _MID_R[1:]
    pts = right + [(-x, z) for (x, z) in reversed(right)]
    return L.rpoly(pts, rr + rr[::-1])


def flange_clearance(gap, y0, y1):
    """Zarysy trzech kołnierzy powiększone o gap (graniastosłupy y0…y1) – wycięcie w kolektorze dolotowym."""
    out = []
    for o in (_end_outline(-1.0), _mid_outline(), _end_outline(1.0)):
        w = _xz(o, y0)
        big = max(w.offset2D(gap, "arc") + w.offset2D(-gap, "arc"), key=lambda q: q.BoundingBox().xlen)
        out.append(cq.Solid.extrudeLinear(cq.Face.makeFromWires(big), Vec(0.0, y1 - y0, 0.0)))
    return out


def _skirt(xs, r, f, outline):
    """Zaokrąglenie odlewnicze (promień f) między odnogą a kołnierzem: pierścień wokół przekroju o środkach xs, przycięty do zarysu kołnierza."""
    y = XM_Y0 + XM_T
    m = (r + f * (1 - math.sqrt(0.5)), y + f * (1 - math.sqrt(0.5)))
    prof = [("L", (r - 2.0, y - 0.5), (r + f, y - 0.5)), ("L", (r + f, y - 0.5), (r + f, y)), ("A", (r + f, y), m, (r, y + f)),
            ("L", (r, y + f), (r - 2.0, y + f)), ("L", (r - 2.0, y + f), (r - 2.0, y - 0.5))]
    adds = [L.revolve(prof, axis="Y", origin=(x, 0.0, PZ)) for x in xs]
    if len(xs) == 2:
        for q in (-1.0, 1.0):
            seg = [(g[0], *[(p[1], PZ + q * p[0]) for p in g[1:]]) for g in prof]
            adds.append(L.yz_prism(seg, xs[0], xs[1]))
    lim = L.xz_prism(outline, y - 1.0, y + f + 1.0)
    return [a.intersect(lim) for a in adds]


def _bar(sign):
    return L.xz_prism(L.rpoly([(sign * x, z) for (x, z) in _BAR], _BAR_R), *BAR_Y)


def turbo_flange_outline():
    cx, cy = TURBO_C
    return L.rpoly([(cx + x, cy + y) for (x, y) in TURBO_OUT], TURBO_OUT_R)


def egr_frame():
    """(środek na osi rury, kierunek na zewnątrz n, kierunek s w płaszczyźnie kołnierza) króćca EGR."""
    q = math.sqrt(0.5)
    w = np.array([0.0, -q, q])
    return np.array([EGR_X, *LOG]) + w * EGR_S, np.array([0.0, q, q]), w


def egr_point(x, s, e):
    c, n, w = egr_frame()
    return c + np.array([x, 0.0, 0.0]) + w * s + n * e


def _egr_parts():
    """Króciec EGR: szyjka stożkowa z rury zbiorczej, tarcza i dwa ucha ze śrubami M8."""
    c, n, w = egr_frame()
    e0, e1 = EGR_E
    pl = cq.Plane(origin=Vec(*(c + n * e0)), xDir=Vec(1, 0, 0), normal=Vec(*n))
    k = 1.0 if np.array(pl.yDir.toTuple()) @ w > 0 else -1.0                                  # druga oś płaszczyzny: +s albo −s
    hw, he = EGR_LUG
    out = []
    for (hx, hs) in EGR_HOLES:
        q = math.copysign(1.0, hs)
        pts = [(hx - hw, k * (hs + q * he)), (hx + hw, k * (hs + q * he)), (hx + hw, 0.0), (hx - hw, 0.0)]
        out.append(cq.Solid.extrudeLinear(cq.Face.makeFromWires(L.wire(pl, L.rpoly(pts, [6.0, 6.0, 0.0, 0.0]))), Vec(*n) * (e1 - e0)))
    r0, r1, _ = EGR_NECK
    q = c - w * EGR_S                                                                         # punkt na osi rury zbiorczej
    m = q - w * 2.8
    out.append(L.cyl_between(tuple(m + n * (e0 - 0.5)), tuple(m + n * e1), 2 * r1))
    a = cq.Wire.makeCircle(r0, Vec(*(q + n * 7.0)), Vec(*n))
    b = cq.Wire.makeCircle(r1, Vec(*(m + n * (e0 - 0.5))), Vec(*n))
    return out + [cq.Solid.makeLoft([a, b], True)]


def _rib():
    """Żebro w płaszczyźnie rury zbiorczej między rurą a kołnierzem turbosprężarki."""
    return L.xz_prism(L.poly([(165.0, 245.0), (165.0, LOG[1] + PIPE_OD / 2 - 0.5), (209.8, TURBO_Z[0] + 0.5), (238.0, TURBO_Z[0] + 0.5), (238.0, 245.0)]),
                      LOG[0] - 5.0, LOG[0] + 5.0)


def _outer():
    """Zarys zewnętrzny odlewu (bez kanałów i otworów)."""
    ye = XM_Y0 + XM_T
    r1 = RUN_BEND[1]
    adds = [_tube(_log_path(TURBO_Z[0] + 2.0), [r1, 36.0, BEND_T], PIPE_OD), _mid_branch(MID_W, PIPE_OD, ye - 1.0)]
    for x, r2 in ((PORT_CX[4], 28.0), (MID_W / 2 - PIPE_OD / 2, 24.0)):                      # odnogi wchodzą łukiem w stronę turbosprężarki
        adds.append(_tube(_runner_path(x) + [(x + 40.0, *LOG)], [r1, r2], PIPE_OD - 0.3))
    for s in (-1, 1):
        adds += [L.xz_prism(_end_outline(s), XM_Y0, ye), _bar(s), *_skirt([163.0 * s], PIPE_OD / 2 - 0.1, 5.0, _end_outline(s)),
                 L.box(*sorted((s * SHELF[0], s * SHELF[1])), *SHELF[2:])]
    adds += [L.xz_prism(_mid_outline(), XM_Y0, ye), *_skirt([-(MID_W - PIPE_OD) / 2, (MID_W - PIPE_OD) / 2], PIPE_OD / 2 - 0.1, 5.0, _mid_outline()), _rib(), L.xy_prism(turbo_flange_outline(), *TURBO_Z)]
    f = 4.0                                                                                   # zaokrąglenie rura – kołnierz turbosprężarki
    r = PIPE_OD / 2
    m = (r + f * (1 - math.sqrt(0.5)), TURBO_Z[0] - f * (1 - math.sqrt(0.5)))
    adds.append(L.revolve([("L", (r - 1.0, TURBO_Z[0] - f), (r, TURBO_Z[0] - f)), ("A", (r, TURBO_Z[0] - f), m, (r + f, TURBO_Z[0])),
                           ("L", (r + f, TURBO_Z[0]), (r + f, TURBO_Z[0] + 0.5)), ("L", (r + f, TURBO_Z[0] + 0.5), (r - 1.0, TURBO_Z[0] + 0.5)),
                           ("L", (r - 1.0, TURBO_Z[0] + 0.5), (r - 1.0, TURBO_Z[0] - f))], axis="Z", origin=(*TURBO_C, 0.0)))
    adds += _egr_parts()
    return L.fuse(*adds)


def _cavity():
    """Kanały spalin (lista narzędzi do wycięcia): okno kołnierza przechodzi płynnie w przekrój okrągły odnogi."""
    ya = XM_Y0 + XM_T + 10.0
    r1 = RUN_BEND[1]
    c, n, w = egr_frame()
    cuts = [_tube([(PORT_CX[1], ya - 0.1, PZ)] + _log_path(TURBO_Z[1] + 5.0)[1:], [r1, 36.0, BEND_T], PIPE_ID), _mid_branch(MID_W - 8.0, PIPE_ID, ya - 1.0)]
    for x, r2 in ((PORT_CX[4], 28.0), (MID_W / 2 - PIPE_OD / 2, 24.0)):
        cuts.append(_tube([(x, ya - 0.1, PZ)] + _runner_path(x)[1:] + [(x + 38.0, *LOG)], [r1, r2], PIPE_ID - 0.3))
    for cyl, x in PORT_CX.items():
        xe = x if cyl in (1, 4) else math.copysign((MID_W - PIPE_OD) / 2, x)
        a = _xz(L.rect(x, PZ, *WIN), XM_Y0 - 1.0)
        b = _xz(L.rect(xe, PZ, PIPE_ID, PIPE_ID, PIPE_ID / 2 - 0.05), ya)
        cuts.append(cq.Solid.makeLoft([a, b], True))
    q = c - w * EGR_S                                                                         # kanał EGR: od osi rury do środka kołnierza
    d = (c + n * EGR_E[1]) - q
    cuts.append(L.cyl_between(tuple(q), tuple(q + d * 1.05), EGR_NECK[2]))
    return cuts


def exhaust_manifold():
    """ERR6154 – kolektor wydechowy: 3 kołnierze (1/2/1), rura zbiorcza z tyłu, kołnierz turbosprężarki przy skrzyni biegów
    (przylga do góry), króciec EGR, dwie listwy łączące kołnierze i dwie półki przy skrajnych kołnierzach (EABYHC1A)."""
    ye = XM_Y0 + XM_T
    cuts = _cavity()
    _, n, _ = egr_frame()
    for (x, z) in E.EXH_STUDS:
        cuts.append(L.cyl("Y", 10.0, 60.0, (x, XM_Y0 - 1.0, z)))
        cuts.append(L.cyl("Y", 20.0, 14.0, (x, ye, z)))
    for (x, z) in E.EXH_SCREWS:
        cuts.append(L.cyl("Y", 10.0, 60.0, (x, XM_Y0 - 1.0, z)))
        cuts.append(L.cyl("Y", 20.0, 40.0, (x, ye, z)))
    for (x, z) in E.INL_SCREWS:
        cuts.append(L.cyl("Y", 10.0, 40.0, (x, BAR_Y[0] - 5.0, z)))
    for (dx, dy) in TURBO_HOLES:
        cuts.append(L.cyl("Z", TURBO_HOLE_D, 40.0, (TURBO_C[0] + dx, TURBO_C[1] + dy, TURBO_Z[0] - 10.0)))
    for (x, q) in EGR_HOLES:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 14.0, tuple(egr_point(x, q, EGR_E[1])), tuple(-n)))
    return L.drop_slivers(L.cut(_outer(), *cuts))


SPACER = (18.0, 8.6, 10.0)                     # LKS100150L: średnica zewnętrzna, otwór, długość – D


def manifold_spacer():
    """LKS100150L – tulejka pod nakrętkę szpilki; dociska jednocześnie ucho kolektora dolotowego i kołnierz wydechowego."""
    od, d, h = SPACER
    c = 0.5
    return L.revolve([(d / 2, 0.0), (od / 2 - c, 0.0), (od / 2, c), (od / 2, h - c), (od / 2 - c, h), (d / 2, h)])


def manifold_fix_frames():
    """(x, z) czterech szpilek TE108101L i dwóch śrub FT108301ML kolektora wydechowego; y oparcia łba = XM_Y0 + XM_T."""
    return list(E.EXH_STUDS), list(E.EXH_SCREWS)
