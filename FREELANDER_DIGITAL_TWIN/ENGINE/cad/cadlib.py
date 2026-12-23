"""
Biblioteka geometrii CAD (CadQuery / Open CASCADE) dla modelu silnika L-Series.

Zawiera wyłącznie metody konstrukcyjne (bez wymiarów konkretnych części):
  * profile 2D z dokładnymi łukami (wielokąty z zaokrągleniami, otoczka okręgów, fasolki),
  * wyciąganie i obrót profili w dowolnej płaszczyźnie,
  * gwint zewnętrzny ISO 68-1 (zarys podstawowy 60°) jako bryła śrubowa (helisa),
  * koła i pasy zębate o podziałce 9,525 mm (zarys zaokrąglony – przybliżenie),
  * wieniec zębaty (zarys ewolwentowy przybliżony łukami), sprężyny śrubowe, rury gięte.
Jednostki: mm, stopnie.  Wszystkie funkcje zwracają cq.Shape (Solid/Compound).
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import cadquery as cq
import numpy as np

Vec = cq.Vector
SQ3 = math.sqrt(3.0)


# ----------------------------------------------------------------------------------------------
# Płaszczyzny i profile 2D
# ----------------------------------------------------------------------------------------------
def plane(name: str = "XY", origin=(0.0, 0.0, 0.0)) -> cq.Plane:
    """Płaszczyzny CadQuery: XY (normalna +Z), YZ (normalna +X, oś u = +Y), XZ (normalna −Y, oś u = +X)."""
    return cq.Plane.named(name, origin)


def custom_plane(origin, x_dir, normal) -> cq.Plane:
    return cq.Plane(origin=Vec(*origin), xDir=Vec(*x_dir), normal=Vec(*normal))


def _w(pl: cq.Plane, uv) -> Vec:
    return pl.toWorldCoords((float(uv[0]), float(uv[1])))


def wire(pl: cq.Plane, segs) -> cq.Wire:
    """segs: [('L', p0, p1) | ('A', p0, pm, p1)] we współrzędnych lokalnych (u, v) płaszczyzny."""
    edges = []
    for s in segs:
        if s[0] == "L":
            a, b = _w(pl, s[1]), _w(pl, s[2])
            if (a - b).Length > 1e-7:
                edges.append(cq.Edge.makeLine(a, b))
        else:
            edges.append(cq.Edge.makeThreePointArc(_w(pl, s[1]), _w(pl, s[2]), _w(pl, s[3])))
    return cq.Wire.assembleEdges(edges)


def poly(pts) -> list:
    n = len(pts)
    return [("L", pts[i], pts[(i + 1) % n]) for i in range(n)]


def rpoly(pts, r) -> list:
    """Wielokąt z zaokrąglonymi narożami (r: liczba lub lista promieni na wierzchołek; 0 = ostry)."""
    n = len(pts)
    rs = list(r) if isinstance(r, (list, tuple)) else [r] * n
    corners = []
    for i in range(n):
        p = np.array(pts[i], float)
        a = np.array(pts[i - 1], float)
        b = np.array(pts[(i + 1) % n], float)
        ua, ub = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(float(np.clip(ua @ ub, -1.0, 1.0)))
        if rs[i] <= 1e-9 or ang > math.pi - 1e-6:
            corners.append((tuple(p), None, tuple(p)))
            continue
        t = rs[i] / math.tan(ang / 2)
        t = min(t, 0.49 * np.linalg.norm(a - p), 0.49 * np.linalg.norm(b - p))
        reff = t * math.tan(ang / 2)
        bis = ua + ub
        bis /= np.linalg.norm(bis)
        c = p + bis * (reff / math.sin(ang / 2))
        corners.append((tuple(p + ua * t), tuple(c - bis * reff), tuple(p + ub * t)))
    segs = []
    for i in range(n):
        p1, mid, p2 = corners[i]
        if mid is not None:
            segs.append(("A", p1, mid, p2))
        nxt = corners[(i + 1) % n][0]
        if math.dist(p2, nxt) > 1e-9:
            segs.append(("L", p2, nxt))
    return segs


def rect(cx, cy, w, h, r=0.0) -> list:
    pts = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    return rpoly(pts, r) if r > 0 else poly(pts)


def ellipse_arcs(cu, cv, a, b, t0, t1, n: int = 2) -> list:
    """Łuk elipsy (cu + a·sin t, cv − b·cos t) jako 2n łuków okręgu stycznych do siebie (biarki). Łuki przez 3 punkty nie są
    styczne w węzłach, a zaokrąglenie takiego łańcucha zostawia w narożach szczeliny (zmierzone 0,04 mm)."""
    def pt(t):
        return np.array([cu + a * math.sin(t), cv - b * math.cos(t)])

    def tan(t):
        d = np.array([a * math.cos(t), b * math.sin(t)])
        return d / np.linalg.norm(d)

    def arc(p, q, tp):                                  # łuk z p do q styczny w p do tp
        w = q - p
        nrm = np.array([-tp[1], tp[0]])
        r = (w @ w) / (2.0 * (w @ nrm))
        c = p + nrm * r
        m = (p - c) + (q - c)
        m = c + m / np.linalg.norm(m) * abs(r)
        return ("A", tuple(p), tuple(m), tuple(q))

    out = []
    ts = np.linspace(t0, t1, n + 1)
    for ta, tb in zip(ts[:-1], ts[1:]):
        p, q, u, w = pt(ta), pt(tb), tan(ta), tan(tb)
        v, s = q - p, u + w
        k = 2.0 * (1.0 - u @ w)
        d = (-(v @ s) + math.sqrt((v @ s) ** 2 + k * (v @ v))) / k
        m = (p + q + d * (u - w)) / 2.0
        a1 = arc(p, m, u)
        tm = q - w * d - m                              # styczna w punkcie wspólnym
        a2 = arc(m, q, tm / np.linalg.norm(tm))
        out += [a1, a2]
    return out


def circle_hull(circles) -> list:
    """Dokładna otoczka wypukła okręgów [(u, v, r)]: łuki + odcinki styczne (obieg przeciwny do ruchu wskazówek)."""
    from scipy.spatial import ConvexHull

    circles = [(float(u), float(v), float(r)) for (u, v, r) in circles]
    if len(circles) == 1:
        u, v, r = circles[0]
        return [("A", (u + r, v), (u - r, v), (u + r, v))]  # zastąpione w circle_wire
    pts, owner = [], []
    for ci, (u, v, r) in enumerate(circles):
        for k in range(720):
            a = 2 * math.pi * k / 720
            pts.append((u + r * math.cos(a), v + r * math.sin(a)))
            owner.append(ci)
    hull = ConvexHull(np.array(pts))
    seq = [owner[j] for j in hull.vertices]          # ConvexHull 2D: wierzchołki CCW
    order = []
    for c in seq:
        if not order or order[-1] != c:
            order.append(c)
    while len(order) > 1 and order[0] == order[-1]:
        order.pop()
    if len(order) == 1:
        u, v, r = circles[order[0]]
        return [("A", (u + r, v), (u - r, v), (u + r, v))]
    tang = []                                        # styczna i -> i+1: punkty styku
    for i in range(len(order)):
        c1, c2 = circles[order[i]], circles[order[(i + 1) % len(order)]]
        d = np.array([c2[0] - c1[0], c2[1] - c1[1]])
        D = float(np.linalg.norm(d))
        u_ = d / D
        al = math.acos(max(-1.0, min(1.0, (c1[2] - c2[2]) / D)))
        ca, sa = math.cos(-al), math.sin(-al)
        n = np.array([u_[0] * ca - u_[1] * sa, u_[0] * sa + u_[1] * ca])   # normalna zewnętrzna (po prawej)
        tang.append(((c1[0] + c1[2] * n[0], c1[1] + c1[2] * n[1]), (c2[0] + c2[2] * n[0], c2[1] + c2[2] * n[1])))
    segs = []
    for i in range(len(order)):
        u, v, r = circles[order[(i + 1) % len(order)]]
        p_in, p_out = tang[i][1], tang[(i + 1) % len(order)][0]
        segs.append(("L", tang[i][0], tang[i][1]))
        a0 = math.atan2(p_in[1] - v, p_in[0] - u)
        a1 = math.atan2(p_out[1] - v, p_out[0] - u)
        da = (a1 - a0) % (2 * math.pi)
        if da > 1e-6:
            am = a0 + da / 2
            segs.append(("A", p_in, (u + r * math.cos(am), v + r * math.sin(am)), p_out))
    return segs


def hull_boundary(circles, n_line: int = 40, n_arc: int = 72):
    """Punkty brzegu otoczki okręgów i normalne zewnętrzne: (N×2, N×2)."""
    pts, nrm = [], []
    for sg in circle_hull(circles):
        if sg[0] == "L":
            a, b = np.array(sg[1], float), np.array(sg[2], float)
            t = (b - a) / np.linalg.norm(b - a)
            n = np.array([t[1], -t[0]])
            for q in np.linspace(0.0, 1.0, n_line, endpoint=False):
                pts.append(a * (1 - q) + b * q)
                nrm.append(n)
        else:
            a, m, b = (np.array(x, float) for x in sg[1:])
            d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
            c = np.array([((a @ a) * (m[1] - b[1]) + (m @ m) * (b[1] - a[1]) + (b @ b) * (a[1] - m[1])) / d,
                          ((a @ a) * (b[0] - m[0]) + (m @ m) * (a[0] - b[0]) + (b @ b) * (m[0] - a[0])) / d])
            r = float(np.linalg.norm(a - c))
            a0 = math.atan2(a[1] - c[1], a[0] - c[0])
            da = (math.atan2(b[1] - c[1], b[0] - c[0]) - a0) % (2 * math.pi)
            for q in np.linspace(0.0, 1.0, n_arc, endpoint=False):
                u = np.array([math.cos(a0 + da * q), math.sin(a0 + da * q)])
                pts.append(c + r * u)
                nrm.append(u)
    return np.array(pts), np.array(nrm)


def slot(p0, p1, r) -> list:
    return circle_hull([(p0[0], p0[1], r), (p1[0], p1[1], r)])


def _is_circle(h):
    return isinstance(h, tuple) and len(h) == 3 and not isinstance(h[0], str)


def face(pl: cq.Plane, outer, holes=()) -> cq.Face:
    def mk(h):
        if _is_circle(h):
            return cq.Wire.makeCircle(float(h[2]), _w(pl, h[:2]), pl.zDir)
        if isinstance(h, list) and len(h) == 1 and h[0][0] == "A" and h[0][1] == h[0][3]:
            raise ValueError("pełny okrąg podaj jako (u, v, r)")
        return wire(pl, h)
    ow = mk(outer)
    f = cq.Face.makeFromWires(ow, [mk(h) for h in holes])
    return f.fix()


def extrude(f: cq.Face, vec) -> cq.Solid:
    """Wyciągnięcie ściany; zapewnia dodatnią objętość (orientacja ściany bywa odwrócona przez OCCT)."""
    sol = cq.Solid.extrudeLinear(f, vec)
    if sol.Volume() < 0:
        sol = cq.Solid.extrudeLinear(cq.Face(f.wrapped.Reversed()), vec)
        if sol.Volume() < 0:
            sol = cq.Solid(sol.wrapped.Reversed())
    return sol


def prism(pl: cq.Plane, outer, h: float, holes=(), z0: float = 0.0) -> cq.Solid:
    """Wyciągnięcie profilu wzdłuż normalnej płaszczyzny od z0 do z0 + h (h może być ujemne)."""
    p2 = cq.Plane(origin=pl.origin + pl.zDir * z0, xDir=pl.xDir, normal=pl.zDir)
    f = face(p2, outer, holes)
    return extrude(f, p2.zDir * h)


def disc(pl: cq.Plane, u, v, r, h, z0=0.0) -> cq.Solid:
    return prism(pl, (u, v, r), h, z0=z0)


def revolve(profile, axis: str = "Z", origin=(0.0, 0.0, 0.0), angle: float = 360.0) -> cq.Shape:
    """Bryła obrotowa: profil [(r, z) ...] (wielokąt) lub segmenty; oś 'Z' lub 'X' (r ⟂ osi)."""
    segs = profile if (profile and isinstance(profile[0], tuple) and isinstance(profile[0][0], str)) else poly(profile)
    pl = plane("XZ")
    w = wire(pl, segs)
    f = cq.Face.makeFromWires(w)
    s = cq.Solid.revolve(f, angle, Vec(0, 0, 0), Vec(0, 0, 1))
    if axis == "X":
        s = s.rotate(Vec(0, 0, 0), Vec(0, 1, 0), 90.0)
    elif axis == "Y":
        s = s.rotate(Vec(0, 0, 0), Vec(1, 0, 0), -90.0)
    return s.translate(Vec(*origin))


def cyl(axis, d, length, start=(0.0, 0.0, 0.0)) -> cq.Solid:
    a = {"X": Vec(1, 0, 0), "Y": Vec(0, 1, 0), "Z": Vec(0, 0, 1)}[axis] if isinstance(axis, str) else Vec(*axis).normalized()
    return cq.Solid.makeCylinder(d / 2.0, length, Vec(*start), a)


def tube(axis, od, id_, length, start=(0.0, 0.0, 0.0)) -> cq.Shape:
    return cyl(axis, od, length, start).cut(cyl(axis, id_, length + 2, Vec(*start) - _axv(axis) * 1.0))


def _axv(axis):
    return {"X": Vec(1, 0, 0), "Y": Vec(0, 1, 0), "Z": Vec(0, 0, 1)}[axis] if isinstance(axis, str) else Vec(*axis).normalized()


def box(x0, x1, y0, y1, z0, z1) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, Vec(x0, y0, z0))


def fuse(*shapes) -> cq.Shape:
    shapes = [s for s in shapes if s is not None]
    if len(shapes) == 1:
        return shapes[0]
    return shapes[0].fuse(*shapes[1:]).clean()


def cut(base, *tools) -> cq.Shape:
    tools = [t for t in tools if t is not None]
    return base.cut(*tools).clean() if tools else base


def try_fillet(shape, edges_sel, r):
    """Zaokrąglenie krawędzi (selektor CadQuery). Gdy OCCT nie zbuduje zaokrąglenia – zwraca bryłę bez zmian."""
    try:
        wp = cq.Workplane().add(shape).edges(edges_sel)
        out = wp.fillet(r).val()
        return out if out.isValid() else shape
    except Exception:  # noqa: BLE001
        return shape


def try_chamfer(shape, edges_sel, d):
    try:
        out = cq.Workplane().add(shape).edges(edges_sel).chamfer(d).val()
        return out if out.isValid() else shape
    except Exception:  # noqa: BLE001
        return shape


def polar(n, r, a0_deg=0.0, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(math.radians(a0_deg + 360.0 * k / n)), cy + r * math.sin(math.radians(a0_deg + 360.0 * k / n)))
            for k in range(n)]


def place(shape, pos=(0, 0, 0), rot=None):
    """rot: lista obrotów [(oś 'X'|'Y'|'Z', stopnie), ...] stosowanych kolejno, potem przesunięcie."""
    s = shape
    for ax, ang in (rot or []):
        s = s.rotate(Vec(0, 0, 0), _axv(ax), ang)
    return s.translate(Vec(*pos))


def axis_to(shape, direction):
    """Obraca bryłę zbudowaną wzdłuż +Z tak, by jej oś wskazywała 'direction'."""
    d = Vec(*direction).normalized()
    z = Vec(0, 0, 1)
    c = z.cross(d)
    if c.Length < 1e-9:
        return shape if d.z > 0 else shape.rotate(Vec(0, 0, 0), Vec(1, 0, 0), 180.0)
    ang = math.degrees(math.acos(max(-1.0, min(1.0, z.dot(d)))))
    return shape.rotate(Vec(0, 0, 0), c.normalized(), ang)


# ----------------------------------------------------------------------------------------------
# Gwint zewnętrzny ISO 68-1 (zarys podstawowy, kąt 60°)
# ----------------------------------------------------------------------------------------------
def thread_solid(d: float, P: float, length: float, z0: float = 0.0, tip_chamfer: bool = True,
                 run_out: bool = True) -> cq.Shape:
    """Gwintowany walec wzdłuż +Z od z0 do z0 + length.
    Zarys: H = 0,866025·P; średnica rdzenia d1 = d − 1,082532·P (5H/8); wierzchołek P/8, dno P/4
    (ISO 68-1 – zarys podstawowy; zaokrąglenie dna śruby pominięte).  Koniec z fazką 45° do średnicy rdzenia."""
    H = 0.8660254 * P
    r_maj, r_min = d / 2.0, d / 2.0 - 5.0 * H / 8.0
    ov = min(0.12 * P, 0.15)
    r0 = r_min - ov
    hb = 0.75 * P / 2.0 + ov * math.tan(math.radians(30.0))
    hc = P / 16.0
    c0 = (r_maj - r_min + 0.05) if tip_chamfer else 0.0
    c1 = (r_maj - r_min + 0.05) if run_out else 0.0
    env_pts = [(0.0, 0.0), (r_maj + 0.02 - c0, 0.0), (r_maj + 0.02, c0), (r_maj + 0.02, length - c1),
               (r_maj + 0.02 - c1, length), (0.0, length)]
    env = revolve(env_pts)
    # Przy niektórych długościach operacje boolowskie OCCT dają bryłę niepoprawną (np. M10×1,5 o długości 24 i 30 mm);
    # wtedy przesuwa się fazę linii śrubowej (o 1/2, 1/4, 3/4 zwoju) – kształt gwintu bez zmian, inny kąt początku.
    for extra in (0.0, 0.5, 0.25, 0.75):
        Lh = length + (2.0 + extra) * P
        helix = cq.Wire.makeHelix(pitch=P, height=Lh, radius=r0)
        prof = cq.Workplane("XZ").polyline([(r0, -hb), (r_maj, -hc), (r_maj, hc), (r0, hb)]).close()
        th = prof.sweep(cq.Workplane().add(helix), isFrenet=True).val().translate(Vec(0, 0, -(1.0 + extra) * P))
        core = cq.Solid.makeCylinder(r_min, Lh + 2 * P, Vec(0, 0, -(2.0 + extra) * P))
        res = core.fuse(th).intersect(env).clean()
        if res.isValid():
            break
    return res.translate(Vec(0, 0, z0))


# ----------------------------------------------------------------------------------------------
# Koła i pasy zębate (podziałka 9,525 mm, zarys zaokrąglony – przybliżenie zarysu producenta)
# ----------------------------------------------------------------------------------------------
BELT = {"pitch": 9.525, "tooth_h": 3.4, "pld": 0.70, "back_t": 2.3, "tooth_w": 5.2}


def pulley_outline(z: int, pitch: float = BELT["pitch"], depth: float = 3.45, groove_w: float = 5.6, n_per=18):
    """Zarys koła zębatego (punkty CCW): średnica podziałowa Dp = z·p/π; zewnętrzna Do = Dp − 2·PLD."""
    rp = z * pitch / (2 * math.pi)
    ro = rp - BELT["pld"]
    ang_g = groove_w / ro
    pts = []
    for k in range(z):
        a0 = 2 * math.pi * k / z
        for j in range(n_per):
            t = j / n_per                    # 0..1 w obrębie jednej podziałki
            ang = a0 + t * 2 * math.pi / z
            phase = (t - 0.5) * (2 * math.pi / z)        # 0 w środku wrębu
            x = abs(phase) / (ang_g / 2)
            r = ro - depth * math.sqrt(max(0.0, 1 - x * x)) ** 1.15 if x < 1 else ro
            pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts


def poly_face(pl: cq.Plane, pts, holes=()) -> cq.Face:
    """Ściana z gęstego wielokąta (zarys zębów): płaskie ścianki boczne po wyciągnięciu dają lekką siatkę
    (powierzchnie B-spline z setkami biegunów OCCT dzieli na setki tysięcy trójkątów)."""
    w = cq.Wire.makePolygon([_w(pl, p) for p in pts], close=True)
    hw = [cq.Wire.makeCircle(float(h[2]), _w(pl, h[:2]), pl.zDir) if _is_circle(h) else wire(pl, h) for h in holes]
    return cq.Face.makeFromWires(w, hw).fix()


spline_face = poly_face


def toothed_pulley(z: int, width: float, bore: float, x0: float = 0.0, flanges: bool = True, hub_d: float | None = None,
                   hub_len: float = 0.0, pitch: float = BELT["pitch"]) -> cq.Shape:
    """Koło zębate pasowe w płaszczyźnie YZ (oś X) od x0 do x0 + width (+ piasta)."""
    pl = plane("YZ", (x0, 0, 0))
    f = spline_face(pl, pulley_outline(z, pitch), holes=[(0.0, 0.0, bore / 2)])
    body = extrude(f, Vec(width, 0, 0))
    parts = [body]
    rp = z * pitch / (2 * math.pi)
    if flanges:
        fl_r = rp + 2.2
        parts.append(tube("X", 2 * fl_r, bore, 1.2, (x0 - 1.2, 0, 0)))
        parts.append(tube("X", 2 * fl_r, bore, 1.2, (x0 + width, 0, 0)))
    if hub_d and hub_len:
        parts.append(tube("X", hub_d, bore, hub_len, (x0 + width + (1.2 if flanges else 0.0), 0, 0)))
    return fuse(*parts)


class BeltPath:
    """Zamknięta linia podziałowa pasa wokół kół [(y, z, r, s)], s = +1 koło wewnątrz pętli (strona zębów),
    s = −1 rolka od strony grzbietu. Kolejność kół = kierunek obiegu przeciwny do ruchu wskazówek zegara."""

    def __init__(self, pulleys):
        self.p = [(float(y), float(z), float(r), int(s)) for (y, z, r, s) in pulleys]
        n = len(self.p)
        self.tan = []
        for i in range(n):
            y1, z1, r1, s1 = self.p[i]
            y2, z2, r2, s2 = self.p[(i + 1) % n]
            a1, a2 = s1 * r1, s2 * r2                 # promienie ze znakiem
            d = np.array([y2 - y1, z2 - z1])
            D = float(np.linalg.norm(d))
            u = d / D
            c = (a1 - a2) / D
            if abs(c) >= 1.0:
                raise ValueError("koła nachodzą na siebie – brak stycznej")
            al = math.acos(c)
            ca, sa = math.cos(-al), math.sin(-al)
            n_ = np.array([u[0] * ca - u[1] * sa, u[0] * sa + u[1] * ca])
            self.tan.append((np.array([y1, z1]) + a1 * n_, np.array([y2, z2]) + a2 * n_))
        self.segs = []                                # ('L', p0, p1, len) / ('A', c, r, a0, da, len)
        for i in range(n):
            y, z, r, s = self.p[(i + 1) % n]
            p_in, p_out = self.tan[i][1], self.tan[(i + 1) % n][0]
            self.segs.append(("L", self.tan[i][0], p_in, float(np.linalg.norm(p_in - self.tan[i][0]))))
            a0 = math.atan2(p_in[1] - z, p_in[0] - y)
            a1 = math.atan2(p_out[1] - z, p_out[0] - y)
            da = (a1 - a0) % (2 * math.pi) if s > 0 else -((a0 - a1) % (2 * math.pi))
            self.segs.append(("A", np.array([y, z]), r, a0, da, abs(da) * r))
        self.length = sum(sg[-1] for sg in self.segs)

    def wrap_deg(self, i):
        """Kąt opasania koła i (stopnie)."""
        return math.degrees(abs(self.segs[2 * ((i - 1) % len(self.p)) + 1][4]))

    def at(self, s):
        """Punkt, wektor styczny i normalna w stronę zębów (lewa strona obiegu) dla długości łuku s."""
        s = s % self.length
        for sg in self.segs:
            if s <= sg[-1] or sg is self.segs[-1]:
                if sg[0] == "L":
                    p0, p1, ln = sg[1], sg[2], sg[3]
                    t = (p1 - p0) / ln
                    return p0 + t * s, t, np.array([-t[1], t[0]])
                c, r, a0, da, ln = sg[1], sg[2], sg[3], sg[4], sg[5]
                a = a0 + (s / ln) * da if ln > 0 else a0
                p = c + r * np.array([math.cos(a), math.sin(a)])
                sgn = 1.0 if da > 0 else -1.0
                t = sgn * np.array([-math.sin(a), math.cos(a)])
                return p, t, np.array([-t[1], t[0]])
            s -= sg[-1]
        raise RuntimeError


def toothed_belt(path: BeltPath, n_teeth: int, width: float, x0: float, n_per: int = 12, s0: float = 0.0) -> cq.Shape:
    """Pas zębaty: linia podziałowa = path (długość musi wynosić n_teeth·p). Zęby po stronie wnętrza pętli,
    środki zębów w s = s0 + (k + 1/2)·p (s0 – faza zazębienia z kołami)."""
    p = path.length / n_teeth
    tw, th, pld, bt = BELT["tooth_w"], BELT["tooth_h"], BELT["pld"], BELT["back_t"]
    inner, outer = [], []
    N = n_teeth * n_per
    for k in range(N):
        s = k * path.length / N
        pt, t, nrm = path.at(s)
        ph = (((s - s0) / p) % 1.0) - 0.5               # 0 = środek zęba
        x = abs(ph * p) / (tw / 2)
        h = th * math.sqrt(max(0.0, 1 - x * x)) ** 1.15 if x < 1 else 0.0
        inner.append(tuple(pt + nrm * (pld + h)))
        outer.append(tuple(pt - nrm * bt))
    pl = plane("YZ", (x0, 0, 0))
    wi = cq.Wire.makePolygon([_w(pl, q) for q in inner], close=True)
    wo = cq.Wire.makePolygon([_w(pl, q) for q in outer[::max(1, n_per // 4)]], close=True)
    f = cq.Face.makeFromWires(wo, [wi]).fix()
    return extrude(f, Vec(width, 0, 0))


def belt_length_for(pulleys) -> float:
    return BeltPath(pulleys).length


# ----------------------------------------------------------------------------------------------
# Wieniec zębaty (ewolwenta przybliżona) i inne
# ----------------------------------------------------------------------------------------------
def spur_ring_outline(z: int, m: float, n_per: int = 10, alpha_deg: float = 20.0):
    """Zarys zewnętrzny koła walcowego (punkty CCW): ewolwenta od koła zasadniczego, dno zaokrąglone."""
    rp = z * m / 2.0
    ra, rf = rp + m, rp - 1.25 * m
    rb = rp * math.cos(math.radians(alpha_deg))
    inv = lambda a: math.tan(a) - a  # noqa: E731
    a_p = math.radians(alpha_deg)
    half_tooth_p = math.pi / (2 * z)                     # połowa grubości zęba na kole podziałowym (kąt)
    pts = []
    for k in range(z):
        c = 2 * math.pi * k / z
        flank = []
        for j in range(n_per + 1):
            r = max(rb, rf) + (ra - max(rb, rf)) * j / n_per
            a = math.acos(min(1.0, rb / r))
            th = half_tooth_p + inv(a_p) - inv(a)          # połowa kąta zęba na promieniu r
            flank.append((r, th))
        left = [(r * math.cos(c - th), r * math.sin(c - th)) for r, th in flank]
        right = [(r * math.cos(c + th), r * math.sin(c + th)) for r, th in reversed(flank)]
        g0 = c + flank[0][1]
        g1 = c + 2 * math.pi / z - flank[0][1]
        root = [(rf * math.cos(g0 + (g1 - g0) * q / 4), rf * math.sin(g0 + (g1 - g0) * q / 4)) for q in range(1, 4)]
        pts += left + right + root
    return pts


def helical_spring(d_mean: float, wire_d: float, free_len: float, n_active: float, n_end: float = 1.0,
                   ground: bool = True, n_pts_per_turn: int = 24) -> cq.Shape:
    """Sprężyna śrubowa walcowa: końce zwinięte do przylegania (n_end zwoju) i szlifowane (płaskie).
    free_len – długość całkowita gotowej sprężyny (po szlifowaniu końców o 0,25·d drutu z każdej strony)."""
    n_tot = n_active + 2 * n_end
    raw_len = free_len + (0.5 * wire_d if ground else 0.0)   # linia śrubowa przed szlifowaniem
    pitch_a = (raw_len - (2 * n_end + 1) * wire_d) / n_active
    pts = []
    N = int(n_tot * n_pts_per_turn)
    for k in range(N + 1):
        t = n_tot * k / N                                # liczba zwojów od początku
        if t < n_end:
            z = t * wire_d
        elif t > n_tot - n_end:
            z = n_end * wire_d + n_active * pitch_a + (t - (n_tot - n_end)) * wire_d
        else:
            z = n_end * wire_d + (t - n_end) * pitch_a
        a = 2 * math.pi * t
        pts.append(Vec(d_mean / 2 * math.cos(a), d_mean / 2 * math.sin(a), z + wire_d / 2))
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])
    t0 = (pts[1] - pts[0]).normalized()
    prof = cq.Wire.makeCircle(wire_d / 2, pts[0], t0)
    spring = cq.Solid.sweep(cq.Face.makeFromWires(prof), path, isFrenet=False, transitionMode="right")
    if not isinstance(spring, cq.Shape):
        spring = spring.val()
    if ground:
        zmax = pts[-1].z + wire_d / 2
        keep = box(-d_mean, d_mean, -d_mean, d_mean, wire_d * 0.25, zmax - wire_d * 0.25)
        spring = spring.intersect(keep).translate(Vec(0, 0, -wire_d * 0.25))
    return spring


def bent_length(points, bend_r: float) -> float:
    """Długość osi rury giętej jak w bent_tube (te same promienie i skrócenia odcinków) – bez budowania bryły."""
    pts = [np.array(p, float) for p in points]
    total, cur = 0.0, pts[0]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        ua, ub = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(float(np.clip(ua @ ub, -1.0, 1.0)))
        if ang > math.pi - 1e-4:
            continue
        t = min(bend_r / math.tan(ang / 2), 0.45 * np.linalg.norm(a - p), 0.45 * np.linalg.norm(b - p))
        total += float(np.linalg.norm(p + ua * t - cur)) + t * math.tan(ang / 2) * (math.pi - ang)
        cur = p + ub * t
    return total + float(np.linalg.norm(pts[-1] - cur))


def bent_tube(points, od: float, id_: float | None = None, bend_r: float | None = None) -> cq.Shape:
    """Rura gięta przez punkty 3D (narożniki zaokrąglone promieniem bend_r, domyślnie 2·od)."""
    pts = [np.array(p, float) for p in points]
    br = bend_r or 2.0 * od
    edges = []
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        ua, ub = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        ang = math.acos(float(np.clip(ua @ ub, -1.0, 1.0)))
        if ang > math.pi - 1e-4:
            continue
        t = min(br / math.tan(ang / 2), 0.45 * np.linalg.norm(a - p), 0.45 * np.linalg.norm(b - p))
        reff = t * math.tan(ang / 2)
        p1, p2 = p + ua * t, p + ub * t
        bis = (ua + ub) / np.linalg.norm(ua + ub)
        c = p + bis * (reff / math.sin(ang / 2))
        mid = c - bis * reff
        if np.linalg.norm(p1 - cur) > 1e-6:
            edges.append(cq.Edge.makeLine(Vec(*cur), Vec(*p1)))
        edges.append(cq.Edge.makeThreePointArc(Vec(*p1), Vec(*mid), Vec(*p2)))
        cur = p2
    edges.append(cq.Edge.makeLine(Vec(*cur), Vec(*pts[-1])))
    path = cq.Wire.assembleEdges(edges)
    t0 = Vec(*(pts[1] - pts[0])).normalized()
    outer = cq.Wire.makeCircle(od / 2, Vec(*pts[0]), t0)
    inner = [cq.Wire.makeCircle(id_ / 2, Vec(*pts[0]), t0)] if id_ else []
    f = cq.Face.makeFromWires(outer, inner)
    s = cq.Solid.sweep(f, path, isFrenet=False, transitionMode="round")
    return s if isinstance(s, cq.Shape) else s.val()


def hex_outline(s_af: float, cx=0.0, cy=0.0, rot_deg=0.0):
    r = s_af / SQ3
    return [(cx + r * math.cos(math.radians(rot_deg + 60 * k)), cy + r * math.sin(math.radians(rot_deg + 60 * k))) for k in range(6)]


def hexalobular_outline(A: float, B: float, n_per: int = 12):
    """Zarys zewnętrzny 'Torx zewnętrzny' (E-profil) – przybliżenie: 6 wypukłych płatów i 6 wklęsłych wrębów."""
    ro, ri = A / 2.0, B / 2.0
    pts = []
    for k in range(6 * 2 * n_per):
        a = 2 * math.pi * k / (6 * 2 * n_per)
        w = 0.5 * (1 + math.cos(6 * a))                  # 1 na płacie, 0 we wrębie
        r = ri + (ro - ri) * (w ** 0.6)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


# ----------------------------------------------------------------------------------------------
# Otwory, walce między punktami, prymitywy w płaszczyznach układu silnika
# ----------------------------------------------------------------------------------------------
def frame_to(shape, origin, direction):
    """Bryła zbudowana wzdłuż +Z (początek w 0) → oś +Z w kierunku 'direction', początek w 'origin'."""
    return axis_to(shape, direction).translate(Vec(*origin))


def hole_tool(d, depth, origin=(0.0, 0.0, 0.0), direction=(0.0, 0.0, -1.0), cbore=None, csink=None, point=True):
    """Narzędzie do wycięcia otworu: od powierzchni 'origin' w głąb materiału wzdłuż 'direction'.
    cbore = (D, h) – pogłębienie walcowe; csink = D – fazka 90° (pogłębienie stożkowe); point – dno stożkowe 118°."""
    r = d / 2.0
    pts = [(0.0, -1.0)]
    if cbore:
        D, h = cbore
        pts += [(D / 2.0, -1.0), (D / 2.0, h), (r, h)]
    elif csink:
        pts += [(csink / 2.0 + 1.0, -1.0), (r, csink / 2.0 - r)]
    else:
        pts += [(r, -1.0)]
    pts += [(r, depth)]
    pts += [(0.0, depth + r * math.tan(math.radians(31.0)))] if point else [(0.0, depth)]
    return frame_to(revolve(pts), origin, direction)


def tapped_hole_tool(d, P, depth, origin, direction):
    """Otwór gwintowany: średnica wiertła d − P (gwint kosmetyczny, jak w rysunku technicznym), fazka 90° do d + 0,5."""
    return hole_tool(d - P, depth, origin, direction, csink=d + 0.5)


def drop_slivers(shape, min_vol=50.0):
    """Usuwa odłamki (osobne bryły o objętości < min_vol mm³), które powstają przy przecinaniu się kilku otworów
    w cienkiej ściance – w rzeczywistym odlewie/obróbce takie odłamki nie istnieją."""
    sols = shape.Solids()
    if len(sols) <= 1:
        return shape
    keep = [s for s in sols if s.Volume() >= min_vol]
    return keep[0] if len(keep) == 1 else cq.Compound.makeCompound(keep)


def xboss(y, z, d, x_face, x_top, embed=3.0, chamfer=0.8):
    """Nadlew walcowy wzdłuż X: od powierzchni x_face (zagłębiony o 'embed' w materiał, żeby zlał się z odlewem
    także przy zaokrąglonych krawędziach) do czoła x_top; fazka na krawędzi czoła."""
    sgn = 1.0 if x_top > x_face else -1.0
    xa = x_face - sgn * embed
    body = cyl("X", d, abs(x_top - xa), (min(xa, x_top), y, z))
    return try_chamfer(body, ">X" if sgn > 0 else "<X", chamfer) if chamfer else body


def cyl_between(p0, p1, d):
    a, b = Vec(*p0), Vec(*p1)
    return cq.Solid.makeCylinder(d / 2.0, (b - a).Length, a, (b - a).normalized())


def yz_prism(pts_or_segs, x0, x1, holes=()):
    """Profil w płaszczyźnie YZ (u = y, v = z) wyciągnięty wzdłuż +X od x0 do x1."""
    segs = pts_or_segs if (pts_or_segs and isinstance(pts_or_segs[0], tuple) and isinstance(pts_or_segs[0][0], str)) \
        or _is_circle(pts_or_segs) else poly(pts_or_segs)
    return prism(plane("YZ", (x0, 0, 0)), segs, x1 - x0, holes)


def xz_prism(pts_or_segs, y0, y1, holes=()):
    """Profil w płaszczyźnie XZ (u = x, v = z) wyciągnięty wzdłuż Y od y0 do y1."""
    segs = pts_or_segs if (pts_or_segs and isinstance(pts_or_segs[0], tuple) and isinstance(pts_or_segs[0][0], str)) \
        or _is_circle(pts_or_segs) else poly(pts_or_segs)
    return prism(plane("XZ", (0, y1, 0)), segs, y1 - y0, holes)


def xy_prism(pts_or_segs, z0, z1, holes=()):
    segs = pts_or_segs if (pts_or_segs and isinstance(pts_or_segs[0], tuple) and isinstance(pts_or_segs[0][0], str)) \
        or _is_circle(pts_or_segs) else poly(pts_or_segs)
    return prism(plane("XY", (0, 0, z0)), segs, z1 - z0, holes)


def half_tube_x(r_in, r_out, x0, x1, upper=True):
    """Półpanewka / półpierścień wokół osi X: górna (z ≥ 0) lub dolna połowa."""
    t = tube("X", 2 * r_out, 2 * r_in, x1 - x0, (x0, 0, 0))
    z0, z1 = (0.0, r_out + 1) if upper else (-r_out - 1, 0.0)
    return t.intersect(box(x0 - 1, x1 + 1, -r_out - 1, r_out + 1, z0, z1))


def fillet_ring(r, f, x_face, outward=True, axis_pos=(0.0, 0.0)):
    """Pierścień zaokrąglenia przejścia czop–ramię (wklęsły promień f) wokół osi równoległej do X.
    outward=True: ramię po stronie +X od x_face (pierścień leży w x ∈ [x_face − f, x_face])."""
    s = -1.0 if outward else 1.0
    c = (r + f, x_face + s * f)
    m = (c[0] - f * math.cos(math.radians(45)), c[1] - s * f * math.sin(math.radians(45)))
    segs = [("L", (r, x_face), (r + f, x_face)), ("A", (r + f, x_face), m, (r, x_face + s * f)), ("L", (r, x_face + s * f), (r, x_face))]
    ring = revolve(segs, axis="X")
    return ring.translate(Vec(0, axis_pos[0], axis_pos[1]))


def euler_for_z(direction):
    """Kąty (rx, ry, 0) [°] (konwencja 'sxyz' = Rz·Ry·Rx) obracające lokalną oś +Z na 'direction'."""
    u = np.array(direction, float)
    u /= np.linalg.norm(u)
    a = -math.degrees(math.asin(max(-1.0, min(1.0, u[1]))))
    b = math.degrees(math.atan2(u[0], u[2]))
    return (round(a, 6), round(b, 6), 0.0)
