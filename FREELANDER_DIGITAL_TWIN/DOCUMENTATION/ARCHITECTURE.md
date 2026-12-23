# Architektura

Rozdzielone warstwy: **dane** (JSON, źródło prawdy) → **CAD** (CadQuery/OpenCascade, STEP) → **modele wizualne**
(GLB) → **symulacja** (kinematyka) → **interfejs** (przeglądarka WebGL) → **dokumentacja** (generowana z danych).
Każda warstwa jest odtwarzalna skryptem; aktualizacja danych = edycja JSON + `python DATABASE/tools/build_all.py`.

```
SOURCES/downloads/rimmer/*.pdf ──extract_rimmer_catalog.py──► DATABASE/build/rows_all.json
        (lokalnie)                                                   │ build_catalog_subset.py (reguły dopasowania)
                                                                     ▼
DATABASE/data/systems.json ─────────────────────────────► DATABASE/build/catalog_l314_my1999.json (2 770 poz.)
DATABASE/data/specs.json ──┐                                         │ build_engine_bom.py
ENGINE/cad/params_l_series.json ─┤                                   ▼
                           ├──── ENGINE/cad/build_engine.py ◄── ENGINE/data/engine_bom_l_series.json (341 poz.)
                           │            │
                           │            ▼
                           │   MODELS_3D/engine_l_series/{step/*.step, engine_l_series.glb, manifest.json}
                           │            │
DATABASE/data/materials.json ┴──── DATABASE/tools/build_db.py ──► DATABASE/build/freelander.sqlite
SOURCES/sources_catalog.json ──────────┘                      └──► GAME/data/twin_bundle.json (+ catalog_bundle.json lokalnie)
                                                                            │
                                         GAME/index.html + app.js (three.js) ◄┘   ENGINE/sim/kinematics.py → CSV/PNG
                                                                                  DATABASE/tools/gen_docs.py → *.md
```

## Identyfikatory

* **Pozycja BOM:** `FL-<KOD SYSTEMU>-<5+ znaków hex>` – skrót SHA-1 treści źródłowej (strona, sekcja, zastosowanie,
  nazwa); stabilny przy przebudowie, rozszerzany przy kolizji.
* **Typ części CAD:** klucz (np. `piston`) – jedna bryła STEP na typ, bez duplikatów.
* **Instancja:** ID semantyczne (`ENG.PISTON.1`), węzeł glTF z `_` zamiast `.` (`ENG_PISTON_1` – three.js usuwa
  kropki z nazw), pole `bom_instance` = `<ID pozycji BOM>#<n>`; wtryskiwacz 1 ma własny numer (MSC100610).
* **Zespół demontażowy:** `U-…` z listą `requires_removed` (co musi być zdjęte wcześniej) i wektorem rozstrzelenia.
  Demontaż X możliwy, gdy wszystkie `requires_removed[X]` zdjęte; montaż X możliwy, gdy żaden zdjęty zespół nie
  wymaga zdjęcia X.

## Układ współrzędnych silnika

X = oś wału korbowego (−X przód/strona paska rozrządu, +X koło zamachowe), Z = oś cylindrów w górę, Y poprzecznie
(+Y = tył komory silnika: oba kolektory i turbosprężarka; −Y = przód, od chłodnicy: pompa wtryskowa, świece żarowe, pompa cieczy – C). Początek: oś wału, środek długości bloku. Jednostka: mm. W GLB węzeł
`ENGINE_L_SERIES` przelicza mm → m i Z-up → Y-up: (x, y, z) → (x, z, −y). Węzły instancji są jego dziećmi, więc
przeglądarka ustawia pozycje bezpośrednio w mm układu silnika.

## Kinematyka

* tłok: z(θ) = R·cos θc + √(L² − R² sin² θc), θc = θ + faza czopa [0, 180, 180, 0]°; R = 44,45 mm (B), L = 145 mm (D);
* korbowód: środek stopy (x, −R sin θc, R cos θc), obrót wokół X: −asin(R sin θc / L);
* wałek rozrządu: θ/2; GMP sprężania cylindra c = 180°·indeks(c w kolejności 1-3-4-2);
* wznios zaworu (popychacz płaski) = funkcja podparcia profilu krzywki − promień bazowy; test
  `test_cam_lobes_match_valve_animation` sprawdza na siatce GLB, że nosek krzywki rzeczywiście naciska zawór
  zgodnie z animacją (tolerancja 0,25 mm).

## Statusy

A – dokumentacja producenta; B – ≥2 niezależne źródła / obliczenie krzyżowe / katalog części z numerami LR;
C – źródło wtórne; D – założenie; E – brak danych. Status części CAD = najsłabszy status użytych wymiarów.
Materiały: klasa ze źródłem lub D; właściwości tylko dla potwierdzonego gatunku (obecnie wszystkie E).

## Technologia i uzasadnienie

* **CadQuery 2.x (OpenCascade)** – parametryczne bryły B-rep, eksport STEP (wymiana z CAD), tessellacja do GLB;
* **glTF 2.0 / GLB** z instancjonowaniem (228 siatek dla 567 instancji, 3,60 mln trójkątów
  w scenie); kompresja EXT_meshopt_compression (`ENGINE/cad/glb_meshopt.mjs`, meshoptimizer – MIT): 46,3 MB → 10,0 MB,
  pozycje float32 z błędem ≤ 0,002 mm (tolerancja siatki 0,02–0,08 mm), skrypt sprawdza wynik dekoderem przeglądarki; normalne z powierzchni CAD (int16);
* **Manifold (Apache-2.0)** – druga, niezależna od OpenCascade metoda kontroli kolizji i zazębienia gwintów (tylko przy budowaniu);
* **three.js 0.187 (MIT)** dołączony lokalnie – działa offline; przeglądarka bez kompilacji (ES modules + import map);
* **SQLite** – zapytania relacyjne (np. które pozycje BOM mają geometrię, widok `v_qa_summary`);
* **Windows:** `START_WINDOWS.bat` → PowerShell `HttpListener` (wbudowany w Windows) – bez instalacji;
* **Testy:** pytest + Playwright (Chromium bez okna).
