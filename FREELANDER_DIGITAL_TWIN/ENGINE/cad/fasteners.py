"""
Złącza gwintowe i kołki – bryły z prawdziwym gwintem ISO 68-1 oraz dekoder numerów części Land Rover.

Układ lokalny każdej bryły:
  * śruby:    początek = płaszczyzna oporowa łba, trzpień wzdłuż −Z (z = 0 … −L), łeb wzdłuż +Z;
  * nakrętki, podkładki: początek = powierzchnia oporowa, bryła wzdłuż +Z;
  * szpilki:  początek = powierzchnia części, w której szpilka jest wkręcona; koniec wkręcany wzdłuż −Z;
  * kołki:    oś Z, środek długości w z = 0.

Wymiary łbów/nakrętek/podkładek – wg norm (DIN 6921 / EN 1665, ISO 4017, ISO 4032, EN 1661, ISO 7089).
To, że Land Rover stosował właśnie te odmiany norm, jest ZAŁOŻENIEM (status D) – dekoder numeru części
daje średnicę gwintu i długość (status C dla rodzin FS i FB potwierdzonych w katalogu, D dla pozostałych).
"""
from __future__ import annotations

import math
import re

import cadquery as cq

import cadlib as L

Vec = cq.Vector

COARSE = {3: 0.5, 4: 0.7, 5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75, 14: 2.0, 16: 2.0}
# DIN 6921 / EN 1665 (śruba z kołnierzem): s – rozwartość, dc – średnica kołnierza, k – wysokość łba, c – grubość kołnierza
FLANGE_HEAD = {5: (8, 11.8, 5.0, 1.0), 6: (10, 14.2, 6.0, 1.1), 8: (13, 17.9, 8.0, 1.2), 10: (15, 21.8, 10.0, 1.5),
               12: (18, 26.0, 12.0, 1.8), 14: (21, 29.9, 14.0, 2.1), 16: (24, 34.5, 16.0, 2.4)}
HEX_HEAD = {4: (7, 2.8), 5: (8, 3.5), 6: (10, 4.0), 8: (13, 5.3), 10: (16, 6.4), 12: (18, 7.5), 14: (21, 8.8), 16: (24, 10.0)}
HEX_NUT = {4: (7, 3.2), 5: (8, 4.7), 6: (10, 5.2), 8: (13, 6.8), 10: (16, 8.4), 12: (18, 10.8), 14: (21, 12.8), 16: (24, 14.8)}
FLANGE_NUT = {6: (10, 14.2, 6.0), 8: (13, 17.9, 8.0), 10: (15, 21.8, 10.0), 12: (18, 26.0, 12.0)}   # EN 1661: s, dc, m
WASHER = {4: (4.3, 9.0, 0.8), 5: (5.3, 10.0, 1.0), 6: (6.4, 12.0, 1.6), 8: (8.4, 16.0, 1.6), 10: (10.5, 20.0, 2.0),
          12: (13.0, 24.0, 2.5), 14: (15.0, 28.0, 2.5)}                                                # ISO 7089: d1, d2, h

_CACHE: dict = {}


def pitch(d, P=None):
    return P if P else COARSE[int(round(d))]


def _hex_head(s, k, z0=0.0, chamfer=True):
    """Łeb/nakrętka sześciokątna z fazką 30° na narożach (powierzchnia czołowa ⌀ ≈ s)."""
    hexp = L.prism(L.plane("XY"), L.poly(L.hex_outline(s)), k, z0=z0)
    if not chamfer:
        return hexp
    rc = s / L.SQ3 + 0.2
    t30 = math.tan(math.radians(30))
    prof = [(0, z0), (rc, z0), (rc, z0 + k - (rc - 0.95 * s / 2) * t30), (0.95 * s / 2, z0 + k), (0, z0 + k)]
    return hexp.intersect(L.revolve(prof))


def _shank(d, P, length, thread_len):
    """Trzpień od z = 0 w dół: część gładka (⌀ ≈ d) i gwintowana (koniec z fazką)."""
    thread_len = min(thread_len, length)
    th = L.thread_solid(d, P, thread_len, z0=-length)
    plain = length - thread_len
    if plain > 0.05:
        return L.fuse(th, L.cyl("Z", d * 0.985, plain + 0.2, (0, 0, -plain - 0.1)))
    return th


def thread_length_iso(d, length):
    """ISO 888: b = 2d + 6 (l ≤ 125), 2d + 12 (125 < l ≤ 200), 2d + 25 (l > 200)."""
    b = 2 * d + 6 if length <= 125 else (2 * d + 12 if length <= 200 else 2 * d + 25)
    return min(b, length)


def flange_screw(d, length, P=None, full_thread=True):
    """Śruba z łbem sześciokątnym z kołnierzem (DIN 6921 / EN 1665)."""
    key = ("FS" if full_thread else "FB", d, length, P)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s, dc, k, c = FLANGE_HEAD[int(round(d))]
    tl = length - 1.5 * P if full_thread else thread_length_iso(d, length)
    flange = L.revolve([(0, 0), (dc / 2, 0), (dc / 2, c), (s / 2 * 1.02, c + (dc / 2 - s / 2) * math.tan(math.radians(25))),
                        (0, c + (dc / 2 - s / 2) * math.tan(math.radians(25)))])
    head = L.fuse(flange, _hex_head(s, k - c * 0.6, z0=c * 0.6))
    out = L.fuse(head, _shank(d, P, length, tl))
    _CACHE[key] = out
    return out


def hex_bolt(d, length, P=None, full_thread=False):
    """Śruba z łbem sześciokątnym (ISO 4014 – częściowo gwintowana / ISO 4017 – na całej długości)."""
    key = ("BH", d, length, P, full_thread)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s, k = HEX_HEAD[int(round(d))]
    tl = length - 1.5 * P if full_thread else thread_length_iso(d, length)
    washer_face = L.cyl("Z", 0.9 * s, 0.4, (0, 0, 0))
    out = L.fuse(washer_face, _hex_head(s, k - 0.4, z0=0.4), _shank(d, P, length, tl))
    _CACHE[key] = out
    return out


def pan_screw(d, length, P=None, recess="torx"):
    """Wkręt z łbem walcowym soczewkowym (ISO 14583 – zarys przybliżony), gniazdo Torx."""
    key = ("SS", d, length, P)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    dk, k = 2.0 * d, 0.8 * d
    head = L.revolve([(0, 0), (dk / 2, 0), (dk / 2, k * 0.55), (dk * 0.38, k * 0.92), (0, k)])
    sock = L.prism(L.plane("XY"), L.poly(L.hexalobular_outline(0.72 * d, 0.52 * d)), k * 0.6, z0=k * 0.45)
    out = L.fuse(L.cut(head, sock), _shank(d, P, length, length - 1.0 * P))
    _CACHE[key] = out
    return out


def csk_screw(d, length, P=None):
    """Wkręt z łbem stożkowym 90° (ISO 10642 – przybliżenie), gniazdo sześciokątne."""
    key = ("CSK", d, length, P)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    dk = 2.0 * d
    k = (dk - d) / 2
    head = L.revolve([(0, -k), (d / 2, -k), (dk / 2, 0), (0, 0)])       # łeb w otworze stożkowym: z = −k … 0
    sock = L.prism(L.plane("XY"), L.poly(L.hex_outline(0.62 * d)), -0.6 * d, z0=0.01)
    out = L.fuse(L.cut(head, sock), _shank(d, P, length - k, length - k - P).translate(Vec(0, 0, -k)))
    _CACHE[key] = out
    return out


def stud(d, length, set_end, P=None, P_nut=None):
    """Szpilka dwustronna: koniec wkręcany (set_end) w −Z, koniec pod nakrętkę w +Z, część gładka między."""
    key = ("TE", d, length, set_end, P)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    Pn = P_nut or P
    nut_end = min(length - set_end - 2.0, 2 * d + 4)
    a = L.thread_solid(d, P, set_end, z0=-set_end, run_out=False)
    b = L.thread_solid(d, Pn, nut_end, z0=length - set_end - nut_end, tip_chamfer=False)
    mid = L.cyl("Z", d * 0.97, length - set_end - nut_end + 0.4, (0, 0, -0.2))
    out = L.fuse(a, mid, b)
    _CACHE[key] = out
    return out


def _internal_thread_cut(body, d, P, h, z0=0.0):
    """Gwint wewnętrzny: odjęcie od korpusu bryły gwintu zewnętrznego powiększonej o luz 0,05 mm
    (zarys negatywu z luzem) + fazki wejściowe."""
    tool = L.thread_solid(d + 0.1, P, h + 2 * P, z0=z0 - P, tip_chamfer=False, run_out=False)
    c0 = L.revolve([(0, z0 - 0.01), (d / 2 + 0.6, z0 - 0.01), (0, z0 + d / 2 + 0.6)])
    c1 = L.revolve([(0, z0 + h + 0.01), (d / 2 + 0.6, z0 + h + 0.01), (0, z0 + h - d / 2 - 0.6)])
    return L.cut(body, tool, c0, c1)


def hex_nut(d, P=None, m=None):
    key = ("NH", d, P, m)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s, mm = HEX_NUT[int(round(d))]
    m = m or mm
    rc = s / L.SQ3 + 0.2
    t30 = math.tan(math.radians(30))
    hexp = L.prism(L.plane("XY"), L.poly(L.hex_outline(s)), m)
    dbl = L.revolve([(0, 0), (0.95 * s / 2, 0), (rc, (rc - 0.95 * s / 2) * t30), (rc, m - (rc - 0.95 * s / 2) * t30),
                     (0.95 * s / 2, m), (0, m)])
    out = _internal_thread_cut(hexp.intersect(dbl), d, P, m)
    _CACHE[key] = out
    return out


def flange_nut(d, P=None):
    key = ("FN", d, P)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s, dc, m = FLANGE_NUT[int(round(d))]
    c = 0.15 * d
    flange = L.revolve([(0, 0), (dc / 2, 0), (dc / 2, c), (s / 2 * 1.02, c + (dc / 2 - s / 2) * math.tan(math.radians(25))),
                        (0, c + (dc / 2 - s / 2) * math.tan(math.radians(25)))])
    body = L.fuse(flange, _hex_head(s, m - c * 0.6, z0=c * 0.6))
    out = _internal_thread_cut(body, d, P, m)
    _CACHE[key] = out
    return out


def washer(d, kind="plain", od=None, h=None, id_=None):
    d1, d2, hh = WASHER.get(int(round(d)), (d + 0.5, 2 * d, 0.2 * d))
    d1, d2, hh = id_ or d1, od or d2, h or hh
    if kind == "sealing":           # podkładka uszczelniająca (miedź/aluminium) – pełny przekrój z fazkami
        return L.revolve([(d1 / 2, 0), (d2 / 2 - 0.3, 0), (d2 / 2, 0.3), (d2 / 2, hh - 0.3), (d2 / 2 - 0.3, hh), (d1 / 2, hh)])
    return L.revolve([(d1 / 2 + 0.2, 0), (d2 / 2, 0), (d2 / 2, hh), (d1 / 2, hh), (d1 / 2, 0.2)])


def dowel(d, length, hollow_id=None):
    ch = min(0.6, 0.08 * d)
    r = d / 2
    if hollow_id:
        ri = hollow_id / 2
        prof = [(ri, -length / 2), (r - ch, -length / 2), (r, -length / 2 + ch), (r, length / 2 - ch), (r - ch, length / 2), (ri, length / 2)]
    else:
        prof = [(0, -length / 2), (r - ch, -length / 2), (r, -length / 2 + ch), (r, length / 2 - ch), (r - ch, length / 2), (0, length / 2)]
    return L.revolve(prof)


def roll_pin(d, length):
    """Kołek sprężysty (ISO 8752): rurka z rozcięciem."""
    t = 0.1 * d + 0.2
    body = dowel(d, length, hollow_id=d - 2 * t)
    return L.cut(body, L.box(-0.06 * d, 0.06 * d, 0, d, -length, length))


def banjo_bolt(d, length, P=None, head_s=None, bore=None, eye=None):
    """Śruba drążona (banjo): łeb sześciokątny, otwór osiowy i poprzeczny.
    eye – odległość środka oczka (rowka i otworu poprzecznego) od powierzchni oporowej łba; domyślnie 0,45·L."""
    key = ("BANJO", d, length, P, head_s, bore, eye)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s = head_s or HEX_HEAD.get(int(round(d)), (1.6 * d, 0.6 * d))[0]
    k = 0.6 * d
    bore = bore or 0.4 * d
    ez = eye if eye is not None else length * 0.45
    tl = min(length - ez - 3.5, 1.5 * d) if eye is not None else min(length * 0.45, 1.5 * d)
    body = L.fuse(_hex_head(s, k), L.thread_solid(d, P, tl, z0=-length),
                  L.cyl("Z", d * 0.98, length - tl + 0.2, (0, 0, -length + tl - 0.1)))
    groove = L.revolve([(d / 2 - 0.9, -ez - 2.5), (d, -ez - 2.5), (d, -ez + 2.5), (d / 2 - 0.9, -ez + 2.5)])
    axial = L.cyl("Z", bore, length - ez + 2.0, (0, 0, -length - 0.1))
    cross = L.cyl("X", bore, 2 * d, (-d, 0, -ez))
    out = L.cut(body, groove, axial, cross)
    _CACHE[key] = out
    return out


def torx_flange_bolt(d, length, P, A, B, head_h, flange_d, flange_t, thread_len):
    """Śruba z łbem 'Torx zewnętrzny' i kołnierzem (np. śruba głowicy)."""
    key = ("ETX", d, length, P)
    if key in _CACHE:
        return _CACHE[key]
    fl = L.revolve([(0, 0), (flange_d / 2, 0), (flange_d / 2, flange_t), (A / 2 + 0.3, flange_t + 0.8), (0, flange_t + 0.8)])
    lobes = L.prism(L.plane("XY"), L.poly(L.hexalobular_outline(A, B)), head_h - flange_t, z0=flange_t)
    lobes = lobes.intersect(L.revolve([(0, flange_t), (A / 2 + 0.1, flange_t), (A / 2 + 0.1, head_h - 0.8), (A / 2 - 0.8, head_h),
                                       (0, head_h)]))
    shank_d = d - 1.0                                      # trzpień przewężony (śruby rozciągane) – ZAŁOŻENIE
    sh = L.cyl("Z", shank_d, length - thread_len + 0.2, (0, 0, -(length - thread_len) - 0.1))
    tr = L.revolve([(0, -(length - thread_len) - 1.0), (d / 2, -(length - thread_len) - 1.0), (shank_d / 2, -(length - thread_len) + 1.5),
                    (0, -(length - thread_len) + 1.5)])
    out = L.fuse(fl, lobes, sh, tr, L.thread_solid(d, P, thread_len, z0=-length))
    _CACHE[key] = out
    return out


def socket_plug(d, length, P=None, s_hex=None):
    """Korek gwintowany z gniazdem sześciokątnym, wkręcany na płasko (typ DIN 908 bez kołnierza): z = 0 – czoło zewnętrzne
    (zlicowane lub zagłębione), korpus z gwintem wzdłuż −Z (z = 0 … −length), gniazdo sześciokątne od czoła."""
    key = ("PLUG", d, length, P, s_hex)
    if key in _CACHE:
        return _CACHE[key]
    P = pitch(d, P)
    s_hex = s_hex or round(0.5 * d)
    body = L.fuse(L.thread_solid(d, P, length - 0.6, z0=-length, run_out=False),
                  L.revolve([(0, -0.7), (d / 2 - 0.35 * P, -0.7), (d / 2 - 0.35 * P - 0.5, 0.0), (0, 0.0)]))
    sock = L.prism(L.plane("XY"), L.poly(L.hex_outline(s_hex)), 0.55 * length, z0=-0.55 * length + 0.01)
    cone = L.revolve([(0, -0.55 * length - s_hex * 0.3), (s_hex / L.SQ3 + 0.01, -0.55 * length + 0.02), (0, -0.55 * length + 0.02)])
    out = L.cut(body, sock, cone)
    _CACHE[key] = out
    return out


def crank_pulley_bolt(d=14.0, length=47.0, P=1.5, washer_d=50.0, washer_t=5.0):
    """Śruba koła pasowego wału z podkładką oporową (LFH100160L – wymiary D): podkładka ⌀50 × 5 (z = 0 … 5, z = 0 –
    oparcie na czole piasty tłumika), na niej śruba z łbem z kołnierzem M14×1,5 (gwint na całej długości)."""
    key = ("CPB", d, length, P, washer_d, washer_t)
    if key in _CACHE:
        return _CACHE[key]
    ri = d / 2 + 0.25
    w = L.revolve([(ri + 0.4, 0.0), (washer_d / 2 - 0.6, 0.0), (washer_d / 2, 0.6), (washer_d / 2, washer_t - 0.6),
                   (washer_d / 2 - 0.6, washer_t), (ri, washer_t), (ri, 0.4)])
    bolt = flange_screw(d, length, P=P, full_thread=True).translate(Vec(0, 0, washer_t))
    out = L.fuse(w, bolt)
    _CACHE[key] = out
    return out


# ----------------------------------------------------------------------------------------------
# Dekoder numerów części Land Rover (śruby i nakrętki znormalizowane)
# ----------------------------------------------------------------------------------------------
LR_RULES = {
    "FS": ("Śruba z kołnierzem, gwint na całej długości", 1, "C",
           "Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, "
           "FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; "
           "Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm)"),
    "FB": ("Śruba z kołnierzem, częściowo gwintowana", 5, "C",
           "Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros "
           "(odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą"),
    "BH": ("Śruba z łbem sześciokątnym, częściowo gwintowana", 5, "D", "analogia do rodziny FB (długość × 5) – niepotwierdzona"),
    "FC": ("Śruba z kołnierzem", 5, "D", "analogia do rodziny FB – niepotwierdzona"),
    "FT": ("Śruba z kołnierzem", 1, "D", "analogia do rodziny FS – niepotwierdzona"),
    "SS": ("Wkręt", 1, "D", "analogia do rodziny FS – niepotwierdzona"),
    "SN": ("Wkręt", 1, "D", "analogia do rodziny FS – niepotwierdzona"),
    "GG": ("Wkręt", 1, "D", "analogia do rodziny FS – niepotwierdzona"),
    "TE": ("Szpilka dwustronna", 5, "D", "długość × 5 – założenie (wartość × 1 byłaby zbyt krótka dla szpilki)"),
    "FN": ("Nakrętka z kołnierzem", 0, "D", "M = cyfry 3–4 – analogia do rodzin śrub"),
    "NH": ("Nakrętka sześciokątna", 0, "D", "M = cyfry 3–4; NH104041L = M4 zgodne z zaciskiem M4 świecy żarowej"),
    "WA": ("Podkładka płaska", 0, "D", "M = cyfry 3–4 – analogia"),
    "WC": ("Podkładka", 0, "D", "M = cyfry 3–4 – analogia"),
}


# Numery spoza dekodowalnych rodzin – wymiary z opisu pozycji u sprzedawcy części (C)
LR_KNOWN = {
    "4378449": {"family": "FS", "desc": "Śruba z łbem sześciokątnym z kołnierzem", "d": 6, "length": 25, "status": "C",
                "evidence": "Rimmer Bros, pozycja 4378449: „Setscrew Flanged Head M6 x 25” (rimmerbros.com/Item--i-4378449, "
                            "odczyt 2026-12-22)"},
}


def decode_lr(pn: str):
    """Zwraca {'family','desc','d','length','status','evidence'} albo None (numer spoza znanych rodzin)."""
    if pn in LR_KNOWN:
        return dict(LR_KNOWN[pn])
    m = re.match(r"^(FS|FB|BH|FC|FT|SS|SN|GG|TE|FN|NH|WA|WC)1(\d{2})(\d{2})?(\d)?", pn)
    if not m:
        return None
    fam, dd, ll = m.group(1), int(m.group(2)), m.group(3)
    desc, mult, status, ev = LR_RULES[fam]
    length = int(ll) * mult if (ll and mult) else None
    return {"family": fam, "desc": desc, "d": dd, "length": length, "status": status, "evidence": ev}
