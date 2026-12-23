"""
Złożenie silnika L-Series 2.0 Di (20T2N): JEDYNE źródło typów części, instancji i jednostek demontażu.

Używane przez:
  build_engine.py        – eksport STEP / GLB / manifest dla przeglądarki,
  check_interference.py  – kontrola kolizji (statyczna i w ruchu) na tych samych położeniach.

Konwencje:
  * typ części = jedna bryła w układzie lokalnym (funkcja budująca z modułów parts_*.py / fasteners.py);
  * instancja = typ części + macierz 4×4 względem rodzica (mm, układ silnika: X – oś wału, −X przód / rozrząd,
    Z – oś cylindrów w górę, +Y – strona kolektorów);
  * role animacji (przeglądarka GAME/app.js): crank, cam (obrót wokół własnej osi X: θ, θ/2), spin (θ·spin_ratio),
    piston, conrod, valve, tappet (wznios krzywki), valve_spring (skalowanie Z ze wzniosem), child (dziedziczy ruch
    rodzica), static;
  * złącza gwintowane/pasowane deklarują partnerów (`mates`) – kontrola kolizji pomija tylko te pary.
Wszystkie wymiary nieopisane źródłem – status D (rekonstrukcja bez rysunków producenta).
"""
from __future__ import annotations

import hashlib
import math
import time
from pathlib import Path

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E
import fasteners as F
import parts_aux as A
import parts_core as C
import parts_cover as V
import parts_exhaust as X
import parts_head as H
import parts_intake as N
import parts_lube as P
import parts_recip as R
import parts_timing as T
import parts_cool as W
from engine_layout import v

PARTS: dict[str, dict] = {}
INSTS: list[dict] = []
UNITS: dict[str, dict] = {}

# systemy jeszcze niezamodelowane szczegółowo – świadomie POMINIĘTE w złożeniu (bez brył zastępczych)
PENDING = [
    ("COOL", "Płaszcz wodny głowicy, przewody i węże (górny, dolny, nagrzewnicy, odpowietrzenia), część wspornikowa obudowy pompy "
             "pod osprzęt – w opracowaniu (zamodelowane: płaszcz wodny bloku, zespół pompy cieczy z obudową, pokrywą, pierścieniami "
             "i śrubami, króciec wylotu z uszczelką, termostat w pokrywie chłodnicy oleju)."),
    ("AIRX", "Zawór i chłodnica EGR, turbosprężarka z przewodami oleju, wspornik kanału dolotowego, "
             "chłodnica powietrza, filtr i przewody powietrza – w opracowaniu (zamodelowane: kolektory dolotowy i wydechowy, kanał dolotowy, "
             "uszczelki, przewód dolotowy, odpowietrzenie skrzyni korbowej)."),
    ("FUEL", "Szyna paliwowa z przewodami zasilania i powrotu (rurka przelewu MSP100840L kończy się swobodnie, króćce pompy są "
             "niepodłączone) – w opracowaniu."),
    ("ELEC", "Alternator z pompą podciśnienia, rozrusznik, czujniki (położenia wału, temperatury cieczy) – w opracowaniu."),
    ("ENG", "Napęd osprzętu (pasek wieloklinowy, napinacz), pompa wspomagania, sprężarka klimatyzacji, łapy silnika – w opracowaniu."),
]


# ----------------------------------------------------------------------------------------------
# Rejestr
# ----------------------------------------------------------------------------------------------
def part(key, fn, *, name_pl, name_en, part_no=None, material="steel", status="D", reason, function_pl,
         system=None, params=(), material_status="D", material_source="ZAŁOŻENIE", bom_note=None, probe=None):
    """system – kod systemu użyty tylko wtedy, gdy numeru nie ma w katalogu (BOM).
    probe = (r, z0, z1) – rdzeń trzpienia złącza (układ lokalny, oś Z): walec, który musi leżeć w całości w otworach
    (kontrola kolizji wykrywa nim śruby dłuższe niż gwint otworu lub otwory przesunięte względem śrub)."""
    if key in PARTS:
        raise ValueError(f"powtórzony typ części {key}")
    PARTS[key] = dict(key=key, fn=fn, name_pl=name_pl, name_en=name_en, part_no=part_no, material=material, status=status,
                      reason=reason, function_pl=function_pl, system=system, params=list(params),
                      material_status=material_status, material_source=material_source, bom_note=bom_note, probe=probe)
    return key


def inst(iid, key, unit, M=None, *, parent=None, role="static", cyl=None, mates=(), **extra):
    if key not in PARTS:
        raise KeyError(f"{iid}: nieznany typ {key}")
    INSTS.append(dict(id=iid, part=key, unit=unit, M=np.eye(4) if M is None else np.asarray(M, float), parent=parent,
                      role=role, cyl=cyl, mates=list(mates), extra=extra))
    return iid


def unit(uid, name_pl, requires=(), explode=(0.0, 0.0, 0.0), note=None):
    UNITS[uid] = {"id": uid, "name_pl": name_pl, "requires_removed": list(requires), "explode_mm": list(explode),
                  "procedure_status": "D",
                  "procedure_note": note or "Kolejność logiczna (geometria modelu) – do weryfikacji z instrukcją serwisową; "
                                            "momenty dokręcania: brak danych w projekcie (E)."}


# ----------------------------------------------------------------------------------------------
# Macierze
# ----------------------------------------------------------------------------------------------
def Tm(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _r3(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def Rm(axis, deg):
    m = np.eye(4)
    m[:3, :3] = _r3(axis, deg)
    return m


def rot_to(direction):
    """Obrót przenoszący +Z na 'direction' – identyczny z cadlib.axis_to (oś z×d, kąt acos(z·d))."""
    d = np.asarray(direction, float)
    d = d / np.linalg.norm(d)
    z = np.array([0.0, 0.0, 1.0])
    c = np.cross(z, d)
    s = np.linalg.norm(c)
    m = np.eye(4)
    if s < 1e-9:
        if d[2] < 0:
            m[:3, :3] = _r3("x", 180.0)
        return m
    k = c / s
    ang = math.acos(max(-1.0, min(1.0, float(z @ d))))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    m[:3, :3] = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * (K @ K)
    return m


def frame(origin, direction):
    """= cadlib.frame_to: +Z bryły → 'direction', początek → 'origin'."""
    return Tm(*origin) @ rot_to(direction)


def frame_up(origin, z_dir, y_dir):
    """+Z bryły → z_dir, +Y → rzut y_dir na płaszczyznę ⟂ z_dir (np. położenie obudowy opaski)."""
    zv = np.asarray(z_dir, float) / np.linalg.norm(z_dir)
    yv = np.asarray(y_dir, float)
    yv = yv - (yv @ zv) * zv
    yv = yv / np.linalg.norm(yv)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(yv, zv), yv, zv, origin
    return m


def world(pos, eul):
    """= parts_aux.world: obrót wokół X, Y, Z (Rz·Ry·Rx), potem przesunięcie."""
    return Tm(*pos) @ Rm("z", eul[2]) @ Rm("y", eul[1]) @ Rm("x", eul[0])


def head_frame(seat, into):
    """Śruba: oparcie łba w 'seat', trzpień w kierunku 'into' (łeb w −into)."""
    return frame(seat, tuple(-c for c in into))


# ----------------------------------------------------------------------------------------------
# Złącza – typy części wg numerów katalogowych
# ----------------------------------------------------------------------------------------------
_FAST_USE: dict[str, list[str]] = {}


def _decoded(pn):
    d = F.decode_lr(pn)
    return d if d and d.get("length") else None


def fastener(pn, use, *, kind="flange", d=None, length=None, P=None, full_thread=None, key=None, name=None, status_note=None,
             bom_note=None):
    """Typ części śruby/wkrętu. Wymiary: jawne (d, length) albo z dekodera numeru LR. Zwraca klucz typu."""
    dec = _decoded(pn) if pn else None
    dd = d or (dec["d"] if dec else None)
    ll = length or (dec["length"] if dec else None)
    if dd is None or ll is None:
        raise ValueError(f"{pn}: brak wymiarów złącza")
    key = key or (f"screw_{pn.lower()}" if pn else f"screw_m{dd}x{ll}_{kind}")
    _FAST_USE.setdefault(key, [])
    if use not in _FAST_USE[key]:
        _FAST_USE[key].append(use)
    if key in PARTS:
        return key
    ft = full_thread if full_thread is not None else (kind == "flange" and not (pn or "").startswith(("FB", "FC")))
    if kind == "flange":
        fn = (lambda dd=dd, ll=ll, P=P, ft=ft: F.flange_screw(dd, ll, P=P, full_thread=ft))
        desc = "Śruba z łbem sześciokątnym z kołnierzem"
    elif kind == "hex":
        fn = (lambda dd=dd, ll=ll, P=P, ft=ft: F.hex_bolt(dd, ll, P=P, full_thread=ft))
        desc = "Śruba z łbem sześciokątnym"
    elif kind == "pan":
        fn = (lambda dd=dd, ll=ll, P=P: F.pan_screw(dd, ll, P=P))
        desc = "Wkręt z łbem walcowym (gniazdo Torx)"
    elif kind == "csk":
        fn = (lambda dd=dd, ll=ll, P=P: F.csk_screw(dd, ll, P=P))
        desc = "Wkręt z łbem stożkowym (płaskim)"
    else:
        raise ValueError(kind)
    pstr = f"×{P}" if P else ""
    ev = dec["evidence"] if dec else "wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin)"
    st = dec["status"] if dec else "D"
    probe = (0.4 * dd, -ll, -dd / 2.0 if kind == "csk" else 0.0)
    note = bom_note if pn else ("Numer katalogowy nieustalony – w wykazie części brak pozycji odpowiadającej temu złączu; "
                            "wymiary dobrane do otworu w modelu (D).")
    part(key, fn, probe=probe, name_pl=name or f"{desc} M{dd}{pstr}×{ll}" + (f" ({pn})" if pn else ""),
         name_en=f"Screw M{dd}x{ll}" + (f" ({pn})" if pn else ""), part_no=pn, material="steel_dark", system="FAST", bom_note=note,
         reason=f"Gwint i długość: {('dekoder numeru (' + st + '): ' + ev) if dec else ev}. "
                f"Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). {status_note or ''}".strip(),
         function_pl="", material_source="ZAŁOŻENIE: stal ocynkowana kl. 8.8")
    return key


def _finish_fastener_functions():
    for key, uses in _FAST_USE.items():
        PARTS[key]["function_pl"] = "Złącze gwintowe – docisk łączonych części siłą napięcia wstępnego. Zastosowanie: " + "; ".join(uses) + "."


def dowel_part(key, pn, d, length, hollow_id=None, use="", system="FAST", note=""):
    if key not in PARTS:
        part(key, (lambda: F.dowel(d, length, hollow_id=hollow_id)),
             name_pl=f"Kołek ustalający {'tulejkowy ' if hollow_id else ''}⌀{d}×{length}" + (f" ({pn})" if pn else ""),
             name_en=f"Dowel {d}x{length}", part_no=pn, material="steel", system=system,
             reason=f"Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. {note}".strip(),
             function_pl=f"Ustala wzajemne położenie łączonych części (pasowanie). {use}".strip())
    return key


# ----------------------------------------------------------------------------------------------
# Kinematyka położenia początkowego (OWK θ = 0) – zgodna z przeglądarką
# ----------------------------------------------------------------------------------------------
PHASES = v("crank_pin_phase_deg")


def piston_z(c, th=0.0):
    a = math.radians(PHASES[c - 1] + th)
    return E.R * math.cos(a) + math.sqrt(E.L ** 2 - (E.R * math.sin(a)) ** 2)


def rod_pose(c, th=0.0):
    a = math.radians(PHASES[c - 1] + th)
    return -E.R * math.sin(a), E.R * math.cos(a), -math.degrees(math.asin(E.R * math.sin(a) / E.L))


# płaszczyzny czół grzybków: końce trzonków obu rodzajów zaworów w TAPPET_Z (różnica długości 0,3 mm – źródła C)
VALVE_FACE_Z = E.VALVE_FACE_Z
SPIN = {
    "tensioner": T.SPIN_TENS,       # rolki na grzbiecie pasa: kierunek przeciwny do wału, n = n_wału · r_koła / (r_rolki + grzbiet)
    "idler": T.SPIN_IDLER,
    "rtensioner": T.SPIN_RTENS,
    "pump": 0.5,                    # koło pompy 30 z. = koło wałka tylne 30 z. → n_pompy = n_wału / 2
    "outer_rotor": P.OUTER_ROTOR_RATIO,   # gerotor 8/9
}


# ==============================================================================================
# Definicja złożenia
# ==============================================================================================
def _core():
    # --- blok
    part("cyl_block", C.cyl_block, name_pl="Blok cylindrów", name_en="Cylinder block", part_no="LCF104180", material="cast_iron",
         material_status="C", material_source="Wikipedia: Rover L-series engine (infobox: Block = cast iron)",
         reason="Średnica cylindrów 84,5 mm (B); skok 88,9 mm (B); skrzynia korbowa z obwiedni ruchu korbowodów i przeciwwag "
                "(+3,5 mm); kanały oleju, gniazda i otwory złączy – układ i wymiary D. Płaszcz wodny (cylindry syjamskie, "
                "kolumny śrub głowicy, przeloty do 7 zaślepek rdzeni) – kształt i wymiary D, ścianki sprawdzane automatycznie.",
         function_pl="Korpus silnika: cylindry, gniazda łożysk głównych, kanały olejowe; przenosi siły spalania; baza montażowa.",
         params=["bore", "bore_spacing", "main_journals"])
    inst("ENG.BLOCK", "cyl_block", "U-BLOCK")
    part("gallery_ball", C.gallery_ball_plug, name_pl="Kulka zaślepiająca wiercenie zasilania łożyska ⌀8", name_en="Gallery ball plug",
         material="steel", system="ENG", bom_note="Element bloku LCF104180 (nie występuje w katalogu osobno).",
         reason="Średnica 8 mm dobrana do pogłębienia wiercenia (D).",
         function_pl="Zamyka technologiczny wylot wiercenia zasilającego łożysko główne (wciśnięta kulka).")
    for k, x in enumerate(E.MAIN_X, 1):
        inst(f"ENG.BLOCK.BALL{k}", "gallery_ball", "U-BLOCK", Tm(*C.main_feed_ball_pos(x)))
    part("core_plug_side", lambda: C.core_plug(35.0, 8.0), name_pl="Zaślepka rdzenia miseczkowa ⌀35", name_en="Core plug 35",
         part_no="37D2260L", material="steel", reason="Liczba 6 (B, katalog); średnica i położenie – D.",
         function_pl="Zamyka otwór technologiczny po rdzeniu odlewniczym płaszcza wodnego.")
    for i, (x, s) in enumerate(C.CORE_PLUGS, 1):
        y_face = s * 88.0
        inst(f"ENG.COREPLUG.{i}", "core_plug_side", "U-COREPLUGS-RH" if s > 0 else "U-COREPLUGS-LH",
             frame((x, y_face - s * 8.5, C.CORE_PLUG_Z), (0, s, 0)))
    part("core_plug_rear", lambda: C.core_plug(30.0, 8.0), name_pl="Zaślepka rdzenia tylna ⌀30", name_en="Rear core plug",
         part_no="ERR6164", material="steel", reason="Numer (B); średnica i położenie – D.",
         function_pl="Zamyka tylny otwór technologiczny bloku.")
    inst("ENG.COREPLUG.REAR", "core_plug_rear", "U-REARPLUGS", frame((E.BLOCK_X1 - 8.5, *C.REAR_CORE_PLUG), (1, 0, 0)))
    part("gallery_plug_rear", lambda: F.socket_plug(16.0, 10.0, 1.5, 8.0), probe=(6.4, -10.0, 0.0),
         name_pl="Korek kanału olejowego M16×1,5 (gniazdo 8)",
         name_en="Gallery plug, rear", part_no="LYQ100120L", material="steel", reason="Numer (B); gwint M16×1,5 i długość – D.",
         function_pl="Zamyka tylny wylot głównego kanału olejowego (wiercenie technologiczne).")
    inst("ENG.GALLERYPLUG", "gallery_plug_rear", "U-REARPLUGS", frame((E.BLOCK_X1 - 0.5, *C.REAR_GALLERY_PLUG), (1, 0, 0)),
         mates=["ENG.BLOCK"])
    part("oil_restrictor", H.oil_restrictor, name_pl="Dławik zasilania oleju głowicy", name_en="Cylinder head oil feed restrictor",
         part_no="LCL100010L", material="steel", reason="Numer (B); wymiary ⌀11×6, otwór ⌀2 – D.",
         function_pl="Ogranicza przepływ oleju do głowicy (utrzymanie ciśnienia w łożyskach wału).")
    inst("ENG.RESTRICTOR", "oil_restrictor", "U-RESTRICTOR", Tm(*E.HEAD_OIL_FEED, E.DECK - 6.0))
    # kołki w bloku
    dowel_part("dowel_head", "LCL100020L", 14.0, 16.0, hollow_id=12.0, use="Głowica–blok (tulejka współosiowa ze śrubą głowicy).")
    for i, (x, y) in enumerate(E.HEAD_DOWELS, 1):
        inst(f"ENG.DOWEL.HEAD{i}", "dowel_head", "U-BLOCK", Tm(x, y, E.DECK + E.GASKET_T / 2))
    dowel_part("dowel_pump_rh", "12H4636L", 8.0, 12.0, use="Pompa oleju–blok, strona prawa.")
    dowel_part("dowel_pump_lh", "LYU100300L", 8.0, 12.0, use="Pompa oleju–blok, strona lewa.")
    for (pn, (y, z)), key in zip(P.PUMP_DOWELS, ("dowel_pump_rh", "dowel_pump_lh")):
        inst(f"ENG.DOWEL.{key[-2:].upper()}PUMP", key, "U-BLOCK", Tm(E.BLOCK_X0 - 0.4, y, z) @ rot_to((1, 0, 0)))
    dowel_part("dowel_backplate", "CAM7824L", 10.0, 14.0, use="Płyta tylna–blok.")
    for i, (y, z) in enumerate(C.BACKPLATE_DOWELS, 1):
        inst(f"ENG.DOWEL.BACKPLATE{i}", "dowel_backplate", "U-BLOCK", Tm(E.BLOCK_X1 - 3.0, y, z) @ rot_to((1, 0, 0)))
    dowel_part("dowel_gbx_upper", "FRC2482", 10.0, 20.0, use="Obudowa sprzęgła–blok, górne.")
    for i, (y, z) in enumerate(C.GEARBOX_DOWELS_UP, 1):
        inst(f"ENG.DOWEL.GBXU{i}", "dowel_gbx_upper", "U-BLOCK", Tm(E.BLOCK_X1, y, z) @ rot_to((1, 0, 0)))
    dowel_part("dowel_gbx_lower", "BDU1649L", 14.0, 22.0, use="Obudowa sprzęgła–blok, dolne (strona lewa).",
               note="Położenie umowne: 103 mm od osi wału, czyli w obrysie koła zamachowego (promień 140 mm, D) – prawdziwe miejsce nieznane.")
    for i, (y, z) in enumerate(C.GEARBOX_DOWELS_LOW, 1):
        inst(f"ENG.DOWEL.GBXL{i}", "dowel_gbx_lower", "U-BLOCK", Tm(E.BLOCK_X1 - 1.0, y, z) @ rot_to((1, 0, 0)))

    # --- łożyska główne
    for kind, kw, nm in (("main_cap", {}, "Pokrywa łożyska głównego"), ("main_cap_thrust", {"thrust": True}, "Pokrywa łożyska głównego oporowego (nr 3)"),
                         ("main_cap_front", {"pickup_tap": True}, "Pokrywa łożyska głównego nr 1 (gwint wspornika smoka)")):
        part(kind, (lambda kw=kw: C.main_cap(**kw)), name_pl=nm, name_en="Main bearing cap", material="cast_iron", system="ENG",
             bom_note="Pokrywy obrabiane razem z blokiem – część LCF104180 (brak osobnego numeru).",
             reason="5 pokryw po 2 śruby – rysunek JLR LB0104 (C); kształt i wymiary – założenie (D). Katalog Rimmer: 8 śrub BDU1934L i 8 kołków 12H4547 – "
                    "różnica w ilości niewyjaśniona.",
             function_pl="Zamyka od dołu gniazdo łożyska głównego i wraz z blokiem ustala położenie wału korbowego.")
    part("main_shell_upper", lambda: C.main_shell(True), name_pl="Panewka główna górna (z rowkiem i otworem)", name_en="Main bearing shell, upper",
         part_no="LEB101060L", material="bearing", reason="Zestaw LEB101060L (B); wymiary – D.",
         function_pl="Ślizgowa powierzchnia nośna czopa głównego; rowek rozprowadza olej z kanału bloku.")
    part("main_shell_lower", lambda: C.main_shell(False), name_pl="Panewka główna dolna", name_en="Main bearing shell, lower",
         part_no="LEB101060L", material="bearing", reason="Zestaw LEB101060L (B); wymiary – D.",
         function_pl="Ślizgowa powierzchnia nośna czopa głównego w pokrywie.")
    part("thrust_washer", C.thrust_washer, name_pl="Półpierścień oporowy wału", name_en="Crankshaft thrust washer (half)",
         part_no="BHM1592L", material="bearing", reason="Zestaw BHM1592L (B); grubość 2,3 mm i liczba (2 dolne) – D.",
         function_pl="Przejmuje siły osiowe wału korbowego (luz osiowy).")
    cap_bolt = fastener("BDU1934L", "pokrywy łożysk głównych do bloku", d=10.0, length=66.0, full_thread=False, kind="flange",
                        status_note="Wymiary niedekodowalne – M10×66 dobrane do otworów (D); katalog: 8 szt., model: 10 (5 pokryw).")
    dowel_part("dowel_maincap", "12H4547", 14.0, 11.0, hollow_id=11.0, use="Pokrywa łożyska głównego–blok (tulejka wokół śruby).")
    for k, x in enumerate(E.MAIN_X, 1):
        key = "main_cap_front" if k == 1 else "main_cap_thrust" if k == 3 else "main_cap"
        cid = inst(f"ENG.MAINCAP.{k}", key, "U-MAINCAPS", Tm(x, 0, 0))
        inst(f"ENG.MAINSHELL.{k}.U", "main_shell_upper", "U-MAINSHELL-U", Tm(x, 0, 0))
        inst(f"ENG.MAINSHELL.{k}.L", "main_shell_lower", "U-MAINCAPS", Tm(x, 0, 0))
        for s in (-1, 1):
            y = s * E.MAINCAP_BOLT_Y
            inst(f"ENG.MAINCAP.{k}.BOLT{'LR'[s > 0]}", cap_bolt, "U-MAINCAP-BOLTS", head_frame((x, y, -E.MAINCAP_H + 0.8), (0, 0, 1)),
                 mates=["ENG.BLOCK", cid])
            inst(f"ENG.MAINCAP.{k}.DOWEL{'LR'[s > 0]}", "dowel_maincap", "U-MAINCAPS", Tm(x, y, 0.0))
    # półpierścienie dolne w kieszeniach pokrywy nr 3 (x = ±8,7 … ±11); strona z rowkami (lokalnie x = 0) – do ramion wału
    # półpierścienie na czołach pokrywy środkowej (x ±11 … ±13,3), rowki olejowe w stronę czół oporowych wału
    inst("ENG.THRUST.RL", "thrust_washer", "U-MAINCAPS", Tm(C.BULK_T / 2 + C.THRUST_T, 0, 0) @ Rm("y", 180.0), mates=["ENG.MAINCAP.3"])
    inst("ENG.THRUST.FL", "thrust_washer", "U-MAINCAPS", Tm(-C.BULK_T / 2 - C.THRUST_T, 0, 0) @ Rm("x", 180.0), mates=["ENG.MAINCAP.3"])

    # --- wał korbowy i elementy wirujące z wałem (dzieci węzła wału)
    part("crankshaft", C.crankshaft, name_pl="Wał korbowy", name_en="Crankshaft", part_no="LEF101290L", material="steel",
         reason="Skok 88,9 mm → promień 44,45 mm (B); fazy czopów z kolejności zapłonu 1-3-4-2 (C); czopy, ramiona, przeciwwagi – D.",
         function_pl="Zamienia ruch posuwisto-zwrotny tłoków na obrotowy; przeciwciężary równoważą siły bezwładności.",
         params=["stroke", "crank_pin_phase_deg", "main_journal_d", "crankpin_d"])
    inst("ENG.CRANK", "crankshaft", "U-CRANK", role="crank")
    part("crank_key", C.crank_key, name_pl="Wpust koła zębatego wału", name_en="Timing gear key", part_no="LEK100080L", material="steel",
         reason="Numer (B); wymiary 5×5×25 – D.", function_pl="Przenosi moment z wału na koło zębate paska rozrządu (ustala jego kątowe położenie).")
    inst("ENG.CRANK.KEY", "crank_key", "U-CRANKKEY", Tm(-270.0, 0.0, 14.5), parent="ENG.CRANK", role="child")
    dowel_part("dowel_flywheel", "12H1301L", 8.0, 15.0, use="Koło zamachowe–kołnierz wału (ustalenie kątowe).")
    inst("ENG.CRANK.DOWEL", "dowel_flywheel", "U-CRANK", Tm(E.REAR_X, *E.FLYWHEEL_DOWEL) @ rot_to((1, 0, 0)), parent="ENG.CRANK", role="child")
    part("flywheel", C.flywheel, name_pl="Koło zamachowe", name_en="Flywheel", part_no="ERR6745L", material="cast_iron",
         reason="Numer (B); średnica 280 i grubość 32 mm – D; koło impulsowe 36−2 – ZAŁOŻENIE.",
         function_pl="Magazynuje energię i wygładza obroty; powierzchnia cierna sprzęgła; znaczniki dla czujnika położenia wału.",
         params=["flywheel_d", "flywheel_t"])
    inst("ENG.FLYWHEEL", "flywheel", "U-FLYWHEEL", Tm(E.REAR_X, 0, 0), parent="ENG.CRANK", role="child")
    part("ring_gear", C.ring_gear, name_pl="Wieniec zębaty koła zamachowego", name_en="Ring gear", part_no="DAM8566L", material="steel",
         reason="Numer (B); 118 zębów, moduł 2,5 – ZAŁOŻENIE (D).", function_pl="Zazębia się z zębnikiem rozrusznika podczas rozruchu.",
         params=["flywheel_ring_teeth", "flywheel_ring_module"])
    inst("ENG.FLYWHEEL.RING", "ring_gear", "U-FLYWHEEL", parent="ENG.FLYWHEEL", role="child")
    fw_bolt = fastener("LYG10012L", "koło zamachowe do wału", d=10.0, length=36.0, P=1.0, full_thread=False,
                       status_note="Rodzina LYG niedekodowalna: M10×1 (gwint w wale – model) × 36 dobrane do piasty 22 mm (D).")
    for i, (y, z) in enumerate(E.FLYWHEEL_BOLTS, 1):
        inst(f"ENG.FLYWHEEL.BOLT{i}", fw_bolt, "U-FLYWHEEL-BOLTS", head_frame((22.0, y, z), (-1, 0, 0)), parent="ENG.FLYWHEEL", role="child",
             mates=["ENG.CRANK", "ENG.FLYWHEEL"])
    dowel_part("dowel_clutch", "PSJ10001L", 8.0, 16.0, use="Docisk sprzęgła–koło zamachowe.")
    for i, (y, z) in enumerate(E.CLUTCH_DOWELS, 1):
        inst(f"ENG.FLYWHEEL.DOWEL{i}", "dowel_clutch", "U-FLYWHEEL", Tm(C.FW_T - 1.0, y, z) @ rot_to((1, 0, 0)), parent="ENG.FLYWHEEL",
             role="child")
    # --- tył: płyta, obudowa uszczelniacza
    part("backplate", C.backplate, name_pl="Płyta tylna silnika", name_en="Engine backplate", part_no="ERR6157", material="steel",
         reason="Numer (B); blacha 2,5 mm i zarys – D.", function_pl="Osłania koło zamachowe od strony silnika, centruje obudowę sprzęgła, nośnik czujnika położenia wału.")
    inst("ENG.BACKPLATE", "backplate", "U-BACKPLATE")
    csk = fastener("CDU1346L", "płyta tylna do bloku (łby stożkowe)", kind="csk", d=8.0, length=16.0,
                   status_note="Numer niedekodowalny – M8×16 dobrane do otworów (D).")
    for i, (y, z) in enumerate(C.BACKPLATE_CSK, 1):
        inst(f"ENG.BACKPLATE.CSK{i}", csk, "U-BACKPLATE-SCREWS", head_frame((E.BLOCK_X1 + E.BACKPLATE_T, y, z), (-1, 0, 0)),
             mates=["ENG.BLOCK", "ENG.BACKPLATE"])
    pan = fastener("SS106120ML", "płyta tylna do bloku (łeb walcowy)", kind="pan")
    inst("ENG.BACKPLATE.PAN", pan, "U-BACKPLATE-SCREWS", head_frame((E.BLOCK_X1 + E.BACKPLATE_T, *C.BACKPLATE_PAN), (-1, 0, 0)),
         mates=["ENG.BLOCK", "ENG.BACKPLATE"])
    part("rear_seal_housing", C.rear_seal_housing, name_pl="Obudowa tylnego uszczelniacza wału z uszczelniaczem", name_en="Rear crankshaft seal & housing",
         part_no="ERR7028", material="aluminium", reason="Numer (B); wymiary – D.",
         function_pl="Uszczelnia wyjście wału korbowego z bloku od strony koła zamachowego.")
    inst("ENG.REARSEAL", "rear_seal_housing", "U-REARSEAL")
    rs = fastener("FS106165L", "obudowa tylnego uszczelniacza do bloku")
    for i, (y, z) in enumerate(E.REARSEAL_SCREWS, 1):
        inst(f"ENG.REARSEAL.SCREW{i}", rs, "U-REARSEAL", head_frame((E.BLOCK_X1 + 10.0, y, z), (-1, 0, 0)), mates=["ENG.BLOCK", "ENG.REARSEAL"])


def _recip():
    rw = v("ring_widths")
    part("piston", R.piston, name_pl="Tłok z komorą spalania", name_en="Piston", part_no="LFL104750L", material="aluminium",
         reason="Średnica nominalna = otwór 84,5 mm − luz (B/D); wysokości, komora (wtrysk bezpośredni), rowki, wybrania zaworowe – D.",
         function_pl="Przenosi ciśnienie gazów na korbowód; komora spalania w denku (wtrysk bezpośredni – wersja Di).",
         params=["bore", "piston_clearance", "piston_compression_h"])
    names = ["Pierścień uszczelniający (1.)", "Pierścień stożkowy z hakiem (2.)", "Pierścień zgarniający z ekspanderem (3.)"]
    funcs = ["Uszczelnia komorę spalania i odprowadza ciepło z tłoka do gładzi.",
             "Wspomaga uszczelnienie i zgarnia nadmiar oleju (profil Napier).",
             "Reguluje grubość filmu olejowego na gładzi; olej spływa przez otwory w rowku."]
    for k in (1, 2, 3):
        part(f"piston_ring_{k}", (lambda k=k: R.piston_ring(k)), name_pl=names[k - 1], name_en=f"Piston ring {k}", part_no="LFP101751L",
             material="steel", reason="Zestaw LFP101751L (B); liczba 3 (C); przekroje – D.", function_pl=funcs[k - 1], params=["ring_widths"])
    part("gudgeon_pin", R.gudgeon_pin, name_pl="Sworzeń tłokowy", name_en="Gudgeon pin", material="steel", system="ENG",
         bom_note="W katalogu w zespole tłoka LFL104750L (brak osobnego numeru).", reason="⌀28×70 – D.",
         function_pl="Przegubowo łączy tłok z główką korbowodu.", params=["pin_d", "pin_l"])
    part("pin_circlip", R.pin_circlip, name_pl="Pierścień osadczy sworznia", name_en="Gudgeon pin circlip", part_no="LFN10006L",
         material="steel", reason="Numer i ilość 8 (B); drut ⌀1,2 – D.", function_pl="Zabezpiecza sworzeń przed przesunięciem osiowym.")
    part("conrod", R.conrod, name_pl="Korbowód", name_en="Connecting rod", part_no="ERR6953", material="steel",
         reason="Numer i ilość 4 (B); rozstaw osi 145 mm i przekrój dwuteowy – D.", function_pl="Łączy tłok z wałem; przenosi siły gazowe i bezwładności.",
         params=["conrod_length", "crankpin_d", "pin_d"])
    part("conrod_cap", R.conrod_cap, name_pl="Pokrywa stopy korbowodu", name_en="Con rod cap", part_no="ERR6953", material="steel",
         reason="Część zespołu ERR6953; wymiary – D.", function_pl="Zamyka stopę korbowodu na czopie korbowym.")
    part("small_end_bush", R.small_end_bush, name_pl="Tulejka główki korbowodu", name_en="Small end bush", part_no="ERR6978",
         material="bearing", reason="Numer (B); wymiary – D.", function_pl="Łożysko ślizgowe sworznia w główce korbowodu.")
    part("bigend_shell", R.bigend_shell, name_pl="Panewka korbowodowa (połówka)", name_en="Big end bearing shell", part_no="ERR6376",
         material="bearing", reason="Numer i ilość 8 (B); wymiary – D.", function_pl="Ślizgowa powierzchnia nośna czopa korbowego.")
    part("rod_bolt", R.rod_bolt, name_pl="Śruba korbowodu M9×1", name_en="Con rod bolt", part_no="ERR6954L", material="steel_dark",
         reason="Numer i ilość 8 (B); gwint M9×1 – D.", function_pl="Śruba pokrywy stopy – część pasowana ustala pokrywę, napięcie wstępne dociska ją do korbowodu.")
    part("rod_nut", R.rod_nut, name_pl="Nakrętka korbowodu M9×1", name_en="Con rod nut", part_no="CAM6263L", material="steel_dark",
         reason="Numer i ilość 8 (B); wymiary – D.", function_pl="Nakrętka śruby korbowodu.")
    for c, xc in enumerate(E.XC, 1):
        pid = inst(f"ENG.PISTON.{c}", "piston", f"U-PISTON-{c}", Tm(xc, 0, piston_z(c)), role="piston", cyl=c)
        for k in (1, 2, 3):
            inst(f"ENG.PISTON.{c}.RING{k}", f"piston_ring_{k}", f"U-PISTON-{c}", Tm(0, 0, R.GROOVES[k - 1][0]), parent=pid, role="child")
        inst(f"ENG.PISTON.{c}.PIN", "gudgeon_pin", f"U-PISTON-{c}", parent=pid, role="child")
        for s in (-1, 1):
            inst(f"ENG.PISTON.{c}.CLIP{'FR'[s > 0]}", "pin_circlip", f"U-PISTON-{c}", Tm(s * (R.PIN_L / 2 + 0.2 + 0.625), 0, 0), parent=pid,
                 role="child")
        y, z, rx = rod_pose(c)
        rid = inst(f"ENG.ROD.{c}", "conrod", f"U-PISTON-{c}", Tm(xc, y, z) @ Rm("x", rx), role="conrod", cyl=c)
        inst(f"ENG.ROD.{c}.BUSH", "small_end_bush", f"U-PISTON-{c}", Tm(0, 0, E.L), parent=rid, role="child")
        inst(f"ENG.ROD.{c}.SHELL.U", "bigend_shell", f"U-PISTON-{c}", parent=rid, role="child")
        cap = inst(f"ENG.ROD.{c}.CAP", "conrod_cap", f"U-RODCAP-{c}", parent=rid, role="child")
        inst(f"ENG.ROD.{c}.SHELL.L", "bigend_shell", f"U-RODCAP-{c}", Rm("x", 180.0), parent=rid, role="child")
        for s in (-1, 1):
            yb = s * R.ROD_BOLT_Y
            inst(f"ENG.ROD.{c}.BOLT{'LR'[s > 0]}", "rod_bolt", f"U-PISTON-{c}", Tm(0, yb, R.SHOULDER_Z), parent=rid, role="child",
                 mates=[rid, cap])
            inst(f"ENG.ROD.{c}.NUT{'LR'[s > 0]}", "rod_nut", f"U-RODCAP-{c}", frame((0, yb, R.CAP_Z), (0, 0, -1)), parent=rid, role="child",
                 mates=[f"ENG.ROD.{c}.BOLT{'LR'[s > 0]}"])


def _head():
    part("head_gasket", H.head_gasket, name_pl="Uszczelka pod głowicę 1,20 mm (2 otwory ID) z pierścieniami ogniowymi",
         name_en="Cylinder head gasket 1.20 mm", part_no="LVB100920", material="composite",
         reason="Numer i grubość 1,20 mm (B, katalog: 3 grubości 1,05/1,20/1,35); otwory i obrys zmierzone na zdjęciach trzech "
                "uszczelek (±1–2 mm; długość 420 mm i ⌀85,5 – katalog Ajusa 10101510: C); przeznaczenie otworów – interpretacja (D).",
         function_pl="Uszczelnia głowicę z blokiem (komory spalania, kanały oleju i cieczy); grubość dobiera się do wystawania tłoków.",
         params=["head_gasket_t"])
    inst("ENG.HEADGASKET", "head_gasket", "U-HEADGASKET")
    part("cyl_head", H.cyl_head, name_pl="Głowica cylindrów", name_en="Cylinder head", part_no="LDF107830L", material="aluminium",
         material_status="C", material_source="Wikipedia: Rover L-series engine (infobox: Head = aluminium alloy)",
         reason="Układ SOHC 8 zaworów (C); kształt zewnętrzny wg rysunku JLR LB0011 (kolumny śrub, wnęki wtryskiwaczy, skrzynka "
                "wylotu cieczy i blok ucha przy końcu od rozrządu – topologia C); otwory płaszczyzny wg uszczelki (C); wymiary D. "
                "Płaszcz wodny niezamodelowany (tylko komora wylotu i otwory przelotowe).",
         function_pl="Zamyka cylindry: kanały dolotowe i wydechowe, gniazda i prowadnice zaworów, wtryskiwacze, świece żarowe, łoża wałka.")
    inst("ENG.HEAD", "cyl_head", "U-HEAD")
    hb = "head_bolt"
    part(hb, lambda: F.torx_flange_bolt(11.0, v("head_bolt_l"), 1.5, 15.2, 11.1, 11.0, 20.0, 2.5, v("head_bolt_thread_l")),
         probe=(4.4, -v("head_bolt_l"), 0.0),
         name_pl="Śruba głowicy M11×1,5×225 (Torx zewnętrzny)", name_en="Cylinder head bolt", part_no="LDG100040L", material="steel_dark",
         reason="Gwint M11×1,5 i długość 225 mm – zamienniki Reinz 14-32007-01 (C; Elring podaje 230 mm); łeb i długość gwintu – D.",
         function_pl="Dociska głowicę do bloku przez uszczelkę (10 szt.); śruba rozciągana – kolejność i momenty: brak danych (E).",
         params=["head_bolt_d", "head_bolt_l", "head_bolt_pitch"])
    for i, (x, y) in enumerate(E.HEAD_BOLTS, 1):
        inst(f"ENG.HEADBOLT.{i:02d}", hb, f"U-HEADBOLT-{i:02d}", head_frame((x, y, E.HEAD_BOLT_SEAT_Z), (0, 0, -1)),
             mates=["ENG.BLOCK", "ENG.HEAD"])
    part("head_core_plug", lambda: C.core_plug(28.0, 7.5), name_pl="Zaślepka rdzenia głowicy ⌀28", name_en="Head core plug",
         part_no="LYB100430L", material="steel", reason="Numer i ilość 2 (B); średnica i położenie – D.",
         function_pl="Zamyka otwór technologiczny po rdzeniu odlewniczym głowicy.")
    inst("ENG.HEAD.COREPLUG.F", "head_core_plug", "U-HEAD", frame((E.BLOCK_X0 + 8.0, *H.CORE_PLUG_YZ), (-1, 0, 0)))
    inst("ENG.HEAD.COREPLUG.R", "head_core_plug", "U-HEAD", frame((E.BLOCK_X1 - 8.0, *H.CORE_PLUG_YZ), (1, 0, 0)))
    part("head_plug_bolt", lambda: F.hex_bolt(14.0, 10.0, P=1.5, full_thread=True), probe=(5.6, -10.0, 0.0),
         name_pl="Korek kanału głowicy M14×1,5", name_en="Head plug bolt",
         part_no="DBM572L", material="steel_dark", reason="Numer (B); położenie na przedniej ścianie wg rysunku LB0011 (C); gwint M14×1,5 i długość – D.",
         function_pl="Zamyka wiercenie technologiczne kanału w głowicy.")
    part("washer_alu1403l", lambda: F.washer(14.0, kind="sealing", od=20.0, h=1.5, id_=14.2), name_pl="Podkładka uszczelniająca ⌀14 (aluminium)",
         name_en="Sealing washer 14", part_no="ALU1403L", material="aluminium", reason="Numer (B); wymiary – D.",
         function_pl="Uszczelnia gwintowany korek (odkształca się plastycznie przy dokręcaniu).")
    gx, gz = E.HEAD_GALLERY_PLUG
    inst("ENG.HEAD.PLUG", "head_plug_bolt", "U-HEAD", head_frame((gx, -E.HEAD_HW - 1.5, gz), (0, 1, 0)), mates=["ENG.HEAD"])
    inst("ENG.HEAD.PLUGWASHER", "washer_alu1403l", "U-HEAD", frame((gx, -E.HEAD_HW, gz), (0, -1, 0)))
    dowel_part("dowel_carrier", "LYU100350L", 8.0, 11.0, use="Nośnik wałka–głowica.")
    for i, (x, y) in enumerate(E.CARRIER_DOWELS, 1):
        inst(f"ENG.HEAD.DOWEL{i}", "dowel_carrier", "U-HEAD", Tm(x, y, E.CAM_Z))
    # nośnik wałka, wałek, uszczelniacze
    part("cam_carrier", H.cam_carrier, name_pl="Nośnik wałka rozrządu (górna połowa łożysk)", name_en="Camshaft carrier", material="aluminium",
         system="ENG", bom_note="W katalogu część głowicy LDF107830L (śruby FB106075L „incl. in cylinder head”).",
         reason="Kształt wg rysunku JLR LB0011 (C): ramka z mostkami łożysk, 4 wybrania na wtryskiwacze i niskie ucha od przodu, "
                "kolumny śrub na pełną wysokość od strony kolektorów; wymiary – D.",
         function_pl="Górne połówki łożysk wałka rozrządu; mocowanie pokrywy wałka. Zakrywa łby śrub głowicy.")
    inst("ENG.CARRIER", "cam_carrier", "U-CARRIER")
    cb = fastener("FB106075L", "nośnik wałka do głowicy")
    for i, (x, y) in enumerate(E.CARRIER_BOLTS, 1):
        inst(f"ENG.CARRIER.BOLT{i}", cb, "U-CARRIER-BOLTS", head_frame((x, y, H.CARRIER_BOLT_SEAT), (0, 0, -1)), mates=["ENG.HEAD", "ENG.CARRIER"])
    part("camshaft", H.camshaft, name_pl="Wałek rozrządu", name_en="Camshaft", part_no="LGC105230L", material="cast_iron",
         reason="Fazy krzywek z kolejności zapłonu (C); promień bazowy 17,5, wznios 9 mm, czopy – D.",
         function_pl="Krzywki otwierają zawory w kolejności pracy cylindrów (½ prędkości wału); tylny koniec napędza pasek pompy wtryskowej.",
         params=["cam_base_r", "cam_nose_r", "valve_lift", "cam_lobe_w"])
    cam = inst("ENG.CAM", "camshaft", "U-CAMSHAFT", Tm(0, 0, E.CAM_Z), role="cam")
    part("cam_seal", H.cam_seal, name_pl="Uszczelniacz wałka rozrządu 30×42×7", name_en="Camshaft oil seal", part_no="LZB100271",
         material="rubber", reason="Zestaw LZB100271 (B); wymiary – D.", function_pl="Uszczelnia wyjście wałka rozrządu z głowicy (przód i tył).")
    inst("ENG.CAMSEAL.F", "cam_seal", "U-CAMSHAFT", frame((E.BLOCK_X0 + 0.5, 0, E.CAM_Z), (1, 0, 0)))
    inst("ENG.CAMSEAL.R", "cam_seal", "U-CAMSHAFT", frame((E.BLOCK_X1 - 0.5, 0, E.CAM_Z), (-1, 0, 0)))
    part("roll_pin_cam", lambda: F.roll_pin(5.0, 12.0), name_pl="Kołek sprężysty ⌀5×12 koła wałka", name_en="Cam gear roll pin",
         part_no="PA112180", material="steel", reason="Numer i ilość 2 (B); wymiary dobrane do otworów – D.",
         function_pl="Ustala kątowe położenie koła zębatego na wałku rozrządu.")
    for i, (y, z) in enumerate(H.CAM_PIN_YZ, 1):
        inst(f"ENG.CAM.PIN{i}", "roll_pin_cam", "U-CAMSHAFT", Tm(H.CAM_FRONT_X + 2.0, y, z) @ rot_to((1, 0, 0)), parent=cam, role="child")
    # zawory
    for kind, nm in (("IN", "dolotowy"), ("EX", "wydechowy")):
        k = kind.lower()
        part(f"valve_{k}", (lambda kind=kind: H.valve(kind)), name_pl=f"Zawór {nm}", name_en=f"Valve, {'inlet' if kind == 'IN' else 'exhaust'}",
             part_no="LGH100990L" if kind == "IN" else "LGH100980L", material="steel", status="C",
             reason="Grzybek, trzonek i długość z zamienników (AE V94018 / FAI EV100980 – C); kształt przejść i rowki klinów – D.",
             function_pl="Otwiera i zamyka " + ("dopływ powietrza do cylindra." if kind == "IN" else "wylot spalin (pracuje w najwyższej temperaturze)."),
             params=[f"{'inlet' if kind == 'IN' else 'exhaust'}_valve_{p}" for p in ("d", "stem_d", "len")])
        part(f"seat_insert_{k}", (lambda kind=kind: H.valve_seat(kind)), name_pl=f"Gniazdo zaworu {nm}go (wstawiane)",
             name_en=f"Valve seat insert, {'inlet' if kind == 'IN' else 'exhaust'}", part_no="LGK101070L" if kind == "IN" else "LGK101080L",
             material="steel", reason="Numer (B); wymiary – D.", function_pl="Przylgnia zaworu odporna na zużycie i temperaturę.")
    for key, fn, pn, nm, fun in (("valve_guide", H.valve_guide, "LGJ100510L", "Prowadnica zaworu", "Prowadzi trzonek współosiowo z gniazdem i odprowadza ciepło."),
                                 ("stem_seal", H.stem_seal, "LJQ100680L", "Uszczelniacz trzonka zaworu", "Ogranicza spływ oleju po trzonku do cylindra."),
                                 ("valve_spring", H.valve_spring, "LGL100430L", "Sprężyna zaworu", "Zamyka zawór i utrzymuje styk popychacza z krzywką."),
                                 ("spring_cap", H.spring_cap, "LJC100130L", "Talerzyk sprężyny", "Przenosi siłę sprężyny na trzonek przez kliny."),
                                 ("tappet", H.tappet, "LGR100340L", "Popychacz hydrauliczny szklankowy", "Przenosi ruch krzywki na zawór; element hydrauliczny kasuje luz.")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material="rubber" if key == "stem_seal" else "steel",
             reason="Numer (B); wymiary – D." + (" Wysokość montażowa 38 mm (D); przeglądarka skaluje sprężynę ze wzniosem." if key == "valve_spring" else ""),
             function_pl=fun)
    for kind in ("IN", "EX"):
        part(f"valve_collet_{kind.lower()}", (lambda kind=kind: H.valve_collet(H.VD[kind][1])), name_pl=f"Klin zaworu ({'dolot' if kind == 'IN' else 'wydech'})",
             name_en="Valve collet", part_no="WAM2578L", material="steel", reason="Numer i ilość 16 (B); stożek 7°, 3 występy – D.",
             function_pl="Połówka klina mocująca talerzyk sprężyny na trzonku zaworu.")
    for c, kind, xv in H.VALVES:
        k = kind.lower()
        tag = f"{c}{kind}"
        u = f"U-VALVE-{tag}"
        zf = VALVE_FACE_Z[kind]
        inst(f"ENG.SEAT.{tag}", f"seat_insert_{k}", "U-HEAD", Tm(xv, 0, E.HEAD_Z0), mates=["ENG.HEAD"])
        inst(f"ENG.GUIDE.{tag}", "valve_guide", "U-HEAD", Tm(xv, 0, E.GUIDE_Z0), mates=["ENG.HEAD"])
        inst(f"ENG.STEMSEAL.{tag}", "stem_seal", u, Tm(xv, 0, E.GUIDE_Z1 - 8.0), mates=[f"ENG.GUIDE.{tag}", f"ENG.VALVE.{tag}"])
        inst(f"ENG.SPRING.{tag}", "valve_spring", u, Tm(xv, 0, E.SPRING_SEAT_Z), role="valve_spring", cyl=c, valve_kind=("inlet" if kind == "IN" else "exhaust"))
        vid = inst(f"ENG.VALVE.{tag}", f"valve_{k}", u, Tm(xv, 0, zf), role="valve", cyl=c, valve_kind=("inlet" if kind == "IN" else "exhaust"),
                   mates=[f"ENG.SEAT.{tag}"])
        zcap = E.SPRING_SEAT_Z + E.SPRING_L - zf
        inst(f"ENG.VALVE.{tag}.CAP", "spring_cap", u, Tm(0, 0, zcap), parent=vid, role="child", mates=[f"ENG.SPRING.{tag}"])
        zc = H.VD[kind][2] - 9.0
        for s, nm in ((0.0, "A"), (180.0, "B")):
            inst(f"ENG.VALVE.{tag}.COLLET{nm}", f"valve_collet_{k}", u, Tm(0, 0, zc) @ Rm("z", s), parent=vid, role="child",
                 mates=[vid, f"ENG.VALVE.{tag}.CAP"])
        inst(f"ENG.TAPPET.{tag}", "tappet", f"U-TAPPET-{tag}", Tm(xv, 0, E.TAPPET_Z), role="tappet", cyl=c,
             valve_kind=("inlet" if kind == "IN" else "exhaust"), mates=["ENG.HEAD"])
    # pokrywa wałka, korek, osłona, ucho
    part("cam_cover", V.cam_cover, name_pl="Pokrywa wałka rozrządu z komorą odpowietrzenia", name_en="Camshaft cover", part_no="LDR102190L",
         material="aluminium",
         reason="Numer (B); układ – szyjka wlewu przy końcu od rozrządu, komora odpowietrzenia z króćcem przy końcu od skrzyni – "
                "rysunek JLR LB0008a (C); otwory i obrys wg uszczelki (C); wysokości i ścianki – D.",
         function_pl="Zamyka komorę wałka i popychaczy; utrzymuje olej w głowicy; odpowietrzenie skrzyni korbowej (króciec przewodu ERR6161).")
    inst("ENG.CAMCOVER", "cam_cover", "U-CAMCOVER")
    part("cam_cover_gasket", V.cam_cover_gasket, name_pl="Uszczelka pokrywy wałka", name_en="Camshaft cover gasket", part_no="LVP100400",
         material="rubber", reason="Numer (B); otwory, krawędzie i 4 wycięcia na wtryskiwacze zmierzone na zdjęciach dwóch sprzedawców "
                                   "(zgodność ok. 1 mm, skala z rozstawu 93 mm – C); grubość 3 mm – D.",
         function_pl="Uszczelnia pokrywę wałka na nośniku.")
    inst("ENG.CAMCOVER.GASKET", "cam_cover_gasket", "U-CAMCOVER")
    ccb = fastener("FB106105L", "pokrywa wałka do nośnika")
    for i, (x, y) in enumerate(E.CAMCOVER_BOLTS, 1):
        inst(f"ENG.CAMCOVER.BOLT{i:02d}", ccb, "U-CAMCOVER-BOLTS", head_frame((x, y, E.CC_BOLT_SEAT), (0, 0, -1)),
             mates=["ENG.CARRIER", "ENG.CAMCOVER"])
    part("oil_filler_cap", V.oil_filler_cap, name_pl="Korek wlewu oleju (żółty) z uszczelką", name_en="Oil filler cap", part_no="LQC100270L",
         material="plastic_yellow", reason="Numer i kolor (B); 6 występów uchwytu – rysunek LB0008a i zdjęcie z domeny publicznej (C); wymiary i zamek "
                                    "bagnetowy – D.",
         function_pl="Zamyka wlew oleju (zamek bagnetowy, uszczelka LUD100040); w tym modelu dostępny po zdjęciu osłony silnika.")
    neck = Tm(*E.CC_FILLER, V.NECK_TOP)
    inst("ENG.FILLERCAP", "oil_filler_cap", "U-FILLERCAP", neck)
    part("engine_cover", V.engine_cover, name_pl="Osłona silnika „DIRECT INJECTION”", name_en="Engine cover", part_no="ERR5558", material="plastic",
         reason="Numer (B); kształt wg zdjęcia komory silnika właściciela i rysunku JLR LB0008a (wyższy pas środkowy, 7 rowków, napis, znak, "
                "otwór bagnetu, wycięcie na przewód dolotowy, 3 wkręty – C); wymiary z jednego ujęcia ±15–20 mm – D.",
         function_pl="Górna osłona akustyczna silnika i pompy wtryskowej.")
    inst("ENG.ENGINECOVER", "engine_cover", "U-ENGINECOVER")
    part("filler_grommet", V.filler_grommet, name_pl="Pierścień gumowy szyjki wlewu oleju", name_en="Oil filler grommet", part_no="LWY100020L",
         material="rubber", reason="Numer (B); położenie na szyjce – rysunek LB0008a (C); wymiary – D.",
         function_pl="Uszczelnia i wycisza przestrzeń między szyjką wlewu a osłoną silnika.")
    inst("ENG.CAMCOVER.GROMMET", "filler_grommet", "U-CAMCOVER", neck, mates=["ENG.CAMCOVER"])
    ecs = fastener("SN106165L", "osłona silnika do kolektora i kanału dolotowego", kind="pan")
    seats = [(x, y, V.CV_POST_Z + V.CV_T, "AIR.INMANIFOLD") for (x, y) in V.CV_SCREWS_REAR] + \
            [(*V.CV_SCREW_FRONT, V.CV_EAR_Z + V.CV_T, "AIR.DUCT")]
    for i, (x, y, z, host) in enumerate(seats, 1):
        inst(f"ENG.ENGINECOVER.SCREW{i}", ecs, "U-ENGINECOVER-SCREWS", head_frame((x, y, z), (0, 0, -1)), mates=[host, "ENG.ENGINECOVER"])
    part("lifting_bracket", H.lifting_bracket, name_pl="Ucho do podnoszenia silnika (przednie)", name_en="Engine lifting bracket", part_no="ERR5726L",
         material="steel", reason="Numer (B); położenie na bloku głowicy przy końcu od rozrządu i 2 śruby – rysunek JLR LB0011 (C); wymiary – D.",
         function_pl="Punkt zaczepienia zawiesia przy wyjmowaniu silnika.")
    inst("ENG.LIFTBRACKET", "lifting_bracket", "U-LIFTBRACKET")
    lb = fastener("SH108161P", "ucho do podnoszenia do głowicy", kind="hex", d=8, length=16, full_thread=True,
                  name="Śruba z łbem sześciokątnym M8×16 (SH108161P)",
                  status_note="Numer i M8×16: karta katalogu JLR Classic 60393 (C).",
                  bom_note="Numer z karty katalogu JLR Classic 60393 (głowica); brak w wykazie części z katalogu Rimmer.")
    for i, (x, z) in enumerate(E.LIFT_BOLTS, 1):
        inst(f"ENG.LIFTBRACKET.BOLT{i}", lb, "U-LIFTBRACKET", head_frame((x, E.LIFT_BLOCK[2] - H.LIFT_T, z), (0, 1, 0)), mates=["ENG.HEAD", "ENG.LIFTBRACKET"])


def _timing():
    cam = "ENG.CAM"
    # --- przód: koło wału, tłumik, śruba
    part("crank_gear", T.crank_gear, name_pl="Koło zębate wału (22 z.)", name_en="Crankshaft timing gear", part_no="LHH100670", material="steel",
         reason="Numer (B); liczba zębów 22 i zarys – D; piasta = bieżnia uszczelniacza przedniego (D).",
         function_pl="Napędza pasek rozrządu; piasta stanowi bieżnię przedniego uszczelniacza wału.")
    inst("ENG.CRANKGEAR", "crank_gear", "U-CRANKGEAR", parent="ENG.CRANK", role="child", mates=["ENG.CRANK", "ENG.CRANK.KEY"])
    part("crank_damper", T.crank_damper, name_pl="Koło pasowe wału z tłumikiem drgań", name_en="Crankshaft pulley & damper", part_no="LHG100740",
         material="cast_iron", reason="Numer (B); 6 rowków PK, średnica i budowa – D.",
         function_pl="Napędza pasek osprzętu; pierścień bezwładnościowy na gumie tłumi drgania skrętne wału.", params=["damper_d"])
    inst("ENG.DAMPER", "crank_damper", "U-DAMPER", parent="ENG.CRANK", role="child", mates=["ENG.CRANK"])
    part("crank_damper_rubber", T.crank_damper_rubber, name_pl="Pierścień gumowy tłumika", name_en="Damper rubber", part_no="LHG100740",
         material="rubber", reason="Część LHG100740; wymiary – D.", function_pl="Sprężysto-tłumiące połączenie piasty z pierścieniem bezwładnościowym.")
    inst("ENG.DAMPER.RUBBER", "crank_damper_rubber", "U-DAMPER", parent="ENG.CRANK", role="child", mates=["ENG.DAMPER"])
    part("crank_pulley_bolt", F.crank_pulley_bolt, probe=(5.6, -42.0, 0.0),
         name_pl="Śruba koła pasowego i koła zębatego wału M14×1,5 z podkładką",
         name_en="Crankshaft pulley bolt", part_no="LFH100160L", material="steel_dark",
         reason="Numer (B; ta sama śruba mocuje koło pasowe i koło zębate); gwint M14×1,5, podkładka ⌀50 – D.",
         function_pl="Dociska koło pasowe z tłumikiem i koło zębate do czopu wału (pakiet zaciskany jedną śrubą).")
    inst("ENG.CRANKBOLT", "crank_pulley_bolt", "U-CRANKBOLT", head_frame((T.CRANK_BOLT_FACE, 0, 0), (1, 0, 0)), parent="ENG.CRANK", role="child",
         mates=["ENG.CRANK", "ENG.DAMPER"])
    # --- koło wałka i tłumik (dzieci wałka)
    part("cam_gear", T.cam_gear, name_pl="Koło zębate wałka (44 z.)", name_en="Camshaft timing gear", part_no="LHB101610", material="steel",
         reason="Numer (B); 44 zęby (2:1) i kształt – D.", function_pl="Napędza wałek rozrządu z prędkością ½ wału.")
    inst("ENG.CAMGEAR", "cam_gear", "U-CAMGEAR", parent=cam, role="child", mates=[cam])
    part("cam_gear_damper", T.cam_gear_damper, name_pl="Tłumik koła wałka", name_en="Camshaft gear damper", part_no="LHG100760L",
         material="steel", reason="Numer (B); budowa i wymiary – D.", function_pl="Tłumi drgania skrętne wałka rozrządu (wymuszane przez pompę wtryskową).")
    inst("ENG.CAMGEAR.DAMPER", "cam_gear_damper", "U-CAMGEAR-DAMPER", parent=cam, role="child")
    part("cam_gear_damper_rubber", T.cam_gear_damper_rubber, name_pl="Guma tłumika koła wałka", name_en="Camshaft damper rubber", part_no="LHG100760L",
         material="rubber", reason="Część LHG100760L; wymiary – D.", function_pl="Element sprężysto-tłumiący tłumika.")
    inst("ENG.CAMGEAR.DAMPER.RUBBER", "cam_gear_damper_rubber", "U-CAMGEAR-DAMPER", parent=cam, role="child", mates=["ENG.CAMGEAR.DAMPER"])
    cgb = fastener("FS112406", "koło wałka do wałka (przód) i piasta tylna do wałka")
    inst("ENG.CAMGEAR.BOLT", cgb, "U-CAMGEAR", head_frame((T.CAMGEAR_BOLT_FACE, 0, 0), (1, 0, 0)), parent=cam, role="child", mates=[cam, "ENG.CAMGEAR"],
         bom_use="front camshaft gear securing")
    dsc = fastener("SYG10006L", "tłumik do koła wałka", kind="hex", d=6.0, length=16.0, full_thread=True,
                   status_note="Rodzina SYG niedekodowalna – M6×16 dobrane do gwintu w kole (D).")
    for i, (y, z) in enumerate(E.CAMGEAR_DAMPER_SCREWS, 1):
        inst(f"ENG.CAMGEAR.DAMPER.SCREW{i}", dsc, "U-CAMGEAR-DAMPER", head_frame((T.CAMGEAR_DAMPER_SCREW_FACE, y, z), (1, 0, 0)),
             parent=cam, role="child", mates=["ENG.CAMGEAR", "ENG.CAMGEAR.DAMPER"])
    # --- pasek, napinacz, rolka
    part("timing_belt_front", T.front_belt, name_pl="Pasek rozrządu przedni 112 z.", name_en="Front timing belt 112T", part_no="LHN100760",
         material="rubber", status="D", reason="Numer i 112 zębów (B; katalog: 112 lub 114 zależnie od nr silnika); podziałka 9,525, szer. 30 (C); "
                                              "długość = zęby × podziałka (dokładnie), zarys zęba – D.",
         function_pl="Synchronizuje wałek rozrządu z wałem korbowym (2:1).")
    inst("ENG.TBELT.F", "timing_belt_front", "U-TBELT-F", mates=["ENG.CRANKGEAR", "ENG.CAMGEAR", "ENG.TENS.PULLEY", "ENG.IDLER"])
    for key, fn, nm, pn in (("tensioner_arm", T.tensioner_arm, "Wahacz napinacza z czopem rolki", "LHP100840"),
                            ("tensioner_sleeve", T.tensioner_sleeve, "Tulejka osi wahacza", "LHP100840"),
                            ("tensioner_cup", T.tensioner_cup, "Miseczka sprężyny napinacza", "LXQ100020L"),
                            ("tensioner_spring", T.tensioner_spring, "Sprężyna skrętna napinacza", "LHR100330L")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material="steel",
             reason="Numer (B); kształt i wymiary – D.", function_pl="Napinacz paska rozrządu: sprężyna obraca wahacz z rolką, śruba blokująca ustala położenie po napięciu.")
    for key in ("tensioner_arm", "tensioner_sleeve", "tensioner_cup", "tensioner_spring"):
        inst(f"ENG.TENS.{key.split('_')[1].upper()}", key, "U-TENSIONER",
             mates=["ENG.TENS.PULLEY"] if key == "tensioner_arm" else ["ENG.TENS.ARM"] if key == "tensioner_sleeve" else [])
    part("tensioner_pulley", T.tensioner_pulley, name_pl="Rolka napinacza z łożyskiem", name_en="Tensioner pulley", part_no="LHP100840",
         material="steel", reason="Część LHP100840; łożysko 17×40×12 – D.", function_pl="Dociska pasek od strony grzbietu (napięcie paska).")
    inst("ENG.TENS.PULLEY", "tensioner_pulley", "U-TENSIONER", Tm(0, *T.TENS_C), role="spin", spin_ratio=SPIN["tensioner"])
    tp = fastener("FS110306", "oś wahacza napinacza do bloku (silniki od 17N000187)")
    inst("ENG.TENS.PIVOTBOLT", tp, "U-TENSIONER", head_frame((T.CUP_X[0], *E.TENS_PIVOT), (1, 0, 0)), mates=["ENG.BLOCK", "ENG.TENS.SLEEVE"])
    tl = fastener("FC110087ML", "śruba blokująca napinacza", d=10.0, length=40.0, full_thread=False,
                  status_note="Długość 40 mm wg komentarza konstrukcyjnego (dekoder FC ×5 dałby 40 – D).")
    inst("ENG.TENS.LOCKBOLT", tl, "U-TENSIONER", head_frame((T.CUP_X[1] - 4.0, *E.TENS_LOCK), (1, 0, 0)), mates=["ENG.BLOCK"])
    part("washer_wa110061l", lambda: F.washer(10.0), name_pl="Podkładka M10 śruby blokującej napinacza", name_en="Washer M10", part_no="WA110061L",
         material="steel", reason="Numer (B); ISO 7089 – D.", function_pl="Rozkłada nacisk łba śruby blokującej na miseczkę napinacza.")
    inst("ENG.TENS.WASHER", "washer_wa110061l", "U-TENSIONER", frame((T.CUP_X[1] - 4.0, *E.TENS_LOCK), (1, 0, 0)))
    part("idler", T.idler, name_pl="Rolka prowadząca paska rozrządu", name_en="Timing belt idler", part_no="LHV100160", material="steel",
         reason="Numer (B); ⌀56, łożysko 10×30×9 – D.", function_pl="Prowadzi pasek i zwiększa kąt opasania kół.")
    inst("ENG.IDLER", "idler", "U-IDLER", Tm(0, *E.IDLER_POS), role="spin", spin_ratio=SPIN["idler"])
    part("idler_stud", lambda: F.stud(10.0, 60.0, 20.0), probe=(4.0, -20.0, 40.0),
         name_pl="Szpilka rolki prowadzącej M10", name_en="Idler stud", part_no="LXJ100010",
         material="steel_dark", reason="Numer (B); M10, koniec wkręcany 20 mm, długość 60 – D.", function_pl="Oś rolki prowadzącej wkręcona w blok.")
    inst("ENG.IDLER.STUD", "idler_stud", "U-IDLERSTUD", frame((T.BOSS_X, *E.IDLER_POS), (-1, 0, 0)), mates=["ENG.BLOCK", "ENG.IDLER", "ENG.IDLER.NUT"])
    part("idler_nut", lambda: F.flange_nut(10.0), name_pl="Nakrętka rolki prowadzącej M10 z kołnierzem", name_en="Idler nut", part_no="LXE100010L",
         material="steel_dark", reason="Numer (B); EN 1661 – D.", function_pl="Mocuje rolkę prowadzącą na szpilce.")
    inst("ENG.IDLER.NUT", "idler_nut", "U-IDLER", frame((T.IDLER_SLEEVE_X[1], *E.IDLER_POS), (-1, 0, 0)), mates=["ENG.IDLER.STUD"])
    # --- osłony przednie
    covers = (("timing_cover_inner_upper", T.inner_cover_upper, "Osłona rozrządu wewnętrzna górna", "LJR104570", "U-TCOVER-IU"),
              ("timing_cover_inner_lower", T.inner_cover_lower, "Osłona rozrządu wewnętrzna dolna", "LJR104590", "U-TCOVER-IL"),
              ("timing_cover_outer_upper", T.outer_cover_upper, "Osłona rozrządu zewnętrzna górna", "LJR104550L", "U-TCOVER-U"),
              ("timing_cover_outer_lower", T.outer_cover_lower, "Osłona rozrządu zewnętrzna dolna", "ERR6147L", "U-TCOVER-L"))
    for key, fn, nm, pn, u in covers:
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material="plastic",
             reason="Numer (B); obrys = otoczka kół z luzem, zaczepy i kominki śrub – D.", function_pl="Osłania napęd rozrządu przed zanieczyszczeniami.")
        inst("ENG." + key.upper().replace("TIMING_COVER_", "TCOVER."), key, u)
    for key, fn, nm, pn, u, pos in (("timing_cover_plug_inner", T.plug_inner_cover, "Zaślepka osłony wewnętrznej", "EYB10009L", "U-TCOVER-IU", None),
                                    ("timing_cover_plug_outer", T.plug_outer_cover, "Zaślepka osłony zewnętrznej (dostęp do śruby napinacza)", "LGY100030L", "U-TCOVER-L", None)):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material="rubber", reason="Numer (B); wymiary – D.",
             function_pl="Zamyka otwór serwisowy w osłonie rozrządu.")
        inst("ENG." + key.upper().replace("TIMING_COVER_", ""), key, u)
    seal_unit = {"outer_upper": "U-TCOVER-U", "outer_rh": "U-TCOVER-L", "outer_lh": "U-TCOVER-L", "inner_upper": "U-TCOVER-IU", "inner_lower": "U-TCOVER-IL"}
    for skey, (pn, desc, fn) in T.FRONT_SEALS.items():
        part(skey, fn, name_pl=f"Uszczelka osłony rozrządu ({desc})", name_en=f"Front timing cover seal, {desc}", part_no=pn, material="rubber",
             reason="Numer i odcinek (B, katalog); przekrój i przebieg – D.", function_pl="Uszczelnia styk osłony rozrządu z silnikiem / drugą osłoną.")
        u = next(val for k_, val in seal_unit.items() if skey.startswith("seal_fcover_" + k_))
        inst("ENG.TSEAL." + skey[len("seal_fcover_"):].upper(), skey, u, bom_use=desc)      # LJQ101020: dwie pozycje katalogu
    s201 = fastener("FS106201PL", "osłony rozrządu wewnętrzne")
    for i, (y, z) in enumerate(E.FCOVER_INNER_UPPER_SCREWS, 1):
        inst(f"ENG.TCOVER.IU.SCREW{i}", s201, "U-TCOVER-IU-SCREWS", head_frame((T.IC0, y, z), (1, 0, 0)), mates=["ENG.HEAD", "ENG.TCOVER.INNER_UPPER"],
             bom_use="inner timing cover securing > upper")
    for i, (y, z) in enumerate(E.FCOVER_INNER_LOWER_SCREWS, 1):
        inst(f"ENG.TCOVER.IL.SCREW{i}", s201, "U-TCOVER-IL-SCREWS", head_frame((T.IC0, y, z), (1, 0, 0)), mates=["ENG.BLOCK", "ENG.TCOVER.INNER_LOWER"],
             bom_use="inner timing cover securing > lower")
    s205 = fastener("FS106205L", "osłony rozrządu zewnętrzne (przód i tył)")
    for i, (y, z) in enumerate(E.FCOVER_UPPER_LUGS, 1):
        inst(f"ENG.TCOVER.U.LUGSCREW{i}", s205, "U-TCOVER-U-SCREWS", head_frame((-257.0, y, z), (1, 0, 0)), mates=["ENG.HEAD", "ENG.TCOVER.OUTER_UPPER"],
             bom_use="outer cover securing > upper")
    for i, (y, z) in enumerate(E.FCOVER_UPPER_TOWERS, 1):
        inst(f"ENG.TCOVER.U.TOWERSCREW{i}", s205, "U-TCOVER-U-SCREWS", head_frame((-251.0, y, z), (1, 0, 0)),
             mates=["ENG.HEAD", "ENG.TCOVER.OUTER_UPPER", "ENG.TCOVER.INNER_UPPER"], bom_use="outer cover securing > upper")
    for i, (y, z) in enumerate(E.FCOVER_LOWER_LUGS, 1):
        inst(f"ENG.TCOVER.L.LUGSCREW{i}", s205, "U-TCOVER-L-SCREWS", head_frame((-257.0, y, z), (1, 0, 0)),
             mates=["LUB.PUMP.HOUSING", "ENG.TCOVER.OUTER_LOWER"], bom_use="outer cover securing > lower")
    s065 = fastener("FB106065L", "osłona rozrządu zewnętrzna dolna (kominki)")
    for i, (y, z) in enumerate(E.FCOVER_LOWER_TOWERS, 1):
        inst(f"ENG.TCOVER.L.TOWERSCREW{i}", s065, "U-TCOVER-L-SCREWS", head_frame((-251.0, y, z), (1, 0, 0)),
             mates=["ENG.BLOCK", "ENG.TCOVER.OUTER_LOWER", "ENG.TCOVER.INNER_LOWER"])
    # --- tył: piasta, koło wałka, koło pompy, pasek, napinacz, osłony
    part("rear_cam_hub", T.rear_cam_hub, name_pl="Piasta tylnego koła wałka", name_en="Rear camshaft gear hub", part_no="LHC100380", material="steel",
         reason="Numer (B); wymiary – D.", function_pl="Osadza tylne koło wałka (regulacja kąta pompy w wycięciach łukowych).")
    inst("ENG.RCAMHUB", "rear_cam_hub", "U-CAMHUB-R", parent=cam, role="child", mates=[cam])
    inst("ENG.RCAMHUB.BOLT", cgb, "U-CAMHUB-R", head_frame((T.RHUB_BOLT_FACE, 0, 0), (-1, 0, 0)), parent=cam, role="child", mates=[cam, "ENG.RCAMHUB"],
         bom_use="hub to camshaft")
    part("rear_cam_gear", T.rear_cam_gear, name_pl="Koło wałka napędu pompy (30 z.)", name_en="Rear camshaft gear", part_no="LXX100010L", material="steel",
         reason="Numer (B); 30 zębów – D.", function_pl="Napędza tylny pasek pompy wtryskowej.")
    inst("ENG.RCAMGEAR", "rear_cam_gear", "U-CAMGEAR-R", parent=cam, role="child")
    rgs = fastener("FS108181L", "tylne koło wałka do piasty")
    for i, (y, z) in enumerate(E.RHUB_SCREWS, 1):
        inst(f"ENG.RCAMGEAR.SCREW{i}", rgs, "U-CAMGEAR-R", head_frame((T.RGEAR_WEB[1], y, z), (-1, 0, 0)), parent=cam, role="child",
             mates=["ENG.RCAMHUB", "ENG.RCAMGEAR"])
    part("pump_gear", T.pump_gear, name_pl="Koło pompy wtryskowej (30 z.)", name_en="Injection pump gear", part_no="MVE100100", material="steel",
         reason="Numer (B); 30 zębów (n = ½ wału) – D.", function_pl="Napędza wałek pompy wtryskowej (½ prędkości wału).")
    pg = inst("FUEL.PUMPGEAR", "pump_gear", "U-PUMPGEAR", Tm(0, *E.PUMP_AXIS), role="spin", spin_ratio=SPIN["pump"])
    part("pump_shaft_nut", T.pump_shaft_nut, name_pl="Nakrętka wałka pompy M12×1,5 z podkładką sprężystą", name_en="Pump shaft nut",
         part_no="ERR5634E", material="steel_dark", reason="W zespole pompy ERR5634E (B); wymiary – D.", function_pl="Mocuje koło na stożku wałka pompy.")
    inst("FUEL.PUMPGEAR.NUT", "pump_shaft_nut", "U-PUMPGEAR", parent=pg, role="child", mates=["FUEL.PUMP", "FUEL.PUMP.SHAFT"])
    part("timing_belt_rear", T.rear_belt, name_pl="Pasek rozrządu tylny (napęd pompy)", name_en="Rear timing belt", part_no="MVF100040", material="rubber",
         reason="Numer (B); 82 zęby i zarys – D; długość = zęby × podziałka.", function_pl="Napędza pompę wtryskową od tylnego końca wałka rozrządu.")
    inst("ENG.TBELT.R", "timing_belt_rear", "U-TBELT-R", mates=["ENG.RCAMGEAR", "FUEL.PUMPGEAR", "ENG.RTENS.ROLLER"])
    part("rear_tensioner_base", T.rear_tensioner_base, name_pl="Napinacz tylny – mimośród z płytką", name_en="Rear tensioner base", part_no="LHP100550L",
         material="steel", reason="Numer (B); mimośród 6 mm – D.", function_pl="Mimośrodowy napinacz paska pompy.")
    inst("ENG.RTENS.BASE", "rear_tensioner_base", "U-RTENSIONER")
    part("rear_tensioner_roller", T.rear_tensioner_roller, name_pl="Rolka napinacza tylnego", name_en="Rear tensioner roller", part_no="LHP100550L",
         material="steel", reason="Część LHP100550L; wymiary – D.", function_pl="Dociska tylny pasek od strony grzbietu.")
    inst("ENG.RTENS.ROLLER", "rear_tensioner_roller", "U-RTENSIONER", Tm(0, *T.RTENS_C), role="spin", spin_ratio=SPIN["rtensioner"])
    rtb = fastener("SS110201E", "napinacz tylny do głowicy", kind="flange", d=10.0, length=20.0,
                   status_note="Rodzina SS (wkręt) – przyjęto łeb z kołnierzem (D).")
    inst("ENG.RTENS.BOLT", rtb, "U-RTENSIONER", head_frame((252.0, *E.RTENS_BOLT), (-1, 0, 0)), mates=["ENG.HEAD", "ENG.RTENS.BASE"])
    for key, fn, nm, pn, u in (("rear_cover_inner", T.rear_inner_cover, "Osłona tylna wewnętrzna", "LJJ100380L", "U-TCOVER-RI"),
                               ("rear_cover_outer", T.rear_outer_cover, "Osłona tylna zewnętrzna", "LJR103770", "U-TCOVER-R")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material="plastic", reason="Numer (B); kształt – D.",
             function_pl="Osłania tylny napęd pompy wtryskowej.")
        inst("ENG." + key.upper(), key, u)
    part("rear_cover_seal", T.rear_cover_seal, name_pl="Uszczelka tylnej osłony rozrządu", name_en="Rear timing cover seal", part_no="LJQ100690",
         material="rubber", reason="Numer (B); przekrój – D.", function_pl="Uszczelnia styk osłon tylnych.")
    inst("ENG.REAR_COVER_SEAL", "rear_cover_seal", "U-TCOVER-R")
    for i, (y, z) in enumerate(E.RCOVER_LUGS, 1):
        inst(f"ENG.RCOVER.LUGSCREW{i}", s205, "U-TCOVER-R-SCREWS", head_frame((240.0, y, z), (-1, 0, 0)),
             mates=["ENG.HEAD", "ENG.BLOCK", "ENG.REAR_COVER_OUTER", "FUEL.PUMP"], bom_use="rear timing belt & gear | screw > outer cover securing")
    for i, (y, z) in enumerate(E.RCOVER_TOWERS, 1):
        inst(f"ENG.RCOVER.TOWERSCREW{i}", s205, "U-TCOVER-R-SCREWS", head_frame((234.0, y, z), (-1, 0, 0)),
             mates=["ENG.HEAD", "ENG.REAR_COVER_OUTER", "ENG.REAR_COVER_INNER"], bom_use="rear timing belt & gear | screw > outer cover securing")
    s127 = fastener("FS106127ML", "osłona tylna wewnętrzna do głowicy; wspornik smoka do pokrywy łożyska")
    for i, (y, z) in enumerate(E.RCOVER_INNER_SCREWS, 1):
        inst(f"ENG.RCOVER.INNERSCREW{i}", s127, "U-TCOVER-RI", head_frame((E.RCOVER_INNER_X[1], y, z), (-1, 0, 0)),
             mates=["ENG.HEAD", "ENG.REAR_COVER_INNER"], bom_use="inner cover securing")


def _fuel():
    part("injection_pump", A.injection_pump, name_pl="Pompa wtryskowa rozdzielaczowa (Bosch VP37)", name_en="Fuel injection pump", part_no="ERR5634E",
         material="aluminium", reason="Numer (B); typ VP37 (C); kształt korpusu, kołnierz i króćce – D.",
         function_pl="Wytwarza ciśnienie wtrysku i rozdziela dawki paliwa do wtryskiwaczy (sterowanie elektroniczne).")
    inst("FUEL.PUMP", "injection_pump", "U-INJPUMP", Tm(0, *E.PUMP_AXIS))
    part("pump_drive_shaft", A.pump_drive_shaft, name_pl="Wałek napędowy pompy wtryskowej (stożek, wpust, gwint M12×1,5)",
         name_en="Injection pump drive shaft", part_no="ERR5634E", material="steel", reason="W zespole pompy ERR5634E (B); wymiary – D.",
         bom_note="Część zespołu pompy ERR5634E (nie występuje w katalogu osobno).",
         function_pl="Przenosi napęd z koła MVE100100 na pompę (½ prędkości wału); stożek i wpust ustalają koło.")
    inst("FUEL.PUMP.SHAFT", "pump_drive_shaft", "U-INJPUMP", Tm(0, *E.PUMP_AXIS), role="spin", spin_ratio=SPIN["pump"],
         mates=["FUEL.PUMP", "FUEL.PUMPGEAR"])
    part("pump_shutoff_solenoid", A.pump_shutoff_solenoid, name_pl="Elektrozawór odcięcia paliwa", name_en="Fuel shut-off solenoid",
         part_no="MAM100020L", material="steel", reason="Numer (B); gwint M19×1,5 – D.", function_pl="Odcina dopływ paliwa do elementu tłoczącego po wyłączeniu zapłonu.")
    inst("FUEL.PUMP.SOLENOID", "pump_shutoff_solenoid", "U-INJPUMP", Tm(0, *E.PUMP_AXIS), mates=["FUEL.PUMP"])
    ps = fastener(None, "pompa wtryskowa do wspornika", d=8.0, length=30.0, key="screw_injpump_m8x30",
                  name="Śruba z kołnierzem M8×30 mocowania pompy (numer nieustalony)", status_note="Brak pozycji w katalogu projektu (D).")
    for i, (x, y, z) in enumerate(A.PUMP_SCREWS, 1):
        inst(f"FUEL.PUMP.SCREW{i}", ps, "U-INJPUMP-SCREWS", frame((x, y, z), (-1, 0, 0)), mates=["ENG.BLOCK", "FUEL.PUMP"])
    part("injector", lambda: A.injector(flylead=False), name_pl="Wtryskiwacz (bez przewodu)", name_en="Fuel injector", part_no="MSC100620",
         material="steel", reason="Numer i ilość 3 (B); zasilanie osiowo od góry, boczny przelew, wybranie pod docisk – rysunek JLR LB0141 (C); wymiary D.", function_pl="Rozpyla paliwo w komorze spalania w tłoku.")
    part("injector_flylead", lambda: A.injector(flylead=True), name_pl="Wtryskiwacz nr 1 z czujnikiem ruchu iglicy (interpretacja)",
         name_en="Fuel injector with flylead", part_no="MSC100610", material="steel",
         reason="Numer i ilość 1 (B); przewód = czujnik ruchu iglicy – interpretacja niepotwierdzona; kształt D.",
         function_pl="Jak wtryskiwacz; dodatkowo sygnał początku wtrysku dla sterownika (interpretacja).")
    part("injector_lead", A.injector_lead, name_pl="Przewód z wtyczką czujnika wtryskiwacza 1 (część zespołu MSC100610)",
         name_en="Injector sensor lead with connector", part_no="MSC100610", material="plastic",
         reason="Część zespołu MSC100610 („z przewodem” – B); kształt wtyczki, liczba styków i trasa – D.",
         function_pl="Łączy czujnik ruchu iglicy z wiązką silnika (interpretacja).")
    part("injector_washer", A.injector_washer, name_pl="Podkładka uszczelniająca wtryskiwacza", name_en="Injector sealing washer", part_no="ERR4621",
         material="copper", reason="Numer (B); ⌀17,1/⌀7,6 – D.", function_pl="Uszczelnia gniazdo wtryskiwacza w głowicy i izoluje cieplnie.")
    for c in (1, 2, 3, 4):
        n = len(A.LEAK_DIRS[c])
        part(f"leakoff_banjo_{c}", (lambda c=c: A.leakoff_banjo(c)), name_pl=f"Końcówka przelewu wtryskiwacza {c} ({n} króć{'ce' if n > 1 else 'ec'})",
             name_en=f"Leak-off banjo {c}", part_no="MSP100730L", material="steel",
             reason="Z zestawu MSP100730L (B); układ króćców wg rysunku LB0141 (C); wymiary – D.", function_pl="Zbiera przelew paliwa z wtryskiwacza.")
    part("leakoff_washer", A.leakoff_washer, name_pl="Podkładka uszczelniająca przelewu", name_en="Leak-off sealing washer", part_no="ERR1304",
         material="copper", reason="Numer i ilość 8 (B); ⌀8,2/⌀13×1,5 – D.", function_pl="Uszczelnia połączenie śruby drążonej przelewu.")
    part("leakoff_bolt", A.leakoff_bolt, probe=(3.2, -18.0, 0.0), name_pl="Śruba drążona przelewu M8×1", name_en="Leak-off banjo bolt", part_no="MSP100730L",
         material="steel", reason="Z zestawu MSP100730L (B); M8×1×18 – D.", function_pl="Mocuje końcówkę przelewu do wtryskiwacza; kanał przelewu przez śrubę.")
    part("injector_clamp", A.injector_clamp, name_pl="Docisk wtryskiwacza (widełki)", name_en="Injector clamp", part_no="MUX100060L",
         material="steel", reason="Numer (B); widły w wybraniu wtryskiwacza, śruba od przodu – rysunek LB0141 (C); wymiary – D.", function_pl="Dociska wtryskiwacz do gniazda w głowicy.")
    part("injector_clamp_screw", A.injector_clamp_screw, probe=(3.2, -25.0, 0.0), name_pl="Śruba docisku wtryskiwacza M8×25", name_en="Injector clamp screw",
         part_no="FT108255L", material="steel_dark", reason="Numer (B); dekoder FT: M8×25 (D).", function_pl="Dociska widełki wtryskiwacza do głowicy.")
    for c, xc in enumerate(E.XC, 1):
        Wf = world(E.INJ_TIP(xc), A.INJ_EUL)
        u = f"U-INJECTOR-{c}"
        inst(f"FUEL.INJECTOR.{c}", "injector_flylead" if c == 1 else "injector", u, Wf, mates=["ENG.HEAD"])
        if c == 1:
            inst("FUEL.INJECTOR.1.LEAD", "injector_lead", u, Wf, mates=["FUEL.INJECTOR.1"])
        inst(f"FUEL.INJECTOR.{c}.WASHER", "injector_washer", u, Wf, mates=["ENG.HEAD"])
        inst(f"FUEL.INJECTOR.{c}.CLAMP", "injector_clamp", u, Wf, mates=[f"FUEL.INJECTOR.{c}"])
        seat = A.inj_pt(xc, (0.0, -E.INJ_CLAMP_OUT, A.CLAMP_SEAT_T))
        inst(f"FUEL.INJECTOR.{c}.CLAMPSCREW", "injector_clamp_screw", u, head_frame(seat, tuple(-q for q in A.INJ_DIR)),
             mates=["ENG.HEAD", f"FUEL.INJECTOR.{c}.CLAMP"])
        out = tuple(-q for q in A.LEAK_BOLT_DIR)                                  # na zewnątrz silnika
        inst(f"FUEL.LEAKOFF.{c}.BANJO", f"leakoff_banjo_{c}", "U-LEAKOFF", Wf, mates=[f"FUEL.LEAKOFF.{c}.BOLT"])
        inst(f"FUEL.LEAKOFF.{c}.WASHER_IN", "leakoff_washer", "U-LEAKOFF", frame(A.leak_axis_pt(xc, A.LEAK_FACE), out))
        inst(f"FUEL.LEAKOFF.{c}.WASHER_OUT", "leakoff_washer", "U-LEAKOFF", frame(A.leak_axis_pt(xc, A.LEAK_EYE_Y[0]), out))
        inst(f"FUEL.LEAKOFF.{c}.BOLT", "leakoff_bolt", "U-LEAKOFF", head_frame(A.leak_axis_pt(xc, A.LEAK_SEAT_Y), A.LEAK_BOLT_DIR),
             mates=[f"FUEL.INJECTOR.{c}"])
    part("hp_union_nut", A.hp_union_nut, name_pl="Nakrętka przewodu wtryskowego M12×1,5", name_en="HP pipe union nut", material="steel",
         system="FUEL", bom_note="Część zestawów przewodów wtryskowych MSP101070 / MSP101080 (brak osobnego numeru).", reason="M12×1,5, sz. 17 – D.",
         function_pl="Dociska stożkową końcówkę przewodu do gniazda pompy / wtryskiwacza.")
    for c in (1, 2, 3, 4):
        part(f"hp_pipe_{c}", (lambda c=c: A.hp_pipe(c)), name_pl=f"Przewód wtryskowy cylindra {c}", name_en=f"HP fuel pipe cyl {c}", material="steel",
             system="FUEL", bom_note=f"Z zestawu {'MSP101070 (prawy)' if c < 3 else 'MSP101080 (lewy)'}: 2 zestawy przewodów po 2 szt. – karta katalogu JLR "
                                     "Classic 60401; przypisanie cylindrów do zestawów – interpretacja.",
             reason=f"⌀6×2 (D); trasa D: od głowicy rozdzielacza pompy w górę przed głowicą silnika i łukiem do wtryskiwacza od góry; wszystkie 4 przewody "
                    f"mają tę samą długość osi {A.HP_LEN:.0f} mm (założenie konstrukcyjne).", function_pl="Prowadzi paliwo pod wysokim ciśnieniem z pompy do wtryskiwacza.")
        inst(f"FUEL.HPPIPE.{c}", f"hp_pipe_{c}", "U-HPPIPES")
        for k, (o, d) in enumerate(A.hp_nut_frames(c)):
            inst(f"FUEL.HPPIPE.{c}.NUT{'PI'[k]}", "hp_union_nut", "U-HPPIPES", frame(o, d),
                 mates=[f"FUEL.HPPIPE.{c}", "FUEL.PUMP" if k == 0 else f"FUEL.INJECTOR.{c}"])
    part("hp_clip", A.hp_clip, name_pl="Obejma przewodów wtryskowych", name_en="HP pipe clip", material="plastic", system="FUEL",
         bom_note="W zestawach przewodów (brak osobnego numeru).", reason="Kształt – D.", function_pl="Utrzymuje odstęp przewodów i tłumi ich drgania.")
    for k, (p, pair) in enumerate(zip(A.HP_CLIP_POS, ((1, 2), (3, 4))), 1):
        inst(f"FUEL.HPCLIP.{k}", "hp_clip", "U-HPPIPES", Tm(*p), mates=[f"FUEL.HPPIPE.{c}" for c in pair])
    for i in (1, 2, 3):
        part(f"leakoff_pipe_{i}", (lambda i=i: A.leakoff_pipe(i)), name_pl=f"Rurka przelewu {i}–{i + 1}", name_en=f"Leak-off pipe {i}",
             part_no="MSP100850L", material="plastic", reason="Numer i ilość 3 (B); przebieg od górnego króćca do bocznego następnej końcówki – rysunek LB0141 (C); ⌀4×⌀2,4 – D.", function_pl="Odprowadza przelew między wtryskiwaczami.")
        inst(f"FUEL.LEAKPIPE.{i}", f"leakoff_pipe_{i}", "U-LEAKOFF", mates=[f"FUEL.LEAKOFF.{i}.BANJO", f"FUEL.LEAKOFF.{i + 1}.BANJO"])
    part("leakoff_return_pipe", A.leakoff_return_pipe, name_pl="Rurka przelewu do szyny paliwowej", name_en="Leak-off return pipe", part_no="MSP100840L",
         material="plastic", reason="Numer (B); trasa D; szyna paliwowa PEP103060 niezamodelowana – dolny koniec rurki jest swobodny.",
         function_pl="Odprowadza przelew z wtryskiwaczy do powrotu paliwa.")
    inst("FUEL.LEAKRETURN", "leakoff_return_pipe", "U-LEAKOFF", mates=["FUEL.LEAKOFF.3.BANJO"])
    part("glow_plug", A.glow_plug, name_pl="Świeca żarowa M10×1", name_en="Glow plug", part_no="NCC100050L", material="steel",
         reason="Numer (B); M10×1, dł. 105 (zamiennik Kamoka KP024 – D); 4 świece (katalog: 3 lub 4 zależnie od nr silnika).",
         function_pl="Podgrzewa komorę spalania przy zimnym rozruchu.", params=["glow_plug_len"])
    part("glow_nut", A.glow_nut, name_pl="Nakrętka zacisku świecy M4", name_en="Glow plug nut", part_no="NH104041L", material="steel_dark",
         reason="Numer (B); dekoder NH: M4 (D).", function_pl="Mocuje końcówkę wiązki na zacisku świecy.")
    part("glow_harness", A.glow_harness, name_pl="Wiązka świec żarowych", name_en="Glow plug harness", part_no="NCD100080L", material="copper",
         reason="Numer (B); przebieg – D.", function_pl="Zasila świece żarowe z przekaźnika świec.")
    inst("FUEL.GLOWHARNESS", "glow_harness", "U-GLOWHARNESS")
    for c, xc in enumerate(E.XC, 1):
        Wg = world(E.GLOW_TIP(xc), A.GLOW_EUL)
        inst(f"FUEL.GLOWPLUG.{c}", "glow_plug", f"U-GLOWPLUG-{c}", Wg, mates=["ENG.HEAD"])
        inst(f"FUEL.GLOWPLUG.{c}.NUT", "glow_nut", "U-GLOWHARNESS", Wg @ Tm(0, 0, A.GLOW_NUT_T), mates=[f"FUEL.GLOWPLUG.{c}"])


def _lube():
    # pompa oleju
    for key, fn, nm, pn, mat, fun in (
            ("oil_pump_housing", P.oil_pump_housing, "Obudowa pompy oleju (pokrywa przednia bloku)", "LPF101200", "aluminium",
             "Pompa gerotorowa napędzana płaskami wału; kanały ssawny i tłoczny, zawór redukcyjny, termostat oleju, gniazdo filtra."),
            ("oil_pump_gasket", P.oil_pump_gasket, "Uszczelka pompy oleju", "LVG10005", "composite", "Uszczelnia obudowę pompy na czole bloku."),
            ("front_crank_seal", P.front_crank_seal, "Uszczelniacz przedni wału", "WZX1915", "rubber", "Uszczelnia wał na bieżni piasty koła zębatego."),
            ("relief_plunger", P.relief_plunger, "Tłoczek zaworu redukcyjnego", "WZX1917", "steel", "Otwiera upust przy nadmiernym ciśnieniu oleju."),
            ("relief_spring", P.relief_spring, "Sprężyna zaworu redukcyjnego", "WZX1917", "steel", "Ustala ciśnienie otwarcia zaworu redukcyjnego."),
            ("relief_plug", P.relief_plug, "Korek zaworu redukcyjnego", "WZX1917", "steel_dark", "Zamyka gniazdo zaworu redukcyjnego, oparcie sprężyny."),
            ("oil_thermostat", P.oil_thermostat, "Termostat oleju (obejście chłodnicy)", "LQX100110L", "steel", "Kieruje olej do chłodnicy po nagrzaniu."),
            ("thermostat_plug", P.thermostat_plug, "Korek termostatu oleju", "LQX100120L", "steel_dark", "Zamyka gniazdo termostatu oleju."),
            ("thermostat_plug_washer", P.thermostat_plug_washer, "Podkładka korka termostatu", "LRH100000L", "copper", "Uszczelnia korek termostatu."),
            ("filter_adaptor", P.filter_adaptor, "Króciec filtra oleju (drążony)", "CAM5331L", "steel", "Mocuje filtr i prowadzi olej oczyszczony do obudowy."),
            ("oil_pressure_switch", P.oil_pressure_switch, "Włącznik ciśnienia oleju", "NUC10003", "steel", "Zapala lampkę przy zbyt niskim ciśnieniu oleju."),
            ("oil_filter", P.oil_filter_placed, "Filtr oleju puszkowy", "ERR5542", "steel", "Oczyszcza olej przed doprowadzeniem do łożysk.")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material=mat,
             reason="Numer (B); kształt i wymiary – D.", function_pl=fun)
    inst("LUB.PUMP.HOUSING", "oil_pump_housing", "U-OILPUMP")
    inst("LUB.PUMP.GASKET", "oil_pump_gasket", "U-OILPUMP")
    inst("LUB.PUMP.SEAL", "front_crank_seal", "U-OILPUMP", mates=["LUB.PUMP.HOUSING"])
    inst("LUB.RELIEF.PLUNGER", "relief_plunger", "U-RELIEFVALVE")
    inst("LUB.RELIEF.SPRING", "relief_spring", "U-RELIEFVALVE", mates=["LUB.RELIEF.PLUNGER", "LUB.RELIEF.PLUG"])
    inst("LUB.RELIEF.PLUG", "relief_plug", "U-RELIEFVALVE", mates=["LUB.PUMP.HOUSING"])
    inst("LUB.OILTHERMO", "oil_thermostat", "U-OILTHERMOSTAT")
    inst("LUB.OILTHERMO.PLUG", "thermostat_plug", "U-OILTHERMOSTAT", mates=["LUB.PUMP.HOUSING"])
    inst("LUB.OILTHERMO.WASHER", "thermostat_plug_washer", "U-OILTHERMOSTAT")
    inst("LUB.FILTERADAPTOR", "filter_adaptor", "U-FILTERADAPTOR", mates=["LUB.PUMP.HOUSING", "LUB.FILTER"])
    inst("LUB.PRESSSWITCH", "oil_pressure_switch", "U-OILPRESSSWITCH", mates=["LUB.PUMP.HOUSING"])
    inst("LUB.FILTER", "oil_filter", "U-OILFILTER", mates=["LUB.FILTERADAPTOR"])
    part("oil_pump_inner_rotor", P.oil_pump_inner_rotor, name_pl="Wirnik wewnętrzny pompy (8 zębów)", name_en="Oil pump inner rotor", part_no="LPF101200",
         material="steel", reason="Część LPF101200; zarys sprzężony 8/9 (e = 3) – D.", function_pl="Napędzany płaskami wału; z wirnikiem zewnętrznym tworzy komory tłoczące.")
    inst("LUB.PUMP.INNERROTOR", "oil_pump_inner_rotor", "U-OILPUMP", parent="ENG.CRANK", role="child", mates=["ENG.CRANK"])
    part("oil_pump_outer_rotor", P.oil_pump_outer_rotor, name_pl="Wirnik zewnętrzny pompy (9 zębów)", name_en="Oil pump outer rotor", part_no="LPF101200",
         material="steel", reason="Część LPF101200; zarys – D; prędkość 8/9 wału.", function_pl="Obraca się mimośrodowo w obudowie; zmiana objętości komór pompuje olej.")
    inst("LUB.PUMP.OUTERROTOR", "oil_pump_outer_rotor", "U-OILPUMP", Tm(*P.OUTER_ROTOR_POS), role="spin", spin_ratio=SPIN["outer_rotor"])
    for i, (pn, (x, y, z)) in enumerate(P.pump_bolt_frames(), 1):
        if pn == "LYG10035L":
            key = fastener(pn, "pompa oleju do bloku", d=6.0, length=30.0, full_thread=False, status_note="Wymiary z opisu katalogu: M6 × 30 mm (C).")
        else:
            key = fastener(pn, "pompa oleju do bloku")
        inst(f"LUB.PUMP.BOLT{i}", key, "U-OILPUMP-BOLTS", head_frame((x, y, z), (1, 0, 0)), mates=["ENG.BLOCK", "LUB.PUMP.HOUSING", "LUB.PUMP.GASKET"])
    # miska, korek, czujnik
    part("oil_sump", P.oil_sump, name_pl="Miska olejowa", name_en="Oil sump", part_no="LSB102490", material="steel",
         reason="Numer (B); kołnierz 6 mm, 17 otworów (B: liczba śrub), kształt – D.", function_pl="Zbiornik oleju; zamyka skrzynię korbową od dołu.")
    inst("LUB.SUMP", "oil_sump", "U-SUMP")
    part("sump_drain_plug", P.sump_drain_plug, name_pl="Korek spustowy miski", name_en="Sump drain plug", part_no="LSF100040L", material="steel_dark",
         reason="Numer (B); gwint – D.", function_pl="Zamyka otwór spustowy oleju.")
    part("sump_plug_washer", P.sump_plug_washer, name_pl="Podkładka korka spustowego (aluminium)", name_en="Sump plug washer", part_no="ALU1403L",
         material="aluminium", reason="Numer (B); wymiary – D.", function_pl="Uszczelnia korek spustowy.")
    inst("LUB.DRAINPLUG", "sump_drain_plug", "U-DRAINPLUG", mates=["LUB.SUMP"])
    inst("LUB.DRAINWASHER", "sump_plug_washer", "U-DRAINPLUG", bom_use="washer, sump plug")
    part("oil_temp_sensor", P.oil_temp_sensor, name_pl="Czujnik temperatury oleju", name_en="Oil temperature sensor", part_no="ERR6397", material="steel",
         reason="Numer (B); położenie w misce i gwint – ZAŁOŻENIE (D, nie potwierdzono w źródłach).", function_pl="Sygnał temperatury oleju dla sterownika silnika.")
    inst("LUB.OILTEMP", "oil_temp_sensor", "U-OILTEMP", mates=["LUB.SUMP"])
    sb = fastener("FS108256", "miska olejowa do bloku; chłodnica oleju (dolna)")
    for i, (pn, (x, y, z)) in enumerate(P.sump_bolt_frames(), 1):
        inst(f"LUB.SUMP.SCREW{i:02d}", sb, "U-SUMP-SCREWS", head_frame((x, y, z), (0, 0, 1)), mates=["ENG.BLOCK", "LUB.SUMP"])
    # smok, bagnet
    for key, fn, nm, pn, mat, fun in (
            ("pickup_pipe", P.pickup_pipe, "Smok – rura ssawna z sitem", "ERR6229", "steel", "Doprowadza olej z dna miski do pompy; sito zatrzymuje większe zanieczyszczenia."),
            ("pickup_oring", P.pickup_oring, "Pierścień uszczelniający rury smoka", "CDU1344L", "rubber", "Uszczelnia wejście rury smoka w bloku."),
            ("pickup_bracket", P.pickup_bracket, "Wspornik rury smoka", "ERR6229", "steel", "Podpiera rurę smoka na pokrywie łożyska nr 1."),
            ("dipstick_tube", P.dipstick_tube, "Rurka bagnetu ze wspornikiem", "ERR5646L", "steel", "Prowadzi bagnet do miski."),
            ("dipstick", P.dipstick, "Bagnet poziomu oleju", "ERR6219", "steel", "Pomiar poziomu oleju (znaczniki MIN/MAX)."),
            ("dipstick_handle", P.dipstick_handle, "Uchwyt bagnetu (żółty, część zespołu ERR6219)", "ERR6219", "plastic_yellow",
             "Uchwyt do wyciągania bagnetu, dostępny przez otwór w osłonie silnika.")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material=mat, reason="Numer (B); kształt i trasa – D.",
             function_pl=fun)
    inst("LUB.PICKUP", "pickup_pipe", "U-STRAINER")
    inst("LUB.PICKUP.ORING", "pickup_oring", "U-STRAINER", mates=["LUB.PICKUP", "ENG.BLOCK"])
    inst("LUB.PICKUP.BRACKET", "pickup_bracket", "U-STRAINER", mates=["LUB.PICKUP"])
    pf = fastener("FS106181ML", "kołnierz rury smoka do bloku")
    for i, (x, y) in enumerate(C.PICKUP_SCREWS, 1):
        inst(f"LUB.PICKUP.SCREW{i}", pf, "U-STRAINER", head_frame((x, y, E.SKIRT_Z - P.PU_FLANGE_T), (0, 0, 1)), mates=["ENG.BLOCK", "LUB.PICKUP"])
    bx, by, bz = P.PU_BRACKET_SCREW
    inst("LUB.PICKUP.BRACKETSCREW", "screw_fs106127ml", "U-STRAINER", head_frame((bx, by, bz - 2.5), (0, 0, 1)),
         mates=["ENG.MAINCAP.1", "LUB.PICKUP.BRACKET"], bom_use="pick up pipe bracket")
    inst("LUB.DIPSTICK", "dipstick", "U-DIPSTICK", mates=["LUB.DIPTUBE"])
    inst("LUB.DIPSTICK.HANDLE", "dipstick_handle", "U-DIPSTICK", mates=["LUB.DIPSTICK"])
    inst("LUB.DIPTUBE", "dipstick_tube", "U-DIPTUBE", mates=["ENG.BLOCK"])
    ds = fastener("FS108122", "wspornik rurki bagnetu do głowicy")
    bx, by, bz = E.DIP_BRACKET
    inst("LUB.DIPTUBE.SCREW", ds, "U-DIPTUBE", head_frame((bx, by - P.DIP_PLATE_T, bz), (0, 1, 0)), mates=["ENG.HEAD", "LUB.DIPTUBE"])
    # chłodnica oleju i termostat silnika
    for key, fn, nm, pn, mat, fun in (
            ("oil_cooler", P.oil_cooler, "Chłodnica oleju (płaszczowo-rurowa)", "PBC101260", "aluminium", "Oddaje ciepło oleju do cieczy chłodzącej."),
            ("cooler_cap_rh", P.cooler_cap_rh, "Pokrywa chłodnicy oleju prawa z rurą wewnętrzną", "PBQ100000", "aluminium", "Zamyka chłodnicę; kanał cieczy."),
            ("cooler_cap_lh", P.cooler_cap_lh, "Pokrywa chłodnicy oleju lewa = obudowa termostatu", "PBQ100010", "aluminium", "Zamyka chłodnicę; gniazdo termostatu silnika."),
            ("engine_thermostat", P.engine_thermostat, "Termostat układu chłodzenia", "PBM100040", "steel", "Otwiera obieg przez chłodnicę po osiągnięciu temperatury pracy.")):
        part(key, fn, name_pl=nm, name_en=key.replace("_", " ").capitalize(), part_no=pn, material=mat,
             reason="Numer (B); budowa i wymiary – D (obieg cieczy – założenie do weryfikacji).", function_pl=fun)
    inst("LUB.COOLER", "oil_cooler", "U-OILCOOLER")
    inst("LUB.COOLER.CAP_RH", "cooler_cap_rh", "U-OILCOOLER", mates=["LUB.COOLER"])
    inst("LUB.COOLER.CAP_LH", "cooler_cap_lh", "U-OILCOOLER", mates=["LUB.COOLER"])
    inst("LUB.ENGTHERMOSTAT", "engine_thermostat", "U-OILCOOLER", mates=["LUB.COOLER.CAP_LH"])
    part("oring_lue100110", lambda: L.tube("Z", 68.4, 64.6, 1.4, (0, 0, 0)), name_pl="Pierścień uszczelniający pokrywy chłodnicy (zaciśnięty)",
         name_en="O-ring, oil cooler end cap", part_no="LUE100110", material="rubber", reason="Numer i ilość 2 (B); przekrój po zaciśnięciu – D.",
         function_pl="Uszczelnia pokrywę chłodnicy oleju.")
    for nm, xf, sgn in (("RH", P.CO_X[0], -1.0), ("LH", P.CO_X[1], 1.0)):
        lo = xf if sgn > 0 else xf - 1.4
        inst(f"LUB.COOLER.ORING_{nm}", "oring_lue100110", "U-OILCOOLER", frame((lo, P.CO_Y, P.CO_Z), (1, 0, 0)),
             mates=["LUB.COOLER", f"LUB.COOLER.CAP_{nm}"])
    for i, (pn, p, d) in enumerate(P.cooler_cap_screw_frames(), 1):
        key = fastener(pn, "pokrywy chłodnicy oleju")
        inst(f"LUB.COOLER.CAPSCREW{i}", key, "U-OILCOOLER", head_frame(p, d), mates=["LUB.COOLER", "LUB.COOLER.CAP_RH", "LUB.COOLER.CAP_LH"],
             bom_use="oil cooler end cap")          # 4378449 jest w katalogu dwa razy: pokrywa pompy cieczy (5), pokrywy chłodnicy (6)
    for i, (pn, (x, y, z)) in enumerate(P.cooler_screw_frames(), 1):
        key = fastener(pn, "chłodnica oleju do bloku" if pn != "FS108256" else "miska olejowa do bloku; chłodnica oleju (dolna)")
        inst(f"LUB.COOLER.SCREW{i}", key, "U-OILCOOLER-SCREWS", head_frame((x, y, z), (0, 1, 0)), mates=["ENG.BLOCK", "LUB.COOLER"],
             **({"bom_use": "oil cooler securing"} if pn == "FS108256" else {}))
    for nm, pts, pn, fun in (("a", P.CO_PIPE_A, "ERR7141L", "Doprowadza olej z pompy do chłodnicy."),
                             ("b", P.CO_PIPE_B, "ERR7140L", "Odprowadza olej z chłodnicy do bloku.")):
        part(f"cooler_pipe_{nm}", (lambda pts=pts: P.cooler_pipe(pts)), name_pl=f"Rura olejowa chłodnicy ({'silnik → chłodnica' if nm == 'a' else 'chłodnica → silnik'})",
             name_en=f"Oil cooler pipe {nm.upper()}", part_no=pn, material="steel", reason="Numer (B); ⌀10×1, trasa – D.", function_pl=fun)
        inst(f"LUB.COOLERPIPE.{nm.upper()}", f"cooler_pipe_{nm}", "U-COOLERPIPES", mates=["LUB.COOLER", "ENG.BLOCK", "LUB.PUMP.HOUSING"])
    part("oring_esr1594l", lambda: L.tube("Z", 10.15, 8.6, 1.4, (0, 0, -0.7)), name_pl="Pierścień uszczelniający końcówki rury olejowej",
         name_en="O-ring, oil cooler pipe union", part_no="ESR1594L", material="rubber", reason="Numer i ilość 4 (B); przekrój – D.",
         function_pl="Uszczelnia wtykową końcówkę rury olejowej w gnieździe.")
    k = 0
    for pts in (P.CO_PIPE_A, P.CO_PIPE_B):
        for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            d = np.array(b, float) - np.array(a, float)
            d /= np.linalg.norm(d)
            c = np.array(a, float) + 5.0 * d
            k += 1
            inst(f"LUB.COOLERPIPE.ORING{k}", "oring_esr1594l", "U-COOLERPIPES", frame(tuple(c), tuple(d)),
                 mates=["LUB.COOLERPIPE.A", "LUB.COOLERPIPE.B", "LUB.COOLER", "ENG.BLOCK", "LUB.PUMP.HOUSING"])
    # dysze chłodzenia tłoków
    part("cooling_jet", C.cooling_jet, name_pl="Dysza chłodzenia tłoka", name_en="Piston cooling jet", part_no="ERR5197", material="steel",
         reason="Numer i ilość 4 (B); położenie poza obwiednią ruchu korbowodu, kąt 25° – D.", function_pl="Natryskuje olej na denko tłoka od spodu (chłodzenie).")
    jb = "screw_lfh100170l"
    part(jb, lambda: F.banjo_bolt(8.0, 18.0, eye=4.5), probe=(3.2, -18.0, 0.0),
         name_pl="Śruba drążona dyszy chłodzenia M8", name_en="Cooling jet banjo bolt", part_no="LFH100170L",
         material="steel_dark", reason="Numer i ilość 4 (B); M8×18 – D.", function_pl="Mocuje dyszę i doprowadza do niej olej z kanału.")
    for c, (x, y, z) in enumerate(C.JET_POS, 1):
        inst(f"LUB.JET.{c}", "cooling_jet", f"U-JET-{c}", Tm(x, y, z))
        inst(f"LUB.JET.{c}.BOLT", jb, f"U-JET-{c}", frame((x, y + 9.0, z), (0, 1, 0)), mates=["ENG.BLOCK", f"LUB.JET.{c}"])



# ----------------------------------------------------------------------------------------------
# Układ chłodzenia (części silnika)
# ----------------------------------------------------------------------------------------------
def _cool():
    part("outlet_elbow", W.outlet_elbow, name_pl="Króciec wylotu cieczy (kolano) z głowicy", name_en="Engine outlet elbow",
         part_no="PEQ100710L", material="aluminium",
         reason="Numer i skład zespołu (B: katalog – kolano z uszczelką i śrubami); położenie na przedniej ścianie głowicy przy końcu od "
                "rozrządu i króciec skierowany ku skrzyni biegów – rysunki JLR LB0011, LB0038A i LL0066 (C); kształt wg zdjęcia sprzedawcy "
                "(C), wymiary D; gwinty nadlewów M10×1 – ZAŁOŻENIE.",
         function_pl="Odprowadza ciecz chłodzącą z płaszcza głowicy do przewodu górnego chłodnicy; nadlewy – czujniki/odpowietrzenie.")
    inst("COOL.OUTLET", "outlet_elbow", "U-WOUTLET", mates=["ENG.HEAD"])
    part("outlet_seal", W.outlet_seal, name_pl="Uszczelka króćca wylotu cieczy", name_en="Seal, outlet elbow to head",
         part_no="PES100130L", material="rubber",
         reason="Numer (B); profil 2,4 × 1,6 w rowku kołnierza (po zaciśnięciu) – D.",
         function_pl="Uszczelnia połączenie króćca z głowicą.")
    inst("COOL.OUTLET.SEAL", "outlet_seal", "U-WOUTLET", mates=["COOL.OUTLET", "ENG.HEAD"])
    ws = fastener("FS108207L", "króciec wylotu cieczy do głowicy")
    for i, (p, d) in enumerate(W.outlet_screw_frames(), 1):
        inst(f"COOL.OUTLET.SCREW{i}", ws, "U-WOUTLET-SCREWS", head_frame(p, d), mates=["ENG.HEAD", "COOL.OUTLET"])
    _wpump()


def _wpump():
    """Zespół pompy cieczy: skład i numery – katalog (B); położenie, wymiary, przepływ – ZAŁOŻENIE (D)."""
    pos = ("Położenie na bloku (przód, strona −Y – przeciwna kolektorom, oś równoległa do wału) – ZAŁOŻENIE (D) z wolnej przestrzeni w modelu "
           "i fragmentów wpisów na forum widocznych w wynikach wyszukiwania (strony niedostępne): „water pump hidden behind the "
           "power steering pump” – C.")
    part("wp_housing", W.wp_housing, name_pl="Obudowa ze wspornikiem pompy cieczy (wersja z klimatyzacją)",
         name_en="Housing & bracket, water pump (with A/C)", part_no="ERR6249", material="aluminium",
         reason="Numer, wariant z klimatyzacją i 2 kołki ERR3286 w zestawie (B: katalog). Kształt korpusu, komory, przylgi pompy "
                "wspomagania (5 gwintów M8 – interpretacja fragmentu wpisu na forum „5 bolts”, C/D) i płyty z 3 otworami M8 – D; część "
                "wspornikowa pod osprzęt – kształt nieznany, niezamodelowana. " + pos,
         function_pl="Mieści wkład pompy cieczy i kieruje ciecz z komory do płaszcza wodnego bloku; z przodu ustala i podtrzymuje "
                     "pompę wspomagania (interpretacja fragmentu wpisu na forum: jej wałek napędza pompę cieczy przez sprzęgło noska – C/D).")
    inst("COOL.WPUMP.HOUSING", "wp_housing", "U-WPHOUSING", mates=["ENG.BLOCK"])
    dowel_part("dowel_err3286", "ERR3286", W.WP_DOWEL[0], W.WP_DOWEL[1],
               use="Pompa wspomagania – obudowa pompy cieczy (w komplecie z obudową ERR6249, B).")
    for i, (p, d) in enumerate(W.wp_dowel_frames(), 1):
        inst(f"COOL.WPUMP.DOWEL{i}", "dowel_err3286", "U-WPHOUSING", frame(p, d), mates=["COOL.WPUMP.HOUSING"])
    part("wp_dring_port", W.wp_dring_port, name_pl="Pierścień D przelotu obudowa pompy – blok (komplet PFQ10001L, 3/3)",
         name_en="D-ring, water pump housing to block (PFQ10001L set)", part_no="PFQ10001L", material="rubber",
         reason="Numer kompletu (B); liczba pierścieni w komplecie (3) i miejsca – interpretacja (D); przekrój po zaciśnięciu – D.",
         function_pl="Uszczelnia przelot cieczy z obudowy pompy do płaszcza wodnego bloku.")
    inst("COOL.WPUMP.DRING_PORT", "wp_dring_port", "U-WPHOUSING", mates=["COOL.WPUMP.HOUSING", "ENG.BLOCK"])
    hb = fastener(None, "obudowa pompy cieczy do bloku", d=8, length=20, key="screw_wpump_m8x20")
    for i, (p, d) in enumerate(W.wp_housing_bolt_frames(), 1):
        inst(f"COOL.WPUMP.BOLT{i}", hb, "U-WPHOUSING-BOLTS", head_frame(p, d), mates=["ENG.BLOCK", "COOL.WPUMP.HOUSING"])
    part("wp_pump", W.wp_pump, name_pl="Pompa cieczy (wkład z wirnikiem)", name_en="Water pump", part_no="PEB102420L",
         material="aluminium",
         reason="Numer (B). Kształt wg zdjęcia w katalogu (C): korpus misowy, kołnierz wielokątny z uszami, wirnik otwarty z 7 "
                "łopatkami; ⌀ wirnika 66 mm – C (opisy zamienników w wynikach wyszukiwania, strony sklepu nieodczytane; inne opisy "
                "podają 85,5 mm – rozbieżność nierozstrzygnięta); "
                "pozostałe wymiary, okna przepływu i nosek ze sprzęgłem – D. " + pos,
         function_pl="Wymusza obieg cieczy chłodzącej: wirnik zasysa ciecz osiowo z króćca pokrywy i tłoczy ją przez okna kołnierza "
                     "do komory obudowy i płaszcza wodnego bloku. Napęd – przez nosek od wałka pompy wspomagania (interpretacja, C/D).")
    inst("COOL.WPUMP.PUMP", "wp_pump", "U-WPUMP", mates=["COOL.WPUMP.HOUSING"])
    part("wp_nose_oring", W.wp_nose_oring, name_pl="Pierścień O noska pompy cieczy (zaciśnięty)", name_en="O-ring, water pump nose",
         part_no="ERR6711", material="rubber",
         reason="Numer i opis „'O' ring, water pump nose” (B); wymiary po zaciśnięciu – D.",
         function_pl="Uszczelnia nosek pompy w przejściu przez ściankę czołową obudowy (oddziela ciecz od strony pompy wspomagania).")
    inst("COOL.WPUMP.ORING", "wp_nose_oring", "U-WPUMP", mates=["COOL.WPUMP.PUMP", "COOL.WPUMP.HOUSING"])
    part("wp_dring_housing", W.wp_dring_housing, name_pl="Pierścień D obudowa – kołnierz pompy (komplet PFQ10001L, 1/3)",
         name_en="D-ring, water pump to housing (PFQ10001L set)", part_no="PFQ10001L", material="rubber",
         reason="Numer kompletu (B); miejsce (rowek czołowy obudowy) – interpretacja (D); przekrój po zaciśnięciu – D.",
         function_pl="Uszczelnia styk kołnierza pompy z obudową.")
    inst("COOL.WPUMP.DRING_HOUSING", "wp_dring_housing", "U-WPUMP", mates=["COOL.WPUMP.HOUSING", "COOL.WPUMP.PUMP"])
    part("wp_cover", W.wp_cover, name_pl="Pokrywa tylna pompy cieczy z króćcem wlotu", name_en="Cover, rear, water pump",
         part_no="PEN100440L", material="aluminium",
         reason="Numer i 5 śrub 4378449 (B). Kształt wg zdjęcia w katalogu (C): kołnierz z 5 uszami, kopułka z 4 żebrami, "
                "osiowy króciec; wymiary – D; boczny nadlew ze zdjęcia (funkcja nieznana) – niezamodelowany. " + pos,
         function_pl="Zamyka komorę wirnika od tyłu i doprowadza ciecz do oka wirnika (króciec wlotu – przewód od termostatu/"
                     "chłodnicy; przebieg przewodów – niezamodelowany).")
    inst("COOL.WPUMP.COVER", "wp_cover", "U-WPCOVER", mates=["COOL.WPUMP.PUMP"])
    part("wp_dring_cover", W.wp_dring_cover, name_pl="Pierścień D pokrywa – kołnierz pompy (komplet PFQ10001L, 2/3)",
         name_en="D-ring, water pump cover (PFQ10001L set)", part_no="PFQ10001L", material="rubber",
         reason="Numer kompletu (B); miejsce (rowek czołowy pokrywy) – interpretacja (D); przekrój po zaciśnięciu – D.",
         function_pl="Uszczelnia styk pokrywy z kołnierzem pompy.")
    inst("COOL.WPUMP.DRING_COVER", "wp_dring_cover", "U-WPCOVER", mates=["COOL.WPUMP.COVER", "COOL.WPUMP.PUMP"])
    cs = fastener("4378449", "pokrywa pompy cieczy (przez kołnierz pompy do obudowy – interpretacja D)")
    for i, (p, d) in enumerate(W.wp_cover_screw_frames(), 1):
        inst(f"COOL.WPUMP.SCREW{i}", cs, "U-WPCOVER-SCREWS", head_frame(p, d),
             mates=["COOL.WPUMP.COVER", "COOL.WPUMP.PUMP", "COOL.WPUMP.HOUSING"], bom_use="cover to water pump")


# ----------------------------------------------------------------------------------------------
# Dolot powietrza i odpowietrzenie skrzyni korbowej
# ----------------------------------------------------------------------------------------------
def _intake():
    part("manifold_gasket", N.manifold_gasket, name_pl="Uszczelka kolektorów (wspólna: dolot i wydech)", name_en="Manifold gasket", part_no="LKJ100790",
         material="composite", reason="Numer (B); 8 okien w rzędzie W-D-D-W-W-D-D-W i 12 otworów – zdjęcie sprzedawcy i rysunek JLR LB0108 (C); wymiary – D.",
         function_pl="Uszczelnia kolektor dolotowy i wydechowy na jednej ścianie głowicy.")
    inst("AIR.MANIFOLDGASKET", "manifold_gasket", "U-MANIFOLDGASKET")
    part("inlet_manifold", N.inlet_manifold, name_pl="Kolektor dolotowy z komorą", name_en="Inlet manifold", part_no="LKB106700L", material="aluminium",
         reason="Numer (B); kształt wg zdjęcia sprzedawcy: komora z 8 żebrami, dwie grupy kanałów, czerpnia pośrodku, 2 słupki osłony silnika, "
                "korek na końcu (C); wymiary odczytane ze zdjęcia ±15 mm – D.",
         function_pl="Rozprowadza powietrze doładowane z kanału dolotowego do 4 kanałów w głowicy; słupki podpierają osłonę silnika.")
    inst("AIR.INMANIFOLD", "inlet_manifold", "U-INMANIFOLD")
    scr, studs = N.manifold_fix_frames()
    ms = fastener("FT108301ML", "kolektor dolotowy do głowicy")
    for i, (o, d) in enumerate(scr, 1):
        inst(f"AIR.INMANIFOLD.SCREW{i}", ms, "U-INMANIFOLD-FIX", head_frame(o, d), mates=["ENG.HEAD", "AIR.INMANIFOLD"], bom_use="screw, manifold to head")
    part("stud_te108101l", lambda: F.stud(8.0, 50.0, N.STUD_SET), probe=(3.2, -N.STUD_SET, 50.0 - N.STUD_SET),
         name_pl="Szpilka M8×50 kolektora (TE108101L)", name_en="Manifold stud M8x50", part_no="TE108101L", material="steel",
         reason="Numer i ilość (B: 2 dla dolotu, 4 dla wydechu); M8×50 z dekodera numeru (założenie „długość × 5”) – D.",
         function_pl="Wkręcona w głowicę; ustala i dociska kolektor przez nakrętkę FN108046.")
    part("nut_fn108046", lambda: F.flange_nut(8.0), name_pl="Nakrętka M8 z kołnierzem (FN108046)", name_en="Flange nut M8", part_no="FN108046",
         material="steel_dark", reason="Numer i ilość (B); M8 z dekodera, kształt wg DIN 6923 – D.", function_pl="Dociska kolektor na szpilce.")
    for i, (x, z) in enumerate(studs, 1):
        inst(f"AIR.INMANIFOLD.STUD{i}", "stud_te108101l", "U-MANIFOLDSTUDS", frame((x, N.MF_Y0, z), (0, 1, 0)), mates=["ENG.HEAD"],
             bom_use="stud, manifold to head")
        inst(f"AIR.INMANIFOLD.NUT{i}", "nut_fn108046", "U-INMANIFOLD-FIX", frame((x, N.MI_SEAT_Y, z), (0, 1, 0)),
             mates=[f"AIR.INMANIFOLD.STUD{i}", "AIR.INMANIFOLD"], bom_use="nut, manifold to head")
    note = "Numeru brak w wykazie części silnika z katalogu Rimmer – numer z kart katalogu JLR Classic i ofert sprzedawców."
    part("duct_gasket", N.duct_gasket, name_pl="Uszczelka kanału dolotowego i EGR", name_en="Gasket, inlet duct", part_no="WAL100120", material="composite",
         system="AIRX", bom_note=note, reason="Numer – sprzedawcy (C); proporcje ze zdjęcia (C), skala z założonej średnicy otworów śrub 9,0 mm – D.",
         function_pl="Uszczelnia kanał dolotowy na kolektorze (otwór powietrza i otwór spalin EGR).")
    inst("AIR.DUCTGASKET", "duct_gasket", "U-DUCT")
    part("intake_duct", N.intake_duct, name_pl="Kanał dolotowy (nad pokrywą wałka)", name_en="Inlet duct", part_no="LKB106420L", material="aluminium",
         system="AIRX", bom_note=note,
         reason="Numer – sprzedawcy i karta JLR (C); kształt wg zdjęcia sprzedawcy: prostokątny kołnierz, odnoga spalin EGR, okrągły króciec, ucho wkrętu "
                "osłony (C); położenie pod środkowym pasem osłony – zdjęcie właściciela (C); wymiary – D.",
         function_pl="Prowadzi powietrze z przodu silnika, pod osłoną, do kolektora dolotowego z tyłu; tu dołączane są spaliny EGR.")
    inst("AIR.DUCT", "intake_duct", "U-DUCT")
    dsf = fastener("FS108305L", "kanał dolotowy do kolektora", status_note="Numer: karta katalogu JLR Classic (C).",
                    bom_note="Numer z karty katalogu JLR Classic 60337 (EGR i kanał dolotowy); brak w wykazie części z katalogu Rimmer.")
    for i, (o, d) in enumerate(N.duct_screw_frames(), 1):
        inst(f"AIR.DUCT.SCREW{i}", dsf, "U-DUCT-SCREWS", head_frame(o, d), mates=["AIR.INMANIFOLD", "AIR.DUCT"])
    part("intake_hose", N.intake_hose, name_pl="Przewód dolotowy (od chłodnicy powietrza)", name_en="Hose, intercooler to inlet duct", part_no="PNH101720",
         material="rubber",
         reason="Numer (B; dla nadwozi od XA640926, wcześniej PNH101470); przebieg z przodu silnika ku skrzyni biegów – zdjęcie właściciela (C), wymiary D. "
                "Na zdjęciu przewód jest dzielony i ma dodatkowe opaski – katalog podaje jeden przewód; oryginalność niepotwierdzona.",
         function_pl="Doprowadza schłodzone powietrze doładowane do kanału dolotowego.")
    inst("AIR.HOSE", "intake_hose", "U-INTAKEHOSE", mates=["AIR.DUCT"])
    part("intake_hose_clip", lambda: N.hose_clip(N.HOSE_OD), name_pl="Opaska ślimakowa przewodu dolotowego", name_en="Hose clip", material="steel", system="AIRX",
         bom_note="Numer nieustalony – w wykazie części silnika brak opaski przypisanej do tego przewodu.", reason="Kształt i wymiary – D.",
         function_pl="Zaciska przewód na króćcu kanału dolotowego.")
    inst("AIR.HOSE.CLIP", "intake_hose_clip", "U-INTAKEHOSE", frame_up(*N.hose_clip_frame()), mates=["AIR.HOSE"])
    part("breather_hose", N.breather_hose, name_pl="Przewód odpowietrzenia pokrywy wałka", name_en="Breather hose", part_no="ERR6161", material="rubber",
         reason="Numer (B); początek na króćcu pokrywy wałka (LB0008a – C); dalszy przebieg D.",
         function_pl="Odprowadza gazy ze skrzyni korbowej do zaworu podciśnienia i dalej do dolotu.")
    inst("AIR.BREATHER", "breather_hose", "U-BREATHER", mates=["ENG.CAMCOVER", "AIR.VALVE"])
    part("breather_clip", N.breather_clip, name_pl="Opaska przewodu odpowietrzenia", name_en="Breather hose clip", part_no="PYC101400", material="steel",
         reason="Numer i ilość 2 (B); kształt – D.", function_pl="Zaciska przewód na króćcu.")
    for i, f in enumerate(N.breather_clip_frames(), 1):
        inst(f"AIR.BREATHER.CLIP{i}", "breather_clip", "U-BREATHER", frame_up(*f), mates=["AIR.BREATHER"])
    part("depression_valve", N.depression_valve, name_pl="Zawór regulacji podciśnienia w skrzyni korbowej", name_en="Depression control valve",
         part_no="LLN100140L", material="plastic", reason="Numer (B); okrągła puszka z bocznym i dolnym króćcem – zdjęcie sprzedawcy (C); położenie wg zdjęcia "
                                                          "właściciela ±30 mm; wymiary – D.",
         function_pl="Ogranicza podciśnienie w skrzyni korbowej przy odsysaniu gazów do dolotu.")
    inst("AIR.VALVE", "depression_valve", "U-BREATHER")


# ----------------------------------------------------------------------------------------------
# Wydech: kolektor ERR6154 na wspólnej uszczelce kolektorów
# ----------------------------------------------------------------------------------------------
def _exhaust():
    part("exhaust_manifold", X.exhaust_manifold, name_pl="Kolektor wydechowy", name_en="Exhaust manifold", part_no="ERR6154", material="cast_iron_exhaust",
         reason="Numer (B); układ odczytany z rysunku JLR EABYHC1A przez nałożenie rzutu modelu na rysunek: 3 kołnierze (1/2/1), rura zbiorcza z tyłu, "
                "kołnierz turbosprężarki przy skrzyni biegów z przylgą do góry, króciec EGR, 2 listwy z otworami i 2 półki o nieustalonym przeznaczeniu (C); "
                "wymiary ±3 mm w płaszczyźnie kołnierzy, ±10 mm w głębokości, grubość ścianek założona – D.",
         function_pl="Zbiera spaliny z 4 cylindrów i prowadzi je do turbosprężarki; króciec pośrodku oddaje część spalin do układu EGR.",
         material_source="ZAŁOŻENIE: żeliwo (kształt odlewu na rysunku)")
    inst("AIR.EXMANIFOLD", "exhaust_manifold", "U-EXMANIFOLD")
    part("manifold_spacer", X.manifold_spacer, name_pl="Tulejka pod nakrętkę szpilki kolektorów", name_en="Spacer, manifold nut and stud", part_no="LKS100150L",
         material="steel", reason="Numer i ilość 4 (B); opis katalogu JLR „Spacer-exhaust manifold stud nut” (C); ⌀18 × 10 mm dobrane do długości szpilki M8×50 – D.",
         function_pl="Przenosi docisk nakrętki jednocześnie na ucho kolektora dolotowego i kołnierz kolektora wydechowego.")
    studs, screws = X.manifold_fix_frames()
    ys, h = X.XM_Y0 + X.XM_T, X.SPACER[2]
    for i, (x, z) in enumerate(studs, 1):
        inst(f"AIR.EXMANIFOLD.STUD{i}", "stud_te108101l", "U-MANIFOLDSTUDS", frame((x, N.MF_Y0, z), (0, 1, 0)), mates=["ENG.HEAD"],
             bom_use="stud, manifold to cylinder head")
        inst(f"AIR.EXMANIFOLD.SPACER{i}", "manifold_spacer", "U-EXMANIFOLD-FIX", frame((x, ys, z), (0, 1, 0)),
             mates=[f"AIR.EXMANIFOLD.STUD{i}", "AIR.EXMANIFOLD", "AIR.INMANIFOLD"])
        inst(f"AIR.EXMANIFOLD.NUT{i}", "nut_fn108046", "U-EXMANIFOLD-FIX", frame((x, ys + h, z), (0, 1, 0)),
             mates=[f"AIR.EXMANIFOLD.STUD{i}", f"AIR.EXMANIFOLD.SPACER{i}"], bom_use="nut, manifold to cylinder head")
    es = fastener("FT108301ML", "kolektor wydechowy (uszy skrajnych kołnierzy) do głowicy")
    for i, (x, z) in enumerate(screws, 1):
        inst(f"AIR.EXMANIFOLD.SCREW{i}", es, "U-EXMANIFOLD-FIX", head_frame((x, ys, z), (0, -1, 0)), mates=["ENG.HEAD", "AIR.EXMANIFOLD"],
             bom_use="screw, manifold to cylinder head")


# ----------------------------------------------------------------------------------------------
# Jednostki demontażu (kolejność logiczna – D)
# ----------------------------------------------------------------------------------------------
def _units():
    unit("U-ENGINECOVER-SCREWS", "Wkręty osłony silnika", explode=(0, 0, 120))
    unit("U-ENGINECOVER", "Osłona silnika", ["U-ENGINECOVER-SCREWS"], explode=(0, 0, 380))
    unit("U-INTAKEHOSE", "Przewód dolotowy z opaską", ["U-ENGINECOVER"], explode=(0, -190, 60))
    unit("U-BREATHER", "Przewód odpowietrzenia z opaskami i zaworem podciśnienia", ["U-ENGINECOVER"], explode=(70, 90, 170))
    unit("U-DUCT-SCREWS", "Śruby kanału dolotowego", ["U-ENGINECOVER"], explode=(0, -60, 200))
    unit("U-DUCT", "Kanał dolotowy z uszczelką", ["U-DUCT-SCREWS", "U-INTAKEHOSE"], explode=(0, 0, 230))
    unit("U-EXMANIFOLD-FIX", "Nakrętki, tulejki i śruby kolektora wydechowego", explode=(0, 150, -30))
    unit("U-EXMANIFOLD", "Kolektor wydechowy", ["U-EXMANIFOLD-FIX"], explode=(0, 300, -110),
         note="W modelu listwy kolektora zasłaniają śruby kolektora dolotowego, dlatego wydechowy schodzi pierwszy (wniosek z geometrii – D).")
    unit("U-INMANIFOLD-FIX", "Śruby i nakrętki kolektora dolotowego", ["U-DUCT", "U-BREATHER", "U-EXMANIFOLD"], explode=(0, 110, -40))
    unit("U-INMANIFOLD", "Kolektor dolotowy", ["U-INMANIFOLD-FIX", "U-DUCT", "U-BREATHER", "U-ENGINECOVER"], explode=(0, 230, 40))
    unit("U-MANIFOLDGASKET", "Uszczelka kolektorów", ["U-INMANIFOLD", "U-EXMANIFOLD"], explode=(0, 120, 0))
    unit("U-MANIFOLDSTUDS", "Szpilki kolektorów", ["U-MANIFOLDGASKET"], explode=(0, 60, 0))
    unit("U-FILLERCAP", "Korek wlewu oleju", ["U-ENGINECOVER"], explode=(0, 0, 150))
    unit("U-CAMCOVER-BOLTS", "Śruby pokrywy wałka", ["U-ENGINECOVER", "U-DUCT", "U-BREATHER"], explode=(0, 0, 130))
    unit("U-CAMCOVER", "Pokrywa wałka z uszczelką", ["U-CAMCOVER-BOLTS", "U-FILLERCAP", "U-BREATHER", "U-DUCT"], explode=(0, 0, 100))
    unit("U-CRANKBOLT", "Śruba koła pasowego wału", explode=(-120, 0, 0))
    unit("U-DAMPER", "Koło pasowe z tłumikiem", ["U-CRANKBOLT"], explode=(-180, 0, 0))
    unit("U-TCOVER-U-SCREWS", "Śruby osłony rozrządu górnej", ["U-ENGINECOVER"], explode=(-90, 0, 20))
    unit("U-TCOVER-U", "Osłona rozrządu zewnętrzna górna", ["U-TCOVER-U-SCREWS"], explode=(-150, 0, 60))
    unit("U-TCOVER-L-SCREWS", "Śruby osłony rozrządu dolnej", ["U-DAMPER"], explode=(-90, 0, -20))
    unit("U-TCOVER-L", "Osłona rozrządu zewnętrzna dolna", ["U-TCOVER-L-SCREWS", "U-DAMPER", "U-TCOVER-U"], explode=(-150, 0, -60))
    unit("U-TENSIONER", "Napinacz paska (przód)", ["U-TCOVER-U", "U-TCOVER-L"], explode=(-110, 60, 0))
    unit("U-IDLER", "Rolka prowadząca", ["U-TCOVER-U", "U-TCOVER-L"], explode=(-110, -60, 0))
    unit("U-IDLERSTUD", "Szpilka rolki prowadzącej", ["U-IDLER"], explode=(-80, -60, 0))
    unit("U-TBELT-F", "Pasek rozrządu przedni", ["U-TCOVER-U", "U-TCOVER-L", "U-DAMPER", "U-TENSIONER"], explode=(-90, 0, 0),
         note="Przed zdjęciem paska: blokada wału i wałka w położeniu ustawczym (narzędzia serwisowe – brak danych w projekcie).")
    unit("U-CAMGEAR-DAMPER", "Tłumik koła wałka", ["U-TCOVER-U"], explode=(-80, 0, 0))
    unit("U-CAMGEAR", "Koło wałka (przód) ze śrubą", ["U-TBELT-F", "U-CAMGEAR-DAMPER"], explode=(-70, 0, 0))
    unit("U-CRANKGEAR", "Koło wału (przód)", ["U-TBELT-F", "U-DAMPER"], explode=(-70, 0, 0))
    unit("U-CRANKKEY", "Wpust koła wału", ["U-CRANKGEAR"], explode=(0, 0, 40))
    unit("U-TCOVER-IU-SCREWS", "Śruby osłony wewnętrznej górnej", ["U-CAMGEAR", "U-TENSIONER"], explode=(-60, 0, 0))
    unit("U-TCOVER-IU", "Osłona rozrządu wewnętrzna górna", ["U-TCOVER-IU-SCREWS", "U-CAMGEAR", "U-TENSIONER", "U-IDLER"], explode=(-100, 0, 40))
    unit("U-TCOVER-IL-SCREWS", "Śruby osłony wewnętrznej dolnej", ["U-CRANKGEAR", "U-TENSIONER", "U-IDLER"], explode=(-60, 0, 0))
    unit("U-TCOVER-IL", "Osłona rozrządu wewnętrzna dolna", ["U-TCOVER-IL-SCREWS", "U-CRANKGEAR", "U-TENSIONER", "U-IDLER", "U-IDLERSTUD"],
         explode=(-100, 0, -40))
    unit("U-TCOVER-R-SCREWS", "Śruby tylnej osłony zewnętrznej", explode=(60, 0, 0))
    unit("U-TCOVER-R", "Osłona tylna zewnętrzna", ["U-TCOVER-R-SCREWS"], explode=(140, 0, 0))
    unit("U-RTENSIONER", "Napinacz tylny", ["U-TCOVER-R"], explode=(100, 0, 40))
    unit("U-TBELT-R", "Pasek rozrządu tylny", ["U-TCOVER-R", "U-RTENSIONER"], explode=(120, 0, 0))
    unit("U-CAMGEAR-R", "Koło wałka (tył) ze śrubami", ["U-TBELT-R"], explode=(100, 0, 0))
    unit("U-CAMHUB-R", "Piasta tylna wałka ze śrubą", ["U-CAMGEAR-R"], explode=(80, 0, 0))
    unit("U-PUMPGEAR", "Koło pompy wtryskowej z nakrętką", ["U-TBELT-R"], explode=(100, 0, 0))
    unit("U-TCOVER-RI", "Osłona tylna wewnętrzna", ["U-CAMGEAR-R", "U-CAMHUB-R", "U-PUMPGEAR", "U-RTENSIONER"], explode=(70, 0, 0))
    unit("U-HPPIPES", "Przewody wtryskowe z nakrętkami i obejmami", ["U-ENGINECOVER"], explode=(0, E.PUMP_SIDE * 120, 120))
    unit("U-LEAKOFF", "Przewody przelewowe wtryskiwaczy", ["U-ENGINECOVER"], explode=(0, E.PUMP_SIDE * 60, 150))
    unit("U-INJPUMP-SCREWS", "Śruby mocowania pompy wtryskowej", ["U-PUMPGEAR", "U-TCOVER-RI"], explode=(-60, 0, 0))
    unit("U-INJPUMP", "Pompa wtryskowa z elektrozaworem", ["U-INJPUMP-SCREWS", "U-PUMPGEAR", "U-HPPIPES", "U-LEAKOFF", "U-TCOVER-RI"],
         explode=(0, E.PUMP_SIDE * 160, 0))
    unit("U-GLOWHARNESS", "Wiązka świec żarowych z nakrętkami", explode=(0, -120, 60))
    for i in range(1, 5):
        unit(f"U-INJECTOR-{i}", f"Wtryskiwacz {i} z dociskiem i podkładką", ["U-HPPIPES", "U-LEAKOFF"], explode=(0, -34, 160))
        unit(f"U-GLOWPLUG-{i}", f"Świeca żarowa {i}", ["U-GLOWHARNESS"], explode=(0, -92, 77))
    unit("U-CARRIER-BOLTS", "Śruby nośnika wałka", ["U-CAMCOVER"], explode=(0, 0, 120))
    unit("U-CARRIER", "Nośnik wałka rozrządu", ["U-CARRIER-BOLTS", "U-CAMGEAR", "U-CAMHUB-R", "U-CAMGEAR-R"], explode=(0, 0, 180))
    unit("U-CAMSHAFT", "Wałek rozrządu z uszczelniaczami", ["U-CARRIER", "U-CAMGEAR", "U-CAMHUB-R"], explode=(0, 0, 150))
    for c in range(1, 5):
        for kd in ("EX", "IN"):
            unit(f"U-TAPPET-{c}{kd}", f"Popychacz {c}{kd}", ["U-CAMSHAFT"], explode=(0, 0, 120))
            unit(f"U-VALVE-{c}{kd}", f"Zawór {c}{kd} ze sprężyną, talerzykiem, klinami i uszczelniaczem", [f"U-TAPPET-{c}{kd}", "U-HEAD"],
                 explode=(0, 0, 90), note="Wymaga zdjętej głowicy i ściągacza sprężyn – kolejność do weryfikacji z instrukcją.")
    for hb in range(1, 11):
        unit(f"U-HEADBOLT-{hb:02d}", f"Śruba głowicy {hb}", ["U-CARRIER", "U-HPPIPES"], explode=(0, 0, 260),
             note="Łby śrub leżą pod nośnikiem wałka (rysunek LB0011 – C), dlatego najpierw nośnik. Kolejność luzowania/dokręcania i momenty śrub głowicy: brak danych (E) – wymagana instrukcja serwisowa.")
    unit("U-LIFTBRACKET", "Ucho do podnoszenia ze śrubami", ["U-ENGINECOVER"], explode=(0, -110, 40))
    unit("U-HEAD", "Głowica cylindrów (z gniazdami, prowadnicami, zaślepkami)",
         [f"U-HEADBOLT-{k:02d}" for k in range(1, 11)] + ["U-TBELT-F", "U-TBELT-R", "U-TCOVER-IU", "U-TCOVER-RI", "U-LIFTBRACKET",
                                                           "U-GLOWHARNESS", "U-RTENSIONER", "U-WOUTLET", "U-DIPTUBE", "U-MANIFOLDSTUDS",
                                                           "U-CAMSHAFT"] +
         [f"U-INJECTOR-{i}" for i in range(1, 5)] + [f"U-GLOWPLUG-{i}" for i in range(1, 5)],
         explode=(0, 0, 330))
    unit("U-HEADGASKET", "Uszczelka pod głowicę", ["U-HEAD"], explode=(0, 0, 250))
    unit("U-RESTRICTOR", "Dławik zasilania oleju głowicy", ["U-HEADGASKET"], explode=(0, 0, 200))
    unit("U-SUMP-SCREWS", "Śruby miski olejowej", explode=(0, 0, -120))
    unit("U-DRAINPLUG", "Korek spustowy z podkładką", explode=(0, 0, -100))
    unit("U-OILTEMP", "Czujnik temperatury oleju", explode=(0, -60, 0))
    unit("U-SUMP", "Miska olejowa", ["U-SUMP-SCREWS", "U-DIPSTICK", "U-DIPTUBE", "U-OILTEMP"], explode=(0, 0, -260))
    unit("U-STRAINER", "Smok z wspornikiem i śrubami", ["U-SUMP"], explode=(0, 0, -180))
    unit("U-DIPSTICK", "Bagnet", explode=(0, 0, 160))
    unit("U-DIPTUBE", "Rurka bagnetu ze śrubą", ["U-DIPSTICK", "U-ENGINECOVER"], explode=(0, C.DIPSTICK_SIDE * 110, 60))
    unit("U-OILFILTER", "Filtr oleju", explode=(0, -120, 0))
    unit("U-FILTERADAPTOR", "Króciec filtra", ["U-OILFILTER"], explode=(0, -90, 0))
    unit("U-RELIEFVALVE", "Zawór redukcyjny ciśnienia oleju", explode=(0, -70, 0))
    unit("U-OILTHERMOSTAT", "Termostat oleju z korkiem", explode=(0, -70, 0))
    unit("U-OILPRESSSWITCH", "Włącznik ciśnienia oleju", explode=(0, -70, 0))
    unit("U-COOLERPIPES", "Rury olejowe chłodnicy", explode=(0, -100, -40))
    unit("U-WOUTLET-SCREWS", "Śruby króćca wylotu cieczy", explode=(0, -70, 0))
    unit("U-WOUTLET", "Króciec wylotu cieczy z uszczelką", ["U-WOUTLET-SCREWS"], explode=(0, -150, 0))
    unit("U-WPCOVER-SCREWS", "Śruby pokrywy pompy cieczy", explode=(70, 0, 0))
    unit("U-WPCOVER", "Pokrywa tylna pompy cieczy z pierścieniem D", ["U-WPCOVER-SCREWS"], explode=(130, 0, 0))
    unit("U-WPUMP", "Pompa cieczy (wkład) z pierścieniami", ["U-WPCOVER"], explode=(200, 0, 0),
         note="Kolejność logiczna (geometria modelu, D); w pojeździe dostęp ogranicza pompa wspomagania i alternator (fragment wpisu na forum, C) – "
              "do weryfikacji z instrukcją serwisową; momenty dokręcania: brak danych (E).")
    unit("U-WPHOUSING-BOLTS", "Śruby obudowy pompy cieczy", explode=(0, -70, 0))
    unit("U-WPHOUSING", "Obudowa pompy cieczy z kołkami i pierścieniem przelotu", ["U-WPHOUSING-BOLTS", "U-WPUMP"],
         explode=(0, -170, 0))
    unit("U-OILCOOLER-SCREWS", "Śruby chłodnicy oleju", explode=(0, -50, 0))
    unit("U-OILCOOLER", "Chłodnica oleju z pokrywami i termostatem", ["U-OILCOOLER-SCREWS", "U-COOLERPIPES"], explode=(0, -160, 0))
    unit("U-OILPUMP-BOLTS", "Śruby pompy oleju", ["U-TCOVER-IL"], explode=(-60, 0, 0))
    unit("U-OILPUMP", "Pompa oleju (obudowa, wirniki, uszczelniacz, uszczelka)",
         ["U-OILPUMP-BOLTS", "U-SUMP", "U-STRAINER", "U-CRANKGEAR", "U-TCOVER-IL", "U-TCOVER-L", "U-COOLERPIPES"], explode=(-150, 0, 0))
    for c in range(1, 5):
        unit(f"U-JET-{c}", f"Dysza chłodzenia tłoka {c} ze śrubą", ["U-SUMP", "U-STRAINER"], explode=(0, -50, -60))
        unit(f"U-RODCAP-{c}", f"Pokrywa korbowodu {c} z nakrętkami i panewką", ["U-SUMP", "U-STRAINER"], explode=(0, 0, -140))
        unit(f"U-PISTON-{c}", f"Tłok z korbowodem {c}", [f"U-RODCAP-{c}", "U-HEAD", "U-HEADGASKET", f"U-JET-{c}"], explode=(0, 0, 420),
             note="Tłok wyjmowany górą po zdjęciu głowicy i pokrywy korbowodu – kolejność logiczna, do weryfikacji z instrukcją.")
    unit("U-MAINCAP-BOLTS", "Śruby pokryw łożysk głównych", ["U-SUMP", "U-STRAINER"], explode=(0, 0, -150))
    unit("U-MAINCAPS", "Pokrywy łożysk głównych z panewkami dolnymi i kołkami", ["U-MAINCAP-BOLTS", "U-STRAINER", "U-OILPUMP"] +
         [f"U-RODCAP-{c}" for c in range(1, 5)], explode=(0, 0, -220))
    unit("U-FLYWHEEL-BOLTS", "Śruby koła zamachowego", explode=(70, 0, 0))
    unit("U-FLYWHEEL", "Koło zamachowe z wieńcem", ["U-FLYWHEEL-BOLTS"], explode=(160, 0, 0))
    unit("U-BACKPLATE-SCREWS", "Wkręty płyty tylnej", ["U-FLYWHEEL"], explode=(60, 0, 0))
    unit("U-BACKPLATE", "Płyta tylna", ["U-BACKPLATE-SCREWS", "U-FLYWHEEL"], explode=(120, 0, 0))
    unit("U-REARSEAL", "Obudowa tylnego uszczelniacza ze śrubami", ["U-FLYWHEEL"], explode=(100, 0, 0))
    unit("U-REARPLUGS", "Zaślepki tylne bloku (rdzeń, kanał olejowy)", ["U-BACKPLATE"], explode=(80, 0, 0))
    unit("U-COREPLUGS-RH", "Zaślepki rdzeni – strona prawa", explode=(0, 80, 0))
    unit("U-COREPLUGS-LH", "Zaślepki rdzeni – strona lewa", ["U-OILCOOLER", "U-WPHOUSING"], explode=(0, -80, 0))
    unit("U-CRANK", "Wał korbowy", ["U-MAINCAPS", "U-FLYWHEEL", "U-CRANKGEAR", "U-CRANKKEY", "U-DAMPER", "U-OILPUMP", "U-REARSEAL"] +
         [f"U-PISTON-{c}" for c in range(1, 5)], explode=(0, 0, -320))
    unit("U-MAINSHELL-U", "Panewki główne górne", ["U-CRANK"], explode=(0, 0, -200))
    unit("U-BLOCK", "Blok cylindrów (z kołkami ustalającymi i kulkami zaślepiającymi)", explode=(0, 0, 0))


_BUILT = False


def build():
    """Wypełnia PARTS, INSTS, UNITS (idempotentnie)."""
    global _BUILT
    if _BUILT:
        return PARTS, INSTS, UNITS
    _core()
    _recip()
    _head()
    _timing()
    _fuel()
    _lube()
    _cool()
    _intake()
    _exhaust()
    _units()
    _finish_fastener_functions()
    ids = set()
    for i in INSTS:
        if i["id"] in ids:
            raise ValueError(f"powtórzony identyfikator instancji {i['id']}")
        ids.add(i["id"])
    for u in UNITS.values():
        for r in u["requires_removed"]:
            if r not in UNITS:
                raise ValueError(f"{u['id']}: nieznana jednostka wymagana {r}")
    used = {i["unit"] for i in INSTS}
    if set(UNITS) - used:
        raise ValueError(f"jednostki bez instancji: {sorted(set(UNITS) - used)}")
    for i in INSTS:
        if i["parent"] and i["parent"] not in ids:
            raise ValueError(f"{i['id']}: nieznany rodzic {i['parent']}")
        if i["unit"] not in UNITS:
            raise ValueError(f"{i['id']}: brak jednostki {i['unit']}")
        for m in i["mates"]:
            if m not in ids:
                raise ValueError(f"{i['id']}: nieznany partner złącza {m}")
    _BUILT = True
    return PARTS, INSTS, UNITS


def world_matrices(theta=0.0):
    """Macierze globalne instancji w położeniu wału θ (stopnie) – ta sama kinematyka co przeglądarka (bez skalowania sprężyn)."""
    build()
    by_id = {i["id"]: i for i in INSTS}
    out = {}
    th = theta

    def local(i):
        M = i["M"].copy()
        role = i["role"]
        if role == "crank":
            M = Rm("x", th) @ M
        elif role == "cam":
            M = Tm(*M[:3, 3]) @ Rm("x", th / 2.0) @ Tm(*(-M[:3, 3])) @ M
        elif role == "spin":
            p = M[:3, 3].copy()
            M = Tm(*p) @ Rm("x", th * i["extra"]["spin_ratio"]) @ Tm(*(-p)) @ M
        elif role == "piston":
            M = M.copy()
            M[2, 3] = piston_z(i["cyl"], th)
        elif role == "conrod":
            y, z, rx = rod_pose(i["cyl"], th)
            M = Tm(M[0, 3], y, z) @ Rm("x", rx)
        elif role in ("valve", "tappet"):
            M = Tm(0, 0, -valve_lift(i["extra"]["valve_kind"], i["cyl"], th)) @ M
        return M

    def glob(iid):
        if iid in out:
            return out[iid]
        i = by_id[iid]
        M = local(i)
        if i["parent"]:
            M = glob(i["parent"]) @ M
        out[iid] = M
        return M

    for i in INSTS:
        glob(i["id"])
    return out


def valve_lift(kind, cyl, theta):
    peak = v("inlet_peak_deg") if kind == "inlet" else v("exhaust_peak_deg")
    tdc = 180.0 * v("firing_order").index(cyl)
    d = ((theta - (tdc + peak)) % 720 + 720) % 720
    if d > 360:
        d -= 720
    rb, rn, h = v("cam_base_r"), v("cam_nose_r"), v("valve_lift")
    return max(0.0, (rb + h - rn) * math.cos(math.radians(d / 2.0)) - (rb - rn))


# ----------------------------------------------------------------------------------------------
# Bryły typów części: budowa, pamięć podręczna BREP, skrót źródeł
# ----------------------------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_NOT_GEOMETRY = {"build_engine.py", "check_interference.py", "mesh_check.py"}


def source_files():
    files = sorted(p for p in HERE.glob("*.py") if p.name not in _NOT_GEOMETRY)
    return files + [HERE / "params_l_series.json", ROOT / "DATABASE/data/specs.json"]


def source_hash():
    """SHA-256 plików, od których zależy geometria i położenie części (moduły CAD, parametry, specyfikacja)."""
    h = hashlib.sha256()
    for f in source_files():
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def get_shape(key, cache_dir=None, reuse=False, rebuild=(), src_hash=None):
    """Bryła typu części. cache_dir – katalog BREP; plik ważny, gdy zapisano go przy tym samym skrócie źródeł
    (reuse=True – przyjmij każdy istniejący plik oprócz kluczy z 'rebuild'; tylko do szybkich iteracji)."""
    build()
    if cache_dir is None:
        return PARTS[key]["fn"]()
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    f, hf = cache_dir / f"{key}.brep", cache_dir / f"{key}.sha"
    cur = src_hash or source_hash()
    if f.exists() and key not in rebuild and (reuse or (hf.exists() and hf.read_text() == cur)):
        return cq.Shape.importBrep(str(f))
    shp = PARTS[key]["fn"]()
    shp.exportBrep(str(f))
    hf.write_text(cur)
    return shp


_HEAVY_FIRST = ["cyl_block", "cyl_head", "crankshaft", "ring_gear", "oil_pump_housing", "flywheel", "cam_carrier", "camshaft",
                "engine_cover", "timing_belt_front", "timing_belt_rear", "oil_sump", "intake_duct", "inlet_manifold", "exhaust_manifold", "head_gasket", "cam_cover", "glow_plug"]


def _build_one(args):
    key, cache_dir, reuse, rebuild, src = args
    t = time.time()
    shp = get_shape(key, cache_dir, reuse, rebuild, src)
    return key, round(time.time() - t, 1), bool(shp.isValid()), float(shp.Volume())


def build_shapes(keys=None, cache_dir=None, reuse=False, rebuild=(), workers=4, log=print):
    """Buduje (równolegle) bryły typów części do pamięci podręcznej; zwraca {klucz: (s, poprawna, objętość)}."""
    import multiprocessing as mp
    build()
    keys = list(keys or PARTS)
    keys.sort(key=lambda k: (_HEAVY_FIRST.index(k) if k in _HEAVY_FIRST else len(_HEAVY_FIRST), k))
    src = source_hash()
    jobs = [(k, str(cache_dir), reuse, tuple(rebuild), src) for k in keys]
    out = {}
    if workers > 1:
        with mp.get_context("spawn").Pool(workers) as pool:    # 'spawn': bez dziedziczenia stanu wątków OCC
            for key, dt, ok, vol in pool.imap_unordered(_build_one, jobs):
                out[key] = (dt, ok, vol)
                if dt > 5 or not ok:
                    log(f"  bryła {key}: {dt:.0f} s{'' if ok else '  NIEPOPRAWNA'}")
    else:
        for j in jobs:
            key, dt, ok, vol = _build_one(j)
            out[key] = (dt, ok, vol)
    return out
