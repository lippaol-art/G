#!/usr/bin/env python3
"""
Wycina z listy BOM pojazdu (DATABASE/build/catalog_l314_my1999.json) pozycje silnika L-Series
i jego osprzętu (ENG, LUB, COOL, AIRX, FUEL + elementy złączne/uszczelnienia tych systemów
+ alternator, rozrusznik, czujniki silnika) i zapisuje ENGINE/data/engine_bom_l_series.json.

Zapisywane są numery oryginalne (etykieta 'Land Rover'/'MG Rover') lub nieoznaczone; kody zamienników
Rimmer (…P, …P1) są pomijane; numer wymiany (…E) tylko gdy pozycja nie ma innego numeru. Każda pozycja zachowuje
źródło (strona katalogu).

Użycie:
    python DATABASE/tools/build_engine_bom.py DATABASE/build/catalog_l314_my1999.json ENGINE/data/engine_bom_l_series.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter, OrderedDict

ENGINE_SYSTEMS = {"ENG", "LUB", "COOL", "AIRX", "FUEL"}
ENGINE_ELEC_SECTIONS = {"Alternator", "Starter Motor", "Engine Sensors & Switches", "Engine Control Units",
                        "Engine Harnesses", "Glow Plugs"}
EXCLUDE_SECTIONS = {"Fuel Tank", "Fuel Pump & Sender Unit", "Accelerator Pedal & Cable", "Mild Steel Exhaust System",
                    "Exhaust System Fittings & Fixings", "Oil & Fluids", "Radiator Fan", "Radiator", "Overflow Tank"}


def select(items):
    out = []
    for it in items:
        sec = it["section"]
        if sec in EXCLUDE_SECTIONS:
            continue
        host_ok = it["host_system"] in ENGINE_SYSTEMS
        elec_ok = sec in ENGINE_ELEC_SECTIONS
        if not (host_ok or elec_ok):
            continue
        if it.get("is_repair_size"):
            continue
        nums = [p for p in it["part_numbers"] if p["kind"] in ("genuine", "unspecified")]
        if not nums:  # tylko jednostka regenerowana (wymiana) – zachowaj numer wymiany
            nums = [p for p in it["part_numbers"] if p["kind"] == "exchange"]
        if not nums:
            continue
        out.append(OrderedDict([
            ("id", it["id"]),
            ("name_en", it["name_en"]),
            ("system", it["system"]),
            ("host_system", it["host_system"]),
            ("section", sec),
            ("qty", it["qty"]),
            ("fit", it["fit"]),
            ("fit_reasons", it["fit_reasons"]),
            ("part_numbers", [{"no": p["no"], "kind": p["kind"]} for p in nums]),
            ("source", it["source"]),
            ("note", it.get("note", "")),
        ]))
    return out


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) != 2:
        sys.exit(__doc__)
    src = json.load(open(argv[0], encoding="utf-8"))
    items = select(src["items"])
    out = OrderedDict([
        ("schema", "fl-twin/engine-bom/1"),
        ("engine", "Rover/Land Rover L-Series 2.0 TCIE diesel (20T2N), Freelander I MY1999"),
        ("source", src["source"]),
        ("selection", "systemy ENG/LUB/COOL/AIRX/FUEL (host) + alternator, rozrusznik, czujniki/sterownik/wiązka silnika; "
                      "bez rozmiarów naprawczych i bez kodów zamienników"),
        ("count", len(items)),
        ("by_section", dict(Counter(i["section"] for i in items))),
        ("items", items),
    ])
    with open(argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"engine BOM: {len(items)} pozycji -> {argv[1]}")


if __name__ == "__main__":
    main()
