#!/usr/bin/env python3
"""
Buduje listę pozycji BOM pasujących do konfiguracji egzemplarza z surowych wierszy katalogu
(wynik extract_rimmer_catalog.py):

    Freelander I, MY1999 (VIN znak 10 = 'X'), 5 drzwi, LHD, 2.0 L-Series (20T2N) diesel,
    manual PG1, klimatyzacja, ABS, szyberdach, tapicerka materiałowa, bez akcesoriów.

Każda pozycja dostaje:
  * id: FL-<SYS>-<HEX5> (deterministyczny skrót: strona + sekcja + podtytuł + nazwa)
  * system (jeden z 28, patrz DATABASE/data/systems.json) i host_system (system funkcjonalny)
  * fit: 'yes' | 'needs_vin' | 'needs_engine_no' | 'option_unknown'  (+ fit_reasons)
  * part_numbers: lista {no, kind, basis}; kind: genuine | oem | aftermarket | exchange | unspecified;
    basis: 'label' (etykieta w katalogu: "Land Rover"/"OEM"/"aftermarket") | 'suffix' (heurystyka
    sufiksu Rimmer: ...P1 = OEM, ...P = aftermarket, ...E = wymiana) | 'none'.
    UWAGA: numery są zapisane DOKŁADNIE tak, jak w katalogu Rimmer (kody magazynowe Rimmer mogą
    zawierać sufiksy dostawcy; nie potwierdzono, że każdy z nich jest identyczny z numerem LR).
  * source: strona drukowana katalogu + kolumna

Wiersze wykluczone (inne silniki, 3 drzwi, automat, RHD, skóra, akcesoria, VIN poza MY1999 ...)
są tylko zliczane w statystykach.

Użycie:
    python DATABASE/tools/build_catalog_subset.py RAW_ROWS.json OUT.json [--sections]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict

MY_ORDER = {"W": 1998, "X": 1999, "Y": 2000, "1": 2001, "2": 2002, "3": 2003, "4": 2004, "5": 2005, "6": 2006}
CAR_MY = 1999
QUICKFINDER_PAGES = range(8, 15)  # strony 8–14: "quickfinder" części serwisowych (powtórzenia)

SUPPLIER_RE = re.compile(r"^(land rover|mg rover|genuine|oem|aftermarket|britpart(?: peak performance)?|bearmach|"
                         r"silvatec|brembo|vision plus|k&n performance|trilock|nokia)\b[,]?\s*(.*)$", re.I)
SUPPLIER_KIND = {"land rover": "genuine", "mg rover": "genuine", "genuine": "genuine", "oem": "oem",
                 "aftermarket": "aftermarket"}  # pozostałe etykiety = marka części zamiennej -> 'aftermarket' + brand

# Kody kolorów LR (sufiks numeru) potwierdzone opisami w katalogu: PUY=Black, LPR=Light Smokestone,
# LNF=Ash Grey, HPP=Light Tundra, SMS=Alpaca, HAU=Teal, LPO=Brunel Grey, LQV=Brunel Metallic, WEW=Black/Ash Grey.
COLOUR_RE = re.compile(r"^(black|light smokestone|smokestone|l\. smokestone|alpaca|light tundra|silver|grey|ash grey|"
                       r"brunel grey|brunel metallic|teal|heather|champagne metallic|mist grey|hatton grey|lemertz silver|"
                       r"silver sparkle)\b", re.I)
TRAILING_QTY = re.compile(r"^(.*?)\s+(\d+(?:/\d+)?|A/R)$")
REPAIR_SIZE = re.compile(r"(^|[\s,(])(\+?0\.\d{2,3}(\"|mm|in)?|o/s|oversize|undersize|u/s|1st repair|2nd repair)([\s,)]|$)", re.I)

FASTENER_HEADS = ("SCREW", "BOLT", "NUT", "WASHER", "STUD", "CLIP", "RIVET", "CIRCLIP", "SPLIT PIN", "DOWEL",
                  "FASTENER", "CLAMP", "RETAINER", "CABLE TIE", "PIN", "KEY", "BANJO", "PEG", "SPIRE", "CLIPS",
                  "SCREWS", "BOLTS", "NUTS", "WASHERS", "STUDS", "RIVETS", "FIXING", "FIXINGS", "CIRCLIPS", "HOSE CLIP")
SEAL_HEADS = ("SEAL", "GASKET", "O RING", "'O' RING", "O-RING", "BEARING", "BUSH", "GROMMET", "GAITER",
              "BELLOWS", "SEALING WASHER", "WASHER, SEALING", "SHIM", "THRUST WASHER", "BUFFER", "BUSHES", "SEALS",
              "GASKETS", "BEARINGS", "OIL SEAL", "'D' RING", "MOUNTING RUBBER", "INSULATOR", "SEAL SET", "GASKET SET")

# (wzorzec w nazwie sekcji, system) – pierwsze dopasowanie wygrywa. Lista uzupełniana po przeglądzie
# wyniku opcji --sections.
SECTION_RULES = [
    (r"anti-lock|\babs\b|hill descent", "ABS"),
    (r"sun ?roof", "SUNR"),
    (r"intermediate reduction|\bird\b", "IRD"),
    (r"propshaft|viscous", "PROP"),
    (r"front drive ?shaft|front hub|front wheel bearing", "FDRV"),
    (r"rear differential|rear drive ?shaft|rear hub|rear wheel bearing|final drive", "RDRV"),
    (r"clutch", "CLU"),
    (r"gearbox|gear box|mainshaft|main shaft|counter ?shaft|layshaft|^differential|selector|gear knob|gear change|gear lever|reverse idler|torque converter", "GBX"),
    (r"oil & fluids|oil pump|oil sump|sump|oil cooler|oil filter|dipstick|oil level", "LUB"),
    (r"oil seals|^gaskets", "ENG"),
    (r"intercooler|air filter|air cleaner|inlet manifold|intake|throttle|turbo|exhaust|breather|breathing|recirculation|\begr\b|evaporative", "AIRX"),
    (r"fuel|accelerator|injector|injection", "FUEL"),
    (r"glow plug|heater plug", "ENG"),
    (r"bumper|grille|badge|undertray|side shield", "BODY"),
    (r"coolant|thermostat|water pump|radiator|overflow|expansion tank|water outlet|cooling", "COOL"),
    (r"air condition|a/c\b", "AC"),
    (r"seat heater", "INT"),
    (r"heater|pollen|face level|ventilation|blower", "HVAC"),
    (r"pressure reducing|vacuum pump|\bservo\b|brake|handbrake|master cylinder", "BRK"),
    (r"power steering|steering rack|steering column|steering wheel &|track rod|^steering", "STR"),
    (r"engine|cylinder block|cylinder head|camshaft|timing|flywheel|drive plate|crank|piston|valve|rocker|tappet|harmonic|drive belt|auxiliary belt", "ENG"),
    (r"front shock|front lower arm|front anti[- ]roll|front suspension|front strut|front spring", "FSUS"),
    (r"rear shock|rear trailing|rear lower link|rear adjusting link|rear suspension|rear strut|rear spring|rear anti[- ]roll", "RSUS"),
    (r"road wheel|wheel centre|wheel nut|spare wheel|wheel trim|tyre|\bjack\b|tool kit", "WHL"),
    (r"headlamp|head lamp|driving lamp|indicator|fog|reverse lamp|reversing lamp|stop/tail|tail lamp|rear lamp|number plate lamp|stop lamp|high level|interior lamp|courtesy|bulb|side repeater|\blamps?\b", "LAMP"),
    (r"wiper|washer|clock|radio|display|audio|speaker|alarm|aerial|amplifier|horn|fuse|battery|harness|link wire|switch|control unit|sensor|instrument cluster|cigar|power point|alternator|starter|ignition switch|parking distance", "ELEC"),
    (r"trim panel|seat|headrest|head restraint|armrest|load compartment|headlining|sun visor|carpet|mat|tread plate|sound|insulation|fascia|instrument panel|glove box|console|airbag|security box", "INT"),
    (r"windscreen|window|backlight|quarter glass|glass", "GLASS"),
    (r"wheel arch|moulding", "BODY"),
    (r"door|tailgate|lock|handle|mirror|bonnet fittings", "DOOR"),
    (r"subframe|tow|recovery|engine bay|wing|bonnet|front end|chassis|body|roof|floor|deflector|scuttle|wheel arch|mudflap|mud flap|moulding|decal|label|plenum|panel|spoiler|cladding|sill", "BODY"),
]

ACCESSORY_SECTION = re.compile(
    r"accessor|protection bar|cycle carrier|roof rack|roof bar|luggage box|\bski\b|canoe|waterproof seat cover|dog guard|"
    r"stowage net|competition|child seat|battery conditioner|battery charger|dis-car-nect|lift kit|k&n|stainless steel|"
    r"polyurethane|towing electrics|tow bar|towbar|lighting board|touch up|paint|cross rails|service kit|timing tool|"
    r"uprated|performance|safari 3000|nudge|side step|load liner|tracker|workshop", re.I)

OTHER_ENGINE = re.compile(r"1\.8 ?KA?\b|K ?SERIES|KV6|2\.5|TD4|M47", re.I)
L_SERIES = re.compile(r"L ?SERIES|\bTCIE\b|2\.0L L", re.I)
VIN_RANGE = re.compile(r"VIN\s+([WXY1-6])A?\d{6}\s+TO\s+([WXY1-6])A?\d{6}", re.I)
VIN_ON = re.compile(r"VIN\s+([WXY1-6])A?(\d{6})\s*(?:ON|ONWARDS)\b", re.I)
VIN_UPTO = re.compile(r"\bTO\s+VIN\s+([WXY1-6])A?(\d{6})", re.I)
ENG_NO = re.compile(r"\b(\d{2}N\d{6})\b", re.I)
MY_ON = re.compile(r"(\d{4})\s*MY\s*(?:ON|ONWARDS)|FROM\s+(\d{4})\s*MY", re.I)
MY_UPTO = re.compile(r"(?:UP\s+TO|TO)\s+(\d{4})\s*MY", re.I)


def norm_quotes(s: str) -> str:
    return s.replace("‘", "'").replace("’", "'")


def norm_section(s: str) -> str:
    """Naprawia nagłówki rozstrzelone w PDF, np. 'W i nd s c r ee n W i p e r s' -> 'Windscreen Wipers'."""
    toks = s.split()
    if len(toks) >= 4 and sum(len(t) <= 2 for t in toks) / len(toks) >= 0.5:
        joined = "".join(toks).replace("&", " & ")
        if not joined.isupper():
            joined = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", joined)
        return re.sub(r"\s+", " ", joined).strip()
    return s


ELEC_COMPONENT = re.compile(r"\b(sensor|switch|control unit|ecu|module|harness|link wire|link lead|relay|fuse)", re.I)

# Ręczne rozstrzygnięcia niejednoznaczności katalogu (każde z uzasadnieniem i stroną).
OVERRIDES = [
    {"page": 60, "section": "Front Drive Shafts", "fit": "ambiguous_source",
     "reason": "Obie kolumny str. 60 mają podtytuł '2.0 TD4 BMW M47 DIESEL, 2.5KV6 PETROL', ale kolumna 1 zawiera pozycję "
               "'Up to VIN YA999999' (sprzed wprowadzenia TD4/KV6). Półosie przednie dla L-Series nie są w tym katalogu "
               "jednoznacznie wskazane – do weryfikacji po VIN (EPC) lub oględzinach."},
]


def classify_system(section: str, applicability: str, head_text: str) -> tuple[str, str]:
    """Zwraca (system, host_system). host_system = system funkcjonalny wg sekcji katalogu."""
    host = None
    for text in (section, applicability):
        t = text.lower()
        for pat, sysc in SECTION_RULES:
            if re.search(pat, t):
                host = sysc
                break
        if host:
            break
    if host is None:
        host = "BODY"
    head = norm_quotes(head_text.strip().upper())
    first = re.split(r"[,(:]", head)[0].strip()
    if any(first == w or first.startswith(w + " ") for w in SEAL_HEADS):
        return "SEAL", host
    if any(first == w or first.startswith(w + " ") for w in FASTENER_HEADS):
        return "FAST", host
    if ELEC_COMPONENT.search(first) or (ELEC_COMPONENT.search(section) and host not in ("ELEC",) and
                                        re.search(r"sensors?|switch|control units?|harness", section, re.I)):
        return "ELEC", host
    return host, host


def split_supplier(desc: str) -> tuple[str, str, str, str]:
    """'Land Rover, each 2' -> ('genuine', '', 'each', '2'); zwraca (kind, brand, qualifier, qty_from_desc)."""
    m = SUPPLIER_RE.match(desc.strip())
    if not m:
        return "", "", desc, ""
    label = m.group(1).lower()
    kind = SUPPLIER_KIND.get(label, "aftermarket")
    brand = "" if label in SUPPLIER_KIND else m.group(1)
    rest = m.group(2).strip()
    qty = ""
    if rest and re.fullmatch(r"\d+(?:/\d+)?|A/R", rest):
        qty, rest = rest, ""
    elif rest:
        mq = TRAILING_QTY.match(rest)
        if mq:
            rest, qty = mq.group(1).strip(), mq.group(2)
    return kind, brand, rest, qty


def suffix_kind(pn: str) -> str:
    if re.search(r"\dL?P1$", pn):
        return "oem"
    if re.search(r"\dL?P$", pn):
        return "aftermarket"
    if re.search(r"\dL?E$", pn):
        return "exchange"
    return ""


OPTION_SECTIONS = {
    r"road wheels": "wheel_type_unconfirmed (stal/alu – właściciel: 'oryginalne felgi')",
    r"locking wheel nuts": "locking_nuts_unconfirmed",
    r"front fog lamps|fog lamp bulbs": "front_fog_lamps_unconfirmed",
    r"seat heater": "factory_option_not_confirmed",
    r"parking distance": "factory_option_not_confirmed",
    r"fuel fired pre-?heater": "factory_option_not_confirmed",
    r"amplifier|sub ?woofer": "factory_option_not_confirmed",
    r"steering wheel (remote|switches)": "factory_option_not_confirmed",
    r"hdc switch": "hdc_fitment_unconfirmed",
    r"anti-theft alarm|security box": "factory_option_not_confirmed",
    r"cruise control|navigation|mobile phone|telephone": "factory_option_not_confirmed",
}
EXCLUDE_SECTIONS = {
    r"driving lamp": "accessory",
    r"link wires & wiring repair": "repair_kit",
}


def fit_for(row) -> tuple[str, list[str]]:
    page = row.get("page_printed", 0)
    banner = row.get("banner", "")
    appl = row.get("applicability", "")
    path = " > ".join(row.get("path", []))
    desc = row.get("description", "")
    note = row.get("note", "")
    section = norm_section(row.get("section", ""))
    if page >= 162 or page < 8:
        return "excluded", ["accessory_or_intro_page"]
    if ACCESSORY_SECTION.search(section) or re.search(r"ACCESSORY|SAFARI 3000", appl, re.I):
        return "excluded", ["accessory"]
    for pat, why in EXCLUDE_SECTIONS.items():
        if re.search(pat, section, re.I) or re.search(r"LINK REPAIR|REPAIR KIT", appl, re.I):
            return "excluded", [why if re.search(pat, section, re.I) else "repair_kit"]

    override = next((ov for ov in OVERRIDES if ov["page"] == page and ov["section"] == section), None)
    # ---- silnik: baner strony, podtytuł, opis
    b = banner.upper()
    if not override and not L_SERIES.search(b) and OTHER_ENGINE.search(b) and "ALL MODELS" not in b:
        return "excluded", ["other_engine_page"]
    local = " | ".join([section, appl, path, desc, note]).upper()
    if override:
        local = re.sub(OTHER_ENGINE.pattern, "", local, flags=re.I)
    if OTHER_ENGINE.search(local) and not L_SERIES.search(local):
        if not re.search(r"EXCEPT[^|]*(" + OTHER_ENGINE.pattern + ")", local, re.I):
            return "excluded", ["other_engine"]
    if re.search(r"EXCEPT[^|]*L ?SERIES", local):
        return "excluded", ["except_l_series"]
    if re.search(r"\bPETROL\b", local) and not re.search(r"DIESEL", local):
        return "excluded", ["petrol_only"]

    ctx = b + " | " + local
    # ---- nadwozie
    if re.search(r"3 ?DOOR", b) and not re.search(r"5 ?DOOR|3 ?& ?5", local):
        return "excluded", ["3_door_page"]
    if re.search(r"3 ?DOOR|SOFT ?BACK|HARD ?BACK|HARD ?TOP|COMMERCIAL|\bVAN\b", local):
        if not re.search(r"5 ?DOOR|3 ?& ?5|EXCEPT[^|]*(3 ?DOOR|COMMERCIAL)|NOT COMMERCIAL", local) or \
                re.search(r"COMMERCIAL (MODELS? )?ONLY|VAN ONLY", local):
            return "excluded", ["3_door_or_commercial"]
    # ---- skrzynia
    if re.search(r"\bAUTO(MATIC)?\b|JATCO|STEPTRONIC|TORQUE CONVERTER|\bZF\b|\bCVT\b", local) and "MANUAL" not in local:
        return "excluded", ["automatic"]
    # ---- strona kierownicy / rynek
    if re.search(r"\bRHD\b", local) and not re.search(r"\bLHD\b", local):
        return "excluded", ["rhd_only"]
    if re.search(r"\bNAS\b|NORTH AMERICA|\bUSA\b|JAPAN|AUSTRALIA|KOREA|\bGCC\b|GULF STATES", local) and "EXCEPT" not in local:
        return "excluded", ["other_market"]
    if re.fullmatch(r"MPH(\s+\d+)?", desc.strip().upper()):
        return "excluded", ["mph_instrument_uk_market"]
    # ---- tapicerka
    if re.search(r"LEATHER|ALCANTARA|PVC", local) and "CLOTH" not in local:
        return "excluded", ["non_cloth_trim"]
    # ---- wyposażenie
    if re.search(r"WITHOUT (AIR ?CON|A/C)|NON[- ]?A/C|NON[- ]?AIR ?CON", local):
        return "excluded", ["without_ac"]
    if re.search(r"WITHOUT (ABS|ANTI-LOCK)|NON[- ]?ABS", local):
        return "excluded", ["without_abs"]
    if re.search(r"WITHOUT SUN ?ROOF|NON[- ]?SUN ?ROOF", local):
        return "excluded", ["without_sunroof"]

    # ---- VIN / rok modelowy
    fit, reasons = "yes", []
    for m in VIN_RANGE.finditer(ctx):
        a, z = MY_ORDER.get(m.group(1).upper()), MY_ORDER.get(m.group(2).upper())
        if (a and a > CAR_MY) or (z and z < CAR_MY):
            return "excluded", ["vin_range"]
        if CAR_MY in (a, z):
            fit = "needs_vin"
            reasons.append("vin_range:" + m.group(0))
    for m in VIN_ON.finditer(ctx):
        my = MY_ORDER.get(m.group(1).upper())
        if my and my > CAR_MY:
            return "excluded", ["vin_from_later_my"]
        if my == CAR_MY and int(m.group(2)) > 1:
            fit = "needs_vin"
            reasons.append("vin_change_point:" + m.group(0))
    for m in VIN_UPTO.finditer(ctx):
        my = MY_ORDER.get(m.group(1).upper())
        if my and my < CAR_MY:
            return "excluded", ["vin_upto_earlier_my"]
        if my == CAR_MY:
            fit = "needs_vin"
            reasons.append("vin_change_point:" + m.group(0))
    for m in MY_ON.finditer(ctx):
        if int(m.group(1) or m.group(2)) > CAR_MY:
            return "excluded", ["my_from_later"]
    for m in MY_UPTO.finditer(ctx):
        if int(m.group(1)) < CAR_MY:
            return "excluded", ["my_upto_earlier"]
    if ENG_NO.search(ctx) or re.search(r"\b11[24] TEETH\b", local) or \
            (re.search(r"GLOW PLUG\b", path.upper()) and row.get("qty") == "3/4"):
        if fit == "yes":
            fit = "needs_engine_no"
        reasons.append("engine_number_change_point")
    # ---- wyposażenie, którego nie potwierdzono u właściciela
    opt = []
    if re.search(r"HOT CLIMATE", ctx) and "NOT HOT" not in ctx:
        opt.append("hot_climate_spec")
    for pat, why in OPTION_SECTIONS.items():
        if re.search(pat, section, re.I):
            opt.append(why)
    if re.search(r"CRUISE|NAVIGATION|PARKING DISTANCE|MOBILE PHONE|HEATED SEAT|FUEL FIRED|SUB ?WOOFER|AMPLIFIER|"
                 r"CD AUTOCHANGER|SPLIT SEAT|BENCH SEAT|ELECTRIC REGULATOR|HEADLAMP WASH|ALLOY|HARMAN|\bHSE\b|"
                 r"\bHDC\b", local):
        opt.append("factory_option_not_confirmed")
    if opt:
        fit = "option_unknown" if fit == "yes" else fit
        reasons.extend(opt)
    if override:
        fit = override["fit"]
        reasons.append("override")
    return fit, list(dict.fromkeys(reasons))          # bez powtórzeń, kolejność zachowana


def build(raw_rows: list[dict]):
    stats = Counter()
    reasons_ex = Counter()
    groups: "OrderedDict[str, dict]" = OrderedDict()
    for r in raw_rows:
        stats["rows_total"] += 1
        fit, reasons = fit_for(r)
        if fit == "excluded":
            stats["rows_excluded"] += 1
            reasons_ex[reasons[0]] += 1
            continue
        section = norm_section(r.get("section", ""))
        path = [p.strip() for p in r.get("path", []) if p.strip()]
        desc = r.get("description", "").strip()
        qty = r.get("qty", "")
        # etykieta dostawcy może stać w środku ścieżki ('MAIN BEARING SET > Land Rover > std.')
        path_kind = path_brand = ""
        clean_path = []
        for el in path:
            k2, b2, q2, _ = split_supplier(el)
            if k2 and not q2:
                path_kind, path_brand = path_kind or k2, path_brand or b2
                continue
            clean_path.append(el)
        path = clean_path
        kind, brand, qualifier, qty_desc = split_supplier(desc)
        variant = ""
        if not kind and path_kind:
            kind, brand = path_kind, path_brand
            label_in_path = True
        else:
            label_in_path = False
        basis = "label" if kind else "none"
        if label_in_path:
            leaf, qualifier = desc, ""
        elif kind:  # opis to tylko etykieta dostawcy – nazwa pozycji jest w ścieżce
            leaf = ""
            qty = qty or qty_desc
        elif path and COLOUR_RE.match(desc):  # wariant kolorystyczny tej samej pozycji
            leaf, variant, qualifier = "", desc, ""
            mq = TRAILING_QTY.match(desc)
            if mq and not qty:
                variant, qty = mq.group(1).strip(), mq.group(2)
        else:
            leaf, qualifier = desc, ""
        pn = r["part_no"]
        if not kind:
            sk = suffix_kind(pn)
            kind, basis = (sk, "suffix") if sk else ("unspecified", "none")
        repair = bool(REPAIR_SIZE.search(" ".join(path + [leaf])))
        name = " > ".join(path + ([leaf] if leaf else [])) or desc
        key = "|".join([str(r["page_printed"]), section, r.get("applicability", ""), name])
        g = groups.get(key)
        if g is None:
            sysc, host = classify_system(section, r.get("applicability", ""), (path[0] if path else leaf))
            g = groups[key] = {
                "name_en": name,
                "section": section,
                "applicability": r.get("applicability", ""),
                "system": sysc,
                "host_system": host,
                "qty": qty,
                "fit": fit,
                "fit_reasons": list(reasons),
                "is_repair_size": repair,
                "note": r.get("note", ""),
                "part_numbers": [],
                "source": {"id": "SRC-RIMMER-CAT-2017", "page_printed": r["page_printed"], "column": r["column"]},
            }
        else:
            if g["fit"] == "yes" and fit != "yes":
                g["fit"] = fit
            g["fit_reasons"] = sorted(set(g["fit_reasons"]) | set(reasons))
            if not g["qty"] and qty:
                g["qty"] = qty
            if r.get("note") and r["note"] not in g["note"]:
                g["note"] = (g["note"] + " " + r["note"]).strip()
        if pn not in [p["no"] for p in g["part_numbers"]]:
            entry = {"no": pn, "kind": kind, "basis": basis}
            for k, v in (("brand", brand), ("qualifier", qualifier), ("variant", variant)):
                if v:
                    entry[k] = v
            g["part_numbers"].append(entry)
        stats["rows_kept"] += 1

    # ---- warianty kolorystyczne: >1 kolor -> kolor do potwierdzenia u właściciela
    for g in groups.values():
        colours = {p.get("variant") for p in g["part_numbers"] if p.get("variant")}
        if len(colours) > 1:
            g["fit_reasons"] = sorted(set(g["fit_reasons"]) | {"trim_colour_unconfirmed"})
            if g["fit"] == "yes":
                g["fit"] = "option_unknown"
    # ---- ręczne rozstrzygnięcia
    for ov in OVERRIDES:
        for g in groups.values():
            if g["source"]["page_printed"] == ov["page"] and g["section"] == ov["section"]:
                g["override_reason"] = ov["reason"]
    # ---- deduplikacja stron quickfinder (8–14): usuń, jeśli te same numery są w sekcjach głównych
    main_pns = set()
    for g in groups.values():
        if g["source"]["page_printed"] not in QUICKFINDER_PAGES:
            main_pns.update(p["no"] for p in g["part_numbers"])
    items, seen = [], set()
    for key, g in groups.items():
        if g["source"]["page_printed"] in QUICKFINDER_PAGES:
            if all(p["no"] in main_pns for p in g["part_numbers"]):
                stats["quickfinder_duplicates_removed"] += 1
                continue
            g["from_quickfinder"] = True
        h = hashlib.sha1(key.encode("utf-8")).hexdigest()
        n = 5
        pid = f"FL-{g['system']}-{h[:n].upper()}"
        while pid in seen:
            n += 1
            pid = f"FL-{g['system']}-{h[:n].upper()}"
        seen.add(pid)
        q = g["qty"]
        g["qty_num"] = int(q) if q.isdigit() else None
        g["qa_status"] = "E"
        g["qa_reason"] = "Pozycja zidentyfikowana w katalogu części (nazwa, ilość, numer); brak danych wymiarowych."
        items.append(OrderedDict([("id", pid)] + list(g.items())))
    stats["bom_lines"] = len(items)
    return items, stats, reasons_ex


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) not in (2, 3):
        sys.exit(__doc__)
    raw = json.load(open(argv[0], encoding="utf-8"))
    items, stats, reasons_ex = build(raw["rows"])
    by_sys = Counter(i["system"] for i in items)
    by_fit = Counter(i["fit"] for i in items)
    out = OrderedDict([
        ("schema", "fl-twin/catalog-subset/1"),
        ("vehicle", "Freelander I MY1999 5dr LHD 2.0 L-Series (20T2N) manual PG1, A/C, ABS, sunroof, cloth"),
        ("source", {"id": "SRC-RIMMER-CAT-2017", "url": raw.get("source_url"),
                    "attribution": "Opisy i numery części cytowane z katalogu Rimmer Bros 'Freelander' (07/2017) z podaniem strony. "
                                   "PDF katalogu nie jest redystrybuowany w repozytorium."}),
        ("method", "DATABASE/tools/extract_rimmer_catalog.py -> DATABASE/tools/build_catalog_subset.py; reguły dopasowania w build_catalog_subset.fit_for()"),
        ("limitations", [
            "Dopasowanie jest automatyczne (reguły tekstowe) – pozycje 'yes' wymagają przeglądu; 'needs_vin'/'needs_engine_no' wymagają numeru VIN/silnika właściciela.",
            "Katalog Rimmer obejmuje części dostępne w sprzedaży w 2017 r.; nie jest pełnym katalogiem fabrycznym (EPC/Microcat). Brak pozycji nie oznacza braku części w pojeździe.",
            "Ilości (qty) dotyczą pozycji w katalogu; puste = nie podano.",
        ]),
        ("stats", dict(stats)),
        ("excluded_by_reason", dict(sorted(reasons_ex.items(), key=lambda kv: -kv[1]))),
        ("by_system", dict(sorted(by_sys.items()))),
        ("by_fit", dict(by_fit)),
        ("items", items),
    ])
    with open(argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("stats", "excluded_by_reason", "by_system", "by_fit")}, ensure_ascii=False, indent=1))
    if len(argv) == 3 and argv[2] == "--sections":
        sec = Counter((i["section"], i["host_system"]) for i in items)
        for (s, h), n in sorted(sec.items(), key=lambda kv: kv[0][1]):
            print(f"{h:5s} {n:4d}  {s}")


if __name__ == "__main__":
    main()
