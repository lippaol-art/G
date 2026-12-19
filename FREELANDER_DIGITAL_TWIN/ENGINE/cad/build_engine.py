#!/usr/bin/env python3
"""
Parametryczny model CAD silnika L-Series 2.0 TCIE (20T2N) – Freelander I MY1999.

Wejście:
    DATABASE/data/specs.json              (średnica, skok – status B)
    ENGINE/cad/params_l_series.json       (pozostałe wymiary – w większości ZAŁOŻENIA, status D)
    ENGINE/data/engine_bom_l_series.json  (numery części i ID pozycji BOM)
Wyjście (MODELS_3D/engine_l_series/):
    step/<part_key>.step   – bryła CAD każdego typu części (jedna na typ, bez duplikatów)
    engine_l_series.glb    – złożenie (glTF 2.0, Y w górę, metry), węzły = instancje części
    manifest.json          – typy części, instancje, transformacje, statusy QA, jednostki demontażu

Uruchomienie:  python ENGINE/cad/build_engine.py [--no-step]
Ważne: geometria ma charakter rekonstrukcji przybliżonej (status D) wszędzie tam, gdzie wymiar
pochodzi z params_l_series.json ze statusem D. Status części = najsłabszy status użytych wymiarów.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "MODELS_3D" / "engine_l_series"
STATUS_ORDER = "ABCDE"

# ----------------------------------------------------------------------------------------------
# Parametry
# ----------------------------------------------------------------------------------------------
specs = {e["id"]: e for e in json.load(open(ROOT / "DATABASE/data/specs.json", encoding="utf-8"))["specs"]}
P = json.load(open(ROOT / "ENGINE/cad/params_l_series.json", encoding="utf-8"))["params"]
assert abs(P["bore"]["value"] - specs["eng.bore"]["value"]) < 1e-9, "bore: params != specs"
assert abs(P["stroke"]["value"] - specs["eng.stroke"]["value"]) < 1e-9, "stroke: params != specs"


def v(name):
    return P[name]["value"]


BORE, STROKE = v("bore"), v("stroke")
R = STROKE / 2.0                      # promień wykorbienia 44.45 (B)
L = v("conrod_length")                # D
S = v("bore_spacing")                 # D
CH = v("piston_compression_h")        # D
XC = [(i - 1.5) * S for i in range(4)]          # osie cylindrów 1..4 (cyl. 1 od strony rozrządu, -X)
DECK = R + L + CH                      # denko tłoka w GMP na wysokości płaszczyzny bloku (założenie: brak wystawania)
GASKET_T = v("head_gasket_t")
HEAD_Z0 = DECK + GASKET_T              # dolna płaszczyzna głowicy
CAM_Z = HEAD_Z0 + v("valve_len") + v("tappet_h") + v("cam_base_r")
MAIN_X = [XC[0] - S / 2 + k * S for k in range(5)]   # czopy główne (5 – założenie D)
BLOCK_X0 = XC[0] - S / 2 - v("block_end_margin")
BLOCK_X1 = XC[3] + S / 2 + v("block_end_margin")
FRONT_X = BLOCK_X0 - 22.0              # płaszczyzna paska rozrządu (D)
REAR_X = BLOCK_X1 + 18.0               # płaszczyzna koła zamachowego (D)

engine_bom = json.load(open(ROOT / "ENGINE/data/engine_bom_l_series.json", encoding="utf-8"))["items"]
BOM_BY_PN = {}
for it in engine_bom:
    for pn in it["part_numbers"]:
        BOM_BY_PN.setdefault(pn["no"], it)


def worst(*statuses):
    return max(statuses, key=STATUS_ORDER.index)


def pstat(*names):
    return worst(*[P[n]["status"] for n in names])


# ----------------------------------------------------------------------------------------------
# Rejestr typów części i instancji
# ----------------------------------------------------------------------------------------------
PART_TYPES: dict[str, dict] = {}
INSTANCES: list[dict] = []
SHAPES: dict[str, cq.Shape] = {}

MAT = {  # klasa materiału -> kolor wizualny (RGBA). Właściwości fizyczne: patrz DATABASE/data/materials.json
    "cast_iron": (0.42, 0.43, 0.45, 1.0),
    "aluminium": (0.75, 0.77, 0.80, 1.0),
    "steel": (0.55, 0.57, 0.60, 1.0),
    "steel_dark": (0.30, 0.31, 0.33, 1.0),
    "rubber": (0.08, 0.08, 0.08, 1.0),
    "plastic": (0.12, 0.12, 0.13, 1.0),
    "composite": (0.55, 0.50, 0.35, 1.0),
    "bearing": (0.72, 0.58, 0.35, 1.0),
    "unknown": (0.70, 0.30, 0.70, 1.0),
}


# Funkcja części – opis ogólny (wiedza o budowie silnika wysokoprężnego, status C). Elementy specyficzne dla
# L-Series pochodzą z katalogu części (struktura sekcji, ilości) lub ze specs.json – wskazano je w tekście.
FUNCTION_PL = {
    "cyl_block": "Korpus silnika: cylindry, gniazda łożysk głównych, kanały olejowe i chłodzące; przenosi siły spalania; baza montażowa.",
    "main_cap": "Zamyka od dołu gniazdo łożyska głównego i wraz z blokiem ustala położenie wału korbowego.",
    "main_shell": "Wymienna panewka ślizgowa łożyska głównego – smarowana olejem powierzchnia nośna czopa.",
    "crankshaft": "Zamienia ruch posuwisto-zwrotny tłoków na obrotowy; przeciwciężary równoważą siły bezwładności.",
    "flywheel": "Magazynuje energię i wygładza obroty; wieniec współpracuje z rozrusznikiem, powierzchnia cierna – ze sprzęgłem.",
    "piston": "Przenosi ciśnienie gazów na korbowód; komora spalania w denku tłoka (wtrysk bezpośredni – wersja „Di”).",
    "piston_ring_1": "Pierścień uszczelniający (kompresyjny): szczelność komory spalania, odprowadzanie ciepła do gładzi.",
    "piston_ring_2": "Drugi pierścień: wspomaga uszczelnienie i zgarnia nadmiar oleju (typowy układ 3 pierścieni – C).",
    "piston_ring_3": "Pierścień zgarniający olej: reguluje grubość filmu olejowego na gładzi cylindra.",
    "gudgeon_pin": "Przegubowo łączy tłok z główką korbowodu.",
    "pin_circlip": "Zabezpiecza sworzeń tłokowy przed przesunięciem osiowym.",
    "conrod": "Łączy tłok z wałem korbowym; przenosi siły gazowe i bezwładności.",
    "conrod_cap": "Zamyka stopę korbowodu na czopie korbowym.",
    "small_end_bush": "Łożysko ślizgowe sworznia tłokowego w główce korbowodu.",
    "bigend_shell": "Wymienna panewka ślizgowa czopa korbowego.",
    "rod_bolt": "Śruba pokrywy stopy korbowodu – napięcie wstępne zapewnia docisk pokrywy.",
    "rod_nut": "Nakrętka śruby korbowodu.",
    "head_gasket": "Uszczelnia głowicę z blokiem (komory spalania, kanały oleju i cieczy). Katalog: 3 grubości rozróżniane otworami;"
                   " kryterium doboru – do potwierdzenia w instrukcji serwisowej.",
    "cyl_head": "Zamyka cylindry od góry: kanały dolotowe/wydechowe, gniazda i prowadnice zaworów, wtryskiwacze, świece żarowe, łoża wałka.",
    "head_bolt": "Dociska głowicę do bloku przez uszczelkę (10 szt. wg katalogu).",
    "camshaft": "Krzywki sterują zaworami w kolejności pracy cylindrów; 1/2 prędkości wału; tylny koniec napędza pasek pompy wtryskowej.",
    "tappet": "Przenosi ruch krzywki na zawór; element hydrauliczny kasuje luz zaworowy.",
    "valve_inlet": "Otwiera i zamyka dopływ powietrza do cylindra.",
    "valve_exhaust": "Otwiera i zamyka wylot spalin z cylindra; pracuje w najwyższej temperaturze.",
    "valve_spring": "Zamyka zawór i utrzymuje kontakt popychacza z krzywką.",
    "spring_cap": "Talerzyk przenoszący siłę sprężyny na trzonek zaworu przez kliny.",
    "valve_collet": "Klin (połówka) mocujący talerzyk sprężyny na trzonku zaworu.",
    "valve_guide": "Prowadzi trzonek zaworu współosiowo z gniazdem i odprowadza ciepło.",
    "seat_insert_in": "Wstawione gniazdo zaworu dolotowego – przylgnia odporna na zużycie.",
    "seat_insert_ex": "Wstawione gniazdo zaworu wydechowego – przylgnia odporna na zużycie i temperaturę.",
    "cam_cover": "Zamyka od góry komorę wałka rozrządu i popychaczy; utrzymuje olej wewnątrz głowicy.",
    "engine_cover": "Górna osłona silnika (akustyczna/estetyczna).",
    "crank_gear": "Koło zębate paska rozrządu na wale korbowym.",
    "cam_gear": "Koło zębate wałka rozrządu – przełożenie 2:1 względem wału korbowego.",
    "tensioner": "Utrzymuje napięcie przedniego paska rozrządu.",
    "idler": "Prowadzi pasek rozrządu i zwiększa kąt opasania kół.",
    "timing_belt_front": "Synchronizuje wałek rozrządu z wałem korbowym; 114 lub 112 zębów zależnie od numeru silnika (katalog).",
    "crank_damper": "Koło pasowe napędu osprzętu z tłumikiem drgań skrętnych wału.",
    "timing_cover_upper": "Osłania górną część napędu rozrządu.",
    "timing_cover_lower": "Osłania dolną część napędu rozrządu.",
    "cam_gear_rear": "Koło na tylnym końcu wałka rozrządu – napęd tylnego paska (pompa wtryskowa).",
    "pump_gear": "Koło zębate wałka pompy wtryskowej.",
    "timing_belt_rear": "Napędza pompę wtryskową od tylnego końca wałka rozrządu.",
    "injection_pump": "Pompa rozdzielaczowa sterowana elektronicznie (Bosch VP37 – C): wytwarza ciśnienie i dawkuje paliwo do wtryskiwaczy.",
    "injector": "Rozpyla paliwo w komorze spalania. Nr 1 (MSC100610) ma przewód (flylead) – w układach VP37 typowo czujnik ruchu"
                " iglicy (interpretacja, niepotwierdzona).",
    "glow_plug": "Podgrzewa komorę spalania przy zimnym rozruchu; 3 lub 4 świece zależnie od numeru silnika (katalog).",
    "oil_sump": "Zbiornik oleju; zamyka skrzynię korbową od dołu.",
    "oil_strainer": "Wstępnie filtruje olej zasysany przez pompę oleju.",
    "oil_pump": "Wytwarza ciśnienie oleju w układzie smarowania.",
    "oil_filter": "Oczyszcza olej przed doprowadzeniem do łożysk.",
    "water_pump": "Wymusza obieg cieczy chłodzącej (sposób napędu w L-Series – niepotwierdzony w źródłach projektu).",
    "turbo": "Energia spalin napędza turbinę, która spręża powietrze dolotowe (sprężarka).",
    "exhaust_manifold": "Zbiera spaliny z cylindrów i kieruje je do turbiny.",
    "inlet_manifold": "Rozprowadza powietrze doładowane do kanałów dolotowych głowicy.",
    "alternator": "Wytwarza energię elektryczną; zintegrowana pompa podciśnienia (katalog) zasila m.in. serwo hamulców.",
    "starter": "Obraca wał korbowy przez wieniec koła zamachowego podczas rozruchu.",
}


def part_type(key, shape, *, name_pl, name_en, part_no, material, status, status_reason, params=(), material_status="D",
              material_source="ZAŁOŻENIE", system=None):
    """system: kod systemu, gdy część nie ma pozycji w katalogu (klasyfikacja projektu, nie dane producenta)."""
    bom = BOM_BY_PN.get(part_no) if part_no else None
    if bom and system and system != bom["system"]:
        raise ValueError(f"{key}: system {system} różny od systemu pozycji BOM {bom['system']}")
    if not bom and not system:
        raise ValueError(f"{key}: brak pozycji BOM – podaj system jawnie")
    bb = shape.BoundingBox()
    PART_TYPES[key] = {
        "key": key,
        "name_pl": name_pl,
        "name_en": name_en,
        "function_pl": FUNCTION_PL.get(key),
        "function_status": "C" if key in FUNCTION_PL else "E",
        "part_no": part_no,
        "bom_id": bom["id"] if bom else None,
        "bom_qty": bom["qty"] if bom else None,
        "bom_source": bom["source"] if bom else None,
        "system": bom["system"] if bom else system,
        "system_source": "bom" if bom else "klasyfikacja projektu (brak pozycji w katalogu)",
        "material_class": material,
        "material_status": material_status,
        "material_source": material_source,
        "qa_status": status,
        "qa_reason": status_reason,
        "params": list(params),
        "bbox_mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
        "volume_mm3": round(shape.Volume(), 1),
        "step": f"step/{key}.step",
    }
    SHAPES[key] = shape
    return key


BOM_INST_COUNT: dict[str, int] = {}


def node_name(iid):
    """Nazwa węzła glTF: three.js usuwa z nazw znaki . : / [ ] – stosujemy '_'."""
    return iid.replace(".", "_")


def inst(iid, key, *, unit, pos=(0, 0, 0), rot_x_deg=0.0, rot_y_deg=0.0, rot_z_deg=0.0, parent=None, role=None, cyl=None, extra=None):
    bom_id = PART_TYPES[key]["bom_id"]
    override = (extra or {}).get("part_no_override")
    if override:                       # instancja o innym numerze niż typ (np. wtryskiwacz 1 z przewodem)
        bom_id = BOM_BY_PN[override]["id"]
    bom_inst = None
    if bom_id:
        BOM_INST_COUNT[bom_id] = BOM_INST_COUNT.get(bom_id, 0) + 1
        bom_inst = f"{bom_id}#{BOM_INST_COUNT[bom_id]}"
    d = {"id": iid, "node": node_name(iid), "bom_instance": bom_inst, "part": key, "unit": unit,
         "parent": parent, "pos_mm": [round(c, 4) for c in pos],
         "rot_deg": [rot_x_deg, rot_y_deg, rot_z_deg], "role": role, "cyl": cyl}
    if extra:
        d.update(extra)
    INSTANCES.append(d)
    return iid


# ----------------------------------------------------------------------------------------------
# Geometria – funkcje pomocnicze
# ----------------------------------------------------------------------------------------------
def cyl_x(d, length, x0=0.0):
    """Walec o osi X od x0 do x0+length."""
    return cq.Workplane("YZ").workplane(offset=x0).circle(d / 2).extrude(length).val()


def tube_x(od, id_, length, x0=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).circle(od / 2).circle(id_ / 2).extrude(length).val()


def cyl_z(d, h, z0=0.0):
    return cq.Workplane("XY").workplane(offset=z0).circle(d / 2).extrude(h).val()


def tube_z(od, id_, h, z0=0.0):
    return cq.Workplane("XY").workplane(offset=z0).circle(od / 2).circle(id_ / 2).extrude(h).val()


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()


# ----------------------------------------------------------------------------------------------
# Części ruchome
# ----------------------------------------------------------------------------------------------
def make_piston():
    d = BORE - v("piston_clearance")
    H, ch = v("piston_total_h"), CH
    top = ch                      # denko nad osią sworznia
    bottom = top - H
    body = cq.Workplane("XY").workplane(offset=bottom).circle(d / 2).extrude(H)
    # komora spalania w denku
    body = body.cut(cq.Workplane("XY").workplane(offset=top - v("piston_bowl_depth")).circle(v("piston_bowl_d") / 2)
                    .extrude(v("piston_bowl_depth") + 1))
    # rowki pierścieni
    z = top - 6.0
    for w in v("ring_widths"):
        groove = cq.Workplane("XY").workplane(offset=z - w).circle(d / 2 + 1).circle(d / 2 - 3.6).extrude(w)
        body = body.cut(groove)
        z -= w + 3.0
    # wnętrze (płaszcz) i otwór sworznia
    body = body.cut(cq.Workplane("XY").workplane(offset=bottom - 1).circle(d / 2 - 5).extrude(H - 18))
    body = body.cut(cq.Workplane("YZ").workplane(offset=-d / 2 - 1).circle(v("pin_d") / 2).extrude(d + 2))
    return body.val()


def make_ring(width):
    d = BORE
    return cq.Workplane("XY").circle(d / 2).circle(d / 2 - 3.3).extrude(width).val()


def make_pin():
    return tube_x(v("pin_d"), v("pin_d") - 12, v("pin_l"), -v("pin_l") / 2)


def make_circlip():
    return tube_x(v("pin_d") + 4, v("pin_d") - 2, 1.5, -0.75)


def make_conrod():
    """Korbowód bez pokrywy; początek układu = oś stopy (czop korbowy), oś X = oś czopa, główka w +Z."""
    be_bore = v("crankpin_d") + 2 * v("bearing_shell_t")
    be_od = be_bore + 22
    se_od = v("pin_d") + 4 + 12
    w = 22.0
    big = cq.Workplane("YZ").workplane(offset=-w / 2).circle(be_od / 2).extrude(w)
    big = big.cut(cq.Workplane("XY").box(w + 2, be_od + 2, be_od / 2 + 1, centered=(True, True, False))
                  .translate((0, 0, -be_od / 2 - 1)))                  # dolna połowa = pokrywa
    small = cq.Workplane("YZ").workplane(offset=-w / 2).center(0, L).circle(se_od / 2).extrude(w)
    shank = (cq.Workplane("XY").box(w * 0.55, 20, L - be_od / 2 - se_od / 2 + 8, centered=(True, True, False))
             .translate((0, 0, be_od / 2 - 4)))
    flange = (cq.Workplane("XY").box(w, 6, L - be_od / 2 - se_od / 2 + 8, centered=(True, True, False))
              .translate((0, 7, be_od / 2 - 4)))
    flange2 = flange.translate((0, -14, 0))
    rod = big.union(small).union(shank).union(flange).union(flange2)
    rod = rod.cut(cq.Workplane("YZ").workplane(offset=-w).circle(be_bore / 2).extrude(2 * w))
    rod = rod.cut(cq.Workplane("YZ").workplane(offset=-w).center(0, L).circle((v("pin_d") + 4) / 2).extrude(2 * w))
    return rod.val()


def make_rod_cap():
    be_bore = v("crankpin_d") + 2 * v("bearing_shell_t")
    be_od = be_bore + 22
    w = 22.0
    cap = cq.Workplane("YZ").workplane(offset=-w / 2).circle(be_od / 2).extrude(w)
    cap = cap.cut(cq.Workplane("XY").box(w + 2, be_od + 2, be_od / 2 + 1, centered=(True, True, False)))
    cap = cap.cut(cq.Workplane("YZ").workplane(offset=-w).circle(be_bore / 2).extrude(2 * w))
    return cap.val()


def make_small_end_bush():
    return tube_x(v("pin_d") + 4, v("pin_d"), 22.0, -11.0)


def make_shell(inner_d, width):
    """Panewka – półpanewka (górna połowa, Z>=0)."""
    t = v("bearing_shell_t")
    s = cq.Workplane("YZ").workplane(offset=-width / 2).circle(inner_d / 2 + t).circle(inner_d / 2).extrude(width)
    s = s.cut(cq.Workplane("XY").box(width + 2, inner_d + 2 * t + 2, inner_d / 2 + t + 1, centered=(True, True, False))
              .translate((0, 0, -(inner_d / 2 + t + 1))))
    return s.val()


def make_rod_bolt():
    shank = cyl_z(9.0, 52.0, -26.0)
    head = cq.Workplane("XY").workplane(offset=-32.0).polygon(6, 15.0).extrude(6.0).val()
    return shank.fuse(head)


def make_rod_nut():
    return (cq.Workplane("XY").polygon(6, 15.5).extrude(9.0).cut(cq.Workplane("XY").circle(4.5).extrude(9.0))).val()


def hull_plate_yz(circles, x0, thickness, n=48):
    """Płyta w płaszczyźnie YZ (normalna X) = otoczka wypukła okręgów [(y, z, r)], grubość wzdłuż +X."""
    from scipy.spatial import ConvexHull
    pts = []
    for (cy, cz, r) in circles:
        for k in range(n):
            a = 2 * math.pi * k / n
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    arr = np.array(pts)
    h = ConvexHull(arr)
    outline = [tuple(arr[j]) for j in h.vertices]
    return cq.Workplane("YZ").workplane(offset=x0).polyline(outline).close().extrude(thickness).val()


def make_crankshaft():
    jd, pd, jw = v("main_journal_d"), v("crankpin_d"), v("journal_w")
    tw = 16.0                                   # grubość ramienia (D)
    phases = v("crank_pin_phase_deg")
    shaft = None
    for x in MAIN_X:
        j = cyl_x(jd, jw, x - jw / 2)
        shaft = j if shaft is None else shaft.fuse(j)
    for i, xc in enumerate(XC):
        a = math.radians(phases[i])
        py, pz = -R * math.sin(a), R * math.cos(a)
        pin = cq.Workplane("YZ").workplane(offset=xc - jw / 2).center(py, pz).circle(pd / 2).extrude(jw).val()
        shaft = shaft.fuse(pin)
        for side in (-1, 1):
            x0 = xc + jw / 2 if side > 0 else xc - jw / 2 - tw
            web = hull_plate_yz([(0.0, 0.0, jd / 2 + 6), (py, pz, pd / 2 + 8)], x0, tw)
            cw = cq.Workplane("YZ").workplane(offset=x0).circle(R + 28).extrude(tw).val()
            half = (cq.Workplane("YZ").workplane(offset=x0 - 1).center(0, -(R + 30) / 2).rect(2 * (R + 30), R + 30)
                    .extrude(tw + 2).val().rotate((0, 0, 0), (1, 0, 0), math.degrees(a)))
            shaft = shaft.fuse(web).fuse(cw.intersect(half))
    nose_x0 = FRONT_X - 72.0
    nose = cyl_x(36.0, (MAIN_X[0] - jw / 2) - nose_x0, nose_x0)
    flange = cyl_x(88.0, 14.0, MAIN_X[-1] + jw / 2)
    tail = cyl_x(60.0, REAR_X - (MAIN_X[-1] + jw / 2 + 14.0), MAIN_X[-1] + jw / 2 + 14.0)
    return shaft.fuse(nose).fuse(flange).fuse(tail).clean()


def make_flywheel():
    t = v("flywheel_t")
    fw = cq.Workplane("YZ").circle(v("flywheel_d") / 2).extrude(t)
    fw = fw.cut(cq.Workplane("YZ").workplane(offset=t - 8).circle(v("flywheel_d") / 2 - 14).circle(70).extrude(8))
    fw = fw.cut(cq.Workplane("YZ").circle(20).extrude(t))
    ring = cq.Workplane("YZ").workplane(offset=4).circle(v("flywheel_d") / 2 + 6).circle(v("flywheel_d") / 2 - 1).extrude(12)
    return fw.union(ring).val()


def make_pulley(d, w, bore=20.0, teeth=None):
    p = cq.Workplane("YZ").circle(d / 2).circle(bore / 2).extrude(w)
    flange = cq.Workplane("YZ").circle(d / 2 + 4).circle(bore / 2).extrude(2.0)
    return p.union(flange).union(flange.translate((w - 2.0, 0, 0))).val()


def make_damper():
    d = v("damper_d")
    p = cq.Workplane("YZ").circle(d / 2).circle(18).extrude(30)
    p = p.cut(cq.Workplane("YZ").workplane(offset=6).circle(d / 2 - 10).circle(40).extrude(24))
    grooves = None
    for k in range(5):
        g = cq.Workplane("YZ").workplane(offset=8 + k * 4.2).circle(d / 2 + 1).circle(d / 2 - 2).extrude(1.6)
        grooves = g if grooves is None else grooves.union(g)
    return p.cut(grooves).val()


def make_belt(c1, r1, c2, r2, width, x0, t=4.0, extra=None):
    """Pas zębaty jako pierścień obejmujący koła (uproszczenie: obwiednia wypukła okręgów)."""
    pts = []
    circles = [(c1, r1), (c2, r2)] + (extra or [])
    for (cy, cz), r in circles:
        for k in range(72):
            a = 2 * math.pi * k / 72
            pts.append((cy + (r + t) * math.cos(a), cz + (r + t) * math.sin(a)))
    from scipy.spatial import ConvexHull  # noqa: E402  (scipy jest zależnością trimesh)
    hull = ConvexHull(np.array(pts))
    outer = [tuple(np.array(pts)[i]) for i in hull.vertices]
    pts_in = []
    for (cy, cz), r in circles:
        for k in range(72):
            a = 2 * math.pi * k / 72
            pts_in.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    hull_in = ConvexHull(np.array(pts_in))
    inner = [tuple(np.array(pts_in)[i]) for i in hull_in.vertices]
    o = cq.Workplane("YZ").workplane(offset=x0).polyline(outer).close().extrude(width)
    i = cq.Workplane("YZ").workplane(offset=x0 - 1).polyline(inner).close().extrude(width + 2)
    return o.cut(i).val()


def make_camshaft():
    d = v("cam_shaft_d")
    x0, x1 = FRONT_X - 30.0, REAR_X + 25.0
    shaft = cyl_x(d, x1 - x0, x0)
    for x in MAIN_X:
        shaft = shaft.fuse(cyl_x(d + 10, 18.0, x - 9.0))
    lobes = []
    for i, xc in enumerate(XC):
        for kind, dx in (("exh", -v("valve_x_offset")), ("inl", v("valve_x_offset"))):
            ang = cam_lobe_angle(i, kind)
            lobe = make_lobe().rotate((0, 0, 0), (1, 0, 0), ang).translate((xc + dx, 0, 0))
            shaft = shaft.fuse(lobe)
    return shaft.clean()


def make_lobe():
    """Krzywka: otoczka wypukła okręgu bazowego i okręgu noska; nosek w kierunku +Z (wznios = valve_lift).
    Dla popychacza płaskiego wznios = funkcja podparcia profilu − r_b:
        h(φ) = max(0, (r_b + wznios − r_n)·cos φ − (r_b − r_n)),  φ – kąt wałka od szczytu."""
    rb, lift, w, rn = v("cam_base_r"), v("valve_lift"), v("cam_lobe_w"), v("cam_nose_r")
    hull_pts = []
    for k in range(64):
        a = 2 * math.pi * k / 64
        hull_pts.append((rb * math.cos(a), rb * math.sin(a)))
        hull_pts.append((rn * math.cos(a), rb + lift - rn + rn * math.sin(a)))
    from scipy.spatial import ConvexHull
    h = ConvexHull(np.array(hull_pts))
    outline = [tuple(np.array(hull_pts)[j]) for j in h.vertices]
    return cq.Workplane("YZ").workplane(offset=-w / 2).polyline(outline).close().extrude(w).val()


def firing_tdc_deg(i):
    """Kąt OWK (0..720) GMP sprężania cylindra i (0-based) dla kolejności zapłonu."""
    order = v("firing_order")
    return 180.0 * order.index(i + 1)


def cam_lobe_angle(i, kind):
    """Kąt obrotu krzywki (wokół +X) w pozycji montażowej (OWK = 0), tak by szczyt wzniosu wypadł
    przy OWK = GMP_i + peak. Krzywka bazowa (make_lobe) ma nosek w kierunku +Z."""
    peak = v("inlet_peak_deg") if kind == "inl" else v("exhaust_peak_deg")
    crank_at_peak = firing_tdc_deg(i) + peak
    # popychacz leży POD wałkiem (kierunek -Z): maks. wznios, gdy nosek wskazuje -Z, tj. gdy
    # kąt_montażowy + θ/2 = 180° (wałek obraca się wokół +X z prędkością θ/2)
    return (180.0 - crank_at_peak / 2.0) % 360.0


def make_valve(head_d):
    vl, sd = v("valve_len"), v("valve_stem_d")
    head = cq.Workplane("XY").circle(head_d / 2).workplane(offset=2.5).circle(head_d / 2 - 1.5).loft()
    neck = cq.Workplane("XY").workplane(offset=2.5).circle(head_d / 2 - 1.5).workplane(offset=10).circle(sd / 2).loft()
    stem = cq.Workplane("XY").workplane(offset=12.5).circle(sd / 2).extrude(vl - 12.5)
    return head.union(neck).union(stem).val()


def make_spring():
    od, wire, fl, n = v("spring_od"), v("spring_wire"), v("spring_free_l"), v("spring_coils")
    rm = (od - wire) / 2
    pitch = (fl - wire) / n
    helix = cq.Wire.makeHelix(pitch=pitch, height=fl - wire, radius=rm)
    prof = cq.Workplane("XZ").center(rm, 0).circle(wire / 2)
    spring = prof.sweep(cq.Workplane().add(helix), isFrenet=True)
    return spring.val().translate((0, 0, wire / 2))


def make_spring_cap():
    return (cq.Workplane("XY").circle(v("spring_od") / 2 + 1).circle(5.0).extrude(3.0)
            .union(cq.Workplane("XY").workplane(offset=3.0).circle(8.0).circle(5.0).extrude(5.0))).val()


def make_collet():
    c = cq.Workplane("XY").circle(5.0).circle(v("valve_stem_d") / 2).extrude(8.0)
    return c.cut(cq.Workplane("XY").box(12, 12, 10, centered=(False, True, False)).translate((0, 0, -1))).val()


def make_tappet():
    d, h = v("tappet_d"), v("tappet_h")
    t = cq.Workplane("XY").circle(d / 2).extrude(h)
    return t.cut(cq.Workplane("XY").circle(d / 2 - 2).extrude(h - 3)).val()


def make_valve_guide():
    return tube_z(13.0, v("valve_stem_d"), 45.0)


def make_seat_insert(d):
    return tube_z(d + 4, d - 6, 7.0)


# ----------------------------------------------------------------------------------------------
# Części nieruchome (obwiednie – status D)
# ----------------------------------------------------------------------------------------------
def make_block():
    W = v("block_width")
    z0 = v("block_skirt_z")
    blk = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0, W, DECK - z0, centered=False).translate((BLOCK_X0, -W / 2, z0))
    for xc in XC:
        blk = blk.cut(cq.Workplane("XY").workplane(offset=DECK - 150).center(xc, 0).circle(BORE / 2).extrude(151))
    # komora korbowa (przestrzeń na wykorbienia i przeciwwagi) – między przegrodami łożysk głównych
    for k in range(4):
        x0 = MAIN_X[k] + 12.0
        x1 = MAIN_X[k + 1] - 12.0
        blk = blk.cut(cq.Workplane("YZ").workplane(offset=x0).circle(R + 36).extrude(x1 - x0))
    # gniazda łożysk głównych
    blk = blk.cut(cq.Workplane("YZ").workplane(offset=BLOCK_X0 - 1).circle(v("main_journal_d") / 2 + v("bearing_shell_t"))
                  .extrude(BLOCK_X1 - BLOCK_X0 + 2))
    # dolna strona otwarta pod pokrywy łożysk
    blk = blk.cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 20, W - 30, -z0 + 1, centered=False)
                  .translate((BLOCK_X0 + 10, -W / 2 + 15, z0 - 1)))
    # otwory śrub głowicy (10 – liczba B, położenie D)
    for x in MAIN_X:
        for y in (-62.0, 62.0):
            blk = blk.cut(cq.Workplane("XY").workplane(offset=DECK - 110).center(x, y).circle(6.0).extrude(111))
    return blk.val()


def make_main_cap():
    jd = v("main_journal_d") + 2 * v("bearing_shell_t")
    c = cq.Workplane("XY").box(24.0, 120.0, 40.0, centered=(True, True, False)).translate((0, 0, -40.0))
    c = c.cut(cq.Workplane("YZ").workplane(offset=-13).circle(jd / 2).extrude(26))
    return c.val()


def make_head():
    W = v("block_width") - 6
    H = v("head_h")
    hd = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0, W, H, centered=False).translate((BLOCK_X0, -W / 2, HEAD_Z0))
    # komora wałka rozrządu (nośnik) – otwarta od góry
    hd = hd.cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 + 2, 74.0, HEAD_Z0 + H - (CAM_Z - 32.0) + 1, centered=False)
                .translate((BLOCK_X0 - 1, -37.0, CAM_Z - 32.0)))
    # gniazda popychaczy i prowadnic zaworów
    for xc in XC:
        for dx in (-v("valve_x_offset"), v("valve_x_offset")):
            hd = hd.cut(cq.Workplane("XY").workplane(offset=HEAD_Z0 + v("valve_len") - 6).center(xc + dx, 0)
                        .circle(v("tappet_d") / 2 + 0.5).extrude(H))
            hd = hd.cut(cq.Workplane("XY").workplane(offset=HEAD_Z0 - 1).center(xc + dx, 0).circle(v("valve_stem_d") / 2 + 3)
                        .extrude(v("valve_len")))
    # kanały dolotowe (+Y) i wydechowe (-Y) – uproszczone
    for xc in XC:
        hd = hd.cut(cq.Workplane("XZ").workplane(offset=-W / 2 - 1).center(xc + v("valve_x_offset"), HEAD_Z0 + 22)
                    .rect(26, 22).extrude(-(W / 2)))
        hd = hd.cut(cq.Workplane("XZ").workplane(offset=W / 2 + 1).center(xc - v("valve_x_offset"), HEAD_Z0 + 22)
                    .rect(24, 20).extrude(W / 2))
    # otwory śrub głowicy
    for x in MAIN_X:
        for y in (-62.0, 62.0):
            hd = hd.cut(cq.Workplane("XY").workplane(offset=HEAD_Z0 - 1).center(x, y).circle(6.0).extrude(H + 2))
    return hd.val()


def make_head_gasket():
    W = v("block_width") - 6
    g = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 4, W, GASKET_T, centered=False).translate((BLOCK_X0 + 2, -W / 2, DECK))
    for xc in XC:
        g = g.cut(cq.Workplane("XY").workplane(offset=DECK - 1).center(xc, 0).circle(BORE / 2 + 1).extrude(GASKET_T + 2))
    for x in MAIN_X:
        for y in (-62.0, 62.0):
            g = g.cut(cq.Workplane("XY").workplane(offset=DECK - 1).center(x, y).circle(6.0).extrude(GASKET_T + 2))
    return g.val()


def make_head_bolt():
    d, l = v("head_bolt_d"), v("head_bolt_l")
    shank = cyl_z(d, l, -l)
    head = cq.Workplane("XY").polygon(6, d * 1.9).extrude(9.0).val()
    washer = tube_z(d * 2.2, d + 0.5, 2.5, -2.5)
    return shank.fuse(head).fuse(washer)


def make_cam_cover():
    W = v("block_width") - 20
    z0 = HEAD_Z0 + v("head_h")
    c = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 10, W, 42.0, centered=False).translate((BLOCK_X0 + 5, -W / 2, z0))
    c = c.edges("|X and >Z").fillet(14.0)
    c = c.cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 18, W - 8, 38.0, centered=False)
              .translate((BLOCK_X0 + 9, -W / 2 + 4, z0 - 1)))
    filler = cq.Workplane("XY").workplane(offset=z0 + 30).center(XC[2] + 20, 30).circle(16).extrude(14)
    return c.union(filler).val()


def make_engine_cover():
    z0 = HEAD_Z0 + v("head_h") + 46.0
    c = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 + 10, v("block_width") + 30, 28.0, centered=False) \
        .translate((BLOCK_X0 - 5, -(v("block_width") + 30) / 2, z0))
    c = c.edges("|X and >Z").fillet(12.0)
    c = c.cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 + 4, v("block_width") + 24, 25.0, centered=False)
              .translate((BLOCK_X0 - 2, -(v("block_width") + 24) / 2, z0 - 1)))
    return c.val()


def make_sump():
    z_top = v("block_skirt_z")
    depth = v("sump_depth")
    W = v("block_width")
    s = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0, W, depth, centered=False).translate((BLOCK_X0, -W / 2, z_top - depth))
    s = s.cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 8, W - 8, depth, centered=False)
              .translate((BLOCK_X0 + 4, -W / 2 + 4, z_top - depth + 4)))
    flange = cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0, W, 6, centered=False).translate((BLOCK_X0, -W / 2, z_top - 6)) \
        .cut(cq.Workplane("XY").box(BLOCK_X1 - BLOCK_X0 - 16, W - 16, 8, centered=False)
             .translate((BLOCK_X0 + 8, -W / 2 + 8, z_top - 7)))
    return s.union(flange).val()


def make_strainer():
    z_top = v("block_skirt_z")
    pipe = cyl_z(22.0, 110.0, z_top - 120.0)
    disc = cyl_z(90.0, 12.0, z_top - 132.0)
    return pipe.fuse(disc)


def make_timing_cover(upper=True):
    zc = CAM_Z if upper else 0.0
    h = 260.0 if upper else 240.0
    z0 = (CAM_Z - 110.0) if upper else -120.0
    c = cq.Workplane("YZ").workplane(offset=FRONT_X - 40.0).center(0, z0 + h / 2).rect(170, h).extrude(4.0)
    rim = (cq.Workplane("YZ").workplane(offset=FRONT_X - 36.0).center(0, z0 + h / 2).rect(170, h).rect(162, h - 8)
           .extrude(34.0))
    return c.union(rim).val()


def make_box_component(dx, dy, dz, fillet=4.0):
    b = cq.Workplane("XY").box(dx, dy, dz)
    try:
        b = b.edges().fillet(fillet)
    except Exception:  # noqa: BLE001
        pass
    return b.val()


def make_injector():
    body = cyl_z(17.0, 70.0, 0.0)
    nozzle = cyl_z(9.0, 22.0, -22.0)
    top = cyl_z(14.0, 18.0, 70.0)
    return body.fuse(nozzle).fuse(top)


def make_glow_plug():
    tip = cyl_z(5.0, 22.0, -22.0)
    body = cyl_z(10.0, 30.0, 0.0)
    hexp = cq.Workplane("XY").workplane(offset=30.0).polygon(6, 14.0).extrude(8.0).val()
    term = cyl_z(4.0, 10.0, 38.0)
    return tip.fuse(body).fuse(hexp).fuse(term)


def make_turbo():
    housing = cq.Workplane("XZ").circle(55.0).extrude(60.0).val()
    comp = cq.Workplane("XZ").workplane(offset=-60.0).circle(62.0).extrude(-55.0).val()
    core = cq.Workplane("XZ").circle(30.0).extrude(-60.0).val()
    return housing.fuse(core).fuse(comp)


def make_manifold(n_ports=4, outlet_side=-1):
    pts = None
    for xc in XC:
        p = cq.Workplane("XZ").center(xc, 0).circle(17.0).extrude(-60.0 * outlet_side)
        pts = p if pts is None else pts.union(p)
    rail = cq.Workplane("YZ").workplane(offset=XC[0] - 25).center(-60.0 * outlet_side, 0).circle(24.0).extrude(XC[3] - XC[0] + 50)
    flange = cq.Workplane("XZ").center((XC[0] + XC[3]) / 2, 0).rect(XC[3] - XC[0] + 60, 50).extrude(-10.0 * outlet_side)
    return pts.union(rail).union(flange).val()


# ----------------------------------------------------------------------------------------------
# Budowa
# ----------------------------------------------------------------------------------------------
def build():
    st_geom = "D"
    jw = v("journal_w")
    phases = v("crank_pin_phase_deg")

    # --- blok i dół silnika
    part_type("cyl_block", make_block(), name_pl="Blok cylindrów", name_en="Cylinder block", part_no="LCF104180",
              material="cast_iron", material_status="C", material_source="Wikipedia: Rover L-series engine (infobox: Block = cast iron)",
              status="D", status_reason="Średnica cylindrów 84,5 mm (B); rozstaw, gabaryty, przegrody i kanały – założenia (D).",
              params=["bore", "bore_spacing", "block_width", "block_skirt_z", "main_journals"])
    inst("ENG.BLOCK", "cyl_block", unit="U-BLOCK", role="static")

    part_type("main_cap", make_main_cap(), name_pl="Pokrywa łożyska głównego", name_en="Main bearing cap", part_no=None,
              material="cast_iron", status="D",
              status_reason="Liczba i kształt pokryw – założenie (D). Katalog: 8 śrub BDU1934L i 8 kołków 12H4547 – układ niepotwierdzony.",
              params=["main_journals", "main_journal_d"], system="ENG")
    for k, x in enumerate(MAIN_X):
        inst(f"ENG.MAINCAP.{k + 1}", "main_cap", unit="U-MAINCAPS", pos=(x, 0, 0), role="static")

    part_type("main_shell", make_shell(v("main_journal_d"), jw - 4), name_pl="Panewka łożyska głównego (połówka)",
              name_en="Main bearing shell (half)", part_no="LEB101060L", material="bearing", status="D",
              status_reason="Kompletny zestaw panewek LEB101060L (B); wymiary panewek – założenia (D).",
              params=["main_journal_d", "bearing_shell_t", "journal_w"])
    for k, x in enumerate(MAIN_X):
        inst(f"ENG.MAINSHELL.{k + 1}.U", "main_shell", unit="U-CRANK", pos=(x, 0, 0), role="static")
        inst(f"ENG.MAINSHELL.{k + 1}.L", "main_shell", unit="U-MAINCAPS", pos=(x, 0, 0), rot_x_deg=180, role="static")

    part_type("crankshaft", make_crankshaft(), name_pl="Wał korbowy", name_en="Crankshaft", part_no="LEF101290L",
              material="steel", status="D",
              status_reason="Skok 88,9 mm → promień wykorbienia 44,45 mm (B); fazy czopów z kolejności zapłonu (C); średnice/szerokości czopów i przeciwwagi – założenia (D).",
              params=["stroke", "crank_pin_phase_deg", "main_journal_d", "crankpin_d", "journal_w"])
    inst("ENG.CRANK", "crankshaft", unit="U-CRANK", role="crank")

    part_type("flywheel", make_flywheel(), name_pl="Koło zamachowe z wieńcem", name_en="Flywheel & ring gear", part_no="ERR6745L",
              material="cast_iron", status="D", status_reason="Numer ERR6745L (B); średnica i grubość – założenia (D).",
              params=["flywheel_d", "flywheel_t"])
    inst("ENG.FLYWHEEL", "flywheel", unit="U-FLYWHEEL", pos=(REAR_X, 0, 0), role="crank_child")

    # --- tłoki, korbowody
    part_type("piston", make_piston(), name_pl="Tłok (z komorą spalania)", name_en="Piston", part_no="LFL104750L",
              material="aluminium", status="D",
              status_reason="Średnica nominalna = otwór 84,5 mm − luz (B/D); wysokości, komora, rowki – założenia (D).",
              params=["bore", "piston_clearance", "piston_compression_h", "piston_total_h", "piston_bowl_d"])
    rw = v("ring_widths")
    ring_keys = []
    for k, w in enumerate(rw):
        key = f"piston_ring_{k + 1}"
        part_type(key, make_ring(w), name_pl=f"Pierścień tłokowy {k + 1}", name_en=f"Piston ring {k + 1}", part_no="LFP101751L",
                  material="steel", status="D", status_reason="Zestaw pierścieni LFP101751L (B); liczba (C) i przekroje (D).",
                  params=["bore", "ring_count", "ring_widths"])
        ring_keys.append(key)
    part_type("gudgeon_pin", make_pin(), name_pl="Sworzeń tłokowy", name_en="Gudgeon pin", part_no=None, material="steel",
              status="D", status_reason="Brak osobnego numeru w katalogu (prawdopodobnie w zestawie tłoka – niepotwierdzone); wymiary D.",
              params=["pin_d", "pin_l"], system="ENG")
    part_type("pin_circlip", make_circlip(), name_pl="Pierścień osadczy sworznia", name_en="Gudgeon pin circlip", part_no="LFN10006L",
              material="steel", status="D", status_reason="Numer i ilość 8 szt. (B); wymiary D.", params=["pin_d"])
    part_type("conrod", make_conrod(), name_pl="Korbowód", name_en="Connecting rod", part_no="ERR6953", material="steel",
              status="D", status_reason="Numer i ilość 4 (B); długość 145 mm i przekroje – założenia (D).",
              params=["conrod_length", "crankpin_d", "pin_d"])
    part_type("conrod_cap", make_rod_cap(), name_pl="Pokrywa stopy korbowodu", name_en="Con rod cap", part_no="ERR6953",
              material="steel", status="D", status_reason="Część zespołu korbowodu ERR6953; wymiary D.", params=["crankpin_d"])
    part_type("small_end_bush", make_small_end_bush(), name_pl="Tulejka główki korbowodu", name_en="Small end bush",
              part_no="ERR6978", material="bearing", status="D", status_reason="Numer i ilość 4 (B); wymiary D.", params=["pin_d"])
    part_type("bigend_shell", make_shell(v("crankpin_d"), 20.0), name_pl="Panewka korbowodowa (połówka)",
              name_en="Big end bearing (half)", part_no="ERR6376", material="bearing", status="D",
              status_reason="Numer i ilość 8 (B); wymiary D.", params=["crankpin_d", "bearing_shell_t"])
    part_type("rod_bolt", make_rod_bolt(), name_pl="Śruba korbowodu", name_en="Con rod bolt", part_no="ERR6954L", material="steel",
              status="D", status_reason="Numer i ilość 8 (B); gwint i długość nieznane (D).")
    part_type("rod_nut", make_rod_nut(), name_pl="Nakrętka korbowodu", name_en="Con rod nut", part_no="CAM6263L", material="steel",
              status="D", status_reason="Numer i ilość 8 (B); wymiary D.")

    be_od = v("crankpin_d") + 2 * v("bearing_shell_t") + 22
    for i, xc in enumerate(XC):
        c = i + 1
        a = math.radians(phases[i])
        pin_y, pin_z = -R * math.sin(a), R * math.cos(a)
        zp = R * math.cos(a) + math.sqrt(L ** 2 - (R * math.sin(a)) ** 2)
        psi = -math.degrees(math.asin(R * math.sin(a) / L))
        pid = inst(f"ENG.PISTON.{c}", "piston", unit=f"U-PISTON-{c}", pos=(xc, 0, zp), role="piston", cyl=c)
        z = CH - 6.0
        for k, key in enumerate(ring_keys):
            inst(f"ENG.PISTON.{c}.RING{k + 1}", key, unit=f"U-PISTON-{c}", parent=pid, pos=(0, 0, z - rw[k]), role="child")
            z -= rw[k] + 3.0
        inst(f"ENG.PISTON.{c}.PIN", "gudgeon_pin", unit=f"U-PISTON-{c}", parent=pid, role="child")
        for s_, side in (("A", -1), ("B", 1)):
            inst(f"ENG.PISTON.{c}.CLIP{s_}", "pin_circlip", unit=f"U-PISTON-{c}", parent=pid,
                 pos=(side * (v("pin_l") / 2 + 1.0), 0, 0), role="child")
        rid = inst(f"ENG.ROD.{c}", "conrod", unit=f"U-PISTON-{c}", pos=(xc, pin_y, pin_z), rot_x_deg=psi, role="conrod", cyl=c)
        inst(f"ENG.ROD.{c}.BUSH", "small_end_bush", unit=f"U-PISTON-{c}", parent=rid, pos=(0, 0, L), role="child")
        inst(f"ENG.ROD.{c}.SHELL.U", "bigend_shell", unit=f"U-PISTON-{c}", parent=rid, role="child")
        cap = inst(f"ENG.ROD.{c}.CAP", "conrod_cap", unit=f"U-RODCAP-{c}", parent=rid, role="child")
        inst(f"ENG.ROD.{c}.SHELL.L", "bigend_shell", unit=f"U-RODCAP-{c}", parent=rid, rot_x_deg=180, role="child")
        for s_, y in (("A", -(be_od / 2 - 7)), ("B", be_od / 2 - 7)):
            inst(f"ENG.ROD.{c}.BOLT{s_}", "rod_bolt", unit=f"U-PISTON-{c}", parent=rid, pos=(0, y, 0), role="child")
            inst(f"ENG.ROD.{c}.NUT{s_}", "rod_nut", unit=f"U-RODCAP-{c}", parent=rid, pos=(0, y, -be_od / 2 + 2 - 9.0), role="child")

    # --- głowica i rozrząd
    part_type("head_gasket", make_head_gasket(), name_pl="Uszczelka pod głowicę", name_en="Cylinder head gasket",
              part_no="LVB100920", material="composite", status="D",
              status_reason="Katalog: 3 grubości 1,05/1,20/1,35 mm (B) – dobór wg wystawania tłoków; przyjęto 1,20 mm (D).",
              params=["head_gasket_t", "head_gasket_options"])
    inst("ENG.HEADGASKET", "head_gasket", unit="U-HEADGASKET", role="static")
    part_type("cyl_head", make_head(), name_pl="Głowica cylindrów (z nośnikiem wałka)", name_en="Cylinder head", part_no="LDF107830L",
              material="aluminium", material_status="C", material_source="Wikipedia: Rover L-series engine (infobox: Head = aluminium alloy)",
              status="D", status_reason="Numer LDF107830L (B); bryła, kanały i wysokość – założenia (D).",
              params=["head_h", "valve_len", "tappet_h", "cam_base_r"])
    inst("ENG.HEAD", "cyl_head", unit="U-HEAD", role="static")
    part_type("head_bolt", make_head_bolt(), name_pl="Śruba głowicy", name_en="Cylinder head bolt", part_no="LDG100040L",
              material="steel", status="D", status_reason="Numer i ilość 10 (B); średnica, długość i rozmieszczenie – założenia (D).",
              params=["head_bolts", "head_bolt_d", "head_bolt_l"])
    hb = 0
    for x in MAIN_X:
        for y in (-62.0, 62.0):
            hb += 1
            inst(f"ENG.HEADBOLT.{hb:02d}", "head_bolt", unit=f"U-HEADBOLT-{hb:02d}", pos=(x, y, HEAD_Z0 + v("head_h") - 30.0),
                 role="fastener")

    part_type("camshaft", make_camshaft(), name_pl="Wałek rozrządu", name_en="Camshaft", part_no="LGC105230L", material="cast_iron",
              status="D", status_reason="Numer LGC105230L (B); 8 krzywek (B); profile, fazy i czopy – założenia (D).",
              params=["cam_base_r", "valve_lift", "inlet_peak_deg", "exhaust_peak_deg", "firing_order"])
    inst("ENG.CAMSHAFT", "camshaft", unit="U-CAMSHAFT", pos=(0, 0, CAM_Z), role="cam")

    part_type("tappet", make_tappet(), name_pl="Popychacz hydrauliczny", name_en="Hydraulic tappet", part_no="LGR100340L",
              material="steel", status="D", status_reason="Numer i ilość 8 (B); wymiary D.", params=["tappet_d", "tappet_h"])
    part_type("valve_inlet", make_valve(v("inlet_valve_d")), name_pl="Zawór dolotowy", name_en="Inlet valve", part_no="LGH100990L",
              material="steel", status="D", status_reason="Numer i ilość 4 (B); wymiary D.", params=["inlet_valve_d", "valve_len"])
    part_type("valve_exhaust", make_valve(v("exhaust_valve_d")), name_pl="Zawór wydechowy", name_en="Exhaust valve",
              part_no="LGH100980L", material="steel", status="D", status_reason="Numer i ilość 4 (B); wymiary D.",
              params=["exhaust_valve_d", "valve_len"])
    part_type("valve_spring", make_spring(), name_pl="Sprężyna zaworu", name_en="Valve spring", part_no="LGL100430L",
              material="steel", status="D", status_reason="Numer i ilość 8 (B); wymiary D.", params=["spring_od", "spring_wire"])
    part_type("spring_cap", make_spring_cap(), name_pl="Talerzyk sprężyny", name_en="Valve spring cap", part_no="LJC100130L",
              material="steel", status="D", status_reason="Numer i ilość 8 (B); wymiary D.")
    part_type("valve_collet", make_collet(), name_pl="Klin zaworu (połówka)", name_en="Valve collet (half)", part_no="WAM2578L",
              material="steel", status="D", status_reason="Numer i ilość 16 (B); wymiary D.")
    part_type("valve_guide", make_valve_guide(), name_pl="Prowadnica zaworu", name_en="Valve guide", part_no="LGJ100510L",
              material="cast_iron", status="D", status_reason="Numer i ilość 8 (B); wymiary D.")
    part_type("seat_insert_in", make_seat_insert(v("inlet_valve_d")), name_pl="Gniazdo zaworu dolotowego",
              name_en="Valve seat insert, inlet", part_no="LGK101070L", material="steel", status="D",
              status_reason="Numer i ilość 4 (B); wymiary D.")
    part_type("seat_insert_ex", make_seat_insert(v("exhaust_valve_d")), name_pl="Gniazdo zaworu wydechowego",
              name_en="Valve seat insert, exhaust", part_no="LGK101080L", material="steel", status="D",
              status_reason="Numer i ilość 4 (B); wymiary D.")

    for i, xc in enumerate(XC):
        c = i + 1
        for kind, dx, vkey, skey in (("EX", -v("valve_x_offset"), "valve_exhaust", "seat_insert_ex"),
                                     ("IN", v("valve_x_offset"), "valve_inlet", "seat_insert_in")):
            x = xc + dx
            vid = inst(f"ENG.VALVE.{c}{kind}", vkey, unit=f"U-VALVE-{c}{kind}", pos=(x, 0, HEAD_Z0), role="valve", cyl=c,
                       extra={"valve_kind": "inlet" if kind == "IN" else "exhaust"})
            inst(f"ENG.VALVE.{c}{kind}.SPRING", "valve_spring", unit=f"U-VALVE-{c}{kind}", pos=(x, 0, HEAD_Z0 + 48.0), role="static")
            inst(f"ENG.VALVE.{c}{kind}.CAP", "spring_cap", unit=f"U-VALVE-{c}{kind}", parent=vid, pos=(0, 0, 48.0 + v("spring_free_l") - 6.0),
                 role="child")
            inst(f"ENG.VALVE.{c}{kind}.COLLETA", "valve_collet", unit=f"U-VALVE-{c}{kind}", parent=vid,
                 pos=(0, 0, 48.0 + v("spring_free_l") - 4.0), role="child")
            inst(f"ENG.VALVE.{c}{kind}.COLLETB", "valve_collet", unit=f"U-VALVE-{c}{kind}", parent=vid,
                 pos=(0, 0, 48.0 + v("spring_free_l") - 4.0), rot_z_deg=180, role="child")
            inst(f"ENG.VALVE.{c}{kind}.GUIDE", "valve_guide", unit="U-HEAD", pos=(x, 0, HEAD_Z0 + 12.0), role="static")
            inst(f"ENG.VALVE.{c}{kind}.SEAT", skey, unit="U-HEAD", pos=(x, 0, HEAD_Z0 - 0.5), role="static")
            inst(f"ENG.TAPPET.{c}{kind}", "tappet", unit=f"U-TAPPET-{c}{kind}", pos=(x, 0, HEAD_Z0 + v("valve_len")), role="tappet",
                 cyl=c, extra={"valve_kind": "inlet" if kind == "IN" else "exhaust"})

    part_type("cam_cover", make_cam_cover(), name_pl="Pokrywa wałka rozrządu", name_en="Camshaft cover", part_no="LDR102190L",
              material="aluminium", status="D", status_reason="Numer LDR102190L (B); kształt – założenie (D); materiał – założenie (D).")
    inst("ENG.CAMCOVER", "cam_cover", unit="U-CAMCOVER", role="static")
    part_type("engine_cover", make_engine_cover(), name_pl="Osłona silnika (wygłuszająca)", name_en="Engine cover, sound deadening",
              part_no="ERR5558", material="plastic", status="D", status_reason="Numer ERR5558 (B); kształt – założenie (D).")
    inst("ENG.ENGINECOVER", "engine_cover", unit="U-ENGINECOVER", role="static")

    # --- rozrząd przedni
    cg = v("crank_gear_d")
    camg = cg * v("cam_gear_ratio")
    part_type("crank_gear", make_pulley(cg, 28.0, bore=30.0), name_pl="Koło zębate wału (rozrząd przedni)",
              name_en="Crankshaft gear, front timing belt", part_no="LHH100670", material="steel", status="D",
              status_reason="Numer LHH100670 (B); średnica – założenie (D).", params=["crank_gear_d"])
    inst("ENG.CRANKGEAR", "crank_gear", unit="U-CRANKGEAR", pos=(FRONT_X - 14.0, 0, 0), role="crank_child")
    part_type("cam_gear", make_pulley(camg, 28.0, bore=26.0), name_pl="Koło zębate wałka rozrządu (przednie)",
              name_en="Camshaft gear, front timing belt", part_no="LHB101610", material="steel", status="D",
              status_reason="Numer LHB101610 (B); przełożenie 2:1 (B); średnica – założenie (D).", params=["crank_gear_d", "cam_gear_ratio"])
    inst("ENG.CAMGEAR", "cam_gear", unit="U-CAMGEAR", pos=(FRONT_X - 14.0, 0, CAM_Z), role="cam_child")
    part_type("tensioner", make_pulley(60.0, 26.0, bore=16.0), name_pl="Napinacz paska rozrządu (przód)",
              name_en="Tensioner, front timing belt", part_no="LHP100840", material="steel", status="D",
              status_reason="Numer LHP100840 (B); położenie i średnica – założenia (D).")
    ten_pos = (FRONT_X - 13.0, 48.0, CAM_Z * 0.45)
    inst("ENG.TENSIONER", "tensioner", unit="U-TENSIONER", pos=ten_pos, role="idler")
    part_type("idler", make_pulley(56.0, 26.0, bore=16.0), name_pl="Rolka prowadząca paska rozrządu", name_en="Idler, front timing belt",
              part_no="LHV100160", material="steel", status="D", status_reason="Numer LHV100160 (B); położenie i średnica – założenia (D).")
    idl_pos = (FRONT_X - 13.0, -46.0, CAM_Z * 0.6)
    inst("ENG.IDLER", "idler", unit="U-IDLER", pos=idl_pos, role="idler")
    belt = make_belt((0.0, 0.0), cg / 2, (0.0, CAM_Z), camg / 2, 25.0, FRONT_X - 12.5,
                     extra=[((ten_pos[1], ten_pos[2]), 30.0), ((idl_pos[1], idl_pos[2]), 28.0)])
    part_type("timing_belt_front", belt, name_pl="Pasek rozrządu przedni", name_en="Front timing belt", part_no="LHN100760",
              material="rubber", status="D",
              status_reason="Numery i punkt zmiany (B): 114 zębów LHN100610 do nr silnika 17N000186, 112 zębów LHN100760 od "
                            "17N000187. Model: wariant od 17N000187 – ZAŁOŻENIE (D) przyjęte dla spójności z 4 świecami "
                            "żarowymi (ten sam punkt zmiany); rozstrzygnie numer silnika właściciela. Kształt = obwiednia kół (D).")
    inst("ENG.TBELT.F", "timing_belt_front", unit="U-TBELT-F", role="static")
    part_type("crank_damper", make_damper(), name_pl="Koło pasowe z tłumikiem drgań", name_en="Crankshaft pulley & damper",
              part_no="LHG100740", material="cast_iron", status="D", status_reason="Numer LHG100740 (B); wymiary – założenia (D).",
              params=["damper_d"])
    inst("ENG.DAMPER", "crank_damper", unit="U-DAMPER", pos=(FRONT_X - 70.0, 0, 0), role="crank_child")
    part_type("timing_cover_upper", make_timing_cover(True), name_pl="Osłona rozrządu zewn. górna", name_en="Front timing cover, outer upper",
              part_no="LJR104550L", material="plastic", status="D", status_reason="Numer LJR104550L (B); kształt – założenie (D).")
    inst("ENG.TCOVER.U", "timing_cover_upper", unit="U-TCOVER-U", role="static")
    part_type("timing_cover_lower", make_timing_cover(False), name_pl="Osłona rozrządu zewn. dolna", name_en="Front timing cover, outer lower",
              part_no="ERR6147L", material="plastic", status="D", status_reason="Numer ERR6147L (B); kształt – założenie (D).")
    inst("ENG.TCOVER.L", "timing_cover_lower", unit="U-TCOVER-L", role="static")

    # --- rozrząd tylny (napęd pompy wtryskowej) i pompa
    pump_axis = (0.0, v("block_width") / 2 + 60.0, DECK - 95.0)
    part_type("cam_gear_rear", make_pulley(camg * 0.75, 22.0, bore=26.0), name_pl="Koło wałka rozrządu (pasek tylny)",
              name_en="Camshaft gear, rear timing belt", part_no="LXX100010L", material="steel", status="D",
              status_reason="Numer LXX100010L (B); średnica – założenie (D).")
    inst("ENG.CAMGEAR.R", "cam_gear_rear", unit="U-CAMGEAR-R", pos=(REAR_X + 2.0, 0, CAM_Z), role="cam_child")
    part_type("pump_gear", make_pulley(camg * 0.75, 22.0, bore=20.0), name_pl="Koło pompy wtryskowej", name_en="Injection pump gear",
              part_no="MVE100100", material="steel", status="D",
              status_reason="Numer MVE100100 (B); pompa obraca się z prędkością wałka rozrządu (B dla R4 z pompą rozdzielaczową); średnica D.")
    inst("ENG.PUMPGEAR", "pump_gear", unit="U-PUMPGEAR", pos=(REAR_X + 2.0, pump_axis[1], pump_axis[2]), role="cam_child_offset")
    rbelt = make_belt((0.0, CAM_Z), camg * 0.375, (pump_axis[1], pump_axis[2]), camg * 0.375, 20.0, REAR_X + 3.0)
    part_type("timing_belt_rear", rbelt, name_pl="Pasek rozrządu tylny (napęd pompy)", name_en="Rear timing belt", part_no="MVF100040",
              material="rubber", status="D", status_reason="Numer MVF100040 (B); kształt = obwiednia kół (D).")
    inst("ENG.TBELT.R", "timing_belt_rear", unit="U-TBELT-R", role="static")
    part_type("injection_pump", make_box_component(180.0, 100.0, 120.0, 10.0), name_pl="Pompa wtryskowa (obwiednia)",
              name_en="Fuel injection pump (envelope)", part_no="ERR5634E", material="aluminium", status="D",
              status_reason="Numer wymiany ERR5634E (B); typ Bosch VP37 (C, specs.json:eng.injection_pump); bryła = obwiednia (D).")
    inst("ENG.INJPUMP", "injection_pump", unit="U-INJPUMP", pos=(REAR_X - 110.0, pump_axis[1], pump_axis[2]), role="static")

    part_type("injector", make_injector(), name_pl="Wtryskiwacz", name_en="Fuel injector", part_no="MSC100620", material="steel",
              status="D", status_reason="MSC100620 ×3 (bez przewodu) + MSC100610 ×1 (z przewodem – „with flylead”) (B); położenie i kształt – założenia (D).")
    for i, xc in enumerate(XC):
        inst(f"ENG.INJECTOR.{i + 1}", "injector", unit=f"U-INJECTOR-{i + 1}", pos=(xc, 30.0, HEAD_Z0 + 22.0),
             rot_x_deg=-12.0, role="static", extra={"part_no_override": "MSC100610" if i == 0 else None})
    part_type("glow_plug", make_glow_plug(), name_pl="Świeca żarowa", name_en="Glow plug", part_no="NCC100050L", material="steel",
              status="D", status_reason="Numer NCC100050L, 3 lub 4 szt. zależnie od nr silnika (B); model: 4 szt. = wariant od "
                                        "17N000187 – ZAŁOŻENIE (D), spójne z paskiem LHN100760; położenie i kształt – założenia (D).")
    for i, xc in enumerate(XC):
        inst(f"ENG.GLOWPLUG.{i + 1}", "glow_plug", unit=f"U-GLOWPLUG-{i + 1}", pos=(xc, -34.0, HEAD_Z0 + 14.0), rot_x_deg=25.0,
             role="static", extra={"note": "4. świeca tylko w głowicy późniejszego typu (od nr silnika 17N000187)"} if i == 3 else None)

    # --- smarowanie, osprzęt (obwiednie)
    part_type("oil_sump", make_sump(), name_pl="Miska olejowa", name_en="Oil sump", part_no="LSB102490", material="steel",
              status="D", status_reason="Numer LSB102490 (B); kształt i głębokość – założenia (D).", params=["sump_depth"])
    inst("ENG.SUMP", "oil_sump", unit="U-SUMP", role="static")
    part_type("oil_strainer", make_strainer(), name_pl="Smok olejowy z rurą", name_en="Oil strainer and pick-up pipe",
              part_no="ERR6229", material="steel", status="D", status_reason="Numer ERR6229 (B); kształt – założenie (D).")
    inst("ENG.STRAINER", "oil_strainer", unit="U-STRAINER", pos=(XC[1], 0, 0), role="static")
    part_type("oil_pump", make_box_component(40.0, 150.0, 150.0, 6.0), name_pl="Pompa oleju (obwiednia)", name_en="Oil pump (envelope)",
              part_no="LPF101200", material="aluminium", status="D", status_reason="Numer LPF101200 (B); położenie i bryła – założenia (D).")
    inst("ENG.OILPUMP", "oil_pump", unit="U-OILPUMP", pos=(BLOCK_X0 - 20.0, 0, -10.0), role="static")
    part_type("oil_filter", make_box_component(76.0, 76.0, 100.0, 12.0), name_pl="Filtr oleju", name_en="Oil filter", part_no="ERR5542",
              material="steel", status="D", status_reason="Numer ERR5542 (B); wymiary – założenie (D).")
    inst("ENG.OILFILTER", "oil_filter", unit="U-OILFILTER", pos=(XC[0], -v("block_width") / 2 - 50.0, 40.0), role="static")
    part_type("water_pump", make_box_component(70.0, 110.0, 110.0, 8.0), name_pl="Pompa wody (obwiednia)", name_en="Water pump (envelope)",
              part_no="PEB102420L", material="aluminium", status="D", status_reason="Numer PEB102420L (B); położenie i bryła – założenia (D).")
    inst("ENG.WATERPUMP", "water_pump", unit="U-WATERPUMP", pos=(BLOCK_X0 + 40.0, v("block_width") / 2 + 40.0, 150.0), role="static")
    part_type("turbo", make_turbo(), name_pl="Turbosprężarka (obwiednia)", name_en="Turbocharger (envelope)", part_no="PMF100490",
              material="cast_iron", status="D",
              status_reason="Numer PMF100490 (B); typ Garrett GT15 (C, specs.json:eng.turbo); bryła i położenie – założenia (D).")
    inst("ENG.TURBO", "turbo", unit="U-TURBO", pos=(XC[2], -v("block_width") / 2 - 150.0, HEAD_Z0 - 10.0), role="static")
    part_type("exhaust_manifold", make_manifold(outlet_side=-1), name_pl="Kolektor wydechowy (obwiednia)",
              name_en="Exhaust manifold (envelope)", part_no="ERR6154", material="cast_iron", status="D",
              status_reason="Numer ERR6154 (B); kształt – założenie (D); strona wydechu (-Y) – założenie (D).")
    inst("ENG.EXHMAN", "exhaust_manifold", unit="U-EXHMAN", pos=(0, -(v("block_width") - 6) / 2, HEAD_Z0 + 22.0), role="static")
    part_type("inlet_manifold", make_manifold(outlet_side=1), name_pl="Kolektor dolotowy (obwiednia)", name_en="Inlet manifold (envelope)",
              part_no="LKB106700L", material="aluminium", status="D", status_reason="Numer LKB106700L (B); kształt – założenie (D).")
    inst("ENG.INLMAN", "inlet_manifold", unit="U-INLMAN", pos=(0, (v("block_width") - 6) / 2, HEAD_Z0 + 22.0), role="static")
    part_type("alternator", make_box_component(130.0, 130.0, 150.0, 20.0), name_pl="Alternator z pompą podciśnienia (obwiednia)",
              name_en="Alternator/vacuum pump (envelope)", part_no="YLE102080", material="aluminium", status="D",
              status_reason="Numer YLE102080 – alternator zintegrowany z pompą podciśnienia (B); bryła i położenie – założenia (D).")
    inst("ENG.ALTERNATOR", "alternator", unit="U-ALTERNATOR", pos=(BLOCK_X0 + 70.0, v("block_width") / 2 + 85.0, 40.0), role="static")
    part_type("starter", make_box_component(180.0, 85.0, 85.0, 15.0), name_pl="Rozrusznik (obwiednia)", name_en="Starter motor (envelope)",
              part_no="NAD100580", material="steel_dark", status="D", status_reason="Numer NAD100580 (B); bryła i położenie – założenia (D).")
    inst("ENG.STARTER", "starter", unit="U-STARTER", pos=(REAR_X - 60.0, -v("block_width") / 2 - 55.0, -20.0), role="static")


# ----------------------------------------------------------------------------------------------
# Jednostki demontażu: zależności (kolejność logiczna wynikająca z geometrii – NIEZWERYFIKOWANA z LRL0157ENG)
# ----------------------------------------------------------------------------------------------
def units_and_dependencies():
    U = {}

    def unit(uid, name_pl, requires_removed=(), explode=(0, 0, 0), note=None):
        U[uid] = {"id": uid, "name_pl": name_pl, "requires_removed": list(requires_removed), "explode_mm": list(explode),
                  "procedure_status": "D", "procedure_note": note or "Kolejność logiczna (geometria modelu) – do weryfikacji z instrukcją LRL0157ENG; momenty dokręcania: brak danych (E)."}

    unit("U-ENGINECOVER", "Osłona silnika", explode=(0, 0, 260))
    unit("U-CAMCOVER", "Pokrywa wałka rozrządu", ["U-ENGINECOVER"], explode=(0, 0, 200))
    unit("U-DAMPER", "Koło pasowe z tłumikiem", explode=(-180, 0, 0))
    unit("U-TCOVER-U", "Osłona rozrządu górna", ["U-ENGINECOVER"], explode=(-150, 0, 60))
    unit("U-TCOVER-L", "Osłona rozrządu dolna", ["U-DAMPER"], explode=(-150, 0, -60))
    unit("U-TENSIONER", "Napinacz paska (przód)", ["U-TCOVER-U", "U-TCOVER-L"], explode=(-110, 60, 0))
    unit("U-IDLER", "Rolka prowadząca", ["U-TCOVER-U", "U-TCOVER-L"], explode=(-110, -60, 0))
    unit("U-TBELT-F", "Pasek rozrządu przedni", ["U-TCOVER-U", "U-TCOVER-L", "U-DAMPER", "U-TENSIONER"], explode=(-90, 0, 0),
         note="Przed zdjęciem paska: blokada wału i wałka w położeniu ustawczym (narzędzia LRT – brak danych w projekcie). Kolejność do weryfikacji z LRL0157ENG.")
    unit("U-CAMGEAR", "Koło wałka (przód)", ["U-TBELT-F"], explode=(-70, 0, 0))
    unit("U-CRANKGEAR", "Koło wału (przód)", ["U-TBELT-F"], explode=(-70, 0, 0))
    unit("U-TBELT-R", "Pasek rozrządu tylny", explode=(120, 0, 0))
    unit("U-CAMGEAR-R", "Koło wałka (tył)", ["U-TBELT-R"], explode=(100, 0, 0))
    unit("U-PUMPGEAR", "Koło pompy wtryskowej", ["U-TBELT-R"], explode=(100, 0, 0))
    unit("U-INJPUMP", "Pompa wtryskowa", ["U-PUMPGEAR"], explode=(0, 160, 0))
    for i in range(1, 5):
        unit(f"U-INJECTOR-{i}", f"Wtryskiwacz {i}", ["U-ENGINECOVER"], explode=(0, 40, 160))
        unit(f"U-GLOWPLUG-{i}", f"Świeca żarowa {i}", explode=(0, -60, 80))
    unit("U-CAMSHAFT", "Wałek rozrządu", ["U-CAMCOVER", "U-CAMGEAR", "U-CAMGEAR-R"], explode=(0, 0, 160))
    for c in range(1, 5):
        for k in ("EX", "IN"):
            unit(f"U-TAPPET-{c}{k}", f"Popychacz {c}{k}", ["U-CAMSHAFT"], explode=(0, 0, 120))
            unit(f"U-VALVE-{c}{k}", f"Zawór z osprzętem {c}{k}", ["U-TAPPET-%d%s" % (c, k), "U-HEAD"], explode=(0, 0, 90),
                 note="Wymaga zdjętej głowicy i ściągacza sprężyn – kolejność do weryfikacji z LRL0157ENG.")
    for hb in range(1, 11):
        unit(f"U-HEADBOLT-{hb:02d}", f"Śruba głowicy {hb}", ["U-CAMCOVER"], explode=(0, 0, 140),
             note="Kolejność luzowania/dokręcania śrub głowicy: brak danych (E) – wymagana instrukcja LRL0157ENG.")
    unit("U-EXHMAN", "Kolektor wydechowy", ["U-TURBO"], explode=(0, -160, 0))
    unit("U-TURBO", "Turbosprężarka", explode=(0, -220, 0))
    unit("U-INLMAN", "Kolektor dolotowy", explode=(0, 160, 0))
    unit("U-HEAD", "Głowica cylindrów", ["U-HEADBOLT-%02d" % k for k in range(1, 11)] +
         ["U-TBELT-F", "U-TBELT-R", "U-EXHMAN", "U-INLMAN"] + [f"U-INJECTOR-{i}" for i in range(1, 5)], explode=(0, 0, 330))
    unit("U-HEADGASKET", "Uszczelka pod głowicę", ["U-HEAD"], explode=(0, 0, 250))
    unit("U-SUMP", "Miska olejowa", explode=(0, 0, -260))
    unit("U-STRAINER", "Smok olejowy", ["U-SUMP"], explode=(0, 0, -180))
    unit("U-OILPUMP", "Pompa oleju", ["U-SUMP", "U-CRANKGEAR", "U-DAMPER"], explode=(-120, 0, -40))
    unit("U-OILFILTER", "Filtr oleju", explode=(0, -120, 0))
    unit("U-WATERPUMP", "Pompa wody", explode=(-60, 120, 0))
    unit("U-ALTERNATOR", "Alternator / pompa podciśnienia", explode=(0, 180, 0))
    unit("U-STARTER", "Rozrusznik", explode=(0, -160, 0))
    for c in range(1, 5):
        unit(f"U-RODCAP-{c}", f"Pokrywa korbowodu {c} z nakrętkami", ["U-SUMP", "U-STRAINER"], explode=(0, 0, -140))
        unit(f"U-PISTON-{c}", f"Tłok z korbowodem {c}", [f"U-RODCAP-{c}", "U-HEAD", "U-HEADGASKET"], explode=(0, 0, 420),
             note="Tłok wyjmowany górą po zdjęciu głowicy i pokrywy korbowodu – kolejność logiczna, do weryfikacji z LRL0157ENG.")
    unit("U-MAINCAPS", "Pokrywy łożysk głównych", ["U-SUMP", "U-STRAINER", "U-OILPUMP"] + [f"U-RODCAP-{c}" for c in range(1, 5)],
         explode=(0, 0, -220))
    unit("U-FLYWHEEL", "Koło zamachowe", explode=(160, 0, 0))
    unit("U-CRANK", "Wał korbowy", ["U-MAINCAPS", "U-FLYWHEEL", "U-CRANKGEAR", "U-DAMPER"] + [f"U-PISTON-{c}" for c in range(1, 5)],
         explode=(0, 0, -320))
    unit("U-BLOCK", "Blok cylindrów (baza)", explode=(0, 0, 0))
    return U


# ----------------------------------------------------------------------------------------------
# Eksport
# ----------------------------------------------------------------------------------------------
Z_UP_TO_Y_UP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], dtype=float)


def euler_xyz(rx, ry, rz):
    return trimesh.transformations.euler_matrix(math.radians(rx), math.radians(ry), math.radians(rz), "sxyz")


def local_matrix(ins):
    m = euler_xyz(*ins["rot_deg"])
    m[:3, 3] = np.array(ins["pos_mm"], dtype=float)
    return m


def tessellate(shape, tol=0.08, ang=0.25):
    """Siatka trójkątów; process=False zachowuje osobne wierzchołki dla każdej ściany CAD
    (normalne gładkie w obrębie ściany, ostre na krawędziach)."""
    verts, tris = shape.tessellate(tol, ang)
    vv = np.array([(p.x, p.y, p.z) for p in verts], dtype=float)
    ff = np.array(tris, dtype=np.int64)
    return trimesh.Trimesh(vertices=vv, faces=ff, process=False)


def export(no_step=False):
    (OUT / "step").mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene()
    for key, shape in SHAPES.items():
        if not no_step:
            cq.exporters.export(cq.Workplane().add(shape), str(OUT / "step" / f"{key}.step"))
        m = tessellate(shape)
        mc = PART_TYPES[key]["material_class"]
        rgba = MAT[mc]
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=mc, baseColorFactor=[int(255 * c) for c in rgba],
            metallicFactor=0.6 if mc in ("steel", "steel_dark", "aluminium", "cast_iron") else 0.0,
            roughnessFactor=0.55))
        scene.geometry[key] = m
        PART_TYPES[key]["triangles"] = int(len(m.faces))
    root = np.eye(4)
    root[:3, :3] *= 0.001                      # mm -> m
    root = Z_UP_TO_Y_UP @ root                 # Z-up -> Y-up (glTF)
    scene.graph.update(frame_from=scene.graph.base_frame, frame_to="ENGINE_L_SERIES", matrix=root)
    for ins in INSTANCES:                      # instancje współdzielą siatkę typu części
        parent = node_name(ins["parent"]) if ins["parent"] else "ENGINE_L_SERIES"
        scene.graph.update(frame_from=parent, frame_to=ins["node"], matrix=local_matrix(ins), geometry=ins["part"])
    glb = scene.export(file_type="glb", include_normals=True)
    (OUT / "engine_l_series.glb").write_bytes(glb)
    return hashlib.sha256(glb).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-step", action="store_true", help="pomiń eksport STEP (szybszy podgląd)")
    a = ap.parse_args()
    build()
    units = units_and_dependencies()
    used_units = {i["unit"] for i in INSTANCES}
    missing = used_units - set(units)
    if missing:
        sys.exit(f"Brak definicji jednostek demontażu: {sorted(missing)}")
    sha = export(no_step=a.no_step)
    manifest = {
        "schema": "fl-twin/engine-manifest/1",
        "engine": "L-Series 2.0 TCIE (20T2N)",
        "frame": json.load(open(ROOT / "ENGINE/cad/params_l_series.json", encoding="utf-8"))["frame"],
        "glb": "engine_l_series.glb",
        "glb_sha256": sha,
        "glb_root_node": "ENGINE_L_SERIES",
        "glb_root_transform": "skala 0.001 (mm→m) i obrót Z-up→Y-up: (x, y, z)_silnik → (x, z, -y)_glTF",
        "kinematics": {
            "stroke_mm": STROKE, "crank_radius_mm": R, "conrod_length_mm": L, "compression_height_mm": CH,
            "deck_z_mm": DECK, "cam_axis_z_mm": CAM_Z, "head_z0_mm": HEAD_Z0, "valve_lift_mm": v("valve_lift"),
            "crank_pin_phase_deg": v("crank_pin_phase_deg"), "firing_order": v("firing_order"),
            "inlet_peak_deg": v("inlet_peak_deg"), "exhaust_peak_deg": v("exhaust_peak_deg"),
            "event_duration_deg": v("event_duration_deg"), "cylinder_x_mm": XC, "valve_x_offset_mm": v("valve_x_offset"),
            "cam_base_r_mm": v("cam_base_r"), "cam_nose_r_mm": v("cam_nose_r"),
            "event_duration_geom_deg": round(4.0 * math.degrees(math.acos((v("cam_base_r") - v("cam_nose_r")) /
                                                                         (v("cam_base_r") + v("valve_lift") - v("cam_nose_r")))), 2),
            "lift_law": "popychacz płaski: h = max(0, (r_b + h_max − r_n)·cos((θ − θ_szczyt)/2) − (r_b − r_n))",
            "pump_axis_mm": [REAR_X + 2.0, v("block_width") / 2 + 60.0, DECK - 95.0], "status": "D (geometria) / B (skok) / C (fazy, kolejność zapłonu)",
        },
        "parts": PART_TYPES,
        "instances": INSTANCES,
        "units": units,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"typy części: {len(PART_TYPES)}, instancje: {len(INSTANCES)}, jednostki: {len(units)}, GLB sha256 {sha[:12]}")


if __name__ == "__main__":
    main()
