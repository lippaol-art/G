#!/usr/bin/env python3
"""Generuje dokumentację z danych (bez ręcznego przepisywania – zawsze zgodna z JSON):
    DOCUMENTATION/SPECIFICATIONS.md  ← DATABASE/data/specs.json + ENGINE/cad/params_l_series.json
    DOCUMENTATION/QA_STATUS.md       ← MODELS_3D/engine_l_series/manifest.json + GAME/data/twin_bundle.json
                                        (+ liczby z lokalnego BOM pojazdu, jeśli jest)
Użycie:  python DATABASE/tools/gen_docs.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "DOCUMENTATION"


def load(rel, required=True):
    p = ROOT / rel
    if not p.is_file():
        if required:
            raise SystemExit(f"brak pliku {rel}")
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def cell(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, list):
        v = ", ".join(str(x) for x in v)
    return str(v).replace("|", "\\|").replace("\n", " ")


def specifications() -> str:
    sp = load("DATABASE/data/specs.json")
    par = load("ENGINE/cad/params_l_series.json")
    out = ["# Specyfikacja techniczna – Freelander I MY1999 2.0 L-Series", "",
           "> Plik generowany: `python DATABASE/tools/gen_docs.py` z `DATABASE/data/specs.json` i "
           "`ENGINE/cad/params_l_series.json`. Nie edytuj ręcznie.", "",
           f"Pojazd: {sp['vehicle']}", "", "## Skala wiarygodności", "", "| Status | Znaczenie |", "|---|---|"]
    out += [f"| **{k}** | {cell(v)} |" for k, v in sp["confidence_scale"].items()]
    out += ["", "## Dane pojazdu i podzespołów", "",
            "| ID | Parametr | Wartość | Jedn. | Status | Źródła | Uwagi / obliczenia / wartości alternatywne |",
            "|---|---|---|---|---|---|---|"]
    for s in sp["specs"]:
        notes = [x for x in (s.get("note"), s.get("calc")) if x]
        if s.get("alternatives"):
            notes.append("alternatywy: " + "; ".join(f"{a['value']} ({a['source']})" for a in s["alternatives"]))
        out.append(f"| `{s['id']}` | {cell(s.get('label'))} | {cell(s['value'])} | {cell(s.get('unit'))} | "
                   f"**{s['confidence']}** | {cell(s.get('sources'))} | {cell(' · '.join(notes))} |")
    cnt = Counter(s["confidence"] for s in sp["specs"])
    out += ["", "Liczba wpisów wg statusu: " + ", ".join(f"{k}: {cnt.get(k, 0)}" for k in "ABCDE"), "",
            "## Parametry modelu CAD silnika", "",
            "Wartości ze statusem **D** są założeniami konstrukcyjnymi modelu (brak legalnego źródła wymiarów). "
            "Kod `ENGINE/cad/build_engine.py` zawiera ponadto drobne wymiary pomocnicze wpisane bezpośrednio (np. "
            "grubości ścianek, fazki, średnice czopów wałka rozrządu) – wszystkie mają status D.", "",
            "| Parametr | Wartość | Status | Źródło / uzasadnienie |", "|---|---|---|---|"]
    out += [f"| `{k}` | {cell(v['value'])} | **{v['status']}** | {cell(v['source'])} |" for k, v in par["params"].items()]
    pc = Counter(v["status"] for v in par["params"].values())
    out += ["", "Parametry CAD wg statusu: " + ", ".join(f"{k}: {pc.get(k, 0)}" for k in "ABCDE"), ""]
    return "\n".join(out)


def qa_status() -> str:
    man = load("MODELS_3D/engine_l_series/manifest.json")
    bom = load("GAME/data/twin_bundle.json")["engine_bom"]          # BOM silnika ze statusami QA (build_db.py)
    cat = load("DATABASE/build/catalog_l314_my1999.json", required=False)
    systems = {s["code"]: s for s in load("DATABASE/data/systems.json")["systems"]}
    parts = man["parts"]
    out = ["# Status QA (A–E) – stan rekonstrukcji", "",
           "> Plik generowany: `python DATABASE/tools/gen_docs.py`. Nie edytuj ręcznie.", "",
           "Zasada: status części = najsłabszy status wymiarów użytych do jej geometrii. **Żadna część nie ma "
           "statusu A** – nie posiadamy legalnej dokumentacji fabrycznej z wymiarami (np. LRL0157ENG). Numery części "
           "i ilości z katalogu mają status B (katalog części z numerami LR), ale geometria jest założeniem (D).", "",
           "## Model CAD silnika L-Series", "",
           f"Typy części: **{len(parts)}**, instancje w złożeniu: **{len(man['instances'])}**, "
           f"zespoły demontażowe: **{len(man['units'])}**.", "",
           "| Status | Typów części |", "|---|---|"]
    c = Counter(p["qa_status"] for p in parts.values())
    out += [f"| {k} | {c.get(k, 0)} |" for k in "ABCDE"]
    out += ["", "| Część (CAD) | Nazwa | Nr części | Status | Uzasadnienie | Materiał (status) | Funkcja (status) |",
            "|---|---|---|---|---|---|---|"]
    for k, p in parts.items():
        out.append(f"| `{k}` | {cell(p['name_pl'])} | {cell(p['part_no'])} | **{p['qa_status']}** | {cell(p['qa_reason'])} | "
                   f"{cell(p['material_class'])} ({p['material_status']}) | {p.get('function_status', 'E')} |")
    out += ["", "Procedury demontażu: wszystkie **D** – kolejność wynika z geometrii modelu i logiki konstrukcji; "
            "wymaga weryfikacji z instrukcją LRL0157ENG. Momenty dokręcania: **E** (brak danych).", "",
            "Materiały: klasa materiału bloku (żeliwo) i głowicy (stop aluminium) – **C** (Wikipedia); pozostałe – **D**. "
            "Właściwości fizyczne (gęstość, wytrzymałość) – **E** dla wszystkich (gatunki nieustalone), dlatego nie "
            "podajemy mas części.", "",
            "## Lista części silnika (BOM z katalogu)", "",
            f"Pozycji: **{len(bom)}**. Dopasowanie do egzemplarza:", "", "| Dopasowanie | Pozycji |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in sorted(Counter(i["fit"] for i in bom).items())]
    out += ["", "| Status QA | Pozycji |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in sorted(Counter(i["qa_status"] for i in bom).items())]
    if cat:
        items = cat["items"]
        out += ["", "## Lista części całego pojazdu (lokalna – nie jest publikowana w repozytorium)", "",
                f"Pozycji: **{len(items)}** w 28 systemach. Pochodzi z katalogu Rimmer Bros (prawa autorskie – plik "
                "pozostaje lokalnie, generuje go `DATABASE/tools/build_all.py`).", "",
                "| Nr | System | Pozycji | pasuje | wymaga VIN | wymaga nr silnika | opcja niepotwierdzona | niejednoznaczne |",
                "|---|---|---|---|---|---|---|---|"]
        by = {}
        for it in items:
            by.setdefault(it["system"], Counter())[it["fit"]] += 1
        for code, s in systems.items():
            f = by.get(code, Counter())
            out.append(f"| {s['no']} | {s['name_pl']} ({code}) | {sum(f.values())} | {f['yes']} | {f['needs_vin']} | "
                       f"{f['needs_engine_no']} | {f['option_unknown']} | {f['ambiguous_source']} |")
        n_geom = sum(1 for i in bom if i["qa_status"] != "E")
        out += ["", "Wszystkie pozycje BOM pojazdu poza silnikiem mają status QA **E** (brak geometrii); "
                f"pozycje powiązane z modelem CAD silnika (liczba: {n_geom}) mają status **D**."]
    else:
        out += ["", "Lista części całego pojazdu nie jest dostępna w tym checkoucie (wymaga lokalnego katalogu PDF)."]
    out.append("")
    return "\n".join(out)


def main() -> int:
    DOC.mkdir(exist_ok=True)
    (DOC / "SPECIFICATIONS.md").write_text(specifications(), encoding="utf-8")
    (DOC / "QA_STATUS.md").write_text(qa_status(), encoding="utf-8")
    print("DOCUMENTATION/SPECIFICATIONS.md, DOCUMENTATION/QA_STATUS.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
