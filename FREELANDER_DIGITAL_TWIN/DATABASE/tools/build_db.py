#!/usr/bin/env python3
"""
Składa bazę danych projektu z plików źródłowych (JSON = źródło prawdy):

  DATABASE/data/systems.json, specs.json, materials.json
  SOURCES/sources_catalog.json
  ENGINE/data/engine_bom_l_series.json           (w repo)
  ENGINE/cad/params_l_series.json
  MODELS_3D/engine_l_series/manifest.json         (wynik ENGINE/cad/build_engine.py)
  DATABASE/build/catalog_l314_my1999.json         (opcjonalnie – generowany lokalnie z katalogu Rimmer)

Wyjście:
  DATABASE/build/freelander.sqlite   – relacyjna baza (generowana, poza repo)
  GAME/data/twin_bundle.json         – dane dla przeglądarki 3D (w repo)
  GAME/data/catalog_bundle.json      – pełna lista BOM pojazdu (tylko lokalnie, gdy istnieje wejście)

Użycie:  python DATABASE/tools/build_db.py
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(rel, required=True):
    p = ROOT / rel
    if not p.exists():
        if required:
            sys.exit(f"Brak pliku wejściowego: {rel}")
        return None
    return json.load(open(p, encoding="utf-8"))


DDL = """
PRAGMA foreign_keys = ON;
CREATE TABLE systems (code TEXT PRIMARY KEY, no INTEGER UNIQUE, name_pl TEXT, name_en TEXT, folder TEXT);
CREATE TABLE sources (id TEXT PRIMARY KEY, kind TEXT, name TEXT, url TEXT, license TEXT, format TEXT, size_bytes INTEGER,
                      downloaded INTEGER, committed INTEGER, status TEXT, vehicle_fit TEXT, part TEXT,
                      my1999_compatibility TEXT, dimension_confidence TEXT);
CREATE TABLE specs (id TEXT PRIMARY KEY, label TEXT, value_json TEXT, unit TEXT, confidence TEXT CHECK (confidence IN ('A','B','C','D','E')),
                    sources_json TEXT, note TEXT);
CREATE TABLE bom_items (id TEXT PRIMARY KEY, name_en TEXT NOT NULL, section TEXT, applicability TEXT,
                        system TEXT NOT NULL REFERENCES systems(code), host_system TEXT NOT NULL REFERENCES systems(code),
                        qty TEXT, qty_num INTEGER, fit TEXT NOT NULL, fit_reasons_json TEXT, is_repair_size INTEGER,
                        note TEXT, source_id TEXT REFERENCES sources(id), page_printed INTEGER, column_no INTEGER,
                        qa_status TEXT CHECK (qa_status IN ('A','B','C','D','E')), qa_reason TEXT, in_engine_bom INTEGER);
CREATE TABLE part_numbers (bom_id TEXT NOT NULL REFERENCES bom_items(id), no TEXT NOT NULL, kind TEXT, basis TEXT,
                           brand TEXT, qualifier TEXT, variant TEXT, PRIMARY KEY (bom_id, no));
CREATE TABLE cad_parts (key TEXT PRIMARY KEY, name_pl TEXT, name_en TEXT, part_no TEXT, bom_id TEXT, material_class TEXT,
                        material_status TEXT, material_source TEXT, qa_status TEXT CHECK (qa_status IN ('A','B','C','D','E')),
                        qa_reason TEXT, bbox_x REAL, bbox_y REAL, bbox_z REAL, volume_mm3 REAL, step_path TEXT, params_json TEXT,
                        system TEXT NOT NULL REFERENCES systems(code), function_pl TEXT);
CREATE TABLE assembly_units (id TEXT PRIMARY KEY, name_pl TEXT, procedure_status TEXT, procedure_note TEXT, explode_json TEXT);
CREATE TABLE unit_dependencies (unit_id TEXT NOT NULL REFERENCES assembly_units(id),
                                requires_removed TEXT NOT NULL REFERENCES assembly_units(id), PRIMARY KEY (unit_id, requires_removed));
CREATE TABLE cad_instances (id TEXT PRIMARY KEY, part_key TEXT NOT NULL REFERENCES cad_parts(key),
                            unit_id TEXT NOT NULL REFERENCES assembly_units(id), parent_id TEXT, pos_json TEXT, rot_json TEXT,
                            role TEXT, cyl INTEGER);
CREATE TABLE cad_params (name TEXT PRIMARY KEY, value_json TEXT, status TEXT, source TEXT);
CREATE VIEW v_qa_summary AS SELECT 'bom' AS scope, qa_status, COUNT(*) AS n FROM bom_items GROUP BY qa_status
                            UNION ALL SELECT 'cad', qa_status, COUNT(*) FROM cad_parts GROUP BY qa_status;
"""


def main():
    systems = load("DATABASE/data/systems.json")
    specs = load("DATABASE/data/specs.json")
    materials = load("DATABASE/data/materials.json")
    sources = load("SOURCES/sources_catalog.json")
    engine_bom = load("ENGINE/data/engine_bom_l_series.json")
    params = load("ENGINE/cad/params_l_series.json")
    manifest = load("MODELS_3D/engine_l_series/manifest.json")
    catalog = load("DATABASE/build/catalog_l314_my1999.json", required=False)

    sys_list = systems["systems"]
    codes = {s["code"] for s in sys_list}
    src_list = sources.get("entries") or sources.get("sources")

    # --- pozycje BOM silnika (z pliku w repo – zawsze) i pojazdu (z katalogu – jeśli wygenerowano lokalnie)
    engine_items = [dict(it, qa_status="E", qa_reason="Pozycja z katalogu części; brak danych wymiarowych.",
                         part_numbers=[{"no": n["no"], "kind": n["kind"], "basis": "catalog"} for n in it["part_numbers"]],
                         is_repair_size=False, applicability="", qty_num=int(it["qty"]) if str(it["qty"]).isdigit() else None)
                    for it in engine_bom["items"]]
    items = catalog["items"] if catalog else engine_items
    engine_ids = {it["id"] for it in engine_bom["items"]}

    cad_by_bom = defaultdict(list)
    for key, p in manifest["parts"].items():
        if p.get("bom_id"):
            cad_by_bom[p["bom_id"]].append(key)
    # instancje z innym numerem niż typ (np. wtryskiwacz 1 „with flylead”) – powiązanie przez bom_instance
    for inst in manifest["instances"]:
        if inst.get("bom_instance"):
            bom_id = inst["bom_instance"].split("#")[0]
            if inst["part"] not in cad_by_bom[bom_id]:
                cad_by_bom[bom_id].append(inst["part"])

    def enrich(lst):
        """Status QA pozycji = najlepszy status powiązanego modelu CAD; krzyżowe odwołania wspólnych numerów."""
        for it in lst:
            keys = cad_by_bom.get(it["id"], [])
            if keys:
                it["qa_status"] = min((manifest["parts"][k]["qa_status"] for k in keys), key="ABCDE".index)
                it["qa_reason"] = f"Model 3D: {', '.join(keys)} – " + manifest["parts"][keys[0]]["qa_reason"]
                it["cad_parts"] = keys
        pn_index = defaultdict(set)
        for it in lst:
            for pnum in it["part_numbers"]:
                if pnum["kind"] in ("genuine", "unspecified"):
                    pn_index[pnum["no"]].add(it["id"])
        for it in lst:
            shared = set()
            for pnum in it["part_numbers"]:
                shared |= pn_index.get(pnum["no"], set())
            shared.discard(it["id"])
            if shared:
                it["pn_shared_with"] = sorted(shared)

    enrich(engine_items)
    if catalog:
        enrich(items)

    # --- integralność
    errors = []
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        errors.append("duplikaty ID BOM")
    for it in items:
        if it["system"] not in codes or it["host_system"] not in codes:
            errors.append(f"{it['id']}: nieznany system {it['system']}/{it['host_system']}")
    src_ids = {s["id"] for s in src_list}
    for it in items:
        if it["source"]["id"] not in src_ids:
            errors.append(f"{it['id']}: nieznane źródło {it['source']['id']}")
    units = manifest["units"]
    for u in units.values():
        for r in u["requires_removed"]:
            if r not in units:
                errors.append(f"{u['id']}: zależność od nieistniejącej jednostki {r}")
    if errors:
        sys.exit("Błędy integralności:\n  " + "\n  ".join(errors[:50]))

    # --- SQLite
    out_db = ROOT / "DATABASE/build/freelander.sqlite"
    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()
    con = sqlite3.connect(out_db)
    con.executescript(DDL)
    con.executemany("INSERT INTO systems VALUES (?,?,?,?,?)",
                    [(s["code"], s["no"], s["name_pl"], s["name_en"], s.get("folder")) for s in sys_list])
    con.executemany("INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(s["id"], s.get("kind"), s.get("name"), s.get("url"), s.get("license"), s.get("format"), s.get("size_bytes"),
                      int(bool(s.get("downloaded"))), int(bool(s.get("committed"))), s.get("status"),
                      json.dumps(s.get("vehicle_fit"), ensure_ascii=False) if not isinstance(s.get("vehicle_fit"), (str, type(None))) else s.get("vehicle_fit"),
                      json.dumps(s.get("part"), ensure_ascii=False) if not isinstance(s.get("part"), (str, type(None))) else s.get("part"),
                      json.dumps(s.get("my1999_compatibility"), ensure_ascii=False) if not isinstance(s.get("my1999_compatibility"), (str, type(None))) else s.get("my1999_compatibility"),
                      json.dumps(s.get("dimension_confidence"), ensure_ascii=False) if not isinstance(s.get("dimension_confidence"), (str, type(None))) else s.get("dimension_confidence"))
                     for s in src_list])
    con.executemany("INSERT INTO specs VALUES (?,?,?,?,?,?,?)",
                    [(s["id"], s.get("label"), json.dumps(s.get("value"), ensure_ascii=False), s.get("unit"), s.get("confidence"),
                      json.dumps(s.get("sources"), ensure_ascii=False), s.get("note")) for s in specs["specs"]])
    con.executemany("INSERT INTO bom_items VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(it["id"], it["name_en"], it.get("section"), it.get("applicability"), it["system"], it["host_system"],
                      it.get("qty"), it.get("qty_num"), it["fit"], json.dumps(it.get("fit_reasons", []), ensure_ascii=False),
                      int(bool(it.get("is_repair_size"))), it.get("note"), it["source"]["id"], it["source"]["page_printed"],
                      it["source"].get("column"), it.get("qa_status", "E"), it.get("qa_reason"), int(it["id"] in engine_ids))
                     for it in items])
    con.executemany("INSERT INTO part_numbers VALUES (?,?,?,?,?,?,?)",
                    [(it["id"], p["no"], p.get("kind"), p.get("basis"), p.get("brand"), p.get("qualifier"), p.get("variant"))
                     for it in items for p in it["part_numbers"]])
    con.executemany("INSERT INTO cad_parts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(k, p["name_pl"], p["name_en"], p["part_no"], p["bom_id"], p["material_class"], p["material_status"],
                      p["material_source"], p["qa_status"], p["qa_reason"], *p["bbox_mm"], p["volume_mm3"], p["step"],
                      json.dumps(p["params"]), p["system"], p.get("function_pl")) for k, p in manifest["parts"].items()])
    con.executemany("INSERT INTO assembly_units VALUES (?,?,?,?,?)",
                    [(u["id"], u["name_pl"], u["procedure_status"], u["procedure_note"], json.dumps(u["explode_mm"]))
                     for u in units.values()])
    con.executemany("INSERT INTO unit_dependencies VALUES (?,?)",
                    [(u["id"], r) for u in units.values() for r in u["requires_removed"]])
    con.executemany("INSERT INTO cad_instances VALUES (?,?,?,?,?,?,?,?)",
                    [(i["id"], i["part"], i["unit"], i["parent"], json.dumps(i["pos_mm"]), json.dumps(i["rot_deg"]), i["role"], i["cyl"])
                     for i in manifest["instances"]])
    con.executemany("INSERT INTO cad_params VALUES (?,?,?,?)",
                    [(k, json.dumps(p["value"]), p["status"], p["source"]) for k, p in params["params"].items()])
    con.commit()
    qa = con.execute("SELECT scope, qa_status, n FROM v_qa_summary ORDER BY scope, qa_status").fetchall()
    con.close()

    # --- paczki JSON dla przeglądarki
    bundle = {
        "schema": "fl-twin/bundle/1",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "vehicle": specs["vehicle"],
        "systems": sys_list,
        "specs": specs["specs"],
        "confidence_scale": specs.get("confidence_scale"),
        "params": params["params"],
        "materials": materials,
        "sources": [{k: s.get(k) for k in ("id", "kind", "name", "url", "license", "status", "downloaded", "committed")} for s in src_list],
        "engine": {**{k: manifest[k] for k in ("engine", "frame", "glb", "glb_root_node", "glb_root_transform", "kinematics", "parts",
                                               "instances", "units")},
                   **{k: manifest.get(k) for k in ("source_sha256", "pending_systems", "interference", "stats")}},
        "engine_bom": engine_items,
        "full_catalog_available": bool(catalog),
        "stats": {
            "bom_lines_vehicle": len(items) if catalog else None,
            "bom_lines_engine": len(engine_bom["items"]),
            "cad_part_types": len(manifest["parts"]),
            "cad_instances": len(manifest["instances"]),
            "assembly_units": len(units),
            "qa": [list(r) for r in qa],
        },
    }
    (ROOT / "GAME/data").mkdir(parents=True, exist_ok=True)
    with open(ROOT / "GAME/data/twin_bundle.json", "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, separators=(",", ":"))
    if catalog:
        with open(ROOT / "GAME/data/catalog_bundle.json", "w", encoding="utf-8") as f:
            json.dump({"schema": "fl-twin/catalog-bundle/1", "source": catalog["source"], "limitations": catalog.get("limitations"),
                       "by_system": dict(Counter(it["system"] for it in items)), "items": items},
                      f, ensure_ascii=False, separators=(",", ":"))
    print(f"SQLite: {out_db.relative_to(ROOT)}; BOM: {len(items)} pozycji (pełny katalog: {'tak' if catalog else 'nie'}); "
          f"CAD: {len(manifest['parts'])} typów / {len(manifest['instances'])} instancji; QA: {qa}")


if __name__ == "__main__":
    main()
