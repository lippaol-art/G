#!/usr/bin/env python3
"""Pełna przebudowa projektu z danych źródłowych (deterministyczna):

  1. katalog PDF → surowe wiersze           (tylko gdy jest lokalny PDF; DATABASE/build/rows_all.json)
  2. wiersze → BOM pojazdu (2 770 pozycji)  (DATABASE/build/catalog_l314_my1999.json – lokalnie, poza repozytorium)
  3. BOM pojazdu → BOM silnika              (ENGINE/data/engine_bom_l_series.json – w repozytorium)
  4. kontrola kolizji i ścianek złożenia     (MODELS_3D/engine_l_series/interference_report.json; ok. 8 min)
     model CAD silnika                      (MODELS_3D/engine_l_series/: GLB, manifest; STEP tylko z --step, lokalnie)
  5. baza SQLite + dane przeglądarki        (DATABASE/build/freelander.sqlite, GAME/data/*.json)
  6. dokumentacja generowana z danych       (DOCUMENTATION/SPECIFICATIONS.md, DOCUMENTATION/QA_STATUS.md)

Bez PDF katalogu kroki 1–3 są pomijane, a BOM silnika z repozytorium pozostaje bez zmian.
Użycie:  python DATABASE/tools/build_all.py [--step] [--skip-interference] [--skip-catalog]
Wymagane pakiety: pdfplumber (krok 1), cadquery, trimesh, numpy, scipy, manifold3d (krok 4).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "SOURCES/downloads/rimmer/Freelander_Web_Cat_070517.pdf"
BUILD = ROOT / "DATABASE/build"


def run(*args: str, check: bool = True) -> int:
    print("→", " ".join(args))
    return subprocess.run([sys.executable, *args], cwd=ROOT, check=check).returncode


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", action="store_true", help="zapisz też lokalne pliki STEP typów części (poza repozytorium)")
    ap.add_argument("--skip-interference", action="store_true",
                    help="pomiń kontrolę kolizji (manifest pokaże wtedy raport z innych źródeł jako nieaktualny)")
    ap.add_argument("--skip-catalog", action="store_true", help="pomiń kroki 1–3 nawet gdy PDF jest dostępny")
    a = ap.parse_args(argv)
    BUILD.mkdir(parents=True, exist_ok=True)
    if PDF.is_file() and not a.skip_catalog:
        run("DATABASE/tools/extract_rimmer_catalog.py", str(PDF), str(BUILD / "rows_all.json"))
        run("DATABASE/tools/build_catalog_subset.py", str(BUILD / "rows_all.json"), str(BUILD / "catalog_l314_my1999.json"))
        run("DATABASE/tools/build_engine_bom.py", str(BUILD / "catalog_l314_my1999.json"), "ENGINE/data/engine_bom_l_series.json")
    else:
        print("Katalog PDF niedostępny lub pominięty – kroki 1–3 pominięte (python SOURCES/fetch_sources.py --only rimmer_catalog)")
    if not a.skip_interference:
        rc = run("ENGINE/cad/check_interference.py", check=False)
        print("Kontrola kolizji:", "OK" if rc == 0 else "BŁĘDY – szczegóły w MODELS_3D/engine_l_series/interference_report.json")
    run("ENGINE/cad/build_engine.py", *(["--step"] if a.step else []))
    run("DATABASE/tools/build_db.py")
    run("DATABASE/tools/gen_docs.py")
    print("Gotowe. Przeglądarka: START_WINDOWS.bat (Windows) lub python serve.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
